"""Analyseur AST de AppConfig (apps.py) et admin.py — Serena
========================================================================
Phase 1 (analyse, lecture seule) + Phase 2 (écriture chirurgicale des
attributs reconnus — ModelAdmin ET AppConfig, voir write_modeladmin_attributes
et write_appconfig_attributes) du constructeur visuel « apps.py / admin.py »
(voir cahier des charges « PROMPT MAÎTRE — apps.py / admin.py »).

Même principe que widgets/django_view_analyzer.py — module dédié, construit
avec `ast`, qui réutilise widgets/django_project_utils.py pour tout ce qui
est déjà commun (détection de projet/apps, ignore-dirs), sans dupliquer un
second système de découverte Django (§3/§130 du cahier des charges).

Le code source reste la source de vérité : seuls les attributs scalaires/
liste explicitement reconnus sont réécrits, chirurgicalement, avec backup
.bak et revérification ast.parse() avant toute écriture. Tout attribut
non reconnu reste en lecture seule (logique arbitraire) ; ready() et les
méthodes personnalisées de ModelAdmin (custom_methods) sont éditables via
get_method_body_nodes/rewrite_method_body ci-dessous, qui s'appuient sur
l'IR réversible partagé logic_ir.py (imbrication de conditions/boucles/
try/match) au lieu d'une réduction à des attributs.
"""
from __future__ import annotations
import ast
import textwrap
from dataclasses import dataclass, field
from pathlib import Path

from .django_project_utils import _IGNORED_DIRS, write_other_attributes as _write_other_attrs_generic
from .. import logic_ir
from ..async_utils import run_async
from ..i18n import tf

# ── Détection des fichiers ──────────────────────────────────────────────────
_APPCONFIG_FILE_HINTS = {"apps", "app", "application"}
_ADMIN_FILE_HINTS = {"admin", "administration", "site", "registry"}
_ADMIN_DIR_HINTS = {"admin"}

# Attributs ModelAdmin reconnus (§ liste des tests, 120) — utilisés pour ne
# retenir dans la « fiche » que ce qui a un sens Django, tout le reste étant
# quand même conservé sous "other_attributes" (§121 non-destruction).
_MODELADMIN_ATTRS = {
    "list_display", "list_filter", "search_fields", "ordering",
    "readonly_fields", "fields", "exclude", "fieldsets", "inlines",
    "actions", "filter_horizontal", "filter_vertical",
    "prepopulated_fields", "radio_fields", "autocomplete_fields",
    "raw_id_fields", "list_editable", "list_per_page", "list_select_related",
    "date_hierarchy", "save_on_top", "save_as",
}

_INLINE_BASES = {"TabularInline", "StackedInline"}

_APPCONFIG_ATTRS = {"name", "label", "verbose_name", "path", "default_auto_field"}


def find_appconfig_files(root_path: Path) -> list[Path]:
    """§2/§5 : ne jamais supposer apps.py comme unique nom possible."""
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
        if p.stem in _APPCONFIG_FILE_HINTS:
            found.add(p)
    return sorted(found)


def find_admin_files(root_path: Path) -> list[Path]:
    """§14 : ne jamais limiter la recherche à admin.py."""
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
        in_admin_dir = p.parent.name in _ADMIN_DIR_HINTS
        # `_part_001.py`… d'un package admin/ (scinder_module.py) = vrai code admin : gardés (hors package, « _x.py » reste écarté)
        if p.name.startswith("_") and not in_admin_dir:
            continue
        if p.stem in _ADMIN_FILE_HINTS or in_admin_dir:
            found.add(p)
    return sorted(found)


def find_appconfig_files_async(root_path: Path, on_done=None, on_error=None):
    """Variante asynchrone de `find_appconfig_files` (parcours récursif de
    tout le projet, `rglob("*.py")`)."""
    return run_async(lambda: find_appconfig_files(root_path), on_done=on_done, on_error=on_error)


def find_admin_files_async(root_path: Path, on_done=None, on_error=None):
    """Variante asynchrone de `find_admin_files` (parcours récursif de tout
    le projet, `rglob("*.py")`)."""
    return run_async(lambda: find_admin_files(root_path), on_done=on_done, on_error=on_error)


def _unparse(node) -> str:
    try:
        return ast.unparse(node).strip()
    except Exception:
        return "<?>"


# ── AppConfig ────────────────────────────────────────────────────────────────

