"""cache_modules.py — listes de modules générées une fois, gardées sur disque et réutilisées par tous les éditeurs.

Une liste connue est rendue tout de suite. Si les paquets installés ont changé (date des dossiers
site-packages), elle est quand même rendue, puis régénérée en arrière-plan pour la frappe suivante."""
from __future__ import annotations

import hashlib
import importlib
import json
import os
import sys
import threading
from pathlib import Path

from .erreurs import journaliser_erreur

_VERROU = threading.Lock()
_LISTES: dict | None = None      # clé → [signature, éléments]
_EN_COURS: set = set()


def _fichier() -> Path:
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "gscode"
    ident = hashlib.sha1(f"{sys.executable}|{sys.version}".encode()).hexdigest()[:12]
    return base / f"modules_{ident}.json"


def _signature() -> str:
    dates = []
    for d in sys.path:
        if d.endswith(("site-packages", "dist-packages")):
            try:
                dates.append(f"{d}:{os.stat(d).st_mtime_ns}")
            except OSError:
                continue
    return "|".join(sorted(dates))


def _charger() -> dict:
    global _LISTES
    if _LISTES is None:
        try:
            _LISTES = json.loads(_fichier().read_text(encoding="utf-8"))
        except FileNotFoundError:
            _LISTES = {}
        except (OSError, ValueError):
            journaliser_erreur()
            _LISTES = {}
    return _LISTES


def _generer(cle: str, calculer, signature: str) -> list:
    elements = [tuple(e) for e in calculer()]
    if elements:        # une liste vide (module absent, import en échec) n'est pas mémorisée
        with _VERROU:
            _charger()[cle] = [signature, elements]
            try:
                f = _fichier()
                f.parent.mkdir(parents=True, exist_ok=True)
                tmp = f.with_name(f"{f.name}.{os.getpid()}.tmp")
                tmp.write_text(json.dumps(_LISTES), encoding="utf-8")
                os.replace(tmp, f)
            except OSError:
                journaliser_erreur()
    return elements


def _regenerer(cle: str, calculer, signature: str) -> None:
    try:
        importlib.invalidate_caches()
        _generer(cle, calculer, signature)
    except Exception:
        journaliser_erreur()
    finally:
        _EN_COURS.discard(cle)


def liste(cle: str, calculer) -> list:
    """Éléments mémorisés sous `cle`, sinon `calculer()` (une seule fois)."""
    signature = _signature()
    with _VERROU:
        entree = _charger().get(cle)
        perimee = bool(entree) and entree[0] != signature and cle not in _EN_COURS
        if perimee:
            _EN_COURS.add(cle)
    if not entree:
        return _generer(cle, calculer, signature)
    if perimee:
        threading.Thread(target=_regenerer, args=(cle, calculer, signature), daemon=True).start()
    return [tuple(e) for e in entree[1]]
