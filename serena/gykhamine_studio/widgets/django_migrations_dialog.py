"""Analyseur / constructeur visuel de migrations Django — Serena
============================================================================
Même patron que DjangoUrlsEditorDialog / DjangoViewsBuilderDialog /
DjangoAdminBuilderDialog déjà présents dans le Control Panel : détection
automatique du projet (réutilise widgets/django_project_utils.py), analyse
en lecture seule via `ast` (réutilise widgets/django_models_dialog.py pour
les Models — un seul système de parsing de Models dans tout le projet,
jamais deux, conformément au cahier des charges de cette fonctionnalité).

Portée de la version V1 (lecture seule) :
  • Découverte des apps, des fichiers de migration et des Models (§5 à §14
    du cahier des charges fourni : « Constructeur visuel et analyseur de
    migrations Django »).
  • Analyse AST de chaque migration : dependencies / operations / replaces
    / initial / atomic (§9, §10, §22).
  • Reconstruction du graphe de dépendances RÉEL (jamais déduit du seul
    ordre numérique, §17) : feuilles par app, conflits (feuilles multiples,
    §61/§73), dépendances circulaires (§62), dépendances non résolues —
    fichier de dépendance introuvable, dépendance swappable (§21), tuple
    non standard (§74).
  • Détection des références implicites vers d'autres Models via les
    champs relationnels imbriqués dans les opérations (ForeignKey /
    OneToOneField / ManyToManyField, §20) — analyse AST du nœud de
    l'opération, jamais une recherche texte naïve.
  • Liaison Model ↔ Migration dans les deux sens (§15/§16/§68/§69) et
    détection heuristique de champs de Model non retrouvés dans une
    migration connue (§60, avertissement, jamais une correction automatique).
  • Interface en 3 onglets façon §76 : « Apps & Migrations », « Models &
    Graphe » (Models + graphe de dépendances dessiné/zoomable côte à côte),
    « Détails & Alertes » (sous-onglets Détails / Alertes, §79/§80).
  • Mode simple (description en français de chaque opération, §81) et
    mode avancé (kwargs bruts issus de l'AST, §82).

Portée ajoutée en V2 (écriture, §25/§87) :
  • generate_migration_file() traduit les avertissements heuristiques de
    find_missing_migrations() (§60) en un NOUVEAU fichier de migration —
    CreateModel pour un Model sans migration connue, AddField pour un champ
    manquant sur un Model déjà migré. Même patron que append_new_view /
    append_new_model : recette volontairement simple (types de champs et
    kwargs déjà représentables par django_models_dialog.py uniquement),
    vérifiée par ast.parse() avant écriture, jamais une devinette.
  • Bouton « Générer la migration » par app dans l'onglet Alertes,
    uniquement quand l'app n'a ni conflit de feuilles ni dépendance
    circulaire/introuvable (sinon le bouton est absent et le message
    invite à résoudre le graphe manuellement d'abord — §85 : jamais de
    correction automatique d'un état déjà incohérent).

RÈGLE DE SÉCURITÉ (§85, toujours respectée à la lettre) : cet outil ne
modifie et ne supprime JAMAIS un fichier de migration existant, et
n'exécute JAMAIS migrate / flush / makemigrations — ces actions restent
des commandes terminal explicites dans le panneau de contrôle, jamais un
clic dans cet éditeur. La seule écriture possible est la CRÉATION d'un
nouveau fichier de migration (et, si nécessaire, du dossier migrations/ +
son __init__.py s'ils n'existent pas encore pour une app qui n'a jamais
été migrée) — jamais une édition d'un fichier déjà présent sur le disque.
"""
from __future__ import annotations
from ..i18n import t, tf, t_const
import ast
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gdk

from ..config import global_log, set_margins, enable_window_controls
from ..ui_icons import tab_label_box, icon_toggle_button, set_icon_label
from ..async_utils import run_async, StaleGuard
from .django_project_utils import find_local_apps
from .nocode.builder_layout import bound_width
from .django_models_dialog import (
    DjangoModelsDialog, _find_model_files, _parse_models_from_file, ModelDef, FieldDef,
    RELATION_TYPES,
)


# ── Structures de données (§9, §12) ──────────────────────────────────────────

@dataclass
class MigrationOperation:
    op_type: str
    kwargs: dict[str, Any] = field(default_factory=dict)
    raw: str = ""
    model_name: str = ""
    field_name: str = ""
    implicit_refs: list[str] = field(default_factory=list)


@dataclass
class MigrationSchema:
    app: str
    name: str
    number: str
    file: Path
    dependencies: list[tuple[str, str]]
    operations: list[MigrationOperation]
    replaces: list[tuple[str, str]]
    initial: bool
    atomic: bool
    status: str = "ok"          # "ok" | "unknown" (fichier illisible/non standard, §74)
    raw_src: str = ""


NodeKey = tuple[str, str]   # (app, migration_name)


# ── Opérations reconnues (§10) — sert d'abord à l'affichage « mode simple »,
# une opération absente de ce dictionnaire reste analysée normalement,
# simplement affichée comme « personnalisée » plutôt que traduite. ─────────

_OP_LABELS_FR = {
    "CreateModel":            "Crée le modèle « {model} »",
    "DeleteModel":            "Supprime le modèle « {model} »",
    "RenameModel":            "Renomme le modèle « {old} » → « {new} »",
    "AddField":               "Ajoute le champ « {field} » à « {model} »",
    "RemoveField":            "Supprime le champ « {field} » de « {model} »",
    "AlterField":             "Modifie le champ « {field} » de « {model} »",
    "RenameField":            "Renomme le champ « {old} » → « {new} » sur « {model} »",
    "AddIndex":                "Ajoute un index sur « {model} »",
    "RemoveIndex":             "Supprime un index sur « {model} »",
    "RenameIndex":             "Renomme un index sur « {model} »",
    "AddConstraint":           "Ajoute une contrainte sur « {model} »",
    "RemoveConstraint":        "Supprime une contrainte sur « {model} »",
    "AlterModelOptions":       "Modifie les options (Meta) de « {model} »",
    "AlterModelManagers":      "Modifie les managers de « {model} »",
    "AlterModelTable":         "Modifie le nom de table de « {model} »",
    "RunPython":               "Exécute du code Python personnalisé",
    "RunSQL":                  "Exécute du SQL personnalisé",
    "SeparateDatabaseAndState": "Opération séparée état / base de données",
}

_RELATION_FIELD_NAMES = {"ForeignKey", "OneToOneField", "ManyToManyField"}


def describe_operation_fr(op: MigrationOperation) -> str:
    """Traduction lisible d'une opération (§81 — mode simple)."""
    tmpl = t_const(_OP_LABELS_FR.get(op.op_type) or "", "widgets/django_migrations_dialog.py") or None
    if not tmpl:
        return t_const("Opération personnalisée : {0}", "widgets/django_migrations_dialog.py").format(op.op_type)
    old = op.kwargs.get("old_name") or op.kwargs.get("_arg0", "")
    new = op.kwargs.get("new_name") or op.kwargs.get("_arg1", "")
    try:
        return tmpl.format(model=op.model_name or "?", field=op.field_name or "?",
                            old=old, new=new)
    except Exception:
        return f"{op.op_type} ({op.model_name})"


# ── Parsing AST d'un fichier de migration (§8, §9, §10, §18, §20) ──────────

def _const_str(node) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _const_val(node):
    return node.value if isinstance(node, ast.Constant) else None


def _kwarg_display(node) -> Any:
    """Valeur scalaire directe si simple (§13), sinon la source dépliée
    (tronquée) pour rester lisible en mode avancé — jamais une exception."""
    if isinstance(node, ast.Constant):
        return node.value
    try:
        s = ast.unparse(node)
    except Exception:
        s = "<?>"
    return s if len(s) <= 200 else s[:197] + "…"


