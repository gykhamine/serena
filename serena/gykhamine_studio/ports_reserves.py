"""ports_reserves — le port défini pour un serveur (Agent GY, Black Ops, serveurs Django) n'appartient qu'à lui (module pur, sans GTK).

Tout autre lancement ou réglage sur ce port est refusé, depuis la page comme depuis GTK. Seuls les ports réellement réglés comptent."""
from __future__ import annotations

from pathlib import Path

FIXES = (("agentgy_port", "Agent GY"), ("blackops_port", "Black Ops"))


def _port(valeur) -> int:
    try:
        p = int(str(valeur).strip())
    except (TypeError, ValueError):
        return 0
    return p if 1 <= p <= 65535 else 0


def proprietaire(cfg, port, sauf: str = "") -> str:
    """Nom du serveur qui détient ce port, "" s'il est libre. `sauf` : clé du demandeur ("agentgy_port", "blackops_port" ou "django:<place>")."""
    p = _port(port)
    if not p:
        return ""
    for cle, nom in FIXES:
        if cle != sauf and _port(cfg.get(cle)) == p:
            return nom
    liste = cfg.get("serveurs_django")
    for e in liste if isinstance(liste, list) else []:
        if isinstance(e, dict) and _port(e.get("port")) == p and f"django:{e.get('place')}" != sauf:
            return Path(str(e.get("dossier") or "Django")).name
    return ""
