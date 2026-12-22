"""Autonomie complète SANS GTK : une IA reliée par API (OpenAI, Anthropic, DeepSeek, Qwen, GLM… tout ce qui parle le format OpenAI « chat/completions »
avec appels d'outils) reçoit l'accès complet à l'ordinateur : exécuter des commandes, lire et écrire des fichiers. L'utilisateur parle, l'IA agit.

Aucune limite arbitraire : pas de plafond de tours, pas de délai imposé aux commandes, sorties renvoyées en entier. Seul le bouton « Arrêter » interrompt
(il tue la commande en cours et coupe la boucle). La configuration est celle de l'IA externe des paramètres (llama_url_externe, llama_modele_externe,
llama_cle_api) ; l'interrupteur `ia_autonomie_complete` des paramètres autorise ce mode.
CONFIRMATION (réglage `ia_autonomie_demander_confirmation`, actif par défaut) : avant chaque commande, chaque création et chaque modification de fichier, `confirm(action, doit_arreter)`
(fournie par la fenêtre) demande Oui / Non ; sans réponse positive rien n'est fait et l'IA en est informée. Lire un fichier ne demande rien. Réglage actif mais aucune
fonction `confirm` : tout est refusé (jamais d'action silencieuse). python -m unittest tests.test_autonomy_agent"""
from __future__ import annotations
import difflib, getpass, json, os, platform, re, shlex, signal, subprocess, time
from pathlib import Path

def _t(name: str, *args) -> str:
    """Texte i18n (catalogue i18n_defaults) ; sans le paquet (tests), lit directement fr.json à côté du module."""
    key = "autonomy_agent.py:" + name
    try:
        from .i18n import tf
        return tf(key, *args)
    except ImportError:
        text = json.loads((Path(__file__).parent / "i18n_defaults" / "fr.json").read_text(encoding="utf-8")).get(key, key)
        return text.format(*args) if args else text


def tools() -> list:
    return [
    {"type": "function", "function": {
        "name": "bash",
        "description": _t("tool_bash"),
        "parameters": {"type": "object", "properties": {
            "command": {"type": "string", "description": _t("p_command")},
            "cwd": {"type": "string", "description": _t("p_cwd")},
            "timeout": {"type": "number", "description": _t("p_timeout")}},
            "required": ["command"]}}},
    {"type": "function", "function": {
        "name": "read_file",
        "description": _t("tool_read"),
        "parameters": {"type": "object", "properties": {"path": {"type": "string", "description": _t("p_path")}}, "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "write_file",
        "description": _t("tool_write"),
        "parameters": {"type": "object", "properties": {"path": {"type": "string", "description": _t("p_path")}, "content": {"type": "string", "description": _t("p_content")}},
                       "required": ["path", "content"]}}},
    ]


# ── interdiction d'installer (système live : on travaille avec ce qui existe) ───────────────────────────────────────────────────
_SEPS = set(";&|()")
_WRAP = {"sudo", "doas", "env", "command", "exec", "nohup", "time", "nice", "ionice", "xargs", "timeout", "setsid", "stdbuf"}
_ARG1 = {"-u", "-g", "-C", "-h", "-p", "-r", "-t", "-U", "-D", "-R", "-T", "-n", "-I", "-s", "-P", "-d", "-E", "-L"}  # options de ces enveloppes qui prennent une valeur
_SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "fish", "su"}
_ALWAYS = {"emerge", "uvx", "npx", "bunx", "pnpx", "cpan", "cpanm", "pkg_add", "xbps-install", "installpkg", "slackpkg"}  # lancer ces commandes = télécharger/installer
_DNF = {"install", "reinstall", "upgrade", "update", "localinstall", "groupinstall", "swap", "distro-sync", "downgrade", "builddep"}
_APT = {"install", "reinstall", "upgrade", "dist-upgrade", "full-upgrade", "safe-upgrade", "source", "build-dep"}
_KW = {  # outil : sous-commandes qui installent ou mettent à jour des logiciels
    "apt": _APT, "apt-get": _APT, "aptitude": _APT, "dnf": _DNF, "yum": _DNF, "microdnf": _DNF, "dnf5": _DNF,
    "zypper": {"install", "in", "update", "up", "dist-upgrade", "dup", "patch", "source-install", "si"}, "apk": {"add", "upgrade", "fix"},
    "nix-env": {"-i", "-iA", "--install", "-u", "--upgrade"}, "nix": {"profile", "shell", "run"},
    "pip": {"install"}, "pipx": {"install", "upgrade", "upgrade-all", "reinstall", "reinstall-all", "run", "inject"}, "pipenv": {"install", "update"},
    "uv": {"install", "add", "sync", "tool"}, "poetry": {"add", "install", "update"}, "conda": {"install", "create", "update", "upgrade"},
    "mamba": {"install", "create", "update", "upgrade"}, "micromamba": {"install", "create", "update", "upgrade"},
    "npm": {"install", "i", "add", "ci", "update", "up", "upgrade", "install-test", "it"}, "pnpm": {"install", "i", "add", "update", "up", "dlx"},
    "yarn": {"add", "install", "upgrade", "dlx"}, "bun": {"install", "i", "add", "x"},
    "cargo": {"install", "add", "binstall"}, "go": {"install", "get"}, "gem": {"install", "update"}, "bundle": {"install", "update", "add"},
    "composer": {"install", "require", "update"}, "luarocks": {"install"}, "opam": {"install"},
    "brew": {"install", "reinstall", "upgrade", "tap"}, "flatpak": {"install", "update"}, "snap": {"install", "refresh"},
    "make": {"install"}, "gmake": {"install"}, "ninja": {"install"}, "meson": {"install"}, "cmake": {"--install"},
}


