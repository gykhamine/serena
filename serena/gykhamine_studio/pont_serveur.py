"""pont_serveur — côté Serena de `import serena` (pont/serena.py) : résout un chemin et l'exécute sur la boucle GTK.

Aucune restriction : tout est atteignable ; la seule barrière est le jeton de l'API. Tests : tests/test_pont.py"""
from __future__ import annotations

import base64
import importlib
import itertools
import operator
import os
import queue
import threading
from pathlib import Path

_refs: dict = {}            # numéro -> objet, sans limite ; serena.oublier() les libère
_ids: dict = {}             # id(objet) -> numéro : un même objet ne garde qu'une place
_numero = itertools.count(1)
RACINES = {"app": lambda a: a, "panneau": lambda a: a.control_panel, "fichiers": lambda a: a.file_panel}
OPERATIONS = {"getitem": operator.getitem, "setitem": operator.setitem, "delitem": operator.delitem,
              "contains": operator.contains, "len": len, "truth": bool, "iter": list, "str": str, "fspath": os.fspath}

_attentes: dict = {}        # n° de rappel -> (réponses du script, échange de l'appel en cours ou None)
_evenements: dict = {}      # client -> rappels émis hors d'un appel (servis par serena.attendre)
_proxys: dict = {}          # (client, id) -> fonction relais, la même à chaque envoi
_absents: set = set()       # clients qui n'écoutent plus
_courant = threading.local()
PRISE = 10.0                # délai pour qu'un script prenne un rappel hors appel, avant de le juger absent


def _sortie(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, list):
        return [_sortie(x) for x in v]
    if isinstance(v, (tuple, set, frozenset)):
        return {"$": "t" if isinstance(v, tuple) else "s" if isinstance(v, set) else "f", "v": [_sortie(x) for x in v]}
    if isinstance(v, dict):
        return {"$": "d", "v": [[_sortie(k), _sortie(x)] for k, x in v.items()]}
    if isinstance(v, (bytes, bytearray)):
        return {"$": "b" if isinstance(v, bytes) else "a", "v": base64.b64encode(v).decode()}
    n = _ids.get(id(v))
    if n is None:
        n = _ids[id(v)] = next(_numero)
        _refs[n] = v
    return {"$": "o", "ref": n, "type": type(v).__name__}


def _entree(app, d, v):
    if isinstance(v, list):
        return [_entree(app, d, x) for x in v]
    if not isinstance(v, dict):
        return v
    t = v["$"]
    if t == "p":
        return _objet(app, v)
    if t == "d":
        return {_entree(app, d, k): _entree(app, d, x) for k, x in v["v"]}
    if t in ("t", "s", "f"):
        return {"t": tuple, "s": set, "f": frozenset}[t](_entree(app, d, x) for x in v["v"])
    if t == "c":
        return Path(v["v"])
    if t == "r":
        cle = (d.get("client"), v["id"])
        if cle not in _proxys:
            _proxys[cle] = _relais(cle[0], v["id"], d.get("pid"))
        return _proxys[cle]
    octets = base64.b64decode(v["v"])
    return octets if t == "b" else bytearray(octets)


def _vivant(pid) -> bool:
    if not pid:
        return True         # script distant : on ne peut pas savoir
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except OSError:
        return True


def _relais(client, ident, pid):
    """La fonction que Serena reçoit à la place du rappel du script."""
    def rappel(*args):
        echange = getattr(_courant, "echange", None)
        if echange is None and client in _absents:
            return None
        n, reponses, pris = next(_numero), queue.Queue(), threading.Event()
        _attentes[n] = (reponses, echange)
        message = {"rappel": {"n": n, "id": ident, "args": _sortie(list(args))}}
        if echange is None:
            _evenements.setdefault(client, queue.Queue()).put((message, pris))
            if not pris.wait(PRISE):
                _absents.add(client)
                _attentes.pop(n, None)
                return None
        else:
            echange.put(message)
        while True:                     # ce fil sert aussi les appels faits par le rappel lui-même
            try:
                element = reponses.get(timeout=1)
            except queue.Empty:
                if _vivant(pid):
                    continue
                _attentes.pop(n, None)
                raise RuntimeError("Le script du rappel s'est arrêté")
            if callable(element):
                element()
                _courant.echange = echange
                continue
            _courant.echange = echange
            if "erreur" in element:
                raise RuntimeError(element["erreur"])
            return element["valeur"]
    return rappel


def _objet(app, d):
    racine = d.get("racine")
    if d.get("ref") is not None:
        o = _refs[d["ref"]]
    elif str(racine).startswith("module:"):
        o = importlib.import_module(f"{__package__}.{racine[7:]}")
    elif str(racine).startswith("import:"):
        nom = racine[7:]
        o = importlib.import_module(nom, __package__ if nom.startswith(".") else None)
    else:
        o = RACINES[racine](app)
    for nom in d.get("chemin", ()):
        try:
            o = getattr(o, nom)
        except AttributeError:
            if not hasattr(o, "__path__"):      # sinon : sous-module d'un paquet (serena.widgets.…)
                raise
            o = importlib.import_module(f"{o.__name__}.{nom}")
    return o


def executer(app, d: dict):
    action = d.get("action")
    if action == "oublier":
        _refs.clear()
        _ids.clear()
        return None
    o = _objet(app, d)
    if action == "liste":
        return sorted(dir(o))
    if action == "lire":
        return _sortie(o)
    if action == "ecrire":
        return setattr(o, d["nom"], _entree(app, d, d["valeur"]))
    if action == "effacer":
        return delattr(o, d["nom"])
    if action == "operation":
        return _sortie(OPERATIONS[d["nom"]](o, *_entree(app, d, d.get("args", []))))
    if action != "appeler":
        raise ValueError(action)
    return _sortie(o(*_entree(app, d, d.get("args", [])), **_entree(app, d, d.get("kwargs", {}))))


def _suivant(echange) -> dict:
    message = echange.get()
    if "e" in message:
        raise RuntimeError(message["e"])
    return message


def sur_boucle(app, d: dict, planifier) -> dict:
    """Traite une demande, sans délai limite : {"data": résultat} ou {"rappel": …} ; lève RuntimeError."""
    action, client = d.get("action"), d.get("client")
    if action == "attendre":
        _absents.discard(client)
        try:
            message, pris = _evenements.setdefault(client, queue.Queue()).get(timeout=d.get("delai", 1))
        except queue.Empty:
            return {"data": None}
        pris.set()
        return message
    if action == "reponse":
        reponses, echange = _attentes.pop(d["n"])
        reponses.put({"erreur": d["erreur"]} if "erreur" in d else {"valeur": _entree(app, d, d.get("valeur"))})
        return {"data": None} if echange is None else _suivant(echange)
    echange = queue.Queue()

    def travail():
        _courant.echange = echange
        try:
            echange.put({"data": executer(app, d)})
        except BaseException as exc:      # SystemExit compris : l'application ne doit pas tomber
            echange.put({"e": f"{type(exc).__name__} : {exc}"})
        finally:
            _courant.echange = None
        return False

    attente = _attentes.get(d.get("pendant"))
    if d.get("fond"):
        threading.Thread(target=travail, daemon=True).start()
    elif attente:
        attente[0].put(travail)
    else:
        planifier(travail)
    return _suivant(echange)
