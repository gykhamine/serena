"""i18n du plugin : catalogues i18n/<langue>.json (clé -> texte, emplacements {0}, {1}… au format str.format).

Langue : fournisseur branché par plugin.py (langue réelle de l'application), sinon langue du système ; repli en → fr → la clé.
Ajouter une langue = ajouter i18n/<code>.json (copie de fr.json traduite). Aucun texte visible ne vit dans le code.
"""
from __future__ import annotations

import json
import locale
import os
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent.parent / "i18n"
_fournisseur = None
_force: str | None = None
_cache: dict[str, dict] = {}


def set_language_provider(fn) -> None:
    """fn() -> code de langue de l'application ("fr", "en", "auto"…) ; None pour revenir à la langue du système."""
    global _fournisseur
    _fournisseur = fn


def force_language(code: str | None) -> None:
    """Impose une langue (tests, réglage du plugin) ; None pour lever l'imposition."""
    global _force
    _force = code


def available_languages() -> list[str]:
    return sorted(p.stem for p in DOSSIER.glob("*.json"))


def language() -> str:
    code = _force or ""
    if not code and _fournisseur:
        try:
            code = _fournisseur() or ""
        except Exception:
            code = ""
    if code in ("", "auto"):
        code = locale.getlocale()[0] or os.environ.get("LANG", "") or "en"
    code = code.replace("-", "_").split(".")[0].split("_")[0].lower()
    return code if (DOSSIER / f"{code}.json").is_file() else "en"


def _catalogue(code: str) -> dict:
    if code not in _cache:
        try:
            _cache[code] = json.loads((DOSSIER / f"{code}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _cache[code] = {}
    return _cache[code]


def t(cle: str, *args, **kw) -> str:
    """Texte traduit ; formaté avec args/kw s'il y en a. Jamais d'exception : à défaut, la clé elle-même."""
    texte = next((c[cle] for c in (_catalogue(language()), _catalogue("en"), _catalogue("fr")) if cle in c), cle)
    if args or kw:
        try:
            return texte.format(*args, **kw)
        except (IndexError, KeyError, ValueError):
            return texte
    return texte
