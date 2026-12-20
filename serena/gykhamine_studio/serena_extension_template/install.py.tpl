#!/usr/bin/env python3
"""Installe / met à jour / retire l'extension dans <dossier plugins>/extensions/<id>/.

    python3 install.py --plugins-dir ~/GykhamineStudio/plugins     installer ou mettre à jour (state.json conservé)
    python3 install.py --plugins-dir … --uninstall                 retirer (state.json supprimé aussi)

Le dossier des plugins est celui du réglage « plugins_dir » de Serena, sinon <dossier de travail>/plugins (variable GSCODE_PLUGINS_DIR acceptée).
Pourquoi pas Panneau de contrôle › Plugins › Installer : cet installateur range les dossiers comme des plugins-FENÊTRES (plugin.json) ;
une extension vit ailleurs (extensions/) et se charge au démarrage de Serena, sans bouton dans le Panneau de contrôle.
"""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
IGNORE = shutil.ignore_patterns("__pycache__", ".git", "*.pyc", "*.tmp", "*.zip", "exports", "state.json", "install.py", "pack.py")


def identifiant() -> str:
    try:
        return json.loads((SRC / "extension.json").read_text(encoding="utf-8")).get("id") or SRC.name
    except (OSError, ValueError):
        return SRC.name


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--plugins-dir", default=os.environ.get("GSCODE_PLUGINS_DIR"))
    ap.add_argument("--uninstall", action="store_true")
    a = ap.parse_args(argv)
    if not a.plugins_dir:
        print("Indiquez le dossier des plugins de Serena : --plugins-dir DOSSIER (ou variable GSCODE_PLUGINS_DIR).", file=sys.stderr)
        return 2
    dest = Path(a.plugins_dir).expanduser() / "extensions" / identifiant()
    if a.uninstall:
        if dest.exists():
            shutil.rmtree(dest)
            print("Retirée :", dest)
        else:
            print("Rien à retirer :", dest)
        return 0
    donnees = (dest / "state.json").read_bytes() if (dest / "state.json").is_file() else None   # vos données survivent à la mise à jour
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SRC, dest, ignore=IGNORE)
    if donnees is not None:
        (dest / "state.json").write_bytes(donnees)
    print("Installée :", dest, "\nRedémarrez Serena (ou rechargez l'extension) pour qu'elle soit prise en compte.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
