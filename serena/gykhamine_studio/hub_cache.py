"""hub_cache — cache sur disque du Serena Hub, commun à la fenêtre GTK et à l'interface web.

Ce qui est en cache s'affiche tout de suite (liste des dépôts, cartes, descriptions, images, README, captures).
Un fil d'arrière-plan compare de temps en temps avec la source : rien n'est réécrit sans différence.
Une disparition (dépôt, description, image…) n'est acceptée qu'après CONFIRMATIONS vérifications identiques,
car une coupure réseau ressemble à un fichier absent. « Actualiser » (force) l'accepte tout de suite.
Tests : tests/test_hub_cache.py
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from . import hub_installes as hi, serena_hub as hub
from .erreurs import journaliser_erreur

INTERVALLE = 15 * 60       # secondes entre deux vérifications d'une source
CONFIRMATIONS = 3
ARRIERE_PLAN = True        # les tests le coupent

_verrou = threading.RLock()
_memoire: dict[str, dict] = {}     # chemin -> contenu (sert aussi si le disque est en lecture seule)
_suivies: dict = {}                # source consultée dans cette session -> (tor, dossier)
_essais: dict = {}                 # source -> heure du dernier essai
_versions: dict = {}
_reveil = threading.Event()
_fil = None


def version(src) -> int:
    """Augmente dès qu'une vérification trouve une différence : l'interface sait quand redessiner."""
    return _versions.get(src, 0)


def _dossier(src) -> Path:
    cle = hashlib.sha256(json.dumps(asdict(src), sort_keys=True).encode()).hexdigest()[:16]
    return hi.chemin_cache().parent / "memoire" / cle


def _lire(f: Path) -> dict:
    with _verrou:
        k = str(f)
        if k not in _memoire:
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                d = {}
            _memoire[k] = d if isinstance(d, dict) else {}
        return dict(_memoire[k])


def _ecrire(f: Path, contenu: dict) -> None:
    with _verrou:
        _memoire[str(f)] = dict(contenu)
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=f.parent, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as s:
                json.dump(contenu, s, ensure_ascii=False)
            os.replace(tmp, f)
        except OSError:
            journaliser_erreur()


def _garder(f: Path, champ: str, valeur) -> None:
    with _verrou:
        _ecrire(f, {**_lire(f), champ: valeur})


def _b64(octets):
    return base64.b64encode(octets).decode() if octets is not None else None


def _octets(texte):
    return base64.b64decode(texte) if texte is not None else None


def _emballer(f: dict) -> dict:
    return {**{k: v for k, v in f.items() if k not in ("source", "logo")}, "logo": _b64(f["logo"])}


def _deballer(d: dict, src) -> dict:
    return {**d, "source": src, "logo": _octets(d["logo"])}


def _fichier(src, depot: str) -> Path:
    return _dossier(src) / f"d-{depot}.json"


# ── lecture : le cache d'abord, le réseau seulement si on n'a encore rien ───────────────────────────────────
def depots(via_tor: bool, src, force: bool = False) -> list[str]:
    f = _dossier(src) / "liste.json"
    noms = _lire(f).get("noms")
    if force or not noms:
        noms = hub.depots(via_tor, src)
        _garder(f, "noms", noms)
    _suivre(src, via_tor)
    return list(noms)


def fiche_en_cache(src, depot: str) -> dict | None:
    d = _lire(_fichier(src, depot)).get("fiche")
    return _deballer(d, src) if d else None


def fiche(depot: str, via_tor: bool, src, force: bool = False) -> dict:
    connue = None if force else fiche_en_cache(src, depot)
    if connue:
        return connue
    neuve = hub.fiche(depot, via_tor, src)
    _garder(_fichier(src, depot), "fiche", _emballer(neuve))
    return neuve


def fiches(noms: list[str], via_tor: bool, src, force: bool = False) -> list[dict]:
    """Plusieurs cartes ; celles qui manquent sont téléchargées en parallèle."""
    with ThreadPoolExecutor(max_workers=5) as p:
        return list(p.map(lambda n: fiche(n, via_tor, src, force), noms))


def readme(depot: str, via_tor: bool, src) -> str:
    f = _fichier(src, depot)
    texte = _lire(f).get("readme")
    if texte is None:
        texte = hub.readme(depot, via_tor, src)
        _garder(f, "readme", texte)
    return texte


def captures(depot: str, noms: list[str], via_tor: bool, src) -> list[bytes]:
    f = _fichier(src, depot)
    c = _lire(f).get("captures")
    if c and c["noms"] == noms:
        return [_octets(x) for x in c["images"]]
    images = hub.captures(depot, noms, via_tor, src)
    if len(images) == len(noms):   # un lot incomplet (réseau) ne se garde pas
        _garder(f, "captures", {"noms": noms, "images": [_b64(x) for x in images]})
    return images


# ── vérification en arrière-plan ────────────────────────────────────────────────────────────────────────────
def _perte(ancien, neuf, depot: str = "") -> bool:
    if isinstance(ancien, dict):
        return any(ancien.get(k) and (not neuf.get(k) or (k == "nom" and neuf[k] == depot) or (k == "type" and neuf[k] == "projet"))
                   for k in ancien if neuf.get(k) != ancien[k])
    if isinstance(ancien, list):
        return bool(set(ancien) - set(neuf))
    return bool(ancien) and not neuf


def _comparer(f: Path, champ: str, neuf, src, depot: str = "") -> None:
    """Écrit `neuf` seulement s'il diffère du cache."""
    with _verrou:
        d = _lire(f)
        doutes = d.get("doutes", {})
        if d.get(champ) == neuf:
            if doutes.pop(champ, None):
                _ecrire(f, {**d, "doutes": doutes})
            return
        if _perte(d.get(champ), neuf, depot):
            empreinte = hashlib.sha256(json.dumps(neuf, sort_keys=True).encode()).hexdigest()
            vu, n = doutes.get(champ, ["", 0])
            n = n + 1 if vu == empreinte else 1
            if n < CONFIRMATIONS:
                _ecrire(f, {**d, "doutes": {**doutes, champ: [empreinte, n]}})
                return
        doutes.pop(champ, None)
        _ecrire(f, {**d, champ: neuf, "doutes": doutes})
        _versions[src] = version(src) + 1


