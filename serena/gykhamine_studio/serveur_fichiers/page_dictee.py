"""Bouton « Dicter » à côté de chaque champ de consigne destiné à l'IA. La page capture seulement le son ;
la reconnaissance est faite par Serena (transcription.py)."""
from .charger_js import js as _js

SCRIPT = ('<script>' + _js("page_dictee.SCRIPT.1.js") + '</script>')
