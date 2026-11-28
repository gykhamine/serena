"""Analyseur AST des signaux Django (signals.py, @receiver, .connect()) — Serena
================================================================================
Complète la couverture du no-code Django : jusqu'ici les signaux n'étaient
mentionnés qu'en lecture dans l'AppConfig (ready().imports, voir
django_admin_analyzer.ReadySummary) — aucun éditeur dédié n'existait. Ce module
ajoute une vraie analyse + écriture chirurgicale des récepteurs de signal,
même patron que django_admin_analyzer.py / django_view_analyzer.py (ast,
backup .bak, ast.parse de revérification, source de vérité = code réel).

Portée : les signaux BUILT-IN de Django (post_save, pre_save, post_delete,
pre_delete, m2m_changed, pre_init, post_init, pre_migrate, post_migrate,
request_started, request_finished, got_request_exception, user_logged_in,
user_logged_out, user_login_failed) + un signal personnalisé (chemin
d'import libre, ex. myapp.signals.my_signal) pour les projets qui
définissent leur propre django.dispatch.Signal().

Deux styles de câblage détectés : décorateur @receiver(signal, sender=...,
dispatch_uid=...) (le plus courant) et connect() explicite en module
(signal.connect(handler, sender=...)) — ce second style est détecté pour
inventaire (lecture seule) mais n'est pas généré par ce module : le
décorateur est le style recommandé par Django et le seul que la création
no-code produit (plus lisible, pas de risque de double-connexion à
l'import).

Le corps de la fonction réceveur (une fois le squelette posé par la
création no-code) s'édite via le même IR réversible que le reste du
projet (logic_ir.py) — mais PAS via un localisateur propre à ce module :
un récepteur est une simple fonction top-level, exactement le cas déjà
couvert par logic_module_analyzer.FunctionSchema/get_function_body_nodes/
rewrite_function_body (même localisateur réutilisé tel quel pour les
tâches Celery, voir django_middleware_celery_dialog._open_task_logic).
Le dialogue (django_signals_dialog.py) construit un FunctionSchema
minimal depuis ReceiverSchema et appelle directement ces fonctions —
aucun deuxième localisateur/arbre n'est introduit ici.
"""
from __future__ import annotations
import ast
from dataclasses import dataclass, field
from pathlib import Path

from .django_project_utils import _IGNORED_DIRS, default_module_file
from ..i18n import tf

# ── Signaux intégrés reconnus (nom court → chemin d'import complet) ─────────
BUILTIN_SIGNALS: dict[str, str] = {
    "pre_init": "django.db.models.signals.pre_init",
    "post_init": "django.db.models.signals.post_init",
    "pre_save": "django.db.models.signals.pre_save",
    "post_save": "django.db.models.signals.post_save",
    "pre_delete": "django.db.models.signals.pre_delete",
    "post_delete": "django.db.models.signals.post_delete",
    "m2m_changed": "django.db.models.signals.m2m_changed",
    "pre_migrate": "django.db.models.signals.pre_migrate",
    "post_migrate": "django.db.models.signals.post_migrate",
    "request_started": "django.core.signals.request_started",
    "request_finished": "django.core.signals.request_finished",
    "got_request_exception": "django.core.signals.got_request_exception",
    "user_logged_in": "django.contrib.auth.signals.user_logged_in",
    "user_logged_out": "django.contrib.auth.signals.user_logged_out",
    "user_login_failed": "django.contrib.auth.signals.user_login_failed",
}

_SIGNAL_FILE_HINTS = {"signals", "handlers", "receivers"}


def find_signals_files(root_path: Path) -> list[Path]:
    """Fichiers plausibles porteurs de récepteurs de signal — pas seulement
    signals.py (même principe que django_admin_analyzer.find_admin_files :
    ne jamais supposer un unique nom de fichier possible)."""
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
        in_signal_dir = p.parent.name in _SIGNAL_FILE_HINTS  # package signals/ (parties _part_001.py…)
        if p.name.startswith("_") and not in_signal_dir:
            continue
        if p.stem in _SIGNAL_FILE_HINTS or in_signal_dir:
            found.add(p)
    return sorted(found)


def _unparse(node) -> str:
    try:
        return ast.unparse(node).strip()
    except Exception:
        return "<?>"


@dataclass
class ReceiverSchema:
    name: str                       # nom de la fonction réceveur (ou du handler pour connect_call)
    signal_expr: str                # ex. "post_save" ou "myapp.signals.my_signal"
    sender_expr: str | None = None  # ex. "MonModele" ou None
    dispatch_uid: str | None = None
    style: str = "decorator"        # "decorator" | "connect_call"
    params: list = field(default_factory=list)
    source_file: Path | None = None
    lineno: int = 0
    end_lineno: int = 0
    app_name: str = ""


