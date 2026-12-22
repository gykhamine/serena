"""Logic IR — arbre d'instructions imbriqué, partagé par TOUS les éditeurs
no-code — Serena
=============================================================================
Réponse au chantier documenté (et volontairement reporté) en tête de
widgets/django_view_analyzer.py : « Étendre ce schéma en un véritable IR
(conditions/boucles/try/match/expressions/appels reconstructibles un à un)
[...] reste un chantier à part entière [...] laissé pour une itération
ultérieure. » et de widgets/django_admin_analyzer.py : « ready() et tout
attribut non reconnu restent toujours en lecture seule (logique arbitraire) ».

Plutôt que de réinventer une représentation parallèle (source d'incohérences
et de pertes silencieuses, interdites par le cahier des charges §20/§93/
§110), chaque nœud éditable de cet IR EST un nœud `ast` réel du langage
Python — la même stdlib déjà utilisée par tous les analyseurs Django de
l'app. La régénération de code passe par `ast.unparse()` (Python ≥ 3.9),
qui garantit un code Python valide et sémantiquement équivalent (le
formatage peut différer de l'original à l'octet près — jamais promis
identique, mais jamais non plus silencieusement faussé ou tronqué).

Permet l'imbrication ARBITRAIRE des structures de contrôle — condition
(If/elif/else), boucle (For/While, avec leur else), exception
(Try/except*/else/finally), branchement par motif (Match/case) — chacune
pouvant contenir n'importe quelle autre structure de contrôle ou
instruction simple (assignation, appel, return, raise, with, break,
continue, pass, ...) à n'importe quelle profondeur, exactement comme le
permettrait du code Python écrit à la main.

Générique et sans dépendance à Django : ce module ne connaît ni vues, ni
ModelAdmin, ni AppConfig. Chaque éditeur no-code (django_view_analyzer.py,
django_admin_analyzer.py, et tout futur éditeur similaire) construit un
arbre `list[LogicNode]` à partir du corps ast qui l'intéresse
(build_body), le confie à widgets/logic_editor_widget.py pour l'édition,
puis régénère le texte source de ce corps (render_indented_body) pour le
réinjecter chirurgicalement dans le fichier — même patron backup .bak +
ast.parse() de vérification que le reste de l'app.
"""
from __future__ import annotations
from .i18n import t, tf
import ast
from dataclasses import dataclass, field

# Types de nœuds « structure de contrôle » pris en charge pour
# l'imbrication (demande utilisateur : boucles, conditions, exceptions,
# match). ast.Match n'existe qu'à partir de Python 3.10 — géré en douceur.
_MATCH_TYPE = getattr(ast, "Match", None)


class LogicSyntaxError(ValueError):
    """Levée quand du code saisi par l'utilisateur (condition, expression,
    instruction) n'est pas du Python valide — jamais silencieusement
    ignorée, toujours remontée à l'UI pour affichage."""


@dataclass
class LogicNode:
    """Nœud éditable de l'arbre de logique.

    - ``ast_node`` est le nœud ast réel — LA source de vérité pour la
      régénération de code ; les mutations faites via les fonctions
      ``set_*``/``insert_*``/``remove_*`` de ce module l'affectent en place.
    - ``children`` est le corps principal du nœud (body d'un if/for/while/
      try, ou liste vide pour une instruction simple "leaf").
    - ``branches`` couvre les corps secondaires imbriqués propres à chaque
      type : {"elif": [LogicNode try/if unique]} ou {"else": [...]} pour
      if/for/while, {"handler_i::except ...": [...], "else": [...],
      "finally": [...]} pour try, {"case_i::CAS ...": [...]} pour match.
      Chaque liste de branche est elle-même un arbre récursif complet :
      l'imbrication est donc illimitée en profondeur.
    - ``meta`` : métadonnées d'origine, ignorées par la régénération de
      code (jamais lues par ``_rebuild_stmt``/``regenerate_source``) —
      sert uniquement à l'UI. Utilisé aujourd'hui pour marquer
      ``{"dependency": True}`` sur une feuille insérée depuis
      l'explorateur de dépendances (widgets/universal_builder_dialog.py) :
      permet à widgets/logic_editor_widget.py d'y proposer un bouton
      « 🔁 » qui rouvre le même formulaire pour la remplacer, au lieu de
      forcer une édition de texte brut pour un non-développeur.
    """
    kind: str  # "if" | "for" | "while" | "try" | "match" | "leaf"
    ast_node: ast.AST
    summary: str
    children: list["LogicNode"] = field(default_factory=list)
    branches: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)


def _unparse(node: ast.AST) -> str:
    try:
        return ast.unparse(node).strip()
    except Exception:
        return "<?>"


def _summarize(stmt: ast.stmt) -> str:
    if isinstance(stmt, ast.Break):
        return "break"
    if isinstance(stmt, ast.Continue):
        return "continue"
    if isinstance(stmt, ast.Pass):
        return "pass"
    return _unparse(stmt)


def build_node(stmt: ast.stmt) -> LogicNode:
    """Construit récursivement un LogicNode (et tous ses enfants/branches)
    à partir d'une instruction ast réelle."""
    if isinstance(stmt, ast.If):
        node = LogicNode("if", stmt, f"SI {_unparse(stmt.test)}", build_body(stmt.body))
        if len(stmt.orelse) == 1 and isinstance(stmt.orelse[0], ast.If):
            node.branches["elif"] = [build_node(stmt.orelse[0])]
        elif stmt.orelse:
            node.branches["else"] = build_body(stmt.orelse)
        return node
    if isinstance(stmt, ast.For):
        summary = f"POUR {_unparse(stmt.target)} DANS {_unparse(stmt.iter)}"
        node = LogicNode("for", stmt, summary, build_body(stmt.body))
        if stmt.orelse:
            node.branches["else"] = build_body(stmt.orelse)
        return node
    if isinstance(stmt, ast.While):
        node = LogicNode("while", stmt, f"TANT QUE {_unparse(stmt.test)}", build_body(stmt.body))
        if stmt.orelse:
            node.branches["else"] = build_body(stmt.orelse)
        return node
    if isinstance(stmt, ast.Try):
        node = LogicNode("try", stmt, "ESSAYER", build_body(stmt.body))
        for i, h in enumerate(stmt.handlers):
            label = tf("logic_ir.py:126:22", _unparse(h.type)) if h.type else "except"
            if h.name:
                label += f" as {h.name}"
            node.branches[f"handler_{i}::{label}"] = build_body(h.body)
        if stmt.orelse:
            node.branches["else"] = build_body(stmt.orelse)
        if stmt.finalbody:
            node.branches["finally"] = build_body(stmt.finalbody)
        return node
    if _MATCH_TYPE and isinstance(stmt, _MATCH_TYPE):
        node = LogicNode("match", stmt, f"SELON {_unparse(stmt.subject)}", [])
        for i, case in enumerate(stmt.cases):
            pattern = _unparse(case.pattern)
            guard = f" SI {_unparse(case.guard)}" if case.guard else ""
            node.branches[f"case_{i}::CAS {pattern}{guard}"] = build_body(case.body)
        return node
    # §correctif « construction paresseuse » : une fonction ou une classe
    # DÉFINIE À L'INTÉRIEUR d'un corps (méthode, fonction, autre classe)
    # retombait jusqu'ici dans le cas générique "leaf" — tout son texte
    # (signature ET corps entier) s'affichait comme une seule ligne de
    # texte brut non structurée, sans aucun sous-formulaire, exactement
    # comme n'importe quelle instruction simple. « class »/« def » ne
    # sont pas des instructions plus spéciales que « if »/« for » : ce
    # sont des nœuds récursifs de plus, avec leur propre corps
    # (node.children, un `list[LogicNode]` ordinaire, ré-éditable et
    # ré-imbricable à l'identique de tout le reste — donc une fonction
    # imbriquée peut elle-même définir une fonction ou une classe, à
    # profondeur illimitée, sans code supplémentaire).
    if isinstance(stmt, (ast.With, ast.AsyncWith)):
        prefix = "AVEC ASYNC" if isinstance(stmt, ast.AsyncWith) else "AVEC"
        items = "; ".join(
            (_unparse(i.context_expr) + (" as " + _unparse(i.optional_vars) if i.optional_vars else ""))
            for i in stmt.items
        )
        return LogicNode("with", stmt, f"{prefix} {items}", build_body(stmt.body))
    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
        node = LogicNode("def", stmt, _function_signature_text(stmt), build_body(stmt.body))
        return node
    if isinstance(stmt, ast.ClassDef):
        node = LogicNode("class", stmt, _class_header_text(stmt), build_body(stmt.body))
        return node
    return LogicNode("leaf", stmt, _summarize(stmt), [])


def _function_signature_text(stmt) -> str:
    """« nom(params) -> retour: » — SANS le préfixe 'def '/'async def '
    (affiché à part par l'UI, comme le préfixe 'SI '/'TANT QUE ' des
    autres nœuds). Construit via une copie superficielle sans corps ni
    décorateurs (déjà affichés/édités séparément) puis ast.unparse, pour
    ne jamais reconstruire une signature « à la main » (§22)."""
    import copy
    shallow = copy.copy(stmt)
    shallow.body = [ast.Pass()]
    shallow.decorator_list = []
    first_line = _unparse(shallow).splitlines()[0]
    prefix = "async def " if isinstance(stmt, ast.AsyncFunctionDef) else "def "
    return first_line[len(prefix):] if first_line.startswith(prefix) else first_line


