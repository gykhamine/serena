# echange.py — COMPÉTENCE
"""Bouton « echange » : reçoit les données du formulaire de la page et lui répond."""
from commun import donnees, envoyer_au_canal, repondre_page
from textes import t

recu = donnees({})
for chemin in recu.get("fichiers", []):      # chemins sur le serveur des fichiers choisis dans la page
    envoyer_au_canal(chemin)                  # exemple : renvoyés tels quels
repondre_page({"message": t("salut", recu.get("nom") or t("vous"))})
