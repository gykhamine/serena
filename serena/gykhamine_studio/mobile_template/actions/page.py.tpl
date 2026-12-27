# page.py — COMPÉTENCE
"""Bouton « page » : ouvre une page de l'application, avec le bouton de retour vers Serena."""
from pathlib import Path

from commun import envoyer_page
from textes import t, traduire

# La page envoyée doit tenir en un seul fichier : pages/style.css y est intégré au moment de l'envoi.
# Chemins depuis ce script, pas depuis le dossier courant : celui-ci est le projet ouvert, qui peut être un autre.
pages = Path(__file__).resolve().parents[1] / "pages"
page = (pages / "accueil.html").read_text(encoding="utf-8")
css = (pages / "style.css").read_text(encoding="utf-8")
envoyer_page(traduire(page).replace('<link rel="stylesheet" href="style.css">', f"<style>\n{css}</style>"), t("accueil"))
