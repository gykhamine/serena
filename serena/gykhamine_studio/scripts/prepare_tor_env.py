#!/usr/bin/env python3
"""
prepare_tor_env.py — Prépare l'environnement système Tor pour le module
"service caché / relais" de Serena (tor_hidden_service_dialog.py,
tor_relay_dialog.py, control_panel.py).

Corrige notamment l'échec systemd observé :
    "Failed to set up mount namespacing: /var/log/tor: No such file or directory"
    "Failed at step NAMESPACE spawning /usr/bin/tor" (code 226/NAMESPACE)

À lancer une fois (ou après une réinstallation du paquet tor), avant
d'utiliser les boutons "Service caché" / "Relais" dans le panneau de
contrôle de l'app.

Usage : sudo python3 prepare_tor_env.py
"""
from __future__ import annotations

import glob
import grp
import os
import pwd
import shutil
import subprocess
import sys

TORRC_PATH = "/etc/tor/torrc"
REQUIRED_DIRS = {
    "/var/log/tor": 0o750,   # <- manquant : cause du NAMESPACE/226
    "/run/tor": 0o750,
    "/var/lib/tor": 0o700,
}
CANDIDATE_TOR_USERS = ["toranon", "debian-tor", "tor", "_tor"]


def log(msg: str) -> None:
    print(f"\033[1;34m[*]\033[0m {msg}")


def ok(msg: str) -> None:
    print(f"\033[1;32m[OK]\033[0m {msg}")


def warn(msg: str) -> None:
    print(f"\033[1;33m[!]\033[0m {msg}")


def err(msg: str) -> None:
    print(f"\033[1;31m[ERREUR]\033[0m {msg}", file=sys.stderr)


def run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, **kwargs)


def require_root() -> None:
    if os.geteuid() != 0:
        err("Ce script doit être lancé en root (sudo python3 prepare_tor_env.py).")
        sys.exit(1)


def ensure_tor_installed() -> None:
    if shutil.which("tor"):
        version = run(["tor", "--version"]).stdout.splitlines()
        ok(f"Paquet tor déjà installé ({version[0] if version else 'version inconnue'}).")
        return

    log("Paquet tor absent, installation...")
    if shutil.which("dnf"):
        cmd = ["dnf", "install", "-y", "tor"]
    elif shutil.which("apt-get"):
        run(["apt-get", "update"])
        cmd = ["apt-get", "install", "-y", "tor"]
    elif shutil.which("pacman"):
        cmd = ["pacman", "-Sy", "--noconfirm", "tor"]
    else:
        err("Gestionnaire de paquets non reconnu. Installe 'tor' manuellement.")
        sys.exit(1)

    proc = run(cmd)
    if proc.returncode != 0:
        err(f"Échec de l'installation de tor :\n{proc.stderr}")
        sys.exit(1)
    ok("tor installé.")


def detect_tor_user() -> str:
    for candidate in CANDIDATE_TOR_USERS:
        try:
            pwd.getpwnam(candidate)
            ok(f"Utilisateur du démon Tor détecté : {candidate}")
            return candidate
        except KeyError:
            continue
    err("Aucun utilisateur système tor trouvé (toranon / debian-tor / tor / _tor).")
    err("Le paquet tor a-t-il bien créé son utilisateur dédié à l'installation ?")
    sys.exit(1)


def chown_path(path: str, user: str, recursive: bool = False) -> None:
    uid = pwd.getpwnam(user).pw_uid
    try:
        gid = grp.getgrnam(user).gr_gid
    except KeyError:
        gid = uid  # groupe du même nom absent : on retombe sur le gid = uid

    if recursive:
        for root, dirs, files in os.walk(path):
            os.chown(root, uid, gid)
            for name in dirs + files:
                os.chown(os.path.join(root, name), uid, gid)
    else:
        os.chown(path, uid, gid)


def ensure_required_dirs(tor_user: str) -> None:
    for directory, mode in REQUIRED_DIRS.items():
        if not os.path.isdir(directory):
            log(f"Création de {directory} (absent)")
            os.makedirs(directory, exist_ok=True)
        chown_path(directory, tor_user)
        os.chmod(directory, mode)
        ok(f"{directory} prêt (owner={tor_user}, mode={oct(mode)})")


def fix_hidden_service_dirs(tor_user: str) -> None:
    for hs_dir in glob.glob("/var/lib/tor/gscode_*"):
        if not os.path.isdir(hs_dir):
            continue
        chown_path(hs_dir, tor_user, recursive=True)
        os.chmod(hs_dir, 0o700)
        ok(f"HiddenServiceDir corrigé : {hs_dir}")


def ensure_torrc() -> None:
    if not os.path.isfile(TORRC_PATH):
        log(f"{TORRC_PATH} absent, création d'un fichier minimal.")
        open(TORRC_PATH, "a").close()
    os.chown(TORRC_PATH, 0, 0)
    os.chmod(TORRC_PATH, 0o644)
    ok(f"{TORRC_PATH} prêt.")


def verify_config(tor_user: str) -> None:
    log("Validation de la configuration Tor (tor --verify-config)...")
    proc = run(["runuser", "-u", tor_user, "--", "tor", "--verify-config", "-f", TORRC_PATH])
    if proc.returncode == 0:
        ok("Configuration valide.")
    else:
        warn("tor --verify-config a remonté des avertissements/erreurs :")
        print(proc.stdout + proc.stderr)


def restart_tor_service() -> None:
    run(["systemctl", "daemon-reload"])
    run(["systemctl", "enable", "tor.service"])

    log("Redémarrage de tor.service...")
    proc = run(["systemctl", "restart", "tor.service"])
    if proc.returncode != 0:
        err("Échec du redémarrage de tor.service — voir : journalctl -xeu tor.service")
        sys.exit(1)

    status = run(["systemctl", "is-active", "tor.service"]).stdout.strip()
    if status == "active":
        ok("tor.service actif.")
    else:
        err(f"tor.service ne reste pas actif (état: {status}) — voir : journalctl -xeu tor.service")
        sys.exit(1)


def main() -> None:
    require_root()
    ensure_tor_installed()
    tor_user = detect_tor_user()
    ensure_required_dirs(tor_user)
    fix_hidden_service_dirs(tor_user)
    ensure_torrc()
    verify_config(tor_user)
    restart_tor_service()

    print()
    ok(f"Environnement Tor prêt pour Serena (utilisateur : {tor_user}).")
    print("  Tu peux maintenant utiliser les boutons Service caché / Relais dans le panneau de contrôle.")


if __name__ == "__main__":
    main()
