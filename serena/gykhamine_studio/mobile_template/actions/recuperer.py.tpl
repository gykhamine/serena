# recuperer.py — COMPÉTENCE
"""Bouton « recuperer » : choisir un fichier (projet, appareil ou serveur) et le renvoyer sur le téléphone."""
from commun import envoyer_au_canal

chemin = input("Chemin du fichier : ").strip()
print("Disponible au téléchargement :", envoyer_au_canal(chemin))
