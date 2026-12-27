"""git_support — commandes Git du Control Panel (module pur : ni GTK, ni import du projet).

Partagé par widgets/control_panel/git_commands.py. Table des commandes (SPEC), construction des arguments (build), environnement qui
évite tout blocage ou échec évitable (env) et petit cache JSON des dernières saisies par projet.
Principe : rien ne bloque et rien n'échoue pour une raison propre à l'environnement — pas d'invite sans terminal (identifiants et phrase
secrète SSH demandés par une fenêtre : scripts/git_askpass.py), pas d'éditeur ni de pager, pas de « dubious ownership » sur un disque monté,
pas d'« upstream » manquant, pas de « divergent branches », pas d'identité absente. Ce que git refuse pour une raison de dépôt (conflit,
rien à valider) est affiché tel quel, avec les boutons pour en sortir (abort / continue)."""
from .erreurs import signaler_erreur
from urllib.parse import urlsplit
import threading
import getpass
import json
import os
import shlex
import shutil
import socket
import re
import subprocess
try:
    from . import arret
except ImportError:
    import arret
import sys
from pathlib import Path

from .i18n import tf

_ASKPASS = Path(__file__).resolve().parent / "scripts" / "git_askpass.py"


def _askpass_launcher():
    """Chemin à donner à GIT_ASKPASS / SSH_ASKPASS. git et ssh lancent le programme tel quel (pas de shell) : le script seul s'exécute avec
    `/usr/bin/env python3`, qui peut être un autre Python que celui de l'appli (venv sans GTK). Un lanceur de 2 lignes force le Python de
    l'appli (sys.executable). Rangé dans le dossier de travail (work_subdir("temp"), comme les autres écritures) ; si ce volume refuse
    l'exécution (média monté noexec, FAT32 sans droits Unix), repli sur ~/.cache/gscode, puis sur le script directement."""
    txt = f"#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(_ASKPASS))} \"$@\"\n"
    dossiers = []
    try:
        from .config import work_subdir
        dossiers.append(work_subdir("temp"))
    except Exception:
        signaler_erreur()
    dossiers.append(Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "gscode")
    for d in dossiers:
        try:
            d.mkdir(parents=True, exist_ok=True)
            f = d / "git_askpass.sh"
            if not f.is_file() or f.read_text(encoding="utf-8") != txt:
                f.write_text(txt, encoding="utf-8")
            f.chmod(0o755)
            if os.access(f, os.X_OK):
                return f
        except OSError:
            signaler_erreur()
    return _ASKPASS

# clé : (arguments de `git`, saisie, mini, maxi) — saisie : "" aucune ; "text" texte libre ajouté tel quel ; "words" des mots ajoutés à la fin
# (maxi 0 = sans limite ; les comptes ne sont contrôlés que sans option, une saisie avec option part telle quelle à git).
_PULL = ["pull", "--no-rebase", "--no-edit", "--autostash"]
SPEC = {
    "status": (["status", "-sb"], "", 0, 0), "log": (["log", "--oneline", "--graph", "--decorate", "-n", "30"], "", 0, 0),
    "diff": (["diff"], "", 0, 0), "diff_staged": (["diff", "--staged"], "", 0, 0), "show": (["show", "--stat"], "", 0, 0),
    "branches": (["branch", "-a", "-vv"], "", 0, 0), "remotes": (["remote", "-v"], "", 0, 0), "stashes": (["stash", "list"], "", 0, 0),
    "tags": (["tag", "-n"], "", 0, 0), "config_list": (["config", "--list", "--show-origin"], "", 0, 0),
    "reflog": (["reflog", "-n", "30"], "", 0, 0), "blame": (["blame"], "words", 1, 1), "grep": (["grep", "-n", "-I", "-e"], "text", 1, 1),
    "show_commit": (["show"], "words", 1, 1),
    "add_all": (["add", "-A"], "", 0, 0), "commit": (["commit", "-m"], "text", 1, 1), "commit_all": (["commit", "-m"], "text", 1, 1),
    "commit_amend": (["commit", "--amend", "--no-edit"], "", 0, 0), "unstage": (["restore", "--staged"], "words", 1, 0),
    "restore": (["restore"], "words", 1, 0), "reset": (["reset"], "words", 1, 1), "reset_hard": (["reset", "--hard"], "", 0, 0),
    "clean": (["clean", "-fd"], "", 0, 0), "stash": (["stash", "push", "-u"], "", 0, 0), "stash_pop": (["stash", "pop"], "", 0, 0),
    "stash_drop": (["stash", "drop"], "", 0, 0),
    "switch": (["switch"], "words", 1, 1), "branch_new": (["switch", "-c"], "words", 1, 1), "branch_rename": (["branch", "-m"], "words", 2, 2),
    "branch_delete": (["branch", "-d"], "words", 1, 1), "branch_force_delete": (["branch", "-D"], "words", 1, 1),
    "merge": (["merge", "--no-edit"], "words", 1, 0), "merge_squash": (["merge", "--squash"], "words", 1, 0), "merge_abort": (["merge", "--abort"], "", 0, 0),
    "rebase": (["rebase"], "words", 1, 1), "rebase_abort": (["rebase", "--abort"], "", 0, 0), "rebase_continue": (["rebase", "--continue"], "", 0, 0),
    "tag_new": (["tag"], "words", 1, 1), "tag_delete": (["tag", "-d"], "words", 1, 1), "cherry_pick": (["cherry-pick"], "words", 1, 0),
    "revert": (["revert", "--no-edit"], "words", 1, 1),
    "clone": (["clone"], "words", 1, 2), "init": (["init"], "", 0, 0), "remote_add": (["remote", "add"], "words", 2, 2),
    "remote_url": (["remote", "set-url"], "words", 2, 2), "remote_remove": (["remote", "remove"], "words", 1, 1),
    "fetch": (["fetch", "--all", "--prune"], "", 0, 0), "pull": (_PULL, "", 0, 0), "pull_rebase": (["pull", "--rebase", "--autostash"], "", 0, 0),
    "pull_from": (_PULL, "words", 1, 2), "push": (["push"], "", 0, 0), "push_upstream": (["push", "-u", "origin", "HEAD"], "", 0, 0),
    "push_force": (["push", "--force-with-lease"], "", 0, 0), "push_tags": (["push", "--tags"], "", 0, 0), "push_to": (["push"], "words", 1, 2),
    "config_set": (["config", "--global"], "words", 2, 0), "submodule_update": (["submodule", "update", "--init", "--recursive"], "", 0, 0),
    "gc": (["gc"], "", 0, 0),
}
PRE = {"commit_all": [["add", "-A"]]}  # commandes lancées avant (même enchaînement, arrêt à la première qui échoue)
DESTRUCTIVE = {"reset_hard", "clean", "push_force", "stash_drop"}  # sans saisie : une confirmation avant ; avec saisie, le texte du dialogue prévient
INIT_FIRST = {"add_all", "commit", "commit_all", "remote_add", "push_to"}  # dossier sans dépôt : `git init` d'abord, au lieu d'un refus


def build(key, text="", projects=None):
    """([commande, ...] chacune = arguments de git, dossier imposé ou None). ValueError si la saisie est vide ou n'a pas le bon nombre de mots
    (sans option). clone : « url [nom] » -> `git clone url nom` dans `projects` ; push_to : « url [branche] » (HEAD par défaut) ;
    config_set : « clé valeur… » (valeur = tout le reste). Une saisie avec option (tiret) part telle quelle : à l'utilisateur de la maîtriser."""
    args, need, mini, maxi = SPEC[key]
    steps = [list(a) for a in PRE.get(key, [])]
    text = (text or "").strip()
    if not need:
        return steps + [list(args)], None
    if not text:
        raise ValueError("vide")
    if need == "text":
        return steps + [list(args) + [text]], None
    try:
        words = shlex.split(text)
    except ValueError:  # guillemet non fermé : les mots tels quels
        words = text.split()
    opts = any(w.startswith("-") for w in words)
    if not words or (not opts and (len(words) < mini or (maxi and len(words) > maxi and key != "config_set"))):
        raise ValueError("mots")
    if key == "config_set":
        return steps + [list(args) + [words[0], " ".join(words[1:])]], None
    if key == "clone":
        if opts:
            return steps + [["clone"] + words], projects
        name = words[1] if len(words) > 1 else re.sub(r"\.git$", "", words[0].rstrip("/").replace(":", "/").split("/")[-1])
        if not re.fullmatch(r"[\w.@+-]+", name) or name in (".", ".."):
            raise ValueError("mots")
        return steps + [["clone", words[0], name]], projects
    if key == "push_to" and not opts and len(words) == 1:
        words.append("HEAD")
    return steps + [list(args) + words], None


