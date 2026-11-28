"""Analyseur AST Middleware Django + Celery — Serena
=================================================================
Phase 1 (lecture seule) + Phase 2 (écriture ciblée) du constructeur visuel
« Middleware + Celery » (voir cahier des charges « PROMPT MAÎTRE —
Middleware Django + Celery »).

Même principe que widgets/django_view_analyzer.py et
widgets/django_admin_analyzer.py — module dédié `ast`, qui réutilise
widgets/django_project_utils.py (_IGNORED_DIRS) plutôt que de dupliquer un
second système de découverte (§4/règle absolue du cahier des charges).

Le code source reste la source de vérité. Toute fonction d'écriture ci-dessous :
  - crée un .bak avant toute modification ;
  - ne touche qu'au nœud AST concerné (jamais de régénération du fichier
    entier) ;
  - revérifie `ast.parse()` sur le résultat avant d'écrire sur disque.

Couvre en priorité (§113 : objectif utilisateur) ce qui est le plus utile à
comprendre/modifier visuellement :
  - la liste MIDDLEWARE (ordre + ajout/suppression, résolution vers le
    fichier local si possible, hooks détectés pour le middleware
    personnalisé, génération d'un squelette de classe pour un nouveau
    middleware personnalisé) ;
  - l'app Celery, les tâches (@shared_task / @app.task) — ajout d'une
    nouvelle tâche (squelette) et suppression d'une tâche existante ;
  - CELERY_BEAT_SCHEDULE (tâches périodiques) — écriture complète de la
    planification (ajout/édition/suppression d'entrées).
Ce qui n'est pas reconnu reste marqué CUSTOM/UNKNOWN plutôt que d'être perdu
ou faussement représenté (§20/§93/§110).
"""
from __future__ import annotations
from ..i18n import t
import ast
from dataclasses import dataclass, field
from pathlib import Path

from .django_project_utils import _IGNORED_DIRS
from ..i18n import tf

# ── Découverte de fichiers ───────────────────────────────────────────────────

def find_settings_files(project_root: Path) -> list[Path]:
    """§5 : ne jamais supposer settings.py comme unique emplacement possible
    (settings/base.py, settings/prod.py, config/settings.py...)."""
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
        if p.stem == "settings" or p.parent.name == "settings":
            found.add(p)
    return sorted(found)


def find_celery_candidate_files(project_root: Path) -> list[Path]:
    """§107 : celery.py, tasks.py, tasks/, jobs/, workers/ — et tout fichier
    qui importe réellement Celery (détecté ensuite par analyse, pas ici)."""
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
        if p.stem in ("celery", "tasks", "jobs", "workers") or p.parent.name in ("tasks", "jobs", "workers"):
            found.add(p)
    return sorted(found)


def _unparse(node) -> str:
    try:
        return ast.unparse(node).strip()
    except Exception:
        return "<?>"


def _parse_file(path: Path):
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
        return ast.parse(source, filename=str(path))
    except (SyntaxError, OSError):
        return None


# ── MIDDLEWARE ───────────────────────────────────────────────────────────────

_MIDDLEWARE_HOOKS = ("__init__", "__call__", "process_view", "process_exception", "process_template_response")
_REQUEST_ATTRS = ("user", "session", "GET", "POST", "FILES", "COOKIES", "headers", "method",
                   "path", "path_info", "body", "META", "resolver_match")
_RESPONSE_ATTRS = ("status_code", "headers", "cookies", "content", "streaming")


def extract_middleware_list(settings_path: Path) -> list[str]:
    """§6 : extrait MIDDLEWARE = [...], ainsi que MIDDLEWARE += [...] et
    MIDDLEWARE.extend([...]) lorsque statiquement analysables (§5/§6)."""
    tree = _parse_file(settings_path)
    if tree is None:
        return []
    entries: list[str] = []

    def _strings_of(list_node) -> list[str]:
        if not isinstance(list_node, (ast.List, ast.Tuple)):
            return []
        return [e.value for e in list_node.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]

    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "MIDDLEWARE" for t in node.targets):
            entries = _strings_of(node.value)
        elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) and node.target.id == "MIDDLEWARE":
            entries += _strings_of(node.value)
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name) and node.func.value.id == "MIDDLEWARE"
                and node.func.attr == "extend" and node.args):
            entries += _strings_of(node.args[0])
    return entries


