"""block_fiche — analyse d'UN bloc de l'éditeur (pure : sans GTK, sans exécuter le code analysé).

Pour un bloc du parseur (dict : type, name, hierarchical_id, code, start, end…), répond à : « qu'est-ce que c'est ? », « où est-il ? », « quelle est sa
signature, ses paramètres, ce qu'il appelle ? », « quelle est sa complexité ? ». Le résultat est un simple dict de CODES et de valeurs brutes ; l'interface
(widgets/block_fiche_dialog.py) les traduit via l'i18n — aucun texte affiché à l'utilisateur ne vit ici."""
from __future__ import annotations
import ast
import re
import textwrap
from collections import Counter

from .fiche_fichier import _LANG, _JS_NU, _JS_BR, _SH_NU, _SH_BR, _brace_depth, _sh_depth

_COMMENT_PREFIX = {"python": ("#",), "shell": ("#",), "data": ("#", ";"), "javascript": ("//", "/*", "*", "*/"), "css": ("/*", "*", "*/"),
                   "html": ("<!--", "{#"), "other": ("//", "#", "/*", "*")}
_BRANCH = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith, ast.ExceptHandler, ast.BoolOp, ast.IfExp, ast.comprehension)
_NEST = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)
_MAX_CALLS = 60
_C_EXT = {"c", "cpp", "cc", "cxx", "h", "hpp", "hxx"}
_KW = frozenset("if for while switch return function catch sizeof typeof else do case new delete throw await yield void in of until elif then "
                "fi done esac select time exit local export declare readonly echo".split())
