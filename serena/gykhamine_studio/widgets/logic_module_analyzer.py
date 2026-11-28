"""Analyseur AST des modules de logique métier — Serena
===================================================================
ANALYSE (lecture seule) du « PROMPT MAÎTRE — SYSTÈME DE LOGIQUE PYTHON
LOW-CODE POUR DJANGO » (cahier des charges « Écriture », 59 §). Objectif du
cahier des charges (§1/§59) : ne pas limiter la logique métier aux vues —
un fichier Python de services/logic/domain/business/... doit devenir aussi
navigable/éditable qu'une vue, un Model ou un Form.

Même patron que widgets/django_view_analyzer.py (schéma d'analyse « lite »,
AST comme source de vérité, jamais de format propriétaire — §4) et même
réutilisation de widgets/logic_ir.py pour l'édition de corps de fonction
(déjà partagé par DjangoViewsBuilderDialog et DjangoAdminBuilderDialog via
widgets/logic_editor_widget.LogicEditorWidget — §4 : ne pas dupliquer).

── Périmètre volontairement circonscrit (pour ne rien dupliquer) ────────────
views.py, models.py, forms.py, admin.py, urls.py, settings.py, apps.py,
wsgi.py/asgi.py, manage.py, les migrations et les tests possèdent déjà
chacun leur éditeur dédié dans le Control Panel (ou n'ont pas vocation à
être ici). Ce module scanne donc precisément ce que le cahier des charges
signale comme actuellement invisible pour l'utilisateur (§2/§5) : tout le
reste — services/, logic/, domain/, business/, operations/, helpers/,
utils/, repositories/, selectors/, use_cases/, commands/, tasks/, api/, ou
n'importe quel autre emplacement réel du projet ne correspondant à aucune
convention connue (§5 : « Le système doit comprendre leur contenu avant de
déterminer leur rôle »). La classification (§6) reste indicative et jamais
bloquante — l'utilisateur peut toujours regarder/éditer n'importe quel
fichier via [Voir le code].
"""
from __future__ import annotations
import ast
from dataclasses import dataclass, field
from pathlib import Path

from .django_project_utils import _IGNORED_DIRS
from .. import logic_ir
from ..async_utils import run_async
from ..i18n import tf

# Fichiers/rôles déjà couverts par un éditeur dédié — jamais re-proposés ici
# (§4 du cahier des charges général : ne jamais dupliquer un outil existant).
_EXCLUDED_STEMS = {
    "views", "models", "forms", "admin", "urls", "settings", "apps",
    "wsgi", "asgi", "manage", "middleware", "celery",
}
_EXCLUDED_DIR_PARTS = {"migrations", "tests", "test"}

# §5 : dossiers évocateurs d'un module de logique, sans jamais s'y limiter —
# un fichier hors de cette liste est quand même scanné (§5 dernier §).
_LOGIC_DIR_HINTS = {
    "services", "service", "logic", "domain", "business", "operations",
    "helpers", "utils", "repositories", "selectors", "controllers",
    "use_cases", "commands", "tasks", "api",
}

# §6 : rôles sémantiques possibles.
ROLE_VIEW, ROLE_MODEL, ROLE_FORM = "VIEW", "MODEL", "FORM"
ROLE_SERVICE, ROLE_LOGIC, ROLE_UTILITY = "SERVICE", "LOGIC", "UTILITY"
ROLE_REPOSITORY, ROLE_SELECTOR, ROLE_SERIALIZER = "REPOSITORY", "SELECTOR", "SERIALIZER"
ROLE_TASK, ROLE_COMMAND = "TASK", "COMMAND"
ROLE_MIXED, ROLE_UNKNOWN, ROLE_CUSTOM = "MIXED", "UNKNOWN", "CUSTOM"

_DIR_HINT_ROLE = {
    "services": ROLE_SERVICE, "service": ROLE_SERVICE,
    "logic": ROLE_LOGIC, "domain": ROLE_LOGIC, "business": ROLE_LOGIC, "operations": ROLE_LOGIC,
    "helpers": ROLE_UTILITY, "utils": ROLE_UTILITY,
    "repositories": ROLE_REPOSITORY, "selectors": ROLE_SELECTOR,
    "controllers": ROLE_VIEW, "use_cases": ROLE_LOGIC,
    "commands": ROLE_COMMAND, "tasks": ROLE_TASK, "api": ROLE_SERVICE,
}

