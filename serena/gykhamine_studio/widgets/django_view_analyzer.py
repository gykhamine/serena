"""Analyseur AST des vues Django — Serena
=====================================================
ANALYSE (lecture seule) du « Constructeur visuel no-code de vues Django »
(voir cahier des charges). Ce module transforme une vue Python/Django
réelle en une structure ViewSchema exploitable par l'interface graphique
(widgets/django_views_builder_dialog.py). Le code existant reste la seule
source de vérité — voir règle absolue du cahier des charges (§3).

Volontairement un nouveau module plutôt qu'une extension de parser.py :
parser.py découpe n'importe quel langage en blocs éditables pour l'éditeur
de blocs (regex/indentation, générique). Ici il s'agit d'une analyse
sémantique Django réelle (imports résolus, Models/Forms/Templates reliés,
arbre logique) — un besoin différent, construit avec le module `ast` du
langage plutôt que des heuristiques ligne à ligne.

Réutilise widgets/django_project_utils.py pour tout ce qui concerne la
détection de projet/apps/urls.py (règle §4 : ne pas dupliquer).

── Pourquoi ViewSchema reste « lite » côté ÉCRITURE ──────────────────────────
ViewSchema (ci-dessous) capture des AGRÉGATS d'analyse (compteurs de
conditions/boucles/try, listes de noms de variables, de querysets, de clés
de contexte...) — volontairement, pour rendre l'analyse fiable sur du code
Django réel arbitraire sans avoir à en garantir la régénération exacte
(§20/§93/§110 : ne jamais reformuler faussement une vue existante). Ce
n'est PAS un IR (arbre d'instructions) réversible : on ne peut pas
reconstruire le corps EXACT d'une vue existante à partir d'un ViewSchema
sans perdre ou fausser des informations.
Étendre ce schéma en un véritable IR (conditions/boucles/try/match/
expressions/appels reconstructibles un à un, §100+ du cahier des charges)
reste un chantier à part entière, plus gros que Middleware/Celery et
App_admin réunis, et volontairement laissé pour une itération ultérieure.

Ce qui EST livré ici (écriture, phase 2 partielle) : la création d'une
NOUVELLE vue (function-based) à partir d'une recette structurée simple
(méthodes HTTP, Model/Form optionnels, template, redirection) — append
pur en fin de fichier, jamais de modification du code existant. C'est un
premier pas honnête vers l'écriture, sans prétendre pouvoir déjà réécrire
n'importe quelle vue existante.
"""
from __future__ import annotations
import ast
import re
import textwrap
from dataclasses import dataclass, field
from pathlib import Path

from .django_project_utils import _IGNORED_DIRS, parse_url_patterns
from .. import logic_ir
from ..async_utils import run_async
from ..i18n import t, tf

# Classes génériques Django (et DRF) reconnues comme base de Class Based View
# — voir cahier des charges §8.
_CBV_HINT_BASES = {
    "View", "TemplateView", "ListView", "DetailView", "CreateView",
    "UpdateView", "DeleteView", "FormView", "RedirectView",
    "APIView", "GenericAPIView", "ViewSet", "GenericViewSet", "ModelViewSet",
}

# Fonctions/constructeurs de réponse HTTP reconnus — §16/§18/§99.
_RESPONSE_NAMES = {
    "render", "render_to_response", "redirect", "HttpResponse",
    "HttpResponseRedirect", "HttpResponseNotFound", "HttpResponseForbidden",
    "HttpResponseBadRequest", "HttpResponseServerError", "JsonResponse",
    "StreamingHttpResponse", "FileResponse",
}

# Dossiers/noms de fichiers où chercher des vues — §9 : ne jamais supposer
# que les vues sont uniquement dans "views.py".
_VIEW_FILE_DIR_HINTS = {"views", "controllers", "web", "presentation", "api"}

# Catalogue COMPLET des décorateurs Django/DRF reconnus → ligne d'import
# nécessaire. Utilisé à la fois pour proposer une liste à l'utilisateur
# dans l'éditeur de décorateurs et pour ajouter automatiquement le bon
# import quand un décorateur (existant OU nouvellement saisi) en a besoin
# — voir rewrite_view_decorators ci-dessous. Volontairement exhaustif
# (auth, csrf, http, cache, vary, gzip, clickjacking, debug, conditionnel,
# DRF) pour que rien ne soit oublié dans la prise en compte automatique.
_DECORATOR_IMPORTS: dict[str, str] = {
    # Authentification / permissions
    "login_required": "from django.contrib.auth.decorators import login_required",
    "permission_required": "from django.contrib.auth.decorators import permission_required",
    "user_passes_test": "from django.contrib.auth.decorators import user_passes_test",
    "login_not_required": "from django.contrib.auth.decorators import login_not_required",
    "staff_member_required": "from django.contrib.admin.views.decorators import staff_member_required",
    # CSRF
    "csrf_exempt": "from django.views.decorators.csrf import csrf_exempt",
    "csrf_protect": "from django.views.decorators.csrf import csrf_protect",
    "ensure_csrf_cookie": "from django.views.decorators.csrf import ensure_csrf_cookie",
    # Méthodes HTTP
    "require_http_methods": "from django.views.decorators.http import require_http_methods",
    "require_GET": "from django.views.decorators.http import require_GET",
    "require_POST": "from django.views.decorators.http import require_POST",
    "require_safe": "from django.views.decorators.http import require_safe",
    # Cache / conditionnel
    "cache_page": "from django.views.decorators.cache import cache_page",
    "never_cache": "from django.views.decorators.cache import never_cache",
    "cache_control": "from django.views.decorators.cache import cache_control",
    "vary_on_headers": "from django.views.decorators.vary import vary_on_headers",
    "vary_on_cookie": "from django.views.decorators.vary import vary_on_cookie",
    "condition": "from django.views.decorators.http import condition",
    "etag": "from django.views.decorators.http import etag",
    "last_modified": "from django.views.decorators.http import last_modified",
    # Compression / clickjacking / debug
    "gzip_page": "from django.views.decorators.gzip import gzip_page",
    "xframe_options_exempt": "from django.views.decorators.clickjacking import xframe_options_exempt",
    "xframe_options_sameorigin": "from django.views.decorators.clickjacking import xframe_options_sameorigin",
    "xframe_options_deny": "from django.views.decorators.clickjacking import xframe_options_deny",
    "sensitive_post_parameters": "from django.views.decorators.debug import sensitive_post_parameters",
    "sensitive_variables": "from django.views.decorators.debug import sensitive_variables",
    # Adaptation CBV
    "method_decorator": "from django.utils.decorators import method_decorator",
    # Django REST Framework
    "api_view": "from rest_framework.decorators import api_view",
    "permission_classes": "from rest_framework.decorators import permission_classes",
    "authentication_classes": "from rest_framework.decorators import authentication_classes",
    "throttle_classes": "from rest_framework.decorators import throttle_classes",
    "renderer_classes": "from rest_framework.decorators import renderer_classes",
    "parser_classes": "from rest_framework.decorators import parser_classes",
    "action": "from rest_framework.decorators import action",
}


