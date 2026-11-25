"""Patch automatique du code source pour les f-strings : remplace chaque
f-string traduisible repérée par i18n_extract_fstrings.py par un appel
tf("clé", expr0, expr1, ...) — le texte fixe part dans le JSON, les
expressions restent dans le code (elles ne peuvent pas en sortir), et
tf() reconstruit la chaîne finale au runtime avec .format().

    label=f"Bonjour {nom}, vous avez {age} ans"
        devient
    label=tf("app.py:42:12", nom, age)

La clé est calculée exactement comme dans i18n_extract_fstrings.py (même
position fichier:ligne:colonne), donc aucune resynchronisation n'est
nécessaire entre les deux scripts — comme pour i18n_patch.py/i18n_extract.py.

Usage (après i18n_extract.py ET i18n_extract_fstrings.py, dans n'importe
quel ordre entre eux, mais toujours APRÈS les deux extractions) :
    python3 gykhamine_studio/i18n_extract.py gykhamine_studio --out local/langues/fr.json
    python3 gykhamine_studio/i18n_extract_fstrings.py gykhamine_studio --out local/langues/fr.json
    python3 gykhamine_studio/i18n_patch.py gykhamine_studio
    python3 gykhamine_studio/i18n_patch_fstrings.py gykhamine_studio

Par prudence, chaque fichier modifié est d'abord sauvegardé en .py.bak
(écrasant le .bak du passage i18n_patch.py s'il y en avait un — faire une
copie du dossier avant de lancer les patchs si les deux .bak doivent être
conservés séparément).

NOTE (async_utils) : ce module est un SCRIPT CLI de développement (invoqué
via `python3 .../i18n_patch_fstrings.py <dossier>`, jamais importé ni
appelé depuis l'application GTK elle-même — grep confirmé : les deux seules
références ailleurs dans le projet, i18n_patch.py et i18n.py, ne sont que
des mentions en commentaire/liste d'exclusion, pas des appels). Il tourne
donc systématiquement HORS de toute boucle GTK, en ligne de commande, à la
manière d'un outil de build — malgré ses appels bloquants réels (lecture/
écriture de chaque fichier .py du projet via patch_file()/path.read_text/
write_text). Aucune conversion à async_utils.run_async n'est pertinente
ici : il n'y a pas d'interface à geler."""
from __future__ import annotations
import argparse
import re
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from i18n_extract import _is_implicit_concat, _valid_match_context, EXCLUDED_FILES  # noqa: E402
from i18n_extract_fstrings import _RE_KWARG_F, _RE_METHOD_F, _RE_CALL_F, template_and_args  # noqa: E402
from i18n_patch import _insert_after_imports  # noqa: E402


def _patch_line(lines: list[str], line_idx: int, rel_path: str) -> tuple[str, int]:
    line = lines[line_idx]
    lineno = line_idx + 1
    count = 0
    matches = list(_RE_KWARG_F.finditer(line)) + list(_RE_METHOD_F.finditer(line)) + list(_RE_CALL_F.finditer(line))
    matches.sort(key=lambda m: m.start(), reverse=True)
    for m in matches:
        raw = m.group("text")
        if _is_implicit_concat(lines, line_idx, m.end()):
            continue
        # Déjà patché ? (ré-exécution du script) — juste avant le préfixe f
        # détecté, on trouve "tf(" : on ne double-wrap pas.
        head = line[:m.start("prefix")]
        if re.search(r'\btf\(\s*$', head):
            continue
        template, args, translatable = template_and_args(raw)
        if not translatable:
            continue
        key = f"{rel_path}:{lineno}:{m.start('text')}"
        args_src = ", ".join(args)
        call = f'tf("{key}", {args_src})' if args_src else f'tf("{key}")'
        # On ne remplace qu'à partir du préfixe f/rf (m.start("prefix")) :
        # tout ce qui précède — "label=" pour un kwarg, ".set_text(" pour un
        # appel de méthode — doit rester intact, seul le littéral f"..." est
        # remplacé par l'appel tf(...). C'est l'équivalent, avec un groupe
        # "prefix" en plus, de m.start("q") dans i18n_patch.py.
        line = line[:m.start("prefix")] + call + line[m.end():]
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

    if ensure_import:
        content = _ensure_tf_import(content, path, root)

    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(original, encoding="utf-8")
    path.write_text(content, encoding="utf-8")
    return total


def _ensure_tf_import(content: str, path: Path, root: Path) -> str:
    """Ajoute `tf` à un `from ...i18n import t` déjà présent (posé par
    i18n_patch.py) plutôt que de dupliquer une ligne d'import, ou crée la
    ligne complète si le fichier n'a encore aucun import i18n."""
    m = re.search(r'^from (\.+)i18n import (.+)$', content, re.MULTILINE)
    if m:
        names = [n.strip() for n in m.group(2).split(',')]
        if 'tf' not in names:
            names.append('tf')
            new_line = f"from {m.group(1)}i18n import {', '.join(names)}"
            content = content[:m.start()] + new_line + content[m.end():]
        return content
    depth = len(path.relative_to(root).parts) - 1
    import_line = "from " + ("." * (depth + 1)) + "i18n import t, tf\n"
    return _insert_after_imports(content, import_line)


def main():
    parser = argparse.ArgumentParser(description="Patche le code source : remplace les f-strings UI traduisibles par tf(clé, ...).")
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
            print(f"  {py_file.relative_to(source_dir)} : {n} f-string(s) patchée(s)")

    print(f"\n{total_patches} f-strings patchées dans {total_files} fichier(s). Sauvegardes .bak créées à côté.")


if __name__ == "__main__":
    main()
