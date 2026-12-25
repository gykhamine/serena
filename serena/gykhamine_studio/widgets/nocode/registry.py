"""§4/§23/§29 : registre universel des éditeurs no-code.

Le découpage ci-dessous (déterminer si un bloc est éligible, avec quelle
famille/indentation, comment le fendre en header/corps/trailer) est repris
À L'IDENTIQUE de l'ancien BlockCard._nocode_eligible/_nocode_family/
_split_function_block_py/_split_function_block_braces — simplement déplacé
ici pour que la résolution devienne « editor = registry.resolve(context) »
au lieu d'une cascade if/elif recopiée dans chaque appelant (§3).

Bash (§12/§43 levés à la demande explicite de l'utilisateur) : famille "sh"
(fichiers .sh/.bash) au même titre que py/js/c — shell_ir.py (arbre) +
ShellEditorWidget. Les commandes système restent insérées via le même
explorateur de dépendances (🧩, target_language="sh") : la commande s'écrit
telle quelle, aucun import/include à ajouter.

§22 — aucun nouveau parser : chaque famille ne fait que pointer vers
logic_ir/js_ir/native_ir et LogicEditorWidget/JsEditorWidget/
NativeEditorWidget, déjà seuls responsables du parsing/render/validation.
"""
from __future__ import annotations

import ast
from dataclasses import dataclass, field
from typing import Callable, Optional

from .context import NoCodeBlockContext

_JS_EXTS = ("js", "mjs", "cjs", "jsx")
_C_EXTS = ("c", "cpp", "cc", "cxx", "h", "hpp", "hxx")
_SH_EXTS = ("sh", "bash")
# HTML/Django Template ET CSS partagent le même mécanisme (§10/§11 : même
# philosophie, "le no-code n'a de sens qu'au sein du fichier réel") — la
# projection réutilise le Constructeur de Templates existant, dont
# l'onglet « 🎯 Sélecteurs CSS » (css_catalog.py) sait déjà éditer les
# sélecteurs/at-rules/variables/propriétés CSS, y compris un <style>
# inline dans un template HTML.
_TEMPLATE_EXTS = ("html", "htm", "jinja", "jinja2", "xhtml", "css")
# Types de blocs template (parser.py) qui n'ont de sens qu'au sein du
# fichier réel (résolution extends/include, cascade CSS projet) : "django_
# block" = {% block %}...{% endblock %}, "django_tag" = tout autre tag
# Django/Jinja isolé ({% if %}, {% for %}, {% csrf_token %}, {% include %},
# {% url %}, {% load %}...), "django_variable" = {{ ... }}, "style" =
# <style> inline, "html_file"/"css_file" = fichier entier.
# css_selector/css_at_*/css_variable/css_property n'y sont PLUS — voir
# _CSS_BODY_TYPES/_CSS_WHOLE_TYPES juste en dessous (§correctif « le bloc
# est un morceau de code », traités en mémoire comme py/js/c). "html_tag"
# n'y est PLUS non plus depuis le §correctif du 14/09/2026 (demande
# « construit comme un sélecteur CSS ... pas besoin de parcourir/afficher
# tous les templates ») — voir _load_html juste en dessous : une balise
# HTML racine est déjà isolée intégralement par le parseur (ouvrante +
# attributs + contenu + fermante), donc éditable en mémoire exactement
# comme un bloc css_selector, sans avoir besoin de résoudre
# extends/include ni de parcourir les autres templates du projet.
_TEMPLATE_BLOCK_TYPES = (
    "django_block", "django_tag", "django_variable",
    "style", "html_file", "css_file",
)
# CORRECTIF : parser._parse_css_blocks émet UN type par at-rule rencontrée,
# f"css_at_{rule_type}" (@media, @keyframes, mais aussi @supports,
# @font-face, @page, @import, @charset...) — lister seulement
# "css_at_media"/"css_at_keyframes" en dur laissait tous les autres
# at-rules sans aucun bouton 🧬. Toute at-rule relève de la même famille
# "css" (§correctif ci-dessous), d'où le préfixe plutôt qu'une énumération
# figée et nécessairement incomplète.
_CSS_AT_RULE_PREFIX = "css_at_"