def _extract_receiver_from_decorator(dec: ast.Call):
    """Depuis @receiver(signal, sender=..., dispatch_uid=...) — retourne
    (signal_expr, sender_expr, dispatch_uid) ou None si pas reconnu."""
    fname = None
    if isinstance(dec.func, ast.Name):
        fname = dec.func.id
    elif isinstance(dec.func, ast.Attribute):
        fname = dec.func.attr
    if fname != "receiver" or not dec.args:
        return None
    signal_expr = _unparse(dec.args[0])
    sender_expr = None
    dispatch_uid = None
    for kw in dec.keywords:
        if kw.arg == "sender":
            sender_expr = _unparse(kw.value)
        elif kw.arg == "dispatch_uid":
            val = kw.value
            dispatch_uid = val.value if isinstance(val, ast.Constant) else _unparse(val)
    return signal_expr, sender_expr, dispatch_uid


def analyze_signals_file(path: Path, app_name: str = "") -> list[ReceiverSchema]:
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=str(path))
    except (SyntaxError, OSError):
        return []
    schemas: list[ReceiverSchema] = []

    # Style décorateur — fonctions top-level (les récepteurs imbriqués dans
    # une classe/fonction sont hors périmètre, cas rarissime en pratique).
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        for dec in node.decorator_list:
            if not isinstance(dec, ast.Call):
                continue
            parsed = _extract_receiver_from_decorator(dec)
            if parsed is None:
                continue
            signal_expr, sender_expr, dispatch_uid = parsed
            schemas.append(ReceiverSchema(
                name=node.name, signal_expr=signal_expr, sender_expr=sender_expr,
                dispatch_uid=dispatch_uid, style="decorator",
                params=[a.arg for a in node.args.args],
                source_file=path, lineno=node.lineno,
                end_lineno=getattr(node, "end_lineno", node.lineno), app_name=app_name,
            ))

    # Style connect() explicite en module — inventaire seulement (docstring
    # de module : jamais généré par la création no-code de ce module).
    for node in tree.body:
        if not isinstance(node, ast.Expr) or not isinstance(node.value, ast.Call):
            continue
        call = node.value
        if not isinstance(call.func, ast.Attribute) or call.func.attr != "connect":
            continue
        if not call.args:
            continue
        signal_expr = _unparse(call.func.value)
        handler_expr = _unparse(call.args[0])
        sender_expr = None
        dispatch_uid = None
        for kw in call.keywords:
            if kw.arg == "sender":
                sender_expr = _unparse(kw.value)
            elif kw.arg == "dispatch_uid":
                val = kw.value
                dispatch_uid = val.value if isinstance(val, ast.Constant) else _unparse(val)
        schemas.append(ReceiverSchema(
            name=handler_expr, signal_expr=signal_expr, sender_expr=sender_expr,
            dispatch_uid=dispatch_uid, style="connect_call", params=[],
            source_file=path, lineno=node.lineno,
            end_lineno=getattr(node, "end_lineno", node.lineno), app_name=app_name,
        ))
    return schemas


def get_receiver_source(schema: ReceiverSchema) -> str:
    """Code source réel du récepteur (fonction complète, décorateur inclus)
    — lecture seule, même principe que django_admin_analyzer.get_method_source."""
    if not schema.source_file or schema.style != "decorator":
        return ""
    try:
        src = schema.source_file.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(src)
    except (SyntaxError, OSError):
        return ""
    lines = src.splitlines(keepends=True)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == schema.name and node.lineno == schema.lineno:
            start = node.decorator_list[0].lineno if node.decorator_list else node.lineno
            return "".join(lines[start - 1:node.end_lineno])
    return ""


# ── Câblage ready() ──────────────────────────────────────────────────────────
# Django n'exécute jamais signals.py tout seul : il faut l'importer quelque
# part (convention officielle : AppConfig.ready()) pour que les @receiver
# s'enregistrent réellement. django_admin_analyzer.ReadySummary le lisait
# déjà (imports détectés dans ready()) ; ici on l'écrit.

def is_signals_imported_in_ready(app_dir: Path, signals_module_name: str = "signals") -> bool:
    """True si l'apps.py de cette app importe le module signals (ou son nom
    réel, s'il diffère) dans ready()."""
    apps_py = app_dir / "apps.py"
    if not apps_py.is_file():
        return False
    try:
        tree = ast.parse(apps_py.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef) or node.name != "ready":
            continue
        for sub in ast.walk(node):
            if isinstance(sub, ast.ImportFrom) and any(a.name == signals_module_name for a in sub.names):
                return True
            if isinstance(sub, ast.Import) and any(a.name.endswith(signals_module_name) for a in sub.names):
                return True
    return False


