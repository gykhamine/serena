"""HTML IR — édition no-code d'une balise HTML isolée — Serena
=============================================================================
§ demande du 14/09/2026 : « l'éditeur no-code des blocs de base balise
HTML doivent se construire comme des sélecteurs CSS ... juste comme les
blocs CSS, pas besoin de parcourir/afficher tous les templates » — même
refonte que css_ir.py (voir son en-tête pour le contexte complet de
l'échange du 13/09/2026) appliquée cette fois au bloc "html_tag" : plus
de réouverture du Constructeur de Templates ENTIER (scan du projet,
colonne de tous les templates, arbre complet) pour éditer UNE balise déjà
isolée par le parseur (parser.py découpe déjà chaque balise HTML/Jinja
racine en un bloc autonome, code = tout le texte de la balise ouvrante à
sa fermante) — le bloc est traité en mémoire comme n'importe quel autre
bloc "whole" (même patron que native_ir.parse_struct_or_class/
render_struct_class pour une classe C/C++, ou css_ir.parse_declaration/
render_declaration pour une déclaration CSS isolée), écrit via le bouton
Enregistrer standard (on_save_cb) — jamais d'accès disque ici.

Ce module ne fait QUE parser/régénérer LE TEXTE d'une balise (ouvrante +
attributs + contenu + fermante). Il ne résout PAS extends/include ni la
cascade CSS projet — ces besoins restent couverts par le Constructeur de
Templates existant, pour les seuls types de blocs qui en ont réellement
besoin ({% block %}, <style>, fichier entier — voir
widgets/nocode/registry.py, _TEMPLATE_BLOCK_TYPES)."""
from __future__ import annotations
import re
from dataclasses import dataclass, field

# Même ensemble que VOID_TAGS dans widgets/html_catalog.py — dupliqué ici
# volontairement (même raison que documentée dans html_catalog.py : un
# petit ensemble figé par la norme HTML qui ne bouge jamais, pour que ce
# module reste autonome, sans import croisé projet -> widgets -> projet).
VOID_ELEMENTS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}


@dataclass
class HtmlAttr:
    name: str
    value: "str | None" = None   # None = attribut booléen (ex. "disabled")


@dataclass
class HtmlElementNode:
    tag: str = "div"
    attrs: list = field(default_factory=list)   # list[HtmlAttr]
    self_closing: bool = False
    void: bool = False
    content: str = ""
    indent: str = ""


def _find_tag_open_end(text: str, start: int) -> int:
    """Index du '>' qui ferme la balise ouvrante à partir de `start`
    (index du premier '<'), en ignorant les '>' situés à l'intérieur
    d'une valeur d'attribut entre guillemets (ex. {% if x > 0 %} dans un
    attribut Django)."""
    i = start
    in_q = None
    while i < len(text):
        c = text[i]
        if in_q:
            if c == in_q:
                in_q = None
        elif c in ('"', "'"):
            in_q = c
        elif c == ">":
            return i
        i += 1
    return -1


_ATTR_RE = re.compile(
    r'([^\s=/<>"\']+)(?:\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s"\'=<>`]+)))?'
)


def _parse_attrs(attr_str: str) -> list:
    attrs = []
    for m in _ATTR_RE.finditer(attr_str):
        name = m.group(1)
        if not name or name == "/":
            continue
        if m.group(2) is not None:
            value = m.group(2)
        elif m.group(3) is not None:
            value = m.group(3)
        elif m.group(4) is not None:
            value = m.group(4)
        else:
            value = None
        attrs.append(HtmlAttr(name=name, value=value))
    return attrs


