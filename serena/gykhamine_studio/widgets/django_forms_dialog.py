"""Constructeur No-Code de formulaires Django — Serena
================================================================
Éditeur visuel des formulaires Django (Form et ModelForm) d'un projet ouvert.

Philosophie :
  • Un ModelForm est une projection éditable d'un modèle, pas un objet
    indépendant.
  • Chaque champ possède une provenance explicite :
        MODEL_GENERATED / EXPLICIT_FORM_FIELD / INHERITED / CUSTOM / UNKNOWN
  • Une modification du formulaire ne touche jamais silencieusement le modèle.
  • Une modification du modèle déclenche une réanalyse des ModelForms liés.
  • Les parties non représentables sont conservées intactes.

Architecture :
  MODEL  →  MODELFORM  →  FORM FIELDS  →  WIDGETS  →  VALIDATION  →  UI
"""
from __future__ import annotations
import ast
import re
import textwrap
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Any

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, GtkSource

from ..config import global_log, set_margins, enable_window_controls, apply_dark_source_scheme
from ..async_utils import run_async, chunked
from ..i18n import t, tf, t_const
from ..ui_icons import icon_button, set_icon_label
from .django_project_utils import (
    find_local_apps, apply_block, default_module_file,
    write_simple_attrs, write_nested_class_block, write_class_docstring,
    write_other_attributes, rename_top_level_def,
)
from .django_models_dialog import (
    _find_model_files, _parse_models_from_file, ModelDef, FieldDef, RELATION_TYPES,
    MethodDef,
)
from .django_admin_analyzer import get_method_body_nodes, rewrite_method_body
from .logic_editor_widget import LogicEditorWidget
from .nocode import structure_card
from .nocode.node_row import build_node_row
from .use_dialog import use_and_copy, open_explain_dialog
from ..graph_compiler import ensure_imports_in_file
from .universal_builder_dialog import open_dependency_picker
from .extra_stmts_editor import build_extra_stmt_row


# ── Table de correspondance model field → form field ─────────────────────────

MODEL_TO_FORM_FIELD: dict[str, tuple[str, str]] = {
    "CharField":                 ("CharField",               "TextInput"),
    "TextField":                 ("CharField",               "Textarea"),
    "EmailField":                ("EmailField",              "EmailInput"),
    "URLField":                  ("URLField",                "URLInput"),
    "SlugField":                 ("SlugField",               "TextInput"),
    "IntegerField":              ("IntegerField",            "NumberInput"),
    "BigIntegerField":           ("IntegerField",            "NumberInput"),
    "SmallIntegerField":         ("IntegerField",            "NumberInput"),
    "PositiveIntegerField":      ("IntegerField",            "NumberInput"),
    "FloatField":                ("FloatField",              "NumberInput"),
    "DecimalField":              ("DecimalField",            "NumberInput"),
    "BooleanField":              ("BooleanField",            "CheckboxInput"),
    "NullBooleanField":          ("NullBooleanSelect",       "NullBooleanSelect"),
    "DateField":                 ("DateField",               "DateInput"),
    "DateTimeField":             ("DateTimeField",           "DateTimeInput"),
    "TimeField":                 ("TimeField",               "TimeInput"),
    "DurationField":             ("DurationField",           "TextInput"),
    "UUIDField":                 ("UUIDField",               "TextInput"),
    "IPAddressField":            ("GenericIPAddressField",   "TextInput"),
    "GenericIPAddressField":     ("GenericIPAddressField",   "TextInput"),
    "FileField":                 ("FileField",               "ClearableFileInput"),
    "ImageField":                ("ImageField",              "ClearableFileInput"),
    "FilePathField":             ("FilePathField",           "Select"),
    "JSONField":                 ("JSONField",               "Textarea"),
    "BinaryField":               ("CharField",               "TextInput"),
    "ForeignKey":                ("ModelChoiceField",        "Select"),
    "OneToOneField":             ("ModelChoiceField",        "Select"),
    "ManyToManyField":           ("ModelMultipleChoiceField","SelectMultiple"),
    "AutoField":                 ("_AUTO_",                  "_AUTO_"),
    "BigAutoField":              ("_AUTO_",                  "_AUTO_"),
    "SmallAutoField":            ("_AUTO_",                  "_AUTO_"),
}

FORM_FIELD_TYPES: list[str] = sorted({v[0] for v in MODEL_TO_FORM_FIELD.values()
                                       if not v[0].startswith("_")})
WIDGET_TYPES: list[str] = [
    "TextInput", "Textarea", "NumberInput", "EmailInput", "URLInput",
    "PasswordInput", "HiddenInput", "CheckboxInput", "Select", "SelectMultiple",
    "RadioSelect", "CheckboxSelectMultiple", "DateInput", "DateTimeInput",
    "TimeInput", "ClearableFileInput", "NullBooleanSelect",
]


# ── Provenance d'un champ ────────────────────────────────────────────────────

class FieldSource(Enum):
    MODEL_GENERATED = auto()   # 🟢 hérité automatiquement
    EXPLICIT        = auto()   # 🟡 déclaré explicitement dans le form
    INHERITED       = auto()   # 🟣 hérité d'un form parent
    DYNAMIC         = auto()   # 🔵 ajouté dynamiquement
    CUSTOM          = auto()   # 🟡 champ propre au form (pas dans le modèle)
    UNKNOWN         = auto()   # ⚠

SOURCE_ICON = {
    FieldSource.MODEL_GENERATED: "🟢",
    FieldSource.EXPLICIT:        "🟡",
    FieldSource.INHERITED:       "🟣",
    FieldSource.DYNAMIC:         "🔵",
    FieldSource.CUSTOM:          "🟡",
    FieldSource.UNKNOWN:         "⚠",
}
SOURCE_LABEL = {
    FieldSource.MODEL_GENERATED: "Généré depuis le modèle",
    FieldSource.EXPLICIT:        "Déclaré dans le formulaire",
    FieldSource.INHERITED:       "Hérité",
    FieldSource.DYNAMIC:         "Dynamique",
    FieldSource.CUSTOM:          "Propre au formulaire",
    FieldSource.UNKNOWN:         "Inconnu",
}


# ── Structures de données ────────────────────────────────────────────────────

@dataclass
class FormFieldDef:
    name: str
    form_field_type: str          # CharField, DecimalField, ModelChoiceField…
    widget: str                   # TextInput, Textarea…
    source: FieldSource
    model_field: FieldDef | None  # référence vers le champ modèle si lié
    override: bool = False        # True si MODEL_GENERATED mais redéclaré
    kwargs: dict[str, Any] = field(default_factory=dict)
    representable: bool = True
    raw_source: str = ""


@dataclass
class FormMetaDef:
    model_name: str               # "Product"
    model_app: str                # "shop"
    fields_spec: str              # "__all__" ou liste sérialisée
    exclude: list[str] = field(default_factory=list)
    widgets_overrides: dict[str, str] = field(default_factory=dict)


@dataclass
class FormDef:
    name: str
    bases: list[str]
    is_model_form: bool
    meta: FormMetaDef | None      # None si forms.Form pur
    form_fields: list[FormFieldDef]
    source_file: Path
    model_ref: ModelDef | None = None   # résolu après parsing
    representable: bool = True
    raw_class_src: str = ""
    methods: list[MethodDef] = field(default_factory=list)
    docstring: str | None = None
    line_start: int = 0              # ligne de "class Nom(...):", pour localiser à l'écriture
    class_indent: str = "    "       # indentation du corps de la classe
    class_first_body_line: int = 0   # 1ère ligne du corps (hors docstring), pour l'insertion de nouveaux champs
    other_attributes: dict = field(default_factory=dict)  # assignations de classe simples non reconnues — jamais perdues (§121), éditables
    other_attribute_spans: dict = field(default_factory=dict)  # {nom: (start_line, end_line)}
    extra_stmts: list = field(default_factory=list)  # [(lineno, src)] éléments atypiques préservés


# ── Détection AST des formulaires ─────────────────────────────────────────────

def _find_form_files(project_root: Path) -> list[Path]:
    _IGNORED = {"__pycache__", ".git", "venv", "env", ".venv", "node_modules",
                "migrations", "static", "media", "staticfiles", "templates"}
    result: list[Path] = []
    for py_file in sorted(project_root.rglob("*.py")):
        parts = py_file.relative_to(project_root).parts
        if any(p in _IGNORED for p in parts):
            continue
        try:
            src = py_file.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        if "forms.Form" not in src and "forms.ModelForm" not in src and "ModelForm)" not in src:
            continue
        try:
            ast.parse(src, filename=str(py_file))
            result.append(py_file)
        except SyntaxError:
            continue
    return result