def _cfg(git, cwd, key):
    try:
        r = subprocess.run([git, "config", "--get", key], cwd=cwd, capture_output=True, text=True, timeout=5)
        return r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


CRED_MODES = ("auto", "libsecret", "cache", "store")   # réglage git_credential_storage (page de configuration / .env GSC_GIT_CREDENTIAL_STORAGE)
_LIBSECRET: dict = {}


def _libsecret_helper(git="git"):
    """Chemin du programme git-credential-libsecret (trousseau du bureau : GNOME Keyring, KWallet…), \"\" s'il n'est pas installé."""
    if "p" in _LIBSECRET:
        return _LIBSECRET["p"]
    dirs = []
    try:
        dirs.append(subprocess.run([git, "--exec-path"], capture_output=True, text=True, timeout=5).stdout.strip())
    except (OSError, subprocess.SubprocessError):
        signaler_erreur()
    dirs += ["/usr/lib/git-core", "/usr/libexec/git-core", "/usr/lib/git", "/usr/share/doc/git/contrib/credential/libsecret"]
    cands = [shutil.which("git-credential-libsecret")] + [os.path.join(d, "git-credential-libsecret") for d in dirs if d]
    _LIBSECRET["p"] = next((c for c in cands if c and os.path.isfile(c) and os.access(c, os.X_OK)), "")
    return _LIBSECRET["p"]


def _home() -> Path:
    """Dossier personnel de l'utilisateur de la session graphique (jamais /root sous sudo/pkexec)."""
    try:
        import pwd
        u = os.environ.get("SUDO_USER") or os.environ.get("PKEXEC_UID")
        if u and os.geteuid() == 0:
            return Path((pwd.getpwuid(int(u)) if u.isdigit() else pwd.getpwnam(u)).pw_dir)
    except (ImportError, KeyError, ValueError, OSError):
        signaler_erreur()
    return Path.home()


def _conf_dir() -> Path:
    """Dossier conf/ du DOSSIER DE TRAVAIL (config.work_subdir, point de passage unique des écritures du logiciel). Repli sur
    ~/.config/gscode seulement si le module de configuration est inutilisable (tests sans GTK)."""
    try:
        from .config import work_subdir
        d = work_subdir("conf")
    except Exception:
        signaler_erreur()
        d = Path(os.environ.get("XDG_CONFIG_HOME") or _home() / ".config") / "gscode"
    try:   # `git credential-store` NE CRÉE PAS le dossier : sans lui, « unable to get credential storage lock : No such file or directory »
        d.mkdir(parents=True, exist_ok=True)   # et le jeton n'est jamais enregistré (identifiants redemandés à chaque push)
    except OSError:
        signaler_erreur()
    return d


def credentials_file() -> Path:
    """Fichier des identifiants Git (jetons) : <dossier de travail>/conf/git-credentials, comme toutes les écritures du logiciel (droits 600
    là où le système de fichiers les gère). Le jeton saisi une fois est retrouvé à chaque démarrage tant que le dossier de travail est le même.
    Anciens emplacements (~/.config/gscode/git-credentials, <racine>/conf/git-credentials) : repris tels quels, une fois."""
    f = _conf_dir() / "git-credentials"
    if not f.exists():
        try:
            from .config import GS_ROOT_DIR
            anciens = [Path(os.environ.get("XDG_CONFIG_HOME") or _home() / ".config") / "gscode" / "git-credentials",
                       Path(GS_ROOT_DIR) / "conf" / "git-credentials"]
            old = next((o for o in anciens if o != f and o.is_file()), None)
            if old:
                f.write_text(old.read_text(encoding="utf-8"), encoding="utf-8")
                f.chmod(0o600)
        except Exception:
            signaler_erreur()
    return f


def _persist_helper():
    """Assistant PERSISTANT : `store --file=<credentials_file()>`. git efface lui-même l'entrée dès que le serveur refuse le jeton
    (révoqué, expiré) : conservé donc tant qu'il est valide, redemandé sinon."""
    return "store --file=" + shlex.quote(str(credentials_file()))


def credential_helpers(mode="auto", git="git"):
    """Assistants d'identifiants (`credential.helper`), dans l'ordre. auto : fichier persistant d'abord, puis le trousseau du bureau s'il
    existe (hors live) ; libsecret : trousseau puis fichier ; cache : mémoire 24 h (choix explicite) ; store : ~/.git-credentials EN CLAIR
    (choix explicite). Jamais la seule mémoire par défaut : un trousseau verrouillé faisait retaper l'identifiant à chaque redémarrage."""
    mode = mode if mode in CRED_MODES else "auto"
    if mode == "store":
        return ["store"]
    if mode == "cache":
        return ["cache --timeout=86400"]
    from .gy_machine import is_live_system
    ls = "" if mode == "auto" and is_live_system() else _libsecret_helper(git)
    return ([_persist_helper(), ls] if mode == "auto" else [ls, _persist_helper()]) if ls else [_persist_helper()]


# ── Connexion par jeton, une fois pour toutes (comme GitHub Desktop) ─────────────────────────────────
def is_local_host(host):
    """Vrai pour un serveur Git du réseau local (localhost, adresse privée ou de bouclage, .local/.lan/.home) : ces serveurs parlent HTTP\n    (serveur Git local de git_server.py), pas HTTPS. Le port éventuel est ignoré."""
    import ipaddress
    h = (host or "").strip().lower().rsplit(":", 1)[0] if re.search(r":\d+$", (host or "").strip()) else (host or "").strip().lower()
    if h in ("localhost", "::1") or h.endswith((".local", ".lan", ".home", ".internal")):
        return True
    try:
        a = ipaddress.ip_address(h)
        return a.is_private or a.is_loopback or a.is_link_local
    except ValueError:
        return False


def scheme_for(host):
    return "http" if is_local_host(host) else "https"


def _entries():
    f = credentials_file()
    try:
        return [l.strip() for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    except OSError:
        return []


def _write_entries(lines):
    f = credentials_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)   # 600 dès la création : le jeton n'est jamais lisible par un autre
    with os.fdopen(fd, "w", encoding="utf-8") as h:
        h.write("".join(l + "\n" for l in lines))
    os.replace(tmp, f)


def list_logins():
    """[(hôte, utilisateur)] des connexions enregistrées (jamais le jeton)."""
    from urllib.parse import urlsplit, unquote
    out = []
    for l in _entries():
        try:
            u = urlsplit(l)
            out.append((u.hostname or "", unquote(u.username or "")))
        except ValueError:
            continue
    return out


def save_token(host, user, token):
    """Enregistre (ou remplace) le jeton de `host` pour `user` : toutes les commandes git (Control Panel, terminal, clonage, Deeper) le
    reprennent sans rien redemander. ValueError si un champ est vide ou contient un caractère interdit."""
    from urllib.parse import quote
    host, user, token = (host or "").strip().lower(), (user or "").strip(), (token or "").strip()
    if not (re.fullmatch(r"[a-z0-9.-]+(:\d+)?", host) and user and token and not re.search(r"\s", token)):
        raise ValueError("connexion")
    keep = [l for l in _entries() if (h := next(iter(re.findall(r"@([^/]+)$", l)), "")) != host]
    _write_entries(keep + [f"{scheme_for(host)}://{quote(user, safe='')}:{quote(token, safe='')}@{host}"])
    return credentials_file()


def token_for(host):
    """(utilisateur, jeton) enregistrés pour `host` (même fichier que les commandes git), ou None."""
    from urllib.parse import urlsplit, unquote
    host = (host or "").strip().lower()
    for l in _entries():
        try:
            u = urlsplit(l)
        except ValueError:
            continue
        if u.netloc.rpartition("@")[2].lower() == host and u.password:
            return unquote(u.username or ""), unquote(u.password)
    return None