# §correctif « le bloc est découpé, c'est un morceau de code » (échange du
# 13/09/2026) : css_selector/css_at_* (corps entre accolades) et
# css_property/css_variable (déclaration seule) sont des BLOCS comme les
# autres — édition en mémoire + Enregistrer (css_ir.py/css_editor_widget.
# py), jamais une réouverture du Constructeur de Templates entier. Même
# traitement pour "html_tag" depuis le §correctif du 14/09/2026, voir
# _load_html/_HTML_WHOLE_TYPES plus bas. Seuls django_block/style/
# html_file/css_file restent kind="template" (résolution extends/include/
# cascade projet, structure imbriquée arbitraire — pas encore
# généralisable à un simple split header/corps/
# trailer).
_CSS_BODY_TYPES = ("css_selector",)   # + préfixe css_at_ (voir plus bas)
_CSS_WHOLE_TYPES = ("css_property", "css_variable")
# §correctif du 14/09/2026 (même principe que _CSS_WHOLE_TYPES juste
# au-dessus) : "html_tag" est une balise HTML/Jinja racine déjà isolée
# intégralement par le parseur (ouvrante + attributs + contenu +
# fermante, voir parser.py) — un bloc "whole" comme css_property/
# css_variable, jamais un split header/corps/trailer (une balise n'a pas
# de "corps de fonction" à peler, voir html_ir.py).
_HTML_WHOLE_TYPES = ("html_tag",)


def _split_function_block_py(code: str):
    """Python : découpage via ast, précis à la statement près."""
    from ... import logic_ir
    tree = ast.parse(code)
    func_node = next(
        (n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))),
        None,
    )
    if func_node is None or not func_node.body:
        return None
    lines = code.splitlines(keepends=True)
    body_start = func_node.body[0].lineno
    body_end = getattr(func_node.body[-1], "end_lineno", func_node.body[-1].lineno)
    indent = " " * func_node.body[0].col_offset or "    "
    header_src = "".join(lines[: body_start - 1])
    trailer_src = "".join(lines[body_end:])
    nodes = logic_ir.build_body(func_node.body)
    return header_src, nodes, trailer_src, indent


def _split_toplevel_block_py(code: str):
    """Bloc "logic_block" Python (if/for/while/try/with de haut niveau,
    HORS fonction — §21/§45 priorité 6 : étendre au-delà des fonctions).
    Le bloc EST déjà le corps à éditer : même mécanisme que les corps de
    fonction (logic_ir.build_body), simplement sans signature à peler ni
    trailer, et indenté à la colonne 0."""
    from ... import logic_ir
    tree = ast.parse(code)
    entete = "" if tree.body or not code.strip() else code.rstrip() + "\n"     # commentaires seuls : gardés
    return entete, logic_ir.build_body(tree.body), "", ""


def _split_function_block_braces(code: str, ir_module, indent: str):
    """JS/C : même découpage par accolades que
    js_module_analyzer.get_function_body_nodes / native_module_analyzer
    équivalent, mais sur le texte du bloc seul (jamais un fichier)."""
    open_b = code.find("{")
    close_b = code.rfind("}")
    if open_b == -1 or close_b == -1 or close_b <= open_b:
        return None
    header_src = code[: open_b + 1] + "\n"
    trailer_src = code[close_b:]
    nodes = ir_module.parse_block(code[open_b + 1 : close_b])
    return header_src, nodes, trailer_src, indent


import re as _re

_SCRIPT_OPEN_RE = _re.compile(r"(\s*<script(?:\s[^>]*)?>)", _re.IGNORECASE)
_SCRIPT_CLOSE_RE = _re.compile(r"(</script\s*>\s*)$", _re.IGNORECASE)