# §14 : catalogue des opérations ORM Django reconnues.
ORM_METHODS = {
    "all", "filter", "exclude", "get", "get_or_create", "update_or_create",
    "first", "last", "exists", "count", "order_by", "distinct", "values",
    "values_list", "annotate", "aggregate", "select_related",
    "prefetch_related", "create", "update", "delete", "bulk_create",
    "bulk_update",
}

# §12 : annotations simples reconnues pour un affichage lisible côté UI.
_SIMPLE_TYPE_NAMES = {
    "int", "str", "float", "bool", "bytes", "Decimal", "list", "dict",
    "set", "tuple", "date", "datetime", "Any", "None",
}

# §47 : constructions Python avancées — présence => statut PARTIAL/ADVANCED
# plutôt qu'une tentative de simplification destructrice (§47 dernier §).
_ADVANCED_NODE_TYPES = (
    ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp,
    ast.Yield, ast.YieldFrom, ast.Await, ast.AsyncFunctionDef,
    ast.NamedExpr,  # walrus :=
)
if hasattr(ast, "Match"):
    _ADVANCED_NODE_TYPES = _ADVANCED_NODE_TYPES + (ast.Match,)


def _unparse(node) -> str:
    try:
        return ast.unparse(node).strip()
    except Exception:
        return "<?>"


# ── Schémas (§45 : LogicModuleSchema / FunctionSchema / ClassSchema...) ──────

@dataclass
class ParamSchema:
    """§11/§12 — un paramètre de fonction, avec annotation quand connue."""
    name: str
    annotation: str = ""
    default: str = ""
    kind: str = "positional"  # positional | keyword_only | vararg | kwarg


@dataclass
class FunctionSchema:
    """§10/§11/§45 — une fonction ou méthode, prête pour l'affichage visuel
    « Entrées / Logique / Sortie » et pour widgets/logic_editor_widget."""
    name: str
    source_file: Path
    line_start: int
    line_end: int
    class_name: str | None = None           # None si fonction top-level
    parameters: list = field(default_factory=list)   # list[ParamSchema], hors self/cls
    return_annotation: str = ""
    docstring: str = ""
    decorators: list = field(default_factory=list)
    calls: list = field(default_factory=list)         # noms de fonctions/méthodes appelées
    models_touched: list = field(default_factory=list)  # §15 : Model.objects.xxx détectés
    orm_operations: list = field(default_factory=list)   # §14
    conditions: int = 0
    loops: int = 0
    tries: int = 0
    is_celery_task: bool = False              # §43 — @shared_task / @app.task
    is_async: bool = False
    status: str = "FULL"                      # §46 : FULL | PARTIAL | ADVANCED | UNKNOWN


@dataclass
class ClassSchema:
    name: str
    base_classes: list = field(default_factory=list)
    methods: list = field(default_factory=list)  # list[FunctionSchema]


@dataclass
class LogicModuleSchema:
    """§3/§45 — un fichier Python de logique métier."""
    source_file: Path
    role: str = ROLE_UNKNOWN
    functions: list = field(default_factory=list)   # list[FunctionSchema], top-level
    classes: list = field(default_factory=list)      # list[ClassSchema]
    imports: dict = field(default_factory=dict)      # {nom_importé: module_source}
    dependencies: list = field(default_factory=list)  # §19 : autres LogicModule importés (relatifs au projet)


# ── Scan (§5) ─────────────────────────────────────────────────────────────

def find_logic_module_files(project_root: Path) -> list[Path]:
    """Scanne tout *.py du projet (§5), en excluant les fichiers déjà pris
    en charge par un éditeur dédié (views/models/forms/admin/urls/settings/
    migrations/tests — voir note de périmètre en tête de module)."""
    if not project_root or not project_root.is_dir():
        return []
    found: set[Path] = set()
    for p in project_root.rglob("*.py"):
        try:
            rel_parts = p.relative_to(project_root).parts
        except ValueError:
            continue
        if any(part in _IGNORED_DIRS for part in rel_parts):
            continue
        if any(part in _EXCLUDED_DIR_PARTS for part in rel_parts):
            continue
        if p.stem in _EXCLUDED_STEMS:  # les fichiers en « _ » (_utils.py, __init__.py) sont des modules comme les autres
            continue
        found.add(p)
    return sorted(found)


