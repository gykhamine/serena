"""Abonnement aux événements de Serena (bus d'événements : file.*, editor.tab_*, project.*).

Les callbacks tournent sur le thread GTK (le relais les remet en tâche différée) : on peut donc toucher le journal et l'interface sans verrou.
"""
from __future__ import annotations

from ..core.model import EVENT_KINDS


def make_handler(journal, on_change):
    def handler(evt: dict) -> None:
        typ = str(evt.get("type", ""))
        data = evt.get("data") or {}
        if typ == "project.opened":
            journal.open_project(str(data.get("path", "")), str(data.get("name", "")))
            return on_change()
        if typ == "project.closed":
            journal.close_project()
            return on_change()
        kind = EVENT_KINDS.get(typ)
        if kind is None:   # project.updated, types futurs… : ignorés sans bruit
            return
        ts = evt.get("ts")
        path = str(data.get("path") or data.get("file") or "")
        if journal.record(kind, path, ts=ts if isinstance(ts, (int, float)) else None):
            on_change()
    return handler


def subscribe(api, journal, on_change):
    """Trois abonnements à motifs (« * » et « famille.* » acceptés) ; le relais les retire seul à la désactivation."""
    h = make_handler(journal, on_change)
    return [api.on("file.*", h), api.on("editor.tab_*", h), api.on("project.*", h)]
