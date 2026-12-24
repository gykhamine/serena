"""maj_depot.py — « Mettre à jour depuis un dépôt Git » de l'onglet Git de la page web (module pur, sans GTK).
Même moteur que la fenêtre « Mise à jour » du gestionnaire de fichiers : updater.diff_github / update_from_github, mêmes omissions
mémorisées (maj_choix) et mêmes réglages « project_update_repo » / « project_update_branch »."""
from __future__ import annotations
import re
from pathlib import Path

from . import maj_choix, updater
from .database import load_config, save_config

_SECRET = re.compile(r"(\w+://)[^/@\s]+@")     # identifiants dans une adresse : jamais renvoyés à la page


def masquer(texte) -> str:
    return _SECRET.sub(r"\1***@", str(texte))


def reglages() -> tuple[str, str]:
    """(adresse, branche) de la dernière mise à jour, sans identifiants."""
    c = load_config()
    url = str(c.get("project_update_repo") or "").strip()
    return ("" if _SECRET.search(url) else url), str(c.get("project_update_branch") or "").strip()


def executer(racine, demande: dict, appliquer: bool) -> dict:
    """Analyse (aucune écriture) ou applique. ValueError : demande incomplète ; RuntimeError : échec du moteur."""
    url = str(demande.get("url") or "").strip()
    branche = str(demande.get("branche") or "").strip()      # vide : branche par défaut du dépôt
    if not url:
        raise ValueError("url")
    supprimer = [str(x) for x in demande.get("supprimer") or []]
    omettre = {str(x) for x in demande.get("omettre") or []}
    config = load_config()
    deja = set() if demande.get("reintegrer") else maj_choix.omis_de(config, racine)
    omis = deja | omettre
    if appliquer:
        r = updater.update_from_github(url, branche, Path(racine), omis=omis, supprimer=supprimer)
    else:
        r = updater.diff_github(url, branche, Path(racine), omis=omis)
    if r.error:
        raise RuntimeError(masquer(r.error))
    neuf = {"project_update_repo": url, "project_update_branch": branche}
    if appliquer:
        neuf[maj_choix.CLE_CONFIG] = maj_choix.avec_omis(load_config(), racine, omis)
    save_config({**load_config(), **neuf})
    prefixe = "".join(x + "/" for x in r.decalage)      # projet rangé dans un sous-dossier : chemins rapportés à la racine
    listes = {cle: [prefixe + a.rel for a in actions]
              for cle, actions in (("nouveaux", r.adds), ("modifies", r.updates), ("supprimes", r.deletes))}
    return {**listes, "version": r.version_src, "omis": sorted(omis),
            "entrees": [] if appliquer else [{"cle": e.cle, "fichiers": e.fichiers} for e in r.entrees]}
