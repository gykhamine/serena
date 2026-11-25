"""JS IR — arbre d'instructions JavaScript imbriqué — Serena
=============================================================================
Comble le manque signalé : « JavaScript — aucun éditeur dédié n'existe
encore, alors qu'il est explicitement dans la liste visée ». Même patron
exact que native_ir.py (C/C++) et logic_ir.py (Python) — §3/§4/§20/§68/§71
du cahier des charges général : NODE GRAPH ↔ CODE synchronisés, le code
source reste la source de vérité, remplacement chirurgical [start, end]
plutôt que réécriture du fichier entier, zone non reconnue préservée telle
quelle plutôt que mal interprétée.

Comme pour le C/C++, il n'existe pas d'AST JS dans la stdlib Python : ce
module utilise donc, comme native_ir.py, un découpage par comptage
d'accolades/parenthèses plutôt qu'un vrai analyseur grammatical (aucune
dépendance externe type esprima/acorn — §4, cohérent avec le reste du
projet). Couvre : if/else, for classique, for...of, for...in, while,
fonctions (déclarées ou fléchées assignées à const/let/var), classes —
tout le reste (switch, try/catch, destructuring complexe, JSX, TS...) est
préservé en "leaf" opaque plutôt que d'être mal interprété (§70/§71) : la
validation réelle est laissée à Node/au bundler du projet, jamais un
second vérificateur de syntaxe parallèle (§72 équivalent JS).

NOTE (async_utils) : ce module n'a AUCUN appel bloquant (ni E/S disque, ni
réseau, ni sous-processus) — parse_block/regenerate_source/render_class
etc. ne font que du parsing/rendu en mémoire, par comptage d'accolades, sur
un SEUL bloc de code déjà en mémoire (le corps d'une fonction/classe visée
par l'éditeur no-code JS), jamais un fichier entier. Ils sont appelés en
boucle, de façon synchrone et volontairement instantanée, à CHAQUE
interaction dans l'arbre visuel (widgets/js_editor_widget.py,
widgets/js_class_widget.py...) pour garder l'UI et le code source
synchronisés en temps réel : les passer par run_async ajouterait une
latence/un scintillement perceptible sans aucun bénéfice (rien ici ne peut
geler la boucle GTK plus que quelques microsecondes). Aucun changement
n'a donc été apporté à ce fichier.

NE PASSE PAS PAR LE SYSTÈME i18n (voir patchs/i18n_extract.py::EXCLUDED_FILES,
correctif 23/09) : les squelettes de blocs (new_if/new_for/new_forof/
new_forin/new_while/new_dowhile/new_try/new_finally/new_function...)
posent du texte via un champ `text=`/`header=` qui est en réalité du CODE
JS à écrire tel quel dans le fichier de l'utilisateur (`// TODO`,
`console.error(e);`...), jamais un texte lu par l'utilisateur — ce n'est
pas multilingue par nature. Ce fichier est donc volontairement exclu des
extracteurs/patchs i18n_extract*.py — ne pas l'y réintégrer, et ne jamais
remplacer ces littéraux par un appel t()/tf()."""
from __future__ import annotations
import re
from dataclasses import dataclass, field

from .native_ir import (  # réutilisation directe — comptage de blocs
    NativeSyntaxError, _skip_ws_and_comments, _find_matching, _find_top_level_semicolon,
    ClassMember, _split_top_level_commas,
    _DO_TRY_KINDS, parse_do_try, render_do_try,  # do/while + try/catch/finally : partagés avec C/C++
)


