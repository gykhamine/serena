"""Ouverture des journaux de Serena sans erreur de permission (module pur).
Cause visée : un passage en root (sudo, pkexec) crée le journal au nom de root, puis Serena en utilisateur ne peut plus y écrire."""
from __future__ import annotations
import os
import stat
import subprocess
from pathlib import Path


def _ouvrir_en_root(chemin: Path, mode: str, options: dict):
    """En root : le journal et son dossier reviennent au propriétaire du dossier de travail. Jamais à travers un lien."""
    dossier = chemin.parent
    maitre = os.stat(dossier.parent)
    if not dossier.is_symlink():
        os.chown(dossier, maitre.st_uid, maitre.st_gid, follow_symlinks=False)
    drapeaux = os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | (os.O_APPEND if "a" in mode else os.O_TRUNC)
    fd = os.open(chemin, drapeaux, 0o644)
    if os.fstat(fd).st_nlink == 1:
        os.fchown(fd, maitre.st_uid, maitre.st_gid)
    return os.fdopen(fd, mode, **options)


def _rendre_les_droits(chemin: Path):
    """Rend le dossier du journal et le journal à l'utilisateur courant, sur place. chmod s'ils sont à lui,
    sinon « sudo -n chown » (sans demande de mot de passe : sans effet si sudo en exige un)."""
    etrangers = []
    for p, droits in ((chemin.parent, 0o700), (chemin, 0o600)):
        try:
            infos = os.lstat(p)
            if stat.S_ISLNK(infos.st_mode):
                continue
            if infos.st_uid == os.geteuid():
                os.chmod(p, stat.S_IMODE(infos.st_mode) | droits)
            else:
                etrangers.append(str(p))
        except OSError:
            pass      # absent, ou caché par un dossier encore fermé
    if etrangers:
        try:
            subprocess.run(["sudo", "-n", "chown", "-h", f"{os.geteuid()}:{os.getegid()}", "--", *etrangers],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
        except (OSError, subprocess.SubprocessError):
            return
        _rendre_les_droits(chemin) if all(os.lstat(p).st_uid == os.geteuid() for p in etrangers) else None


def ouvrir(chemin, mode: str = "a", **options):
    """open() pour un journal (mode « a », « ab » ou « w »). Accès refusé : les droits sont réparés puis on réessaie.
    Le journal reste toujours à sa place ; si la réparation est impossible, PermissionError comme open()."""
    chemin = Path(chemin)
    if "b" not in mode:
        options.setdefault("encoding", "utf-8")
    if os.geteuid() == 0:
        return _ouvrir_en_root(chemin, mode, options)
    try:
        return open(chemin, mode, **options)
    except PermissionError:
        _rendre_les_droits(chemin)
        return open(chemin, mode, **options)