def _class_header_text(stmt: ast.ClassDef) -> str:
    """« Nom(bases): » — sans le préfixe 'class ' ni les décorateurs,
    même logique que _function_signature_text ci-dessus."""
    bases = ", ".join(_unparse(b) for b in stmt.bases)
    if stmt.keywords:
        kw = ", ".join(f"{k.arg}={_unparse(k.value)}" for k in stmt.keywords)
        bases = f"{bases}, {kw}" if bases else kw
    return f"{stmt.name}({bases}):" if bases else f"{stmt.name}:"


def def_signature_text(node: "LogicNode") -> str:
    """Texte affichable/éditable de la signature d'un nœud 'def' —
    « nom(params) -> retour: », sans le préfixe 'def '/'async def '
    (affiché à part par l'UI)."""
    return _function_signature_text(node.ast_node)


def class_bases_text(node: "LogicNode") -> str:
    """Texte affichable/éditable de l'héritage d'un nœud 'class' —
    "Base1, Base2", vide si aucune base."""
    bases = ", ".join(_unparse(b) for b in node.ast_node.bases)
    if node.ast_node.keywords:
        kw = ", ".join(f"{k.arg}={_unparse(k.value)}" for k in node.ast_node.keywords)
        bases = f"{bases}, {kw}" if bases else kw
    return bases


def set_def_signature(node: "LogicNode", text: str) -> None:
    """Édite nom/paramètres/annotation de retour d'un nœud 'def' — le
    corps (node.children) n'est jamais touché ici."""
    text = text.strip()
    if not text.endswith(":"):
        text += ":"
    prefix = "async def " if isinstance(node.ast_node, ast.AsyncFunctionDef) else "def "
    try:
        tree = ast.parse(f"{prefix}{text}\n    pass")
    except SyntaxError as exc:
        raise LogicSyntaxError(str(exc)) from exc
    new_stmt = tree.body[0]
    node.ast_node.name = new_stmt.name
    node.ast_node.args = new_stmt.args
    node.ast_node.returns = new_stmt.returns
    node.summary = text


def set_class_header(node: "LogicNode", name: str, bases: str) -> None:
    """Édite nom/héritage d'un nœud 'class' — le corps (node.children)
    n'est jamais touché ici."""
    name = (name or "MaClasse").strip()
    header = f"class {name}"
    if bases.strip():
        header += f"({bases.strip()})"
    try:
        tree = ast.parse(f"{header}:\n    pass")
    except SyntaxError as exc:
        raise LogicSyntaxError(str(exc)) from exc
    new_stmt = tree.body[0]
    node.ast_node.name = new_stmt.name
    node.ast_node.bases = new_stmt.bases
    node.ast_node.keywords = new_stmt.keywords
    node.summary = _class_header_text(node.ast_node)


def decorators_text(node: "LogicNode") -> str:
    """Décorateurs d'un nœud 'def'/'class', un par ligne logique séparée
    par ' ; ', '@' inclus — pour affichage dans un seul Gtk.Entry, même
    convention que PyClassWidget."""
    return " ; ".join(f"@{_unparse(d)}" for d in node.ast_node.decorator_list)


# ─────────────────────────────────────────────────────────────────────────
# Décorateurs — formulaire STRUCTUREL (une ligne par décorateur : nom +
# arguments), même esprit que get_params/set_params ci-dessous pour les
# paramètres d'un 'def' — jamais un unique champ texte " ; "-séparé à
# retaper à la main. Réutilise decorators_text/set_decorators (déjà
# validées par ast) pour la reconstruction réelle : ces fonctions
# structurelles ne sont qu'une couche de lecture/écriture list[dict]
# par-dessus, aucune duplication de la logique de parsing (§22).
#
# Simplification assumée (§effort raisonnable) : ``args`` est une chaîne
# unique — vide = décorateur "nu" (``@nom``, sans parenthèses du tout),
# non vide = ``@nom(args)``. Un appel explicite À ZÉRO argument
# (``@nom()``) n'est donc pas distingué d'un décorateur nu : cas rare,
# et de toute façon toujours réparable en tapant ``()`` dans ``args`` si
# besoin réel (aucune perte silencieuse : la valeur reste éditable).
# ─────────────────────────────────────────────────────────────────────────

def get_decorators(node: "LogicNode") -> list[dict]:
    """Relit les décorateurs d'un nœud 'def'/'class' sous forme de liste
    de dicts ``{"name": str, "args": str}`` — ``args`` combine positions
    ET mots-clé (``arg=valeur``) en une seule chaîne, dans l'ordre
    d'appel réel, comme le fait déjà ``class_bases_text`` pour
    l'héritage."""
    result: list[dict] = []
    for d in node.ast_node.decorator_list:
        if isinstance(d, ast.Call):
            name = _unparse(d.func)
            parts = [_unparse(a) for a in d.args]
            parts += [f"{k.arg}={_unparse(k.value)}" for k in d.keywords]
            args = ", ".join(parts)
        else:
            name = _unparse(d)
            args = ""
        result.append({"name": name, "args": args})
    return result


def _decorators_list_to_text(decorators: list[dict]) -> str:
    parts = []
    for d in decorators:
        name = (d.get("name") or "").strip()
        if not name:
            continue
        args = (d.get("args") or "").strip()
        parts.append(f"@{name}({args})" if args else f"@{name}")
    return " ; ".join(parts)


def set_decorators_list(node: "LogicNode", decorators: list[dict]) -> None:
    """Reconstruit le ``decorator_list`` complet à partir de la liste
    structurée (voir ``get_decorators``) — passe par ``set_decorators``,
    donc validée par ``ast`` comme le reste du module."""
    set_decorators(node, _decorators_list_to_text(decorators))


def add_decorator(node: "LogicNode", index: int | None, name: str = "decorateur",
                   args: str = "") -> None:
    decs = get_decorators(node)
    new_dec = {"name": name, "args": args}
    if index is None or index >= len(decs):
        decs.append(new_dec)
    else:
        decs.insert(index, new_dec)
    set_decorators_list(node, decs)


def remove_decorator(node: "LogicNode", index: int) -> None:
    decs = get_decorators(node)
    if 0 <= index < len(decs):
        decs.pop(index)
        set_decorators_list(node, decs)


def move_decorator(node: "LogicNode", index: int, delta: int) -> None:
    decs = get_decorators(node)
    j = index + delta
    if 0 <= index < len(decs) and 0 <= j < len(decs):
        decs[index], decs[j] = decs[j], decs[index]
        set_decorators_list(node, decs)


def set_decorator_field(node: "LogicNode", index: int, field: str, value: str) -> None:
    """Édite un seul champ ('name'/'args') du décorateur en position
    ``index``, sans toucher aux autres."""
    decs = get_decorators(node)
    if not (0 <= index < len(decs)):
        return
    decs[index][field] = value
    set_decorators_list(node, decs)


# ─────────────────────────────────────────────────────────────────────────
# Héritage de classe — même formulaire structurel que les décorateurs
# ci-dessus, adapté aux deux genres réels d'un ``class Nom(...):``
# Python : base positionnelle (``Base1``) et mot-clé (``metaclass=X``,
# ``**kwargs`` restant hors périmètre v1, rarissime en pratique) —
# reconstruit via ``set_class_header`` (déjà validée par ast), jamais de
# second parseur (§22).
# ─────────────────────────────────────────────────────────────────────────

def get_bases(node: "LogicNode") -> list[dict]:
    """Relit l'héritage d'un nœud 'class' sous forme de liste de dicts
    ``{"kind": "pos"|"kw", "name": str, "value": str}`` — ``name`` vide
    pour une base positionnelle, sinon le nom du mot-clé (ex.
    ``metaclass``)."""
    result: list[dict] = []
    for b in node.ast_node.bases:
        result.append({"kind": "pos", "name": "", "value": _unparse(b)})
    for k in node.ast_node.keywords:
        result.append({"kind": "kw", "name": k.arg or "", "value": _unparse(k.value)})
    return result


def _bases_list_to_text(bases: list[dict]) -> str:
    # Python impose syntaxiquement toutes les bases positionnelles AVANT
    # les mots-clé — regroupées ainsi indépendamment de l'ordre choisi
    # dans la liste affichée, même filtrage par "kind" que set_params
    # pour les genres de paramètres.
    pos_parts = [b["value"] for b in bases
                 if b.get("kind", "pos") == "pos" and (b.get("value") or "").strip()]
    kw_parts = [f"{b['name']}={b['value']}" for b in bases
                if b.get("kind") == "kw" and (b.get("name") or "").strip()]
    return ", ".join(pos_parts + kw_parts)


def set_bases_list(node: "LogicNode", bases: list[dict]) -> None:
    set_class_header(node, node.ast_node.name, _bases_list_to_text(bases))