@dataclass
class JsNode:
    """Nœud éditable de l'arbre de logique JS.

    - ``kind`` : "if" | "for" | "forof" | "forin" | "while" | "dowhile" | "try" |
      "catch" | "finally" | "leaf".
    - ``header`` : condition (if/while), en-tête (init; cond; incr) pour
      "for", ou "variable of/in itérable" pour forof/forin — vide en leaf.
    - ``text`` : instruction brute pour "leaf".
    - ``children`` : corps principal.
    - ``branches`` : {"else": [...]} pour if — comme en C/C++, un "else if"
      est un "if" imbriqué dans la branche "else".
    - ``is_async`` : ``kind == "func"`` uniquement — fonction déclarée
      imbriquée définie avec ``async function``.
    - ``nested`` : ``kind == "class"`` uniquement — un ``JsClassNode``
      complet et récursif (§correctif « construction paresseuse », voir
      ``parse_block`` ci-dessous), ``None`` pour tout autre kind.
    """
    kind: str
    header: str = ""
    text: str = ""
    children: list["JsNode"] = field(default_factory=list)
    branches: dict = field(default_factory=dict)
    is_async: bool = False
    nested: object = None
    # §unification JS/universal_builder_dialog : métadonnées d'origine,
    # ignorées par la régénération de source — même rôle que
    # logic_ir.LogicNode.meta (ex. {"dependency": True} pour une feuille
    # produite par l'explorateur de dépendances plutôt que tapée à la main).
    meta: dict = field(default_factory=dict)


_KEYWORD_RE = re.compile(r'^(if|for|while|else|do|try|catch|finally)\b')
_FOR_OF_IN_RE = re.compile(r'^(const|let|var)?\s*([A-Za-z_$][\w$]*|\[[^\]]*\]|\{[^}]*\})\s+(of|in)\s+')
# §correctif « construction paresseuse » (même bug que logic_ir.py côté
# Python, §échange du 13/09/2026) : une fonction déclarée OU une classe
# DÉFINIE À L'INTÉRIEUR d'un bloc (corps de fonction, de méthode, branche
# if/for/while...) n'était reconnue par aucun mot-clé de _KEYWORD_RE —
# elle tombait dans la capture générique "jusqu'au ';' de plus haut
# niveau" (voir fin de parse_block), qui n'attend jamais de ';' après une
# accolade fermante de fonction/classe : elle avalait donc TOUT LE RESTE
# du bloc en un seul "leaf" opaque, texte brut non structuré, non
# éditable autrement qu'en tapant du code — exactement le même symptôme
# que le bug Python (mais silencieusement plus destructeur ici, puisque
# tout le code qui suit disparaissait aussi dans ce même leaf).
_FUNC_KEYWORD_RE = re.compile(r'^(async\s+)?function\b')
_NESTED_NAME_RE = re.compile(r'[A-Za-z_$][\w$]*')


def _classify_for_header(header: str) -> tuple[str, str]:
    """Distingue for(init;cond;incr) classique de for...of / for...in —
    même en-tête textuel que celui capturé entre parenthèses."""
    m = _FOR_OF_IN_RE.match(header.strip())
    if m:
        return ("forof" if m.group(3) == "of" else "forin"), header.strip()
    return "for", header