def account_repos(host="github.com", api=None, timeout=20, max_pages=50):
    """([{name, full, url, private}], erreur) : les dépôts du compte connecté sur `host`, lus avec le jeton enregistré UNE fois
    (aucune autre saisie). GitHub (api.github.com ou <hôte>/api/v3 pour Enterprise) et GitLab (<hôte>/api/v4). Pages de 100, sans plafond
    utile (max_pages = garde-fou). erreur : \"\" si tout va bien, sinon \"nologin\" (aucun jeton), \"auth\" (jeton refusé/expiré),
    \"network\", \"unsupported\" (serveur sans cette liste), \"other\" ; les dépôts déjà lus sont rendus malgré l'erreur. `api` : base d'URL
    de remplacement (tests)."""
    import urllib.request, urllib.error
    host = (host or "").strip().lower()
    cred = token_for(host)
    if not cred:
        return [], "nologin"
    token = cred[1]
    gitlab = "gitlab" in host
    if gitlab:
        base = api or f"{scheme_for(host)}://{host}/api/v4"
        head = {"PRIVATE-TOKEN": token}
        page_url = lambda n: f"{base}/projects?membership=true&per_page=100&order_by=last_activity_at&page={n}"
    else:
        base = api or ("https://api.github.com" if host == "github.com" else f"{scheme_for(host)}://{host}/api/v3")
        head = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        page_url = lambda n: f"{base}/user/repos?per_page=100&sort=updated&affiliation=owner,collaborator,organization_member&page={n}"
    head["User-Agent"] = "gscode"
    out = []
    for n in range(1, max_pages + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(page_url(n), headers=head), timeout=timeout) as r:
                page = json.loads(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            return out, "auth" if e.code in (401, 403) else "unsupported" if e.code == 404 else "other"
        except (urllib.error.URLError, OSError, TimeoutError):
            return out, "network"
        except ValueError:
            return out, "other"
        if not isinstance(page, list):
            return out, "other"
        for d in page:
            try:
                if gitlab:
                    out.append({"name": d["path"], "full": d["path_with_namespace"], "url": d["http_url_to_repo"], "private": d.get("visibility") != "public"})
                else:
                    out.append({"name": d["name"], "full": d["full_name"], "url": d["clone_url"], "private": bool(d.get("private"))})
            except (KeyError, TypeError):
                continue
        if len(page) < 100:
            break
    return out, ""


KINDS = ("github", "gitlab", "gitea")   # serveurs dont l'API sait créer un dépôt (Gitea : Forgejo, Gogs, Codeberg)


def host_kind(host):
    """Type de serveur déduit du nom d'hôte, comme account_repos : gitlab (gitlab.com et GitLab auto-hébergé), gitea (Gitea, Forgejo, Gogs,
    Codeberg), sinon github (github.com et GitHub Enterprise). Un serveur au nom neutre se choisit à la main (create_repo, `kind`)."""
    h = (host or "").strip().lower()
    if "gitlab" in h:
        return "gitlab"
    if h == "codeberg.org" or any(k in h for k in ("gitea", "forgejo", "gogs")):
        return "gitea"
    return "github"


def create_repo(host, name, private=True, description="", kind="auto", api=None, timeout=30):
    """({url, ssh, web, kind}, erreur) : crée le dépôt VIDE `name` dans le compte connecté sur `host`, avec le jeton enregistré une fois
    (aucune autre saisie). GitHub (api.github.com ou <hôte>/api/v3 pour Enterprise), GitLab (<hôte>/api/v4), Gitea/Forgejo (<hôte>/api/v1).
    kind : "auto" (déduit de l'hôte, voir host_kind) ou l'un de KINDS. erreur : "" si tout va bien, sinon "host" / "name" (saisie refusée
    avant tout envoi), "nologin" (aucun jeton), "auth" (jeton refusé, expiré ou sans droit de création), "exists" (nom déjà pris),
    "network", "unsupported" (serveur sans cette API ou mauvais type), "other". `api` : base d'URL de remplacement (tests)."""
    import urllib.request, urllib.error
    host, name = (host or "").strip().lower(), (name or "").strip()
    if not re.fullmatch(r"[a-z0-9.-]+(:\d+)?", host):
        return None, "host"
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", name) or name in (".", "..") or name.endswith(".git"):
        return None, "name"
    cred = token_for(host)
    if not cred:
        return None, "nologin"
    token, desc = cred[1], (description or "").strip()
    kind = kind if kind in KINDS else host_kind(host)
    if kind == "gitlab":
        url, head = f"{api or f'{scheme_for(host)}://{host}/api/v4'}/projects", {"PRIVATE-TOKEN": token}
        body = {"name": name, "path": name, "visibility": "private" if private else "public", "description": desc}
    elif kind == "gitea":
        url, head = f"{api or f'{scheme_for(host)}://{host}/api/v1'}/user/repos", {"Authorization": f"token {token}"}
        body = {"name": name, "private": bool(private), "description": desc}
    else:
        base = api or ("https://api.github.com" if host == "github.com" else f"{scheme_for(host)}://{host}/api/v3")
        url = f"{base}/user/repos"
        head = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        body = {"name": name, "private": bool(private), "description": desc}
    head.update({"Content-Type": "application/json", "User-Agent": "gscode"})
    try:
        req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=head, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        try:
            msg = e.read().decode("utf-8", "replace").lower()
        except OSError:
            msg = ""
        if e.code in (401, 403):
            return None, "auth"
        if e.code == 404:
            return None, "unsupported"
        if e.code in (400, 409, 422) and any(k in msg for k in ("already", "exist", "taken")):
            return None, "exists"
        return None, "other"
    except (urllib.error.URLError, OSError, TimeoutError):
        return None, "network"
    except ValueError:
        return None, "other"
    try:
        if kind == "gitlab":
            return {"url": d["http_url_to_repo"], "ssh": d.get("ssh_url_to_repo", ""), "web": d.get("web_url", ""), "kind": kind}, ""
        return {"url": d["clone_url"], "ssh": d.get("ssh_url", ""), "web": d.get("html_url", ""), "kind": kind}, ""
    except (KeyError, TypeError):
        return None, "other"


# Jamais dans le premier commit automatique : secrets et fichiers reconstructibles.
_HORS_PREMIER_COMMIT = (".env", ".env.*", "!.env.example", "*.pem", "*.key", "id_rsa*", "id_ed25519*", ".venv/", "venv/",
                        "node_modules/", "__pycache__/")


def _exclure_prives(git, cwd):
    """Écrit les exclusions dans .git/info/exclude (local, jamais envoyé) : secrets et chemins de serena_excludes.txt.
    Les « Commit » suivants les écartent aussi."""
    from .serveur_fichiers import lire_exclusions
    fichier = Path(cwd) / run(git, cwd, ["rev-parse", "--git-path", "info/exclude"])[1].strip()
    fichier.parent.mkdir(parents=True, exist_ok=True)
    ancien = fichier.read_text(encoding="utf-8", errors="surrogateescape") if fichier.is_file() else ""
    lignes = [*_HORS_PREMIER_COMMIT, *("/" + re.sub(r"([*?\[\\])", r"\\\1", c) for c in sorted(lire_exclusions(cwd)))]
    fichier.write_text(ancien.rstrip("\n") + "\n" + "\n".join(lignes) + "\n", encoding="utf-8", errors="surrogateescape")


def attach_remote(git, cwd, url, log=lambda _l: None, name="origin"):
    """Relie le dossier au dépôt distant `url` : `git init` si ce n'est pas encore un dépôt, remote `name` ajouté (ou son adresse remplacée s'il
    existe déjà), puis envoi de la branche courante (`push -u`). Sans aucun commit, le contenu du projet est d'abord committé (hors fichiers privés). Rend (code, sortie, envoyé) ; `log(ligne)` reçoit
    chaque commande et sa sortie. Un dossier vide est relié mais rien n'est envoyé : code 0, envoyé False."""
    def step(args, timeout=120):
        log("▶ " + shlex.join(["git", *args]))
        code, out = run(git, cwd, args, timeout=timeout)
        if out.strip():
            log(out.rstrip())
        return code, out
    if not in_repo(cwd):
        code, out = step(["init"])
        if code:
            return code, out, False
    existe = name in run(git, cwd, ["remote"])[1].split()
    code, out = step(["remote", "set-url" if existe else "add", name, url])
    if code:
        return code, out, False
    if run(git, cwd, ["rev-parse", "--verify", "-q", "HEAD"])[0] != 0:
        try:
            _exclure_prives(git, cwd)
        except OSError as exc:      # exclusions illisibles : rien ne part
            log(str(exc))
            return 1, str(exc), False
        code, out = step(["add", "-A", "--", "."], timeout=600)
        if code:
            return code, out, False
        if run(git, cwd, ["diff", "--cached", "--quiet"])[0] == 0:
            return 0, "", False
        code, out = step(["commit", "-m", "Premier envoi"], timeout=600)
        if code:
            return code, out, False
    code, out = step(["push", "-u", name, "HEAD"], timeout=600)
    return code, out, code == 0


def publier(git, cwd, host, name, private=True, description="", log=lambda _l: None, api=None):
    """Crée le dépôt distant et y relie le projet (create_repo puis attach_remote), sans interface. Rend (clé, adresse web, détail).
    clé : "lie" (le projet a déjà un « origin » : rien n'est créé ni remplacé), "err_…" (voir create_repo), "err_liaison"
    (créé mais non relié), "ok_envoye" ou "ok_relie"."""
    if in_repo(cwd) and "origin" in run(git, cwd, ["remote"])[1].split():
        return "lie", "", ""
    info, err = create_repo(host, name, private, description, "auto", api)
    if err:
        return "err_" + err, "", ""
    web = info["web"] or info["url"]
    code, sortie, envoye = attach_remote(git, cwd, info["url"], log)
    if code:
        return "err_liaison", web, next((l for l in sortie.splitlines() if l.strip()), "")
    return ("ok_envoye" if envoye else "ok_relie"), web, ""


def depot_distant(url):
    """(hôte, "propriétaire/nom") d'une adresse de dépôt (https://, ssh:// ou git@hôte:chemin), ou None."""
    from urllib.parse import urlsplit
    url = (url or "").strip()
    if "://" in url:
        try:
            u = urlsplit(url)
            hote, chemin = u.netloc.rpartition("@")[2] if u.scheme.startswith("http") else (u.hostname or ""), u.path
        except ValueError:
            return None
    else:
        m = re.fullmatch(r"(?:[^@/]+@)?([^/:]+):(.+)", url)
        if not m:
            return None
        hote, chemin = m.groups()
    chemin = chemin.strip("/").removesuffix(".git")
    return (hote.lower(), chemin) if hote and "/" in chemin else None


def creer_fork(host, chemin, api=None, timeout=30, nom=""):
    """({url, ssh, web}, erreur) : fork de `chemin` dans le compte connecté sur `host` ; erreur comme create_repo."""
    import urllib.request, urllib.error
    from urllib.parse import quote
    cred = token_for(host)
    if not cred:
        return None, "nologin"
    kind, token = host_kind(host), cred[1]
    if kind == "gitlab":
        url, head = f"{api or f'{scheme_for(host)}://{host}/api/v4'}/projects/{quote(chemin, safe='')}/fork", {"PRIVATE-TOKEN": token}
    elif kind == "gitea":
        url, head = f"{api or f'{scheme_for(host)}://{host}/api/v1'}/repos/{quote(chemin)}/forks", {"Authorization": f"token {token}"}
    else:
        base = api or ("https://api.github.com" if host == "github.com" else f"{scheme_for(host)}://{host}/api/v3")
        url, head = f"{base}/repos/{quote(chemin)}/forks", {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    head.update({"Content-Type": "application/json", "User-Agent": "gscode"})
    corps = {} if not nom else {"name": nom, "path": nom} if kind == "gitlab" else {"name": nom}
    try:
        req = urllib.request.Request(url, data=json.dumps(corps).encode("utf-8"), headers=head, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
        if kind == "gitlab":
            return {"url": d["http_url_to_repo"], "ssh": d.get("ssh_url_to_repo", ""), "web": d.get("web_url", "")}, ""
        return {"url": d["clone_url"], "ssh": d.get("ssh_url", ""), "web": d.get("html_url", "")}, ""
    except urllib.error.HTTPError as e:
        return None, {401: "auth", 403: "auth", 404: "unsupported", 409: "exists"}.get(e.code, "other")
    except (urllib.error.URLError, OSError):
        return None, "network"
    except (ValueError, KeyError, TypeError):
        return None, "other"


def cloner_depuis_url(git, url, projets, nom="", env_=None):
    """Clone complet dans <projets>/<nom>, sans rien écraser. Rend (clé, dossier, détail) ; clé : "ok", "invalide", "existe" ou "echec"."""
    import shutil, subprocess, tempfile
    url = (url or "").strip()
    source = depot_distant(url)
    if not source or "::" in url or url.startswith("-") or any(c.isspace() for c in url) or (
            "://" in url and url.split("://", 1)[0].lower() not in ("https", "http", "ssh")):
        return "invalide", "", ""
    nom = (nom or "").strip() or source[1].rsplit("/", 1)[-1]
    if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]{0,99}", nom) or nom.endswith(".git"):
        return "invalide", "", ""
    cible = os.path.join(str(projets), nom)
    if os.path.lexists(cible):
        return "existe", "", ""
    tmp = tempfile.mkdtemp(prefix=".clone-", dir=str(projets))
    try:
        r = arret.run([git, "clone", "--", url, os.path.join(tmp, "d")], capture_output=True, text=True, errors="replace",
                           env=env_ or clone_env(git, ask=False), stdin=subprocess.DEVNULL, timeout=600)
        if r.returncode or os.path.lexists(cible):
            return "echec", "", r.stderr.strip()[-600:]
        os.rename(os.path.join(tmp, "d"), cible)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return "ok", cible, ""


def forker_depuis_url(git, url, projets, hote, nom="", prive=True, log=lambda _l: None, api=None, attente=3, essais=5):
    """Dépôt d'un autre → mon compte, pour commencer à travailler : clone dans <projets>/<nom>, crée le mien sur `hote`
    (vrai fork si même hébergeur, sinon dépôt neuf), origin = le mien, upstream = la source, puis envoi.
    Rend (clé, dossier, adresse web). clé : "url", "nom", "existe", "clone", "err_…", "sans_envoi" ou "ok".
    Jamais d'écrasement ; si le dépôt n'a pas pu être créé, le clone est retiré pour pouvoir recommencer."""
    import shutil, time
    url, hote = (url or "").strip(), (hote or "").strip().lower()
    source = depot_distant(url)
    # https, ssh ou git@hôte:chemin seulement : ni chemin local, ni « ext:: » qui lancerait une commande
    if not source or "::" in url or url.startswith("-") or any(c.isspace() for c in url) or (
            "://" in url and url.split("://", 1)[0].lower() not in ("https", "http", "ssh")):
        return "url", "", ""
    nom = (nom or "").strip() or source[1].rsplit("/", 1)[-1]
    if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]{0,99}", nom) or nom.endswith(".git"):
        return "nom", "", ""
    cible = Path(projets) / nom
    if cible.exists():
        return "existe", str(cible), ""
    Path(projets).mkdir(parents=True, exist_ok=True)

    def etape(cwd, args):
        log("▶ " + shlex.join(["git", *args]))
        code, sortie = run(git, cwd, args, timeout=1800, ok=(), quiet=True)
        if sortie.strip():
            log(sortie.rstrip())
        return code

    def retirer():
        shutil.rmtree(cible, ignore_errors=True)

    if etape(str(projets), ["clone", "--origin", "upstream", "--", url, str(cible)]):
        retirer()
        return "clone", "", ""
    meme = source[0] == hote
    info, err = creer_fork(hote, source[1], api=api, nom=nom) if meme else create_repo(hote, nom, prive, api=api)
    if err:
        retirer()
        return "err_" + err, "", ""
    adresse = info["url"] if url.startswith("http") else info.get("ssh") or info["url"]
    web = info.get("web") or info["url"]
    cwd = str(cible)
    if etape(cwd, ["remote", "add", "origin", adresse]) or etape(cwd, ["config", "remote.pushDefault", "origin"]):
        return "sans_envoi", cwd, web
    envois = [["push", "-u", "origin", "HEAD"]]
    if not meme:        # dépôt neuf : les autres branches et les étiquettes suivent
        refs = [f"refs/remotes/{b}:refs/heads/{b.split('/', 1)[1]}" for b in branches(git, cwd)[1]
                if b.startswith("upstream/") and b != "upstream/HEAD"]
        envois += [["push", "origin", *refs]] if refs else []
        envois.append(["push", "origin", "--tags"])
    for args in envois:
        for n in range(essais):     # un fork se prépare en tâche de fond chez l'hébergeur
            if not etape(cwd, args):
                break
            if n + 1 == essais:
                return "sans_envoi", cwd, web
            time.sleep(attente)
    return "ok", cwd, web


def remove_login(host):
    host = (host or "").strip().lower()
    _write_entries([l for l in _entries() if next(iter(re.findall(r"@([^/]+)$", l)), "") != host])


def ensure_global_helper(git="git"):
    """Déclare le fichier de jetons dans ~/.gitconfig (une seule fois) : le `git push` tapé dans le terminal intégré, le clonage et les
    scripts le reprennent aussi, sans passer par le Control Panel. True si déjà présent ou ajouté."""
    h = _persist_helper()
    try:
        r = subprocess.run([git, "config", "--global", "--get-all", "credential.helper"], capture_output=True, text=True, timeout=5,
                           env={**os.environ, "HOME": str(_home())})
        for vieux in r.stdout.splitlines():   # fichier de jetons d'un ancien emplacement (~/.config/gscode, autre dossier de travail) : retiré,
            if vieux != h and vieux.startswith("store --file=") and vieux.rstrip("'").endswith("git-credentials"):   # sinon git signale un verrou introuvable
                subprocess.run([git, "config", "--global", "--fixed-value", "--unset-all", "credential.helper", vieux], capture_output=True,
                               timeout=5, env={**os.environ, "HOME": str(_home())})
        if h in r.stdout.splitlines():
            return True
        return subprocess.run([git, "config", "--global", "--add", "credential.helper", h], capture_output=True, timeout=5,
                              env={**os.environ, "HOME": str(_home())}).returncode == 0
    except (OSError, subprocess.SubprocessError):
        signaler_erreur()
        return False


# Reconnaissance des échecs réseau/authentification de git → clé i18n d'une ligne d'aide (widgets/control_panel/git_commands.py:hint:<clé>).
_DIAG = (
    ("no_gui", r"could not read (username|password)|terminal prompts disabled"),
    ("auth", r"authentication failed|invalid username or password|returned error: (401|403)|http (401|403)|permission to .+ denied to|support for password authentication was removed"),
    ("noremote", r"does not appear to be a git repository|no such remote|no configured push destination"),
    ("network", r"could not resolve host|timed out|operation too slow|failed to connect|unable to access|connection (refused|reset)|network is unreachable|early eof|rpc failed"),
    ("ssh", r"permission denied \(publickey|host key verification failed|no matching host key|could not read from remote repository"),
    ("notfound", r"repository not found|repository .* not found|project you were looking for could not be found|returned error: 404"),
    ("protected", r"protected branch|gh006|pre-receive hook declined|you are not allowed to push"),
    ("rejected", r"non-fast-forward|fetch first|updates were rejected|failed to push some refs"),
    ("nocommit", r"src refspec .* does not match any|no commits yet"),
)


def diagnostic(texte):
    """Clé de l'aide à afficher pour la sortie d'erreur d'une commande git, ou None si rien de reconnu."""
    low = (texte or "").lower()
    for cle, rx in _DIAG:
        if re.search(rx, low):
            return cle
    return None


def env(git="git", cwd=None, cred_mode=None):
    """Variables d'environnement des commandes (ajoutées à celles du processus). Les réglages passent par GIT_CONFIG_* : niveau « ligne de
    commande » de git (seul niveau lu pour safe.directory, et sans toucher aux fichiers de configuration de l'utilisateur)."""
    e = {"GIT_PAGER": "cat", "GIT_EDITOR": "true", "GIT_SEQUENCE_EDITOR": "true", "GIT_MERGE_AUTOEDIT": "no"}
    if cred_mode is None:
        try:
            from .config import DEFAULT_CONFIG
            cred_mode = DEFAULT_CONFIG.get("git_credential_storage", "auto")
        except Exception:
            cred_mode = "auto"
    cfg = [("credential.helper", h) for h in credential_helpers(cred_mode, git)]  # un seul envoi de jeton : trousseau du bureau ou fichier persistant
    cfg += [           ("http.lowSpeedLimit", "1000"), ("http.lowSpeedTime", "60"),  # liaison GitHub/GitLab figée : échec au bout de 60 s, au lieu d'attendre sans fin
           ("push.autoSetupRemote", "true"),  # `push` sur une branche neuve : suit origin au lieu d'échouer
           ("pull.rebase", "false"),  # pas d'erreur « divergent branches »
           ("safe.directory", "*"),  # disque monté / dossier d'un autre propriétaire : pas de « dubious ownership »
           ("init.defaultBranch", "main"), ("advice.detachedHead", "false")]
    for i, (k, v) in enumerate(cfg):
        e[f"GIT_CONFIG_KEY_{i}"], e[f"GIT_CONFIG_VALUE_{i}"] = k, v
    e["GIT_CONFIG_COUNT"] = str(len(cfg))
    have_gui = bool(os.environ.get("WAYLAND_DISPLAY"))
    if have_gui and _ASKPASS.is_file():  # identifiants / phrase secrète : une fenêtre, jamais d'invite sur un terminal absent
        lanceur = str(_askpass_launcher())
        if not os.environ.get("GIT_ASKPASS"):
            e["GIT_ASKPASS"] = lanceur
        if not os.environ.get("SSH_ASKPASS"):
            e["SSH_ASKPASS"], e["SSH_ASKPASS_REQUIRE"] = lanceur, "force"
    else:
        e["GIT_TERMINAL_PROMPT"] = "0"
    if not os.environ.get("GIT_SSH_COMMAND") and not _cfg(git, cwd, "core.sshCommand"):  # nouvelle machine acceptée, clé changée refusée
        e["GIT_SSH_COMMAND"] = "ssh -o StrictHostKeyChecking=accept-new -o AddKeysToAgent=yes"  # phrase secrète SSH saisie une seule fois (agent)
    user = getpass.getuser()
    if not _cfg(git, cwd, "user.name") and not os.environ.get("GIT_AUTHOR_NAME"):  # identité absente : commit/stash/merge échoueraient
        e["GIT_AUTHOR_NAME"] = e["GIT_COMMITTER_NAME"] = user
    if not _cfg(git, cwd, "user.email") and not os.environ.get("GIT_AUTHOR_EMAIL"):
        e["GIT_AUTHOR_EMAIL"] = e["GIT_COMMITTER_EMAIL"] = f"{user}@{socket.gethostname() or 'localhost'}"
    return e


def clone_env(git="git", ask=True):
    """Environnement complet (os.environ + env()) pour un clonage lancé hors Control Panel (dialogue « Cloner », page GitHub).
    ask=True (réglage git_clone_ask_credentials) : identifiants demandés par une fenêtre (dépôt privé / saisie erronée) ;
    ask=False : aucune invite, git échoue tout de suite avec son message."""
    e = {**os.environ, **env(git)}
    if not ask:
        for k in ("GIT_ASKPASS", "SSH_ASKPASS", "SSH_ASKPASS_REQUIRE"):
            e.pop(k, None)
        e["GIT_TERMINAL_PROMPT"] = "0"
    return e


def in_repo(path):
    """Vrai si `path` ou l'un de ses parents contient .git (dossier, ou fichier d'un worktree/sous-module) : un projet peut être un sous-dossier d'un dépôt."""
    p = os.path.abspath(path)
    while True:
        if os.path.exists(os.path.join(p, ".git")):
            return True
        parent = os.path.dirname(p)
        if parent == p:
            return False
        p = parent


# ── Vue « Modifications » façon GitHub Desktop : état, diff, historique, commit (logique pure, sans GTK) ─────────────────────────
def run(git, cwd, args, timeout=120, ok=(0,), quiet=False):
    """(code, sortie texte) d'une commande git dans `cwd`, avec l'environnement de env() (identifiants, pas d'éditeur ni de pager).
    Jamais d'exception : (-1, message) si git est absent, introuvable ou trop lent. quiet : aucune fenêtre d'identifiants (tâche de fond)."""
    try:
        e = {**os.environ, **env(git, cwd)}
        if quiet:
            for k in ("GIT_ASKPASS", "SSH_ASKPASS", "SSH_ASKPASS_REQUIRE"):
                e.pop(k, None)
            e["GIT_TERMINAL_PROMPT"] = "0"
        r = arret.run([git, *args], cwd=cwd, capture_output=True, timeout=timeout, env=e)
        return r.returncode, (r.stdout + (b"" if r.returncode in ok else r.stderr)).decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError) as e:
        return -1, str(e)


