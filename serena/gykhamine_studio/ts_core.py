"""Socle Tree-sitter partagé — Python, JavaScript, C, C++, HTML, CSS, Bash, JSON (ctypes, aucune dépendance Python).
===============================================================================================================
Un seul chargeur pour tous les langages : libtree-sitter (runtime) + libtree-sitter-<langage> (grammaire,
symbole `tree_sitter_<langage>`), installées par dnf ; à défaut, les grammaires de helix-parsers/helix
(`<racine helix>/**/grammars/<langage>.so`). Langages : python, javascript, c, cpp, html, css, bash, json (libtree-sitter-json). Consommé par widgets/c_ast.py (C), widgets/
js_module_analyzer.py (JavaScript), autocomplete.py (diagnostic de la ligne validée en JS/C/C++) et parser.py (fin exacte des blocs Python/JS/C/CSS/Bash/HTML/JSON via
`end_row` ; blocs JSON = paires d'un objet / éléments d'un tableau) et autocomplete.py (aussi le diagnostic JSON : virgule oubliée, syntaxe invalide). Tout est optionnel : runtime ou grammaire absente, ABI incompatible ou erreur de syntaxe dans le
fichier -> `parse` donne None / `end_row` donne None, et l'appelant garde son ancienne heuristique.
Le texte d'un nœud est toujours relu dans le buffer original par offsets d'octets (jamais reconstruit).
"""
from __future__ import annotations
from .erreurs import signaler_erreur
import contextlib
import ctypes
import ctypes.util
import glob
import os

_ts = None  # runtime : None = pas encore tenté, False = indisponible
_langs: dict = {}  # langage -> pointeur TSLanguage (False = grammaire absente)
_memo: list = []  # derniers calculs de end_row : (langage, lines, {ligne_début: ligne_fin}), 4 au plus (HTML + script/style imbriqués)
_u32, _vp = ctypes.c_uint32, ctypes.c_void_p


class _Pt(ctypes.Structure):
    _fields_ = [("row", _u32), ("column", _u32)]


class Node(ctypes.Structure):  # TSNode, passé par valeur
    _fields_ = [("ctx", _u32 * 4), ("id", _vp), ("tree", _vp)]
    type = property(lambda s: _ts.ts_node_type(s).decode())
    start_byte = property(lambda s: _ts.ts_node_start_byte(s))
    end_byte = property(lambda s: _ts.ts_node_end_byte(s))
    start_point = property(lambda s: _ts.ts_node_start_point(s))
    end_point = property(lambda s: _ts.ts_node_end_point(s))
    has_error = property(lambda s: bool(_ts.ts_node_has_error(s)))
    kids = property(lambda s: [k for k in (_ts.ts_node_named_child(s, i) for i in range(_ts.ts_node_named_child_count(s))) if k.type != "comment"])
    is_missing = property(lambda s: bool(_ts.ts_node_is_missing(s)))  # jeton absent que l'analyseur a ajouté pour se rattraper (`;` oublié...)
    children = property(lambda s: [_ts.ts_node_child(s, i) for i in range(_ts.ts_node_child_count(s))])  # tous les enfants : jetons anonymes (`;`, `)`) et commentaires compris

    def field(s, name):
        n = _ts.ts_node_child_by_field_name(s, name.encode(), len(name))
        return None if _ts.ts_node_is_null(n) else n


def _open(*names):
    for n in filter(None, names):
        try:
            return ctypes.CDLL(n)
        except OSError:
            signaler_erreur()


def _helix(lang: str) -> list:
    """Grammaires `<langage>.so` de helix-parsers/helix : racines usuelles (/usr/lib*/helix, /usr/share/helix, ~/.config/helix, $HELIX_RUNTIME)."""
    roots = [os.environ.get("HELIX_RUNTIME", ""), "/usr/lib*/helix", "/usr/share/helix", "~/.config/helix"]
    return [f for r in roots if r for f in sorted(glob.glob(os.path.join(os.path.expanduser(r), "**", "grammars", lang + ".so"), recursive=True))]


