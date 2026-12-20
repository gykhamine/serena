"""Modèle du journal : une SESSION = ce qui s'est passé pendant qu'un projet était ouvert. Pur Python.

Journal  = la session en cours + l'historique résumé des sessions précédentes + les réglages.
Session  = compteurs par type d'événement, enregistrements par fichier, chronologie plafonnée.
Tout est sérialisable en JSON simple (to_dict / from_dict) pour tenir dans le stockage persistant de l'extension (api.storage).
"""
from __future__ import annotations

import copy
import fnmatch
import time

# Types d'événements Serena -> « genre » du journal (voir event_bus.KNOWN_EVENTS pour le catalogue de l'application).
EVENT_KINDS = {
    "file.saved": "saved",
    "file.created": "created",
    "file.deleted": "deleted",
    "file.renamed": "renamed",
    "file.changed": "changed",
    "editor.tab_opened": "tab_opened",
    "editor.tab_closed": "tab_closed",
}
KINDS = tuple(EVENT_KINDS.values()) + ("toast",)   # « toast » : alimenté seulement par la démonstration api.after (features/demo_wrap.py)

# Réglages par défaut. Surcharge : extension.json (« settings »), puis la clé « settings » de state.json (voir README §5).
DEFAULTS: dict = {
    "track": ["saved", "created", "deleted", "renamed", "tab_opened"],   # genres comptés (« changed » est bavard : désactivé)
    "ignore": ["*/.git/*", "*/__pycache__/*", "*.pyc", "*.swp", "*~"],   # motifs fnmatch sur le chemin complet
    "max_entries": 500,        # chronologie gardée en mémoire et sur disque
    "max_history": 20,         # sessions précédentes résumées
    "max_files": 2000,         # fichiers distincts suivis pour « les plus enregistrés »
    "autosave_s": 60,          # sauvegarde périodique (secondes)
    "export_dir": "exports",   # sous-dossier du projet pour l'export Markdown
    "accel_summary": "<Ctrl><Alt>j",   # raccourci de la commande « résumé » ("" = aucun)
    "demo_wrap": False,        # démonstration de api.after (compte les notifications de Serena)
}


def merge_settings(*couches) -> dict:
    """Défauts + couches successives (la dernière gagne). Une valeur de mauvais type est ignorée : jamais d'exception, jamais de réglage cassé."""
    out = copy.deepcopy(DEFAULTS)
    for c in couches:
        if not isinstance(c, dict):
            continue
        for cle, defaut in DEFAULTS.items():
            if cle not in c:
                continue
            v = c[cle]
            if isinstance(defaut, bool):
                ok = isinstance(v, bool)
            elif isinstance(defaut, int):
                ok = isinstance(v, int) and not isinstance(v, bool) and v >= 1
            elif isinstance(defaut, list):
                ok = isinstance(v, list) and all(isinstance(x, str) for x in v)
            else:
                ok = isinstance(v, str)
            if ok:
                out[cle] = list(v) if isinstance(v, list) else v
    return out