def _find_middleware_assign(tree: ast.Module) -> ast.Assign | None:
    """Retourne le nœud `MIDDLEWARE = [...]` top-niveau s'il existe et est une
    simple affectation directe (seul cas pris en charge par l'écriture ; les
    formes `+=` / `.extend()` restent réservées à la lecture)."""
    for node in tree.body:
        if (isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "MIDDLEWARE" for t in node.targets)
                and isinstance(node.value, (ast.List, ast.Tuple))):
            return node
    return None


def can_write_middleware_order(settings_path: Path) -> bool:
    """§ écriture : réécrivable dès qu'une affectation littérale
    `MIDDLEWARE = [...]` existe dans le fichier. Ne bloque plus sur la
    présence de += / .extend() ailleurs dans le fichier — sur demande
    explicite (garde-fou retiré) : si de telles mutations existent, elles ne
    seront pas reflétées et resteront appliquées telles quelles au runtime
    après la liste réécrite, potentiellement de façon incohérente avec ce qui
    est affiché ici."""
    tree = _parse_file(settings_path)
    if tree is None:
        return False
    return _find_middleware_assign(tree) is not None


def write_middleware_order(settings_path: Path, new_order: list[str]) -> None:
    """Réécrit uniquement la liste `MIDDLEWARE = [...]` dans settings.py avec
    le nouvel ordre, sans toucher au reste du fichier. Backup .bak préalable.
    Ne fait rien d'autre que réordonner : aucune entrée ajoutée/supprimée ici
    (ça reste un contrôle de l'appelant)."""
    src = settings_path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    node = _find_middleware_assign(tree)
    if node is None:
        raise ValueError(t("widgets/django_middleware_celery_analyzer.py:r:161:25"))

    lines = src.splitlines(keepends=True)

    # Style (guillemets/indentation) déduit du premier élément existant, avec
    # repli raisonnable si la liste était vide.
    quote = '"'
    indent = "    "
    if node.value.elts:
        first_elt_src = ast.get_source_segment(src, node.value.elts[0]) or ""
        if first_elt_src.startswith("'"):
            quote = "'"
        elt_line = lines[node.value.elts[0].lineno - 1]
        indent = elt_line[: len(elt_line) - len(elt_line.lstrip())]

    body = "".join(f"{indent}{quote}{path}{quote},\n" for path in new_order)
    new_text = f"MIDDLEWARE = [\n{body}]"

    backup = settings_path.with_suffix(settings_path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")

    start_line, start_col = node.lineno - 1, node.col_offset
    end_line, end_col = node.end_lineno - 1, node.end_col_offset

    before = "".join(lines[:start_line]) + lines[start_line][:start_col]
    after = lines[end_line][end_col:] + "".join(lines[end_line + 1:])
    updated = before + new_text + after

    # Filet de sécurité : on ne remplace jamais sur un fichier qu'on n'arrive
    # plus à reparser après coup.
    ast.parse(updated)
    settings_path.write_text(updated, encoding="utf-8")


@dataclass
class MiddlewareSchema:
    dotted_path: str
    order: int
    name: str = ""                 # nom de classe/fonction (dernier segment du chemin)
    kind: str = "unresolved"       # "class" | "function" | "builtin" | "third_party" | "unresolved"
    source_file: Path = None
    line_start: int = 0
    line_end: int = 0
    class_indent: str = "    "     # indentation du corps de la classe — pour rewrite_method_body
    is_async: bool = False
    hooks: list = field(default_factory=list)          # __call__, process_view, ...
    request_accesses: list = field(default_factory=list)
    response_modifications: list = field(default_factory=list)
    conditions: int = 0
    loops: int = 0
    tries: int = 0
    calls: list = field(default_factory=list)          # services/fonctions appelés
    representation_status: str = "UNKNOWN"              # FULL | PARTIAL | UNKNOWN | CUSTOM | ADVANCED


def _walk_middleware_body(nodes, schema: MiddlewareSchema):
    for node in nodes:
        for sub in ast.walk(node):
            if isinstance(sub, ast.If):
                schema.conditions += 1
            elif isinstance(sub, (ast.For, ast.While)):
                schema.loops += 1
            elif isinstance(sub, ast.Try):
                schema.tries += 1
            elif isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Name):
                if sub.value.id == "request" and sub.attr in _REQUEST_ATTRS and sub.attr not in schema.request_accesses:
                    schema.request_accesses.append(sub.attr)
                elif sub.value.id == "response" and sub.attr in _RESPONSE_ATTRS and sub.attr not in schema.response_modifications:
                    schema.response_modifications.append(sub.attr)
            elif isinstance(sub, ast.Call):
                fname = None
                if isinstance(sub.func, ast.Name):
                    fname = sub.func.id
                elif isinstance(sub.func, ast.Attribute):
                    fname = sub.func.attr
                if fname and fname not in ("get_response",) and fname not in schema.calls:
                    schema.calls.append(fname)


