#!/usr/bin/env python3
"""Detecte les noms utilises mais definis nulle part (NameError au lancement) — analyse statique, rien n'est execute.
Cas type : variable locale de __init__ (`_dm`) lue dans une autre methode (`_build_toolbar`).
Usage : python3 scripts/verifier_noms_indefinis.py [fichier.py ...]   (defaut : tout le projet hors base_projects)"""
import sys
from pathlib import Path
from scinder_module import indefinis, RACINE

cibles = [Path(a) for a in sys.argv[1:]] or [p for p in sorted(RACINE.rglob("*.py")) if "base_projects" not in p.parts]
mauvais = {str(p): sorted(indefinis(p)) for p in cibles if indefinis(p)}
for f, noms in mauvais.items(): print(f"{f}: noms indefinis {noms}")
print("OK : aucun nom indefini" if not mauvais else f"{len(mauvais)} fichier(s) en erreur")
sys.exit(1 if mauvais else 0)
