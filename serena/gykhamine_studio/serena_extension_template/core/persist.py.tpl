"""Sauvegarde / lecture du journal dans api.storage (state.json de l'extension). Jamais d'exception : données illisibles = journal vide."""
from __future__ import annotations

from .model import Journal

KEY = "journal"
SCHEMA = 1   # à incrémenter si le format change (l'ancien format est alors simplement ignoré)


def load(storage, settings: dict, clock=None) -> Journal:
    raw = storage.get(KEY)
    kw = {"clock": clock} if clock else {}
    if isinstance(raw, dict) and raw.get("schema") == SCHEMA:
        try:
            return Journal.from_dict(raw, settings, **kw)
        except (TypeError, ValueError, AttributeError, KeyError):
            pass
    return Journal(settings, **kw)


def save(storage, journal: Journal) -> None:
    storage.set(KEY, {"schema": SCHEMA, **journal.to_dict()})
