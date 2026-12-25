"""Actions du panneau de fichiers (widgets/file_panel/panel.py) proposées à la page : liste fermée, sans fenêtre GTK."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from .edition import _serena

_A_PART = (".git", "node_modules", ".venv", "venv")


def outil(racine: Path, nom: str, permis) -> dict:
    """`permis(chemin relatif)` lève une erreur pour un fichier exclu ou protégé : on n'y touche pas."""
    base = racine.resolve()
    if nom == "arbre":
        arbre = _serena("widgets.file_panel.tree_scan")
        (base / "filetree.txt").write_text(arbre.render_tree_text(base.name, arbre.scan_project_tree(base, False)), encoding="utf-8")
        return {"faits": ["filetree.txt"]}
    if nom == "hub":
        auteurs = _serena("authors")
        profil = auteurs.charger()
        auteurs.ajouter_au_projet(base, profil)
        return {"faits": list(_serena("deploy_hub").creer(base, auteurs.nom_complet(profil))["crees"])}
    if nom not in ("pycache", "bak"):
        raise ValueError(nom)
    faits = []
    for courant, dossiers, fichiers in os.walk(base):
        dossiers[:] = [d for d in dossiers if d not in _A_PART]
        noms = [d for d in dossiers if d == "__pycache__"] if nom == "pycache" else [f for f in fichiers if f.endswith(".bak")]
        for n in noms:
            cible = Path(courant, n)
            rel = cible.relative_to(base).as_posix()
            try:
                # un __pycache__ est « protégé » par nature : on vérifie alors le dossier qui le contient
                permis(rel if nom == "bak" else cible.parent.relative_to(base).as_posix())
                if cible.is_symlink():
                    continue
                shutil.rmtree(cible) if nom == "pycache" else cible.unlink()
                faits.append(rel)
            except (OSError, ValueError):
                continue
        if nom == "pycache":
            dossiers[:] = [d for d in dossiers if d != "__pycache__"]
    return {"faits": faits}