_KIND = {"?": "added", "A": "added", "D": "deleted", "R": "renamed", "C": "added", "M": "modified", "T": "modified", "U": "conflict"}


def commande(cwd, key, text="", extra=(), git="git", quiet=False):
    """Commande du panneau de contrôle (SPEC), exécutée en attendant la fin : (code, sortie réelle façon terminal).
    Même construction et même environnement que les boutons Git ; `git init` d'abord pour les commandes de INIT_FIRST.
    `extra` s'ajoute à la dernière commande."""
    steps, _ = build(key, text)
    if key in INIT_FIRST and not in_repo(cwd):
        steps.insert(0, ["init"])
    if key in ("add_all", "commit", "commit_all"):
        from . import maj_auto
        maj_auto.preparer(cwd)   # projet Serena : .use/maj_auto existe avant le commit
    steps[-1] += list(extra)
    code, lignes = 0, []
    for args in steps:
        lignes.append("▶ " + shlex.join(["git", *args]))
        code, sortie = run(git, str(cwd), args, timeout=600, ok=(), quiet=quiet)   # ok=() : stderr gardé même en cas de succès
        if sortie.strip():
            bloc = sortie.rstrip().split("\n")
            if len(bloc) > 60:   # des milliers de lignes d'un coup figent le terminal (GTK) et la page
                bloc = bloc[:30] + [f"… ({len(bloc) - 60} lignes masquées)"] + bloc[-30:]
            lignes += bloc
        if code:
            break
    lignes.append(f"✓ Finished (code {code})")
    return code, "\n".join(lignes)