def _split(cmd: str) -> list:
    """[(opérateur qui précède, mots)] ; les guillemets sont respectés, une ligne = une commande."""
    lex = shlex.shlex(cmd.replace("\\\n", " ").replace("\n", " ; "), posix=True, punctuation_chars=True); lex.whitespace_split = True; lex.commenters = ""
    out, cur, op = [], [], ""
    for tok in lex:
        if set(tok) <= set(";&|()<>") and set(tok) & _SEPS:
            out.append((op, cur)); cur = []; op = "|" if tok in ("|", "|&") else tok
        else:
            cur.append(tok)
    out.append((op, cur))
    return [(o, c) for o, c in out if c]


def _unwrap(seg: list) -> list:
    """Retire les affectations (VAR=x) et les enveloppes (sudo, env, nohup, timeout…) pour trouver la vraie commande."""
    i = 0
    while i < len(seg):
        if re.fullmatch(r"[A-Za-z_]\w*=.*", seg[i]):
            i += 1; continue
        b = os.path.basename(seg[i]).strip("`")
        if b not in _WRAP:
            break
        i += 1
        while i < len(seg) and seg[i].startswith("-"):
            i += 2 if seg[i] in _ARG1 else 1
        if b == "timeout" and i < len(seg):
            i += 1  # la durée
    return seg[i:]


def _seg_reason(seg: list, depth: int):
    seg = _unwrap(seg)
    if not seg:
        return None
    name = os.path.basename(seg[0]).strip("`").lower(); args = seg[1:]; base = re.sub(r"[0-9.]+$", "", name) or name; shown = " ".join(seg[:3])
    if base in _SHELLS:
        for i, a in enumerate(args):
            if re.fullmatch(r"-[A-Za-z]*c", a) and i + 1 < len(args):
                return blocked(args[i + 1], depth + 1)
        return None
    if base == "eval":
        return blocked(" ".join(args), depth + 1)
    if base == "python" and "-m" in args and args.index("-m") + 1 < len(args):
        i = args.index("-m"); mod = args[i + 1]
        return shown if mod == "ensurepip" else _seg_reason([mod] + args[i + 2:], depth + 1)
    if base == "python" and any(os.path.basename(a) == "setup.py" for a in args) and "install" in args:
        return shown
    if base in _ALWAYS:
        return shown
    if base in ("pacman", "yay", "paru"):
        for a in args:
            m = re.fullmatch(r"-([A-Za-z]+)", a)
            if m and ("U" in m.group(1) or ("S" in m.group(1) and not set(m.group(1)) & set("silgcp"))):
                return shown
        return shown if "install" in args or "--sync" in args and not {"--search", "--info", "--list"} & set(args) else None
    if base == "dpkg":
        return shown if any(a in ("-i", "-R", "--install", "--unpack", "--recursive") for a in args) else None
    if base == "rpm":
        for a in args:
            m = re.fullmatch(r"-([A-Za-z]+)", a)
            if m and (set("UF") & set(m.group(1)) or ("i" in m.group(1) and "q" not in m.group(1))):
                return shown
        return shown if {"--install", "--upgrade", "--freshen"} & set(args) else None
    kw = _KW.get(base)
    return shown if kw and any(a in kw for a in args) else None