@dataclass
class ReadySummary:
    """Analyse de la méthode ready() — §7/§8/§9."""
    imports: list = field(default_factory=list)
    calls: list = field(default_factory=list)
    conditions: int = 0
    loops: int = 0
    tries: int = 0
    dynamic_imports: list = field(default_factory=list)  # importlib.import_module / __import__ — §9


@dataclass
class AppConfigSchema:
    name: str                       # nom de la classe (ex. MyAppConfig)
    source_file: Path
    line_start: int
    line_end: int
    base_classes: list = field(default_factory=list)
    attributes: dict = field(default_factory=dict)   # name/label/verbose_name/path/default_auto_field/...
    other_attributes: dict = field(default_factory=dict)  # tout attribut non reconnu — jamais perdu (§121)
    ready: ReadySummary | None = None
    # Phase 2 (écriture) : position exacte de chaque attribut reconnu dans le
    # fichier source, pour un remplacement chirurgical sans toucher au reste
    # de la classe (ready(), attributs non reconnus) — même patron que
    # ModelAdminSchema.attribute_spans.
    attribute_spans: dict = field(default_factory=dict)  # {attr_name: (start_line, end_line)}
    other_attribute_spans: dict = field(default_factory=dict)  # idem pour other_attributes
    class_first_body_line: int = 0
    class_indent: str = "    "
    extra_stmts: list = field(default_factory=list)  # [(lineno, src)] instructions atypiques préservées


def _analyze_ready(node: ast.FunctionDef) -> ReadySummary:
    summary = ReadySummary()
    for sub in ast.walk(node):
        if isinstance(sub, ast.If):
            summary.conditions += 1
        elif isinstance(sub, (ast.For, ast.While)):
            summary.loops += 1
        elif isinstance(sub, ast.Try):
            summary.tries += 1
        elif isinstance(sub, ast.ImportFrom):
            mod = "." * sub.level + (sub.module or "")
            for alias in sub.names:
                summary.imports.append(f"from {mod} import {alias.name}")
        elif isinstance(sub, ast.Import):
            for alias in sub.names:
                summary.imports.append(f"import {alias.name}")
        elif isinstance(sub, ast.Call):
            fname = None
            if isinstance(sub.func, ast.Name):
                fname = sub.func.id
            elif isinstance(sub.func, ast.Attribute):
                fname = sub.func.attr
            if fname in ("import_module", "__import__"):
                summary.dynamic_imports.append(_unparse(sub))
            elif fname:
                summary.calls.append(fname)
    return summary


def analyze_appconfig_file(path: Path) -> list[AppConfigSchema]:
    """§6/§7/§10/§11 : détecte toute classe héritant de AppConfig (directement
    ou via une base personnalisée se terminant par Config), ses attributs
    reconnus, et sa méthode ready() le cas échéant."""
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=str(path))
    except (SyntaxError, OSError):
        return []
    schemas = []
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        bases = [_unparse(b) for b in node.bases]
        if not any(b == "AppConfig" or b.endswith("Config") or b.endswith(".AppConfig") for b in bases):
            continue
        schema = AppConfigSchema(
            name=node.name, source_file=path,
            line_start=node.lineno, line_end=getattr(node, "end_lineno", node.lineno),
            base_classes=bases,
        )
        if node.body:
            first = node.body[0]
            schema.class_first_body_line = first.lineno
            schema.class_indent = " " * first.col_offset if first.col_offset else "    "
        src_lines_raw = source.splitlines(keepends=True)
        for item in node.body:
            if isinstance(item, ast.Assign) and len(item.targets) == 1 and isinstance(item.targets[0], ast.Name):
                attr, value = item.targets[0].id, item.value
                rendered = _unparse(value)
                span = (item.lineno, getattr(item, "end_lineno", item.lineno))
                if attr in _APPCONFIG_ATTRS:
                    schema.attributes[attr] = rendered
                    schema.attribute_spans[attr] = span
                else:
                    schema.other_attributes[attr] = rendered
                    schema.other_attribute_spans[attr] = span
            elif isinstance(item, ast.FunctionDef) and item.name == "ready":
                schema.ready = _analyze_ready(item)
            elif not isinstance(item, ast.Expr) and not (isinstance(item, ast.FunctionDef) and item.name == "ready"):
                stmt_src = "".join(src_lines_raw[item.lineno - 1:item.end_lineno])
                import textwrap
                schema.extra_stmts.append((item.lineno, textwrap.dedent(stmt_src).rstrip()))
        schemas.append(schema)
    return schemas


