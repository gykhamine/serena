"""IR structuré pour les lignes d'import/#include — Serena
===============================================================
§correctif « imports en texte brut » : widgets/import_list_widget.py
éditait chaque ligne d'import (Python import/from, JS import...from,
C/C++ #include) comme UNE SEULE chaîne libre retapée à la main. Ce
module ajoute la décomposition en champs (module, alias, noms
importés...) pour les formes les plus courantes — round-trip texte ↔
champs, jamais une resynthèse approximative.

Les formes non reconnues (syntaxe rare, import conditionnel, #define,
#pragma...) restent éditées en ligne libre par ImportListWidget,
exactement comme un "leaf"/une règle CSS imbriquée ailleurs dans l'app
(§70/§71 : zone non reconnue préservée telle quelle, jamais mal
interprétée) — aucun changement dans parser.py, ce module ne fait que
reparser/régénérer une ligne déjà découpée."""
from __future__ import annotations

import re
from dataclasses import dataclass, field


# ── Python : "import a.b.c as x" | "from a.b import x, y as z" ─────────────
@dataclass
class PyImportSpec:
    form: str  # "import" | "from"
    module: str = ""
    alias: str = ""                        # form == "import" seulement
    names: list = field(default_factory=list)  # form == "from" : [(name, alias)]


_PY_IMPORT_RE = re.compile(r"^import\s+([\w.]+)(?:\s+as\s+(\w+))?\s*$")
_PY_FROM_RE = re.compile(r"^from\s+([\w.]+)\s+import\s+(.+)$")


def parse_python_import(line: str):
    text = line.strip()
    m = _PY_IMPORT_RE.match(text)
    if m:
        return PyImportSpec(form="import", module=m.group(1), alias=m.group(2) or "")
    m = _PY_FROM_RE.match(text)
    if m:
        names = []
        for part in m.group(2).split(","):
            part = part.strip()
            if not part or part == "(" or part == ")":
                continue
            part = part.strip("()").strip()
            if not part:
                continue
            if " as " in part:
                name, alias = part.split(" as ", 1)
                names.append((name.strip(), alias.strip()))
            else:
                names.append((part, ""))
        if not names:
            return None
        return PyImportSpec(form="from", module=m.group(1), names=names)
    return None


def render_python_import(spec: PyImportSpec) -> str:
    if spec.form == "import":
        line = f"import {spec.module}"
        return line + (f" as {spec.alias}" if spec.alias else "")
    parts = [(f"{n} as {a}" if a else n) for n, a in spec.names if n] or ["*"]
    return f"from {spec.module} import " + ", ".join(parts)


# ── JS : "import x from 'm'" | "import { a, b as c } from 'm'" |
#         "import * as ns from 'm'" | "import 'm'" ─────────────────────────
@dataclass
class JsImportSpec:
    style: str  # "default" | "named" | "namespace" | "bare"
    module: str = ""
    default_name: str = ""
    namespace_name: str = ""
    names: list = field(default_factory=list)  # [(name, alias)]


_Q = r"""['"]([^'"]+)['"]"""
_JS_BARE_RE = re.compile(r"^import\s+" + _Q + r"\s*;?\s*$")
_JS_NS_RE = re.compile(r"^import\s+\*\s+as\s+(\w+)\s+from\s+" + _Q + r"\s*;?\s*$")
_JS_NAMED_RE = re.compile(r"^import\s+(?:(\w+)\s*,\s*)?\{([^}]*)\}\s+from\s+" + _Q + r"\s*;?\s*$")
_JS_DEFAULT_RE = re.compile(r"^import\s+(\w+)\s+from\s+" + _Q + r"\s*;?\s*$")


def parse_js_import(line: str):
    text = line.strip()
    m = _JS_NS_RE.match(text)
    if m:
        return JsImportSpec(style="namespace", namespace_name=m.group(1), module=m.group(2))
    m = _JS_NAMED_RE.match(text)
    if m:
        names = []
        for part in m.group(2).split(","):
            part = part.strip()
            if not part:
                continue
            if " as " in part:
                name, alias = part.split(" as ", 1)
                names.append((name.strip(), alias.strip()))
            else:
                names.append((part, ""))
        return JsImportSpec(style="named", module=m.group(3),
                             default_name=m.group(1) or "", names=names)
    m = _JS_DEFAULT_RE.match(text)
    if m:
        return JsImportSpec(style="default", default_name=m.group(1), module=m.group(2))
    m = _JS_BARE_RE.match(text)
    if m:
        return JsImportSpec(style="bare", module=m.group(1))
    return None


def render_js_import(spec: JsImportSpec) -> str:
    if spec.style == "bare":
        return f"import '{spec.module}';"
    if spec.style == "namespace":
        return f"import * as {spec.namespace_name} from '{spec.module}';"
    if spec.style == "named":
        names = ", ".join((f"{n} as {a}" if a else n) for n, a in spec.names if n)
        prefix = f"{spec.default_name}, " if spec.default_name else ""
        return f"import {prefix}{{ {names} }} from '{spec.module}';"
    return f"import {spec.default_name} from '{spec.module}';"


# ── C/C++ : "#include <a/b.h>" | "#include \"a/b.h\"" ──────────────────────
@dataclass
class CIncludeSpec:
    angled: bool = True
    header: str = ""


_C_INCLUDE_RE = re.compile(r'^#include\s*(?:<([^>]+)>|"([^"]+)")\s*$')


def parse_c_include(line: str):
    m = _C_INCLUDE_RE.match(line.strip())
    if not m:
        return None
    if m.group(1) is not None:
        return CIncludeSpec(angled=True, header=m.group(1))
    return CIncludeSpec(angled=False, header=m.group(2))


def render_c_include(spec: CIncludeSpec) -> str:
    return f"#include <{spec.header}>" if spec.angled else f'#include "{spec.header}"'


_PARSERS = {"python": parse_python_import, "js": parse_js_import, "c": parse_c_include}
_RENDERERS = {"python": render_python_import, "js": render_js_import, "c": render_c_include}


def parse_line(lang: str, line: str):
    """Point d'entrée unique utilisé par ImportListWidget — renvoie
    None si la ligne ne correspond à aucune forme reconnue pour ce
    langage (repli sur l'édition en texte libre côté widget)."""
    parser = _PARSERS.get(lang)
    return parser(line) if parser else None


def render_spec(lang: str, spec) -> str:
    return _RENDERERS[lang](spec)
