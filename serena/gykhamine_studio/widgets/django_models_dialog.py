"""Constructeur No-Code de modèles Django — Serena
=============================================================
Éditeur visuel des modèles Django d'un projet ouvert.

Philosophie :
  • Le projet ouvert est la source de vérité.
  • Aucune création automatique de fichier.
  • Détection flexible via AST (pas seulement « models.py »).
  • Le code est une sortie, pas l'interface principale.
  • Les méthodes non représentables sont conservées intactes.

Architecture :
  INTERFACE GRAPHIQUE
         │
         ▼
  STRUCTURE INTERNE (ModelDef / FieldDef / MethodDef)
         │
         ▼
  GÉNÉRATEUR / MODIFICATEUR AST (ast + asttokens)
         │
         ▼
  CODE PYTHON EXISTANT (fichier modifié en place, .bak avant écriture)
"""
from __future__ import annotations
import ast
import re
import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, Gdk, GtkSource
from types import SimpleNamespace

from ..async_utils import run_async, chunked
from ..config import global_log, set_margins, enable_window_controls, apply_dark_source_scheme
from ..i18n import t, tf
from ..ui_icons import icon_button
from .django_project_utils import (
    find_settings_py, find_local_apps, find_manage_py, default_module_file,
    write_simple_attrs, write_nested_class_block, write_class_docstring,
    write_other_attributes, swap_top_level_defs, delete_top_level_def, rename_top_level_def,
)
from .django_admin_analyzer import get_method_body_nodes, rewrite_method_body
from .logic_editor_widget import LogicEditorWidget
from .nocode import structure_card
from .nocode.node_row import build_node_row
from .use_dialog import use_and_copy, open_explain_dialog
from ..graph_compiler import ensure_imports_in_file
from .universal_builder_dialog import open_dependency_picker
from .extra_stmts_editor import build_extra_stmt_row


# ── Types de champs Django connus ────────────────────────────────────────────

FIELD_TYPES: list[str] = [
    "CharField", "TextField", "IntegerField", "BigIntegerField", "SmallIntegerField",
    "PositiveIntegerField", "FloatField", "DecimalField", "BooleanField", "NullBooleanField",
    "DateField", "DateTimeField", "TimeField", "DurationField",
    "EmailField", "URLField", "SlugField", "UUIDField", "IPAddressField",
    "GenericIPAddressField", "FileField", "ImageField", "FilePathField",
    "BinaryField", "JSONField", "AutoField", "BigAutoField", "SmallAutoField",
    "ForeignKey", "OneToOneField", "ManyToManyField",
]

RELATION_TYPES = {"ForeignKey", "OneToOneField", "ManyToManyField"}

ON_DELETE_CHOICES = ["CASCADE", "PROTECT", "SET_NULL", "SET_DEFAULT", "RESTRICT", "DO_NOTHING"]

# ── Structures de données internes ───────────────────────────────────────────

@dataclass
class FieldDef:
    name: str
    field_type: str
    kwargs: dict[str, Any]          # null, blank, max_length, …
    related_model: str = ""         # pour ForeignKey / O2O / M2M
    on_delete: str = "CASCADE"
    representable: bool = True
    raw_source: str = ""            # code brut si non représentable


@dataclass
class MethodDef:
    name: str
    params: list[str]               # ['self', 'quantite', …]
    representable: bool = True
    raw_source: str = ""            # corps brut conservé tel quel


@dataclass
class ModelDef:
    name: str
    bases: list[str]
    fields: list[FieldDef]
    methods: list[MethodDef]
    meta_options: dict[str, str]
    source_file: Path
    raw_class_src: str = ""         # source complète de la classe
    docstring: str | None = None
    line_start: int = 0              # ligne de "class Nom(...):", pour localiser à l'écriture
    class_indent: str = "    "       # indentation du corps de la classe
    class_first_body_line: int = 0   # 1ère ligne du corps (hors docstring), pour l'insertion de nouveaux champs
    other_attributes: dict = field(default_factory=dict)  # assignations de classe simples non reconnues (objects = Manager(), constantes...) — jamais perdues (§121), éditables
    other_attribute_spans: dict = field(default_factory=dict)  # {nom: (start_line, end_line)}
    extra_stmts: list = field(default_factory=list)  # [(lineno, src)] éléments atypiques préservés


# ── Détection et parsing AST ─────────────────────────────────────────────────

def _find_model_files(project_root: Path) -> list[Path]:
    """Parcourt récursivement le projet et retourne les fichiers .py qui
    contiennent réellement au moins un sous-classe de models.Model (ou toute
    autre base susceptible d'être un modèle Django) — détection AST, pas
    seulement par nom de fichier."""
    _IGNORED = {"__pycache__", ".git", "venv", "env", ".venv", "node_modules",
                "migrations", "static", "media", "staticfiles", "templates", "tests"}
    result: list[Path] = []
    for py_file in sorted(project_root.rglob("*.py")):
        parts = py_file.relative_to(project_root).parts
        if any(p in _IGNORED for p in parts):
            continue
        try:
            src = py_file.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        # Heuristique rapide avant le parsing complet
        if "models.Model" not in src and "Model)" not in src and "Model," not in src:
            continue
        try:
            tree = ast.parse(src, filename=str(py_file))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.bases:
                result.append(py_file)
                break
    return result


def _find_model_files_async(project_root: Path, on_done=None, on_error=None):
    """Variante asynchrone de `_find_model_files` — c'est l'opération la plus
    coûteuse du fichier (parcours récursif + lecture + parsing AST de CHAQUE
    .py du projet). Le constructeur de `DjangoModelsDialog` l'appelle encore
    en synchrone (comme la quasi-totalité de la construction de son UI en
    dépend directement) ; cette variante est fournie pour toute future
    conversion du constructeur au patron scan-en-arrière-plan + construction
    d'UI dans `on_done` déjà utilisé par d'autres dialogues du projet
    (ex. django_migrations_dialog.py, django_urls_dialog.py)."""
    return run_async(lambda: _find_model_files(project_root), on_done=on_done, on_error=on_error)


def _kwarg_val(kw: ast.keyword) -> Any:
    """Extrait la valeur scalaire d'un keyword AST (str / int / bool / None)."""
    v = kw.value
    if isinstance(v, ast.Constant):
        return v.value
    if isinstance(v, ast.Attribute):
        return f"{ast.unparse(v.value)}.{v.attr}"
    return ast.unparse(v)


