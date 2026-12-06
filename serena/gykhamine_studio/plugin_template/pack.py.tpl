#!/usr/bin/env python3
"""Empaquète ce plugin en .zip installable (Panneau de contrôle › Plugins › Installer) : python3 pack.py [dossier_de_sortie]."""
import sys
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent
IGNORE = {"__pycache__", ".git", ".venv", "venv", "node_modules", "data"}


def main(sortie: str = ".") -> Path:
    dest = Path(sortie).resolve() / (RACINE.name + ".zip")
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(RACINE.rglob("*")):
            rel = f.relative_to(RACINE)
            if f.is_file() and not (set(rel.parts) & IGNORE) and f.suffix != ".pyc" and f != dest:
                z.write(f, Path(RACINE.name) / rel)
    print(dest)
    return dest


if __name__ == "__main__":
    main(*sys.argv[1:2])