def _load(lang: str) -> bool:
    """Charge le runtime (une fois) puis la grammaire `lang` (une fois) ; False si l'un des deux manque."""
    global _ts
    if _ts is None:
        try:
            ts = _open(ctypes.util.find_library("tree-sitter"), "libtree-sitter.so.0", "libtree-sitter.so")
            for name, res, args in (
                ("ts_parser_new", _vp, []), ("ts_parser_delete", None, [_vp]), ("ts_parser_set_language", ctypes.c_bool, [_vp, _vp]),
                ("ts_parser_parse_string", _vp, [_vp, _vp, ctypes.c_char_p, _u32]), ("ts_tree_root_node", Node, [_vp]), ("ts_tree_delete", None, [_vp]),
                ("ts_node_type", ctypes.c_char_p, [Node]), ("ts_node_start_byte", _u32, [Node]), ("ts_node_end_byte", _u32, [Node]),
                ("ts_node_start_point", _Pt, [Node]), ("ts_node_end_point", _Pt, [Node]), ("ts_node_has_error", ctypes.c_bool, [Node]),
                ("ts_node_is_null", ctypes.c_bool, [Node]), ("ts_node_named_child_count", _u32, [Node]),
                ("ts_node_named_child", Node, [Node, _u32]), ("ts_node_child_by_field_name", Node, [Node, ctypes.c_char_p, _u32]),
                ("ts_node_is_missing", ctypes.c_bool, [Node]), ("ts_node_child_count", _u32, [Node]), ("ts_node_child", Node, [Node, _u32]),
            ):
                f = getattr(ts, name)
                f.restype, f.argtypes = res, args
            _ts = ts
        except (AttributeError, TypeError):  # bibliothèque absente (None) ou API différente
            _ts = False
    if _ts and lang not in _langs:
        _langs[lang] = False  # grammaire absente ou symbole différent, sauf si un candidat ci-dessous l'exporte
        for n in filter(None, (ctypes.util.find_library(f"tree-sitter-{lang}"), f"libtree-sitter-{lang}.so.0", f"libtree-sitter-{lang}.so", *_helix(lang))):
            try:
                fn = getattr(ctypes.CDLL(n), f"tree_sitter_{lang}")
                fn.restype = _vp
                _langs[lang] = fn()
                break
            except (OSError, AttributeError):
                continue
    return bool(_ts and _langs.get(lang))


@contextlib.contextmanager
def parse(lang: str, raw: bytes):
    """Racine (Node) de l'arbre de `raw` pour `lang` ('python', 'javascript', 'c', 'cpp', 'html', 'css', 'bash', 'json'), ou None
    si Tree-sitter/la grammaire est indisponible ; parseur et arbre sont libérés à la sortie du `with`."""
    p = tree = root = None
    if _load(lang):
        p = _ts.ts_parser_new()
        if _ts.ts_parser_set_language(p, _langs[lang]):  # False = ABI de grammaire incompatible avec le runtime
            tree = _ts.ts_parser_parse_string(p, None, raw, len(raw))
            root = _ts.ts_tree_root_node(tree) if tree else None
    try:
        yield root
    finally:
        if tree:
            _ts.ts_tree_delete(tree)
        if p:
            _ts.ts_parser_delete(p)


def end_row(lang: str, lines: list, start_idx: int):
    """Ligne de fin (0-indexée, incluse) du nœud le plus externe qui débute à la ligne `start_idx` de `lines`
    (liste `splitlines(keepends=True)`), ou None : Tree-sitter absent, fichier avec erreur de syntaxe, aucun nœud,
    lignes incohérentes avec celles de Tree-sitter -> l'appelant garde son heuristique. Un seul parsing par
    (langage, lines) ; seuls les nœuds sur plusieurs lignes sont parcourus (les autres ne contiennent aucun début de ligne)."""
    hit = next((m[2] for m in _memo if m[0] == lang and m[1] is lines), None)
    if hit is None:
        code, hit = "".join(lines), {}
        if code.count("\n") + (not code.endswith("\n")) == len(lines):  # splitlines coupe aussi sur \r, \f... : Tree-sitter non
            try:
                with parse(lang, code.encode("utf-8")) as root:
                    if root is not None and not root.has_error:
                        st = list(reversed(root.kids))
                        while st:
                            n = st.pop()
                            a, b = n.start_point, n.end_point
                            if not (lang == "python" and n.type == "block"):  # corps Python : ne masque pas ses instructions
                                hit.setdefault(a.row, b.row - (b.column == 0 and b.row > a.row))
                            if b.row > a.row:
                                st.extend(reversed(n.kids))
            except Exception:  # API Tree-sitter inattendue : aucune fin fournie, heuristique de l'appelant
                hit.clear()
        _memo.insert(0, (lang, lines, hit))
        del _memo[4:]
    e = hit.get(start_idx)
    return e if e is not None and e >= start_idx else None
