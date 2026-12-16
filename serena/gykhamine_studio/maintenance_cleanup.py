"""maintenance_cleanup.py — Nettoyage des traces d'utilisation (bouton
« nettoyage » de la famille de maintenance, barre de statut, mode persistant
seulement). Logique pure, aucun widget GTK importé ici (voir config.py).

Deux listes, TOUJOURS combinées par run_cleanup() :
  - PREDEFINED_TARGETS : figée dans le code (historiques shell/Python,
    fichier récents GTK, logs de l'appli).
  - la liste personnalisée : <dossier de travail>/conf/cleanup_custom_list.txt (un chemin par
    ligne, "#" = commentaire, "~" développé) — éditée directement par le
    bouton « liste personnalisée » (widgets/text_file_editor_dialog.py).

§correctif (23/09/2026) : _read_path_list/wipe_paths extraits de
custom_targets()/run_cleanup() (mêmes 5 lignes, factorisées) pour être
réutilisés tels quels par eggs_delete_list_path() (widgets/eggs_produce_dialog.py,
liste de chemins à supprimer avant la compilation ISO) — même format de
fichier, même logique de suppression, pas de deuxième implémentation.
"""
from __future__ import annotations
import re, shlex, shutil, subprocess, tempfile
from pathlib import Path

from .config import conf_dir, work_subdir


def custom_list_path() -> Path:        # <dossier de travail>/conf/cleanup_custom_list.txt
    return conf_dir() / "cleanup_custom_list.txt"


def eggs_delete_list_path() -> Path:   # <dossier de travail>/conf/eggs_delete_list.txt
    return conf_dir() / "eggs_delete_list.txt"

PREDEFINED_TARGETS: tuple[Path, ...] = (
    Path.home() / ".bash_history",
    Path.home() / ".zsh_history",
    Path.home() / ".local" / "share" / "fish" / "fish_history",
    Path.home() / ".python_history",
    Path.home() / ".local" / "share" / "python_history",
    Path.home() / ".local" / "share" / "recently-used.xbel",
    Path.home() / ".viminfo",
    Path.home() / ".lesshst",
    Path.home() / ".wget-hsts",
    # + logs du DOSSIER DE TRAVAIL : voir predefined_targets() (calculé à l'appel, il suit le dossier de travail choisi)
)


def predefined_targets() -> tuple[Path, ...]:
    """PREDEFINED_TARGETS + <dossier de travail>/logs (jamais ~/Gykhamine en dur : le dossier de travail est choisi par l'utilisateur)."""
    return (*PREDEFINED_TARGETS, work_subdir("logs", create=False))


def _read_path_list(list_path: Path) -> list[Path]:
    """Chemins de `list_path`, un par ligne non vide/non commentée ("#")."""
    if not list_path.exists():
        return []
    out = []
    for line in list_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(Path(line).expanduser())
    return out


def custom_targets() -> list[Path]:
    return _read_path_list(custom_list_path())


def eggs_delete_targets() -> list[Path]:
    """Chemins de eggs_delete_list_path() — supprimés avant compilation ISO
    (voir widgets/eggs_produce_dialog.py)."""
    return _read_path_list(eggs_delete_list_path())


def _wipe(path: Path) -> bool:
    """Supprime `path` s'il existe (fichier : supprimé ; dossier : contenu vidé,
    dossier conservé). Retourne True si quelque chose a été effacé."""
    if not path.exists() and not path.is_symlink():
        return False
    if path.is_dir() and not path.is_symlink():
        for child in path.iterdir():
            _wipe(child) if child.is_dir() else child.unlink(missing_ok=True)
    else:
        path.unlink(missing_ok=True)
    return True


def wipe_paths(paths) -> tuple[int, list[str]]:
    """Efface tout ce qui existe parmi `paths`. Retourne (nombre effacé,
    erreurs rencontrées) — n'interrompt jamais sur une erreur individuelle."""
    cleared, errors = 0, []
    for path in paths:
        try:
            if _wipe(path):
                cleared += 1
        except OSError as e:
            errors.append(f"{path} : {e}")
    return cleared, errors


def run_cleanup() -> tuple[int, list[str]]:
    """Efface tout ce qui existe parmi PREDEFINED_TARGETS + custom_targets()."""
    return wipe_paths((*predefined_targets(), *custom_targets()))


def _abs(p) -> str:
    """Chemin absolu d'au moins 2 niveaux (jamais "", "/" ni "/var") — sinon "" : l'élément est ignoré."""
    p = str(p or "").strip().rstrip("/")
    return p if p.startswith("/") and p.count("/") >= 2 else ""


_TORRC_BLOCKS = re.compile(r"\n?### GSCODE_(HS|DA|RELAY)_BEGIN\b[^\n]*\n.*?### GSCODE_\1_END\b[^\n]*\n?", re.DOTALL)
_TOR_CACHE = "cached-certs cached-consensus cached-descriptors cached-descriptors.new cached-microdesc-consensus " \
             "cached-microdescs cached-microdescs.new unverified-microdesc-consensus state lock"