def _parse_models_from_file(py_file: Path) -> list[ModelDef]:
    """Analyse un fichier Python et en extrait les définitions de modèles."""
    try:
        src = py_file.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(src, filename=str(py_file))
    except Exception:
        return []

    src_lines = src.splitlines(keepends=True)

    models: list[ModelDef] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        bases = [ast.unparse(b) for b in node.bases]
        if not any("Model" in b for b in bases):
            continue

        # Source brute de la classe
        raw_src = "".join(src_lines[node.lineno - 1:node.end_lineno])

        fields: list[FieldDef] = []
        methods: list[MethodDef] = []
        meta_options: dict[str, str] = {}
        other_attributes: dict = {}
        other_attribute_spans: dict = {}
        extra_stmts: list = []  # [(lineno, src_brut)] éléments hors champ/méthode/Meta

        for item in node.body:
            # ── Champs (ou, à défaut, autre attribut de classe) ──────────────
            if isinstance(item, ast.Assign) and len(item.targets) == 1 and isinstance(item.targets[0], ast.Name):
                fname = item.targets[0].id
                val = item.value
                func_name = ""
                if isinstance(val, ast.Call):
                    if isinstance(val.func, ast.Attribute):
                        func_name = val.func.attr
                    elif isinstance(val.func, ast.Name):
                        func_name = val.func.id
                if func_name in FIELD_TYPES:
                    kwargs: dict[str, Any] = {kw.arg: _kwarg_val(kw) for kw in val.keywords if kw.arg}
                    related = ""
                    on_delete = "CASCADE"
                    if func_name in RELATION_TYPES:
                        related = ast.unparse(val.args[0]) if val.args else kwargs.pop("to", "")
                        od_val = kwargs.pop("on_delete", "")
                        if isinstance(od_val, str) and "." in od_val:
                            on_delete = od_val.split(".")[-1]
                        else:
                            on_delete = str(od_val) or "CASCADE"
                    fields.append(FieldDef(
                        name=fname, field_type=func_name, kwargs=kwargs,
                        related_model=str(related).strip("'\""),
                        on_delete=on_delete,
                    ))
                else:
                    # Assignation de classe simple non reconnue comme champ
                    # (objects = MonManager(), __all__ = [...], constante...) —
                    # bucket dédié « autres attributs », jamais perdue, plus
                    # jamais reléguée en code brut (§121 non-destruction, même
                    # patron que django_admin_analyzer.other_attributes).
                    rendered = ast.unparse(val)
                    span = (item.lineno, getattr(item, "end_lineno", item.lineno))
                    other_attributes[fname] = rendered
                    other_attribute_spans[fname] = span

            # ── Méthodes ────────────────────────────────────────────────────
            elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                mname = item.name
                params = [a.arg for a in item.args.args]
                method_src = "".join(src_lines[item.lineno - 1:item.end_lineno])
                # Toute méthode, quelle que soit sa complexité, est éditable
                # via l'éditeur de logique imbriquée (logic_ir.py) — le corps
                # brut n'est plus qu'un aperçu, plus jamais une impasse.
                methods.append(MethodDef(
                    name=mname, params=params,
                    representable=True,
                    raw_source=textwrap.dedent(method_src),
                ))

            # ── Meta ─────────────────────────────────────────────────────────
            elif isinstance(item, ast.ClassDef) and item.name == "Meta":
                for meta_item in item.body:
                    if isinstance(meta_item, ast.Assign) and isinstance(meta_item.targets[0], ast.Name):
                        k = meta_item.targets[0].id
                        meta_options[k] = ast.unparse(meta_item.value)

            elif not isinstance(item, ast.Expr):  # Expr = docstring, déjà capturée
                stmt_src = "".join(src_lines[item.lineno - 1:item.end_lineno])
                extra_stmts.append((item.lineno, textwrap.dedent(stmt_src).rstrip()))

        docstring = ast.get_docstring(node, clean=False)
        first_body = node.body[0] if node.body else None
        class_first_body_line = first_body.lineno if first_body else node.lineno + 1
        class_indent = " " * first_body.col_offset if first_body and first_body.col_offset else "    "

        models.append(ModelDef(
            name=node.name, bases=bases, fields=fields, methods=methods,
            meta_options=meta_options, source_file=py_file, raw_class_src=raw_src,
            docstring=docstring, line_start=node.lineno,
            class_indent=class_indent, class_first_body_line=class_first_body_line,
            other_attributes=other_attributes, other_attribute_spans=other_attribute_spans,
            extra_stmts=extra_stmts,
        ))
    return models


# ── Génération de code Python ────────────────────────────────────────────────

_FIELD_TYPE_PARAMS: dict[str, list[str]] = {
    "CharField":        ["max_length"],
    "DecimalField":     ["max_digits", "decimal_places"],
    "FileField":        ["upload_to"],
    "ImageField":       ["upload_to"],
    "FilePathField":    ["path"],
    "ForeignKey":       [],    # géré séparément
    "OneToOneField":    [],
    "ManyToManyField":  [],
}


def _generate_field_code(f: FieldDef) -> str:
    parts: list[str] = []
    if f.field_type in RELATION_TYPES:
        target = f'"{f.related_model}"' if f.related_model else '"self"'
        if f.field_type == "ManyToManyField":
            parts.append(target)
        else:
            parts.append(target)
            parts.append(f"on_delete=models.{f.on_delete}")
    for k, v in f.kwargs.items():
        if isinstance(v, str) and not v.lstrip("-").isdigit():
            parts.append(f'{k}="{v}"')
        else:
            parts.append(f"{k}={v}")
    return f"    {f.name} = models.{f.field_type}({', '.join(parts)})"


def _generate_model_code(m: ModelDef) -> str:
    """Aperçu seulement (panneau de droite) — l'écriture réelle sur disque
    passe par _write_model_to_file (patch chirurgical champ par champ)."""
    lines: list[str] = []
    bases_str = ", ".join(m.bases) or "models.Model"
    lines.append(f"class {m.name}({bases_str}):")
    if m.docstring:
        lines.append(f'    """{m.docstring}"""')
    if not m.fields and not m.methods and not m.meta_options:
        lines.append("    pass")
        return "\n".join(lines)
    for f in m.fields:
        lines.append(_generate_field_code(f))
    if m.meta_options:
        lines.append("")
        lines.append("    class Meta:")
        for k, v in m.meta_options.items():
            lines.append(f"        {k} = {v}")
    for mth in m.methods:
        lines.append("")
        params_str = ", ".join(mth.params) if mth.params else "self"
        if mth.representable:
            lines.append(f"    def {mth.name}({params_str}):")
            lines.append("        pass  # TODO")
        else:
            # Conservation du corps brut
            for raw_line in mth.raw_source.splitlines():
                lines.append(raw_line)
    return "\n".join(lines)


def _write_model_to_file(model: ModelDef) -> None:
    """Écrit chirurgicalement, champ par champ, ce qui a réellement changé
    dans ce modèle — plus de reconstruction de la classe entière. Comparé à
    l'état actuellement sur disque : un champ ajouté/modifié est
    (ré)écrit sur sa propre ligne, un champ supprimé de l'éditeur est retiré,
    tout champ inchangé n'est jamais touché. Meta est réécrite en bloc
    seulement si son contenu a changé. Les méthodes (édition via
    _open_method_logic_editor) et tout le reste de la classe (docstring,
    commentaires, décorateurs, attributs non gérés) ne sont jamais concernés
    par cette fonction."""
    on_disk_models = _parse_models_from_file(model.source_file)
    on_disk = next(
        (m for m in on_disk_models if m.name == model.name and m.line_start == model.line_start),
        None,
    ) or next((m for m in on_disk_models if m.name == model.name), None)
    on_disk_fields = {f.name: f for f in (on_disk.fields if on_disk else [])}

    attr_lines: dict[str, str | None] = {}
    wanted_names = set()
    for f in model.fields:
        wanted_names.add(f.name)
        new_line = _generate_field_code(f) + "\n"
        old = on_disk_fields.get(f.name)
        old_line = (_generate_field_code(old) + "\n") if old else None
        if new_line != old_line:
            attr_lines[f.name] = new_line
    for name in on_disk_fields:
        if name not in wanted_names:
            attr_lines[name] = None

    if attr_lines:
        write_simple_attrs(
            model.source_file, model.name, model.line_start,
            model.class_first_body_line, attr_lines,
        )

    old_meta = on_disk.meta_options if on_disk else {}
    if model.meta_options != old_meta:
        if model.meta_options:
            indent = model.class_indent or "    "
            meta_lines = [f"{indent}class Meta:\n"]
            for k, v in model.meta_options.items():
                meta_lines.append(f"{indent}    {k} = {v}\n")
            new_block = "".join(meta_lines)
        else:
            new_block = None
        write_nested_class_block(model.source_file, model.name, model.line_start, "Meta", new_block)

    old_doc = on_disk.docstring if on_disk else None
    if model.docstring != old_doc:
        write_class_docstring(model.source_file, model.name, model.line_start, model.class_indent, model.docstring)

    # ── Autres attributs (assignations de classe simples non reconnues) ──────
    old_other = on_disk.other_attributes if on_disk else {}
    other_changes: dict[str, str | None] = {}
    for name, value in model.other_attributes.items():
        if old_other.get(name) != value:
            other_changes[name] = value
    for name in old_other:
        if name not in model.other_attributes:
            other_changes[name] = None
    if other_changes:
        write_other_attributes(
            model.source_file, model.name, model.line_start,
            model.class_first_body_line, model.class_indent, other_changes,
        )

    # ── Éléments atypiques (patch ligne par ligne) ───────────────────────────
    on_disk_extra = {lineno: src for lineno, src in (on_disk.extra_stmts if on_disk else [])}
    new_extra = {lineno: src for lineno, src in model.extra_stmts}
    if on_disk_extra != new_extra:
        src_text = model.source_file.read_text(encoding="utf-8", errors="replace")
        lines = src_text.splitlines(keepends=True)
        indent = model.class_indent or "    "
        # Trier par lineno décroissant pour patcher sans décaler les indices
        for lineno, old_src in sorted(on_disk_extra.items(), reverse=True):
            new_src = new_extra.get(lineno)
            sl = lineno - 1
            # Calculer le nombre de lignes d'origine
            orig_lines = old_src.count("\n") + 1
            el = sl + orig_lines
            if new_src is None:
                # Suppression
                del lines[sl:el]
            elif new_src != old_src:
                # Remplacement (réindenter avec l'indent de la classe)
                reindented = "\n".join(indent + ln for ln in new_src.splitlines()) + "\n"
                lines[sl:el] = [reindented]
        updated = "".join(lines)
        ast.parse(updated)
        backup = model.source_file.with_suffix(model.source_file.suffix + ".bak")
        backup.write_text(src_text, encoding="utf-8")
        model.source_file.write_text(updated, encoding="utf-8")


