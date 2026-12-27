# recuperer.py — COMPÉTENCE
"""Bouton « recuperer » : choisir un fichier (projet, appareil ou serveur) et le renvoyer sur le téléphone."""
from commun import envoyer_au_canal
from textes import t

chemin = input(t("chemin")).strip()
print(t("disponible"), envoyer_au_canal(chemin))