def blocked(command: str, depth: int = 0):
    """Raison (la commande d'installation trouvée) si `command` installe ou met à jour un logiciel, sinon None. Garde-fou contre une IA qui agit de bonne foi :
    ce n'est pas un bac à sable (une commande masquée — base64, script écrit puis lancé par un autre moyen — peut y échapper)."""
    if depth > 8:
        return None
    if re.search(r"\b(curl|wget)\b[^\n]*\|\s*(sudo\s+)?(ba|z|da|k)?sh\b", command):
        return "curl | sh"
    try:
        segs = _split(command)
    except ValueError:
        segs = [("", command.split())]
    prev = ""
    for op, seg in segs:
        r = _seg_reason(seg, depth)
        if r:
            return r
        un = _unwrap(seg); nm = re.sub(r"[0-9.]+$", "", os.path.basename(un[0]).strip("`").lower()) if un else ""
        if (op == "|" and prev in ("curl", "wget", "fetch") and nm in _SHELLS | {"python", "perl", "ruby", "node"}) or (op == "<(" and nm in ("curl", "wget")):
            return f"{prev or nm} | {nm}" if op == "|" else f"<({nm} …)"
        prev = nm
    return None


def script_reason(path: str, text: str):
    """Même contrôle sur un script shell que l'IA s'apprête à écrire (ligne par ligne)."""
    if not (str(path).lower().endswith((".sh", ".bash", ".zsh")) or text.startswith("#!")):
        return None
    for line in text.splitlines():
        r = blocked(line)
        if r:
            return r
    return None


APERCU_LIGNES = 80   # lignes montrées dans la demande (création : début du fichier ; modification : différences)


def apercu_ecriture(path: Path, content: str) -> tuple[str, str]:
    """(« create » | « modify » | « same », aperçu) de l'écriture que l'IA demande. Modification : différences (diff unifié) ; création : début du contenu."""
    content = str(content)
    if path.is_file():
        try:
            avant = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            avant = ""
        if avant == content:
            return "same", _t("preview_nochange")
        lignes = list(difflib.unified_diff(avant.splitlines(), content.splitlines(), str(path), str(path), lineterm="", n=2))
        kind = "modify"
    else:
        lignes, kind = content.splitlines(), "create"
    plus = len(lignes) - APERCU_LIGNES
    return kind, "\n".join(lignes[:APERCU_LIGNES]) + (("\n" + _t("preview_more", plus)) if plus > 0 else "")


class Stopped(Exception):
    """Interruption demandée par l'utilisateur."""


def system_prompt(cwd, no_install=True) -> str:
    from . import authors
    return _t("system", platform.system(), platform.release(), platform.machine(), getpass.getuser(), Path.home(), cwd) + ("\n" + _t("no_install_rule") if no_install else "") + authors.contexte_ia()


def _short(args: dict) -> str:
    """Résumé d'un appel d'outil pour l'affichage (la commande, le chemin)."""
    if "command" in args:
        return str(args["command"])
    if "content" in args:
        return _t("chars", args.get("path", ""), len(str(args["content"])))
    return str(args.get("path", ""))