def _parse_dependencies(value_node) -> list[tuple[str, str]]:
    """§18/§21 : tuples (app, migration) normaux, ou
    migrations.swappable_dependency(...) (repéré via app="__swappable__"),
    ou toute autre forme non standard (app="__unknown__") — jamais ignorée
    silencieusement, toujours conservée pour affichage (§74)."""
    deps: list[tuple[str, str]] = []
    if isinstance(value_node, (ast.List, ast.Tuple)):
        for el in value_node.elts:
            if isinstance(el, ast.Tuple) and len(el.elts) == 2:
                a, b = _const_str(el.elts[0]), _const_str(el.elts[1])
                deps.append((a or "__unknown__", b or ast.unparse(el)))
            elif isinstance(el, ast.Call):
                deps.append(("__swappable__", ast.unparse(el)))
            else:
                deps.append(("__unknown__", ast.unparse(el)))
    return deps


def _find_implicit_refs(call: ast.Call) -> list[str]:
    """§20 : parcourt l'AST de l'opération (pas une regex sur du texte) à la
    recherche de ForeignKey/OneToOneField/ManyToManyField imbriqués, et en
    extrait la cible via `to=` ou le premier positionnel. "self" (référence
    au modèle courant) est ignoré : ce n'est pas une dépendance externe."""
    out: list[str] = []
    for node in ast.walk(call):
        if not isinstance(node, ast.Call):
            continue
        fname = (node.func.attr if isinstance(node.func, ast.Attribute)
                  else node.func.id if isinstance(node.func, ast.Name) else "")
        if fname not in _RELATION_FIELD_NAMES:
            continue
        target_node = next((kw.value for kw in node.keywords if kw.arg == "to"), None)
        if target_node is None and node.args:
            target_node = node.args[0]
        target = _const_str(target_node) if target_node is not None else None
        if target and target.lower() != "self" and "." in target and target not in out:
            out.append(target)
    return out


def _parse_operation(call: ast.Call) -> MigrationOperation | None:
    if isinstance(call.func, ast.Attribute):
        op_type = call.func.attr
    elif isinstance(call.func, ast.Name):
        op_type = call.func.id
    else:
        return None
    kwargs: dict[str, Any] = {}
    for kw in call.keywords:
        if kw.arg:
            kwargs[kw.arg] = _kwarg_display(kw.value)
    for i, a in enumerate(call.args):
        kwargs.setdefault(f"_arg{i}", _kwarg_display(a))
    model_name = str(kwargs.get("model_name") or kwargs.get("name") or "")
    field_name = ""
    if op_type in {"AddField", "RemoveField", "AlterField"}:
        field_name = str(kwargs.get("name", ""))
    elif op_type == "RenameField":
        field_name = str(kwargs.get("new_name") or kwargs.get("_arg2", ""))
    return MigrationOperation(
        op_type=op_type, kwargs=kwargs, raw=ast.unparse(call),
        model_name=model_name, field_name=field_name,
        implicit_refs=_find_implicit_refs(call),
    )


def parse_migration_file(py_file: Path, app: str) -> MigrationSchema | None:
    try:
        src = py_file.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(src, filename=str(py_file))
    except Exception:
        return None
    cls_node = next((n for n in tree.body
                      if isinstance(n, ast.ClassDef) and n.name == "Migration"), None)
    if cls_node is None:
        return None

    dependencies: list[tuple[str, str]] = []
    operations: list[MigrationOperation] = []
    replaces: list[tuple[str, str]] = []
    initial, atomic = False, True

    for item in cls_node.body:
        if not (isinstance(item, ast.Assign) and len(item.targets) == 1
                and isinstance(item.targets[0], ast.Name)):
            continue
        key = item.targets[0].id
        if key == "dependencies":
            dependencies = _parse_dependencies(item.value)
        elif key == "operations":
            if isinstance(item.value, (ast.List, ast.Tuple)):
                for el in item.value.elts:
                    if isinstance(el, ast.Call):
                        op = _parse_operation(el)
                        if op:
                            operations.append(op)
        elif key == "replaces":
            replaces = _parse_dependencies(item.value)
        elif key == "initial":
            v = _const_val(item.value)
            initial = bool(v) if v is not None else False
        elif key == "atomic":
            v = _const_val(item.value)
            atomic = bool(v) if v is not None else True

    m = re.match(r"(\d{4,})_", py_file.stem)
    number = m.group(1) if m else "0000"
    return MigrationSchema(app=app, name=py_file.stem, number=number, file=py_file,
                            dependencies=dependencies, operations=operations,
                            replaces=replaces, initial=initial, atomic=atomic, raw_src=src)


# ── Découverte de projet (§5, §6, §8) — réutilise find_local_apps, ne crée
# pas un second système de découverte (règle §4 du cahier des charges). ────

def find_migration_files(project_root: Path) -> dict[str, list[Path]]:
    result: dict[str, list[Path]] = {}
    for app in find_local_apps(project_root):
        mig_dir = app["path"] / "migrations"
        if not mig_dir.is_dir():
            continue
        files = sorted(p for p in mig_dir.glob("*.py") if p.name != "__init__.py")
        if files:
            result[app["name"]] = files
    return result


def load_all_migrations(project_root: Path) -> list[MigrationSchema]:
    out: list[MigrationSchema] = []
    for app_name, files in find_migration_files(project_root).items():
        for f in files:
            m = parse_migration_file(f, app_name)
            out.append(m if m else MigrationSchema(
                app=app_name, name=f.stem, number="0000", file=f,
                dependencies=[], operations=[], replaces=[],
                initial=False, atomic=True, status="unknown"))
    return out


def _app_for_file(apps: list[dict], file: Path) -> str:
    """Retrouve l'app à laquelle appartient un fichier Model, en prenant
    l'app dont le chemin est le plus profond parmi ceux qui contiennent le
    fichier (cas des apps imbriquées, ex. project/apps/shop, §6)."""
    file = file.resolve()
    best, best_depth = "", -1
    for app in apps:
        app_path = Path(app["path"]).resolve()
        try:
            file.relative_to(app_path)
        except ValueError:
            continue
        depth = len(app_path.parts)
        if depth > best_depth:
            best_depth, best = depth, app["name"]
    return best


# ── Graphe de dépendances (§17 à §21, §61 à §63) ────────────────────────────

