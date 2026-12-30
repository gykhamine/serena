"""« Deeper » dans le menu de la page : un pop-up qui liste les IA ; un clic ouvre son adresse dans un nouvel onglet."""
from .charger_js import js as _js
import html
import json

try:
    from ..config import WEB_AI_LINKS
except ImportError:   # module chargé hors du paquet (tests) : pas de liste
    WEB_AI_LINKS = {}

_SCRIPT = ('<script>' + _js("page_deeper.SCRIPT.1.js") + '</script>')


def pop_up(textes: dict) -> str:
    js = lambda v: json.dumps(v, ensure_ascii=False).replace("<", "\\u003c")
    return _SCRIPT.replace("__IA__", js(list(WEB_AI_LINKS.items()))).replace("__FERMER__", js(textes["fermer"]))