def find_view_files(root_path: Path) -> list[Path]:
    """Scanne un dossier (app ou projet) pour tout fichier Python
    susceptible de contenir des vues, sans se limiter à views.py (§9)."""
    if not root_path or not root_path.is_dir():
        return []
    found: set[Path] = set()
    for p in root_path.rglob("*.py"):
        try:
            rel_parts = p.relative_to(root_path).parts
        except ValueError:
            continue
        if any(part in _IGNORED_DIRS for part in rel_parts):
            continue
        if p.name == "__init__.py":
            continue
        in_view_dir = p.parent.name in _VIEW_FILE_DIR_HINTS
        # Un fichier « _xxx.py » n'est écarté que HORS d'un package de vues : dans views/, les parties
        # `_part_001.py`… (scinder_module.py) contiennent les vraies vues et doivent être éditables.
        if p.name.startswith("_") and not in_view_dir:
            continue
        # views.py, views/*.py, controllers/*.py… et les modules « views_agenda.py » / « agenda_views.py »
        if p.stem == "views" or in_view_dir or p.stem.startswith("views_") or p.stem.endswith("_views"):
            found.add(p)
    return sorted(found)


def find_view_files_async(root_path: Path, on_done=None, on_error=None):
    """Variante asynchrone de `find_view_files` (parcours récursif
    `rglob("*.py")` de tout le dossier) — appelée au constructeur de
    `django_views_builder_dialog.DjangoViewsBuilderDialog` pour chaque app,
    donc potentiellement plusieurs scans complets à l'ouverture du
    dialogue."""
    return run_async(lambda: find_view_files(root_path), on_done=on_done, on_error=on_error)


@dataclass
class ViewSchema:
    """Représentation structurée d'une vue — cahier des charges §7 (version
    « lite » : les champs qui nécessitent l'édition/AST-transformer viennent
    dans une phase ultérieure ; ceux-ci couvrent l'analyse/visualisation)."""
    name: str
    kind: str  # "function" | "class"
    source_file: Path
    line_start: int
    line_end: int
    base_classes: list = field(default_factory=list)
    decorators: list = field(default_factory=list)
    parameters: list = field(default_factory=list)      # arguments hors request/self
    variables: list = field(default_factory=list)
    models: list = field(default_factory=list)
    forms: list = field(default_factory=list)
    templates: list = field(default_factory=list)
    functions: list = field(default_factory=list)        # services/fonctions appelés
    querysets: list = field(default_factory=list)
    conditions: int = 0
    loops: int = 0
    tries: int = 0
    matches: int = 0
    context_keys: list = field(default_factory=list)
    responses: list = field(default_factory=list)
    redirects: list = field(default_factory=list)
    request_get: list = field(default_factory=list)
    request_post: list = field(default_factory=list)
    request_files: list = field(default_factory=list)
    url_route: str = ""
    url_name: str = ""
    inconsistent_params: list = field(default_factory=list)  # §13
    extra_stmts: list = field(default_factory=list)  # [(lineno, src)] instructions atypiques au niveau classe


def _unparse(node) -> str:
    try:
        return ast.unparse(node).strip()
    except Exception:
        return "<?>"


def _star_import_target(path: Path, node: ast.ImportFrom) -> Path | None:
    """Fichier visé par un `from .x import *` / `from ..x import *` (import relatif uniquement)."""
    if not node.level or path is None:
        return None
    base = path.parent
    for _ in range(node.level - 1):
        base = base.parent
    rel = (node.module or "").split(".") if node.module else []
    if not rel:
        cand = base / "__init__.py"
    else:
        cand = base.joinpath(*rel)
        cand = cand.with_suffix(".py") if cand.with_suffix(".py").is_file() else cand / "__init__.py"
    return cand if cand.is_file() else None


_IMPORTS_CACHE: dict = {}   # (fichier, mtime_ns) → (imports directs, cibles des « import * ») : évite de reparser chaque partie


def _direct_imports(tree: ast.Module, path: Path | None):
    """({nom_importé: module_source}, [fichiers visés par un `from .x import *`]) pour UN fichier."""
    imports, stars = {}, []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            for alias in node.names:
                if alias.name == "*":
                    target = _star_import_target(path, node)
                    if target is not None:
                        stars.append(target)
                    continue
                imports[alias.asname or alias.name] = mod
        elif isinstance(node, ast.Import):
            for alias in node.names:
                imports[alias.asname or alias.name.split(".")[0]] = alias.name
    return imports, stars


def _file_imports(path: Path):
    try:
        key = (path, path.stat().st_mtime_ns)
    except OSError:
        return {}, []
    hit = _IMPORTS_CACHE.get(key)
    if hit is None:
        try:
            hit = _direct_imports(ast.parse(path.read_text(encoding="utf-8", errors="replace")), path)
        except (SyntaxError, OSError):
            hit = ({}, [])
        _IMPORTS_CACHE[key] = hit
    return hit


def _collect_imports(tree: ast.Module, path: Path | None = None) -> dict:
    """Retourne {nom_importé: module_source} pour tous les imports du
    fichier — sert à relier les appels détectés aux Models/Forms/modules.
    Avec `path`, suit aussi les imports en étoile relatifs (`from ._header import *`, structure en
    package views/ scindée en parties) : sans cela les modèles/formulaires importés dans `_header.py`
    ne seraient jamais reconnus dans `_part_00N.py`."""
    imports, queue = _direct_imports(tree, path)
    seen = {path} if path is not None else set()
    while queue:
        target = queue.pop(0)
        if target in seen:
            continue
        seen.add(target)
        sub, sub_stars = _file_imports(target)
        for k, v in sub.items():
            imports.setdefault(k, v)
        queue.extend(sub_stars)
    return imports


def _is_model_module(mod: str) -> bool:
    return mod.endswith(".models") or mod == "models" or ".models." in mod


def _is_form_module(mod: str) -> bool:
    return mod.endswith(".forms") or mod == "forms" or ".forms." in mod


