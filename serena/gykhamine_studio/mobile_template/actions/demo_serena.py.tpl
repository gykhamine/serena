# demo_serena.py — COMPÉTENCE
"""Bouton « demo_serena » : exploiter le module serena (lecture seule, rien n'est modifié).

Chaque appel s'exécute DANS Serena. Une valeur simple revient telle quelle ; le reste revient comme un pont
réutilisable. On ne peut pas passer une fonction Python en argument.
"""
from pathlib import Path

import serena
from commun import envoyer_au_canal, etape
from textes import t


def titre(texte):
    print(f"\n== {texte} ==")


etape(t("demonstration"))

titre(t("titre1"))
print(t("projet_ouvert"), serena.app.project_root.lire())

titre(t("titre2"))
print(t("dossier_travail"), serena.app.config.get("work_dir"))

titre(t("titre3"))
profil = serena.authors.charger()                      # un dictionnaire revient tel quel
print(t("utilisateur"), serena.authors.nom_complet(profil) or serena.authors.identifiant())

titre(t("titre4"))
actions = [n for n in serena.panneau.liste() if n.startswith("_run_")]
print(len(actions), t("actions_panneau"))
for nom in actions[:10]:
    print("  serena.panneau." + nom + "()")
# Appeler l'une d'elles équivaut au clic sur son bouton : serena.panneau._run_pg_rundb()

titre(t("titre5"))
envoyer_au_canal(Path(__file__).resolve().parents[1] / "images" / "exemple.png")

etape(t("demonstration"), "fait")
