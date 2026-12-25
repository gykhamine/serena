# demo_serena.py — COMPÉTENCE
"""Bouton « demo_serena » : exploiter le module serena (lecture seule, rien n'est modifié).

Chaque appel s'exécute DANS Serena. Une valeur simple revient telle quelle ; le reste revient comme un pont
réutilisable. On ne peut pas passer une fonction Python en argument.
"""
from pathlib import Path

import serena
from commun import envoyer_au_canal, etape


def titre(texte):
    print(f"\n== {texte} ==")


etape("Démonstration")

titre("1. Lire une valeur de l'application : .lire()")
print("Projet ouvert :", serena.app.project_root.lire())

titre("2. Appeler une méthode, avec un argument")
print("Dossier de travail :", serena.app.config.get("work_dir"))

titre("3. Appeler n'importe quel module de Serena : serena.<module>")
profil = serena.authors.charger()                      # un dictionnaire revient tel quel
print("Utilisateur :", serena.authors.nom_complet(profil) or serena.authors.identifiant())

titre("4. Découvrir ce qui est disponible : .liste()")
actions = [n for n in serena.panneau.liste() if n.startswith("_run_")]
print(len(actions), "actions du Control Panel, par exemple :")
for nom in actions[:10]:
    print("  serena.panneau." + nom + "()")
# Appeler l'une d'elles équivaut au clic sur son bouton : serena.panneau._run_pg_rundb()

titre("5. Renvoyer une image à la page")
envoyer_au_canal(Path(__file__).resolve().parents[1] / "images" / "exemple.png")

etape("Démonstration", "fait")
