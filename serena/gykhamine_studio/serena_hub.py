"""serena_hub — dépôts PUBLICS d'un seul compte GitHub (« gykhamine ») et leur dossier optionnel `deploy/` (module pur, sans GTK).

La liste vient de la vraie page web github.com/<compte>?tab=repositories (aucune API, donc aucune limite de requêtes) ; le reste est lu sur
raw.githubusercontent.com. Avec Tor, tout passe par torpy (remote_fetch.py).

Dossier `deploy/` de chaque dépôt — OPTIONNEL (sans lui, la carte montre le nom du dépôt, type « projet ») :
  hub.json         {"nom", "version", "date", "type", "developpeur", "compte", "logo": "logo.png", "captures": ["a.png", "b.png", …]}
  description.txt  la description affichée sur la carte
  logo             l'image principale (carte du hub) : deploy/<logo> ; à défaut deploy/logo.png
  captures         les images de démonstration (captures d'écran, comme sur le Play Store) : deploy/<chaque nom de « captures »>
Types (une couleur de carte chacun, widgets/serena_hub_dialog.py) : serena, plugin, extension, gtk, django, blackops (projet Django Black Ops), api, projet (inconnu = projet).
"""
from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path
from urllib.parse import quote

from . import remote_fetch
from .i18n import t

K = "serena_hub.py:"
COMPTE = "gykhamine"          # le seul compte listé par le hub
PAR_PAGE = 5                  # cartes par page (image + description : pas plus)
TYPES = ("serena", "plugin", "extension", "gtk", "django", "blackops", "api", "projet")


def _telecharger(url: str, via_tor: bool) -> bytes:
    with tempfile.TemporaryDirectory(prefix=".__hub_") as d:
        dest = Path(d) / "r"
        try:
            (remote_fetch.download_file_via_torpy if via_tor else remote_fetch.download_file_plain)(url, dest)
        except Exception as e:   # noqa: BLE001 — message remonté tel quel
            raise RuntimeError(str(e) or t(K + "reseau")) from e
        return dest.read_bytes()


def adresse(depot: str) -> str:
    """« gykhamine/<dépôt> » : forme acceptée par github_source.parse et tous les installateurs."""
    return f"{COMPTE}/{depot}"


def base_brute(depot: str) -> str:
    return f"https://raw.githubusercontent.com/{COMPTE}/{quote(depot)}/HEAD/"


def _brut(depot: str, chemin: str, via_tor: bool) -> bytes | None:
    """Fichier du dépôt, ou None s'il n'existe pas (le dossier deploy/ est facultatif)."""
    try:
        return _telecharger(base_brute(depot) + quote(chemin), via_tor)
    except RuntimeError:
        return None


def depots(via_tor: bool = False) -> list[str]:
    """Noms des dépôts publics, tels que la page web du compte les liste (page après page). RuntimeError si la page est illisible."""
    noms: list[str] = []
    for page in range(1, 30):
        try:
            html = _telecharger(f"https://github.com/{COMPTE}?tab=repositories&page={page}", via_tor).decode("utf-8", "replace")
        except RuntimeError:
            if noms:   # une page au-delà de la dernière peut répondre en erreur : la liste est déjà complète
                break
            raise
        trouves = [m.group(1) for a in re.findall(r'<a\b[^>]*itemprop="name codeRepository"[^>]*>', html)
                   if (m := re.search(r'href="/[^/"]+/([^/"?#]+)"', a))]
        nouveaux = [n for n in dict.fromkeys(trouves) if n not in noms]
        if not nouveaux:
            break
        noms += nouveaux
    if not noms:
        raise RuntimeError(t(K + "page_illisible"))
    return noms


def fiche(depot: str, via_tor: bool = False) -> dict:
    """Carte d'un dépôt d'après son dossier deploy/ (tout y est facultatif). `logo` : octets de l'image principale (ou None) ; `captures` : NOMS
    des images de démonstration, à charger avec captures() quand on entre dans le dépôt."""
    brut = _brut(depot, "deploy/hub.json", via_tor)
    try:
        meta = json.loads(brut.decode("utf-8")) if brut else {}
    except ValueError:
        meta = {}
    meta = meta if isinstance(meta, dict) else {}
    desc = _brut(depot, "deploy/description.txt", via_tor)
    logo = meta.get("logo") if isinstance(meta.get("logo"), str) else "logo.png"
    caps = meta.get("captures") if isinstance(meta.get("captures"), list) else []
    type_ = str(meta.get("type", "")).strip().lower()
    return {"depot": depot, "nom": str(meta.get("nom") or depot), "version": str(meta.get("version") or ""), "date": str(meta.get("date") or ""),
            "type": type_ if type_ in TYPES else "projet", "developpeur": str(meta.get("developpeur") or ""), "compte": str(meta.get("compte") or ""),
            "description": desc.decode("utf-8", "replace").strip() if desc else "", "logo": _brut(depot, "deploy/" + logo, via_tor), "captures": [c for c in caps if isinstance(c, str)]}


def readme(depot: str, via_tor: bool = False) -> str:
    """Texte complet du README du dépôt (jamais tronqué) ; « » s'il n'en a pas."""
    for nom in ("README.md", "readme.md", "Readme.md", "README.MD", "README"):
        brut = _brut(depot, nom, via_tor)
        if brut is not None:
            return brut.decode("utf-8", "replace")
    return ""


def captures(depot: str, noms: list[str], via_tor: bool = False) -> list[bytes]:
    """Octets des images de démonstration (deploy/<nom>), dans l'ordre ; celles qui manquent sont ignorées."""
    return [b for n in noms if (b := _brut(depot, "deploy/" + n, via_tor))]
