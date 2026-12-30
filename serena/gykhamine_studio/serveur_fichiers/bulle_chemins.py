"""Bulle flottante des 6 chemins (Notebook, File Project, Discussion IA, Agent GY, Logs, Canal) et reprise de la dernière place.

En haut à droite : elle apparaît quand on défile, disparaît quand tout est immobile. La page principale garde l'onglet
et la hauteur de défilement ; la page de discussion rouvre la dernière conversation au lieu d'une page neuve.
Agent GY : sa page s'ouvre si son serveur est prêt, sinon son onglet, pour le lancer."""
from .charger_js import js as _js

SCRIPT = ('<script>' + _js("bulle_chemins.SCRIPT.1.js") + '</script>')
