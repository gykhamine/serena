"""Analyseur de fichiers C/C++ natifs — Serena
===================================================================
Scan (lecture seule) du cahier des charges « PROMPT MAÎTRE — CONSTRUCTEUR
LOW-CODE C/C++ NATIF LINUX → PYTHON → DJANGO » (Écriture) :

  §6  Détection automatique des fichiers (*.c/*.h/*.cc/*.cpp/*.cxx/*.hpp/
      *.hh/*.hxx + CMakeLists.txt/Makefile/meson.build/setup.py/
      pyproject.toml).
  §7  Détection du rôle des fichiers (SOURCE/HEADER/PYTHON BINDING/
      LIBRARY/EXECUTABLE/BUILD CONFIGURATION/TEST/UNKNOWN).
  §68 Correspondance node ↔ source (node_id/source_file/line) — chaque
      fonction garde son fichier + ses lignes [start, end] réelles.

Ne réanalyse pas le C/C++ depuis zéro : réutilise TEL QUEL le parseur de
blocs déjà présent dans parser.py (_parse_c_blocks, via parse_blocks) —
§4 du cahier des charges général : ne jamais dupliquer un composant
existant. L'édition imbriquée du corps d'une fonction (si/pour/tant que)
est déléguée à native_ir.py, comme logic_module_analyzer.py délègue à
logic_ir.py.

Fichiers C/C++ : les fonctions, prototypes, méthodes (en ligne ou `Classe::methode`),
includes, macros, struct/union/enum/class, namespaces, typedef, variables, appels et zones
d'erreur viennent du vrai AST (Tree-sitter, c_ast.py : grammaire C pour .c/.h, C++ pour
.cc/.cpp/.cxx/.hpp/.hh/.hxx et pour un .h en erreur de grammaire C) ; le texte est relu tel
quel dans le fichier original par offsets. Repli sur les regex ci-dessous si Tree-sitter
est indisponible ou si le fichier contient une erreur de syntaxe (C++ : tout le fichier).
"""
from __future__ import annotations
from ..erreurs import journaliser_erreur
import re
from dataclasses import dataclass, field
from pathlib import Path

from .django_project_utils import _IGNORED_DIRS
from ..parser import parse_blocks
from .. import native_ir
from ..async_utils import run_async
from . import c_ast
from ..i18n import t

# §7 : rôles sémantiques de fichier.
ROLE_HEADER = "HEADER"
ROLE_SOURCE = "SOURCE"
ROLE_PYTHON_BINDING = "PYTHON BINDING"
ROLE_LIBRARY = "LIBRARY"
ROLE_EXECUTABLE = "EXECUTABLE"
ROLE_BUILD_CONFIG = "BUILD CONFIGURATION"
ROLE_TEST = "TEST"
ROLE_UNKNOWN = "UNKNOWN"

_SOURCE_EXTS = {".c", ".cc", ".cpp", ".cxx"}
_HEADER_EXTS = {".h", ".hpp", ".hh", ".hxx"}
_BUILD_FILENAMES = {
    "CMakeLists.txt", "Makefile", "makefile", "meson.build",
    "setup.py", "pyproject.toml",
}
# §10 : correspondance C/C++ ↔ Python — indicative, jamais bloquante (§10
# dernier § : « ne jamais supposer qu'un char* signifie toujours str »).
CPP_TO_PY_TYPE = {
    "bool": "bool", "char": "str / bytes (selon contrat)",
    "int": "int", "unsigned int": "int", "unsigned": "int",
    "short": "int", "long": "int", "long long": "int",
    "float": "float", "double": "float", "long double": "float",
    "size_t": "int", "ptrdiff_t": "int", "void": "None",
}


@dataclass
class NativeFunctionSchema:
    """§23 : FunctionSchema — une fonction/méthode C/C++ détectée."""
    name: str
    return_type: str
    params_raw: str          # texte brut entre parenthèses — §10 : jamais sur-interprété
    code: str                # code complet (signature + { ... })
    line_start: int          # 0-indexed, inclus
    line_end: int            # 0-indexed, inclus
    source_file: Path
    class_name: str = ""     # struct/class englobante (méthode), "" sinon
    ast: dict = field(default_factory=dict)  # enregistrement Tree-sitter (c_ast) : offsets, storage, paramètres, appels, syntax_error
    namespace: str = ""      # C++ : namespace englobant (« a::b »), lu par callable_operation.from_native_function
    signature = property(lambda self: " ".join(self.ast.get("declaration_text", "").split()).rstrip("; "))  # texte réel (lu par from_native_function)

    @property
    def python_hint(self) -> str:
        return CPP_TO_PY_TYPE.get(self.return_type.strip(), self.return_type.strip() or "?")


