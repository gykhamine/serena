"""Mise en veille de la machine du serveur, demandée depuis la page (état du serveur)."""
from __future__ import annotations

import os
import subprocess
import threading

DELAI = 1.5      # la réponse doit partir avant l'endormissement
_COMMANDE = ["systemctl", "suspend", "--no-ask-password"]
_PEUT = ["busctl", "call", "org.freedesktop.login1", "/org/freedesktop/login1", "org.freedesktop.login1.Manager", "CanSuspend"]


def _lancer(commande: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(commande, capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL)


def commande_veille() -> list[str] | None:
    """La commande qui endormira la machine sans rien demander à l'écran, ou None si aucune n'est permise."""
    try:
        reponse = _lancer(_PEUT).stdout
        if '"yes"' in reponse or os.geteuid() == 0 and '"na"' not in reponse:
            return _COMMANDE
        if '"na"' not in reponse and _lancer(["sudo", "-n", "-l", *_COMMANDE]).returncode == 0:
            return ["sudo", "-n", *_COMMANDE]
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def endormir(commande: list[str], sur_erreur) -> None:
    def agir():
        try:
            r = _lancer(commande)
            if r.returncode:
                sur_erreur(RuntimeError(r.stderr.strip() or f"code {r.returncode}"))
        except (OSError, subprocess.SubprocessError) as exc:
            sur_erreur(exc)
    minuteur = threading.Timer(DELAI, agir)
    minuteur.daemon = True
    minuteur.start()