def parse_block(text: str) -> list[JsNode]:
    """Découpe un corps de bloc JS (contenu ENTRE les accolades d'une
    fonction, d'un if, d'un for...) en liste de JsNode frères — même
    algorithme que native_ir.parse_block, adapté aux 3 variantes de for."""
    nodes: list[JsNode] = []
    i = 0
    n = len(text)
    while True:
        i = _skip_ws_and_comments(text, i)
        if i >= n:
            break
        rest = text[i:]
        m = _KEYWORD_RE.match(rest)
        word = m.group(1) if m else None
        if word and i + len(word) < n and (text[i + len(word)].isalnum() or text[i + len(word)] == "_"):
            word = None

        if word == "else":
            end = _find_top_level_semicolon(text, i) + 1
            nodes.append(JsNode("leaf", text=text[i:end].strip()))
            i = end
            continue

        if word in _DO_TRY_KINDS:
            res = parse_do_try(text, i, word, parse_block, JsNode)
            if res:
                nodes.append(res[0])
                i = res[1]
                continue

        if word in ("if", "for", "while"):
            paren_open = rest.find("(", len(word))
            if paren_open == -1:
                end = _find_top_level_semicolon(text, i) + 1
                nodes.append(JsNode("leaf", text=text[i:end].strip()))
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
                stmt_end = _find_top_level_semicolon(text, j) + 1
                body_text = text[j:stmt_end]
                after = stmt_end

            kind = word
            if word == "for":
                kind, header = _classify_for_header(header)
            node = JsNode(kind, header=header, children=parse_block(body_text))
            if word == "if":
                k = _skip_ws_and_comments(text, after)
                if text[k:k + 4] == "else" and (k + 4 >= n or not (text[k + 4].isalnum() or text[k + 4] == "_")):
                    k2 = _skip_ws_and_comments(text, k + 4)
                    if k2 < n and text[k2] == "{":
                        b2 = _find_matching(text, k2, "{", "}")
                        node.branches["else"] = parse_block(text[k2 + 1:b2])
                        after = b2 + 1
                    else:
                        sub = parse_block(text[k2:])
                        node.branches["else"] = sub[:1] if sub else []
                        after = n
            nodes.append(node)
            i = after
            continue

        # Fonction déclarée imbriquée — "function nom(params) { ... }" ou
        # "async function nom(params) { ... }" (nom optionnel, générateur
        # "function*" toléré et préservé dans l'en-tête affiché/édité).
        fm = _FUNC_KEYWORD_RE.match(rest)
        if fm:
            is_async = bool(fm.group(1))
            k = _skip_ws_and_comments(text, i + fm.end())
            star = ""
            if k < n and text[k] == "*":
                star = "*"
                k = _skip_ws_and_comments(text, k + 1)
            name_m = _NESTED_NAME_RE.match(text[k:])
            name = name_m.group(0) if name_m else ""
            k2 = k + len(name)
            paren_open = text.find("(", k2)
            if paren_open != -1:
                paren_close = _find_matching(text, paren_open, "(", ")")
                params = text[paren_open + 1:paren_close].strip()
                j = _skip_ws_and_comments(text, paren_close + 1)
                if j < n and text[j] == "{":
                    brace_close = _find_matching(text, j, "{", "}")
                    body_text = text[j + 1:brace_close]
                    header = f"{star}{name}({params})" if name else f"{star}({params})"
                    node = JsNode("func", header=header, is_async=is_async,
                                  children=parse_block(body_text))
                    nodes.append(node)
                    i = brace_close + 1
                    continue
            # Motif inattendu (pas de '(' ou pas de corps '{...}') : jamais
            # deviné, on laisse tomber dans la capture générique ci-dessous
            # plutôt que de mal découper (§70/§71).

        # Classe imbriquée — "class Nom [extends Base] { ... }" définie à
        # l'intérieur d'un bloc (corps de fonction/méthode/branche). Un
        # JsClassNode complet et récursif, produit par EXACTEMENT le même
        # code que parse_class/_parse_js_class_members (§22 : aucun
        # second analyseur), jamais un second "leaf" opaque.
        cm = _JS_CLASS_RE.match(rest)
        if cm:
            name = cm.group(3)
            k = _skip_ws_and_comments(text, i + cm.end())
            brace_idx = text.find("{", k)
            header_part = text[k:brace_idx].strip() if brace_idx != -1 else None
            valid_header = header_part is not None and (not header_part or header_part.startswith("extends"))
            if valid_header:
                bases = header_part[len("extends"):].strip() if header_part.startswith("extends") else ""
                close_b = _find_matching(text, brace_idx, "{", "}")
                members = _parse_js_class_members(text[brace_idx + 1:close_b])
                nested = JsClassNode(name=name, bases=bases, export=bool(cm.group(1)),
                                      export_default=bool(cm.group(2)), members=members)
                nodes.append(JsNode("class", header=name, nested=nested))
                i = close_b + 1
                continue
            # Texte inattendu avant '{' : jamais deviné (§70), capture
            # générique ci-dessous.

        if rest.lstrip().startswith("{"):
            b0 = i + rest.index("{")
            b1 = _find_matching(text, b0, "{", "}")
            nodes.append(JsNode("leaf", text=text[i:b1 + 1].strip()))
            i = b1 + 1
            continue
        end = _find_top_level_semicolon(text, i) + 1
        nodes.append(JsNode("leaf", text=text[i:end].strip()))
        i = end
    return nodes


# ── Fabriques ────────────────────────────────────────────────────────────
def new_if() -> JsNode:
    return JsNode("if", header="condition", children=[JsNode("leaf", text="// TODO")])


def new_for() -> JsNode:
    return JsNode("for", header="let i = 0; i < n; i++", children=[JsNode("leaf", text="// TODO")])


