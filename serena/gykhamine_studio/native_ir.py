"""Native IR — arbre d'instructions C/C++ imbriqué — Serena
=============================================================================
Réponse au cahier des charges « PROMPT MAÎTRE — CONSTRUCTEUR LOW-CODE C/C++
NATIF LINUX → PYTHON → DJANGO » (Écriture), en particulier :

  §3  Deux modes (NODE / LOW-CODE  ↔  CODE) synchronisés.
  §4  Le code source reste la source de vérité : NODE GRAPH → transformation
      ciblée → C/C++ SOURCE, jamais l'inverse en mémoire seule.
  §14 Palette de nœuds de base — la première itération couvre SI/SINON,
      POUR, TANT QUE et les instructions simples (le reste — STRUCT, CLASS,
      ALLOCATE/FREE, CAST...) s'écrit pour l'instant en instruction simple
      éditable en texte (§70 : « zone non reconnue » affichée telle quelle,
      jamais détruite ni mal interprétée — §71).
  §68 Chaque nœud garde sa correspondance source_file/line — la génération
      se fait par remplacement chirurgical de [start, end], jamais par
      réécriture du fichier entier (même patron que logic_ir.py/§20/§93).

Contrairement à logic_ir.py (qui s'appuie sur le module ``ast`` de Python),
il n'existe pas d'AST C/C++ dans la stdlib : ce module utilise donc un
découpage par comptage d'accolades/parenthèses plutôt qu'un vrai analyseur
grammatical. Volontairement : toute construction non reconnue (macro,
union anonyme, code imbriqué inhabituel...) est préservée telle quelle sous
forme de nœud "leaf" opaque plutôt que d'être mal comprise — jamais de
perte silencieuse (§20/§71). ``switch``/``case``/``default`` sont
reconnus comme si/for/while (voir ``SwitchCase`` ci-dessous) — ce n'est
plus une construction opaque. La validation de syntaxe réelle est laissée
au compilateur (gcc/g++, cf. widgets/c_compiler_dialog.py) — §72.

NE PASSE PAS PAR LE SYSTÈME i18n (voir patchs/i18n_extract.py::EXCLUDED_FILES,
correctif 23/09) : les squelettes de blocs (new_if/new_for/new_while/
new_try/new_class/new_alloc/new_free/new_cast...) posent du texte via un
champ `text=`/`header=` qui est en réalité du CODE C/C++ à écrire tel quel
dans le fichier de l'utilisateur (`// TODO`, `public:`, `private:`,
`case `, gabarits malloc/delete/cast...), jamais un texte lu par
l'utilisateur. `public:`/`private:` sont des mots-clés du langage — les
traduire casserait silencieusement le code généré. Ce fichier est donc
volontairement exclu des extracteurs/patchs i18n_extract*.py — ne pas
l'y réintégrer, et ne jamais remplacer ces littéraux par un appel t()/tf().
"""
from __future__ import annotations
from .i18n import t, tf
import re
from dataclasses import dataclass, field


class NativeSyntaxError(ValueError):
    """Levée quand un en-tête (condition, for-header) saisi par
    l'utilisateur est manifestement invalide (parenthèses non
    équilibrées) — jamais silencieusement ignorée."""


@dataclass
class SwitchCase:
    """Un « case X: » ou « default: » d'un switch — ``label`` est le texte
    complet du label (ex. « case 1 », « case 'a' », « default »), préservé
    tel quel (jamais réinterprété, même esprit que ``NativeNode.header``).
    ``children`` est son corps, exactement comme pour tout autre bloc — le
    fallthrough (un case sans break avant le suivant) est donc représenté
    naturellement par un cas au corps vide plutôt que par un mécanisme
    séparé."""
    label: str = "case 0"
    children: list["NativeNode"] = field(default_factory=list)


@dataclass
class NativeNode:
    """Nœud éditable de l'arbre de logique C/C++.

    - ``kind`` : "if" | "for" | "while" | "switch" | "leaf".
    - ``header`` : texte entre parenthèses pour if/while (condition), for
      (init; condition; incrément) ou switch (expression testée) — vide
      pour "leaf".
    - ``text`` : instruction brute (une ou plusieurs lignes) pour "leaf" —
      inclut au besoin les commentaires qui la précèdent.
    - ``children`` : corps principal (liste de NativeNode) — inutilisé pour
      "switch", qui utilise ``cases`` à la place (voir plus bas).
    - ``branches`` : {"else": [...]} pour if — seule branche secondaire du
      C/C++ structuré (pas d'elif/except/case comme en Python : un
      "else if" est représenté comme un "if" imbriqué dans la branche
      "else", exactement comme le fait le compilateur).
    - ``nested`` : ``kind == "class"`` uniquement — un ``StructClassNode``
      complet et récursif pour une classe/struct LOCALE (définie à
      l'intérieur d'un corps de fonction, valide en C++), ``None`` pour
      tout autre kind. Voir §correctif dans ``parse_block`` ci-dessous.
    - ``cases`` : ``kind == "switch"`` uniquement — liste ordonnée de
      ``SwitchCase``, un par « case »/« default » rencontré ; liste vide
      pour tout autre kind. Le switch n'est donc plus une construction
      "non reconnue" tombant en leaf opaque (voir en-tête du module) : il a
      désormais la même profondeur d'édition que si/for/while.
    - ``meta`` : métadonnées d'origine, ignorées par la régénération de
      code (jamais lues par render_indented_body/render_struct_class) —
      sert uniquement à l'UI, même principe que logic_ir.LogicNode.meta.
      Utilisé pour marquer ``{"dependency": True}`` sur une feuille
      insérée depuis l'explorateur de dépendances (widgets/
      universal_builder_dialog.py, §correctif « dépendance dans le
      contexte du code C ») : permet à widgets/native_editor_widget.py
      d'y proposer un bouton « 🔁 » qui rouvre le même formulaire pour la
      remplacer, au lieu d'une édition de texte C brut.
    """
    kind: str
    header: str = ""
    text: str = ""
    children: list["NativeNode"] = field(default_factory=list)
    branches: dict = field(default_factory=dict)
    nested: object = None
    cases: list["SwitchCase"] = field(default_factory=list)
    meta: dict = field(default_factory=dict)