# ── admin.py ─────────────────────────────────────────────────────────────────

@dataclass
class InlineSchema:
    name: str
    kind: str            # "TabularInline" | "StackedInline" | autre
    model: str = ""
    extra: str = ""


@dataclass
class ModelAdminSchema:
    name: str                       # nom de la classe XxxAdmin, ou "(anonyme)" si admin.site.register(Model) sans classe
    model: str                      # modèle enregistré
    source_file: Path = None
    line_start: int = 0
    line_end: int = 0
    base_classes: list = field(default_factory=list)
    registration_kind: str = ""     # "decorator" | "site.register"
    attributes: dict = field(default_factory=dict)     # list_display, list_filter, ... (§ liste reconnue)
    other_attributes: dict = field(default_factory=dict)
    inlines: list = field(default_factory=list)         # noms d'Inline référencés dans inlines=[...]
    custom_methods: list = field(default_factory=list)   # méthodes définies en plus des attributs (ex. actions personnalisées)
    dynamic_flags: list = field(default_factory=list)    # ex. "list_display: dynamique (if settings.DEBUG / get_columns())"
    # Phase 2 (écriture) : position exacte de chaque attribut reconnu (y compris
    # `inlines`) dans le fichier source, pour un remplacement chirurgical sans
    # toucher au reste de la classe (méthodes personnalisées, décorateurs...).
    attribute_spans: dict = field(default_factory=dict)  # {attr_name: (start_line, start_col, end_line, end_col)}
    other_attribute_spans: dict = field(default_factory=dict)  # idem pour other_attributes
    class_first_body_line: int = 0   # ligne de la première instruction du corps (pour insérer un attribut absent)
    class_indent: str = "    "
    extra_stmts: list = field(default_factory=list)  # [(lineno, src)] instructions atypiques préservées


def _extract_registrations(tree: ast.Module) -> list[tuple[list[str], str | None]]:
    """§15 : admin.site.register(Model[, AdminClass]) et variantes en liste
    (admin.site.register([Product, Category]))."""
    regs = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr == "register":
            owner = func.value
            is_admin_site = (
                (isinstance(owner, ast.Attribute) and owner.attr == "site")
                or (isinstance(owner, ast.Name) and owner.id != "admin")  # site perso, ex. my_admin_site.register(...)
            )
            if not is_admin_site or not node.args:
                continue
            first = node.args[0]
            models = []
            if isinstance(first, ast.List):
                models = [_unparse(e) for e in first.elts]
            else:
                models = [_unparse(first)]
            admin_cls = _unparse(node.args[1]) if len(node.args) > 1 else None
            regs.append((models, admin_cls))
    return regs


def _analyze_modeladmin_class(node: ast.ClassDef, source_file: Path) -> tuple[ModelAdminSchema, list[InlineSchema]]:
    bases = [_unparse(b) for b in node.bases]
    is_inline_here = any(b in _INLINE_BASES or b.endswith("Inline") for b in bases)
    schema = ModelAdminSchema(
        name=node.name, model="", source_file=source_file,
        line_start=node.lineno, line_end=getattr(node, "end_lineno", node.lineno),
        base_classes=bases,
    )
    inlines_found: list[InlineSchema] = []
    if is_inline_here:
        inline = InlineSchema(name=node.name, kind=next((b for b in bases if b in _INLINE_BASES), bases[0] if bases else "Inline"))
        for item in node.body:
            if isinstance(item, ast.Assign) and len(item.targets) == 1 and isinstance(item.targets[0], ast.Name):
                if item.targets[0].id == "model":
                    inline.model = _unparse(item.value)
                elif item.targets[0].id == "extra":
                    inline.extra = _unparse(item.value)
        inlines_found.append(inline)
        return None, inlines_found

    if node.body:
        first = node.body[0]
        schema.class_first_body_line = first.lineno
        schema.class_indent = " " * first.col_offset if first.col_offset else "    "
    try:
        raw_source = source_file.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
    except OSError:
        raw_source = []

    for item in node.body:
        if isinstance(item, ast.Assign) and len(item.targets) == 1 and isinstance(item.targets[0], ast.Name):
            attr, value = item.targets[0].id, item.value
            rendered = _unparse(value)
            span = (item.lineno, item.col_offset, getattr(item, "end_lineno", item.lineno), getattr(item, "end_col_offset", 0))
            if attr == "inlines" and isinstance(value, ast.List):
                for elt in value.elts:
                    schema.inlines.append(_unparse(elt))
                schema.attribute_spans["inlines"] = span
            elif attr in _MODELADMIN_ATTRS:
                schema.attributes[attr] = rendered
                schema.attribute_spans[attr] = span
            else:
                schema.other_attributes[attr] = rendered
                schema.other_attribute_spans[attr] = span
        elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            schema.custom_methods.append(item.name)
        elif isinstance(item, ast.If):
            # §113 : configuration dynamique (if settings.DEBUG: list_display = ...)
            for sub in ast.walk(item):
                if isinstance(sub, ast.Assign):
                    for t in sub.targets:
                        if isinstance(t, ast.Name) and t.id in _MODELADMIN_ATTRS:
                            schema.dynamic_flags.append(f"{t.id}: dynamique (condition)")
        elif not isinstance(item, ast.Expr):  # Expr = docstring
            if raw_source:
                stmt_src = "".join(raw_source[item.lineno - 1:item.end_lineno])
                import textwrap
                schema.extra_stmts.append((item.lineno, textwrap.dedent(stmt_src).rstrip()))
    return schema, inlines_found


