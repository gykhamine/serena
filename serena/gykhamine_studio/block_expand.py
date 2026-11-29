# -*- coding: utf-8 -*-
"""Découpe VISUELLE d'un bloc long (classe / fonction) en sous-blocs contigus.

Principe : le texte du fichier n'est jamais modifié. Un bloc de plus de MIN_LINES lignes peut être « étendu » :
il est remplacé, dans la liste des blocs de l'éditeur, par une suite de sous-blocs dont la concaténation redonne
EXACTEMENT son code (tranches de lignes contiguës, sans perte ni ajout). « Compresser » refait l'opération inverse :
la concaténation des sous-blocs redevient un seul bloc. Indentations, imbrications et complétions ne sont donc
jamais touchées : on ne fait que changer la façon dont les lignes sont regroupées à l'écran.

Langages : Python (ast), langages à accolades (JS/TS, C/C++, Java, Kotlin, Go, Rust, PHP, C#, ...) et shell
(fonctions à accolades). HTML et CSS sont volontairement exclus. Quand le code ne peut pas être analysé
(syntaxe incomplète, accolades déséquilibrées...), `can_expand` renvoie False : le bouton n'apparaît pas.

Pas de GTK ici : fonctions pures, utilisables par block_card.py (bouton) et block_editor_view.py (remplacement).
"""
from __future__ import annotations

import ast
import re

MIN_LINES = 50  # un bloc doit dépasser ce nombre de lignes pour proposer « Étendre »

EXPANDABLE_TYPES = ("class", "class_part", "function")

_PY_EXT = {"py", "pyw", "pyi"}
_SH_EXT = {"sh", "bash"}
_BRACE_EXT = {
    "js", "jsx", "mjs", "cjs", "ts", "tsx", "c", "cpp", "cc", "cxx", "h", "hpp", "hxx",
    "m", "mm", "java", "kt", "kts", "go", "rs", "php", "cs", "swift", "scala", "dart",
}


# ── utilitaires ──────────────────────────────────────────────────────────────
def _norm_ext(ext) -> str:
    return (ext or "").lower().lstrip(".")


def _lines(code: str) -> list:
    """Lignes AVEC leur fin de ligne, découpées sur \\n seulement : "".join(_lines(c)) == c, toujours."""
    parts = code.split("\n")
    out = [p + "\n" for p in parts[:-1]]
    if parts[-1]:
        out.append(parts[-1])
    return out


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip())


def _short(line: str) -> str:
    return re.sub(r"\s+", " ", line.strip())[:60]


# ── Python ───────────────────────────────────────────────────────────────────
_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
_COMPOUND = tuple(c for c in (
    ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith,
    getattr(ast, "Match", None), getattr(ast, "TryStar", None),
) if c is not None)


def _py_units(code: str, lines: list):
    """[(ligne_debut, role, nom)] des unités directes du corps d'une classe/fonction Python ; None si non analysable.
    Une unité = une def/classe, une instruction composée (if/for/while/try/with/match), ou une suite d'instructions simples."""
    shift = 1 if lines and lines[0][:1] in (" ", "\t") else 0
    src = ("if 1:\n" + code) if shift else code  # bloc indenté (méthode) : enveloppe neutre, lignes décalées de 1
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None
    top = tree.body
    if shift:
        if len(top) != 1 or not isinstance(top[0], ast.If):
            return None
        top = top[0].body
    headless = not (len(top) == 1 and isinstance(top[0], _DEFS))
    if headless:
        body = list(top)  # tranche de classe (class_part) : suite d'instructions sans ligne de signature
    else:
        body = list(top[0].body)
        if (body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant)
                and isinstance(body[0].value.value, str)):
            body = body[1:]  # la docstring reste dans l'en-tête
    if not body:
        return None

    def first_line(node) -> int:
        ln = node.lineno
        for d in getattr(node, "decorator_list", ()):
            ln = min(ln, d.lineno)
        return ln - 1 - shift

    def last_line(node) -> int:
        return node.end_lineno - 1 - shift

    groups = []
    cur = None
    for node in body:
        if isinstance(node, _DEFS) or isinstance(node, _COMPOUND):
            if cur is not None:
                groups.append(cur)
                cur = None
            groups.append([node, node])
        elif cur is None:
            cur = [node, node]
        else:
            cur[1] = node
    if cur is not None:
        groups.append(cur)

    items = []
    floor = 0 if headless else 1  # avec en-tête : il garde toujours au moins sa première ligne
    for first, last in groups:
        s = first_line(first)
        if s < floor or s >= len(lines):
            return None
        ind = _indent(lines[s])
        while s - 1 >= floor and lines[s - 1].strip().startswith("#") and _indent(lines[s - 1]) == ind:
            s -= 1  # le commentaire collé juste au-dessus appartient à l'unité
        if isinstance(first, ast.ClassDef):
            role, name = "class", first.name
        elif isinstance(first, (ast.FunctionDef, ast.AsyncFunctionDef)):
            role, name = "function", first.name
        else:
            role, name = "other", _short(lines[first.lineno - 1 - shift])
        items.append((s, role, name))
        floor = last_line(last) + 1
    return items