@dataclass
class NativeStructClassSchema:
    """Une définition struct/class détectée, avec sa correspondance
    source_file/[line_start, line_end] réelle — même patron que
    NativeFunctionSchema (§68), pour permettre une réécriture chirurgicale
    (native_struct_class_widget.py → rewrite_struct_class ci-dessous)."""
    name: str
    keyword: str          # "struct" | "class"
    is_template: bool
    code: str              # texte complet (template + signature + corps + ';')
    line_start: int
    line_end: int
    source_file: Path


@dataclass
class NativeFileSchema:
    """Un fichier C/C++ scanné, avec son rôle (§7) et ses fonctions (§68)."""
    path: Path
    role: str
    functions: list[NativeFunctionSchema] = field(default_factory=list)
    structs_classes: list[str] = field(default_factory=list)
    struct_class_defs: list[NativeStructClassSchema] = field(default_factory=list)
    methods: list[NativeFunctionSchema] = field(default_factory=list)  # prototypes/méthodes lus dans le code
    c_items: list[dict] = field(default_factory=list)  # includes, macros, struct/union/enum/class, namespaces, typedef, variables, erreurs (c_ast)
    callables = property(lambda self: self.functions + self.methods)


# ── Scan (§6) ────────────────────────────────────────────────────────────
def find_native_files(project_root: Path) -> list[Path]:
    """Scanne les fichiers sources/headers C/C++ ainsi que les fichiers de
    build réellement présents (§6) — jamais une arborescence imposée
    (§5 : « le scanner doit comprendre l'organisation réelle »)."""
    if not project_root or not project_root.is_dir():
        return []
    exts = _SOURCE_EXTS | _HEADER_EXTS
    found: set[Path] = set()
    for p in project_root.rglob("*"):
        if not p.is_file():
            continue
        try:
            rel_parts = p.relative_to(project_root).parts
        except ValueError:
            continue
        if any(part in _IGNORED_DIRS for part in rel_parts):
            continue
        if p.suffix in exts or p.name in _BUILD_FILENAMES:
            found.add(p)
    return sorted(found)


def find_native_files_async(project_root: Path, on_done=None, on_error=None):
    """Variante asynchrone de `find_native_files` (parcours récursif de
    TOUT le projet, `rglob("*")`)."""
    return run_async(lambda: find_native_files(project_root), on_done=on_done, on_error=on_error)


def _detect_role(path: Path, code: str) -> str:
    """§7 : détection du rôle — heuristiques simples, jamais bloquantes
    (l'utilisateur peut toujours ouvrir n'importe quel fichier via
    [Voir le code])."""
    if path.name in _BUILD_FILENAMES:
        return ROLE_BUILD_CONFIG
    parts_lower = {p.lower() for p in path.parts}
    if "test" in parts_lower or "tests" in parts_lower or path.stem.lower().startswith("test_"):
        return ROLE_TEST
    if path.suffix in _HEADER_EXTS:
        return ROLE_HEADER
    if path.suffix in _SOURCE_EXTS:
        # §10/§73 : indices de binding Python (CPython C-API) — jamais une
        # certitude, un simple indice affiché à l'utilisateur.
        if "Python.h" in code or "PyMethodDef" in code or "PyModule_Create" in code or "PYBIND11_MODULE" in code:
            return ROLE_PYTHON_BINDING
        if "int main(" in code or "int main (" in code or "int main ()" in code or "int main()" in code:
            return ROLE_EXECUTABLE
        return ROLE_LIBRARY if "shared" in parts_lower or "lib" in parts_lower else ROLE_SOURCE
    return ROLE_UNKNOWN


_STRUCT_CLASS_SCAN_RE = re.compile(
    r'^[ \t]*(?:template\s*<[^;{}]*>\s*)?(struct|class)\s+([A-Za-z_]\w*)\b[^;{}]*\{',
    re.MULTILINE,
)