# ── Reconnaissance des en-têtes de blocs ────────────────────────────────────
_KEYWORD_RE = re.compile(r'^(if|for|while|else|switch|do|try|catch|finally)\b')
_CASE_RE = re.compile(r'^case\b')
_DEFAULT_RE = re.compile(r'^default\s*:')
# §correctif « construction paresseuse » (même bug que logic_ir.py côté
# Python et js_ir.py côté JS, §échange du 13/09/2026) : un struct/class
# LOCAL — défini à l'intérieur d'un corps de fonction, syntaxe C++ valide
# (ex. une petite classe utilitaire déclarée juste avant de l'utiliser) —
# n'était reconnu par aucun mot-clé de _KEYWORD_RE. Il tombait dans la
# capture générique "jusqu'au ';' de plus haut niveau" qui, ne trouvant
# aucun ';' juste après l'accolade fermante d'une classe, avalait TOUT LE
# RESTE du corps de fonction en un seul "leaf" opaque — texte brut non
# structuré. ``_LOCAL_CLASS_RE`` est réutilisé TEL QUEL à partir de
# ``_STRUCT_CLASS_RE`` (définie plus bas dans ce module, §22 : aucun
# second analyseur) une fois celui-ci chargé.


def _skip_ws_and_comments(text: str, i: int) -> int:
    n = len(text)
    while i < n:
        if text[i].isspace():
            i += 1
        elif text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j == -1 else j + 1
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j == -1 else j + 2
        else:
            break
    return i


def _skip_js_literal(text: str, i: int) -> int:
    """Index juste après le littéral JS qui commence en i — gabarit `...${expr}...`
    (imbrication comprise) ou regex /.../ — ou i si ce n'en est pas un. Sans cela,
    un ' ou un " dans un gabarit/une regex ouvrait une fausse chaîne et
    déséquilibrait le comptage d'accolades de tout le reste du texte."""
    n = len(text)
    if text[i] == "`":
        j = i + 1
        while j < n:
            if text[j] == "\\":
                j += 2
            elif text[j] == "`":
                return j + 1
            elif text.startswith("${", j):
                j = _find_matching(text, j + 1, "{", "}") + 1
            else:
                j += 1
        return n
    k = i - 1
    while k >= 0 and text[k].isspace():
        k -= 1
    if k >= 0 and text[k] not in "(,=:[!&|?{};" and text[max(0, k - 5):k + 1] != "return":
        return i  # division, pas une regex
    j, in_class = i + 1, False
    while j < n and text[j] != "\n":
        if text[j] == "\\":
            j += 2
            continue
        if text[j] in "[]":
            in_class = text[j] == "["
        elif text[j] == "/" and not in_class:
            return j + 1
        j += 1
    return i


