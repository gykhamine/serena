# bonjour.py — COMPÉTENCE
"""Bouton « bonjour » : chaque input() revient sous forme de formulaire sur le téléphone."""
from textes import t

nom = input(t("votre_nom")).strip() or t("vous")
if input(t("continuer")) == t("reponse_oui"):
    print(t("salut", nom))
else:
    print(t("annule"))