def add_base(node: "LogicNode", index: int | None, kind: str = "pos",
             name: str = "", value: str = "Base") -> None:
    bases = get_bases(node)
    new_base = {"kind": kind, "name": name, "value": value}
    if index is None or index >= len(bases):
        bases.append(new_base)
    else:
        bases.insert(index, new_base)
    set_bases_list(node, bases)


def remove_base(node: "LogicNode", index: int) -> None:
    bases = get_bases(node)
    if 0 <= index < len(bases):
        bases.pop(index)
        set_bases_list(node, bases)


def move_base(node: "LogicNode", index: int, delta: int) -> None:
    bases = get_bases(node)
    j = index + delta
    if 0 <= index < len(bases) and 0 <= j < len(bases):
        bases[index], bases[j] = bases[j], bases[index]
        set_bases_list(node, bases)


def set_base_field(node: "LogicNode", index: int, field: str, value: str) -> None:
    """Édite un seul champ ('kind'/'name'/'value') de la base en
    position ``index``, sans toucher aux autres."""
    bases = get_bases(node)
    if not (0 <= index < len(bases)):
        return
    bases[index][field] = value
    set_bases_list(node, bases)


def parse_call_args_text(args_text: str) -> list[dict]:
    """Décompose un texte d'arguments d'appel (« a, b, k=v ») en liste
    structurée [{"kind": "pos"|"kw", "name": str, "value": str}, ...] —
    passe par un vrai parsing ast (appel factice ``f(...)``) pour ne
    jamais couper sur une virgule interne à une expression (appel
    imbriqué, tuple, dict...). Ne lève jamais : une forme non reconnue
    retombe sur un unique élément positionnel portant le texte entier
    (jamais de perte, même non décomposé)."""
    text = (args_text or "").strip()
    if not text:
        return []
    try:
        call = ast.parse(f"f({text})", mode="eval").body
    except SyntaxError:
        return [{"kind": "pos", "name": "", "value": text}]
    items = [{"kind": "pos", "name": "", "value": _unparse(a)} for a in call.args]
    items += [{"kind": "kw", "name": k.arg or "", "value": _unparse(k.value)} for k in call.keywords]
    return items


def call_args_items_to_text(items: list[dict]) -> str:
    """Inverse de ``parse_call_args_text`` — un argument sans valeur est
    simplement omis (ligne encore vide, en cours de saisie)."""
    parts = []
    for it in items:
        value = (it.get("value") or "").strip()
        if not value:
            continue
        if it.get("kind") == "kw":
            name = (it.get("name") or "arg").strip() or "arg"
            parts.append(f"{name}={value}")
        else:
            parts.append(value)
    return ", ".join(parts)


def set_decorators(node: "LogicNode", text: str) -> None:
    """Édite les décorateurs d'un nœud 'def'/'class' à partir du texte
    " ; "-séparé produit par decorators_text (le '@' est optionnel en
    saisie, toléré avec ou sans)."""
    decs = []
    for part in text.split(";"):
        part = part.strip()
        if not part:
            continue
        decs.append(part if part.startswith("@") else f"@{part}")
    if not decs:
        node.ast_node.decorator_list = []
        return
    anchor = "class _C" if isinstance(node.ast_node, ast.ClassDef) else "def _f()"
    try:
        tree = ast.parse("\n".join(decs) + f"\n{anchor}:\n    pass")
    except SyntaxError as exc:
        raise LogicSyntaxError(str(exc)) from exc
    node.ast_node.decorator_list = tree.body[0].decorator_list


# ─────────────────────────────────────────────────────────────────────────
# Paramètres d'un nœud 'def' — manipulation STRUCTURELLE directe sur
# ast.arguments, jamais via reconstruction/reparse d'un texte de signature
# complet (contrairement à set_def_signature ci-dessus, gardé pour l'entête
# nom/retour). Seuls les FRAGMENTS d'expression (annotation, valeur par
# défaut) sont validés via ast.parse(mode="eval"), exactement comme
# set_call_arg plus bas — jamais une chaîne "nom(params) -> retour:".
# ─────────────────────────────────────────────────────────────────────────

def get_params(node: "LogicNode") -> list[dict]:
    """Relit les paramètres d'un nœud 'def'/'class' (méthode) sous forme
    de liste de dicts structurés ``{name, annotation, default, kind}``,
    dans l'ordre d'appel réel. ``kind`` ∈ 'pos_only', 'pos', 'vararg',
    'kwonly', 'kwarg'. ``default`` est ``None`` si absent — jamais une
    chaîne inventée."""
    a = node.ast_node.args
    result: list[dict] = []

    def _add(arg_obj, kind, default=None):
        result.append({
            "name": arg_obj.arg,
            "annotation": _unparse(arg_obj.annotation) if arg_obj.annotation else "",
            "default": _unparse(default) if default is not None else None,
            "kind": kind,
        })

    n_pos = len(a.posonlyargs) + len(a.args)
    pos_defaults = [None] * (n_pos - len(a.defaults)) + list(a.defaults)
    for arg_obj in a.posonlyargs:
        _add(arg_obj, "pos_only", pos_defaults.pop(0))
    for arg_obj in a.args:
        _add(arg_obj, "pos", pos_defaults.pop(0))
    if a.vararg:
        _add(a.vararg, "vararg")
    for arg_obj, default in zip(a.kwonlyargs, a.kw_defaults):
        _add(arg_obj, "kwonly", default)
    if a.kwarg:
        _add(a.kwarg, "kwarg")
    return result


def set_params(node: "LogicNode", params: list[dict]) -> None:
    """Reconstruit ``node.ast_node.args`` (un vrai ``ast.arguments``) à
    partir d'une liste structurée (voir ``get_params``) — chaque nom de
    paramètre est utilisé tel quel (validé comme identifiant Python),
    et seules les annotations/valeurs par défaut sont parsées comme de
    simples expressions. Jamais de texte "def nom(...):" reconstruit
    puis reparsé."""
    def _expr(src):
        src = (src or "").strip()
        if not src:
            return None
        try:
            return ast.parse(src, mode="eval").body
        except SyntaxError as exc:
            raise LogicSyntaxError(str(exc)) from exc

    posonly, pos, kwonly, kw_defaults, pos_defaults = [], [], [], [], []
    vararg = kwarg = None
    for p in params:
        name = (p.get("name") or "").strip()
        if not name.isidentifier():
            raise LogicSyntaxError(tf("ui2.023", repr(name)))
        kind = p.get("kind", "pos")
        arg_obj = ast.arg(arg=name, annotation=_expr(p.get("annotation")))
        if kind == "pos_only":
            posonly.append(arg_obj)
            pos_defaults.append(_expr(p.get("default")))
        elif kind == "pos":
            pos.append(arg_obj)
            pos_defaults.append(_expr(p.get("default")))
        elif kind == "vararg":
            vararg = arg_obj
        elif kind == "kwonly":
            kwonly.append(arg_obj)
            kw_defaults.append(_expr(p.get("default")))
        elif kind == "kwarg":
            kwarg = arg_obj
        else:
            raise LogicSyntaxError(tf("ui2.025", repr(kind)))

    # Règle Python : les défauts positionnels forment un SUFFIXE contigu.
    while pos_defaults and pos_defaults[0] is None:
        pos_defaults.pop(0)
    if any(d is None for d in pos_defaults):
        raise LogicSyntaxError(
            t("ui2.021"))

    node.ast_node.args = ast.arguments(
        posonlyargs=posonly, args=pos, vararg=vararg,
        kwonlyargs=kwonly, kw_defaults=kw_defaults, kwarg=kwarg,
        defaults=pos_defaults,
    )
    node.summary = _function_signature_text(node.ast_node)


def add_param(node: "LogicNode", index: int | None, name: str = "param",
              annotation: str = "", default: str | None = None,
              kind: str = "pos") -> None:
    """Insère un nouveau paramètre en position ``index`` (fin si
    ``None``) — passe par get_params/set_params, jamais par une
    signature texte entière."""
    params = get_params(node)
    pris, base, n = {p["name"] for p in params}, name, 2
    while name in pris:
        name, n = f"{base}{n}", n + 1
    avant = params if index is None else params[:index]
    if default is None and kind in ("pos", "pos_only") and any(
            p["default"] is not None and p["kind"] in ("pos", "pos_only") for p in avant):
        default = "None"
    new_param = {"name": name, "annotation": annotation, "default": default, "kind": kind}
    if index is None or index >= len(params):
        params.append(new_param)
    else:
        params.insert(index, new_param)
    set_params(node, params)


def remove_param(node: "LogicNode", index: int) -> None:
    """Supprime le paramètre en position ``index``."""
    params = get_params(node)
    if 0 <= index < len(params):
        params.pop(index)
        set_params(node, params)


def move_param(node: "LogicNode", index: int, delta: int) -> None:
    """Échange le paramètre en position ``index`` avec son voisin situé
    ``delta`` positions plus loin (±1 — même convention que les ⬆⬇ des
    blocs)."""
    params = get_params(node)
    j = index + delta
    if 0 <= index < len(params) and 0 <= j < len(params):
        params[index], params[j] = params[j], params[index]
        set_params(node, params)


