"""live_restore — restauration au démarrage des réglages que git et Docker lisent HORS du dossier de travail.

Système live : rien n'est persistant sauf le dossier de travail ; ~/.gitconfig, ~/.docker et /etc/docker/daemon.json sont vides à chaque
démarrage. Les exemplaires de référence vivent dans le dossier de travail (git_support.credentials_file, docker_support.client_config_dir,
docker_support.daemon_json_master) ; ce module les remet en place tout seul, sans clic :
  - git    : `credential.helper` du fichier de jetons déclaré dans ~/.gitconfig (le terminal intégré et les scripts le reprennent) ;
  - docker : DOCKER_CONFIG = <dossier de travail>/docker/config pour tout le processus (donc le terminal intégré : `docker login` y écrit) ;
  - docker : daemon.json du système rétabli depuis l'exemplaire du dossier de travail (data-root forcé au dossier configuré), démon redémarré
             seulement si ce fichier a changé et que le démon tourne (root uniquement : sinon le bouton data-root du Control Panel reste).
  - SSL    : certificat de <dossier de travail>/ssl recopié dans /etc/pki/nginx (certificat_ssl).
Module pur (ni GTK) ; ne lève jamais. Appelé par app/core.py::_on_work_dir_confirmed."""
import json
import os
import shutil
import subprocess
import threading
from pathlib import Path

from .erreurs import signaler_erreur


def _lire(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _ecrire(p, data):
    """True si le fichier a changé (contenu différent ou absent)."""
    texte = json.dumps(data, indent=2)
    p = Path(p)
    try:
        if p.is_file() and p.read_text(encoding="utf-8") == texte:
            return False
    except OSError:
        signaler_erreur()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(texte, encoding="utf-8")
    return True


def _docker_environnement(cfg):
    from . import docker_support as ds
    reglage = str(cfg.get("docker_client_config_path") or "").strip()
    if os.environ.get("DOCKER_CONFIG") or (reglage and reglage != ds.DEFAULTS["docker_client_config_path"]):
        return   # DOCKER_CONFIG imposé de l'extérieur ou chemin réglé à la main : respectés
    d = ds.client_config_dir(cfg)
    if d:
        os.environ["DOCKER_CONFIG"] = str(d)


def _docker_daemon(cfg):
    if os.geteuid() != 0 or not shutil.which("docker"):
        return
    from . import docker_support as ds
    master, wanted = ds.daemon_json_master(cfg), ds.data_root(cfg)
    systeme = ds.resolve(cfg)["docker_daemon_json_path"][0]
    if not master:
        return
    voulu = _lire(master)
    if voulu is None:
        voulu = _lire(systeme)
    if voulu is None:
        voulu = {}
    if not isinstance(voulu, dict):
        return   # fichier que nous ne savons pas fusionner : rien n'est touché
    if wanted:
        voulu["data-root"] = wanted
        Path(wanted).mkdir(parents=True, exist_ok=True)
    if not voulu:
        return
    _ecrire(master, voulu)
    if _ecrire(systeme, voulu) and shutil.which("systemctl"):
        actif = subprocess.run(["systemctl", "is-active", "--quiet", "docker"], timeout=15).returncode == 0
        if actif:
            subprocess.run(["systemctl", "restart", "docker"], capture_output=True, timeout=180)


def _git():
    git = shutil.which("git")
    if git:
        from . import git_support
        git_support.ensure_global_helper(git)


def _travail(cfg):
    for etape in (_git, lambda: _docker_daemon(cfg)):
        try:
            etape()
        except Exception:
            signaler_erreur()


def restaurer(cfg):
    """DOCKER_CONFIG tout de suite (les terminaux créés ensuite en héritent), le reste en arrière-plan (sous-processus, redémarrage du démon)."""
    cfg = dict(cfg or {})
    try:
        _docker_environnement(cfg)
    except Exception:
        signaler_erreur()
    try:
        from . import certificat_ssl   # tout de suite : les serveurs relancés au démarrage lisent le certificat
        certificat_ssl.restaurer()
    except Exception:
        signaler_erreur()
    threading.Thread(target=_travail, args=(cfg,), daemon=True).start()