def fetch_merge(cwd, git="git"):
    """`fetch --all --prune` puis merge de la branche suivie : (code, sortie).
    En cas de conflit, fusion automatique (_fusion_auto) ; les marqueurs de conflit ne sont jamais validés."""
    code, sortie = commande(cwd, "fetch", git=git, quiet=True)
    if code:
        return code, sortie
    deja = _fusion_en_cours(git, cwd)      # fusion commencée à la main : on n'y touche pas
    code, fusion = commande(cwd, "merge", "@{u}", git=git, quiet=True)
    sortie += "\n" + fusion
    if code and not deja and _fusion_en_cours(git, cwd):
        code, auto = _fusion_auto(cwd, git)
        sortie += "\n" + auto
    return code, sortie


def _fusion_en_cours(git, cwd) -> bool:
    return run(git, str(cwd), ["rev-parse", "-q", "--verify", "MERGE_HEAD"], ok=(), quiet=True)[0] == 0


def _fusion_auto(cwd, git="git"):
    """Reprend un merge en conflit sans intervention : (code, message).
    Sur les passages en conflit, la version de cet ordinateur (la mise à jour) l'emporte ; le reste de la version distante est gardé.
    La version distante complète reste dans l'historique (second parent du commit de fusion). Si la fusion ne peut pas aboutir,
    elle est annulée et le dépôt revient à son état d'avant."""
    racine = run(git, str(cwd), ["rev-parse", "--show-toplevel"], quiet=True)[1].strip() or str(cwd)   # chemins relatifs à la racine du dépôt
    g = lambda *a: run(git, racine, list(a), quiet=True)
    noms = lambda *a: [x for x in g(*a, "-z")[1].split("\0") if x]
    conflits = noms("diff", "--name-only", "--diff-filter=U")
    distant = g("rev-parse", "--short", "MERGE_HEAD")[1].strip()
    g("merge", "--abort")
    code, detail = g("merge", "--no-edit", "-X", "ours", "@{u}")
    if code and _fusion_en_cours(git, cwd):        # supprimé d'un côté, modifié de l'autre ; renommages : -X ours ne tranche pas
        for nom in noms("diff", "--name-only", "--diff-filter=U"):
            etapes = {e.split()[2] for e in g("ls-files", "-u", "-z", "--", nom)[1].split("\0") if e}
            if "2" in etapes:       # présent sur l'ordinateur
                g("checkout", "--ours", "--", nom)
                g("add", "--", nom)
            else:
                g("rm", "-q", "-f", "--", nom)
        code, detail = g("commit", "--no-edit")
    if code or _fusion_en_cours(git, cwd):
        g("merge", "--abort")
        return 1, tf("git_support.py:fusion_echec", detail.strip())
    invalides = [n for n in noms("diff", "--name-only", "--diff-filter=AM", "HEAD^1", "HEAD")
                 if n.endswith(".py") and not _compile(Path(racine, n))]
    repris = [n for n in invalides if not g("checkout", "HEAD^1", "--", n)[0]]   # mélange invalide : fichier de l'ordinateur en entier
    if repris and g("commit", "--amend", "--no-edit")[0]:
        repris = []
    fichiers = ", ".join(dict.fromkeys(conflits + repris))
    return 0, tf("git_support.py:fusion_auto", fichiers, distant)