def _find_matching(text: str, open_idx: int, open_ch: str, close_ch: str) -> int:
    """Retourne l'index du caractère fermant correspondant à open_ch situé
    à open_idx, en respectant l'imbrication et en ignorant chaînes/
    caractères/commentaires. Lève NativeSyntaxError si jamais fermé."""
    depth = 0
    i = open_idx
    n = len(text)
    in_str = None  # '"' ou "'" si on est dans une chaîne/caractère
    while i < n:
        c = text[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == in_str:
                in_str = None
            i += 1
            continue
        if c in ('"', "'"):
            in_str = c
            i += 1
            continue
        if text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j == -1 else j + 1
            continue
        if text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j == -1 else j + 2
            continue
        if c in "`/":
            j = _skip_js_literal(text, i)
            if j != i:
                i = j
                continue
        if c == open_ch:
            depth += 1
        elif c == close_ch:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise NativeSyntaxError(tf("ui2.014", open_ch, close_ch))


def _find_top_level_semicolon(text: str, start: int) -> int:
    """Premier ';' à profondeur 0 de parenthèses/accolades/crochets à
    partir de start — délimite une instruction simple."""
    depth = 0
    i = start
    n = len(text)
    in_str = None
    while i < n:
        c = text[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == in_str:
                in_str = None
            i += 1
            continue
        if c in "`/" and not text.startswith(("//", "/*"), i):
            j = _skip_js_literal(text, i)
            if j != i:
                i = j
                continue
        if c in ('"', "'"):
            in_str = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == ";" and depth <= 0:
            return i
        i += 1
    return n - 1  # pas de ';' trouvé : va jusqu'à la fin


# do { } while (c); / try { } / catch (e) { } / finally { } — reconnus à l'IDENTIQUE en
# C/C++ et en JS (mêmes accolades) : un seul analyseur/rendu partagé (js_ir l'importe),
# chaque clause est un nœud FRÈRE (kind "dowhile"/"try"/"catch"/"finally"), ce qui
# préserve n catch consécutifs sans structure dédiée.
_DO_TRY_KINDS = {"do": "dowhile", "try": "try", "catch": "catch", "finally": "finally"}


def parse_do_try(text: str, i: int, word: str, parse_fn, node_cls):
    """(nœud, fin) ou None si la forme sort du motif (jamais deviné, §70 : repli en leaf)."""
    n = len(text)
    try:
        k = _skip_ws_and_comments(text, i + len(word))
        header = ""
        if word == "catch" and k < n and text[k] == "(":
            pc = _find_matching(text, k, "(", ")")
            header, k = text[k + 1:pc].strip(), _skip_ws_and_comments(text, pc + 1)
        if k >= n:
            return None
        if text[k] == "{":
            bc = _find_matching(text, k, "{", "}")
            body, after = text[k + 1:bc], bc + 1
        elif word == "do":  # corps sans accolades : do instr; while (c);
            after = _find_top_level_semicolon(text, k) + 1
            body = text[k:after]
        else:
            return None
        if word == "do":
            w = _skip_ws_and_comments(text, after)
            po = _skip_ws_and_comments(text, w + 5)
            if text[w:w + 5] != "while" or text[po:po + 1] != "(":
                return None
            pc = _find_matching(text, po, "(", ")")
            header, after = text[po + 1:pc].strip(), _skip_ws_and_comments(text, pc + 1)
            if text[after:after + 1] == ";":
                after += 1
        return node_cls(_DO_TRY_KINDS[word], header=header, children=parse_fn(body)), after
    except NativeSyntaxError:
        return None


def render_do_try(node, indent: str, step: str, render_fn, bare_catch: str = "") -> list[str]:
    """Lignes de code d'un nœud dowhile/try/catch/finally ; `bare_catch` = en-tête
    imposé si le catch est vide (« ... » en C++, où « catch { » est invalide)."""
    head = ""
    if node.kind == "catch" and (node.header.strip() or bare_catch):
        head = f" ({node.header.strip() or bare_catch})"
    lines = [f"{indent}{'do' if node.kind == 'dowhile' else node.kind}{head} {{"]
    for c in node.children:
        lines.extend(render_fn(c, indent + step))
    return lines + [f"{indent}}}" + (f" while ({node.header});" if node.kind == "dowhile" else "")]


def parse_block(text: str) -> list[NativeNode]:
    """Découpe un corps de bloc C/C++ (contenu ENTRE les accolades d'une
    fonction, d'un if, d'un for...) en liste de NativeNode frères."""
    nodes: list[NativeNode] = []
    i = 0
    n = len(text)
    while True:
        i = _skip_ws_and_comments(text, i)
        if i >= n:
            break
        rest = text[i:]
        m = _KEYWORD_RE.match(rest)
        word = m.group(1) if m else None
        # Un mot-clé doit être suivi d'un espace/parenthèse, jamais faire
        # partie d'un identifiant plus long (ex. "ifdef_flag").
        if word and i + len(word) < n and (text[i + len(word)].isalnum() or text[i + len(word)] == "_"):
            word = None

        if word == "else":
            # "else" isolé sans "if" précédent : rattrapé par le SI parent
            # (voir plus bas) — ici c'est une erreur de contexte, traité
            # en leaf opaque pour ne jamais planter l'UI.
            end = _find_top_level_semicolon(text, i) + 1
            nodes.append(NativeNode("leaf", text=text[i:end].strip()))
            i = end
            continue

        if word in _DO_TRY_KINDS:
            res = parse_do_try(text, i, word, parse_block, NativeNode)
            if res:
                nodes.append(res[0])
                i = res[1]
                continue

        if word in ("if", "for", "while"):
            paren_open = rest.find("(", len(word))
            if paren_open == -1:
                end = _find_top_level_semicolon(text, i) + 1
                nodes.append(NativeNode("leaf", text=text[i:end].strip()))
                i = end
                continue
            paren_open += i
            paren_close = _find_matching(text, paren_open, "(", ")")
            header = text[paren_open + 1:paren_close].strip()
            j = _skip_ws_and_comments(text, paren_close + 1)
            if j < n and text[j] == "{":
                brace_close = _find_matching(text, j, "{", "}")
                body_text = text[j + 1:brace_close]
                after = brace_close + 1
            else:
                # Bloc à instruction unique, sans accolades (valide en C).
                stmt_end = _find_top_level_semicolon(text, j) + 1
                body_text = text[j:stmt_end]
                after = stmt_end
            node = NativeNode(word, header=header, children=parse_block(body_text))
            if word == "if":
                k = _skip_ws_and_comments(text, after)
                if text[k:k + 4] == "else" and (k + 4 >= n or not (text[k + 4].isalnum() or text[k + 4] == "_")):
                    k2 = _skip_ws_and_comments(text, k + 4)
                    if k2 < n and text[k2] == "{":
                        b2 = _find_matching(text, k2, "{", "}")
                        node.branches["else"] = parse_block(text[k2 + 1:b2])
                        after = b2 + 1
                    else:
                        # "else if (...)" ou "else <stmt>;" — on reparse
                        # récursivement à partir de k2, un seul nœud enfant.
                        sub = parse_block(text[k2:])
                        node.branches["else"] = sub[:1] if sub else []
                        # Longueur consommée : on redécoupe tout le reste,
                        # au pire ré-analysé (idempotent, jamais destructeur).
                        after = n
            nodes.append(node)
            i = after
            continue

        if word == "switch":
            paren_open = rest.find("(", len(word))
            if paren_open == -1:
                end = _find_top_level_semicolon(text, i) + 1
                nodes.append(NativeNode("leaf", text=text[i:end].strip()))
                i = end
                continue
            paren_open += i
            paren_close = _find_matching(text, paren_open, "(", ")")
            header = text[paren_open + 1:paren_close].strip()
            j = _skip_ws_and_comments(text, paren_close + 1)
            if j < n and text[j] == "{":
                brace_close = _find_matching(text, j, "{", "}")
                node = NativeNode("switch", header=header,
                                   cases=_parse_switch_body(text[j + 1:brace_close]))
                after = brace_close + 1
            else:
                # switch sans accolades autour du corps (rarissime,
                # techniquement valide seulement avec un unique case/goto
                # — jamais deviné, §70) : capturé en leaf opaque.
                stmt_end = _find_top_level_semicolon(text, j) + 1
                node = NativeNode("leaf", text=text[i:stmt_end].strip())
                after = stmt_end
            nodes.append(node)
            i = after
            continue

        # struct/class LOCAL (défini à l'intérieur de ce corps de
        # fonction) — voir §correctif au-dessus de _KEYWORD_RE. Réutilise
        # _STRUCT_CLASS_RE/_TEMPLATE_RE/_parse_class_members TELS QUELS
        # (définis plus bas dans ce module, §22), jamais un second
        # analyseur : un struct/class local est un StructClassNode
        # complet et récursif, ni plus ni moins qu'un struct/class de
        # haut niveau.
        j = i
        tm = _TEMPLATE_RE.match(text[j:])
        template_params = ""
        if tm:
            open_angle = text.index("<", j)
            close_angle = _find_matching(text, open_angle, "<", ">")
            template_params = text[open_angle + 1:close_angle].strip()
            j = _skip_ws_and_comments(text, close_angle + 1)
        cm = _STRUCT_CLASS_RE.match(text[j:])
        if cm:
            keyword, cname = cm.group(1), cm.group(2)
            k = _skip_ws_and_comments(text, j + cm.end())
            bases = ""
            brace_idx = -1
            if k < n and text[k] == ":":
                try:
                    brace_idx = text.index("{", k)
                    bases = text[k:brace_idx].strip()
                except ValueError:
                    brace_idx = -1
            elif k < n and text[k] == "{":
                brace_idx = k
            if brace_idx != -1:
                close_b = _find_matching(text, brace_idx, "{", "}")
                end = close_b + 1
                k2 = _skip_ws_and_comments(text, end)
                if k2 < n and text[k2] == ";":  # ';' final habituel après struct/class local
                    end = k2 + 1
                members = _parse_class_members(text[brace_idx + 1:close_b])
                nested = StructClassNode(keyword=keyword, name=cname, template_params=template_params,
                                          bases=bases, members=members)
                nodes.append(NativeNode("class", header=cname, nested=nested))
                i = end
                continue
            # Pas de ':'/'{' juste après le nom (déclaration/pointeur —
            # ex. "class Foo* p;", "class Foo;") : jamais deviné (§70), on
            # laisse tomber dans la capture générique ci-dessous.

        # Instruction simple (assignation, appel, return, break, continue,
        # déclaration, ...) — jusqu'au ';' de plus haut niveau. Couvre
        # aussi les blocs non reconnus (switch/macro/union anonyme) : ils
        # sont alors capturés en un seul leaf « opaque » plutôt que d'être
        # tronqués (§70).
        if rest.lstrip().startswith("{"):
            b0 = i + rest.index("{")
            b1 = _find_matching(text, b0, "{", "}")
            nodes.append(NativeNode("leaf", text=text[i:b1 + 1].strip()))
            i = b1 + 1
            continue
        end = _find_top_level_semicolon(text, i) + 1
        nodes.append(NativeNode("leaf", text=text[i:end].strip()))
        i = end
    return nodes


def _find_case_colon(text: str, start: int) -> int:
    """Premier ':' de plus haut niveau à partir de start, en ignorant les
    ':' qui font partie d'un '::' (résolution de portée) et ceux à
    l'intérieur de parenthèses/crochets (ex. un opérateur ternaire dans
    l'expression d'un case) — même esprit que _find_top_level_semicolon."""
    depth = 0
    i = start
    n = len(text)
    while i < n:
        c = text[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == ":" and depth <= 0:
            if i + 1 < n and text[i + 1] == ":":
                i += 2
                continue
            if i > start and text[i - 1] == ":":
                i += 1
                continue
            return i
        i += 1
    return n


def _parse_switch_body(text: str) -> list[SwitchCase]:
    """Découpe le corps d'un switch (texte ENTRE ses accolades) en une
    liste de SwitchCase. Chaque « case X: » ou « default: » de plus haut
    niveau démarre un nouveau cas ; tout ce qui précède le premier label
    (rarissime — code mort avant le premier case) est perdu par aucun
    mécanisme spécial : il est rattaché comme un cas artificiel sans label
    si non vide, jamais silencieusement supprimé (§20/§71)."""
    cases: list[SwitchCase] = []
    n = len(text)
    i = 0
    depth = 0
    current_label: str | None = None
    body_start = 0

    def flush(end: int):
        if current_label is not None:
            cases.append(SwitchCase(label=current_label, children=parse_block(text[body_start:end])))
        elif text[body_start:end].strip():
            # Code avant le premier "case"/"default" : préservé plutôt que
            # perdu, sous un label vide (rendu sans ligne "case"/"default").
            cases.append(SwitchCase(label="", children=parse_block(text[body_start:end])))

    while i < n:
        if text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j == -1 else j + 1
            continue
        if text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j == -1 else j + 2
            continue
        c = text[i]
        if c in ('"', "'"):
            quote = c
            i += 1
            while i < n and text[i] != quote:
                i += 2 if text[i] == "\\" else 1
            i += 1
            continue
        if depth == 0:
            rest = text[i:]
            cm = _CASE_RE.match(rest)
            if cm and (i + 4 >= n or not (text[i + 4].isalnum() or text[i + 4] == "_")):
                colon = _find_case_colon(text, i + 4)
                label = "case " + text[i + 4:colon].strip()
                flush(i)
                current_label = label
                i = colon + 1
                body_start = i
                continue
            dm = _DEFAULT_RE.match(rest)
            if dm:
                flush(i)
                current_label = "default"
                i += dm.end()
                body_start = i
                continue
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        i += 1
    flush(n)
    return cases


def new_switch_case(label: str = "case 0") -> SwitchCase:
    return SwitchCase(label=label.strip() or "case 0", children=[new_leaf("break;")])


# ── Fabriques ────────────────────────────────────────────────────────────
def new_if() -> NativeNode:
    return NativeNode("if", header="condition", children=[NativeNode("leaf", text="// TODO")])


def new_for() -> NativeNode:
    return NativeNode("for", header="int i = 0; i < n; i++", children=[NativeNode("leaf", text="// TODO")])


def new_while() -> NativeNode:
    return NativeNode("while", header="condition", children=[NativeNode("leaf", text="// TODO")])


def new_switch() -> NativeNode:
    return NativeNode("switch", header="valeur", cases=[
        new_switch_case("case 0"),
        SwitchCase(label="default", children=[new_leaf("break;")]),
    ])


def new_dowhile() -> NativeNode:
    return NativeNode("dowhile", header="condition", children=[NativeNode("leaf", text="// TODO")])


def new_try() -> list[NativeNode]:
    """try + catch : deux nœuds frères insérés ensemble (un try seul est invalide en C++)."""
    return [NativeNode("try", children=[NativeNode("leaf", text="// TODO")]),
            NativeNode("catch", header="const std::exception& e", children=[NativeNode("leaf", text="// TODO")])]


def new_leaf(text: str = "// TODO", meta: dict | None = None) -> NativeNode:
    return NativeNode("leaf", text=text.strip() or "// TODO", meta=dict(meta or {}))


def set_leaf_text(node: NativeNode, text: str) -> None:
    """Remplace le texte d'une feuille en place (même principe que
    logic_ir.set_leaf_source) — utilisé par native_editor_widget.py pour
    « 🔁 » (remplacer via l'explorateur de dépendances) sans perturber la
    position du nœud dans l'arbre ni ses boutons ▲▼🗑."""
    node.text = text.strip() or "// TODO"


def new_local_class(keyword: str = "class") -> NativeNode:
    """Nouveau struct/class LOCAL vide, insérable À N'IMPORTE QUEL niveau
    d'un corps de fonction (même principe que logic_ir.new_nested_class
    côté Python et js_ir.new_nested_class côté JS)."""
    return NativeNode("class", header="MaClasseLocale",
                       nested=StructClassNode(keyword=keyword, name="MaClasseLocale", members=[]))


# ── Régénération de code (§4 : node graph → C/C++ réel) ─────────────────────
def _render(node: NativeNode, indent: str) -> list[str]:
    if node.kind == "leaf":
        stmt = node.text.strip()
        if not stmt:
            return []
        return [f"{indent}{line}" if line.strip() else "" for line in stmt.splitlines()]
    if node.kind == "class":
        if node.nested is None:
            return []
        nested_src = render_struct_class(node.nested)
        return [f"{indent}{line}" if line.strip() else "" for line in nested_src.splitlines()]
    if node.kind in _DO_TRY_KINDS.values():
        return render_do_try(node, indent, "    ", _render, bare_catch="...")
    if node.kind == "switch":
        lines = [f"{indent}switch ({node.header}) {{"]
        for case in node.cases:
            if case.label:
                lines.append(f"{indent}{case.label}:")
            for c in case.children:
                lines.extend(_render(c, indent + "    "))
        lines.append(f"{indent}}}")
        return lines
    keyword = node.kind
    lines = [f"{indent}{keyword} ({node.header}) {{"]
    for c in node.children:
        lines.extend(_render(c, indent + "    "))
    lines.append(f"{indent}}}")
    if node.kind == "if" and node.branches.get("else"):
        lines.append(f"{indent}else {{")
        for c in node.branches["else"]:
            lines.extend(_render(c, indent + "    "))
        lines.append(f"{indent}}}")
    return lines


def regenerate_source(nodes: list[NativeNode]) -> str:
    """Régénère le texte C/C++ (non indenté au niveau racine, une
    instruction par ligne) correspondant à un arbre list[NativeNode],
    imbrication comprise — prêt à être placé entre les accolades d'une
    fonction."""
    lines: list[str] = []
    for n in nodes:
        lines.extend(_render(n, ""))
    return "\n".join(lines)


def render_indented_body(nodes: list[NativeNode], indent: str) -> str:
    """Comme regenerate_source, mais réindente chaque ligne avec ``indent``
    — prêt à être splicé tel quel dans le corps { ... } d'une fonction
    existante (remplacement de [line_start, line_end], jamais réécriture du
    fichier entier — §71/§93)."""
    lines: list[str] = []
    for n in nodes:
        lines.extend(_render(n, indent))
    return "\n".join(lines) + "\n"


# ═════════════════════════════════════════════════════════════════════════
# Détection automatique des variables déclarées — prompt_iteration
# "expressions_variables" §2.1, réplique C/C++ de logic_ir.collect_declared_
# variables (§22 : ``VariableRef`` réutilisé TEL QUEL depuis logic_ir.py,
# jamais une seconde structure par langage). Contrairement à Python, il
# n'existe ici ni ``ast`` ni nœud "def" imbriqué (voir en-tête du module :
# ce widget n'édite toujours QUE le corps d'UNE fonction C/C++ à la fois,
# pas de fonctions imbriquées en C) — toute variable détectée est donc de
# portée "local" à cette fonction, ``owner=None``. Heuristique par
# expression régulière, volontairement prudente (ne remonte une variable
# que sur un motif de déclaration sans ambiguïté) plutôt qu'un vrai
# analyseur grammatical — même esprit que le reste de ce module (§70/§71 :
# jamais deviner, une instruction ambiguë ne remonte simplement rien).
# ``VariableRef`` est importé PARESSEUSEMENT (à l'intérieur de la fonction
# ci-dessous, pas en tête de module) : logic_ir.py importe déjà
# ``ClassMember`` depuis native_ir.py (plus bas dans ce même fichier) — un
# import croisé en tête de module créerait un import circulaire dont la
# réussite dépendrait de l'ordre de chargement des deux modules.
# ═════════════════════════════════════════════════════════════════════════

_C_DECL_BLOCKLIST = {"return", "break", "continue", "goto", "sizeof", "typedef",
                      "case", "default", "else", "do", "delete", "new", "throw"}
_C_TYPE_RE = re.compile(
    r'^\s*(?:const\s+|static\s+|volatile\s+|register\s+|extern\s+|inline\s+|'
    r'unsigned\s+|signed\s+|struct\s+|enum\s+|union\s+)*[A-Za-z_]\w*(?:\s*\*+)*'
)
_C_DECLARATOR_NAME_RE = re.compile(r'^\s*\**\s*([A-Za-z_]\w*)')
_C_ID_RE = re.compile(r'[A-Za-z_]\w*')


def _split_top_level_commas(text: str) -> list[str]:
    """Découpe ``text`` sur ses virgules de PROFONDEUR 0 uniquement (les
    virgules à l'intérieur de ``()``/``[]``/``{}`` — ex. un appel de
    fonction en valeur d'initialisation — sont ignorées). Utilisé aussi
    par js_ir.py (§22 : un seul découpeur, pas un par langage)."""
    parts, depth, buf = [], 0, []
    for ch in text:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    return parts


def _c_declared_names(stmt_text: str) -> list[str]:
    """Extrait les noms déclarés par une instruction ``type nom [= val]
    [, nom2 ...];`` — retourne [] sur toute instruction ambiguë (appel de
    fonction, réassignation, return...) plutôt que de deviner (§70/§71)."""
    text = stmt_text.strip().rstrip(";").strip()
    if not text:
        return []
    first_word = _C_ID_RE.match(text)
    if first_word and first_word.group(0) in _C_DECL_BLOCKLIST:
        return []
    m = _C_TYPE_RE.match(text)
    if not m:
        return []
    # §correctif : le groupe optionnel de pointeur de _C_TYPE_RE avale déjà
    # « espace + étoiles » (ex. « char *msg » : m.end() tombe juste avant
    # « msg », sans espace restant) — exiger un espace ici rejetait donc à
    # tort toute déclaration de pointeur écrite avec l'étoile collée au
    # type. On se contente de rejeter les motifs qui ne sont clairement
    # PAS une déclaration : rien après le type, ou un caractère qui ne
    # peut pas commencer un déclarateur (appel — « foo(x) » —, indexation,
    # réassignation, bloc).
    rest = text[m.end():].strip()
    if not rest or rest[0] in "([{=":
        return []
    names = []
    for declarator in _split_top_level_commas(rest):
        dm = _C_DECLARATOR_NAME_RE.match(declarator)
        if dm:
            names.append(dm.group(1))
    return names


def param_names_from_raw(params_raw: str) -> list[str]:
    """Noms de paramètres à partir du texte brut entre parenthèses d'une
    signature (``NativeFunctionSchema.params_raw``, fourni par
    l'appelant — ce module reste générique/sans dépendance, §22). ``void``
    (aucun paramètre) est ignoré."""
    names = []
    for part in _split_top_level_commas(params_raw or ""):
        part = part.strip()
        if not part or part == "void":
            continue
        ids = _C_ID_RE.findall(part)
        if ids:
            names.append(ids[-1])
    return names


def collect_declared_variables(nodes: list, up_to_node=None,
                                params: list[str] | None = None) -> list["VariableRef"]:
    """Scan POSITIONNEL en LECTURE SEULE, même contrat que
    logic_ir.collect_declared_variables (voir sa docstring pour le détail
    de ``up_to_node``). ``params``, si fourni, est la liste des noms de
    paramètres de la fonction éditée (cf. ``param_names_from_raw``
    ci-dessus) : toujours visibles, en tête de liste. Ne modifie jamais
    ``nodes`` ni aucun nœud."""
    from .logic_ir import VariableRef  # import paresseux, cf. note plus haut
    result: list[VariableRef] = [VariableRef(p, "param", "local", None) for p in (params or [])]
    found = {"done": False}

    def _walk(body: list) -> None:
        if found["done"]:
            return
        is_target_list = up_to_node is not None and up_to_node is body
        for stmt in body:
            if found["done"]:
                return
            if not is_target_list and stmt is up_to_node:
                found["done"] = True
                return

            if stmt.kind == "leaf":
                for name in _c_declared_names(stmt.text):
                    result.append(VariableRef(name, "assignment", "local", None))
            elif stmt.kind == "for":
                for name in _c_declared_names(stmt.header.split(";", 1)[0]):
                    result.append(VariableRef(name, "loop_var", "local", None))
                _walk(stmt.children)
                if found["done"]:
                    return
            elif stmt.kind == "switch":
                for case in stmt.cases:
                    if found["done"]:
                        return
                    _walk(case.children)
            elif stmt.kind == "class":
                pass  # struct/class local : déclare un TYPE, pas une variable
            else:  # if / while : pas de nouvelle portée en C (même esprit que logic_ir)
                _walk(stmt.children)
                if found["done"]:
                    return
                for blist in stmt.branches.values():
                    if found["done"]:
                        return
                    _walk(blist)
                    if found["done"]:
                        return
        if is_target_list:
            found["done"] = True

    _walk(nodes)
    return result


# ═════════════════════════════════════════════════════════════════════════
# STRUCT / CLASS / TEMPLATE C++ — complète la palette de base du §14 restée
# en instruction simple éditable (voir en-tête du module) : ces nœuds
# restent, comme le reste du module, un remplacement chirurgical de
# [start, end] dans le fichier source réel (§4/§68/§71/§93), jamais un
# format séparé qui divergerait du code.
# ═════════════════════════════════════════════════════════════════════════

@dataclass
class ClassMember:
    """Un membre de struct/class : champ, méthode, spécificateur d'accès
    (public:/private:/protected:), ou zone non reconnue préservée opaque
    (union/struct imbriquée, macro...) — même principe que NativeNode
    "leaf" : jamais de perte silencieuse (§20/§71)."""
    kind: str                 # "field" | "method" | "access" | "leaf" | "class"
    text: str = ""             # field / access / leaf : texte brut
    signature: str = ""        # method uniquement : "Type nom(params) quals"
    body: list["NativeNode"] = field(default_factory=list)  # method uniquement
    # "method" côté Python uniquement (ex. ["@staticmethod", "@property"]) —
    # toujours vide côté C/C++ (pas de décorateurs dans ce langage) et pour
    # tout autre kind. Séparé de `signature` pour être édité par son propre
    # champ, exactement comme les décorateurs d'une classe imbriquée
    # (PyClassNode.decorators) plutôt que noyé dans une entrée mono-ligne.
    decorators: list[str] = field(default_factory=list)
    # "class" uniquement (Python : classe imbriquée, ex. `class Meta:` d'un
    # modèle Django) — un PyClassNode complet et récursif, jamais une
    # seconde représentation : mêmes primitives parse_class/render_class
    # que la classe englobante (§22/§ correctif « la classe n'est pas un
    # nœud spécial »). None pour tout autre kind, et toujours None côté
    # C/C++ (native_struct_class_widget.py ne lit jamais ce champ).
    nested: object = None


@dataclass
class StructClassNode:
    """struct/class C++, avec support des templates génériques
    (typename T, ...) — absent du prompt maître initial (87 §), ajouté ici
    pour couvrir ce que le client a signalé comme manquant."""
    keyword: str                # "struct" | "class"
    name: str = "MaClasse"
    template_params: str = ""   # "" si non générique — ex. "typename T, int N"
    bases: str = ""             # ": public A, private B" — vide si aucune
    members: list[ClassMember] = field(default_factory=list)


_ACCESS_RE = re.compile(r'^(public|private|protected)\s*:')
_TEMPLATE_RE = re.compile(r'^template\s*<')
_STRUCT_CLASS_RE = re.compile(r'^(struct|class)\s+([A-Za-z_]\w*)')


def _looks_like_method(header_before_paren: str) -> bool:
    """True si le texte juste avant '(' ressemble à un nom de méthode/
    constructeur/destructeur ('Type nom' ou '~Nom' ou 'operator...') plutôt
    qu'à un appel de fonction dans l'initialiseur d'un champ."""
    tail = header_before_paren.strip()
    if not tail:
        return False
    last_word = tail.split()[-1] if " " in tail or tail.count("\t") else tail
    return re.match(r'^(~?[A-Za-z_]\w*|operator.*)$', last_word) is not None


def parse_struct_or_class(code: str) -> "StructClassNode | None":
    """Analyse le texte complet d'une définition struct/class (template
    optionnel + signature + corps { ... } + ';' final). Retourne None si le
    texte ne correspond pas au patron reconnu — l'appelant garde alors le
    texte brut tel quel plutôt que de deviner (§70/§71)."""
    text = code.strip()
    template_params = ""
    if _TEMPLATE_RE.match(text):
        open_angle = text.index("<")
        close_angle = _find_matching(text, open_angle, "<", ">")
        template_params = text[open_angle + 1:close_angle].strip()
        text = text[close_angle + 1:].lstrip()

    m = _STRUCT_CLASS_RE.match(text)
    if not m:
        return None
    keyword, name = m.group(1), m.group(2)
    i = _skip_ws_and_comments(text, m.end())
    bases = ""
    if i < len(text) and text[i] == ":":
        brace_idx = text.index("{", i)
        bases = text[i:brace_idx].strip()
        i = brace_idx
    if i >= len(text) or text[i] != "{":
        return None
    close_b = _find_matching(text, i, "{", "}")
    body = text[i + 1:close_b]

    node = StructClassNode(keyword=keyword, name=name,
                            template_params=template_params, bases=bases)
    node.members = _parse_class_members(body)
    return node


def _parse_class_members(text: str) -> list[ClassMember]:
    members: list[ClassMember] = []
    i, n = 0, len(text)
    while True:
        i = _skip_ws_and_comments(text, i)
        if i >= n:
            break
        rest = text[i:]
        am = _ACCESS_RE.match(rest)
        if am:
            members.append(ClassMember("access", text=rest[:am.end()].strip()))
            i += am.end()
            continue

        semi = _find_top_level_semicolon(text, i)
        # Cherche un '{' de plus haut niveau situé AVANT ce ';' (signe
        # d'une méthode plutôt que d'un champ avec initialiseur simple).
        brace_idx = None
        depth = 0
        j = i
        in_str = None
        while j < n and j <= semi:
            c = text[j]
            if in_str:
                if c == "\\":
                    j += 2
                    continue
                if c == in_str:
                    in_str = None
                j += 1
                continue
            if c in ('"', "'"):
                in_str = c
            elif c in "([":
                depth += 1
            elif c in ")]":
                depth -= 1
            elif c == "{" and depth == 0:
                brace_idx = j
                break
            j += 1

        if brace_idx is not None and (semi >= n - 1 or brace_idx < semi):
            paren_open = text.find("(", i, brace_idx)
            if paren_open != -1 and _looks_like_method(text[i:paren_open]):
                paren_close = _find_matching(text, paren_open, "(", ")")
                signature = text[i:paren_close + 1].strip()
                k = _skip_ws_and_comments(text, paren_close + 1)
                brace_at = text.find("{", k)
                if brace_at > k:
                    signature += " " + text[k:brace_at].strip()
                close_b = _find_matching(text, brace_at, "{", "}")
                body_nodes = parse_block(text[brace_at + 1:close_b])
                members.append(ClassMember("method", signature=signature.strip(), body=body_nodes))
                end = close_b + 1
                k2 = _skip_ws_and_comments(text, end)
                if k2 < n and text[k2] == ";":  # ';' final optionnel (rare, toléré)
                    end = k2 + 1
                i = end
                continue
            # Bloc non reconnu (union/struct/class imbriquée, macro...) :
            # préservé opaque tel quel, jamais tronqué (§70).
            close_b = _find_matching(text, brace_idx, "{", "}")
            end = close_b + 1
            k2 = _skip_ws_and_comments(text, end)
            if k2 < n and text[k2] == ";":
                end = k2 + 1
            members.append(ClassMember("leaf", text=text[i:end].strip()))
            i = end
            continue

        end = semi + 1
        members.append(ClassMember("field", text=text[i:end].strip()))
        i = end
    return members


def _render_members(members: list[ClassMember], indent: str) -> list[str]:
    lines: list[str] = []
    outer = indent[:-4] if len(indent) >= 4 else ""
    for m in members:
        if m.kind == "access":
            lines.append(f"{outer}{m.text}")
        elif m.kind in ("field", "leaf"):
            for line in m.text.splitlines():
                lines.append(f"{indent}{line}" if line.strip() else "")
        elif m.kind == "method":
            lines.append(f"{indent}{m.signature} {{")
            for c in m.body:
                lines.extend(_render(c, indent + "    "))
            lines.append(f"{indent}}}")
    return lines


def render_struct_class(node: StructClassNode) -> str:
    """Régénère le texte C++ complet (template + struct/class + membres +
    ';' final) — même principe de splice chirurgical que
    regenerate_source (§4/§68/§93)."""
    lines: list[str] = []
    if node.template_params:
        lines.append(f"template<{node.template_params}>")
    header = f"{node.keyword} {node.name}"
    if node.bases:
        header += (f" {node.bases}" if node.bases.lstrip().startswith(":")
                    else f" : {node.bases}")
    lines.append(header + " {")
    lines.extend(_render_members(node.members, "    "))
    lines.append("};")
    return "\n".join(lines)


# ── Fabriques STRUCT / CLASS / TEMPLATE / membres ───────────────────────
def new_struct(name: str = "MaStruct") -> StructClassNode:
    return StructClassNode(keyword="struct", name=name,
                            members=[ClassMember("field", text="int valeur;")])


def new_class(name: str = "MaClasse") -> StructClassNode:
    return StructClassNode(keyword="class", name=name, members=[
        ClassMember("access", text="public:"),
        ClassMember("method", signature=f"{name}()", body=[new_leaf("// constructeur")]),
        ClassMember("access", text="private:"),
        ClassMember("field", text="int m_valeur = 0;"),
    ])


def new_template_class(name: str = "MaClasseGenerique", params: str = "typename T") -> StructClassNode:
    node = new_class(name)
    node.template_params = params
    return node


def new_template_struct(name: str = "MaStructGenerique", params: str = "typename T") -> StructClassNode:
    node = new_struct(name)
    node.template_params = params
    return node


def new_field(decl: str = "int champ;") -> ClassMember:
    decl = decl.strip()
    if not decl.endswith(";"):
        decl += ";"
    return ClassMember("field", text=decl)


def new_method(signature: str = "void methode()") -> ClassMember:
    return ClassMember("method", signature=signature.strip(), body=[new_leaf("// TODO")])


def new_access(level: str = "public") -> ClassMember:
    return ClassMember("access", text=f"{level.strip().rstrip(':')}:")


# ── ALLOCATE / FREE / CAST — reste de la palette de base du §14 ─────────
def new_alloc(type_name: str = "int", var: str = "p", count: str = "1", cxx: bool = True) -> NativeNode:
    """Instruction ALLOCATE — new[]/new ou malloc selon le dialecte choisi.
    Toujours une seule instruction leaf éditable : la validité réelle est
    laissée au compilateur (§72), jamais devinée ici."""
    count = count.strip() or "1"
    if cxx:
        text = (f"{type_name}* {var} = new {type_name}[{count}];" if count != "1"
                else f"{type_name}* {var} = new {type_name}();")
    else:
        text = f"{type_name}* {var} = ({type_name}*)malloc(sizeof({type_name}) * ({count}));"
    return NativeNode("leaf", text=text)


def new_free(var: str = "p", cxx: bool = True, array: bool = False) -> NativeNode:
    """Instruction FREE — delete[]/delete ou free(), avec remise à
    nullptr/NULL pour limiter les use-after-free (§ gestion mémoire fine,
    absente du prompt maître initial)."""
    if cxx:
        text = f"delete[] {var};\n{var} = nullptr;" if array else f"delete {var};\n{var} = nullptr;"
    else:
        text = f"free({var});\n{var} = NULL;"
    return NativeNode("leaf", text=text)


def new_cast(target_type: str = "int", expr: str = "x", style: str = "static") -> NativeNode:
    """Instruction CAST — style : static | dynamic | const | reinterpret | c
    (cast à l'ancienne, déconseillé mais reconnu — jamais interdit)."""
    if style == "c":
        text = f"({target_type})({expr})"
    else:
        kw = {"static": "static_cast", "dynamic": "dynamic_cast",
              "const": "const_cast", "reinterpret": "reinterpret_cast"}.get(style, "static_cast")
        text = f"{kw}<{target_type}>({expr})"
    return NativeNode("leaf", text=f"auto valeur_castee = {text};")


# ── NumPy zero-copy — absent du prompt maître initial ────────────────────
def generate_numpy_zero_copy_binding(struct_name: str, member: str,
                                      element_type: str = "double",
                                      rows_expr: str = "self.rows",
                                      cols_expr: str = "") -> str:
    """Génère un binding pybind11 (py::buffer_protocol) exposant le champ
    tableau natif ``member`` de ``struct_name`` à NumPy SANS COPIE : NumPy
    lit/écrit directement la mémoire C++ via le protocole buffer (PEP
    3118) — modifier le tableau côté Python modifie ``struct_name``.

    Choix assumé et documenté (le prompt maître ne détaille pas ce point) :
    tableau contigu row-major, un seul membre pointeur ; toute disposition
    plus complexe (strides non contigus, tableau de structs) doit être
    adaptée à la main — jamais silencieusement supposée correcte, même
    esprit que §10/§71 pour le reste du module."""
    ndim = 2 if cols_expr else 1
    dims = f"{{ {rows_expr}, {cols_expr} }}" if cols_expr else f"{{ {rows_expr} }}"
    strides = (f"{{ sizeof({element_type}) * ({cols_expr}), sizeof({element_type}) }}"
               if cols_expr else f"{{ sizeof({element_type}) }}")
    return f"""// Binding pybind11 zero-copy — {struct_name}.{member} ↔ numpy.ndarray
// Aucune copie mémoire : le tableau NumPy pointe directement sur la
// mémoire C++ de l'instance (durée de vie à la charge de l'appelant —
// garder l'objet C++ vivant tant que le ndarray est utilisé côté Python).
py::class_<{struct_name}>(m, "{struct_name}", py::buffer_protocol())
    .def_buffer([]({struct_name} &self) -> py::buffer_info {{
        return py::buffer_info(
            self.{member},                                  // pointeur, pas de copie
            sizeof({element_type}),                          // taille d'un élément
            py::format_descriptor<{element_type}>::format(), // dtype NumPy
            {ndim},                                          // nombre de dimensions
            {dims},                                          // dimensions
            {strides}                                        // strides (contigu, row-major)
        );
    }});
"""
