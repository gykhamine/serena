"""Patch automatique du code source : remplace chaque texte détecté par
i18n_extract.py par un appel t("clé"), par regex — le texte quitte le code,
seul le JSON le connaît désormais.

C'est la pièce qui évite de réécrire les 59 fichiers à la main : on ne
touche RIEN au dictionnaire ni aux widgets eux-mêmes, on modifie juste,
en une passe automatique, chaque occurrence

    label="Enregistrer"

en

    label=t("settings_dialog.py:26:40")

Le texte "Enregistrer" ne reste QUE dans local/langues/fr.json (généré par
i18n_extract.py AVANT ce patch — l'ordre compte, sinon le texte est perdu).
La clé est exactement celle que i18n_extract.py a mise dans fr.json — donc
aucune resynchronisation n'est nécessaire entre les deux scripts. Si le
fichier bouge de ligne ensuite (édition manuelle), il suffit de relancer
i18n_extract.py puis i18n_patch.py : les nouvelles clés remplaceront les
anciennes aux mêmes emplacements (le patch est idempotent, voir plus bas).

Usage (dans cet ordre) :
    python3 gykhamine_studio/i18n_extract.py gykhamine_studio --out local/langues/fr.json
    python3 gykhamine_studio/i18n_patch.py gykhamine_studio

Par prudence, chaque fichier modifié est d'abord sauvegardé en .py.bak.
"""
from __future__ import annotations
import argparse
import ast
import re
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from i18n_extract import _RE_KWARG, _RE_METHOD, _RE_CALL, _is_translatable, _is_implicit_concat, _valid_match_context, EXCLUDED_FILES  # noqa: E402



def _patch_line(lines: list[str], line_idx: int, rel_path: str) -> tuple[str, int]:
    """Patche une ligne (lines[line_idx]) en s'appuyant sur les lignes
    suivantes pour détecter une concaténation adjacente à ne pas couper.
    Retourne (ligne_patchée, nb_patchs)."""
    line = lines[line_idx]
    lineno = line_idx + 1
    count = 0
    matches = list(_RE_KWARG.finditer(line)) + list(_RE_METHOD.finditer(line)) + list(_RE_CALL.finditer(line))
    matches.sort(key=lambda m: m.start(), reverse=True)
    for m in matches:
        text = m.group("text")
        if not _is_translatable(text):
            continue
        if not _valid_match_context(line, m.start()):
            continue
        if _is_implicit_concat(lines, line_idx, m.end()):
            continue  # "a" "b" adjacents : un seul littéral Python, ne pas couper dedans
        # Déjà patché ? on regarde si juste avant l'ouverture du littéral
        # (après le "=" ou "(") on trouve "t(" — évite un double-wrap.
        head = line[:m.start("q")]
        if re.search(r'\bt\(\s*$', head):
            continue
        q = m.group("q")
        start_in_line = m.start("text")
        key = f"{rel_path}:{lineno}:{start_in_line}"
        replacement_literal = f't({q}{key}{q})'
        line = line[:m.start("q")] + replacement_literal + line[m.end():]
        count += 1
    return line, count


def patch_file(path: Path, root: Path, ensure_import: bool = True) -> int:
    rel = path.relative_to(root).as_posix()
    original = path.read_text(encoding="utf-8")
    lines = original.splitlines()
    total = 0
    for i in range(len(lines)):
        patched, n = _patch_line(lines, i, rel)
        lines[i] = patched
        total += n

    if total == 0:
        return 0

    content = "\n".join(lines)
    if original.endswith("\n"):
        content += "\n"

    if ensure_import and "from .i18n import t" not in content and "from ..i18n import t" not in content:
        # Le module i18n.py vit à la racine du package gykhamine_studio ;
        # les fichiers sous widgets/ sont un niveau plus bas.
        depth = len(path.relative_to(root).parts) - 1
        rel_import = "from " + ("." * (depth + 1)) + "i18n import t\n"
        content = _insert_after_imports(content, rel_import)

    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(original, encoding="utf-8")
    path.write_text(content, encoding="utf-8")
    return total


def _insert_after_imports(content: str, import_line: str) -> str:
    """Trouve la ligne où insérer l'import : juste après la docstring de
    module si le fichier en a une (repérée via ast, end_lineno exact — une
    détection ligne par ligne naïve se fait piéger par une docstring
    multi-lignes contenant une ligne vide, et insère l'import EN PLEIN
    DEDANS, où il devient du texte inerte au lieu d'un vrai import : t/tf
    restent alors non définis, NameError au premier appel), sinon au tout
    début du fichier. On n'essaie plus de sauter aussi les imports déjà
    présents (inutile : un import ajouté juste après la docstring reste
    100% valide même s'il précède d'autres imports)."""
    insert_at = 0
    try:
        tree = ast.parse(content)
        idx = 0
        if tree.body and ast.get_docstring(tree, clean=False) is not None:
            insert_at = tree.body[0].end_lineno
            idx = 1
        # `from __future__ import ...` doit rester la toute première
        # instruction du fichier (juste après une éventuelle docstring) —
        # Python refuse tout autre code avant elle. Si le fichier en a
        # une (ou plusieurs, sur des lignes séparées), on saute par-dessus
        # avant d'insérer notre import, sinon on la fait suivre d'un
        # import normal et le fichier ne compile plus (SyntaxError).
        while idx < len(tree.body) and isinstance(tree.body[idx], ast.ImportFrom) and tree.body[idx].module == "__future__":
            insert_at = tree.body[idx].end_lineno
            idx += 1
    except SyntaxError:
        insert_at = 0
    lines = content.splitlines(keepends=True)
    lines.insert(insert_at, import_line)
    return "".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Patche le code source : remplace les textes UI en dur par t(clé).")
    parser.add_argument("source_dir", nargs="?", default=".", help="Dossier source à patcher")
    args = parser.parse_args()

    source_dir = Path(args.source_dir).resolve()
    total_files, total_patches = 0, 0
    for py_file in sorted(source_dir.rglob("*.py")):
        if "__pycache__" in py_file.parts or "base_projects" in py_file.parts or "patchs" in py_file.parts or py_file.name in EXCLUDED_FILES or py_file.name in (
            "i18n.py", "i18n_extract.py", "i18n_patch.py",
            "i18n_extract_fstrings.py", "i18n_patch_fstrings.py",
        ):
            continue
        n = patch_file(py_file, source_dir)
        if n:
            total_files += 1
            total_patches += n
            print(f"  {py_file.relative_to(source_dir)} : {n} texte(s) patché(s)")

    print(f"\n{total_patches} textes patchés dans {total_files} fichier(s). Sauvegardes .bak créées à côté.")


if __name__ == "__main__":
    main()
