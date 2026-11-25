"""graph_compiler.py — Écriture réelle des imports en attente — Serena
=============================================================================
Historique : ce module compilait autrefois un graphe de nœuds visuel
(widgets/node_canvas_widget, aujourd'hui supprimé) en instructions
Python réelles (`compile_canvas`, `to_logic_nodes`, `CompiledGraph`,
`_topological_order`, `GraphCycleError`, `GraphResolutionError`). Le
Canvas de nœuds a été retiré au profit de l'insertion directe
(`UniversalBuilderDialog.on_insert_code` -> `LogicEditorWidget.
insert_compiled_nodes()`/`add_pending_imports()`, voir
widgets/universal_builder_dialog.py et widgets/logic_editor_widget.py) :
tout ce qui ne servait qu'au graphe a donc disparu de ce fichier.

Ce qui reste, et qui est indépendant du canevas, est conservé tel quel :
`ensure_imports_in_file()` écrit réellement les imports mémorisés par
`LogicEditorWidget.add_pending_imports()` en tête du fichier réel, au
moment où l'appelant (`_on_save` de chaque constructeur no-code) sauvegarde
le corps modifié.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

from .async_utils import run_async

_IMPORT_MARKER_RE_CACHE: dict[str, re.Pattern] = {}


def _import_marker_re(module_root: str) -> re.Pattern:
    """Motif reconnaissant toute ligne qui importe déjà `module_root`,
    sous n'importe laquelle de ses formes usuelles : `import X`,
    `import X as y`, `import X.sub`, `from X import y`, `from X.sub
    import y` — un simple `marker in src` (comme dans les
    `_ensure_import_line` de django_view_analyzer.py/django_models_dialog.py/
    django_forms_dialog.py) ne suffit pas ici car on ne dispose que d'un
    nom de module racine, jamais de la ligne complète."""
    pattern = _IMPORT_MARKER_RE_CACHE.get(module_root)
    if pattern is None:
        name = re.escape(module_root)
        pattern = re.compile(
            rf"^\s*(import\s+{name}(\.\w+)*(\s+as\s+\w+)?\s*$|from\s+{name}(\.\w+)*\s+import\s+)",
            re.MULTILINE,
        )
        _IMPORT_MARKER_RE_CACHE[module_root] = pattern
    return pattern


def render_import_spec(entry) -> str:
    """Rend la ligne d'import textuelle (sans le `\\n`) correspondant à
    `entry` — soit la forme historique (simple nom de module racine,
    ex. `"math"` → `import math`), soit un dict enrichi
    `{"module", "symbol", "alias"}` produit par
    `CallableOperation.generate_call` quand l'utilisateur a demandé un
    alias et/ou un import ciblé (`from module import symbol as alias`)
    depuis l'explorateur de dépendances (§ gestion des dépendances,
    « ajouter as et renommer chaque import de méthode »). Centralisé ici
    pour que le bandeau d'aperçu de LogicEditorWidget et l'écriture
    réelle par ensure_imports_in_file ne divergent jamais."""
    if isinstance(entry, dict):
        module = (entry.get("module") or "").strip()
        symbol = (entry.get("symbol") or "").strip()
        alias = (entry.get("alias") or "").strip()
        line = f"from {module} import {symbol}" if symbol else f"import {module}"
        if alias:
            line += f" as {alias}"
        return line
    return f"import {entry}"


def ensure_imports_in_file(file_path: str | Path, required_imports: list) -> list:
    """Écrit réellement les imports listés (typiquement
    `LogicEditorWidget.pending_imports`) en tête de `file_path`, au lieu
    de se contenter de les journaliser. Réutilise le même principe
    d'insertion que les `_ensure_import_line` déjà en place (après le
    dernier import/commentaire de tête, sinon en toute première ligne),
    sans dupliquer ces fonctions existantes — celles-ci restent dédiées à
    une ligne d'import EXPLICITE fournie par leur appelant (ex. `from
    .models import Article`), alors qu'ici chaque entrée est soit un nom
    de module racine (forme historique, transformé en ligne `import
    <module>` puis dédupliqué par un motif plus large qu'un simple
    `marker in src`), soit un dict `{"module", "symbol", "alias"}` (import
    ciblé et/ou aliasé, dédupliqué par comparaison exacte de la ligne
    déjà présente ou non dans le fichier — un alias donné est un choix
    explicite de l'utilisateur, jamais fusionné avec un autre import du
    même module).

    Idempotent (un import déjà présent, sous la forme demandée, n'est
    jamais réécrit) ; backup `.bak` avant écriture ; `ast.parse()` de
    revérification sur le résultat, jamais écrit si invalide (mêmes
    garde-fous que le reste du projet). Retourne la liste des lignes
    d'import réellement ajoutées (vide si tout était déjà présent)."""
    path = Path(file_path)
    if not required_imports:
        return []
    if not path.is_file():
        raise ValueError(f"Fichier introuvable pour l'écriture des imports : {path}")

    src = path.read_text(encoding="utf-8", errors="replace")
    lines = src.splitlines(keepends=True)
    existing_stripped = {l.strip() for l in lines}

    added: list = []
    seen_roots: set = set()
    to_insert: list = []
    for entry in required_imports:
        if isinstance(entry, dict):
            text = render_import_spec(entry)
            if not text.strip() or text in seen_roots or text in existing_stripped:
                continue
            seen_roots.add(text)
            to_insert.append(text + "\n")
            added.append(text)
            continue
        module_root = entry
        if not module_root or module_root in seen_roots:
            continue
        seen_roots.add(module_root)
        if _import_marker_re(module_root).search(src):
            continue  # déjà importé sous une forme ou une autre — jamais dupliqué
        line = f"import {module_root}\n"
        to_insert.append(line)
        added.append(line.rstrip("\n"))

    if not to_insert:
        return []

    # Position d'insertion par AST plutôt que par heuristique texte (les
    # `_ensure_import_line` existantes s'arrêtent à la première ligne qui
    # ne ressemble pas à un import/commentaire/blanc — ce qui insère AVANT
    # un docstring de module, lui faisant perdre son statut de docstring
    # puisque seule la toute première instruction du fichier en tient
    # lieu) : on saute explicitement le docstring de module s'il existe,
    # puis tous les `import`/`from ... import` de tête qui le suivent.
    try:
        tree = ast.parse(src)
    except SyntaxError:
        tree = None

    insert_at = 0
    if tree is not None and tree.body:
        first = tree.body[0]
        idx = 0
        if (isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant)
                and isinstance(first.value.value, str)):
            insert_at = first.end_lineno
            idx = 1
        for stmt in tree.body[idx:]:
            if isinstance(stmt, (ast.Import, ast.ImportFrom)):
                insert_at = stmt.end_lineno
            else:
                break

    lines[insert_at:insert_at] = to_insert
    updated = "".join(lines)

    ast.parse(updated)  # jamais écrit si le résultat n'est plus du Python valide

    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    path.write_text(updated, encoding="utf-8")
    return added


_INCLUDE_MARKER_RE_CACHE: dict[str, "re.Pattern"] = {}


def _include_marker_re(header: str) -> "re.Pattern":
    """Motif reconnaissant toute ligne qui inclut déjà `header`, sous ses
    deux formes usuelles : `#include <header>` ou `#include "header"` —
    même principe que _import_marker_re, adapté à la syntaxe C (pas de
    `from ... import`, pas de variante `.sub`/`as alias`)."""
    pattern = _INCLUDE_MARKER_RE_CACHE.get(header)
    if pattern is None:
        name = re.escape(header)
        pattern = re.compile(rf'^\s*#\s*include\s*[<"]{name}[>"]', re.MULTILINE)
        _INCLUDE_MARKER_RE_CACHE[header] = pattern
    return pattern


def render_c_include_spec(header: str) -> str:
    """Rend la ligne `#include` textuelle (sans le `\\n`) correspondant à
    `header` — un nom d'en-tête système (ex. "stdlib.h" → `#include
    <stdlib.h>`), seule forme produite aujourd'hui par callable_operation.
    CallableOperation.generate_call (BACKEND_C_SYSTEM). Centralisé ici pour
    que le bandeau d'aperçu de NativeEditorWidget et l'écriture réelle par
    ensure_includes_in_file ne divergent jamais (même rôle que
    render_import_spec côté Python)."""
    return f"#include <{header.strip()}>"


def ensure_includes_in_file(file_path: str | Path, required_includes: list) -> list:
    """§correctif « dépendance dans le contexte du code C » : équivalent
    C de ensure_imports_in_file ci-dessus — écrit réellement les en-têtes
    listés (typiquement `NativeEditorWidget.pending_imports`) en tête de
    `file_path`, jamais via ensure_imports_in_file (syntaxe `import`
    Python invalide dans un fichier .c/.h). Idempotent (un #include déjà
    présent, sous n'importe laquelle de ses deux formes, n'est jamais
    réécrit) ; backup `.bak` avant écriture. Pas de revérification par
    `ast.parse` (spécifique Python, inapplicable au C/C++) — l'insertion
    reste néanmoins purement textuelle, en tête de fichier, jamais une
    réécriture du reste du contenu (même garde-fou que le reste du
    projet : §71/§93)."""
    path = Path(file_path)
    if not required_includes:
        return []
    if not path.is_file():
        raise ValueError(f"Fichier introuvable pour l'écriture des en-têtes : {path}")

    src = path.read_text(encoding="utf-8", errors="replace")
    lines = src.splitlines(keepends=True)

    added: list = []
    seen: set = set()
    to_insert: list = []
    for header in required_includes:
        header = (header or "").strip()
        if not header or header in seen:
            continue
        seen.add(header)
        if _include_marker_re(header).search(src):
            continue  # déjà inclus sous une forme ou une autre — jamais dupliqué
        line = render_c_include_spec(header) + "\n"
        to_insert.append(line)
        added.append(line.rstrip("\n"))

    if not to_insert:
        return []

    # Position d'insertion : après le dernier #include de tête déjà
    # présent (et les commentaires/lignes vides qui les séparent), sinon en
    # toute première ligne — même heuristique que les `_ensure_import_line`
    # déjà en place ailleurs dans le projet pour d'autres langages.
    include_re = re.compile(r'^\s*#\s*include\s*[<"][^>"]+[>"]')
    insert_at = 0
    for i, line in enumerate(lines):
        stripped = line.strip()
        if include_re.match(line) or stripped == "" or stripped.startswith("//") or stripped.startswith("/*"):
            if include_re.match(line):
                insert_at = i + 1
            continue
        break

    lines[insert_at:insert_at] = to_insert
    updated = "".join(lines)

    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    path.write_text(updated, encoding="utf-8")
    return added


def ensure_imports_in_file_async(file_path: str | Path, required_imports: list,
                                  *, on_done=None, on_error=None) -> "threading.Thread":
    """Variante asynchrone de `ensure_imports_in_file`, pour les appelants
    GTK (`_on_save` de chaque constructeur no-code — django_signals_dialog.py,
    django_forms_dialog.py, django_models_dialog.py, django_templatetags_dialog.py,
    logic_module_dialog.py, django_middleware_celery_dialog.py,
    django_admin_builder_dialog.py, django_views_builder_dialog.py,
    block_card.py) qui appellent aujourd'hui la version synchrone au moment
    même de l'enregistrement, sur le thread GTK principal : cette dernière
    fait de l'I/O disque réelle (lecture + écriture + backup `.bak`) suivie
    d'une revérification `ast.parse()`, jamais garantie instantanée (gros
    fichier, disque lent, réseau si `file_path` est monté à distance).

    Construite sur `async_utils.run_async` — `work()` ne fait que l'I/O et
    le calcul, `on_done(added)` (liste des lignes d'import réellement
    ajoutées, identique au retour synchrone) et `on_error(exc)` sont
    rappelés sur le thread GTK principal. Ne remplace pas
    `ensure_imports_in_file`, qui reste utilisée telle quelle par tout
    appelant existant tant qu'il n'a pas été migré vers cette variante.

    Retourne le `threading.Thread` déjà démarré (voir `run_async`)."""
    def _work():
        return ensure_imports_in_file(file_path, required_imports)
    return run_async(_work, on_done=on_done, on_error=on_error)