def new_forof() -> JsNode:
    return JsNode("forof", header="const item of iterable", children=[JsNode("leaf", text="// TODO")])


def new_forin() -> JsNode:
    return JsNode("forin", header="const key in obj", children=[JsNode("leaf", text="// TODO")])


def new_while() -> JsNode:
    return JsNode("while", header="condition", children=[JsNode("leaf", text="// TODO")])


def new_dowhile() -> JsNode:
    return JsNode("dowhile", header="condition", children=[JsNode("leaf", text="// TODO")])


def new_try() -> list[JsNode]:
    """try + catch : deux nœuds frères insérés ensemble (un try seul est invalide)."""
    return [JsNode("try", children=[JsNode("leaf", text="// TODO")]),
            JsNode("catch", header="e", children=[JsNode("leaf", text="console.error(e);")])]


def new_finally() -> JsNode:
    return JsNode("finally", children=[JsNode("leaf", text="// TODO")])


def new_leaf(text: str = "// TODO") -> JsNode:
    return JsNode("leaf", text=text.strip() or "// TODO")


# ── Régénération de code (NODE GRAPH → JS réel) ──────────────────────────
_HEADER_KEYWORD = {"if": "if", "while": "while", "for": "for", "forof": "for", "forin": "for"}


def _render(node: JsNode, indent: str) -> list[str]:
    if node.kind == "leaf":
        stmt = node.text.strip()
        if not stmt:
            return []
        return [f"{indent}{line}" if line.strip() else "" for line in stmt.splitlines()]
    if node.kind == "func":
        prefix = "async function " if node.is_async else "function "
        lines = [f"{indent}{prefix}{node.header} {{"]
        for c in node.children:
            lines.extend(_render(c, indent + "  "))
        lines.append(f"{indent}}}")
        return lines
    if node.kind in _DO_TRY_KINDS.values():
        return render_do_try(node, indent, "  ", _render)
    if node.kind == "class":
        if node.nested is None:
            return []
        nested_src = render_class(node.nested)
        return [f"{indent}{line}" if line.strip() else "" for line in nested_src.splitlines()]
    keyword = _HEADER_KEYWORD.get(node.kind, node.kind)
    lines = [f"{indent}{keyword} ({node.header}) {{"]
    for c in node.children:
        lines.extend(_render(c, indent + "  "))
    lines.append(f"{indent}}}")
    if node.kind == "if" and node.branches.get("else"):
        lines.append(f"{indent}else {{")
        for c in node.branches["else"]:
            lines.extend(_render(c, indent + "  "))
        lines.append(f"{indent}}}")
    return lines


def regenerate_source(nodes: list[JsNode]) -> str:
    lines: list[str] = []
    for n in nodes:
        lines.extend(_render(n, ""))
    return "\n".join(lines)


def render_indented_body(nodes: list[JsNode], indent: str) -> str:
    """Comme regenerate_source, mais réindenté — prêt à être splicé dans le
    corps { ... } d'une fonction existante (remplacement de
    [line_start, line_end], jamais réécriture du fichier entier)."""
    lines: list[str] = []
    for n in nodes:
        lines.extend(_render(n, indent))
    return "\n".join(lines) + "\n"


# ═════════════════════════════════════════════════════════════════════════
# Détection automatique des variables déclarées — prompt_iteration
# "expressions_variables" §2.1, réplique JS de logic_ir.collect_declared_
# variables (§22 : ``VariableRef`` réutilisé TEL QUEL depuis logic_ir.py,
# import PARESSEUX ci-dessous — même raison que native_ir.py : éviter un
# import circulaire dont la réussite dépendrait de l'ordre de chargement
# des modules). Contrairement au C/C++, un nœud "func" (fonction déclarée
# imbriquée) existe déjà dans cet IR : la portée globale/locale (et la
# fermeture d'une fonction imbriquée sur ses fonctions englobantes) suit
# donc EXACTEMENT le même algorithme que logic_ir.py côté "def" Python,
# adapté au vocabulaire JS (let/const/var, for/for...of/for...in).
# ═════════════════════════════════════════════════════════════════════════
_JS_DECL_RE = re.compile(r'^\s*(?:let|const|var)\s+(.+?);?\s*$')
_JS_ID_RE = re.compile(r'[A-Za-z_$][\w$]*')


