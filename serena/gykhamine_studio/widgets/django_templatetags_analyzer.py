"""Analyseur AST des templatetags Django (app/templatetags/*.py) — Serena
================================================================================
Complète la couverture du no-code Django : jusqu'ici les templatetags
n'étaient que SCANNÉS par django_template_analyzer.py pour reconnaître les
tags personnalisés référencés dans les templates ({% load %} / {% mon_tag %}),
sans aucun éditeur dédié pour en créer/modifier. Ce module ajoute une vraie
analyse + création chirurgicale de filtres et tags, même patron que
django_admin_analyzer.py / django_signals_analyzer.py (ast, backup .bak,
ast.parse de revérification, source de vérité = code réel).

Trois genres reconnus, les plus courants en pratique Django :
  - filter          : @register.filter (avec ou sans nom explicite)
  - simple_tag      : @register.simple_tag (avec ou sans nom explicite)
  - inclusion_tag   : @register.inclusion_tag("chemin/template.html")

Le décorateur bas niveau @register.tag (parseur de nœud personnalisé,
Node/NodeList) est détecté pour inventaire (lecture seule) mais n'est pas
proposé à la création : il n'a pas de forme « squelette » générique
raisonnable (il faut écrire soi-même la classe Node), contrairement aux
trois genres ci-dessus qui sont de simples fonctions.

Le corps de la fonction elle-même (une fois le squelette posé par la
création no-code) s'édite via le même IR réversible que le reste du
projet (logic_ir.py) — un filtre/tag étant une simple fonction top-level,
le dialogue (django_templatetags_dialog.py) réutilise TEL QUEL le
localisateur générique logic_module_analyzer.FunctionSchema/
get_function_body_nodes/rewrite_function_body (même chemin que pour un
récepteur de signal ou une tâche Celery) — aucun second localisateur
n'est introduit ici.
"""
from __future__ import annotations
import ast
from dataclasses import dataclass, field
from pathlib import Path

_KNOWN_KINDS = {"filter", "simple_tag", "inclusion_tag", "tag"}


def find_templatetags_dirs(app_dir: Path) -> list[Path]:
    """Retourne le(s) dossier(s) templatetags/ d'une app (normalement un
    seul, mais on ne suppose jamais une structure unique)."""
    d = app_dir / "templatetags"
    return [d] if d.is_dir() else []


def find_templatetags_files(app_dir: Path) -> list[Path]:
    """Fichiers *.py du dossier templatetags/ d'une app, hors __init__.py."""
    files: list[Path] = []
    for d in find_templatetags_dirs(app_dir):
        files.extend(sorted(p for p in d.glob("*.py") if p.name != "__init__.py"))
    return files


def _unparse(node) -> str:
    try:
        return ast.unparse(node).strip()
    except Exception:
        return "<?>"


@dataclass
class TagSchema:
    kind: str                       # "filter" | "simple_tag" | "inclusion_tag" | "tag"
    registered_name: str            # nom utilisé dans le template ({% nom %} / |nom)
    function_name: str
    args: list = field(default_factory=list)   # paramètres hors le premier (value/context)
    takes_context: bool = False
    template_name: str | None = None            # uniquement pour inclusion_tag
    source_file: Path | None = None
    lineno: int = 0
    end_lineno: int = 0
    app_name: str = ""


def _find_register_var_name(tree: ast.Module) -> str | None:
    """Retrouve le nom de la variable `register = template.Library()`
    (presque toujours "register", mais on ne le suppose pas)."""
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name):
            continue
        call = node.value
        if isinstance(call, ast.Call):
            fname = call.func.attr if isinstance(call.func, ast.Attribute) else (
                call.func.id if isinstance(call.func, ast.Name) else None)
            if fname == "Library":
                return target.id
    return None


def analyze_templatetags_file(path: Path, app_name: str = "") -> list[TagSchema]:
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=str(path))
    except (SyntaxError, OSError):
        return []

    register_name = _find_register_var_name(tree) or "register"
    schemas: list[TagSchema] = []

    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        for dec in node.decorator_list:
            kind = None
            explicit_name = None
            template_name = None
            takes_context = False

            # Forme @register.filter / @register.simple_tag / @register.tag
            # (sans parenthèses — décorateur nu, ast.Attribute direct).
            if isinstance(dec, ast.Attribute) and isinstance(dec.value, ast.Name) and dec.value.id == register_name:
                if dec.attr in _KNOWN_KINDS:
                    kind = dec.attr

            # Forme @register.filter(...) / @register.simple_tag(...) /
            # @register.inclusion_tag(...) / @register.tag(...) (appelé).
            elif isinstance(dec, ast.Call):
                fattr = dec.func
                if isinstance(fattr, ast.Attribute) and isinstance(fattr.value, ast.Name) \
                        and fattr.value.id == register_name and fattr.attr in _KNOWN_KINDS:
                    kind = fattr.attr
                    if kind == "inclusion_tag":
                        if dec.args:
                            arg0 = dec.args[0]
                            if isinstance(arg0, ast.Constant) and isinstance(arg0.value, str):
                                template_name = arg0.value
                    for kw in dec.keywords:
                        if kw.arg == "name" and isinstance(kw.value, ast.Constant):
                            explicit_name = kw.value.value
                        elif kw.arg == "takes_context" and isinstance(kw.value, ast.Constant):
                            takes_context = bool(kw.value.value)
                    # @register.filter("nom", func) / positionnel simple
                    if kind == "filter" and dec.args and isinstance(dec.args[0], ast.Constant) \
                            and isinstance(dec.args[0].value, str):
                        explicit_name = dec.args[0].value

            if kind is None:
                continue

            params = [a.arg for a in node.args.args]
            if params and params[0] in ("context",):
                takes_context = True

            schemas.append(TagSchema(
                kind=kind,
                registered_name=explicit_name or node.name,
                function_name=node.name,
                args=params,
                takes_context=takes_context,
                template_name=template_name,
                source_file=path, lineno=node.lineno,
                end_lineno=getattr(node, "end_lineno", node.lineno),
                app_name=app_name,
            ))
            break  # un seul décorateur register.* reconnu par fonction

    return schemas