def _find_struct_class_blocks(code: str) -> list[dict]:
    """Scanner dédié (indépendant de parser.py, §4 : ne duplique pas
    parse_blocks mais ne le détourne pas non plus pour un usage auquel il
    n'était pas destiné) — repère chaque définition struct/class de plus
    haut niveau, template compris, avec ses lignes [start, end] réelles
    (§68), en s'appuyant sur les utilitaires de comptage d'accolades déjà
    présents dans native_ir.py (_find_matching, jamais réimplémentés)."""
    blocks: list[dict] = []
    for m in _STRUCT_CLASS_SCAN_RE.finditer(code):
        # Ignore les matches situés à l'intérieur d'un bloc déjà capturé
        # (struct/class imbriquée — laissée à l'édition opaque du parent).
        if any(b["start_off"] <= m.start() < b["end_off"] for b in blocks):
            continue
        keyword = m.group(1)
        brace_idx = m.end() - 1
        try:
            close_b = native_ir._find_matching(code, brace_idx, "{", "}")
        except native_ir.NativeSyntaxError:
            continue
        end_off = close_b + 1
        # ';' final de la définition (obligatoire en C++ pour struct/class).
        k = end_off
        while k < len(code) and code[k] in " \t":
            k += 1
        if k < len(code) and code[k] == ";":
            end_off = k + 1
        start_off = m.start()
        is_template = "template" in code[start_off:m.start(1)]
        blocks.append({
            "name": m.group(2), "keyword": keyword, "is_template": is_template,
            "start_off": start_off, "end_off": end_off,
            "line_start": code.count("\n", 0, start_off),
            "line_end": code.count("\n", 0, end_off - 1),
        })
    return blocks


_blank = lambda t: re.sub(r"[^\n]", " ", t)  # masque sans décaler les lignes
_NOISE_RE = re.compile(r'/\*.*?\*/|//[^\n]*|^[ \t]*#(?:[^\n]*\\\n)*[^\n]*', re.S | re.M)
_BODY_RE = re.compile(r'(\)[^;{}()]*)\{([^{}]*\})')
_TAIL = r'(?:[^;{}()]|\([^;{}]*\))'
_DECL_RE = re.compile(r'((?:[A-Za-z_](?:[\w \t*&<>,~]|::)*?[ \t*&]))(~?[A-Za-z_]\w*)\s*\(((?:[^;{}()]|\([^;{}()]*\))*?)\)' + _TAIL + r'*?[;{]')
_NOT_DECL = {"if", "while", "for", "switch", "return", "else", "case", "sizeof", "new", "delete", "typedef", "using", "goto", "throw", "do"}


def _c_records(code: str, path: Path):
    """Enregistrements Tree-sitter d'un fichier C/C++, sinon None (repli regex : Tree-sitter absent, autre langage,
    erreur de syntaxe C++). .c -> grammaire C (erreurs tolérées, par enregistrement) ; .h -> C, puis C++ si la grammaire C
    signale une erreur ; .cc/.cpp/.cxx/.hpp/.hh/.hxx -> C++ (aucune erreur admise, sinon repli regex)."""
    if path.suffix not in _SOURCE_EXTS | _HEADER_EXTS:
        return None
    recs = c_ast.scan(code, "c") if path.suffix in (".c", ".h") else None
    if path.suffix == ".c" or (recs and path.suffix == ".h" and not any(r["syntax_error"] for r in recs)):
        return recs
    recs = c_ast.scan(code, "cpp")
    return None if recs and any(r["syntax_error"] for r in recs) else recs


def scan_declarations(code: str, path: Path, recs: list | None = None) -> list[NativeFunctionSchema]:
    """Prototypes/définitions/méthodes lus dans le CODE réel (jamais la doc) : AST C (c_ast) pour .c/.h,
    sinon commentaires, préprocesseur et corps masqués, lignes conservées."""
    if (recs := recs if recs is not None else _c_records(code, path)) is not None:
        return [NativeFunctionSchema(
            name=r["name"], return_type=r["return_type"], params_raw=r["params_raw"], code=r["text"], line_start=r["start_line"],
            line_end=r["end_line"], source_file=path, class_name=r.get("owner", ""), namespace=r.get("namespace", ""), ast=r)
            for r in recs if r["kind"] in ("function", "prototype")]
    raw, code = code, _NOISE_RE.sub(lambda m: _blank(m.group()), code)
    while (new := _BODY_RE.sub(lambda m: m.group(1) + ";" + _blank(m.group(2)), code)) != code:
        code = new
    out = {}
    for m in _DECL_RE.finditer(code):
        if m.group(2).startswith("~") or _NOT_DECL & set(re.findall(r"\w+", m.group(1) + m.group(2))):
            continue
        end = m.end()
        if raw[end - 1] == "{":  # définition : le texte réel complet, corps compris (bouton Expliquer)
            try:
                end = native_ir._find_matching(raw, end - 1, "{", "}") + 1
            except native_ir.NativeSyntaxError:
                journaliser_erreur()
        params, ls = " ".join(m.group(3).split()), code.count("\n", 0, m.start())
        out.setdefault((m.group(2), params), NativeFunctionSchema(
            name=m.group(2), return_type=" ".join(m.group(1).split()), params_raw=params, code=raw[m.start():end],
            line_start=ls, line_end=ls + raw.count("\n", m.start(), end), source_file=path))
    return list(out.values())