def parse_element(code: str) -> "HtmlElementNode | None":
    """§ appelé par block_card._open_nocode_whole_dialog (kind="whole"),
    comme native_ir.parse_struct_or_class/css_ir.parse_declaration — si le
    texte ne correspond pas au patron reconnu (balise ouvrante), renvoie
    None plutôt que d'inventer (même garde-fou §30 que les autres IR)."""
    m_indent = re.match(r"^(\s*)", code)
    indent = m_indent.group(1) if m_indent else ""
    lt = code.find("<")
    if lt == -1:
        return None
    tag_m = re.match(r"<([a-zA-Z][\w:-]*)", code[lt:])
    if not tag_m:
        return None
    tag = tag_m.group(1)
    end = _find_tag_open_end(code, lt)
    if end == -1:
        return None
    open_tag = code[lt:end + 1]           # "<div class=\"x\">" ou "...>/>"
    self_closing = open_tag.rstrip()[-2:] == "/>"
    attr_str = open_tag[1 + len(tag): -2 if self_closing else -1]
    attrs = _parse_attrs(attr_str)
    void = tag.lower() in VOID_ELEMENTS

    rest = code[end + 1:]
    content = ""
    if not self_closing and not void:
        close_re = re.compile(r"</" + re.escape(tag) + r"\s*>\s*$",
                               re.IGNORECASE | re.DOTALL)
        cm = close_re.search(rest)
        content = rest[:cm.start()] if cm else rest

    return HtmlElementNode(tag=tag, attrs=attrs, self_closing=self_closing,
                            void=void, content=content, indent=indent)


def _render_attrs(attrs: list) -> str:
    out = []
    for a in attrs:
        if not a.name:
            continue
        if a.value is None:
            out.append(f" {a.name}")
        else:
            out.append(f' {a.name}="{a.value}"')
    return "".join(out)


def render_element(node: HtmlElementNode) -> str:
    """§ appelé par block_card._open_nocode_whole_dialog — régénère le
    texte complet de la balise (ouvrante + attributs + contenu +
    fermante), comme css_ir.render_declaration/native_ir.render_struct_
    class pour les autres kind="whole"."""
    attr_txt = _render_attrs(node.attrs)
    if node.void:
        tail = " />" if node.self_closing else ">"
        return f"{node.indent}<{node.tag}{attr_txt}{tail}\n"
    if node.self_closing:
        return f"{node.indent}<{node.tag}{attr_txt} />\n"
    return f"{node.indent}<{node.tag}{attr_txt}>{node.content}</{node.tag}>\n"


def new_element(tag: str = "div") -> HtmlElementNode:
    return HtmlElementNode(tag=tag, void=tag.lower() in VOID_ELEMENTS)


