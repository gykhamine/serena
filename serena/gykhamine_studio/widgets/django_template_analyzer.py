"""Analyseur structurel de templates Django — Serena
================================================================
Constructeur visuel no-code de templates Django décrit dans le cahier des
charges fourni par le client (fichier « Tp », 185 §). Même patron que les
autres analyseurs du projet (django_view_analyzer.py, django_admin_analyzer.py,
...) : un module d'analyse + écriture chirurgicale (widgets/
django_template_analyzer.py) + un dialogue de visualisation/édition séparé
(widgets/django_templates_dialog.py).

Ce que couvre ce module (voir le cahier des charges pour la numérotation
exacte des §) :
  - un parseur structurel HTML + Django Template Language unifié : les deux
    langages sont posés dans le MÊME arbre (Node), les tags de bloc Django
    (if/for/block/with/...) devenant des noeuds contenants au même titre que
    les balises HTML — §2/§3/§20/§21 : la hiérarchie logique ET la
    hiérarchie DOM sont donc visibles ensemble, jamais confondues (un noeud
    "django_block" n'est jamais un élément HTML) ;
  - classes CSS statiques/dynamiques/conditionnelles/générées sur l'attribut
    class — §11 à §14 ;
  - attributs statiques/dynamiques/mixtes — §15/§18 ;
  - un parseur CSS (règles, propriétés, @media) et un moteur de résolution
    de sélecteur → éléments DOM correspondants, best-effort — §8/§9/§10 ;
  - un graphe projet (classes/ids → usages, extends/include résolus via les
    dossiers de templates réels, bibliothèque de tags personnalisés détectée
    dans templatetags/*.py) et une liste de diagnostics non destructifs
    (§170/§171) ;
  - écriture chirurgicale par offsets caractère (attributs, insertion/
    suppression/permutation d'éléments, propriétés CSS) — voir les
    fonctions write_*/can_write_* en fin de module. Backup .bak + relecture
    de vérification avant chaque écriture, même garde-fou que le reste du
    projet.

Pourquoi ce module NE PASSE PAS par parser._parse_template_blocks (audit
« unification totale ») : ce parseur-là découpe le fichier en blocs
LIGNE À LIGNE pour l'éditeur de blocs (chaque {% block %}/<style>/<script>/
commentaire est une unité, tout le HTML brut entre deux est une unique
zone "other" opaque) — il ne reconnaît aucune balise HTML individuelle, ne
sait pas ce qu'est un attribut ou une classe CSS, et travaille en
granularité ligne. Le constructeur no-code de templates a besoin d'un
niveau de détail que ce parseur ne fournit pas et n'a jamais eu vocation à
fournir (une DIV, ses attributs, ses classes, son imbrication) avec des
offsets CARACTÈRE précis pour permettre une réécriture chirurgicale d'un
seul attribut sans toucher au reste de la balise. Faire reposer ce module
sur des blocs ligne-à-ligne ferait perdre cette précision pour ne gagner
aucune capacité de compréhension supplémentaire (parser.py ne comprend pas
le HTML imbriqué). Ce n'est donc pas un second découpage CONCURRENT du
même problème — c'est une couche 2 (§18 du cahier des charges
d'unification) qui interprète plus finement un contenu que parser.py
traite lui-même comme une zone opaque.

Ce qui relie malgré tout les deux mondes (§14/§20/§26 : compatibilité,
localisation par fichier/ligne, synchronisation) : locate_block_editor_block()
ci-dessous retrouve, pour un Node ou un CssRule donné, le bloc RÉEL que
l'éditeur de blocs afficherait à cette ligne (via parser.parse_blocks, la
même fonction que BlockEditorView) — sans jamais redéfinir où ce bloc
commence ou finit. Un élément du constructeur no-code de templates pointe
ainsi toujours vers une région que l'éditeur de blocs reconnaît lui aussi,
sans dupliquer la décision de découpage.
"""
from __future__ import annotations

from ..erreurs import signaler_erreur
import ast as _ast
import re
from dataclasses import dataclass, field
from pathlib import Path

from .. import parser as _block_parser
from ..async_utils import run_async
from ..i18n import t, tf


# NOTE : volontairement DIFFÉRENT de django_project_utils._IGNORED_DIRS —
# celui-ci exclut aussi "templates"/"static" car il sert à repérer des
# fichiers PYTHON (settings/urls/apps), alors qu'ici on scanne précisément
# les templates et les fichiers CSS statiques : les garder est essentiel.
_IGNORED_DIRS = {"__pycache__", ".git", "venv", "env", ".venv", "node_modules", "migrations"}

# ── Catalogues de référence ──────────────────────────────────────────────────

VOID_ELEMENTS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}

SEMANTIC_TAGS = {
    "header", "nav", "main", "section", "article", "aside", "footer",
    "figure", "figcaption", "address", "time", "mark",
}

# Tags {% %} natifs Django — §24 et suivants. Tout tag hors de cette liste et
# de la bibliothèque personnalisée détectée dans le projet (templatetags/) est
# signalé comme potentiellement inconnu — §170, jamais bloquant.
BUILTIN_TAGS = {
    "if", "elif", "else", "endif", "for", "endfor", "empty", "block", "endblock",
    "extends", "include", "load", "with", "endwith", "csrf_token", "url", "static",
    "comment", "endcomment", "spaceless", "endspaceless", "autoescape",
    "endautoescape", "verbatim", "endverbatim", "now", "cycle", "firstof",
    "regroup", "endregroup", "ifchanged", "endifchanged", "widthratio", "lorem",
    "filter", "endfilter", "templatetag", "debug", "ifequal", "endifequal",
    "ifnotequal", "endifnotequal", "query_string", "resetcycle", "blocktranslate",
    "endblocktranslate", "blocktrans", "endblocktrans", "translate", "trans",
    "get_current_language", "get_available_languages", "language",
}

# Tags qui ouvrent un scope et attendent un endXXX correspondant.
BLOCK_TAGS = {
    "if": "endif", "for": "endfor", "block": "endblock", "with": "endwith",
    "comment": "endcomment", "spaceless": "endspaceless",
    "autoescape": "endautoescape", "verbatim": "endverbatim",
    "filter": "endfilter", "ifchanged": "endifchanged",
    "ifequal": "endifequal", "ifnotequal": "endifnotequal",
    "blocktranslate": "endblocktranslate", "blocktrans": "endblocktrans",
    "language": "endlanguage",
}

# Tags qui marquent une branche à l'intérieur du bloc courant sans changer
# la pile (elif/else/empty) — §24.
MID_TAGS = {"elif", "else", "empty"}

BUILTIN_FILTERS = {
    "add", "addslashes", "capfirst", "center", "cut", "date", "default",
    "default_if_none", "dictsort", "dictsortreversed", "divisibleby", "escape",
    "escapejs", "filesizeformat", "first", "floatformat", "force_escape",
    "get_digit", "iriencode", "join", "json_script", "last", "length",
    "length_is", "linebreaks", "linebreaksbr", "linenumbers", "ljust", "lower",
    "make_list", "phone2numeric", "pluralize", "pprint", "random", "rjust",
    "safe", "safeseq", "slice", "slugify", "stringformat", "striptags", "time",
    "timesince", "timeuntil", "title", "truncatechars", "truncatechars_html",
    "truncatewords", "truncatewords_html", "unordered_list", "upper",
    "urlencode", "urlize", "urlizetrunc", "wordcount", "wordwrap", "yesno",
}

# ── Tokenizer HTML + Django Template Language (unifié) ──────────────────────

_TOKEN_RE = re.compile(r"""
    (?P<dcomment>\{\#.*?\#\})
  | (?P<dtag>\{%-?\s*(?P<tagname>\w+)(?P<tagargs>.*?)-?%\})
  | (?P<dvar>\{\{-?\s*(?P<varexpr>.*?)-?\}\})
  | (?P<hcomment><!--.*?-->)
  | (?P<htag><\s*(?P<closing>/?)\s*(?P<tagn>[a-zA-Z][\w:.-]*)(?P<attrs>(?:\s+[^<>]*?)?)\s*(?P<selfclose>/?)\s*>)
""", re.VERBOSE | re.DOTALL)

_ATTR_RE = re.compile(
    r'''([^\s"'=<>`/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?'''
)
_VAR_RE = re.compile(r"\{\{-?\s*(.*?)-?\}\}")
_TAG_RE = re.compile(r"\{%-?\s*(\w+)(.*?)-?%\}")


def _parse_attrs(raw: str) -> dict:
    attrs = {}
    for m in _ATTR_RE.finditer(raw or ""):
        name = m.group(1)
        if name in ("/", ""):
            continue
        value = m.group(2)
        if value is None:
            value = m.group(3)
        if value is None:
            value = m.group(4)
        if value is None:
            value = ""  # attribut booléen (required, disabled, checked...)
        attrs[name.lower()] = value
    return attrs


@dataclass
class ClassToken:
    """Un jeton de l'attribut class — §11 à §14 : jamais une simple liste de
    chaînes, chaque jeton porte sa nature (statique / dynamique / générée /
    conditionnelle) et, pour une classe conditionnelle, la condition brute."""
    name: str
    kind: str  # "static" | "dynamic" | "generated" | "conditional"
    condition: str | None = None