def _walk_body_stats(body_nodes, imports: dict, schema: ViewSchema):
    """Parcourt un ensemble de noeuds AST (corps de fonction/méthode) et
    remplit schema en place : variables, querysets, appels de fonctions,
    conditions/boucles/exceptions/match, request.GET/POST/FILES, templates,
    contexte, responses/redirects — cahier des charges §17 à §20, §99."""
    for node in body_nodes:
        for sub in ast.walk(node):
            # ── Structures de contrôle (§101/§99) ─────────────────────────
            if isinstance(sub, (ast.If,)):
                schema.conditions += 1
            elif isinstance(sub, (ast.For, ast.While)):
                schema.loops += 1
            elif isinstance(sub, ast.Try):
                schema.tries += 1
            elif hasattr(ast, "Match") and isinstance(sub, ast.Match):
                schema.matches += 1

            # ── Variables (§19) ────────────────────────────────────────────
            elif isinstance(sub, ast.Assign):
                for tgt in sub.targets:
                    if isinstance(tgt, ast.Name) and tgt.id not in schema.variables:
                        schema.variables.append(tgt.id)

            # ── request.GET / POST / FILES (§15/§16/§17) ──────────────────
            elif isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Name) and sub.value.id == "request":
                if sub.attr == "GET" and "GET" not in schema.request_get:
                    schema.request_get.append("GET")
                elif sub.attr == "POST" and "POST" not in schema.request_post:
                    schema.request_post.append("POST")
                elif sub.attr == "FILES" and "FILES" not in schema.request_files:
                    schema.request_files.append("FILES")

            # ── Appels de fonctions (§16/§20/§99) ─────────────────────────
            elif isinstance(sub, ast.Call):
                fname, root_name = None, None
                if isinstance(sub.func, ast.Name):
                    fname = sub.func.id
                    root_name = fname
                elif isinstance(sub.func, ast.Attribute):
                    fname = sub.func.attr
                    n = sub.func
                    while isinstance(n, ast.Attribute):
                        n = n.value
                    root_name = n.id if isinstance(n, ast.Name) else None

                if fname in _RESPONSE_NAMES:
                    if fname in ("redirect", "HttpResponseRedirect"):
                        target = _unparse(sub.args[0]) if sub.args else "?"
                        if target not in schema.redirects:
                            schema.redirects.append(target)
                    else:
                        if fname not in schema.responses:
                            schema.responses.append(fname)
                    if fname in ("render", "render_to_response") and len(sub.args) >= 2:
                        tmpl_arg = sub.args[1] if fname == "render" else sub.args[0]
                        if isinstance(tmpl_arg, ast.Constant) and isinstance(tmpl_arg.value, str):
                            if tmpl_arg.value not in schema.templates:
                                schema.templates.append(tmpl_arg.value)
                        ctx_idx = 2 if fname == "render" else 1
                        if len(sub.args) > ctx_idx and isinstance(sub.args[ctx_idx], ast.Dict):
                            for k in sub.args[ctx_idx].keys:
                                if isinstance(k, ast.Constant) and isinstance(k.value, str) and k.value not in schema.context_keys:
                                    schema.context_keys.append(k.value)

                elif root_name and root_name in imports and fname not in ("get_object_or_404", "get_list_or_404"):
                    mod = imports[root_name]
                    if _is_model_module(mod):
                        if root_name not in schema.models:
                            schema.models.append(root_name)
                    elif _is_form_module(mod):
                        if root_name not in schema.forms:
                            schema.forms.append(root_name)
                    elif root_name not in ("self", "request"):
                        entry = f"{root_name}.{fname}" if fname != root_name else root_name
                        if entry not in schema.functions:
                            schema.functions.append(entry)

                # Model.objects.xxx(...) — §20 QuerySets
                if isinstance(sub.func, ast.Attribute) and fname in (
                    "filter", "get", "all", "exclude", "annotate", "aggregate",
                    "order_by", "values", "values_list", "create", "update",
                    "delete", "get_or_create", "update_or_create", "first", "last",
                ):
                    n = sub.func.value
                    if isinstance(n, ast.Attribute) and n.attr == "objects" and isinstance(n.value, ast.Name):
                        qs = f"{n.value.id}.objects.{fname}()"
                        if qs not in schema.querysets:
                            schema.querysets.append(qs)
                        if n.value.id not in schema.models:
                            schema.models.append(n.value.id)
                elif fname == "get_object_or_404" and sub.args and isinstance(sub.args[0], ast.Name):
                    if sub.args[0].id not in schema.models:
                        schema.models.append(sub.args[0].id)
                    if "get_object_or_404" not in schema.querysets:
                        schema.querysets.append(f"get_object_or_404({sub.args[0].id}, ...)")


def _analyze_function(node, imports: dict, source_file: Path) -> ViewSchema:
    params = [a.arg for a in node.args.args if a.arg not in ("request", "self")]
    schema = ViewSchema(
        name=node.name, kind="function", source_file=source_file,
        line_start=node.lineno, line_end=getattr(node, "end_lineno", node.lineno),
        decorators=[_unparse(d) for d in node.decorator_list],
        parameters=params,
    )
    _walk_body_stats(node.body, imports, schema)
    return schema


def _analyze_class(node, imports: dict, source_file: Path) -> ViewSchema:
    bases = [_unparse(b) for b in node.bases]
    schema = ViewSchema(
        name=node.name, kind="class", source_file=source_file,
        line_start=node.lineno, line_end=getattr(node, "end_lineno", node.lineno),
        base_classes=bases,
        decorators=[_unparse(d) for d in node.decorator_list],
    )
    # Attributs de classe reconnus (model, form_class, template_name, queryset...)
    try:
        _raw_src_lines = source_file.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
    except OSError:
        _raw_src_lines = []
    import textwrap as _tw
    for item in node.body:
        if isinstance(item, ast.Assign) and len(item.targets) == 1 and isinstance(item.targets[0], ast.Name):
            attr, value = item.targets[0].id, item.value
            if attr == "model" and isinstance(value, ast.Name) and value.id not in schema.models:
                schema.models.append(value.id)
            elif attr == "form_class" and isinstance(value, ast.Name) and value.id not in schema.forms:
                schema.forms.append(value.id)
            elif attr == "template_name" and isinstance(value, ast.Constant) and isinstance(value.value, str):
                schema.templates.append(value.value)
        elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            pass  # traité ci-dessous via methods
        elif not isinstance(item, ast.Expr):  # Expr = docstring
            if _raw_src_lines:
                stmt_src = "".join(_raw_src_lines[item.lineno - 1:item.end_lineno])
                schema.extra_stmts.append((item.lineno, _tw.dedent(stmt_src).rstrip()))
    methods = [m for m in node.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
    for m in methods:
        schema.parameters.append(f"{m.name}({', '.join(a.arg for a in m.args.args if a.arg != 'self')})")
        _walk_body_stats(m.body, imports, schema)
    return schema


def _is_cbv(node: ast.ClassDef) -> bool:
    for b in node.bases:
        name = b.id if isinstance(b, ast.Name) else (b.attr if isinstance(b, ast.Attribute) else None)
        if name and (name in _CBV_HINT_BASES or name.endswith("View") or name.endswith("ViewSet")):
            return True
    return False


def _is_fbv(node: ast.FunctionDef) -> bool:
    return bool(node.args.args) and node.args.args[0].arg == "request"


def analyze_view_file(path: Path) -> list[ViewSchema]:
    """Analyse un fichier Python et retourne toutes les vues détectées
    (Function Based Views et Class Based Views) — §5/§8."""
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=str(path))
    except (SyntaxError, OSError):
        return []
    imports = _collect_imports(tree, path)
    schemas: list[ViewSchema] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _is_fbv(node):
            schemas.append(_analyze_function(node, imports, path))
        elif isinstance(node, ast.ClassDef) and _is_cbv(node):
            schemas.append(_analyze_class(node, imports, path))
    return schemas