def _resolve_middleware_module(project_root: Path, dotted_path: str) -> tuple[Path | None, str]:
    """§6 : relie middleware_path → source_file local si possible."""
    parts = dotted_path.split(".")
    class_or_func = parts[-1]
    module_parts = parts[:-1]
    if not module_parts:
        return None, class_or_func
    candidate = project_root.joinpath(*module_parts).with_suffix(".py")
    if candidate.is_file():
        return candidate, class_or_func
    # module_parts[-1] peut être le fichier ET class_or_func le nom réel visé
    candidate2 = project_root.joinpath(*module_parts[:-1], f"{module_parts[-1]}.py")
    if candidate2.is_file():
        return candidate2, class_or_func
    return None, class_or_func


def analyze_middleware_entry(project_root: Path, dotted_path: str, order: int) -> MiddlewareSchema:
    schema = MiddlewareSchema(dotted_path=dotted_path, order=order, name=dotted_path.split(".")[-1])
    if dotted_path.startswith("django."):
        schema.kind = "builtin"
        schema.representation_status = "FULL"  # connu, même sans lire le code (composant standard Django)
        return schema

    source_file, target_name = _resolve_middleware_module(project_root, dotted_path)
    if not source_file:
        schema.kind = "third_party"
        schema.representation_status = "UNKNOWN"
        return schema

    tree = _parse_file(source_file)
    if tree is None:
        return schema
    schema.source_file = source_file

    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == target_name:
            schema.kind = "class"
            schema.name = node.name
            schema.line_start, schema.line_end = node.lineno, getattr(node, "end_lineno", node.lineno)
            first_body = node.body[0] if node.body else None
            schema.class_indent = " " * first_body.col_offset if first_body and first_body.col_offset else "    "
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name in _MIDDLEWARE_HOOKS:
                    schema.hooks.append(item.name)
                    if isinstance(item, ast.AsyncFunctionDef):
                        schema.is_async = True
                    _walk_middleware_body(item.body, schema)
                elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    schema.hooks.append(f"{item.name} (CUSTOM)")
            schema.representation_status = "FULL" if schema.hooks else "PARTIAL"
            return schema
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == target_name:
            schema.kind = "function"
            schema.name = node.name
            schema.line_start, schema.line_end = node.lineno, getattr(node, "end_lineno", node.lineno)
            if isinstance(node, ast.AsyncFunctionDef):
                schema.is_async = True
            _walk_middleware_body(node.body, schema)
            schema.representation_status = "FULL"
            return schema

    schema.kind = "unresolved"
    schema.representation_status = "UNKNOWN"
    return schema


def analyze_middleware(project_root: Path) -> tuple[Path | None, list[MiddlewareSchema]]:
    """Point d'entrée : trouve un settings avec MIDDLEWARE non vide et
    retourne (settings_path, [MiddlewareSchema en ordre])."""
    for settings_path in find_settings_files(project_root):
        entries = extract_middleware_list(settings_path)
        if entries:
            return settings_path, [
                analyze_middleware_entry(project_root, path, i) for i, path in enumerate(entries)
            ]
    return None, []


# ── CELERY ───────────────────────────────────────────────────────────────────

