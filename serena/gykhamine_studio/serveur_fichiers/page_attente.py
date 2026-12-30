"""Spinner des petites actions (coller, copier, ouvrir, enregistrer…) quand elles prennent du temps."""
from .charger_js import js as _js

SCRIPT = ('<script>' + _js("page_attente.SCRIPT.1.js") + '</script>')
