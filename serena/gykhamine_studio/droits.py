"""Serena se relance en root dès le démarrage (module sans dépendance, appelé avant tout import GTK).
GSC_SANS_ROOT=1 désactive l'élévation."""
from __future__ import annotations
import os
import shutil
import subprocess
import sys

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