# ── langages à accolades (et shell) ──────────────────────────────────────────
_CONTROL = {
    "if", "for", "while", "switch", "try", "catch", "do", "else", "return", "finally", "case", "default",
    "synchronized", "foreach", "elif", "until", "select", "with", "sizeof", "typeof", "await", "throw",
}
_CLASS_RE = re.compile(r"\b(class|struct|interface|enum|trait|impl|object|namespace|union|protocol|extension)\s+([A-Za-z_$][\w$]*)")
_FUNC_KW_RE = re.compile(r"\bfunction\s*\*?\s*([A-Za-z_$][\w$]*)")
_FUNC_CALL_RE = re.compile(r"([A-Za-z_$][\w$]*)\s*(?:<[^<>()]*>)?\s*\(")
_ARROW_RE = re.compile(
    r"(?:export\s+)?(?:const|let|var)?\s*([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:function\b|\([^)]*\)\s*=>|[A-Za-z_$][\w$]*\s*=>)"
)
_RUST_CHAR_RE = re.compile(r"'(?:\\.[^'\n]{0,8}|[^'\\\n])'")


def _classify(decl: str, has_body: bool):
    """(role, nom) d'une unité à accolades d'après sa ligne de déclaration."""
    t = decl.strip()
    m = _CLASS_RE.search(t)
    if m and "(" not in t[:m.start()]:
        return "class", m.group(2)
    if not has_body:
        return "other", _short(t)
    head = t.split("{", 1)[0]
    m = _FUNC_KW_RE.search(head)
    if m:
        return "function", m.group(1)
    m = _ARROW_RE.match(head)
    if m:
        return "function", m.group(1)
    for m in _FUNC_CALL_RE.finditer(head):
        if m.group(1) not in _CONTROL:
            return "function", m.group(1)
    return "other", _short(t)


def _decl_line(unit_lines: list) -> str:
    """Première ligne « utile » d'une unité : saute annotations/attributs (@Override, #[derive], [Attr]) et commentaires."""
    for ln in unit_lines:
        s = ln.strip()
        if not s or s.startswith(("//", "/*", "*", "@", "#[", "[")):
            continue
        return s
    return unit_lines[0].strip() if unit_lines else ""