def get_tag_source(schema: TagSchema) -> str:
    """Code source réel du tag/filtre (fonction complète, décorateur
    inclus) — lecture seule, même principe que
    django_admin_analyzer.get_method_source."""
    if not schema.source_file:
        return ""
    try:
        src = schema.source_file.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(src)
    except (SyntaxError, OSError):
        return ""
    lines = src.splitlines(keepends=True)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == schema.function_name and node.lineno == schema.lineno:
            start = node.decorator_list[0].lineno if node.decorator_list else node.lineno
            return "".join(lines[start - 1:node.end_lineno])
    return ""


_HEADER = (
    '"""Templatetags personnalisés — générés/édités via Serena."""\n'
    "from django import template\n\n"
    "register = template.Library()\n\n\n"
)


def _ensure_module(templatetags_dir: Path, module_name: str) -> Path:
    """Crée templatetags/__init__.py et templatetags/<module_name>.py s'ils
    n'existent pas encore — Django exige le premier pour que le second soit
    importable via {% load %}."""
    templatetags_dir.mkdir(parents=True, exist_ok=True)
    init_file = templatetags_dir / "__init__.py"
    if not init_file.is_file():
        init_file.write_text("", encoding="utf-8")
    module_path = templatetags_dir / f"{module_name}.py"
    if not module_path.is_file():
        module_path.write_text(_HEADER, encoding="utf-8")
    return module_path


def _append_skeleton(module_path: Path, skeleton: str) -> None:
    src = module_path.read_text(encoding="utf-8", errors="replace")
    new_src = src + skeleton
    ast.parse(new_src)  # filet de sécurité
    backup = module_path.with_suffix(module_path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    module_path.write_text(new_src, encoding="utf-8")


def create_filter(app_dir: Path, module_name: str, filter_name: str, function_name: str) -> Path:
    """Ajoute un nouveau filtre @register.filter(name="...") — squelette
    `def func(value): return value` (identité, à éditer ensuite)."""
    module_path = _ensure_module(app_dir / "templatetags", module_name)
    skeleton = (
        f'\n@register.filter(name="{filter_name}")\n'
        f"def {function_name}(value):\n"
        f"    # TODO — filtre généré par Serena\n"
        f"    return value\n"
    )
    _append_skeleton(module_path, skeleton)
    return module_path


def create_simple_tag(
    app_dir: Path, module_name: str, tag_name: str, function_name: str,
    args: list[str] | None = None, takes_context: bool = False,
) -> Path:
    """Ajoute un nouveau tag @register.simple_tag(name="...")."""
    module_path = _ensure_module(app_dir / "templatetags", module_name)
    params = list(args or [])
    if takes_context:
        params = ["context"] + params
    params_src = ", ".join(params)
    kwargs_src = ", takes_context=True" if takes_context else ""
    skeleton = (
        f'\n@register.simple_tag(name="{tag_name}"{kwargs_src})\n'
        f"def {function_name}({params_src}):\n"
        f"    # TODO — tag généré par Serena\n"
        f'    return ""\n'
    )
    _append_skeleton(module_path, skeleton)
    return module_path


def create_inclusion_tag(
    app_dir: Path, module_name: str, tag_name: str, function_name: str,
    template_name: str, args: list[str] | None = None, takes_context: bool = False,
) -> Path:
    """Ajoute un nouveau tag @register.inclusion_tag("chemin/template.html",
    name="..."). Le template lui-même n'est pas créé automatiquement (il
    peut déjà exister, ou être créé ensuite via le Constructeur de
    Templates) — seul le squelette Python est écrit ici, avec un
    contexte de retour vide prêt à compléter."""
    module_path = _ensure_module(app_dir / "templatetags", module_name)
    params = list(args or [])
    if takes_context:
        params = ["context"] + params
    params_src = ", ".join(params)
    kwargs_src = ", takes_context=True" if takes_context else ""
    skeleton = (
        f'\n@register.inclusion_tag("{template_name}", name="{tag_name}"{kwargs_src})\n'
        f"def {function_name}({params_src}):\n"
        f"    # TODO — tag d'inclusion généré par Serena\n"
        f"    return {{}}\n"
    )
    _append_skeleton(module_path, skeleton)
    return module_path