def verifier(src, via_tor: bool) -> None:
    """Compare tout ce qui concerne cette source. Source injoignable : RuntimeError, le cache reste tel quel."""
    _essais[src] = time.time()
    if src.genre == "git":
        hub.oublier_clones()   # sinon on compare avec l'ancien clone
    liste = _dossier(src) / "liste.json"
    _comparer(liste, "noms", hub.depots(via_tor, src), src)

    def un(depot):
        f = _fichier(src, depot)
        d = _lire(f)
        try:
            _comparer(f, "fiche", _emballer(hub.fiche(depot, via_tor, src)), src, depot)
            if "readme" in d:
                _comparer(f, "readme", hub.readme(depot, via_tor, src), src)
            if "captures" in d:
                noms = (_lire(f).get("fiche") or {}).get("captures", [])
                images = hub.captures(depot, noms, via_tor, src)
                if len(images) == len(noms):
                    _comparer(f, "captures", {"noms": noms, "images": [_b64(x) for x in images]}, src)
        except (RuntimeError, OSError):
            journaliser_erreur()

    with ThreadPoolExecutor(max_workers=3) as p:
        list(p.map(un, _lire(liste).get("noms", [])))
    _garder(liste, "verifie", time.time())


def _a_verifier(src, dossier: Path) -> bool:
    dernier = max(_lire(dossier / "liste.json").get("verifie", 0), _essais.get(src, 0))
    return time.time() - dernier >= INTERVALLE


def _boucle() -> None:
    while True:
        _reveil.wait(60)
        _reveil.clear()
        for src, (tor, dossier) in list(_suivies.items()):
            try:
                if ARRIERE_PLAN and dossier == _dossier(src) and _a_verifier(src, dossier):
                    verifier(src, tor)
            except Exception:   # noqa: BLE001 — le fil ne doit jamais s'arrêter
                journaliser_erreur()


def _suivre(src, via_tor: bool) -> None:
    global _fil
    if not ARRIERE_PLAN:
        return
    with _verrou:
        _suivies[src] = (via_tor, _dossier(src))
        if _fil is None:
            _fil = threading.Thread(target=_boucle, daemon=True, name="hub_cache")
            _fil.start()
    if _a_verifier(src, _dossier(src)):
        _reveil.set()