def _split_script_tag_block(code: str):
    """<script ...>...</script> compté comme UN SEUL bloc de type "script"
    en mode Compact (parser._parse_template_blocks_strict ne le
    sous-découpe plus en function/class/import/logic_block comme le
    parseur normal, §correctif « script sans bouton en mode Compact »).
    Contrairement à _split_function_block_braces, il n'y a pas
    d'accolades de fonction à chercher ici : on pèle uniquement les
    balises <script>/</script> elles-mêmes, et le contenu est un corps
    JS de plus haut niveau — même js_ir.parse_block que pour un corps de
    fonction (§22, aucun second analyseur), qui gère déjà toute
    instruction JS de haut niveau (fonctions, classes locales, if/for/
    while, instructions simples)."""
    from ... import js_ir
    m_open = _SCRIPT_OPEN_RE.match(code)
    m_close = _SCRIPT_CLOSE_RE.search(code)
    if not m_open or not m_close or m_close.start() < m_open.end():
        return None
    header_src = m_open.group(1)
    if not header_src.endswith("\n"):
        header_src += "\n"
    trailer_src = m_close.group(1)
    nodes = js_ir.parse_block(code[m_open.end():m_close.start()])
    return header_src, nodes, trailer_src, "  "


def _load_py():
    from ... import logic_ir as ir_module
    from ..logic_editor_widget import LogicEditorWidget as editor_cls
    return ir_module, editor_cls


def _load_js():
    from ... import js_ir as ir_module
    from ..js_editor_widget import JsEditorWidget as editor_cls
    return ir_module, editor_cls


def _load_c():
    from ... import native_ir as ir_module
    from ..native_editor_widget import NativeEditorWidget as editor_cls
    return ir_module, editor_cls


def _load_sh():
    from ... import shell_ir as ir_module
    from ..shell_editor_widget import ShellEditorWidget as editor_cls
    return ir_module, editor_cls


def _split_function_block_shell(code: str):
    """Fonction Bash `nom() {` … `}` : en-tête jusqu'à l'accolade ouvrante,
    corps = lignes intermédiaires, trailer = `}` finale. None si la fonction
    tient sur une ligne (`f() { …; }`) — pas de corps à projeter."""
    from ... import shell_ir
    lines = code.splitlines(keepends=True)
    k = next((i for i, ln in enumerate(lines) if ln.rstrip().endswith("{")), None)
    e = next((i for i in range(len(lines) - 1, -1, -1) if lines[i].strip() == "}"), None)
    if k is None or e is None or e <= k:
        return None
    body = "".join(lines[k + 1:e])
    first = next((ln for ln in body.splitlines() if ln.strip()), "")
    indent = first[:len(first) - len(first.lstrip())] or "    "
    return "".join(lines[:k + 1]), shell_ir.parse_block(body), "".join(lines[e:]), indent


def _load_css():
    from ... import css_ir as ir_module
    from ..css_editor_widget import CssEditorWidget as editor_cls
    return ir_module, editor_cls


def _load_css_decl():
    from ... import css_ir
    from ..css_editor_widget import CssDeclarationWidget
    return css_ir.parse_declaration, css_ir.render_declaration, CssDeclarationWidget


def _load_html():
    """§correctif du 14/09/2026 : balise HTML isolée (bloc "html_tag"),
    kind="whole" — même contrat que _load_css_decl (parse_fn, render_fn,
    EditorWidgetCls), voir html_ir.py/widgets/html_editor_widget.py."""
    from ... import html_ir
    from ..html_editor_widget import HtmlElementWidget
    return html_ir.parse_element, html_ir.render_element, HtmlElementWidget


def _load_c_class():
    """struct/class/enum/union/namespace C/C++ (parser.py les range tous
    sous le type de bloc "class") — réutilise tel quel l'éditeur déjà
    construit et éprouvé pour native_cpp_builder_dialog.py, § priorité 6."""
    from ... import native_ir
    from ..native_struct_class_widget import NativeStructClassWidget
    return native_ir.parse_struct_or_class, native_ir.render_struct_class, NativeStructClassWidget