def link_urls(schemas: list[ViewSchema], urls_path: Path | None) -> None:
    """Relie chaque ViewSchema à sa route (§12/§13) en comparant le nom de
    vue déclaré dans urls.py au nom de la fonction/classe analysée.
    Signale (sans jamais corriger automatiquement, §13) toute incohérence
    entre les paramètres d'URL et les arguments réels de la vue."""
    if not urls_path:
        return
    for pattern in parse_url_patterns(urls_path):
        view_expr = pattern["view"]
        view_name = view_expr.split(".")[-1].replace(".as_view()", "").rstrip("()")
        for schema in schemas:
            if schema.name != view_name:
                continue
            schema.url_route = pattern["route"]
            schema.url_name = pattern["name"]
            url_params = [seg.split(":")[-1].rstrip(">") for seg in pattern["route"].split("<")[1:]]
            view_params = schema.parameters if schema.kind == "function" else []
            for up in url_params:
                if schema.kind == "function" and up not in view_params:
                    schema.inconsistent_params.append(
                        tf("widgets/django_view_analyzer.py:v:477:24", up))


# ── ÉCRITURE (Phase 2 partielle) : création d'une NOUVELLE vue ═══════════════
# Append pur en fin de fichier (jamais de réécriture d'une vue existante —
# voir note en tête de module). Backup .bak avant écriture, ast.parse() de
# vérification sur le résultat.

def _ensure_import_line(src: str, import_line: str, marker: str) -> str:
    """Ajoute `import_line` en tête de fichier si aucune ligne d'import du
    fichier ne contient déjà `marker` (évite les doublons d'import sans
    prétendre analyser finement les imports existants)."""
    if marker in src:
        return src
    if not src:
        return import_line + "\n"
    lines = src.splitlines(keepends=True)
    insert_at = 0
    for i, ln in enumerate(lines):
        stripped = ln.strip()
        if stripped.startswith("import ") or stripped.startswith("from ") or stripped == "" or stripped.startswith("#"):
            insert_at = i + 1
        else:
            break
    lines[insert_at:insert_at] = [import_line + "\n"]
    return "".join(lines)


def generate_view_code(
    name: str,
    http_methods: list[str],
    model_name: str = "",
    form_name: str = "",
    template_name: str = "",
    redirect_url_name: str = "",
    context_extra_keys: list[str] | None = None,
) -> str:
    """Génère le code source d'une nouvelle vue function-based à partir
    d'une recette simple. §Vues — recette volontairement limitée (pas de
    conditions/boucles arbitraires) : couvre le cas d'usage le plus courant
    (lister/afficher un Model, et/ou traiter un Form en POST)."""
    if not name.isidentifier():
        raise ValueError(tf("widgets/django_view_analyzer.py:r:518:25", name))
    methods = [m.upper() for m in http_methods] or ["GET"]
    context_extra_keys = context_extra_keys or []

    lines: list[str] = []
    if len(methods) == 1:
        lines.append(f"def {name}(request):")
    else:
        deco_methods = ", ".join(f'"{m}"' for m in methods)
        lines.append(f"@require_http_methods([{deco_methods}])")
        lines.append(f"def {name}(request):")
    lines.append(f'    """Vue générée par Serena."""')

    has_post = "POST" in methods
    has_get = "GET" in methods or not has_post

    if form_name and has_post:
        lines.append('    if request.method == "POST":')
        lines.append(f"        form = {form_name}(request.POST, request.FILES or None)")
        lines.append("        if form.is_valid():")
        lines.append("            form.save()")
        if redirect_url_name:
            lines.append(f'            return redirect("{redirect_url_name}")')
        else:
            lines.append("            return redirect(request.path)")
        if has_get:
            lines.append("    else:")
            lines.append(f"        form = {form_name}()")
        else:
            lines.append("    else:")
            lines.append(f"        form = {form_name}()")
    elif form_name:
        lines.append(f"    form = {form_name}()")

    context_items = []
    if model_name:
        lines.append(f"    objets = {model_name}.objects.all()")
        context_items.append('"objets": objets')
    if form_name:
        context_items.append('"form": form')
    for k in context_extra_keys:
        if k not in ("objets", "form"):
            context_items.append(f'"{k}": None  # TODO')

    if template_name:
        ctx_src = "{" + ", ".join(context_items) + "}" if context_items else "{}"
        lines.append(f"    return render(request, \"{template_name}\", {ctx_src})")
    elif form_name and has_post:
        lines.append("    return HttpResponse(status=204)")
    else:
        lines.append("    return HttpResponse(status=204)  # TODO — réponse à définir")

    return "\n".join(lines) + "\n"


def rewrite_existing_view(
    view: "ViewSchema",
    http_methods: list[str],
    model_name: str = "",
    model_import_module: str = "",
    form_name: str = "",
    form_import_module: str = "",
    template_name: str = "",
    redirect_url_name: str = "",
    context_extra_keys: list[str] | None = None,
) -> None:
    """Régénère ENTIÈREMENT une vue function-based déjà existante, à partir
    de la même recette simple qu'append_new_view (méthodes HTTP, Model/Form
    optionnels, template, redirection) — remplace les lignes
    [line_start, line_end] du fichier par le code généré.

    ATTENTION — garde-fou retiré sur demande explicite : la recette ne
    capture ni les conditions/boucles/try arbitraires, ni les querysets
    personnalisés, ni aucune logique métier au-delà de ce que couvre
    generate_view_code. Toute logique de la vue existante qui dépasse ce que
    la recette peut exprimer est PERDUE et remplacée par le squelette
    générique — sans confirmation ni avertissement à ce niveau (l'appelant
    — l'UI — est responsable d'avertir l'utilisateur avant d'appeler cette
    fonction). Seules les vues function-based sont prises en charge (les
    vues class-based restent hors périmètre de la génération par recette).
    Backup .bak avant écriture, ast.parse() de vérification.
    """
    if view.kind != "function":
        raise ValueError(
            tf("widgets/django_view_analyzer.py:r:602:12", view.name))
    if not view.source_file or not view.line_start:
        raise ValueError(tf("widgets/django_view_analyzer.py:r:605:25", view.name))

    code = generate_view_code(
        view.name, http_methods, model_name, form_name, template_name,
        redirect_url_name, context_extra_keys,
    )

    path = view.source_file
    src = path.read_text(encoding="utf-8", errors="replace")

    methods = [m.upper() for m in http_methods]
    if len(methods) > 1:
        src = _ensure_import_line(
            src, "from django.views.decorators.http import require_http_methods",
            "require_http_methods",
        )
    render_names = []
    if template_name:
        render_names.append("render")
    if redirect_url_name or (form_name and "POST" in methods and not redirect_url_name):
        render_names.append("redirect")
    if render_names:
        src = _ensure_import_line(
            src, f"from django.shortcuts import {', '.join(render_names)}",
            "django.shortcuts import",
        )
    if not template_name and not (form_name and "POST" in methods):
        src = _ensure_import_line(src, "from django.http import HttpResponse", "django.http import HttpResponse")
    if model_name and model_import_module:
        src = _ensure_import_line(src, f"from {model_import_module} import {model_name}", f"import {model_name}")
    if form_name and form_import_module:
        src = _ensure_import_line(src, f"from {form_import_module} import {form_name}", f"import {form_name}")

    # Les imports ci-dessus peuvent avoir décalé les numéros de ligne —
    # on retrouve la fonction par nom + décorateurs le plus près possible de
    # la position mémorisée plutôt que de faire confiance aveuglément à
    # line_start/line_end après insertion d'imports.
    tree = ast.parse(src)
    func_node = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == view.name:
            func_node = node
            break
    if func_node is None:
        raise ValueError(tf("widgets/django_view_analyzer.py:r:649:25", view.name))

    lines = src.splitlines(keepends=True)
    start_line = func_node.decorator_list[0].lineno if func_node.decorator_list else func_node.lineno
    end_line = getattr(func_node, "end_lineno", func_node.lineno)

    updated_lines = lines[: start_line - 1] + [code] + lines[end_line:]
    updated = "".join(updated_lines)

    ast.parse(updated)  # filet de sécurité — le résultat doit rester du Python valide
    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    path.write_text(updated, encoding="utf-8")


