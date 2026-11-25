"""docker_support — chemins réels de Docker sur CE système Linux et construction de ses commandes.

Module pur (ni GTK, ni import du projet), partagé par config.DEFAULT_CONFIG (valeurs de départ), la page de
configuration (widgets/settings_dialog.py) et le Control Panel (widgets/control_panel/docker_commands.py).
Les chemins par défaut ne sont qu'un point de départ : un chemin réglé qui n'existe pas est remplacé par celui
détecté (PATH, DOCKER_HOST, DOCKER_CONFIG, Docker rootless/snap/Desktop) ; rien ne suppose qu'ils sont identiques partout."""
import os
import shutil
import subprocess
from pathlib import Path

DEFAULTS = {
    "docker_bin_path": "/usr/bin/docker",
    "docker_socket_path": "/var/run/docker.sock",
    "docker_daemon_json_path": "/etc/docker/daemon.json",
    "docker_client_config_path": "~/.docker/config.json",
}

# Boutons du Control Panel : arguments de `docker` tels quels ; TARGET_COMMANDS : le nom saisi (conteneur/image) est ajouté à la fin.
COMMANDS = {
    "version": ["version"], "info": ["info"], "ps": ["ps"], "ps_all": ["ps", "-a"], "images": ["images"], "df": ["system", "df"],
    "compose_ps": ["compose", "ps"], "compose_up": ["compose", "up", "-d"], "compose_down": ["compose", "down"],
}
TARGET_COMMANDS = {
    "logs": ["logs", "--tail", "200"], "start": ["start"], "stop": ["stop"], "restart": ["restart"], "rm": ["rm"], "pull": ["pull"],
}


def files_dir(cfg=None):
    """Dossier des fichiers Docker (Dockerfile, docker-compose.yml, contexte de build) : par défaut <dossier de travail>/docker,
    réglable dans Configurations (docker_files_dir). Créé au besoin ; None si ni l'un ni l'autre n'est connu."""
    cfg = cfg or {}
    d = str(cfg.get("docker_files_dir") or "").strip()
    if not d:
        wd = str(cfg.get("work_dir") or "").strip()
        if not wd: return None
        d = os.path.join(wd, "docker")
    p = Path(os.path.expanduser(d))
    try: p.mkdir(parents=True, exist_ok=True)
    except OSError: return None
    return p


def data_root(cfg=None):
    """Dossier où le démon doit stocker images et conteneurs (data-root) : docker_data_root, par défaut <dossier de travail>/docker/data.
    Réglage vidé = aucune contrainte (None). Jamais créé ici : le démon (root) le crée lors de l'application."""
    cfg = cfg or {}
    d = cfg.get("docker_data_root")
    if d is None:
        base = files_dir(cfg)
        return str(base / "data") if base else None
    d = str(d).strip()
    return os.path.realpath(os.path.expanduser(d)) if d else None


def client_config_dir(cfg=None):
    """Dossier de la configuration CLIENTE de Docker (config.json : `docker login`, jetons de registre) : <dossier de travail>/docker/config,
    comme toutes les écritures du logiciel (système live : ~/.docker est en mémoire et se vide à l'extinction). Le config.json existant
    (DOCKER_CONFIG ou ~/.docker) y est repris une fois. None si le dossier de travail n'est pas connu ou n'est pas inscriptible."""
    base = files_dir(cfg)
    if not base: return None
    d = base / "config"
    try: d.mkdir(parents=True, exist_ok=True)
    except OSError: return None
    f = d / "config.json"
    if not f.exists():
        conf_dir = os.environ.get("DOCKER_CONFIG")
        for old in ([Path(conf_dir) / "config.json"] if conf_dir else []) + [Path.home() / ".docker" / "config.json"]:
            try:
                if old.is_file() and old != f:
                    f.write_text(old.read_text(encoding="utf-8"), encoding="utf-8")
                    f.chmod(0o600)
                    break
            except OSError: continue
    return d


def daemon_root(cfg):
    """DockerRootDir réel du démon (lecture seule, `docker info`) ; chaîne vide si Docker est absent ou injoignable."""
    built = build(cfg, ["info", "--format", "{{.DockerRootDir}}"])
    if built is None: return ""
    argv, env = built
    if argv[0] == "sudo": argv = ["sudo", "-n"] + argv[1:]  # jamais d'invite sans tty
    try: return subprocess.run(argv, capture_output=True, text=True, timeout=8, env={**os.environ, **env}).stdout.strip()
    except (OSError, subprocess.SubprocessError): return ""


def daemon_json_master(cfg=None):
    """Exemplaire de référence de daemon.json : <dossier de travail>/docker/config/daemon.json (le système live efface /etc à l'extinction).
    None si le dossier de travail n'est pas connu."""
    d = client_config_dir(cfg)
    return str(d / "daemon.json") if d else None


