"""pont_serveur — côté Serena de `import serena` (pont/serena.py) : résout un chemin et l'exécute sur la boucle GTK.

Réservé à l'API interne (scripts lancés par Serena), jamais à l'API réseau. Tests : tests/test_pont.py"""
from __future__ import annotations

import importlib
import itertools
import json
import threading

_refs: dict = {}
_numero = itertools.count(1)
MAX_REFS = 1000
RACINES = {"app": lambda a: a, "panneau": lambda a: a.control_panel, "fichiers": lambda a: a.file_panel}


def _sortie(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, (list, tuple, set)):
        return [_sortie(x) for x in v]
    if isinstance(v, dict) and all(isinstance(k, str) for k in v):
        return {k: _sortie(x) for k, x in v.items()}
    n = next(_numero)
    _refs[n] = v
    while len(_refs) > MAX_REFS:
        _refs.pop(next(iter(_refs)))
    return {"__ref__": n, "type": type(v).__name__}


def _entree(v):
    if isinstance(v, list):
        return [_entree(x) for x in v]
    if isinstance(v, dict):
        return _refs[v["__ref__"]] if "__ref__" in v else {k: _entree(x) for k, x in v.items()}
    return v


def _objet(app, d):
    racine = d.get("racine")
    if d.get("ref") is not None:
        o = _refs[d["ref"]]
    elif str(racine).startswith("module:"):
        o = importlib.import_module(f"{__package__}.{racine[7:]}")
    else:
        o = RACINES[racine](app)
    for nom in d.get("chemin", ()):
        if nom.startswith("__"):
            raise AttributeError(nom)
        try:
            o = getattr(o, nom)
        except AttributeError:
            if not hasattr(o, "__path__"):      # sinon : sous-module d'un paquet (serena.widgets.…)
                raise
            o = importlib.import_module(f"{o.__name__}.{nom}")
    return o


def executer(app, d: dict):
    o = _objet(app, d)
    action = d.get("action")
    if action == "liste":
        return sorted(n for n in dir(o) if not n.startswith("__"))
    if action == "lire":
        return _sortie(o)
    if action != "appeler":
        raise ValueError(action)
    return _sortie(o(*_entree(d.get("args", [])), **_entree(d.get("kwargs", {}))))


def sur_boucle(app, d: dict, planifier, attente: float = 300):
    """Exécute la demande sur la boucle principale (planifier = GLib.idle_add) et rend son résultat ou son erreur."""
    fini, r = threading.Event(), {}

    def travail():
        try:
            r["v"] = executer(app, d)
            json.dumps(r["v"])
        except BaseException as exc:      # SystemExit compris : l'application ne doit pas tomber
            r["e"] = f"{type(exc).__name__} : {exc}"
        finally:
            fini.set()
        return False
    planifier(travail)
    if not fini.wait(attente):
        raise TimeoutError("Serena n'a pas répondu à temps (l'action continue peut-être)")
    if "e" in r:
        raise RuntimeError(r["e"])
    return r["v"]