# =============================================================================
# § suite du 15/09/2026 : arbre imbriqué pour le CONTENU d'une balise
# =============================================================================
# Ce qui précède (HtmlElementNode/parse_element/render_element) ne touche
# QUE la balise racine elle-même (tag + attributs) — son ``content`` restait
# une chaîne opaque, éditée en texte libre dans HtmlElementWidget
# (widgets/html_editor_widget.py), à l'inverse de logic_ir.py/native_ir.py
# où le CORPS est lui-même un arbre de nœuds manipulables.
#
# Ce qui suit comble cet écart pour le contenu HTML/DTL : ``parse_content``/
# ``render_content`` transforment ce texte en une liste de ``ContentNode``
# récursive (élément HTML *imbriqué*, bloc Django avec branches
# elif/else/empty, tag Django auto-porté, variable, commentaire, texte
# libre) — même esprit que native_ir.py pour if/for/switch, jamais un
# second mécanisme de rendu séparé de celui utilisé pour la balise racine
# (les éléments imbriqués réutilisent HtmlAttr/_parse_attrs/_render_attrs
# ci-dessus).
#
# Le tokenizer et les ensembles BLOCK_TAGS/MID_TAGS ci-dessous sont
# VOLONTAIREMENT dupliqués de widgets/django_template_analyzer.py
# (_TOKEN_RE/BLOCK_TAGS/MID_TAGS) plutôt qu'importés — même raison déjà
# documentée pour VOID_ELEMENTS en tête de ce fichier : html_ir.py est à la
# racine du projet et ne doit jamais dépendre de widgets/ (autonomie), et
# surtout cet arbre-ci n'est PAS le même objet que le ``Node`` de
# l'analyseur (celui-ci porte des offsets de fichier pour une réécriture
# chirurgicale sur disque, alors que ``ContentNode`` est un arbre EN
# MÉMOIRE, sans lien avec un fichier, régénéré intégralement à chaque
# ``render_content`` — même famille que HtmlElementNode juste au-dessus).
# ``regroup``/``endregroup`` est inclus ici (contrairement à BLOCK_TAGS de
# l'analyseur, qui ne le liste pas) car widgets/django_tag_catalog.py
# propose bien "regroup" comme tag CONTENEUR avec gabarit "...{%
# endregroup %}" — ce module doit pouvoir relire/régénérer ce que ce
# catalogue propose d'insérer.
BLOCK_TAGS = {
    "if": "endif", "for": "endfor", "block": "endblock", "with": "endwith",
    "comment": "endcomment", "spaceless": "endspaceless",
    "autoescape": "endautoescape", "verbatim": "endverbatim",
    "filter": "endfilter", "ifchanged": "endifchanged",
    "ifequal": "endifequal", "ifnotequal": "endifnotequal",
    "blocktranslate": "endblocktranslate", "blocktrans": "endblocktrans",
    "language": "endlanguage", "regroup": "endregroup",
}
MID_TAGS = {"elif", "else", "empty"}
# Branches valides selon le tag ouvrant — même restriction que
# django_template_analyzer._ALLOWED_BRANCHES (un "elif"/"else" orphelin
# dans un {% for %}, ou un "empty" dans un {% if %}, n'est PAS une branche
# valide de ce bloc : repli en texte brut, jamais une exception).
ALLOWED_BRANCHES = {"if": ("elif", "else"), "for": ("empty",)}

_CONTENT_TOKEN_RE = re.compile(r"""
    (?P<dcomment>\{\#.*?\#\})
  | (?P<dtag>\{%-?\s*(?P<tagname>\w+)(?P<tagargs>.*?)-?%\})
  | (?P<dvar>\{\{-?\s*(?P<varexpr>.*?)-?\}\})
  | (?P<hcomment><!--.*?-->)
  | (?P<htag><\s*(?P<closing>/?)\s*(?P<tagn>[a-zA-Z][\w:.-]*)(?P<attrs>(?:\s+[^<>]*?)?)\s*(?P<selfclose>/?)\s*>)
""", re.VERBOSE | re.DOTALL)


@dataclass
class DjangoBranch:
    """Une branche secondaire (``elif``/``else``/``empty``) À L'INTÉRIEUR
    d'un ``ContentNode`` de kind "django_block" — ``header`` est la
    condition pour "elif", vide pour "else"/"empty". Plusieurs "elif"
    successifs sont représentés par plusieurs ``DjangoBranch`` dans l'ordre
    (contrairement à native_ir.py où un elif Python est un "if" imbriqué
    dans "else" — la grammaire DTL, elle, met réellement tous les elif à
    plat dans le même {% if %}...{% endif %}, donc une simple liste
    ordonnée suffit, sans imbrication artificielle)."""
    keyword: str = "else"
    header: str = ""
    children: list = field(default_factory=list)


@dataclass
class ContentNode:
    """Nœud de l'arbre récursif du CONTENU d'une balise (ou d'un template
    entier — cette fonction ne suppose rien d'un fichier). ``kind`` :
    "element" (balise HTML imbriquée — mêmes champs que HtmlElementNode,
    plus ``children`` récursifs au lieu d'un ``content`` texte), "text"
    (texte libre/espaces, jamais réinterprété), "var" ({{ expr }}),
    "comment" (HTML <!-- --> ou DTL {# #}, voir ``comment_style``),
    "django_tag" (tag Django auto-porté : include/csrf_token/url/static/
    load/tag personnalisé — ``tag``+``header`` = nom+arguments bruts),
    "django_block" (if/for/block/with/... — ``tag``+``header`` pour
    l'ouverture, ``children`` = corps principal, ``branches`` = liste
    ordonnée de DjangoBranch pour elif/else/empty)."""
    kind: str
    tag: str = ""
    attrs: list = field(default_factory=list)     # kind == "element"
    self_closing: bool = False
    void: bool = False
    children: list = field(default_factory=list)  # "element" / "django_block" (corps principal)
    header: str = ""                               # "django_tag"/"django_block" (args) ou "var" (expr)
    branches: list = field(default_factory=list)   # kind == "django_block" : list[DjangoBranch]
    comment_style: str = "html"                    # kind == "comment" : "html" | "dtl"
    text: str = ""                                  # kind == "text"/"comment" : contenu brut