@dataclass
class CeleryAppSchema:
    variable_name: str
    source_file: Path
    line_start: int
    line_end: int
    app_name_arg: str = ""
    broker: str = ""
    backend: str = ""
    other_conf: dict = field(default_factory=dict)


@dataclass
class TaskSchema:
    name: str
    decorator: str                  # "shared_task" | "app.task" | "?"
    source_file: Path
    line_start: int
    line_end: int
    options: dict = field(default_factory=dict)   # bind, autoretry_for, max_retries, default_retry_delay, queue, ...
    parameters: list = field(default_factory=list)  # arguments hors self (bind=True) — pour le bouton 🧩 Utiliser
    calls_other_tasks: list = field(default_factory=list)  # x.delay(...) / x.apply_async(...)
    uses_retry: bool = False
    is_async_def: bool = False
    conditions: int = 0
    loops: int = 0
    tries: int = 0


@dataclass
class BeatScheduleEntry:
    key: str
    task: str
    schedule: str
    args: str = ""
    kwargs: str = ""
    source_file: Path = None


def find_celery_apps(project_root: Path) -> list[CeleryAppSchema]:
    """§ Celery App : détecte `app = Celery("proj", ...)` (ou tout nom de
    variable) dans les fichiers candidats."""
    apps = []
    for path in find_celery_candidate_files(project_root):
        tree = _parse_file(path)
        if tree is None:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
                func = node.value.func
                fname = func.id if isinstance(func, ast.Name) else (func.attr if isinstance(func, ast.Attribute) else None)
                if fname != "Celery":
                    continue
                for tgt in node.targets:
                    if not isinstance(tgt, ast.Name):
                        continue
                    schema = CeleryAppSchema(
                        variable_name=tgt.id, source_file=path,
                        line_start=node.lineno, line_end=getattr(node, "end_lineno", node.lineno),
                    )
                    if node.value.args:
                        schema.app_name_arg = _unparse(node.value.args[0])
                    for kw in node.value.keywords or []:
                        if kw.arg == "broker":
                            schema.broker = _unparse(kw.value)
                        elif kw.arg == "backend":
                            schema.backend = _unparse(kw.value)
                        elif kw.arg:
                            schema.other_conf[kw.arg] = _unparse(kw.value)
                    apps.append(schema)
        # app.conf.broker_url = ... / app.conf.update(...)
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Attribute):
                target = node.targets[0]
                if (isinstance(target.value, ast.Attribute) and target.value.attr == "conf"
                        and isinstance(target.value.value, ast.Name)):
                    owner = target.value.value.id
                    for schema in apps:
                        if schema.variable_name == owner and schema.source_file == path:
                            if target.attr in ("broker_url", "broker"):
                                schema.broker = schema.broker or _unparse(node.value)
                            elif target.attr in ("result_backend", "backend"):
                                schema.backend = schema.backend or _unparse(node.value)
                            else:
                                schema.other_conf[target.attr] = _unparse(node.value)
    return apps


def _task_options(decorator_call: ast.Call) -> dict:
    opts = {}
    for kw in decorator_call.keywords or []:
        if kw.arg:
            opts[kw.arg] = _unparse(kw.value)
    return opts