def _compile(chemin: Path) -> bool:
    try:
        compile(chemin.read_bytes(), str(chemin), "exec")
        return True
    except (OSError, SyntaxError, ValueError):
        return False


DELAI_RESEAU = 4      # secondes accordées au test de connexion, résolution du nom comprise


def _adresse(url: str, git: str, cwd) -> tuple | None:
    """(hôte, port) à joindre avant d'envoyer vers `url` ; None : rien à tester (dépôt local, relais SSH)."""
    proxy = next((os.environ[k] for k in ("https_proxy", "HTTPS_PROXY", "ALL_PROXY", "all_proxy", "http_proxy") if os.environ.get(k)), "")
    if url.startswith(("http://", "https://")):
        proxy = run(git, str(cwd), ["config", "--get", "http.proxy"], quiet=True)[1].strip() or proxy
        u = urlsplit(proxy if "://" in proxy else "http://" + proxy) if proxy else urlsplit(url)
        return (u.hostname, u.port or (443 if u.scheme == "https" else 80)) if u.hostname else None
    if url.startswith("git://"):
        return urlsplit(url).hostname, urlsplit(url).port or 9418
    if url.startswith("ssh://"):
        u = urlsplit(url)
        hote, port = u.hostname, u.port
    else:
        m = re.match(r"^(?:[\w.-]+@)?([\w.-]{2,}):(?!//)", url)       # git@hote:chemin
        if not m:
            return None
        hote, port = m[1], None
    try:      # alias, port ou relais déclarés dans ~/.ssh/config
        r = subprocess.run(["ssh", "-G", hote], capture_output=True, text=True, timeout=5)
        conf = dict(x.split(" ", 1) for x in r.stdout.splitlines() if " " in x)
    except (OSError, subprocess.SubprocessError):
        conf = {}
    if conf.get("proxycommand") or conf.get("proxyjump"):
        return None
    return conf.get("hostname", hote), port or int(conf.get("port", 22))


def en_ligne(cwd, git="git") -> bool:
    """Le dépôt distant est-il joignable ? Réponse en quelques secondes, sans lancer de git réseau."""
    url = run(git, str(cwd), ["remote", "get-url", "--push", "origin"], quiet=True)[1].strip()
    if not url:
        noms = run(git, str(cwd), ["remote"], quiet=True)[1].split()
        url = run(git, str(cwd), ["remote", "get-url", "--push", noms[0]], quiet=True)[1].strip() if noms else ""
    cible = _adresse(url, git, cwd) if url else None
    if not cible:
        return True
    ok = []

    def essayer():
        try:
            socket.create_connection(cible, DELAI_RESEAU).close()
            ok.append(True)
        except OSError:
            pass
    fil = threading.Thread(target=essayer, daemon=True)
    fil.start()
    fil.join(DELAI_RESEAU)
    return bool(ok)