def analyze_admin_file(path: Path) -> tuple[list[ModelAdminSchema], list[InlineSchema]]:
    """§14 à §17 : détecte les classes ModelAdmin (via @admin.register(...) ou
    reliées ensuite par admin.site.register), les Inline, et relie chaque
    ModelAdmin à son modèle lorsque c'est déterminable statiquement."""
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=str(path))
    except (SyntaxError, OSError):
        return [], []

    admins: list[ModelAdminSchema] = []
    inlines: list[InlineSchema] = []
    admins_by_name: dict[str, ModelAdminSchema] = {}

    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        bases = [_unparse(b) for b in node.bases]
        is_admin_like = any(
            b in ("ModelAdmin", "admin.ModelAdmin") or b.endswith("Admin") or b in _INLINE_BASES or b.endswith("Inline")
            for b in bases
        )
        if not is_admin_like:
            continue
        schema, found_inlines = _analyze_modeladmin_class(node, path)
        inlines.extend(found_inlines)
        if schema is None:
            continue
        # §16 : décorateur @admin.register(Model[, Model2, ...])
        for dec in node.decorator_list:
            if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute) and dec.func.attr == "register":
                schema.registration_kind = "decorator"
                schema.model = ", ".join(_unparse(a) for a in dec.args)
        admins.append(schema)
        admins_by_name[node.name] = schema

    # §15 : admin.site.register(Model, AdminClass) — relie a posteriori les
    # classes déjà détectées, ou crée une fiche « anonyme » si enregistrée
    # sans classe ModelAdmin dédiée (Django utilise alors ModelAdmin par défaut).
    for models, admin_cls_name in _extract_registrations(tree):
        model_str = ", ".join(models)
        if admin_cls_name and admin_cls_name in admins_by_name:
            s = admins_by_name[admin_cls_name]
            if not s.model:
                s.model = model_str
            s.registration_kind = s.registration_kind or "site.register"
        elif admin_cls_name:
            # classe non trouvée dans ce fichier (importée d'ailleurs) — on
            # préserve quand même l'information de l'enregistrement (§121).
            admins.append(ModelAdminSchema(
                name=admin_cls_name, model=model_str, source_file=path,
                registration_kind="site.register",
            ))
        else:
            admins.append(ModelAdminSchema(
                name="(ModelAdmin par défaut)", model=model_str, source_file=path,
                registration_kind="site.register",
            ))

    return admins, inlines


# ── ÉCRITURE (Phase 2) ═══════════════════════════════════════════════════════
# Remplacement chirurgical d'attributs ModelAdmin reconnus (list_display,
# list_filter, search_fields, ordering, inlines, actions, ...) : chaque
# attribut est soit remplacé à sa position exacte (attribute_spans), soit
# inséré juste après la ligne `class XxxAdmin(...):` s'il n'existe pas
# encore. Le reste de la classe (méthodes personnalisées, décorateurs,
# attributs non reconnus) n'est jamais touché (§121 non-destruction).
# Backup .bak avant toute écriture, revérification ast.parse() du résultat.

_LIST_LIKE_ATTRS = {
    "list_display", "list_filter", "search_fields", "readonly_fields",
    "fields", "exclude", "filter_horizontal", "filter_vertical",
    "prepopulated_fields", "autocomplete_fields", "raw_id_fields",
    "list_editable", "actions",
}


