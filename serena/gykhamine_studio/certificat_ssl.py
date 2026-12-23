"""certificat_ssl — certificat auto-signé PERSISTANT.

L'original vit dans <dossier de travail>/ssl (seul dossier qui survit au redémarrage du système live) ; /etc/pki/nginx, lu par
Gunicorn, Uvicorn, Nginx et le serveur de fichiers, n'en reçoit qu'une copie, remise en place à chaque démarrage de Serena.
Module pur (ni GTK). `lancer(argv)` exécute une commande en root et renvoie un CompletedProcess."""
import ipaddress
import os
import subprocess
from pathlib import Path

CERT, CLE = "/etc/pki/nginx/server.crt", "/etc/pki/nginx/private/server.key"


def originaux() -> tuple[Path, Path]:
    from .config import work_subdir
    dossier = work_subdir("ssl")
    return dossier / "server.crt", dossier / "private" / "server.key"


def root_silencieux(argv: list) -> subprocess.CompletedProcess:
    """Root sans jamais de fenêtre de mot de passe (démarrage)."""
    return subprocess.run(argv if os.geteuid() == 0 else ["sudo", "-n", *argv], capture_output=True, text=True, timeout=30,
                          stdin=subprocess.DEVNULL)


def _exiger(r: subprocess.CompletedProcess) -> None:
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout or "").strip()[-300:] or f"code {r.returncode}")


def _valide(cert: Path, cle: Path) -> bool:
    """Paire présente et certificat valide encore 30 jours."""
    return cert.is_file() and cle.is_file() and subprocess.run(
        ["openssl", "x509", "-checkend", str(30 * 86400), "-noout", "-in", str(cert)], capture_output=True, timeout=30).returncode == 0


def _reprendre_existant(lancer) -> bool:
    """Aucun original : la paire déjà présente dans /etc est reprise telle quelle dans le dossier de travail."""
    cert, cle = originaux()
    if cert.is_file() and cle.is_file():
        return False
    lus = [lancer(["cat", chemin]) for chemin in (CERT, CLE)]
    if any(r.returncode != 0 or not r.stdout for r in lus):
        return False
    for chemin, r, mode in ((cert, lus[0], 0o644), (cle, lus[1], 0o600)):
        chemin.parent.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(chemin, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode), "w") as f:
            f.write(r.stdout)
    return True


def installer(lancer=root_silencieux) -> bool:
    """Copie l'original vers /etc/pki/nginx s'il diffère ; vrai si un fichier a changé. Sans original : rien n'est touché."""
    cert, cle = originaux()
    if not (cert.is_file() and cle.is_file()):
        return False
    change = False
    for source, cible, mode in ((cert, CERT, "644"), (cle, CLE, "600")):
        if lancer(["cmp", "-s", str(source), cible]).returncode != 0:
            _exiger(lancer(["install", "-D", "-m", mode, str(source), cible]))
            change = True
    if change and lancer(["systemctl", "is-active", "--quiet", "nginx"]).returncode == 0:
        _exiger(lancer(["systemctl", "reload", "nginx"]))
    return change


def assurer(domaine: str = "localhost", jours: int = 365, forcer: bool = False, lancer=root_silencieux) -> bool:
    """Original valide conservé, sinon généré dans le dossier de travail ; puis installé. Vrai s'il vient d'être généré."""
    cert, cle = originaux()
    if not forcer:
        _reprendre_existant(lancer)
    creer = forcer or not _valide(cert, cle)
    if creer:
        try:
            ipaddress.ip_address(domaine)
            premier = f"IP:{domaine}"
        except ValueError:
            premier = f"DNS:{domaine}"
        cle.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(cle.parent, 0o700)
        except OSError:
            pass   # clé FAT : pas de droits Unix
        neufs = [c.with_name(c.name + ".neuf") for c in (cert, cle)]   # un échec ne casse jamais la paire en place
        try:
            _exiger(subprocess.run(
                ["openssl", "req", "-x509", "-newkey", "rsa:4096", "-nodes", "-keyout", str(neufs[1]), "-out", str(neufs[0]),
                 "-days", str(jours), "-subj", f"/C=CG/ST=Brazzaville/L=Brazzaville/O=Gykhamine/OU=IT/CN={domaine}",
                 "-addext", f"subjectAltName={premier},DNS:localhost,IP:127.0.0.1"], capture_output=True, text=True, timeout=180))
            for neuf, final in zip(neufs, (cert, cle)):
                os.replace(neuf, final)
        finally:
            for neuf in neufs:
                neuf.unlink(missing_ok=True)
    installer(lancer)
    return creer


def restaurer() -> None:
    """Au démarrage : remet la copie système en place (ou met à l'abri une paire qui n'existe encore que dans /etc)."""
    if not _reprendre_existant(root_silencieux):
        installer()
