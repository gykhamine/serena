"""Contenu piloté par les données : véhicules et circuits décrits en JSON (content/vehicles.json, content/tracks.json).

Ajouter un véhicule ou un circuit = ajouter une entrée au JSON, sans toucher au code. Les addons peuvent aussi en
enregistrer à la volée (api.register_vehicle / api.register_track). Pur Python.
"""
from __future__ import annotations

import json
from pathlib import Path

from .physics import VehicleSpec
from .track import TrackSpec
from . import i18n

DOSSIER = Path(__file__).resolve().parent.parent / "content"


def _lire(nom: str) -> list[dict]:
    try:
        data = json.loads((DOSSIER / nom).read_text(encoding="utf-8"))
        return [d for d in data if isinstance(d, dict) and d.get("id")] if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def libelle(d: dict) -> str:
    """Nom affiché : `name_key` (traduit par i18n/*.json) sinon `name` littéral sinon l'identifiant."""
    return i18n.t(d["name_key"]) if d.get("name_key") else str(d.get("name") or d["id"])


def load_vehicles(extra: list[dict] | None = None) -> list[VehicleSpec]:
    return [VehicleSpec.from_dict({**d, "name": libelle(d)}) for d in _lire("vehicles.json") + list(extra or [])]


def load_tracks(extra: list[dict] | None = None) -> list[TrackSpec]:
    return [TrackSpec.from_dict({**d, "name": libelle(d)}) for d in _lire("tracks.json") + list(extra or [])]