def render_admin_attr_value(attr: str, items: list[str]) -> str:
    """§ génération : rend une liste de valeurs sous la forme attendue par
    Django. `inlines` référence des CLASSES d'Inline et s'écrit donc SANS
    guillemets ; `actions` référence des noms de MÉTHODE (convention Django
    ≥ 3.2) et s'écrit comme une liste de chaînes, comme tous les autres
    attributs reconnus (ex. list_display = ("nom", "prix"))."""
    if attr == "inlines":
        return "[" + ", ".join(items) + "]"
    return "(" + ", ".join(f'"{v}"' for v in items) + (",)" if len(items) == 1 else ")")


def write_modeladmin_attributes(admin: ModelAdminSchema, list_attrs: dict[str, list[str]]) -> None:
    """Écrit/remplace un ensemble d'attributs de type liste sur une classe
    ModelAdmin déjà localisée dans le fichier (attribute_spans /
    class_first_body_line renseignés par analyze_admin_file).
      list_attrs: {"list_display": ["nom", "prix"], "inlines": ["LigneInline"], ...}
    Une liste vide supprime l'attribut du fichier s'il y était déjà, sans
    rien écrire de nouveau.
    """
    if not admin.source_file or not admin.line_start:
        raise ValueError(
            tf("widgets/django_admin_analyzer.py:r:445:12", admin.name)
        )
    path = admin.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)

    # Retrouve le ClassDef exact (par nom + ligne, au cas où le fichier a
    # légèrement bougé depuis l'analyse).
    class_node = None
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == admin.name and node.lineno == admin.line_start:
            class_node = node
            break
    if class_node is None:
        raise ValueError(tf("widgets/django_admin_analyzer.py:r:460:25", admin.name, admin.line_start))

    indent = admin.class_indent or "    "
    lines = src.splitlines(keepends=True)

    # Construit la liste des remplacements à appliquer : chaque entrée
    # remplace (ou supprime, si text=None) les lignes [start_line0, end_line0]
    # d'un attribut existant. Une nouvelle valeur non vide pour un attribut
    # absent est mise de côté dans `insertions`.
    edits: list[tuple[int, int, str | None]] = []
    insertions: list[str] = []

    # Position des attributs déjà présents, recalculée sur l'AST actuel (les
    # spans mémorisés au moment de l'analyse peuvent avoir légèrement dérivé
    # si l'utilisateur a édité le fichier entretemps par ailleurs).
    current_spans: dict[str, tuple[int, int]] = {}
    for item in class_node.body:
        if isinstance(item, ast.Assign) and len(item.targets) == 1 and isinstance(item.targets[0], ast.Name):
            aname = item.targets[0].id
            current_spans[aname] = (item.lineno, item.end_lineno)

    for attr, items in list_attrs.items():
        value_src = render_admin_attr_value(attr, items)
        new_line_text = f"{indent}{attr} = {value_src}\n" if items else None
        if attr in current_spans:
            sl, el = current_spans[attr]
            edits.append((sl - 1, el - 1, new_line_text))
        elif items:
            insertions.append(new_line_text)

    # Applique les suppressions/remplacements en partant de la fin du
    # fichier pour ne pas décaler les numéros de ligne des éditions
    # suivantes.
    edits.sort(key=lambda e: e[0], reverse=True)
    for sl0, el0, text in edits:
        if text is None:
            del lines[sl0:el0 + 1]
        else:
            lines[sl0:el0 + 1] = [text]

    if insertions:
        insert_at = admin.class_first_body_line - 1
        # Après suppressions ci-dessus, l'index peut avoir bougé si des
        # attributs supprimés étaient AVANT la première ligne du corps —
        # recalcule la position d'insertion en repointant sur la ligne de la
        # classe elle-même (juste après `class ...:`), toujours valide.
        for i, ln in enumerate(lines):
            if ln.lstrip().startswith(f"class {admin.name}(") or ln.lstrip().startswith(f"class {admin.name}:"):
                insert_at = i + 1
                break
        lines[insert_at:insert_at] = insertions

    updated = "".join(lines)
    ast.parse(updated)  # filet de sécurité
    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    path.write_text(updated, encoding="utf-8")


