"""Analyseur de fichiers JavaScript — Serena
==========================================================
Même patron exact que widgets/native_module_analyzer.py (C/C++) et
widgets/logic_module_analyzer.py (Python) — §4/§68 : scan (lecture seule),
correspondance node_id/source_file/line réelle, édition imbriquée déléguée
à js_ir.py (comme les deux autres délèguent respectivement à native_ir.py
et logic_ir.py). Analyse par l'AST Tree-sitter JavaScript (socle partagé ts_core.py,
texte relu par offsets d'octets, jamais reconstruit) ; repli sur le scanner par
regex + comptage d'accolades ci-dessous si Tree-sitter est absent ou si le
fichier contient une erreur de syntaxe : couvre les fonctions déclarées
(``function nom(...) { ... }``), les fonctions fléchées assignées à une
variable (``const nom = (...) => { ... }``) et les classes
(``class Nom [extends Base] { ... }``) — tout le reste du fichier reste du
texte non capturé, jamais mal interprété (§70/§71)."""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path
from ..i18n import t

_IGNORED_DIRS = {"__pycache__", ".git", "venv", "env", ".venv", "node_modules", "migrations"}
from .. import js_ir
from ..native_ir import _find_matching, NativeSyntaxError
from ..async_utils import run_async
from ..ts_core import parse as _ts_parse

_JS_EXTS = {".js", ".mjs", ".cjs", ".jsx"}

_FUNCTION_DECL_RE = re.compile(
    r'^[ \t]*(?:export\s+(?:default\s+)?)?(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)\s*\(([^)]*)\)\s*\{',
    re.MULTILINE,
)
_ARROW_FN_RE = re.compile(
    r'^[ \t]*(?:export\s+(?:default\s+)?)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\(([^)]*)\)\s*=>\s*\{',
    re.MULTILINE,
)
_CLASS_DECL_RE = re.compile(
    r'^[ \t]*(?:export\s+(?:default\s+)?)?class\s+([A-Za-z_$][\w$]*)(?:\s+extends\s+[A-Za-z_$][\w$.]*)?\s*\{',
    re.MULTILINE,
)


@dataclass
class JsFunctionSchema:
    """Une fonction (déclarée ou fléchée) détectée, avec sa correspondance
    source_file/[line_start, line_end] réelle (§68)."""
    name: str
    params_raw: str
    kind: str            # "function" | "arrow"
    code: str             # texte complet (signature + corps)
    line_start: int
    line_end: int
    source_file: Path
    calls: list | None = None  # noms appelés (AST) ; None = inconnu (repli regex)


@dataclass
class JsClassSchema:
    """Une classe JS détectée (nom, éventuelle classe de base, position)."""
    name: str
    extends: str
    code: str
    line_start: int
    line_end: int
    source_file: Path


@dataclass
class JsFileSchema:
    path: Path
    functions: list[JsFunctionSchema] = field(default_factory=list)
    classes: list[JsClassSchema] = field(default_factory=list)


def find_js_files(project_root: Path) -> list[Path]:
    if not project_root or not project_root.is_dir():
        return []
    found: set[Path] = set()
    for p in project_root.rglob("*"):
        if not p.is_file() or p.suffix not in _JS_EXTS:
            continue
        try:
            rel_parts = p.relative_to(project_root).parts
        except ValueError:
            continue
        if any(part in _IGNORED_DIRS or part == "node_modules" for part in rel_parts):
            continue
        found.add(p)
    return sorted(found)


def find_js_files_async(project_root: Path, on_done=None, on_error=None):
    """Variante asynchrone de `find_js_files` (parcours récursif de tout le
    projet, `rglob("*")`)."""
    return run_async(lambda: find_js_files(project_root), on_done=on_done, on_error=on_error)


def _extent(code: str, brace_idx: int) -> int | None:
    try:
        return _find_matching(code, brace_idx, "{", "}")
    except NativeSyntaxError:
        return None


def _js_item(d):
    """(genre, nom, paramètres, corps) d'une déclaration JS capturée (fonction, flèche à corps { }), sinon None."""
    if d.type in ("function_declaration", "generator_function_declaration"):
        return "function", d.field("name"), d.field("parameters"), d.field("body")
    if d.type in ("lexical_declaration", "variable_declaration") and len(d.kids) == 1:
        v = d.kids[0].field("value")
        if v is not None and v.type == "arrow_function":
            return "arrow", d.kids[0].field("name"), v.field("parameters") or v.field("parameter"), v.field("body")


