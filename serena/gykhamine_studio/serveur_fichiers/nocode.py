"""No code d'un bloc depuis la page : registre et moteurs de Serena, sans GTK. Sans état : le code entre, le code sort."""
from __future__ import annotations
try:
    from ..i18n import tf
except ImportError:
    from i18n import tf

import ast
import re
from pathlib import Path

from .edition import _serena
from .nocode_py import Source

# menu Python : les genres du bureau (logic_editor_widget._FACTORY), chacun créé par sa fabrique de logic_ir
_PY = tuple("if for while try match def async_def class with async_with assign ann_assign aug_assign return raise assert delete global nonlocal yield yield_from break_stmt continue_stmt pass_stmt leaf".split())
_FABRIQUES = {"class": "new_nested_class", "break_stmt": "new_break", "continue_stmt": "new_continue"}
_AJOUTS = {"py": _PY, "js": ("leaf", "if", "for", "while", "try"),
           "c": ("leaf", "if", "for", "while", "switch", "try"), "sh": ("leaf", "if", "for", "while", "case"),
           "css": ("leaf",), "import": ("leaf",), "html": ("leaf", "element", "var", "django_tag", "comment")}


def _descripteur(genre: str, nom: str):
    reg = _serena("widgets.nocode.registry")
    ctx = _serena("widgets.nocode.context").NoCodeBlockContext(
        block_type=genre, file_ext=Path(nom).suffix.lstrip("."), code="")
    d = reg.nocode_registry.resolve(ctx)
    ext = ctx.file_ext.lower()
    if genre == "class" and ext in ("py", "pyw"):      # la classe est un nœud Python comme un autre
        return reg.NoCodeEditorDescriptor(family="py", split_kind="py_toplevel", indent="")
    if genre.startswith(("html", "django")) and ext in reg._TEMPLATE_EXTS:
        return reg.NoCodeEditorDescriptor(family="html")
    if d and d.family == "import":
        return d
    return d if d and d.kind == "body" and d.family in _AJOUTS else None


def disponible(genre: str, nom: str) -> bool:
    try:
        return _descripteur(genre, nom) is not None
    except (ImportError, ValueError):      # moteurs non chargeables : le découpage en blocs reste
        return False


def _decouper(d, code: str):
    ir = _serena({"py": "logic_ir", "js": "js_ir", "c": "native_ir", "sh": "shell_ir", "css": "css_ir"}[d.family])
    reg = _serena("widgets.nocode.registry")
    if d.split_kind == "toplevel_raw":
        return ir, ("", ir.parse_block(code), "", d.indent)
    if d.split_kind == "braces":
        return ir, reg._split_function_block_braces(code, ir, d.indent)
    return ir, d.split(code)


def _ouvrir(d, code: str):
    """(nœuds, rendu des nœuds en code, fabrique d'un nouveau nœud) ; None si le bloc ne se découpe pas."""
    fin = code[len(code.rstrip()):]
    if d.family == "import":
        ir = _serena("widgets.nocode.registry")
        noeuds = [ir.ImportListNode(lines=[x]) for x in code.splitlines()]
        for n in noeuds:
            n.kind, n.header, n.text, n.children, n.branches = "leaf", "", n.lines[0], [], {}
        return noeuds, lambda ns: "".join(n.text + "\n" for n in ns), lambda g: _Ligne()
    if d.family == "html":
        ir = _serena("html_ir")
        fabrique = {"leaf": ir.new_text_node, "var": ir.new_var_node, "comment": ir.new_comment_node,
                    "django_tag": ir.new_django_tag_node,
                    "element": lambda: ir.ContentNode(kind="element", tag="div")}
        return ir.parse_content(code), lambda ns: ir.render_content(ns).rstrip() + fin, lambda g: fabrique[g]()
    ir, parties = _decouper(d, code)
    if not parties:
        return None
    tete, noeuds, pied, retrait = parties

    def rendre(ns):
        corps = ir.render_indented_body(ns, retrait)
        if corps and not corps.endswith("\n"):
            corps += "\n"
        return tete + corps + pied

    def fabriquer(g):
        if d.family == "css":
            return ir.new_decl()
        if g == "leaf" and d.family == "py":
            return ir.build_body(ast.parse("pass").body)[0]
        return getattr(ir, _FABRIQUES.get(g, "new_" + g))()
    return noeuds, rendre, fabriquer