def write_appconfig_attributes(appconfig: AppConfigSchema, attrs: dict[str, str]) -> None:
    """Écrit/remplace un ensemble d'attributs scalaires sur une classe
    AppConfig déjà localisée dans le fichier (attribute_spans /
    class_first_body_line renseignés par analyze_appconfig_file).
      attrs: {"name": "myapp", "verbose_name": "Mon App", ...}
    Une valeur vide ("" ou None) supprime l'attribut du fichier s'il y était
    déjà, sans rien écrire de nouveau. Seuls les attributs reconnus
    (_APPCONFIG_ATTRS) peuvent être écrits ici — ready() et les attributs non
    reconnus ne sont jamais touchés (§121 non-destruction), même patron que
    write_modeladmin_attributes.
    """
    if not appconfig.source_file or not appconfig.line_start:
        raise ValueError(
            tf("widgets/django_admin_analyzer.py:r:532:12", appconfig.name)
        )
    unknown = [a for a in attrs if a not in _APPCONFIG_ATTRS]
    if unknown:
        raise ValueError(tf("widgets/django_admin_analyzer.py:r:537:25", ', '.join(unknown)))

    path = appconfig.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)

    class_node = None
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == appconfig.name and node.lineno == appconfig.line_start:
            class_node = node
            break
    if class_node is None:
        raise ValueError(tf("widgets/django_admin_analyzer.py:r:549:25", appconfig.name, appconfig.line_start))

    indent = appconfig.class_indent or "    "
    lines = src.splitlines(keepends=True)

    current_spans: dict[str, tuple[int, int]] = {}
    for item in class_node.body:
        if isinstance(item, ast.Assign) and len(item.targets) == 1 and isinstance(item.targets[0], ast.Name):
            current_spans[item.targets[0].id] = (item.lineno, item.end_lineno)

    edits: list[tuple[int, int, str | None]] = []
    insertions: list[str] = []
    for attr, value in attrs.items():
        new_line_text = f'{indent}{attr} = "{value}"\n' if value else None
        if attr in current_spans:
            sl, el = current_spans[attr]
            edits.append((sl - 1, el - 1, new_line_text))
        elif value:
            insertions.append(new_line_text)

    edits.sort(key=lambda e: e[0], reverse=True)
    for sl0, el0, text in edits:
        if text is None:
            del lines[sl0:el0 + 1]
        else:
            lines[sl0:el0 + 1] = [text]

    if insertions:
        insert_at = appconfig.class_first_body_line - 1
        for i, ln in enumerate(lines):
            if ln.lstrip().startswith(f"class {appconfig.name}(") or ln.lstrip().startswith(f"class {appconfig.name}:"):
                insert_at = i + 1
                break
        lines[insert_at:insert_at] = insertions

    updated = "".join(lines)
    ast.parse(updated)  # filet de sécurité
    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    path.write_text(updated, encoding="utf-8")


def append_admin_action_skeletons(admin: ModelAdminSchema, action_names: list[str]) -> list[str]:
    """Pour chaque nom d'action référencé dans `actions=[...]` qui ne
    correspond à aucune méthode déjà définie sur la classe (ni à l'action
    Django standard "delete_selected"), ajoute une méthode squelette
    décorée @admin.action juste avant la fin de la classe. Retourne la
    liste des méthodes effectivement créées. Backup .bak avant écriture."""
    missing = [
        a for a in action_names
        if a not in admin.custom_methods and a != "delete_selected" and a.isidentifier()
    ]
    if not missing or not admin.source_file or not admin.line_start:
        return []
    path = admin.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    class_node = None
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == admin.name and node.lineno == admin.line_start:
            class_node = node
            break
    if class_node is None:
        raise ValueError(tf("widgets/django_admin_analyzer.py:r:612:25", admin.name))

    indent = admin.class_indent or "    "
    class_end_line = getattr(class_node, "end_lineno", class_node.lineno)
    lines = src.splitlines(keepends=True)

    skeleton_lines = []
    for name in missing:
        skeleton_lines.append(f"\n{indent}@admin.action(description=\"{name}\")\n")
        skeleton_lines.append(f"{indent}def {name}(self, request, queryset):\n")
        skeleton_lines.append(f"{indent}    # TODO — action générée par Serena\n")
        skeleton_lines.append(f"{indent}    self.message_user(request, \"{name} exécutée.\")\n")

    lines[class_end_line:class_end_line] = skeleton_lines
    updated = "".join(lines)
    ast.parse(updated)
    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    path.write_text(updated, encoding="utf-8")
    return missing