def _js_declarator_names(target: str) -> list[str]:
    """Nom(s) d'un déclarateur ``nom``, ``nom = valeur`` ou destructuration
    ``{a, b}``/``[a, b]`` — noms simples uniquement (§70 : une clé
    renommée ``{a: renamed}`` ou une valeur par défaut de destructuration
    ne sont pas sur-interprétées, on prend tous les identifiants trouvés,
    approche volontairement prudente plutôt qu'un vrai analyseur)."""
    target = target.split("=", 1)[0].strip()
    if target.startswith("..."):
        target = target[3:].strip()
    if target[:1] in "{[":
        return _JS_ID_RE.findall(target)
    m = _JS_ID_RE.match(target)
    return [m.group(0)] if m else []


def _js_declared_names(stmt_text: str) -> list[str]:
    """Noms déclarés par une instruction ``let``/``const``/``var`` (une
    ou plusieurs, séparées par des virgules de profondeur 0) — [] pour
    toute autre instruction (réassignation, appel, return...)."""
    m = _JS_DECL_RE.match(stmt_text.strip())
    if not m:
        return []
    names: list[str] = []
    for declarator in _split_top_level_commas(m.group(1)):
        names.extend(_js_declarator_names(declarator.strip()))
    return names


def param_names_from_raw(params_raw: str) -> list[str]:
    """Noms de paramètres à partir du texte brut entre parenthèses d'une
    signature (``JsFunctionSchema.params_raw``, fourni par l'appelant —
    ce module reste générique/sans dépendance, §22)."""
    names: list[str] = []
    for part in _split_top_level_commas(params_raw or ""):
        names.extend(_js_declarator_names(part.strip()))
    return names


def _js_func_header_params(header: str) -> list[str]:
    """Noms de paramètres à partir d'un en-tête ``nom(params)``/``(params)``
    d'un nœud "func" imbriqué (voir JsNode.header) — même logique que
    param_names_from_raw, appliquée au texte déjà entre parenthèses."""
    i, j = header.find("("), header.rfind(")")
    if i == -1 or j == -1 or j <= i:
        return []
    return param_names_from_raw(header[i + 1:j])


def collect_declared_variables(nodes: list, up_to_node=None,
                                top_params: list[str] | None = None) -> list["VariableRef"]:
    """Scan POSITIONNEL en LECTURE SEULE, même contrat/règle de portée que
    logic_ir.collect_declared_variables (voir sa docstring pour le détail
    de ``up_to_node`` et de la fermeture des fonctions imbriquées).
    ``top_params``, si fourni : noms de paramètres de LA fonction éditée
    par ce widget (racine de l'arbre — pas un nœud "func" imbriqué,
    extraits par l'appelant via ``param_names_from_raw``, ce module reste
    générique/sans dépendance, §22) — toujours visibles, en tête de
    liste. Ne modifie jamais ``nodes`` ni aucun nœud."""
    from .logic_ir import VariableRef  # import paresseux, cf. note plus haut
    result: list[VariableRef] = [VariableRef(p, "param", "global", None) for p in (top_params or [])]
    found = {"done": False}

    def _walk(body: list, func_stack: list) -> None:
        if found["done"]:
            return
        is_target_list = up_to_node is not None and up_to_node is body
        for stmt in body:
            if found["done"]:
                return
            if not is_target_list and stmt is up_to_node:
                found["done"] = True
                return

            scope = "local" if func_stack else "global"
            owner = func_stack[-1] if func_stack else None

            if stmt.kind == "leaf":
                for name in _js_declared_names(stmt.text):
                    result.append(VariableRef(name, "assignment", scope, owner))
            elif stmt.kind == "for":
                for name in _js_declared_names(stmt.header.split(";", 1)[0]):
                    result.append(VariableRef(name, "loop_var", scope, owner))
                _walk(stmt.children, func_stack)
                if found["done"]:
                    return
            elif stmt.kind in ("forof", "forin"):
                m = _FOR_OF_IN_RE.match(stmt.header.strip())
                if m:
                    for name in _js_declarator_names(m.group(2)):
                        result.append(VariableRef(name, "loop_var", scope, owner))
                _walk(stmt.children, func_stack)
                if found["done"]:
                    return
            elif stmt.kind == "func":
                start_len = len(result)
                for pname in _js_func_header_params(stmt.header):
                    result.append(VariableRef(pname, "param", "local", stmt))
                _walk(stmt.children, func_stack + [stmt])
                if found["done"]:
                    return
                del result[start_len:]  # hors de portée une fois la fonction quittée
            elif stmt.kind == "catch":
                start_len = len(result)
                result.extend(VariableRef(nm, "except_as", scope, owner) for nm in _js_declarator_names(stmt.header))
                _walk(stmt.children, func_stack)
                if found["done"]:
                    return
                del result[start_len:]  # paramètre du catch : limité à SON bloc
            elif stmt.kind == "class":
                pass  # membres non exposés ici (mêmes limites que logic_ir côté attributs de classe)
            else:  # if / while
                _walk(stmt.children, func_stack)
                if found["done"]:
                    return
                for blist in stmt.branches.values():
                    if found["done"]:
                        return
                    _walk(blist, func_stack)
                    if found["done"]:
                        return
        if is_target_list:
            found["done"] = True

    _walk(nodes, [])
    return result