def _find_form_files_async(project_root: Path, on_done=None, on_error=None):
    """Variante asynchrone de `_find_form_files` (parcours `rglob` complet du
    projet + lecture/`ast.parse` de chaque fichier candidat) : point
    d'intégration future — le constructeur de DjangoFormsDialog reste
    synchrone pour l'instant (restructuration de la fenêtre entière hors du
    périmètre d'une modification ciblée unique), documenté ici comme pour
    DjangoModelsDialog._find_model_files_async."""
    return run_async(lambda: _find_form_files(project_root), on_done=on_done, on_error=on_error)


def _kwarg_val(kw: ast.keyword) -> Any:
    v = kw.value
    if isinstance(v, ast.Constant):
        return v.value
    return ast.unparse(v)


def _parse_forms_from_file(py_file: Path) -> list[FormDef]:
    try:
        src = py_file.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(src, filename=str(py_file))
    except Exception:
        return []

    src_lines = src.splitlines(keepends=True)
    forms: list[FormDef] = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        bases_str = [ast.unparse(b) for b in node.bases]
        is_model_form = any("ModelForm" in b for b in bases_str)
        is_form = is_model_form or any("Form" in b for b in bases_str)
        if not is_form:
            continue

        raw_src = "".join(src_lines[node.lineno - 1:node.end_lineno])

        meta: FormMetaDef | None = None
        explicit_fields: list[FormFieldDef] = []
        methods: list[MethodDef] = []
        other_attributes: dict = {}
        other_attribute_spans: dict = {}
        extra_stmts: list = []

        for item in node.body:
            # ── Meta ──────────────────────────────────────────────────────
            if isinstance(item, ast.ClassDef) and item.name == "Meta" and is_model_form:
                model_name = ""
                fields_spec = ""
                exclude: list[str] = []
                widgets: dict[str, str] = {}
                for mi in item.body:
                    if not isinstance(mi, ast.Assign):
                        continue
                    tgt = mi.targets[0] if mi.targets else None
                    if not isinstance(tgt, ast.Name):
                        continue
                    k = tgt.id
                    if k == "model":
                        model_name = ast.unparse(mi.value)
                    elif k == "fields":
                        fields_spec = ast.unparse(mi.value)
                    elif k == "exclude":
                        try:
                            exclude = [
                                elt.s if isinstance(elt, ast.Constant) else ast.unparse(elt)
                                for elt in mi.value.elts
                            ]
                        except Exception:
                            exclude = []
                    elif k == "widgets":
                        if isinstance(mi.value, ast.Dict):
                            for kk, vv in zip(mi.value.keys, mi.value.values):
                                if isinstance(kk, ast.Constant):
                                    widgets[kk.value] = ast.unparse(vv)
                meta = FormMetaDef(
                    model_name=model_name, model_app="",
                    fields_spec=fields_spec, exclude=exclude,
                    widgets_overrides=widgets,
                )

            # ── Champs explicites (ou, à défaut, autre attribut de classe) ──
            elif isinstance(item, ast.Assign) and len(item.targets) == 1 and isinstance(item.targets[0], ast.Name):
                tgt = item.targets[0]
                val = item.value
                ftype = ""
                if isinstance(val, ast.Call):
                    if isinstance(val.func, ast.Attribute):
                        ftype = val.func.attr
                    elif isinstance(val.func, ast.Name):
                        ftype = val.func.id
                if ftype:
                    kwargs = {kw.arg: _kwarg_val(kw) for kw in val.keywords if kw.arg}
                    widget = kwargs.pop("widget", "")
                    field_src = "".join(src_lines[item.lineno - 1:item.end_lineno])
                    explicit_fields.append(FormFieldDef(
                        name=tgt.id,
                        form_field_type=ftype,
                        widget=str(widget),
                        source=FieldSource.EXPLICIT,
                        model_field=None,
                        kwargs=kwargs,
                        raw_source=textwrap.dedent(field_src),
                    ))
                else:
                    # Assignation de classe simple non reconnue comme champ de
                    # formulaire (une constante, un attribut arbitraire...) —
                    # bucket dédié « autres attributs », jamais perdue, plus
                    # jamais reléguée en code brut (même patron que
                    # django_models_dialog.other_attributes).
                    rendered = ast.unparse(val)
                    span = (item.lineno, getattr(item, "end_lineno", item.lineno))
                    other_attributes[tgt.id] = rendered
                    other_attribute_spans[tgt.id] = span

            # ── Méthodes (clean_*, save, __init__, …) ──────────────────────
            elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                method_src = "".join(src_lines[item.lineno - 1:item.end_lineno])
                methods.append(MethodDef(
                    name=item.name,
                    params=[a.arg for a in item.args.args],
                    representable=True,
                    raw_source=textwrap.dedent(method_src).rstrip("\n"),
                ))

            elif not isinstance(item, ast.Expr):  # Expr = docstring déjà capturée
                stmt_src = "".join(src_lines[item.lineno - 1:item.end_lineno])
                extra_stmts.append((item.lineno, textwrap.dedent(stmt_src).rstrip()))

        docstring = ast.get_docstring(node, clean=False)
        first_body = node.body[0] if node.body else None
        class_first_body_line = first_body.lineno if first_body else node.lineno + 1
        class_indent = " " * first_body.col_offset if first_body and first_body.col_offset else "    "

        forms.append(FormDef(
            name=node.name,
            bases=bases_str,
            is_model_form=is_model_form,
            meta=meta,
            form_fields=explicit_fields,
            source_file=py_file,
            raw_class_src=raw_src,
            methods=methods,
            docstring=docstring,
            line_start=node.lineno,
            class_indent=class_indent,
            class_first_body_line=class_first_body_line,
            other_attributes=other_attributes,
            other_attribute_spans=other_attribute_spans,
            extra_stmts=extra_stmts,
        ))
    return forms


# ── Résolution MODEL ↔ FORM ──────────────────────────────────────────────────

def _resolve_form_fields(
    form: FormDef,
    models_index: dict[str, ModelDef],  # {ModelName: ModelDef}
) -> None:
    """Complète form.form_fields avec les champs générés depuis le modèle,
    marque les surcharges et résout la référence model_ref."""
    if not form.is_model_form or not form.meta:
        return

    model_name = form.meta.model_name.strip("'\"")
    model = models_index.get(model_name)
    form.model_ref = model

    if model is None:
        return

    # Champs explicitement déclarés dans le form (surcharges potentielles)
    explicit_names = {f.name for f in form.form_fields}

    # Liste des champs du modèle à inclure
    fields_spec = form.meta.fields_spec.strip("'\"")
    if fields_spec == "__all__":
        included = [f.name for f in model.fields]
    else:
        try:
            included = ast.literal_eval(form.meta.fields_spec)
            if not isinstance(included, list):
                included = [f.name for f in model.fields]
        except Exception:
            included = [f.name for f in model.fields]

    exclude_set = set(form.meta.exclude)
    active_names = [n for n in included if n not in exclude_set]

    # Auto-fields → masqués
    auto_types = {"AutoField", "BigAutoField", "SmallAutoField"}

    generated: list[FormFieldDef] = []
    for mf in model.fields:
        if mf.field_type in auto_types:
            continue
        if mf.name not in active_names:
            continue
        ff_type, widget = MODEL_TO_FORM_FIELD.get(
            mf.field_type, ("CharField", "TextInput")
        )
        if ff_type == "_AUTO_":
            continue

        # Widget personnalisé via Meta.widgets ?
        widget_override = form.meta.widgets_overrides.get(mf.name, "")
        effective_widget = widget_override or widget

        if mf.name in explicit_names:
            # Le form redéclare ce champ → surcharge
            for ef in form.form_fields:
                if ef.name == mf.name:
                    ef.model_field = mf
                    ef.source = FieldSource.EXPLICIT
                    ef.override = True
        else:
            generated.append(FormFieldDef(
                name=mf.name,
                form_field_type=ff_type,
                widget=effective_widget,
                source=FieldSource.MODEL_GENERATED,
                model_field=mf,
                override=False,
            ))

    # Champs propres au formulaire (pas dans le modèle)
    model_field_names = {mf.name for mf in model.fields}
    for ef in form.form_fields:
        if ef.name not in model_field_names:
            ef.source = FieldSource.CUSTOM

    # Ordre : générés d'abord (dans l'ordre du modèle), puis les explicites
    # « custom » non déjà dans generated
    generated_names = {f.name for f in generated}
    custom_only = [f for f in form.form_fields
                   if f.name not in generated_names and f.source != FieldSource.EXPLICIT or
                   f.source == FieldSource.CUSTOM]
    form.form_fields = generated + [
        f for f in form.form_fields if f.name not in generated_names
    ]


# ── Génération de code ────────────────────────────────────────────────────────

def _generate_form_field_code(ff: FormFieldDef) -> str:
    """Ligne de code (sans indentation) d'un seul champ EXPLICIT/CUSTOM."""
    parts: list[str] = []
    for k, v in ff.kwargs.items():
        if isinstance(v, str) and not v.lstrip("-").isdigit():
            parts.append(f'{k}="{v}"')
        else:
            parts.append(f"{k}={v}")
    if ff.widget:
        parts.append(f"widget=forms.{ff.widget}()")
    return f"{ff.name} = forms.{ff.form_field_type}({', '.join(parts)})"