def build_graph(migrations: list[MigrationSchema]) -> dict:
    nodes: dict[NodeKey, MigrationSchema] = {(m.app, m.name): m for m in migrations}
    dep_edges: dict[NodeKey, list[NodeKey]] = {}
    unresolved: dict[NodeKey, list[tuple[str, str]]] = {}

    for node_key, m in nodes.items():
        resolved, unres = [], []
        for dep_app, dep_name in m.dependencies:
            if dep_app == "__swappable__":
                unres.append(("swappable", dep_name)); continue
            if dep_app == "__unknown__":
                unres.append(("unknown", dep_name)); continue
            target = (dep_app, dep_name)
            if target in nodes:
                resolved.append(target)
            else:
                unres.append(("missing", f"{dep_app}.{dep_name}"))
        dep_edges[node_key] = resolved
        unresolved[node_key] = unres

    dependents: dict[NodeKey, list[NodeKey]] = {k: [] for k in nodes}
    for node_key, deps in dep_edges.items():
        for d in deps:
            dependents.setdefault(d, []).append(node_key)

    # Feuilles par app (§17) : migrations qui ne sont la dépendance d'AUCUNE
    # autre migration de la MÊME app — jamais déduit du seul numéro (§17).
    leaves_by_app: dict[str, list[NodeKey]] = {}
    for node_key in nodes:
        app = node_key[0]
        is_leaf = not any(dp[0] == app for dp in dependents.get(node_key, []))
        if is_leaf:
            leaves_by_app.setdefault(app, []).append(node_key)
    conflicts = {app: leaves for app, leaves in leaves_by_app.items() if len(leaves) > 1}

    # Dépendances circulaires (§62) — DFS complet, coloration 3 états.
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {k: WHITE for k in nodes}
    cycle_nodes: set[NodeKey] = set()

    def _visit(n: NodeKey, stack: list[NodeKey]):
        color[n] = GRAY
        stack.append(n)
        for d in dep_edges.get(n, []):
            if color.get(d) == GRAY:
                cycle_nodes.update(stack[stack.index(d):])
            elif color.get(d) == WHITE:
                _visit(d, stack)
        stack.pop()
        color[n] = BLACK

    for n in list(nodes):
        if color[n] == WHITE:
            _visit(n, [])

    # Orphelines (§61) : non atteignables en remontant les dépendances
    # résolues depuis une feuille — cas résiduel une fois conflits et
    # dépendances cassées (missing/unknown/swappable) traités à part.
    all_leaves = [l for ls in leaves_by_app.values() for l in ls]
    reachable: set[NodeKey] = set()
    stack = list(all_leaves)
    while stack:
        n = stack.pop()
        if n in reachable:
            continue
        reachable.add(n)
        stack.extend(dep_edges.get(n, []))
    orphans = [n for n in nodes if n not in reachable and n not in cycle_nodes]

    return {
        "nodes": nodes, "dep_edges": dep_edges, "unresolved": unresolved,
        "dependents": dependents, "leaves_by_app": leaves_by_app,
        "conflicts": conflicts, "cycle_nodes": cycle_nodes, "orphans": orphans,
    }


_STATUS_ICON = {"ok": "✅", "conflict": "⚠️", "circular": "🔁", "broken": "🔗💥",
                 "orphan": "👻", "unknown": "❓"}
_STATUS_LABEL_FR = {
    "ok": "OK", "conflict": "Conflit (feuilles multiples)",
    "circular": "Dépendance circulaire", "broken": "Dépendance introuvable",
    "orphan": "Orpheline (déconnectée du graphe)", "unknown": "Fichier non standard",
}


def migration_status(graph: dict, key: NodeKey) -> str:
    if key in graph["cycle_nodes"]:
        return "circular"
    if any(kind == "missing" for kind, _ in graph["unresolved"].get(key, [])):
        return "broken"
    for leaves in graph["conflicts"].values():
        if key in leaves:
            return "conflict"
    if key in graph["orphans"]:
        return "orphan"
    if graph["nodes"][key].status == "unknown":
        return "unknown"
    return "ok"


# ── Liaison Model ↔ Migration (§15, §16, §60) ────────────────────────────────

def link_models_and_migrations(models: list, migrations: list[MigrationSchema]) -> dict:
    """{(app, model_name.lower()): {"creates": (mig, op) | None,
                                     "touches": [(mig, op), ...]}}"""
    by_model: dict[tuple[str, str], dict] = {}
    for m in migrations:
        for op in m.operations:
            if not op.model_name:
                continue
            key = (m.app, op.model_name.lower())
            entry = by_model.setdefault(key, {"creates": None, "touches": []})
            entry["touches"].append((m, op))
            if op.op_type == "CreateModel":
                entry["creates"] = (m, op)
    return by_model


_CREATE_FIELD_RE = re.compile(r'\(\s*["\'](\w+)["\']')


def find_missing_migrations(models: list, by_model: dict, apps: list[dict]) -> list[dict]:
    """§60 : avertissement heuristique — jamais une correction automatique
    (§85). Compare les champs réellement déclarés sur le Model (source de
    vérité, §3) aux champs retrouvés dans les opérations de migration
    connues pour ce Model."""
    warnings: list[dict] = []
    for model in models:
        app = _app_for_file(apps, model.source_file)
        if not app:
            continue
        key = (app, model.name.lower())
        entry = by_model.get(key)
        model_fields = {f.name for f in model.fields}
        if not entry:
            if model_fields:
                warnings.append({"type": "no_migration", "app": app, "model": model.name,
                                   "fields": sorted(model_fields)})
            continue
        migrated_fields: set[str] = set()
        for mig, op in entry["touches"]:
            if op.field_name:
                migrated_fields.add(op.field_name)
            if op.op_type == "CreateModel":
                fields_val = op.kwargs.get("fields", "")
                migrated_fields.update(_CREATE_FIELD_RE.findall(str(fields_val)))
        missing = model_fields - migrated_fields
        if missing:
            warnings.append({"type": "missing_fields", "app": app, "model": model.name,
                               "fields": sorted(missing)})
    return warnings


# ── Génération d'un nouveau fichier de migration (V2, §25/§87) ─────────────
# Jamais une édition d'un fichier existant — uniquement la création d'un
# nouveau fichier, vérifié par ast.parse() avant écriture, même patron que
# django_view_analyzer.append_new_view / django_models_dialog.append_new_model.

class MigrationGenerationError(Exception):
    """Levée quand la génération est refusée (graphe incohérent pour cette
    app, ou rien à générer) — jamais une génération partielle silencieuse."""


def _field_kwargs_parts(f: FieldDef) -> list[str]:
    parts: list[str] = []
    if f.field_type in RELATION_TYPES:
        target = f'"{f.related_model}"' if f.related_model else '"self"'
        parts.append(target)
        if f.field_type != "ManyToManyField":
            parts.append(f"on_delete=models.{f.on_delete}")
    for k, v in f.kwargs.items():
        if isinstance(v, str) and not v.lstrip("-").isdigit():
            parts.append(f'{k}="{v}"')
        else:
            parts.append(f"{k}={v}")
    return parts


def _field_to_migration_tuple(f: FieldDef) -> str:
    """('nom_champ', models.XField(...)) — même rendu de kwargs que
    django_models_dialog._generate_field_code, juste sous forme de tuple
    (format attendu par CreateModel/AddField)."""
    parts = _field_kwargs_parts(f)
    return f'                (\'{f.name}\', models.{f.field_type}({", ".join(parts)})),'


def _create_model_operation(model: ModelDef) -> str:
    lines = [
        f"        migrations.CreateModel(",
        f"            name='{model.name}',",
        f"            fields=[",
        "                ('id', models.BigAutoField(auto_created=True, primary_key=True, "
        "serialize=False, verbose_name='ID')),",
    ]
    for f in model.fields:
        if not f.representable:
            continue
        lines.append(_field_to_migration_tuple(f))
    lines.append("            ],")
    if model.meta_options:
        opts = ", ".join(f"'{k}': {v}" for k, v in model.meta_options.items())
        lines.append(f"            options={{{opts}}},")
    lines.append("        ),")
    return "\n".join(lines)


def _add_field_operation(app: str, model: ModelDef, field_name: str) -> str | None:
    f = next((fd for fd in model.fields if fd.name == field_name and fd.representable), None)
    if f is None:
        return None
    parts = _field_kwargs_parts(f)
    return (
        f"        migrations.AddField(\n"
        f"            model_name='{model.name.lower()}',\n"
        f"            name='{f.name}',\n"
        f"            field=models.{f.field_type}({', '.join(parts)}),\n"
        f"        ),"
    )


