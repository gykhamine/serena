"""Bouton « page » : ouvre une page de l'application, avec le bouton de retour vers Serena."""
from pathlib import Path

from commun import envoyer_page

envoyer_page(Path("pages") / "accueil.html", "Accueil")
