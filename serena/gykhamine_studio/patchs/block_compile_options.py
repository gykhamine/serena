"""i18n des options de compilation d'un bloc .py (widgets/block_compile_options.py). Idempotent."""
import json
from pathlib import Path

R = Path(__file__).resolve().parent.parent
K = "widgets/block_compile_options.py:opt:"
TXT = {
    "lto": ("Optimisation LTO", "LTO optimisation"),
    "lto_tip": ("Binaire moins lisible une fois désassemblé, mais compilation plus longue", "Harder to read once disassembled, but slower to compile"),
    "docstrings": ("Retirer les docstrings", "Remove docstrings"),
    "docstrings_tip": ("help() et __doc__ ne renverront plus rien pour ce module", "help() and __doc__ will return nothing for this module"),
    "strip": ("Retirer les symboles", "Strip symbols"),
    "strip_tip": ("Supprime les noms de fonctions encore présents dans le .so (outil strip)", "Removes function names still present in the .so (strip tool)"),
    "saute": ("Ignorer si déjà à jour", "Skip if already up to date"),
    "saute_tip": ("Ne recompile pas un .so plus récent que le fichier source", "Does not recompile a .so newer than the source file"),
    "extra": ("Arguments Nuitka supplémentaires", "Extra Nuitka arguments"),
    "extra_tip": ("Ex. : --follow-imports", "E.g.: --follow-imports"),
    "run": ("Compiler", "Compile"),
    "deja_a_jour": ("Déjà à jour : le .so est plus récent que le fichier.", "Already up to date: the .so is newer than the file."),
}
for f in sorted((R / "i18n_defaults").glob("*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    nouveau = False
    for nom, (fr, en) in TXT.items():
        if K + nom not in d:
            d[K + nom] = fr if f.stem == "fr" else en
            nouveau = True
    if nouveau:
        f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
