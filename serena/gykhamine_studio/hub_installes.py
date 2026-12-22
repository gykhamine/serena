"""hub_installes — quel élément du Serena Hub est déjà installé, et où (module pur, sans GTK ni réseau sauf `empreintes_depot`).

Ordre de reconnaissance (widgets/serena_hub_dialog.py) :
  1. le CACHE (<dossier de travail>/hub/hub_installes.json) : dépôt -> dossier, rempli à l'installation par le hub et à chaque « oui » de l'utilisateur ;
  2. la correspondance des NOMS : source mémorisée EXACTE (gykhamine/<dépôt>, sans confondre `foo` et `foo-bar`), manage.py de Black Ops,
     dossier <projets>/<dépôt> non vide ;
  3. à défaut, au clic sur « Installer » seulement : la RESSEMBLANCE du contenu (quelques fichiers de référence identiques, sha256). Si un dossier
     ressemble, l'utilisateur confirme « même installation ? » ; oui -> cache ; non -> refus mémorisé, on ne repose plus la question pour ce dossier.
Un dossier mémorisé qui a disparu est oublié tout seul. Le cache ne contient jamais de contenu, seulement des chemins : le perdre ne coûte qu'une question.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path

NOM_CACHE = "hub_installes.json"
# Fichiers de référence lus sur le dépôt, puis cherchés à la même place dans le dossier local (chemins relatifs).
REFERENCES = ("deploy/hub.json", "plugin.json", "extension.json", "extension.py", "manage.py", "README.md", "requirements.txt", "LICENSE", "pyproject.toml")
SEUIL = 2            # fichiers identiques nécessaires (ou tous ceux du dépôt s'il en a moins)
MAX_DOSSIERS = 300   # on ne compare pas plus de dossiers candidats que cela


def chemin_cache() -> Path:
    from .config import work_subdir
    return work_subdir("hub") / NOM_CACHE


# ── cache ───────────────────────────────────────────────────────────────────────────────────────────────────────────────
def _lire(cache: Path) -> dict:
    try:
        d = json.loads(Path(cache).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    d = d if isinstance(d, dict) else {}
    for cle in ("installes", "refuses"):
        if not isinstance(d.get(cle), dict):
            d[cle] = {}
    return d


def _ecrire(cache: Path, d: dict) -> None:
    """Écriture atomique ; jamais d'exception (le cache est un confort)."""
    try:
        cache = Path(cache)
        cache.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=cache.parent, prefix=".hub_", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        os.replace(tmp, cache)
    except OSError:
        pass


def memorise(depot: str, cache: Path) -> Path | None:
    """Dossier mémorisé pour ce dépôt s'il existe encore ; une entrée dont le dossier a disparu est supprimée."""
    d = _lire(cache)
    e = d["installes"].get(depot)
    chemin = Path(e["chemin"]) if isinstance(e, dict) and isinstance(e.get("chemin"), str) else None
    if chemin and chemin.is_dir():
        return chemin
    if e is not None:
        d["installes"].pop(depot, None)
        _ecrire(cache, d)
    return None


def associer(depot: str, type_: str, chemin, cache: Path) -> None:
    d = _lire(cache)
    d["installes"][depot] = {"type": type_, "chemin": str(Path(chemin).resolve())}
    d["refuses"].pop(depot, None)   # un « oui » annule les « non » d'avant
    _ecrire(cache, d)


def refuser(depot: str, chemin, cache: Path) -> None:
    d = _lire(cache)
    liste = d["refuses"].setdefault(depot, [])
    c = str(Path(chemin).resolve())
    if c not in liste:
        liste.append(c)
    _ecrire(cache, d)


def refuses(depot: str, cache: Path) -> set[str]:
    r = _lire(cache)["refuses"].get(depot)
    return set(r) if isinstance(r, list) else set()


# ── correspondance des noms ─────────────────────────────────────────────────────────────────────────────────────────────
def meme_depot(valeur: str, adresse: str) -> bool:
    """`valeur` (source mémorisée : « gykhamine/foo », URL https, .git…) désigne-t-elle EXACTEMENT `adresse` (« gykhamine/foo ») ?
    Comparaison sur propriétaire/dépôt, sans tenir compte de la casse : `foo` ne correspond pas à `foo-bar`."""
    from . import github_source
    try:
        a, b = github_source.parse(valeur), github_source.parse(adresse)
    except Exception:   # noqa: BLE001 — une source illisible ne correspond à rien
        return False
    return (a.host, a.owner.lower(), a.repo.lower()) == (b.host, b.owner.lower(), b.repo.lower())   # même nom chez un autre fournisseur = autre dépôt


def projet_par_nom(racine: Path, depot: str) -> Path | None:
    """<projets>/<dépôt> s'il existe ET n'est pas vide (un dossier vide ou créé à la main ne vaut pas installation)."""
    p = Path(racine) / depot
    try:
        return p if p.is_dir() and any(p.iterdir()) else None
    except OSError:
        return None


# ── ressemblance du contenu ─────────────────────────────────────────────────────────────────────────────────────────────
def _sha(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()


def empreintes_depot(depot: str, via_tor: bool = False, source=None) -> dict[str, str]:
    """{chemin relatif: sha256} des fichiers de référence que le dépôt possède (réseau : à appeler hors du fil de l'interface)."""
    from . import serena_hub
    out = {}
    for rel in REFERENCES:
        brut = serena_hub._brut(depot, rel, via_tor, *([source] if source else []))
        if brut is not None:
            out[rel] = _sha(brut)
    return out


def score(ref: dict[str, str], dossier: Path) -> int:
    """Nombre de fichiers de référence strictement identiques (sha256) dans ce dossier."""
    n = 0
    for rel, sha in ref.items():
        try:
            if _sha((Path(dossier) / rel).read_bytes()) == sha:
                n += 1
        except OSError:
            pass
    return n


def ressemble(ref: dict[str, str], dossier: Path) -> int:
    """Score du dossier s'il ressemble assez (>= min(SEUIL, fichiers de référence du dépôt), au moins 1), sinon 0."""
    if not ref:
        return 0
    s = score(ref, dossier)
    return s if s >= min(SEUIL, len(ref)) else 0


def plus_ressemblant(ref: dict[str, str], dossiers, ecarte: set[str] = frozenset()) -> tuple[Path, int] | None:
    """Le dossier candidat le plus ressemblant (hors `ecarte` : refus déjà donnés), ou None."""
    meilleur = None
    for d in list(dossiers)[:MAX_DOSSIERS]:
        d = Path(d)
        if str(d.resolve()) in ecarte or not d.is_dir():
            continue
        s = ressemble(ref, d)
        if s and (meilleur is None or s > meilleur[1]):
            meilleur = (d, s)
    return meilleur


def sous_dossiers(racine: Path) -> list[Path]:
    """Sous-dossiers visibles de `racine` (candidats pour les projets)."""
    try:
        return sorted(p for p in Path(racine).iterdir() if p.is_dir() and not p.name.startswith("."))
    except OSError:
        return []
