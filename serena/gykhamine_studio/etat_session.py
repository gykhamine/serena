"""etat_session — ce que Serena faisait en dernier (module pur, sans GTK).

Fichier <dossier de travail>/conf/dernier_etat.json :
  travail  : dernière mise à jour ou installation {genre, cible, quand}
  projet   : dernier projet ouvert {cle, racine, quand}   (cle = dossier du projet, ou fichier .gyboard)
  fichier  : dernier fichier ouvert dans l'éditeur
  fichiers : {cle de projet : dernier fichier de CE projet} (relatif à la racine quand il est dedans)
Les « Récents » et last_project existants ne changent pas : ceci s'ajoute. Aucune fonction ne lève d'exception.
Tests : tests/test_etat_session.py
"""
from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from pathlib import Path

NOM = "dernier_etat.json"
MAX_PROJETS = 50
_VERROU = threading.RLock()     # les mises à jour s'appliquent depuis des threads
_COURANT = {"cle": "", "racine": ""}


def _fichier() -> Path:
    from .config import work_subdir
    return work_subdir("conf") / NOM


def lire(fichier=None) -> dict:
    try:
        d = json.loads(Path(fichier or _fichier()).read_text("utf-8"))
    except Exception:
        d = {}
    d = d if isinstance(d, dict) else {}
    for cle in ("travail", "projet", "fichiers"):
        if not isinstance(d.get(cle), dict):
            d[cle] = {}
    return d


def _modifier(changer, fichier=None) -> None:
    with _VERROU:
        try:
            f = Path(fichier or _fichier())
            d = lire(f)
            changer(d)
            f.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=f.parent, prefix=".etat_", suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as s:
                json.dump(d, s, ensure_ascii=False, indent=1)
            os.replace(tmp, f)   # écriture atomique
        except Exception:        # mémoriser est un confort : jamais une panne
            pass


def noter_travail(genre: str, cible, fichier=None) -> None:
    """genre : « maj » ou « installation » ; cible : dossier mis à jour ou installé."""
    _modifier(lambda d: d.update(travail={"genre": genre, "cible": str(cible), "quand": time.time()}), fichier)


def noter_projet(cle, racine=None, fichier=None) -> None:
    _COURANT.update(cle=str(cle), racine=str(racine or cle))
    _modifier(lambda d: d.update(projet={**_COURANT, "quand": time.time()}), fichier)


def noter_fichier(chemin, fichier=None) -> None:
    chemin = Path(chemin)
    cle, racine = _COURANT["cle"], _COURANT["racine"]

    def changer(d):
        d["fichier"] = str(chemin)
        if not cle:
            return
        try:
            rel = str(chemin.relative_to(racine))
        except ValueError:
            rel = str(chemin)
        d["fichiers"].pop(cle, None)
        d["fichiers"][cle] = rel
        while len(d["fichiers"]) > MAX_PROJETS:
            d["fichiers"].pop(next(iter(d["fichiers"])))
    _modifier(changer, fichier)


def fichier_du_projet(etat: dict, cle, racine=None) -> Path | None:
    """Dernier fichier ouvert dans ce projet, s'il existe encore."""
    rel = etat.get("fichiers", {}).get(str(cle))
    if not rel:
        return None
    p = Path(racine or cle) / rel       # un chemin absolu l'emporte sur la racine
    return p if p.is_file() else None


def travail_recent(etat: dict) -> dict | None:
    """La dernière mise à jour ou installation, si elle est plus récente que la dernière ouverture de projet."""
    t_, p = etat.get("travail") or {}, etat.get("projet") or {}
    return t_ if t_.get("cible") and t_.get("quand", 0) >= p.get("quand", 0) else None