def _generate_form_code(form: FormDef) -> str:
    """Aperçu seulement (panneau de droite) — l'écriture réelle sur disque
    passe par _write_form_to_file (patch chirurgical champ par champ),
    jamais par une reconstruction de classe entière."""
    lines: list[str] = []
    bases_str = ", ".join(form.bases) or ("forms.ModelForm" if form.is_model_form else "forms.Form")
    lines.append(f"class {form.name}({bases_str}):")
    if form.docstring:
        lines.append(f'    """{form.docstring}"""')

    # Champs explicites / custom
    for ff in form.form_fields:
        if ff.source in (FieldSource.EXPLICIT, FieldSource.CUSTOM):
            lines.append(f"    {_generate_form_field_code(ff)}")

    if form.is_model_form and form.meta:
        lines.append("")
        lines.append("    class Meta:")
        mn = form.meta.model_name or "TODO"
        lines.append(f"        model = {mn}")
        fs = form.meta.fields_spec or '"__all__"'
        lines.append(f"        fields = {fs}")
        if form.meta.exclude:
            lines.append(f"        exclude = {form.meta.exclude!r}")
        if form.meta.widgets_overrides:
            lines.append("        widgets = {")
            for fname, wgt in form.meta.widgets_overrides.items():
                lines.append(f'            "{fname}": {wgt},')
            lines.append("        }")

    for mth in form.methods:
        lines.append("")
        for raw_line in mth.raw_source.splitlines():
            lines.append(f"    {raw_line}" if raw_line.strip() else "")

    if len(lines) == 1:
        lines.append("    pass")

    return "\n".join(lines)


def _write_form_to_file(form: FormDef) -> None:
    """Écrit chirurgicalement, champ par champ, ce qui a réellement changé
    dans ce formulaire — plus de reconstruction de la classe entière. Un
    champ EXPLICIT/CUSTOM ajouté/modifié est (ré)écrit sur sa propre ligne,
    un champ supprimé de l'éditeur est retiré, tout champ inchangé n'est
    jamais touché. Meta est réécrite en bloc seulement si son contenu a
    changé. Les MÉTHODES (clean_*, save, __init__, docstring de méthode…) et
    tout le reste de la classe (décorateurs, commentaires) ne sont JAMAIS
    concernés par cette fonction — elles s'éditent séparément, sans jamais
    disparaître, via _open_method_logic_editor."""
    on_disk_forms = _parse_forms_from_file(form.source_file)
    on_disk = next(
        (f for f in on_disk_forms if f.name == form.name and f.line_start == form.line_start),
        None,
    ) or next((f for f in on_disk_forms if f.name == form.name), None)
    on_disk_fields = {
        f.name: f for f in (on_disk.form_fields if on_disk else [])
        if f.source in (FieldSource.EXPLICIT, FieldSource.CUSTOM)
    }

    attr_lines: dict[str, str | None] = {}
    wanted_names = set()
    for ff in form.form_fields:
        if ff.source not in (FieldSource.EXPLICIT, FieldSource.CUSTOM):
            continue
        wanted_names.add(ff.name)
        new_line = f"{form.class_indent}{_generate_form_field_code(ff)}\n"
        old = on_disk_fields.get(ff.name)
        old_line = f"{form.class_indent}{_generate_form_field_code(old)}\n" if old else None
        if new_line != old_line:
            attr_lines[ff.name] = new_line
    for name in on_disk_fields:
        if name not in wanted_names:
            attr_lines[name] = None

    if attr_lines:
        write_simple_attrs(
            form.source_file, form.name, form.line_start,
            form.class_first_body_line, attr_lines,
        )

    old_meta_dict = {}
    if on_disk and on_disk.meta:
        old_meta_dict = {
            "model_name": on_disk.meta.model_name, "fields_spec": on_disk.meta.fields_spec,
            "exclude": on_disk.meta.exclude, "widgets_overrides": on_disk.meta.widgets_overrides,
        }
    new_meta_dict = {}
    if form.meta:
        new_meta_dict = {
            "model_name": form.meta.model_name, "fields_spec": form.meta.fields_spec,
            "exclude": form.meta.exclude, "widgets_overrides": form.meta.widgets_overrides,
        }
    if new_meta_dict != old_meta_dict:
        if form.is_model_form and form.meta:
            indent = form.class_indent or "    "
            mn = form.meta.model_name or "TODO"
            fs = form.meta.fields_spec or '"__all__"'
            meta_lines = [f"{indent}class Meta:\n", f"{indent}    model = {mn}\n", f"{indent}    fields = {fs}\n"]
            if form.meta.exclude:
                meta_lines.append(f"{indent}    exclude = {form.meta.exclude!r}\n")
            if form.meta.widgets_overrides:
                meta_lines.append(f"{indent}    widgets = {{\n")
                for fname, wgt in form.meta.widgets_overrides.items():
                    meta_lines.append(f'{indent}        "{fname}": {wgt},\n')
                meta_lines.append(f"{indent}    }}\n")
            new_block = "".join(meta_lines)
        else:
            new_block = None
        write_nested_class_block(form.source_file, form.name, form.line_start, "Meta", new_block)

    old_doc = on_disk.docstring if on_disk else None
    if form.docstring != old_doc:
        write_class_docstring(form.source_file, form.name, form.line_start, form.class_indent, form.docstring)

    # ── Autres attributs (assignations de classe simples non reconnues) ──────
    old_other = on_disk.other_attributes if on_disk else {}
    other_changes: dict[str, str | None] = {}
    for name, value in form.other_attributes.items():
        if old_other.get(name) != value:
            other_changes[name] = value
    for name in old_other:
        if name not in form.other_attributes:
            other_changes[name] = None
    if other_changes:
        write_other_attributes(
            form.source_file, form.name, form.line_start,
            form.class_first_body_line, form.class_indent, other_changes,
        )

    # ── Éléments atypiques (patch ligne par ligne) ───────────────────────────
    on_disk_extra = {lineno: src for lineno, src in (on_disk.extra_stmts if on_disk else [])}
    new_extra = {lineno: src for lineno, src in form.extra_stmts}
    if on_disk_extra != new_extra:
        src_text = form.source_file.read_text(encoding="utf-8", errors="replace")
        lines = src_text.splitlines(keepends=True)
        indent = form.class_indent or "    "
        for lineno, old_src in sorted(on_disk_extra.items(), reverse=True):
            new_src = new_extra.get(lineno)
            sl = lineno - 1
            orig_lines = old_src.count("\n") + 1
            el = sl + orig_lines
            if new_src is None:
                del lines[sl:el]
            elif new_src != old_src:
                reindented = "\n".join(indent + ln for ln in new_src.splitlines()) + "\n"
                lines[sl:el] = [reindented]
        updated = "".join(lines)
        ast.parse(updated)
        backup = form.source_file.with_suffix(form.source_file.suffix + ".bak")
        backup.write_text(src_text, encoding="utf-8")
        form.source_file.write_text(updated, encoding="utf-8")


# ── Dialogue principal ────────────────────────────────────────────────────────

def _ensure_import_line(src: str, import_line: str, marker: str) -> str:
    """Ajoute `import_line` en tête de fichier si aucune ligne d'import du
    fichier ne contient déjà `marker` (même patron dupliqué dans
    django_view_analyzer.py / django_models_dialog.py — chaque module reste
    autonome)."""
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


def append_new_form(
    target_file: Path,
    name: str,
    is_model_form: bool,
    model_name: str = "",
    model_import_module: str = "",
    fields_spec: str = "",
) -> None:
    """Ajoute un nouveau formulaire Django (forms.Form minimal, ou
    forms.ModelForm avec sa classe Meta model/fields) à la fin de
    `target_file` (créé s'il n'existe pas), imports ajoutés si absents.
    Prêt à être enrichi no-code (＋ Ajouter un champ / une méthode) une fois
    le fichier rouvert. Backup .bak + ast.parse() de vérification, même
    patron qu'append_new_view/append_new_model."""
    if not name.isidentifier():
        raise ValueError(tf("widgets/django_forms_dialog.py:r:650:25", name))
    if is_model_form and not model_name:
        raise ValueError(t("widgets/django_forms_dialog.py:r:652:25"))

    src = target_file.read_text(encoding="utf-8", errors="replace") if target_file.is_file() else ""
    src = _ensure_import_line(src, "from django import forms", "django import forms")
    if is_model_form and model_name and model_import_module:
        src = _ensure_import_line(src, f"from {model_import_module} import {model_name}", f"import {model_name}")

    if is_model_form:
        fs = fields_spec.strip() or '"__all__"'
        code = (
            f"class {name}(forms.ModelForm):\n"
            f"    class Meta:\n"
            f"        model = {model_name}\n"
            f"        fields = {fs}\n"
        )
    else:
        code = f"class {name}(forms.Form):\n    pass\n"

    sep = "\n\n" if src and not src.endswith("\n\n") else ("\n" if src and not src.endswith("\n") else "")
    updated = src + sep + code

    ast.parse(updated)  # filet de sécurité
    if target_file.is_file():
        backup = target_file.with_suffix(target_file.suffix + ".bak")
        backup.write_text(src, encoding="utf-8")
    else:
        target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text(updated, encoding="utf-8")