def pousser_auto(cwd, git="git"):
    """Push après une mise à jour, sans fenêtre d'identifiants : (code, sortie). Sans dépôt distant : (0, "").
    Branche encore non suivie : `push -u origin HEAD`."""
    if not run(git, str(cwd), ["remote"], quiet=True)[1].strip():
        return 0, ""
    if not en_ligne(cwd, git):      # hors ligne : le commit reste en local, il partira au prochain envoi
        from .i18n import t
        return 0, t("git_support.py:hors_ligne_local")
    suivie = not run(git, str(cwd), ["rev-parse", "--abbrev-ref", "@{u}"], quiet=True)[0]
    return pousser_fusionner(cwd, git, "push" if suivie else "push_upstream")


def pousser_fusionner(cwd, git="git", cle="push"):
    """Push ; refusé parce que le dépôt distant a avancé : fetch, fusion automatique, puis nouveau push."""
    code, sortie = commande(cwd, cle, git=git, quiet=True)
    if not code or run(git, str(cwd), ["fetch", "--quiet"], quiet=True)[0]:
        return code, sortie
    if run(git, str(cwd), ["rev-list", "--count", "HEAD..@{u}"], quiet=True)[1].strip() in ("", "0"):
        return code, sortie      # refus pour une autre raison (droits, hook, branche protégée)
    code, fusion = fetch_merge(cwd, git)
    sortie += "\n" + fusion
    if not code:
        code, envoi = commande(cwd, cle, git=git, quiet=True)
        sortie += "\n" + envoi
    return code, sortie


def parse_status(out):
    """Résultat de `git status --porcelain=v1 -z -b --untracked-files=all` -> {branch, upstream, ahead, behind, unborn, files}.
    files : [{path, orig, x, y, kind}] ; kind : modified | added | deleted | renamed | conflict ; 'untracked' si x == y == '?'."""
    recs, res = [r for r in out.split("\0")], {"branch": "", "upstream": "", "ahead": 0, "behind": 0, "unborn": False, "files": []}
    i = 0
    if recs and recs[0].startswith("## "):
        b = recs[0][3:]
        m = re.match(r"(?:No commits yet on |Initial commit on )(.+)$", b)
        if m:
            res["branch"], res["unborn"] = m.group(1), True
        elif b.startswith("HEAD (no branch)"):
            res["branch"] = "HEAD"
        else:
            m = re.match(r"(.+?)(?:\.\.\.(\S+))?(?: \[(.*)\])?$", b)
            res["branch"], res["upstream"] = m.group(1), m.group(2) or ""
            for n, w in re.findall(r"(ahead|behind) (\d+)", m.group(3) or ""):
                res[n] = int(w)
        i = 1
    while i < len(recs):
        r = recs[i]
        i += 1
        if len(r) < 4:
            continue
        x, y, path, orig = r[0], r[1], r[3:], ""
        if x in "RC" or y in "RC":   # renommage : le nom d'origine est l'enregistrement suivant
            orig = recs[i] if i < len(recs) else ""
            i += 1
        conflict = x == "U" or y == "U" or (x, y) in (("A", "A"), ("D", "D"))
        k = "conflict" if conflict else _KIND.get(x if x not in " ?" else y, "modified")
        res["files"].append({"path": path, "orig": orig, "x": x, "y": y, "kind": k, "untracked": x == "?" and y == "?"})
    return res


def status(git, cwd):
    code, out = run(git, cwd, ["status", "--porcelain=v1", "-z", "-b", "--untracked-files=all"])
    return parse_status(out) if code == 0 else None


def parse_diff(text):
    """Diff unifié -> {binary, hunks:[{header, lines:[(sign, ancien_n, nouveau_n, texte)]}]} ; sign : ' ', '+', '-' ou '\\' (pas de fin de ligne)."""
    res, h, a, b = {"binary": False, "hunks": []}, None, 0, 0
    for l in text.split("\n"):
        m = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", l)
        if m:
            h, a, b = {"header": l, "lines": []}, int(m.group(1)), int(m.group(2))
            res["hunks"].append(h)
        elif h is None:
            if l.startswith("Binary files ") or l.startswith("GIT binary patch"):
                res["binary"] = True
        elif l.startswith("+"):
            h["lines"].append(("+", None, b, l[1:]))
            b += 1
        elif l.startswith("-"):
            h["lines"].append(("-", a, None, l[1:]))
            a += 1
        elif l.startswith("\\"):
            h["lines"].append(("\\", None, None, l[1:].strip()))
        elif l.startswith(" "):
            h["lines"].append((" ", a, b, l[1:]))
            a += 1
            b += 1
    return res


def word_spans(old, new):
    """([(début, fin)] dans old, [(début, fin)] dans new) : les mots qui diffèrent entre deux lignes (surlignage au mot près de GitHub Desktop).
    Rien si les lignes n'ont presque rien en commun (ligne réécrite : tout surligner n'apprend rien)."""
    import difflib
    ta, tb = re.findall(r"\w+|\s+|[^\w\s]", old), re.findall(r"\w+|\s+|[^\w\s]", new)
    sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    if sm.ratio() < 0.4:
        return [], []
    pa, pb, a, b = [0], [0], [], []
    for t in ta: pa.append(pa[-1] + len(t))
    for t in tb: pb.append(pb[-1] + len(t))
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != "equal":
            if i2 > i1: a.append((pa[i1], pa[i2]))
            if j2 > j1: b.append((pb[j1], pb[j2]))
    return a, b


def diff_file(git, cwd, entry, unborn=False):
    """Diff d'un fichier de status() : ce qui changerait dans le prochain commit s'il était coché (travail ET index par rapport à HEAD),
    comme GitHub Desktop. Fichier non suivi : comparé à /dev/null (code 1 = différences, normal)."""
    p = entry["path"]
    if entry.get("untracked"):
        return parse_diff(run(git, cwd, ["diff", "--no-color", "--no-index", "--", os.devnull, p], ok=(0, 1))[1])
    args = ["diff", "--no-color", "-M", "--cached" if unborn else "HEAD", "--", p] + ([entry["orig"]] if entry.get("orig") else [])
    return parse_diff(run(git, cwd, args)[1])


def commit_steps(paths, summary, description="", amend=False, extra=()):
    """Commandes d'un commit des seuls fichiers cochés (GitHub Desktop) : désindexer tout, indexer ces chemins, valider.
    ValueError si résumé vide ou aucun fichier. amend : remplace le dernier commit (message seul accepté sans fichier, comme GitHub Desktop)."""
    summary, paths = (summary or "").strip(), [p for p in dict.fromkeys(paths) if p]
    if not summary or not (paths or amend or extra):
        raise ValueError("commit")
    msg = ["-m", summary] + (["-m", description.strip()] if (description or "").strip() else [])
    return [["reset", "-q"]] + ([["add", "-A", "--", *paths]] if paths else []) + [list(x) for x in extra] + [["commit", *(["--amend"] if amend else []), *msg]]


def changeable(d):
    """{(bloc, ligne)} des lignes « + » et « - » d'un diff de parse_diff : ce qu'on peut cocher une à une."""
    return {(i, j) for i, h in enumerate(d["hunks"]) for j, l in enumerate(h["lines"]) if l[0] in "+-"}