class Agent:
    """Une conversation : `ask(texte)` bloque jusqu'à la fin du travail (à lancer dans un thread) ; `emit(type, texte)` reçoit
    « assistant », « tool » (appel), « result » (sortie), « error » ; `stop()` interrompt depuis un autre thread."""

    def __init__(self, get_config, cwd, emit, confirm=None):
        self.get_config = get_config; self.cwd = str(cwd); self.emit = emit
        self.confirm = confirm   # confirm(action: dict, doit_arreter: callable) -> bool, appelée depuis le fil de l'agent (peut bloquer) ; voir _autoriser
        self.messages: list[dict] = []; self._stop = False; self._proc = None; self.reset()

    def reset(self):
        self.messages = [{"role": "system", "content": system_prompt(self.cwd, self._no_install())}]

    def _no_install(self) -> bool:
        return bool((self.get_config() or {}).get("ia_autonomie_interdire_installation", True))  # actif par défaut

    def _confirmation_active(self) -> bool:
        return bool((self.get_config() or {}).get("ia_autonomie_demander_confirmation", True))  # actif par défaut

    def _autoriser(self, action: dict) -> bool:
        """Oui / Non de l'utilisateur pour cette action. Pas de réponse positive (refus, erreur, pas de fenêtre pour demander) = non. Arrêt demandé pendant la question : Stopped."""
        if not self._confirmation_active():
            return True
        ok = False
        if self.confirm is not None:
            try:
                ok = bool(self.confirm(action, lambda: self._stop))
            except Exception:
                ok = False
        if self._stop:
            raise Stopped()
        return ok

    def stop(self):
        self._stop = True
        p = self._proc
        if p is not None and p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except Exception:
                p.kill()

    # ── appel du modèle ─────────────────────────────────────────────────────────────────────────────────────────────────────
    def _call(self) -> dict:
        from .ai_engine.inference import _moteur_inference_appel
        cfg = self.get_config()
        payload = {"messages": self.messages, "tools": tools(), "tool_choice": "auto", "stream": False}
        if not (cfg.get("llama_url_externe") or "").strip():
            payload["model"] = cfg.get("llama_modele_externe") or "local"
        resp = _moteur_inference_appel(cfg, payload, timeout=None)
        if not resp.ok:
            raise RuntimeError(_t("http_error", resp.status_code, resp.text))
        data = resp.json()
        if not data.get("choices"):
            raise RuntimeError(_t("no_choice", data))
        return data["choices"][0]["message"]

    # ── outils ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
    def _path(self, p) -> Path:
        q = Path(os.path.expanduser(str(p)))
        return q if q.is_absolute() else Path(self.cwd) / q

    def _bash(self, command, cwd=None, timeout=None) -> str:
        proc = subprocess.Popen(["bash", "-c", str(command)], cwd=str(self._path(cwd)) if cwd else self.cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors="replace", start_new_session=True)
        self._proc = proc; start = time.monotonic(); out = ""; limit = float(timeout) if timeout else None
        try:
            while True:
                try:
                    out, _ = proc.communicate(timeout=0.3); break
                except subprocess.TimeoutExpired:
                    if self._stop:
                        break
                    if limit is not None and time.monotonic() - start > limit:
                        os.killpg(proc.pid, signal.SIGKILL); out, _ = proc.communicate()
                        return f"{out}\n{_t('timeout', timeout)}"
        finally:
            self._proc = None
        if self._stop:
            raise Stopped()
        return f"{out}\n{_t('exit_code', proc.returncode)}"

    def run_tool(self, name, args) -> str:
        try:
            if name == "bash":
                if self._no_install() and (why := blocked(str(args["command"]))):
                    return _t("install_blocked", why)
                cwd = str(self._path(args["cwd"])) if args.get("cwd") else self.cwd
                if not self._autoriser({"kind": "bash", "command": str(args["command"]), "cwd": cwd}):
                    return _t("refused")
                return self._bash(args["command"], args.get("cwd"), args.get("timeout"))
            if name == "read_file":
                return self._path(args["path"]).read_text(encoding="utf-8", errors="replace")
            if name == "write_file":
                if self._no_install() and (why := script_reason(args["path"], str(args["content"]))):
                    return _t("install_blocked", why)
                p = self._path(args["path"]); kind, apercu = apercu_ecriture(p, args["content"])
                if kind != "same" and not self._autoriser({"kind": kind, "path": str(p), "preview": apercu, "python": p.suffix.lower() in (".py", ".pyw")}):
                    return _t("refused")
                p.parent.mkdir(parents=True, exist_ok=True); p.write_text(str(args["content"]), encoding="utf-8")
                return _t("written", p)
            return _t("unknown_tool", name)
        except Stopped:
            raise
        except Exception as e:
            return _t("tool_error", type(e).__name__, e)

    # ── boucle ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
    def ask(self, text: str) -> None:
        self._stop = False; self.messages.append({"role": "user", "content": text})
        try:
            while True:  # jusqu'à une réponse sans appel d'outil : aucun plafond de tours
                msg = self._call()
                if self._stop:
                    raise Stopped()
                self.messages.append(msg)
                if msg.get("content"):
                    self.emit("assistant", msg["content"])
                calls = msg.get("tool_calls") or []
                if not calls:
                    return
                for c in calls:
                    fn = c.get("function") or {}; name = fn.get("name", "")
                    try:
                        args = json.loads(fn.get("arguments") or "{}")
                        if not isinstance(args, dict): raise ValueError(_t("args_object"))
                    except Exception as e:
                        res = _t("bad_args", e, fn.get("arguments")); self.emit("tool", f"{name}  ?"); args = None
                    else:
                        self.emit("tool", f"{name}  {_short(args)}")
                        res = self.run_tool(name, args)
                    self.emit("result", res)
                    self.messages.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": res})
                    if self._stop:
                        raise Stopped()
        except Stopped:
            self.emit("error", _t("stopped"))
            self._close_dangling()
        except Exception as e:
            self.emit("error", f"{type(e).__name__} : {e}")
            self._close_dangling()

    def _close_dangling(self):
        """Après un arrêt ou une erreur au milieu d'un tour : chaque appel d'outil sans réponse en reçoit une, sinon l'API refuse la suite de la conversation."""
        last = next((m for m in reversed(self.messages) if m.get("role") == "assistant"), None)
        if not last:
            return
        done = {m.get("tool_call_id") for m in self.messages if m.get("role") == "tool"}
        i = self.messages.index(last) + 1
        for c in last.get("tool_calls") or []:
            if c.get("id") not in done:
                self.messages.insert(i, {"role": "tool", "tool_call_id": c.get("id", ""), "content": _t("not_run")}); i += 1