def _js_calls(raw: bytes, body) -> list:
    """Noms appelés (syntaxiques) dans un corps : f(), obj.m(), new C() — ordre d'apparition, sans doublon."""
    acc, st = [], [body]
    while st:
        x = st.pop()
        f = x.field("function") if x.type == "call_expression" else x.field("constructor") if x.type == "new_expression" else None
        f = f.field("property") if f is not None and f.type == "member_expression" else f
        if f is not None and f.type in ("identifier", "property_identifier"):
            acc.append(raw[f.start_byte:f.end_byte].decode("utf-8", "replace"))
        st.extend(reversed(x.kids))
    return list(dict.fromkeys(acc))


def _ts_fill(schema: JsFileSchema, code: str) -> bool:
    """Remplit `schema` depuis l'AST Tree-sitter (fonctions, flèches, classes, à tout niveau d'imbrication sauf
    dans une déclaration déjà capturée) ; False -> l'appelant applique le repli regex."""
    raw = code.encode("utf-8")
    with _ts_parse("javascript", raw) as root:
        if root is None or root.has_error:
            return False
        st = list(reversed(root.kids))
        while st:
            n = st.pop()
            d = n.field("declaration") if n.type == "export_statement" else None
            d = n if d is None else d
            item = _js_item(d)
            cls = d.type == "class_declaration"
            nm = d.field("name") if cls else item[1] if item else None
            if nm is None or nm.type != "identifier" or (item and (item[3] is None or item[3].type != "statement_block")):
                st.extend(reversed(n.kids))
                continue
            rec = dict(name=raw[nm.start_byte:nm.end_byte].decode("utf-8", "replace"),
                       code=raw[raw.rfind(b"\n", 0, n.start_byte) + 1:n.end_byte].decode("utf-8", "replace"),
                       line_start=n.start_point.row, line_end=n.end_point.row, source_file=schema.path)
            if cls:
                hr = next((k for k in d.kids if k.type == "class_heritage"), None)
                base = next(iter(hr.kids), None) if hr is not None else None
                schema.classes.append(JsClassSchema(extends=raw[base.start_byte:base.end_byte].decode("utf-8", "replace") if base is not None else "", **rec))
            else:
                p = item[2]
                pt = raw[p.start_byte:p.end_byte].decode("utf-8", "replace") if p is not None else ""
                schema.functions.append(JsFunctionSchema(kind=item[0], params_raw=(pt[1:-1] if p is not None and p.type == "formal_parameters" else pt).strip(),
                                                         calls=_js_calls(raw, item[3]), **rec))
    schema.functions.sort(key=lambda f: f.line_start)
    schema.classes.sort(key=lambda c: c.line_start)
    return True


def analyze_js_file(path: Path) -> JsFileSchema:
    code = path.read_text(encoding="utf-8", errors="replace")
    schema = JsFileSchema(path=path)
    try:
        if _ts_fill(schema, code):  # AST Tree-sitter ; sinon repli regex ci-dessous
            return schema
    except Exception:  # API Tree-sitter inattendue : jamais perdre le fichier, repli regex
        schema.functions.clear()
        schema.classes.clear()
    captured: list[tuple[int, int]] = []  # évite de re-capturer un bloc imbriqué

    def _already_captured(start: int) -> bool:
        return any(s <= start < e for s, e in captured)

    for m in _FUNCTION_DECL_RE.finditer(code):
        if _already_captured(m.start()):
            continue
        close_b = _extent(code, m.end() - 1)
        if close_b is None:
            continue
        captured.append((m.start(), close_b + 1))
        schema.functions.append(JsFunctionSchema(
            name=m.group(1), params_raw=m.group(2).strip(), kind="function",
            code=code[m.start():close_b + 1],
            line_start=code.count("\n", 0, m.start()),
            line_end=code.count("\n", 0, close_b),
            source_file=path,
        ))

    for m in _ARROW_FN_RE.finditer(code):
        if _already_captured(m.start()):
            continue
        close_b = _extent(code, m.end() - 1)
        if close_b is None:
            continue
        end = close_b + 1
        k = end
        while k < len(code) and code[k] in " \t":
            k += 1
        if k < len(code) and code[k] == ";":
            end = k + 1
        captured.append((m.start(), end))
        schema.functions.append(JsFunctionSchema(
            name=m.group(1), params_raw=m.group(2).strip(), kind="arrow",
            code=code[m.start():end],
            line_start=code.count("\n", 0, m.start()),
            line_end=code.count("\n", 0, end - 1),
            source_file=path,
        ))

    for m in _CLASS_DECL_RE.finditer(code):
        if _already_captured(m.start()):
            continue
        close_b = _extent(code, m.end() - 1)
        if close_b is None:
            continue
        captured.append((m.start(), close_b + 1))
        extends_m = re.search(r'extends\s+([A-Za-z_$][\w$.]*)', m.group(0))
        schema.classes.append(JsClassSchema(
            name=m.group(1), extends=extends_m.group(1) if extends_m else "",
            code=code[m.start():close_b + 1],
            line_start=code.count("\n", 0, m.start()),
            line_end=code.count("\n", 0, close_b),
            source_file=path,
        ))

    schema.functions.sort(key=lambda f: f.line_start)
    schema.classes.sort(key=lambda c: c.line_start)
    return schema


