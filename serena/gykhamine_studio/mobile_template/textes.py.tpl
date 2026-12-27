"""Textes présentés à l'utilisateur : i18n/fr.json et i18n/en.json, dans la langue choisie dans Serena."""
import html
import json
from pathlib import Path

_DOSSIER = Path(__file__).resolve().parent / "i18n"


def langue() -> str:
    try:
        import serena
        code = str(serena.i18n.current_language())
    except Exception:      # lancé hors de Serena : français
        return "fr"
    return "fr" if code.startswith("fr") else "en"


def _lire(code: str) -> dict:
    return json.loads((_DOSSIER / f"{code}.json").read_text(encoding="utf-8"))


_CODE = langue()
_TEXTES = {**_lire("fr"), **{c: v for c, v in _lire(_CODE).items() if v}}


def t(cle: str, *valeurs) -> str:
    texte = _TEXTES.get(cle, cle)
    for i, valeur in enumerate(valeurs):
        texte = texte.replace("{%d}" % i, str(valeur))
    return texte


def traduire(page: str) -> str:
    """Remplace {{cle}} dans la page par son texte."""
    etats = {c: t(c) for c in ("cours", "reussi", "echec", "arrete", "refuse")}
    page = page.replace("{{libelles}}", json.dumps(etats, ensure_ascii=False).replace("<", "\\u003c"))
    page = page.replace("{{lang}}", _CODE)
    for cle, texte in _TEXTES.items():
        page = page.replace("{{%s}}" % cle, html.escape(texte))
    return page