class DjangoFormsDialog(Gtk.Window):
    """Constructeur No-Code de formulaires Django.

    Suit exactement le même pattern que DjangoModelsDialog :
      • Panneau gauche  → fichiers → formulaires (Gtk.Frame + bouton par form)
      • Panneau droit   → éditeur du form sélectionné (sections encadrées)
      • Bas             → bouton Enregistrer
    """

    def __init__(self, parent, project_root: Path | None, log_callback=None, project_graph=None,
                 ai_engine=None):
        super().__init__()
        self.set_default_size(1020, 800)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/django_forms_dialog.py:v:697:37"))

        self.log = log_callback or global_log
        self.project_root = project_root
        self.ai_engine = ai_engine
        # Graphe global (§178/§179) : diagnostics Models↔Forme calculés côté
        # control_panel.py (champ de Meta.fields absent du modèle, etc.) —
        # optionnel, la résolution model_ref locale ci-dessous continue de
        # fonctionner seule si aucun graphe n'est fourni.
        self.project_graph = project_graph

        # §asynchrone (24/10/2026) : index des modèles + découverte/parsing des formulaires (rglob +
        # AST de chaque .py) passent sur un thread ; la fenêtre s'affiche aussitôt (voir _on_scanned).
        self._models_index: dict[str, ModelDef] = {}
        self._form_files: list[Path] = []
        self._forms_by_file: dict[str, list[FormDef]] = {}
        self._active_form: FormDef | None = None

        # ── Layout racine ────────────────────────────────────────────────────
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        self.status_label = Gtk.Label(xalign=0)
        self.status_label.set_margin_start(12)
        self.status_label.set_margin_end(12)
        self.status_label.set_margin_top(10)
        self.status_label.set_margin_bottom(4)
        self.status_label.set_label(t("widgets/django_forms_dialog.py:r:724:36"))
        root.append(self.status_label)


        def _scan():
            models_index: dict[str, ModelDef] = {}
            if project_root:
                for mf in _find_model_files(project_root):
                    for m in _parse_models_from_file(mf):
                        models_index[m.name] = m
            form_files = _find_form_files(project_root) if project_root else []
            forms_by_file: dict[str, list[FormDef]] = {}
            for ff in form_files:
                forms = _parse_forms_from_file(ff)
                for f in forms:
                    _resolve_form_fields(f, models_index)
                forms_by_file[str(ff)] = forms
            return models_index, form_files, forms_by_file

        def _on_scanned(result):
            self._models_index, self._form_files, self._forms_by_file = result
            self._refresh_status_label()
            self._build_ui(root, project_root)

        def _on_scan_error(exc):
            self.status_label.set_label(f"❌ {type(exc).__name__} — {exc}")
            self.log(tf("widgets/django_forms_dialog.py:r:750:21", type(exc).__name__, exc))

        run_async(_scan, on_done=_on_scanned, on_error=_on_scan_error, log=self.log)

    def _build_ui(self, root, project_root):
        if not project_root or not self._form_files:
            msg = (
                t("widgets/django_forms_dialog.py:v:757:16") if not project_root
                else t("widgets/django_forms_dialog.py:v:758:21")
            )
            lbl = Gtk.Label(label=msg, xalign=0)
            lbl.set_margin_start(12)
            root.append(lbl)
            if project_root:
                btn_new = Gtk.Button( icon_name="list-add-symbolic")
                btn_new.set_tooltip_text(t("widgets/django_forms_dialog.py:750:42"))
                btn_new.add_css_class("suggested-action")
                btn_new.set_margin_start(12)
                btn_new.set_halign(Gtk.Align.START)
                btn_new.connect("clicked", lambda *_: self._open_new_form_form())
                root.append(btn_new)
            return

        # ── Paned gauche/droite ───────────────────────────────────────────────
        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        from .responsive import adaptive_paned; adaptive_paned(paned)  # empilé en portrait
        paned.set_hexpand(True)
        paned.set_vexpand(True)
        root.append(paned)

        # ── Panneau gauche ────────────────────────────────────────────────────
        left_scroll = Gtk.ScrolledWindow()
        left_scroll.set_size_request(340, -1)
        left_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(left_box, 10)
        left_scroll.set_child(left_box)
        paned.set_start_child(left_scroll)
        paned.set_position(340)
        paned.set_shrink_start_child(False)

        left_box.append(Gtk.Label(
            label=t("widgets/django_forms_dialog.py:775:19"),
            xalign=0,
            css_classes=["control-section-title"],
        ))

        self._fill_left(left_box, project_root)

        # ── Panneau droit ─────────────────────────────────────────────────────
        right_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        paned.set_end_child(right_box)

        header_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        header_row.set_margin_start(12)
        header_row.set_margin_top(10)
        header_row.set_margin_bottom(6)

        self._form_header = Gtk.Label(
            label="←",
            xalign=0,
            css_classes=["control-section-title"],
        )
        header_row.append(self._form_header)

        self._form_name_entry = Gtk.Entry()
        self._form_name_entry.set_sensitive(False)
        self._form_name_entry.set_hexpand(True)
        self._form_name_entry.set_placeholder_text(t("widgets/django_forms_dialog.py:804:52"))
        header_row.append(self._form_name_entry)

        self._form_rel_label = Gtk.Label(label="", xalign=0, css_classes=["dim-label"])
        header_row.append(self._form_rel_label)

        self._btn_rename_form = icon_button("rename")
        self._btn_rename_form.set_sensitive(False)
        self._btn_rename_form.connect("clicked", lambda *_: self._rename_active_form())
        header_row.append(self._btn_rename_form)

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
        self._btn_save.connect("clicked", self._on_save)
        btn_row.append(self._btn_save)
        save_box.append(btn_row)

        self._status_line = Gtk.Label(label="", xalign=0)
        save_box.append(self._status_line)
        right_box.append(save_box)

    @chunked()
    def _fill_left(self, left_box, project_root):
        """Blocs fichier du panneau gauche, tracés par tranches (voir async_utils.chunked)."""
        for py_file in self._form_files:
            rel = py_file.relative_to(project_root)
            forms_in_file = self._forms_by_file.get(str(py_file), [])
            self._build_file_block(left_box, py_file, rel, forms_in_file)
            yield

    # ── Bandeau d'état ────────────────────────────────────────────────────────

    def _refresh_status_label(self):
        if not self.project_root:
            self.status_label.set_label(t("widgets/django_forms_dialog.py:848:41"))
            return
        n_files = len(self._form_files)
        n_forms = sum(len(v) for v in self._forms_by_file.values())
        n_mf = sum(
            1 for forms in self._forms_by_file.values()
            for f in forms if f.is_model_form
        )
        self.status_label.set_label(
            tf("widgets/django_forms_dialog.py:g:857:12", self.project_root.name, n_files, n_forms, n_mf)
        )

    # ── Création d'un nouveau formulaire ─────────────────────────────────────
    # Même manque comblé que pour les modèles (django_models_dialog.py) :
    # jusqu'ici cet éditeur ne savait qu'enrichir (champs/méthodes) des
    # formulaires déjà existants. Classe minimale ajoutée en fin de fichier
    # (forms.Form vide, ou forms.ModelForm avec sa Meta model/fields),
    # jamais de modification du code existant — rechargement complet du
    # dialogue après création, le nouveau formulaire devenant enrichissable
    # no-code comme les autres.
    def _open_new_form_form(self, preselect_file: Path | None = None):
        if not self.project_root:
            return
        file_choices: list[Path] = list(self._form_files)
        for app in find_local_apps(self.project_root):
            candidate = default_module_file(app["path"], "forms")  # forms.py OU dernière partie de forms/ (package)
            if candidate not in file_choices:
                file_choices.append(candidate)
        file_choices = sorted(set(file_choices))
        if not file_choices:
            file_choices = [self.project_root / "forms.py"]
        model_names = sorted(self._models_index.keys())

        dlg = Gtk.Window()
        dlg.set_title(t("widgets/django_forms_dialog.py:884:23"))
        dlg.set_default_size(460, 320)
        dlg.set_transient_for(self)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        dlg.set_child(outer)

        grid = Gtk.Grid(row_spacing=6, column_spacing=8)
        outer.append(grid)
        r = 0

        name_entry = Gtk.Entry(placeholder_text=t("widgets/django_forms_dialog.py:895:49"))
        grid.attach(Gtk.Label(label=t("widgets/django_forms_dialog.py:896:37"), xalign=0), 0, r, 1, 1)
        grid.attach(name_entry, 1, r, 1, 1); r += 1

        file_rel = [str(f.relative_to(self.project_root)) for f in file_choices]
        file_dd = Gtk.DropDown.new_from_strings(file_rel)
        if preselect_file in file_choices:
            file_dd.set_selected(file_choices.index(preselect_file))
        grid.attach(Gtk.Label(label=t("widgets/django_forms_dialog.py:903:37"), xalign=0), 0, r, 1, 1)
        grid.attach(file_dd, 1, r, 1, 1); r += 1

        type_dd = Gtk.DropDown.new_from_strings(["forms.Form (simple)", "forms.ModelForm"])
        grid.attach(Gtk.Label(label=t("widgets/django_forms_dialog.py:907:37"), xalign=0), 0, r, 1, 1)
        grid.attach(type_dd, 1, r, 1, 1); r += 1

        model_dd = Gtk.DropDown.new_from_strings(model_names or [t("widgets/django_forms_dialog.py:g:908:65")])
        model_lbl = Gtk.Label(label=t("widgets/django_forms_dialog.py:911:37"), xalign=0)
        grid.attach(model_lbl, 0, r, 1, 1)
        grid.attach(model_dd, 1, r, 1, 1); r += 1

        fields_entry = Gtk.Entry(placeholder_text=t('widgets/django_forms_dialog.py:915:51'))
        fields_lbl = Gtk.Label(label=t("widgets/django_forms_dialog.py:916:38"), xalign=0)
        grid.attach(fields_lbl, 0, r, 1, 1)
        grid.attach(fields_entry, 1, r, 1, 1); r += 1

        for w in (name_entry, file_dd, type_dd, model_dd, fields_entry):
            w.set_hexpand(True)

        def _sync_type(*_):
            is_model_form = type_dd.get_selected() == 1
            model_dd.set_sensitive(is_model_form and bool(model_names))
            model_lbl.set_sensitive(is_model_form)
            fields_entry.set_sensitive(is_model_form)
            fields_lbl.set_sensitive(is_model_form)
        type_dd.connect("notify::selected", _sync_type)
        _sync_type()

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_create(*_):
            name = name_entry.get_text().strip()
            if not name:
                status_lbl.set_label(t("widgets/django_forms_dialog.py:938:38"))
                return
            idx = file_dd.get_selected()
            target = file_choices[idx] if 0 <= idx < len(file_choices) else file_choices[0]
            is_model_form = type_dd.get_selected() == 1

            model_name, model_import_module, fields_spec = "", "", ""
            if is_model_form:
                if not model_names:
                    status_lbl.set_label(t("widgets/django_forms_dialog.py:947:42"))
                    return
                m_idx = model_dd.get_selected()
                model_name = model_names[m_idx] if 0 <= m_idx < len(model_names) else model_names[0]
                model_def = self._models_index.get(model_name)
                if model_def and model_def.source_file:
                    model_import_module = ".".join(
                        model_def.source_file.relative_to(self.project_root).with_suffix("").parts
                    )
                fields_spec = fields_entry.get_text().strip()

            # Écriture (parsing + réinsertion AST) sur un thread d'arrière-plan
            # (async_utils.run_async) : jamais de disque touché sur le thread
            # GTK.
            def _work():
                append_new_form(target, name, is_model_form, model_name, model_import_module, fields_spec)

            def _on_done(_result):
                rel = target.relative_to(self.project_root)
                self.log(tf("widgets/django_forms_dialog.py:r:986:25", name, rel))
                dlg.close()
                parent = self.get_transient_for()
                project_root, log_cb = self.project_root, self.log
                self.destroy()
                DjangoFormsDialog(parent, project_root, log_callback=log_cb).present()

            def _on_error(exc):
                btn_create.set_sensitive(True)
                status_lbl.set_label(tf("widgets/django_forms_dialog.py:975:39", type(exc).__name__, exc))

            btn_create.set_sensitive(False)
            status_lbl.set_label(t("widgets/django_forms_dialog.py:978:34"))
            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_forms_dialog.py:984:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_create = Gtk.Button(icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/django_forms_dialog.py:987:37"))
        btn_create.add_css_class("suggested-action")
        btn_create.connect("clicked", _on_create)
        btn_row.append(btn_cancel)
        btn_row.append(btn_create)
        outer.append(btn_row)

        dlg.present()

    # ── Bloc fichier (panneau gauche) ─────────────────────────────────────────

    def _build_file_block(
        self,
        container: Gtk.Box,
        py_file: Path,
        rel: Path,
        forms: list[FormDef],
    ):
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
        btn_add.set_tooltip_text(t("widgets/django_forms_dialog.py:1017:34"))
        btn_add.connect("clicked", lambda _, f=py_file: self._open_new_form_form(preselect_file=f))
        header.append(btn_add)
        outer.append(header)

        if not forms:
            outer.append(Gtk.Label(label=t("widgets/django_forms_dialog.py:1023:42"), xalign=0))
            return

        for form in forms:
            icon = "🔗" if form.is_model_form else "📋"
            model_hint = (
                f" → {form.meta.model_name}" if form.is_model_form and form.meta else ""
            )
            sync_icon = ""
            if form.is_model_form and form.model_ref is None and form.meta:
                sync_icon = "⚠"  # modèle non résolu (rendu en icône GTK)
            btn = Gtk.Button()
            set_icon_label(btn, icon, f"{form.name}{model_hint}", trailing=sync_icon)
            btn.set_hexpand(True)
            btn.add_css_class("ctrl-btn")
            btn.connect("clicked", lambda _, f=form: self._select_form(f))
            outer.append(btn)

    # ── Sélection d'un formulaire ─────────────────────────────────────────────

    def _select_form(self, form: FormDef):
        self._active_form = form
        rel = form.source_file.relative_to(self.project_root)
        kind = "ModelForm" if form.is_model_form else "Form"
        icon = "🔗" if form.is_model_form else "📋"
        self._form_header.set_label(f"{icon}")
        self._form_name_entry.set_sensitive(True)
        self._form_name_entry.set_text(form.name)
        self._form_rel_label.set_label(f"[{kind}]  ·  {rel}")
        self._btn_rename_form.set_sensitive(True)
        self._btn_save.set_sensitive(True)

        while True:
            child = self._editor_box.get_first_child()
            if child is None:
                break
            self._editor_box.remove(child)

        self._build_docstring_section(form)
        if form.is_model_form:
            self._build_model_link_section(form)
        self._build_graph_diagnostics_section(form)
        self._build_fields_section(form)
        self._build_meta_section(form)
        self._build_other_attrs_section(form)
        self._build_methods_section(form)
        self._build_extra_section(form)
        self._update_preview()

    def _rename_active_form(self):
        form = self._active_form
        if form is None:
            return
        new_name = self._form_name_entry.get_text().strip()
        old_name = form.name
        if not new_name or new_name == old_name:
            return
        try:
            rename_top_level_def(form.source_file, old_name, new_name, form.line_start)
        except Exception as exc:
            self._status_line.set_label(tf("widgets/django_forms_dialog.py:1083:42", type(exc).__name__, exc))
            return
        self.log(tf("widgets/django_forms_dialog.py:r:1105:17", old_name, new_name, form.source_file.relative_to(self.project_root)))
        self._reopen(active_name=new_name)

    def _reopen(self, active_name: str | None = None):
        """Reconstruit entièrement le dialogue après un changement structurel
        (renommage) — même patron que DjangoModelsDialog._reopen : plus
        simple et plus sûr qu'un rescan partiel, garantit que FormDef/
        model_ref reflètent le fichier réellement sur disque après coup."""
        parent = self.get_transient_for()
        project_root, log_cb, ai_engine = self.project_root, self.log, self.ai_engine
        graph = self.project_graph
        if active_name is None and self._active_form is not None:
            active_name = self._active_form.name
        self.destroy()
        dlg = DjangoFormsDialog(parent, project_root, log_callback=log_cb,
                                 project_graph=graph, ai_engine=ai_engine)
        dlg.present()
        if active_name:
            def _reselect(name=active_name, d=dlg):
                for candidates in d._forms_by_file.values():
                    for f in candidates:
                        if f.name == name:
                            d._select_form(f)
                            return False
                return False
            GLib.idle_add(_reselect)

    # ── Section Docstring ────────────────────────────────────────────────────

    def _build_docstring_section(self, form: FormDef):
        frame = Gtk.Frame(label=t("widgets/django_forms_dialog.py:1116:33"))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)
        self._editor_box.append(frame)

        self._docstring_view = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD)
        self._docstring_view.get_buffer().set_text(form.docstring or "")
        self._docstring_view.get_buffer().connect("changed", lambda *_: self._update_preview())
        self._docstring_view.set_size_request(-1, 60)
        inner.append(self._docstring_view)

    # ── Section Méthodes (clean_*, save, __init__, …) ─────────────────────────
    # Toute méthode existante reste visible ET modifiable — jamais perdue au
    # prochain enregistrement (contrairement à l'ancien comportement qui ne
    # suivait aucune méthode et les effaçait silencieusement). Édition via le
    # même IR réversible logic_ir.py que DjangoModelsDialog/
    # DjangoAdminBuilderDialog/DjangoViewsBuilderDialog.

    def _build_methods_section(self, form: FormDef):
        frame = Gtk.Frame(label=tf("widgets/django_forms_dialog.py:1136:34", len(form.methods)))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)
        self._editor_box.append(frame)

        for mth in form.methods:
            exp = Gtk.Expander(label=f"🧬 {mth.name}({', '.join(mth.params)})")
            exp_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            set_margins(exp_inner, 8)
            exp.set_child(exp_inner)
            inner.append(exp)

            # §correctif « interfaces no-code unifiées, jamais de code »
            # (17/09/2026) : carte structurelle directement dans
            # l'Expander (même composant que Modèles/JS/C), plus de
            # bouton "Voir le code source" ouvrant du code brut.
            form = self._active_form
            nodes = None
            if form is not None:
                try:
                    nodes = get_method_body_nodes(form, mth.name)
                except Exception:
                    nodes = None
            _acts = []
            _card = structure_card.build_function_card(
                mth.name, [p for p in mth.params if p != "self"],
                len(mth.raw_source.splitlines()), nodes=nodes)

            edit_btn = Gtk.Button( icon_name="applications-development-symbolic")
            edit_btn.set_tooltip_text(t("widgets/django_forms_dialog.py:1166:39"))
            edit_btn.add_css_class("suggested-action")
            edit_btn.connect("clicked", lambda _, m=mth: self._open_method_logic_editor(m))
            _acts.append(edit_btn)

            explain_btn = Gtk.Button( icon_name="help-about-symbolic")
            explain_btn.set_tooltip_text(t("widgets/django_forms_dialog.py:1172:42"))
            explain_btn.connect("clicked", lambda _, m=mth: open_explain_dialog(
                self, m.name, "form_method", m.raw_source, self.ai_engine, log=self.log))
            _acts.append(explain_btn)

            use_params = [(p, "") for p in mth.params if p != "self"]
            use_btn = Gtk.Button( icon_name="view-grid-symbolic")
            use_btn.set_tooltip_text(t("widgets/django_forms_dialog.py:1179:38"))
            use_btn.connect("clicked", lambda _, m=mth, ps=use_params: use_and_copy(
                self, m.name, ps, self.log))
            _acts.append(use_btn)
            exp_inner.append(structure_card.attach_actions(_card, _acts))  # boutons dans la description, en liste verticale

        btn_add = Gtk.Button( icon_name="list-add-symbolic")
        btn_add.set_tooltip_text(t("widgets/django_forms_dialog.py:1186:34"))
        btn_add.connect("clicked", self._on_add_method)
        inner.append(btn_add)

    def _on_add_method(self, *_):
        dlg = Adw.MessageDialog(transient_for=self, heading=t("widgets/django_forms_dialog.py:1191:61"))
        dlg.add_response("cancel", t("widgets/django_forms_dialog.py:g:1192:35"))
        dlg.add_response("ok", t("widgets/django_forms_dialog.py:g:1193:31"))
        dlg.set_default_response("ok")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        name_entry = Gtk.Entry(placeholder_text="clean_mon_champ")
        box.append(Gtk.Label(label=t("widgets/django_forms_dialog.py:1197:36"), xalign=0))
        box.append(name_entry)
        dlg.set_extra_child(box)

        def _on_resp(d, resp):
            if resp == "ok" and self._active_form:
                n = name_entry.get_text().strip()
                if n:
                    self._active_form.methods.append(
                        MethodDef(name=n, params=["self"], representable=True, raw_source="")
                    )
                    self._select_form(self._active_form)
            d.close()

        dlg.connect("response", _on_resp)
        dlg.present()

    def _open_method_logic_editor(self, mth: "MethodDef"):
        """Éditeur de logique imbriquée sur le CORPS RÉEL et EXISTANT de la
        méthode (même mécanisme que DjangoModelsDialog/
        DjangoAdminBuilderDialog) — rien n'est remplacé par un squelette
        générique, seul ce que l'utilisateur modifie explicitement change."""
        form = self._active_form
        if not form:
            return
        try:
            nodes = get_method_body_nodes(form, mth.name)
        except Exception as exc:
            self._status_line.set_label(tf("widgets/django_forms_dialog.py:1225:42", form.name, mth.name, exc))
            return

        dlg = Gtk.Window()
        title = tf("widgets/django_forms_dialog.py:1229:18", form.name, mth.name)
        dlg.set_title(title)
        dlg.set_default_size(880, 720)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, title)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        outer.append(Gtk.Label(
            label=t("widgets/django_forms_dialog.py:1238:18"),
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
            # Écriture (parsing + réinsertion AST) + relecture du fichier sur
            # un thread d'arrière-plan (async_utils.run_async) : jamais de
            # disque touché sur le thread GTK. Valeurs widget (nœuds édités,
            # imports en attente) extraites ici, avant tout passage en fond.
            nodes = editor.get_nodes()
            pending_imports = list(editor.pending_imports)

            def _work():
                rewrite_method_body(form, mth.name, nodes)
                added: list[str] = []
                import_error: Exception | None = None
                if pending_imports:
                    try:
                        added = ensure_imports_in_file(form.source_file, pending_imports)
                    except Exception as exc:
                        import_error = exc
                updated = _parse_forms_from_file(form.source_file)
                return added, import_error, updated

            def _on_done(result):
                added, import_error, updated = result
                rel = form.source_file.relative_to(self.project_root) if self.project_root else form.source_file
                self.log(tf("widgets/django_forms_dialog.py:r:1299:25", form.name, mth.name, rel))
                if import_error is not None:
                    self.log(tf("widgets/django_forms_dialog.py:r:1301:29", type(import_error).__name__, import_error, ', '.join(pending_imports)))
                else:
                    if added:
                        self.log(tf("widgets/django_forms_dialog.py:r:1305:33", rel, ', '.join(added)))
                    editor.pending_imports.clear()
                self._forms_by_file[str(form.source_file)] = updated
                for upd in updated:
                    if upd.name == form.name:
                        self._select_form(upd)
                        break
                dlg.close()

            def _on_error(exc):
                btn_save.set_sensitive(True)
                status_lbl.set_label(tf("widgets/django_forms_dialog.py:1297:39", type(exc).__name__, exc))

            btn_save.set_sensitive(False)
            status_lbl.set_label(t("widgets/django_forms_dialog.py:1300:34"))
            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_forms_dialog.py:1306:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/django_forms_dialog.py:1309:35"))
        btn_save.add_css_class("suggested-action")
        btn_save.connect("clicked", _on_save)
        btn_row.append(btn_cancel)
        btn_row.append(btn_save)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    # ── Section lien modèle (ModelForm uniquement) ────────────────────────────

    def _build_model_link_section(self, form: FormDef):
        frame = Gtk.Frame(label=t("widgets/django_forms_dialog.py:1322:33"))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(inner, 8)
        frame.set_child(inner)
        self._editor_box.append(frame)

        meta = form.meta

        # Modèle lié
        row = Gtk.Box(spacing=8)
        row.append(Gtk.Label(label=t("widgets/django_forms_dialog.py:1332:36"), xalign=0))
        model_names = sorted(self._models_index.keys())
        self._model_dd = Gtk.DropDown.new_from_strings(model_names or [t("widgets/django_forms_dialog.py:g:1331:71")])
        if meta and meta.model_name in model_names:
            self._model_dd.set_selected(model_names.index(meta.model_name))
        self._model_dd.set_hexpand(True)
        self._model_dd.connect("notify::selected", self._on_model_changed)
        row.append(self._model_dd)

        # Bouton navigation → Model Editor
        btn_goto = Gtk.Button( icon_name="applications-development-symbolic")
        btn_goto.set_tooltip_text(t("widgets/django_forms_dialog.py:1343:35"))
        btn_goto.connect("clicked", self._on_goto_model)
        row.append(btn_goto)
        inner.append(row)

        # Statut synchronisation
        self._sync_label = Gtk.Label(xalign=0)
        self._sync_label.add_css_class("dim-label")
        self._refresh_sync_label(form)
        inner.append(self._sync_label)

        # fields spec
        row2 = Gtk.Box(spacing=8)
        row2.append(Gtk.Label(label=t("widgets/django_forms_dialog.py:1356:37"), xalign=0))
        self._fields_spec_entry = Gtk.Entry(
            text=meta.fields_spec if meta else "__all__"
        )
        self._fields_spec_entry.set_hexpand(True)
        self._fields_spec_entry.set_placeholder_text(t('widgets/django_forms_dialog.py:1361:54'))
        self._fields_spec_entry.connect("changed", lambda *_: self._update_preview())
        row2.append(self._fields_spec_entry)
        inner.append(row2)

        # exclude
        row3 = Gtk.Box(spacing=8)
        row3.append(Gtk.Label(label=t("widgets/django_forms_dialog.py:1368:37"), xalign=0))
        self._exclude_entry = Gtk.Entry(
            text=", ".join(meta.exclude) if meta else ""
        )
        self._exclude_entry.set_hexpand(True)
        self._exclude_entry.set_placeholder_text(t("widgets/django_forms_dialog.py:1373:50"))
        self._exclude_entry.connect("changed", lambda *_: self._update_preview())
        row3.append(self._exclude_entry)
        inner.append(row3)

    def _build_graph_diagnostics_section(self, form: FormDef):
        """Diagnostics du graphe global (§178/§179) pour ce formulaire :
        champ de Meta.fields absent du modèle, champ sans équivalent, etc.
        N'apparaît que si control_panel.py a fourni un project_graph, et
        seulement s'il y a quelque chose à signaler."""
        if not self.project_graph:
            return
        diags = [d for d in self.project_graph.diagnostics_for_file(form.source_file)
                 if d.link == "models->forme" and d.line == form.line_start]
        if not diags:
            return
        frame = Gtk.Frame(label=t("widgets/django_forms_dialog.py:1389:33"))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)
        self._editor_box.append(frame)
        icon = {"error": "❌", "warning": "⚠️", "info": "ℹ️"}
        for d in diags:
            inner.append(Gtk.Label(
                label=f"{icon.get(d.severity, '•')} {d.message}",
                xalign=0, wrap=True))

    def _refresh_sync_label(self, form: FormDef):
        if not hasattr(self, "_sync_label"):
            return
        if form.model_ref is None:
            self._sync_label.set_label(t("widgets/django_forms_dialog.py:1404:40"))
        else:
            self._sync_label.set_label(tf("widgets/django_forms_dialog.py:1406:41", form.model_ref.name))

    def _on_model_changed(self, dd, *_):
        model_names = sorted(self._models_index.keys())
        idx = dd.get_selected()
        if 0 <= idx < len(model_names):
            name = model_names[idx]
            if self._active_form:
                self._active_form.model_ref = self._models_index.get(name)
                if self._active_form.meta:
                    self._active_form.meta.model_name = name
                self._refresh_sync_label(self._active_form)
        self._update_preview()

    def _on_goto_model(self, *_):
        """Ouvre DjangoModelsDialog sur le modèle lié — navigation bidirectionnelle."""
        if not self._active_form or not self._active_form.model_ref:
            return
        from .django_models_dialog import DjangoModelsDialog
        dlg = DjangoModelsDialog(self.get_root(), self.project_root, self.log)
        # Pré-sélectionner le modèle lié (callback idle à usage unique : on
        # renvoie toujours False, jamais le résultat de l'appel — cf. bug
        # corrigé dans open_and_select_model pour le même patron).
        model_ref = self._active_form.model_ref

        def _do_select(d=dlg, m=model_ref):
            d._select_model(m)
            return False

        GLib.idle_add(_do_select)
        dlg.present()

    # ── Section champs ────────────────────────────────────────────────────────

    def _build_fields_section(self, form: FormDef):
        n = len(form.form_fields)
        frame = Gtk.Frame(label=tf("widgets/django_forms_dialog.py:1442:34", n))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)
        self._editor_box.append(frame)

        self._field_rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        inner.append(self._field_rows_box)
        self._field_widgets: list[dict] = []

        for ff in form.form_fields:
            self._add_form_field_row(ff)

        # Champs du modèle NON utilisés → affichage informatif
        if form.is_model_form and form.model_ref:
            active_names = {ff.name for ff in form.form_fields}
            unused = [
                mf for mf in form.model_ref.fields
                if mf.name not in active_names
                and mf.field_type not in {"AutoField", "BigAutoField", "SmallAutoField"}
            ]
            if unused:
                sep = Gtk.Separator(); sep.set_margin_top(4); sep.set_margin_bottom(4)
                inner.append(sep)
                inner.append(Gtk.Label(
                    label=t("widgets/django_forms_dialog.py:1467:27"),
                    xalign=0, css_classes=["dim-label"],
                ))
                for mf in unused:
                    self._add_unused_model_field_row(inner, mf, form)

        btn_add = Gtk.Button( icon_name="list-add-symbolic")
        btn_add.set_tooltip_text(t("widgets/django_forms_dialog.py:1474:34"))
        btn_add.connect("clicked", lambda *_: self._add_form_field_row())
        inner.append(btn_add)

    def _add_form_field_row(self, ff: FormFieldDef | None = None):
        ff = ff or FormFieldDef(
            name="", form_field_type="CharField", widget="TextInput",
            source=FieldSource.CUSTOM, model_field=None,
        )

        row = Gtk.Box(spacing=6)

        # Icône provenance
        src_icon = SOURCE_ICON.get(ff.source, "⚠")
        src_lbl = Gtk.Label(label=src_icon)
        src_lbl.set_tooltip_text(t_const(SOURCE_LABEL.get(ff.source, ""), "widgets/django_forms_dialog.py"))
        row.append(src_lbl)

        # Nom
        name_entry = Gtk.Entry(text=ff.name)
        name_entry.set_placeholder_text("nom_champ")
        name_entry.set_hexpand(True)
        is_generated = ff.source == FieldSource.MODEL_GENERATED
        name_entry.set_sensitive(not is_generated)
        name_entry.connect("changed", lambda *_: self._update_preview())
        row.append(name_entry)

        # Type form field
        dd = Gtk.DropDown.new_from_strings(FORM_FIELD_TYPES)
        if ff.form_field_type in FORM_FIELD_TYPES:
            dd.set_selected(FORM_FIELD_TYPES.index(ff.form_field_type))
        dd.set_sensitive(not is_generated or ff.override)
        dd.connect("notify::selected", lambda *_: self._update_preview())
        row.append(dd)

        # Widget
        wdd = Gtk.DropDown.new_from_strings(WIDGET_TYPES)
        eff_widget = ff.widget or "TextInput"
        if eff_widget in WIDGET_TYPES:
            wdd.set_selected(WIDGET_TYPES.index(eff_widget))
        wdd.connect("notify::selected", lambda *_: self._update_preview())
        row.append(wdd)

        # Indicateur surcharge pour les champs générés
        if is_generated:
            override_btn = Gtk.CheckButton(label=t("widgets/django_forms_dialog.py:1519:50"))
            override_btn.set_active(ff.override)

            def _toggle_override(btn, f=ff, _dd=dd, _wdd=wdd):
                f.override = btn.get_active()
                _dd.set_sensitive(f.override)
                _wdd.set_sensitive(f.override)
                self._update_preview()

            override_btn.connect("toggled", _toggle_override)
            row.append(override_btn)

        w = {"row": None, "name": name_entry, "type_dd": dd, "widget_dd": wdd, "ff": ff}

        def _confirm_remove(*_):
            if ff.source == FieldSource.MODEL_GENERATED:
                dlg = Adw.MessageDialog(
                    transient_for=self,
                    heading=t("widgets/django_forms_dialog.py:1537:29"),
                    body=tf("widgets/django_forms_dialog.py:g:1537:25", ff.name),
                )
                dlg.add_response("cancel", t("widgets/django_forms_dialog.py:g:1539:43"))
                dlg.add_response("remove", t("widgets/django_forms_dialog.py:v:1558:43"))
                dlg.set_response_appearance("remove", Adw.ResponseAppearance.DESTRUCTIVE)

                def _on_resp(d, resp):
                    if resp == "remove":
                        _do_remove()
                    d.close()

                dlg.connect("response", _on_resp)
                dlg.present()
            else:
                _do_remove()

        def _do_remove():
            self._field_widgets.remove(w)
            self._field_rows_box.remove(w["row"])
            self._update_preview()

        del_tooltip = (t("widgets/django_forms_dialog.py:v:1576:23")
                       if is_generated else t("widgets/django_forms_dialog.py:v:1577:44"))
        wrapper = build_node_row("🏷", row, on_delete=_confirm_remove,
                                  delete_tooltip=del_tooltip)
        w["row"] = wrapper

        self._field_widgets.append(w)
        self._field_rows_box.append(wrapper)

    def _add_unused_model_field_row(
        self, container: Gtk.Box, mf: FieldDef, form: FormDef
    ):
        """Affiche un champ du modèle non utilisé, avec bouton pour l'ajouter."""
        row = Gtk.Box(spacing=6)
        ff_type, widget = MODEL_TO_FORM_FIELD.get(mf.field_type, ("CharField", "TextInput"))
        lbl = Gtk.Label(
            label=f"✕ {mf.name}  [{mf.field_type} → {ff_type}]",
            xalign=0, css_classes=["dim-label"],
        )
        lbl.set_hexpand(True)
        row.append(lbl)

        btn_add = Gtk.Button( icon_name="list-add-symbolic")
        btn_add.set_tooltip_text(t("widgets/django_forms_dialog.py:1583:34"))

        def _add_field(*_, _mf=mf, _fft=ff_type, _w=widget):
            new_ff = FormFieldDef(
                name=_mf.name, form_field_type=_fft, widget=_w,
                source=FieldSource.MODEL_GENERATED, model_field=_mf,
            )
            self._add_form_field_row(new_ff)
            container.remove(row)
            self._update_preview()

        btn_add.connect("clicked", _add_field)
        row.append(btn_add)
        container.append(row)

    # ── Section Meta ──────────────────────────────────────────────────────────

    def _build_meta_section(self, form: FormDef):
        """Widgets Meta (seulement si ModelForm ; les widgets overrides)."""
        if not form.is_model_form:
            return
        frame = Gtk.Frame(label=t("widgets/django_forms_dialog.py:1604:33"))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)
        self._editor_box.append(frame)

        self._widget_rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        inner.append(self._widget_rows_box)
        self._widget_rows: list[dict] = []

        if form.meta:
            for fname, wgt in form.meta.widgets_overrides.items():
                self._add_widget_override_row(fname, wgt)

        btn_add = Gtk.Button( icon_name="list-add-symbolic")
        btn_add.set_tooltip_text(t("widgets/django_forms_dialog.py:1619:34"))
        btn_add.connect("clicked", lambda *_: self._add_widget_override_row())
        inner.append(btn_add)

    def _add_widget_override_row(self, fname: str = "", widget: str = ""):
        row = Gtk.Box(spacing=6)
        fname_entry = Gtk.Entry(text=fname, placeholder_text="nom_champ")
        fname_entry.set_size_request(150, -1)
        fname_entry.connect("changed", lambda *_: self._update_preview())
        row.append(fname_entry)

        wdd = Gtk.DropDown.new_from_strings(WIDGET_TYPES)
        clean = widget.replace("forms.", "").split("(")[0]
        if clean in WIDGET_TYPES:
            wdd.set_selected(WIDGET_TYPES.index(clean))
        wdd.connect("notify::selected", lambda *_: self._update_preview())
        row.append(wdd)

        w = {"row": None, "fname": fname_entry, "widget": wdd}

        def _remove():
            self._widget_rows.remove(w)
            self._widget_rows_box.remove(w["row"])
            self._update_preview()

        wrapper = build_node_row("🧩", row, on_delete=_remove)
        w["row"] = wrapper
        self._widget_rows.append(w)
        self._widget_rows_box.append(wrapper)

    # ── Section Autres attributs ─────────────────────────────────────────────

    def _build_other_attrs_section(self, form: FormDef):
        if not form.other_attributes:
            self._other_attr_widgets: list[dict] = []
            return
        frame = Gtk.Frame(label=tf("widgets/django_forms_dialog.py:1655:34", len(form.other_attributes)))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)
        inner.append(Gtk.Label(
            label=t("widgets/django_forms_dialog.py:1660:18"),
            xalign=0, wrap=True, css_classes=["dim-label"],
        ))
        self._other_attr_rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        inner.append(self._other_attr_rows_box)
        self._other_attr_widgets = []
        for k, v in form.other_attributes.items():
            self._add_other_attr_row(k, v)
        self._editor_box.append(frame)

    def _add_other_attr_row(self, name: str, value: str):
        row = Gtk.Box(spacing=6)
        key_entry = Gtk.Entry(text=name, editable=False, hexpand=False)
        key_entry.set_size_request(160, -1)
        val_entry = Gtk.Entry(text=value)
        val_entry.set_hexpand(True)
        row.append(key_entry)
        row.append(Gtk.Label(label="="))
        row.append(val_entry)

        w = {"row": None, "name": name, "val": val_entry, "deleted": False}

        def _remove():
            w["deleted"] = True
            self._other_attr_rows_box.remove(w["row"])

        wrapper = build_node_row("🔩", row, on_delete=_remove)
        w["row"] = wrapper
        self._other_attr_widgets.append(w)
        self._other_attr_rows_box.append(wrapper)

    def _read_other_attributes(self) -> dict:
        result = {}
        for w in getattr(self, "_other_attr_widgets", []):
            if w["deleted"]:
                continue
            v = w["val"].get_text().strip()
            if v:
                result[w["name"]] = v
        return result

    # ── Section Éléments atypiques ───────────────────────────────────────────

    def _build_extra_section(self, form: FormDef):
        if not form.extra_stmts:
            self._extra_widgets: list[dict] = []
            return
        frame = Gtk.Frame(label=tf("widgets/django_forms_dialog.py:1709:34", len(form.extra_stmts)))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)
        inner.append(Gtk.Label(
            label=t("widgets/django_forms_dialog.py:1714:18"),
            xalign=0, wrap=True, css_classes=["dim-label"],
        ))
        self._extra_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        inner.append(self._extra_box)
        self._extra_widgets = []
        for lineno, src in form.extra_stmts:
            self._add_extra_row(lineno, src)
        self._editor_box.append(frame)

    def _add_extra_row(self, lineno: int, src: str):
        row_box, state = build_extra_stmt_row(
            self, lineno, src,
            on_change=self._update_preview,
            on_delete=lambda: self._remove_extra_row(state),
            open_dependency_picker=lambda receive: open_dependency_picker(
                self, self.project_root,
                log_callback=self.log, ai_engine=self.ai_engine,
                include_project_sources=True,
                on_insert_code=receive,
            ),
            log=self.log,
        )
        self._extra_widgets.append({"row": row_box, "state": state})
        self._extra_box.append(row_box)

    def _remove_extra_row(self, state):
        w = next((w for w in self._extra_widgets if w["state"] is state), None)
        if w is None:
            return
        self._extra_widgets.remove(w)
        self._extra_box.remove(w["row"])
        self._update_preview()

    def _read_extra_stmts(self) -> list:
        return [(w["state"]["lineno"], w["state"]["src"]) for w in self._extra_widgets]

    # ── Lecture widgets → FormDef ─────────────────────────────────────────────

    def _read_form_from_widgets(self) -> FormDef | None:
        f = self._active_form
        if f is None:
            return None

        # Docstring
        buf = self._docstring_view.get_buffer()
        doc_txt = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False).strip()
        f.docstring = doc_txt or None

        # Champs
        f.form_fields = []
        for w in self._field_widgets:
            name = w["name"].get_text().strip()
            if not name:
                continue
            ft = FORM_FIELD_TYPES[w["type_dd"].get_selected()]
            wgt = WIDGET_TYPES[w["widget_dd"].get_selected()]
            ff = w["ff"]
            ff.name = name
            ff.form_field_type = ft
            ff.widget = wgt
            f.form_fields.append(ff)

        # Meta
        if f.is_model_form and f.meta:
            f.meta.fields_spec = self._fields_spec_entry.get_text().strip()
            exc_txt = self._exclude_entry.get_text().strip()
            f.meta.exclude = [e.strip() for e in exc_txt.split(",") if e.strip()]
            f.meta.widgets_overrides = {}
            for w in self._widget_rows:
                fn = w["fname"].get_text().strip()
                wt = WIDGET_TYPES[w["widget"].get_selected()]
                if fn:
                    f.meta.widgets_overrides[fn] = f"forms.{wt}()"

        # Autres attributs
        f.other_attributes = self._read_other_attributes() if hasattr(self, "_other_attr_widgets") else f.other_attributes

        # Éléments atypiques
        f.extra_stmts = self._read_extra_stmts() if hasattr(self, "_extra_widgets") else f.extra_stmts

        return f

    # ── Aperçu ────────────────────────────────────────────────────────────────

    def _update_preview(self):
        pass  # aperçu du code généré retiré (déjà visualisable dans l'éditeur de blocs)


    # ── Enregistrement ────────────────────────────────────────────────────────

    def _on_save(self, *_):
        # Lecture des widgets sur le thread GTK (obligatoire), puis écriture
        # + relecture du fichier sur un thread d'arrière-plan
        # (async_utils.run_async) : jamais de disque touché sur le thread
        # GTK.
        f = self._read_form_from_widgets()
        if f is None:
            return

        def _work():
            _write_form_to_file(f)
            updated = _parse_forms_from_file(f.source_file)
            for uf in updated:
                _resolve_form_fields(uf, self._models_index)
            return updated

        def _on_done(updated):
            rel = f.source_file.relative_to(self.project_root)
            msg = tf("widgets/django_forms_dialog.py:r:1839:18", f.name, rel)
            self._status_line.set_label(msg)
            self.log(msg)
            self._forms_by_file[str(f.source_file)] = updated
            for uf in updated:
                if uf.name == f.name:
                    self._active_form = uf
                    break
            self._btn_save.set_sensitive(True)

        def _on_error(exc):
            err = tf("widgets/django_forms_dialog.py:r:1850:18", type(exc).__name__, exc)
            self._status_line.set_label(err)
            self.log(err)
            self._btn_save.set_sensitive(True)

        self._btn_save.set_sensitive(False)
        self._status_line.set_label(t("widgets/django_forms_dialog.py:1841:37"))
        run_async(_work, on_done=_on_done, on_error=_on_error)