def set_param_field(node: "LogicNode", index: int, field: str, value: str) -> None:
    """Édite un seul champ ('name'/'annotation'/'default'/'kind') du
    paramètre en position ``index``, sans toucher aux autres."""
    params = get_params(node)
    if not (0 <= index < len(params)):
        return
    params[index][field] = value if (value or field != "default") else None
    set_params(node, params)


def set_def_name(node: "LogicNode", name: str) -> None:
    """Renomme un nœud 'def' — édite seulement ``node.ast_node.name``,
    jamais la signature complète."""
    name = (name or "").strip()
    if not name.isidentifier():
        raise LogicSyntaxError(f"Nom de fonction invalide : {name!r}")
    node.ast_node.name = name
    node.summary = _function_signature_text(node.ast_node)


def return_annotation_text(node: "LogicNode") -> str:
    """Texte de l'annotation de retour d'un nœud 'def' — vide si
    aucune."""
    ret = node.ast_node.returns
    return _unparse(ret) if ret else ""


def unparse_expr(expr) -> str:
    """Convertit un nœud ast d'expression (ou None) en texte Python —
    petite passerelle publique vers `_unparse`, pour les appelants hors
    module (widgets) qui ont besoin d'afficher un fragment ast existant
    (type de handler, motif de case...) sans réinventer une
    sérialisation ni toucher à l'API privée."""
    return _unparse(expr) if expr is not None else ""


def _rekey_branch(node: "LogicNode", old_key: str, new_key: str) -> None:
    """Renomme une clé de `node.branches` EN PLACE, position/ordre
    inchangés (jamais un pop+réinsertion qui la renverrait en fin de
    dict et perturberait l'ordre d'affichage else/finally/elif)."""
    if old_key == new_key or old_key not in node.branches:
        return
    node.branches = {(new_key if k == old_key else k): v
                      for k, v in node.branches.items()}


def set_handler_type(node: "LogicNode", index: int, text: str) -> None:
    """Édite le type d'exception d'un handler `try`/`except` (index =
    position du handler dans `stmt.handlers`) — vide = `except:` nu
    (tous types). Seule source de vérité pour la régénération
    (`_rebuild_stmt` relit `stmt.handlers` directement, jamais le
    libellé de branche) : on modifie donc l'ast réel, puis on renomme
    la clé de branche pour que l'affichage reste synchronisé. Le
    `as <nom>` existant, s'il y en a un, est préservé tel quel."""
    stmt = node.ast_node
    if index >= len(stmt.handlers):
        return
    h = stmt.handlers[index]
    text = (text or "").strip()
    if text:
        try:
            h.type = ast.parse(text, mode="eval").body
        except SyntaxError as exc:
            raise LogicSyntaxError(str(exc)) from exc
    else:
        h.type = None
    label = tf("logic_ir.py:674:14", text) if text else "except"
    if h.name:
        label += f" as {h.name}"
    old_key = next((k for k in node.branches if k.startswith(f"handler_{index}::")), None)
    if old_key is not None:
        _rekey_branch(node, old_key, f"handler_{index}::{label}")


def set_case_pattern(node: "LogicNode", index: int, text: str) -> None:
    """Édite le motif (« pattern ») d'un cas de `selon/cas` (index =
    position dans `stmt.cases`) — vide = motif joker `_` (tout
    accepter). La clause `SI <garde>` existante, s'il y en a une, est
    préservée telle quelle (édition de la garde pas encore couverte
    par un formulaire dédié). Même logique de source de vérité que
    `set_handler_type` (voir sa docstring)."""
    stmt = node.ast_node
    if index >= len(stmt.cases):
        return
    case = stmt.cases[index]
    text = (text or "").strip() or "_"
    try:
        probe = ast.parse(f"match __x__:\n case {text}:\n  pass")
        pattern = probe.body[0].cases[0].pattern
    except (SyntaxError, IndexError, AttributeError) as exc:
        raise LogicSyntaxError(str(exc)) from exc
    case.pattern = pattern
    guard_txt = f" SI {_unparse(case.guard)}" if case.guard else ""
    old_key = next((k for k in node.branches if k.startswith(f"case_{index}::")), None)
    if old_key is not None:
        _rekey_branch(node, old_key, f"case_{index}::CAS {text}{guard_txt}")


def set_return_annotation(node: "LogicNode", text: str) -> None:
    """Édite l'annotation de retour d'un nœud 'def' à partir d'une
    simple expression — jamais la signature complète."""
    text = (text or "").strip()
    if not text:
        node.ast_node.returns = None
    else:
        try:
            node.ast_node.returns = ast.parse(text, mode="eval").body
        except SyntaxError as exc:
            raise LogicSyntaxError(str(exc)) from exc
    node.summary = _function_signature_text(node.ast_node)


def build_body(stmts: list) -> list:
    return [build_node(s) for s in stmts] if stmts else []


# ═════════════════════════════════════════════════════════════════════════
# Détection automatique des variables déclarées — prompt_iteration
# "expressions_variables" §2.1. Scan de LECTURE SEULE de l'arbre `nodes`
# réel (jamais un second parseur, §22 : on relit les `ast_node` déjà en
# place) — ne modifie jamais la structure stockée, ne touche jamais au
# round-trip existant.
# ═════════════════════════════════════════════════════════════════════════

@dataclass
class VariableRef:
    """Une variable détectée dans l'arbre. `owner` est le LogicNode
    'def'/'async def' englobant si `scope == "local"`, sinon None (portée
    globale — jamais déclarée à l'intérieur d'un def/function)."""
    name: str
    kind: str   # "param" | "assignment" | "loop_var" | "except_as" | "with_as"
    scope: str  # "global" | "local"
    owner: "LogicNode | None" = None


def _names_from_target(target: ast.AST) -> list[str]:
    """Extrait les noms simples d'une cible d'affectation/for/with — accepte
    Name, Tuple/List de Name (affectation multiple ``x, y = ...``) et
    Starred (``*reste``). Attribute/Subscript (``obj.x = ...``,
    ``d[k] = ...``) ne sont pas des déclarations de variable : ignorés
    volontairement (§ jamais une variable inventée qui n'existe pas)."""
    names: list[str] = []
    if isinstance(target, ast.Name):
        names.append(target.id)
    elif isinstance(target, ast.Starred):
        names.extend(_names_from_target(target.value))
    elif isinstance(target, (ast.Tuple, ast.List)):
        for elt in target.elts:
            names.extend(_names_from_target(elt))
    return names


def _params_of_def(ast_node) -> list[str]:
    """Noms de paramètres d'un def/async def, à partir de sa signature déjà
    stockée (``ast.arguments``) — jamais retapés à la main (§22)."""
    a = ast_node.args
    names: list[str] = []
    for arg in list(a.posonlyargs) + list(a.args) + list(a.kwonlyargs):
        names.append(arg.arg)
    if a.vararg:
        names.append(a.vararg.arg)
    if a.kwarg:
        names.append(a.kwarg.arg)
    return names


def _collect_from_leaf_or_control(node: "LogicNode", func_stack: list, result: list) -> None:
    """Ajoute à `result` les variables déclarées PAR ce nœud lui-même
    (pas par ses enfants — la descente récursive s'en charge séparément)."""
    scope = "local" if func_stack else "global"
    owner = func_stack[-1] if func_stack else None
    ast_node = node.ast_node

    if node.kind == "for":
        for name in _names_from_target(ast_node.target):
            result.append(VariableRef(name, "loop_var", scope, owner))
        return

    if node.kind not in ("leaf", "with"):
        return  # if/while/try/match/def/class : traités ailleurs

    if isinstance(ast_node, ast.Assign):
        for t in ast_node.targets:
            for name in _names_from_target(t):
                result.append(VariableRef(name, "assignment", scope, owner))
    elif isinstance(ast_node, ast.AnnAssign):
        for name in _names_from_target(ast_node.target):
            result.append(VariableRef(name, "assignment", scope, owner))
    elif isinstance(ast_node, (ast.With, ast.AsyncWith)):
        for item in ast_node.items:
            if item.optional_vars is not None:
                for name in _names_from_target(item.optional_vars):
                    result.append(VariableRef(name, "with_as", scope, owner))


