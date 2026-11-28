"""Extraction automatique des textes en CONCATÉNATION IMPLICITE de
littéraux — complète i18n_extract.py et i18n_extract_fstrings.py, qui
ignorent tous les deux ce cas (voir i18n_extract._is_implicit_concat,
qui existe justement pour NE PAS couper dedans). Même principe que les
deux autres : on ne modifie AUCUN fichier .py ici, on repère les textes
et on les ajoute au MÊME fr.json.

Cas visé (déjà exclu par choix des deux extracteurs précédents) :

    label="Le contenu... "
          "sera remplacé..."

    show_toast("Permet à un autre poste de récupérer/mettre à jour "
               "le projet ouvert (ZIP)...")

Ici, contrairement aux deux autres extracteurs (regex ligne par ligne),
on utilise le module `ast` : Python fusionne lui-même en un seul
ast.Constant les littéraux adjacents ("a" "b" == "ab") — c'est le
mécanisme le plus fiable pour obtenir le texte déjà concaténé, y compris
quand la coupure tombe sur plusieurs lignes. On ne considère un nœud que
si son empreinte source (ast.get_source_segment) contient RÉELLEMENT
plusieurs jetons STRING (via tokenize) : un simple littéral "a" ne doit
jamais être re-traité ici, il l'est déjà par i18n_extract.py.

La clé générée pointe sur lineno:col_offset du DÉBUT du premier fragment
— même convention que les deux autres extracteurs (fichier.py:ligne:col).

Limite assumée : seuls les enchaînements de littéraux "..." adjacents
purs sont traités (pas de f-string mêlée à un littéral simple dans le
même enchaînement — cas absent des 65-67 occurrences relevées ; si un tel
mélange apparaît un jour, il tombera silencieusement hors de ce script,
comme avant, plutôt que de produire un gabarit incorrect).

Usage :
    python3 patchs/i18n_extract_concat.py [dossier_source] [--out sortie.json]
"""
from __future__ import annotations
import argparse
import ast
import io
import json
import tokenize
from pathlib import Path

from i18n_extract import _KWARGS, _METHODS, _CALL_FUNCS, _is_translatable, EXCLUDED_FILES


def _is_implicit_concat_segment(segment: str) -> bool:
    """True si l'empreinte source du nœud contient plus d'un jeton STRING
    — signe que le ast.Constant vient de fusionner plusieurs littéraux
    adjacents, pas un seul. Un jeton non-STRING ne peut apparaître ici que
    si get_source_segment a capturé un peu de contexte parasite ; on ne
    compte donc que les STRING, jamais le nombre total de jetons."""
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(segment).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return False
    return sum(1 for tok in tokens if tok.type == tokenize.STRING) > 1


def _iter_string_constant_targets(tree: ast.AST):
    """Parcourt l'arbre et retourne chaque nœud ast.Constant (str) qui
    occupe une position 'texte affiché à l'utilisateur' déjà repérée par
    i18n_extract.py : kwarg=, .methode(...), fonction(...) — mêmes listes
    _KWARGS/_METHODS/_CALL_FUNCS, pour ne traiter QUE les emplacements
    déjà couverts ailleurs, jamais un nouveau périmètre."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        for kw in node.keywords:
            if kw.arg in _KWARGS and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                yield kw.value
        if isinstance(node.func, ast.Attribute) and node.func.attr in _METHODS and node.args:
            v = node.args[0]
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                yield v
        if isinstance(node.func, ast.Name) and node.func.id in _CALL_FUNCS and node.args:
            v = node.args[0]
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                yield v


def extract_file(path: Path, root: Path) -> dict[str, str]:
    found: dict[str, str] = {}
    try:
        content = path.read_text(encoding="utf-8")
    except Exception:
        return found
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return found
    rel = path.relative_to(root).as_posix()
    seen_positions: set[tuple[int, int]] = set()

    for node in _iter_string_constant_targets(tree):
        pos = (node.lineno, node.col_offset)
        if pos in seen_positions:
            continue  # même nœud vu deux fois (ex. kwarg ET premier positional d'un même appel imbriqué)
        segment = ast.get_source_segment(content, node)
        if not segment or not _is_implicit_concat_segment(segment):
            continue  # littéral simple : déjà traité par i18n_extract.py, on n'y touche pas
        text = node.value
        if not _is_translatable(text):
            continue
        seen_positions.add(pos)
        key = f"{rel}:{node.lineno}:{node.col_offset}"
        found[key] = text
    return found


def extract_dir(source_dir: Path) -> dict[str, str]:
    catalog: dict[str, str] = {}
    for py_file in sorted(source_dir.rglob("*.py")):
        if "__pycache__" in py_file.parts or "base_projects" in py_file.parts or "patchs" in py_file.parts or py_file.name in EXCLUDED_FILES:
            continue
        catalog.update(extract_file(py_file, source_dir))
    return catalog


def main():
    parser = argparse.ArgumentParser(description="Extrait les textes en concaténation implicite dans le même JSON de langue de référence.")
    parser.add_argument("source_dir", nargs="?", default=".", help="Dossier source à scanner (par défaut: .)")
    parser.add_argument("--out", default="fr.json", help="Fichier JSON de sortie (défaut: fr.json — le même que i18n_extract.py)")
    args = parser.parse_args()

    source_dir = Path(args.source_dir).resolve()
    out_path = Path(args.out)

    catalog = extract_dir(source_dir)

    # Fusion : on ne touche jamais aux clés déjà présentes, on ajoute
    # seulement les nouvelles (même règle que les deux autres extracteurs).
    if out_path.is_file():
        try:
            existing = json.loads(out_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}
        for key, text in catalog.items():
            existing.setdefault(key, text)
        catalog = existing

    out_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    print(f"{len(catalog)} entrées dans le catalogue (littéraux + f-strings + concaténations) → {out_path}")


if __name__ == "__main__":
    main()