def generate_migration_file(
    app: str, apps_info: list[dict], models: list[ModelDef],
    warnings: list[dict], graph: dict,
) -> Path:
    """Génère un NOUVEAU fichier de migration pour `app` à partir des
    avertissements de find_missing_migrations() concernant cette app
    uniquement. Refuse (MigrationGenerationError) si :
      - aucun avertissement pour cette app (rien à générer) ;
      - le graphe de cette app a un conflit de feuilles, une dépendance
        circulaire ou introuvable (§85 : jamais de correction automatique
        d'un état déjà incohérent — l'utilisateur doit d'abord régler ça).
    N'écrit jamais dans un fichier existant : uniquement un fichier neuf."""
    app_dir = next((a["path"] for a in apps_info if a["name"] == app), None)
    if app_dir is None:
        raise MigrationGenerationError(tf("widgets/django_migrations_dialog.py:r:571:39", app))

    if app in graph["conflicts"]:
        raise MigrationGenerationError(
            tf("widgets/django_migrations_dialog.py:r:575:12", app)
        )
    for key in graph["cycle_nodes"] | set(graph["orphans"]):
        if key[0] == app:
            raise MigrationGenerationError(
                tf("widgets/django_migrations_dialog.py:r:581:16", app)
            )
    for key, unres in graph["unresolved"].items():
        if key[0] == app and any(kind == "missing" for kind, _ in unres):
            raise MigrationGenerationError(
                tf("widgets/django_migrations_dialog.py:r:587:16", app)
            )

    app_warnings = [w for w in warnings if w["app"] == app]
    if not app_warnings:
        raise MigrationGenerationError(tf("widgets/django_migrations_dialog.py:r:593:39", app))

    models_by_name = {m.name: m for m in models}
    operations: list[str] = []
    for w in app_warnings:
        model = models_by_name.get(w["model"])
        if model is None:
            continue
        if w["type"] == "no_migration":
            operations.append(_create_model_operation(model))
        else:
            for field_name in w["fields"]:
                op = _add_field_operation(app, model, field_name)
                if op:
                    operations.append(op)

    if not operations:
        raise MigrationGenerationError(
            tf("widgets/django_migrations_dialog.py:r:611:12", app)
        )

    leaves = graph["leaves_by_app"].get(app, [])
    existing_numbers = [int(m.number) for m in graph["nodes"].values()
                         if m.app == app and m.number.isdigit()]
    next_number = f"{(max(existing_numbers) + 1) if existing_numbers else 1:04d}"
    is_initial = not existing_numbers
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    file_name = f"{next_number}_auto_{timestamp}.py"

    dep_lines = "[]"
    if leaves:
        dep_lines = "[\n" + "\n".join(f"        ('{a}', '{n}')," for a, n in leaves) + "\n    ]"

    source = (
        "from django.db import migrations, models\n\n\n"
        "class Migration(migrations.Migration):\n\n"
        f"    initial = {is_initial}\n\n"
        f"    dependencies = {dep_lines}\n\n"
        "    operations = [\n"
        + "\n".join(operations) + "\n"
        "    ]\n"
    )

    # Vérification de compilation avant toute écriture sur disque (même
    # garde-fou que append_new_view / append_new_model).
    ast.parse(source)

    migrations_dir = app_dir / "migrations"
    migrations_dir.mkdir(exist_ok=True)
    init_file = migrations_dir / "__init__.py"
    if not init_file.exists():
        init_file.write_text("", encoding="utf-8")

    target = migrations_dir / file_name
    target.write_text(source, encoding="utf-8")
    return target


def generate_empty_migration_file(app: str, apps_info: list[dict], graph: dict, name_hint: str = "") -> Path:
    """Comble le manque « impossible de créer une migration manuellement,
    uniquement via un écart auto-détecté » : génère un NOUVEAU fichier de
    migration VIDE (`operations = []`, équivalent de `makemigrations
    --empty`) pour `app`, prêt à être rempli à la main (ex. data migration,
    RunPython). Mêmes garde-fous que generate_migration_file (graphe non
    incohérent, jamais d'écriture dans un fichier existant, ast.parse de
    vérification) — seule différence : aucun avertissement requis."""
    app_dir = next((a["path"] for a in apps_info if a["name"] == app), None)
    if app_dir is None:
        raise MigrationGenerationError(tf("widgets/django_migrations_dialog.py:r:662:39", app))

    if app in graph["conflicts"]:
        raise MigrationGenerationError(
            tf("widgets/django_migrations_dialog.py:r:666:12", app)
        )
    for key in graph["cycle_nodes"] | set(graph["orphans"]):
        if key[0] == app:
            raise MigrationGenerationError(
                tf("widgets/django_migrations_dialog.py:r:672:16", app)
            )
    for key, unres in graph["unresolved"].items():
        if key[0] == app and any(kind == "missing" for kind, _ in unres):
            raise MigrationGenerationError(
                tf("widgets/django_migrations_dialog.py:r:678:16", app)
            )

    leaves = graph["leaves_by_app"].get(app, [])
    existing_numbers = [int(m.number) for m in graph["nodes"].values()
                         if m.app == app and m.number.isdigit()]
    next_number = f"{(max(existing_numbers) + 1) if existing_numbers else 1:04d}"
    is_initial = not existing_numbers
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    suffix = re.sub(r"[^a-z0-9_]+", "_", name_hint.strip().lower()).strip("_") if name_hint.strip() else "empty"
    file_name = f"{next_number}_{suffix}_{timestamp}.py"

    dep_lines = "[]"
    if leaves:
        dep_lines = "[\n" + "\n".join(f"        ('{a}', '{n}')," for a, n in leaves) + "\n    ]"

    source = (
        "from django.db import migrations\n\n\n"
        "class Migration(migrations.Migration):\n\n"
        f"    initial = {is_initial}\n\n"
        f"    dependencies = {dep_lines}\n\n"
        "    operations = [\n"
        "        # TODO : ex. migrations.RunPython(...)\n"
        "    ]\n"
    )

    ast.parse(source)  # même garde-fou qu'append_new_view / append_new_model

    migrations_dir = app_dir / "migrations"
    migrations_dir.mkdir(exist_ok=True)
    init_file = migrations_dir / "__init__.py"
    if not init_file.exists():
        init_file.write_text("", encoding="utf-8")

    target = migrations_dir / file_name
    target.write_text(source, encoding="utf-8")
    return target


# ── Widget graphe (dessin Cairo, façon widgets/spectrogram_widget.py) ──────