def _read_text(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError:
        return ""


def clean_nginx_text(text: str) -> str:
    """nginx.conf sans les blocs de l'application (pont Tor + upstream/redirection/HTTPS gérés) — le reste du fichier
    (autres sites) est intact. Réutilise les marqueurs et le découpeur de nginx_shared (aucune seconde implémentation)."""
    from .widgets.control_panel import nginx_shared as ns
    text = ns._TOR_BLOCK_RE.sub("", text)
    if ns.MARK_UPSTREAM in text:
        a = text.index(ns.MARK_UPSTREAM)
        text = text[:a] + text[ns._end_of_n_top_level_groups(text, a, 3):]
    return text


def services_reset_script(cfg: dict, nginx_new: str = "", torrc_new: str = "") -> str:
    """Script root (UN seul pkexec) : arrête PostgreSQL, Redis, NFS, Nginx et Tor puis supprime leurs résidus d'exécution —
    journaux, WAL archivés, pid/sockets, états NFS, caches Tor, blocs de l'application dans nginx.conf et torrc. Les bases
    (base/ de PostgreSQL), les fichiers exportés, les clés .onion (HiddenServiceDir, DA, relais) et les données utilisateur ne
    sont JAMAIS touchés. `nginx_new`/`torrc_new` : fichiers préparés (contenu déjà nettoyé) ; nginx.conf est restauré si `nginx -t` refuse."""
    q = shlex.quote
    pg, arc, exp = (_abs(cfg.get(k)) for k in ("pg_mount_point", "pg_wal_archive_dir", "nfs_export_dir"))
    pg, arc = pg or "/var/lib/pgsql/data", arc or "/var/lib/pgsql/wal_archive"
    mnt = _abs(cfg.get("nfs_client_mount_point"))
    conf = _abs(cfg.get("nginx_conf_path")) or "/etc/nginx/nginx.conf"
    host, port = str(cfg.get("redis_ip") or "127.0.0.1"), str(cfg.get("redis_port") or 6379)
    awk_cond = (f"index($0,d)!=1 && " if exp else "") + "$0 !~ /^# --- Gykhamine NFS ---/"  # export vide : jamais « tout effacer »
    lines = [
        "set +e",
        f"[ -d {q(pg)} ] && runuser -u postgres -- pg_ctl -D {q(pg)} stop -m fast >/dev/null 2>&1",
        f"redis-cli -h {q(host)} -p {q(port)} shutdown nosave >/dev/null 2>&1",
        "systemctl stop nginx.service tor.service tor@default.service >/dev/null 2>&1",
        f"[ -f /etc/exports ] && {{ t=$(mktemp); awk -v d={q(exp)} '{awk_cond}' /etc/exports > \"$t\" && cat \"$t\" > /etc/exports; rm -f \"$t\"; }}",
        "exportfs -ra >/dev/null 2>&1; systemctl stop nfs-server.service >/dev/null 2>&1",
    ]
    if mnt:
        lines.append(f"mountpoint -q {q(mnt)} && umount {q(mnt)}")
    if nginx_new:
        lines.append(f"b=$(mktemp); cp -p {q(conf)} \"$b\"; cat {q(nginx_new)} > {q(conf)}; nginx -t >/dev/null 2>&1 || cat \"$b\" > {q(conf)}; rm -f \"$b\"")
    if torrc_new:
        lines.append(f"cat {q(torrc_new)} > /etc/tor/torrc")
    lines += [
        f"for d in {q(pg + '/log')} {q(arc)}; do [ -d \"$d\" ] && find \"$d\" -mindepth 1 -delete; done",
        f"rm -f {q(pg)}/postmaster.pid {q(pg)}/postmaster.opts /var/lib/pgsql/*.log /var/log/redis/*.log /tmp/.s.PGSQL.* "
        "/var/lib/nfs/rmtab /var/lib/nfs/etab /var/lib/nfs/xtab /run/nginx.pid",
        "find /var/log/nginx /var/log/tor -type f -delete 2>/dev/null",
        f"for f in {_TOR_CACHE}; do rm -f /var/lib/tor/$f; done; rm -rf /var/lib/tor/diff-cache",
        "exit 0"]
    return "\n".join(lines)


def run_services_reset(cfg: dict) -> tuple[int, list[str]]:
    """Remet PostgreSQL/Redis/NFS/Nginx/Tor « comme jamais lancés » : partie root (un pkexec), puis résidus de l'utilisateur
    (données Redis, journaux, file de tâches, caches Python et liste des serveurs actifs). Refus du pkexec = rien n'est supprimé.
    Retourne (nombre, erreurs)."""
    from .widgets.tor_hidden_service_dialog import TORRC_PATH
    stage = Path(tempfile.mkdtemp(prefix="gy_reset_"))
    try:
        stage.chmod(0o755)
        conf = _abs(cfg.get("nginx_conf_path")) or "/etc/nginx/nginx.conf"
        pieces = []
        for src, clean, name in ((conf, clean_nginx_text, "nginx.conf"),
                                 (str(TORRC_PATH), lambda x: _TORRC_BLOCKS.sub("\n", x), "torrc")):
            old = _read_text(src)
            new = clean(old) if old else old
            if old and new != old:
                (stage / name).write_text(new, encoding="utf-8")
                (stage / name).chmod(0o644)
            pieces.append(str(stage / name) if old and new != old else "")
        try:
            proc = subprocess.run(["pkexec", "bash", "-c", services_reset_script(cfg, *pieces)], capture_output=True, text=True, timeout=300)
        except (OSError, subprocess.SubprocessError) as e:
            return 0, [str(e)]
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    if proc.returncode != 0:  # 126/127 = refus ou annulation pkexec
        return 0, [(proc.stderr or proc.stdout).strip() or f"pkexec : code {proc.returncode}"]
    app = Path(__file__).resolve().parent / "base_projects" / "agentgy"
    targets = [app / "logs", work_subdir("servers", create=False) / "serveurs_actifs.json", Path.home() / ".config" / "gykhamine-studio" / "serveurs_actifs.json",
               *(app / "celery_broker" / d for d in ("in", "out", "processed", "control"))]
    if _abs(cfg.get("redis_data_dir")):
        targets.append(Path(_abs(cfg.get("redis_data_dir"))))
    cleared, errors = wipe_paths(targets)
    for d in app.rglob("__pycache__"):
        shutil.rmtree(d, ignore_errors=True)
    return cleared + 1, errors