def selection_patch(path, d, sel, new_file=False, executable=False):
    """Patch (pour `git apply --cached --recount`) qui ne contient QUE les lignes cochées de `sel` ({(bloc, ligne)}) : un « + » décoché est
    écarté, un « - » décoché redevient une ligne de contexte (la ligne reste). Bloc sans ligne cochée : écarté. new_file : fichier créé
    (comparé à /dev/null) ; executable : ce fichier créé garde son bit exécutable (mode 100755). Texte vide si rien n'est coché."""
    out, delta = [], 0
    for i, h in enumerate(d["hunks"]):
        m = re.match(r"@@ -(\d+)(?:,\d+)? \+\d+", h["header"])
        old_start, body, old_n, new_n, changed, kept = int(m.group(1)) if m else 1, [], 0, 0, False, False
        for j, (sign, _a, _b, text) in enumerate(h["lines"]):
            if sign == "\\":
                if kept:
                    body.append("\\ " + text)
            elif sign == " ":
                body.append(" " + text); old_n += 1; new_n += 1; kept = True
            elif sign == "-":
                old_n += 1; kept = True
                if (i, j) in sel:
                    body.append("-" + text); changed = True
                else:
                    body.append(" " + text); new_n += 1
            elif (i, j) in sel:
                body.append("+" + text); new_n += 1; changed = kept = True
            else:
                kept = False
        if changed:
            ns = (old_start + delta if old_n else 1) if new_n else 0
            out.append(f"@@ -{old_start},{old_n} +{ns},{new_n} @@")
            out += body
            delta += new_n - old_n
    if not out:
        return ""
    tete = [f"diff --git a/{path} b/{path}", "new file mode 100755"] if new_file and executable else []
    return "\n".join(tete + ["--- /dev/null" if new_file else f"--- a/{path}", f"+++ b/{path}"] + out) + "\n"


def _est_executable(chemin):
    """Fichier ordinaire (pas un lien) dont le bit exécutable est posé."""
    try:
        return os.path.isfile(chemin) and not os.path.islink(chemin) and bool(os.stat(chemin).st_mode & 0o100)
    except OSError:
        return False


def partial_steps(partial, cwd=None):
    """([commande git], [fichier temporaire]) pour les fichiers à lignes choisies : `partial` = [(entrée de status(), diff, {(bloc, ligne)})].
    Chaque commande est un `git apply --cached` ; les fichiers temporaires sont à supprimer avec cleanup() quand les commandes ont fini.
    cwd (racine du dépôt) : un nouveau fichier exécutable garde son bit exécutable dans l'index (mode 100755 dans le patch)."""
    import tempfile
    steps, tmp = [], []
    for e, d, sel in partial:
        neuf = e.get("kind") == "added"
        patch = selection_patch(e["path"], d, sel, neuf, bool(cwd and neuf and _est_executable(os.path.join(cwd, e["path"]))))
        if not patch:
            continue
        fd, name = tempfile.mkstemp(prefix="gscode_lignes_", suffix=".patch")
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as h:
            h.write(patch)
        tmp.append(name)
        steps.append(["apply", "--cached", "--recount", "--whitespace=nowarn", name])
    return steps, tmp


def cleanup(files):
    for f in files or ():
        try:
            os.unlink(f)
        except OSError:
            signaler_erreur()


def stash_list(git, cwd):
    """[{ref, subject}] des remisages (stash@{0} = le plus récent)."""
    code, out = run(git, cwd, ["stash", "list", "--format=%gd%x1f%gs%x1e"])
    if code != 0:
        return []
    return [{"ref": r, "subject": sub} for r, _, sub in (x.strip("\n").partition("\x1f") for x in out.split("\x1e") if x.strip())]


def stash_steps(kind, ref="", msg=""):
    """kind : push (tout, fichiers non suivis compris), pop (restaurer et retirer), drop (supprimer)."""
    if kind == "push":
        return [["stash", "push", "-u"] + (["-m", msg.strip()] if (msg or "").strip() else [])]
    return [["stash", kind, ref]]


def discard_steps(entry):
    """Annule les modifications d'un fichier (suivi : retour à HEAD, index compris ; non suivi : supprimé)."""
    if entry.get("untracked"):
        return [["clean", "-f", "--", entry["path"]]]
    return [["restore", "--source=HEAD", "--staged", "--worktree", "--", entry["path"]] + ([entry["orig"]] if entry.get("orig") else [])]


def history(git, cwd, limit=200):
    """[{sha, short, author, date, subject}] du plus récent au plus ancien (la branche courante)."""
    code, out = run(git, cwd, ["log", f"-n{limit}", "--date=relative", "--format=%H%x1f%h%x1f%an%x1f%ad%x1f%s%x1e"])
    if code != 0:
        return []
    return [dict(zip(("sha", "short", "author", "date", "subject"), r.strip("\n").split("\x1f"))) for r in out.split("\x1e") if r.strip()]


def commit_files(git, cwd, sha):
    """[{path, orig, kind}] des fichiers d'un commit."""
    code, out = run(git, cwd, ["diff-tree", "--no-commit-id", "--name-status", "-r", "-M", "--root", "-z", sha])
    t, res, i = out.split("\0"), [], 0
    while code == 0 and i < len(t) and t[i]:
        st = t[i][0]
        if st in "RC" and i + 2 < len(t):
            res.append({"path": t[i + 2], "orig": t[i + 1], "kind": _KIND.get(st, "modified")})
            i += 3
        elif i + 1 < len(t):
            res.append({"path": t[i + 1], "orig": "", "kind": _KIND.get(st, "modified")})
            i += 2
        else:
            break
    return res


def commit_diff(git, cwd, sha, path):
    return parse_diff(run(git, cwd, ["show", "--no-color", "--format=", "-M", sha, "--", path])[1])


def branches(git, cwd):
    """([locales], [distantes]) ; la branche courante est en tête des locales."""
    cur = run(git, cwd, ["branch", "--show-current"])[1].strip()
    loc = [b for b in run(git, cwd, ["for-each-ref", "--format=%(refname:short)", "refs/heads"])[1].split() if b]
    rem = [b for b in run(git, cwd, ["for-each-ref", "--format=%(refname:short)", "refs/remotes"])[1].split() if b and not b.endswith("/HEAD")]
    return sorted(loc, key=lambda b: (b != cur, b.lower())), rem


def basculer(git, cwd, nom, creer=False):
    """Change de branche, ou en crée une et la publie sur origin : (code, clé d'erreur, sortie).
    Règle commune à la page et à Serena : on ne bascule pas avec des modifications non validées, pour ne pas mêler deux versions.
    Une branche neuve les emporte. clé : "git_branche_invalide", "git_modifie" ou ""."""
    nom = (nom or "").strip()
    if not nom or nom.startswith("-") or run(git, cwd, ["check-ref-format", "--branch", nom])[0]:
        return 1, "git_branche_invalide", ""
    if creer:
        etapes = [["switch", "-c", nom]]
    else:
        locales, distantes = branches(git, cwd)
        if nom not in locales and nom not in {b.split("/", 1)[-1] for b in distantes}:
            return 1, "git_branche_invalide", ""
        if run(git, cwd, ["status", "--porcelain"])[1].strip():
            return 1, "git_modifie", ""
        etapes = [["switch", nom]]
    if (creer and run(git, cwd, ["rev-parse", "--verify", "-q", "HEAD"])[0] == 0
            and "origin" in run(git, cwd, ["remote"])[1].split()):
        etapes.append(["push", "-u", "origin", "HEAD"])
    lignes = []
    for args in etapes:
        lignes.append("▶ " + shlex.join(["git", *args]))
        code, sortie = run(git, cwd, args, timeout=600, ok=(), quiet=True)
        lignes.append(sortie.rstrip())
        if code:
            break
    return code, "", "\n".join(l for l in lignes if l)


def find_repos(root, depth=2):
    """Dépôts git trouvés sous `root` (lui-même compris), jusqu'à `depth` niveaux ; triés par nom."""
    out, root = [], Path(root)
    def walk(d, n):
        if (d / ".git").exists():
            out.append(d)
            return
        if n >= depth:
            return
        try:
            for c in sorted(d.iterdir()):
                if c.is_dir() and not c.name.startswith("."):
                    walk(c, n + 1)
        except OSError:
            signaler_erreur()
    walk(root, 0)
    return out


# ── Cache des dernières saisies (par projet) ───────────────────────────────────────────────────────────
def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def remembered(cache, root, key):
    return str(((cache.get(str(root or "")) or {}).get("last") or {}).get(key, ""))


def remember(cache, path, root, key, text):
    """Retient la saisie (en mémoire puis sur disque, écriture atomique) ; jamais d'exception (volume non monté, lecture seule)."""
    cache.setdefault(str(root or ""), {}).setdefault("last", {})[key] = text
    try:
        tmp = f"{path}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except OSError:
        signaler_erreur()