def ensure_signals_imported_in_ready(app_dir: Path, signals_module_name: str = "signals") -> bool:
    """Ajoute `from . import <signals_module_name>` dans AppConfig.ready()
    (crée ready() s'il n'existe pas encore) — patch chirurgical, backup
    .bak, ast.parse de revérification, mêmes garde-fous que le reste du
    projet. Retourne True si une modification a été faite, False si déjà
    présent (idempotent — ré-appliquer ne duplique jamais l'import)."""
    apps_py = app_dir / "apps.py"
    if not apps_py.is_file():
        raise ValueError(tf("widgets/django_signals_analyzer.py:r:242:25", app_dir))
    if is_signals_imported_in_ready(app_dir, signals_module_name):
        return False

    src = apps_py.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    lines = src.splitlines(keepends=True)

    config_class = None
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            bases = [_unparse(b) for b in node.bases]
            if any(b == "AppConfig" or b.endswith("Config") or b.endswith(".AppConfig") for b in bases):
                config_class = node
                break
    if config_class is None:
        raise ValueError(tf("widgets/django_signals_analyzer.py:r:258:25", apps_py))

    indent = "    "
    for item in config_class.body:
        if isinstance(item, ast.FunctionDef):
            indent = " " * item.col_offset
            break

    ready_method = next(
        (n for n in config_class.body if isinstance(n, ast.FunctionDef) and n.name == "ready"), None,
    )
    import_line = f"{indent}    from . import {signals_module_name}\n"

    if ready_method is not None and ready_method.body:
        insert_at = ready_method.body[0].lineno - 1
        lines[insert_at:insert_at] = [import_line]
    else:
        class_end_line = getattr(config_class, "end_lineno", config_class.lineno)
        ready_block = f"\n{indent}def ready(self):\n{import_line}"
        lines[class_end_line:class_end_line] = [ready_block]

    updated = "".join(lines)
    ast.parse(updated)
    backup = apps_py.with_suffix(apps_py.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    apps_py.write_text(updated, encoding="utf-8")
    return True


def create_signal_receiver(
    app_dir: Path,
    signal_import_path: str,
    function_name: str,
    sender_expr: str | None = None,
    dispatch_uid: str | None = None,
    signals_filename: str = "signals",
) -> Path:
    """Crée (ou complète) app_dir/<signals_filename>.py avec un nouveau
    récepteur @receiver squelette, puis câble automatiquement l'import dans
    AppConfig.ready() (voir ensure_signals_imported_in_ready) — sans cette
    seconde étape, un récepteur ajouté à signals.py ne serait jamais chargé
    par Django tant que rien n'importe ce module (piège classique).

      signal_import_path : chemin d'import complet (ex.
                            "django.db.models.signals.post_save", ou pour un
                            signal personnalisé le chemin réel du projet,
                            ex. "myapp.signals.my_custom_signal").
    Retourne le chemin du fichier signals.py (créé ou complété)."""
    signals_path = default_module_file(app_dir, signals_filename)  # signals.py OU dernière partie du package signals/
    module_path, _, imported_name = signal_import_path.rpartition(".")
    if not module_path:
        raise ValueError(tf("widgets/django_signals_analyzer.py:r:309:25", signal_import_path))

    if signals_path.is_file():
        src = signals_path.read_text(encoding="utf-8", errors="replace")
    else:
        src = (
            '"""Récepteurs de signal Django — générés/édités via Serena."""\n'
            "from django.dispatch import receiver\n\n\n"
        )

    import_stmt = f"from {module_path} import {imported_name}"
    if import_stmt not in src:
        lines = src.splitlines(keepends=True)
        insert_at = 0
        for i, ln in enumerate(lines):
            if ln.startswith("import ") or ln.startswith("from "):
                insert_at = i + 1
        lines[insert_at:insert_at] = [import_stmt + "\n"]
        src = "".join(lines)

    kwargs = []
    if sender_expr:
        kwargs.append(f"sender={sender_expr}")
    if dispatch_uid:
        kwargs.append(f'dispatch_uid="{dispatch_uid}"')
    kwargs_src = (", " + ", ".join(kwargs)) if kwargs else ""

    skeleton = (
        f"\n@receiver({imported_name}{kwargs_src})\n"
        f"def {function_name}(sender, **kwargs):\n"
        f"    # TODO — récepteur généré par Serena\n"
        f"    pass\n"
    )
    new_src = src + skeleton
    ast.parse(new_src)  # filet de sécurité — le résultat doit rester du Python valide

    if signals_path.is_file():
        backup = signals_path.with_suffix(signals_path.suffix + ".bak")
        backup.write_text(signals_path.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
    signals_path.write_text(new_src, encoding="utf-8")

    ensure_signals_imported_in_ready(app_dir, signals_filename)
    return signals_path