def _tokenize_content(text: str) -> list:
    """Découpe ``text`` en une liste de (kind, raw, data) — jamais de
    perte : tout ce qui n'est reconnu par aucune alternative de
    ``_CONTENT_TOKEN_RE`` tombe dans un jeton "text" intercalaire."""
    tokens = []
    pos = 0
    for m in _CONTENT_TOKEN_RE.finditer(text):
        if m.start() > pos:
            tokens.append(("text", text[pos:m.start()], None))
        if m.group("dcomment"):
            tokens.append(("dcomment", m.group(0), None))
        elif m.group("dtag"):
            tokens.append(("dtag", m.group(0),
                            (m.group("tagname"), (m.group("tagargs") or "").strip())))
        elif m.group("dvar"):
            tokens.append(("dvar", m.group(0), (m.group("varexpr") or "").strip()))
        elif m.group("hcomment"):
            tokens.append(("hcomment", m.group(0), None))
        elif m.group("htag"):
            tokens.append(("htag", m.group(0),
                            (m.group("closing"), (m.group("tagn") or "").lower(),
                             m.group("attrs") or "", bool(m.group("selfclose")))))
        pos = m.end()
    if pos < len(text):
        tokens.append(("text", text[pos:], None))
    return tokens


def _render_django_open(tag: str, header: str) -> str:
    return "{% " + (f"{tag} {header}".strip()) + " %}"


def _parse_block_scope(tokens: list, i: int, open_tag: str):
    """Consomme le CORPS + les branches elif/else/empty + le {% endXXX %}
    d'un bloc Django déjà ouvert à ``tokens[i-1]`` (``open_tag`` = son nom,
    ex. "if"). Retourne (children, branches, next_i, found) — ``found`` à
    False si {% endXXX %} n'a jamais été rencontré avant la fin des jetons
    (bloc mal fermé : l'appelant se charge du repli en texte brut, jamais
    ce module — §20/§71, même garde-fou que native_ir/bash_ir)."""
    end_tag = BLOCK_TAGS[open_tag]
    allowed_mid = ALLOWED_BRANCHES.get(open_tag, ())
    children: list = []
    branches: list = []
    current = children
    n = len(tokens)
    while i < n:
        kind, raw, data = tokens[i]
        if kind == "dtag":
            name, args = data
            if name in allowed_mid:
                branch = DjangoBranch(keyword=name, header=args)
                branches.append(branch)
                current = branch.children
                i += 1
                continue
            if name == end_tag:
                return children, branches, i + 1, True
            if name in MID_TAGS:
                # elif/else/empty non autorisé pour CE bloc (ex. "empty"
                # dans un {% if %}) — jamais perdu, conservé en texte.
                current.append(ContentNode(kind="text", text=raw))
                i += 1
                continue
        # tout le reste (élément, variable, commentaire, autre tag, texte)
        # est délégué au parseur générique de niveau, avec ``current``
        # comme liste cible — on réutilise _consume_one pour ne jamais
        # dupliquer la logique de reconnaissance des jetons.
        node, i, consumed = _consume_one(tokens, i, stack_tags=(open_tag,))
        if consumed:
            current.append(node)
        else:
            # `_consume_one` a renvoyé un endXXX/elif d'un niveau englobant
            # (mal imbriqué par rapport à CE bloc) : jamais perdu — repli
            # texte, et on avance quand même pour ne pas boucler.
            current.append(ContentNode(kind="text", text=raw))
            i += 1
    return children, branches, i, False