def build_reverse_call_index(files: list[JsFileSchema]) -> dict:
    """§correctif « brancher tous les constructeurs no-code » (19/09/2026) :
    {nom_de_fonction: [(file_schema, appelante), ...]} — même esprit que
    logic_module_analyzer.build_reverse_call_index côté Python (« quelle(s)
    fonction(s) appellent X ? »), mais par simple recherche de motif
    `nom(` dans le texte déjà capturé de chaque fonction (`fn.calls` = appels réels de l'AST
    Tree-sitter quand il est disponible, sinon repli sur ce motif texte). Aucun
    nouveau scan de fichier : réutilise `.code`, déjà lu en mémoire par
    analyze_js_file. Les classes JS ne sont pas découpées en méthodes
    (décision du 16/09/2026), donc seules les fonctions de haut niveau
    sont indexées, comme appelantes et comme appelées."""
    all_names = {fn.name for f in files for fn in f.functions}
    patterns = {name: re.compile(r'\b' + re.escape(name) + r'\s*\(') for name in all_names}
    index: dict[str, list] = {}
    for f in files:
        for fn in f.functions:
            for name, pat in patterns.items():
                if name != fn.name and (name in fn.calls if fn.calls is not None else pat.search(fn.code)):
                    index.setdefault(name, []).append((f, fn))
    return index


def analyze_project(project_root: Path) -> list[JsFileSchema]:
    schemas = []
    for f in find_js_files(project_root):
        try:
            schemas.append(analyze_js_file(f))
        except Exception:
            # Ne jamais faire échouer tout le scan pour un fichier illisible
            # (encodage, minifié, binaire mal détecté...) — §71.
            continue
    return schemas


# ── Édition du corps d'une fonction (via js_ir) ──────────────────────────
def get_function_body_nodes(fn: JsFunctionSchema) -> list:
    code = fn.code
    open_b = code.find("{")
    close_b = code.rfind("}")
    if open_b == -1 or close_b == -1 or close_b <= open_b:
        return []
    return js_ir.parse_block(code[open_b + 1:close_b])


def rewrite_function_body(fn: JsFunctionSchema, nodes: list) -> None:
    """Régénère le corps de la fonction depuis l'arbre édité et le splice
    dans le fichier source, à l'emplacement exact [line_start, line_end]
    (§71/§93 : jamais de réécriture du fichier entier), avec sauvegarde
    .bak — même patron que native_module_analyzer.rewrite_function_body."""
    path = fn.source_file
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
    old_code = "".join(lines[fn.line_start:fn.line_end + 1])
    open_b = old_code.find("{")
    if open_b == -1:
        raise ValueError(t("widgets/js_module_analyzer.py:r:287:25"))
    signature = old_code[:open_b + 1]
    close_b = old_code.rfind("}")
    trailer = old_code[close_b:]
    new_body = js_ir.render_indented_body(nodes, "  ")
    new_code = signature.rstrip("\n") + "\n" + new_body + trailer.lstrip("\n") \
        if not trailer.startswith("}\n") else signature.rstrip("\n") + "\n" + new_body + trailer

    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text("".join(lines), encoding="utf-8")

    new_lines = lines[:fn.line_start] + [new_code if new_code.endswith("\n") else new_code + "\n"] + lines[fn.line_end + 1:]
    path.write_text("".join(new_lines), encoding="utf-8")


def append_new_function(path: Path, name: str, params_raw: str, arrow: bool = False) -> None:
    """§56 (même principe que native_module_analyzer.append_new_function) :
    ajoute un SQUELETTE en fin de fichier — jamais de remplacement du
    contenu existant."""
    if arrow:
        skeleton = f"\nconst {name} = ({params_raw.strip()}) => {{\n  // TODO\n}};\n"
    else:
        skeleton = f"\nfunction {name}({params_raw.strip()}) {{\n  // TODO\n}}\n"
    if path.exists():
        with path.open("a", encoding="utf-8") as f:
            f.write(skeleton)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(skeleton.lstrip("\n"), encoding="utf-8")


def append_new_class(path: Path, name: str, extends: str = "") -> None:
    """Même principe qu'append_new_function : ajoute un SQUELETTE de classe
    en fin de fichier — jamais de remplacement du contenu existant.
    Comble le manque « classes en lecture seule uniquement »."""
    heritage = f" extends {extends.strip()}" if extends.strip() else ""
    skeleton = f"\nclass {name}{heritage} {{\n  constructor() {{\n    // TODO\n  }}\n}}\n"
    if path.exists():
        with path.open("a", encoding="utf-8") as f:
            f.write(skeleton)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(skeleton.lstrip("\n"), encoding="utf-8")