def find_tasks(project_root: Path) -> list[TaskSchema]:
    """§ Celery — @shared_task / @app.task, options, retries, appels à
    d'autres tâches via .delay()/.apply_async()."""
    tasks: list[TaskSchema] = []
    for path in find_celery_candidate_files(project_root):
        tree = _parse_file(path)
        if tree is None:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for dec in node.decorator_list:
                dec_name, opts = None, {}
                if isinstance(dec, ast.Name) and dec.id == "shared_task":
                    dec_name = "shared_task"
                elif isinstance(dec, ast.Call):
                    fn = dec.func
                    if isinstance(fn, ast.Name) and fn.id == "shared_task":
                        dec_name, opts = "shared_task", _task_options(dec)
                    elif isinstance(fn, ast.Attribute) and fn.attr == "task":
                        owner = fn.value.id if isinstance(fn.value, ast.Name) else _unparse(fn.value)
                        dec_name, opts = f"{owner}.task", _task_options(dec)
                elif isinstance(dec, ast.Attribute) and dec.attr == "task":
                    owner = dec.value.id if isinstance(dec.value, ast.Name) else _unparse(dec.value)
                    dec_name = f"{owner}.task"
                if not dec_name:
                    continue
                task = TaskSchema(
                    name=node.name, decorator=dec_name, source_file=path,
                    line_start=node.lineno, line_end=getattr(node, "end_lineno", node.lineno),
                    options=opts, is_async_def=isinstance(node, ast.AsyncFunctionDef),
                    parameters=[a.arg for a in node.args.args if a.arg != "self"],
                )
                for sub in ast.walk(node):
                    if isinstance(sub, ast.If):
                        task.conditions += 1
                    elif isinstance(sub, (ast.For, ast.While)):
                        task.loops += 1
                    elif isinstance(sub, ast.Try):
                        task.tries += 1
                    elif isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute):
                        if sub.func.attr in ("delay", "apply_async"):
                            target = sub.func.value
                            task.calls_other_tasks.append(f"{_unparse(target)}.{sub.func.attr}()")
                        elif sub.func.attr == "retry":
                            task.uses_retry = True
                tasks.append(task)
                break  # une seule tâche par fonction, même si plusieurs décorateurs empilés
    return tasks


def _crontab_or_expr(node) -> str:
    return _unparse(node)


def find_beat_schedule(project_root: Path) -> list[BeatScheduleEntry]:
    """§ Celery Beat — CELERY_BEAT_SCHEDULE = {...} (settings) ou
    app.conf.beat_schedule = {...} (fichier Celery)."""
    entries: list[BeatScheduleEntry] = []
    candidates = find_settings_files(project_root) + find_celery_candidate_files(project_root)
    for path in sorted(set(candidates)):
        tree = _parse_file(path)
        if tree is None:
            continue
        for node in ast.walk(tree):
            target = None
            if isinstance(node, ast.Assign) and len(node.targets) == 1:
                t = node.targets[0]
                if isinstance(t, ast.Name) and t.id == "CELERY_BEAT_SCHEDULE":
                    target = node.value
                elif isinstance(t, ast.Attribute) and t.attr == "beat_schedule":
                    target = node.value
            if target is None or not isinstance(target, ast.Dict):
                continue
            for key, value in zip(target.keys, target.values):
                if not isinstance(key, ast.Constant):
                    continue
                entry = BeatScheduleEntry(key=str(key.value), task="", schedule="", source_file=path)
                if isinstance(value, ast.Dict):
                    for k2, v2 in zip(value.keys, value.values):
                        if not isinstance(k2, ast.Constant):
                            continue
                        if k2.value == "task":
                            entry.task = _unparse(v2)
                        elif k2.value == "schedule":
                            entry.schedule = _crontab_or_expr(v2)
                        elif k2.value == "args":
                            entry.args = _unparse(v2)
                        elif k2.value == "kwargs":
                            entry.kwargs = _unparse(v2)
                entries.append(entry)
    return entries


# ── ÉCRITURE (Phase 2) ═══════════════════════════════════════════════════════
# Ajout/suppression de MIDDLEWARE, génération de squelette pour un nouveau
# middleware personnalisé, écriture de nouvelles tâches Celery et de la
# planification Celery Beat. Chaque fonction est indépendante et surgicale :
# elle ne touche jamais à autre chose qu'à ce qu'on lui demande d'écrire.

def write_middleware_list(settings_path: Path, new_dotted_paths: list[str]) -> None:
    """Réécrit MIDDLEWARE = [...] avec la liste complète fournie (ordre,
    ajout ET suppression sont tous les trois de simples variations de la
    même liste finale) — délègue à write_middleware_order qui fait déjà
    exactement ce remplacement chirurgical."""
    write_middleware_order(settings_path, new_dotted_paths)