def append_new_view(
    target_file: Path,
    name: str,
    http_methods: list[str],
    model_name: str = "",
    model_import_module: str = "",
    form_name: str = "",
    form_import_module: str = "",
    template_name: str = "",
    redirect_url_name: str = "",
    context_extra_keys: list[str] | None = None,
) -> None:
    """Ajoute une nouvelle vue function-based à la fin de `target_file`
    (créé s'il n'existe pas), avec les imports nécessaires ajoutés en tête
    si absents. Backup .bak avant écriture, ast.parse() de vérification."""
    code = generate_view_code(
        name, http_methods, model_name, form_name, template_name,
        redirect_url_name, context_extra_keys,
    )
    src = target_file.read_text(encoding="utf-8", errors="replace") if target_file.is_file() else ""

    methods = [m.upper() for m in http_methods]
    if len(methods) > 1:
        src = _ensure_import_line(
            src, "from django.views.decorators.http import require_http_methods",
            "require_http_methods",
        )
    needs_render_family = template_name or (form_name and "POST" in methods) or not (form_name or model_name)
    render_names = []
    if template_name:
        render_names.append("render")
    if redirect_url_name or (form_name and "POST" in methods and not redirect_url_name):
        render_names.append("redirect")
    if render_names:
        src = _ensure_import_line(
            src, f"from django.shortcuts import {', '.join(render_names)}",
            "django.shortcuts import",
        )
    if not template_name and not (form_name and "POST" in methods):
        src = _ensure_import_line(src, "from django.http import HttpResponse", "django.http import HttpResponse")
    elif form_name and "POST" in methods and not template_name:
        src = _ensure_import_line(src, "from django.http import HttpResponse", "django.http import HttpResponse")

    if model_name and model_import_module:
        src = _ensure_import_line(src, f"from {model_import_module} import {model_name}", f"import {model_name}")
    if form_name and form_import_module:
        src = _ensure_import_line(src, f"from {form_import_module} import {form_name}", f"import {form_name}")

    sep = "\n\n" if src and not src.endswith("\n\n") else ("\n" if src and not src.endswith("\n") else "")
    updated = src + sep + code

    ast.parse(updated)  # filet de sécurité — la nouvelle vue doit être du Python valide
    if target_file.is_file():
        backup = target_file.with_suffix(target_file.suffix + ".bak")
        backup.write_text(src, encoding="utf-8")
    else:
        target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text(updated, encoding="utf-8")


# ── Édition de la logique custom (conditions/boucles/try/match imbriqués) ───
# Complète rewrite_existing_view (qui remplace TOUTE la vue par une recette
# simple, perdant toute logique au-delà de celle-ci — voir avertissement
# ci-dessus) : ici on édite le CORPS existant tel quel, via logic_ir, sans
# jamais le remplacer par un squelette générique — l'imbrication arbitraire
# de conditions/boucles/exceptions/match déjà présente dans une vue réelle
# est donc préservée et éditable, pas seulement les vues nouvellement créées
# depuis une recette. Fonctionne pour les vues function-based ET les
# méthodes des vues class-based (dispatch, get, post, ...).

def _find_function_node(tree: ast.Module, name: str, class_name: str | None = None) -> ast.FunctionDef | None:
    """Retrouve une fonction top-level par nom, ou une méthode par
    (classe, nom) si class_name est fourni."""
    if class_name is None:
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == name:
                return node
        return None
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == name:
                    return item
    return None


def list_view_methods(view: "ViewSchema") -> list[str]:
    """Pour une vue class-based, liste les méthodes définies dans la
    classe (get/post/dispatch/get_queryset/...) — permet à l'UI de
    proposer un choix avant d'ouvrir l'éditeur de logique imbriquée."""
    if view.kind != "class" or not view.source_file:
        return []
    src = view.source_file.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == view.name:
            return [item.name for item in node.body if isinstance(item, ast.FunctionDef)]
    return []


def get_view_body_nodes(view: "ViewSchema", method_name: str | None = None) -> list:
    """Construit l'arbre logic_ir.LogicNode du corps d'une vue existante
    (function-based : le corps de la fonction elle-même ; class-based :
    fournir method_name, ex. "get"/"post"/"dispatch") — prêt à être confié
    à widgets/logic_editor_widget.LogicEditorWidget pour édition."""
    if not view.source_file:
        raise ValueError(tf("widgets/django_view_analyzer.py:r:770:25", view.name))
    src = view.source_file.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    class_name = view.name if view.kind == "class" else None
    target_name = method_name if class_name else view.name
    if not target_name:
        raise ValueError(t("widgets/django_view_analyzer.py:r:776:25"))
    func_node = _find_function_node(tree, target_name, class_name)
    if func_node is None:
        where = f"{class_name}.{target_name}" if class_name else target_name
        raise ValueError(tf("widgets/django_view_analyzer.py:r:780:25", where, view.source_file))
    return logic_ir.build_body(func_node.body)


def get_method_source(view: "ViewSchema", method_name: str) -> tuple[str, list[str]]:
    """Pendant « lecture seule » de get_view_body_nodes ci-dessus, pour
    le bouton « Voir le code source » d'une méthode de vue class-based
    (même patron que django_admin_analyzer.get_method_source) : retourne
    (code brut réel, [paramètres hors self]) — réutilise le même
    localisateur _find_function_node, jamais de reconstruction devinée."""
    if not view.source_file:
        return "", []
    src = view.source_file.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    func_node = _find_function_node(tree, method_name, view.name)
    if func_node is None:
        return "", []
    src_lines = src.splitlines(keepends=True)
    code = textwrap.dedent("".join(src_lines[func_node.lineno - 1:func_node.end_lineno]))
    params = [a.arg for a in func_node.args.args if a.arg != "self"]
    return code, params


