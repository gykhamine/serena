"""serena_hub — dépôts PUBLICS d'un compte (GitHub, GitLab, Gitea/Forgejo) ou de dépôts Git simples, et leur dossier optionnel `deploy/` (module pur, sans GTK).

La source (genre, serveur, compte) est choisie par l'utilisateur ; la source OFFICIELLE (github.com/gykhamine) est toujours proposée.
  github  : github.com est lu par sa page web (aucune API, donc aucune limite de requêtes) ; GitHub Enterprise par son API
  gitlab  : API /api/v4 (utilisateur, sinon groupe)        gitea : API /api/v1 (Gitea, Forgejo, Codeberg)
  git     : le « compte » est la liste des adresses de dépôts (séparées par des espaces) ; chaque dépôt est cloné (--depth 1) pour être lu
Avec Tor, tout passe par le service tor système (remote_fetch.py).

Dossier `deploy/` de chaque dépôt — OPTIONNEL (sans lui, la carte montre le nom du dépôt, type « projet ») :
  hub.json         {"nom", "version", "date", "type", "developpeur", "compte", "logo": "logo.png", "captures": ["a.png", "b.png", …]}
  description.txt  la description affichée sur la carte
  logo             l'image principale (carte du hub) : deploy/<logo> ; à défaut deploy/logo.png
  captures         les images de démonstration (captures d'écran, comme sur le Play Store) : deploy/<chaque nom de « captures »>
Types (une couleur de carte chacun, widgets/serena_hub_dialog.py) : serena, plugin, extension, gtk, django, blackops (projet Django Black Ops), api, projet (inconnu = projet).
Le type « serena » (mise à jour de Serena elle-même) n'est reconnu QUE depuis la source officielle.
Tests : tests/test_hub_sources.py
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import threading
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import quote

from . import git_support, github_source, remote_fetch
from .i18n import t
from .types_projets import TYPES

K = "serena_hub.py:"
COMPTE = "gykhamine"          # le compte officiel (source par défaut)
PAR_PAGE = 5                  # cartes par page (image + description : pas plus)
COULEURS = {"serena": "#e0b030", "plugin": "#a67bd1", "extension": "#e69138", "mobile": "#e0679f", "gtk": "#5b9dd9",    # mêmes teintes que les cartes (styles.py)
            "django": "#57b36a", "api": "#d9625b", "blackops": "#2ecc9a", "projet": "#8a929a"}


GENRES = ("github", "gitlab", "gitea", "git")
HOTES = {"github": "github.com", "gitlab": "gitlab.com", "gitea": "codeberg.org", "git": ""}
_NOM = re.compile(r"(?!\.{1,2}$)[A-Za-z0-9._-]+")   # nom de dépôt : il devient un nom de dossier, rien d'autre n'est accepté


@dataclass(frozen=True)
class Source:
    genre: str = "github"
    hote: str = "github.com"
    compte: str = COMPTE

    @property
    def officielle(self) -> bool:
        return (self.genre, self.hote, self.compte.lower()) == ("github", "github.com", COMPTE)

    def libelle(self) -> str:
        if self.genre == "git":
            return "Git · " + ", ".join(_urls(self))
        return f"{ {'github': 'GitHub', 'gitlab': 'GitLab', 'gitea': 'Gitea'}[self.genre]} · {self.hote} / {self.compte}"


OFFICIELLE = Source()


def source(genre: str, hote: str, compte: str) -> Source:
    """Source validée d'après la saisie de l'utilisateur ; ValueError (message i18n) sinon."""
    genre = genre if genre in GENRES else "github"
    compte = (compte or "").strip()
    if genre == "git":
        s = Source("git", "", " ".join(compte.replace(",", " ").split()))
        if not _urls(s):
            raise ValueError(t(K + "source_invalide"))
        return s
    hote = re.sub(r"^https?://", "", (hote or "").strip().lower()).strip("/") or HOTES[genre]
    compte = compte.strip("/")
    if not re.fullmatch(r"[a-z0-9.-]+(:\d+)?", hote) or not all(_NOM.fullmatch(x) for x in compte.split("/")):
        raise ValueError(t(K + "source_invalide"))
    return Source(genre, hote, compte)


def _urls(src: Source) -> dict[str, str]:
    """Source « git » : {nom du dépôt: adresse}."""
    out: dict[str, str] = {}
    for u in src.compte.split():
        nom = re.sub(r"\.git$", "", u.rstrip("/").split("/")[-1].split(":")[-1])
        if _NOM.fullmatch(nom) and not u.startswith("-"):
            out.setdefault(nom, u)
    return out


def sources_charger(fichier) -> tuple[list[Source], int]:
    """(sources enregistrées, indice de la source choisie). La source officielle est toujours la première."""
    try:
        d = json.loads(Path(fichier).read_text(encoding="utf-8"))
        brutes, i = d["sources"], int(d.get("choisie", 0))
    except (OSError, ValueError, KeyError, TypeError):
        brutes, i = [], 0
    liste = [OFFICIELLE]
    for b in brutes if isinstance(brutes, list) else []:
        try:
            s = source(b["genre"], b["hote"], b["compte"])
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        if s not in liste:
            liste.append(s)
    return liste, i if 0 <= i < len(liste) else 0


def sources_enregistrer(fichier, liste: list[Source], choisie: int) -> None:
    try:
        f = Path(fichier)
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps({"sources": [asdict(s) for s in liste], "choisie": choisie}, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, f)
    except OSError:
        pass   # la liste des sources est un confort


def cle(depot: str, src: Source = OFFICIELLE) -> str:
    """Clé du cache des installations : deux fournisseurs peuvent avoir un dépôt du même nom."""
    return depot if src.officielle else f"{src.genre}:{src.hote}/{src.compte}/{depot}"


def _telecharger(url: str, via_tor: bool) -> bytes:
    with tempfile.TemporaryDirectory(prefix=".__hub_") as d:
        dest = Path(d) / "r"
        try:
            (remote_fetch.download_file_via_torpy if via_tor else remote_fetch.download_file_plain)(url, dest)
        except Exception as e:   # noqa: BLE001 — message remonté tel quel
            raise RuntimeError(str(e) or t(K + "reseau")) from e
        return dest.read_bytes()


def _web(src: Source) -> str:
    return f"{git_support.scheme_for(src.hote)}://{src.hote}"


def adresse(depot: str, src: Source = OFFICIELLE) -> str:
    """Forme acceptée par github_source.parse et tous les installateurs."""
    if src.genre == "git":
        return _urls(src)[depot]
    if src.hote == "github.com":
        return f"{src.compte}/{depot}"
    return f"{_web(src)}/{src.compte}/{depot}.git"


def base_brute(depot: str, src: Source = OFFICIELLE) -> str:
    """Base des fichiers bruts (images relatives du README) ; « » pour un dépôt Git simple."""
    if src.genre == "git":
        return ""
    if src.genre == "gitea":
        return f"{_web(src)}/api/v1/repos/{src.compte}/{quote(depot)}/raw/"
    if src.genre == "gitlab":
        return f"{_web(src)}/{src.compte}/{quote(depot)}/-/raw/HEAD/"
    if src.hote == "github.com":
        return f"https://raw.githubusercontent.com/{src.compte}/{quote(depot)}/HEAD/"
    return f"{_web(src)}/{src.compte}/{quote(depot)}/raw/HEAD/"


_clones: dict[str, tempfile.TemporaryDirectory] = {}   # source « git » : adresse -> clone local, gardé le temps de la session
_verrou = threading.Lock()


def oublier_clones() -> None:
    with _verrou:
        _clones.clear()


def _clone(url: str, via_tor: bool) -> Path:
    with _verrou:
        if url not in _clones:
            d = tempfile.TemporaryDirectory(prefix=".__hub_git_")
            try:
                github_source._git_clone(github_source.Spec("", "", "d", clone_url=url), Path(d.name) / "d", via_tor, True)
            except BaseException:
                d.cleanup()
                raise
            _clones[url] = d
        return Path(_clones[url].name) / "d"


def _brut(depot: str, chemin: str, via_tor: bool, src: Source = OFFICIELLE) -> bytes | None:
    """Fichier du dépôt, ou None s'il n'existe pas (le dossier deploy/ est facultatif)."""
    try:
        if src.genre == "git":
            racine = _clone(_urls(src)[depot], via_tor).resolve()
            f = (racine / chemin).resolve()
            return f.read_bytes() if f.is_relative_to(racine) and f.is_file() else None   # un lien ne sort jamais du dépôt
        return _telecharger(base_brute(depot, src) + quote(chemin), via_tor)
    except (RuntimeError, OSError):
        return None


def _page_json(url: str, via_tor: bool) -> list:
    try:
        d = json.loads(_telecharger(url, via_tor).decode("utf-8", "replace"))
    except ValueError as e:
        raise RuntimeError(t(K + "page_illisible")) from e
    if not isinstance(d, list):
        raise RuntimeError(t(K + "page_illisible"))
    return d


def _pages(url, champ: str, via_tor: bool) -> list[str]:
    """Noms lus page après page (url(n)) jusqu'à une page vide ou sans nouveauté."""
    noms: list[str] = []
    for n in range(1, 30):
        nouveaux = [x for d in _page_json(url(n), via_tor) if isinstance(d, dict) and (x := str(d.get(champ) or "")) and _NOM.fullmatch(x) and x not in noms]
        if not nouveaux:
            break
        noms += dict.fromkeys(nouveaux)
    return noms