def _consume_one(tokens: list, i: int, stack_tags: tuple = ()):
    """Reconnaît et construit UN nœud à partir de ``tokens[i]`` (utilisé à
    la fois par le niveau racine et par ``_parse_block_scope``). Retourne
    (node, next_i, True) — le seul cas ``consumed=False`` est un jeton qui
    n'appartient pas à ce niveau (endXXX/elif/else/empty non consommé
    ci-dessus), laissé tel quel pour que l'appelant décide (jamais
    silencieusement avalé par le mauvais niveau)."""
    kind, raw, data = tokens[i]
    if kind == "text":
        return ContentNode(kind="text", text=raw), i + 1, True
    if kind == "hcomment":
        return ContentNode(kind="comment", comment_style="html", text=raw[4:-3]), i + 1, True
    if kind == "dcomment":
        return ContentNode(kind="comment", comment_style="dtl", text=raw[2:-2]), i + 1, True
    if kind == "dvar":
        return ContentNode(kind="var", header=data), i + 1, True
    if kind == "dtag":
        name, args = data
        if name in MID_TAGS:
            return None, i, False
        if name in BLOCK_TAGS:
            children, branches, j, found = _parse_block_scope(tokens, i + 1, name)
            if not found:
                # jamais fermé : repli intégral en texte brut, régénéré
                # depuis ce qui a déjà été reconnu — SANS synthétiser de
                # {% endXXX %} qui n'existait pas dans le texte d'origine
                # (contrairement à ``_render_content_node`` pour un bloc
                # normal, qui ajoute toujours la fin — jamais utilisable
                # ici, §20/§71 : aucune perte, mais jamais rien d'inventé
                # non plus).
                parts = [_render_django_open(name, args), render_content(children)]
                for br in branches:
                    parts.append(_render_django_open(br.keyword, br.header))
                    parts.append(render_content(br.children))
                return ContentNode(kind="text", text="".join(parts)), j, True
            return ContentNode(kind="django_block", tag=name, header=args,
                                children=children, branches=branches), j, True
        if name.startswith("end") and name[3:] in BLOCK_TAGS:
            return None, i, False
        return ContentNode(kind="django_tag", tag=name, header=args), i + 1, True
    if kind == "htag":
        closing, tagname, attrs_raw, selfclose = data
        if closing:
            return None, i, False
        void = tagname.lower() in VOID_ELEMENTS
        if selfclose or void:
            return ContentNode(kind="element", tag=tagname, attrs=_parse_attrs(attrs_raw),
                                self_closing=selfclose, void=void), i + 1, True
        children, j, found = _parse_element_children(tokens, i + 1, tagname)
        if not found:
            # balise jamais refermée : seule L'OUVERTURE retombe en texte
            # brut — on ne consomme que ce jeton, le reste (déjà exploré
            # par _parse_element_children sans effet de bord sur `tokens`)
            # sera re-reconnu normalement par l'appelant à partir de i+1
            # (une balise mal fermée n'avale jamais tout ce qui suit).
            return ContentNode(kind="text", text=raw), i + 1, True
        return ContentNode(kind="element", tag=tagname, attrs=_parse_attrs(attrs_raw),
                            self_closing=False, void=False, children=children), j, True
    return ContentNode(kind="text", text=raw), i + 1, True