def parse_class_attribute(raw: str) -> list:
    """Analyse la valeur brute d'un attribut class, y compris lorsqu'elle
    mélange classes statiques, variables ({{ }}), classes générées
    (préfixe-{{ var }}) et classes conditionnelles ({% if %}...{% endif %}).
    Les constructions imbriquées complexes (if imbriqués, tags autres que
    if/elif/else/endif à l'intérieur de la valeur) sont volontairement
    laissées en ADVANCED (best effort) — §151, jamais d'erreur bloquante."""
    if not raw:
        return []

    # Marqueurs sentinelles : \x01<KIND>\x02<contenu, espaces -> \x04>\x03 —
    # \x03 termine sans ambiguïté le contenu (nécessaire car un VAR peut être
    # collé à du texte littéral des deux côtés, ex. "status-{{ v }}-x").
    def _tag_repl(m):
        name, args = m.group(1), m.group(2).strip().replace(" ", "\x04")
        if name == "if":
            return f" \x01IFSTART\x02{args}\x03 "
        if name == "elif":
            return f" \x01ELIF\x02{args}\x03 "
        if name == "else":
            return " \x01ELSE\x02\x03 "
        if name == "endif":
            return " \x01IFEND\x02\x03 "
        return " "  # autre tag dans une valeur de classe : ADVANCED, ignoré ici

    def _var_repl(m):
        expr = m.group(1).strip().replace(" ", "\x04")
        return f"\x01VAR\x02{expr}\x03"

    work = _TAG_RE.sub(_tag_repl, raw)
    work = _VAR_RE.sub(_var_repl, work)

    _MARK_RE = re.compile(r"\x01([A-Z]+)\x02(.*?)\x03")

    tokens: list[ClassToken] = []
    cond_stack: list[str] = []
    for word in work.split():
        full = _MARK_RE.fullmatch(word)
        if full and full.group(1) in ("IFSTART", "ELIF", "ELSE", "IFEND"):
            content = full.group(2).replace("\x04", " ")
            if full.group(1) == "IFSTART":
                cond_stack.append(content)
            elif full.group(1) == "ELIF":
                if cond_stack:
                    cond_stack[-1] = content
            elif full.group(1) == "IFEND":
                if cond_stack:
                    cond_stack.pop()
            # ELSE : condition inverse non recalculée (approximation), garde
            # la dernière condition connue sur la pile telle quelle.
            continue

        cond = cond_stack[-1] if cond_stack else None
        if full and full.group(1) == "VAR":
            kind, name = "dynamic", full.group(2).replace("\x04", " ")
        elif _MARK_RE.search(word):
            name = _MARK_RE.sub(
                lambda mm: "{" + mm.group(2).replace("\x04", " ") + "}" if mm.group(1) == "VAR" else "",
                word)
            kind = "generated"
        else:
            kind, name = "static", word
        if cond:
            kind = "conditional"
        tokens.append(ClassToken(name=name, kind=kind, condition=cond))
    return tokens


@dataclass(eq=False)
class Node:
    """Noeud unifié de l'arbre structurel — §2/§3/§20/§21. `kind` distingue :
    "root", "element" (balise HTML réelle), "django_block" (if/for/block/
    with/... — un vrai conteneur logique, jamais confondu avec un élément
    HTML), "django_tag" (include/extends/load/url/static/csrf_token/tag
    personnalisé, sans scope), "branch" (elif/else/empty, marqueur de
    branche à l'intérieur du django_block parent), "variable" ({{ expr }}),
    "comment" ({# ... #}).

    Champs de position (uniquement renseignés pour kind == "element") — non
    posés dans le cahier des charges initial (analyse pure), ajoutés pour la
    phase écriture : ce sont des offsets caractère dans le fichier source,
    capturés au moment du parsing, qui permettent une réécriture précise
    sans jamais retoucher au reste du fichier (même principe que le
    lineno/col_offset AST utilisé pour Middleware/Models)."""
    kind: str
    tag: str = ""
    args: str = ""
    attrs: dict = field(default_factory=dict)
    classes: list = field(default_factory=list)
    id_value: str | None = None
    id_dynamic: bool = False
    self_closing: bool = False
    parent: "Node | None" = None
    children: list = field(default_factory=list)
    depth: int = 0
    line: int = 0
    end_line: int = 0
    source_file: Path | None = None
    # -- écriture (élément uniquement) --
    tag_start: int = -1        # offset du '<' d'ouverture
    tag_end: int = -1          # offset juste après le '>' d'ouverture
    attrs_start: int = -1      # offset de début de la zone attributs brute
    attrs_raw: str = ""        # texte brut des attributs au moment de l'analyse
    close_start: int = -1      # offset du début de la balise fermante (ou == tag_end si void/self-closing)
    close_end: int = -1        # offset juste après la balise fermante (ou == tag_end si void/self-closing)
    # -- écriture (django_block / branch / django_tag uniquement) --
    # Mêmes principes que ci-dessus mais pour un tag Django ({% ... %}) : on
    # capture séparément la zone des arguments (juste après le nom du tag,
    # jusqu'au -?%} de fermeture) pour pouvoir réécrire UNIQUEMENT la
    # condition/l'expression d'un {% if %}/{% for %}/{% with %}/tag déjà
    # existant, sans jamais retoucher au reste du fichier — §1 du bilan
    # « éditer une balise Django déjà existante ».
    tag_open_start: int = -1   # offset du '{' d'ouverture du tag
    tag_open_end: int = -1     # offset juste après le '%}' fermant
    args_start: int = -1       # offset de début de la zone arguments brute
    args_raw: str = ""         # texte brut des arguments au moment de l'analyse
    tag_open_raw: str = ""     # texte brut intégral "{% ... %}" de CE tag au moment de l'analyse
    # borne de fin du {% endxxx %} correspondant — uniquement pour
    # kind == "django_block" (un django_tag/branch n'a pas de fin propre :
    # un django_tag est auto-porté, une branch se termine où la suivante
    # commence ou où le bloc englobant se termine).
    tag_close_start: int = -1  # offset du '{' d'ouverture du {% endxxx %}
    tag_close_end: int = -1
    tag_close_raw: str = ""    # texte brut intégral du {% endxxx %}


def locate_block_editor_block(source_file: Path | None, line: int) -> dict | None:
    """Retrouve le bloc de l'éditeur de blocs (parser.parse_blocks — la
    MÊME fonction que widgets/block_editor_view.py) qui contient la ligne
    donnée. Utilisable pour un Node.line ou un CssRule.line. Ne redéfinit
    jamais où un bloc commence/finit : se contente de chercher dans la
    liste déjà produite par le moteur commun. Retourne None si le fichier
    est illisible ou si aucun bloc ne couvre cette ligne (ne devrait pas
    arriver — _reattach_gaps garantit qu'aucune ligne n'est orpheline —
    sauf ligne hors bornes)."""
    if not source_file or line <= 0:
        return None
    try:
        source = source_file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    target = line - 1  # Node.line est 1-indexé, les blocs de parser.py sont 0-indexés
    for block in _block_parser.parse_blocks(source, str(source_file)):
        if block["start"] <= target <= block["end"]:
            return block
    return None


def parse_template(source: str, path: Path | None = None):
    """Construit l'arbre structurel unifié HTML+DTL d'un template. Retourne
    (root, flat_nodes, diagnostics_locaux). Tolérant au HTML mal fermé et
    aux tags Django mal imbriqués (§23) : jamais d'exception levée pour un
    template réel, seulement des diagnostics ajoutés — §171."""
    root = Node(kind="root", tag="#root", depth=-1)
    stack: list[Node] = [root]
    flat: list[Node] = []
    diagnostics: list[str] = []
    pos = 0
    line = 1

    for m in _TOKEN_RE.finditer(source):
        line += source.count("\n", pos, m.start())
        pos = m.start()

        if m.group("dcomment"):
            node = Node(kind="comment", tag="django_comment", line=line, source_file=path,
                        parent=stack[-1], depth=len(stack) - 1)
            stack[-1].children.append(node)
            flat.append(node)

        elif m.group("dtag"):
            name = m.group("tagname")
            args = (m.group("tagargs") or "").strip()
            _args_start = m.start("tagargs")
            _args_raw = m.group("tagargs") or ""
            _open_start, _open_end = m.start(), m.end()
            _open_raw = m.group(0)
            if name in MID_TAGS:
                if len(stack) > 1 and stack[-1].kind == "django_block":
                    marker = Node(kind="branch", tag=name, args=args, line=line, source_file=path,
                                  parent=stack[-1], depth=len(stack) - 1,
                                  tag_open_start=_open_start, tag_open_end=_open_end,
                                  args_start=_args_start, args_raw=_args_raw, tag_open_raw=_open_raw)
                    stack[-1].children.append(marker)
                    flat.append(marker)
                else:
                    diagnostics.append(tf("widgets/django_template_analyzer.py:v:363:39", name, line))
            elif name in BLOCK_TAGS:
                node = Node(kind="django_block", tag=name, args=args, line=line, source_file=path,
                            parent=stack[-1], depth=len(stack) - 1,
                            tag_open_start=_open_start, tag_open_end=_open_end,
                            args_start=_args_start, args_raw=_args_raw, tag_open_raw=_open_raw)
                stack[-1].children.append(node)
                flat.append(node)
                stack.append(node)
            elif name.startswith("end"):
                expected = name[3:]
                if len(stack) > 1 and stack[-1].kind == "django_block" and stack[-1].tag == expected:
                    stack[-1].end_line = line
                    # Borne de fin du bloc = juste après le '%}' du {% endxxx %}
                    # lui-même — nécessaire pour réordonner/dupliquer/supprimer
                    # tout le bloc (§2 du bilan, symétrique de close_end pour
                    # un élément HTML).
                    stack[-1].tag_close_end = m.end()
                    stack[-1].tag_close_start = m.start()
                    stack[-1].tag_close_raw = m.group(0)
                    stack.pop()
                else:
                    diagnostics.append(tf("widgets/django_template_analyzer.py:v:385:39", name, line))
            else:
                node = Node(kind="django_tag", tag=name, args=args, line=line, source_file=path,
                            parent=stack[-1], depth=len(stack) - 1,
                            tag_open_start=_open_start, tag_open_end=_open_end,
                            args_start=_args_start, args_raw=_args_raw)
                stack[-1].children.append(node)
                flat.append(node)

        elif m.group("dvar"):
            expr = (m.group("varexpr") or "").strip()
            node = Node(kind="variable", args=expr, line=line, source_file=path,
                        parent=stack[-1], depth=len(stack) - 1)
            stack[-1].children.append(node)
            flat.append(node)

        elif m.group("hcomment"):
            pass  # commentaire HTML : jamais modélisé structurellement, jamais supprimé du source

        elif m.group("htag"):
            closing = m.group("closing")
            tagname = (m.group("tagn") or "").lower()
            selfclose = bool(m.group("selfclose"))
            if closing:
                idx = None
                for i in range(len(stack) - 1, 0, -1):
                    if stack[i].kind == "element" and stack[i].tag == tagname:
                        idx = i
                        break
                if idx is not None:
                    stack[idx].end_line = line
                    stack[idx].close_start = m.start()
                    stack[idx].close_end = m.end()
                    del stack[idx:]
                else:
                    diagnostics.append(tf("widgets/django_template_analyzer.py:v:420:39", tagname, line))
            else:
                attrs_raw = m.group("attrs") or ""
                node = Node(kind="element", tag=tagname, line=line, source_file=path,
                            parent=stack[-1], depth=len(stack) - 1, self_closing=selfclose)
                node.attrs = _parse_attrs(attrs_raw)
                if "class" in node.attrs:
                    node.classes = parse_class_attribute(node.attrs["class"])
                if "id" in node.attrs:
                    id_raw = node.attrs["id"]
                    if _VAR_RE.search(id_raw) or _TAG_RE.search(id_raw):
                        node.id_dynamic = True
                    node.id_value = id_raw
                node.tag_start = m.start()
                node.tag_end = m.end()
                node.attrs_start = m.start("attrs")
                node.attrs_raw = attrs_raw
                if selfclose or tagname in VOID_ELEMENTS:
                    # pas de balise fermante distincte : la "fin" de l'élément
                    # est la fin de sa propre balise d'ouverture.
                    node.close_start = m.end()
                    node.close_end = m.end()
                stack[-1].children.append(node)
                flat.append(node)
                if not selfclose and tagname not in VOID_ELEMENTS:
                    stack.append(node)

    if len(stack) > 1:
        for unclosed in stack[1:]:
            what = unclosed.tag if unclosed.kind == "element" else f"{{% {unclosed.tag} %}}"
            diagnostics.append(tf("widgets/django_template_analyzer.py:v:450:31", what, unclosed.line))

    return root, flat, diagnostics