def find_logic_module_files_async(project_root: Path, on_done=None, on_error=None):
    """Variante asynchrone de `find_logic_module_files` (parcours récursif
    de tout le projet, `rglob("*.py")`)."""
    return run_async(lambda: find_logic_module_files(project_root), on_done=on_done, on_error=on_error)


def _collect_imports(tree: ast.Module) -> dict:
    imports = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            for alias in node.names:
                imports[alias.asname or alias.name] = mod
        elif isinstance(node, ast.Import):
            for alias in node.names:
                imports[alias.asname or alias.name.split(".")[0]] = alias.name
    return imports


def _is_model_module(mod: str) -> bool:
    return mod.endswith(".models") or mod == "models" or ".models." in mod


# ── Classification sémantique (§6) ───────────────────────────────────────

def classify_module_role(path: Path, tree: ast.Module) -> str:
    """§6 : rôle probable, jamais bloquant (l'UI permet toujours de le
    changer manuellement en session)."""
    parent = path.parent.name.lower()
    if parent in _DIR_HINT_ROLE:
        return _DIR_HINT_ROLE[parent]
    if path.stem == "serializers" or parent == "serializers":
        return ROLE_SERIALIZER
    if path.stem == "tasks" or parent == "tasks":
        return ROLE_TASK
    if "commands" in path.parts:
        return ROLE_COMMAND

    # Heuristiques de contenu (§5 : « comprendre leur contenu ») quand
    # l'emplacement ne suffit pas à conclure.
    has_model_base = False
    has_form_base = False
    has_view_shape = False
    orm_calls = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            bases = [_unparse(b) for b in node.bases]
            if any("models.Model" in b or b == "Model" for b in bases):
                has_model_base = True
            if any("Form" in b for b in bases):
                has_form_base = True
            if any("View" in b for b in bases):
                has_view_shape = True
        if isinstance(node, ast.FunctionDef) and node.args.args:
            first = node.args.args[0].arg
            if first == "request":
                has_view_shape = True
        if isinstance(node, ast.Attribute) and node.attr in ORM_METHODS:
            orm_calls += 1

    found = [r for r, present in (
        (ROLE_MODEL, has_model_base), (ROLE_FORM, has_form_base), (ROLE_VIEW, has_view_shape),
    ) if present]
    if len(found) > 1:
        return ROLE_MIXED
    if found:
        return found[0]
    if orm_calls:
        return ROLE_SERVICE
    if tree.body:
        return ROLE_LOGIC if any(isinstance(n, ast.FunctionDef) for n in tree.body) else ROLE_UTILITY
    return ROLE_UNKNOWN


# ── Analyse d'une fonction (§10/§11/§13/§14/§43/§46/§47) ─────────────────

def _params_from_args(args: ast.arguments) -> list:
    params = []
    defaults = [None] * (len(args.args) - len(args.defaults)) + list(args.defaults)
    for arg, default in zip(args.args, defaults):
        if arg.arg in ("self", "cls"):
            continue
        params.append(ParamSchema(
            name=arg.arg,
            annotation=_unparse(arg.annotation) if arg.annotation else "",
            default=_unparse(default) if default is not None else "",
            kind="positional",
        ))
    if args.vararg:
        params.append(ParamSchema(name=args.vararg.arg, kind="vararg",
                                   annotation=_unparse(args.vararg.annotation) if args.vararg.annotation else ""))
    kw_defaults = args.kw_defaults
    for arg, default in zip(args.kwonlyargs, kw_defaults):
        params.append(ParamSchema(
            name=arg.arg, kind="keyword_only",
            annotation=_unparse(arg.annotation) if arg.annotation else "",
            default=_unparse(default) if default is not None else "",
        ))
    if args.kwarg:
        params.append(ParamSchema(name=args.kwarg.arg, kind="kwarg",
                                   annotation=_unparse(args.kwarg.annotation) if args.kwarg.annotation else ""))
    return params