# ── Édition de la logique custom (conditions/boucles/try/match imbriqués) ───
# ready() et les méthodes personnalisées de ModelAdmin (custom_methods)
# restent, par conception, hors de l'écriture chirurgicale par attribut
# (write_modeladmin_attributes/write_appconfig_attributes) — voir note en
# tête de module : « logique arbitraire ». Ici, on ne cherche pas à la
# réduire à des attributs : on l'édite TELLE QUELLE, imbrication de
# conditions/boucles/exceptions/match comprise, via le même IR réversible
# (logic_ir.py) que le constructeur de vues.

def _find_method_in_class(tree: ast.Module, class_name: str, class_lineno: int, method_name: str):
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name and node.lineno == class_lineno:
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == method_name:
                    return item
    return None


def get_method_body_nodes(schema, method_name: str) -> list:
    """Construit l'arbre logic_ir.LogicNode du corps d'une méthode
    existante d'une classe ModelAdmin/AppConfig (ready(), une action
    personnalisée, ...) — prêt pour widgets/logic_editor_widget.
    LogicEditorWidget. `schema` est un ModelAdminSchema ou AppConfigSchema
    (name/source_file/line_start communs aux deux).

    §correctif « bouton Éditer ready() toujours proposé » : si la méthode
    n'existe pas ENCORE (ex. ready() absent d'un AppConfig fraîchement créé),
    on ouvre l'éditeur sur un corps vide plutôt que de lever une erreur —
    cohérent avec rewrite_method_body ci-dessous, qui sait déjà ajouter la
    méthode en fin de classe si elle est absente au moment d'Enregistrer."""
    if not schema.source_file:
        raise ValueError(tf("widgets/django_admin_analyzer.py:r:665:25", schema.name))
    src = schema.source_file.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    method_node = _find_method_in_class(tree, schema.name, schema.line_start, method_name)
    if method_node is None:
        return []
    return logic_ir.build_body(method_node.body)


def get_method_source(schema, method_name: str) -> tuple[str, list[str]]:
    """Pendant « lecture seule » de get_method_body_nodes ci-dessus, pour le
    bouton générique 💡 Expliquer / 🧩 Utiliser (widgets/use_dialog.py) :
    retourne (code brut réel, [paramètres hors self]) d'une méthode
    existante de ModelAdmin/AppConfig — réutilise le même localisateur
    _find_method_in_class, jamais de reconstruction devinée du code."""
    if not schema.source_file:
        return "", []
    src = schema.source_file.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    method_node = _find_method_in_class(tree, schema.name, schema.line_start, method_name)
    if method_node is None:
        return "", []
    src_lines = src.splitlines(keepends=True)
    code = textwrap.dedent("".join(src_lines[method_node.lineno - 1:method_node.end_lineno]))
    params = [a.arg for a in method_node.args.args if a.arg != "self"]
    return code, params


def rewrite_method_body(schema, method_name: str, nodes: list) -> None:
    """Réinjecte un arbre logic_ir.LogicNode édité à la place du corps
    EXISTANT de la méthode — la signature/décorateurs et le reste de la
    classe/fichier ne sont jamais touchés. Backup .bak avant écriture,
    ast.parse() de vérification, même patron que le reste du module. Si la
    méthode n'existe pas encore (ex. ready() absent d'un AppConfig), elle
    est ajoutée en fin de classe."""
    if not schema.source_file:
        raise ValueError(tf("widgets/django_admin_analyzer.py:r:701:25", schema.name))
    path = schema.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    class_node = None
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == schema.name and node.lineno == schema.line_start:
            class_node = node
            break
    if class_node is None:
        raise ValueError(tf("widgets/django_admin_analyzer.py:r:711:25", schema.name))

    method_node = _find_method_in_class(tree, schema.name, schema.line_start, method_name)
    indent = schema.class_indent or "    "
    lines = src.splitlines(keepends=True)

    if method_node is not None and method_node.body:
        body_indent = " " * method_node.body[0].col_offset
        new_body_src = logic_ir.render_indented_body(nodes, body_indent)
        body_start = method_node.body[0].lineno
        body_end = getattr(method_node.body[-1], "end_lineno", method_node.body[-1].lineno)
        updated_lines = lines[: body_start - 1] + [new_body_src] + lines[body_end:]
    else:
        # Méthode absente : on l'ajoute en fin de classe (ex. premier ready()).
        body_indent = indent + "    "
        new_body_src = logic_ir.render_indented_body(nodes, body_indent)
        class_end_line = getattr(class_node, "end_lineno", class_node.lineno)
        header = f"\n{indent}def {method_name}(self):\n"
        updated_lines = lines[:class_end_line] + [header, new_body_src] + lines[class_end_line:]

    updated = "".join(updated_lines)
    ast.parse(updated)  # filet de sécurité — le résultat doit rester du Python valide
    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    path.write_text(updated, encoding="utf-8")