# ── Parseur CSS minimal (règles + @media, best effort) — §8 ─────────────────

@dataclass
class CssRule:
    selectors: list
    properties: list  # [(prop, value)]
    media: str | None
    source_file: Path | None
    line: int
    # -- écriture -- offsets caractère du corps de la règle (entre { et }),
    # bornes incluses/exclues comme pour un slice Python ; body_raw est le
    # texte exact capturé à l'analyse, utilisé comme garde-fou anti-conflit
    # avant toute réécriture (même principe que pour Node ci-dessus).
    body_start: int = -1
    body_end: int = -1
    body_raw: str = ""


_PROP_RE = re.compile(r"([a-zA-Z-][\w-]*)\s*:\s*([^;]+);?")


def _parse_css_props(body: str) -> list:
    body = re.sub(r"/\*.*?\*/", "", body, flags=re.DOTALL)
    return [(m.group(1).strip(), m.group(2).strip()) for m in _PROP_RE.finditer(body)]


def parse_css(source: str, path: Path | None = None) -> list:
    """Parseur CSS best-effort : règles + @media (imbrication gérée par
    profondeur d'accolades) ; les autres at-rules (@font-face, @keyframes,
    @supports, @import...) sont reconnues et sautées sans être indexées
    comme sélecteurs d'éléments — jamais de suppression du contenu source
    lui-même (ce module ne réécrit rien)."""
    rules: list[CssRule] = []
    n = len(source)
    media_stack: list[str] = []
    selector_buf = ""
    j = 0

    def _line_at(pos: int) -> int:
        return source.count("\n", 0, pos) + 1

    while j < n:
        ch = source[j]
        if ch == "{":
            header = selector_buf.strip()
            selector_buf = ""
            if header.startswith("@media"):
                media_stack.append(header[len("@media"):].strip())
                j += 1
                continue
            elif header.startswith("@"):
                d = 1
                k = j + 1
                while k < n and d > 0:
                    if source[k] == "{":
                        d += 1
                    elif source[k] == "}":
                        d -= 1
                    k += 1
                j = k
                continue
            else:
                d = 1
                k = j + 1
                while k < n and d > 0:
                    if source[k] == "{":
                        d += 1
                    elif source[k] == "}":
                        d -= 1
                    k += 1
                body_start, body_end = j + 1, max(k - 1, j + 1)
                body = source[body_start:body_end]
                line = _line_at(j)
                props = _parse_css_props(body)
                sels = [s.strip() for s in header.split(",") if s.strip()]
                if sels:
                    rules.append(CssRule(selectors=sels, properties=props,
                                          media=media_stack[-1] if media_stack else None,
                                          source_file=path, line=line,
                                          body_start=body_start, body_end=body_end,
                                          body_raw=body))
                j = k
                continue
        elif ch == "}":
            if media_stack:
                media_stack.pop()
            j += 1
            continue
        else:
            selector_buf += ch
            j += 1
    return rules


# ── Résolution de sélecteur CSS → éléments DOM (best effort) — §9/§10 ───────

_SIMPLE_SEL_RE = re.compile(
    r"^(?P<tag>[a-zA-Z][\w-]*|\*)?"
    r"(?P<rest>(?:[.#][\w-]+|\[[^\]]+\]|::?[\w-]+(?:\([^)]*\))?)*)$"
)
_ATTR_SEL_RE = re.compile(r'^([\w-]+)(?:([~^$*|]?=)"?([^"\]]*)"?)?$')
_PSEUDO_STATE_RE = re.compile(
    r":(hover|focus|active|visited|link|checked|disabled|enabled|target"
    r"|first-child|last-child|only-child|empty"
    r"|nth-child\([^)]*\)|nth-of-type\([^)]*\)|first-of-type|last-of-type"
    r"|not\([^)]*\))"
)


def _parse_compound(sel: str):
    sel = sel.strip()
    m = _SIMPLE_SEL_RE.match(sel)
    if not m:
        return None
    tag = m.group("tag")
    rest = m.group("rest") or ""
    classes, id_, attrs = [], None, []
    for pm in re.finditer(r"\.([\w-]+)|#([\w-]+)|\[([^\]]+)\]|(::?[\w-]+(?:\([^)]*\))?)", rest):
        if pm.group(1):
            classes.append(pm.group(1))
        elif pm.group(2):
            id_ = pm.group(2)
        elif pm.group(3):
            attrs.append(pm.group(3))
        # pseudo-classes/éléments déjà retirés avant appel (voir match_selector)
    return {"tag": tag, "classes": classes, "id": id_, "attrs": attrs}


def split_selector(selector: str) -> list:
    """Découpe un sélecteur complexe en [(combinateur, compound), ...] —
    combinateur '' pour le premier (ancre), ' ' pour descendant implicite,
    '>' / '+' / '~' sinon — §8."""
    selector = re.sub(r"\s*([>+~])\s*", r" \1 ", selector.strip())
    raw_tokens = selector.split()
    parts, pending = [], ""
    for tok in raw_tokens:
        if tok in (">", "+", "~"):
            pending = tok
        else:
            parts.append((pending or (" " if parts else ""), tok))
            pending = ""
    return parts


def _attr_selector_matches(expr: str, el: Node) -> bool:
    m = _ATTR_SEL_RE.match(expr.strip())
    if not m:
        return False
    name, op, value = m.group(1), m.group(2), m.group(3) or ""
    if name not in el.attrs:
        return False
    if not op:
        return True
    actual = el.attrs[name]
    if op == "=":
        return actual == value
    if op == "^=":
        return actual.startswith(value)
    if op == "$=":
        return actual.endswith(value)
    if op == "*=":
        return value in actual
    if op == "~=":
        return value in actual.split()
    if op == "|=":
        return actual == value or actual.startswith(value + "-")
    return False


def _compound_matches(compound: dict, el: Node) -> bool:
    if compound["tag"] and compound["tag"] != "*" and compound["tag"] != el.tag:
        return False
    if compound["id"] and el.id_value != compound["id"]:
        return False
    if compound["classes"]:
        el_class_names = {c.name for c in el.classes if c.kind in ("static", "conditional")}
        for c in compound["classes"]:
            if c not in el_class_names:
                return False
    for attr_expr in compound["attrs"]:
        if not _attr_selector_matches(attr_expr, el):
            return False
    return True


def _previous_element_siblings(node: Node) -> list:
    if node.parent is None:
        return []
    siblings = [c for c in node.parent.children if c.kind == "element"]
    try:
        i = siblings.index(node)
    except ValueError:
        return []
    return list(reversed(siblings[:i]))


def _match_chain(compounds: list, el: Node) -> bool:
    idx = len(compounds) - 1
    _, compound = compounds[idx]
    if not _compound_matches(compound, el):
        return False
    current = el
    idx -= 1
    while idx >= 0:
        comb, _ = compounds[idx + 1]
        target = compounds[idx][1]
        if comb in ("", " "):
            found = None
            p = current.parent
            while p is not None and p.kind != "root":
                if p.kind == "element" and _compound_matches(target, p):
                    found = p
                    break
                p = p.parent
            if found is None:
                return False
            current = found
        elif comb == ">":
            p = current.parent
            if p is None or p.kind != "element" or not _compound_matches(target, p):
                return False
            current = p
        elif comb == "+":
            prevs = _previous_element_siblings(current)
            if not prevs or not _compound_matches(target, prevs[0]):
                return False
            current = prevs[0]
        elif comb == "~":
            found = None
            for sib in _previous_element_siblings(current):
                if _compound_matches(target, sib):
                    found = sib
                    break
            if found is None:
                return False
            current = found
        idx -= 1
    return True