def _ensure_import_line(src: str, import_line: str, marker: str) -> str:
    """Ajoute `import_line` en tête de fichier si aucune ligne d'import du
    fichier ne contient déjà `marker` (même patron que
    django_view_analyzer._ensure_import_line — dupliqué ici volontairement,
    chaque module d'analyse/écriture restant autonome)."""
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


def append_new_model(target_file: Path, name: str, base: str = "models.Model") -> None:
    """Ajoute un nouveau modèle Django (classe minimale, prête à être
    enrichie no-code via ＋ Ajouter un champ / ＋ Ajouter une méthode une fois
    le fichier rouvert) à la fin de `target_file` (créé s'il n'existe pas),
    avec `from django.db import models` ajouté si absent. Backup .bak +
    ast.parse() de vérification, même patron qu'append_new_view
    (django_view_analyzer.py)."""
    if not name.isidentifier():
        raise ValueError(tf("widgets/django_models_dialog.py:r:460:25", name))
    src = target_file.read_text(encoding="utf-8", errors="replace") if target_file.is_file() else ""
    src = _ensure_import_line(src, "from django.db import models", "django.db import models")
    code = f"class {name}({base}):\n    pass\n"

    sep = "\n\n" if src and not src.endswith("\n\n") else ("\n" if src and not src.endswith("\n") else "")
    updated = src + sep + code

    ast.parse(updated)  # filet de sécurité
    if target_file.is_file():
        backup = target_file.with_suffix(target_file.suffix + ".bak")
        backup.write_text(src, encoding="utf-8")
    else:
        target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text(updated, encoding="utf-8")


def _model_table_columns(model: ModelDef) -> list[FieldDef | SimpleNamespace]:
    """Colonnes de la représentation « table » d'un modèle : un pseudo-champ
    'id' implicite en tête si le modèle n'a pas de clé primaire explicite
    (comme le fait Django), suivi des champs réels dans leur ordre."""
    has_explicit_pk = any(
        str(f.kwargs.get("primary_key", "")).strip() in ("True", "true") for f in model.fields
    ) or any(f.name == "id" for f in model.fields)
    columns: list[FieldDef | SimpleNamespace] = []
    if not has_explicit_pk:
        columns.append(SimpleNamespace(name="id", field_type="AutoField"))
    columns.extend(model.fields)
    return columns or [SimpleNamespace(name="id", field_type="AutoField")]


# ── Dialogue principal ───────────────────────────────────────────────────────

def open_and_select_model(parent, project_root, log, model_name: str, app_hint: str | None = None):
    """Ouvre DjangoModelsDialog et pré-sélectionne directement `model_name`
    — point d'entrée de navigation croisée pour les constructeurs (Vues,
    Admin, Logique...) qui ne connaissent le modèle lié que par son nom,
    sans ModelDef résolu. `app_hint` (nom du dossier d'app Django, ex.
    `source_file.parent.name`) désambiguïse si plusieurs apps définissent
    un modèle du même nom. Si `model_name` n'existe pas dans le projet, le
    dialogue s'ouvre simplement sans rien présélectionner (jamais d'erreur
    ni de zone de texte de repli)."""
    from ..nav_router import reuse
    dlg, _fresh = reuse(("models", str(project_root)), lambda: DjangoModelsDialog(parent, project_root, log))

    def _do_select(d=dlg, name=model_name, hint=app_hint):
        d._select_model_by_name(name, hint)
        return False  # ne jamais redemander l'appel : GLib.SOURCE_REMOVE, quel
        # que soit le résultat (True/False) de _select_model_by_name — l'ancien
        # code faisait `... or False`, qui renvoyait True (= rappeler sans fin)
        # dès que le modèle était trouvé, provoquant une boucle idle infinie et
        # un gel/bug de l'UI à chaque ouverture d'un modèle depuis un autre
        # constructeur (Vues, Admin, Logique, Migrations).

    GLib.idle_add(_do_select)
    dlg.present()
    return dlg


