"""Moteur syntaxique C / C++ — Tree-sitter (grammaires C et C++ officielles), via ctypes.
==========================================================================
Aucune dépendance Python : utilise libtree-sitter + libtree-sitter-c / libtree-sitter-cpp installées par dnf
(`dnf install tree-sitter-cli libtree-sitter-c libtree-sitter-cpp`) ou, à défaut, les grammaires de
helix-parsers ; chargées par le socle partagé ts_core.py (même chargeur pour tous les langages). Tree-sitter fait le
parsing ; le texte de chaque élément est TOUJOURS relu dans le buffer original par offsets
d'octets (jamais reconstruit). Consommé par native_module_analyzer (NativeFunctionSchema /
NativeFileSchema existants). `scan(code, lang)` (lang : "c" par défaut, ou "cpp") -> liste de dict, ou None si Tree-sitter est
indisponible (l'appelant garde alors son repli regex).

Enregistrement : kind (function | prototype | include | macro | struct | union | enum | typedef |
variable | error | unknown ; C++ : + class | namespace), name, start/end_byte, start/end_line (0-indexé, fin incluse),
start/end_column, text (source exacte), syntax_error ; + return_type/storage/qualifiers/parameters/
params_raw/declaration_text/calls pour les fonctions, system pour les includes, members pour
struct/union/enum/class. Un appel est syntaxique (nom appelé), jamais une résolution de symbole.
C++ uniquement : name = dernier identifiant (`Foo::bar` -> `bar`, `~Foo`, `operator+`), + qualifier (`Foo`), owner (classe
englobante), namespace (`a::b`), template (le texte et les lignes incluent alors `template<...>`), bases (classes), default
(valeur par défaut d'un paramètre). Méthodes en ligne dans un corps de classe, prototypes de classe, constructeurs,
destructeurs, opérateurs, `= default`/`= delete` (prototype) sont reconnus.
"""
from __future__ import annotations
from ..ts_core import parse


def _t(raw, n):
    return raw[n.start_byte:n.end_byte].decode("utf-8", "replace")


def _rec(raw, n, kind, name, **kw):
    a, b = n.start_point, n.end_point
    return dict(kind=kind, name=name, start_byte=n.start_byte, end_byte=n.end_byte, start_line=a.row, start_column=a.column,
                end_line=b.row - (b.column == 0 and b.row > a.row), end_column=b.column, text=_t(raw, n), syntax_error=n.has_error, **kw)


def _ident(d):
    """Identifiant de base d'un déclarateur (pointeurs, tableaux, parenthèses, pointeurs de fonction)."""
    while d is not None and d.type not in ("identifier", "field_identifier", "type_identifier"):
        d = d.field("declarator") or next(iter(d.kids), None)
    return d


def _param(raw, k):
    """Paramètre : texte exact, type = texte du paramètre privé de son nom (« int (*)(int) », « char ** ») et de sa valeur par défaut, nom, default."""
    nm = _ident(k.field("declarator")) if k.type in ("parameter_declaration", "optional_parameter_declaration") else None
    dv = k.field("default_value")  # C++ : `int x = 5`
    end = dv.start_byte if dv is not None else k.end_byte
    ty = raw[k.start_byte:nm.start_byte] + raw[nm.end_byte:end] if nm else raw[k.start_byte:end]
    return {"text": " ".join(_t(raw, k).split()), "type": " ".join(ty.decode("utf-8", "replace").split()).rstrip("= "),
            "name": _t(raw, nm) if nm else "", "default": _t(raw, dv) if dv is not None else ""}


def _callee(f):
    """Nom appelé : dernier identifiant d'un `A::b` ou d'un `f<T>` (C++)."""
    while f is not None and f.type in ("qualified_identifier", "template_function", "template_method"):
        f = f.field("name")
    return f


def _calls(raw, body):
    """Noms appelés (syntaxiques) dans un corps de fonction (C++ : + `new T(...)`), ordre d'apparition, sans doublon."""
    acc, st = [], [body]
    while st:
        x = st.pop()
        f = x.field("function") if x.type == "call_expression" else x.field("type") if x.type == "new_expression" else None
        f = _callee(f.field("field") if f is not None and f.type == "field_expression" else f)
        if f is not None and f.type in ("identifier", "field_identifier", "type_identifier"):
            acc.append(_t(raw, f))
        st.extend(reversed(x.kids))
    return list(dict.fromkeys(acc))


_SPEC = ("virtual", "explicit", "constexpr", "consteval", "inline", "static", "extern", "friend")  # C++ : spécificateurs de tête de déclaration
_NAMES = ("identifier", "field_identifier", "qualified_identifier", "destructor_name", "operator_name", "operator_cast", "template_function")


