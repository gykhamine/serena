"""Module généré automatiquement depuis gy.py"""
from .i18n import t, tf
import re
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Pango, GtkSource

from .async_utils import run_async
from .code_guard import concatenation_exacte
from .erreurs import journaliser_texte
from .ts_core import end_row as _ts_end, parse as _ts_parse  # AST Tree-sitter (fin exacte des blocs) ; None -> heuristiques ci-dessous

#  SYNTAX HIGHLIGHTING ENGINE & PARSER
# ═══════════════════════════════════════════════════════════════════════

def _get_indent(line: str) -> int:
    """Calcule l'indentation réelle (espaces + tabulations)"""
    return len(line) - len(line.lstrip(' 	'))


def _is_blank(line: str) -> bool:
    return not line.strip()


def _get_decorator_start(lines: list, idx: int) -> int:
    """Remonte les lignes pour trouver le début de la chaîne de décorateurs"""
    start = idx
    for k in range(idx - 1, -1, -1):
        stripped = lines[k].strip()
        if stripped.startswith('@'):
            start = k
        elif _is_blank(lines[k]) or stripped.startswith('#'):
            continue
        else:
            break
    return start


def _skip_blank_lines(lines: list, start: int) -> int:
    """Skip blank lines and return the index of the next non-blank line."""
    i = start
    while i < len(lines) and _is_blank(lines[i]):
        i += 1
    return i


def _find_triple_quote_end(lines: list, start_idx: int, quote_char: str) -> int:
    """
    Trouve la fin d'une chaîne triple-quotes ( ou ''') 
    en gérant correctement les multi-lignes.
    """
    first_line = lines[start_idx].strip()
    # Check if the triple quote opens AND closes on the same line
    # e.g. x = """hello"""  or  """hello"""
    # We need at least 6 chars (open + close) after stripping
    if len(first_line) >= 6:
        # Find the opening triple quote position
        for qc in [quote_char * 3]:
            pos = first_line.find(qc)
            if pos != -1:
                # Check if there's a closing triple quote after it
                close_pos = first_line.find(qc, pos + 3)
                if close_pos != -1:
                    return start_idx
    
    # Multi-line: search for the closing triple quote on subsequent lines
    for i in range(start_idx + 1, len(lines)):
        if quote_char * 3 in lines[i]:
            return i
    return len(lines) - 1


def _find_block_comment_end(lines: list, start_idx: int) -> int:
    """Trouve la fin d'un commentaire bloc C-style /* ... */"""
    in_comment = False
    for i in range(start_idx, len(lines)):
        line = lines[i]
        if '/*' in line:
            in_comment = True
        if '*/' in line and in_comment:
            return i
    return len(lines) - 1


def _is_comment_delimiter(stripped: str) -> bool:
    """
    Délimiteur universel : retourne True si la ligne est un début de commentaire,
    peu importe le langage (Python #, C/JS/CSS /* ou //, Shell #, HTML <!--).
    Utilisé par tous les parseurs pour couper un bloc 'other' dès qu'un commentaire apparaît.
    """
    return (
        stripped.startswith('#')
        or stripped.startswith('//')
        or stripped.startswith('/*')
        or stripped.startswith('<!--')
        or stripped.startswith('*')   # continuation /* ... */ multiligne
    )


def _find_function_end_indent(lines: list, start_idx: int, base_indent: int) -> int:
    """Trouve la fin d'une fonction/classe Python : AST Tree-sitter (chaînes multilignes, continuations), puis
    l'indentation pour les lignes qui suivent (commentaires indentés, lignes vides) ou en repli complet."""
    e = _ts_end("python", lines, start_idx)
    i = (start_idx if e is None else e) + 1
    while i < len(lines):
        line = lines[i]
        if _is_blank(line):
            i += 1
            continue
        current_indent = _get_indent(line)
        if current_indent <= base_indent:
            return i - 1
        i += 1
    return len(lines) - 1


def _find_control_flow_end(lines: list, start_idx: int, base_indent: int, allow_continuations: bool = False) -> int:
    """Trouve la fin d'un bloc en se basant strictement sur l'indentation."""
    continuations = {'elif', 'else', 'except', 'finally'}
    e = _ts_end("python", lines, start_idx)
    if e is not None:  # l'AST inclut déjà elif/else/except/finally
        start_idx, allow_continuations = e, False
    i = start_idx + 1
    while i < len(lines):
        line = lines[i]
        if _is_blank(line):
            i += 1
            continue
        current_indent = _get_indent(line)
        if current_indent < base_indent:
            return i - 1
        elif current_indent == base_indent:
            is_continuation = any(lines[i].strip().startswith(kw) for kw in continuations)
            if not allow_continuations or not is_continuation:
                return i - 1
        i += 1
    return len(lines) - 1


def _find_brace_or_stmt_end(lines: list, start_idx: int, lang: str = "javascript") -> int:
    """
    Trouve la fin d'un bloc délimité par des accolades {} : AST Tree-sitter (`lang` : javascript | c | cpp, ou plusieurs séparés par « | », essayés dans l'ordre), sinon
    comptage en ignorant les accolades présentes dans les chaînes de caractères et les commentaires.
    """
    e = next((x for x in (_ts_end(l, lines, start_idx) for l in lang.split("|")) if x is not None), None)
    if e is not None:
        return e
    depth = 0
    found_open = False
    in_single_quote = False
    in_double_quote = False
    in_backtick = False
    in_line_comment = False
    in_block_comment = False
    
    for i in range(start_idx, len(lines)):
        line = lines[i]
        j = 0
        while j < len(line):
            char = line[j]
            next_char = line[j+1] if j + 1 < len(line) else ''
            
            if not in_single_quote and not in_double_quote and not in_backtick:
                if not in_block_comment and char == '/' and next_char == '/':
                    in_line_comment = True
                if not in_line_comment and char == '/' and next_char == '*':
                    in_block_comment = True
                    j += 1
                if in_block_comment and char == '*' and next_char == '/':
                    in_block_comment = False
                    j += 1
            
            if not in_line_comment and not in_block_comment:
                if char == '\\' and (in_single_quote or in_double_quote or in_backtick):
                    j += 1
                    continue
                if char == "'" and not in_double_quote and not in_backtick:
                    in_single_quote = not in_single_quote
                elif char == '"' and not in_single_quote and not in_backtick:
                    in_double_quote = not in_double_quote
                elif char == '`' and not in_single_quote and not in_double_quote:
                    in_backtick = not in_backtick
                
                if not in_single_quote and not in_double_quote and not in_backtick:
                    if char == '{':
                        depth += 1
                        found_open = True
                    elif char == '}':
                        depth -= 1
                        if found_open and depth == 0:
                            return i
            j += 1
        in_line_comment = False
    return len(lines) - 1


def _find_matching_brace(lines, start_idx):
    """Trouve l'index de la ligne contenant l'accolade fermante correspondante (AST Tree-sitter CSS, sinon comptage)."""
    e = _ts_end("css", lines, start_idx)
    if e is not None:
        return e
    depth = 0
    for i in range(start_idx, len(lines)):
        depth += lines[i].count('{') - lines[i].count('}')
        if depth == 0:
            return i
    return len(lines) - 1


def _reattach_gaps(blocks: list, lines: list) -> list:
    """Filet de sécurité anti-perte de contenu.

    Plusieurs parseurs avancent sur des lignes (le plus souvent des lignes
    vides entre deux blocs) sans jamais les intégrer au "code" d'aucun bloc.
    Comme la sauvegarde reconstruit le fichier en recollant uniquement
    "code" de chaque bloc, ces lignes disparaissaient silencieusement (et le
    fichier se voyait "rétréci"/reformaté à chaque sauvegarde). Cette
    fonction récupère, après coup, tout "trou" laissé entre deux blocs (ou
    avant le premier / après le dernier) et le rattache au bloc précédent
    (ou au premier bloc s'il n'y en a pas encore), pour garantir qu'aucune
    ligne du fichier original n'est jamais perdue ni modifiée.
    """
    if not blocks or not lines:
        return blocks
    n = len(lines)
    first = blocks[0]
    if first["start"] > 0:
        first["code"] = "".join(lines[0:first["start"]]) + first["code"]
        first["start"] = 0
    for k in range(len(blocks) - 1):
        cur = blocks[k]
        nxt = blocks[k + 1]
        if nxt["start"] > cur["end"] + 1:
            cur["code"] += "".join(lines[cur["end"] + 1:nxt["start"]])
            cur["end"] = nxt["start"] - 1
    last = blocks[-1]
    if last["end"] < n - 1:
        last["code"] += "".join(lines[last["end"] + 1:])
        last["end"] = n - 1
    return blocks


# ═══════════════════════════════════════════════════════════════════════
#  PYTHON PARSER - Robuste et complet
# ═══════════════════════════════════════════════════════════════════════