def _analyze_function(node, source_file: Path, imports: dict, class_name: str | None = None) -> FunctionSchema:
    schema = FunctionSchema(
        name=node.name, source_file=source_file,
        line_start=node.decorator_list[0].lineno if node.decorator_list else node.lineno,
        line_end=getattr(node, "end_lineno", node.lineno),
        class_name=class_name,
        parameters=_params_from_args(node.args),
        return_annotation=_unparse(node.returns) if node.returns else "",
        docstring=ast.get_docstring(node) or "",
        decorators=[_unparse(d) for d in node.decorator_list],
        is_async=isinstance(node, ast.AsyncFunctionDef),
    )
    schema.is_celery_task = any(
        d.split("(")[0].strip() in ("shared_task", "app.task") for d in schema.decorators
    )

    calls, models_touched, orm_ops = set(), set(), set()
    advanced = False
    for sub in ast.walk(node):
        if isinstance(sub, ast.If):
            schema.conditions += 1
        elif isinstance(sub, (ast.For, ast.While)):
            schema.loops += 1
        elif isinstance(sub, ast.Try):
            schema.tries += 1
        elif isinstance(sub, _ADVANCED_NODE_TYPES):
            advanced = True
        elif isinstance(sub, ast.Call):
            fn = sub.func
            if isinstance(fn, ast.Name):
                calls.add(fn.id)
            elif isinstance(fn, ast.Attribute):
                calls.add(fn.attr)
                if fn.attr in ORM_METHODS:
                    orm_ops.add(fn.attr)
                    # §15 : remonter jusqu'au nom du Model, ex. Product.objects.filter(...)
                    base = fn.value
                    if isinstance(base, ast.Attribute) and base.attr == "objects" and isinstance(base.value, ast.Name):
                        models_touched.add(base.value.id)
                    elif isinstance(base, ast.Name):
                        models_touched.add(base.id)

    schema.calls = sorted(calls)
    schema.models_touched = sorted(models_touched)
    schema.orm_operations = sorted(orm_ops)
    schema.status = "ADVANCED" if advanced else "FULL"
    return schema


def analyze_logic_module(path: Path) -> LogicModuleSchema:
    """§3/§5/§45 : analyse complète (lecture seule) d'un module de logique."""
    src = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    imports = _collect_imports(tree)
    module = LogicModuleSchema(source_file=path, imports=imports)
    module.role = classify_module_role(path, tree)

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            module.functions.append(_analyze_function(node, path, imports))
        elif isinstance(node, ast.ClassDef):
            cls = ClassSchema(name=node.name, base_classes=[_unparse(b) for b in node.bases])
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    cls.methods.append(_analyze_function(item, path, imports, class_name=node.name))
            module.classes.append(cls)

    # §19 : dépendances vers d'autres modules du projet (imports relatifs
    # uniquement — un import absolu de bibliothèque tierce n'est pas une
    # dépendance de logique interne à représenter dans le graphe §53).
    deps = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and (node.level or "") and node.module:
            deps.add(("." * node.level) + node.module)
        elif isinstance(node, ast.ImportFrom) and node.level:
            deps.add("." * node.level)
    module.dependencies = sorted(deps)
    return module


def build_reverse_call_index(modules: list) -> dict:
    """§17/§52 : {nom_de_fonction: [(module_schema, appelant), ...]} — pour
    répondre à « quelle(s) vue(s)/fonction(s) appellent create_product ? »
    sans dupliquer django_view_analyzer (qui a son propre schema.functions)."""
    index: dict[str, list] = {}
    for mod in modules:
        all_funcs = list(mod.functions) + [m for c in mod.classes for m in c.methods]
        for fn in all_funcs:
            for called in fn.calls:
                index.setdefault(called, []).append((mod, fn))
    return index


# ── Édition (§48/§49/§50) : réutilise logic_ir, même garde-fous que
# django_view_analyzer.get_view_body_nodes / rewrite_view_body ────────────

def _find_function_node(tree: ast.Module, name: str, class_name: str | None = None):
    if class_name is None:
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
                return node
        return None
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == name:
                    return item
    return None