def _brace_units(code: str, lines: list, ext: str):
    """[(ligne_debut, role, nom)] des membres directs (profondeur 1) d'un bloc à accolades ; None si analyse impossible
    (accolades déséquilibrées, commentaire non fermé...). Mini-lexeur : chaînes, gabarits, commentaires, parenthèses."""
    hash_comments = ext in _SH_EXT
    rust = ext == "rs"
    n = len(code)
    i = line = depth = paren = 0
    brace_line = None
    u_start = None
    u_body = False
    pend = None        # ligne du « } » qui vient de fermer un membre, en attente du jeton suivant
    last_tok = 0
    close_line = None
    closed = False
    units = []         # (debut, fin, a_corps)
    while i < n:
        c = code[i]
        if c == "\n":
            line += 1
            i += 1
            continue
        if c in " \t\r\f":
            i += 1
            continue
        two = code[i:i + 2]
        if (two == "//" and not hash_comments) or (c == "#" and hash_comments and (i == 0 or code[i - 1] in " \t\n;|&(")):
            j = code.find("\n", i)
            i = n if j < 0 else j
            continue
        if two == "/*" and not hash_comments:
            j = code.find("*/", i + 2)
            if j < 0:
                return None
            line += code.count("\n", i, j + 2)
            i = j + 2
            continue

        # jeton significatif
        if depth == 1:
            if pend is not None:
                m = re.match(r"[A-Za-z_]+", code[i:i + 8])
                w = m.group(0) if m else ""
                if w in ("else", "catch", "finally") or c == ";":
                    pend = None  # le membre continue (else / catch / finally / « }; »)
                else:
                    units.append((u_start, pend, u_body))
                    u_start, u_body, pend = None, False, None
            if u_start is None and c != "}":
                u_start = line
        if depth >= 1:
            last_tok = line

        if c in "\"'`":
            if rust and c == "'" and not _RUST_CHAR_RE.match(code, i):
                i += 1  # durée de vie Rust ('a) ou apostrophe : pas une chaîne
                continue
            multi = c == "`" or hash_comments
            j = i + 1
            while j < n:
                if code[j] == "\\":
                    j += 2
                    continue
                if code[j] == c or (code[j] == "\n" and not multi):
                    break
                j += 1
            new_i = n if j >= n else (j if code[j] == "\n" and c != code[j] else j + 1)
            line += code.count("\n", i, new_i)
            i = new_i
            continue
        if c == "{":
            if depth == 0:
                brace_line = line
            elif depth == 1:
                u_body = True
            depth += 1
        elif c == "}":
            depth -= 1
            if depth < 0:
                return None
            if depth == 0:
                closed = True
                close_line = line
                break
            if depth == 1:
                pend = line
        elif c == "(" or c == "[":
            paren += 1
        elif c == ")" or c == "]":
            paren = max(0, paren - 1)
        elif c == ";" and depth == 1 and paren == 0:
            units.append((u_start, line, u_body))
            u_start, u_body, pend = None, False, None
        i += 1

    if not closed or brace_line is None:
        return None
    if pend is not None and u_start is not None:
        units.append((u_start, pend, u_body))
    elif u_start is not None:
        units.append((u_start, last_tok, u_body))

    items = []
    floor = brace_line + 1  # l'en-tête garde la ligne de l'accolade ouvrante
    com = ("#",) if hash_comments else ("//", "/*", "*", "*/")
    for u0, u1, body in units:
        s = max(u0, floor)
        if u1 < s or s >= len(lines):
            continue
        while s - 1 >= floor and lines[s - 1].strip().startswith(com):
            s -= 1  # commentaires collés au-dessus : ils appartiennent au membre
        role, name = _classify(_decl_line(lines[max(u0, floor):u1 + 1]), body)
        items.append((s, role, name))
        floor = u1 + 1
    if (items and close_line is not None and floor <= close_line < len(lines)
            and lines[close_line].strip().startswith("}") and close_line > items[-1][0]):
        items.append((close_line, "other", "}"))  # accolade fermante seule : sa propre pièce, pas collée au dernier membre
    return items


