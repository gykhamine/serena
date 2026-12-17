"""maj_choix.py — Choix de l'utilisateur sur ce qui est présent dans le dossier mis à jour mais absent de la source.
Commun aux deux mises à jour (Serena : serena_update.py ; projet : updater.py). Bibliothèque standard uniquement.

Un élément absent de la source est présenté sous forme d'ENTRÉE :
  • un dossier entier quand le dossier n'existe pas du tout dans la source : une seule ligne « dossier/ », pas un fichier par ligne ;
  • sinon un fichier isolé.
Chaque entrée a deux cases : « Supprimer » (retire l'élément du dossier mis à jour) et « Omettre » (l'oublie volontairement : ni supprimé, ni
écrasé, ni alimenté par la source — le contenu de même chemin que la source contiendrait n'entre jamais dans la destination).
Les entrées omises sont mémorisées par dossier mis à jour (config « update_omis ») et gardées d'une mise à jour à l'autre.
Une clé de dossier se termine par « / » ; une clé de fichier est un chemin relatif (séparateur « / »)."""
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path

CLE_CONFIG = "update_omis"   # {dossier mis à jour (chemin absolu): [clés omises]}
# Jamais proposés à la suppression (toujours conservés) : le code, et ce qui porte des données ou des secrets.
EXT_CODE = {".py", ".html", ".htm"}
EXT_SENSIBLES = {".sqlite3", ".db", ".key", ".pem", ".crt", ".env"}


@dataclass
class Entree:
    cle: str                                   # « dossier/sous/ » (dossier entier) ou « chemin/fichier.ext »
    fichiers: list = field(default_factory=list)   # fichiers supprimables couverts par l'entrée (un seul pour un fichier)

    @property
    def dossier(self) -> bool:
        return self.cle.endswith("/")


def supprimable(rel: str) -> bool:
    """Faux pour le code et pour les données/secrets : jamais proposés à la suppression."""
    nom = rel.rsplit("/", 1)[-1]
    ext = Path(nom).suffix.lower()
    return not (ext in EXT_CODE or ext in EXT_SENSIBLES or nom.startswith(".env"))


def couvert(rel: str, cles) -> bool:
    """Vrai si `rel` est une des clés ou se trouve sous une clé de dossier."""
    if not cles:
        return False
    if rel in cles:
        return True
    parts = rel.split("/")
    return any("/".join(parts[:i]) + "/" in cles for i in range(1, len(parts)))


def regrouper(orphelins, presents) -> list:
    """Regroupe les fichiers absents de la source : un dossier absent de la source devient UNE entrée (son plus haut dossier absent),
    les autres restent des fichiers. `presents` = chemins relatifs des fichiers de la source."""
    dossiers_source = set()
    for p in presents:
        parts = p.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            dossiers_source.add("/".join(parts[:i]))
    dossiers, fichiers = {}, []
    for rel in sorted(orphelins):
        parts = rel.split("/")
        haut = next(("/".join(parts[:i]) for i in range(1, len(parts)) if "/".join(parts[:i]) not in dossiers_source), None)
        if haut:
            dossiers.setdefault(haut + "/", []).append(rel)
        else:
            fichiers.append(Entree(rel, [rel]))
    return sorted([*fichiers, *(Entree(c, f) for c, f in dossiers.items())], key=lambda e: e.cle)


def omis_de(config: dict, cible) -> set:
    """Clés omises mémorisées pour ce dossier mis à jour."""
    tout = (config or {}).get(CLE_CONFIG) or {}
    return set(tout.get(_cle_cible(cible), ())) if isinstance(tout, dict) else set()


def avec_omis(config: dict, cible, omis) -> dict:
    """Retourne la valeur complète de la config « update_omis » avec les omissions de `cible` remplacées (vide = entrée retirée)."""
    tout = dict((config or {}).get(CLE_CONFIG) or {})
    if omis:
        tout[_cle_cible(cible)] = sorted(omis)
    else:
        tout.pop(_cle_cible(cible), None)
    return tout


def _cle_cible(cible) -> str:
    return str(Path(cible).expanduser().resolve())