def rewrite_view_body(view: "ViewSchema", nodes: list, method_name: str | None = None) -> None:
    """Réinjecte un arbre logic_ir.LogicNode (édité via LogicEditorWidget)
    à la place du corps EXISTANT d'une vue/méthode — remplace uniquement
    les lignes du corps (jamais la signature, les décorateurs, ni le reste
    du fichier). Backup .bak avant écriture, ast.parse() de vérification,
    même patron que rewrite_existing_view/write_modeladmin_attributes."""
    if not view.source_file:
        raise ValueError(tf("widgets/django_view_analyzer.py:r:810:25", view.name))
    path = view.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    class_name = view.name if view.kind == "class" else None
    target_name = method_name if class_name else view.name
    func_node = _find_function_node(tree, target_name, class_name)
    if func_node is None:
        where = f"{class_name}.{target_name}" if class_name else target_name
        raise ValueError(tf("widgets/django_view_analyzer.py:r:819:25", where))
    if not func_node.body:
        raise ValueError(tf("widgets/django_view_analyzer.py:r:821:25", target_name))

    indent = " " * func_node.body[0].col_offset
    new_body_src = logic_ir.render_indented_body(nodes, indent)

    lines = src.splitlines(keepends=True)
    body_start = func_node.body[0].lineno
    body_end = getattr(func_node.body[-1], "end_lineno", func_node.body[-1].lineno)
    updated = "".join(lines[: body_start - 1]) + new_body_src + "".join(lines[body_end:])

    ast.parse(updated)  # filet de sécurité — le résultat doit rester du Python valide
    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    path.write_text(updated, encoding="utf-8")


# ── Édition directe des décorateurs ──────────────────────────────────────────
# Contrairement à rewrite_existing_view (qui régénère TOUT le corps depuis
# une recette), ceci remplace UNIQUEMENT le bloc de décorateurs d'une vue
# top-level (function-based OU class-based — une CBV peut porter ses
# propres décorateurs de classe, ex. @method_decorator(login_required,
# name="dispatch")) : la signature et le corps existants ne sont jamais
# touchés. Les imports nécessaires sont ajoutés automatiquement pour TOUT
# décorateur reconnu du catalogue _DECORATOR_IMPORTS ci-dessus — y compris
# ceux imbriqués dans un appel (ex. « method_decorator(login_required,
# name='dispatch') » ajoute bien les deux imports) — pour que la prise en
# compte automatique reste complète, jamais partielle.

def get_known_decorators() -> list[str]:
    """Catalogue des décorateurs reconnus (import automatique garanti),
    pour peupler un menu de suggestions côté UI."""
    return sorted(_DECORATOR_IMPORTS.keys())


def _find_top_level_node(tree: ast.Module, view: "ViewSchema"):
    for node in tree.body:
        if view.kind == "class" and isinstance(node, ast.ClassDef) and node.name == view.name:
            return node
        if view.kind == "function" and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == view.name:
            return node
    return None


def rewrite_view_decorators(view: "ViewSchema", decorators: list[str]) -> list[str]:
    """Remplace la liste COMPLÈTE des décorateurs de `view` (chaînes SANS
    le « @ », ex. "login_required" ou "permission_required('app.can_edit')")
    — ordre de la liste = ordre d'application (le premier de la liste est
    le décorateur le plus proche de « def »/« class », comme dans le code
    source). Ne touche ni la signature ni le corps. Ajoute automatiquement
    tout import connu manquant (catalogue ci-dessus) — retourne la liste
    des lignes d'import effectivement ajoutées. Backup .bak avant écriture,
    ast.parse() de vérification, même patron que rewrite_view_body."""
    if not view.source_file:
        raise ValueError(tf("widgets/django_view_analyzer.py:r:874:25", view.name))
    path = view.source_file
    src = path.read_text(encoding="utf-8", errors="replace")

    added_imports: list[str] = []
    for dec in decorators:
        for key, import_line in _DECORATOR_IMPORTS.items():
            if re.search(rf"\b{re.escape(key)}\b", dec):
                new_src = _ensure_import_line(src, import_line, key)
                if new_src != src and import_line not in added_imports:
                    added_imports.append(import_line)
                src = new_src

    # Les imports ajoutés ci-dessus peuvent avoir décalé les numéros de
    # ligne — on retrouve le nœud par nom après relecture, jamais en se
    # fiant à un offset mémorisé (même précaution que rewrite_existing_view).
    tree = ast.parse(src)
    node = _find_top_level_node(tree, view)
    if node is None:
        raise ValueError(tf("widgets/django_view_analyzer.py:r:893:25", view.name))

    indent = " " * node.col_offset
    first_line = node.decorator_list[0].lineno if node.decorator_list else node.lineno
    lines = src.splitlines(keepends=True)
    new_block = "".join(f"{indent}@{d}\n" for d in decorators)
    updated = "".join(lines[: first_line - 1]) + new_block + "".join(lines[node.lineno - 1:])

    ast.parse(updated)  # filet de sécurité — le résultat doit rester du Python valide
    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    path.write_text(updated, encoding="utf-8")
    view.decorators = list(decorators)
    return added_imports


# ── Navigation croisée directe vers le Template rendu (§ « gérer le
# concept Vue à 100% ») ────────────────────────────────────────────────────
# Jusqu'ici schema.templates ne servait qu'à AFFICHER un nom (ex.
# "app/page.html") et son statut de résolution (_template_resolution_
# markers côté django_views_builder_dialog.py) — aucun bouton ne menait
# RÉELLEMENT au fichier. resolve_template_path() referme cet écart, avec
# la même tolérance qu'ailleurs dans le module (jamais d'exception si le
# nom ne correspond à rien : None, et l'appelant garde son comportement de
# repli habituel — voir open_and_select_template côté django_templates_
# dialog.py).

def resolve_template_path(project_root: Path, template_name: str) -> Path | None:
    """Retrouve le fichier .html correspondant à `template_name` (tel
    qu'utilisé dans render()/render_to_response(), ex. "app/page.html")
    parmi tous les .html du projet — correspondance par SUFFIXE de chemin
    (convention Django : le nom passé à render() est la fin du chemin
    réel, préfixée par un ou plusieurs dossiers "templates/"). Renvoie
    None si aucun fichier ne correspond ; en cas d'ambiguïté (plusieurs
    apps définissant le même sous-chemin), préfère celui dont le dossier
    "templates/" est immédiatement avant le sous-chemin demandé."""
    if not project_root or not template_name:
        return None
    wanted = Path(template_name.strip().replace("\\", "/"))
    wparts = wanted.parts
    if not wparts:
        return None
    candidates = []
    for p in Path(project_root).rglob("*.html"):
        try:
            rel_parts = p.relative_to(project_root).parts
        except ValueError:
            continue
        if any(part in _IGNORED_DIRS for part in rel_parts):
            continue
        if len(rel_parts) >= len(wparts) and rel_parts[-len(wparts):] == wparts:
            candidates.append(p)
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]
    for p in candidates:
        prefix = p.relative_to(project_root).parts[: -len(wparts)]
        if prefix and prefix[-1] == "templates":
            return p
    return candidates[0]