# ── découpe commune ──────────────────────────────────────────────────────────
def _compute_spans(code: str, ext: str):
    """((debut, fin_exclue, role, nom), ...) couvrant TOUTES les lignes sans trou ni chevauchement ; None si non découpable.
    Le premier élément a le rôle « head » (en-tête : signature, docstring, accolade ouvrante) sauf pour une tranche
    de classe sans signature (class_part), qui n'en a pas."""
    lines = _lines(code)
    if ext in _PY_EXT:
        items = _py_units(code, lines)
    elif ext in _BRACE_EXT or ext in _SH_EXT:
        items = _brace_units(code, lines, ext)
    else:
        return None
    if not items:
        return None
    starts = [s for s, _r, _n in items]
    if starts[0] < 0 or starts[-1] >= len(lines) or any(b <= a for a, b in zip(starts, starts[1:])):
        return None
    if starts[0] == 0 and len(items) < 2:
        return None  # sans en-tête, une seule unité = le bloc entier : rien à découper
    spans = [(0, starts[0], "head", "")] if starts[0] > 0 else []
    for k, (s, role, name) in enumerate(items):
        z = starts[k + 1] if k + 1 < len(items) else len(lines)
        spans.append((s, z, role, name))
    return tuple(spans)


def _spans(block: dict, ext: str):
    """Analyse du bloc, mise en cache SUR le bloc (`_xcache`) : aucune limite de taille, libérée avec le bloc, et
    invalidée d'elle-même dès que le code change (la clé est le code lui-même). Les cartes recréées à chaque
    rendu/pagination ne relancent donc jamais l'analyse tant que le bloc n'a pas changé."""
    code = block.get("code") or ""
    c = block.get("_xcache")
    if c is not None and c[1] == ext and (c[0] is code or c[0] == code):
        return c[2]
    spans = _compute_spans(code, ext)
    block["_xcache"] = (code, ext, spans)
    return spans


def can_expand(block: dict, file_ext) -> bool:
    """Le bouton « Étendre » doit-il apparaître sur ce bloc ?"""
    if block.get("_xhead") or block.get("host_lang"):
        return False
    if block.get("type") not in EXPANDABLE_TYPES:
        return False
    code = block.get("code") or ""
    if len(code.splitlines()) <= MIN_LINES:
        return False
    return _spans(block, _norm_ext(file_ext)) is not None


def split_block(block: dict, file_ext, gid: int):
    """Sous-blocs contigus remplaçant `block` (None si non découpable). Leur concaténation == block["code"].
    Chaque sous-bloc porte `_xpath` (chemin des groupes d'extension, du plus externe au plus interne)."""
    code = block.get("code") or ""
    spans = _spans(block, _norm_ext(file_ext))
    if not spans:
        return None
    lines = _lines(code)
    base = block.get("start", 0)
    path = list(block.get("_xpath") or ()) + [gid]
    out = []
    for a, z, role, name in spans:
        if role == "head":
            d = dict(block)          # même type, même nom : c'est le début du bloc d'origine
            d.pop("_xcache", None)   # l'analyse du bloc entier ne vaut pas pour l'en-tête seul
            d["_xhead"] = True
        else:
            d = {"type": role if role in ("class", "function") else "other", "name": name}
        d["code"] = "".join(lines[a:z])
        d["start"] = base + a
        d["end"] = base + z - 1
        d["children"] = []
        d["_xpath"] = list(path)
        out.append(d)
    return out


def collapse_group(blocks: list, gid: int, origin: dict):
    """Remplace dans `blocks` (en place) tous les sous-blocs du groupe `gid` par un seul bloc, copie de `origin` dont le code
    est la concaténation des sous-blocs (donc éventuellement modifiés entre-temps). Renvoie (bloc_fusionné, gids_internes_supprimés)
    ou None si le groupe n'existe plus."""
    idxs = [i for i, b in enumerate(blocks) if gid in (b.get("_xpath") or ())]
    if not idxs:
        return None
    first, last = idxs[0], idxs[-1]
    run = blocks[first:last + 1]
    inner = set()
    for b in run:
        path = list(b.get("_xpath") or ())
        if gid in path:
            inner.update(path[path.index(gid) + 1:])
    merged = dict(origin)
    merged.pop("_xcache", None)
    merged["code"] = "".join(b.get("code", "") for b in run)
    merged["start"] = run[0].get("start", origin.get("start", 0))
    merged["end"] = run[-1].get("end", origin.get("end", 0))
    merged["children"] = list(origin.get("children") or [])
    blocks[first:last + 1] = [merged]
    return merged, inner