def analyze_native_file(path: Path) -> NativeFileSchema:
    """Analyse un seul fichier C/C++ via le parseur de blocs partagé
    (parser.parse_blocks) — jamais un second analyseur parallèle (§4)."""
    code = path.read_text(encoding="utf-8", errors="replace")
    role = _detect_role(path, code)
    schema = NativeFileSchema(path=path, role=role)
    if path.name in _BUILD_FILENAMES:
        return schema

    recs = _c_records(code, path)
    schema.c_items = [r for r in recs or [] if r["kind"] not in ("function", "prototype")]
    blocks = parse_blocks(code, str(path))
    for b in blocks:
        if b["type"] == "function" and recs is None:
            sig_line = " ".join(re.split(r"[{;]", b["code"], 1)[0].split())
            open_paren = sig_line.find("(")
            close_paren = sig_line.rfind(")")
            params_raw = sig_line[open_paren + 1:close_paren] if 0 <= open_paren < close_paren else ""
            return_type = sig_line[:sig_line.find(b["name"])].strip() if b["name"] in sig_line else ""
            schema.functions.append(NativeFunctionSchema(
                name=b["name"], return_type=return_type, params_raw=params_raw.strip(),
                code=b["code"], line_start=b["start"], line_end=b["end"], source_file=path,
            ))
        elif b["type"] == "class":
            schema.structs_classes.append(b["name"])

    for sb in _find_struct_class_blocks(code):
        schema.struct_class_defs.append(NativeStructClassSchema(
            name=sb["name"], keyword=sb["keyword"], is_template=sb["is_template"],
            code=code[sb["start_off"]:sb["end_off"]],
            line_start=sb["line_start"], line_end=sb["line_end"], source_file=path,
        ))
        if sb["name"] not in schema.structs_classes:
            schema.structs_classes.append(sb["name"])
    fns = scan_declarations(code, path, recs)
    for f in fns:  # classe : corps de classe (AST) > lignes d'une struct/class > qualificateur `Classe::` connu
        q = f.ast.get("qualifier", "").split("::")[-1]
        f.class_name = f.class_name or next((d.name for d in schema.struct_class_defs if d.line_start <= f.line_start <= d.line_end), "") \
            or (q if q in schema.structs_classes else "")
    schema.functions += [f for f in fns if f.ast.get("kind") == "function"]
    known = {f.name for f in schema.functions}
    for f in fns:
        if f.ast.get("kind") == "function":
            continue
        if f.class_name or f.name not in known:
            schema.methods.append(f)
    return schema


def build_reverse_call_index(files: list[NativeFileSchema]) -> dict:
    """§correctif « brancher tous les constructeurs no-code » (19/09/2026) :
    {nom_de_fonction: [(file_schema, appelante), ...]} — même principe que
    js_module_analyzer.build_reverse_call_index (recherche de motif
    `nom(` dans le `.code` déjà capturé de chaque fonction/méthode ; pour une
    fonction C, appels réels de l'AST Tree-sitter `ast["calls"]`). Inclut `callables` (fonctions + méthodes)
    des deux côtés, pour retrouver aussi bien un appel struct.methode()
    qu'un appel de fonction libre."""
    all_names = {fn.name for f in files for fn in f.callables}
    patterns = {name: re.compile(r'\b' + re.escape(name) + r'\s*\(') for name in all_names}
    index: dict[str, list] = {}
    for f in files:
        for fn in f.callables:
            for name, pat in patterns.items():
                if name != fn.name and (name in fn.ast["calls"] if "calls" in fn.ast else pat.search(fn.code)):
                    index.setdefault(name, []).append((f, fn))
    return index


def analyze_project(project_root: Path) -> list[NativeFileSchema]:
    schemas = []
    for f in find_native_files(project_root):
        try:
            schemas.append(analyze_native_file(f))
        except Exception:
            # Ne jamais faire échouer tout le scan pour un fichier illisible
            # (encodage, fichier binaire mal détecté...) — §71 : pas de
            # destruction, on saute simplement ce fichier.
            continue
    return schemas


