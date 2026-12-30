"""« Ramener » de Deeper, dans l'interface web : un texte sélectionné (réponse de la discussion IA, retour du Notebook, log…)
est gardé sur l'appareil, puis inséré au curseur depuis n'importe quel éditeur. « → IA » fait le chemin inverse (contexte).

Les IA web ouvertes par Deeper sont sur un autre site, la page ne peut pas les lire : pour elles, « Coller » de l'éditeur."""
from .charger_js import js as _js

SCRIPT = ('<script>' + _js("ramener.SCRIPT.1.js") + '</script>')