# ── Édition directe du dictionnaire de CONTEXTE d'un render()/
# render_to_response() (§ « gérer le concept Vue à 100% ») ─────────────────
# Jusqu'ici schema.context_keys ne listait que les CLÉS (lecture seule,
# affichage §99/§101) — aucune écriture. Comme pour les décorateurs
# (rewrite_view_decorators ci-dessus), édition chirurgicale qui ne touche
# ni la signature, ni le corps environnant, ni les autres arguments de
# l'appel : ici via les offsets AST exacts (lineno/col_offset/end_lineno/
# end_col_offset) du seul nœud ast.Dict concerné, plutôt qu'un remplacement
# ligne à ligne (le dict de contexte tient presque toujours sur UNE
# instruction, potentiellement multi-lignes — les offsets évitent d'avoir
# à reconstruire l'appel entier).
#
# Limite assumée (comme pour context_keys en lecture) : seul un dict
# LITTÉRAL passé en argument context de render()/render_to_response() est
# reconnu — un contexte construit ailleurs puis passé par variable
# (`return render(request, tpl, ctx)`) reste hors périmètre, exactement
# comme à l'analyse. Un tel cas reste éditable via l'éditeur de logique
# imbriqué (🧬), qui couvre tout corps de vue sans restriction.

def get_view_render_contexts(view: "ViewSchema") -> list[dict]:
    """Liste chaque appel render()/render_to_response() de `view` dont le
    contexte est un dict littéral : [{"line", "func", "template",
    "entries": [(clé, expression_source), ...]}, ...]. `line` identifie
    l'appel de façon stable pour rewrite_view_context ci-dessous (ré-
    analyse à chaque ouverture de l'éditeur, jamais mise en cache entre
    deux sauvegardes)."""
    if not view.source_file:
        return []
    try:
        src = view.source_file.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(src)
    except Exception:
        return []
    node = _find_top_level_node(tree, view)
    if node is None:
        return []
    out = []
    for sub in ast.walk(node):
        if not isinstance(sub, ast.Call):
            continue
        fname = None
        if isinstance(sub.func, ast.Name):
            fname = sub.func.id
        elif isinstance(sub.func, ast.Attribute):
            fname = sub.func.attr
        if fname not in ("render", "render_to_response"):
            continue
        ctx_idx = 2 if fname == "render" else 1
        tmpl_idx = 1 if fname == "render" else 0
        if len(sub.args) <= ctx_idx or not isinstance(sub.args[ctx_idx], ast.Dict):
            continue
        d = sub.args[ctx_idx]
        entries = []
        for k, v in zip(d.keys, d.values):
            if k is None:  # **kwargs déballé dans le dict littéral — non éditable ligne à ligne
                continue
            key_src = k.value if isinstance(k, ast.Constant) and isinstance(k.value, str) else _unparse(k)
            entries.append((key_src, _unparse(v)))
        tmpl_arg = sub.args[tmpl_idx] if len(sub.args) > tmpl_idx else None
        tmpl_name = tmpl_arg.value if isinstance(tmpl_arg, ast.Constant) else (_unparse(tmpl_arg) if tmpl_arg else "")
        out.append({"line": sub.lineno, "func": fname, "template": tmpl_name, "entries": entries})
    return out


def rewrite_view_context(view: "ViewSchema", call_line: int, entries: list[tuple[str, str]]) -> None:
    """Remplace le dict de contexte de l'appel render()/render_to_response()
    situé à `call_line` (voir get_view_render_contexts) par `entries`
    (liste de (clé, expression Python source libre) — les valeurs sont
    insérées TELLES QUELLES, jamais ré-évaluées). Édition par offsets AST
    exacts du seul nœud Dict concerné — backup .bak + ast.parse() de
    vérification, même patron que rewrite_view_decorators."""
    if not view.source_file:
        raise ValueError(tf("widgets/django_view_analyzer.py:r:1028:25", view.name))
    path = view.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    node = _find_top_level_node(tree, view)
    if node is None:
        raise ValueError(tf("widgets/django_view_analyzer.py:r:1034:25", view.name))

    target = None
    for sub in ast.walk(node):
        if not (isinstance(sub, ast.Call) and sub.lineno == call_line):
            continue
        fname = sub.func.id if isinstance(sub.func, ast.Name) else (
            sub.func.attr if isinstance(sub.func, ast.Attribute) else None)
        if fname not in ("render", "render_to_response"):
            continue
        ctx_idx = 2 if fname == "render" else 1
        if len(sub.args) > ctx_idx and isinstance(sub.args[ctx_idx], ast.Dict):
            target = sub.args[ctx_idx]
            break
    if target is None:
        raise ValueError(
            t("widgets/django_view_analyzer.py:r:1050:12"))

    clean = [(k.strip(), v.strip()) for k, v in entries if k.strip() and v.strip()]
    for k, _ in clean:
        if not k.isidentifier():
            raise ValueError(tf("widgets/django_view_analyzer.py:r:1056:29", k))

    lines = src.splitlines(keepends=True)
    line_starts = [0]
    for l in lines:
        line_starts.append(line_starts[-1] + len(l))

    def _offset(lineno, col):
        return line_starts[lineno - 1] + col

    start = _offset(target.lineno, target.col_offset)
    end = _offset(target.end_lineno, target.end_col_offset)
    new_dict_src = "{" + ", ".join(f"{k!r}: {v}" for k, v in clean) + "}"
    updated = src[:start] + new_dict_src + src[end:]

    ast.parse(updated)  # filet de sécurité — le résultat doit rester du Python valide
    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    path.write_text(updated, encoding="utf-8")
    view.context_keys = [k for k, _ in clean]


# ── API REST (Django Rest Framework) — création no-code de Serializer/ViewSet ──
# Même philosophie qu'append_new_view ci-dessus : recette volontairement
# simple (ModelSerializer tous champs ou liste choisie, ModelViewSet avec
# queryset+serializer+permission optionnelle), append pur en fin de fichier
# (jamais de modification du code existant), imports ajoutés si absents via
# _ensure_import_line, backup .bak + ast.parse() de vérification avant
# écriture — voir _CBV_HINT_BASES plus haut, qui reconnaît déjà ViewSet/
# GenericViewSet/ModelViewSet/APIView/GenericAPIView à l'analyse : cette
# section complète le manque signalé côté ÉCRITURE (jusqu'ici seules les
# vues function-based classiques pouvaient être créées depuis le formulaire
# "+ Nouvelle vue").

def generate_serializer_code(name: str, model_name: str, fields: list[str] | None = None) -> str:
    """Génère un ModelSerializer DRF simple. fields vide/None → "__all__"."""
    if not name.isidentifier():
        raise ValueError(tf("widgets/django_view_analyzer.py:r:1093:25", name))
    if not model_name.isidentifier():
        raise ValueError(tf("widgets/django_view_analyzer.py:r:1095:25", model_name))
    fields_src = "\"__all__\"" if not fields else "[" + ", ".join(f'"{f.strip()}"' for f in fields if f.strip()) + "]"
    return (
        f"class {name}(serializers.ModelSerializer):\n"
        f'    """Serializer généré par Serena."""\n\n'
        f"    class Meta:\n"
        f"        model = {model_name}\n"
        f"        fields = {fields_src}\n"
    )