def _fn(raw, n, out, cx=None, outer=None):
    """Définition (function_definition) ou prototype (declaration ; C++ : field_declaration d'une classe) de fonction ;
    False si le déclarateur n'en est pas un. `outer` : template_declaration englobante (C++), dont le texte/les lignes sont repris."""
    d = n.field("declarator")
    while d is not None and d.type in ("pointer_declarator", "reference_declarator"):  # C++ : T& f()
        d = d.field("declarator") or next(iter(d.kids), None)
    nm = d.field("declarator") if d is not None and d.type == "function_declarator" else None
    if nm is None or nm.type not in (_NAMES if cx is not None else ("identifier",)):
        return False
    qual, base = [], nm
    while base is not None and base.type == "qualified_identifier":  # C++ : ns::Classe::methode
        qual += [_t(raw, base.field("scope"))] if base.field("scope") is not None else []
        base = base.field("name")
    base = _callee(base) or nm
    ps, body = d.field("parameters"), n.field("body")
    if body is not None and body.type in ("default_method_clause", "delete_method_clause"):  # `= default` / `= delete` : pas de corps
        body = None
    store = [_t(raw, k) for k in n.kids if k.type == "storage_class_specifier"]
    head = raw[n.start_byte:nm.start_byte].decode("utf-8", "replace").split()
    if cx is not None:
        store += [w for w in head if w in _SPEC and w not in store]
    top = outer or n
    out.append(_rec(
        raw, top, "function" if body is not None else "prototype", _t(raw, base),
        return_type=" ".join(w for w in head if w not in store), storage=store,
        qualifiers=[_t(raw, k) for k in n.kids if k.type == "type_qualifier"],
        parameters=[_param(raw, k) for k in ps.kids] if ps is not None else [],
        params_raw=" ".join(_t(raw, ps)[1:-1].split()) if ps is not None else "",
        declaration_text=raw[top.start_byte:(body.start_byte if body is not None else top.end_byte)].decode("utf-8", "replace"),
        calls=_calls(raw, body) if body is not None else [],
        **({"qualifier": "::".join(qual), "owner": cx["owner"], "namespace": cx["ns"], "template": outer is not None} if cx is not None else {})))
    return True


def _walk(raw, n, out, alias="", cx=None, outer=None):
    t = n.type
    if cx is not None and t == "template_declaration":  # C++ : la déclaration gabarit est enregistrée avec son `template<...>`
        for k in n.kids:
            if k.type != "template_parameter_list":
                _walk(raw, k, out, alias, cx, n)
        return
    if cx is not None and t == "namespace_definition":
        nm, body = n.field("name"), n.field("body")
        name = _t(raw, nm) if nm is not None else ""
        out.append(_rec(raw, n, "namespace", name, namespace=cx["ns"]))
        for k in body.kids if body is not None else []:
            _walk(raw, k, out, alias, {**cx, "ns": f"{cx['ns']}::{name}" if cx["ns"] and name else name or cx["ns"]})
        return
    if t in (("function_definition", "declaration", "field_declaration") if cx is not None else ("function_definition", "declaration")) and _fn(raw, n, out, cx, outer):
        return
    if t == "function_definition":  # déclarateur non standard : conservé tel quel, jamais deviné
        out.append(_rec(raw, outer or n, "unknown", ""))
        return
    nm = n.field("name") if t in ("preproc_def", "preproc_function_def", "struct_specifier", "union_specifier", "enum_specifier", "class_specifier") else None
    if t == "preproc_include":
        p = n.field("path")
        out.append(_rec(raw, n, "include", _t(raw, p).strip('<>"') if p is not None else "", system=p is not None and p.type == "system_lib_string"))
    elif t in ("preproc_def", "preproc_function_def"):
        out.append(_rec(raw, n, "macro", _t(raw, nm) if nm is not None else ""))
    elif t in ("struct_specifier", "union_specifier", "enum_specifier", "class_specifier") and n.field("body") is not None:
        name = _t(raw, nm) if nm is not None else alias  # anonyme : nom du typedef englobant
        out.append(_rec(raw, outer or n, t.split("_")[0], name,
                        members=[_t(raw, k) for k in n.field("body").kids if k.type in ("field_declaration", "enumerator")],
                        **({"owner": cx["owner"], "namespace": cx["ns"], "template": outer is not None,
                            "bases": next((_t(raw, k).lstrip(": ").strip() for k in n.kids if k.type == "base_class_clause"), "")} if cx is not None else {})))
        if cx is not None and t != "enum_specifier":  # C++ : méthodes en ligne et prototypes du corps de classe
            for k in n.field("body").kids:
                _walk(raw, k, out, alias, {**cx, "owner": name or cx["owner"]})
        return
    elif t == "type_definition":
        ident = _ident(n.field("declarator"))
        alias = _t(raw, ident) if ident is not None else ""
        out.append(_rec(raw, n, "typedef", alias))
    elif t == "alias_declaration":  # C++ : using Nom = type;
        nm = n.field("name")
        out.append(_rec(raw, outer or n, "typedef", _t(raw, nm) if nm is not None else ""))
    elif t == "declaration" and (ident := _ident(n.field("declarator"))) is not None:
        out.append(_rec(raw, n, "variable", _t(raw, ident)))
    elif t == "ERROR":
        out.append(_rec(raw, n, "error", ""))
    for k in [n.field("type")] if t in ("declaration", "type_definition") else n.kids:  # une declaration : seul son type peut contenir une struct/enum
        if k is not None:
            _walk(raw, k, out, alias, cx)


def scan(code: str, lang: str = "c"):
    """Enregistrements de tout le fichier (voir en-tête), ou None si Tree-sitter est indisponible. lang : "c" ou "cpp"."""
    raw, out = code.encode("utf-8"), []
    with parse(lang, raw) as root:
        if root is None:
            return None
        _walk(raw, root, out, cx={"ns": "", "owner": ""} if lang == "cpp" else None)
    return out