def get_function_body_nodes(fn: FunctionSchema) -> list:
    """Construit l'arbre logic_ir.LogicNode du corps RÉEL et EXISTANT d'une
    fonction/méthode — prêt pour widgets/logic_editor_widget.LogicEditorWidget
    (même chemin que pour les vues — §4 : ne pas dupliquer l'éditeur)."""
    src = fn.source_file.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    node = _find_function_node(tree, fn.name, fn.class_name)
    if node is None:
        where = f"{fn.class_name}.{fn.name}" if fn.class_name else fn.name
        raise ValueError(tf("widgets/logic_module_analyzer.py:r:405:25", where, fn.source_file))
    return logic_ir.build_body(node.body)


def rewrite_function_body(fn: FunctionSchema, nodes: list) -> None:
    """Réinjecte le corps édité — remplace uniquement les lignes du corps
    (jamais la signature ni les décorateurs), backup .bak + ast.parse de
    revérification (§49/§50), même patron que rewrite_view_body."""
    path = fn.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    node = _find_function_node(tree, fn.name, fn.class_name)
    if node is None:
        where = f"{fn.class_name}.{fn.name}" if fn.class_name else fn.name
        raise ValueError(tf("widgets/logic_module_analyzer.py:r:419:25", where))
    if not node.body:
        raise ValueError(tf("widgets/logic_module_analyzer.py:r:421:25", fn.name))

    indent = " " * node.body[0].col_offset
    new_body_src = logic_ir.render_indented_body(nodes, indent)

    lines = src.splitlines(keepends=True)
    body_start = node.body[0].lineno
    body_end = getattr(node.body[-1], "end_lineno", node.body[-1].lineno)
    updated = "".join(lines[: body_start - 1]) + new_body_src + "".join(lines[body_end:])

    ast.parse(updated)  # filet de sécurité (§49)
    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    path.write_text(updated, encoding="utf-8")


def _ensure_import_line(src: str, import_line: str, marker: str) -> str:
    if marker in src:
        return src
    lines = src.splitlines(keepends=True)
    insert_at = 0
    for i, ln in enumerate(lines):
        if ln.startswith(("import ", "from ")):
            insert_at = i + 1
        elif ln.strip() and not ln.startswith("#") and insert_at:
            break
    lines[insert_at:insert_at] = [import_line + "\n"]
    return "".join(lines)


def append_new_function(
    target_file: Path,
    name: str,
    param_names: list[str] | None = None,
    return_annotation: str = "",
    docstring: str = "",
) -> None:
    """§28/§56 : ajoute une NOUVELLE fonction (squelette) en fin d'un module
    de logique choisi — créé s'il n'existe pas encore (§56 : jamais sans
    validation utilisateur explicite, ici le choix du fichier dans l'UI),
    jamais de forêt de fichiers générée automatiquement. Backup .bak et
    ast.parse de revérification, même patron qu'append_new_view."""
    params = ", ".join(param_names or [])
    ret = f" -> {return_annotation}" if return_annotation else ""
    doc_line = f'    """{docstring}"""\n' if docstring else ""
    code = f"def {name}({params}){ret}:\n{doc_line}    pass\n"

    src = target_file.read_text(encoding="utf-8", errors="replace") if target_file.is_file() else ""
    sep = "\n\n" if src and not src.endswith("\n\n") else ("\n" if src and not src.endswith("\n") else "")
    updated = src + sep + code

    ast.parse(updated)  # filet de sécurité (§49)
    if target_file.is_file():
        backup = target_file.with_suffix(target_file.suffix + ".bak")
        backup.write_text(src, encoding="utf-8")
    else:
        target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text(updated, encoding="utf-8")


def append_new_class(target_file: Path, name: str, base: str = "") -> None:
    """Même principe qu'append_new_function : ajoute une NOUVELLE classe
    (squelette) en fin d'un module de logique choisi. Comble le manque
    « classes en lecture seule uniquement » de ce constructeur."""
    heritage = f"({base.strip()})" if base.strip() else ""
    code = f"class {name}{heritage}:\n    def __init__(self):\n        pass\n"

    src = target_file.read_text(encoding="utf-8", errors="replace") if target_file.is_file() else ""
    sep = "\n\n" if src and not src.endswith("\n\n") else ("\n" if src and not src.endswith("\n") else "")
    updated = src + sep + code

    ast.parse(updated)  # filet de sécurité (§49)
    if target_file.is_file():
        backup = target_file.with_suffix(target_file.suffix + ".bak")
        backup.write_text(src, encoding="utf-8")
    else:
        target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text(updated, encoding="utf-8")