def _parse_element_children(tokens: list, i: int, close_tag: str):
    """Consomme jusqu'à </close_tag> pour un ÉLÉMENT HTML imbriqué.
    Retourne (children, next_i, found)."""
    children: list = []
    n = len(tokens)
    while i < n:
        kind, raw, data = tokens[i]
        if kind == "htag":
            closing, tagname, _attrs_raw, _selfclose = data
            if closing and tagname == close_tag:
                return children, i + 1, True
        node, i, consumed = _consume_one(tokens, i)
        if consumed:
            children.append(node)
        else:
            # endXXX/elif/else/empty orphelin à l'intérieur d'un élément
            # HTML (mal imbriqué par rapport au DTL englobant) : jamais
            # perdu, conservé tel quel.
            children.append(ContentNode(kind="text", text=raw))
            i += 1
    return children, i, False


def parse_content(text: str) -> list:
    """Point d'entrée — transforme le texte d'un contenu HTML/DTL (le
    ``content`` d'une HtmlElementNode, ou un template entier) en une liste
    de ``ContentNode`` racine. Jamais d'exception : toute construction non
    reconnue ou mal imbriquée retombe en nœud "text" plutôt que d'être
    perdue ou de faire planter l'éditeur (§20/§71, même garde-fou que
    partout ailleurs dans ce projet)."""
    tokens = _tokenize_content(text)
    nodes: list = []
    i = 0
    n = len(tokens)
    while i < n:
        node, i, consumed = _consume_one(tokens, i)
        if consumed:
            nodes.append(node)
        else:
            # {% endXXX %}/elif/else/empty orphelin à la racine (aucun
            # bloc englobant) : jamais perdu.
            nodes.append(ContentNode(kind="text", text=tokens[i][1]))
            i += 1
    return nodes


def render_content(nodes: list) -> str:
    """Régénère le texte exact à partir de l'arbre — pendant de
    ``render_element`` ci-dessus, mais récursif. Réutilise
    ``_render_attrs`` pour rester la SEULE fonction de rendu d'attributs
    du module (§22)."""
    return "".join(_render_content_node(n) for n in nodes)


def _render_content_node(n: "ContentNode") -> str:
    if n.kind == "text":
        return n.text
    if n.kind == "comment":
        return f"<!--{n.text}-->" if n.comment_style != "dtl" else "{#" + n.text + "#}"
    if n.kind == "var":
        expr = n.header.strip()
        return "{{ " + expr + " }}" if expr else "{{  }}"
    if n.kind == "django_tag":
        return _render_django_open(n.tag, n.header)
    if n.kind == "django_block":
        out = [_render_django_open(n.tag, n.header), render_content(n.children)]
        for br in n.branches:
            out.append(_render_django_open(br.keyword, br.header))
            out.append(render_content(br.children))
        out.append("{% " + BLOCK_TAGS.get(n.tag, "end" + n.tag) + " %}")
        return "".join(out)
    if n.kind == "element":
        attr_txt = _render_attrs(n.attrs)
        if n.void:
            return f"<{n.tag}{attr_txt} />" if n.self_closing else f"<{n.tag}{attr_txt}>"
        if n.self_closing:
            return f"<{n.tag}{attr_txt} />"
        return f"<{n.tag}{attr_txt}>{render_content(n.children)}</{n.tag}>"
    return ""


# -- Fabriques (mêmes conventions que native_ir.new_if/new_for/...) --------
def new_text_node(text: str = "") -> ContentNode:
    return ContentNode(kind="text", text=text)


def new_var_node(expr: str = "variable") -> ContentNode:
    return ContentNode(kind="var", header=expr)


def new_comment_node(style: str = "html", text: str = " commentaire ") -> ContentNode:
    return ContentNode(kind="comment", comment_style=style, text=text)


def new_django_tag_node(tag: str = "include", header: str = "") -> ContentNode:
    return ContentNode(kind="django_tag", tag=tag, header=header)


def new_django_block_node(tag: str = "if", header: str = "condition") -> ContentNode:
    node = ContentNode(kind="django_block", tag=tag, header=header,
                        children=[new_text_node("\n")])
    return node


def new_element_content_node(tag: str = "div") -> ContentNode:
    void = tag.lower() in VOID_ELEMENTS
    return ContentNode(kind="element", tag=tag, void=void,
                        children=[] if void else [new_text_node("")])
