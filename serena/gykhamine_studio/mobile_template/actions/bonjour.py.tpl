# bonjour.py — COMPÉTENCE
"""Bouton « bonjour » : chaque input() revient sous forme de formulaire sur le téléphone."""
nom = input("Votre nom : ").strip() or "vous"
if input("Continuer ? (o/n) ") == "o":
    print(f"Bonjour {nom}, bienvenue dans @NAME@ !")
else:
    print("Annulé.")