def _depots_page_web(compte: str, via_tor: bool) -> list[str]:
    noms: list[str] = []
    for page in range(1, 30):
        try:
            html = _telecharger(f"https://github.com/{compte}?tab=repositories&page={page}", via_tor).decode("utf-8", "replace")
        except RuntimeError:
            if noms:   # une page au-delà de la dernière peut répondre en erreur : la liste est déjà complète
                break
            raise
        trouves = [m.group(1) for a in re.findall(r'<a\b[^>]*itemprop="name codeRepository"[^>]*>', html)
                   if (m := re.search(r'href="/[^/"]+/([^/"?#]+)"', a))]
        nouveaux = [n for n in dict.fromkeys(trouves) if n not in noms and _NOM.fullmatch(n)]
        if not nouveaux:
            break
        noms += nouveaux
    return noms


def depots(via_tor: bool = False, src: Source = OFFICIELLE) -> list[str]:
    """Noms des dépôts publics de la source. RuntimeError si elle est illisible ou vide."""
    if src.genre == "git":
        noms = list(_urls(src))
    elif src.genre == "gitea":
        noms = _pages(lambda n: f"{_web(src)}/api/v1/users/{quote(src.compte)}/repos?limit=50&page={n}", "name", via_tor)
    elif src.genre == "gitlab":
        def liste(quoi):
            return _pages(lambda n: f"{_web(src)}/api/v4/{quoi}/{quote(src.compte, safe='')}/projects?visibility=public&per_page=100&page={n}", "path", via_tor)
        try:
            noms = liste("users")
        except RuntimeError:
            noms = []
        noms = noms or liste("groups")
    elif src.hote == "github.com":
        noms = _depots_page_web(src.compte, via_tor)
    else:
        noms = _pages(lambda n: f"{_web(src)}/api/v3/users/{quote(src.compte)}/repos?per_page=100&page={n}", "name", via_tor)
    if not noms:
        raise RuntimeError(t(K + "page_illisible"))
    return noms