def generate_viewset_code(name: str, model_name: str, serializer_name: str, permission_class: str = "") -> str:
    """Génère un ModelViewSet DRF simple (queryset + serializer_class,
    permission_classes optionnel)."""
    if not name.isidentifier():
        raise ValueError(tf("widgets/django_view_analyzer.py:r:1110:25", name))
    if not model_name.isidentifier():
        raise ValueError(tf("widgets/django_view_analyzer.py:r:1112:25", model_name))
    if not serializer_name.isidentifier():
        raise ValueError(tf("widgets/django_view_analyzer.py:r:1114:25", serializer_name))
    lines = [
        f"class {name}(viewsets.ModelViewSet):",
        f'    """ViewSet généré par Serena."""',
        "",
        f"    queryset = {model_name}.objects.all()",
        f"    serializer_class = {serializer_name}",
    ]
    if permission_class:
        lines.append(f"    permission_classes = [permissions.{permission_class}]")
    return "\n".join(lines) + "\n"


def append_new_serializer(
    target_file: Path,
    name: str,
    model_name: str,
    model_import_module: str = "",
    fields: list[str] | None = None,
) -> None:
    """Ajoute un nouveau ModelSerializer DRF à la fin de `target_file`
    (créé s'il n'existe pas), imports ajoutés si absents. Backup .bak +
    ast.parse() de vérification, même patron qu'append_new_view."""
    code = generate_serializer_code(name, model_name, fields)
    src = target_file.read_text(encoding="utf-8", errors="replace") if target_file.is_file() else ""
    src = _ensure_import_line(src, "from rest_framework import serializers", "rest_framework import serializers")
    if model_import_module:
        src = _ensure_import_line(src, f"from {model_import_module} import {model_name}", f"import {model_name}")

    sep = "\n\n" if src and not src.endswith("\n\n") else ("\n" if src and not src.endswith("\n") else "")
    updated = src + sep + code

    ast.parse(updated)  # filet de sécurité
    if target_file.is_file():
        backup = target_file.with_suffix(target_file.suffix + ".bak")
        backup.write_text(src, encoding="utf-8")
    else:
        target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text(updated, encoding="utf-8")


def append_new_viewset(
    target_file: Path,
    name: str,
    model_name: str,
    model_import_module: str = "",
    serializer_name: str = "",
    serializer_import_module: str = "",
    permission_class: str = "",
) -> None:
    """Ajoute un nouveau ModelViewSet DRF à la fin de `target_file` (créé
    s'il n'existe pas), imports ajoutés si absents. Backup .bak +
    ast.parse() de vérification, même patron qu'append_new_view."""
    code = generate_viewset_code(name, model_name, serializer_name, permission_class)
    src = target_file.read_text(encoding="utf-8", errors="replace") if target_file.is_file() else ""
    src = _ensure_import_line(src, "from rest_framework import viewsets", "rest_framework import viewsets")
    if permission_class:
        src = _ensure_import_line(src, "from rest_framework import permissions", "rest_framework import permissions")
    if model_import_module:
        src = _ensure_import_line(src, f"from {model_import_module} import {model_name}", f"import {model_name}")
    if serializer_import_module and serializer_name:
        src = _ensure_import_line(
            src, f"from {serializer_import_module} import {serializer_name}", f"import {serializer_name}",
        )

    sep = "\n\n" if src and not src.endswith("\n\n") else ("\n" if src and not src.endswith("\n") else "")
    updated = src + sep + code

    ast.parse(updated)  # filet de sécurité
    if target_file.is_file():
        backup = target_file.with_suffix(target_file.suffix + ".bak")
        backup.write_text(src, encoding="utf-8")
    else:
        target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text(updated, encoding="utf-8")


_ROUTER_CREATION_RE = re.compile(r"^(\w+)\s*=\s*DefaultRouter\(\s*\)", re.MULTILINE)


def find_router_files(project_root: Path) -> list[Path]:
    """Scanne le projet pour tout fichier contenant déjà un
    `router = DefaultRouter()` (typiquement urls.py) — pour proposer
    l'enregistrement automatique d'un nouveau ViewSet dedans."""
    if not project_root or not project_root.is_dir():
        return []
    found: list[Path] = []
    for p in project_root.rglob("*.py"):
        try:
            rel_parts = p.relative_to(project_root).parts
        except ValueError:
            continue
        if any(part in _IGNORED_DIRS for part in rel_parts):
            continue
        try:
            if _ROUTER_CREATION_RE.search(p.read_text(encoding="utf-8", errors="replace")):
                found.append(p)
        except Exception:
            continue
    return sorted(found)


def find_router_files_async(project_root: Path, on_done=None, on_error=None):
    """Variante asynchrone de `find_router_files` (parcours récursif +
    lecture de CHAQUE .py du projet)."""
    return run_async(lambda: find_router_files(project_root), on_done=on_done, on_error=on_error)


def register_viewset_in_router(
    urls_file: Path,
    viewset_name: str,
    viewset_import_module: str,
    basename: str,
) -> bool:
    """Ajoute `router.register(...)` pour le nouveau ViewSet dans un
    urls.py qui a déjà un `router = DefaultRouter()` — insertion juste
    après la dernière ligne `<router>.register(` existante (ou juste après
    la création du router s'il n'y en a encore aucune), jamais de
    régénération du fichier. Retourne False si aucun DefaultRouter trouvé
    (l'appelant doit alors indiquer l'ajout manuel à l'utilisateur)."""
    src = urls_file.read_text(encoding="utf-8", errors="replace")
    m = _ROUTER_CREATION_RE.search(src)
    if not m:
        return False
    router_var = m.group(1)

    src = _ensure_import_line(
        src, f"from {viewset_import_module} import {viewset_name}", f"import {viewset_name}",
    )
    # Les imports ci-dessus peuvent avoir décalé les positions — on retrouve
    # le router après coup plutôt que de faire confiance à l'offset initial.
    m = _ROUTER_CREATION_RE.search(src)
    creation_line_idx = src[: m.start()].count("\n")

    lines = src.splitlines(keepends=True)
    register_re = re.compile(rf"^\s*{re.escape(router_var)}\.register\(")
    insert_at = None
    for i, ln in enumerate(lines):
        if register_re.match(ln):
            insert_at = i + 1
    if insert_at is None:
        insert_at = creation_line_idx + 1

    new_line = f"{router_var}.register(r'{basename}', {viewset_name}, basename='{basename}')\n"
    lines[insert_at:insert_at] = [new_line]
    updated = "".join(lines)

    ast.parse(updated)  # filet de sécurité
    backup = urls_file.with_suffix(urls_file.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    urls_file.write_text(updated, encoding="utf-8")
    return True
