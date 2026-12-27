"""Serena se relance en root dès le démarrage (module sans dépendance, appelé avant tout import GTK).
GSC_SANS_ROOT=1 désactive l'élévation."""
from __future__ import annotations
import os
import shutil
import stat
import subprocess
import sys
import threading
import time

_MARQUE = "GSC_ELEVATION_TENTEE"      # anti-boucle
_VARS = ("HOME", "PATH", "LANG", "LANGUAGE", "DISPLAY", "XAUTHORITY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR",
         "XDG_SESSION_TYPE", "XDG_CURRENT_DESKTOP", "XDG_DATA_DIRS", "DBUS_SESSION_BUS_ADDRESS", "PYTHONPATH", "VIRTUAL_ENV")


def commande_root() -> list[str] | None:
    """Commande qui relance ce même programme en root ; None si ni sudo ni pkexec ne sont utilisables."""
    env = [f"{k}={v}" for k, v in os.environ.items() if k in _VARS or k.startswith(("GSC_", "LC_"))]
    env.append(f"{_MARQUE}=1")
    suite = ["env", "-C", os.getcwd(), *env, sys.executable, *sys.orig_argv[1:]]   # pkexec change de dossier : -C le rétablit
    if shutil.which("sudo"):
        if subprocess.run(["sudo", "-n", "true"], capture_output=True, timeout=10).returncode == 0:
            return ["sudo", "-n", *suite]
        if sys.stdin is not None and sys.stdin.isatty():
            return ["sudo", *suite]                    # mot de passe saisi dans le terminal
    if shutil.which("pkexec"):
        return ["pkexec", *suite]                      # fenêtre d'authentification
    return None


def prendre_les_droits() -> None:
    """Remplace le processus par sa version root. Sans moyen d'élévation, continue en utilisateur."""
    if os.geteuid() == 0 or os.environ.get("GSC_SANS_ROOT") or os.environ.get(_MARQUE):
        return
    try:
        cmd = commande_root()
        if cmd:
            os.execvp(cmd[0], cmd)
    except (OSError, subprocess.SubprocessError) as e:
        print(f"Élévation en root impossible : {e}", file=sys.stderr)


_DEJA_REPARES: set = set()      # une seule tentative par dossier : jamais de fenêtre d'authentification en boucle


def reprendre(dossier) -> bool:
    """Accès refusé : le dossier et son contenu reviennent à l'utilisateur courant (sudo -n, sinon pkexec)."""
    d = os.path.realpath(dossier)
    if d in _DEJA_REPARES:
        return False
    _DEJA_REPARES.add(d)
    cmd = ["sh", "-c", 'chown -R "$1" "$2" && chmod -R u+rwX "$2"', "sh", f"{os.getuid()}:{os.getgid()}", d]
    try:
        if os.geteuid() != 0:
            sans_mdp = shutil.which("sudo") and subprocess.run(["sudo", "-n", "true"], capture_output=True, timeout=10).returncode == 0
            cmd = (["sudo", "-n"] if sans_mdp else ["pkexec"]) + cmd
        return subprocess.run(cmd, capture_output=True, timeout=120).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def diagnostic(dossier) -> str:
    """Qui écrit, et à qui est le dossier : ajouté au message quand la réparation ne suffit pas."""
    try:
        s = os.stat(dossier)
        return f"Serena uid={os.geteuid()}, dossier uid={s.st_uid} mode={s.st_mode & 0o777:o}"
    except OSError as e:
        return f"Serena uid={os.geteuid()}, dossier illisible ({e.strerror})"


# ── Propriétaire unique ──────────────────────────────────────────────────────────────────────────────
# Serena tourne en root, mais tout ce qu'elle crée appartient à l'utilisateur de la session (gy).

def proprietaire() -> tuple[int, int] | None:
    """(uid, gid) de celui qui a lancé Serena ; None si on ne sait pas, ou si on n'est pas root."""
    if os.geteuid() != 0:
        return None
    ident = os.environ.get("SUDO_UID") or os.environ.get("PKEXEC_UID") or ""
    try:
        import pwd
        p = pwd.getpwuid(int(ident)) if ident.isdigit() and ident != "0" else pwd.getpwnam("gy")
    except (KeyError, ValueError):
        return None
    return p.pw_uid, p.pw_gid


def unifier(dossier, uid: int, gid: int) -> int:
    """Donne à (uid, gid) ce qui appartient à root sous `dossier`. Les autres comptes (postgres, tor...) gardent leurs fichiers ;
    ni lien suivi, ni fichier à plusieurs liens, ni autre disque monté dedans. Retourne le nombre d'éléments repris."""
    racine, n = os.path.realpath(dossier), 0
    if racine.count(os.sep) < 2 or not os.path.isdir(racine):
        return 0
    disque = os.stat(racine).st_dev
    if os.stat(racine).st_uid == 0:
        try:
            os.chown(racine, uid, gid); n += 1
        except OSError:
            pass
    for _chemin, dossiers, fichiers, fd in os.fwalk(racine, follow_symlinks=False):
        garder = []
        for nom in dossiers + fichiers:
            try:
                s = os.stat(nom, dir_fd=fd, follow_symlinks=False)
                if s.st_dev != disque:
                    continue
                if nom in dossiers:
                    garder.append(nom)
                if s.st_uid == 0 and (stat.S_ISDIR(s.st_mode) or s.st_nlink == 1):
                    os.chown(nom, uid, gid, dir_fd=fd, follow_symlinks=False); n += 1
            except OSError:
                pass        # disparu entre-temps, ou disque sans droits Unix
        dossiers[:] = garder
    return n


_VEILLE: list = []


def veiller(dossier_de_travail) -> None:
    """Passage immédiat, puis conf toutes les 5 s et tout le dossier de travail toutes les 30 s. `dossier_de_travail` : fonction."""
    qui = proprietaire()
    if not qui or _VEILLE:
        return
    os.environ.setdefault("SUDO_UID", str(qui[0]))      # git en root accepte alors les dépôts de cet utilisateur
    os.environ.setdefault("SUDO_GID", str(qui[1]))

    def boucle():
        tour = 0
        while True:
            d = dossier_de_travail()
            if d:
                unifier(d if tour % 6 == 0 else os.path.join(d, "conf"), *qui)
            tour += 1
            time.sleep(5)

    _VEILLE.append(threading.Thread(target=boucle, daemon=True, name="proprietaire-unique"))
    _VEILLE[0].start()