# ── Édition du corps d'une fonction (§8/§68, via native_ir) ────────────────
def get_function_body_nodes(fn: NativeFunctionSchema) -> list:
    """Extrait le corps { ... } de la fonction (entre la première et la
    dernière accolade du code capturé) et le découpe en NativeNode."""
    code = fn.code
    open_b = code.find("{")
    close_b = code.rfind("}")
    if open_b == -1 or close_b == -1 or close_b <= open_b:
        # Prototype sans corps (déclaration dans un header, ou macro) —
        # jamais forcé : on renvoie une liste vide éditable.
        return []
    body = code[open_b + 1:close_b]
    return native_ir.parse_block(body)


def rewrite_function_body(fn: NativeFunctionSchema, nodes: list) -> None:
    """Régénère le corps de la fonction depuis l'arbre édité et le splice
    dans le fichier source, à l'emplacement exact [line_start, line_end]
    (§71/§93 : jamais de réécriture du fichier entier), avec sauvegarde
    .bak (même patron que logic_ir/django_view_analyzer)."""
    path = fn.source_file
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
    old_code = "".join(lines[fn.line_start:fn.line_end + 1])
    open_b = old_code.find("{")
    if open_b == -1:
        raise ValueError(t("widgets/native_module_analyzer.py:r:363:25"))
    signature = old_code[:open_b + 1]
    close_b = old_code.rfind("}")
    trailer = old_code[close_b:]  # "}" final + éventuel texte après sur la même ligne
    new_body = native_ir.render_indented_body(nodes, "    ")
    new_code = signature.rstrip("\n") + "\n" + new_body + trailer.lstrip("\n") \
        if not trailer.startswith("}\n") else signature.rstrip("\n") + "\n" + new_body + trailer

    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text("".join(lines), encoding="utf-8")

    new_lines = lines[:fn.line_start] + [new_code if new_code.endswith("\n") else new_code + "\n"] + lines[fn.line_end + 1:]
    path.write_text("".join(new_lines), encoding="utf-8")


# ── Édition d'une définition struct/class (via native_ir, StructClassNode) ─
def get_struct_class_node(sc: NativeStructClassSchema) -> native_ir.StructClassNode | None:
    """Parse le texte capturé en StructClassNode éditable — None si le
    patron n'est pas reconnu (§70 : le texte brut reste alors la seule
    source de vérité, jamais de reconstruction devinée)."""
    return native_ir.parse_struct_or_class(sc.code)


def rewrite_struct_class(sc: NativeStructClassSchema, node: "native_ir.StructClassNode") -> None:
    """Régénère la définition struct/class éditée et la splice dans le
    fichier source à l'emplacement exact [line_start, line_end] — jamais
    de réécriture du fichier entier (§71/§93), avec sauvegarde .bak (même
    patron que rewrite_function_body ci-dessus)."""
    path = sc.source_file
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
    new_code = native_ir.render_struct_class(node)

    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text("".join(lines), encoding="utf-8")

    new_lines = lines[:sc.line_start] + [new_code + "\n"] + lines[sc.line_end + 1:]
    path.write_text("".join(new_lines), encoding="utf-8")


def append_new_struct_class(path: Path, node: "native_ir.StructClassNode") -> None:
    """§56 (même principe que append_new_function) : ajoute un SQUELETTE
    struct/class en fin de fichier — jamais de remplacement du contenu
    existant."""
    code = native_ir.render_struct_class(node)
    if path.exists():
        with path.open("a", encoding="utf-8") as f:
            f.write("\n\n" + code + "\n")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        header_guard = ""
        trailer = ""
        if path.suffix in _HEADER_EXTS:
            guard = path.stem.upper() + "_H"
            header_guard = f"#ifndef {guard}\n#define {guard}\n\n"
            trailer = f"\n#endif // {guard}\n"
        path.write_text(header_guard + code + "\n" + trailer, encoding="utf-8")


def append_new_function(path: Path, name: str, return_type: str, params_raw: str) -> None:
    """§56 (même principe que logic_module_dialog) : ajoute un SQUELETTE en
    fin de fichier — jamais de remplacement du contenu existant, jamais de
    forêt de fichiers créée sans validation explicite ici."""
    skeleton = (
        f"\n{return_type.strip() or 'void'} {name}({params_raw.strip()})\n"
        "{\n    // TODO\n}\n"
    )
    if path.exists():
        with path.open("a", encoding="utf-8") as f:
            f.write(skeleton)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        header_guard = ""
        if path.suffix in _HEADER_EXTS:
            guard = path.stem.upper() + "_H"
            header_guard = f"#ifndef {guard}\n#define {guard}\n"
            skeleton += f"\n#endif // {guard}\n"
        path.write_text(header_guard + skeleton, encoding="utf-8")
