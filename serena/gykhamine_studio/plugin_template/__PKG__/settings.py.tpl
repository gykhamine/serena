"""Réglages du plugin, persistés dans data/settings.json (dossier exclu de l'archive .zip). Pur Python."""
from __future__ import annotations

import json
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FICHIER = RACINE / "data" / "settings.json"
DEFAUTS = {"vehicle": "sport", "track": "circuit", "camera": "follow", "zoom": 1.0, "laps": 3, "autopilot_skill": 0.9}


def load() -> dict:
    try:
        data = json.loads(FICHIER.read_text(encoding="utf-8"))
        return {**DEFAUTS, **(data if isinstance(data, dict) else {})}
    except (OSError, ValueError):
        return dict(DEFAUTS)


def save(data: dict) -> bool:
    try:
        FICHIER.parent.mkdir(parents=True, exist_ok=True)
        FICHIER.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return True
    except OSError:
        return False   # dossier en lecture seule (système live) : les réglages ne sont simplement pas gardés
