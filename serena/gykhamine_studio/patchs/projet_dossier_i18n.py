"""Bouton « Créer un projet » (dossier seul) : clés i18n fr/en. Idempotent."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
K = {
    "app/core.py:creer_dossier": ("Créer un projet (dossier seul)", "Create a project (folder only)"),
    "app/projects.py:dossier_titre": ("Créer un projet", "Create a project"),
    "app/projects.py:dossier_nom": ("Nom du dossier du projet :", "Project folder name:"),
    "app/projects.py:dossier_ex_nom": ("mon_projet", "my_project"),
    "app/projects.py:dossier_err_nom": ("Nom invalide : indiquez un nom sans « / ».", "Invalid name: enter a name without “/”."),
    "app/projects.py:dossier_err_existe": ("Ce dossier existe déjà : {0}", "This folder already exists: {0}"),
    "app/projects.py:dossier_ok": ("Projet « {0} » créé", "Project “{0}” created"),
}
for i, code in enumerate(("fr", "en")):
    f = ROOT / "i18n_defaults" / f"{code}.json"; d = json.loads(f.read_text(encoding="utf-8"))
    d.update({k: v[i] for k, v in K.items()}); f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("OK")