def create_middleware_skeleton(project_root: Path, dotted_path: str, is_async: bool = False) -> Path:
    """Crée (ou complète) le fichier Python correspondant à un nouveau
    middleware personnalisé, à partir de son chemin pointé complet
    (ex. "monapp.middleware.MonMiddleware"). Si le fichier existe déjà mais
    pas la classe, ajoute la classe à la fin (backup .bak). Si la classe
    existe déjà, ne fait rien et retourne le fichier tel quel."""
    parts = dotted_path.split(".")
    if len(parts) < 2:
        raise ValueError(t("widgets/django_middleware_celery_analyzer.py:r:533:25"))
    class_name = parts[-1]
    module_parts = parts[:-1]
    target = project_root.joinpath(*module_parts).with_suffix(".py")

    call_sig = "async def __call__(self, request):" if is_async else "def __call__(self, request):"
    await_kw = "await " if is_async else ""
    skeleton = (
        f"class {class_name}:\n"
        f"    \"\"\"Middleware personnalisé généré par Serena.\"\"\"\n\n"
        f"    def __init__(self, get_response):\n"
        f"        self.get_response = get_response\n\n"
        f"    {call_sig}\n"
        f"        # Code exécuté AVANT la vue, sur chaque requête.\n"
        f"        response = {await_kw}self.get_response(request)\n"
        f"        # Code exécuté APRÈS la vue, sur chaque réponse.\n"
        f"        return response\n"
    )

    if target.is_file():
        src = target.read_text(encoding="utf-8", errors="replace")
        try:
            tree = ast.parse(src)
        except SyntaxError as e:
            raise ValueError(tf("widgets/django_middleware_celery_analyzer.py:r:557:29", target, e))
        if any(isinstance(n, ast.ClassDef) and n.name == class_name for n in tree.body):
            return target  # déjà présente — rien à faire
        backup = target.with_suffix(target.suffix + ".bak")
        backup.write_text(src, encoding="utf-8")
        sep = "\n\n" if src and not src.endswith("\n\n") else ("\n" if src and not src.endswith("\n") else "")
        updated = src + sep + skeleton
        ast.parse(updated)
        target.write_text(updated, encoding="utf-8")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        ast.parse(skeleton)
        target.write_text(skeleton, encoding="utf-8")
    return target


# ── Celery : tâches ──────────────────────────────────────────────────────────

def _render_task_options(options: dict) -> str:
    """options: dict[str, str] où la valeur est déjà une expression Python
    source valide (ex. {"max_retries": "3", "queue": "'haute-priorite'"})."""
    if not options:
        return ""
    return ", ".join(f"{k}={v}" for k, v in options.items())


def append_task_skeleton(
    target_file: Path, name: str, owner: str = "", options: dict | None = None,
    is_async: bool = False,
) -> None:
    """Ajoute une nouvelle tâche Celery à la fin du fichier cible.
      - owner="" ⇒ @shared_task(...)     (ajoute l'import si absent)
      - owner="app" (ou autre nom de variable Celery) ⇒ @app.task(...)
    Backup .bak avant écriture. Revérifie ast.parse() sur le résultat."""
    if not name.isidentifier():
        raise ValueError(tf("widgets/django_middleware_celery_analyzer.py:r:592:25", name))
    options = options or {}
    opts_src = _render_task_options(options)

    src = target_file.read_text(encoding="utf-8", errors="replace") if target_file.is_file() else ""
    tree = ast.parse(src) if src else ast.Module(body=[], type_ignores=[])

    decorator = f"@shared_task({opts_src})" if not owner else f"@{owner}.task({opts_src})"
    def_kw = "async def" if is_async else "def"
    skeleton = (
        f"{decorator}\n"
        f"{def_kw} {name}(*args, **kwargs):\n"
        f"    \"\"\"Tâche générée par Serena.\"\"\"\n"
        f"    pass  # TODO\n"
    )

    needs_import = not owner and not any(
        (isinstance(n, ast.ImportFrom) and n.module == "celery"
         and any(a.name == "shared_task" for a in n.names))
        for n in ast.walk(tree)
    )

    parts = []
    if src:
        parts.append(src)
    if needs_import:
        import_line = "from celery import shared_task\n"
        if src:
            parts = [import_line + "\n" + src] if not src.startswith("from celery import shared_task") else [src]
        else:
            parts = [import_line]
    sep = "\n\n" if parts and parts[0] and not parts[0].endswith("\n\n") else ("\n" if parts and parts[0] and not parts[0].endswith("\n") else "")
    updated = (parts[0] if parts else "") + sep + skeleton

    ast.parse(updated)  # filet de sécurité
    if target_file.is_file():
        backup = target_file.with_suffix(target_file.suffix + ".bak")
        backup.write_text(src, encoding="utf-8")
    else:
        target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text(updated, encoding="utf-8")