def collect_declared_variables(nodes: list, up_to_node=None) -> list["VariableRef"]:
    """Scan POSITIONNEL de l'arbre racine `nodes` : ne retourne que les
    variables déclarées AVANT `up_to_node` dans l'ordre du code (une
    variable déclarée plus bas dans la même fonction n'est pas incluse).

    `up_to_node` accepte :
      - une liste (typiquement ``self.nodes`` d'un ``LogicEditorLevel`` —
        identité de liste, pas copie) : collecte tout ce qui est visible
        AU BOUT de cette liste, prête pour y insérer une instruction de
        plus (cas d'usage de var_panel.py) ;
      - un ``LogicNode`` précis : collecte tout ce qui est visible juste
        AVANT ce nœud, dans sa propre liste ;
      - ``None`` : parcourt tout l'arbre sans s'arrêter.

    Portée (§ règle obligatoire) : globale si déclarée à la racine (jamais
    dans un def/function), locale à SA fonction sinon — jamais visible
    dans une fonction sœur. Une fonction imbriquée voit les globales ET
    les locales de ses fonctions englobantes (fermeture) : le chemin
    parcouru pour atteindre `up_to_node` accumule naturellement ces deux
    groupes, distingués par ``VariableRef.scope``/``owner``.

    Lecture seule : ne modifie jamais `nodes` ni aucun `ast_node`."""
    result: list[VariableRef] = []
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

            _collect_from_leaf_or_control(stmt, func_stack, result)

            if stmt.kind == "def":
                start_len = len(result)
                for pname in _params_of_def(stmt.ast_node):
                    result.append(VariableRef(pname, "param", "local", stmt))
                _walk(stmt.children, func_stack + [stmt])
                if found["done"]:
                    return
                del result[start_len:]  # hors de portée une fois la fonction quittée
            elif stmt.kind == "class":
                start_len = len(result)
                _walk(stmt.children, func_stack)
                if found["done"]:
                    return
                del result[start_len:]  # attributs de classe : pas visibles hors de la classe
            elif stmt.kind == "try":
                _walk(stmt.children, func_stack)
                if found["done"]:
                    return
                for key, blist in list(stmt.branches.items()):
                    if found["done"]:
                        return
                    start_len = len(result)
                    if key.startswith("handler_"):
                        try:
                            idx = int(key.split("::", 1)[0].split("_", 1)[1])
                            h = stmt.ast_node.handlers[idx]
                        except (ValueError, IndexError, AttributeError):
                            h = None
                        if h is not None and h.name:
                            scope = "local" if func_stack else "global"
                            owner = func_stack[-1] if func_stack else None
                            result.append(VariableRef(h.name, "except_as", scope, owner))
                    _walk(blist, func_stack)
                    if not found["done"]:
                        del result[start_len:]  # "except ... as e" : portée limitée à SON bloc
            elif stmt.kind != "leaf":  # if / for / while / match
                _walk(stmt.children, func_stack)
                if found["done"]:
                    return
                for key, blist in list(stmt.branches.items()):
                    if found["done"]:
                        return
                    _walk(blist, func_stack)
                    if found["done"]:
                        return
        if is_target_list:
            found["done"] = True

    _walk(nodes, [])
    return result


# ── Fabriques (insertion d'une nouvelle structure vide, prête à imbriquer) ──

def new_if() -> LogicNode:
    n = ast.If(test=ast.Constant(value=True), body=[ast.Pass()], orelse=[])
    return build_node(n)


def new_for() -> LogicNode:
    n = ast.For(target=ast.Name(id="item", ctx=ast.Store()),
                iter=ast.Name(id="items", ctx=ast.Load()),
                body=[ast.Pass()], orelse=[])
    return build_node(n)


def new_while() -> LogicNode:
    n = ast.While(test=ast.Constant(value=True), body=[ast.Pass()], orelse=[])
    return build_node(n)


def new_try() -> LogicNode:
    handler = ast.ExceptHandler(type=ast.Name(id="Exception", ctx=ast.Load()), name=None, body=[ast.Pass()])
    n = ast.Try(body=[ast.Pass()], handlers=[handler], orelse=[], finalbody=[])
    return build_node(n)


def new_match() -> LogicNode:
    wildcard = ast.MatchAs(pattern=None, name=None)
    case = ast.match_case(pattern=wildcard, guard=None, body=[ast.Pass()])
    n = ast.Match(subject=ast.Name(id="value", ctx=ast.Load()), cases=[case])
    return build_node(n)


def add_handler(node: "LogicNode", exc_type: str = "Exception") -> None:
    """Ajoute un nouveau handler `except` à un nœud 'try' — ast réel ET
    branche, toujours synchronisés. §correctif : avant ce correctif, un
    handler ajouté via le bouton « Ajouter Sauf » n'existait que dans
    `node.branches`, jamais dans `stmt.handlers` — `_rebuild_stmt`
    n'itérant QUE `stmt.handlers` pour régénérer un `try`, ce handler
    disparaissait silencieusement à l'enregistrement."""
    stmt = node.ast_node
    try:
        type_node = ast.parse(exc_type, mode="eval").body if exc_type else None
    except SyntaxError:
        type_node = ast.Name(id="Exception", ctx=ast.Load())
    handler = ast.ExceptHandler(type=type_node, name=None, body=[ast.Pass()])
    stmt.handlers.append(handler)
    idx = len(stmt.handlers) - 1
    label = tf("logic_ir.py:940:14", exc_type) if exc_type else "except"
    node.branches[f"handler_{idx}::{label}"] = [new_leaf("pass")]


def remove_handler(node: "LogicNode", index: int) -> None:
    """Supprime le handler en position ``index`` — ast réel ET branche,
    avec renumérotation des ``handler_i`` suivants pour rester alignés
    positionnellement avec ``stmt.handlers`` (même principe qu'
    ``add_handler``, voir sa docstring)."""
    stmt = node.ast_node
    if not (0 <= index < len(stmt.handlers)):
        return
    del stmt.handlers[index]
    new_branches = {}
    for key, blist in node.branches.items():
        if not key.startswith("handler_"):
            new_branches[key] = blist
            continue
        prefix, label = key.split("::", 1)
        old_idx = int(prefix.split("_", 1)[1])
        if old_idx == index:
            continue  # celui qu'on supprime
        new_idx = old_idx - 1 if old_idx > index else old_idx
        new_branches[f"handler_{new_idx}::{label}"] = blist
    node.branches = new_branches


def add_case(node: "LogicNode") -> None:
    """Ajoute un nouveau cas (joker `_` par défaut) à un nœud 'match' —
    même principe et même correctif qu'``add_handler`` (voir sa
    docstring) : ast réel ET branche synchronisés."""
    stmt = node.ast_node
    wildcard = ast.MatchAs(pattern=None, name=None)
    case = ast.match_case(pattern=wildcard, guard=None, body=[ast.Pass()])
    stmt.cases.append(case)
    idx = len(stmt.cases) - 1
    node.branches[f"case_{idx}::CAS _"] = [new_leaf("pass")]


def remove_case(node: "LogicNode", index: int) -> None:
    """Supprime le cas en position ``index`` — même principe que
    ``remove_handler`` (voir sa docstring)."""
    stmt = node.ast_node
    if not (0 <= index < len(stmt.cases)):
        return
    del stmt.cases[index]
    new_branches = {}
    for key, blist in node.branches.items():
        if not key.startswith("case_"):
            new_branches[key] = blist
            continue
        prefix, label = key.split("::", 1)
        old_idx = int(prefix.split("_", 1)[1])
        if old_idx == index:
            continue
        new_idx = old_idx - 1 if old_idx > index else old_idx
        new_branches[f"case_{new_idx}::{label}"] = blist
    node.branches = new_branches


def new_def() -> LogicNode:
    """Nouvelle définition de fonction imbriquée, insérable dans
    N'IMPORTE QUEL corps (fonction, méthode, branche if/for/try/match,
    voire directement dans le corps d'une autre fonction/classe) — §
    correctif « la classe/fonction n'est pas un nœud spécial »."""
    stmt = ast.parse("def fonction():\n    pass").body[0]
    return build_node(stmt)


def new_async_def() -> LogicNode:
    stmt = ast.parse("async def fonction():\n    pass").body[0]
    return build_node(stmt)


def new_nested_class() -> LogicNode:
    stmt = ast.parse("class MaClasse:\n    pass").body[0]
    return build_node(stmt)


def new_with(context: str = "open('fichier') as f") -> LogicNode:
    return build_node(ast.parse(f"with {context}:\n    pass").body[0])

def new_async_with(context: str = "aiofiles.open('fichier') as f") -> LogicNode:
    return build_node(ast.parse(f"async with {context}:\n    pass").body[0])

def get_with_item(node: "LogicNode") -> tuple[str, str]:
    """(contexte, « as » ou "") du PREMIER élément d'un nœud 'with' — les
    éventuels éléments suivants restent intacts dans l'ast."""
    it = node.ast_node.items[0]
    return _unparse(it.context_expr), _unparse(it.optional_vars) if it.optional_vars else ""


def set_with_item(node: "LogicNode", context: str, var: str = "") -> None:
    """Réécrit le premier élément d'un 'with' (validé par ast, jamais accepté à moitié)."""
    src = f"with {context.strip() or 'contexte'}" + (f" as {var.strip()}" if var.strip() else "") + ":\n    pass"
    try:
        item = ast.parse(src).body[0].items[0]
    except SyntaxError as exc:
        raise LogicSyntaxError(str(exc)) from exc
    node.ast_node.items[0] = item
    node.summary = build_node(node.ast_node).summary


def new_assign(target: str = "variable", value: str = "None") -> LogicNode:
    return new_leaf(f"{target} = {value}")

def new_ann_assign(target: str = "variable", annotation: str = "int", value: str = "0") -> LogicNode:
    return new_leaf(f"{target}: {annotation} = {value}")

def new_aug_assign(target: str = "compteur", op: str = "+=", value: str = "1") -> LogicNode:
    return new_leaf(f"{target} {op} {value}")

def new_return(value: str = "None") -> LogicNode:
    return new_leaf(f"return {value}")