# Fusionne data-root dans daemon.json (les autres réglages sont conservés) ; lancé en root par apply_data_root_argv.
# argv : exemplaire du dossier de travail (prioritaire s'il est lisible), daemon.json du système, data-root. Les DEUX fichiers sont écrits :
# le démon lit celui de /etc, et l'exemplaire du dossier de travail survit à l'extinction (il est recopié à chaque application).
_MERGE = ("import json,os,sys\nm,s,d=sys.argv[1:4]\nc={}\n"
          "for p in (m,s):\n"
          "    try: c=json.load(open(p)); break\n"
          "    except (OSError,ValueError): pass\n"
          "c['data-root']=d\n"
          "for p in dict.fromkeys((m,s)):\n"
          "    os.makedirs(os.path.dirname(p),exist_ok=True); json.dump(c,open(p,'w'),indent=2)\n")


def apply_data_root_argv(cfg):
    """argv (sudo : repris par _run_cmd, sudo -n puis pkexec) qui écrit data-root dans daemon.json (exemplaire du dossier de travail ET
    fichier du système) puis redémarre le démon ; None si rien à appliquer."""
    wanted = data_root(cfg)
    if not wanted: return None
    system = resolve(cfg)["docker_daemon_json_path"][0]
    master = daemon_json_master(cfg) or system
    return ["sudo", "sh", "-c", 'mkdir -p "$2" && python3 -c "$3" "$1" "$4" "$2" && systemctl restart docker', "sh", master, wanted, _MERGE, system]


def _candidates(key):
    home, uid = Path.home(), os.getuid()
    if key == "docker_bin_path":
        return [shutil.which("docker"), "/usr/bin/docker", "/usr/local/bin/docker", "/snap/bin/docker"]
    if key == "docker_socket_path":
        host = os.environ.get("DOCKER_HOST", "")
        return [host[len("unix://"):] if host.startswith("unix://") else None, "/var/run/docker.sock", "/run/docker.sock",
                f"/run/user/{uid}/docker.sock", str(home / ".docker" / "run" / "docker.sock")]
    if key == "docker_daemon_json_path":
        return ["/etc/docker/daemon.json", str(home / ".config" / "docker" / "daemon.json"), "/var/snap/docker/current/config/daemon.json"]
    conf_dir = os.environ.get("DOCKER_CONFIG")
    return [str(Path(conf_dir) / "config.json") if conf_dir else None, str(home / ".docker" / "config.json")]


def _usable(key, path):
    if key == "docker_bin_path":
        return os.path.isfile(path) and os.access(path, os.X_OK)
    return os.path.exists(path)


def resolve(cfg=None):
    """{clé: (chemin, trouvé)} : le chemin réglé s'il existe, sinon le premier détecté, sinon le chemin réglé (ou par défaut) tel quel."""
    cfg = cfg or {}
    out = {}
    for key, default in DEFAULTS.items():
        wanted = os.path.expanduser(str(cfg.get(key) or "").strip() or default)
        found = next((c for c in [wanted] + [os.path.expanduser(c) for c in _candidates(key) if c] if _usable(key, c)), None)
        out[key] = (found or wanted, bool(found))
    return out


def build(cfg, args):
    """(argv, env) de `docker <args>` ; None si l'exécutable est introuvable. DOCKER_HOST n'est posé que si le socket réel diffère
    de l'emplacement standard ; DOCKER_CONFIG pointe sur <dossier de travail>/docker/config (client_config_dir) sauf chemin réglé à la main. `sudo` (repris par _run_cmd : sudo -n puis pkexec)
    seulement si le socket existe sans être accessible en lecture/écriture (utilisateur absent du groupe docker) ; l'environnement
    passe alors par `env K=V`, sudo ne le conservant pas."""
    paths = resolve(cfg)
    binary, bin_ok = paths["docker_bin_path"]
    if not bin_ok:
        return None
    env = {}
    sock, sock_ok = paths["docker_socket_path"]
    if sock_ok and os.path.realpath(sock) != os.path.realpath(DEFAULTS["docker_socket_path"]):
        env["DOCKER_HOST"] = "unix://" + sock
    conf, conf_ok = paths["docker_client_config_path"]
    reglage = str((cfg or {}).get("docker_client_config_path") or "").strip()
    choisi = bool(reglage) and reglage != DEFAULTS["docker_client_config_path"]   # chemin réglé à la main dans Configurations : respecté
    dossier = None if choisi else client_config_dir(cfg)
    if dossier:   # par défaut : dans le dossier de travail (jamais ~/.docker, en mémoire sur un système live)
        env["DOCKER_CONFIG"] = str(dossier)
    elif conf_ok and os.path.dirname(conf) != os.path.expanduser("~/.docker"):
        env["DOCKER_CONFIG"] = os.path.dirname(conf)
    argv = [binary] + [str(a) for a in args]
    if sock_ok and not os.access(sock, os.R_OK | os.W_OK):
        return ["sudo"] + (["env"] + [f"{k}={v}" for k, v in env.items()] if env else []) + argv, {}
    return argv, env