class DjangoModelsDialog(Gtk.Window):
    """Constructeur No-Code de modèles Django.

    Suit exactement le même pattern que DjangoFormsDialog et
    DjangoViewsBuilderDialog (alignement front-end demandé) :
      • Panneau gauche  → fichiers → modèles (bouton par modèle + bouton
        🗂 à côté, pour voir la structure de la table — 10 lignes vides,
        aucune valeur — sans avoir à ouvrir l'édition complète)
      • Panneau droit   → éditeur du modèle sélectionné (sections encadrées :
        docstring, héritage, champs, méthodes, Meta, autres attributs,
        éléments atypiques) + ⬆/⬇/✕/🗂 sur le modèle actif
      • Bas             → bouton Enregistrer
    """

    def __init__(self, parent, project_root: Path | None, log_callback=None,
                 ai_engine=None):
        super().__init__()
        self.set_default_size(1020, 800)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/django_models_dialog.py:r:539:37"))

        self.log = log_callback or global_log
        self.project_root = project_root
        self.ai_engine = ai_engine

        # §asynchrone (24/10/2026) : la découverte (rglob + lecture + AST de CHAQUE .py du projet)
        # ne gèle plus l'ouverture — la fenêtre s'affiche aussitôt, l'UI se construit une fois le
        # scan terminé (voir _on_scanned).
        self._model_files: list[Path] = []
        # {source_file_str: [ModelDef]}
        self._models_by_file: dict[str, list[ModelDef]] = {}
        self._active_model: ModelDef | None = None
        self._ctx = None  # contexte d'édition du modèle actuellement sélectionné
        self._model_rows: dict[str, Gtk.Button] = {}  # nom de modèle → bouton (liste gauche)

        # ── Layout racine ────────────────────────────────────────────────────
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        self.status_label = Gtk.Label(xalign=0)
        self.status_label.set_margin_start(12)
        self.status_label.set_margin_end(12)
        self.status_label.set_margin_top(10)
        self.status_label.set_margin_bottom(4)
        self.status_label.set_label(t("widgets/django_models_dialog.py:r:564:36"))
        root.append(self.status_label)


        def _scan():
            files = _find_model_files(project_root) if project_root else []
            return files, {str(f): _parse_models_from_file(f) for f in files}

        def _on_scanned(result):
            self._model_files, self._models_by_file = result
            self._refresh_status_label()
            self._build_ui(root, project_root)

        def _on_scan_error(exc):
            self.status_label.set_label(f"❌ {type(exc).__name__} — {exc}")
            self.log(tf("widgets/django_models_dialog.py:r:579:21", type(exc).__name__, exc))

        run_async(_scan, on_done=_on_scanned, on_error=_on_scan_error, log=self.log)

    def _build_ui(self, root, project_root):
        if not project_root or not self._model_files:
            msg = (
                t("widgets/django_models_dialog.py:v:586:16") if not project_root
                else t("widgets/django_models_dialog.py:v:587:21")
            )
            lbl = Gtk.Label(label=msg, xalign=0)
            lbl.set_margin_start(12)
            root.append(lbl)
            if project_root:
                btn_new = Gtk.Button( icon_name="list-add-symbolic")
                btn_new.set_tooltip_text(t("widgets/django_models_dialog.py:580:42"))
                btn_new.add_css_class("suggested-action")
                btn_new.set_margin_start(12)
                btn_new.set_halign(Gtk.Align.START)
                btn_new.connect("clicked", lambda *_: self._open_new_model_form())
                root.append(btn_new)
            return

        # ── Paned gauche/droite ─────────────────────────────────────────────
        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        from .responsive import adaptive_paned; adaptive_paned(paned)  # empilé en portrait
        paned.set_hexpand(True)
        paned.set_vexpand(True)
        root.append(paned)

        # ── Panneau gauche : fichiers → modèles ──────────────────────────────
        left_scroll = Gtk.ScrolledWindow()
        left_scroll.set_size_request(340, -1)
        left_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(left_box, 10)
        left_scroll.set_child(left_box)
        paned.set_start_child(left_scroll)
        paned.set_position(340)
        paned.set_shrink_start_child(False)
        self._left_box = left_box

        left_box.append(Gtk.Label(
            label=t("widgets/django_models_dialog.py:606:19"),
            xalign=0,
            css_classes=["control-section-title"],
        ))

        self._fill_left(left_box, project_root)

        # ── Panneau droit : édition du modèle sélectionné ────────────────────
        right_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        paned.set_end_child(right_box)

        header_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        header_row.set_margin_start(12)
        header_row.set_margin_top(10)
        header_row.set_margin_bottom(6)
        self._model_header = Gtk.Label(
            label="←",
            xalign=0,
            css_classes=["control-section-title"],
        )
        header_row.append(self._model_header)

        self._model_name_entry = Gtk.Entry()
        self._model_name_entry.set_sensitive(False)
        self._model_name_entry.set_hexpand(True)
        self._model_name_entry.set_placeholder_text(t("widgets/django_models_dialog.py:634:53"))
        header_row.append(self._model_name_entry)

        self._model_rel_label = Gtk.Label(label="", xalign=0, css_classes=["dim-label"])
        header_row.append(self._model_rel_label)

        self._btn_rename = icon_button("rename")
        self._btn_rename.set_sensitive(False)
        self._btn_rename.connect("clicked", lambda *_: self._rename_active_model())
        header_row.append(self._btn_rename)

        self._btn_table = icon_button(
            "view_table",
            tooltip_override=t("widgets/django_models_dialog.py:g:647:29"))
        self._btn_table.set_sensitive(False)
        self._btn_table.connect(
            "clicked", lambda *_: self._active_model and self._open_model_table(self._active_model))
        header_row.append(self._btn_table)

        self._btn_up = Gtk.Button(icon_name="go-up-symbolic")
        self._btn_up.set_tooltip_text(t("widgets/django_models_dialog.py:654:39"))
        self._btn_up.set_sensitive(False)
        self._btn_up.connect(
            "clicked", lambda *_: self._active_model and self._move_model(self._active_model, -1))
        header_row.append(self._btn_up)

        self._btn_down = Gtk.Button(icon_name="go-down-symbolic")
        self._btn_down.set_tooltip_text(t("widgets/django_models_dialog.py:661:41"))
        self._btn_down.set_sensitive(False)
        self._btn_down.connect(
            "clicked", lambda *_: self._active_model and self._move_model(self._active_model, 1))
        header_row.append(self._btn_down)

        self._btn_delete = Gtk.Button(icon_name="user-trash-symbolic")
        self._btn_delete.set_tooltip_text(t("widgets/django_models_dialog.py:668:43"))
        self._btn_delete.add_css_class("btn-delete")
        self._btn_delete.set_sensitive(False)
        self._btn_delete.connect(
            "clicked", lambda *_: self._active_model and self._confirm_delete_model(self._active_model))
        header_row.append(self._btn_delete)

        # ── Admin/Migrations (§ « gérer le concept Modèle à 100% ») ────────
        # Jusqu'ici ce constructeur ignorait totalement si le modèle actif
        # était enregistré dans l'admin ou reflété dans une migration —
        # aucune info, aucun lien. Statut recalculé à chaque sélection
        # (_select_model ci-dessus, voir _refresh_admin_migration_status)
        # via un scan LÉGER (une seule app, jamais tout le projet comme le
        # ferait DjangoAdminBuilderDialog à l'ouverture).
        self._btn_admin = Gtk.Button(icon_name="preferences-system-symbolic")
        self._btn_admin.set_tooltip_text(t("widgets/django_models_dialog.py:683:42"))
        self._btn_admin.set_sensitive(False)
        self._btn_admin.connect(
            "clicked", lambda *_: self._active_model and self._open_admin_for_model(self._active_model))
        header_row.append(self._btn_admin)

        self._btn_migrations = Gtk.Button(icon_name="media-playlist-consecutive-symbolic")
        self._btn_migrations.set_tooltip_text(t("widgets/django_models_dialog.py:690:47"))
        self._btn_migrations.set_sensitive(False)
        self._btn_migrations.connect(
            "clicked", lambda *_: self._active_model and self._open_migrations_for_model(self._active_model))
        header_row.append(self._btn_migrations)

        right_box.append(header_row)

        right_scroll = Gtk.ScrolledWindow()
        right_scroll.set_vexpand(True)
        right_box.append(right_scroll)

        self._editor_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(self._editor_box, 10)
        right_scroll.set_child(self._editor_box)

        # ── Barre d'enregistrement ───────────────────────────────────────────
        sep = Gtk.Separator()
        sep.set_margin_top(4); sep.set_margin_bottom(4)
        right_box.append(sep)

        save_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(save_box, 10)

        btn_row = Gtk.Box(spacing=8)
        self._btn_save = icon_button("save_to_file", suggested=True)
        self._btn_save.set_sensitive(False)
        self._btn_save.connect("clicked", lambda *_: self._ctx and self._on_save(self._ctx))
        btn_row.append(self._btn_save)
        save_box.append(btn_row)

        self._status_line = Gtk.Label(label="", xalign=0)
        save_box.append(self._status_line)
        right_box.append(save_box)

    @chunked()
    def _fill_left(self, left_box, project_root):
        """Blocs fichier du panneau gauche, tracés par tranches (voir async_utils.chunked)."""
        for py_file in self._model_files:
            rel = py_file.relative_to(project_root)
            models_in_file = self._models_by_file.get(str(py_file), [])
            self._build_file_block(left_box, py_file, rel, models_in_file)
            yield

    # ── Bandeau d'état ───────────────────────────────────────────────────
    def _refresh_status_label(self):
        if not self.project_root:
            self.status_label.set_label(t("widgets/django_models_dialog.py:728:41"))
            return
        n_files = len(self._model_files)
        n_models = sum(len(v) for v in self._models_by_file.values())
        self.status_label.set_label(
            tf("widgets/django_models_dialog.py:g:733:12", self.project_root.name, n_files, n_models)
        )

    # ── Bloc fichier (panneau gauche) : un modèle = une ligne [nom | 🗂] ──
    def _build_file_block(self, container: Gtk.Box, py_file: Path, rel: Path, models: list[ModelDef]):
        frame = Gtk.Frame()
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(outer, 6)
        frame.set_child(outer)
        container.append(frame)

        file_lbl = Gtk.Label(label=f"📄 {rel}", xalign=0)
        file_lbl.add_css_class("dim-label")
        file_lbl.set_hexpand(True)
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        header.append(file_lbl)
        btn_add = Gtk.Button(icon_name="list-add-symbolic")
        btn_add.set_tooltip_text(t("widgets/django_models_dialog.py:751:34"))
        btn_add.connect("clicked", lambda _, f=py_file: self._open_new_model_form(preselect_file=f))
        header.append(btn_add)
        outer.append(header)

        if not models:
            outer.append(Gtk.Label(label=t("widgets/django_models_dialog.py:757:42"), xalign=0))
            return

        for model in models:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)

            btn = Gtk.Button()
            btn.set_child(Gtk.Label(label=model.name, xalign=0, ellipsize=3))   # 3 = coupé en fin (« … ») si trop long
            btn.set_tooltip_text(model.name)
            btn.set_hexpand(True)
            btn.add_css_class("ctrl-btn")
            btn.connect("clicked", lambda _, m=model: self._select_model(m))
            row.append(btn)

            btn_table = Gtk.Button(icon_name="view-list-symbolic")
            btn_table.set_tooltip_text(t("widgets/django_models_dialog.py:771:40"))
            btn_table.connect("clicked", lambda _, m=model: self._open_model_table(m))
            row.append(btn_table)

            outer.append(row)
            self._model_rows[model.name] = btn

    # ── Sélection d'un modèle ──────────────────────────────────────────────
    def _select_model_by_name(self, name: str, app_hint: str | None = None) -> bool:
        """Sélectionne le modèle `name` sans disposer d'un ModelDef résolu —
        point d'entrée pour la navigation croisée depuis les constructeurs
        qui ne connaissent le modèle lié que par son nom (Vues, Admin,
        Logique...). `app_hint` (nom de dossier d'app Django) désambiguïse
        si plusieurs apps définissent un modèle du même nom ; sinon on
        prend le premier trouvé. Retourne False si aucun modèle `name`
        n'existe dans le projet (le bouton ne doit alors rien casser)."""
        candidates = [
            m for models in self._models_by_file.values() for m in models
            if m.name == name
        ]
        if not candidates:
            return False
        if app_hint:
            for m in candidates:
                if m.source_file.parent.name == app_hint:
                    self._select_model(m)
                    return True
        self._select_model(candidates[0])
        return True

    def _select_model(self, model: ModelDef):
        """Sélectionne un modèle et construit son éditeur dans le panneau
        droit. Aussi le point d'entrée pour la navigation croisée depuis
        d'autres éditeurs (ex. DjangoFormsDialog._on_goto_model) : si le
        ModelDef fourni vient d'un autre parsing du même fichier, on
        retombe sur l'instance canonique de CE dialogue par nom."""
        canonical = model
        for candidates in self._models_by_file.values():
            for m in candidates:
                if m.name == model.name and m.source_file == model.source_file:
                    canonical = m
                    break
        model = canonical

        self._active_model = model
        rel = model.source_file.relative_to(self.project_root)
        self._model_header.set_label("🏛")
        self._model_name_entry.set_sensitive(True)
        self._model_name_entry.set_text(model.name)
        self._model_rel_label.set_label(str(rel))
        self._btn_rename.set_sensitive(True)
        self._btn_table.set_sensitive(True)
        self._btn_up.set_sensitive(True)
        self._btn_down.set_sensitive(True)
        self._btn_delete.set_sensitive(True)
        self._btn_save.set_sensitive(True)
        self._btn_admin.set_sensitive(True)
        self._btn_migrations.set_sensitive(True)
        self._refresh_admin_status(model)

        while True:
            child = self._editor_box.get_first_child()
            if child is None:
                break
            self._editor_box.remove(child)

        ctx = SimpleNamespace(model=model, editor_box=self._editor_box)
        self._ctx = ctx
        self._build_docstring_section(ctx, model)
        self._build_inheritance_section(ctx, model)
        self._build_fields_section(ctx, model)
        self._build_methods_section(ctx, model)
        self._build_meta_section(ctx, model)
        self._build_other_attrs_section(ctx, model)
        self._build_extra_section(ctx, model)
        ctx.status_line = self._status_line
        self._update_preview(ctx)

        row_btn = self._model_rows.get(model.name)
        if row_btn is not None:
            row_btn.grab_focus()

    def _refresh_admin_status(self, model: ModelDef):
        """Statut d'enregistrement admin du modèle actif (§ « gérer le
        concept Modèle à 100% ») — scan LÉGER limité à l'app du modèle
        (jamais tout le projet, contrairement à DjangoAdminBuilderDialog à
        l'ouverture), refait à chaque sélection car un autre constructeur
        peut avoir changé l'admin entre-temps."""
        from .django_admin_analyzer import find_admin_files, analyze_admin_file
        registered = False
        try:
            for f in find_admin_files(model.source_file.parent):
                admins, _inlines = analyze_admin_file(f)
                if any(a.model == model.name for a in admins):
                    registered = True
                    break
        except Exception:
            registered = False
        self._btn_admin.set_tooltip_text(
            (t("widgets/django_models_dialog.py:g:870:13") if registered
             else t("widgets/django_models_dialog.py:g:871:18")))

    def _open_admin_for_model(self, model: ModelDef):
        from .django_admin_builder_dialog import open_and_select_app
        open_and_select_app(self.get_root(), self.project_root, self.log, model.source_file.parent.name)

    def _open_migrations_for_model(self, model: ModelDef):
        from .django_migrations_dialog import open_and_select_migrations_for_model
        open_and_select_migrations_for_model(
            self.get_root(), self.project_root, self.log,
            model.source_file.parent.name, model.name)

    # ── Réordonnancement / suppression d'un modèle entier (⬆/⬇/✕) ───────
    def _move_model(self, model: ModelDef, direction: int):
        siblings = sorted(
            self._models_by_file.get(str(model.source_file), []),
            key=lambda m: m.line_start,
        )
        try:
            i = next(k for k, m in enumerate(siblings) if m.name == model.name and m.line_start == model.line_start)
        except StopIteration:
            return
        j = i + direction
        if j < 0 or j >= len(siblings):
            return
        neighbor = siblings[j]
        try:
            swap_top_level_defs(model.source_file, model.name, neighbor.name, model.line_start, neighbor.line_start)
        except Exception as exc:
            self._status_line.set_label(tf("widgets/django_models_dialog.py:900:42", type(exc).__name__, exc))
            return
        self.log(tf("widgets/django_models_dialog.py:r:922:17", model.name, neighbor.name, model.source_file.relative_to(self.project_root)))
        self._reopen()

    def _confirm_delete_model(self, model: ModelDef):
        dlg = Adw.MessageDialog(
            transient_for=self, heading=tf("widgets/django_models_dialog.py:907:42", model.name),
            body=t("widgets/django_models_dialog.py:908:18"),
        )
        dlg.add_response("cancel", t("widgets/django_models_dialog.py:g:909:35"))
        dlg.add_response("delete", t("widgets/django_models_dialog.py:g:911:35"))
        dlg.set_response_appearance("delete", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")

        def _on_resp(d, resp):
            if resp == "delete":
                try:
                    delete_top_level_def(model.source_file, model.name, model.line_start)
                except Exception as exc:
                    self._status_line.set_label(tf("widgets/django_models_dialog.py:920:50", type(exc).__name__, exc))
                    d.close()
                    return
                self.log(tf("widgets/django_models_dialog.py:r:943:25", model.name, model.source_file.relative_to(self.project_root)))
                d.close()
                self._reopen()
            else:
                d.close()

        dlg.connect("response", _on_resp)
        dlg.present()

    def _rename_active_model(self):
        model = self._active_model
        if model is None:
            return
        new_name = self._model_name_entry.get_text().strip()
        old_name = model.name
        if not new_name or new_name == old_name:
            return
        try:
            rename_top_level_def(model.source_file, old_name, new_name, model.line_start)
        except Exception as exc:
            self._status_line.set_label(tf("widgets/django_models_dialog.py:943:42", type(exc).__name__, exc))
            return
        self.log(tf("widgets/django_models_dialog.py:r:965:17", old_name, new_name, model.source_file.relative_to(self.project_root)))
        model.name = new_name
        self._reopen()

    # ── Bouton 🗂 Table : représentation du modèle en table réelle ───────
    def _open_model_table(self, model: ModelDef):
        """Ouvre le modèle sous forme de table réellement représentée
        (en-têtes = colonnes/champs réels du modèle, y compris l'« id »
        implicite si aucune clé primaire n'est déclarée) avec dix lignes
        vides — aucune valeur, fictive ou non : uniquement la structure."""
        columns = _model_table_columns(model)

        win = Gtk.Window()
        win.set_default_size(min(220 + 150 * len(columns), 1100), 480)
        win.set_transient_for(self)
        win.set_modal(False)
        enable_window_controls(win, f"🗂 Table — {model.name}")

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        win.set_child(outer)

        outer.append(Gtk.Label(
            label=tf("widgets/django_models_dialog.py:g:969:18", model.name, len(columns)),
            xalign=0, wrap=True, css_classes=["dim-label"],
        ))

        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        scroll.set_hexpand(True)
        grid = Gtk.Grid(row_spacing=1, column_spacing=1)
        grid.add_css_class("card")
        scroll.set_child(grid)
        outer.append(scroll)

        # ── En-tête : une colonne par champ réel du modèle ───────────────
        for c, col in enumerate(columns):
            head = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
            head.add_css_class("frame")
            set_margins(head, 6)
            head.append(Gtk.Label(label=col.name, xalign=0, css_classes=["heading"]))
            head.append(Gtk.Label(label=col.field_type, xalign=0, css_classes=["dim-label", "caption"]))
            head.set_size_request(120, -1)
            grid.attach(head, c, 0, 1, 1)

        # ── 10 lignes vides — aucune valeur (ni réelle, ni fictive) ───────
        for r in range(1, 11):
            for c in range(len(columns)):
                cell = Gtk.Entry()
                cell.set_editable(False)
                cell.set_hexpand(True)
                cell.add_css_class("flat")
                grid.attach(cell, c, r, 1, 1)

        win.present()

    def _reopen(self):
        """Reconstruit entièrement le dialogue après un changement structurel
        (ajout/suppression/réordonnancement/logique de méthode) — même
        patron que _open_new_model_form : plus simple et plus sûr qu'un
        rescan partiel de toute la structure interne. Si un modèle était
        sélectionné, retente sa sélection après reconstruction."""
        parent = self.get_transient_for()
        project_root, log_cb, ai_engine = self.project_root, self.log, self.ai_engine
        active_name = self._active_model.name if self._active_model else None
        self.destroy()
        dlg = DjangoModelsDialog(parent, project_root, log_callback=log_cb, ai_engine=ai_engine)
        dlg.present()
        if active_name:
            def _reselect(name=active_name, d=dlg):
                for candidates in d._models_by_file.values():
                    for m in candidates:
                        if m.name == name:
                            d._select_model(m)
                            return False
                return False
            GLib.idle_add(_reselect)

    # ── Création d'un nouveau modèle ─────────────────────────────────────
    def _open_new_model_form(self, preselect_file: Path | None = None):
        if not self.project_root:
            return
        file_choices: list[Path] = list(self._model_files)
        for app in find_local_apps(self.project_root):
            candidate = default_module_file(app["path"], "models")  # models.py OU dernière partie de models/ (package)
            if candidate not in file_choices:
                file_choices.append(candidate)
        file_choices = sorted(set(file_choices))
        if not file_choices:
            file_choices = [self.project_root / "models.py"]

        dlg = Gtk.Window()
        dlg.set_title(t("widgets/django_models_dialog.py:1039:23"))
        dlg.set_default_size(440, 240)
        dlg.set_transient_for(self)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        dlg.set_child(outer)

        grid = Gtk.Grid(row_spacing=6, column_spacing=8)
        outer.append(grid)
        r = 0

        name_entry = Gtk.Entry(placeholder_text=t("widgets/django_models_dialog.py:1050:49"))
        grid.attach(Gtk.Label(label=t("widgets/django_models_dialog.py:1051:37"), xalign=0), 0, r, 1, 1)
        grid.attach(name_entry, 1, r, 1, 1); r += 1

        file_rel = [str(f.relative_to(self.project_root)) for f in file_choices]
        file_dd = Gtk.DropDown.new_from_strings(file_rel)
        if preselect_file in file_choices:
            file_dd.set_selected(file_choices.index(preselect_file))
        grid.attach(Gtk.Label(label=t("widgets/django_models_dialog.py:1058:37"), xalign=0), 0, r, 1, 1)
        grid.attach(file_dd, 1, r, 1, 1); r += 1

        base_entry = Gtk.Entry(text=t("widgets/django_models_dialog.py:1061:37"))
        grid.attach(Gtk.Label(label=t("widgets/django_models_dialog.py:1062:37"), xalign=0), 0, r, 1, 1)
        grid.attach(base_entry, 1, r, 1, 1); r += 1

        for w in (name_entry, file_dd, base_entry):
            w.set_hexpand(True)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_create(*_):
            name = name_entry.get_text().strip()
            if not name:
                status_lbl.set_label(t("widgets/django_models_dialog.py:1074:38"))
                return
            idx = file_dd.get_selected()
            target = file_choices[idx] if 0 <= idx < len(file_choices) else file_choices[0]
            base = base_entry.get_text().strip() or "models.Model"

            # Écriture (parsing + réinsertion AST) sur un thread d'arrière-plan
            # (async_utils.run_async) : jamais de disque touché sur le thread GTK.
            def _work():
                append_new_model(target, name, base)

            def _on_done(_result):
                rel = target.relative_to(self.project_root)
                self.log(tf("widgets/django_models_dialog.py:r:1106:25", name, rel))
                dlg.close()
                self._reopen()

            def _on_error(exc):
                btn_create.set_sensitive(True)
                status_lbl.set_label(tf("widgets/django_models_dialog.py:1093:39", type(exc).__name__, exc))

            btn_create.set_sensitive(False)
            status_lbl.set_label(t("widgets/django_models_dialog.py:1096:34"))
            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_models_dialog.py:1102:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_create = Gtk.Button(icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/django_models_dialog.py:1105:37"))
        btn_create.add_css_class("suggested-action")
        btn_create.connect("clicked", _on_create)
        btn_row.append(btn_cancel)
        btn_row.append(btn_create)
        outer.append(btn_row)

        dlg.present()

    # ── Section Docstring ────────────────────────────────────────────────
    def _build_docstring_section(self, ctx, model: ModelDef):
        frame = Gtk.Frame(label=t("widgets/django_models_dialog.py:1116:33"))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)
        ctx.editor_box.append(frame)

        ctx.docstring_view = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD)
        ctx.docstring_view.get_buffer().set_text(model.docstring or "")
        ctx.docstring_view.get_buffer().connect("changed", lambda *_: self._update_preview(ctx))
        ctx.docstring_view.set_size_request(-1, 60)
        inner.append(ctx.docstring_view)

    # ── Section Héritage ─────────────────────────────────────────────────
    def _build_inheritance_section(self, ctx, model: ModelDef):
        frame = Gtk.Frame(label=t("widgets/django_models_dialog.py:1130:33"))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)
        ctx.editor_box.append(frame)

        row = Gtk.Box(spacing=8)
        row.append(Gtk.Label(label=t("widgets/django_models_dialog.py:1137:36"), xalign=0))
        ctx.bases_entry = Gtk.Entry(text=", ".join(model.bases))
        ctx.bases_entry.set_hexpand(True)
        ctx.bases_entry.set_placeholder_text(t("widgets/django_models_dialog.py:1140:46"))
        ctx.bases_entry.connect("changed", lambda *_: self._update_preview(ctx))
        row.append(ctx.bases_entry)
        inner.append(row)

    # ── Section Champs ───────────────────────────────────────────────────
    def _build_fields_section(self, ctx, model: ModelDef):
        frame = Gtk.Frame(label=tf("widgets/django_models_dialog.py:1147:34", len(model.fields)))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)
        ctx.editor_box.append(frame)

        ctx.field_rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        inner.append(ctx.field_rows_box)
        ctx.field_widgets: list[dict] = []

        for f in model.fields:
            self._add_field_row(ctx, f)

        btn_add = Gtk.Button( icon_name="list-add-symbolic")
        btn_add.set_tooltip_text(t("widgets/django_models_dialog.py:1161:34"))
        btn_add.connect("clicked", lambda *_: self._add_field_row(ctx))
        inner.append(btn_add)

    def _add_field_row(self, ctx, f: FieldDef | None = None):
        f = f or FieldDef(name="", field_type="CharField", kwargs={})
        row = Gtk.Box(spacing=6)

        name_entry = Gtk.Entry(text=f.name)
        name_entry.set_placeholder_text("nom_champ")
        name_entry.set_hexpand(True)
        name_entry.connect("changed", lambda *_: self._update_preview(ctx))
        row.append(name_entry)

        dd = Gtk.DropDown.new_from_strings(FIELD_TYPES)
        if f.field_type in FIELD_TYPES:
            dd.set_selected(FIELD_TYPES.index(f.field_type))
        dd.connect("notify::selected", lambda *_: self._update_preview(ctx))
        row.append(dd)

        ctx_box = Gtk.Box(spacing=4)
        row.append(ctx_box)

        ml_entry = Gtk.Entry(text=str(f.kwargs.get("max_length", "255")))
        ml_entry.set_placeholder_text("max_length")
        ml_entry.set_size_request(80, -1)
        ml_entry.set_visible(f.field_type not in RELATION_TYPES)
        ml_entry.connect("changed", lambda *_: self._update_preview(ctx))
        ctx_box.append(ml_entry)

        rel_entry = Gtk.Entry(text=f.related_model)
        rel_entry.set_placeholder_text(t("widgets/django_models_dialog.py:1192:40"))
        rel_entry.set_hexpand(True)
        rel_entry.set_visible(f.field_type in RELATION_TYPES)
        rel_entry.connect("changed", lambda *_: self._update_preview(ctx))
        ctx_box.append(rel_entry)

        od_dd = Gtk.DropDown.new_from_strings(ON_DELETE_CHOICES)
        od_dd.set_visible(f.field_type in RELATION_TYPES and f.field_type != "ManyToManyField")
        if f.on_delete in ON_DELETE_CHOICES:
            od_dd.set_selected(ON_DELETE_CHOICES.index(f.on_delete))
        od_dd.connect("notify::selected", lambda *_: self._update_preview(ctx))
        ctx_box.append(od_dd)

        null_sw = Gtk.CheckButton(label="null")
        null_sw.set_active(bool(f.kwargs.get("null", False)))
        null_sw.connect("toggled", lambda *_: self._update_preview(ctx))
        ctx_box.append(null_sw)

        blank_sw = Gtk.CheckButton(label="blank")
        blank_sw.set_active(bool(f.kwargs.get("blank", False)))
        blank_sw.connect("toggled", lambda *_: self._update_preview(ctx))
        ctx_box.append(blank_sw)

        def _on_type_change(*_):
            ft = FIELD_TYPES[dd.get_selected()]
            is_rel = ft in RELATION_TYPES
            ml_entry.set_visible(not is_rel)
            rel_entry.set_visible(is_rel)
            od_dd.set_visible(is_rel and ft != "ManyToManyField")
            self._update_preview(ctx)

        dd.connect("notify::selected", _on_type_change)

        w = {"row": None, "name": name_entry, "type_dd": dd,
             "ml": ml_entry, "rel": rel_entry, "od": od_dd,
             "null": null_sw, "blank": blank_sw}

        def _remove():
            ctx.field_widgets.remove(w)
            ctx.field_rows_box.remove(w["row"])
            self._update_preview(ctx)

        # build_node_row (§uniformisation 17/09/2026) : liste-carte,
        # seul 🗑 est fourni.
        wrapper = build_node_row("🏷", row, on_delete=_remove,
                                  delete_tooltip=t("widgets/django_models_dialog.py:r:1256:49"))
        w["row"] = wrapper

        ctx.field_widgets.append(w)
        ctx.field_rows_box.append(wrapper)

    # ── Section Méthodes ─────────────────────────────────────────────────
    def _build_methods_section(self, ctx, model: ModelDef):
        frame = Gtk.Frame(label=tf("widgets/django_models_dialog.py:1245:34", len(model.methods)))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)
        ctx.editor_box.append(frame)

        for mth in model.methods:
            exp = Gtk.Expander(label=f"🧬 {mth.name}({', '.join(mth.params)})")
            exp_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            set_margins(exp_inner, 8)
            exp.set_child(exp_inner)
            inner.append(exp)

            # §correctif « interfaces no-code unifiées, jamais de code »
            # (17/09/2026) : plus de bouton "Voir le code source" ouvrant
            # une fenêtre de code brut — carte structurelle directement
            # dans l'Expander (même composant que JS/C, widgets/nocode/
            # structure_card.py), toujours visible dès l'ouverture.
            try:
                nodes = get_method_body_nodes(model, mth.name)
            except Exception:
                nodes = None
            _acts = []
            _card = structure_card.build_function_card(
                mth.name, [p for p in mth.params if p != "self"],
                len(mth.raw_source.splitlines()), nodes=nodes)

            edit_btn = Gtk.Button( icon_name="applications-development-symbolic")
            edit_btn.set_tooltip_text(t("widgets/django_models_dialog.py:1273:39"))
            edit_btn.add_css_class("suggested-action")
            edit_btn.connect("clicked", lambda _, m=mth: self._open_method_logic_editor(model, m))
            _acts.append(edit_btn)

            explain_btn = Gtk.Button( icon_name="help-about-symbolic")
            explain_btn.set_tooltip_text(t("widgets/django_models_dialog.py:1279:42"))
            explain_btn.connect("clicked", lambda _, m=mth: open_explain_dialog(
                self, m.name, "model_method", m.raw_source, self.ai_engine, log=self.log))
            _acts.append(explain_btn)

            use_params = [(p, "") for p in mth.params if p != "self"]
            use_btn = Gtk.Button( icon_name="view-grid-symbolic")
            use_btn.set_tooltip_text(t("widgets/django_models_dialog.py:1286:38"))
            use_btn.connect("clicked", lambda _, m=mth, ps=use_params: use_and_copy(
                self, m.name, ps, self.log))
            _acts.append(use_btn)
            exp_inner.append(structure_card.attach_actions(_card, _acts))  # boutons dans la description, en liste verticale

        btn_add = Gtk.Button( icon_name="list-add-symbolic")
        btn_add.set_tooltip_text(t("widgets/django_models_dialog.py:1293:34"))
        btn_add.connect("clicked", lambda *_: self._on_add_method(ctx, model))
        inner.append(btn_add)

    def _open_method_logic_editor(self, model: ModelDef, mth: "MethodDef"):
        """Éditeur de logique imbriquée sur le CORPS RÉEL et EXISTANT de la
        méthode, via l'IR réversible partagée logic_ir.py (même mécanisme
        que DjangoAdminBuilderDialog/DjangoViewsBuilderDialog). Rien n'est
        remplacé par un squelette générique."""
        try:
            nodes = get_method_body_nodes(model, mth.name)
        except Exception as exc:
            self._status_line.set_label(tf("widgets/django_models_dialog.py:1305:42", model.name, mth.name, exc))
            return

        dlg = Gtk.Window()
        title = tf("widgets/django_models_dialog.py:1309:18", model.name, mth.name)
        dlg.set_title(title)
        dlg.set_default_size(880, 720)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, title)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        outer.append(Gtk.Label(
            label=t("widgets/django_models_dialog.py:1318:18"),
            xalign=0, wrap=True, css_classes=["dim-label"]))

        editor = LogicEditorWidget(
            nodes,
            on_open_dependency=lambda receive: open_dependency_picker(
                self, self.project_root,
                log_callback=self.log, ai_engine=self.ai_engine,
                include_project_sources=True,
                on_insert_code=receive,
            ),
        )
        editor.set_vexpand(True)
        outer.append(editor)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_save(*_):
            pending_imports = list(editor.pending_imports)

            # rewrite_method_body (parsing+réécriture AST) et ensure_imports_in_file
            # (E/S disque) sur un thread d'arrière-plan (async_utils.run_async) :
            # jamais de disque touché sur le thread GTK.
            def _work():
                rewrite_method_body(model, mth.name, editor.get_nodes())
                added = []
                imports_error = None
                if pending_imports:
                    try:
                        added = ensure_imports_in_file(model.source_file, pending_imports)
                    except Exception as exc:
                        imports_error = exc
                return added, imports_error

            def _on_done(result):
                added, imports_error = result
                rel = model.source_file.relative_to(self.project_root) if self.project_root else model.source_file
                self.log(tf("widgets/django_models_dialog.py:r:1375:25", model.name, mth.name, rel))
                if imports_error is not None:
                    self.log(tf("widgets/django_models_dialog.py:r:1377:29", type(imports_error).__name__, imports_error, ', '.join(pending_imports)))
                elif added:
                    self.log(tf("widgets/django_models_dialog.py:r:1380:29", rel, ', '.join(added)))
                editor.pending_imports.clear()
                dlg.close()
                self._reopen()

            def _on_error(exc):
                btn_save.set_sensitive(True)
                status_lbl.set_label(tf("widgets/django_models_dialog.py:1369:39", type(exc).__name__, exc))

            btn_save.set_sensitive(False)
            status_lbl.set_label(t("widgets/django_models_dialog.py:1372:34"))
            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_models_dialog.py:1378:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/django_models_dialog.py:1381:35"))
        btn_save.add_css_class("suggested-action")
        btn_save.connect("clicked", _on_save)
        btn_row.append(btn_cancel)
        btn_row.append(btn_save)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    def _on_add_method(self, ctx, model: ModelDef, *_):
        """Dialogue minimal pour nommer une nouvelle méthode."""
        dlg = Adw.MessageDialog(transient_for=self, heading=t("widgets/django_models_dialog.py:1393:61"))
        dlg.add_response("cancel", t("widgets/django_models_dialog.py:g:1391:35"))
        dlg.add_response("ok", t("widgets/django_models_dialog.py:g:1394:31"))
        dlg.set_default_response("ok")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        name_entry = Gtk.Entry(placeholder_text="nom_methode")
        box.append(Gtk.Label(label=t("widgets/django_models_dialog.py:1399:36"), xalign=0))
        box.append(name_entry)
        dlg.set_extra_child(box)

        def _on_resp(d, resp):
            if resp == "ok":
                n = name_entry.get_text().strip()
                if n:
                    model.methods.append(
                        MethodDef(name=n, params=["self"], representable=True, raw_source="")
                    )
                    self._reopen()
                    d.close()
                    return
            d.close()

        dlg.connect("response", _on_resp)
        dlg.present()

    # ── Section Meta ─────────────────────────────────────────────────────
    def _build_meta_section(self, ctx, model: ModelDef):
        frame = Gtk.Frame(label=t("widgets/django_models_dialog.py:1420:33"))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)
        ctx.editor_box.append(frame)

        ctx.meta_rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        inner.append(ctx.meta_rows_box)
        ctx.meta_widgets: list[dict] = []

        for k, v in model.meta_options.items():
            self._add_meta_row(ctx, k, v)

        btn_add = Gtk.Button( icon_name="list-add-symbolic")
        btn_add.set_tooltip_text(t("widgets/django_models_dialog.py:1434:34"))
        btn_add.connect("clicked", lambda *_: self._add_meta_row(ctx))
        inner.append(btn_add)

    def _add_meta_row(self, ctx, key: str = "", value: str = ""):
        row = Gtk.Box(spacing=6)
        key_entry = Gtk.Entry(text=key, placeholder_text="ordering")
        key_entry.set_size_request(160, -1)
        key_entry.connect("changed", lambda *_: self._update_preview(ctx))
        val_entry = Gtk.Entry(text=value, placeholder_text=t("widgets/django_models_dialog.py:1443:60"))
        val_entry.set_hexpand(True)
        val_entry.connect("changed", lambda *_: self._update_preview(ctx))
        row.append(key_entry)
        row.append(Gtk.Label(label="="))
        row.append(val_entry)

        w = {"row": None, "key": key_entry, "val": val_entry}

        def _remove():
            ctx.meta_widgets.remove(w)
            ctx.meta_rows_box.remove(w["row"])
            self._update_preview(ctx)

        wrapper = build_node_row("⚙️", row, on_delete=_remove)
        w["row"] = wrapper
        ctx.meta_widgets.append(w)
        ctx.meta_rows_box.append(wrapper)

    # ── Section Autres attributs ─────────────────────────────────────────
    def _build_other_attrs_section(self, ctx, model: ModelDef):
        if not model.other_attributes:
            ctx.other_attr_widgets: list[dict] = []
            return
        frame = Gtk.Frame(label=tf("widgets/django_models_dialog.py:1467:34", len(model.other_attributes)))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)
        inner.append(Gtk.Label(
            label=t("widgets/django_models_dialog.py:1472:18"),
            xalign=0, wrap=True, css_classes=["dim-label"],
        ))
        ctx.other_attr_rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        inner.append(ctx.other_attr_rows_box)
        ctx.other_attr_widgets = []
        for k, v in model.other_attributes.items():
            self._add_other_attr_row(ctx, k, v)
        ctx.editor_box.append(frame)

    def _add_other_attr_row(self, ctx, name: str, value: str):
        row = Gtk.Box(spacing=6)
        key_entry = Gtk.Entry(text=name, editable=False, hexpand=False)
        key_entry.set_size_request(160, -1)
        val_entry = Gtk.Entry(text=value)
        val_entry.set_hexpand(True)
        val_entry.connect("changed", lambda *_: self._update_preview(ctx))
        row.append(key_entry)
        row.append(Gtk.Label(label="="))
        row.append(val_entry)

        w = {"row": None, "name": name, "val": val_entry, "deleted": False}

        def _remove():
            w["deleted"] = True
            ctx.other_attr_rows_box.remove(w["row"])
            self._update_preview(ctx)

        wrapper = build_node_row("🔩", row, on_delete=_remove)
        w["row"] = wrapper
        ctx.other_attr_widgets.append(w)
        ctx.other_attr_rows_box.append(wrapper)

    def _read_other_attributes(self, ctx) -> dict:
        result = {}
        for w in getattr(ctx, "other_attr_widgets", []):
            if w["deleted"]:
                continue
            v = w["val"].get_text().strip()
            if v:
                result[w["name"]] = v
        return result

    # ── Section Éléments atypiques ────────────────────────────────────────
    def _build_extra_section(self, ctx, model: ModelDef):
        if not model.extra_stmts:
            ctx.extra_widgets: list[dict] = []
            return
        frame = Gtk.Frame(label=tf("widgets/django_models_dialog.py:1522:34", len(model.extra_stmts)))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)
        inner.append(Gtk.Label(
            label=t("widgets/django_models_dialog.py:1527:18"),
            xalign=0, wrap=True, css_classes=["dim-label"],
        ))
        ctx.extra_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        inner.append(ctx.extra_box)
        ctx.extra_widgets = []
        for lineno, src in model.extra_stmts:
            self._add_extra_row(ctx, lineno, src)
        ctx.editor_box.append(frame)

    def _add_extra_row(self, ctx, lineno: int, src: str):
        row_box, state = build_extra_stmt_row(
            self, lineno, src,
            on_change=lambda: self._update_preview(ctx),
            on_delete=lambda: self._remove_extra_row(ctx, state),
            open_dependency_picker=lambda receive: open_dependency_picker(
                self, self.project_root,
                log_callback=self.log, ai_engine=self.ai_engine,
                include_project_sources=True,
                on_insert_code=receive,
            ),
            log=self.log,
        )
        ctx.extra_widgets.append({"row": row_box, "state": state})
        ctx.extra_box.append(row_box)

    def _remove_extra_row(self, ctx, state):
        w = next((w for w in ctx.extra_widgets if w["state"] is state), None)
        if w is None:
            return
        ctx.extra_widgets.remove(w)
        ctx.extra_box.remove(w["row"])
        self._update_preview(ctx)

    def _read_extra_stmts(self, ctx) -> list:
        return [(w["state"]["lineno"], w["state"]["src"]) for w in ctx.extra_widgets]

    # ── Lecture des widgets → ModelDef ────────────────────────────────────
    def _read_model_from_widgets(self, ctx) -> ModelDef:
        m = ctx.model

        buf = ctx.docstring_view.get_buffer()
        doc_txt = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False).strip()
        m.docstring = doc_txt or None

        bases_txt = ctx.bases_entry.get_text().strip()
        m.bases = [b.strip() for b in bases_txt.split(",") if b.strip()] or ["models.Model"]

        m.fields = []
        for w in ctx.field_widgets:
            fname = w["name"].get_text().strip()
            if not fname:
                continue
            ft = FIELD_TYPES[w["type_dd"].get_selected()]
            kwargs: dict[str, Any] = {}
            if ft not in RELATION_TYPES:
                ml = w["ml"].get_text().strip()
                if ml:
                    try:
                        kwargs["max_length"] = int(ml)
                    except ValueError:
                        kwargs["max_length"] = ml
            if w["null"].get_active():
                kwargs["null"] = True
            if w["blank"].get_active():
                kwargs["blank"] = True
            related = w["rel"].get_text().strip() if ft in RELATION_TYPES else ""
            od_choices = ON_DELETE_CHOICES
            on_delete = od_choices[w["od"].get_selected()]
            m.fields.append(FieldDef(
                name=fname, field_type=ft, kwargs=kwargs,
                related_model=related, on_delete=on_delete,
            ))

        m.meta_options = {}
        for w in ctx.meta_widgets:
            k = w["key"].get_text().strip()
            v = w["val"].get_text().strip()
            if k:
                m.meta_options[k] = v

        m.other_attributes = self._read_other_attributes(ctx) if hasattr(ctx, "other_attr_widgets") else m.other_attributes
        m.extra_stmts = self._read_extra_stmts(ctx) if hasattr(ctx, "extra_widgets") else m.extra_stmts

        return m

    # ── Aperçu ───────────────────────────────────────────────────────────
    def _update_preview(self, ctx):
        pass  # aperçu du code généré retiré (déjà visualisable dans l'éditeur de blocs)

    # ── Enregistrement ───────────────────────────────────────────────────
    def _on_save(self, ctx, *_):
        m = self._read_model_from_widgets(ctx)
        try:
            _write_model_to_file(m)
            rel = m.source_file.relative_to(self.project_root)
            msg = tf("widgets/django_models_dialog.py:r:1639:18", m.name, rel)
            ctx.status_line.set_label(msg)
            self.log(msg)
            updated = _parse_models_from_file(m.source_file)
            self._models_by_file[str(m.source_file)] = updated
            for upd in updated:
                if upd.name == m.name:
                    ctx.model = upd
                    break
        except Exception as exc:
            err = tf("widgets/django_models_dialog.py:r:1649:18", type(exc).__name__, exc)
            ctx.status_line.set_label(err)
            self.log(err)
