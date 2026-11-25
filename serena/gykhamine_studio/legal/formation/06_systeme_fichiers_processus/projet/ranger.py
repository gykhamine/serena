#!/usr/bin/env python3
"""ranger.py : range les fichiers d'un dossier dans des sous-dossiers par type."""
import argparse
import shutil
import sys
from pathlib import Path

CATEGORIES = {
    "images":    {".png", ".jpg", ".jpeg", ".gif", ".svg"},
    "documents": {".pdf", ".docx", ".txt", ".md"},
    "donnees":   {".csv", ".json", ".xml"},
    "code":      {".py", ".js", ".c", ".h"},
    "archives":  {".zip", ".tar", ".gz"},
}


def categorie(fichier: Path) -> str:
    extension = fichier.suffix.lower()
    for nom, extensions in CATEGORIES.items():
        if extension in extensions:
            return nom
    return "autres"


def destination_libre(dossier: Path, nom: str) -> Path:
    """Évite d'écraser un fichier existant : photo.png -> photo (1).png"""
    cible = dossier / nom
    radical, suffixe = Path(nom).stem, Path(nom).suffix
    n = 1
    while cible.exists():
        cible = dossier / f"{radical} ({n}){suffixe}"
        n += 1
    return cible


def ranger(racine: Path, simuler: bool) -> tuple[int, int]:
    """Renvoie (nombre de fichiers traités, nombre d'erreurs)."""
    traites = erreurs = 0
    for element in sorted(racine.iterdir()):
        # On ne touche ni aux dossiers, ni aux liens, ni aux fichiers cachés
        if element.is_symlink() or not element.is_file() or element.name.startswith("."):
            continue
        dossier_cible = racine / categorie(element)
        cible = destination_libre(dossier_cible, element.name)
        print(f"{element.name} -> {cible.relative_to(racine)}")
        if simuler:
            traites += 1
            continue
        try:
            dossier_cible.mkdir(exist_ok=True)
            shutil.move(str(element), str(cible))
            traites += 1
        except PermissionError:
            print(f"  permission refusée : {element.name}", file=sys.stderr)
            erreurs += 1
        except OSError as e:
            print(f"  erreur système : {e}", file=sys.stderr)
            erreurs += 1
    return traites, erreurs


def main() -> int:
    parser = argparse.ArgumentParser(description="Range un dossier par type de fichier")
    parser.add_argument("dossier", type=Path, help="dossier à ranger")
    parser.add_argument("-n", "--simuler", action="store_true",
                        help="affiche ce qui serait fait, sans rien déplacer")
    args = parser.parse_args()

    if not args.dossier.is_dir():
        print(f"Dossier introuvable : {args.dossier}", file=sys.stderr)
        return 2
    try:
        traites, erreurs = ranger(args.dossier, args.simuler)
    except PermissionError:
        print(f"Lecture impossible : {args.dossier}", file=sys.stderr)
        return 3

    verbe = "à déplacer" if args.simuler else "déplacé(s)"
    print(f"{traites} fichier(s) {verbe}, {erreurs} erreur(s)")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
