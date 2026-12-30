"""automation.py — Automatisations de démarrage no-code : le paquet réutilisé comme module.

scan()      : parcourt le paquet (ast, sans rien importer) et sort chaque fonction / méthode avec sa signature.
generate()  : transforme la liste d'étapes de l'éditeur (widgets/automation_editor.py) en script Python.
startup()   : au lancement de l'application, exécute ce script (thread dédié) si l'automatisation est activée.
step()      : une étape ne casse JAMAIS la chaîne : essais répétés, délai max, abandon journalisé puis suite ;
              le résultat d'une étape se réutilise plus loin (« $2 »). Option : relance périodique du script entier.
Fichiers : <dossier de travail>/automation/ (étapes .json, script .py, journal .log) ; lancé tout seul au démarrage.
Les méthodes (boutons de l'interface) s'exécutent sur le thread GTK, sur l'instance déjà vivante de leur classe."""
from __future__ import annotations
from .i18n import t
from . import journal_fichier
from .erreurs import journaliser_erreur, signaler_erreur
import ast, importlib, inspect, json, os, re, socket, subprocess, sys, threading, time, urllib.error, urllib.request
from pathlib import Path
import shutil
from .config import CONF_DIR, DEFAULT_CONFIG, ENV_PATH, GS_ROOT_DIR, env_write_path, global_log, mount_env_volumes, read_env_overrides
from .env_file import write_updates
from .i18n import t_ou, tf
from .ip_auto import ip_disponible

PKG = __name__.rpartition(".")[0]                      # nom sous lequel le paquet est importé
MODULES_ACTIONS = ("automation", "automation_serveur")   # modules dont les fonctions forment le catalogue d'actions de démarrage (catalogue())
# Les scripts d'automatisation vivent dans le DOSSIER DE TRAVAIL : <work_dir>/automation/ (suit le dossier de travail choisi,
# voir config.apply_work_dir). Chemins calculés à chaque appel : ils restent justes si le dossier de travail change.
# L'ancien emplacement (conf/ de la racine de l'application) est repris une fois, voir _migrate().
_FILES = {"steps": "automation_startup.json", "script": "automation_startup.py", "log": "automation_startup.log"}


def automation_dir() -> Path:
    return Path(DEFAULT_CONFIG.get("work_dir") or GS_ROOT_DIR) / "automation"


def steps_path() -> Path:      # {"enabled": bool, "steps": [...], "interval": n}
    return automation_dir() / _FILES["steps"]


def script_path() -> Path:     # script généré, relu à chaque passage
    return automation_dir() / _FILES["script"]


def log_path() -> Path:        # journal consultable après coup (personne devant l'écran)
    return automation_dir() / _FILES["log"]


def _migrate() -> None:
    """Reprend une fois les fichiers de l'ancien emplacement (<racine>/conf/) dans le dossier de travail s'ils n'y sont pas encore."""
    for name in _FILES.values():
        old, new = CONF_DIR / name, automation_dir() / name
        if old.exists() and not new.exists():
            try:
                new.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(old, new)
            except OSError:
                signaler_erreur()


_SKIP = {"patchs", "tests", "scripts", "base_projects", "docs", "documentation_officielle", "architecture"}
_ID = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*$")


def titre_action(name: str) -> str:
    """Nom lisible d'une action de démarrage, dans la langue active (affichage seulement : script et journal gardent l'identifiant)."""
    return t_ou(f"automation.py:titre:{name}", name)


def nom_param(name: str) -> str:
    """Nom d'un paramètre dans la langue active (affichage seulement : le script garde l'identifiant)."""
    return t_ou(f"automation.py:param:{name}", name)


def _entry(mod, cls, fn):
    a = fn.args
    names = [x.arg for x in a.args] + [x.arg for x in a.kwonlyargs]
    if cls and names and names[0] in ("self", "cls"):
        names = names[1:]
    defaults = [None] * (len(a.args) - len(a.defaults)) + [ast.unparse(d) for d in a.defaults] + [None if d is None else ast.unparse(d) for d in a.kw_defaults]
    defaults = defaults[len(defaults) - len(names):] if names else []
    doc = (ast.get_docstring(fn) or "").strip().split("\n")[0]
    if mod in MODULES_ACTIONS:                           # description d'une action de démarrage : texte du catalogue de langue (la docstring reste la source française)
        doc = t_ou(f"automation.py:doc:{fn.name}", doc)
    return {"mod": mod, "cls": cls, "name": fn.name, "doc": doc,
            "params": [{"name": n, "default": d} for n, d in zip(names, defaults)],
            "sig": f"({', '.join(nom_param(n) if d is None else f'{nom_param(n)}={d}' for n, d in zip(names, defaults))})"}