class Session:
    def __init__(self, project: str = "", name: str = "", started: float | None = None, clock=time.time):
        self.project, self.name = project, name
        self.started = clock() if started is None else started
        self.ended: float | None = None
        self.entries: list[dict] = []        # {"ts", "kind", "path", "extra"}
        self.counts: dict[str, int] = {}     # genre -> nombre
        self.per_file: dict[str, int] = {}   # chemin -> nombre d'enregistrements

    @property
    def total(self) -> int:
        return sum(self.counts.values())

    @property
    def last_ts(self) -> float:
        return self.entries[-1]["ts"] if self.entries else self.started

    def add(self, kind: str, path: str, ts: float, extra: str, max_entries: int, max_files: int) -> None:
        self.counts[kind] = self.counts.get(kind, 0) + 1
        if kind == "saved" and path:
            self.per_file[path] = self.per_file.get(path, 0) + 1
            if len(self.per_file) > max_files:   # on oublie les fichiers les moins enregistrés
                exces = len(self.per_file) - max_files
                for p, _ in sorted(self.per_file.items(), key=lambda kv: (kv[1], kv[0]))[:exces]:
                    del self.per_file[p]
        self.entries.append({"ts": ts, "kind": kind, "path": path, "extra": extra})
        if len(self.entries) > max_entries:
            del self.entries[: len(self.entries) - max_entries]

    def top_files(self, n: int = 5) -> list[tuple[str, int]]:
        return sorted(self.per_file.items(), key=lambda kv: (-kv[1], kv[0]))[:n]

    def duration(self, now: float) -> float:
        return max(0.0, (self.ended if self.ended is not None else now) - self.started)

    def summary(self) -> dict:
        """Résumé compact gardé dans l'historique une fois la session terminée."""
        return {"name": self.name, "project": self.project, "started": self.started, "ended": self.ended,
                "total": self.total, "counts": dict(self.counts), "top": [list(x) for x in self.top_files(5)]}

    def to_dict(self) -> dict:
        return {"project": self.project, "name": self.name, "started": self.started, "ended": self.ended,
                "entries": list(self.entries), "counts": dict(self.counts), "per_file": dict(self.per_file)}

    @classmethod
    def from_dict(cls, d: dict, clock=time.time) -> "Session":
        s = cls(project=str(d.get("project", "")), name=str(d.get("name", "")),
                started=float(d["started"]) if isinstance(d.get("started"), (int, float)) else None, clock=clock)
        s.ended = float(d["ended"]) if isinstance(d.get("ended"), (int, float)) else None
        s.entries = [e for e in d.get("entries", []) if isinstance(e, dict) and "kind" in e and "ts" in e]
        s.counts = {str(k): int(v) for k, v in dict(d.get("counts", {})).items()}
        s.per_file = {str(k): int(v) for k, v in dict(d.get("per_file", {})).items()}
        return s


class Journal:
    def __init__(self, settings: dict | None = None, clock=time.time):
        self.settings = merge_settings(settings)
        self.clock = clock
        self.current = Session(clock=clock)
        self.history: list[dict] = []

    # ── filtrage ────────────────────────────────────────────────────────────────
    def is_ignored(self, path: str) -> bool:
        return bool(path) and any(fnmatch.fnmatch(path, motif) for motif in self.settings["ignore"])

    def record(self, kind: str, path: str = "", ts: float | None = None, extra: str = "") -> bool:
        """Compte l'événement s'il est suivi et non ignoré. Vrai si quelque chose a changé."""
        if kind not in self.settings["track"] or self.is_ignored(path):
            return False
        self.current.add(kind, path, self.clock() if ts is None else float(ts), extra,
                         self.settings["max_entries"], self.settings["max_files"])
        return True

    # ── cycle de vie des sessions ───────────────────────────────────────────────
    def archive_current(self) -> None:
        """Range la session en cours dans l'historique (si elle contient quelque chose). Fin = dernière activité."""
        if self.current.total == 0:
            return
        self.current.ended = self.current.last_ts
        self.history.append(self.current.summary())
        del self.history[: max(0, len(self.history) - self.settings["max_history"])]

    def open_project(self, path: str, name: str = "") -> None:
        self.archive_current()
        nom = name or str(path).rstrip("/").rsplit("/", 1)[-1]
        self.current = Session(project=str(path), name=nom, clock=self.clock)

    def close_project(self) -> None:
        self.archive_current()
        self.current = Session(clock=self.clock)

    def reset(self) -> None:
        """Nouvelle session sur le même projet ; l'ancienne reste dans l'historique (rien n'est jamais perdu)."""
        self.archive_current()
        self.current = Session(project=self.current.project, name=self.current.name, clock=self.clock)

    # ── sérialisation ───────────────────────────────────────────────────────────
    def to_dict(self) -> dict:
        return {"current": self.current.to_dict(), "history": list(self.history)}

    @classmethod
    def from_dict(cls, d: dict, settings: dict | None = None, clock=time.time) -> "Journal":
        j = cls(settings, clock)
        j.current = Session.from_dict(dict(d.get("current", {})), clock)
        j.history = [h for h in d.get("history", []) if isinstance(h, dict)][-j.settings["max_history"]:]
        return j