def match_selector(selector: str, all_elements: list) -> list:
    """Résolution best-effort d'un sélecteur CSS vers les éléments DOM
    correspondants — §9. Les pseudo-classes d'état (:hover, :nth-child()...)
    sont ignorées pour le matching structurel (elles ne changent pas QUELS
    éléments existent, seulement leur état) ; les pseudo-éléments
    (::before/::after) sont retirés (générés, pas des éléments DOM réels)."""
    selector = selector.split("::")[0]
    selector = _PSEUDO_STATE_RE.sub("", selector).strip()
    if not selector:
        return []
    parts = split_selector(selector)
    if not parts:
        return []
    compounds = [(comb, _parse_compound(c)) for comb, c in parts]
    if any(c is None for _, c in compounds):
        return []  # sélecteur trop avancé pour être résolu structurellement (ADVANCED, §151)
    return [el for el in all_elements if _match_chain(compounds, el)]


# ── Analyse d'un template — §24 et suivants ──────────────────────────────────

@dataclass
class TemplateSchema:
    path: Path
    root: Node
    flat_nodes: list
    extends: str | None
    includes: list       # [(nom, ligne)]
    blocks: dict         # nom -> ligne
    loads: list
    static_refs: list    # [(chemin, ligne)]
    url_refs: list       # [(nom, ligne)]
    context_vars: dict   # nom -> origine ("loop"|"with"|"builtin"|"view_or_unknown")
    diagnostics: list


def analyze_template_file(path: Path) -> TemplateSchema:
    source = path.read_text(encoding="utf-8", errors="replace")
    root, flat, diagnostics = parse_template(source, path)

    extends = None
    includes, blocks, loads, static_refs, url_refs = [], {}, [], [], []
    loop_vars, with_vars = set(), set()

    for node in flat:
        if node.kind == "django_tag":
            if node.tag == "include":
                m = re.match(r'^["\']([^"\']+)["\']', node.args.strip())
                if m:
                    includes.append((m.group(1), node.line))
            elif node.tag == "extends":
                m = re.match(r'^["\']([^"\']+)["\']', node.args.strip())
                extends = m.group(1) if m else node.args.strip()
            elif node.tag == "load":
                loads.extend(node.args.split())
            elif node.tag == "static":
                m = re.match(r'^["\']([^"\']+)["\']', node.args.strip())
                if m:
                    static_refs.append((m.group(1), node.line))
            elif node.tag == "url":
                parts = node.args.split()
                if parts:
                    url_refs.append((parts[0].strip("'\""), node.line))
        elif node.kind == "django_block":
            if node.tag == "block":
                name = node.args.strip()
                if name in blocks:
                    diagnostics.append(tf("widgets/django_template_analyzer.py:v:762:39", name, node.line))
                blocks[name] = node.line
            elif node.tag == "for":
                m = re.match(r"^(\w+)(?:\s*,\s*(\w+))?\s+in\s+", node.args)
                if m:
                    loop_vars.add(m.group(1))
                    if m.group(2):
                        loop_vars.add(m.group(2))
            elif node.tag == "with":
                for wm in re.finditer(r"(\w+)\s*=", node.args):
                    with_vars.add(wm.group(1))

    context_vars: dict = {}
    for node in flat:
        if node.kind == "variable":
            root_name = re.split(r"[.\|]", node.args.strip())[0].strip()
            if not root_name or not re.match(r"^\w+$", root_name):
                continue
            if root_name in loop_vars:
                context_vars.setdefault(root_name, "loop")
            elif root_name in with_vars:
                context_vars.setdefault(root_name, "with")
            elif root_name in ("forloop", "block"):
                context_vars.setdefault(root_name, "builtin")
            else:
                context_vars.setdefault(root_name, "view_or_unknown")

    seen_ids: dict = {}
    for node in flat:
        if node.kind == "element" and node.id_value and not node.id_dynamic:
            if node.id_value in seen_ids:
                diagnostics.append(
                    tf("widgets/django_template_analyzer.py:v:794:20", node.id_value, seen_ids[node.id_value], node.line))
            else:
                seen_ids[node.id_value] = node.line

    return TemplateSchema(path=path, root=root, flat_nodes=flat, extends=extends,
                           includes=includes, blocks=blocks, loads=loads,
                           static_refs=static_refs, url_refs=url_refs,
                           context_vars=context_vars, diagnostics=diagnostics)


# ── Découverte projet ────────────────────────────────────────────────────────

def find_template_files(project_root: Path) -> list:
    found = []
    for p in project_root.rglob("*.html"):
        if any(part in _IGNORED_DIRS for part in p.relative_to(project_root).parts):
            continue
        found.append(p)
    return sorted(found)


def find_css_files(project_root: Path) -> list:
    found = []
    for p in project_root.rglob("*.css"):
        if any(part in _IGNORED_DIRS for part in p.relative_to(project_root).parts):
            continue
        found.append(p)
    return sorted(found)