def new_raise(exc: str = "ValueError('message')") -> LogicNode:
    return new_leaf(f"raise {exc}")

def new_assert(test: str = "condition", msg: str = "") -> LogicNode:
    return new_leaf(f"assert {test}" + (f", {msg!r}" if msg else ""))

def new_delete(target: str = "variable") -> LogicNode:
    return new_leaf(f"del {target}")

def new_global(*names: str) -> LogicNode:
    return new_leaf("global " + ", ".join(names or ("variable",)))

def new_nonlocal(*names: str) -> LogicNode:
    return new_leaf("nonlocal " + ", ".join(names or ("variable",)))

def new_yield(value: str = "") -> LogicNode:
    return new_leaf(f"yield {value}".strip())

def new_yield_from(iterable: str = "generateur()") -> LogicNode:
    return new_leaf(f"yield from {iterable}")

def new_leaf(source: str = "pass", meta: dict | None = None) -> LogicNode:
    """Instruction simple depuis du code Python brut saisi par l'utilisateur
    (assignation, appel, return, raise, with...). Lève LogicSyntaxError si
    ce n'est pas une instruction Python valide — jamais accepté à moitié.

    `meta`, si fourni, est copié tel quel sur le nœud créé (voir
    docstring de `LogicNode.meta`) — sert à marquer une feuille comme
    issue de l'explorateur de dépendances plutôt que tapée à la main."""
    try:
        tree = ast.parse(source.strip() or "pass")
    except SyntaxError as exc:
        raise LogicSyntaxError(str(exc)) from exc
    stmt = tree.body[0] if tree.body else ast.Pass()
    node = build_node(stmt)
    if meta:
        node.meta = dict(meta)
    return node


# ── Édition en place des nœuds existants ────────────────────────────────────

def set_expression(node: LogicNode, expr_source: str) -> None:
    """Édite l'expression de test d'un if/while, ou l'itérable/cible d'un
    for (via des sous-appels dédiés). Valide via ast — jamais accepté à
    moitié."""
    try:
        expr = ast.parse(expr_source.strip(), mode="eval").body
    except SyntaxError as exc:
        raise LogicSyntaxError(str(exc)) from exc
    if node.kind == "if":
        node.ast_node.test = expr
        node.summary = f"SI {expr_source.strip()}"
    elif node.kind == "while":
        node.ast_node.test = expr
        node.summary = f"TANT QUE {expr_source.strip()}"
    elif node.kind == "match":
        node.ast_node.subject = expr
        node.summary = f"SELON {expr_source.strip()}"


def set_leaf_source(node: LogicNode, source: str) -> None:
    """Remplace le code d'une instruction simple existante."""
    try:
        tree = ast.parse(source.strip() or "pass")
    except SyntaxError as exc:
        raise LogicSyntaxError(str(exc)) from exc
    node.ast_node = tree.body[0] if tree.body else ast.Pass()
    node.summary = _summarize(node.ast_node)


def set_class_name(node: "LogicNode", name: str) -> None:
    """Renomme un nœud 'class' — édite seulement ``node.ast_node.name``,
    jamais l'héritage (voir ``set_bases_list`` pour l'héritage,
    désormais éditée séparément par son propre formulaire structurel —
    même découpage que ``set_def_name`` pour un 'def')."""
    name = (name or "").strip()
    if not name.isidentifier():
        raise LogicSyntaxError(f"Nom de classe invalide : {name!r}")
    node.ast_node.name = name
    node.summary = _class_header_text(node.ast_node)


# ─────────────────────────────────────────────────────────────────────────
# Instructions simples (feuilles) — formulaire PAR TYPE d'instruction,
# au lieu d'un unique champ de texte libre. ``leaf_statement_kind``
# détecte le type réel de l'instruction ast déjà décodée par
# ``build_node`` ; ``get_leaf_fields``/``set_leaf_fields`` relisent et
# réécrivent ses éléments structurés (cible, valeur, opérateur...),
# toujours via reconstruction de texte + ``set_leaf_source`` (déjà
# validée par ast) — jamais une seconde voie de mutation directe de
# l'ast_node en parallèle de celle-ci (§22, une seule source de vérité
# pour la régénération). Types non reconnus (appel complexe, cible
# d'affectation multiple ``a = b = 1``, with mal formé...) retombent sur
# "expr" — l'échappatoire texte libre (NoCodeSyntaxEntry) reste alors le
# seul moyen d'édition, exactement comme pour une expression trop
# complexe pour ``expression_builder._decompose_expression``.
# ─────────────────────────────────────────────────────────────────────────

AUG_ASSIGN_OPS = ["+=", "-=", "*=", "/=", "//=", "%=", "**=",
                   "&=", "|=", "^=", "<<=", ">>="]
_AUGOP_MAP = {
    ast.Add: "+=", ast.Sub: "-=", ast.Mult: "*=", ast.Div: "/=",
    ast.FloorDiv: "//=", ast.Mod: "%=", ast.Pow: "**=",
    ast.BitAnd: "&=", ast.BitOr: "|=", ast.BitXor: "^=",
    ast.LShift: "<<=", ast.RShift: ">>=",
}
_AUGOP_REVERSE = {v: k for k, v in _AUGOP_MAP.items()}


def leaf_statement_kind(node: "LogicNode") -> str:
    """Type réel de l'instruction simple portée par ce nœud "leaf" —
    utilisé par l'UI pour choisir quel formulaire structurel afficher.
    "expr" couvre à la fois une expression-instruction ordinaire (appel
    de fonction...) ET tout cas non reconnu ci-dessous (repli
    volontaire, jamais une exception)."""
    stmt = node.ast_node
    if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
        return "assign"
    if isinstance(stmt, ast.AnnAssign):
        return "ann_assign"
    if isinstance(stmt, ast.AugAssign) and type(stmt.op) in _AUGOP_MAP:
        return "aug_assign"
    if isinstance(stmt, ast.Return):
        return "return"
    if isinstance(stmt, ast.Raise):
        return "raise"
    if isinstance(stmt, ast.Assert):
        return "assert"
    if isinstance(stmt, ast.Delete):
        return "delete"
    if isinstance(stmt, ast.Global):
        return "global"
    if isinstance(stmt, ast.Nonlocal):
        return "nonlocal"
    if isinstance(stmt, ast.Break):
        return "break"
    if isinstance(stmt, ast.Continue):
        return "continue"
    if isinstance(stmt, ast.Pass):
        return "pass"
    if isinstance(stmt, ast.Expr):
        if isinstance(stmt.value, ast.Yield):
            return "yield"
        if isinstance(stmt.value, ast.YieldFrom):
            return "yield_from"
        return "expr"
    return "expr"


def get_leaf_fields(node: "LogicNode") -> dict:
    """Relit les champs structurés de l'instruction simple portée par ce
    nœud, selon son ``leaf_statement_kind`` — chaque valeur est un
    fragment d'expression Python tel quel (guillemets inclus pour une
    chaîne, etc.), même convention que le reste de l'app (ex.
    ``expression_builder``'s ``_LITERAL_HINT``) : jamais auto-quoté ni
    désérialisé pour l'utilisateur."""
    stmt = node.ast_node
    kind = leaf_statement_kind(node)
    if kind == "assign":
        return {"target": _unparse(stmt.targets[0]), "value": _unparse(stmt.value)}
    if kind == "ann_assign":
        return {"target": _unparse(stmt.target),
                "annotation": _unparse(stmt.annotation) if stmt.annotation else "",
                "value": _unparse(stmt.value) if stmt.value is not None else ""}
    if kind == "aug_assign":
        return {"target": _unparse(stmt.target),
                "op": _AUGOP_MAP.get(type(stmt.op), "+="),
                "value": _unparse(stmt.value)}
    if kind == "return":
        return {"value": _unparse(stmt.value) if stmt.value is not None else ""}
    if kind == "raise":
        return {"exc": _unparse(stmt.exc) if stmt.exc is not None else "",
                "cause": _unparse(stmt.cause) if stmt.cause is not None else ""}
    if kind == "assert":
        return {"test": _unparse(stmt.test),
                "msg": _unparse(stmt.msg) if stmt.msg is not None else ""}
    if kind == "delete":
        return {"targets": ", ".join(_unparse(t) for t in stmt.targets)}
    if kind in ("global", "nonlocal"):
        return {"names": ", ".join(stmt.names)}
    if kind == "yield":
        val = stmt.value.value
        return {"value": _unparse(val) if val is not None else ""}
    if kind == "yield_from":
        return {"value": _unparse(stmt.value.value)}
    if kind == "expr":
        val = stmt.value if isinstance(stmt, ast.Expr) else stmt
        return {"value": _unparse(val)}
    return {}