# ═════════════════════════════════════════════════════════════════════════
# CLASS JavaScript — complète, pour JS, ce que native_ir.py fait pour
# struct/class C++ et logic_ir.py pour class Python (registre no-code
# kind="whole", §21/priorité 6 : « les classes Python/JS restaient sans
# bouton 🧬 »). Même principe que le reste de ce module : comptage
# d'accolades plutôt qu'un vrai analyseur (pas d'esprima/acorn, §4), zone
# non reconnue (propriété calculée ``[Symbol.iterator]``, classe imbriquée,
# décorateur TC39...) préservée opaque en "leaf" plutôt que mal interprétée
# (§70/§71). ``ClassMember`` est réutilisé TEL QUEL depuis native_ir.py —
# simple conteneur de données déjà partagé avec logic_ir.py, pas une
# nouvelle structure par langage (§22). Le corps de chaque méthode reste un
# ``list[JsNode]`` construit par ``parse_block`` et régénéré par ``_render``
# — exactement le même mécanisme que le corps d'une fonction JS ordinaire.
# ═════════════════════════════════════════════════════════════════════════
# CORRECTIF : parser.py détecte lui-même un bloc "class" JS avec
# ``^(export\s+)?(default\s+)?class\s+(\w+)`` (voir la détection de blocs
# JS) et conserve ce préfixe TEL QUEL dans block["code"] — le pattern le
# plus courant en module ES (``export class Foo {}`` /
# ``export default class Foo {}``). _JS_CLASS_RE, lui, n'acceptait que
# ``class Foo {}`` sans préfixe : toute classe exportée faisait donc
# échouer parse_class (retour None), et le bouton 🧬 restait visible mais
# silencieusement inopérant (§70 : ne jamais deviner, mais ici ce n'était
# même pas un cas ambigu — juste un préfixe non prévu).
_JS_CLASS_RE = re.compile(r'^(export\s+)?(default\s+)?class\s+([A-Za-z_$][\w$]*)')
_JS_METHOD_HEAD_RE = re.compile(
    r'^(static\s+)?(async\s+)?(get\s+|set\s+)?(\*\s*)?(#?[A-Za-z_$][\w$]*)$'
)


@dataclass
class JsClassNode:
    """class JavaScript — pas de mot-clé struct/template comme en C++ (rien
    à choisir), ``bases`` correspond au texte après ``extends`` (vide si
    aucun). ``export``/``export_default`` préservent le préfixe ES module
    d'origine (§ correctif ci-dessus) pour une régénération fidèle."""
    name: str = "MaClasse"
    bases: str = ""
    export: bool = False
    export_default: bool = False
    members: list[ClassMember] = field(default_factory=list)


def _looks_like_js_method_head(head: str) -> bool:
    return bool(_JS_METHOD_HEAD_RE.match(head.strip()))