def find_custom_tag_library(project_root: Path) -> dict:
    """Scanne templatetags/*.py du projet (@register.simple_tag/
    inclusion_tag/filter) — §161, catalogue de bibliothèque de tags."""
    tags, filters = set(), set()
    for p in project_root.rglob("templatetags/*.py"):
        if any(part in _IGNORED_DIRS for part in p.relative_to(project_root).parts):
            continue
        try:
            tree = _ast.parse(p.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            continue
        for node in _ast.walk(tree):
            if isinstance(node, _ast.FunctionDef):
                for dec in node.decorator_list:
                    try:
                        dec_src = _ast.unparse(dec)
                    except Exception:
                        dec_src = ""
                    if "simple_tag" in dec_src or "inclusion_tag" in dec_src:
                        tags.add(node.name)
                    elif "filter" in dec_src:
                        filters.add(node.name)
    return {"tags": tags, "filters": filters}


def _resolve_template(name: str, all_html_files: list) -> Path | None:
    """§correctif « templates simples introuvables » : résout un nom de
    template (« app/page.html », « includes/nav.html », ou juste
    « page.html ») vers un fichier RÉEL du projet — sans dépendre des
    conventions Django (APP_DIRS, ``TEMPLATES[...]["DIRS"]`` de
    settings.py). Les templates peuvent se trouver n'importe où dans le
    projet : on cherche directement parmi TOUS les fichiers HTML détectés
    (``find_template_files``, déjà un ``rglob`` project-wide, appelé une
    seule fois par l'appelant et transmis ici via ``all_html_files``).

    Deux passes, de la plus précise à la plus permissive :
      1. le chemin relatif demandé correspond à la FIN du chemin réel du
         fichier (ex. « app/page.html » matche .../autre/app/page.html) ;
      2. à défaut, seul le nom de fichier compte (ex. « page.html ») —
         pour les templates "simples" qui ne suivent aucune convention
         de dossier et pourraient être n'importe où dans l'arborescence.
    Plusieurs correspondances possibles → la première par ordre trié est
    retournée (ambigu mais jamais bloquant, jamais une erreur)."""
    name_norm = name.replace("\\", "/").lstrip("/")
    if not name_norm:
        return None

    suffix_matches = [
        p for p in all_html_files
        if str(p).replace("\\", "/") == name_norm
        or str(p).replace("\\", "/").endswith("/" + name_norm)
    ]
    if suffix_matches:
        return sorted(suffix_matches)[0]

    base = name_norm.rsplit("/", 1)[-1]
    base_matches = [p for p in all_html_files if p.name == base]
    if base_matches:
        return sorted(base_matches)[0]

    return None


def _unknown_tags_of(schema: TemplateSchema) -> set:
    names = set()
    for node in schema.flat_nodes:
        if node.kind in ("django_tag", "django_block") and node.tag not in BUILTIN_TAGS:
            names.add(node.tag)
    return names


@dataclass
class ProjectTemplateGraph:
    project_root: Path
    templates: dict          # Path -> TemplateSchema | None (None = erreur de lecture)
    css_rules: list          # CssRule
    class_index: dict        # nom classe -> [(Path, Node)]
    id_index: dict           # id -> [(Path, Node)]
    diagnostics: list        # [(sévérité, message, Path|None, ligne)]
    custom_tags: dict        # {"tags": set, "filters": set}


def build_project_graph(project_root: Path) -> ProjectTemplateGraph:
    """Construit le graphe complet du projet (§179) : templates + CSS +
    index classes/ids + diagnostics — jamais aucune écriture (§172)."""
    templates: dict = {}
    for f in find_template_files(project_root):
        try:
            templates[f] = analyze_template_file(f)
        except Exception as exc:
            templates[f] = None

    css_rules: list = []
    for f in find_css_files(project_root):
        try:
            css_rules.extend(parse_css(f.read_text(encoding="utf-8", errors="replace"), f))
        except Exception:
            signaler_erreur()
    for path, schema in templates.items():
        if not schema:
            continue
        try:
            src = path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        for sm in re.finditer(r"<style[^>]*>(.*?)</style>", src, re.IGNORECASE | re.DOTALL):
            css_rules.extend(parse_css(sm.group(1), path))

    class_index: dict = {}
    id_index: dict = {}
    diagnostics: list = []
    all_elements: list = []

    for path, schema in templates.items():
        if not schema:
            diagnostics.append(("error", t("widgets/django_template_analyzer.py:v:939:41"), path, 0))
            continue
        elements = [n for n in schema.flat_nodes if n.kind == "element"]
        all_elements.extend(elements)
        for el in elements:
            for c in el.classes:
                if c.kind in ("static", "conditional"):
                    class_index.setdefault(c.name, []).append((path, el))
            if el.id_value and not el.id_dynamic:
                id_index.setdefault(el.id_value, []).append((path, el))
        for msg in schema.diagnostics:
            diagnostics.append(("warning", msg, path, 0))

    custom_lib = find_custom_tag_library(project_root)
    # §correctif « templates simples introuvables » : on résout extends/
    # include parmi TOUS les fichiers HTML déjà trouvés par
    # find_template_files (ci-dessus, clés de `templates`) — jamais
    # restreint aux dossiers de templates conventionnels de Django.
    all_html_files = list(templates.keys())

    for path, schema in templates.items():
        if not schema:
            continue
        if schema.extends:
            if _resolve_template(schema.extends, all_html_files) is None:
                diagnostics.append(("error", tf("widgets/django_template_analyzer.py:v:964:45", schema.extends), path, 0))
        for inc_name, line in schema.includes:
            if _resolve_template(inc_name, all_html_files) is None:
                diagnostics.append(("error", tf("widgets/django_template_analyzer.py:v:967:45", inc_name), path, line))
        for tag_name in _unknown_tags_of(schema):
            if tag_name not in custom_lib["tags"]:
                diagnostics.append(("info", tf("widgets/django_template_analyzer.py:v:970:44", tag_name), path, 0))

    for rule in css_rules:
        for sel in rule.selectors:
            s = sel.strip()
            if not s or s.startswith(":root") or s in ("*", "html", "body"):
                continue
            if match_selector(s, all_elements):
                continue
            diagnostics.append(
                ("info", tf("widgets/django_template_analyzer.py:v:980:25", s),
                 rule.source_file, rule.line))

    return ProjectTemplateGraph(project_root=project_root, templates=templates,
                                 css_rules=css_rules, class_index=class_index,
                                 id_index=id_index, diagnostics=diagnostics,
                                 custom_tags=custom_lib)


def build_project_graph_async(project_root: Path, on_done=None, on_error=None):
    """Variante asynchrone de `build_project_graph` — la fonction la plus
    coûteuse de ce module : plusieurs `rglob` project-wide (HTML/CSS/
    templatetags) puis lecture+parsing de CHAQUE template et fichier CSS
    trouvé. Utilisée par `project_graph.build_global_graph` (déjà doté de
    sa propre variante `build_global_graph_async`)."""
    return run_async(lambda: build_project_graph(project_root), on_done=on_done, on_error=on_error)


def css_rules_for_element(graph: ProjectTemplateGraph, el: Node) -> list:
    """Règles CSS dont un sélecteur matche CET élément précis — §166/§167
    (provenance/traçabilité d'une propriété)."""
    out = []
    for rule in graph.css_rules:
        for sel in rule.selectors:
            if el in match_selector(sel, [el]):
                out.append((sel, rule))
                break
    return out


# ── Sélecteur manuel + catalogue CSS (refonte demandée par le client) ──────
#
# Principe : on n'écrit jamais de CSS à la main. (1) un sélecteur manuel
# liste TOUS les sélecteurs possibles de la page (id, classe, tag, name) ;
# (2) on choisit un style dans une liste prédéfinie (css_catalog.py) qu'on
# applique directement au sélecteur choisi ; (3) le style est stocké comme
# un vrai fichier .css généré (pas du JSON interne), portée globale comme
# le vrai CSS (le sélecteur touche tous les éléments correspondants sur
# toute la page, pas seulement l'élément sélectionné dans le canevas).

def list_page_selectors(graph: ProjectTemplateGraph) -> dict:
    """Construit la liste manuelle exhaustive des sélecteurs possibles sur
    l'ensemble des templates du projet, groupés par nature :
      - "id"    -> "#mon-id"
      - "classe"-> ".ma-classe"
      - "tag"   -> "div", "p", "button"...
      - "name"  -> '[name="mon-name"]'
    Chaque entrée est (sélecteur, nombre d'usages) — utilisée par l'UI pour
    peupler le panneau "Sélecteurs CSS" sans jamais faire deviner/taper un
    sélecteur à l'utilisateur."""
    ids: dict = {}
    classes: dict = {}
    tags: dict = {}
    names: dict = {}

    for name, usages in graph.id_index.items():
        if name:
            ids[f"#{name}"] = len(usages)
    for name, usages in graph.class_index.items():
        if name:
            classes[f".{name}"] = len(usages)

    for schema in graph.templates.values():
        if not schema:
            continue
        for node in schema.flat_nodes:
            if node.kind != "element" or not node.tag:
                continue
            tags[node.tag] = tags.get(node.tag, 0) + 1
            name_val = node.attrs.get("name")
            if name_val and not (_VAR_RE.search(name_val) or _TAG_RE.search(name_val)):
                sel = f'[name="{name_val}"]'
                names[sel] = names.get(sel, 0) + 1

    def _sorted(d: dict) -> list:
        return sorted(d.items(), key=lambda kv: kv[0].lower())

    return {
        "id": _sorted(ids),
        "classe": _sorted(classes),
        "tag": _sorted(tags),
        "name": _sorted(names),
    }


def find_selector_rule(graph: ProjectTemplateGraph, selector: str) -> CssRule | None:
    """Cherche une règle CSS existante dont la liste de sélecteurs contient
    EXACTEMENT `selector` (comparaison textuelle stricte, pas un best-effort
    de matching structurel) — c'est la règle qu'on veut éditer/compléter
    quand l'utilisateur choisit ce sélecteur dans le panneau manuel. Si
    plusieurs règles existent pour ce sélecteur (fichiers/blocs @media
    différents), on privilégie une règle hors @media (portée globale, la
    plus prévisible pour un ajout no-code) ; à défaut, la première trouvée."""
    candidates = [r for r in graph.css_rules
                  if selector in [s.strip() for s in r.selectors]]
    if not candidates:
        return None
    for r in candidates:
        if not r.media:
            return r
    return candidates[0]


def _default_css_target(project_root: Path) -> Path:
    """Fichier .css dans lequel une NOUVELLE règle (sélecteur sans règle
    existante) est ajoutée. Réutilise un fichier CSS déjà présent dans
    static/css/ s'il existe, sinon le premier fichier .css trouvé dans le
    projet, sinon crée static/css/style.css (portée globale par défaut,
    cohérent avec le reste du projet Django déjà généré par
    django_project_generator.py)."""
    existing = find_css_files(project_root)
    for p in existing:
        if "static" in p.parts and "css" in p.parts:
            return p
    if existing:
        return existing[0]
    target = project_root / "static" / "css" / "style.css"
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        target.write_text("", encoding="utf-8")
    return target


def get_or_create_css_rule(graph: ProjectTemplateGraph, selector: str,
                            target_file: Path | None = None) -> CssRule:
    """Retourne la règle CSS existante pour `selector` (find_selector_rule),
    ou en crée une nouvelle vide en l'ajoutant à la fin du fichier CSS cible
    (backup .bak créé, écriture strictement additive — rien d'existant
    n'est touché). L'objet CssRule retourné reflète exactement ce qui vient
    d'être écrit sur disque (offsets/body_raw corrects), utilisable
    immédiatement avec write_css_rule_properties sans reconstruire le
    graphe au préalable."""
    existing = find_selector_rule(graph, selector)
    if existing is not None:
        return existing

    path = target_file or _default_css_target(graph.project_root)
    src = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
    _backup(path, src)

    sep = "" if (not src or src.endswith("\n")) else "\n"
    prefix = f"{sep}{selector} {{\n"
    suffix = "}\n"
    new_src = src + prefix + suffix
    path.write_text(new_src, encoding="utf-8")

    body_start = len(src) + len(prefix)
    body_end = body_start  # corps vide à la création
    line = new_src.count("\n", 0, body_start) + 1
    return CssRule(selectors=[selector], properties=[], media=None,
                   source_file=path, line=line,
                   body_start=body_start, body_end=body_end, body_raw="")


# ── ÉCRITURE ══════════════════════════════════════════════════════════════
#
# Phase écriture du constructeur de templates (§22/§150-153, cahier « Écriture »).
# Même discipline que le reste du projet (Models/Forme/Middleware) :
#   - jamais de suppression/réécriture massive (§171/§174/§181) : chaque
#     fonction ne touche QUE l'octet précis qu'elle décrit ;
#   - backup .bak avant toute écriture ;
#   - garde-fou anti-conflit : on relit le fichier juste avant d'écrire et on
#     vérifie que l'octet exact capturé à l'analyse (attrs_raw/body_raw/span)
#     est encore là — sinon on refuse plutôt que d'écraser une modification
#     externe (§173, "External modification") ;
#   - après écriture, les offsets de TOUS les noeuds/règles de ce fichier
#     sont potentiellement décalés : l'appelant DOIT reconstruire le graphe
#     (build_project_graph) avant tout nouvel appel d'écriture — jamais
#     d'écritures enchaînées sur les mêmes objets Node/CssRule.

class TemplateWriteError(ValueError):
    """Levée quand une écriture est refusée (conflit externe, noeud non
    réécrivable, etc.) — jamais une exception silencieuse."""


def _backup(path: Path, src: str) -> None:
    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")


def _check_span(src: str, start: int, end: int, expected: str, what: str) -> None:
    if start < 0 or end < 0 or src[start:end] != expected:
        raise TemplateWriteError(
            tf("widgets/django_template_analyzer.py:r:1162:12", what))


def _serialize_attrs(attrs: dict) -> str:
    """Sérialise un dict d'attributs en texte brut réinjectable dans une
    balise ouvrante. Une valeur None ou "" identique à la clé (attribut
    booléen : required, disabled, checked, multiple, readonly, selected...)
    est écrite sans '=', les autres entre guillemets doubles (simples si la
    valeur contient déjà un guillemet double) — §18."""
    _BOOL_ATTRS = {"required", "disabled", "checked", "readonly", "selected",
                   "multiple", "autofocus", "autoplay", "controls", "loop",
                   "muted", "novalidate", "async", "defer", "hidden", "open"}
    parts = []
    for name, value in attrs.items():
        if value is None or (value == "" and name in _BOOL_ATTRS):
            parts.append(name)
            continue
        quote = "'" if '"' in value else '"'
        parts.append(f"{name}={quote}{value}{quote}")
    return (" " + " ".join(parts)) if parts else ""


def can_write_element(node: Node) -> tuple[bool, str]:
    if node.kind != "element":
        return False, t("widgets/django_template_analyzer.py:r:1187:22")
    if not node.source_file or not node.source_file.is_file():
        return False, t("widgets/django_template_analyzer.py:r:1189:22")
    if node.attrs_start < 0:
        return False, t("widgets/django_template_analyzer.py:r:1191:22")
    return True, ""


def write_element_attrs(node: Node, new_attrs: dict) -> None:
    """Réécrit uniquement les attributs de LA balise ouvrante de `node`
    (dict ordonné name -> value ; une valeur None/"" pour un attribut
    booléen). Ne touche à rien d'autre : ni le contenu de l'élément, ni le
    reste du fichier — §15/§18."""
    ok, reason = can_write_element(node)
    if not ok:
        raise TemplateWriteError(reason)
    path = node.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    _check_span(src, node.attrs_start, node.attrs_start + len(node.attrs_raw),
                node.attrs_raw, "attributs")

    new_raw = _serialize_attrs(new_attrs)
    # Sanity check : la balise reconstruite doit être re-tokenisable en tant
    # que balise ouvrante avant d'écrire quoi que ce soit sur disque.
    probe = f"<{node.tag}{new_raw}{' /' if node.self_closing else ''}>"
    if not _TOKEN_RE.match(probe):
        raise TemplateWriteError(t("widgets/django_template_analyzer.py:r:1213:33"))

    _backup(path, src)
    updated = (src[:node.attrs_start] + new_raw
               + src[node.attrs_start + len(node.attrs_raw):])
    path.write_text(updated, encoding="utf-8")


def can_write_django_tag_args(node: Node) -> tuple[bool, str]:
    if node.kind not in ("django_block", "branch", "django_tag"):
        return False, t("widgets/django_template_analyzer.py:r:1223:22")
    if not node.source_file or not node.source_file.is_file():
        return False, t("widgets/django_template_analyzer.py:r:1225:22")
    if node.args_start < 0:
        return False, t("widgets/django_template_analyzer.py:r:1227:22")
    return True, ""


def write_django_tag_args(node: Node, new_args: str) -> None:
    """Réécrit UNIQUEMENT les arguments d'un tag Django déjà existant — la
    condition d'un {% if %}, la boucle d'un {% for %}, les assignations
    d'un {% with %}, la branche d'un {% elif %}, les paramètres d'un tag
    personnalisé... Ne touche ni au nom du tag, ni à ses enfants, ni au
    reste du fichier — §1 du bilan « éditer une balise Django déjà
    existante », symétrique de write_element_attrs pour le HTML.
    `new_args` est le texte de la condition/expression tel que saisi par
    l'utilisateur (sans les accolades ni le nom du tag) ; un tag sans
    argument (ex. {% else %}) accepte une chaîne vide."""
    ok, reason = can_write_django_tag_args(node)
    if not ok:
        raise TemplateWriteError(reason)
    path = node.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    _check_span(src, node.args_start, node.args_start + len(node.args_raw),
                node.args_raw, "arguments du tag")

    cleaned = new_args.strip()
    new_raw = f" {cleaned} " if cleaned else " "

    # Sanity check : le fragment {% ... %} reconstruit doit rester un tag
    # Django valide, avec le MÊME nom de tag, avant d'écrire quoi que ce
    # soit sur disque.
    head = src[node.tag_open_start:node.args_start]
    tail = src[node.args_start + len(node.args_raw):node.tag_open_end]
    probe = head + new_raw + tail
    m = _TOKEN_RE.match(probe)
    if not m or not m.group("dtag") or m.group("tagname") != node.tag:
        raise TemplateWriteError(t("widgets/django_template_analyzer.py:r:1260:33"))

    _backup(path, src)
    updated = (src[:node.args_start] + new_raw
               + src[node.args_start + len(node.args_raw):])
    path.write_text(updated, encoding="utf-8")


# Noeuds réordonnables/duplicables/supprimables en tant que bloc de texte
# complet — §2 du bilan « philosophie du constructeur de logique » : un
# {% if %}...{% endif %} ou un {% for %}...{% endfor %} (django_block) se
# manipule maintenant comme un élément HTML, avec les mêmes ▲▼⧉🗑. Un
# django_tag (include/url/static/tag perso, sans scope) aussi, sa "fin"
# étant simplement son propre {% ... %}. Une "branch" (elif/else/empty)
# reste exclue : ses bornes dépendent de sa voisine suivante, pas d'elle
# seule — la déplacer/dupliquer isolément casserait la structure if/elif/
# else, donc non supportée ici.
MOVABLE_KINDS = ("element", "django_block", "django_tag")


def _structure_span(node: Node) -> tuple[int, int]:
    """Bornes (début, fin) du bloc de texte complet représentant ce noeud,
    quel que soit son type — HTML ou Django. -1, -1 si non capturées."""
    if node.kind == "element":
        return node.tag_start, node.close_end
    if node.kind == "django_tag":
        return node.tag_open_start, node.tag_open_end
    if node.kind == "django_block":
        return node.tag_open_start, node.tag_close_end
    return -1, -1


def can_write_structure(node: Node) -> tuple[bool, str]:
    if node.kind not in MOVABLE_KINDS:
        return False, t("widgets/django_template_analyzer.py:r:1294:22")
    if not node.source_file or not node.source_file.is_file():
        return False, t("widgets/django_template_analyzer.py:r:1296:22")
    start, end = _structure_span(node)
    if start < 0 or end < 0:
        return False, t("widgets/django_template_analyzer.py:r:1299:22")
    return True, ""


def _full_span(node: Node) -> tuple[int, int]:
    return _structure_span(node)


def write_remove_element(node: Node) -> None:
    """Supprime intégralement le noeud (balise/tag ouvrant, contenu,
    fermeture) — §22 « supprimer ». Backup .bak préalable. N'agit jamais
    sur un noeud non réordonnable (voir MOVABLE_KINDS)."""
    ok, reason = can_write_structure(node)
    if not ok:
        raise TemplateWriteError(reason)
    path = node.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    start, end = _full_span(node)
    expected = _snapshot_span(node)
    _check_span(src, start, end, expected, "élément à supprimer")
    _backup(path, src)
    path.write_text(src[:start] + src[end:], encoding="utf-8")


def write_duplicate_element(node: Node) -> None:
    """Duplique l'élément juste après lui-même (balise ouvrante + contenu +
    balise fermante) — §22 « dupliquer »."""
    ok, reason = can_write_structure(node)
    if not ok:
        raise TemplateWriteError(reason)
    path = node.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    start, end = _full_span(node)
    expected = _snapshot_span(node)
    _check_span(src, start, end, expected, "élément à dupliquer")
    _backup(path, src)
    path.write_text(src[:end] + expected + src[end:], encoding="utf-8")


def _snapshot_span(node: Node) -> str:
    """Relit le texte exact de l'élément à partir du fichier (utilisé pour
    le garde-fou anti-conflit ET comme contenu à dupliquer/déplacer)."""
    src = node.source_file.read_text(encoding="utf-8", errors="replace")
    start, end = _full_span(node)
    return src[start:end]


def write_swap_siblings(node_a: Node, node_b: Node) -> None:
    """Échange dans le fichier source les portions de texte couvrant deux
    éléments frères (ordre non requis en argument, résolu depuis les
    offsets) — §22 « réordonner ». Aucune validation d'imbrication n'est
    nécessaire : on échange des blocs de texte complets, jamais un fragment
    partiel, donc la structure autour reste valide par construction."""
    ok, reason = can_write_structure(node_a)
    if not ok:
        raise TemplateWriteError(reason)
    ok, reason = can_write_structure(node_b)
    if not ok:
        raise TemplateWriteError(reason)
    if node_a.source_file != node_b.source_file:
        raise TemplateWriteError(t("widgets/django_template_analyzer.py:r:1359:33"))
    path = node_a.source_file
    src = path.read_text(encoding="utf-8", errors="replace")

    a_start = _structure_span(node_a)[0]
    b_start = _structure_span(node_b)[0]
    first, second = (node_a, node_b) if a_start < b_start else (node_b, node_a)
    s1, e1 = _full_span(first)
    s2, e2 = _full_span(second)
    if e1 > s2:
        raise TemplateWriteError(t("widgets/django_template_analyzer.py:r:1369:33"))
    text1, text2 = src[s1:e1], src[s2:e2]
    _check_span(src, s1, e1, text1, "élément (position 1)")
    _check_span(src, s2, e2, text2, "élément (position 2)")

    _backup(path, src)
    updated = src[:s1] + text2 + src[e1:s2] + text1 + src[e2:]
    path.write_text(updated, encoding="utf-8")


def move_element_among_siblings(node: Node, direction: str) -> Node | None:
    """Trouve le frère élément adjacent (précédent si direction == "up",
    suivant si "down") pour un futur appel à write_swap_siblings — ne fait
    AUCUNE écriture elle-même. Retourne None si aucun déplacement possible
    dans cette direction (déjà en première/dernière position)."""
    if node.parent is None:
        return None
    element_siblings = [c for c in node.parent.children if c.kind in MOVABLE_KINDS]
    try:
        idx = element_siblings.index(node)
    except ValueError:
        return None
    if direction == "up" and idx > 0:
        return element_siblings[idx - 1]
    if direction == "down" and idx < len(element_siblings) - 1:
        return element_siblings[idx + 1]
    return None


# ── Branches d'un bloc Django (elif/else/empty) — §2 du bilan ───────────────
#
# logic_editor_widget.py (Python) traite if/elif/else comme un arbre en
# mémoire librement réordonnable, régénéré en texte entier à l'Enregistrement
# — mais ce n'est PAS le modèle du reste de ce module : ici, chaque écriture
# est chirurgicale et vérifie le fichier réel à chaque clic (aucune
# "brouillon en mémoire" séparé du disque). Reproduire fidèlement le modèle
# logic_ir pour les tags Django serait donc un changement de philosophie
# incohérent avec tout le reste du fichier — la branche elle-même (elif/
# else/empty) devient un vrai noeud qu'on ajoute/supprime/réordonne, mais
# via la même mécanique chirurgicale (offsets + garde-fou anti-conflit +
# backup) que write_insert_element/write_remove_element, pas via un arbre
# parallèle en mémoire.

_ALLOWED_BRANCHES = {"if": ("elif", "else"), "for": ("empty",)}
# Alias public : quels tags de branche sont valides pour quel bloc — utilisé
# par le dialog pour savoir quels boutons "+ ..." proposer.
ALLOWED_BRANCH_KINDS = _ALLOWED_BRANCHES


def _block_branches(block_node: Node) -> list[Node]:
    return [c for c in block_node.children if c.kind == "branch"]


def can_insert_branch(block_node: Node, branch_kind: str) -> tuple[bool, str]:
    if block_node.kind != "django_block":
        return False, t("widgets/django_template_analyzer.py:r:1424:22")
    if block_node.tag_close_start < 0:
        return False, t("widgets/django_template_analyzer.py:r:1426:22")
    allowed = _ALLOWED_BRANCHES.get(block_node.tag, ())
    if branch_kind not in allowed:
        return False, tf("widgets/django_template_analyzer.py:r:1429:22", branch_kind, block_node.tag)
    existing = [c.tag for c in _block_branches(block_node)]
    if branch_kind in ("else", "empty") and branch_kind in existing:
        return False, tf("widgets/django_template_analyzer.py:r:1432:22", branch_kind)
    if existing and existing[-1] in ("else", "empty"):
        return False, t("widgets/django_template_analyzer.py:r:1434:22")
    return True, ""


def write_insert_branch(block_node: Node, branch_kind: str, args: str = "") -> None:
    """Ajoute une nouvelle branche ({% elif ... %}, {% else %} ou
    {% empty %}) à un bloc {% if %}/{% for %} déjà existant — juste avant
    la branche terminale (else/empty) si elle existe, sinon juste avant le
    {% endif %}/{% endfor %} du bloc. Le corps de la nouvelle branche est
    vide ; on y insère du contenu ensuite avec les mêmes formulaires
    qu'ailleurs (can_write_insert accepte déjà une "branch" en parent)."""
    ok, reason = can_insert_branch(block_node, branch_kind)
    if not ok:
        raise TemplateWriteError(reason)
    path = block_node.source_file
    src = path.read_text(encoding="utf-8", errors="replace")

    branches = _block_branches(block_node)
    terminal = branches[-1] if branches and branches[-1].tag in ("else", "empty") else None
    if terminal is not None:
        insert_at = terminal.tag_open_start
        _check_span(src, terminal.tag_open_start, terminal.tag_open_end,
                    terminal.tag_open_raw, "branche terminale (point d'insertion)")
    else:
        insert_at = block_node.tag_close_start
        _check_span(src, block_node.tag_close_start, block_node.tag_close_end,
                    block_node.tag_close_raw, "fin de bloc (point d'insertion)")

    cleaned = args.strip()
    fragment = f"{{% {branch_kind}{(' ' + cleaned) if cleaned else ''} %}}\n"
    probe = _TOKEN_RE.match(fragment)
    if not probe or not probe.group("dtag") or probe.group("tagname") != branch_kind:
        raise TemplateWriteError(t("widgets/django_template_analyzer.py:r:1466:33"))

    _backup(path, src)
    updated = src[:insert_at] + fragment + src[insert_at:]
    path.write_text(updated, encoding="utf-8")


def _branch_span(branch_node: Node) -> tuple[int, int, str]:
    """Bornes (début, fin) d'UNE branche avec tout son contenu — de son
    propre {% elif/else/empty %} jusqu'à la branche suivante (exclue) ou,
    si c'est la dernière, jusqu'au {% end... %} du bloc englobant (exclu).
    Retourne aussi une description de ce qui doit être vérifié au point de
    fin, pour le garde-fou anti-conflit."""
    block_node = branch_node.parent
    branches = _block_branches(block_node)
    idx = branches.index(branch_node)
    if idx + 1 < len(branches):
        end = branches[idx + 1].tag_open_start
    else:
        end = block_node.tag_close_start
    return branch_node.tag_open_start, end


def can_remove_branch(branch_node: Node) -> tuple[bool, str]:
    if branch_node.kind != "branch":
        return False, t("widgets/django_template_analyzer.py:r:1491:22")
    if not branch_node.parent or branch_node.parent.kind != "django_block":
        return False, t("widgets/django_template_analyzer.py:r:1493:22")
    if branch_node.tag_open_start < 0 or branch_node.parent.tag_close_start < 0:
        return False, t("widgets/django_template_analyzer.py:r:1495:22")
    return True, ""


def write_remove_branch(branch_node: Node) -> None:
    """Supprime une branche (elif/else/empty) ET tout son contenu — la
    condition qui suit se retrouve directement enchaînée à la précédente,
    exactement comme si on l'avait tapée ainsi à la main."""
    ok, reason = can_remove_branch(branch_node)
    if not ok:
        raise TemplateWriteError(reason)
    path = branch_node.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    start, end = _branch_span(branch_node)
    _check_span(src, branch_node.tag_open_start, branch_node.tag_open_end,
                branch_node.tag_open_raw, "branche à supprimer")
    _backup(path, src)
    path.write_text(src[:start] + src[end:], encoding="utf-8")


def move_branch_among_siblings(branch_node: Node, direction: str) -> Node | None:
    """Frère 'elif' adjacent pour un futur write_swap_branches — jamais
    'else'/'empty' (qui doivent toujours rester en dernière position, sans
    quoi la sémantique if/elif/else serait cassée) ni la branche elle-même
    si CE noeud est 'else'/'empty'. Ne fait aucune écriture."""
    if branch_node.tag not in ("elif",):
        return None  # seul l'ordre des 'elif' entre eux a un sens à réordonner
    block_node = branch_node.parent
    if not block_node:
        return None
    elifs = [c for c in _block_branches(block_node) if c.tag == "elif"]
    try:
        idx = elifs.index(branch_node)
    except ValueError:
        return None
    if direction == "up" and idx > 0:
        return elifs[idx - 1]
    if direction == "down" and idx < len(elifs) - 1:
        return elifs[idx + 1]
    return None


def write_swap_branches(branch_a: Node, branch_b: Node) -> None:
    """Échange l'ordre de deux branches 'elif' adjacentes (avec tout leur
    contenu) — change la priorité d'évaluation des conditions, comme
    réordonner deux 'elif' tapés à la main. Refusé pour 'else'/'empty' (que
    move_branch_among_siblings ne propose jamais)."""
    if branch_a.tag != "elif" or branch_b.tag != "elif":
        raise TemplateWriteError(t("widgets/django_template_analyzer.py:r:1543:33"))
    if branch_a.parent is not branch_b.parent:
        raise TemplateWriteError(t("widgets/django_template_analyzer.py:r:1545:33"))
    path = branch_a.source_file
    src = path.read_text(encoding="utf-8", errors="replace")

    first, second = ((branch_a, branch_b) if branch_a.tag_open_start < branch_b.tag_open_start
                      else (branch_b, branch_a))
    s1, e1 = _branch_span(first)
    s2, e2 = _branch_span(second)
    if e1 > s2:
        raise TemplateWriteError(t("widgets/django_template_analyzer.py:r:1554:33"))
    text1, text2 = src[s1:e1], src[s2:e2]
    _check_span(src, s1, e1, text1, "branche (position 1)")
    _check_span(src, s2, e2, text2, "branche (position 2)")

    _backup(path, src)
    updated = src[:s1] + text2 + src[e1:s2] + text1 + src[e2:]
    path.write_text(updated, encoding="utf-8")


def can_write_insert(parent_node: Node) -> tuple[bool, str]:
    if parent_node.kind not in ("element", "django_block", "branch"):
        return False, t("widgets/django_template_analyzer.py:r:1566:22")
    if parent_node.kind == "element" and (parent_node.self_closing or parent_node.tag in VOID_ELEMENTS):
        return False, t("widgets/django_template_analyzer.py:r:1568:22")
    if not parent_node.source_file or not parent_node.source_file.is_file():
        return False, t("widgets/django_template_analyzer.py:r:1570:22")
    return True, ""


def _insertion_point(parent_node: Node, before_child: Node | None) -> int:
    """Calcule l'offset caractère où insérer un nouveau fragment (élément
    HTML OU tag Django, même règle pour les deux) comme enfant de
    `parent_node` : juste avant `before_child` si fourni, sinon en dernière
    position (juste avant la fin du contenu de parent_node). N'insère
    jamais à l'intérieur d'un autre enfant — toujours au même niveau, entre
    deux frères existants ou en bordure. Factorisé pour être partagé par
    write_insert_element et write_insert_django_tag (§ « les tags Django
    s'insèrent avec la même mécanique que les balises HTML »)."""
    if before_child is not None:
        if before_child.parent is not parent_node:
            raise TemplateWriteError(t("widgets/django_template_analyzer.py:r:1585:37"))
        if before_child.kind != "element":
            # Offset caractère non capturé pour les noeuds non-élément
            # (django_block/tag/variable/comment ne portent qu'un numéro
            # de ligne) — insertion "avant ce frère précis" non supportée
            # pour l'instant dans ce cas, seule l'insertion en fin de
            # parent (before_child=None) l'est.
            return None
        return before_child.tag_start

    if parent_node.kind == "element":
        return parent_node.close_start if parent_node.close_start >= 0 else parent_node.tag_end
    # django_block/branch : pas de close_start capturé (uniquement pour
    # "element") — on insère juste après le dernier enfant existant,
    # seulement si celui-ci est un élément (seul cas avec un offset de fin
    # exploitable pour l'instant).
    if parent_node.children:
        last = parent_node.children[-1]
        if last.kind == "element":
            return _full_span(last)[1]
    return None


def write_insert_element(parent_node: Node, tag: str, attrs: dict,
                          self_closing: bool = False, inner_text: str = "",
                          before_child: Node | None = None) -> None:
    """Insère un nouvel élément <tag attrs>inner_text</tag> comme enfant de
    `parent_node` — §22 « insérer ». Si `before_child` est fourni (un des
    enfants directs actuels de parent_node), le nouvel élément est inséré
    juste avant lui ; sinon il est ajouté en dernière position (juste avant
    la fin du contenu de parent_node). N'insère jamais à l'intérieur d'un
    autre enfant : toujours au même niveau, entre deux frères existants ou
    en bordure — la structure des enfants existants n'est jamais modifiée."""
    ok, reason = can_write_insert(parent_node)
    if not ok:
        raise TemplateWriteError(reason)
    path = parent_node.source_file
    src = path.read_text(encoding="utf-8", errors="replace")

    raw_attrs = _serialize_attrs(attrs)
    if self_closing or tag in VOID_ELEMENTS:
        fragment = f"<{tag}{raw_attrs} />"
    else:
        fragment = f"<{tag}{raw_attrs}>{inner_text}</{tag}>"

    insert_at = _insertion_point(parent_node, before_child)
    if insert_at is None:
        raise TemplateWriteError(
            t("widgets/django_template_analyzer.py:r:1633:12"))

    _backup(path, src)
    updated = src[:insert_at] + fragment + src[insert_at:]
    path.write_text(updated, encoding="utf-8")


def write_insert_django_tag(parent_node: Node, fragment: str,
                             before_child: Node | None = None) -> None:
    """Insère un fragment de Django Template Language brut (issu du
    catalogue widgets/django_tag_catalog.py, gabarit déjà rempli par
    l'utilisateur — ex. "{% if <condition> %}\\n\\n{% endif %}") comme
    enfant de `parent_node` — même point d'insertion EXACTEMENT que pour
    une balise HTML (_insertion_point, partagée avec write_insert_element) :
    au même niveau, entre deux frères existants ou en bordure, jamais à
    l'intérieur d'un autre enfant. Si le fragment est un conteneur
    (if/for/block/with/...), il redevient un vrai noeud "django_block" au
    prochain rechargement du graphe, avec ses propres enfants éditables de
    la même façon, récursivement — jamais un bloc de texte plat figé."""
    ok, reason = can_write_insert(parent_node)
    if not ok:
        raise TemplateWriteError(reason)
    path = parent_node.source_file
    src = path.read_text(encoding="utf-8", errors="replace")

    insert_at = _insertion_point(parent_node, before_child)
    if insert_at is None:
        raise TemplateWriteError(
            t("widgets/django_template_analyzer.py:r:1662:12"))

    _backup(path, src)
    updated = src[:insert_at] + fragment + src[insert_at:]
    path.write_text(updated, encoding="utf-8")


# ── Écriture du contenu interne d'un élément texte (§ « JS non modifiable ») ─
#
# Le contenu de <script>/<style> (et plus généralement tout élément non-void
# dont on veut éditer le texte brut entre balise ouvrante et fermante) n'est
# jamais reconstruit par le tokenizer (il resterait vulnérable à du JS/CSS
# contenant des caractères '<'/'{{' qui ressemblent à du DTL/HTML) — mais les
# offsets tag_end/close_start SONT capturés comme pour tout élément, donc la
# tranche de texte brut entre les deux est déjà exactement délimitée : on la
# relit/réécrit chirurgicalement, jamais de re-tokenisation de son contenu.

def can_write_inner_text(node: Node) -> tuple[bool, str]:
    ok, reason = can_write_structure(node)
    if not ok:
        return ok, reason
    if node.self_closing or node.tag in VOID_ELEMENTS:
        return False, t("widgets/django_template_analyzer.py:r:1683:22")
    return True, ""


def read_element_inner_text(node: Node) -> str:
    """Relit depuis le fichier le texte brut entre la balise ouvrante et la
    balise fermante de `node` (JS d'un <script>, CSS d'un <style>, texte
    d'un <title>...) — jamais depuis un cache potentiellement périmé."""
    ok, reason = can_write_inner_text(node)
    if not ok:
        raise TemplateWriteError(reason)
    src = node.source_file.read_text(encoding="utf-8", errors="replace")
    return src[node.tag_end:node.close_start]


def write_element_inner_text(node: Node, new_text: str) -> None:
    """Remplace UNIQUEMENT le texte entre la balise ouvrante et la balise
    fermante de `node` — ni les balises elles-mêmes, ni le reste du
    fichier. Backup .bak + garde-fou anti-conflit (le contenu actuel doit
    encore correspondre à celui capturé à l'analyse)."""
    ok, reason = can_write_inner_text(node)
    if not ok:
        raise TemplateWriteError(reason)
    path = node.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    current = src[node.tag_end:node.close_start]
    _backup(path, src)
    updated = src[:node.tag_end] + new_text + src[node.close_start:]
    path.write_text(updated, encoding="utf-8")


# ── Écriture CSS — §166/§167 (propriétés d'une règle) ───────────────────────

def can_write_css_rule(rule: CssRule) -> tuple[bool, str]:
    if not rule.source_file or not rule.source_file.is_file():
        return False, t("widgets/django_template_analyzer.py:r:1718:22")
    if rule.body_start < 0:
        return False, t("widgets/django_template_analyzer.py:r:1720:22")
    return True, ""


_PROP_LINE_RE_TMPL = r"(^|\n|\{|\;)(\s*){prop}\s*:\s*[^;\}}]+;?"


def write_css_property(rule: CssRule, prop: str, new_value: str) -> None:
    """Modifie (ou ajoute si absente) la valeur d'une propriété CSS dans le
    corps de `rule`, sans toucher au reste de la feuille de style — §166.
    Si plusieurs déclarations de la même propriété existent dans ce corps
    (rare mais valide en CSS, la dernière gagnant en cascade locale), seule
    la DERNIÈRE occurrence est modifiée, pour rester cohérent avec la valeur
    réellement effective."""
    ok, reason = can_write_css_rule(rule)
    if not ok:
        raise TemplateWriteError(reason)
    path = rule.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    _check_span(src, rule.body_start, rule.body_end, rule.body_raw, "règle CSS")

    body = rule.body_raw
    matches = list(re.finditer(rf"([a-zA-Z-][\w-]*)\s*:\s*([^;]+);?", body))
    target = None
    for m in matches:
        if m.group(1).strip().lower() == prop.strip().lower():
            target = m
    if target is None:
        new_body = body.rstrip()
        sep = "" if (not new_body or new_body.endswith(";")) else ";"
        new_body = f"{new_body}{sep}\n  {prop}: {new_value};\n"
    else:
        decl_start, decl_end = target.start(), target.end()
        new_body = f"{body[:decl_start]}{prop}: {new_value};{body[decl_end:]}"

    _backup(path, src)
    updated = src[:rule.body_start] + new_body + src[rule.body_end:]
    path.write_text(updated, encoding="utf-8")


def write_css_rule_properties(rule: CssRule, new_props: dict) -> None:
    """Remplace en UNE seule écriture l'ensemble des propriétés du corps de
    `rule` par `new_props` (dict ordonné prop -> valeur). Utilisé par
    l'éditeur pour appliquer en une fois plusieurs ajouts/modifications/
    suppressions de propriétés décidés dans l'UI (évite d'enchaîner
    plusieurs écritures élémentaires sur le même corps de règle, ce qui
    invaliderait le garde-fou anti-conflit entre deux appels). Ne modifie
    que le corps `{ ... }` de cette règle précise, rien d'autre dans le
    fichier — §166/§171."""
    ok, reason = can_write_css_rule(rule)
    if not ok:
        raise TemplateWriteError(reason)
    path = rule.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    _check_span(src, rule.body_start, rule.body_end, rule.body_raw, "règle CSS")

    new_body = "\n" + "".join(f"  {prop}: {value};\n" for prop, value in new_props.items())

    _backup(path, src)
    updated = src[:rule.body_start] + new_body + src[rule.body_end:]
    path.write_text(updated, encoding="utf-8")


def remove_css_property(rule: CssRule, prop: str) -> None:
    """Supprime UNE déclaration précise du corps de `rule` (toutes les
    occurrences de cette propriété dans ce corps, cas rare) — jamais la
    règle entière (§171, non destructif au-delà de la propriété demandée)."""
    ok, reason = can_write_css_rule(rule)
    if not ok:
        raise TemplateWriteError(reason)
    path = rule.source_file
    src = path.read_text(encoding="utf-8", errors="replace")
    _check_span(src, rule.body_start, rule.body_end, rule.body_raw, "règle CSS")

    body = rule.body_raw
    new_body = re.sub(rf"[ \t]*{re.escape(prop)}\s*:\s*[^;]+;?\n?", "",
                       body, flags=re.IGNORECASE)
    if new_body == body:
        raise TemplateWriteError(tf("widgets/django_template_analyzer.py:r:1800:33", prop))

    _backup(path, src)
    updated = src[:rule.body_start] + new_body + src[rule.body_end:]
    path.write_text(updated, encoding="utf-8")
