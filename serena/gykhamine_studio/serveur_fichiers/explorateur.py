"""Explorateur de dépendances de Serena pour la page (sans les explications par IA) : ses chargeurs, rejoués sans GTK."""
from __future__ import annotations

import ast
import copy
import inspect
from pathlib import Path
from types import FunctionType, MethodType, SimpleNamespace

from .edition import _serena

_OPS: dict = {}      # (projet, id) -> opération déjà listée
_SOURCES = {"py": ("py_project", "py_installed", "commands_path", "c_project", "c_system"),
            "js": ("js_project",), "c": ("c_system", "c_project", "commands_path"), "sh": ("commands_path",)}


class _Rejoue:
    """Porteur des méthodes du dialogue : ce qu'il aurait affiché est gardé dans `recu`."""

    def __init__(self, mod, racine):
        self.mod, self.project_root, self.recu = mod, racine, []
        self.log = lambda *a: None
        self.globaux = {**vars(mod), "GLib": SimpleNamespace(idle_add=lambda f, *a: f(*a))}

    def _populate_nav_pushing(self, ops, error=""):
        if error and not ops:
            raise ValueError(error)
        self.recu = ops

    def _show_operation(self, op):
        self.recu = [op]

    def __getattr__(self, nom):
        brut = inspect.getattr_static(self.mod.UniversalBuilderDialog, nom)
        if isinstance(brut, staticmethod):
            brut = brut.__func__
            return FunctionType(brut.__code__, self.globaux, nom, brut.__defaults__)
        if isinstance(brut, FunctionType):
            return MethodType(FunctionType(brut.__code__, self.globaux, nom, brut.__defaults__), self)
        return brut


def _fiche(projet: str, op) -> dict:
    _OPS[projet, op.id] = op
    x = op.extra or {}
    return {"id": op.id, "nom": op.symbol, "doc": (op.documentation or "")[:4000], "signature": op.signature,
            "explorer": any(x.get(k) for k in ("_is_module_node", "_is_class_node", "_is_header_node", "_is_include_dir_node")),
            "commande": bool(x.get("_is_command_node")), "langage": op.language,
            "params": [{"nom": p.name, "type": p.annotation, "defaut": p.default, "requis": p.required,
                        "aide": p.description} for p in op.parameters]}


def explorer(projet: str, racine: Path, famille: str, d: dict) -> dict:
    """d.action : sources, liste (source), ouvrir (id) ou appel (id, valeurs, options)."""
    action = d["action"]
    if action == "sources":
        return {"sources": _SOURCES[famille]}
    mod = _serena("widgets.universal_builder_dialog")
    r = _Rejoue(mod, racine)
    if action == "liste":
        source = d["source"]
        if source not in _SOURCES[famille]:
            raise ValueError(source)
        charger = getattr(r, "_load_commands" if source == "commands_path" else "_load_" + source)
        ops = charger(bool(d.get("importes"))) if source in ("py_installed", "c_system") else charger()
        return {"ops": [_fiche(projet, o) for o in ops]}
    op = _OPS[projet, d["id"]]
    x = op.extra or {}
    if action == "ouvrir":
        if x.get("_is_command_node"):
            r._expand_command(op)
        elif x.get("_is_class_node"):
            r._thread_expand_py_class(x.get("_class_module", op.module), op.symbol)
        elif x.get("_is_module_node"):
            r._thread_expand_py(op.symbol, x.get("_origin", ""))
        elif x.get("_is_header_node"):
            r._thread_expand_header(op.source_file)
        elif x.get("_is_include_dir_node"):
            r._thread_expand_include_dir(x.get("_dir_path", op.source_file), x.get("_c_kind", "system"))
        return {"ops": [_fiche(projet, o) for o in r.recu]}
    op = copy.deepcopy(op) if not x.get("_schema") else copy.copy(op)
    if d.get("methode"):
        return {"code": op.to_method_source(), "imports": []}
    o = d.get("options", {})
    op.usage_mode = "reference" if o.get("reference") else "call"
    for champ in ("assign_to", "bound_object", "import_alias"):
        setattr(op, champ, str(o.get(champ, "")).strip())
    op.import_as_symbol = bool(o.get("import_as_symbol"))
    if op.language == mod.LANG_COMMAND:
        op.execution_backend = _backend(mod, famille, o.get("backend"))
        entrees = [li for li in str(o.get("stdin", "")).split("\n") if li]
        op.extra = {**(op.extra or {}), "stdin_lines": entrees, "capture_output": bool(o.get("capture"))}
    code = op.generate_call({k: str(v) for k, v in d.get("valeurs", {}).items()})
    if op.assign_to and famille in ("py", "js", "c") and not code.startswith((op.assign_to, "import ", "#")):
        code = f"{op.assign_to} = {code}"
    return {"code": code, "imports": list(op.required_imports)}


def _backend(mod, famille: str, choix) -> str:
    if famille == "sh":
        return mod.BACKEND_SHELL
    if famille == "c":
        return mod.BACKEND_C_SYSTEM
    return mod.BACKEND_OS_SYSTEM if choix == "os.system" else mod.BACKEND_SUBPROCESS


def importer(texte: str, suffixe: str, imports: list) -> str:
    """Ajoute les imports manquants après ceux du fichier."""
    c = suffixe in (".c", ".h", ".cpp", ".cc", ".cxx", ".hpp", ".hxx")
    if not (c or suffixe in (".py", ".pyw")):
        return texte
    voulus = [i if i.startswith(("import ", "from ", "#include")) else f"#include <{i}>" if c else f"import {i}" for i in imports]
    lignes = texte.split("\n")
    presents = {li.strip() for li in lignes}
    neufs = [i for i in dict.fromkeys(voulus) if i not in presents]
    if not neufs:
        return texte
    if c:
        pos = max((n + 1 for n, li in enumerate(lignes) if li.startswith("#include")), default=0)
    else:
        corps = ast.parse(texte).body
        tete = [n for k, n in enumerate(corps) if isinstance(n, (ast.Import, ast.ImportFrom))
                or k == 0 and isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)]
        pos = max((n.end_lineno for n in tete), default=0)
    lignes[pos:pos] = neufs
    return "\n".join(lignes)