def remove_task(task: "TaskSchema") -> None:
    """Supprime une tâche (décorateur(s) inclus) de son fichier source.
    Backup .bak avant écriture."""
    path = task.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    target_node = None
    for node in ast.walk(tree):
        if (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.name == task.name and node.lineno == task.line_start):
            target_node = node
            break
    if target_node is None:
        raise ValueError(tf("widgets/django_middleware_celery_analyzer.py:r:648:25", task.name))

    start_line = target_node.lineno
    for dec in target_node.decorator_list:
        start_line = min(start_line, dec.lineno)
    end_line = getattr(target_node, "end_lineno", target_node.lineno)

    lines = src.splitlines(keepends=True)
    updated = "".join(lines[:start_line - 1]) + "".join(lines[end_line:])

    ast.parse(updated)
    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    path.write_text(updated, encoding="utf-8")


# ── Celery Beat ──────────────────────────────────────────────────────────────

def _find_beat_dict_assign(tree: ast.Module) -> ast.Assign | None:
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.value, ast.Dict):
            t = node.targets[0]
            if isinstance(t, ast.Name) and t.id == "CELERY_BEAT_SCHEDULE":
                return node
            if isinstance(t, ast.Attribute) and t.attr == "beat_schedule":
                return node
    return None


def _render_beat_entry(entry: "BeatScheduleEntry", indent: str = "    ") -> str:
    inner = indent * 2
    lines = [f'{indent}"{entry.key}": {{']
    lines.append(f'{inner}"task": {entry.task},')
    lines.append(f'{inner}"schedule": {entry.schedule},')
    if entry.args:
        lines.append(f'{inner}"args": {entry.args},')
    if entry.kwargs:
        lines.append(f'{inner}"kwargs": {entry.kwargs},')
    lines.append(f"{indent}}},")
    return "\n".join(lines)


def write_beat_schedule(path: Path, entries: list["BeatScheduleEntry"], var_name: str = "CELERY_BEAT_SCHEDULE") -> None:
    """Réécrit intégralement le dictionnaire de planification Celery Beat
    (CELERY_BEAT_SCHEDULE dans settings.py, ou app.conf.beat_schedule dans un
    fichier celery.py) à partir de la liste d'entrées fournie — ajout,
    édition et suppression d'entrées sont trois variations de cette même
    liste finale. Si aucun dict de ce type n'existe encore dans le fichier,
    en crée un nouveau (`CELERY_BEAT_SCHEDULE = {...}`) à la fin du fichier.
    Backup .bak avant écriture."""
    src = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    tree = ast.parse(src) if src else ast.Module(body=[], type_ignores=[])
    node = _find_beat_dict_assign(tree)

    body = t("widgets/django_middleware_celery_analyzer.py:701:12").join(_render_beat_entry(e) for e in entries)
    new_dict_text = f"{var_name} = {{\n{body}\n}}" if entries else f"{var_name} = {{}}"

    backup = path.with_suffix(path.suffix + ".bak") if path.is_file() else None
    if backup is not None:
        backup.write_text(src, encoding="utf-8")

    if node is not None:
        lines = src.splitlines(keepends=True)
        start_line, start_col = node.lineno - 1, node.col_offset
        end_line, end_col = node.end_lineno - 1, node.end_col_offset
        before = "".join(lines[:start_line]) + lines[start_line][:start_col]
        after = lines[end_line][end_col:] + "".join(lines[end_line + 1:])
        updated = before + new_dict_text + after
    else:
        sep = "\n\n" if src and not src.endswith("\n\n") else ("\n" if src and not src.endswith("\n") else "")
        updated = src + sep + new_dict_text + "\n"

    ast.parse(updated)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(updated, encoding="utf-8")