class _Ligne:
    kind, header, text, children, branches = "leaf", "", "import ", [], {}


def _valeur(n) -> str:
    a = getattr(n, "ast_node", None)
    if a is None and hasattr(n, "prop"):
        return f"{n.prop}: {n.value}" if n.kind == "decl" else n.raw
    if a is None and hasattr(n, "tag") and hasattr(n, "attrs"):
        if n.kind == "element":
            return (n.tag + _serena("html_ir")._render_attrs(n.attrs)).strip()
        if n.kind == "django_tag" or n.kind == "django_block":
            return f"{n.tag} {n.header}".strip()
        return n.header if n.kind == "var" else n.text
    if a is None:
        return n.text if n.kind == "leaf" else n.header
    if n.kind in ("if", "while"):
        return ast.unparse(a.test)
    if n.kind == "for":
        return f"{ast.unparse(a.target)} in {ast.unparse(a.iter)}"
    if n.kind == "with":
        return ", ".join(ast.unparse(i) for i in a.items)
    if n.kind in ("try", "match"):
        return ""
    return n.summary


def _modifier(ir, n, v: str):
    if hasattr(n, "prop"):
        if n.kind == "decl":
            prop, _, val = v.partition(":")
            n.prop, n.value = prop.strip(), val.strip().rstrip(";")
        else:
            n.raw = v
    elif hasattr(n, "attrs") and not hasattr(n, "ast_node"):
        if n.kind in ("element", "django_tag", "django_block"):
            tete, _, reste = v.strip().partition(" ")
            if n.kind == "element":
                n.tag, n.attrs = tete, _serena("html_ir")._parse_attrs(reste)
            else:
                n.tag, n.header = tete, reste
        else:
            setattr(n, "header" if n.kind == "var" else "text", v)
    elif not hasattr(n, "ast_node"):
        setattr(n, "text" if n.kind == "leaf" else "header", v)
    elif n.kind == "leaf":
        ir.set_leaf_source(n, v)
    elif n.kind in ("if", "while"):
        n.ast_node.test = ast.parse(v.strip(), mode="eval").body
    elif n.kind == "for":
        cible, _, source = v.partition(" in ")
        ir.set_for_header(n, cible.strip(), source.strip())
    elif n.kind == "def":
        ir.set_def_signature(n, v)
    elif n.kind == "class":
        nom, _, bases = v.partition("(")
        ir.set_class_header(n, nom.strip(), bases.rstrip("): "))
    elif n.kind == "with":
        n.ast_node.items = ast.parse(f"with {v}:\n pass").body[0].items


def _listes(n) -> dict:
    if not hasattr(n, "branches"):        # CSS : ni enfants ni branches
        return {"": []}
    if isinstance(n.branches, list):      # HTML / Django
        return {"": n.children, **{f"br:{i}": b.children for i, b in enumerate(n.branches)}}
    cas = {f"cas:{i}": c.children for i, c in enumerate(getattr(n, "cases", None) or [])}
    return {"": n.children, **n.branches, **cas}


_BRUTS = ("script", "style")      # leur contenu est un seul champ de code, pas un arbre de morceaux


def _element(n, res: dict) -> None:
    """Balise comme dans le formulaire du bureau : nom, attributs, contenu."""
    res.update(balise=n.tag, attrs=[[a.name, a.value or ""] for a in n.attrs], vide=bool(n.void))
    if n.tag.lower() in _BRUTS:
        res.update(brut=_serena("html_ir").render_content(n.children), listes=[])


def _modifier_element(n, op: dict) -> None:
    ir = _serena("html_ir")
    if "brut" in op:
        n.children = ir.parse_content(str(op["brut"]))
        return
    balise = str(op["balise"]).strip()
    attrs = [(str(a).strip(), str(v)) for a, v in op["attrs"] if str(a).strip()]
    if not re.fullmatch(r"[A-Za-z][\w:.-]*", balise) or any(re.search(r"[\s\"'<>/=]", a) for a, _ in attrs):
        raise ValueError(tf("serveur_fichiers:page_srv_balise"))
    n.tag, n.void = balise, balise.lower() in ir.VOID_ELEMENTS
    n.attrs = [ir.HtmlAttr(name=a, value=v or None) for a, v in attrs]


def _catalogue() -> dict:
    cat = _serena("widgets.html_catalog")
    balises = {e.tag: [a for a, _ in e.attrs] for es in cat.catalog_by_category().values() for e in es}
    return {"balises": balises, "globaux": [a for a, _ in cat.GLOBAL_ATTRS]}