def _load_py_class():
    """class Python — comblait le seul manque signalé (§ « pas d'équivalent
    à NativeStructClassWidget pour découper une classe py/js en champs/
    méthodes ») : logic_ir.parse_class/render_class réutilisent ast +
    build_body/render_indented_body déjà en place pour les fonctions,
    aucun second analyseur."""
    from ... import logic_ir
    from ..py_class_widget import PyClassWidget
    return logic_ir.parse_class, logic_ir.render_class, PyClassWidget


def _load_js_class():
    """class JavaScript — même comblement que _load_py_class, côté JS :
    js_ir.parse_class/render_class réutilisent le même comptage
    d'accolades et le même parse_block que le reste de js_ir.py."""
    from ... import js_ir
    from ..js_class_widget import JsClassWidget
    return js_ir.parse_class, js_ir.render_class, JsClassWidget


# ═════════════════════════════════════════════════════════════════════════
# IMPORT (Python import/from, JS import...from, C/C++ #include groupés) —
# dernier type de bloc resté sans bouton 🧩 pour une bonne raison : lui, en
# revanche, A une structure à projeter (une liste de lignes indépendantes,
# réordonnables, supprimables une à une) et l'app a DÉJÀ l'infra pour la
# produire sans taper de code — l'explorateur universel de dépendances
# (widgets/universal_builder_dialog.open_dependency_picker), déjà utilisé
# pour insérer un appel de dépendance dans un corps de fonction. Ici, on ne
# réutilise que sa moitié « imports » (liste de racines de module, même
# format que celui déjà écrit par graph_compiler.ensure_imports_in_file) —
# `code` (l'appel généré) est ignoré, seule la ligne d'import elle-même
# nous intéresse. Aucun ast/comptage d'accolades nécessaire ici : parser.py
# a déjà découpé le bloc en lignes complètes et autonomes (§22) — ce
# "IR" n'est donc qu'une liste de texte brut, comme une suite de "leaf".
# ═════════════════════════════════════════════════════════════════════════
@dataclass
class ImportListNode:
    lang: str = "python"   # "python" | "js" | "c" — décide si le bouton
                            # "🧩 Parcourir un module" est proposé : seul
                            # le picker Python produit une racine de
                            # module exploitable telle quelle (required_
                            # imports de callable_operation.py — vide côté
                            # C/C++, non applicable côté JS pour l'instant).
    lines: list[str] = field(default_factory=list)


def _parse_import_lines(code: str, lang: str) -> "ImportListNode | None":
    if not code.strip():
        return None
    return ImportListNode(lang=lang, lines=code.splitlines())


def _render_import_lines(node: ImportListNode) -> str:
    return "\n".join(node.lines) + ("\n" if node.lines else "")


def _load_import(lang: str):
    from ..import_list_widget import ImportListWidget
    return (lambda code, _lang=lang: _parse_import_lines(code, _lang)), _render_import_lines, ImportListWidget


@dataclass
class NoCodeEditorDescriptor:
    """Résultat de NoCodeRegistry.resolve() — §23 (contrat commun,
    minimal) : de quoi ouvrir l'éditeur adapté sans que l'appelant n'ait
    à redéterminer langage/famille lui-même.

    kind="template" : cas qui n'a de sens qu'au sein du fichier réel
    (résolution extends/include, sélecteurs CSS projet) — l'appelant
    rouvre le Constructeur de Templates existant, pas de split/loader ici.
    kind="body" : le bloc est fendu en header/corps-de-noeuds/trailer
    (fonction Python/JS/C, ou logic_block Python de haut niveau) — voir
    .split(). kind="whole" : le bloc entier est reparsé en un noeud
    unique et régénéré entier (struct/class C++) — pas de split/indent,
    l'appelant utilise directement `parse_fn, render_fn, editor_cls =
    descriptor.loader()`."""

    family: str
    kind: str = "body"           # "template" | "body" | "whole"
    split_kind: str = "braces"   # "py_function" | "py_toplevel" | "sh_function" | "braces" (kind="body" seulement)
    indent: str = "    "
    loader: Optional[Callable[[], tuple]] = None

    @property
    def is_template(self) -> bool:
        return self.kind == "template"

    def split(self, code: str):
        if self.split_kind == "py_function":
            return _split_function_block_py(code)
        if self.split_kind == "py_toplevel":
            return _split_toplevel_block_py(code)
        if self.split_kind == "sh_function":
            return _split_function_block_shell(code)
        if self.split_kind == "js_script_tag":
            return _split_script_tag_block(code)
        if self.split_kind == "toplevel_raw":
            ir_module, _editor_cls = self.loader()
            return "", ir_module.parse_block(code), "", self.indent
        ir_module, _editor_cls = self.loader()
        return _split_function_block_braces(code, ir_module, self.indent)