class MigrationGraphArea(Gtk.DrawingArea):
    NODE_W, NODE_H = 190, 46
    COL_GAP, ROW_GAP = 90, 30
    _COLORS = {
        "ok": "#4aa3df", "conflict": "#e0952f", "circular": "#e05f5f",
        "broken": "#c9524a", "orphan": "#8a8a8a", "unknown": "#c9a227",
    }
    _SELECTED_COLOR = "#7ed957"

    def __init__(self):
        super().__init__()
        self.set_hexpand(True)
        self.set_vexpand(True)
        self.set_draw_func(self._on_draw)
        self._positions: dict[NodeKey, tuple[float, float]] = {}
        self._apps_order: list[str] = []
        self._graph: dict | None = None
        self._selected: NodeKey | None = None
        self.on_pick = None  # callback(node_key) — branché par le dialog parent
        click = Gtk.GestureClick()
        click.connect("pressed", self._on_click)
        self.add_controller(click)

    def set_graph(self, graph: dict):
        self._graph = graph
        self._layout()
        self.queue_draw()

    def set_selected(self, node_key: NodeKey | None):
        self._selected = node_key
        self.queue_draw()

    def _layout(self):
        g = self._graph
        if not g:
            self._positions = {}
            return
        by_app: dict[str, list[NodeKey]] = {}
        for key in g["nodes"]:
            by_app.setdefault(key[0], []).append(key)
        self._apps_order = sorted(by_app)
        positions: dict[NodeKey, tuple[float, float]] = {}
        max_rows = 1
        for col, app in enumerate(self._apps_order):
            keys = sorted(by_app[app], key=lambda k: g["nodes"][k].number)
            max_rows = max(max_rows, len(keys))
            for row, key in enumerate(keys):
                x = 24 + col * (self.NODE_W + self.COL_GAP)
                y = 48 + row * (self.NODE_H + self.ROW_GAP)
                positions[key] = (x, y)
        self._positions = positions
        self.set_content_width(max(48 + len(self._apps_order) * (self.NODE_W + self.COL_GAP), 420))
        self.set_content_height(max(96 + max_rows * (self.NODE_H + self.ROW_GAP), 260))

    @staticmethod
    def _on_draw(self, area, cr, w, h):
        g = self._graph
        if not g:
            return
        cr.select_font_face("Sans")

        # En-têtes de colonnes (apps)
        cr.set_source_rgb(0.62, 0.62, 0.62)
        cr.set_font_size(13)
        for col, app in enumerate(self._apps_order):
            x = 24 + col * (self.NODE_W + self.COL_GAP)
            cr.move_to(x, 28)
            cr.show_text(app)

        # Arêtes (dépendances)
        for key, deps in g["dep_edges"].items():
            if key not in self._positions:
                continue
            x1, y1 = self._positions[key]
            for d in deps:
                if d not in self._positions:
                    continue
                x2, y2 = self._positions[d]
                same_app = d[0] == key[0]
                if same_app:
                    cr.set_source_rgba(0.55, 0.55, 0.55, 1.0)
                else:
                    cr.set_source_rgba(0.35, 0.62, 0.9, 1.0)
                cr.set_line_width(1.6)
                cr.move_to(x2 + self.NODE_W / 2, y2 + self.NODE_H)
                cr.line_to(x1 + self.NODE_W / 2, y1)
                cr.stroke()
                ax, ay = x1 + self.NODE_W / 2, y1
                cr.move_to(ax - 5, ay + 8); cr.line_to(ax, ay); cr.line_to(ax + 5, ay + 8)
                cr.stroke()

        # Nœuds (migrations)
        for key, (x, y) in self._positions.items():
            status = migration_status(g, key)
            color = self._SELECTED_COLOR if key == self._selected else self._COLORS.get(status, "#4aa3df")
            rgba = Gdk.RGBA(); rgba.parse(color)
            cr.set_source_rgba(rgba.red, rgba.green, rgba.blue, 1.0)
            cr.rectangle(x, y, self.NODE_W, self.NODE_H)
            cr.fill()
            cr.set_source_rgb(1, 1, 1)
            cr.set_font_size(11)
            label = g["nodes"][key].name
            if len(label) > 27:
                label = label[:24] + "…"
            cr.move_to(x + 8, y + 18)
            cr.show_text(f"#{g['nodes'][key].number} · {_STATUS_ICON.get(status, '')}")
            cr.move_to(x + 8, y + 34)
            cr.show_text(label)

    def _on_click(self, gesture, n_press, x, y):
        for key, (nx, ny) in self._positions.items():
            if nx <= x <= nx + self.NODE_W and ny <= y <= ny + self.NODE_H:
                self.set_selected(key)
                if self.on_pick:
                    self.on_pick(key)
                return


# ── Dialog principal ──────────────────────────────────────────────────────

def open_and_select_migrations_for_model(parent, project_root, log, app: str, model_name: str,
                                          on_open_in_editor=None):
    """Ouvre DjangoMigrationsDialog et sélectionne directement le modèle
    `model_name` de l'app `app` (§ « gérer le concept Modèle à 100% » —
    jusqu'ici seul le sens Migrations→Modèles existait, voir
    DjangoMigrationsDialog._open_model_by_name). Utilise le nouveau
    paramètre `on_ready` de __init__ (appelé une fois l'analyse ET
    _build_body() terminés) plutôt qu'un scan synchrone : ce dialogue
    analyse TOUT le projet (apps + migrations + modèles) sur un thread
    d'arrière-plan, contrairement à DjangoModelsDialog. Si le modèle n'est
    trouvé dans aucune migration existante, la sélection échoue simplement
    (le dialogue reste ouvert sur sa vue par défaut — jamais d'erreur
    bloquante)."""
    dlg = None

    def _select():
        if dlg is None:
            return
        model = next(
            (m for m in dlg.models if m.name == model_name and m.source_file.parent.name == app),
            None) or next((m for m in dlg.models if m.name == model_name), None)
        if model is not None:
            dlg._select_model(app, model)

    from ..nav_router import reuse
    dlg, fresh = reuse(("migrations", str(project_root)), lambda: DjangoMigrationsDialog(
        parent, project_root, log, on_open_in_editor=on_open_in_editor, on_ready=_select))
    if not fresh and getattr(dlg, "models", None):
        _select()  # dialogue déjà prêt : on_ready ne sera pas rappelé
    dlg.present()
    return dlg