def _arbre(noeuds) -> list:
    res = []
    for n in noeuds:
        listes = _listes(n)
        if n.kind in ("leaf", "match", "decl", "raw", "text", "var", "comment", "django_tag") or getattr(n, "void", False):
            listes.pop("")
        noms = {f"cas:{i}": c.label for i, c in enumerate(getattr(n, "cases", None) or [])}
        if isinstance(getattr(n, "branches", None), list):
            noms = {f"br:{i}": f"{b.keyword} {b.header}".strip() for i, b in enumerate(n.branches)}
        res.append({"genre": n.kind, "valeur": _valeur(n),
                    "listes": [{"cle": k, "nom": noms.get(k, k.rpartition("::")[2]), "noeuds": _arbre(v)}
                               for k, v in listes.items()]})
        if n.kind == "element" and hasattr(n, "attrs"):
            _element(n, res[-1])
    return res


def _traiter_py(d, code: str, op: dict | None) -> dict:
    """Python : travail sur le texte d'origine (commentaires, mise en page et retraits gardés)."""
    ir = _serena("logic_ir")
    fonction = d.split_kind == "py_function"
    source = Source(ir, code, fonction)
    if op:
        if op["action"] == "inserer" and op["genre"] not in _AJOUTS["py"]:
            raise ValueError(op["genre"])

        def fabriquer(g):
            return ir.build_body(ast.parse("pass").body)[0] if g == "leaf" else getattr(ir, _FABRIQUES.get(g, "new_" + g))()
        neuf = source.appliquer(op, fabriquer).rstrip() + code[len(code.rstrip()):]
        ast.parse(neuf)                 # jamais de code cassé : sinon SyntaxError, rien ne change
        code, source = neuf, Source(ir, neuf, fonction)
    arbre = source.arbre()
    return {"code": code, "arbre": arbre, "ajouts": _AJOUTS["py"], "famille": "py",
            "operateurs": source.formes.operateurs(), "variables": source.formes.variables}


def traiter(nom: str, genre: str, code: str, op: dict | None = None) -> dict:
    """Applique `op` au bloc et rend {code, arbre, ajouts}. ValueError ou SyntaxError si c'est impossible.
    `op.liste` : suite de [indice, clé] menant à la liste visée ; `op.i` : position dans cette liste."""
    d = _descripteur(genre, nom)
    if d and d.family == "py":
        return _traiter_py(d, code, op)
    ouvert = d and _ouvrir(d, code)
    if not ouvert:
        from .edition import _serena
        raise ValueError(_serena("i18n").t("serveur_fichiers:page_fp_nocode_indisponible"))
    noeuds, rendre, fabriquer = ouvert
    if op:
        liste = noeuds
        for i, cle in op["liste"]:
            n = liste[i]
            liste = n.branches.setdefault(cle, []) if cle == "else" else _listes(n)[cle]
        action, i = op["action"], op["i"]
        if action == "balise":
            _modifier_element(liste[i], op)
        elif action == "modifier":
            _modifier(_serena("logic_ir") if d.family == "py" else None, liste[i], op["valeur"])
        elif action == "supprimer":
            del liste[i]
        elif action == "deplacer" and 0 <= i + op["sens"] < len(liste):
            j = i + op["sens"]
            liste[i], liste[j] = liste[j], liste[i]
        elif action == "inserer":
            if op["genre"] not in _AJOUTS[d.family]:
                raise ValueError(op["genre"])
            neuf = fabriquer(op["genre"])
            if op.get("valeur") and d.family == "py":     # venu de l'explorateur : appel, affectation ou méthode
                ir = _serena("logic_ir")
                neuf = ir.build_body(ast.parse(op["valeur"]).body)
            elif op.get("valeur"):
                neuf.text = op["valeur"]
            liste[i:i] = neuf if isinstance(neuf, list) else [neuf]
        code = rendre(noeuds).rstrip() + code[len(code.rstrip()):]      # lignes vides de fin gardées
        noeuds = _ouvrir(d, code)[0]      # relu : l'arbre montre toujours le code réel
    return {"code": code, "arbre": _arbre(noeuds), "ajouts": _AJOUTS[d.family], "famille": d.family,
            **({"catalogue": _catalogue()} if d.family == "html" else {})}
