"""Textes légaux embarqués (CGU + guide de revente), multilingues.

Contrairement aux chaînes d'interface (widgets/*.py), ces textes sont des
documents longs, pas des libellés de bouton — ils ne passent donc pas par
le système de clés t()/tf() (fichier.py:ligne:colonne / i18n_defaults/*.json)
mais sont stockés tels quels, un fichier JSON par document, avec une entrée
par code langue. Le dialogue widgets/terms_of_use_dialog.py les affiche
avec son propre sélecteur de langue, indépendant de la langue active de
l'application.
"""
from __future__ import annotations
import json
from pathlib import Path

_DIR = Path(__file__).resolve().parent

# Cours de formation (Markdown), livres avec les textes legaux : meme dossier,
# donc embarques par le build comme le reste de legal/. Ouvert par le bouton
# Formation de la barre de statut (app/workspace.py::_open_official_docs).
FORMATION_DIR = _DIR / "formation"

# Site GCI (pages statiques, sans les pages de formation ni les PDF), livre dans le meme dossier :
# page d'accueil du navigateur integre (widgets/embedded_browser.py).
GCI_SITE_DIR = _DIR / "GCI" / "site"
# Une version du site par langue : GCI/site/<code>/index.html (fr = version de départ). Langue absente -> fr.
GCI_SITE_DEFAULT_LANG = "fr"


def gci_site_index(lang: str | None = None) -> Path:
    """Page d'accueil du site GCI dans la langue de l'appli (ex. fr_CA -> fr_CA/, puis fr/), sinon dans le dossier fr/."""
    if lang is None:
        from ..i18n import current_language
        lang = current_language()
    code = (lang or "").replace("_", "-")
    for c in (code, code.split("-")[0], GCI_SITE_DEFAULT_LANG):
        p = GCI_SITE_DIR / c / "index.html"
        if c and p.exists():
            return p
    return GCI_SITE_DIR / GCI_SITE_DEFAULT_LANG / "index.html"

# Langues disponibles pour ces documents (indépendamment des langues de
# l'interface générale de l'app, voir i18n.py) : français, anglais,
# lingala (RDC/Congo-Brazzaville).
DOC_LANGUAGES = ["fr", "en", "ln"]

_LANG_LABELS = {
    "fr": "🇫🇷 Français",
    "en": "🇬🇧 English",
    "ln": "🇨🇩 Lingála",
}


def load_doc(name: str) -> dict[str, str]:
    """Charge legal/<name>.json -> {code_langue: texte}."""
    path = _DIR / f"{name}.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def lang_label(code: str) -> str:
    return _LANG_LABELS.get(code, code)


def load_md(name: str, lang: str, fallback_lang: str = "en") -> str:
    """Charge legal/<name>.<lang>.md (texte Markdown brut, rendu ensuite par
    le moteur de rendu MD de l'application — widgets/markdown_preview.py).

    Un fichier par langue (ex. terms_screen.fr.md, terms_screen.ln.md).
    Si la langue demandée n'a pas de fichier, repli sur `fallback_lang` ;
    chaîne vide si aucun des deux n'existe (à l'appelant de le signaler).
    """
    for code in (lang, fallback_lang):
        path = _DIR / f"{name}.{code}.md"
        try:
            return path.read_text(encoding="utf-8")
        except Exception:
            continue
    return ""
