"""Demandes faites à l'appareil du navigateur (micro, caméra, écran, localisation…) : panneaux flottants de la page.

Un script écrit `demander_appareil("micro")` ou `flux_appareil("camera")` (canal.FONCTION). La demande suit le même chemin que
`input()` : la réponse est un JSON sur une ligne, les médias passent par l'envoi de fichier du canal. Rien n'est ajouté côté serveur.
Ajouter un appareil = ajouter une entrée dans APPAREILS."""
from .charger_js import js as _js

SCRIPT = ('<script>' + _js("page_appareil.SCRIPT.1.js") + '</script>')