def set_leaf_fields(node: "LogicNode", fields: dict) -> None:
    """Réécrit l'instruction simple portée par ce nœud à partir de ses
    champs structurés (voir ``get_leaf_fields``) — reconstruit le texte
    source complet puis passe par ``set_leaf_source`` (validation ast
    incluse), exactement comme le font déjà les fabriques ``new_assign``/
    ``new_return``/etc. plus haut. Lève ``LogicSyntaxError`` si le
    résultat n'est pas du Python valide."""
    kind = leaf_statement_kind(node)
    g = lambda k, d="": (fields.get(k) or d).strip() if isinstance(fields.get(k), str) else d  # noqa: E731
    if kind == "assign":
        src = f"{g('target', 'variable')} = {g('value', 'None')}"
    elif kind == "ann_assign":
        val = g("value")
        src = f"{g('target', 'variable')}: {g('annotation', 'object')}" + (f" = {val}" if val else "")
    elif kind == "aug_assign":
        op = fields.get("op") or "+="
        if op not in _AUGOP_REVERSE:
            raise LogicSyntaxError(tf("ui2.024", repr(op)))
        src = f"{g('target', 'variable')} {op} {g('value', '1')}"
    elif kind == "return":
        val = g("value")
        src = f"return {val}" if val else "return"
    elif kind == "raise":
        exc, cause = g("exc"), g("cause")
        if not exc:
            src = "raise"
        elif cause:
            src = f"raise {exc} from {cause}"
        else:
            src = f"raise {exc}"
    elif kind == "assert":
        msg = g("msg")
        src = f"assert {g('test', 'condition')}" + (f", {msg}" if msg else "")
    elif kind == "delete":
        src = f"del {g('targets', 'variable')}"
    elif kind == "global":
        src = f"global {g('names', 'variable')}"
    elif kind == "nonlocal":
        src = f"nonlocal {g('names', 'variable')}"
    elif kind == "yield":
        val = g("value")
        src = f"yield {val}" if val else "yield"
    elif kind == "yield_from":
        src = f"yield from {g('value', 'generateur()')}"
    elif kind == "expr":
        src = g("value", "pass") or "pass"
    else:
        return
    set_leaf_source(node, src)


def new_break() -> LogicNode:
    return new_leaf("break")


def new_continue() -> LogicNode:
    return new_leaf("continue")


def new_pass_stmt() -> LogicNode:
    return new_leaf("pass")


def set_for_header(node: LogicNode, target_source: str, iter_source: str) -> None:
    try:
        target = ast.parse(target_source.strip(), mode="eval").body
        it = ast.parse(iter_source.strip(), mode="eval").body
    except SyntaxError as exc:
        raise LogicSyntaxError(str(exc)) from exc
    node.ast_node.target = target
    node.ast_node.iter = it
    node.summary = f"POUR {target_source.strip()} DANS {iter_source.strip()}"


# ── Reconstruction ast + régénération de code ────────────────────────────────

def _rebuild_stmt(node: LogicNode) -> ast.stmt:
    """Réinjecte récursivement les enfants/branches (potentiellement
    modifiés dans l'éditeur — ajout, suppression, réordonnancement,
    imbrication) dans le nœud ast réel, puis le retourne prêt à unparse."""
    if node.kind == "leaf":
        return node.ast_node
    stmt = node.ast_node
    stmt.body = [_rebuild_stmt(c) for c in node.children] or [ast.Pass()]
    if node.kind in ("if", "for", "while"):
        if node.kind == "if" and node.branches.get("elif"):
            stmt.orelse = [_rebuild_stmt(node.branches["elif"][0])]
        else:
            stmt.orelse = [_rebuild_stmt(c) for c in node.branches.get("else", [])]
    elif node.kind == "try":
        for i, h in enumerate(stmt.handlers):
            key = next((k for k in node.branches if k.startswith(f"handler_{i}::")), None)
            if key is not None:
                h.body = [_rebuild_stmt(c) for c in node.branches[key]] or [ast.Pass()]
        stmt.orelse = [_rebuild_stmt(c) for c in node.branches.get("else", [])]
        stmt.finalbody = [_rebuild_stmt(c) for c in node.branches.get("finally", [])]
    elif node.kind == "with":
        stmt.body = [_rebuild_stmt(c) for c in node.children] or [ast.Pass()]
    elif node.kind == "match":
        for i, case in enumerate(stmt.cases):
            key = next((k for k in node.branches if k.startswith(f"case_{i}::")), None)
            if key is not None:
                case.body = [_rebuild_stmt(c) for c in node.branches[key]] or [ast.Pass()]
    return stmt


def regenerate_source(nodes: list) -> str:
    """Régénère le texte Python (non indenté, une instruction par ligne)
    correspondant à un arbre list[LogicNode], imbrication comprise."""
    stmts = [_rebuild_stmt(n) for n in nodes] or [ast.Pass()]
    module = ast.Module(body=stmts, type_ignores=[])
    ast.fix_missing_locations(module)
    return ast.unparse(module)


def render_indented_body(nodes: list, indent: str) -> str:
    """Comme regenerate_source, mais réindente chaque ligne du résultat
    avec ``indent`` — prêt à être splicé tel quel dans le corps d'une
    fonction/méthode existante (même technique que le reste de l'app :
    remplacement de [line_start, line_end], jamais réécriture du fichier
    entier)."""
    src = regenerate_source(nodes)
    lines = src.splitlines()
    return "\n".join(f"{indent}{line}" if line.strip() else "" for line in lines) + "\n"


# ── Structures déclaratives plates (urlpatterns, admin.site.register(...),
# signal.connect(...), ...) — §mandat « projection exacte de l'éditeur de
# bloc » : ces structures n'ont pas de logique de contrôle (pas de
# si/pour/tant que possible à l'intérieur d'un littéral de liste), mais
# doivent être décomposées, éditées et régénérées par EXACTEMENT les mêmes
# primitives (LogicNode, ast réel, validation ast, jamais de texte inventé)
# que le reste de ce module — pas une seconde représentation parallèle.
# Chaque élément de liste est un appel (ast.Call) unique, enveloppé comme
# une instruction-expression (ast.Expr) : c'est du Python valide à part
# entière, donc un "leaf" ordinaire pour tout le reste du module (aucun
# cas spécial dans build_node/_rebuild_stmt/set_leaf_source). ─────────────

def build_list_body(elts: list) -> list:
    """Construit un arbre plat de LogicNode "leaf" à partir des éléments
    réels d'un littéral de liste (``ast.List.elts`` d'un ``urlpatterns =
    [...]``, par exemple) — pour que l'éditeur no-code RÉCUPÈRE le code
    existant exactement comme l'éditeur de bloc le ferait (jamais une
    reconstruction depuis un dict/regex intermédiaire)."""
    return [build_node(ast.Expr(value=e)) for e in (elts or [])]


def render_list_body(nodes: list, indent: str = "    ") -> str:
    """Comme render_indented_body, mais pour un arbre plat de feuilles
    destiné à devenir les ÉLÉMENTS d'un littéral de liste Python (une
    virgule finale par élément, pas de point-virgule) — l'appelant reste
    responsable d'écrire ``nom = [`` et ``]`` autour, cette fonction ne
    régénère que les lignes internes."""
    lines = []
    for n in nodes:
        stmt = _rebuild_stmt(n)
        # build_list_body ne produit jamais que des feuilles ast.Expr —
        # unparse la VALEUR (l'appel), jamais l'instruction complète, pour
        # rester un simple élément de liste plutôt qu'une instruction.
        value = stmt.value if isinstance(stmt, ast.Expr) else stmt
        lines.append(f"{indent}{_unparse(value)},")
    return "\n".join(lines)


def _leaf_call(node: LogicNode) -> ast.Call | None:
    stmt = node.ast_node
    value = stmt.value if isinstance(stmt, ast.Expr) else None
    return value if isinstance(value, ast.Call) else None


def new_call_leaf(func_source: str, args: list | None = None,
                   keywords: dict | None = None) -> LogicNode:
    """Construit une feuille "appel de fonction" neuve — ``func_source``
    est le nom/attribut appelé tel quel (ex. ``"path"``,
    ``"admin.site.register"``, ``"post_save.connect"``), ``args`` une
    liste de sources d'expression positionnelles, ``keywords`` un
    ``{nom: source}``. Chaque source est validée par ast — jamais
    acceptée à moitié (§principe de tout ce module)."""
    def _expr(src: str) -> ast.expr:
        return ast.parse(src.strip(), mode="eval").body
    try:
        call = ast.Call(
            func=_expr(func_source),
            args=[_expr(a) for a in (args or [])],
            keywords=[ast.keyword(arg=k, value=_expr(v)) for k, v in (keywords or {}).items()],
        )
    except SyntaxError as exc:
        raise LogicSyntaxError(str(exc)) from exc
    return build_node(ast.Expr(value=call))


def get_call_arg(node: LogicNode, key: int | str) -> str:
    """Relit un argument existant d'une feuille "appel" — ``key`` un
    ``int`` (position) ou un ``str`` (nom du mot-clé). Retourne ``""``
    si absent — jamais une valeur inventée."""
    call = _leaf_call(node)
    if call is None:
        return ""
    if isinstance(key, int):
        return _unparse(call.args[key]) if key < len(call.args) else ""
    for kw in call.keywords:
        if kw.arg == key:
            return _unparse(kw.value)
    return ""


