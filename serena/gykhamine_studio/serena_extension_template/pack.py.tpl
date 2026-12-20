#!/usr/bin/env python3
"""Empaquète l'extension en .zip (dossier racine = identifiant de l'extension) : python3 pack.py [dossier_de_sortie].

Le zip se décompresse tel quel dans <dossier plugins>/extensions/ (ou s'installe avec install.py). state.json (vos données) n'y est jamais mis."""
import sys
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent
IGNORE = {"__pycache__", ".git", ".venv", "venv", "node_modules", "exports"}
IGNORE_FICHIERS = {"state.json"}


def main(sortie: str = ".") -> Path:
    dest = Path(sortie).resolve() / (RACINE.name + ".zip")
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(RACINE.rglob("*")):
            rel = f.relative_to(RACINE)
            if (f.is_file() and not (set(rel.parts) & IGNORE) and f.name not in IGNORE_FICHIERS
                    and f.suffix not in (".pyc", ".tmp", ".zip") and f != dest):
                z.write(f, Path(RACINE.name) / rel)
    print(dest)
    return dest


if __name__ == "__main__":
    main(*sys.argv[1:2])
