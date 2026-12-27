# infos.py — COMPÉTENCE
"""Bouton « infos » : API interne et module serena."""
import serena
from commun import api, etape
from textes import t

etape(t("lecture"))
print(t("projet_api"), (api("/project") or {}).get("path"))
print(t("projet_module"), serena.app.project_root.lire())
etape(t("lecture"), "fait")