def write_other_attributes(schema, attrs: dict) -> None:
    """Écrit/remplace les « autres attributs » (other_attributes) d'un schema
    ModelAdminSchema ou AppConfigSchema — assignations de classe simples non
    reconnues (ex. une constante, permission_classes...), jusqu'ici seulement
    listées en lecture seule, désormais éditables comme les attributs
    structurés. attrs: {"nom": "expression_source"} pour ajouter/remplacer,
    {"nom": None} ou {"nom": ""} pour supprimer. Même patron/garde-fous que
    write_modeladmin_attributes / write_appconfig_attributes (patch
    chirurgical, backup .bak, ast.parse de revérification) via
    django_project_utils.write_simple_attrs.
    """
    if not schema.source_file or not schema.line_start:
        raise ValueError(tf("widgets/django_admin_analyzer.py:r:750:25", schema.name))
    _write_other_attrs_generic(
        schema.source_file, schema.name, schema.line_start,
        schema.class_first_body_line, schema.class_indent, attrs,
    )


def write_extra_stmts(schema, new_extra: list) -> None:
    """Patch chirurgical des extra_stmts d'un schema (ModelAdminSchema,
    AppConfigSchema ou ViewSchema) : modifie ou supprime chaque instruction
    atypique identifiée par son lineno original, sans toucher au reste de la
    classe. new_extra = [(lineno, src)] dans le même ordre que schema.extra_stmts."""
    if not schema.source_file or not schema.line_start:
        raise ValueError(tf("widgets/django_admin_analyzer.py:r:763:25", schema.name))
    import textwrap as _tw
    path = schema.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    lines = src.splitlines(keepends=True)
    indent = getattr(schema, "class_indent", "    ") or "    "

    old_by_lineno = {lineno: s for lineno, s in schema.extra_stmts}
    new_by_lineno = {lineno: s for lineno, s in new_extra}

    for lineno, old_src in sorted(old_by_lineno.items(), reverse=True):
        new_src = new_by_lineno.get(lineno)
        sl = lineno - 1
        orig_count = old_src.count("\n") + 1
        el = sl + orig_count
        if new_src is None:
            del lines[sl:el]
        elif new_src != old_src:
            reindented = "\n".join(indent + ln for ln in new_src.splitlines()) + "\n"
            lines[sl:el] = [reindented]

    updated = "".join(lines)
    ast.parse(updated)
    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    path.write_text(updated, encoding="utf-8")


def append_new_modeladmin(admin_file: Path, model_name: str) -> None:
    """Comble le manque « analyse en lecture seule, aucun Model non encore
    enregistré ne peut l'être depuis l'interface » : ajoute en fin de
    fichier admin.py un SQUELETTE `class {Model}Admin(admin.ModelAdmin)` +
    `admin.site.register(...)` (créé s'il n'existe pas encore), jamais de
    remplacement du contenu existant — même patron qu'append_new_view /
    append_new_model. `from django.contrib import admin` est ajouté en tête
    si absent."""
    src = admin_file.read_text(encoding="utf-8", errors="replace") if admin_file.is_file() else ""
    if "from django.contrib import admin" not in src and "import admin" not in src:
        lines = src.splitlines(keepends=True)
        insert_at = 0
        for i, ln in enumerate(lines):
            if ln.startswith(("import ", "from ")):
                insert_at = i + 1
            elif ln.strip() and not ln.startswith("#") and insert_at:
                break
        lines[insert_at:insert_at] = ["from django.contrib import admin\n"]
        src = "".join(lines)

    code = (
        f"class {model_name}Admin(admin.ModelAdmin):\n"
        f"    pass\n\n\n"
        f"admin.site.register({model_name}, {model_name}Admin)\n"
    )
    sep = "\n\n" if src and not src.endswith("\n\n") else ("\n" if src and not src.endswith("\n") else "")
    updated = src + sep + code

    ast.parse(updated)  # filet de sécurité, même garde-fou que le reste du projet
    if admin_file.is_file():
        backup = admin_file.with_suffix(admin_file.suffix + ".bak")
        backup.write_text(admin_file.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
    else:
        admin_file.parent.mkdir(parents=True, exist_ok=True)
    admin_file.write_text(updated, encoding="utf-8")