class DjangoMigrationsDialog(Gtk.Window):
    """Explorateur/analyseur visuel des migrations Django d'un projet
    (§76), en 3 onglets : Apps & Migrations, Models & Graphe, Détails &
    Alertes. Analyse toujours en lecture seule ; génération de nouveaux
    fichiers de migration possible depuis l'onglet Alertes — jamais
    d'édition d'un fichier existant, jamais de migrate/makemigrations (§85)."""

    def __init__(self, parent, project_root: Path | None, log_callback=None,
                 on_open_in_editor=None, on_ready=None):
        super().__init__()
        self.set_default_size(1180, 820)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, "🪜 Migrations Django")

        self.log = log_callback or global_log
        self.project_root = project_root
        self.on_open_in_editor = on_open_in_editor
        # Callback optionnel appelé une fois l'analyse ET _build_body()
        # terminés — point d'entrée pour la navigation croisée depuis
        # d'autres constructeurs (ex. Modèles) qui doivent attendre la fin
        # du scan asynchrone avant de pouvoir sélectionner quoi que ce soit
        # (voir open_and_select_migrations_for_model ci-dessous). N'affecte
        # en rien le comportement existant (None par défaut).
        self._on_ready = on_ready
        self._simple_mode = True
        self._selected_migration: NodeKey | None = None

        self.root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(self.root)

        self.status = Gtk.Label(xalign=0, css_classes=["dim-label"], wrap=True)
        set_margins(self.status, 10)
        self.root.append(self.status)

        if not project_root:
            self.status.set_label(t("widgets/django_migrations_dialog.py:908:35"))
            return

        # ── Analyse (lecture seule) sur un thread d'arrière-plan ──────────
        # find_local_apps/load_all_migrations/_find_model_files parsent
        # potentiellement des centaines de fichiers .py via `ast` : lancé
        # via async_utils.run_async pour ne jamais geler l'ouverture de la
        # fenêtre sur un gros projet Django. Le reste de l'interface
        # (barre d'outils, graphe, listes latérales...) n'est construit
        # qu'une fois l'analyse terminée, dans _build_body().
        self._analysis_spinner = Gtk.Spinner(); self._analysis_spinner.set_size_request(-1, -1)
        self._analysis_spinner.set_halign(Gtk.Align.START)
        self._analysis_spinner.start()
        self.root.append(self._analysis_spinner)
        self.status.set_label(t("widgets/django_migrations_dialog.py:922:31"))

        prev_guard = getattr(self, "_analysis_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()  # une analyse précédente encore en vol devient obsolète
        guard = StaleGuard()
        self._analysis_guard = guard

        def _work():
            return self._run_analysis(project_root)

        def _on_done(result, _g=guard):
            if _g.stale:
                return
            self._apply_analysis(result)
            self.root.remove(self._analysis_spinner)
            self._build_body()
            if self._on_ready:
                self._on_ready()

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            self.log(tf("widgets/django_migrations_dialog.py:r:946:21", type(exc).__name__, exc))
            self.root.remove(self._analysis_spinner)
            self.status.set_label(tf("widgets/django_migrations_dialog.py:948:36", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _run_analysis(self, project_root: Path) -> dict:
        """Analyse complète (lecture seule) du projet — apps, migrations,
        models, liaisons, avertissements. Pure I/O + calcul (ast.parse,
        parcours de fichiers), AUCUN appel GTK : conçu pour tourner sur le
        thread d'arrière-plan lancé par __init__ (voir run_async ci-dessus)
        et par _reload_analysis()."""
        apps_info = find_local_apps(project_root)
        migrations = load_all_migrations(project_root)
        graph = build_graph(migrations)
        model_files = _find_model_files(project_root)
        models = []
        for f in model_files:
            models.extend(_parse_models_from_file(f))
        by_model = link_models_and_migrations(models, migrations)
        missing_warnings = find_missing_migrations(models, by_model, apps_info)
        return {
            "apps_info": apps_info, "migrations": migrations, "graph": graph,
            "models": models, "by_model": by_model, "missing_warnings": missing_warnings,
        }

    def _apply_analysis(self, result: dict):
        """Affecte le résultat de _run_analysis() aux attributs d'instance —
        appelé uniquement depuis le thread GTK principal (on_done)."""
        self.apps_info = result["apps_info"]
        self.migrations = result["migrations"]
        self.graph = result["graph"]
        self.models = result["models"]
        self.by_model = result["by_model"]
        self.missing_warnings = result["missing_warnings"]

    def _build_body(self):
        """Construit le reste de l'interface (barre d'outils, graphe, listes
        latérales, détails, alertes) une fois l'analyse terminée — appelé
        depuis on_done, donc déjà sur le thread GTK principal."""
        root = self.root
        status = self.status

        n_conflicts = sum(len(v) for v in self.graph["conflicts"].values())
        n_circular = len(self.graph["cycle_nodes"])
        n_broken = sum(1 for k in self.graph["nodes"]
                       if any(kind == "missing" for kind, _ in self.graph["unresolved"].get(k, [])))
        n_orphans = len(self.graph["orphans"])

        status.set_label(
            tf("widgets/django_migrations_dialog.py:g:996:12", len(self.migrations), len(self.apps_info), len(self.models))
        )

        banner = Adw.Banner(
            title=t("widgets/django_migrations_dialog.py:1002:18"),
            revealed=True,
        )
        root.append(banner)

        new_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        set_margins(new_row, 8)
        btn_new_migration = Gtk.Button( icon_name="list-add-symbolic")
        btn_new_migration.set_tooltip_text(t("widgets/django_migrations_dialog.py:1010:44"))
        btn_new_migration.add_css_class("suggested-action")
        btn_new_migration.connect("clicked", lambda *_: self._open_new_empty_migration_form())
        new_row.append(btn_new_migration)
        root.append(new_row)

        n_issues = n_conflicts + n_circular + n_broken + n_orphans + len(self.missing_warnings)
        if n_issues:
            parts = []
            if n_circular: parts.append(tf("widgets/django_migrations_dialog.py:v:1010:40", n_circular))
            if n_conflicts: parts.append(tf("widgets/django_migrations_dialog.py:v:1011:41", n_conflicts))
            if n_broken: parts.append(tf("widgets/django_migrations_dialog.py:v:1012:38", n_broken))
            if n_orphans: parts.append(tf("widgets/django_migrations_dialog.py:v:1013:39", n_orphans))
            if self.missing_warnings: parts.append(tf("widgets/django_migrations_dialog.py:v:1014:51", len(self.missing_warnings)))
            alert = Adw.Banner(title="⚠ " + " · ".join(parts), revealed=True)
            root.append(alert)

        # ── Barre d'outils : mode simple/avancé ──────────────────────────
        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        set_margins(toolbar, 8)
        self.mode_toggle = icon_toggle_button("advanced_mode")
        self.mode_toggle.connect("toggled", self._on_mode_toggled)
        toolbar.append(self.mode_toggle)
        toolbar.append(Gtk.Label(
            label=t("widgets/django_migrations_dialog.py:1034:19"),
            xalign=0, css_classes=["dim-label"]))
        root.append(toolbar)

        # ── Corps : 3 onglets — Apps & Migrations | Models & Graphe |
        # Détails & Alertes — remplace l'ancien Paned à 4 zones imbriquées.
        notebook = Gtk.Notebook()
        notebook.set_vexpand(True)
        root.append(notebook)

        mig_scroller = Gtk.ScrolledWindow(); mig_scroller.set_vexpand(True)
        mig_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(mig_box, 8)
        mig_scroller.set_child(mig_box)
        self._build_migrations_sidebar(mig_box)
        bound_width(mig_box)
        notebook.append_page(mig_scroller, tab_label_box("view-list-symbolic", "Apps & Migrations"))

        tab_models = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        from .responsive import adaptive_paned; adaptive_paned(tab_models)  # empilé en portrait
        mdl_scroller = Gtk.ScrolledWindow(); mdl_scroller.set_vexpand(True)
        mdl_scroller.set_size_request(320, -1)
        mdl_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(mdl_box, 8)
        mdl_scroller.set_child(mdl_box)
        self._build_models_sidebar(mdl_box)
        bound_width(mdl_box)
        tab_models.set_hexpand(True)
        tab_models.set_vexpand(True)
        tab_models.set_position(320)
        tab_models.set_resize_start_child(False)
        tab_models.set_shrink_start_child(False)
        tab_models.set_start_child(mdl_scroller)

        graph_scroller = Gtk.ScrolledWindow()
        graph_scroller.set_hexpand(True)
        graph_scroller.set_min_content_height(320)
        self.graph_area = MigrationGraphArea()
        self.graph_area.set_graph(self.graph)
        self.graph_area.on_pick = self._select_migration
        graph_scroller.set_child(self.graph_area)
        tab_models.set_end_child(graph_scroller)
        notebook.append_page(tab_models, tab_label_box("view-grid-symbolic", "Models & Graphe"))

        tab_details = Gtk.Notebook()
        details_scroller = Gtk.ScrolledWindow(); details_scroller.set_vexpand(True)
        self.details_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(self.details_box, 10)
        details_scroller.set_child(self.details_box)
        tab_details.append_page(details_scroller, tab_label_box("document-properties-symbolic", t("widgets/django_migrations_dialog.py:g:1082:96")))
        self._show_placeholder_details()

        alerts_scroller = Gtk.ScrolledWindow(); alerts_scroller.set_vexpand(True)
        self.alerts_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(self.alerts_box, 10)
        alerts_scroller.set_child(self.alerts_box)
        self._build_alerts(self.alerts_box)
        tab_details.append_page(alerts_scroller, tab_label_box("dialog-warning-symbolic", f"Alertes ({n_issues})"))
        notebook.append_page(tab_details, tab_label_box("dialog-information-symbolic", t("widgets/django_migrations_dialog.py:g:1091:87")))

    # ── Barre latérale : Apps & Migrations ───────────────────────────────

    def _build_migrations_sidebar(self, box: Gtk.Box):
        by_app: dict[str, list[MigrationSchema]] = {}
        for m in self.migrations:
            by_app.setdefault(m.app, []).append(m)
        if not by_app:
            box.append(Gtk.Label(label=t("widgets/django_migrations_dialog.py:1100:40"), xalign=0, css_classes=["dim-label"]))
            return
        for app in sorted(by_app):
            exp = Gtk.Expander(label=f"📦 {app} ({len(by_app[app])})")
            exp.set_expanded(True)
            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            set_margins(inner, 4)
            exp.set_child(inner)
            for m in sorted(by_app[app], key=lambda x: x.number):
                key = (m.app, m.name)
                icon = _STATUS_ICON.get(migration_status(self.graph, key), "")
                btn = Gtk.Button(has_frame=False)
                set_icon_label(btn, icon, m.name)
                btn.connect("clicked", lambda *_x, k=key: self._select_migration(k))
                inner.append(btn)
            box.append(exp)

    # ── Barre latérale : Models ───────────────────────────────────────────

    def _build_models_sidebar(self, box: Gtk.Box):
        by_app: dict[str, list] = {}
        for model in self.models:
            app = _app_for_file(self.apps_info, model.source_file)
            by_app.setdefault(app or "?", []).append(model)
        if not by_app:
            box.append(Gtk.Label(label=t("widgets/django_migrations_dialog.py:1125:40"), xalign=0, css_classes=["dim-label"]))
            return
        for app in sorted(by_app):
            exp = Gtk.Expander(label=f"📦 {app} ({len(by_app[app])})")
            exp.set_expanded(True)
            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            set_margins(inner, 4)
            exp.set_child(inner)
            for model in sorted(by_app[app], key=lambda m: m.name):
                btn = Gtk.Button(has_frame=False)
                _mb = Gtk.Box(spacing=4)
                _mb.append(Gtk.Image.new_from_icon_name("view-grid-symbolic"))
                _mb.append(Gtk.Label(label=model.name, xalign=0))
                btn.set_child(_mb)
                btn.connect("clicked", lambda *_x, a=app, m=model: self._select_model(a, m))
                inner.append(btn)
            box.append(exp)

    # ── Sélection / détails ────────────────────────────────────────────

    def _clear_details(self):
        child = self.details_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.details_box.remove(child)
            child = nxt

    def _show_placeholder_details(self):
        self._clear_details()
        self.details_box.append(Gtk.Label(
            label=t("widgets/django_migrations_dialog.py:1155:19"),
            xalign=0, css_classes=["dim-label"], wrap=True))

    def _detail_row(self, text: str, *, bold=False, dim=False, key: NodeKey | None = None):
        classes = []
        if dim:
            classes.append("dim-label")
        if key is not None:
            btn = Gtk.Button(has_frame=False)
            lbl = Gtk.Label(label=text, xalign=0, css_classes=classes, wrap=True)
            btn.set_child(lbl)
            btn.connect("clicked", lambda *_x, k=key: self._select_migration(k))
            self.details_box.append(btn)
            return
        lbl = Gtk.Label(label=(f"<b>{text}</b>" if bold else text), xalign=0,
                          use_markup=bold, css_classes=classes, wrap=True)
        self.details_box.append(lbl)

    def _select_migration(self, key: NodeKey):
        self._selected_migration = key
        self.graph_area.set_selected(key)
        self._clear_details()
        m = self.graph["nodes"].get(key)
        if not m:
            self._show_placeholder_details()
            return
        status = migration_status(self.graph, key)
        self._detail_row(f"{m.app} · {m.name}", bold=True)
        self._detail_row(t_const("Statut : {0} {1}", "widgets/django_migrations_dialog.py").format(_STATUS_ICON.get(status, ''), t_const(_STATUS_LABEL_FR.get(status, status), "widgets/django_migrations_dialog.py")))
        self._detail_row(f"initial={m.initial}  atomic={m.atomic}", dim=True)

        self._detail_row(t("widgets/django_migrations_dialog.py:r:1185:25"), bold=True)
        if not m.dependencies:
            self._detail_row(t("widgets/django_migrations_dialog.py:r:1187:29"), dim=True)
        for dep_app, dep_name in m.dependencies:
            if dep_app == "__swappable__":
                self._detail_row(tf("widgets/django_migrations_dialog.py:r:1190:33", dep_name), dim=True)
            elif dep_app == "__unknown__":
                self._detail_row(f"❓ forme non standard : {dep_name}", dim=True)
            else:
                target = (dep_app, dep_name)
                if target in self.graph["nodes"]:
                    self._detail_row(f"→ {dep_app}.{dep_name}", key=target)
                else:
                    self._detail_row(tf("widgets/django_migrations_dialog.py:r:1198:37", dep_app, dep_name))

        dependents = self.graph["dependents"].get(key, [])
        self._detail_row(t("widgets/django_migrations_dialog.py:r:1201:25"), bold=True)
        if not dependents:
            self._detail_row(t("widgets/django_migrations_dialog.py:r:1203:29"), dim=True)
        for d in dependents:
            self._detail_row(f"← {d[0]}.{d[1]}", key=d)

        self._detail_row(tf("widgets/django_migrations_dialog.py:r:1207:25", len(m.operations)), bold=True)
        if not m.operations:
            self._detail_row(t("widgets/django_migrations_dialog.py:r:1209:29"), dim=True)
        for op in m.operations:
            if self._simple_mode:
                self._detail_row("• " + describe_operation_fr(op))
            else:
                kw = ", ".join(f"{k}={v}" for k, v in op.kwargs.items())
                self._detail_row(f"• {op.op_type}({kw})", dim=True)
            for ref in op.implicit_refs:
                self._detail_row(tf("widgets/django_migrations_dialog.py:r:1217:33", ref), dim=True)
            if op.op_type in {"CreateModel", "AddField", "RemoveField", "AlterField", "RenameField"} and op.model_name:
                target_key = (m.app, op.model_name.lower())
                if target_key in self.by_model:
                    btn = Gtk.Button(has_frame=False)
                    set_icon_label(btn, "👁", tf("widgets/django_migrations_dialog.py:g:1223:48", op.model_name))
                    btn.connect("clicked", lambda *_x, a=m.app, name=op.model_name: self._open_model_by_name(a, name))
                    self.details_box.append(btn)

        if m.replaces:
            self._detail_row("— Remplace (squash) —", bold=True)
            for a, n in m.replaces:
                self._detail_row(f"• {a}.{n}", dim=True)

        if self.on_open_in_editor:
            btn = Gtk.Button( icon_name="text-x-generic-symbolic")
            btn.set_tooltip_text(t("widgets/django_migrations_dialog.py:1234:34"))
            btn.add_css_class("suggested-action")
            btn.connect("clicked", lambda *_x, p=m.file: self.on_open_in_editor(str(p)))
            self.details_box.append(btn)

    def _select_model(self, app: str, model):
        self._clear_details()
        self._detail_row(f"{app} · {model.name}", bold=True)
        self._detail_row(f"Bases : {', '.join(model.bases)}", dim=True)
        self._detail_row(tf("widgets/django_migrations_dialog.py:v:1235:25", len(model.fields)), bold=True)
        for f in model.fields:
            extra = f" → {f.related_model}" if f.related_model else ""
            self._detail_row(f"• {f.name} : {f.field_type}{extra}")

        key = (app, model.name.lower())
        entry = self.by_model.get(key)
        self._detail_row(t("widgets/django_migrations_dialog.py:r:1249:25"), bold=True)
        if not entry or not entry["touches"]:
            self._detail_row(t("widgets/django_migrations_dialog.py:r:1251:29"), dim=True)
        else:
            seen = set()
            for mig, op in entry["touches"]:
                mkey = (mig.app, mig.name)
                if mkey in seen:
                    continue
                seen.add(mkey)
                self._detail_row(f"→ {mig.name} ({describe_operation_fr(op)})", key=mkey)

        btn = Gtk.Button( icon_name="view-grid-symbolic")
        btn.set_tooltip_text(t("widgets/django_migrations_dialog.py:1263:30"))
        btn.connect("clicked", lambda *_x, a=app, n=model.name: self._open_model_by_name(a, n))
        self.details_box.append(btn)

    def _open_model_by_name(self, app: str, model_name: str):
        """Navigation croisée vers DjangoModelsDialog (§16), pré-sélectionné
        directement sur le bon modèle — même patron que
        django_forms_dialog.py::_on_goto_model."""
        try:
            from .django_models_dialog import open_and_select_model
            open_and_select_model(self.get_root(), self.project_root, self.log, model_name, app)
        except Exception as e:
            self.log(tf("widgets/django_migrations_dialog.py:r:1274:21", type(e).__name__, e))

    # ── Alertes (§79/§80) ─────────────────────────────────────────────────

    def _build_alerts(self, box: Gtk.Box):
        any_issue = False

        for app, leaves in self.graph["conflicts"].items():
            any_issue = True
            names = ", ".join(k[1] for k in leaves)
            box.append(Gtk.Label(
                label=tf("widgets/django_migrations_dialog.py:1287:24", app, names),
                xalign=0, wrap=True))

        if self.graph["cycle_nodes"]:
            any_issue = True
            names = ", ".join(f"{k[0]}.{k[1]}" for k in self.graph["cycle_nodes"])
            box.append(Gtk.Label(label=tf("widgets/django_migrations_dialog.py:1293:41", names),
                                    xalign=0, wrap=True))

        for key, unres in self.graph["unresolved"].items():
            for kind, ref in unres:
                if kind != "missing":
                    continue
                any_issue = True
                box.append(Gtk.Label(
                    label=tf("widgets/django_migrations_dialog.py:1302:28", key[0], key[1], ref),
                    xalign=0, wrap=True))

        for key in self.graph["orphans"]:
            any_issue = True
            box.append(Gtk.Label(
                label=tf("widgets/django_migrations_dialog.py:1308:24", key[0], key[1]),
                xalign=0, wrap=True))

        for w in self.missing_warnings:
            any_issue = True
            fields = ", ".join(w["fields"])
            if w["type"] == "no_migration":
                box.append(Gtk.Label(
                    label=tf("widgets/django_migrations_dialog.py:1316:28", w['app'], w['model'], fields),
                    xalign=0, wrap=True))
            else:
                box.append(Gtk.Label(
                    label=tf("widgets/django_migrations_dialog.py:g:1319:26", w['app'], w['model'], fields),
                    xalign=0, wrap=True))

        # ── Génération (V2) : un bouton par app en avertissement, absent si
        # le graphe de cette app est lui-même incohérent (§85). ────────────
        apps_with_warnings = sorted({w["app"] for w in self.missing_warnings})
        for app in apps_with_warnings:
            has_broken_graph = (
                app in self.graph["conflicts"]
                or any(k[0] == app for k in self.graph["cycle_nodes"])
                or any(k[0] == app for k in self.graph["orphans"])
                or any(k[0] == app and any(kind == "missing" for kind, _ in unres)
                       for k, unres in self.graph["unresolved"].items())
            )
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            if has_broken_graph:
                row.append(Gtk.Label(
                    label=tf("widgets/django_migrations_dialog.py:g:1337:26", app),
                    xalign=0, wrap=True))
            else:
                btn = Gtk.Button( icon_name="applications-engineering-symbolic")
                btn.set_tooltip_text(tf("widgets/django_migrations_dialog.py:1343:39", app))
                btn.connect("clicked", self._on_generate_migration, app)
                row.append(btn)
            box.append(row)

        if not any_issue:
            box.append(Gtk.Label(label=t("widgets/django_migrations_dialog.py:1348:40"), xalign=0, css_classes=["dim-label"]))

    def _on_generate_migration(self, _btn, app: str):
        try:
            path = generate_migration_file(app, self.apps_info, self.models,
                                            self.missing_warnings, self.graph)
        except MigrationGenerationError as exc:
            dlg = Adw.MessageDialog(transient_for=self, heading=t("widgets/django_migrations_dialog.py:1355:65"),
                                     body=str(exc))
            dlg.add_response("ok", "OK")
            dlg.present()
            return
        self.log(tf("widgets/django_migrations_dialog.py:r:1357:17", path))
        self._reload_analysis()
        dlg = Adw.MessageDialog(transient_for=self, heading=t("widgets/django_migrations_dialog.py:1362:61"),
                                 body=tf("widgets/django_migrations_dialog.py:g:1363:38", path))
        dlg.add_response("ok", "OK")
        dlg.present()

    # ── Nouvelle migration manuelle/vide (comble « impossible de créer une
    # migration soi-même, seulement via un écart auto-détecté ») ───────────
    def _open_new_empty_migration_form(self):
        if not self.apps_info:
            self.log(t("widgets/django_migrations_dialog.py:r:1368:21"))
            return

        dlg = Gtk.Window()
        dlg.set_title(t("widgets/django_migrations_dialog.py:1377:23"))
        dlg.set_default_size(440, 220)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, t("widgets/django_migrations_dialog.py:r:1368:36"))

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(outer, 12)
        dlg.set_child(outer)

        grid = Gtk.Grid(row_spacing=8, column_spacing=10)
        outer.append(grid)
        r = 0

        app_names = [a["name"] for a in self.apps_info]
        app_dd = Gtk.DropDown.new_from_strings(app_names)
        grid.attach(Gtk.Label(label=t("widgets/django_migrations_dialog.py:1392:37"), xalign=0), 0, r, 1, 1)
        grid.attach(app_dd, 1, r, 1, 1); r += 1

        name_entry = Gtk.Entry(placeholder_text=t("widgets/django_migrations_dialog.py:1395:49"), hexpand=True)
        grid.attach(Gtk.Label(label=t("widgets/django_migrations_dialog.py:1396:37"), xalign=0), 0, r, 1, 1)
        grid.attach(name_entry, 1, r, 1, 1); r += 1

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_create(*_):
            app_idx = app_dd.get_selected()
            if app_idx < 0 or app_idx >= len(self.apps_info):
                status_lbl.set_label(t("widgets/django_migrations_dialog.py:1405:38"))
                return
            app = self.apps_info[app_idx]["name"]
            try:
                path = generate_empty_migration_file(app, self.apps_info, self.graph, name_entry.get_text())
            except MigrationGenerationError as exc:
                status_lbl.set_label(f"❌ {exc}")
                return
            self.log(tf("widgets/django_migrations_dialog.py:r:1408:21", path))
            self._reload_analysis()
            dlg.close()

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_migrations_dialog.py:1420:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_create = Gtk.Button(icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/django_migrations_dialog.py:1423:37"))
        btn_create.add_css_class("suggested-action")
        btn_create.connect("clicked", _on_create)
        btn_row.append(btn_cancel)
        btn_row.append(btn_create)
        outer.append(btn_row)

        dlg.present()

    def _reload_analysis(self):
        """Ré-exécute l'analyse (lecture seule) après une écriture, même
        principe de réanalyse que django_models_dialog après _write_model_to_file.

        load_all_migrations reparse tous les fichiers de migration du projet
        via `ast` : exécuté sur un thread d'arrière-plan (async_utils.run_async)
        pour ne jamais geler l'interface après la génération d'une migration."""
        project_root = self.project_root
        models = self.models
        apps_info = self.apps_info

        prev_guard = getattr(self, "_analysis_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._analysis_guard = guard

        def _work():
            migrations = load_all_migrations(project_root)
            graph = build_graph(migrations)
            by_model = link_models_and_migrations(models, migrations)
            missing_warnings = find_missing_migrations(models, by_model, apps_info)
            return migrations, graph, by_model, missing_warnings

        def _on_done(result, _g=guard):
            if _g.stale:
                return
            self.migrations, self.graph, self.by_model, self.missing_warnings = result
            self.graph_area.set_graph(self.graph)
            self.graph_area.queue_draw()
            child = self.alerts_box.get_first_child()
            while child:
                nxt = child.get_next_sibling()
                self.alerts_box.remove(child)
                child = nxt
            self._build_alerts(self.alerts_box)

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            self.log(tf("widgets/django_migrations_dialog.py:r:1467:21", type(exc).__name__, exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    # ── Mode simple / avancé (§81/§82) ───────────────────────────────────

    def _on_mode_toggled(self, btn: Gtk.ToggleButton):
        self._simple_mode = not btn.get_active()
        if self._selected_migration:
            self._select_migration(self._selected_migration)