def fiche(depot: str, via_tor: bool = False, src: Source = OFFICIELLE) -> dict:
    """Carte d'un dépôt d'après son dossier deploy/ (tout y est facultatif). `logo` : octets de l'image principale (ou None) ; `captures` : NOMS
    des images de démonstration, à charger avec captures() quand on entre dans le dépôt."""
    if src.genre == "git":
        _clone(_urls(src)[depot], via_tor)   # un dépôt inaccessible se dit, au lieu d'une carte vide
    brut = _brut(depot, "deploy/hub.json", via_tor, src)
    try:
        meta = json.loads(brut.decode("utf-8")) if brut else {}
    except ValueError:
        meta = {}
    meta = meta if isinstance(meta, dict) else {}
    desc = _brut(depot, "deploy/description.txt", via_tor, src)
    logo = meta.get("logo") if isinstance(meta.get("logo"), str) else "logo.png"
    caps = meta.get("captures") if isinstance(meta.get("captures"), list) else []
    drapeau = (_brut(depot, ".use/maj_auto", via_tor, src) or b"").strip().lower()      # état réglé à l'envoi
    type_ = str(meta.get("type", "")).strip().lower()
    if type_ == "serena" and not src.officielle:
        type_ = "projet"   # seul le compte officiel peut mettre Serena à jour
    return {"source": src, "depot": depot, "nom": str(meta.get("nom") or depot), "version": str(meta.get("version") or ""), "etat": {b"true": "stable", b"false": "beta"}.get(drapeau, ""), "date": str(meta.get("date") or ""),
            "type": type_ if type_ in TYPES else "projet", "developpeur": str(meta.get("developpeur") or ""), "compte": str(meta.get("compte") or ""),
            "description": desc.decode("utf-8", "replace").strip() if desc else "", "logo": _brut(depot, "deploy/" + logo, via_tor, src), "captures": [c for c in caps if isinstance(c, str)]}


def readme(depot: str, via_tor: bool = False, src: Source = OFFICIELLE) -> str:
    """Texte complet du README du dépôt (jamais tronqué) ; « » s'il n'en a pas."""
    for nom in ("README.md", "readme.md", "Readme.md", "README.MD", "README"):
        brut = _brut(depot, nom, via_tor, src)
        if brut is not None:
            return brut.decode("utf-8", "replace")
    return ""


def captures(depot: str, noms: list[str], via_tor: bool = False, src: Source = OFFICIELLE) -> list[bytes]:
    """Octets des images de démonstration (deploy/<nom>), dans l'ordre ; celles qui manquent sont ignorées."""
    return [b for n in noms if (b := _brut(depot, "deploy/" + n, via_tor, src))]