# Signatures par famille de langage : chaque motif nomme ses groupes (ident, params, async, base, ret) — une seule table, pas un analyseur par langage.
_DEF = {"javascript": [("class", re.compile(r"^\s*(?:export\s+)?(?:default\s+)?class\s+(?P<ident>[\w$]+)(?:\s+extends\s+(?P<base>[\w$.]+))?")),
                       ("function", re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?P<async>async\s+)?function\s*\*?\s*(?P<ident>[\w$]+)\s*\((?P<params>[^)]*)\)")),
                       ("function", re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+(?P<ident>[\w$]+)\s*=\s*(?P<async>async\s+)?(?:function\s*\*?\s*)?\((?P<params>[^)]*)\)\s*(?:=>|\{)")),
                       ("function", re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+(?P<ident>[\w$]+)\s*=\s*(?P<async>async\s+)?(?P<params>[\w$]+)\s*=>"))],
        "c": [("class", re.compile(r"^\s*(?:class|struct)\s+(?P<ident>\w+)(?:\s*:\s*(?:public\s+|private\s+|protected\s+)?(?P<base>[\w:]+))?\s*(?:\{|$)")),
              ("function", re.compile(r"^\s*(?P<ret>(?:[\w:<>,]+[\s*&]+)+?)(?P<ident>[~\w:]+)\s*\((?P<params>[^)]*)\)\s*(?:const\s*)?(?:\{|$)"))],
        "shell": [("function", re.compile(r"^\s*(?:function\s+(?P<ident>[\w.:-]+)\s*(?:\(\s*\))?|(?P<ident2>[\w.:-]+)\s*\(\s*\))\s*\{?"))]}
_METHOD = re.compile(r"^\s+(?:static\s+)?(?:async\s+)?(?:get\s+|set\s+)?(?P<ident>[#\w$]+)\s*\([^)]*\)\s*(?:const\s*)?\{")
_CALL = re.compile(r"(?<![\w$.])([A-Za-z_$][\w$]*(?:\s*\.\s*[A-Za-z_$#][\w$]*)*)\s*\(")
_IMPORT = {"javascript": re.compile(r"^\s*import\b.*|^.*\brequire\(.*"), "c": re.compile(r"^\s*#\s*(?:include|import)\b.*"), "shell": re.compile(r"^\s*(?:source|\.)\s+\S.*")}
_SH_SEG = re.compile(r"\|\||&&|[|;&]")


def _unparse(node) -> str:
    try:
        return ast.unparse(node)
    except Exception:
        return ""


def _params(args: ast.arguments) -> list:
    """Paramètres d'une fonction : [{name, kind (positional|varargs|kwonly|kwargs), ann, default}] dans l'ordre de la signature."""
    out = []
    pos = list(args.posonlyargs) + list(args.args)
    defaults = [None] * (len(pos) - len(args.defaults)) + list(args.defaults)
    for a, d in zip(pos, defaults):
        out.append({"name": a.arg, "kind": "positional", "ann": _unparse(a.annotation) if a.annotation else "", "default": _unparse(d) if d is not None else ""})
    if args.vararg:
        out.append({"name": args.vararg.arg, "kind": "varargs", "ann": _unparse(args.vararg.annotation) if args.vararg.annotation else "", "default": ""})
    for a, d in zip(args.kwonlyargs, args.kw_defaults):
        out.append({"name": a.arg, "kind": "kwonly", "ann": _unparse(a.annotation) if a.annotation else "", "default": _unparse(d) if d is not None else ""})
    if args.kwarg:
        out.append({"name": args.kwarg.arg, "kind": "kwargs", "ann": _unparse(args.kwarg.annotation) if args.kwarg.annotation else "", "default": ""})
    return out


def _depth(node, d=0) -> int:
    best = d
    for child in ast.iter_child_nodes(node):
        best = max(best, _depth(child, d + 1) if isinstance(child, _NEST) else _depth(child, d))
    return best


def _call_name(func) -> str:
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return _unparse(func)[:60]
    return ""


def _python(code: str, start: int) -> dict | None:
    """Analyse Python d'un bloc ; None si le code n'est pas analysable (bloc incomplet)."""
    try:
        tree = ast.parse(textwrap.dedent(code))
    except SyntaxError:
        return None
    node = next((n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))), None)
    if node is None:
        imports = [_unparse(n) for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
        return {"kind": "module", "imports": imports}
    doc = ast.get_docstring(node) or ""
    calls = Counter(n for n in (_call_name(c.func) for c in ast.walk(node) if isinstance(c, ast.Call)) if n)
    inner = [n for n in ast.walk(node) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n is not node]
    res = {"kind": "class" if isinstance(node, ast.ClassDef) else "function", "ident": node.name, "line": start + node.lineno,
           "decorators": [_unparse(d) for d in node.decorator_list], "doc_first": doc.strip().split("\n")[0] if doc else "", "doc_lines": len(doc.split("\n")) if doc else 0,
           "calls": sorted(calls.items())[:_MAX_CALLS], "n_calls": len(calls), "branches": sum(isinstance(n, _BRANCH) for n in ast.walk(node)),
           "depth": _depth(node), "returns_n": sum(isinstance(n, ast.Return) for n in ast.walk(node)), "nested": len(inner)}
    if isinstance(node, ast.ClassDef):
        res["bases"] = [_unparse(b) for b in node.bases]
        res["methods"] = [{"name": m.name, "line": start + m.lineno, "async": isinstance(m, ast.AsyncFunctionDef)}
                          for m in node.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
    else:
        res["async"] = isinstance(node, ast.AsyncFunctionDef)
        res["params"] = _params(node.args)
        res["returns"] = _unparse(node.returns) if node.returns else ""
    return res


def _split_params(text: str) -> list:
    """Découpe une liste de paramètres sur les virgules de premier niveau (ignore celles des (), [], {}, <>)."""
    out, depth, cur = [], 0, ""
    for ch in text:
        depth += ch in "([{<" and 1 or (ch in ")]}>" and -1 or 0)
        if ch == "," and depth <= 0:
            out.append(cur); cur = ""
        else:
            cur += ch
    return [x.strip() for x in out + [cur] if x.strip()]


def _param(raw: str, fam: str) -> dict:
    """Un paramètre JS/C : nom, annotation (type C ou « : T » TypeScript), valeur par défaut, nature."""
    head, _, default = raw.partition("=")
    head = head.strip()
    kind = "positional"
    if head.startswith("..."):
        kind, head = "varargs", head[3:]
    if fam == "c":
        m = re.match(r"^(.*?)([A-Za-z_]\w*)\s*(\[[^\]]*\])?$", head)
        ann, name = (m.group(1).strip(), m.group(2)) if m else ("", head)
        return {"name": name, "kind": "varargs" if head == "..." else kind, "ann": ann, "default": default.strip()}
    name, _, ann = head.partition(":")
    return {"name": name.strip().rstrip("?"), "kind": kind, "ann": ann.strip(), "default": default.strip()}


def _lead_doc(lines: list, fam: str) -> tuple:
    """Commentaire de tête du bloc (JSDoc, // ou #) : (première ligne utile, nombre de lignes)."""
    pre = ("#",) if fam == "shell" else ("/*", "*", "//")
    doc = []
    for ln in lines:
        s = ln.strip()
        if not s:
            if doc: break
            continue
        if not s.startswith(pre):
            break
        doc.append(s.lstrip("/*#! ").rstrip("*/ ").strip())
    doc = [d for d in doc if d]
    return (doc[0] if doc else ""), len(doc)


def _generic_code(code: str, fam: str, start: int) -> dict | None:
    """Analyse JS / C-C++ / shell d'un bloc, au MÊME schéma que _python (le dialogue n'a qu'un seul rendu) ; None si rien de reconnaissable."""
    lines = textwrap.dedent(code).split("\n")
    imports = [ln.strip() for ln in lines if _IMPORT[fam].match(ln)]
    found = None
    for i, ln in enumerate(lines):
        for kind, rx in _DEF[fam]:
            m = rx.match(ln)
            ident = m and (m.groupdict().get("ident") or m.groupdict().get("ident2"))
            if ident and ident.split(":")[-1] not in _KW and not ln.lstrip().startswith(("return", "else")):
                found = (i, kind, m, ident)
                break
        if found:
            break
    if not found:
        return {"kind": "module", "imports": imports} if imports else None
    i, kind, m, ident = found
    g = m.groupdict()
    clean = (_SH_NU if fam == "shell" else _JS_NU).sub('""', "\n".join(lines[i:]))
    if fam == "shell":
        segs = (_SH_SEG.split(ln) for ln in clean.split("\n"))
        cmds = (sg.strip().split(None, 1)[0] for ls in segs for sg in ls if sg.strip())
        calls = Counter(c for c in cmds if c not in _KW and c[0] not in "${}()=" and "=" not in c and c.split("(")[0] != ident)
        n_pos = max((int(n) for n in re.findall(r"\$\{?([1-9])", clean)), default=0)
        params = [{"name": f"${n}", "kind": "positional", "ann": "", "default": ""} for n in range(1, n_pos + 1)]
        branches = len(_SH_BR.findall(clean))
        depth = _sh_depth(clean)
        nested = 0
    else:
        calls = Counter(re.sub(r"\s+", "", c) for c in _CALL.findall(clean))
        calls = Counter({k: v for k, v in calls.items() if k.split(".")[-1] not in _KW})
        calls[ident] -= 1
        params = [_param(x, fam) for x in _split_params(g.get("params") or "")]
        branches = len(_JS_BR.findall(clean))
        depth = max(0, _brace_depth(clean) - (2 if kind == "class" else 1))
        nested = max(0, len(re.findall(r"\bfunction\b|=>", clean)) - (kind == "function" and 1 or 0)) if fam == "javascript" else 0
    doc_first, doc_lines = _lead_doc(lines, fam)
    res = {"kind": kind, "ident": ident.split("::")[-1] if fam == "c" else ident, "line": start + i + 1, "decorators": [], "doc_first": doc_first, "doc_lines": doc_lines,
           "calls": sorted((k, v) for k, v in calls.items() if v > 0)[:_MAX_CALLS], "n_calls": sum(1 for v in calls.values() if v > 0), "branches": branches,
           "depth": depth, "returns_n": len(re.findall(r"\b(?:return|exit)\b", clean)), "nested": nested}
    if kind == "class":
        res["bases"] = [g["base"]] if g.get("base") else []
        res["methods"] = [{"name": mm.group("ident"), "line": start + j + 1, "async": "async" in ln.split("(")[0]}
                          for j, ln in enumerate(lines) if j > i and (mm := _METHOD.match(ln)) and mm.group("ident") not in _KW]
        own = Counter(x["name"] for x in res["methods"])   # une déclaration de méthode « run() { » n'est pas un appel
        left = [(k, v - own[k]) for k, v in res["calls"] if v - own[k] > 0]
        res["calls"], res["n_calls"] = left, len(left)
    else:
        res["async"] = bool(g.get("async"))
        res["params"] = params
        res["returns"] = " ".join((g.get("ret") or "").split()).replace(" *", "*") if fam == "c" else ""
    return res


def _css(code: str) -> dict:
    """Bloc CSS : sélecteurs, propriétés, variables définies/utilisées, couleurs, règles @, ressources url()."""
    clean = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
    decl = re.findall(r"([\w-]+)\s*:\s*([^;{}]+?)\s*(?:;|(?=\}))", clean)
    top = lambda seq, n=40: sorted(Counter(seq).items(), key=lambda kv: (-kv[1], kv[0]))[:n]
    return {"selectors": [re.sub(r"\s+", " ", x.strip()) for x in re.findall(r"([^{};]+)\{", clean) if not x.strip().startswith("@")][:_MAX_CALLS],
            "n_rules": clean.count("{"), "n_decl": len(decl), "props": top(n for n, v in decl if not n.startswith("--")),
            "vars_def": sorted({n for n, v in decl if n.startswith("--")}), "vars_used": top(re.findall(r"var\(\s*(--[\w-]+)", clean)),
            "colors": top(c.lower() for c in re.findall(r"#[0-9a-fA-F]{3,8}\b|(?:rgba?|hsla?)\([^)]*\)", clean)), "at_rules": top(re.findall(r"@[\w-]+", clean)),
            "urls": sorted(set(re.findall(r"url\(\s*[\"']?([^\"')]+)", clean)))[:_MAX_CALLS], "important": len(re.findall(r"!\s*important", clean))}


def _markup(code: str) -> dict:
    """Bloc HTML / gabarit Django : balises, id, classes, liens, balises {% %} et variables {{ }}."""
    top = lambda seq, n=40: sorted(Counter(seq).items(), key=lambda kv: (-kv[1], kv[0]))[:n]
    q = r"""\s*=\s*["']([^"']+)"""
    return {"tags": top(x.lower() for x in re.findall(r"<([A-Za-z][\w-]*)", code)), "ids": sorted(set(re.findall(r"\bid" + q, code)))[:_MAX_CALLS],
            "classes": top(c for v in re.findall(r"\bclass" + q, code) for c in v.split() if "{" not in c and "%" not in c),
            "links": sorted(set(re.findall(r"\b(?:src|href|action)" + q, code)))[:_MAX_CALLS],
            "dj_tags": top(x for x in re.findall(r"\{%-?\s*(\w+)", code) if not x.startswith("end")), "dj_vars": top(re.findall(r"\{\{\s*([\w.]+)", code))}


def _family(btype: str, lang: str, ext: str) -> str:
    """Famille d'analyse d'un bloc : le TYPE du bloc l'emporte sur l'extension (un <style> d'un .html est du CSS)."""
    if btype.endswith(("_open", "_close")) or btype.startswith(("html_tag", "template", "django", "text")):
        return "markup"
    if btype.startswith(("style", "css")):
        return "css"
    if btype.startswith("script"):
        return "javascript"
    if ext.lower().lstrip(".") in _C_EXT or btype == "c_block":
        return "c"
    return {"html": "markup"}.get(lang, lang)


def analyser(block: dict, file_ext: str = "") -> dict:
    """Fiche d'un bloc : identité, position, volumétrie, et — pour du Python — signature, paramètres, appels, complexité (voir _python)."""
    code = block.get("code") or ""
    lang = _LANG.get("." + (file_ext or "").lower().lstrip("."), "other")
    lines = code.split("\n")
    prefixes = _COMMENT_PREFIX.get(lang, _COMMENT_PREFIX["other"])
    start = block.get("start") if isinstance(block.get("start"), int) else None
    end = block.get("end") if isinstance(block.get("end"), int) else None
    first = next((ln.strip() for ln in lines if ln.strip()), "")
    res = {"type": block.get("type", "other"), "name": block.get("name", ""), "hid": block.get("hierarchical_id", ""), "lang": lang,
           "first_line": first[:200], "n_lines": len([ln for ln in lines if ln != ""]) if code else 0, "n_chars": len(code),
           "n_blank": sum(1 for ln in lines if not ln.strip()), "n_comments": sum(1 for ln in lines if ln.strip().startswith(prefixes)),
           "from": None if start is None else start + 1, "to": None if end is None else end + 1, "py": None}
    fam = _family(str(block.get("type", "")), lang, file_ext or "")
    res["family"] = fam
    if fam == "css":
        res["css"] = _css(code)
    elif fam == "markup":
        res["markup"] = _markup(code)
    elif fam in _DEF:   # JS, C/C++, shell : même schéma que Python (clé « py » = analyse du code, quel que soit le langage)
        res["py"] = _generic_code(code, fam, start if start is not None else 0)
    elif fam == "python" or (block.get("type") in ("function", "class", "class_part", "import") and lang == "other"):
        res["py"] = _python(code, start if start is not None else 0)
        res["py_failed"] = res["py"] is None and bool(code.strip())
    return res