def scan() -> list[dict]:
    """Toutes les fonctions publiques et toutes les méthodes (hors __x__ et do_x) du paquet."""
    root, out = Path(__file__).resolve().parent, []
    for f in sorted(root.rglob("*.py")):
        rel = f.relative_to(root)
        if _SKIP & set(rel.parts[:-1]):
            continue
        try:
            tree = ast.parse(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        mod = ".".join(rel.with_suffix("").parts).removesuffix(".__init__")
        for n in tree.body:
            if isinstance(n, ast.FunctionDef) and not n.name.startswith("_"):
                out.append(_entry(mod, None, n))
            elif isinstance(n, ast.ClassDef):
                out += [_entry(mod, n.name, m) for m in n.body if isinstance(m, ast.FunctionDef)
                        and not m.name.startswith(("__", "do_"))]
    return out


def _value(text: str):
    try:
        return ast.literal_eval(text)
    except Exception:
        return text


def _expr(text: str, i: int) -> str:
    """« $N » = résultat de l'étape N (déjà exécutée) ; sinon littéral Python, ou texte brut — jamais de code saisi."""
    m = re.fullmatch(r"\$(\d+)", text.strip())
    return f"r[{m.group(1)}]" if m and 0 < int(m.group(1)) < i else repr(_value(text))


def generate(steps: list[dict]) -> str:
    """Script Python lisible : une ligne d'appel par étape. Rien de ce qui est saisi n'est exécuté tel quel."""
    lines = ['"""Automatisation de démarrage — générée par l\'éditeur no-code (automation.py), ne pas éditer à la main."""',
             f"from {PKG}.automation import call_function, call_method, step", "", "", "def run(app, log=print):",
             "    r, bad = {}, []"]
    for i, s in enumerate(steps, 1):
        ids = [s["mod"], s["name"]] + ([s["cls"]] if s.get("cls") else []) + list(s["args"])
        if not all(_ID.match(x) for x in ids):
            raise ValueError(s["name"])
        kw = "{" + ", ".join(f"{k!r}: {_expr(v, i)}" for k, v in s["args"].items() if v.strip() != "") + "}"
        label = f"{i}/{len(steps)} {s['mod']}.{s['cls'] + '.' if s.get('cls') else ''}{s['name']}"
        o = {k: max(0, int(s.get(k, d))) for k, d in (("retries", 3), ("pause", 5), ("timeout", 120))}
        defaut = next((q["default"] for q in s.get("params", []) if q["name"] == "attente"), None)
        try:                                            # une attente interne >= au délai max l'abandonnerait avant son propre message d'erreur
            att = int(float(s["args"].get("attente", "") or defaut or 0))
        except (TypeError, ValueError):
            att = 0
        if o["timeout"] and att + 30 > o["timeout"]:
            o["timeout"] = att + 30
        opts = ", ".join(str(o[k]) for k in ("retries", "pause", "timeout"))
        call = (f"call_method, (app, {s['mod']!r}, {s['cls']!r}, {s['name']!r}, {kw})" if s.get("cls")
                else f"call_function, ({s['mod']!r}, {s['name']!r}, {kw})")
        lines.append(f"    r[{i}] = step(log, bad, {label!r}, {call}, {opts})")
    return "\n".join(lines + ["    return bad", ""])


def load() -> dict:
    _migrate()
    try:
        d = json.loads(steps_path().read_text(encoding="utf-8"))
        auto = bool(d.get("auto"))      # chaîne du mode absence : l'intervalle suit le .env (GSC_AUTO_INTERVALLE), relu à chaque passage
        return {"enabled": bool(d.get("enabled")), "steps": list(d.get("steps", [])), "auto": auto,
                "interval": _intervalle_env() if auto else max(0, int(d.get("interval") or 0))}
    except Exception:
        return {"enabled": True, "steps": [], "interval": 0, "auto": False}   # aucun fichier : rien à lancer ; activée d'office dès les premières étapes enregistrées


def save(enabled: bool, steps: list[dict], interval: int = 0, auto: bool = False) -> None:
    script = generate(steps)                            # lève avant d'écrire quoi que ce soit si une étape est invalide
    automation_dir().mkdir(parents=True, exist_ok=True)
    script_path().write_text(script, encoding="utf-8")
    steps_path().write_text(json.dumps({"enabled": enabled, "steps": steps, "interval": interval, "auto": auto}, ensure_ascii=False, indent=2), encoding="utf-8")


def call_function(mod, name, kwargs):
    """Appelle la fonction ; un argument que sa signature ne connaît plus (étape enregistrée par une ancienne version) est ignoré et
    journalisé — l'étape tourne avec ses réglages actuels au lieu d'échouer à chaque passage."""
    fn = getattr(importlib.import_module(f"{PKG}.{mod}"), name)
    prm = inspect.signature(fn).parameters
    if not any(q.kind is q.VAR_KEYWORD for q in prm.values()):
        perdus = sorted(k for k in kwargs if k not in prm)
        if perdus:
            _log(tf("automation.py:log:args_ignores", f"{mod}.{name}", ", ".join(perdus)))
            kwargs = {k: v for k, v in kwargs.items() if k in prm}
    return fn(**kwargs)


_APP = None                                            # application en cours (posée par start) : les étapes « fonction » y retrouvent le panneau


def _instance(app, mod, cls):
    """Instance vivante de `cls` : l'application elle-même ou l'un de ses panneaux."""
    klass = getattr(importlib.import_module(f"{PKG}.{mod}"), cls)
    target = next((o for o in [app, *(vars(app).values() if app is not None else [])] if isinstance(o, klass)), None)
    if target is None:
        raise RuntimeError(tf("automation.py:err:no_instance", cls))
    return target


def call_method(app, mod, cls, name, kwargs):
    """Appelle la méthode sur l'instance vivante de `cls` (l'application ou l'un de ses panneaux), sur le thread GTK."""
    target = _instance(app, mod, cls)
    return _sur_gtk(lambda: getattr(target, name)(**kwargs))


def _sur_gtk(fn):
    """Exécute `fn()` sur le thread GTK, attend la fin, renvoie son résultat ou relance son exception."""
    from gi.repository import GLib
    box, done = {}, threading.Event()

    def _go():
        try:
            box["r"] = fn()
        except Exception as e:
            box["e"] = e
        done.set()
        return False
    GLib.idle_add(_go)
    done.wait()
    if "e" in box:
        raise box["e"]
    return box.get("r")


_sans_fenetre_n, _sans_fenetre_verrou = 0, threading.Lock()


def sans_fenetre() -> bool:
    """Vrai pendant une étape d'automatisation : personne devant l'écran. Le panneau (run_privileged, _sudo_run, _retour_terminal) n'ouvre
    alors aucune fenêtre d'authentification Polkit et ne change pas de vue : un sudo qui veut un mot de passe échoue net (étape retentée, journalisée)."""
    return _sans_fenetre_n > 0


def step(log, bad, label, fn, args, retries=3, pause=5, timeout=120):
    """Une étape qui ne casse jamais la chaîne : échec = nouvel essai après `pause` s, puis abandon journalisé et suite ;
    étape encore en cours après `timeout` s (serveur qui reste au premier plan) = on continue sans l'attendre. `timeout` 0 = pas de délai propre :
    le plafond de sécurité du .env (GSC_AUTO_ETAPE_MAX, 6 h par défaut, 0 = vraiment sans limite) s'applique, la chaîne ne reste jamais bloquée à vie."""
    limite = timeout or max(0, int(_reglage("auto_etape_max") or 0))
    for n in range(1, max(1, retries) + 1):
        _verifier_en_charge()                                    # chaîne remplacée entre-temps : ce thread s'arrête, plus aucune étape lancée
        _etat_chaine(limite + pause + 60 if limite else 0)       # signe de vie : cet essai ne peut pas durer plus (0 = vraiment sans limite)
        box = {"actif": False}

        def _liberer():                              # une seule fois : fin normale de l'étape OU abandon au délai
            global _sans_fenetre_n
            with _sans_fenetre_verrou:
                if box["actif"]:
                    box["actif"] = False
                    _sans_fenetre_n -= 1

        def _w():
            global _sans_fenetre_n
            with _sans_fenetre_verrou:
                _sans_fenetre_n += 1                 # pendant l'étape : ni fenêtre d'authentification (pkexec) ni changement de vue
                box["actif"] = True
            try:
                box["r"] = fn(*args)
            except BaseException as e:               # y compris sys.exit() d'une fonction appelée
                box["e"] = e
            finally:
                _liberer()
        th = threading.Thread(target=_w, daemon=True)
        th.start()
        th.join(limite or None)
        _verifier_en_charge()
        if th.is_alive():
            _liberer()   # serveur resté au premier plan : la chaîne continue, l'utilisateur doit retrouver ses fenêtres d'authentification
            log(tf("automation.py:log:178:16", label, limite))
            return None
        if "e" not in box:
            log(tf("automation.py:log:step_ok", label))
            return box["r"]
        log(tf("automation.py:log:step_try", label, n, max(1, retries), type(box['e']).__name__, box['e']))
        if n < retries:
            time.sleep(pause)
    bad.append(label)
    log(tf("automation.py:log:187:8", label))
    return None


_SVC, _SRV = ("widgets.control_panel.service_state", "ServiceStateMixin"), ("widgets.control_panel.servers", "ServersMixin")
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # 127.0.0.1 direct, jamais via un proxy de l'environnement


def arreter_dev_server(attente: int = 30) -> bool:
    """Arrête seulement le Dev Server (comme son bouton) et n'en sort qu'une fois le serveur réellement arrêté."""
    svc = _instance(_APP, *_SVC)
    en_vie = lambda: svc._service_alive("runserver") or svc._service_procs("runserver")
    call_method(_APP, *_SVC, "_stop_process_group", {"base": "runserver"})   # rend la main tout de suite : l'arrêt court en arrière-plan
    fin = time.time() + max(1, int(attente))
    while en_vie() and time.time() < fin:
        time.sleep(0.5)
    return not en_vie()


def _repond(port, delai: int = 3) -> bool:
    """Le serveur local répond-il en HTTP ? Une page d'erreur compte comme une réponse ; le silence ou le refus, non."""
    try:
        _OPENER.open(f"http://127.0.0.1:{port}/", timeout=delai).close()
        return True
    except urllib.error.HTTPError:
        return True
    except Exception:
        return False


def redemarrer_dev_server(seulement_s_il_ne_repond_plus: bool = True, attente: int = 30, essais: int = 3) -> bool:
    """Redémarre seulement le Dev Server (arrêt, attente de l'arrêt réel, démarrage) ; par défaut seulement s'il ne répond plus."""
    port = getattr(call_method(_APP, *_SRV, "_get_or_create_session", {}), "dev_port", None)
    for i in range(max(1, int(essais)) if seulement_s_il_ne_repond_plus and port else 0):
        if i:
            time.sleep(2)
        if _repond(port):
            _log(tf("automation.py:log:dev_ok", port))
            return False
    _log(tf("automation.py:log:dev_restart", port or "-"))
    if not arreter_dev_server(attente):
        raise RuntimeError(tf("automation.py:err:dev_stop", attente))
    call_method(_APP, *_SRV, "_start_devserver", {})
    return True


def _joignable(hote: str, delai: int = 3) -> bool:
    """Connexion TCP possible vers « hôte:port » ?"""
    try:
        h, _, p = hote.rpartition(":")
        socket.create_connection((h, int(p)), timeout=delai).close()
        return True
    except (OSError, ValueError):
        return False


def attendre_reseau(internet: bool = True, attente: int = 60, sonde: str = "1.1.1.1:443") -> str:
    """Attend que le PC ait une adresse IP sur un réseau (et, avec `internet`, une sortie vers `sonde`) ; renvoie l'adresse (« $N »)."""
    fin = time.time() + max(1, int(attente))
    while True:
        ip = ip_disponible()
        if not ip.startswith("127.") and (not internet or _joignable(str(sonde))):
            return ip
        if time.time() >= fin:
            raise RuntimeError(tf("automation.py:err:reseau", attente))
        time.sleep(2)


def _reglage(cle: str):
    """Réglage du .env RELU à chaque appel (variable GSC_… du processus, puis .env) : une modification du .env vaut au prochain passage."""
    return read_env_overrides().get(cle, DEFAULT_CONFIG.get(cle))


def _proteger_env() -> None:
    """Le .env contient le mot de passe Wi-Fi : lisible par le seul propriétaire (0600), sans jamais échouer."""
    for p in {ENV_PATH, env_write_path()}:
        try:
            if p.exists() and p.stat().st_mode & 0o077:
                os.chmod(p, 0o600)
        except OSError:
            signaler_erreur()


def _reseaux_wifi() -> list[tuple[str, str, bool]]:
    """Wi-Fi du .env dans l'ordre d'essai : principal (auto_wifi_*) puis secours (auto_wifi_secours_*), sans SSID vide."""
    out = []
    for pre in ("auto_wifi", "auto_wifi_secours"):
        ssid = str(_reglage(pre + "_ssid") or "").strip()
        if ssid:
            out.append((ssid, str(_reglage(pre + "_password") or ""), bool(_reglage(pre + "_hidden"))))
    return out


_RETOUR = [0.0, 900]     # [dernier essai de retour au Wi-Fi principal, attente avant le suivant en s] : 15 min, doublée après chaque refus (1 h max)


def _revenir_au_principal(wifi, reseaux, actif: str) -> str:
    """Connecté sur le secours : retente le principal s'il est visible ; s'il refuse, le secours est rétabli et le prochain essai est espacé.
    Un scan vide ou en erreur (peu fiable) ou un réseau caché ne bloquent pas : tentative directe. Jamais d'erreur."""
    ssid, mdp, cache = reseaux[0]
    try:
        try:
            vus = wifi.scan_networks()
        except Exception:
            vus = []
        if vus and not cache and not any(n.get("ssid") == ssid for n in vus):
            return actif                                # scan fiable et principal absent : on ne coupe pas le secours pour rien
        if wifi.connect_to_network(ssid, mdp, cache)[0]:
            _RETOUR[1] = 900
            return ssid
        _RETOUR[1] = min(3600, _RETOUR[1] * 2)          # refus : espacer (pas de va-et-vient toutes les 15 min)
        wifi.connect_to_network(*next(r for r in reseaux if r[0] == actif))   # retour immédiat au secours
    except Exception:
        signaler_erreur()
    return actif


def _profil_nm(ssid: str) -> bool:
    """NetworkManager garde-t-il un profil nommé `ssid` (créé par la connexion avec mot de passe) ?"""
    try:
        out = subprocess.run(["nmcli", "-t", "-f", "NAME", "connection", "show"], capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return False
    return ssid in [ligne.replace("\\:", ":") for ligne in out.splitlines()]


def _oublier_mot_de_passe(cle: str) -> bool:
    """Vide la ligne ACTIVE `GSC_…` du mot de passe dans le .env (livré et copie du dossier de travail) ; commentaires et autres lignes intacts."""
    fait = False
    for chemin in {ENV_PATH, env_write_path()}:
        try:
            fait = write_updates(chemin, {cle: ""}, DEFAULT_CONFIG, GS_ROOT_DIR, only={cle}) or fait
        except OSError:
            signaler_erreur()
    return fait


def connecter_wifi() -> str:
    """Connecte le Wi-Fi réglé dans le .env (GSC_AUTO_WIFI_SSID / _PASSWORD / _HIDDEN, puis le réseau de secours GSC_AUTO_WIFI_SECOURS_*
    si le principal échoue ; nmcli, comme la fenêtre Wi-Fi) ; déjà connecté sur l'un des deux = rien à faire ; échec des deux = erreur (nouvel essai).
    Aucun identifiant dans le script : tout vient du .env, relu à chaque passage."""
    reseaux = _reseaux_wifi()
    if not reseaux:
        raise RuntimeError(tf("automation.py:err:wifi_ssid"))
    wifi = importlib.import_module(f"{PKG}.widgets.wifi_connect_dialog")
    actif = wifi.get_active_ssid()
    if actif and actif in [r[0] for r in reseaux]:
        if actif != reseaux[0][0] and time.time() - _RETOUR[0] > _RETOUR[1]:
            _RETOUR[0] = time.time()
            return _revenir_au_principal(wifi, reseaux, actif)
        return actif
    if any(r[1] for r in reseaux):
        _proteger_env()
    erreurs = []
    for ssid, mdp, cache in reseaux:
        ok, msg = wifi.connect_to_network(ssid, mdp, cache)
        if ok:
            if mdp and not cache and _profil_nm(ssid):         # profil gardé par NetworkManager : le mot de passe n'a plus besoin d'être dans le .env
                cle = "auto_wifi_password" if ssid == str(_reglage("auto_wifi_ssid") or "").strip() else "auto_wifi_secours_password"
                if _reglage("auto_wifi_oublier_mdp") and _oublier_mot_de_passe(cle):    # sur demande seulement (GSC_AUTO_WIFI_OUBLIER_MDP=true)
                    _log(tf("automation.py:log:wifi_mdp_oublie", ssid))
                else:
                    _log(tf("automation.py:log:wifi_profil", ssid))
            return ssid
        erreurs.append(f"{ssid} : {str(msg).replace(mdp, '***') if mdp else msg}")   # le journal ne reçoit jamais un mot de passe
    raise RuntimeError(" | ".join(erreurs))


def _tor_actif() -> bool:
    return subprocess.run(["systemctl", "is-active", "tor"], capture_output=True, text=True, timeout=5).stdout.strip() == "active"


def _preparer_tor() -> None:
    """Prépare le système pour Tor comme le bouton « environnement Tor » du panneau (scripts/prepare_tor_env.py, root via sudo -n) :
    installe tor s'il manque, crée /var/log/tor, /run/tor, /var/lib/tor avec le bon propriétaire (sinon systemd échoue en 226/NAMESPACE),
    corrige les HiddenServiceDir, vérifie torrc, active et redémarre tor.service. Erreur claire si le script manque ou échoue."""
    script = Path(__file__).resolve().parent / "scripts" / "prepare_tor_env.py"
    if not script.is_file():
        raise RuntimeError(tf("automation.py:err:tor_script", script))
    r = importlib.import_module(f"{PKG}.widgets.control_panel.nginx_shared").run_privileged([sys.executable, str(script)], timeout=900)
    sortie = re.sub(r"\x1b\[[0-9;]*m", "", (r.stdout or "") + (r.stderr or ""))
    for ligne in [x for x in sortie.splitlines() if x.strip()][-15:]:
        _log("  " + ligne)
    if r.returncode != 0:
        raise RuntimeError(tf("automation.py:err:tor_prepare", (sortie.strip().splitlines() or [f"code {r.returncode}"])[-1][-200:]))


def demarrer_tor(attente: int = 90) -> str:
    """Prépare le système pour Tor puis démarre le démon Tor (root : sudo -n sans mot de passe, jamais de fenêtre pkexec) et attend qu'il marche VRAIMENT :
    port SOCKS ouvert, puis sortie confirmée par le réseau Tor ; renvoie l'adresse de sortie (« $N »)."""
    if not _tor_actif():
        if subprocess.run(["sudo", "-n", "true"], capture_output=True, timeout=10).returncode != 0:
            raise RuntimeError(tf("automation.py:err:tor_sudo"))   # automatisation : personne pour valider pkexec, échec net plutôt que 120 s d'attente
        _preparer_tor()                                            # seulement si Tor ne tourne pas : jamais de redémarrage à chaque passage de la chaîne
        if not _tor_actif():
            r = importlib.import_module(f"{PKG}.widgets.control_panel.nginx_shared").run_privileged(["systemctl", "start", "tor"], timeout=60)
            if r.returncode != 0:
                raise RuntimeError((r.stderr or r.stdout or "").strip()[-200:])
    fin = time.time() + max(1, int(attente))                       # le délai d'attente ne court qu'après la préparation (installation éventuelle)
    while time.time() < fin:
        if _joignable("127.0.0.1:9050"):
            try:
                out = subprocess.run(["curl", "-s", "-m", "15", "--socks5-hostname", "127.0.0.1:9050", "https://check.torproject.org/api/ip"],
                                     capture_output=True, text=True, timeout=20).stdout
                if json.loads(out).get("IsTor"):
                    return str(json.loads(out).get("IP", ""))
            except (ValueError, AttributeError, subprocess.SubprocessError):
                signaler_erreur()
        time.sleep(3)
    raise RuntimeError(tf("automation.py:err:tor", attente))


# ── Actions de démarrage : le SEUL catalogue proposé par l'éditeur no-code (catalogue()) ─────────────────
# Chacune est sans fenêtre ni question (personne devant l'écran), attend la fin réelle du travail et lève une erreur claire si
# elle échoue : l'étape est alors retentée puis journalisée, la chaîne continue.
_DJ = ("widgets.control_panel.django_commands", "DjangoCommandsMixin")
_SERVICES = {"runserver": (_SRV, "_start_devserver"), "gunicorn": (_SRV, "_start_gunicorn"), "uvicorn": (_SRV, "_start_uvicorn"),
             "postgresql": (("widgets.control_panel.postgres", "PostgresMixin"), "_run_pg_rundb"),
             "redis": (("widgets.control_panel.redis_service", "RedisServiceMixin"), "_run_redis_start"),
             "coturn": (("widgets.control_panel.coturn_service", "CoturnServiceMixin"), "_run_coturn_start"),
             "nfs_server": (("widgets.control_panel.nfs_server", "NfsServerMixin"), "_run_nfs_server_start"),
             "nginx": (("widgets.control_panel.nginx_ssh", "NginxSshMixin"), "_run_nginx_start")}
_IA = ("widgets.control_panel.ai_services", "AiServicesMixin")
# Serveurs de modèles : nom du process -> (clés de la configuration : binaire, modèle, hôte, port ; port par défaut ; page qui répond 200 quand le modèle est prêt, ou "")
_MODELES = {"llama": ("llama_server_path", "llama_model_path", "llama_host", "llama_port", "8080", "/health"),
            "whisper": ("whisper_server_path", "whisper_model_path", "whisper_host", "whisper_port", "8081", ""),
            "crispasr_tts": ("crispasr_server_path", "crispasr_model_path", "crispasr_host", "crispasr_port", "8082", "")}


def _django(args: list, applications: str = "", migration: str = "", attente: int = 300) -> str:
    """`manage.py <args> [applications] [migration]` du projet ouvert, sans question ; renvoie la dernière ligne de sortie, erreur si code != 0."""
    mp = call_method(_APP, *_DJ, "_manage_path", {})
    if not mp:
        raise RuntimeError(tf("automation.py:err:no_project"))
    apps, migration = str(applications).split(), str(migration).strip()
    if migration and len(apps) != 1:
        raise RuntimeError(tf("automation.py:err:migration_app"))
    if args[0] == "migrate" and len(apps) > 1:           # `migrate` n'accepte qu'UNE application : une commande par application
        runs = [args + [a] for a in apps]
    else:
        runs = [args + apps + ([migration] if migration else [])]
    env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1", "DJANGO_COLORS": "nocolor"}
    fin, derniere = time.time() + max(1, int(attente)), ""
    for run in runs:
        r = subprocess.run([sys.executable, str(mp), *run], cwd=str(Path(mp).parent), env=env, capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, timeout=max(1, fin - time.time()))
        lignes = [x for x in (r.stdout or "").splitlines() if x.strip()]
        for x in lignes[-20:]:
            _log("  " + x)
        if r.returncode != 0:
            raise RuntimeError(f"{' '.join(run)} : " + ((r.stderr or r.stdout or "").strip()[-300:] or f"code {r.returncode}"))
        derniere = lignes[-1] if lignes else derniere
    return derniere


def appliquer_migrations(applications: str = "", migration: str = "", attente: int = 600) -> str:
    """Applique les migrations du projet (migrate) ; applications vides = toutes ; une migration seulement avec UNE application."""
    return _django(["migrate", "--noinput"], applications, migration, attente)


def creer_migrations(applications: str = "", attente: int = 300) -> str:
    """Crée les migrations manquantes (makemigrations) ; applications vides = toutes."""
    return _django(["makemigrations", "--noinput"], applications, "", attente)


def collecter_statiques(attente: int = 600) -> str:
    """Rassemble les fichiers statiques (collectstatic) au démarrage."""
    return _django(["collectstatic", "--noinput"], attente=attente)


def creer_table_cache(attente: int = 120) -> str:
    """Crée la table du cache en base (createcachetable)."""
    return _django(["createcachetable"], attente=attente)


def purger_sessions(attente: int = 120) -> str:
    """Supprime les sessions expirées (clearsessions)."""
    return _django(["clearsessions"], attente=attente)


def verifier_projet(attente: int = 120) -> str:
    """Vérifie le projet Django (check) : une erreur de configuration fait échouer l'étape."""
    return _django(["check"], attente=attente)


def _demarrer(base: str, attente: int) -> bool:
    """Lance le service `base` comme son bouton du Control Panel, puis attend qu'il tourne vraiment ; déjà actif = rien à faire (False)."""
    svc = _instance(_APP, *_SVC)
    if svc._service_alive(base):
        _log(tf("automation.py:log:deja_actif", base))
        return False
    (mod, cls), meth = _SERVICES[base]
    call_method(_APP, mod, cls, meth, {})
    fin = time.time() + max(1, int(attente))
    while not svc._service_alive(base):
        if time.time() >= fin:
            raise RuntimeError(tf("automation.py:err:service", base, attente))
        time.sleep(1)
    return True


_PORT_SERVEUR = {"runserver": "dev_port", "gunicorn": "gunicorn_port", "uvicorn": "uvicorn_port"}
_NAV_OUVERT: set = set()   # serveurs dont le navigateur a déjà été ouvert pendant cette session : une chaîne répétée ne reprend jamais l'écran


def _ouvrir_navigateur(base: str, attente: int) -> None:
    """Quand le serveur web `base` répond : navigateur intégré affiché sur lui, puis plein écran (celui du navigateur).
    Une erreur ici ne touche pas au serveur déjà lancé : l'étape échoue seulement (journalisée, retentée)."""
    if base in _NAV_OUVERT:
        return
    session = call_method(_APP, *_SRV, "_get_or_create_session", {})
    fin, port = time.time() + max(5, int(attente)), None
    while True:
        port = getattr(session, _PORT_SERVEUR[base], None)
        if isinstance(port, int) and _repond(port):
            break
        if time.time() >= fin:
            raise RuntimeError(tf("automation.py:err:navigateur", base, attente))
        time.sleep(1)
    _sur_gtk(lambda: _APP.open_url_in_browser_fullscreen(f"http://127.0.0.1:{port}/"))
    _NAV_OUVERT.add(base)


def demarrer_dev_server(attente: int = 30, ouvrir_navigateur: bool = False) -> bool:
    """Démarre le Dev Server (runserver) du projet ouvert s'il ne tourne pas."""
    demarre = _demarrer("runserver", attente)
    if ouvrir_navigateur:
        _ouvrir_navigateur("runserver", attente)
    return demarre


def demarrer_gunicorn(attente: int = 30, ouvrir_navigateur: bool = False) -> bool:
    """Démarre Gunicorn (serveur de production WSGI) du projet ouvert s'il ne tourne pas."""
    demarre = _demarrer("gunicorn", attente)
    if ouvrir_navigateur:
        _ouvrir_navigateur("gunicorn", attente)
    return demarre


def demarrer_uvicorn(attente: int = 30, ouvrir_navigateur: bool = False) -> bool:
    """Démarre Uvicorn (serveur ASGI) du projet ouvert s'il ne tourne pas."""
    demarre = _demarrer("uvicorn", attente)
    if ouvrir_navigateur:
        _ouvrir_navigateur("uvicorn", attente)
    return demarre


def demarrer_postgresql(attente: int = 120) -> bool:
    """Démarre PostgreSQL avec les réglages du Control Panel s'il ne tourne pas."""
    return _demarrer("postgresql", attente)


def demarrer_redis(attente: int = 30) -> bool:
    """Démarre Redis avec les réglages du Control Panel s'il ne tourne pas."""
    return _demarrer("redis", attente)


def demarrer_coturn(attente: int = 30) -> bool:
    """Démarre Coturn (serveur TURN) avec les réglages du Control Panel s'il ne tourne pas."""
    return _demarrer("coturn", attente)


def demarrer_serveur_nfs(attente: int = 30) -> bool:
    """Démarre le serveur NFS avec les réglages du Control Panel s'il ne tourne pas."""
    return _demarrer("nfs_server", attente)


def demarrer_nginx(attente: int = 30) -> bool:
    """Démarre Nginx (load balancer : configuration régénérée et validée par `nginx -t` avant le démarrage) s'il ne tourne pas."""
    return _demarrer("nginx", attente)


def _pret_http(url: str, delai: int = 3) -> bool:
    """La page répond-elle 200 ? Contrairement à _repond, un 503 (« modèle en cours de chargement ») n'est PAS une réponse prête."""
    try:
        with _OPENER.open(url, timeout=delai) as rep:
            return rep.status == 200
    except Exception:
        return False


def _exiger_sudo() -> None:
    """Les serveurs de modèles se lancent via `sudo` : en automatisation personne ne valide la fenêtre pkexec, donc sudo sans mot de passe ou échec net."""
    if subprocess.run(["sudo", "-n", "true"], capture_output=True, timeout=10).returncode != 0:
        raise RuntimeError(tf("automation.py:err:ia_sudo"))


def _demarrer_modele(nom: str, attente: int) -> bool:
    """Lance le serveur de modèle `nom` comme son dialogue du Control Panel (binaire, modèle, hôte, port de la configuration), puis attend qu'il soit
    VRAIMENT prêt : process vivant et port ouvert (Llama : /health à 200, donc modèle chargé). Déjà lancé = on attend seulement qu'il soit prêt."""
    ia = _instance(_APP, *_IA)
    cle_bin, cle_mod, cle_hote, cle_port, port0, sonde = _MODELES[nom]
    cfg = ia.get_config()
    deja = ia._ai_service_alive(nom, str(cfg.get(cle_port) or port0))   # le serveur du port de la configuration (d'autres, sur d'autres ports, ne comptent pas)
    if deja:
        _log(tf("automation.py:log:deja_actif", nom))
    else:
        binaire, modele = str(cfg.get(cle_bin) or ""), str(cfg.get(cle_mod) or "")
        executable = bool(binaire) and bool(shutil.which(binaire) or (Path(binaire).is_file() and os.access(binaire, os.X_OK)))
        if not executable:
            raise RuntimeError(tf("automation.py:err:ia_binaire", nom, binaire or "-"))
        from .model_rotation import resoudre
        modele = resoudre("crispasr" if nom == "crispasr_tts" else nom, modele)
        if not (modele and Path(modele).is_file()):
            raise RuntimeError(tf("automation.py:err:ia_modele", nom, modele or "-"))
        _exiger_sudo()
        hote, port = str(cfg.get(cle_hote) or "127.0.0.1"), str(cfg.get(cle_port) or port0)
        if nom == "llama":
            call_method(_APP, *_IA, "_start_llama_sudo", {"server_path": binaire, "model_path": modele, "port": port})
        elif nom == "whisper":
            call_method(_APP, *_IA, "_start_whisper_sudo", {"server_path": binaire, "model_path": modele, "host": hote, "port": port})
        else:
            call_method(_APP, *_IA, "_start_crispasr_sudo", {
                "server_path": binaire, "model_path": modele, "codec_path": str(cfg.get("crispasr_codec_model_path") or ""),
                "voice_dir": str(cfg.get("crispasr_voice_dir") or ""), "backend": str(cfg.get("crispasr_backend") or "kokoro"),
                "voice": str(cfg.get("crispasr_voice") or ""), "host": hote, "port": port})
    hote, port = str(cfg.get(cle_hote) or ""), str(cfg.get(cle_port) or port0)   # relus APRÈS le lancement : un port occupé bascule sur un port libre voisin (réglage mis à jour)
    cible = hote if hote and ":" not in hote and hote != "0.0.0.0" else "127.0.0.1"
    fin = time.time() + max(1, int(attente))
    while True:
        if ia._ai_service_alive(nom, port) and (_pret_http(f"http://{cible}:{port}{sonde}") if sonde else _joignable(f"{cible}:{port}")):
            return not deja
        if time.time() >= fin:
            raise RuntimeError(tf("automation.py:err:ia_attente", nom, f"{cible}:{port}", attente))
        time.sleep(2)


def demarrer_llama(attente: int = 300) -> bool:
    """Démarre le serveur Llama (llama-server) avec le binaire, le modèle, l'hôte et le port de la configuration, et attend que le modèle soit chargé."""
    return _demarrer_modele("llama", attente)


def demarrer_whisper(attente: int = 120) -> bool:
    """Démarre le serveur Whisper (whisper-server, reconnaissance vocale) avec les réglages de la configuration et attend que son port réponde."""
    return _demarrer_modele("whisper", attente)


def demarrer_crispasr(attente: int = 180) -> bool:
    """Démarre le serveur CrispASR (synthèse vocale) avec les réglages de la configuration (moteur, voix, port) et attend que son port réponde."""
    return _demarrer_modele("crispasr_tts", attente)


def attendre(secondes: int = 10) -> bool:
    """Fait une pause (laisser un service finir de démarrer avant l'étape suivante)."""
    time.sleep(max(0, min(3600, int(secondes))))
    return True


def attendre_port(adresse: str = "127.0.0.1:5432", attente: int = 60) -> bool:
    """Attend qu'un service réponde sur « adresse:port » (base de données, cache…) ; erreur si rien après `attente` s."""
    fin = time.time() + max(1, int(attente))
    while not _joignable(str(adresse)):
        if time.time() >= fin:
            raise RuntimeError(tf("automation.py:err:port", adresse, attente))
        time.sleep(2)
    return True


# Ordre d'affichage : réseau, préparation du système, sécurité (SSL, Tor, pare-feu), base de données et projet Django, services, contrôles, IA.
# Rien d'autre n'est proposé. Les actions « système », « sécurité » et « contrôles » vivent dans automation_serveur.py (même format).
_DEMARRAGE = (("reseau", ("connecter_wifi", "attendre_reseau", "attendre_port", "attendre")),
              ("systeme", ("mettre_a_jour_systeme", "installer_paquets", "synchroniser_horloge", "creer_swap", "regler_limites_fichiers",
                           "regler_parametres_noyau", "nettoyer_journaux", "activer_service", "redemarrer_service")),
              ("securite", ("generer_cles_ssl", "verifier_certificat_ssl", "renouveler_certificat_letsencrypt", "preparer_environnement_tor",
                            "activer_pare_feu", "ouvrir_ports_pare_feu", "activer_fail2ban", "autoriser_selinux_reseau", "recharger_nginx")),
              ("django", ("verifier_projet", "creer_dossiers_serveur", "installer_dependances_projet", "creer_migrations", "verifier_migrations_en_attente",
                          "sauvegarder_base_django", "appliquer_migrations", "collecter_statiques", "compiler_traductions", "creer_table_cache",
                          "purger_sessions", "verifier_deploiement_django")),
              ("services", ("demarrer_postgresql", "demarrer_redis", "demarrer_dev_server", "demarrer_gunicorn", "demarrer_uvicorn", "demarrer_uvicorn_tor",
                            "demarrer_nginx", "demarrer_coturn", "demarrer_serveur_nfs", "demarrer_tor", "redemarrer_dev_server", "arreter_dev_server")),
              ("controles", ("verifier_espace_disque", "verifier_memoire_libre", "verifier_ports_libres", "verifier_url")),
              ("ia", ("demarrer_llama", "demarrer_whisper", "demarrer_crispasr")))


def _fonctions_actions() -> dict:
    """{nom: (module, définition ast)} des fonctions publiques de tous les modules d'actions de démarrage."""
    out = {}
    for mod in MODULES_ACTIONS:
        f = Path(__file__).resolve().parent / f"{mod}.py"
        if f.is_file():
            out.update({n.name: (mod, n) for n in ast.parse(f.read_text(encoding="utf-8")).body if isinstance(n, ast.FunctionDef)})
    return out


def catalogue() -> list[dict]:
    """Les actions de démarrage proposées par l'éditeur (fonctions des modules d'actions, groupées) — pas les boutons ni les fonctions du paquet."""
    fns = _fonctions_actions()
    return [{**_entry(fns[n][0], None, fns[n][1]), "groupe": g} for g, noms in _DEMARRAGE for n in noms if n in fns]


def _log(msg: str) -> None:
    global_log(msg)
    try:
        lp = log_path()
        lp.parent.mkdir(parents=True, exist_ok=True)
        if lp.exists() and lp.stat().st_size > 1_000_000:
            lp.replace(lp.with_suffix(".log.1"))
        with journal_fichier.ouvrir(lp) as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n")
    except OSError:
        signaler_erreur()


_thread, _wake = None, threading.Event()
_ETAT, _GEN = [0.0, 0], [0]      # [dernier signe de vie de la chaîne, écart max toléré en s (0 = rien d'attendu)] ; numéro du thread en charge


class _Remplace(BaseException):
    """Levée dans le thread d'une chaîne remplacée (voir _surveiller_chaine) : il s'arrête, sans rien relancer."""


def _verifier_en_charge() -> None:
    """Le thread courant est-il encore celui de la chaîne ? Sinon il lève _Remplace (jamais deux chaînes qui lancent des étapes)."""
    gen = getattr(threading.current_thread(), "_gen", None)
    if gen is not None and gen != _GEN[0]:
        raise _Remplace()


def _interrompre(th) -> bool:
    """Demande à Python de lever _Remplace dans `th` : effectif à sa prochaine instruction Python (un appel bloquant côté C se termine d'abord).
    Complète l'arrêt coopératif de _verifier_en_charge. Sans effet (False) si impossible."""
    try:
        import ctypes
        return ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(th.ident), ctypes.py_object(_Remplace)) == 1
    except Exception:
        return False


def chaine_path() -> Path:
    """Fichier fixe (comme battement_path) : « <date du dernier signe de vie> <écart max toléré> » ; lu par scripts/garde_gscode.sh en dernier recours."""
    return Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp") / "gscode.chaine"


def _etat_chaine(limite: int) -> None:
    """La chaîne dit qu'elle vit et dans combien de secondes, au plus, elle redonnera signe de vie (0 = plus rien d'attendu)."""
    _ETAT[0], _ETAT[1] = time.time(), max(0, int(limite))
    try:
        chaine_path().write_text(f"{int(_ETAT[0])} {_ETAT[1]}", encoding="utf-8")
    except OSError:
        signaler_erreur()


def _run_once(app, log) -> None:
    try:
        mount_env_volumes(read_env_overrides(), 0)         # disques du .env d'abord (sans attente : le démarrage a déjà attendu)
        ns: dict = {}
        exec(compile(script_path().read_text(encoding="utf-8"), str(script_path()), "exec"), ns)
        bad = ns["run"](app, log)
        log(tf("automation.py:log:done_bad", len(bad), ', '.join(bad)) if bad else tf("automation.py:log:done_ok"))
    except Exception as e:                              # script illisible : journalisé, le prochain passage réessaie
        log(tf("automation.py:log:214:12", type(e).__name__, e))


def _loop(app, log, gen: int = 0) -> None:
    try:
        _boucle(app, log, gen)
    except _Remplace:                                   # chaîne remplacée : sortie silencieuse, la nouvelle est déjà en charge
        journaliser_erreur()


def _boucle(app, log, gen: int) -> None:
    while gen == _GEN[0]:                               # un thread remplacé (chaîne bloquée, voir _surveiller_chaine) sort au passage suivant
        _wake.clear()
        _etat_chaine(300)
        _run_once(app, log)
        d = load()
        if not (d["enabled"] and d["interval"] > 0):    # relance périodique : le serveur se reconfigure seul, sans personne
            if gen == _GEN[0]:
                _etat_chaine(0)
            return
        if gen == _GEN[0]:
            _etat_chaine(d["interval"] * 60 + 300)
        _wake.wait(d["interval"] * 60)
        if not load()["enabled"]:
            if gen == _GEN[0]:
                _etat_chaine(0)
            return


def start(app, log=_log) -> bool:
    """Lance (ou relance immédiatement) le script dans un thread dédié ; avec un intervalle, il boucle tant qu'il est activé."""
    global _thread, _APP
    _APP = app
    if not script_path().exists():
        return False
    if _thread is not None and _thread.is_alive():
        _wake.set()
        return True
    _GEN[0] += 1
    _thread = threading.Thread(target=_loop, args=(app, log, _GEN[0]), daemon=True)
    _thread._gen = _GEN[0]                              # lu par _verifier_en_charge
    _thread.start()
    return True


def _surveiller_chaine() -> None:
    """Chaîne morte (thread disparu) ou sans signe de vie au-delà de l'écart toléré : nouveau thread, l'ancien (daemon) sort s'il se réveille.
    Appelée par le battement (thread GTK) : rapide, jamais d'exception. Au plus une relance par 5 min."""
    global _thread
    debut, limite = _ETAT
    if limite <= 0 or _APP is None:
        return
    vivant = _thread is not None and _thread.is_alive()
    ecart = time.time() - debut
    if vivant and ecart <= limite:
        return
    _log(tf("automation.py:log:chaine_bloquee", int(ecart)) if vivant else tf("automation.py:log:chaine_morte"))
    ancien, _thread = _thread, None                     # start() crée un nouveau thread (nouveau numéro : l'ancien ne lancera plus d'étape)
    _etat_chaine(300)                                   # laisse 5 min au nouveau thread avant tout nouveau constat
    if not start(_APP):
        _etat_chaine(0)
    if ancien is not None and vivant:
        _interrompre(ancien)                            # et on lui demande de s'arrêter tout de suite, sans attendre son réveil


def _intervalle_env() -> int:
    """Minutes entre deux passages d'après GSC_AUTO_INTERVALLE (5 si illisible), bornées à 1..1440."""
    try:
        minutes = int(_reglage("auto_intervalle"))
    except (TypeError, ValueError):
        minutes = 5
    return min(1440, max(1, minutes))


def plan_absence() -> tuple[list[dict], int]:
    """Chaîne recommandée pour laisser le logiciel seul, d'après le .env : (étapes, minutes entre deux passages).
    Wi-Fi (si GSC_AUTO_WIFI_SSID), attente du réseau, Tor (GSC_AUTO_TOR), Dev Server (GSC_AUTO_DEV_SERVER) ; aucun identifiant dans les étapes."""
    noms = (["connecter_wifi"] if _reseaux_wifi() else []) + ["attendre_reseau"] \
        + (["demarrer_tor"] if _reglage("auto_tor") else []) + (["redemarrer_dev_server"] if _reglage("auto_dev_server") else [])
    fns = {n.name: n for n in ast.parse(Path(__file__).read_text(encoding="utf-8")).body if isinstance(n, ast.FunctionDef)}
    steps = [{"mod": "automation", "cls": None, "name": n, "args": {}, "params": _entry("automation", None, fns[n])["params"]} for n in noms]
    return steps, _intervalle_env()


def appliquer_mode_absence(forcer: bool = False) -> bool:
    """Enregistre la chaîne du mode absence ; sans `forcer`, jamais par-dessus une chaîne déjà enregistrée. True si elle a été écrite."""
    if steps_path().exists() and not forcer:
        return False
    steps, minutes = plan_absence()
    save(True, steps, minutes, auto=True)
    return True


def battement_path() -> Path:
    """Fichier fixe (indépendant du dossier de travail) dont la date prouve que l'interface répond ; lu par scripts/garde_gscode.sh."""
    return Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp") / "gscode.battement"


def _battre() -> bool:
    try:
        battement_path().write_text(str(int(time.time())), encoding="utf-8")
    except OSError:
        signaler_erreur()
    try:
        _surveiller_chaine()
    except Exception:
        signaler_erreur()
    return True                                         # True : le minuteur GLib continue


def _demarrer_battement() -> None:
    try:
        from gi.repository import GLib
        _battre()
        GLib.timeout_add_seconds(30, _battre)           # sur la boucle GTK : une interface gelée cesse de battre
    except Exception:
        journaliser_erreur()


def demarrer_cluster_dns_dhcp(app) -> bool:
    """Démarre le DNS + DHCP du cluster (panneau de contrôle) s'il est configuré et déjà confirmé ; jamais d'exception.
    Appelée sur le thread GTK : la méthode lance elle-même son thread de travail."""
    fn = getattr(getattr(app, "control_panel", None), "demarrer_dns_dhcp_cluster", None)
    if not callable(fn):
        return False
    try:
        fn()
        return True
    except Exception as e:
        _log(tf("ui.001", type(e).__name__, e))
        return False


def startup(app) -> None:
    _demarrer_battement()
    demarrer_cluster_dns_dhcp(app)
    d = load()
    if not d["steps"] and _reglage("auto_absence") and appliquer_mode_absence():   # GSC_AUTO_ABSENCE=true : un PC neuf se règle seul depuis le .env
        d = load()
    if d["enabled"] and d["steps"]:
        start(app)