def set_call_arg(node: LogicNode, key: int | str, value_source: str) -> None:
    """Édite en place un argument d'une feuille "appel" (position ou
    mot-clé), directement sur son VRAI ``ast_node`` — jamais une
    régénération de texte depuis zéro. Ajoute le mot-clé s'il n'existait
    pas encore ; ne touche à aucun autre argument. Lève
    LogicSyntaxError si ``value_source`` n'est pas une expression Python
    valide (mêmes garde-fous que set_leaf_source/set_expression)."""
    call = _leaf_call(node)
    if call is None:
        raise LogicSyntaxError(t("ui2.022"))
    try:
        value = ast.parse(value_source.strip(), mode="eval").body
    except SyntaxError as exc:
        raise LogicSyntaxError(str(exc)) from exc
    if isinstance(key, int):
        while len(call.args) <= key:
            call.args.append(ast.Constant(value=None))
        call.args[key] = value
    else:
        for kw in call.keywords:
            if kw.arg == key:
                kw.value = value
                break
        else:
            call.keywords.append(ast.keyword(arg=key, value=value))
    node.summary = _summarize(node.ast_node)


# ═════════════════════════════════════════════════════════════════════════
# CLASS Python — complète, pour Python, ce que native_ir.py fait déjà pour
# struct/class C++ (registre no-code kind="whole", §21/priorité 6, tâche
# « les classes Python/JS restaient sans bouton 🧬 »). Contrairement au
# C/C++, Python a un vrai AST pour les classes : ce module réutilise donc
# ``ast`` (jamais un second parseur, §22) exactement comme le reste du
# fichier, et ``ClassMember`` de native_ir.py TEL QUEL comme représentation
# de membre (champ/méthode/zone opaque) — un simple conteneur de données,
# pas un parseur, donc rien à dupliquer (§22) pour le partager entre
# langages. Le corps de chaque méthode est un ``list[LogicNode]`` ordinaire,
# construit par ``build_body`` et régénéré par ``render_indented_body`` —
# exactement les mêmes fonctions que pour une fonction top-level : une
# méthode n'est ici qu'une fonction de plus, ni plus ni moins.
# ═════════════════════════════════════════════════════════════════════════
from .native_ir import ClassMember  # noqa: E402  (réutilisation, pas de nouvelle structure)


@dataclass
class PyClassNode:
    """class Python, avec décorateurs et bases préservés textuellement
    (jamais reconstruits par supposition — même esprit que StructClassNode
    de native_ir.py, adapté à la syntaxe Python : pas de mot-clé
    struct/class à choisir, pas de template)."""
    name: str = "MaClasse"
    bases: str = ""            # "Base1, Base2" — vide si aucune (objet implicite)
    decorators: list[str] = field(default_factory=list)  # ex. ["@dataclass"]
    indent: str = "    "        # indentation du corps de classe, déduite de l'original
    members: list[ClassMember] = field(default_factory=list)


def _class_node_from_ast(class_node: ast.ClassDef, code: str) -> PyClassNode:
    """Cœur de parse_class, extrait pour être appelable récursivement sur
    une ``ClassDef`` imbriquée (ex. ``class Meta:`` d'un modèle Django) —
    §correctif « la classe n'est pas un nœud spécial » : une classe
    imbriquée n'est plus un "leaf" opaque, mais un PyClassNode complet et
    récursif, produit par EXACTEMENT le même code que la classe de haut
    niveau (aucune seconde représentation, §22)."""
    lines = code.splitlines(keepends=True)
    members: list[ClassMember] = []
    for stmt in class_node.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if not stmt.body:
                members.append(ClassMember("leaf", text=(_unparse(stmt) or "pass")))
                continue
            # §correctif « décorateurs de méthode noyés dans la signature » :
            # jusqu'ici header_src incluait les lignes de décorateur
            # (first_line = decorator_list[0].lineno) directement dans
            # `signature`, affiché dans un Gtk.Entry mono-ligne côté
            # PyClassWidget — @staticmethod/@property etc. devenaient donc
            # illisibles/non éditables dès qu'un décorateur était présent,
            # alors qu'une classe imbriquée avait déjà son propre champ
            # "Décorateurs :" (asymétrie). stmt.lineno pointe déjà sur la
            # ligne `def` elle-même (pas sur le décorateur, Python ≥ 3.8) :
            # les décorateurs sont donc extraits À PART, avec le même
            # procédé que pour class_node.decorator_list ci-dessus (§22 :
            # même convention partout, jamais un second format).
            decorators = [f"@{ast.get_source_segment(code, d) or _unparse(d)}" for d in stmt.decorator_list]
            body_start = stmt.body[0].lineno
            header_src = "".join(lines[stmt.lineno - 1: body_start - 1]).rstrip("\n")
            members.append(ClassMember("method", signature=header_src, body=build_body(stmt.body),
                                        decorators=decorators))
        elif isinstance(stmt, ast.ClassDef):
            members.append(ClassMember("class", nested=_class_node_from_ast(stmt, code)))
        else:
            # Champ de classe (Assign/AnnAssign), docstring, pass, ... :
            # préservé tel quel en "leaf" opaque plutôt que mal interprété
            # — jamais de perte silencieuse (§20/§71).
            seg = ast.get_source_segment(code, stmt)
            members.append(ClassMember("field" if isinstance(stmt, (ast.Assign, ast.AnnAssign)) else "leaf",
                                        text=seg if seg is not None else _unparse(stmt)))

    # ast.decorator_list ne contient jamais le "@" dans sa position source
    # (c'est un token séparé) : toujours le préfixer nous-mêmes, jamais
    # supposé présent dans get_source_segment (§ jamais de perte silencieuse).
    decorators = [f"@{ast.get_source_segment(code, d) or _unparse(d)}" for d in class_node.decorator_list]
    bases = ", ".join(_unparse(b) for b in class_node.bases)
    if class_node.keywords:
        kw = ", ".join(f"{k.arg}={_unparse(k.value)}" for k in class_node.keywords)
        bases = f"{bases}, {kw}" if bases else kw
    # CORRECTIF indentation : col_offset est une colonne ABSOLUE dans le
    # fichier. Pour une classe de haut niveau, class_node.col_offset == 0,
    # donc l'ancien calcul (indent = colonne absolue du 1er statement du
    # corps) donnait par coïncidence la bonne indentation RELATIVE. Pour
    # une classe imbriquée (class_node.col_offset > 0, ex. `class Meta:`
    # indentée à 4 dans sa classe englobante), il fallait soustraire la
    # colonne de la classe elle-même — sinon render_class (qui réindente
    # déjà tout le bloc de la classe imbriquée d'un cran via le rendu du
    # membre "class" ci-dessous) doublait l'indentation.
    indent = (" " * (class_node.body[0].col_offset - class_node.col_offset)) if class_node.body else "    "
    return PyClassNode(name=class_node.name, bases=bases, decorators=decorators,
                        indent=indent or "    ", members=members)


def parse_class(code: str) -> "PyClassNode | None":
    """Analyse le texte complet d'une définition de classe (décorateurs +
    ``class Nom(bases):`` + corps). Retourne None si aucune ``ClassDef`` de
    haut niveau n'est trouvée — l'appelant garde alors le texte brut tel
    quel plutôt que de deviner (§70/§71, même garde-fou que
    native_ir.parse_struct_or_class)."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    class_node = next((n for n in tree.body if isinstance(n, ast.ClassDef)), None)
    if class_node is None:
        return None
    return _class_node_from_ast(class_node, code)


def new_class_field(decl: str = "valeur = None") -> ClassMember:
    return ClassMember("field", text=decl.strip() or "valeur = None")


def new_class_method(signature: str = "def methode(self):", decorators: list[str] | None = None) -> ClassMember:
    sig = signature.strip()
    if not sig.endswith(":"):
        sig += ":"
    return ClassMember("method", signature=sig, body=[new_leaf("pass")], decorators=list(decorators or []))


def new_nested_class_member(name: str = "Meta") -> ClassMember:
    """Nouveau membre "class" (classe imbriquée, ex. ``class Meta:``) —
    même PyClassNode que toute autre classe, vide au départ."""
    return ClassMember("class", nested=PyClassNode(name=name or "Meta", members=[]))


def render_class(node: PyClassNode) -> str:
    """Régénère le texte Python complet (décorateurs + en-tête + corps) —
    même principe de reconstruction textuelle que
    native_ir.render_struct_class, adapté à l'indentation par ':' de
    Python plutôt qu'aux accolades."""
    lines: list[str] = list(node.decorators)
    header = f"class {node.name}"
    if node.bases:
        header += f"({node.bases})"
    lines.append(header + ":")
    indent = node.indent or "    "
    if not node.members:
        lines.append(f"{indent}pass")
    for m in node.members:
        if m.kind in ("field", "leaf"):
            for line in (m.text or "pass").splitlines():
                lines.append(f"{indent}{line}" if line.strip() else "")
        elif m.kind == "method":
            for d in m.decorators:
                lines.append(f"{indent}{d}")
            for line in m.signature.splitlines():
                lines.append(line)
            body_src = render_indented_body(m.body, indent + "    ")
            lines.extend(body_src.splitlines())
        elif m.kind == "class" and m.nested is not None:
            nested_src = render_class(m.nested)
            for line in nested_src.splitlines():
                lines.append(f"{indent}{line}" if line.strip() else "")
    return "\n".join(lines)
