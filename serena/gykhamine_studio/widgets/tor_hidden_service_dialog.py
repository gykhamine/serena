"""
Gestionnaire de services cachés Tor (.onion) — Serena.

Permet d'exposer un service tournant en local (Gunicorn, Dev Server Django,
ou tout autre port) sur le réseau Tor sous forme de service caché (onion
service v3), sans quitter l'app :

  - Création / mise à jour d'un service caché (bloc dédié dans /etc/tor/torrc,
    délimité par des marqueurs GSCODE_HS_BEGIN/END pour ne jamais toucher au
    reste de la configuration Tor de l'utilisateur)
  - Attribution des permissions correctes au dossier de clés du service
    (HiddenServiceDir), redémarrage de Tor pour appliquer
  - Lecture de l'adresse .onion générée (fichier hostname, écrit par le
    démon Tor lui-même après redémarrage)
  - Liste des services déjà configurés par l'app, avec suppression propre

Prérequis système : le paquet "tor" (voir le support Tor déjà présent dans
le panneau de contrôle pour l'installation / démarrage du démon).

Sécurité : un service cache exposé sur Tor reste un service réseau exposé.
Ce dialogue ne fait qu'automatiser la configuration standard de Tor
(HiddenServiceDir / HiddenServicePort) ; il n'ajoute ni authentification ni
chiffrement supplémentaire — à l'utilisateur de s'assurer que le service
exposé (Django/Gunicorn) est lui-même prêt pour une exposition publique
(DEBUG=False, ALLOWED_HOSTS, etc.).
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf

import functools
import re
import shlex
import shutil
import subprocess
import threading
import time
import unicodedata
from pathlib import Path

import os
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

from ..config import global_log, set_margins, enable_window_controls, work_subdir
from .django_project_utils import find_settings_py
from .control_panel import nginx_shared

TORRC_PATH = Path("/etc/tor/torrc")
HS_ROOT_DIR = "/var/lib/tor"        # <root>/gscode_<slug>/
HS_DIR_PREFIX = "gscode_"

_BEGIN_RE = "### GSCODE_HS_BEGIN {name} ###"
_END_RE = "### GSCODE_HS_END {name} ###"

_BLOCK_SCAN = re.compile(
    r"### GSCODE_HS_BEGIN (?P<name>[a-z0-9_-]+) ###\n"
    r"HiddenServiceDir (?P<dir>[^\n]+)\n"
    r"HiddenServicePort (?P<onion_port>\d+) (?P<target>[^\n]+)\n"
    r"(?:.*\n)*?"  # lignes optionnelles entre HiddenServicePort et la fin du
                    # bloc (ex. HiddenServiceEnableIntroDoSDefense et consorts)
                    # — sans ça, un service avec l'anti-DoS activé (le cas par
                    # défaut) ne matchait JAMAIS, et get_onion_port_for_service
                    # retombait toujours sur "80" → l'URL affichée restait en
                    # HTTP même quand le service était exposé en HTTPS (443).
    r"### GSCODE_HS_END (?P=name) ###",
    re.MULTILINE,
)


def _slugify(name: str) -> str:
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    name = re.sub(r"[^a-zA-Z0-9_-]+", "_", name).strip("_").lower()
    return name or "service"


def _has(cmd: str) -> bool:
    return shutil.which(cmd) is not None


def _run_privileged(argv: list[str], input_text: str | None = None,
                     timeout: int = 10, log_cb=None) -> subprocess.CompletedProcess:
    """Exécute une commande racine : essaie d'abord sudo en mode non
    interactif (`-n`, s'appuie sur des identifiants déjà en cache ou une
    règle NOPASSWD — voir le gestionnaire Sudoers du panneau de contrôle).

    Si sudo échoue faute de mot de passe en cache ou de terminal (ce qui,
    sans repli, planterait silencieusement ou bloquerait le thread — une
    appli graphique n'a pas de terminal pour saisir un mot de passe), on
    retombe automatiquement sur pkexec, qui affiche une authentification
    graphique Polkit. Même convention que dracut_dialog.py et
    desktop_apps_dialog.py.
    """
    log_cb = log_cb or (lambda *_a: None)
    proc = subprocess.run(["sudo", "-n"] + argv, input=input_text,
                           capture_output=True, text=True, timeout=timeout)
    stderr_low = (proc.stderr or "").lower()
    if proc.returncode != 0 and ("password" in stderr_low or "terminal" in stderr_low or "mot de passe" in stderr_low):
        log_cb(t("widgets/tor_hidden_service_dialog.py:pkexec:fallback"))
        proc = subprocess.run(["pkexec"] + argv, input=input_text,
                               capture_output=True, text=True, timeout=max(timeout, 120))  # temps de saisir le mot de passe
    return proc


# Une seule modification du torrc à la fois (lecture, écriture, redémarrage), dans ce processus.
VERROU_TORRC = threading.RLock()


def avec_verrou_torrc(f):
    @functools.wraps(f)
    def _f(*a, **k):
        with VERROU_TORRC:
            return f(*a, **k)
    return _f


def _lire_torrc(log_cb=None) -> str | None:
    """Contenu du torrc ("" s'il est vide) ; None si la lecture échoue : ne jamais réécrire dans ce cas."""
    try:
        proc = _run_privileged(["cat", str(TORRC_PATH)], log_cb=log_cb, timeout=10)
        if proc.returncode == 0:
            return proc.stdout
        if log_cb: log_cb(tf("widgets/tor_hidden_service_dialog.py:77:19", TORRC_PATH, proc.stderr.strip()))
    except Exception as e:
        if log_cb: log_cb(tf("widgets/tor_hidden_service_dialog.py:79:19", TORRC_PATH, e))
    return None


def _read_torrc_sync(log_cb=None) -> str:
    return _lire_torrc(log_cb) or ""


# Candidat validé avant d'être installé. Si le torrc actuel est déjà refusé, on écrit quand même (pour pouvoir le réparer).
_SCRIPT_ECRITURE = r"""
set -e
dest="$1"
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
cat > "$tmp"
chmod 644 "$tmp"
if command -v tor >/dev/null; then
  compte=""
  for u in toranon debian-tor tor _tor; do id "$u" >/dev/null 2>&1 && { compte=$u; break; }; done
  verifier() {
    if [ -n "$compte" ] && [ "$(id -u)" = 0 ] && command -v runuser >/dev/null; then
      runuser -u "$compte" -- tor --verify-config -f "$1" 2>&1
    else
      tor --verify-config -f "$1" 2>&1
    fi
  }
  if ! sortie=$(verifier "$tmp"); then
    if [ ! -f "$dest" ] || verifier "$dest" >/dev/null; then
      printf '%s\n' "$sortie" | tail -n 8 >&2
      exit 3
    fi
  fi
fi
cat "$tmp" > "$dest"
"""


def _write_torrc_sync(content: str, log_cb=None) -> bool:
    try:
        with VERROU_TORRC:
            proc = _run_privileged(["bash", "-c", _SCRIPT_ECRITURE, "torrc", str(TORRC_PATH)],
                                   input_text=content, log_cb=log_cb, timeout=30)
        if proc.returncode != 0:
            cle = "torrc_invalide" if proc.returncode == 3 else "88:19"
            args = (proc.stderr.strip(),) if proc.returncode == 3 else (TORRC_PATH, proc.stderr.strip())
            if log_cb: log_cb(tf("widgets/tor_hidden_service_dialog.py:" + cle, *args))
            return False
        return True
    except Exception as e:
        if log_cb: log_cb(tf("widgets/tor_hidden_service_dialog.py:92:19", TORRC_PATH, e))
        return False


def _remove_block_from_text(torrc_text: str, name: str) -> str:
    pattern = re.compile(
        rf"\n?### GSCODE_HS_BEGIN {re.escape(name)} ###\n.*?"
        rf"### GSCODE_HS_END {re.escape(name)} ###\n?",
        re.DOTALL,
    )
    return pattern.sub("\n", torrc_text)


def hs_dir_for(slug: str) -> str:
    return f"{HS_ROOT_DIR}/{HS_DIR_PREFIX}{slug}/"


def onion_backup_dir(slug: str) -> Path:
    """Copie durable des clés d'un service (dossier de travail) : c'est elle qui impose l'adresse .onion."""
    return work_subdir("conf", "onion_keys", slug)


def forget_onion_backup(slug: str) -> None:
    """Oublie l'adresse imposée (suppression du service, import d'autres clés)."""
    shutil.rmtree(onion_backup_dir(slug), ignore_errors=True)


def saved_onion_address(slug: str) -> str:
    try:
        return (onion_backup_dir(slug) / "hostname").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def get_onion_port_for_service(raw_name: str, log_cb=None) -> str:
    """Relit torrc et retourne le HiddenServicePort (public, côté .onion)
    réellement configuré pour ce service (slugifié) — source de vérité
    utilisée pour savoir si l'URL doit s'afficher en http (port 80) ou en
    https (port 443, cas Gunicorn+SSL). Retourne "80" si le service n'est
    pas trouvé."""
    slug = _slugify(raw_name)
    torrc_text = _read_torrc_sync(log_cb)
    if not torrc_text:
        return "80"
    for m in _BLOCK_SCAN.finditer(torrc_text):
        if m.group("name") == slug:
            return m.group("onion_port")
    return "80"


@avec_verrou_torrc
def expose_service_on_tor(raw_name: str, local_port, onion_port=80, log_cb=None, extra_lines=None) -> tuple[bool, str, str]:
    """Configure (ou met à jour) un service caché Tor pointant vers
    127.0.0.1:local_port, de façon totalement autonome (bloquant — à
    appeler depuis un thread).

    extra_lines : lignes torrc additionnelles à insérer dans le bloc du
    service (ex. défense anti-DoS native HiddenServiceEnableIntroDoSDefense).

    Retourne (ok, slug, hs_dir).
    """
    log_cb = log_cb or (lambda *_a: None)
    slug = _slugify(raw_name)
    hs_dir = hs_dir_for(slug)

    # Dossier de travail configuré mais absent (disque pas monté) : la sauvegarde des clés est introuvable,
    # exposer maintenant ferait générer une NOUVELLE adresse .onion. On s'arrête.
    from ..config import _ENV_WORK_DIR
    if _ENV_WORK_DIR and not Path(_ENV_WORK_DIR).is_dir():
        log_cb(f"❌ Dossier de travail introuvable : {_ENV_WORK_DIR}. Service .onion non exposé, pour ne pas changer d'adresse.")
        return False, slug, hs_dir

    torrc_text = _lire_torrc(log_cb)
    if torrc_text is None:
        log_cb(t("widgets/tor_hidden_service_dialog.py:122:16"))
        return False, slug, hs_dir

    torrc_text = _remove_block_from_text(torrc_text, slug)
    extra = "".join(f"{line}\n" for line in (extra_lines or []))
    block = (
        f"\n{_BEGIN_RE.format(name=slug)}\n"
        f"HiddenServiceDir {hs_dir}\n"
        f"HiddenServicePort {onion_port} 127.0.0.1:{local_port}\n"
        f"{extra}"
        f"{_END_RE.format(name=slug)}\n"
    )
    new_text = torrc_text.rstrip("\n") + "\n" + block

    if not _write_torrc_sync(new_text, log_cb):
        return False, slug, hs_dir

    bak = onion_backup_dir(slug)
    saved, hs = shlex.quote(str(bak)), shlex.quote(hs_dir)
    # Clés déjà sauvegardées : on les remet en place avant le redémarrage (même adresse) ; sinon on sauvegarde celles que Tor génère.
    script = f"""
set -e
mkdir -p {hs}
if [ -s {saved}/hs_ed25519_secret_key ]; then
  cp -f {saved}/hs_ed25519_secret_key {hs}
  cp -f {saved}/hs_ed25519_public_key {saved}/hostname {hs} 2>/dev/null || true
fi
chown -R toranon:toranon {hs} 2>/dev/null || chown -R tor:tor {hs} 2>/dev/null || chown -R _tor:_tor {hs} 2>/dev/null || chown -R debian-tor:debian-tor {hs} 2>/dev/null || true
chmod 700 {hs}
chmod 600 {hs}hs_ed25519_secret_key {hs}hs_ed25519_public_key 2>/dev/null || true
systemctl restart tor
for i in $(seq 40); do [ -s {hs}hostname ] && [ -s {hs}hs_ed25519_secret_key ] && break; sleep 0.5; done
if [ -s {hs}hs_ed25519_secret_key ]; then
  cp -f {hs}hs_ed25519_secret_key {hs}hs_ed25519_public_key {hs}hostname {saved}/ || true
  chown {os.getuid()}:{os.getgid()} {saved}/* 2>/dev/null || true
  chmod 600 {saved}/* 2>/dev/null || true
fi
"""
    try:
        proc = _run_privileged(["bash", "-c", script], log_cb=log_cb, timeout=60)
        log_cb(proc.stdout)
        if proc.returncode != 0:
            log_cb(f"❌ {proc.stderr.strip()}")
            return False, slug, hs_dir
    except Exception as e:
        log_cb(f"❌ {e}")
        return False, slug, hs_dir

    return True, slug, hs_dir


# ══════════════════════════════════════════════════════════════════════
# Branchement automatique Nginx ↔ Tor (reverse proxy + équilibrage de
# charge côté backends locaux)
# ══════════════════════════════════════════════════════════════════════
#
# IMPORTANT — ce qu'un reverse proxy Nginx peut et ne peut PAS faire ici :
#   - PEUT équilibrer la charge entre plusieurs processus backend locaux
#     (plusieurs workers Gunicorn) via un bloc `upstream` classique : ça
#     répartit le travail, donc ça absorbe mieux un pic de requêtes.
#   - NE PEUT PAS distinguer les visiteurs individuels du dark web pour
#     les limiter par IP (`limit_req` par $remote_addr) : Tor termine le
#     circuit et transmet toutes les requêtes à Nginx depuis 127.0.0.1 —
#     Nginx ne voit JAMAIS l'IP réelle d'un client Tor. Un rate-limit par
#     IP serait donc un faux sentiment de sécurité (un seul compteur pour
#     tout le monde).
# La vraie défense anti-DoS pour un service caché est donc côté TORRC,
# pas côté Nginx : HiddenServiceEnableIntroDoSDefense (natif depuis Tor
# 0.4.2), qui limite le débit de nouvelles introductions au niveau du
# point d'introduction du service caché lui-même, avant même que la
# requête n'atteigne Nginx. C'est ce que ce dialogue active par défaut.

# Marqueurs et écriture nginx.conf : voir widgets/control_panel/nginx_shared.py
# (TOR_BEGIN/TOR_END y sont définis à l'identique, pour rester compatible
# avec un nginx.conf déjà déployé par une version précédente de ce fichier).
DEFAULT_NGINX_TOR_PORT = 8090


def ensure_nginx_tor_frontend(cfg: dict, local_port=None, nginx_port=DEFAULT_NGINX_TOR_PORT, log_cb=None) -> tuple[bool, int]:
    """Pont Tor → Nginx : délègue entièrement à nginx_shared.ensure_tor_bridge
    (widgets/control_panel/nginx_shared.py), pour ne jamais dupliquer ici
    la logique de rendu/écriture de nginx.conf déjà utilisée par l'onglet
    Nginx du panneau de contrôle. Le bridge ajouté redistribue vers le
    MÊME pool `upstream` que la configuration HTTPS classique (au lieu
    d'un second upstream parallèle qui pouvait diverger de la liste de
    backends réellement configurée) et il est inséré à l'intérieur du
    bloc http{} existant (l'ancienne version l'ajoutait après la toute
    dernière accolade du fichier, en dehors de http{} — une configuration
    invalide sur un nginx.conf standard, qui ne prenait donc jamais
    effet). Bloquant — à appeler depuis un thread.

    Retourne (ok, nginx_port) : nginx_port est le port à donner en cible
    au HiddenServicePort Tor.
    """
    return nginx_shared.ensure_tor_bridge(cfg, local_port=local_port, nginx_port=nginx_port, log_cb=log_cb)


def check_django_exposure_readiness(project_root, log_cb=None) -> None:
    """Avertit (sans jamais bloquer) si le projet Django ouvert dans la
    session n'est visiblement pas prêt pour une exposition publique
    (DEBUG=True, ou ALLOWED_HOSTS vide) — voir la note de sécurité en tête
    de ce fichier : Tor/Nginx n'ajoutent aucune protection applicative,
    seul settings.py peut le faire. Best-effort : un projet non détecté ou
    une regex qui ne matche pas ne doit jamais empêcher l'exposition,
    seulement rester silencieux."""
    log_cb = log_cb or (lambda *_a: None)
    if not project_root:
        return
    try:
        settings_path = find_settings_py(Path(project_root))
        if not settings_path or not settings_path.is_file():
            return
        text = settings_path.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"^\s*DEBUG\s*=\s*True\b", text, re.MULTILINE):
            log_cb(t("widgets/tor_hidden_service_dialog.py:django:debug_warning"))
        hosts_match = re.search(r"ALLOWED_HOSTS\s*=\s*\[([^\]]*)\]", text)
        if not hosts_match or not hosts_match.group(1).strip():
            log_cb(t("widgets/tor_hidden_service_dialog.py:django:hosts_warning"))
    except Exception:
        signaler_erreur()


def hidden_service_status(raw_name: str, log_cb=None) -> bool:
    """Vrai seulement si le bloc torrc du service existe ET si le démon Tor
    est actif — c'est ce qu'un ⬤ vert doit vouloir dire : « exposé et
    joignable maintenant », pas juste « configuré un jour ». Bloquant —
    à appeler depuis un thread."""
    slug = _slugify(raw_name)
    torrc_text = _read_torrc_sync(log_cb)
    if not torrc_text or f"### GSCODE_HS_BEGIN {slug} ###" not in torrc_text:
        return False
    try:
        status = subprocess.run(["systemctl", "is-active", "tor"],
                                 capture_output=True, text=True, timeout=5).stdout.strip()
        return status == "active"
    except Exception:
        return False


@avec_verrou_torrc
def remove_hidden_service(raw_name: str, log_cb=None) -> bool:
    """Retire uniquement le bloc torrc du service (raw_name slugifié) et
    redémarre Tor — contrairement à la suppression complète du dialogue de
    gestion avancée, le HiddenServiceDir (donc la clé et l'adresse .onion)
    est conservé sur disque : recréer le même bloc plus tard restaure la
    même adresse .onion plutôt que d'en générer une nouvelle. Bloquant —
    à appeler depuis un thread."""
    log_cb = log_cb or (lambda *_a: None)
    slug = _slugify(raw_name)
    torrc_text = _read_torrc_sync(log_cb)
    if not torrc_text:
        return False
    new_text = _remove_block_from_text(torrc_text, slug)
    if new_text == torrc_text:
        return True  # déjà absent, rien à faire
    if not _write_torrc_sync(new_text, log_cb):
        return False
    try:
        proc = _run_privileged(["systemctl", "restart", "tor"], log_cb=log_cb, timeout=60)
        log_cb(proc.stdout + proc.stderr)
        return proc.returncode == 0
    except Exception as e:
        log_cb(f"❌ {e}")
        return False


# Qui garde une adresse en mémoire s'abonne ici (clé unique : un panneau reconstruit remplace l'ancien).
_SUIVIS_ADRESSE: dict = {}


def suivre_changement_adresse(cle: str, rappel) -> None:
    """rappel(slug, ancienne, nouvelle) est appelé sur le fil GTK après un changement d'adresse."""
    _SUIVIS_ADRESSE[cle] = rappel


def _prevenir_changement(slug: str, ancienne: str, nouvelle: str) -> None:
    for rappel in list(_SUIVIS_ADRESSE.values()):
        GLib.idle_add(lambda r=rappel: r(slug, ancienne, nouvelle) and False)


def renew_onion_address(raw_name: str, log_cb=None) -> tuple[bool, str, str]:
    """Adresse compromise ou clés corrompues : détruit les clés (Tor ET sauvegarde),
    redémarre Tor qui en génère de nouvelles, puis sauvegarde celles-ci.
    Irréversible. Bloquant. Retourne (ok, ancienne, nouvelle)."""
    log_cb = log_cb or (lambda *_a: None)
    slug = _slugify(raw_name)
    bloc = next((m for m in _BLOCK_SCAN.finditer(_read_torrc_sync(log_cb))
                 if m.group("name") == slug), None)
    if bloc is None:
        return False, "", ""
    hs_dir = bloc.group("dir").strip().rstrip("/") + "/"
    ancienne = saved_onion_address(slug) or read_onion_address_sync(hs_dir, log_cb, retries=1, delay=0)
    hs, saved = shlex.quote(hs_dir), shlex.quote(str(onion_backup_dir(slug)))
    cles = ("hs_ed25519_secret_key", "hs_ed25519_public_key", "hostname")
    a_detruire = " ".join([hs + c for c in cles] + [f"{saved}/{c}" for c in cles])
    script = f"""
set -e
rm -f {a_detruire}
echo GSCODE_CLES_DETRUITES
systemctl restart tor
for i in $(seq 40); do [ -s {hs}hostname ] && [ -s {hs}hs_ed25519_secret_key ] && break; sleep 0.5; done
test -s {hs}hostname
test -s {hs}hs_ed25519_secret_key
cp -f {hs}hs_ed25519_secret_key {hs}hs_ed25519_public_key {hs}hostname {saved}/
chown {os.getuid()}:{os.getgid()} {saved}/*
chmod 600 {saved}/*
cat {hs}hostname
"""
    detruites, ok, nouvelle = False, False, ""
    try:
        proc = _run_privileged(["bash", "-c", script], log_cb=log_cb, timeout=60)
        lignes = proc.stdout.split()
        detruites = "GSCODE_CLES_DETRUITES" in lignes
        ok = proc.returncode == 0
        if ok:
            nouvelle = lignes[-1]
        else:
            log_cb(f"❌ {proc.stderr.strip()}")
    except Exception as e:
        log_cb(f"❌ {e}")
    if detruites:      # même en échec : l'ancienne adresse n'est plus servie par cette machine
        _prevenir_changement(slug, ancienne, nouvelle)
    return ok, ancienne, nouvelle


def export_onion_keys(hs_dir: str, dest_path: str, log_cb=None) -> bool:
    """Exporte le bundle de clés d'un service caché (hs_ed25519_secret_key,
    hs_ed25519_public_key, hostname) vers un fichier .tar.gz à copier sur
    d'autres machines pour répliquer le même service .onion. Bloquant."""
    log_cb = log_cb or (lambda *_a: None)
    hs_dir = hs_dir if hs_dir.endswith("/") else hs_dir + "/"
    script = (
        f"test -f {hs_dir}hs_ed25519_secret_key || {{ echo 'MISSING_KEYS'; exit 1; }}\n"
        f"tar -czf {dest_path} -C {hs_dir} "
        f"hs_ed25519_secret_key hs_ed25519_public_key hostname\n"
        f"chmod 600 {dest_path}\n"
    )
    try:
        proc = _run_privileged(["bash", "-c", script], log_cb=log_cb, timeout=15)
        if "MISSING_KEYS" in proc.stdout + proc.stderr:
            log_cb(t("widgets/tor_hidden_service_dialog.py:export:missing_keys"))
            return False
        if proc.returncode != 0:
            log_cb(f"❌ {proc.stderr.strip()}")
            return False
        log_cb(tf("widgets/tor_hidden_service_dialog.py:export:ok", dest_path))
        # Rendre le fichier lisible par l'utilisateur courant
        import os
        user = os.environ.get("USER", "")
        if user:
            _run_privileged(["chown", user, dest_path], log_cb=log_cb, timeout=5)
        return True
    except Exception as e:
        log_cb(f"❌ {e}")
        return False


def import_onion_keys(bundle_path: str, slug: str, log_cb=None) -> bool:
    """Importe un bundle de clés exporté via export_onion_keys dans le
    HiddenServiceDir du slug indiqué, avec les bonnes permissions.
    Le torrc n'est PAS modifié ici — expose_service_on_tor doit être
    appelé ensuite pour enregistrer le bloc. Bloquant."""
    log_cb = log_cb or (lambda *_a: None)
    hs_dir = hs_dir_for(slug)
    script = (
        f"set -e\n"
        f"mkdir -p {hs_dir}\n"
        f"chown toranon:toranon {hs_dir} 2>/dev/null || chown tor:tor {hs_dir} 2>/dev/null || chown _tor:_tor {hs_dir} 2>/dev/null || true\n"
        f"chmod 700 {hs_dir}\n"
        f"tar -xzf {bundle_path} -C {hs_dir}\n"
        f"chown toranon:toranon {hs_dir}* 2>/dev/null || chown tor:tor {hs_dir}* 2>/dev/null || chown _tor:_tor {hs_dir}* 2>/dev/null || true\n"
        f"chmod 600 {hs_dir}hs_ed25519_secret_key {hs_dir}hs_ed25519_public_key 2>/dev/null || true\n"
        f"chmod 640 {hs_dir}hostname 2>/dev/null || true\n"
    )
    try:
        proc = _run_privileged(["bash", "-c", script], log_cb=log_cb, timeout=20)
        if proc.returncode != 0:
            log_cb(f"❌ {proc.stderr.strip()}")
            return False
        forget_onion_backup(slug)      # les clés importées deviennent l'adresse imposée
        log_cb(tf("widgets/tor_hidden_service_dialog.py:import:ok", hs_dir))
        return True
    except Exception as e:
        log_cb(f"❌ {e}")
        return False


def read_onion_address_sync(hs_dir: str, log_cb=None, retries=8, delay=1.5) -> str:
    """Relit le fichier hostname en réessayant (Tor met quelques secondes
    à générer les clés après un redémarrage). Bloquant."""
    log_cb = log_cb or (lambda *_a: None)
    for attempt in range(retries):
        try:
            proc = _run_privileged(["cat", f"{hs_dir}hostname"], log_cb=log_cb, timeout=8)
            if proc.returncode == 0 and proc.stdout.strip():
                return proc.stdout.strip()
        except Exception as e:
            log_cb(f"❌ {e}")
        time.sleep(delay)
    return ""


def list_configured_onion_services(log_cb=None) -> list[dict]:
    """Liste les services .onion déjà configurés par l'app (blocs
    GSCODE_HS_BEGIN/END dans torrc), avec leur adresse .onion SI déjà
    générée par Tor. Lecture rapide, sans les réessais de
    read_onion_address_sync : un service dont le fichier hostname n'existe
    pas encore (Tor pas redémarré, ou pas encore fini de générer les clés)
    est simplement absent de la liste retournée, plutôt que de bloquer
    l'appelant — utilisé pour peupler le QR code .onion dans app.py."""
    torrc_text = _read_torrc_sync(log_cb)
    if not torrc_text:
        return []
    services = []
    for m in _BLOCK_SCAN.finditer(torrc_text):
        name = m.group("name")
        onion_port = m.group("onion_port")
        hs_dir = m.group("dir").strip()
        if not hs_dir.endswith("/"):
            hs_dir += "/"
        addr = read_onion_address_sync(hs_dir, log_cb, retries=1, delay=0)
        if addr:
            scheme = "https://" if onion_port == "443" else "http://"
            services.append({"name": name, "address": addr, "url": f"{scheme}{addr}"})
    return services


class TorHiddenServiceDialog(Gtk.Window):
    """Dialogue : "Exposer un service via Tor (.onion)"."""

    def __init__(self, parent=None, log_callback=None, get_config=None,
                 get_session=None, show_toast=None):
        super().__init__()
        self.set_default_size(880, 700)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/tor_hidden_service_dialog.py:182:31"))

        self.log_callback = log_callback or global_log
        self.get_config = get_config or (lambda: {})
        self.get_session = get_session or (lambda: None)
        self.show_toast = show_toast or (lambda *_a, **_k: None)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(root, 14)
        self.set_child(root)

        if not _has("tor"):
            root.append(Gtk.Label(
                label=t("widgets/tor_hidden_service_dialog.py:pkg:tor_missing"),
                wrap=True, xalign=0, css_classes=["dim-label"],
            ))
        if not _has("nginx"):
            root.append(Gtk.Label(
                label=t("widgets/tor_hidden_service_dialog.py:pkg:nginx_missing"),
                wrap=True, xalign=0, css_classes=["dim-label"],
            ))

        # ── En-tête statut ────────────────────────────────────────────
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.lbl_status = Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:202:43"), css_classes=["heading"])
        btn_refresh_status = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_refresh_status.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:204:45"))
        btn_refresh_status.connect("clicked", lambda *_: self._refresh_status())
        header.append(self.lbl_status)
        header.append(Gtk.Box(hexpand=True))
        header.append(btn_refresh_status)
        root.append(header)
        root.append(Gtk.Separator())

        # ── Formulaire de création ──────────────────────────────────
        root.append(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:213:37"), css_classes=["heading"], xalign=0))

        form = Gtk.Grid(row_spacing=8, column_spacing=10)
        root.append(form)

        row = 0
        form.attach(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:219:37"), xalign=0), 0, row, 1, 1)
        self.entry_name = Gtk.Entry(placeholder_text=t("widgets/tor_hidden_service_dialog.py:220:54"))
        self.entry_name.set_hexpand(True)
        form.attach(self.entry_name, 1, row, 2, 1)

        row += 1
        form.attach(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:225:37"), xalign=0), 0, row, 1, 1)
        self.combo_target = Gtk.DropDown.new_from_strings([
            t("widgets/tor_hidden_service_dialog.py:target:0"),
            t("widgets/tor_hidden_service_dialog.py:target:1"),
            t("widgets/tor_hidden_service_dialog.py:target:2"),
            t("widgets/tor_hidden_service_dialog.py:target:3"),
        ])
        self.combo_target.connect("notify::selected", self._on_target_changed)
        form.attach(self.combo_target, 1, row, 2, 1)

        row += 1
        form.attach(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:235:37"), xalign=0), 0, row, 1, 1)
        self.entry_local_port = Gtk.Entry(placeholder_text="8001")
        form.attach(self.entry_local_port, 1, row, 1, 1)
        btn_fill_port = Gtk.Button(icon_name="view-more-symbolic")
        btn_fill_port.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:238:42"))
        btn_fill_port.connect("clicked", lambda *_: self._fill_local_port())
        form.attach(btn_fill_port, 2, row, 1, 1)

        row += 1
        self.lbl_nginx_hint = Gtk.Label(
            label=t("widgets/tor_hidden_service_dialog.py:nginx:hint"),
            xalign=0, wrap=True, css_classes=["dim-label"], visible=False,
        )
        form.attach(self.lbl_nginx_hint, 0, row, 3, 1)

        row += 1
        form.attach(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:243:37"), xalign=0), 0, row, 1, 1)
        self.entry_onion_port = Gtk.Entry(text="80")
        form.attach(self.entry_onion_port, 1, row, 1, 1)

        row += 1
        form.attach(Gtk.Separator(), 0, row, 3, 1)

        row += 1
        self.lbl_dos_title = Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:dos:title"), css_classes=["heading"], xalign=0)
        form.attach(self.lbl_dos_title, 0, row, 3, 1)

        row += 1
        form.attach(Gtk.Label(
            label=t("widgets/tor_hidden_service_dialog.py:dos:explain"),
            xalign=0, wrap=True, css_classes=["dim-label"],
        ), 0, row, 3, 1)

        row += 1
        self.switch_dos = Gtk.Switch(active=True, halign=Gtk.Align.START)
        form.attach(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:dos:enable"), xalign=0), 0, row, 1, 1)
        form.attach(self.switch_dos, 1, row, 1, 1)

        row += 1
        form.attach(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:dos:rate"), xalign=0), 0, row, 1, 1)
        self.entry_dos_rate = Gtk.Entry(text="25")
        self.switch_dos.bind_property("active", self.entry_dos_rate, "sensitive", 0)
        form.attach(self.entry_dos_rate, 1, row, 1, 1)

        row += 1
        form.attach(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:dos:burst"), xalign=0), 0, row, 1, 1)
        self.entry_dos_burst = Gtk.Entry(text="200")
        self.switch_dos.bind_property("active", self.entry_dos_burst, "sensitive", 0)
        form.attach(self.entry_dos_burst, 1, row, 1, 1)

        row += 1
        form.attach(Gtk.Separator(), 0, row, 3, 1)

        row += 1
        btn_create = Gtk.Button( css_classes=["suggested-action"], icon_name="go-up-symbolic")
        btn_create.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:248:39"))
        btn_create.connect("clicked", lambda *_: self._create_or_update_service())
        form.attach(btn_create, 1, row, 2, 1)

        self._on_target_changed(self.combo_target, None)

        root.append(Gtk.Separator())

        # ── Liste des services configurés ───────────────────────────
        list_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        list_header.append(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:258:44"), css_classes=["heading"], xalign=0))
        list_header.append(Gtk.Box(hexpand=True))

        btn_import = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_import.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:keys:import_tip"))
        btn_import.connect("clicked", lambda *_: self._import_keys_dialog())
        list_header.append(btn_import)

        btn_reload_list = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_reload_list.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:261:42"))
        btn_reload_list.connect("clicked", lambda *_: self._reload_services())
        list_header.append(btn_reload_list)
        root.append(list_header)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)
        self.services_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        scroll.set_child(self.services_box)
        root.append(scroll)

        root.append(Gtk.Separator())

        # ── Journal ──────────────────────────────────────────────────
        root.append(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:276:37"), xalign=0, css_classes=["dim-label"]))
        log_scroll = Gtk.ScrolledWindow()
        log_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        log_scroll.set_size_request(-1, 130)
        self.log_view = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.log_buf = self.log_view.get_buffer()
        log_scroll.set_child(self.log_view)
        root.append(log_scroll)

        GLib.idle_add(self._refresh_status)
        GLib.idle_add(self._reload_services)

    # ══════════════════════════════════════════════════════════════════
    # Utilitaires UI
    # ══════════════════════════════════════════════════════════════════

    def _append_log(self, text: str):
        def _do():
            end = self.log_buf.get_end_iter()
            self.log_buf.insert(end, text if text.endswith("\n") else text + "\n")
            self.log_view.scroll_to_iter(self.log_buf.get_end_iter(), 0, False, 0, 0)
        GLib.idle_add(_do)
        try:
            self.log_callback(text)
        except Exception:
            signaler_erreur()

    def _on_target_changed(self, combo, _pspec):
        idx = combo.get_selected()
        is_custom = (idx == 2)
        is_nginx = (idx == 3)
        self.entry_local_port.set_sensitive(is_custom)
        self.lbl_nginx_hint.set_visible(is_nginx)
        self._fill_local_port()

    def _fill_local_port(self):
        idx = self.combo_target.get_selected()
        session = self.get_session()
        if idx == 0 and session is not None and getattr(session, "gunicorn_port", None):
            self.entry_local_port.set_text(str(session.gunicorn_port))
            cfg = self.get_config()
            if cfg.get("gunicorn_ssl_enabled", False):
                self.entry_onion_port.set_text("443")
                self._append_log(t("widgets/tor_hidden_service_dialog.py:onion:ssl_443_hint"))
            else:
                self.entry_onion_port.set_text("80")
        elif idx == 1 and session is not None and getattr(session, "dev_port", None):
            self.entry_local_port.set_text(str(session.dev_port))
        elif idx == 3:
            self.entry_local_port.set_text(str(DEFAULT_NGINX_TOR_PORT))
        elif idx in (0, 1):
            self.entry_local_port.set_text("")
            self._append_log(t("widgets/tor_hidden_service_dialog.py:318:29"))

    # ══════════════════════════════════════════════════════════════════
    # Statut Tor
    # ══════════════════════════════════════════════════════════════════

    def _refresh_status(self):
        def thread():
            try:
                status = subprocess.run(["systemctl", "is-active", "tor"],
                                         capture_output=True, text=True).stdout.strip()
            except Exception:
                status = "?"
            active = (status == "active")
            text = t("widgets/tor_hidden_service_dialog.py:332:20") if active else tf("widgets/tor_hidden_service_dialog.py:332:inactive", status or "inactif")
            GLib.idle_add(lambda: self.lbl_status.set_text(text))
        threading.Thread(target=thread, daemon=True).start()
        return False

    # ══════════════════════════════════════════════════════════════════
    # Lecture / écriture de torrc
    # ══════════════════════════════════════════════════════════════════

    def _read_torrc(self) -> str:
        return _read_torrc_sync(self._append_log)

    def _write_torrc(self, content: str) -> bool:
        return _write_torrc_sync(content, self._append_log)

    def _parse_services(self, torrc_text: str) -> list[dict]:
        services = []
        for m in _BLOCK_SCAN.finditer(torrc_text):
            target = m.group("target").strip()
            local_port = target.rsplit(":", 1)[-1] if ":" in target else target
            services.append({
                "name": m.group("name"),
                "dir": m.group("dir").strip(),
                "onion_port": m.group("onion_port"),
                "local_port": local_port,
            })
        return services

    def _remove_block(self, torrc_text: str, name: str) -> str:
        return _remove_block_from_text(torrc_text, name)

    # ══════════════════════════════════════════════════════════════════
    # Création / mise à jour
    # ══════════════════════════════════════════════════════════════════

    def _create_or_update_service(self):
        raw_name = self.entry_name.get_text().strip()
        if not raw_name:
            self.show_toast(t("widgets/tor_hidden_service_dialog.py:370:29"))
            return
        slug = _slugify(raw_name)

        idx_target = self.combo_target.get_selected()
        is_nginx = (idx_target == 3)

        local_port = self.entry_local_port.get_text().strip()
        onion_port = self.entry_onion_port.get_text().strip() or "80"
        if not local_port.isdigit() or not onion_port.isdigit():
            self.show_toast(t("widgets/tor_hidden_service_dialog.py:377:31"))
            return

        extra_lines = []
        if self.switch_dos.get_active():
            rate = self.entry_dos_rate.get_text().strip() or "25"
            burst = self.entry_dos_burst.get_text().strip() or "200"
            if rate.isdigit() and burst.isdigit():
                extra_lines += [
                    "HiddenServiceEnableIntroDoSDefense 1",
                    f"HiddenServiceEnableIntroDoSRatePerSec {rate}",
                    f"HiddenServiceEnableIntroDoSBurstPerSec {burst}",
                ]

        self._append_log(tf("widgets/tor_hidden_service_dialog.py:380:29", slug, local_port, onion_port))

        session = self.get_session()
        check_django_exposure_readiness(getattr(session, "project_root", None), self._append_log)

        def thread():
            nginx_port = local_port
            if is_nginx and not _has("nginx"):
                GLib.idle_add(lambda: self.show_toast(t("widgets/tor_hidden_service_dialog.py:pkg:nginx_missing_toast")))
                return
            if is_nginx:
                self._append_log(t("widgets/tor_hidden_service_dialog.py:nginx:5"))
                cfg = self.get_config()
                session = self.get_session()
                fallback_backend = getattr(session, "gunicorn_port", None) or getattr(session, "dev_port", None)
                ok_nginx, nginx_port = ensure_nginx_tor_frontend(
                    cfg, local_port=fallback_backend, nginx_port=int(local_port), log_cb=self._append_log,
                )
                if not ok_nginx:
                    GLib.idle_add(lambda: self.show_toast(t("widgets/tor_hidden_service_dialog.py:nginx:6")))
                    return

            ok, slug_used, hs_dir = expose_service_on_tor(raw_name, nginx_port, onion_port, self._append_log, extra_lines=extra_lines)
            if not ok:
                GLib.idle_add(lambda: self.show_toast(t("widgets/tor_hidden_service_dialog.py:385:57")))
                return
            self._append_log(t("widgets/tor_hidden_service_dialog.py:387:32"))
            GLib.idle_add(lambda: self.show_toast(tf("widgets/tor_hidden_service_dialog.py:388:54", slug_used)))
            GLib.idle_add(self._reload_services)
            addr = read_onion_address_sync(hs_dir, self._append_log)
            if addr:
                self._append_log(tf("widgets/tor_hidden_service_dialog.py:onion:found", slug_used, addr))
            else:
                self._append_log(tf("widgets/tor_hidden_service_dialog.py:394:37", slug_used))
            GLib.idle_add(self._reload_services)

        threading.Thread(target=thread, daemon=True).start()

    def _read_onion_address(self, name: str, hs_dir: str):
        def thread():
            try:
                proc = _run_privileged(["cat", f"{hs_dir}hostname"], log_cb=self._append_log, timeout=10)
                if proc.returncode == 0 and proc.stdout.strip():
                    addr = proc.stdout.strip()
                    self._append_log(f"🧅 {name} → {addr}")
                    GLib.idle_add(self._reload_services)
                else:
                    self._append_log(tf("widgets/tor_hidden_service_dialog.py:409:41", name))
            except Exception as e:
                self._append_log(f"❌ {e}")
        threading.Thread(target=thread, daemon=True).start()

    # ══════════════════════════════════════════════════════════════════
    # Nouvelle adresse (adresse compromise ou clés corrompues)
    # ══════════════════════════════════════════════════════════════════

    def _confirm_renew(self, name: str):
        dlg = Adw.AlertDialog(heading=tf("widgets/tor_hidden_service_dialog.py:renew:heading", name), body=t("widgets/tor_hidden_service_dialog.py:renew:body"))
        dlg.add_response("cancel", t("widgets/tor_hidden_service_dialog.py:keys:cancel"))
        dlg.add_response("renew", t("widgets/tor_hidden_service_dialog.py:renew:confirm"))
        dlg.set_response_appearance("renew", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.connect("response", lambda _d, r: self._renew_service(name) if r == "renew" else None)
        dlg.present(self)

    def _renew_service(self, name: str):
        self._append_log(tf("widgets/tor_hidden_service_dialog.py:renew:running", name))

        def thread():
            ok, ancienne, nouvelle = renew_onion_address(name, self._append_log)
            if ok:
                message = tf("widgets/tor_hidden_service_dialog.py:renew:done", name, ancienne or "?", nouvelle)
            else:
                message = tf("widgets/tor_hidden_service_dialog.py:renew:failed", name)
            self._append_log(message)
            GLib.idle_add(lambda: self.show_toast(message))
            GLib.idle_add(self._reload_services)

        threading.Thread(target=thread, daemon=True).start()

    # ══════════════════════════════════════════════════════════════════
    # Suppression
    # ══════════════════════════════════════════════════════════════════

    def _delete_service(self, name: str, hs_dir: str):
        self._append_log(tf("widgets/tor_hidden_service_dialog.py:419:29", name))

        @avec_verrou_torrc
        def thread():
            torrc_text = self._read_torrc()
            if not torrc_text:
                return
            new_text = self._remove_block(torrc_text, name)
            if not self._write_torrc(new_text):
                return
            forget_onion_backup(name)      # suppression voulue : l'adresse n'est plus imposée
            script = f"rm -rf {hs_dir}\nsystemctl restart tor\n"
            try:
                proc = _run_privileged(["bash", "-c", script], log_cb=self._append_log, timeout=30)
                self._append_log(proc.stdout + proc.stderr)
            except Exception as e:
                self._append_log(f"❌ {e}")
            GLib.idle_add(lambda: self.show_toast(tf("widgets/tor_hidden_service_dialog.py:432:54", name)))
            GLib.idle_add(self._reload_services)

        threading.Thread(target=thread, daemon=True).start()

    # ══════════════════════════════════════════════════════════════════
    # Liste des services
    # ══════════════════════════════════════════════════════════════════

    def _reload_services(self):
        def thread():
            text = self._read_torrc()
            services = self._parse_services(text) if text else []
            GLib.idle_add(lambda: self._render_services(services))
        threading.Thread(target=thread, daemon=True).start()
        return False

    def _render_services(self, services: list[dict]):
        child = self.services_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.services_box.remove(child)
            child = nxt

        if not services:
            self.services_box.append(Gtk.Label(
                label=t("widgets/tor_hidden_service_dialog.py:458:23"),
                xalign=0, css_classes=["dim-label"]))
            return

        for svc in services:
            row = Gtk.Frame()
            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            set_margins(inner, 8)
            row.set_child(inner)

            top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            top.append(Gtk.Label(label=f"🧅 {svc['name']}", css_classes=["heading"], xalign=0))
            top.append(Gtk.Box(hexpand=True))

            btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic")
            btn_refresh.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:473:42"))
            btn_refresh.connect("clicked", lambda *_b, s=svc: self._read_onion_address(s["name"], s["dir"] if s["dir"].endswith("/") else s["dir"] + "/"))
            top.append(btn_refresh)

            btn_export = Gtk.Button(icon_name="document-save-symbolic")
            btn_export.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:keys:export_tip"))
            btn_export.connect("clicked", lambda *_b, s=svc: self._export_keys_dialog(s["name"], s["dir"] if s["dir"].endswith("/") else s["dir"] + "/"))
            top.append(btn_export)

            btn_renew = Gtk.Button(icon_name="emblem-synchronizing-symbolic", css_classes=["destructive-action"])
            btn_renew.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:renew:tip"))
            btn_renew.connect("clicked", lambda *_b, s=svc: self._confirm_renew(s["name"]))
            top.append(btn_renew)

            btn_del = Gtk.Button(icon_name="user-trash-symbolic", css_classes=["destructive-action"])
            btn_del.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:478:38"))
            btn_del.connect("clicked", lambda *_b, s=svc: self._delete_service(s["name"], s["dir"] if s["dir"].endswith("/") else s["dir"] + "/"))
            top.append(btn_del)
            inner.append(top)

            inner.append(Gtk.Label(
                label=tf("widgets/tor_hidden_service_dialog.py:484:24", svc['local_port'], svc['onion_port']),
                xalign=0, css_classes=["dim-label"]))

            addr_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            addr_entry = Gtk.Entry(editable=False, hexpand=True, placeholder_text=t("widgets/tor_hidden_service_dialog.py:488:83"))
            addr_row.append(addr_entry)
            btn_copy = Gtk.Button(icon_name="edit-copy-symbolic")
            btn_copy.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:491:39"))
            btn_copy.connect("clicked", lambda *_b, e=addr_entry: self.get_clipboard().set(e.get_text()))
            addr_row.append(btn_copy)
            inner.append(addr_row)

            self._try_fill_hostname(svc, addr_entry)

            self.services_box.append(row)

    # ══════════════════════════════════════════════════════════════════
    # Export / Import des clés du service caché (réplication multi-machine)
    # ══════════════════════════════════════════════════════════════════

    def _export_keys_dialog(self, name: str, hs_dir: str):
        """Ouvre un FileChooserDialog pour choisir où enregistrer le bundle
        de clés (.tar.gz) du service caché `name`."""
        dlg = Gtk.FileChooserDialog(
            title=tf("widgets/tor_hidden_service_dialog.py:keys:export_dialog_title", name),
            transient_for=self,
            action=Gtk.FileChooserAction.SAVE,
        )
        dlg.add_button(t("widgets/tor_hidden_service_dialog.py:keys:cancel"), Gtk.ResponseType.CANCEL)
        dlg.add_button(t("widgets/tor_hidden_service_dialog.py:keys:save"), Gtk.ResponseType.ACCEPT)
        dlg.set_current_name(f"onion_keys_{name}.tar.gz")
        dlg.connect("response", lambda d, r: self._on_export_response(d, r, name, hs_dir))
        dlg.present()

    def _on_export_response(self, dlg, response, name: str, hs_dir: str):
        if response == Gtk.ResponseType.ACCEPT:
            dest = dlg.get_file().get_path()
            dlg.destroy()
            self._append_log(tf("widgets/tor_hidden_service_dialog.py:keys:exporting", name, dest))

            def thread():
                ok = export_onion_keys(hs_dir, dest, log_cb=self._append_log)
                msg = tf("widgets/tor_hidden_service_dialog.py:keys:export_ok", dest) if ok \
                    else t("widgets/tor_hidden_service_dialog.py:keys:export_fail")
                GLib.idle_add(lambda: self.show_toast(msg))
            threading.Thread(target=thread, daemon=True).start()
        else:
            dlg.destroy()

    def _import_keys_dialog(self):
        """Ouvre un FileChooserDialog pour sélectionner un bundle .tar.gz
        exporté, puis demande le nom du service à créer/restaurer."""
        dlg = Gtk.FileChooserDialog(
            title=t("widgets/tor_hidden_service_dialog.py:keys:import_dialog_title"),
            transient_for=self,
            action=Gtk.FileChooserAction.OPEN,
        )
        dlg.add_button(t("widgets/tor_hidden_service_dialog.py:keys:cancel"), Gtk.ResponseType.CANCEL)
        dlg.add_button(t("widgets/tor_hidden_service_dialog.py:keys:open"), Gtk.ResponseType.ACCEPT)
        f = Gtk.FileFilter()
        f.set_name("tar.gz")
        f.add_pattern("*.tar.gz")
        dlg.add_filter(f)
        dlg.connect("response", self._on_import_file_chosen)
        dlg.present()

    def _on_import_file_chosen(self, dlg, response):
        if response != Gtk.ResponseType.ACCEPT:
            dlg.destroy()
            return
        bundle_path = dlg.get_file().get_path()
        dlg.destroy()

        # Demander le nom/slug cible via un simple AlertDialog
        name_dlg = Adw.AlertDialog(
            heading=t("widgets/tor_hidden_service_dialog.py:keys:import_name_heading"),
            body=t("widgets/tor_hidden_service_dialog.py:keys:import_name_body"),
        )
        name_entry = Gtk.Entry(placeholder_text=t("widgets/tor_hidden_service_dialog.py:keys:import_name_placeholder"))
        name_dlg.set_extra_child(name_entry)
        name_dlg.add_response("cancel", t("widgets/tor_hidden_service_dialog.py:keys:cancel"))
        name_dlg.add_response("ok", t("widgets/tor_hidden_service_dialog.py:keys:import_btn"))
        name_dlg.set_response_appearance("ok", Adw.ResponseAppearance.SUGGESTED)
        name_dlg.connect("response", lambda d, r: self._on_import_name_chosen(d, r, bundle_path, name_entry))
        name_dlg.present(self)

    def _on_import_name_chosen(self, dlg, response, bundle_path: str, name_entry: Gtk.Entry):
        if response != "ok":
            return
        raw_name = name_entry.get_text().strip()
        if not raw_name:
            self.show_toast(t("widgets/tor_hidden_service_dialog.py:370:29"))
            return
        slug = _slugify(raw_name)
        self._append_log(tf("widgets/tor_hidden_service_dialog.py:keys:importing", slug, bundle_path))

        def thread():
            ok = import_onion_keys(bundle_path, slug, log_cb=self._append_log)
            if not ok:
                GLib.idle_add(lambda: self.show_toast(t("widgets/tor_hidden_service_dialog.py:keys:import_fail")))
                return
            # Pré-remplir le formulaire pour que l'utilisateur puisse
            # enregistrer le bloc torrc avec le même nom
            GLib.idle_add(lambda: self.entry_name.set_text(raw_name))
            GLib.idle_add(lambda: self.show_toast(
                tf("widgets/tor_hidden_service_dialog.py:keys:import_ok", slug)))
            GLib.idle_add(self._reload_services)
        threading.Thread(target=thread, daemon=True).start()

    def _try_fill_hostname(self, svc: dict, entry: Gtk.Entry):
        hs_dir = svc["dir"] if svc["dir"].endswith("/") else svc["dir"] + "/"

        def thread():
            try:
                proc = _run_privileged(["cat", f"{hs_dir}hostname"], timeout=8)
                if proc.returncode == 0 and proc.stdout.strip():
                    addr = proc.stdout.strip()
                    GLib.idle_add(lambda: entry.set_text(addr))
            except Exception:
                signaler_erreur()
        threading.Thread(target=thread, daemon=True).start()