class NoCodeRegistry:
    """editor = registry.resolve(context) — §4."""

    def resolve(self, context: NoCodeBlockContext) -> Optional[NoCodeEditorDescriptor]:
        btype = context.block_type
        ext = (context.file_ext or "").lower()

        # §correctif ci-dessus : css_selector/css_at_*/css_property/
        # css_variable sont traités AVANT le cas général "template" —
        # ce sont des blocs de code comme les autres (édition en mémoire
        # + Enregistrer), pas une réouverture du fichier réel. Aucune
        # exigence de has_current_file ici (comme py/js/c : le bloc seul
        # suffit, jamais de dépendance à un fichier sauvegardé sur disque).
        is_css_at_rule = btype.startswith(_CSS_AT_RULE_PREFIX)
        if (btype in _CSS_BODY_TYPES or is_css_at_rule) and ext in _TEMPLATE_EXTS:
            return NoCodeEditorDescriptor(
                family="css", kind="body", split_kind="braces",
                indent="  ", loader=_load_css,
            )
        if btype in _CSS_WHOLE_TYPES and ext in _TEMPLATE_EXTS:
            return NoCodeEditorDescriptor(family="css", kind="whole", loader=_load_css_decl)

        # §correctif du 14/09/2026 : même traitement pour "html_tag" —
        # AVANT le cas général "template" (juste en dessous), pour la
        # même raison que les branches CSS ci-dessus : ce n'est plus une
        # réouverture du Constructeur de Templates, c'est un bloc de code
        # comme les autres (édition en mémoire + Enregistrer). Aucune
        # exigence de has_current_file ici non plus : le bloc seul
        # suffit, le fichier réel n'a plus besoin d'être ouvert.
        if btype in _HTML_WHOLE_TYPES and ext in _TEMPLATE_EXTS:
            return NoCodeEditorDescriptor(family="html", kind="whole", loader=_load_html)

        # (is_css_at_rule et html_tag ne peuvent plus atteindre ce point :
        # traités plus haut. django_block/style/html_file/css_file
        # seulement.)
        if btype in _TEMPLATE_BLOCK_TYPES and ext in _TEMPLATE_EXTS:
            if not context.has_current_file:
                return None
            return NoCodeEditorDescriptor(family="template", kind="template")

        # §correctif « script sans bouton en mode Compact » : en mode
        # Compact, parser._parse_template_blocks_strict émet <script>
        # comme UN SEUL bloc "script" (jamais sous-découpé en function/
        # class/import/logic_block comme le fait le parseur normal — ces
        # sous-blocs, eux, restent résolus normalement plus bas via leur
        # propre "host_lang", déjà couvert). "script" n'est pas dans
        # _TEMPLATE_BLOCK_TYPES et NE PEUT PAS l'être : le Constructeur de
        # Templates (family="template") ignore totalement le JS — seul le
        # CSS d'un <style> y a un sens. On lui donne donc son propre
        # split (js_script_tag) plutôt que de le laisser sans éditeur.
        if btype == "script" and ext in _TEMPLATE_EXTS:
            return NoCodeEditorDescriptor(
                family="js", kind="body", split_kind="js_script_tag",
                indent="  ", loader=_load_js,
            )

        # Bloc de logique Python de haut niveau (hors fonction) — §21.
        # parser.py émet aussi "logic_block" pour le shell (if/for/while/
        # until/case de haut niveau) : même mécanisme que Python, via shell_ir.
        if btype == "logic_block" and ext in ("py", "pyw"):
            return NoCodeEditorDescriptor(
                family="py", kind="body", split_kind="py_toplevel",
                indent="", loader=_load_py,
            )
        if btype == "logic_block" and ext in _SH_EXTS:
            return NoCodeEditorDescriptor(
                family="sh", kind="body", split_kind="toplevel_raw",
                indent="", loader=_load_sh,
            )

        # §correctif « bloc "other" sans bouton » (14/09/2026) : parser.py
        # émet "other" pour tout code de haut niveau non catégorisé —
        # variables globales/module ("Code module" en Python, "Code" en
        # JS/C, voir les commentaires "variables, expressions" dans
        # parser.py) — qui restait totalement hors du registre (le cascade
        # if/elif ci-dessus retombait directement sur `if btype !=
        # "function": return None`). Même mécanisme que logic_block/
        # fonction : split en noeuds éditables via l'IR déjà existant,
        # rien de nouveau à analyser (§22). Shell inclus (shell_ir).
        if btype == "other":
            if ext in ("py", "pyw"):
                return NoCodeEditorDescriptor(
                    family="py", kind="body", split_kind="py_toplevel",
                    indent="", loader=_load_py,
                )
            if ext in _JS_EXTS:
                return NoCodeEditorDescriptor(
                    family="js", kind="body", split_kind="toplevel_raw",
                    indent="  ", loader=_load_js,
                )
            if ext in _C_EXTS:
                return NoCodeEditorDescriptor(
                    family="c", kind="body", split_kind="toplevel_raw",
                    indent="    ", loader=_load_c,
                )
            if ext in _SH_EXTS:
                return NoCodeEditorDescriptor(
                    family="sh", kind="body", split_kind="toplevel_raw",
                    indent="", loader=_load_sh,
                )
            return None

        # struct/class/enum/union/namespace C/C++ — §21/priorité 6.
        if btype == "class" and ext in _C_EXTS:
            return NoCodeEditorDescriptor(family="c", kind="whole", loader=_load_c_class)
        # class Python/JS — §21/priorité 6 : comblait le seul manque
        # restant (parser.py émet aussi "class" pour ces deux langages,
        # jusqu'ici volontairement sans bouton faute d'équivalent à
        # NativeStructClassWidget — voir _load_py_class/_load_js_class).
        if btype == "class" and ext in ("py", "pyw"):
            return NoCodeEditorDescriptor(family="py", kind="whole", loader=_load_py_class)
        if btype == "class" and ext in _JS_EXTS:
            return NoCodeEditorDescriptor(family="js", kind="whole", loader=_load_js_class)

        # Bloc "import" — §22, voir commentaire au-dessus de _load_import.
        if btype == "import":
            if ext in ("py", "pyw"):
                return NoCodeEditorDescriptor(family="import", kind="whole", loader=lambda: _load_import("python"))
            if ext in _JS_EXTS:
                return NoCodeEditorDescriptor(family="import", kind="whole", loader=lambda: _load_import("js"))
            if ext in _C_EXTS:
                return NoCodeEditorDescriptor(family="import", kind="whole", loader=lambda: _load_import("c"))
            return None

        if btype != "function":
            return None

        if ext in ("py", "pyw"):
            return NoCodeEditorDescriptor(
                family="py", kind="body", split_kind="py_function",
                indent="    ", loader=_load_py,
            )
        if ext in _JS_EXTS:
            return NoCodeEditorDescriptor(
                family="js", kind="body", split_kind="braces",
                indent="  ", loader=_load_js,
            )
        if ext in _C_EXTS:
            return NoCodeEditorDescriptor(
                family="c", kind="body", split_kind="braces",
                indent="    ", loader=_load_c,
            )
        if ext in _SH_EXTS:
            return NoCodeEditorDescriptor(
                family="sh", kind="body", split_kind="sh_function",
                indent="    ", loader=_load_sh,
            )
        return None


# Instance partagée — le registre est léger (§40 : pas d'analyse lourde
# au clic), une seule instance suffit pour toute l'app.
nocode_registry = NoCodeRegistry()
