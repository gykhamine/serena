"""Côté page : les opérations longues partent en arrière-plan ; leur résultat est repris même après un rechargement."""
from .charger_js import js as _js

SCRIPT = ('<script>' + _js("page_taches.SCRIPT.1.js") + '</script>')