def _parse_python_blocks(code: str, file_path: str) -> list[dict]:
    """
    Parseur Python robuste :
    - Imports groupés en un seul bloc
    - Triple-quotes ( et ''') gérés correctement
    - Décorateurs associés à leurs fonctions/classes
    - if/elif/else et try/except/finally fusionnés
    - Indentation cohérente préservée
    - Variables globales au niveau module
    """
    lines = code.splitlines(keepends=True)
    blocks = []
    i = 0
    
    # ---- PHASE 1 : Collecter tous les imports consécutifs en haut ----
    import_start = None
    import_end = None
    while i < len(lines):
        stripped = lines[i].strip()
        if re.match(r'^(import|from)\s+', stripped):
            if import_start is None:
                import_start = i
            import_end = i
            i += 1
        elif _is_blank(lines[i]) or stripped.startswith('#'):
            # Allow blank lines and comments between imports
            if import_start is not None:
                import_end = i
            i += 1
        else:
            break
    
    if import_start is not None and import_end is not None:
        # Trim trailing blank/comment lines from import block
        while import_end > import_start and (_is_blank(lines[import_end]) or lines[import_end].strip().startswith('#')):
            import_end -= 1
        
        blocks.append({
            "type": "import",
            "name": "Imports",
            "code": "".join(lines[import_start:import_end + 1]),
            "start": import_start,
            "end": import_end,
            "children": []
        })
        i = import_end + 1
    
    # ---- PHASE 2 : Parser le reste du fichier ----
    # Also catch late imports (after code) and group them individually
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        
        if _is_blank(line):
            i += 1
            continue
            
        current_indent = _get_indent(line)
        
        # ---- Triple-quoted strings (docstrings or standalone) ----
        is_triple_double = stripped.startswith('"""')
        is_triple_single = stripped.startswith("'''")
        
        if is_triple_double or is_triple_single:
            quote_char = '"' if is_triple_double else "'"
            start_idx = i
            
            # Include decorators above the docstring (class/function docstrings)
            # Check if this is part of a class/function definition coming next
            # Look ahead to see if next non-blank line is class/def
            end_idx = _find_triple_quote_end(lines, i, quote_char)
            
            # Check if this docstring belongs to a class/def right after it
            next_non_blank = _skip_blank_lines(lines, end_idx + 1)
            is_docstring_of_struct = False
            if next_non_blank < len(lines):
                next_stripped = lines[next_non_blank].strip()
                if re.match(r'^(class\s|def\s|async\s+def\s)', next_stripped):
                    is_docstring_of_struct = True
            
            if not is_docstring_of_struct:
                blocks.append({
                    "type": "comment",
                    "name": t("ui3.014"),
                    "code": "".join(lines[start_idx:end_idx + 1]),
                    "start": start_idx,
                    "end": end_idx,
                    "children": []
                })
                i = end_idx + 1
                continue
            # If it IS a docstring of a struct, let the struct parser handle it
            # Skip it here, the struct parser will include it
        
        # ---- Decorateurs seuls (seront capturés par la classe/fonction suivante) ----
        if stripped.startswith('@') and not re.match(r'^(class|def|async)\s', stripped):
            i += 1
            continue
        
        # ---- Classes et Fonctions ----
        is_class = re.match(r'^class\s+(\w+)', stripped)
        is_func = re.match(r'^(async\s+)?def\s+(\w+)', stripped)
        
        if is_class or is_func:
            # Capturer les décorateurs associés (remonte en arrière)
            start_idx = _get_decorator_start(lines, i)
            base_indent = current_indent
            end_idx = _find_function_end_indent(lines, i, base_indent)
            
            raw_code = "".join(lines[start_idx:end_idx + 1])
            name = is_class.group(1) if is_class else is_func.group(2)
            btype = "class" if is_class else "function"
            
            blocks.append({
                "type": btype,
                "name": name,
                "code": raw_code,
                "start": start_idx,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            continue
        
        # ---- Imports tardifs (après du code) ----
        if re.match(r'^(import|from)\s+', stripped):
            # Group consecutive late imports
            imp_start = i
            while i < len(lines):
                s = lines[i].strip()
                if re.match(r'^(import|from)\s+', s):
                    i += 1
                elif _is_blank(lines[i]):
                    i += 1
                else:
                    break
            imp_end = i - 1
            while imp_end > imp_start and _is_blank(lines[imp_end]):
                imp_end -= 1
            blocks.append({
                "type": "import",
                "name": "Imports",
                "code": "".join(lines[imp_start:imp_end + 1]),
                "start": imp_start,
                "end": imp_end,
                "children": []
            })
            continue
        
        # ---- if/elif/else et try/except/finally ----
        is_if = re.match(r'^if\s+', stripped)
        is_try = re.match(r'^try\s*:', stripped)
        is_for = re.match(r'^for\s+', stripped)
        is_while = re.match(r'^while\s+', stripped)
        is_with = re.match(r'^with\s+', stripped)
        
        if is_if or is_try or is_for or is_while or is_with:
            end_idx = _find_control_flow_end(lines, i, current_indent, allow_continuations=True)
            raw_code = "".join(lines[i:end_idx + 1])
            if is_if:
                name = "Condition (if/else)"
            elif is_try:
                name = "Gestion d'erreur (try/except)"
            elif is_for:
                name = "Boucle (for)"
            elif is_while:
                name = "Boucle (while)"
            else:
                name = "Contexte (with)"
            
            blocks.append({
                "type": "logic_block",
                "name": name,
                "code": raw_code,
                "start": i,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            continue
        
        # ---- Commentaires # ----
        if stripped.startswith('#'):
            end_idx = i
            for k in range(i + 1, len(lines)):
                k_stripped = lines[k].strip()
                if k_stripped.startswith('#') or _is_blank(lines[k]):
                    end_idx = k
                else:
                    break
            # Trim trailing blank lines
            while end_idx > i and _is_blank(lines[end_idx]):
                end_idx -= 1
            blocks.append({
                "type": "comment",
                "name": t("ui3.009"),
                "code": "".join(lines[i:end_idx + 1]),
                "start": i,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            continue
        
        # ---- Séparateurs (####, ----, ====) ----
        if re.match(r'^#{4,}', stripped) or re.match(r'^-{4,}', stripped) or re.match(r'^={4,}', stripped):
            blocks.append({
                "type": "separator",
                "name": t("ui3.010"),
                "code": line,
                "start": i,
                "end": i,
                "children": []
            })
            i += 1
            continue
            
        # ---- Variables globales et autre code au niveau module ----
        else:
            # Group consecutive non-structural lines at the same indent level.
            # On démarre le scan à i+1 (jamais i) : la ligne courante est
            # nécessairement incluse dans le bloc, sinon si ELLE-MÊME
            # ressemble à un délimiteur de commentaire (ex: une ligne CSS/JS
            # comme "/* ... */" imbriquée dans une chaîne Python, non captée
            # par le test docstring plus haut qui ne détecte que les lignes
            # commençant strictement par des triple-guillemets), la condition
            # d'arrêt se déclenchait dès la 1ère itération, end_idx retombait
            # à i-1, le bloc généré était vide et `i` n'avançait plus jamais
            # → boucle infinie (l'éditeur se figeait sur ce fichier).
            end_idx = i + 1
            while end_idx < len(lines):
                next_line = lines[end_idx]
                next_stripped = next_line.strip()
                if _is_blank(next_line):
                    end_idx += 1
                    continue
                # Stop if we hit a structural element or a comment (délimiteur universel)
                if (re.match(r'^(class\s|def\s|async\s+def\s|if\s|for\s|while\s|with\s|try\s*:)', next_stripped)
                    or re.match(r'^(import|from)\s+', next_stripped)
                    or _is_comment_delimiter(next_stripped)
                    or next_stripped.startswith('@')
                    or next_stripped.startswith('"""') or next_stripped.startswith("'''")):
                    break
                # Stop if indentation goes back to base or less
                if _get_indent(next_line) < current_indent and current_indent > 0:
                    break
                end_idx += 1
            end_idx -= 1
            # Trim trailing blank lines
            while end_idx > i and _is_blank(lines[end_idx]):
                end_idx -= 1
                
            blocks.append({
                "type": "other",
                "name": t("ui3.011"),
                "code": "".join(lines[i:end_idx + 1]),
                "start": i,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            continue
            
    return _reattach_gaps(blocks, lines)


# ═══════════════════════════════════════════════════════════════════════
#  JAVASCRIPT / TYPESCRIPT PARSER
# ═══════════════════════════════════════════════════════════════════════

def _parse_js_blocks(code: str, file_path: str) -> list[dict]:
    """
    Parseur JS/TS robuste :
    - Imports groupés en un seul bloc
    - Commentaires (//, /* */) en blocs séparés
    - Fonctions, classes, exports
    - Variables globales
    """
    lines = code.splitlines(keepends=True)
    blocks = []
    i = 0
    
    # ---- PHASE 1 : Collecter les imports/exports en haut ----
    import_start = None
    import_end = None
    import_kw = re.compile(r'^(import\s|export\s+(?:default\s+)?.*\s+from\s|["\']use\s+strict["\']\s*;?)')
    
    while i < len(lines):
        stripped = lines[i].strip()
        if import_kw.match(stripped):
            if import_start is None:
                import_start = i
            import_end = i
            i += 1
        elif import_start is not None and (_is_blank(lines[i]) or stripped.startswith('//')):
            # On ne consomme les lignes vides/commentaires que si un import a déjà
            # été trouvé (pour ne pas avaler silencieusement un commentaire isolé
            # qui précède un bloc de code sans import — cf. bug de disparition).
            import_end = i
            i += 1
        else:
            break
    
    if import_start is not None and import_end is not None:
        while import_end > import_start and (_is_blank(lines[import_end]) or lines[import_end].strip().startswith('//')):
            import_end -= 1
        blocks.append({
            "type": "import",
            "name": "Imports",
            "code": "".join(lines[import_start:import_end + 1]),
            "start": import_start,
            "end": import_end,
            "children": []
        })
        i = import_end + 1
    
    # ---- PHASE 2 : Parser le reste ----
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        
        if _is_blank(line):
            i += 1
            continue
        
        # ---- Block comments /* ... */ ----
        if '/*' in stripped and '*/' not in stripped:
            start_idx = i
            end_idx = _find_block_comment_end(lines, i)
            blocks.append({
                "type": "comment",
                "name": t("ui3.012"),
                "code": "".join(lines[start_idx:end_idx + 1]),
                "start": start_idx,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            continue
        
        # ---- Single line comments groupés ----
        if stripped.startswith('//'):
            start_idx = i
            end_idx = i
            k = i + 1
            while k < len(lines) and lines[k].strip().startswith('//'):
                end_idx = k
                k += 1
            blocks.append({
                "type": "comment",
                "name": t("ui3.009"),
                "code": "".join(lines[start_idx:end_idx + 1]),
                "start": start_idx,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            continue
        
        # ---- Classes ----
        is_class = re.match(r'^(export\s+)?(default\s+)?class\s+(\w+)', stripped)
        if is_class:
            start_idx = i
            name = is_class.group(3)
            brace_idx = -1
            for k in range(i, min(i + 20, len(lines))):
                if '{' in lines[k]:
                    brace_idx = k
                    break
            if brace_idx != -1:
                end_idx = _find_brace_or_stmt_end(lines, brace_idx)
            else:
                end_idx = i
            blocks.append({
                "type": "class",
                "name": name,
                "code": "".join(lines[start_idx:end_idx + 1]),
                "start": start_idx,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            continue
        
        # ---- Functions ----
        is_func = re.match(
            r'^(export\s+)?(default\s+)?(async\s+)?function\s+(\w+)'
            r'|^(export\s+)?(const|let|var)\s+(\w+)\s*=\s*(async\s+)?(?:function|\([^)]*\)\s*=>|\w+\s*=>)',
            stripped
        )
        if is_func:
            start_idx = i
            name = is_func.group(4) or is_func.group(7) or "Anonymous"
            brace_idx = -1
            for k in range(i, min(i + 20, len(lines))):
                if '{' in lines[k]:
                    brace_idx = k
                    break
            if brace_idx != -1:
                end_idx = _find_brace_or_stmt_end(lines, brace_idx)
            else:
                end_idx = i
            blocks.append({
                "type": "function",
                "name": name,
                "code": "".join(lines[start_idx:end_idx + 1]),
                "start": start_idx,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            continue
        
        # ---- Late imports ----
        if import_kw.match(stripped):
            imp_start = i
            while i < len(lines):
                s = lines[i].strip()
                if import_kw.match(s) or _is_blank(lines[i]):
                    i += 1
                else:
                    break
            imp_end = i - 1
            while imp_end > imp_start and _is_blank(lines[imp_end]):
                imp_end -= 1
            blocks.append({
                "type": "import",
                "name": "Imports",
                "code": "".join(lines[imp_start:imp_end + 1]),
                "start": imp_start,
                "end": imp_end,
                "children": []
            })
            continue
        
        # ---- Other code (variables, expressions) ----
        end_idx = i
        while end_idx < len(lines):
            s = lines[end_idx].strip()
            if _is_blank(lines[end_idx]):
                end_idx += 1
                continue
            if (_is_comment_delimiter(s)
                or re.match(r'^(export\s+)?(default\s+)?(async\s+)?function\s', s)
                or re.match(r'^(export\s+)?(default\s+)?class\s', s)
                or import_kw.match(s)):
                break
            end_idx += 1
        end_idx -= 1
        while end_idx > i and _is_blank(lines[end_idx]):
            end_idx -= 1
        if end_idx >= i:
            blocks.append({
                "type": "other",
                "name": "Code",
                "code": "".join(lines[i:end_idx + 1]),
                "start": i,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
        else:
            i += 1
        
    return _reattach_gaps(blocks, lines)


# ═══════════════════════════════════════════════════════════════════════
#  C / C++ PARSER
# ═══════════════════════════════════════════════════════════════════════

def _parse_c_blocks(code: str, file_path: str) -> list[dict]:
    """
    Parseur C/C++ robuste :
    - #include groupés en un seul bloc
    - #define groupés
    - Commentaires (//, /* */) en blocs séparés
    - Fonctions, structs, classes, enums, namespaces
    """
    lines = code.splitlines(keepends=True)
    blocks = []
    i = 0
    ext = Path(file_path).suffix.lower()
    ts_lang = "c" if ext == ".c" else "c|cpp" if ext == ".h" else "cpp"  # .h : grammaire C puis C++ ; .cpp/.hpp/... : C++
    
    # ---- PHASE 1 : Group preprocessor directives ----
    preproc_start = None
    preproc_end = None
    preproc_re = re.compile(r'^\s*#\s*(include|define|undef|if|ifdef|ifndef|elif|else|endif|pragma|error|warning)\b')
    
    while i < len(lines):
        stripped = lines[i].strip()
        if preproc_re.match(lines[i]):
            if preproc_start is None:
                preproc_start = i
            preproc_end = i
            i += 1
        elif _is_blank(lines[i]) or stripped.startswith('//'):
            if preproc_start is not None:
                preproc_end = i
            i += 1
        elif stripped.startswith('/*'):
            if preproc_start is not None:
                preproc_end = i
            # Skip block comment
            end_c = _find_block_comment_end(lines, i)
            i = end_c + 1
        else:
            break
    
    if preproc_start is not None and preproc_end is not None:
        while preproc_end > preproc_start and (_is_blank(lines[preproc_end]) or lines[preproc_end].strip().startswith('//')):
            preproc_end -= 1
        blocks.append({
            "type": "import",
            "name": "Preprocessor / Includes",
            "code": "".join(lines[preproc_start:preproc_end + 1]),
            "start": preproc_start,
            "end": preproc_end,
            "children": []
        })
        i = preproc_end + 1
    
    # ---- PHASE 2 : Parse rest ----
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        
        if _is_blank(line):
            i += 1
            continue
        
        # ---- Block comments ----
        if '/*' in stripped and '*/' not in stripped:
            start_idx = i
            end_idx = _find_block_comment_end(lines, i)
            blocks.append({
                "type": "comment",
                "name": t("ui3.012"),
                "code": "".join(lines[start_idx:end_idx + 1]),
                "start": start_idx,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            continue
        
        # ---- Single line comments ----
        if stripped.startswith('//'):
            end_idx = i
            while i < len(lines):
                s = lines[i].strip()
                if s.startswith('//') or _is_blank(lines[i]):
                    end_idx = i
                    i += 1
                else:
                    break
            while end_idx > 0 and _is_blank(lines[end_idx]):
                end_idx -= 1
            blocks.append({
                "type": "comment",
                "name": t("ui3.009"),
                "code": "".join(lines[i - (i - end_idx):i]),
                "start": i - (i - end_idx),
                "end": end_idx,
                "children": []
            })
            continue
        
        # ---- Skip preprocessor (already grouped or standalone) ----
        if preproc_re.match(line):
            i += 1
            continue
        
        # ---- Structs, Classes, Enums, Namespaces, Unions ----
        is_struct = re.match(r'^(typedef\s+)?(struct|class|enum|union|namespace)\s+(\w*)', stripped)
        if is_struct:
            start_idx = i
            name = is_struct.group(3) if is_struct.group(3) else "Anonymous"
            btype = "class"
            brace_idx = -1
            for k in range(i, min(i + 20, len(lines))):
                if '{' in lines[k]:
                    brace_idx = k
                    break
            if brace_idx != -1:
                end_idx = _find_brace_or_stmt_end(lines, brace_idx, ts_lang)
            else:
                end_idx = i
            blocks.append({
                "type": btype,
                "name": name,
                "code": "".join(lines[start_idx:end_idx + 1]),
                "start": start_idx,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            continue
        
        # ---- Functions ----
        is_func = re.match(
            r'^(void|int|char|float|double|bool|auto|unsigned|signed|long|short|size_t|ssize_t|uint\d+_t|int\d+_t|struct\s+\w+|static\s+\w+|extern\s+\w+)\s+\**\s*(\w+)\s*\(',
            stripped
        )
        if is_func:
            start_idx = i
            name = is_func.group(2)
            brace_idx = -1
            for k in range(i, min(i + 20, len(lines))):
                if '{' in lines[k]:
                    brace_idx = k
                    break
            if brace_idx != -1:
                end_idx = _find_brace_or_stmt_end(lines, brace_idx, ts_lang)
            else:
                end_idx = i
            blocks.append({
                "type": "function",
                "name": name,
                "code": "".join(lines[start_idx:end_idx + 1]),
                "start": start_idx,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            continue
        
        # ---- Other code (global variables, etc.) ----
        end_idx = i
        while end_idx < len(lines):
            s = lines[end_idx].strip()
            if _is_blank(lines[end_idx]):
                end_idx += 1
                continue
            if (_is_comment_delimiter(s)
                or re.match(r'^(typedef\s+)?(struct|class|enum|union|namespace)\s', s)
                or preproc_re.match(lines[end_idx])):
                break
            end_idx += 1
        end_idx -= 1
        while end_idx > i and _is_blank(lines[end_idx]):
            end_idx -= 1
        if end_idx >= i:
            blocks.append({
                "type": "other",
                "name": "Code",
                "code": "".join(lines[i:end_idx + 1]),
                "start": i,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
        else:
            i += 1
    
    return _reattach_gaps(blocks, lines)


# ═══════════════════════════════════════════════════════════════════════
#  HTML / JINJA TEMPLATE PARSER
# ═══════════════════════════════════════════════════════════════════════

# §correctif « JS/CSS ignorés dans le bloc HTML » (15/09/2026) : les
# détections <style>/<script> ci-dessous exigeaient jusqu'ici que la
# balise ouvrante COMPLÈTE (attributs compris) tienne sur une seule
# ligne (regex `<style(\s[^>]*)?>` cherchant le '>' sur `stripped`). Dès
# que les attributs s'étalent sur plusieurs lignes — très courant en
# pratique (`<script type="module"\n        src="app.js"\n        defer>`)
# — le '>' n'était jamais trouvé sur cette ligne, le elif échouait, et la
# balise retombait dans le cas générique "balise HTML racine" (case 5,
# `_find_root_tag_end`) : tout le <script>...</script>, JS compris,
# devenait alors un unique bloc "html_tag" opaque — plus de
# sous-découpage JS/CSS, plus de bouton no-code JS. Les deux helpers
# ci-dessous détectent la balise ouvrante indépendamment du nombre de
# lignes qu'elle occupe, AVANT de chercher sa balise fermante — sans
# changer le comportement déjà correct du cas à une seule ligne.
_STYLE_SCRIPT_OPEN_START_RE = {
    "style": re.compile(r"^<style\b", re.IGNORECASE),
    "script": re.compile(r"^<script\b", re.IGNORECASE),
}

# §correctif « <script>/<style> imbriqués invisibles » (17/09/2026) : les
# cas 2/3 ci-dessous ne détectent <style>/<script> que lorsque le scan de
# haut niveau tombe DIRECTEMENT dessus. Imbriqués dans une autre balise
# HTML racine générique (<div>, <footer>, <section>...), ils sont avalés
# tels quels dans le raw_code opaque de cette balise englobante (cas 5 /
# cas 4 du mode Compact) : rien n'est perdu à la sauvegarde, mais la
# balise <script>/<style> n'apparaît alors JAMAIS comme bloc séparé dans
# la visualisation, donc jamais de bouton 🧬. Ce test rapide sert à ne
# déclencher la ré-analyse récursive du contenu (_html_tag_with_nested_
# script_or_style ci-dessous) que lorsque c'est réellement nécessaire —
# une balise sans <script>/<style> imbriqué garde son comportement
# opaque inchangé (pas d'explosion du nombre de blocs pour un <div> qui
# n'en a pas besoin).
_NESTED_SCRIPT_STYLE_RE = re.compile(r"<\s*(script|style)\b", re.IGNORECASE)


def _find_tag_open_close(lines: list, start_idx: int) -> tuple:
    """À partir de la ligne `start_idx` qui commence par '<style'/'<script'
    (balise ouvrante déjà confirmée par _STYLE_SCRIPT_OPEN_START_RE),
    retourne (open_end_idx, tail) : open_end_idx est l'index de la ligne
    contenant le '>' qui referme la balise ouvrante (peut être égal à
    start_idx si les attributs tiennent sur une seule ligne, ou plus loin
    sinon), et tail le texte de CETTE ligne situé après ce '>' — utile pour
    repérer une balise fermante sur la même ligne (ex: <style>body{}</style>).
    Retourne (None, "") si aucun '>' n'est jamais trouvé (balise ouvrante
    jamais refermée jusqu'à la fin du fichier)."""
    for k in range(start_idx, len(lines)):
        gt = lines[k].find(">")
        if gt != -1:
            return k, lines[k][gt + 1:]
    return None, ""


def _emit_html_tag_with_nested_script_style(lines, i, tag_name, end_idx, inner_reparser, file_path):
    """Émet une balise HTML racine générique dont le contenu contient un
    <script>/<style> imbriqué (voir _NESTED_SCRIPT_STYLE_RE), sous forme de
    blocs FRÈRES à plat (même mécanisme que le sous-découpage <style>/
    <script> eux-mêmes juste au-dessus dans ce fichier) plutôt qu'un seul
    bloc "html_tag" opaque : balise ouvrante seule, puis les sous-blocs
    obtenus en ré-appliquant `inner_reparser` (§22, aucun second parseur —
    même fonction que l'appelant, normale ou Compact selon le mode en
    cours) sur le contenu interne, puis balise fermante seule. Retourne
    (open_end_idx_for_used_lines_purposes ignoré ici, liste des dicts de
    bloc à ajouter tels quels) — le tag ouvrant peut lui-même s'étaler sur
    plusieurs lignes (attributs multi-lignes), d'où _find_tag_open_close
    plutôt qu'une simple ligne `i`.
    """
    open_tag_end_idx, _tail = _find_tag_open_close(lines, i)
    if open_tag_end_idx is None or open_tag_end_idx >= end_idx:
        open_tag_end_idx = i
    inner_start = open_tag_end_idx + 1
    inner_end = end_idx
    new_blocks = [{
        "type": "html_tag_open", "name": f"<{tag_name}>",
        "code": "".join(lines[i:open_tag_end_idx + 1]),
        "start": i, "end": open_tag_end_idx, "children": []
    }]
    if inner_end > inner_start:
        inner_code = "".join(lines[inner_start:inner_end])
        for sb in inner_reparser(inner_code, file_path):
            new_blocks.append({
                **sb,
                "start": sb["start"] + inner_start,
                "end": sb["end"] + inner_start,
            })
    new_blocks.append({
        "type": "html_tag_close", "name": f"</{tag_name}>",
        "code": lines[end_idx], "start": end_idx, "end": end_idx, "children": []
    })
    return new_blocks


def _parse_template_blocks(code: str, file_path: str) -> list[dict]:
    """
    Parseur HTML/Jinja :
    - Découpe sur les blocs logiques (Django/Jinja), les commentaires et les
      scripts/styles (avec sous-analyse CSS/JS).
    - Tout le reste (HTML brut, lignes vides, texte hors balises reconnues)
      est capturé dans des blocs "other" — RIEN n'est jamais ignoré ni perdu
      à la sauvegarde, même s'il n'y a aucune balise logique reconnue autour.
    """
    lines = code.splitlines(keepends=True)
    blocks = []
    used_lines = set()
    pending_start = None  # début de la séquence de lignes HTML "brutes" en cours d'accumulation

    def flush_pending(end_idx_exclusive):
        """Émet un bloc 'other' pour toute séquence de lignes HTML/texte non
        reconnues accumulée jusqu'ici, pour ne jamais perdre de contenu."""
        nonlocal pending_start
        if pending_start is not None and pending_start < end_idx_exclusive:
            blocks.append({
                "type": "other",
                "name": "HTML",
                "code": "".join(lines[pending_start:end_idx_exclusive]),
                "start": pending_start,
                "end": end_idx_exclusive - 1,
                "children": []
            })
            for x in range(pending_start, end_idx_exclusive):
                used_lines.add(x)
        pending_start = None

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        
        if not stripped:
            if pending_start is None:
                pending_start = i
            i += 1
            continue
            
        start_idx = i
        end_idx = i
        block_type = None
        block_name = "Bloc"
        
        # 0. Commentaire HTML <!-- ... --> (délimiteur universel)
        if stripped.startswith('<!--'):
            flush_pending(i)
            start_idx = i
            end_idx = i
            for k in range(i, len(lines)):
                if '-->' in lines[k]:
                    end_idx = k
                    break
            blocks.append({
                "type": "comment",
                "name": t("ui3.013"),
                "code": "".join(lines[start_idx:end_idx + 1]),
                "start": start_idx,
                "end": end_idx,
                "children": []
            })
            for x in range(start_idx, end_idx + 1):
                used_lines.add(x)
            i = end_idx + 1
            continue

        # 1. Bloc Django/Jinja ({% block ... %})
        m_block = re.match(r"\{%-?\s*block\s+(\w+).*?%}", stripped, re.IGNORECASE)
        if m_block:
            flush_pending(i)
            block_type = "django_block"
            block_name = f"block: {m_block.group(1)}"
            for k in range(i + 1, len(lines)):
                if re.match(r"\{%-?\s*endblock\b", lines[k].strip(), re.IGNORECASE):
                    end_idx = k
                    break
            else:
                end_idx = len(lines) - 1
        
        # 2. Style — sous-découper le contenu CSS pour exposer les commentaires
        elif _STYLE_SCRIPT_OPEN_START_RE["style"].match(stripped):
            flush_pending(i)
            block_type = "style"
            block_name = "<style>"
            # Balise ouvrante potentiellement étalée sur plusieurs lignes
            # (attributs sur plusieurs lignes) — voir _find_tag_open_close.
            open_tag_end_idx, tail = _find_tag_open_close(lines, i)
            if open_tag_end_idx is None:
                # '>' jamais trouvé (balise ouvrante tronquée) : repli sur
                # tout le reste du fichier comme contenu CSS, plutôt que de
                # perdre la reconnaissance du <style> lui-même.
                open_tag_end_idx = len(lines) - 1
                tail = ""
            close_same_line = re.search(r"</style\s*>", tail, re.IGNORECASE)
            if close_same_line:
                # Balise ouvrante ET fermante sur la même ligne (ex: <style>body{}</style>)
                end_idx = open_tag_end_idx
            else:
                for k in range(open_tag_end_idx + 1, len(lines)):
                    if re.search(r"</style\s*>", lines[k], re.IGNORECASE):
                        end_idx = k
                        break
                else:
                    end_idx = len(lines) - 1
            # Sous-découper le contenu CSS (lignes entre <style> et </style>)
            inner_start = open_tag_end_idx + 1
            inner_end   = end_idx  # </style> exclue du sous-parse
            if inner_end > inner_start:
                inner_code = "".join(lines[inner_start:inner_end])
                sub_blocks = _parse_css_blocks(inner_code, file_path)
                # Émettre la balise ouvrante seule (peut s'étaler sur
                # plusieurs lignes si les attributs sont multi-lignes).
                blocks.append({
                    "type": "style_open", "name": "<style>",
                    "code": "".join(lines[i:open_tag_end_idx + 1]),
                    "start": i, "end": open_tag_end_idx, "children": []
                })
                for x in range(i, open_tag_end_idx + 1):
                    used_lines.add(x)
                # Émettre chaque sous-bloc avec offset de ligne
                for sb in sub_blocks:
                    blocks.append({
                        **sb,
                        "host_lang": "css",   # force la coloration CSS même pour les types
                                               # génériques (comment, css_variable, etc.)
                        "start": sb["start"] + inner_start,
                        "end":   sb["end"]   + inner_start,
                    })
                    for x in range(sb["start"] + inner_start, sb["end"] + inner_start + 1):
                        used_lines.add(x)
                # Émettre la balise fermante seule
                blocks.append({
                    "type": "style_close", "name": "</style>",
                    "code": lines[end_idx], "start": end_idx, "end": end_idx, "children": []
                })
                used_lines.add(end_idx)
                i = end_idx + 1
                continue
            # Pas de contenu interne (ou tout sur une seule ligne) : bloc simple
            block_type = "style"

        # 3. Script — sous-découper le contenu JS pour exposer les commentaires
        elif _STYLE_SCRIPT_OPEN_START_RE["script"].match(stripped):
            flush_pending(i)
            block_type = "script"
            block_name = "<script>"
            # Balise ouvrante potentiellement étalée sur plusieurs lignes
            # (ex: <script type="module"\n  src="x.js"\n  defer> — voir
            # _find_tag_open_close, §correctif « JS/CSS ignorés » du
            # 15/09/2026).
            open_tag_end_idx, tail = _find_tag_open_close(lines, i)
            if open_tag_end_idx is None:
                open_tag_end_idx = len(lines) - 1
                tail = ""
            close_same_line = re.search(r"</script\s*>", tail, re.IGNORECASE)
            if close_same_line:
                # Balise ouvrante ET fermante sur la même ligne (ex: <script src="x.js"></script>)
                end_idx = open_tag_end_idx
            else:
                for k in range(open_tag_end_idx + 1, len(lines)):
                    if re.search(r"</script\s*>", lines[k], re.IGNORECASE):
                        end_idx = k
                        break
                else:
                    end_idx = len(lines) - 1
            # Sous-découper le contenu JS (lignes entre <script> et </script>)
            inner_start = open_tag_end_idx + 1
            inner_end   = end_idx
            if inner_end > inner_start:
                inner_code = "".join(lines[inner_start:inner_end])
                sub_blocks = _parse_js_blocks(inner_code, file_path)
                # Émettre la balise ouvrante seule (peut s'étaler sur
                # plusieurs lignes).
                blocks.append({
                    "type": "script_open", "name": "<script>",
                    "code": "".join(lines[i:open_tag_end_idx + 1]),
                    "start": i, "end": open_tag_end_idx, "children": []
                })
                for x in range(i, open_tag_end_idx + 1):
                    used_lines.add(x)
                # Émettre chaque sous-bloc avec offset de ligne
                for sb in sub_blocks:
                    blocks.append({
                        **sb,
                        "host_lang": "js",    # force la coloration JS même pour les types
                                              # génériques (comment, function, import, etc.)
                        "start": sb["start"] + inner_start,
                        "end":   sb["end"]   + inner_start,
                    })
                    for x in range(sb["start"] + inner_start, sb["end"] + inner_start + 1):
                        used_lines.add(x)
                # Émettre la balise fermante seule
                blocks.append({
                    "type": "script_close", "name": "</script>",
                    "code": lines[end_idx], "start": end_idx, "end": end_idx, "children": []
                })
                used_lines.add(end_idx)
                i = end_idx + 1
                continue
            # Pas de contenu interne (ou tout sur une seule ligne) : bloc simple
            block_type = "script"

        # 4. Tag Django/Jinja isolé ({% csrf_token %}, {% if %}...{% endif %},
        #    {% for %}, {% include %}, {% url %}, {% load %}...) et variable
        #    {{ ... }} — §correctif « balises html/tags django sans bouton » :
        #    avant ce correctif, TOUT ce qui n'était ni {% block %}/<style>/
        #    <script>/commentaire tombait dans "other", donc jamais éligible
        #    au 🧬 (nocode/registry.py ne résout jamais "other"). Même
        #    mécanisme de résolution que {% block %} (family="template",
        #    réouverture du Constructeur de Templates sur CE fichier réel) —
        #    voir _DJANGO_PAIRED_TAGS/_find_django_tag_end plus bas dans ce
        #    fichier (référencées ici par nom, résolues à l'exécution).
        if block_type is None:
            m_djtag = _DJANGO_TAG_OPEN_RE.match(stripped)
            if m_djtag and not m_djtag.group(1).startswith("end"):
                flush_pending(i)
                block_type, block_name, end_idx = _classify_django_tag(lines, i, stripped, m_djtag.group(1))
            elif stripped.startswith("{{"):
                flush_pending(i)
                block_type, block_name = "django_variable", "{{ variable }}"
                end_idx = i
                if "}}" not in line:
                    for k in range(i + 1, len(lines)):
                        end_idx = k
                        if "}}" in lines[k]:
                            break

        # 5. Balise HTML/Jinja racine générique (<div>, <section>, <p>...) —
        #    même correctif : le parseur normal ne les reconnaissait pas du
        #    tout (seul le mode Compact le faisait, voir
        #    _parse_template_blocks_strict), donc elles tombaient aussi dans
        #    "other". Réutilise la logique/les constantes déjà écrites pour
        #    le mode Compact (_VOID_ELEMENTS/_STRUCTURAL_TAGS/
        #    _find_root_tag_end) — aucun second parseur, §22.
        if block_type is None:
            m_tag = re.match(r"<([a-zA-Z][\w:-]*)\b", stripped)
            if m_tag:
                tag_name = m_tag.group(1).lower()
                if tag_name in _VOID_ELEMENTS:
                    flush_pending(i)
                    block_type = "html_tag"
                    block_name = f"<{tag_name}>"
                    if '>' in line:
                        end_idx = i
                    else:
                        end_idx = len(lines) - 1
                        for k in range(i + 1, len(lines)):
                            if '>' in lines[k]:
                                end_idx = k
                                break
                elif tag_name not in _STRUCTURAL_TAGS:
                    flush_pending(i)
                    end_idx = _find_root_tag_end(lines, i, tag_name)
                    _probe_start, _tail0 = _find_tag_open_close(lines, i)
                    _probe_start = (_probe_start + 1) if _probe_start is not None else i
                    if _probe_start < end_idx and _NESTED_SCRIPT_STYLE_RE.search(
                        "".join(lines[_probe_start:end_idx])
                    ):
                        for nb in _emit_html_tag_with_nested_script_style(
                            lines, i, tag_name, end_idx, _parse_template_blocks, file_path
                        ):
                            blocks.append(nb)
                            for x in range(nb["start"], nb["end"] + 1):
                                used_lines.add(x)
                        i = end_idx + 1
                        continue
                    block_type = "html_tag"
                    block_name = f"<{tag_name}>"

        if block_type:
            raw_code = "".join(lines[start_idx:end_idx + 1])
            blocks.append({
                "type": block_type,
                "name": block_name,
                "code": raw_code,
                "start": start_idx,
                "end": end_idx,
                "children": []
            })
            for x in range(start_idx, end_idx + 1):
                used_lines.add(x)
            i = end_idx + 1
            continue

        # Aucune balise logique reconnue sur cette ligne (texte brut hors
        # balise) : accumulée telle quelle, jamais ignorée.
        if pending_start is None:
            pending_start = i
        i += 1

    flush_pending(len(lines))

    if not blocks:
        return [{
            "type": "html_file",
            "name": Path(file_path).name if file_path else "template.html",
            "code": code,
            "start": 0,
            "end": len(lines) - 1,
            "children": []
        }]
    
    return blocks


# ─────────────────────────────────────────────────────────────────────
#  MODE COMPACT (strict) — HTML/Jinja
# ─────────────────────────────────────────────────────────────────────
# Balises "de structure" : elles enveloppent le document mais ne forment
# jamais un bloc compact à elles seules — on regarde à travers elles pour
# trouver les vraies balises racines (celles qui, elles, deviennent des
# blocs individuels).
_STRUCTURAL_TAGS = {'html', 'head', 'body'}

# Balises sans fermeture : ne peuvent pas "contenir" d'enfants, donc pas de
# recherche de balise fermante correspondante — restent du HTML brut.
_VOID_ELEMENTS = {
    'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link',
    'meta', 'param', 'source', 'track', 'wbr'
}

# Capture ouverture/fermeture d'une balise nommée, pour compter la
# profondeur d'imbrication d'UNE balise du même nom (les autres balises
# rencontrées entre les deux ne comptent pas : elles font partie du
# contenu du bloc).
_TAG_OPEN_CLOSE_RE = re.compile(r'<(/?)\s*([a-zA-Z][\w:-]*)\b[^>]*?(/?)\s*>')


def _find_root_tag_end(lines: list, start_idx: int, tag_name: str) -> int:
    """
    À partir de la ligne `start_idx` qui contient la balise ouvrante
    `<tag_name ...>`, retourne l'index de la ligne contenant la balise
    fermante `</tag_name>` correspondante — en tenant compte des balises
    du MÊME nom imbriquées à l'intérieur (ex: des <div> dans un <div>).
    Les autres balises rencontrées en chemin sont ignorées : tout le
    contenu, y compris d'autres <div> imbriqués, reste À L'INTÉRIEUR
    d'un seul et même bloc compact — pas de sous-découpage récursif.
    Fin exacte par l'AST Tree-sitter HTML quand le fichier est sans erreur (balises à fermeture implicite
    comprises), sinon comptage des balises ci-dessous.
    """
    e = _ts_end("html", lines, start_idx)
    if e is not None:
        return e
    depth = 0
    for k in range(start_idx, len(lines)):
        for m in _TAG_OPEN_CLOSE_RE.finditer(lines[k]):
            closing, name, selfclose = m.group(1), m.group(2).lower(), m.group(3)
            if name != tag_name:
                continue
            if selfclose:
                # <div ... /> : s'ouvre et se ferme instantanément, ne
                # modifie pas la profondeur.
                continue
            if closing:
                depth -= 1
                if depth <= 0:
                    return k
            else:
                depth += 1
    return len(lines) - 1


# ─────────────────────────────────────────────────────────────────────
#  Tags Django/Jinja isolés — §correctif « balises html/tags django sans
#  bouton » (échange du 14/09/2026) : {% block %} avait déjà son
#  traitement dédié (django_block), mais TOUT le reste ({% if %}, {% for
#  %}, {% with %}, {% include %}, {% csrf_token %}, {% url %}, {% load
#  %}...) et les variables {{ ... }} tombaient dans "other" — jamais
#  résolu par nocode/registry.py. Partagé par le parseur normal ET le
#  mode Compact (§22 : un seul jeu de règles, pas un second parseur par
#  mode).
# ─────────────────────────────────────────────────────────────────────
_DJANGO_TAG_OPEN_RE = re.compile(r"\{%-?\s*(\w+)")

# Tags qui ouvrent une portée et se referment par {% end<tag> %} — {%
# elif/else %} À L'INTÉRIEUR d'un {% if %} ne comptent pas à part : ils
# restent du contenu du bloc "if", exactement comme {% block %} avale
# tout jusqu'à son {% endblock %} sans se soucier de ce qu'il y a dedans.
_DJANGO_PAIRED_TAGS = {
    "if", "for", "with", "spaceless", "autoescape", "verbatim", "comment",
    "filter", "blocktrans", "blocktranslate", "ifchanged", "cache", "localize",
}


def _find_django_tag_end(lines: list, start_idx: int, tag_name: str) -> int:
    """Même logique que _find_root_tag_end, mais pour une paire
    {% tag_name %}...{% endtag_name %} — compte la profondeur d'UNE SEULE
    balise du même nom (un {% if %} imbriqué dans un {% if %}, etc.)."""
    depth = 0
    for k in range(start_idx, len(lines)):
        for m in re.finditer(r"\{%-?\s*(\w+)", lines[k]):
            name = m.group(1)
            if name == tag_name:
                depth += 1
            elif name == f"end{tag_name}":
                depth -= 1
                if depth <= 0:
                    return k
    return len(lines) - 1


def _classify_django_tag(lines: list, i: int, stripped: str, tag_name: str):
    """Retourne (block_type, block_name, end_idx) pour le tag Django/Jinja
    commençant à la ligne `i` (déjà identifié comme n'étant ni "block" ni
    une balise fermante orpheline par l'appelant)."""
    if tag_name in _DJANGO_PAIRED_TAGS:
        return "django_tag", f"{{% {tag_name} %}}", _find_django_tag_end(lines, i, tag_name)
    # Balise autonome ({% csrf_token %}, {% url ... %}, {% include ... %},
    # {% load ... %}, {% extends ... %}, {% static ... %}, {% trans ... %},
    # {% now %}, {% cycle %}...) — peut s'étaler sur plusieurs lignes
    # jusqu'au "%}" fermant.
    end_idx = i
    if "%}" not in lines[i]:
        for k in range(i + 1, len(lines)):
            end_idx = k
            if "%}" in lines[k]:
                break
    return "django_tag", f"{{% {tag_name} %}}", end_idx


def _parse_template_blocks_strict(code: str, file_path: str) -> list[dict]:
    """
    Parseur HTML/Jinja en mode COMPACT.

    Reconnaît les mêmes 4 "balises fondamentales" que le parseur normal
    (_parse_template_blocks) : commentaire HTML <!-- -->, bloc
    Django/Jinja {% block %}...{% endblock %}, <style>...</style> et
    <script>...</script> (regroupés en UN SEUL bloc, sans sous-découpage
    CSS/JS).

    En plus de ça, TOUTE balise HTML racine (ex: <div>, <section>, <p>,
    <ul>...) devient elle aussi son propre bloc compact — même si elle
    contient des balises enfants du même type (des <div> imbriqués dans
    un <div>, par exemple) : le bloc englobe tout son contenu sans le
    sous-découper davantage.

    Seules les balises "de structure" (<html>, <head>, <body>) restent
    transparentes : elles n'ouvrent pas de bloc à elles seules, on
    continue de chercher les vraies balises racines à l'intérieur.

    Tout tag Django/Jinja isolé ({% if %}...{% endif %}, {% for %}, {%
    csrf_token %}, {% url %}, {% include %}, {% load %}...) devient son
    propre bloc "django_tag", et toute variable {{ ... }} devient un bloc
    "django_variable" (§correctif du 14/09/2026 — voir
    _classify_django_tag). Seul le texte brut réellement hors de toute
    balise reconnue est encore capturé tel quel dans des blocs "other" —
    RIEN n'est jamais ignoré ni perdu à la sauvegarde.
    """
    lines = code.splitlines(keepends=True)
    blocks = []
    pending_start = None

    def flush_pending(end_idx_exclusive):
        nonlocal pending_start
        if pending_start is not None and pending_start < end_idx_exclusive:
            blocks.append({
                "type": "other",
                "name": "HTML",
                "code": "".join(lines[pending_start:end_idx_exclusive]),
                "start": pending_start,
                "end": end_idx_exclusive - 1,
                "children": []
            })
        pending_start = None

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            if pending_start is None:
                pending_start = i
            i += 1
            continue

        start_idx = i
        end_idx = i
        block_type = None
        block_name = "Bloc"

        # 0. Commentaire HTML <!-- ... -->
        if stripped.startswith('<!--'):
            flush_pending(i)
            for k in range(i, len(lines)):
                if '-->' in lines[k]:
                    end_idx = k
                    break
            blocks.append({
                "type": "comment", "name": t("ui3.013"),
                "code": "".join(lines[start_idx:end_idx + 1]),
                "start": start_idx, "end": end_idx, "children": []
            })
            i = end_idx + 1
            continue

        # 1. Bloc Django/Jinja ({% block ... %} ... {% endblock %})
        m_block = re.match(r"\{%-?\s*block\s+(\w+).*?%}", stripped, re.IGNORECASE)
        if m_block:
            flush_pending(i)
            block_type = "django_block"
            block_name = f"block: {m_block.group(1)}"
            for k in range(i + 1, len(lines)):
                if re.match(r"\{%-?\s*endblock\b", lines[k].strip(), re.IGNORECASE):
                    end_idx = k
                    break
            else:
                end_idx = len(lines) - 1

        # 2. <style> — bloc unique, PAS de sous-découpage CSS
        elif _STYLE_SCRIPT_OPEN_START_RE["style"].match(stripped):
            flush_pending(i)
            block_type = "style"
            block_name = "<style>"
            # Balise ouvrante potentiellement étalée sur plusieurs lignes —
            # même correctif que le parseur normal (§15/09/2026), voir
            # _find_tag_open_close.
            open_tag_end_idx, tail = _find_tag_open_close(lines, i)
            if open_tag_end_idx is None:
                open_tag_end_idx = len(lines) - 1
                tail = ""
            close_same_line = re.search(r"</style\s*>", tail, re.IGNORECASE)
            if close_same_line:
                end_idx = open_tag_end_idx
            else:
                for k in range(open_tag_end_idx + 1, len(lines)):
                    if re.search(r"</style\s*>", lines[k], re.IGNORECASE):
                        end_idx = k
                        break
                else:
                    end_idx = len(lines) - 1

        # 3. <script> — bloc unique, PAS de sous-découpage JS
        elif _STYLE_SCRIPT_OPEN_START_RE["script"].match(stripped):
            flush_pending(i)
            block_type = "script"
            block_name = "<script>"
            open_tag_end_idx, tail = _find_tag_open_close(lines, i)
            if open_tag_end_idx is None:
                open_tag_end_idx = len(lines) - 1
                tail = ""
            close_same_line = re.search(r"</script\s*>", tail, re.IGNORECASE)
            if close_same_line:
                end_idx = open_tag_end_idx
            else:
                for k in range(open_tag_end_idx + 1, len(lines)):
                    if re.search(r"</script\s*>", lines[k], re.IGNORECASE):
                        end_idx = k
                        break
                else:
                    end_idx = len(lines) - 1

        # 3bis. Tag Django/Jinja isolé ({% if %}, {% for %}, {% csrf_token %},
        #    {% include %}, {% url %}...) et variable {{ ... }} — même
        #    correctif que le parseur normal (voir _classify_django_tag).
        elif (m_djtag := _DJANGO_TAG_OPEN_RE.match(stripped)) and not m_djtag.group(1).startswith("end"):
            flush_pending(i)
            block_type, block_name, end_idx = _classify_django_tag(lines, i, stripped, m_djtag.group(1))

        elif stripped.startswith("{{"):
            flush_pending(i)
            block_type, block_name = "django_variable", "{{ variable }}"
            end_idx = i
            if "}}" not in line:
                for k in range(i + 1, len(lines)):
                    end_idx = k
                    if "}}" in lines[k]:
                        break

        # 4. Balise HTML/Jinja racine générique (<div>, <section>, <p>, <ul>...)
        #    Un bloc compact = UNE balise racine, même si elle contient des
        #    balises enfants du même type (des <div> imbriqués dans un
        #    <div>) : on ne les sous-découpe jamais, tout reste dans le
        #    même bloc. Les balises de structure (html/head/body) restent
        #    transparentes et n'ouvrent pas de bloc. Les balises sans
        #    fermeture (img, br, meta...) DEVIENNENT aussi un bloc dès
        #    qu'elles sont rencontrées ici : à ce stade de la boucle, elles
        #    sont forcément à la racine (jamais à l'intérieur d'un autre
        #    bloc déjà capturé, puisque ceux-ci sont avalés en entier) —
        #    donc sans parent, elles comptent comme un bloc à part entière.
        else:
            m_tag = re.match(r"<([a-zA-Z][\w:-]*)\b", stripped)
            if m_tag:
                tag_name = m_tag.group(1).lower()
                if tag_name in _VOID_ELEMENTS:
                    flush_pending(i)
                    block_type = "html_tag"
                    block_name = f"<{tag_name}>"
                    if '>' in line:
                        end_idx = i
                    else:
                        # Balise sans fermeture dont les attributs
                        # s'étalent sur plusieurs lignes : on avance
                        # jusqu'au '>' qui la termine.
                        end_idx = len(lines) - 1
                        for k in range(i + 1, len(lines)):
                            if '>' in lines[k]:
                                end_idx = k
                                break
                elif tag_name not in _STRUCTURAL_TAGS:
                    flush_pending(i)
                    end_idx = _find_root_tag_end(lines, i, tag_name)
                    _probe_start, _tail0 = _find_tag_open_close(lines, i)
                    _probe_start = (_probe_start + 1) if _probe_start is not None else i
                    if _probe_start < end_idx and _NESTED_SCRIPT_STYLE_RE.search(
                        "".join(lines[_probe_start:end_idx])
                    ):
                        for nb in _emit_html_tag_with_nested_script_style(
                            lines, i, tag_name, end_idx, _parse_template_blocks_strict, file_path
                        ):
                            blocks.append(nb)
                        i = end_idx + 1
                        continue
                    block_type = "html_tag"
                    block_name = f"<{tag_name}>"

        if block_type:
            blocks.append({
                "type": block_type,
                "name": block_name,
                "code": "".join(lines[start_idx:end_idx + 1]),
                "start": start_idx,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            continue

        # Rien de reconnu sur cette ligne : accumulée en HTML brut
        if pending_start is None:
            pending_start = i
        i += 1

    flush_pending(len(lines))

    if not blocks:
        return [{
            "type": "html_file",
            "name": Path(file_path).name if file_path else "template.html",
            "code": code,
            "start": 0,
            "end": len(lines) - 1,
            "children": []
        }]

    return blocks


# ═══════════════════════════════════════════════════════════════════════
#  CSS PARSER
# ═══════════════════════════════════════════════════════════════════════

def _parse_css_blocks(code: str, file_path: str) -> list[dict]:
    """Parseur CSS à plat : un bloc par élément de premier niveau (règle @, sélecteur,
    propriété/variable isolée), exactement comme les autres parseurs (Python, JS, C...).
    Pas de bloc parent 'css_file' qui engloberait tout, pas de sous-blocs enfants :
    la séparation se fait uniquement au niveau de chaque élément rencontré. Le contenu
    interne d'un sélecteur ou d'une règle @ (ex: propriétés dans un @media) reste tel
    quel dans le code de ce bloc, il n'est pas redécoupé récursivement."""
    lines = code.splitlines(keepends=True)
    blocks = []
    i = 0
    n = len(lines)

    while i < n:
        stripped = lines[i].strip()

        if not stripped:
            i += 1
            continue

        # ---- Commentaires /* ... */ → bloc dédié (délimiteur universel) ----
        if stripped.startswith('/*') or stripped.startswith('*'):
            start_idx = i
            if stripped.startswith('/*') and '*/' not in stripped:
                end_idx = _find_block_comment_end(lines, i)
            else:
                end_idx = i
            blocks.append({
                "type": "comment",
                "name": t("ui3.009"),
                "code": "".join(lines[start_idx:end_idx + 1]),
                "start": start_idx,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            continue

        is_at_rule = re.match(r'^@([\w-]+)', stripped)
        if is_at_rule:
            rule_type = is_at_rule.group(1)
            block_name = stripped[:60]
            brace_start = i
            for k in range(i, min(i + 10, n)):
                if '{' in lines[k]:
                    brace_start = k
                    break
            brace_end = _find_matching_brace(lines, brace_start)
            blocks.append({
                "type": f"css_at_{rule_type}",
                "name": block_name,
                "code": "".join(lines[i:brace_end + 1]),
                "start": i,
                "end": brace_end,
                "children": []
            })
            i = brace_end + 1
            continue

        if '{' in stripped and not stripped.startswith('--'):
            block_name = stripped.split('{')[0].strip()[:50]
            brace_start = i
            for k in range(i, min(i + 5, n)):
                if '{' in lines[k]:
                    brace_start = k
                    break
            brace_end = _find_matching_brace(lines, brace_start)
            blocks.append({
                "type": "css_selector",
                "name": block_name,
                "code": "".join(lines[i:brace_end + 1]),
                "start": i,
                "end": brace_end,
                "children": []
            })
            i = brace_end + 1
            continue

        is_variable = re.match(r'^--[\w-]+\s*:', stripped)
        is_property = stripped.endswith(';') and not is_variable

        if is_variable or is_property:
            block_type = "css_variable" if is_variable else "css_property"
            block_name = stripped.split(':')[0].strip()[:40] if ':' in stripped else stripped[:40]
            prop_end = i
            for k in range(i, min(i + 15, n)):
                if ';' in lines[k]:
                    prop_end = k
                    break
            blocks.append({
                "type": block_type,
                "name": block_name,
                "code": "".join(lines[i:prop_end + 1]),
                "start": i,
                "end": prop_end,
                "children": []
            })
            i = prop_end + 1
            continue

        i += 1

    if blocks:
        return _reattach_gaps(blocks, lines)

    return [{"type": "css_file", "name": Path(file_path).name if file_path else "Stylesheet.css", "code": code, "start": 0, "end": max(n - 1, 0), "children": []}]


# ═══════════════════════════════════════════════════════════════════════
#  SHELL / BASH PARSER
# ═══════════════════════════════════════════════════════════════════════

def _parse_shell_blocks(code: str, file_path: str) -> list[dict]:
    """Parseur Shell : fonctions, if/then/fi, boucles, shebang, variables."""
    lines = code.splitlines(keepends=True)
    blocks = []
    i = 0
    
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        
        if _is_blank(line):
            i += 1
            continue
        
        # Shebang
        if stripped.startswith('#!'):
            blocks.append({
                "type": "comment",
                "name": "Shebang",
                "code": line,
                "start": i,
                "end": i,
                "children": []
            })
            i += 1
            continue
        
        # Comments
        if stripped.startswith('#') and not stripped.startswith('#!'):
            end_idx = i
            while i < len(lines):
                s = lines[i].strip()
                if s.startswith('#') or _is_blank(lines[i]):
                    end_idx = i
                    i += 1
                else:
                    break
            while end_idx > 0 and _is_blank(lines[end_idx]):
                end_idx -= 1
            blocks.append({
                "type": "comment",
                "name": t("ui3.009"),
                "code": "".join(lines[i - (i - end_idx):i]),
                "start": i - (i - end_idx),
                "end": end_idx,
                "children": []
            })
            continue
        
        # Functions
        is_func = re.match(r'^(\w[\w_-]*)\s*\(\)', stripped)
        if is_func:
            name = is_func.group(1)
            # Find matching closing keyword
            end_idx = _find_shell_block_end(lines, i)
            blocks.append({
                "type": "function",
                "name": name,
                "code": "".join(lines[i:end_idx + 1]),
                "start": i,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            continue
        
        # if/for/while/case blocks
        is_control = re.match(r'^(if|for|while|until|case)\b', stripped)
        if is_control:
            end_idx = _find_shell_block_end(lines, i)
            blocks.append({
                "type": "logic_block",
                "name": f"{is_control.group(1)} block",
                "code": "".join(lines[i:end_idx + 1]),
                "start": i,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            continue
        
        # Other code
        end_idx = i
        while end_idx < len(lines):
            s = lines[end_idx].strip()
            if _is_blank(lines[end_idx]):
                end_idx += 1
                continue
            if (re.match(r'^(\w[\w_-]*)\s*\(\)', s)
                or re.match(r'^(if|for|while|until|case)\b', s)
                or _is_comment_delimiter(s)):
                break
            end_idx += 1
        end_idx -= 1
        while end_idx > i and _is_blank(lines[end_idx]):
            end_idx -= 1
        if end_idx >= i:
            blocks.append({
                "type": "other",
                "name": "Code",
                "code": "".join(lines[i:end_idx + 1]),
                "start": i,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
        else:
            i += 1
    
    return _reattach_gaps(blocks, lines)


def _find_shell_block_end(lines: list, start_idx: int) -> int:
    """Find end of shell block : AST Tree-sitter Bash (fonctions, heredoc...), sinon suivi do/done, if/fi, case/esac."""
    e = _ts_end("bash", lines, start_idx)
    if e is not None:
        return e
    open_close = {'do': 'done', 'then': 'fi', 'if': 'fi', 'for': 'done', 'while': 'done', 'until': 'done', 'case': 'esac'}
    stack = []
    for i in range(start_idx, len(lines)):
        stripped = lines[i].strip()
        # Skip comments
        if stripped.startswith('#'):
            continue
        words = stripped.split()
        for w in words:
            w = w.rstrip(';{')
            if w in open_close and w not in ('done', 'fi', 'esac'):
                stack.append(open_close[w])
            elif stack and w == stack[-1]:
                stack.pop()
                if not stack:
                    return i
    return len(lines) - 1


# ═══════════════════════════════════════════════════════════════════════
#  GENERIC FALLBACK PARSER (for unknown languages)
# ═══════════════════════════════════════════════════════════════════════

def _parse_generic_blocks(code: str, file_path: str) -> list[dict]:
    """
    Parseur générique : sépare le code en blocs logiques
    basé sur les lignes vides, les commentaires et l'indentation.
    """
    lines = code.splitlines(keepends=True)
    if not lines:
        return [{"type": "other", "name": "Empty", "code": code, "start": 0, "end": 0, "children": []}]
    
    blocks = []
    block_start = 0
    i = 0
    
    while i < len(lines):
        stripped = lines[i].strip()

        # ---- Délimiteur universel : commentaire → bloc dédié ----
        if stripped and _is_comment_delimiter(stripped):
            start_idx = i
            if stripped.startswith('/*') and '*/' not in stripped:
                end_idx = _find_block_comment_end(lines, i)
            elif stripped.startswith('<!--'):
                end_idx = i
                for k in range(i, len(lines)):
                    if '-->' in lines[k]:
                        end_idx = k
                        break
            else:
                # Groupe les lignes de commentaires consécutives (#, //, *)
                end_idx = i
                while end_idx + 1 < len(lines):
                    nxt = lines[end_idx + 1].strip()
                    if nxt and _is_comment_delimiter(nxt):
                        end_idx += 1
                    elif _is_blank(lines[end_idx + 1]):
                        end_idx += 1
                    else:
                        break
                while end_idx > start_idx and _is_blank(lines[end_idx]):
                    end_idx -= 1
            # Flush le bloc courant avant d'émettre le commentaire
            if block_start < start_idx:
                flush_end = start_idx - 1
                while flush_end > block_start and _is_blank(lines[flush_end]):
                    flush_end -= 1
                if flush_end >= block_start:
                    blocks.append({
                        "type": "other",
                        "name": tf("ui3.008", len(blocks) + 1),
                        "code": "".join(lines[block_start:flush_end + 1]),
                        "start": block_start,
                        "end": flush_end,
                        "children": []
                    })
            blocks.append({
                "type": "comment",
                "name": t("ui3.009"),
                "code": "".join(lines[start_idx:end_idx + 1]),
                "start": start_idx,
                "end": end_idx,
                "children": []
            })
            i = end_idx + 1
            block_start = i
            continue

        # Detect blank line separators (2+ consecutive blank lines = block boundary)
        if _is_blank(lines[i]) and i + 1 < len(lines) and _is_blank(lines[i + 1]):
            end_idx = i - 1
            # Trim trailing blanks
            while end_idx > block_start and _is_blank(lines[end_idx]):
                end_idx -= 1
            if end_idx >= block_start:
                blocks.append({
                    "type": "other",
                    "name": tf("ui3.008", len(blocks) + 1),
                    "code": "".join(lines[block_start:end_idx + 1]),
                    "start": block_start,
                    "end": end_idx,
                    "children": []
                })
            # Skip blank lines
            while i < len(lines) and _is_blank(lines[i]):
                i += 1
            block_start = i
        else:
            i += 1
    
    # Last block
    if block_start < len(lines):
        end_idx = len(lines) - 1
        while end_idx > block_start and _is_blank(lines[end_idx]):
            end_idx -= 1
        blocks.append({
            "type": "other",
            "name": tf("ui3.008", len(blocks) + 1),
            "code": "".join(lines[block_start:end_idx + 1]),
            "start": block_start,
            "end": end_idx,
            "children": []
        })
    
    return _reattach_gaps(blocks, lines) if blocks else [{"type": "other", "name": "Code", "code": code, "start": 0, "end": len(lines) - 1, "children": []}]


def _json_entities(node, raw: bytes, prefix: str):
    """(nœud, nom) de chaque entité, dans l'ordre. Une « collection » (tableau d'objets, ou objet dont toutes
    les valeurs sont des objets) rangée sous une clé est ouverte : un bloc par entité, nommé « data[0] », « users.u1 »."""
    index = 0
    for m in node.kids:
        if m.type == "comment":
            yield m, "Comment"
            continue
        value = m
        if m.type == "pair" and (k := m.field("key")) is not None:
            key = raw[k.start_byte:k.end_byte].decode("utf-8", "replace").strip('"')
            name = f"{prefix}.{key}" if prefix else key
            value = m.field("value")
        else:
            name = f"{prefix}[{index}]"
            index += 1
        if value is not None and value.type in ("object", "array") and value.start_point.row != value.end_point.row:
            kids = [c for c in value.kids if c.type != "comment"]
            values = [c.field("value") for c in kids] if value.type == "object" else kids
            if values and all(v is not None and v.type == "object" for v in values):
                # un enregistrement seul (objet à une seule sous-clé) reste entier
                if value.type == "array" or len(values) > 1:
                    yield from _json_entities(value, raw, name)
                    continue
        yield m, name


def _parse_json_blocks(code: str, file_path: str) -> list[dict]:
    """Parseur JSON par Tree-sitter (libtree-sitter-json) : un bloc par paire ou élément racine, et un bloc par entité des collections imbriquées
    (voir _json_entities) ; accolades/crochets d'ouverture et de fermeture rattachés au premier/dernier bloc (aucune ligne perdue, `_reattach_gaps`).
    Tree-sitter absent, JSON invalide ou racine scalaire -> parseur générique."""
    lines = code.splitlines(keepends=True)
    try:
        with _ts_parse("json", code.encode("utf-8")) as root:
            if root is None or root.has_error:
                return _parse_generic_blocks(code, file_path)
            top = next(iter(root.kids), None)
            if top is None or top.type not in ("object", "array") or top.start_point.row == top.end_point.row:
                return _parse_generic_blocks(code, file_path)
            raw, blocks = code.encode("utf-8"), []
            for m, name in _json_entities(top, raw, ""):
                a, b = m.start_point.row, m.end_point.row
                if blocks and a <= blocks[-1]["end"]:   # deux éléments sur la même ligne : un seul bloc
                    blocks[-1]["end"] = max(blocks[-1]["end"], b)
                    blocks[-1]["code"] = "".join(lines[blocks[-1]["start"]:blocks[-1]["end"] + 1])
                    continue
                blocks.append({"type": "other", "name": name, "code": "".join(lines[a:b + 1]), "start": a, "end": b, "children": []})
    except Exception:
        return _parse_generic_blocks(code, file_path)
    return _reattach_gaps(blocks, lines) if blocks else _parse_generic_blocks(code, file_path)


# ═══════════════════════════════════════════════════════════════════════
#  MAIN DISPATCHER - Routing par extension
# ═══════════════════════════════════════════════════════════════════════

def _parse_blocks_base(code: str, file_path: str = "", strict: bool = False) -> list[dict]:
    """
    strict=True active le mode "Compact" : ignore les règles de
    regroupement/reformatage habituelles et ne garde que des blocs stricts
    (une balise = un bloc pour le HTML/template). Pour les autres langages
    (Python/JS/C…), les classes/structures sont déjà des blocs plats et
    stricts par défaut : le mode compact utilise donc le même parseur.
    """
    ext = Path(file_path).suffix.lower() if file_path else ""
    
    # HTML / Templates
    if ext in ('.html', '.htm', '.jinja', '.jinja2', '.xhtml'):
        if strict:
            return _parse_template_blocks_strict(code, file_path)
        return _parse_template_blocks(code, file_path)
    # CSS / SCSS
    elif ext in ('.css', '.scss', '.sass', '.less'):
        return _parse_css_blocks(code, file_path)
    # JavaScript / TypeScript
    elif ext in ('.js', '.jsx', '.mjs', '.cjs'):
        return _parse_js_blocks(code, file_path)
    elif ext in ('.ts', '.tsx'):
        return _parse_js_blocks(code, file_path)
    # C / C++ / Obj-C
    elif ext in ('.c', '.cpp', '.cc', '.cxx', '.h', '.hpp', '.hxx', '.m', '.mm'):
        return _parse_c_blocks(code, file_path)
    # Shell / Bash
    elif ext in ('.sh', '.bash', '.zsh', '.fish'):
        return _parse_shell_blocks(code, file_path)
    # Python (default pour .py, .pyw, .pyi, et fichiers sans extension connue)
    elif ext in ('.py', '.pyw', '.pyi'):
        return _parse_python_blocks(code, file_path)
    # Java
    elif ext in ('.java', '.kt', '.kts'):
        return _parse_c_blocks(code, file_path)
    # Go
    elif ext == '.go':
        return _parse_c_blocks(code, file_path)
    # Rust
    elif ext == '.rs':
        return _parse_c_blocks(code, file_path)
    # PHP
    elif ext == '.php':
        return _parse_c_blocks(code, file_path)
    # Ruby
    elif ext in ('.rb', '.erb'):
        return _parse_python_blocks(code, file_path)
    # Lua
    elif ext == '.lua':
        return _parse_python_blocks(code, file_path)
    # SQL
    elif ext in ('.sql', '.mysql', '.pgsql'):
        return _parse_shell_blocks(code, file_path)
    # JSON : AST Tree-sitter (repli générique si JSON invalide ou Tree-sitter absent)
    elif ext in ('.json', '.jsonc', '.json5', '.geojson'):
        return _parse_json_blocks(code, file_path)
    # YAML / TOML / Config
    elif ext in ('.yaml', '.yml', '.toml', '.xml', '.ini', '.cfg', '.conf'):
        return _parse_generic_blocks(code, file_path)
    # Dockerfile, Makefile, etc.
    elif ext in ('.dockerfile',) or Path(file_path).name in ('Dockerfile', 'Makefile', 'Rakefile', 'Gemfile', 'CMakeLists.txt'):
        return _parse_shell_blocks(code, file_path)
    # Default: generic parser
    else:
        return _parse_generic_blocks(code, file_path)


# ═══════════════════════════════════════════════════════════════════════
#  DÉCOUPE D'UNE CLASSE PAR COMMENTAIRE DE SECTION (tous langages à classes)
# ═══════════════════════════════════════════════════════════════════════
# Une classe de 100 méthodes resterait un seul bloc interminable. Un commentaire
# placé AU NIVEAU DES MEMBRES de la classe (# en Python, // ou /* */ en JS/C/C++/
# Java/Go/Rust/PHP) la coupe : le bloc suivant commence à ce commentaire. Pas
# tous les commentaires, sinon chaque « # aide » devant une méthode éclaterait la
# classe. Un commentaire est un signe de découpe seulement si :
#   - il est seul sur sa ligne et au niveau des membres (jamais dans un corps de
#     méthode, une chaîne, une docstring, ni une classe imbriquée) ;
#   - la classe a déjà un membre avant lui, et il n'est pas le dernier élément ;
#   - et soit c'est une bannière (# ----, // ====, /* **** */...), soit il est
#     isolé : ligne vide avant ET ligne vide après (titre de section).
# Un commentaire collé juste au-dessus d'une méthode (sans ligne vide entre les
# deux) reste son commentaire de documentation : aucune coupure. Tout est
# optionnel : en cas de doute (syntaxe que l'analyseur lexical ne comprend pas),
# la classe reste entière, jamais de contenu perdu (les morceaux se recollent
# exactement, ligne pour ligne).

_BANNER_RE = re.compile(r'^\s*(?:#+|//+|/\*+|\*+)\s*[-=#*_~+.]{3,}')


def _section_ok(lines: list, g0: int, g1: int) -> bool:
    """Le groupe de lignes de commentaire [g0, g1] (indices relatifs à la classe) est-il un signe de découpe ?"""
    if any(_BANNER_RE.match(lines[k]) for k in range(g0, g1 + 1)):
        return True
    avant = g0 > 0 and not lines[g0 - 1].strip()
    apres = g1 + 1 < len(lines) and not lines[g1 + 1].strip()
    return avant and apres


def _py_class_split_points(lines: list):
    """Indices (relatifs) des lignes où couper une classe Python ; None si non analysable."""
    import io as _io
    import tokenize as _tk
    try:
        toks = list(_tk.generate_tokens(_io.StringIO("".join(lines)).readline))
    except (_tk.TokenError, IndentationError, SyntaxError):
        return None
    ind = next((t for t in toks if t.type == _tk.INDENT), None)
    if ind is None:
        return []
    body_col, body_row = ind.end[1], ind.start[0] - 1
    com = {}  # ligne -> True : commentaires seuls sur leur ligne, à la colonne des membres
    for k, t in enumerate(toks):
        if t.type != _tk.COMMENT or t.start[1] != body_col or t.start[0] - 1 <= body_row:
            continue
        if t.line[:t.start[1]].strip():
            continue  # commentaire en fin de ligne de code
        nxt = next((u for u in toks[k + 1:] if u.type not in (_tk.COMMENT, _tk.NL, _tk.DEDENT)), None)
        if nxt is None or nxt.type in (_tk.ENDMARKER, _tk.INDENT) or nxt.start[1] > body_col:
            continue  # dernier élément, ou commentaire à l'intérieur d'un corps plus profond
        com[t.start[0] - 1] = True
    pts = []
    for r in sorted(com):
        if r - 1 in com:
            continue  # suite d'un groupe déjà examiné
        g1 = r
        while g1 + 1 in com:
            g1 += 1
        if _section_ok(lines, r, g1):
            pts.append(r)
    return pts


def _brace_class_split_points(lines: list):
    """Idem pour une classe/struct à accolades (JS, C, C++, Java, Go, Rust, PHP) : mini-lexeur (chaînes,
    gabarits, commentaires) ; None si l'accolade finale ne retombe pas à 0 (littéral regex inattendu...)."""
    src = "".join(lines)
    n, i, depth, line = len(src), 0, 0, 0
    seen_member = False
    starts = []  # (ligne_debut, ligne_fin) des commentaires seuls sur leur ligne, à la profondeur des membres
    bol = True   # que des espaces depuis le début de la ligne
    while i < n:
        c = src[i]
        if c == "\n":
            line, bol, i = line + 1, True, i + 1
            continue
        if c in " \t\r":
            i += 1
            continue
        two = src[i:i + 2]
        if two == "//" or two == "/*":
            l0 = line
            if two == "//":
                j = src.find("\n", i)
                j = n if j < 0 else j
                tail_code = False
            else:
                j = src.find("*/", i + 2)
                if j < 0:
                    return None
                j += 2
                line += src.count("\n", i, j)
                rest = src[j:src.find("\n", j) if src.find("\n", j) >= 0 else n]
                tail_code = bool(rest.strip())
            if depth == 1 and bol and seen_member and not tail_code:
                starts.append((l0, line))
            i = j
            bol = False if two == "/*" and tail_code else bol
            continue
        bol = False
        if c in "\"'`":
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == c or (src[j] == "\n" and c != "`"):
                    break
                j += 1
            line += src.count("\n", i, min(j, n))
            i = min(j, n - 1) + 1
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 1:
                seen_member = True
            if depth < 0:
                return None
        elif c == ";" and depth == 1:
            seen_member = True
        i += 1
    if depth != 0:
        return None
    # Regrouper les commentaires consécutifs (//…//…) et vérifier le contexte (dernier élément exclu).
    pts, k = [], 0
    while k < len(starts):
        g0, g1 = starts[k]
        while k + 1 < len(starts) and starts[k + 1][0] == g1 + 1:
            k += 1
            g1 = starts[k][1]
        k += 1
        suite = next((lines[m].strip() for m in range(g1 + 1, len(lines)) if lines[m].strip()), "")
        if not suite or suite.startswith("}") or suite.startswith("};"):
            continue  # commentaire final avant la fermeture de la classe
        if _section_ok(lines, g0, g1):
            pts.append(g0)
    return pts


def _ts_member_spans(lang: str, lines: list):
    """Plages de lignes (relatives, incluses) des membres directs de la classe, lues dans l'AST Tree-sitter ; None si
    Tree-sitter, la grammaire ou le code (erreur de syntaxe) ne le permet pas -> l'analyse lexicale seule reste valable."""
    try:
        with _ts_parse(lang, "".join(lines).encode("utf-8")) as root:
            if root is None or root.has_error:
                return None
            node = next(iter(root.kids), None)
            body = None
            for _ in range(4):  # decorated_definition / export_statement / type_definition -> la vraie classe
                if node is None:
                    return None
                body = node.field("body")
                if body is not None:
                    break
                nxt = next((node.field(f) for f in ("definition", "declaration", "type") if node.field(f) is not None), None)
                node = nxt if nxt is not None else (node.kids[-1] if node.kids else None)
            if body is None:
                return None
            spans = []
            for m in body.kids:  # `kids` exclut déjà les commentaires : seuls les vrais membres comptent
                a, b = m.start_point, m.end_point
                spans.append((a.row, b.row - (b.column == 0 and b.row > a.row)))
            return spans
    except Exception:
        return None


def _gap_split_points(lines: list, spans: list, kind: str) -> list:
    """Stratégie en deux temps : Tree-sitter a déjà découpé la classe en membres (`spans`) ; on cherche les marqueurs de
    découpe UNIQUEMENT dans les intervalles entre deux membres (jamais dans un corps, une chaîne ou une classe
    imbriquée, par construction). Même règle que l'analyse lexicale (`_section_ok`)."""
    if len(spans) < 2:
        return []
    col = len(lines[spans[0][0]]) - len(lines[spans[0][0]].lstrip())  # Python : colonne des membres
    pts = []
    for (_, fin), (debut, _) in zip(spans, spans[1:]):
        g0, bloc = None, False
        for r in range(fin + 1, debut + 1):
            t = lines[r].strip() if r < debut else ""
            ok = bool(t) and (bloc or t.startswith(("#", "//", "/*", "*")))
            if ok and kind == "py" and (not t.startswith("#") or len(lines[r]) - len(lines[r].lstrip()) != col):
                ok = False  # Python : seulement un « # » à la colonne des membres
            if ok:
                if g0 is None:
                    g0 = r
                if kind != "py":
                    bloc = ("/*" in t and "*/" not in t.split("/*", 1)[1]) or (bloc and "*/" not in t)
                continue
            if g0 is not None and _section_ok(lines, g0, r - 1):
                pts.append(g0)
            g0, bloc = None, False
    return pts


def _commentaire_titre(ligne: str) -> str:
    t = re.sub(r'^\s*(?:#+|//+|/\*+|\*+)\s*', '', ligne).rstrip()
    t = re.sub(r'\s*\*/\s*$', '', t).strip(" -=#*_~+.")
    return t[:60]


def _split_classes_on_comments(blocks: list, kind: str, ts_lang=None) -> list:
    """Remplace chaque bloc « class » contenant des commentaires de section par une suite de blocs contigus :
    la classe jusqu'au premier signe, puis un bloc « class_part » par section (3) — liste finale construite ici."""
    out = []
    for b in blocks:
        if b.get("type") != "class" or b.get("children"):
            out.append(b)
            continue
        lines = b["code"].splitlines(keepends=True)
        spans = _ts_member_spans(ts_lang, lines) if ts_lang else None  # 1) Tree-sitter découpe d'abord
        try:
            if spans is not None:
                pts = _gap_split_points(lines, spans, kind)  # 2) marqueurs cherchés entre les membres
            else:  # Tree-sitter absent, grammaire manquante ou erreur de syntaxe : analyse lexicale
                pts = _py_class_split_points(lines) if kind == "py" else _brace_class_split_points(lines)
        except Exception:
            pts = None
        pts = [p for p in (pts or []) if 0 < p < len(lines)]
        if not pts:
            out.append(b)
            continue
        cuts = [0] + pts + [len(lines)]
        for n, (a, z) in enumerate(zip(cuts, cuts[1:])):
            piece = dict(b)
            piece["code"] = "".join(lines[a:z])
            piece["start"] = b["start"] + a
            piece["end"] = b["start"] + z - 1
            piece["children"] = []
            if n:
                titre = _commentaire_titre(lines[a])
                if not re.search(r'\w', titre):  # bannière seule : premier commentaire qui a du texte dans le groupe
                    titre = next((x for x in (_commentaire_titre(lines[m]) for m in range(a, min(z, a + 4)))
                                  if re.search(r'\w', x)), "")
                piece["type"] = "class_part"
                piece["parent_class"] = b.get("name", "")
                piece["name"] = f"{b.get('name', '')} · {titre or n}"
            out.append(piece)
    return out


def parse_blocks(code: str, file_path: str = "", strict: bool = False) -> list[dict]:
    """Point d'entrée du découpage en blocs, avec garde-fou : si, pour une raison quelconque, les blocs mis bout à bout ne
    redonnent pas EXACTEMENT `code`, le fichier entier devient UN SEUL bloc (jamais de contenu perdu, ajouté ou déplacé)."""
    blocks = _parse_blocks_decoupe(code, file_path, strict)
    if not concatenation_exacte((b.get("code", "") for b in blocks), code):
        journaliser_texte(f"parse_blocks : découpe non fidèle pour {file_path or '<sans nom>'}, fichier gardé en un seul bloc")
        return [{"type": "other", "name": Path(file_path).name if file_path else "Fichier", "code": code,
                 "start": 0, "end": max(0, code.count("\n")), "children": []}]
    return blocks


def _parse_blocks_decoupe(code: str, file_path: str = "", strict: bool = False) -> list[dict]:
    """Parseur du langage, puis découpe des classes par commentaire de section."""
    blocks = _parse_blocks_base(code, file_path, strict)
    ext = Path(file_path).suffix.lower() if file_path else ""
    if ext in ('.py', '.pyw', '.pyi'):
        return _split_classes_on_comments(blocks, "py", "python")
    if ext in ('.js', '.jsx', '.mjs', '.cjs', '.ts', '.tsx', '.c', '.cpp', '.cc', '.cxx', '.h', '.hpp', '.hxx',
               '.m', '.mm', '.java', '.kt', '.kts', '.go', '.rs', '.php'):
        ts_lang = ("javascript" if ext in ('.js', '.jsx', '.mjs', '.cjs') else "c" if ext in ('.c', '.h')
                   else "cpp" if ext in ('.cpp', '.cc', '.cxx', '.hpp', '.hxx') else None)
        return _split_classes_on_comments(blocks, "brace", ts_lang)
    return blocks



def parse_blocks_async(code: str, file_path: str = "", strict: bool = False,
                        *, on_done=None, on_error=None) -> "threading.Thread":
    """Variante asynchrone de `parse_blocks`, pour un appelant GTK qui
    charge/reparse un fichier ENTIER (potentiellement volumineux — c'est la
    même regex/scan caractère par caractère que `parse_blocks`, sur tout le
    contenu, pas sur un simple fragment) et ne doit jamais geler l'interface
    le temps de ce parsing. Construite sur `async_utils.run_async`, avec
    exactement le même patron que `widgets/block_editor_view.py::load_file`
    et `widgets/file_panel.py::_refresh_tree` (voir ces fichiers) : `work()`
    ne fait que du calcul pur (aucun widget touché), `on_done(blocks)` est
    rappelé sur le thread GTK principal en cas de succès, `on_error(exc)`
    en cas d'exception levée pendant le parsing.

    Ne remplace PAS `parse_blocks` (toujours utilisée telle quelle par les
    appelants existants qui acceptent un blocage bref, ou depuis un
    contexte non-GTK comme un test) — vient seulement lui donner une
    variante prête à l'emploi pour tout futur appelant GTK qui voudrait
    éviter de dupliquer le fil d'exécution manuel (`threading.Thread` +
    `GLib.idle_add`) à chaque site d'appel.

    Retourne le `threading.Thread` déjà démarré (voir `run_async`)."""
    def _work():
        return parse_blocks(code, file_path, strict)
    return run_async(_work, on_done=on_done, on_error=on_error)


# ═══════════════════════════════════════════════════════════════════════
#  SYNTAX HIGHLIGHTING (GtkSource Language Map)
# ═══════════════════════════════════════════════════════════════════════

# Mapping extension -> GtkSource language ID for proper syntax highlighting
GTKSOURCE_LANG_MAP = {
    # Python
    'py': 'python', 'pyw': 'python', 'pyi': 'python', 'pyx': 'python',
    # JavaScript / TypeScript (JS reste prioritaire pour la coloration)
    'js': 'javascript', 'mjs': 'javascript', 'cjs': 'javascript',
    'jsx': 'javascript',
    'ts': 'typescript', 'tsx': 'typescript',
    # Web
    'css': 'css', 'scss': 'scss', 'sass': 'sass', 'less': 'less',
    'html': 'html', 'htm': 'html', 'xhtml': 'html',
    'jinja': 'html', 'jinja2': 'html', 'django': 'html', 'twig': 'html',
    # C-family
    'c': 'c', 'cpp': 'cpp', 'cc': 'cpp', 'cxx': 'cpp', 'c++': 'cpp',
    'h': 'c', 'hpp': 'cpp', 'hxx': 'cpp', 'hh': 'cpp',
    'm': 'objc', 'mm': 'objc',
    'cs': 'cs',                          # C#
    # JVM
    'java': 'java', 'kt': 'kotlin', 'kts': 'kotlin', 'scala': 'scala',
    'groovy': 'groovy',
    # Systèmes
    'go': 'go', 'rs': 'rust', 'swift': 'swift', 'm': 'objc',
    # Scripting
    'rb': 'ruby', 'erb': 'html',
    'sh': 'sh', 'bash': 'sh', 'zsh': 'sh', 'fish': 'fish', 'ksh': 'sh',
    'pl': 'perl', 'pm': 'perl',
    'lua': 'lua', 'tcl': 'tcl',
    'php': 'php', 'phtml': 'php',
    # Données / Config
    'sql': 'sql', 'mysql': 'sql', 'pgsql': 'sql', 'sqlite': 'sql',
    'json': 'json', 'jsonc': 'json', 'json5': 'json',
    'xml': 'xml', 'xsl': 'xml', 'xslt': 'xml', 'svg': 'xml',
    'yaml': 'yaml', 'yml': 'yaml',
    'toml': 'toml',
    'ini': 'ini', 'cfg': 'ini', 'conf': 'ini', 'properties': 'ini',
    # Divers
    'md': 'markdown', 'markdown': 'markdown',
    'rst': 'rst', 'tex': 'tex', 'bib': 'tex',
    'dockerfile': 'dockerfile',
    'diff': 'diff', 'patch': 'diff',
    'vim': 'vim', 'vimrc': 'vim',
    'asm': 'asm', 's': 'asm',
    'vhdl': 'vhdl', 'verilog': 'verilog',
    'proto': 'proto', 'protobuf': 'proto',
    'graphql': 'graphql', 'gql': 'graphql',
    # Texte brut
    'txt': 'text', 'log': 'text',
}


def get_gtksource_lang_id(file_ext: str) -> str:
    """
    Retourne l'ID de langage GtkSource pour une extension donnée.
    Garantit un ID non-vide : retombe sur 'text' si inconnu.
    """
    if not file_ext:
        return 'text'
    ext = file_ext.lstrip('.').lower()
    return GTKSOURCE_LANG_MAP.get(ext, 'text')


# ── Résolution robuste langage / thème (partagée par tous les éditeurs) ──
# Alias à essayer si l'ID direct ne donne rien (variations de nommage selon
# les installations de GtkSourceView : casse différente, ID historique, etc.)
_LANG_ID_ALIASES = {
    "javascript": ["javascript", "js", "JavaScript", "jscript"],
    "js":         ["javascript", "js", "JavaScript", "jscript"],
    "jsx":        ["jsx", "javascript", "js", "JavaScript"],
    "typescript": ["typescript", "ts", "TypeScript", "javascript", "js"],
    "ts":         ["typescript", "ts", "TypeScript", "javascript", "js"],
    "tsx":        ["tsx", "typescript", "javascript", "js"],
    "html":       ["html", "HTML", "html5"],
    "css":        ["css", "CSS"],
    "scss":       ["scss", "SCSS", "css"],
    "sass":       ["sass", "SASS"],
    "less":       ["less", "LESS", "css"],
    "python":     ["python3", "python", "Python", "py"],
    "py":         ["python3", "python", "Python", "py"],
    "ruby":       ["ruby", "Ruby", "rb"],
    "rb":         ["ruby", "Ruby"],
    "php":        ["php", "PHP"],
    "perl":       ["perl", "Perl", "pl"],
    "lua":        ["lua", "Lua"],
    "sh":         ["sh", "bash", "shell", "Bash", "Shell-script"],
    "bash":       ["sh", "bash", "shell", "Bash", "Shell-script"],
    "fish":       ["fish", "Fish"],
    "c":          ["c", "C"],
    "cpp":        ["cpp", "C++", "c++", "c"],
    "objc":       ["objc", "objective-c", "objective_c"],
    "cs":         ["cs", "c-sharp", "C#"],
    "java":       ["java", "Java"],
    "kotlin":     ["kotlin", "Kotlin"],
    "scala":      ["scala", "Scala"],
    "groovy":     ["groovy", "Groovy"],
    "go":         ["go", "Go"],
    "rust":       ["rust", "Rust"],
    "swift":      ["swift", "Swift"],
    "sql":        ["sql", "SQL"],
    "json":       ["json", "JSON"],
    "xml":        ["xml", "XML"],
    "yaml":       ["yaml", "YAML", "yml"],
    "toml":       ["toml", "TOML"],
    "markdown":   ["markdown", "Markdown", "md"],
    "ini":        ["ini", "INI"],
    "dockerfile": ["dockerfile", "Dockerfile"],
    "rst":        ["rst", "RST", "rest"],
    "diff":       ["diff", "Diff"],
    "makefile":   ["makefile", "Makefile", "make"],
}

# Dernier recours si même les alias échouent (installation très minimale)
_LANG_ID_FALLBACKS = ("javascript", "jscript", "java", "typescript", "python3", "python")

# Thèmes sombres à essayer dans l'ordre, du plus complet au plus basique
_DARK_SCHEME_CANDIDATES = (
    "gy-dark", "Adwaita-dark", "classic-dark", "cobalt", "oblivion",
    "kate", "solarized-dark", "tango", "classic",
)


def gtksource_lang_id_aliases(lang_id: str) -> list:
    """Retourne la liste des alias à essayer pour un ID de langage GtkSource
    donné (casse différente, ID historique...), afin de rester robuste face
    aux variations entre installations de GtkSourceView."""
    if not lang_id:
        return []
    return _LANG_ID_ALIASES.get(lang_id, [lang_id, lang_id.capitalize(), lang_id.upper()])


def resolve_gtksource_language(lang_id: str):
    """Résout un objet GtkSource.Language de façon robuste : essaie l'ID
    direct puis ses alias, puis une liste générique de secours. Retourne
    None si rien ne correspond (le buffer reste alors en texte brut).
    Cette fonction est partagée par tous les éditeurs (mode blocs ET mode
    mono) pour garantir un comportement de coloration identique partout.
    """
    lang_mgr = GtkSource.LanguageManager.get_default()
    for candidate in gtksource_lang_id_aliases(lang_id):
        language = lang_mgr.get_language(candidate)
        if language is not None:
            return language
    for name in _LANG_ID_FALLBACKS:
        language = lang_mgr.get_language(name)
        if language is not None:
            return language
    return None


def pick_gtksource_dark_scheme():
    """Retourne le premier schéma de couleurs sombre disponible parmi une
    liste de candidats connus, pour garantir une coloration correcte même
    sur des installations GtkSourceView minimales n'ayant pas 'Adwaita-dark'.
    """
    from .styles_unifie import enregistrer_schema_gtksource, nom_schema
    enregistrer_schema_gtksource()
    scheme_mgr = GtkSource.StyleSchemeManager.get_default()
    for name in (nom_schema(),) + _DARK_SCHEME_CANDIDATES:   # schéma du thème courant (gy-dark / gy-light) d'abord
        scheme = scheme_mgr.get_scheme(name)
        if scheme is not None:
            return scheme
    return None


def get_gtksource_lang_id_for_filename(filename: str) -> str:
    """
    Résout l'ID de langage GtkSource à partir d'un nom de fichier complet.
    Gère les fichiers sans extension comme Dockerfile, Makefile, .bashrc, etc.
    """
    if not filename:
        return 'text'
    p = Path(filename)
    name_lower = p.name.lower()
    # Fichiers spéciaux (sans extension)
    special = {
        'dockerfile': 'dockerfile',
        'containerfile': 'dockerfile',
        'makefile': 'sh',
        'gnumakefile': 'sh',
        'rakefile': 'ruby',
        'gemfile': 'ruby',
        'cmakelists.txt': 'cmake',
        'vagrantfile': 'ruby',
        '.bashrc': 'sh', '.bash_profile': 'sh', '.profile': 'sh',
        '.zshrc': 'sh', '.zshenv': 'sh',
        '.vimrc': 'vim', '.gvimrc': 'vim',
    }
    if name_lower in special:
        return special[name_lower]
    if name_lower.startswith('.'):
        special_hidden = {'.bashrc': 'sh', '.zshrc': 'sh', '.vimrc': 'vim',
                          '.profile': 'sh', '.bash_profile': 'sh'}
        if name_lower in special_hidden:
            return special_hidden[name_lower]
    return get_gtksource_lang_id(p.suffix)


# ═══════════════════════════════════════════════════════════════════════
