# infos.py — COMPÉTENCE
"""Bouton « infos » : API interne et module serena."""
import serena
from commun import api, etape

etape("Lecture")
print("Projet (API) :", (api("/project") or {}).get("path"))
print("Projet (module serena) :", serena.app.project_root.lire())
etape("Lecture", "fait")