def _parse_js_class_members(text: str) -> list[ClassMember]:
    members: list[ClassMember] = []
    i, n = 0, len(text)
    while True:
        i = _skip_ws_and_comments(text, i)
        if i >= n:
            break
        semi = _find_top_level_semicolon(text, i)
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
            if c in ('"', "'", "`"):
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
            if paren_open != -1 and _looks_like_js_method_head(text[i:paren_open]):
                paren_close = _find_matching(text, paren_open, "(", ")")
                signature = text[i:paren_close + 1].strip()
                close_b = _find_matching(text, brace_idx, "{", "}")
                body_nodes = parse_block(text[brace_idx + 1:close_b])
                members.append(ClassMember("method", signature=signature, body=body_nodes))
                i = close_b + 1
                continue
            # Non reconnu (propriété calculée [Symbol...], classe/objet
            # imbriqué...) : préservé opaque tel quel, jamais tronqué (§70).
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


def parse_class(code: str) -> "JsClassNode | None":
    """Analyse le texte complet d'une définition ``class Nom [extends
    Base] { ... }``. Retourne None si le texte ne correspond pas au patron
    reconnu — l'appelant garde alors le texte brut tel quel plutôt que de
    deviner (§70/§71, même garde-fou que native_ir.parse_struct_or_class)."""
    text = code.strip()
    m = _JS_CLASS_RE.match(text)
    if not m:
        return None
    is_export = bool(m.group(1))
    is_default = bool(m.group(2))
    name = m.group(3)
    i = _skip_ws_and_comments(text, m.end())
    try:
        brace_idx = text.index("{", i)
    except ValueError:
        return None
    header_part = text[i:brace_idx].strip()
    bases = ""
    if header_part.startswith("extends"):
        bases = header_part[len("extends"):].strip()
    elif header_part:
        return None  # texte inattendu avant '{' : on ne devine pas (§70)
    close_b = _find_matching(text, brace_idx, "{", "}")
    members = _parse_js_class_members(text[brace_idx + 1:close_b])
    return JsClassNode(name=name, bases=bases, export=is_export,
                        export_default=is_default, members=members)


def _render_js_members(members: list[ClassMember], indent: str) -> list[str]:
    lines: list[str] = []
    for m in members:
        if m.kind in ("field", "leaf"):
            for line in m.text.splitlines():
                lines.append(f"{indent}{line}" if line.strip() else "")
        elif m.kind == "method":
            lines.append(f"{indent}{m.signature} {{")
            for c in m.body:
                lines.extend(_render(c, indent + "  "))
            lines.append(f"{indent}}}")
    return lines


def render_class(node: JsClassNode) -> str:
    """Régénère le texte JS complet — même principe de reconstruction
    textuelle que native_ir.render_struct_class/logic_ir.render_class."""
    header = "class " + node.name
    if node.bases:
        header += f" extends {node.bases}"
    if node.export_default:
        header = "export default " + header
    elif node.export:
        header = "export " + header
    lines = [header + " {"]
    lines.extend(_render_js_members(node.members, "  "))
    lines.append("}")
    return "\n".join(lines)


def new_field(decl: str = "valeur = null;") -> ClassMember:
    decl = decl.strip()
    if not decl.endswith(";"):
        decl += ";"
    return ClassMember("field", text=decl)


def new_method(signature: str = "methode()") -> ClassMember:
    return ClassMember("method", signature=signature.strip(), body=[new_leaf("// TODO")])


# ── Fabriques "func"/"class" imbriqués — insertion depuis N'IMPORTE QUEL
# niveau de l'arbre (corps de fonction, branche if/for/while...), même
# principe que logic_ir.new_def/new_nested_class côté Python. ───────────
def new_func() -> JsNode:
    return JsNode("func", header="fonction(param)", children=[JsNode("leaf", text="// TODO")])


def new_async_func() -> JsNode:
    return JsNode("func", header="fonction(param)", is_async=True,
                  children=[JsNode("leaf", text="// TODO")])


def new_nested_class() -> JsNode:
    return JsNode("class", header="MaClasse", nested=JsClassNode(name="MaClasse", members=[]))
