"""profils_navigateur — profils de connexion du navigateur intégré et de Deeper (plusieurs comptes Google, etc.). Zéro GTK, testable sans interface.

Un profil = SA PROPRE session WebKit (cookies, stockage des sites) : se connecter avec une autre adresse dans un autre profil ne touche jamais
aux connexions des autres. Le profil « principal » (DEFAUT) est l'historique : il utilise exactement les dossiers `browser/data` et
`browser/cache` d'avant, donc les connexions déjà gardées y restent telles quelles. Les autres profils vivent dans `browser/profils/<nom>/`.

Garanties : aucune fonction ne supprime ni ne renomme un dossier de profil ; changer de profil ne fait que choisir quelle session s'affiche ;
la liste est relue aussi depuis les dossiers présents (un fichier profils.json perdu ou abîmé ne fait donc perdre aucun profil).
Le profil actif est partagé par le navigateur et tous les onglets Deeper : le changement est annoncé aux abonnés (`abonner`)."""
from __future__ import annotations

import json
import os
import re
import time
import unicodedata
import weakref
from pathlib import Path

DEFAUT = "default"            # profil principal : dossiers data/ et cache/ historiques
_FICHIER = "profils.json"
_DOSSIER = "profils"
_etat: dict = {}              # base (str) -> {"actif": slug, "noms": {slug: nom}}  (relu depuis le disque une seule fois)
_abonnes: list = []           # rappels à prévenir quand le profil actif change (références faibles)


def _reset() -> None:
    """Oublie l'état en mémoire et les abonnés (tests)."""
    _etat.clear()
    _abonnes.clear()


def _slug(nom: str) -> str:
    texte = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", texte).strip("-")[:40] or "profil"


def _lire(base: Path) -> dict:
    """État depuis le disque : profils.json + dossiers présents sous profils/ (un dossier sans entrée est retrouvé, nommé d'après son dossier)."""
    noms, actif = {}, DEFAUT
    fichier = base / _FICHIER
    try:
        brut = json.loads(fichier.read_text("utf-8"))
        for slug, nom in (brut.get("noms") or {}).items():
            if isinstance(slug, str) and slug != DEFAUT and re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
                noms[slug] = str(nom or slug)
        actif = brut.get("actif") if isinstance(brut.get("actif"), str) else DEFAUT
    except FileNotFoundError:
        pass
    except (OSError, ValueError, AttributeError):
        try:   # fichier abîmé : mis de côté (jamais écrasé), les dossiers servent de référence
            os.replace(fichier, fichier.with_name(f"{_FICHIER}.illisible_{int(time.time())}"))
        except OSError:
            pass
    try:
        for d in sorted((base / _DOSSIER).iterdir()):
            if d.is_dir() and d.name not in noms and re.fullmatch(r"[a-z0-9][a-z0-9-]*", d.name):
                noms[d.name] = d.name
    except OSError:
        pass
    if actif != DEFAUT and actif not in noms:
        actif = DEFAUT
    return {"actif": actif, "noms": noms}


def _etat_de(base) -> dict:
    cle = str(base)
    if cle not in _etat:
        _etat[cle] = _lire(Path(base))
    return _etat[cle]


def _ecrire(base: Path) -> None:
    etat = _etat_de(base)
    base.mkdir(parents=True, exist_ok=True)
    tmp = base / (_FICHIER + ".tmp")
    tmp.write_text(json.dumps({"actif": etat["actif"], "noms": etat["noms"]}, ensure_ascii=False, indent=1), "utf-8")
    os.replace(tmp, base / _FICHIER)


def lister(base) -> list:
    """[(slug, nom)] : le profil principal d'abord (nom vide : l'interface met son libellé), puis les autres dans l'ordre de création."""
    return [(DEFAUT, "")] + list(_etat_de(base)["noms"].items())


def actif(base) -> str:
    return _etat_de(base)["actif"]


def dossiers(base, slug: str):
    """(dossier des données, dossier du cache) du profil. Principal : les dossiers historiques, inchangés."""
    base = Path(base)
    if slug == DEFAUT:
        return base / "data", base / "cache"
    return base / _DOSSIER / slug / "data", base / _DOSSIER / slug / "cache"


def chemins_relatifs(slug: str):
    """(cache, données) relatifs au dossier `browser`, pour l'effacement du cache d'une session jamais ouverte."""
    if slug == DEFAUT:
        return "cache", "data"
    return f"{_DOSSIER}/{slug}/cache", f"{_DOSSIER}/{slug}/data"


def creer(base, nom: str) -> str:
    """Nouveau profil nommé `nom` (jamais un profil existant écrasé : nom déjà pris -> suffixe -2, -3…). Retourne son slug. ValueError si le nom est vide."""
    nom = (nom or "").strip()
    if not nom:
        raise ValueError("nom vide")
    base = Path(base)
    etat = _etat_de(base)
    slug, n = _slug(nom), 1
    while slug == DEFAUT or slug in etat["noms"] or (base / _DOSSIER / slug).exists():
        n += 1
        slug = f"{_slug(nom)}-{n}"
    etat["noms"][slug] = nom
    _ecrire(base)
    return slug


def activer(base, slug: str) -> bool:
    """Choisit le profil actif (mémorisé pour les prochains lancements) puis prévient les abonnés. False si le profil n'existe pas."""
    etat = _etat_de(base)
    if slug != DEFAUT and slug not in etat["noms"]:
        return False
    if etat["actif"] != slug:
        etat["actif"] = slug
        _ecrire(Path(base))
        notifier(slug)
    return True


def abonner(rappel) -> None:
    """`rappel(slug)` est appelé quand le profil actif change. Méthode liée : référence faible (le composant détruit disparaît seul)."""
    _abonnes.append(weakref.WeakMethod(rappel) if hasattr(rappel, "__self__") else (lambda r=rappel: r))


def notifier(slug: str) -> None:
    for ref in list(_abonnes):
        rappel = ref()
        if rappel is None:
            _abonnes.remove(ref)
            continue
        try:
            rappel(slug)
        except Exception:   # un abonné en échec ne bloque jamais les autres
            from .erreurs import signaler_erreur
            signaler_erreur()
