"""Éditeur visuel de logique JavaScript imbriquée — Serena
=====================================================================
Comble le manque signalé : aucun éditeur JS dédié n'existait alors que
JavaScript fait explicitement partie de la liste des langages visés.
Même patron exact que widgets/native_editor_widget.NativeEditorWidget
(C/C++) et widgets/logic_editor_widget.LogicEditorWidget (Python) — §4 du
cahier des charges général : ne jamais dupliquer un composant, un seul
widget d'arbre imbriqué réutilisé/adapté pour chaque langage plutôt que
trois implémentations divergentes.

Toute la logique de manipulation d'arbre (découpage, régénération de
source) vit dans js_ir.py — ce widget n'est qu'une vue GTK récursive
dessus, sans aperçu séparé (non nécessaire pour ce bouton d'éditeur
no-code).
"""
from __future__ import annotations
from ..i18n import tf
from ..i18n import t, t_const
from ..popover_borne import borner_popover
from .nocode.node_row import ranger_actions_sous

import re
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from .. import js_ir
from . import js_catalog, var_panel, expression_builder
from .nocode.syntax_entry import NoCodeSyntaxEntry
from ..ui_icons import EMOJI_ICON_MAP
from .nocode.leaf_form import (
    build_leaf_form, build_leaf_field, build_branch_button, with_terminator, HEADER_LABEL as _HEADER_LABEL)
from .param_list_widget import ParamListEditor
from .nocode.syntax_palette import colorier_element, mot_cle, bloc_mot_cle

_KIND_ICON = {"if": "🔀", "for": "🔁", "forof": "🔁", "forin": "🔁", "while": "🔁",
              "leaf": "▫️", "func": "⚡", "class": "🏛", "dowhile": "🔁",
              "try": "🧯", "catch": "🧯", "finally": "🧯"}

_INSERTABLE = [
    ("if", "Si / Sinon (if / else)"),
    ("for", "Boucle for classique"),
    ("forof", t("ui3.165")),
    ("forin", t("ui3.166")),
    ("while", "Boucle while"),
    ("dowhile", "Boucle do...while (au moins un tour)"),
    ("try", "Essayer / Attraper (try / catch)"),
    ("finally", "Finalement (finally)"),
    ("return", "Retourner (return)"),
    ("throw", "Lever une erreur (throw)"),
    ("break", "Sortir de la boucle (break)"),
    ("continue", t("ui3.067")),
    ("readfile", "Lire un fichier (fs.readFile)"),
    ("leaf", "Instruction JS simple"),
    # §correctif « construction paresseuse » (même bug que côté Python) :
    # une fonction/classe imbriquée n'est plus un "leaf" opaque — un
    # nœud récursif de plus, insérable À CHAQUE NIVEAU de l'arbre.
    ("func", t("ui3.089")),
    ("async_func", t("ui3.090")),
    ("class", t("ui3.091")),
]

_FACTORY = {
    "if": js_ir.new_if, "for": js_ir.new_for, "forof": js_ir.new_forof,
    "forin": js_ir.new_forin, "while": js_ir.new_while,
    "func": js_ir.new_func, "async_func": js_ir.new_async_func,
    "dowhile": js_ir.new_dowhile, "try": js_ir.new_try, "finally": js_ir.new_finally,
    "return": lambda: js_ir.new_leaf("return valeur;"),
    "throw": lambda: js_ir.new_leaf("throw new Error('message');"),
    "break": lambda: js_ir.new_leaf("break;"), "continue": lambda: js_ir.new_leaf("continue;"),
    "readfile": lambda: js_ir.new_leaf("const contenu = await fs.promises.readFile('fichier', 'utf8');"),
    "class": js_ir.new_nested_class,
}


# §correctif « en-tête de boucle for en texte brut » : la boucle for
# classique (init; condition; incrément) et for...of/for...in étaient
# éditées comme UNE SEULE ligne de code brute (node.header). Même
# principe que le "POUR <cible> DANS <itérable>" déjà no-code côté
# Python (logic_editor_widget._for_target_text/_for_iter_text) — on ne
# fait plus que découper/rejoindre la même chaîne stockée dans
# node.header, aucun changement dans js_ir.py.
def _for_header_parts(header: str) -> tuple[str, str, str]:
    parts = (header or "").split(";")
    while len(parts) < 3:
        parts.append("")
    return parts[0].strip(), parts[1].strip(), parts[2].strip()


def _for_header_join(init_text: str, cond_text: str, incr_text: str) -> str:
    return f"{init_text.strip()}; {cond_text.strip()}; {incr_text.strip()}"


def _forx_parts(node) -> tuple[str, str]:
    sep = " of " if node.kind == "forof" else " in "
    h = node.header or ""
    if sep in h:
        var_part, iter_part = h.split(sep, 1)
        return var_part.strip(), iter_part.strip()
    return (("const item" if node.kind == "forof" else "const key"),
            ("items" if node.kind == "forof" else "obj"))


def _forx_join(node, var_text: str, iter_text: str) -> str:
    sep = " of " if node.kind == "forof" else " in "
    return f"{var_text.strip()}{sep}{iter_text.strip()}"


# ── Catalogue JS pour les instructions "leaf" (§ catalogue exhaustif
# méthodes natives + API navigateur, cf. widgets/js_catalog.py) : au lieu
# de taper une instruction JS à la main dans le champ libre, on choisit
# une CATÉGORIE puis une MÉTHODE/API dans le catalogue, avec Expliquer /
# Documenter / Utiliser — même pattern que le catalogue CSS/HTML, appliqué
# ici à un bouton compact en popover (une instruction par nœud "leaf",
# pas de formulaire séparé à ouvrir). ────────────────────────────────────
def _js_catalog_button(entry: Gtk.Entry, ai_engine=None, log=None) -> Gtk.MenuButton:
    btn = Gtk.MenuButton(icon_name="view-grid-symbolic")
    btn.add_css_class("flat")
    btn.set_tooltip_text(t("widgets/js_editor_widget.py:113:26"))

    popover = Gtk.Popover()
    borner_popover(popover)   # ne dépasse jamais la fenêtre
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    box.set_size_request(-1, -1)
    box.set_margin_top(10)
    box.set_margin_bottom(10)
    box.set_margin_start(10)
    box.set_margin_end(10)

    by_cat = js_catalog.catalog_by_category()
    cat_dd = Gtk.DropDown(model=Gtk.StringList.new(js_catalog.categories_affichees()))
    method_dd = Gtk.DropDown()
    doc_lbl = Gtk.Label(xalign=0, wrap=True, selectable=True, visible=False)
    template_lbl = Gtk.Label(xalign=0, wrap=True, selectable=True, css_classes=["dim-label"])
    # §point 12 « Constructeur JavaScript » : en plus du modèle d'instruction,
    # affiche OÙ/COMMENT l'utiliser dans le code (async, déclenchement par
    # clic, permission, élément DOM associé...) quand le catalogue le précise
    # — surtout utile pour les API matérielles (micro/caméra/position/
    # fichiers/contacts) que l'utilisateur ne peut pas deviner par cœur.
    hint_title = Gtk.Label(label=t("widgets/js_editor_widget.py:133:34"), xalign=0, visible=False)
    hint_lbl = Gtk.Label(xalign=0, wrap=True, selectable=True, visible=False,
                          css_classes=["dim-label"])

    def _current_methods() -> list:
        cat = js_catalog.CATEGORIES[cat_dd.get_selected()]
        return by_cat.get(cat, [])

    def _refresh_explain(*_a):
        methods = _current_methods()
        idx = method_dd.get_selected()
        doc_lbl.set_visible(False)
        if not methods or idx is None or idx >= len(methods) or idx < 0:
            template_lbl.set_label("")
            hint_title.set_visible(False)
            hint_lbl.set_visible(False)
            return
        entry_def = methods[idx]
        doc_lbl.set_label(entry_def.doc_url)
        template_lbl.set_label(entry_def.template)
        has_hint = bool(entry_def.usage_hint)
        hint_title.set_visible(has_hint)
        hint_lbl.set_visible(has_hint)
        if has_hint:
            hint_lbl.set_label(entry_def.usage_hint_t)

    def _refresh_method_model(*_a):
        methods = _current_methods()
        names = [m.name_t for m in methods] or [t("widgets/catalogues:aucune:methode")]
        method_dd.set_model(Gtk.StringList.new(names))
        method_dd.set_selected(0)
        _refresh_explain()

    cat_dd.connect("notify::selected", _refresh_method_model)
    method_dd.connect("notify::selected", _refresh_explain)
    _refresh_method_model()

    box.append(Gtk.Label(label=t("widgets/js_editor_widget.py:170:32"), xalign=0))
    box.append(cat_dd)
    box.append(Gtk.Label(label=t("widgets/js_editor_widget.py:172:32"), xalign=0))
    box.append(method_dd)

    btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    explain_btn = Gtk.Button( icon_name="help-about-symbolic")
    explain_btn.set_tooltip_text(t("widgets/js_editor_widget.py:177:34"))

    def _on_explain(*_a):
        # §correctif « Expliquer = toujours l'IA » (même règle que pour les
        # catalogues CSS/HTML) : on envoie le MODÈLE D'INSTRUCTION réel
        # actuellement proposé (entry_def.template) à l'IA, jamais le texte
        # figé du catalogue.
        from .use_dialog import open_explain_dialog
        methods = _current_methods()
        idx = method_dd.get_selected()
        if not methods or idx is None or idx >= len(methods) or idx < 0:
            return
        entry_def = methods[idx]
        open_explain_dialog(btn.get_root(), entry_def.name, "js_method",
                             entry_def.template, ai_engine, log=log)

    explain_btn.connect("clicked", _on_explain)
    doc_btn = Gtk.Button( icon_name="help-contents-symbolic")
    doc_btn.set_tooltip_text(t("widgets/js_editor_widget.py:195:30"))
    doc_btn.connect("clicked", lambda *_a: doc_lbl.set_visible(not doc_lbl.get_visible()))
    btn_row.append(explain_btn)
    btn_row.append(doc_btn)
    box.append(btn_row)
    box.append(doc_lbl)

    box.append(Gtk.Label(label=t("widgets/js_editor_widget.py:202:32"), xalign=0))
    template_scroll = Gtk.ScrolledWindow(min_content_height=60, propagate_natural_height=True)
    template_scroll.set_child(template_lbl)
    box.append(template_scroll)
    box.append(hint_title)
    box.append(hint_lbl)

    def _on_use(*_a):
        methods = _current_methods()
        idx = method_dd.get_selected()
        if not methods or idx is None or idx >= len(methods) or idx < 0:
            return
        entry.set_text(methods[idx].template)
        popover.popdown()

    use_btn = Gtk.Button( icon_name="view-grid-symbolic")
    use_btn.set_tooltip_text(t("widgets/js_editor_widget.py:218:30"))
    use_btn.add_css_class("suggested-action")
    use_btn.connect("clicked", _on_use)
    box.append(use_btn)

    cat_scroller = Gtk.ScrolledWindow()
    cat_scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    cat_scroller.set_propagate_natural_width(True)
    cat_scroller.set_propagate_natural_height(True)
    cat_scroller.set_min_content_width(320)
    cat_scroller.set_min_content_height(200)
    cat_scroller.set_max_content_height(520)
    cat_scroller.set_child(box)
    popover.set_child(cat_scroller)
    btn.set_popover(popover)
    return btn


class JsEditorLevel(Gtk.Box):
    """Un niveau (une liste de JsNode frères) de l'arbre — récursif, même
    principe que NativeEditorLevel."""

    def __init__(self, nodes: list, on_change=None, depth: int = 0,
                 var_entries: list | None = None, var_syntax: str = "js",
                 ai_engine=None, log=None, root_nodes: list | None = None,
                 top_params: list | None = None, request_dependency=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.nodes = nodes
        # §unification JS (même callback transmis à TOUS les niveaux,
        # racine et imbriqués — cf. logic_editor_widget.py) : l'insertion
        # d'un appel de dépendance atterrit dans LA liste de nœuds du
        # niveau où l'utilisateur a cliqué « ➕ ».
        self.request_dependency = request_dependency
        # §détection auto des variables (prompt_iteration_expressions_variables
        # §2.1, réplique JS — même principe que logic_editor_widget.py) :
        # référence à la liste RACINE de l'arbre entier (même objet, jamais
        # une copie), transmise à tous les niveaux, pour permettre à
        # js_ir.collect_declared_variables de scanner depuis la racine
        # jusqu'à self.nodes (identité de liste).
        self.root_nodes = root_nodes if root_nodes is not None else nodes
        # Noms de paramètres de LA fonction éditée (pas un "func" imbriqué)
        # — transmis tel quel à tous les niveaux, toujours visibles.
        self.top_params = top_params
        self.on_change = on_change or (lambda: None)
        self.depth = depth
        # §fusion variables/instruction : même liste ``var_entries`` transmise
        # à TOUS les niveaux (racine et imbriqués), cf. logic_editor_widget.py.
        self.var_entries = var_entries
        self.var_syntax = var_syntax
        # §correctif « Expliquer = toujours l'IA » : transmis à TOUS les
        # niveaux (racine et imbriqués), jusqu'au bouton catalogue JS d'une
        # feuille — même principe que var_entries ci-dessus.
        self.ai_engine = ai_engine
        self.log = log
        self.set_margin_start(16 if depth else 0)
        self._rebuild()

    def _notify(self):
        self.on_change()

    def _notify_and_rebuild(self):
        self._rebuild()
        self._notify()

    def _rebuild(self):
        # §unification « père spirituel Python » (voir
        # widgets/nocode/tree_ops.py) : même moteur de reconstruction que
        # logic_editor_widget.py — un point d'insertion avant le tout
        # premier nœud, puis un point collé à la fin de chaque ligne déjà
        # tracée (au lieu d'une rangée de boutons tous détachés en haut du
        # niveau, ancien rendu JS désormais aligné sur Python).
        from .nocode.tree_ops import rebuild_tree_level
        rebuild_tree_level(self)

    def _row_for(self, node, index: int) -> Gtk.Widget:
        wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        wrapper.add_css_class("logic-node-box")
        if node.kind != "leaf":
            bloc_mot_cle(wrapper)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        # §correctif « migration icônes incomplète » : même conversion
        # emoji → icône GTK symbolique que logic_editor_widget.py, via la
        # table unique EMOJI_ICON_MAP (ui_icons.py) — ce fichier affichait
        # encore le glyphe brut en Gtk.Label, oublié lors de la migration
        # menée ailleurs (block_card.py, logic_editor_widget.py).
        _kind_glyph = _KIND_ICON.get(node.kind, "▫️").replace("\ufe0f", "")
        _kind_icon_name = EMOJI_ICON_MAP.get(_kind_glyph)
        header.append(
            Gtk.Image.new_from_icon_name(_kind_icon_name) if _kind_icon_name
            else Gtk.Label(label=_KIND_ICON.get(node.kind, "▫️"))
        )
        func_form = None

        if node.kind == "leaf" and not node.meta.get("dependency") and build_leaf_form(
                node, header, "js", lambda n=node: js_ir.collect_declared_variables(
                    self.root_nodes, up_to_node=n, top_params=self.top_params), self._notify):
            pass  # formulaire structuré, comme Python (widgets/nocode/leaf_form.py)
        elif node.kind == "leaf":
            entry = build_leaf_field(node, "js", lambda n=node: js_ir.collect_declared_variables(
                self.root_nodes, up_to_node=n, top_params=self.top_params))
            entry.connect("changed", lambda w: self._on_leaf_edited(node, w))
            header.append(_js_catalog_button(entry, ai_engine=self.ai_engine, log=self.log))
            header.append(entry)
            if node.meta.get("dependency") and self.request_dependency:
                # §unification JS — même principe que logic_editor_widget.py :
                # cette feuille a été produite par l'explorateur de
                # dépendances, un bouton « 🔁 » permet de la remplacer via
                # le même formulaire plutôt qu'en la retapant à la main.
                redo_btn = Gtk.Button(icon_name="view-refresh-symbolic")
                redo_btn.set_tooltip_text(
                    t("widgets/js_editor_widget.py:318:20"))
                redo_btn.add_css_class("flat")
                redo_btn.connect("clicked", lambda w, n=node: self._replace_dependency(n))
                header.append(redo_btn)
        elif node.kind in ("if", "while", "dowhile"):
            # §3 (portage JS de l'expression_builder no-code) : même
            # NoCodeExpressionField que Python — plus de zone de texte
            # visible par défaut, seul le bouton 🧮 permet d'éditer.
            # La redécomposition en champs (variable/opérateur/variable)
            # reste réservée à Python (pas de parseur ast pour JS ici) —
            # l'expression existante retombe donc sur un unique terme
            # "valeur littérale" à l'ouverture (voir expression_builder.
            # _initial_state_for), jamais perdue pour autant.
            header.append(mot_cle(t_const(_HEADER_LABEL[node.kind], "widgets/nocode/leaf_form.py")))
            entry = expression_builder.NoCodeExpressionField(
                text=node.header, language="js", hexpand=True,
                get_declared_vars=lambda n=node: js_ir.collect_declared_variables(
                    self.root_nodes, up_to_node=n, top_params=self.top_params))
            entry.connect("changed", lambda w: self._on_header_edited(node, w))
            header.append(entry)
        elif node.kind == "for":
            init_text, cond_text, incr_text = _for_header_parts(node.header)
            header.append(mot_cle(t("widgets/js_editor_widget.py:340:43")))
            init_e = NoCodeSyntaxEntry(text=init_text, lang="js", width_chars=10,
                                        placeholder_text=t("widgets/js_editor_widget.py:342:58"))
            init_e.set_tooltip_text(t("widgets/js_editor_widget.py:343:37"))
            header.append(init_e)
            header.append(mot_cle(t("widgets/js_editor_widget.py:345:43")))
            cond_e = expression_builder.NoCodeExpressionField(
                text=cond_text, language="js", hexpand=True,
                get_declared_vars=lambda n=node: js_ir.collect_declared_variables(
                    self.root_nodes, up_to_node=n, top_params=self.top_params),
                tooltip=t("widgets/js_editor_widget.py:350:25"))
            header.append(cond_e)
            header.append(mot_cle(t("widgets/js_editor_widget.py:352:43")))
            incr_e = NoCodeSyntaxEntry(text=incr_text, lang="js", width_chars=8,
                                        placeholder_text=t("widgets/js_editor_widget.py:354:58"))
            incr_e.set_tooltip_text(t("widgets/js_editor_widget.py:355:37"))
            header.append(incr_e)
            for part_e in (init_e, cond_e, incr_e):
                part_e.connect("changed", lambda w, n=node, ie=init_e, ce=cond_e, xe=incr_e:
                                self._on_for_parts_edited(n, ie, ce, xe))
        elif node.kind in ("forof", "forin"):
            var_text, iter_text = _forx_parts(node)
            header.append(mot_cle(t("widgets/js_editor_widget.py:362:43")))
            var_e = Gtk.Entry(text=var_text, width_chars=12)
            colorier_element(var_e, "variable")
            var_e.set_tooltip_text(t("widgets/js_editor_widget.py:364:36"))
            header.append(var_e)
            header.append(mot_cle(t("widgets/js_editor_widget.py:366:43") if node.kind == "forof" else t("widgets/js_editor_widget.py:g:377:111")))
            iter_e = expression_builder.NoCodeExpressionField(
                text=iter_text, language="js", hexpand=True,
                get_declared_vars=lambda n=node: js_ir.collect_declared_variables(
                    self.root_nodes, up_to_node=n, top_params=self.top_params),
                tooltip=t("widgets/js_editor_widget.py:371:25"))
            header.append(iter_e)
            for part_e in (var_e, iter_e):
                part_e.connect("changed", lambda w, n=node, ve=var_e, ie=iter_e:
                                self._on_forx_edited(n, ve, ie))
        elif node.kind == "func":
            async_chk = Gtk.CheckButton(label="async", active=node.is_async)
            async_chk.connect("toggled", lambda w, n=node: self._on_async_toggled(n, w))
            header.append(async_chk)
            header.append(colorier_element(Gtk.Label(label="function"), "keyword"))
            fm = re.match(r"^\s*([\w$]*)\s*\((.*)\)\s*$", node.header, re.S)
            if fm:  # nom + liste de paramètres en formulaire, comme le def Python
                name_e = Gtk.Entry(text=fm.group(1), width_chars=14, placeholder_text=t("widgets/js_editor_widget.py:g:394:86"))
                colorier_element(name_e, "function")
                params_ed = ParamListEditor(fm.group(2), "js", lambda: _sync())

                def _sync(*_a, n=node, ne=name_e, pe=params_ed):
                    n.header = f"{ne.get_text().strip()}({pe.get_raw()})"
                    self._notify()
                name_e.connect("changed", _sync)
                header.append(name_e)
                func_form = params_ed
            else:
                entry = Gtk.Entry(text=node.header, hexpand=True)
                entry.set_tooltip_text(t("widgets/js_editor_widget.py:394:40"))
                entry.connect("changed", lambda w: self._on_header_edited(node, w))
                header.append(entry)
        elif node.kind == "catch":
            header.append(mot_cle(t("widgets/js_editor_widget.py:398:43")))
            err_e = Gtk.Entry(text=node.header, width_chars=10, placeholder_text="e")
            colorier_element(err_e, "variable")
            err_e.set_tooltip_text(t("widgets/js_editor_widget.py:400:36"))
            err_e.connect("changed", lambda w: self._on_header_edited(node, w))
            header.append(err_e)
        elif node.kind in ("try", "finally"):
            header.append(mot_cle(t("widgets/js_editor_widget.py:404:43") if node.kind == "try" else "FINALEMENT"))
        elif node.kind == "class":
            header.append(colorier_element(Gtk.Label(label="class"), "keyword"))
            name_e = Gtk.Entry(text=node.nested.name, hexpand=True)
            colorier_element(name_e, "type")
            name_e.set_tooltip_text(t("widgets/js_editor_widget.py:408:37"))
            name_e.connect("changed", lambda w, n=node: self._on_nested_name_edited(n, w))
            header.append(name_e)
            header.append(colorier_element(Gtk.Label(label="extends"), "keyword"))
            bases_e = Gtk.Entry(text=node.nested.bases, hexpand=True,
                                 placeholder_text=t("widgets/js_editor_widget.py:413:51"))
            colorier_element(bases_e, "type")
            bases_e.connect("changed", lambda w, n=node: self._on_nested_bases_edited(n, w))
            header.append(bases_e)

        up_btn = Gtk.Button(icon_name="go-up-symbolic")
        up_btn.set_tooltip_text(t("widgets/js_editor_widget.py:418:33"))
        up_btn.add_css_class("flat")
        up_btn.connect("clicked", lambda w: self._move(index, -1))
        down_btn = Gtk.Button(icon_name="go-down-symbolic")
        down_btn.set_tooltip_text(t("widgets/js_editor_widget.py:422:35"))
        down_btn.add_css_class("flat")
        down_btn.connect("clicked", lambda w: self._move(index, 1))
        del_btn = Gtk.Button(icon_name="user-trash-symbolic")
        del_btn.set_tooltip_text(t("widgets/js_editor_widget.py:426:34"))
        del_btn.add_css_class("flat")
        del_btn.connect("clicked", lambda w: self._delete(index))
        header.append(up_btn)
        header.append(down_btn)
        header.append(del_btn)

        wrapper.append(header)
        ranger_actions_sous(wrapper, header)   # boutons sous l'élément (pas au coin droit)
        if func_form is not None:
            func_form.set_margin_start(24)
            wrapper.append(func_form)

        if node.kind == "class":
            # Classe imbriquée : ses MEMBRES (champs/méthodes), pas une
            # liste de JsNode — même widget que js_class_widget.py pour
            # une classe de haut niveau, jamais un second composant
            # dupliqué (§22). Import différé pour éviter la dépendance
            # circulaire (js_class_widget importe JsEditorLevel d'ici).
            from .js_class_widget import JsClassMemberLevel
            member_level = JsClassMemberLevel(node.nested.members, self._notify)
            member_level.set_margin_start(16)
            wrapper.append(member_level)
        elif node.kind != "leaf":
            body_level = JsEditorLevel(
                node.children, self._notify, self.depth + 1,
                var_entries=self.var_entries, var_syntax=self.var_syntax,
                ai_engine=self.ai_engine, log=self.log, root_nodes=self.root_nodes,
                top_params=self.top_params, request_dependency=self.request_dependency)
            wrapper.append(body_level)

            if node.kind == "if":
                if "else" in node.branches:
                    else_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                    else_header.append(mot_cle(t("widgets/js_editor_widget.py:459:56"), xalign=0, hexpand=True))
                    rm = Gtk.Button(icon_name="user-trash-symbolic")
                    rm.set_tooltip_text(t("widgets/js_editor_widget.py:tip_rm_else"))
                    rm.add_css_class("flat")
                    rm.connect("clicked", lambda w, n=node: self._remove_else(n))
                    else_header.append(rm)
                    wrapper.append(else_header)
                    else_level = JsEditorLevel(
                        node.branches["else"], self._notify, self.depth + 1,
                        var_entries=self.var_entries, var_syntax=self.var_syntax,
                        ai_engine=self.ai_engine, log=self.log, root_nodes=self.root_nodes,
                        top_params=self.top_params, request_dependency=self.request_dependency)
                    node.branches["else"] = else_level.nodes
                    wrapper.append(else_level)
                else:
                    wrapper.append(build_branch_button([
                        (t("widgets/js_editor_widget.py:g:485:25"), lambda n=node: self._add_else(n, True)),
                        (t("widgets/js_editor_widget.py:g:486:25"), lambda n=node: self._add_else(n))]))

        return wrapper

    def _add_else(self, node, elif_: bool = False):
        node.branches["else"] = [js_ir.new_if() if elif_ else js_ir.new_leaf()]
        self._notify_and_rebuild()

    def _remove_else(self, node):
        node.branches.pop("else", None)
        self._notify_and_rebuild()

    def _on_leaf_edited(self, node, widget):
        node.text = with_terminator(widget.get_text())
        self._notify()

    def _on_header_edited(self, node, widget):
        node.header = widget.get_text()
        self._notify()

    def _on_for_parts_edited(self, node, init_e, cond_e, incr_e):
        node.header = _for_header_join(init_e.get_text(), cond_e.get_text(), incr_e.get_text())
        self._notify()

    def _on_forx_edited(self, node, var_e, iter_e):
        node.header = _forx_join(node, var_e.get_text(), iter_e.get_text())
        self._notify()

    def _on_async_toggled(self, node, widget):
        node.is_async = widget.get_active()
        self._notify()

    def _on_nested_name_edited(self, node, widget):
        node.nested.name = widget.get_text().strip() or "MaClasse"
        self._notify()

    def _on_nested_bases_edited(self, node, widget):
        node.nested.bases = widget.get_text()
        self._notify()

    def _add_button(self, at_index: int, compact: bool = False) -> Gtk.Widget:
        """`at_index` = position exacte d'insertion dans self.nodes
        (réplique JS du correctif « ajout bloqué hors fin de fichier », voir
        logic_editor_widget.py::_add_button). `compact=True` entre deux
        nœuds existants (icône seule) ; `compact=False` en fin de niveau
        (libellé complet historique)."""
        if compact:
            btn = Gtk.MenuButton(icon_name="list-add-symbolic")
            btn.set_tooltip_text(t("widgets/js_editor_widget.py:523:34"))
            btn.add_css_class("flat")
            btn.add_css_class("logic-insert-here")
        else:
            btn = Gtk.MenuButton()
            btn.set_icon_name("list-add-symbolic")
            btn.set_tooltip_text(t("widgets/js_editor_widget.py:529:34"))
            btn.add_css_class("flat")
        # §correctif clic-mort (voir logic_editor_widget.py::_add_button) :
        # sans halign, ce bouton s'étire sur toute la largeur du
        # ScrolledWindow parent et sa zone cliquable déborde sous la
        # scrollbar overlay invisible à droite.
        btn.set_halign(Gtk.Align.START)
        popover = Gtk.Popover()
        borner_popover(popover)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for kind, text in _INSERTABLE:
            text = t_const(text, "widgets/js_editor_widget.py")
            b = Gtk.Button(label=text)
            b.add_css_class("flat")
            b.connect("clicked", lambda w, k=kind, p=popover, idx=at_index: self._insert(k, p, idx))
            box.append(b)
        if self.request_dependency:
            # §unification JS : même position dans le même menu que côté
            # Python (logic_editor_widget.py::_add_button) — seule
            # différence, le texte de l'appel provient d'un formulaire
            # (l'explorateur de dépendances) au lieu d'être tapé à la main.
            b = Gtk.Button( icon_name="view-grid-symbolic")
            b.set_tooltip_text(t("widgets/js_editor_widget.py:549:32"))
            b.add_css_class("flat")
            b.connect("clicked", lambda w, p=popover, idx=at_index: self._insert_dependency(p, idx))
            box.append(b)
        if self.var_entries is not None:
            # §fusion variables/instruction : même principe que
            # logic_editor_widget.py — plus de panneau séparé.
            # §détection auto (§2.1, réplique JS) : scan RÉEL de l'arbre,
            # positionnel — jusqu'au nœud précis à `at_index` (variables
            # visibles juste avant le point d'insertion cliqué), ou jusqu'au
            # bout du niveau si en fin de liste. Recalculé à chaque
            # ouverture du popover.
            target = self.nodes[at_index] if at_index < len(self.nodes) else self.nodes
            declared = js_ir.collect_declared_variables(
                self.root_nodes, up_to_node=target, top_params=self.top_params)
            box.append(var_panel.build_inline_var_section(
                self.var_entries, self.var_syntax,
                on_insert=lambda code, p=popover, idx=at_index: self._insert_var(code, p, idx),
                declared_vars=declared,
                on_insert_ref=lambda name, p=popover, idx=at_index: self._insert_var(name, p, idx),
                request_dependency=self.request_dependency))
        # §correctif « menu Ajouter mal défini » (19/09/2026, réplique du
        # correctif déjà fait côté Python — logic_editor_widget.py::
        # _add_button) : sans borne de hauteur, ce popover (types
        # d'instruction + dépendance + variables) pouvait dépasser la
        # hauteur de la fenêtre en plein écran et ne plus pouvoir être
        # placé du tout — le bouton semblait alors mort, alors que le menu
        # « ＋ Ajouter une branche » (court, jamais concerné) s'ouvrait
        # normalement. Hauteur bornée + défilement, comme côté Python.
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_propagate_natural_width(True)
        scroller.set_propagate_natural_height(True)
        scroller.set_min_content_width(240)
        scroller.set_min_content_height(120)
        scroller.set_max_content_height(480)
        scroller.set_child(box)
        popover.set_child(scroller)
        btn.set_popover(popover)
        return btn

    def _insert(self, kind: str, popover, at_index: int | None = None):
        idx = len(self.nodes) if at_index is None else at_index
        node = _FACTORY[kind]() if kind in _FACTORY else js_ir.new_leaf()
        self.nodes[idx:idx] = node if isinstance(node, list) else [node]  # try = [try, catch]
        popover.popdown()
        self._notify_and_rebuild()

    def _insert_var(self, code: str, popover, at_index: int | None = None):
        idx = len(self.nodes) if at_index is None else at_index
        self.nodes.insert(idx, js_ir.new_leaf(code))
        popover.popdown()
        self._notify_and_rebuild()

    def _insert_dependency(self, popover, at_index: int | None = None):
        # §unification JS, miroir exact de
        # logic_editor_widget.LogicEditorLevel._insert_dependency : idx est
        # la position cliquée par l'utilisateur, insertion dans self.nodes
        # (LA liste de nœuds de CE niveau précis), jamais en fin de fichier.
        idx = len(self.nodes) if at_index is None else at_index
        popover.popdown()

        def _apply(code: str) -> None:
            self.nodes.insert(idx, js_ir.new_leaf(code))
            self.nodes[idx].meta["dependency"] = True
        self.request_dependency(_apply, self._notify_and_rebuild)

    def _replace_dependency(self, node) -> None:
        """Bouton « 🔁 » d'une feuille déjà issue de l'explorateur :
        rouvre le même formulaire et REMPLACE le contenu de CE nœud (même
        position dans l'arbre, mêmes ▲▼/🗑 autour) — jamais un nouveau
        nœud ajouté à côté. Miroir de logic_editor_widget.py."""
        def _apply(code: str) -> None:
            node.text = code
            node.meta["dependency"] = True
        self.request_dependency(_apply, self._notify_and_rebuild)

    def _delete(self, index: int):
        from .nocode.tree_ops import delete_node
        delete_node(self.nodes, index, on_restore=self._notify_and_rebuild)  # « Annuler » possible
        self._notify_and_rebuild()

    def _move(self, index: int, direction: int):
        from .nocode.tree_ops import move_node
        move_node(self.nodes, index, direction)
        self._notify_and_rebuild()


class JsEditorWidget(Gtk.Box):
    """Widget racine à instancier dans un dialogue : arbre défilable, sans
    aperçu de code régénéré (non nécessaire pour ce bouton d'éditeur
    no-code). Les variables déclarées ne sont plus un panneau séparé :
    elles sont fusionnées dans le même formulaire « ➕ Ajouter » que celui
    utilisé pour insérer Si/Pour/Tant que/Instruction simple/etc., à
    chaque niveau de l'arbre (racine et imbriqués)."""

    def __init__(self, nodes: list, ai_engine=None, log=None, params_raw: str = "",
                 on_open_dependency=None, header_widget=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.nodes = nodes
        self._var_entries: list[dict] = []
        self.pending_imports: list = []
        self._on_open_dependency = on_open_dependency
        # §détection auto (§2.1, réplique JS) : noms de paramètres de LA
        # fonction éditée, extraits une seule fois ici (js_ir reste
        # générique/sans dépendance à JsFunctionSchema, §22).
        self._top_params = js_ir.param_names_from_raw(params_raw)

        # §unification JS, miroir de LogicEditorWidget : bandeau d'imports
        # toujours visible — purement informatif côté JS pour l'instant
        # (aucune écriture automatique en tête de fichier .js, contrairement
        # à ensure_imports_in_file côté Python : la syntaxe d'import JS
        # dépend du système de modules du projet — CommonJS/ESM — non
        # détecté ici, donc jamais devinée).
        self._imports_banner = Gtk.Label(xalign=0, wrap=True, visible=False,
                                          css_classes=["dim-label"])
        self.append(self._imports_banner)

        # §correctif « éditeur de blocs divisé en deux » (25/09/2026) :
        # `header_widget` (signature/décorateurs/nom/paramètres, construit
        # par l'appelant) n'est plus posé à côté dans une zone statique
        # séparée qui écrase le corps — il est inséré EN TÊTE de CETTE
        # unique zone défilable, avec root_level : une seule interface,
        # un seul défilement, aucune division visuelle.
        scroller = Gtk.ScrolledWindow(vexpand=True)
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        if header_widget is not None:
            inner.append(header_widget)
        self.root_level = JsEditorLevel(
            self.nodes, None, var_entries=self._var_entries, var_syntax="js",
            ai_engine=ai_engine, log=log, top_params=self._top_params,
            request_dependency=self._request_dependency if on_open_dependency else None)
        inner.append(self.root_level)
        scroller.set_child(inner)
        self.append(scroller)

    def get_nodes(self) -> list:
        return self.nodes

    def _request_dependency(self, apply_code, after_insert) -> None:
        """Miroir de LogicEditorWidget._request_dependency : ouvre le
        formulaire, laisse `apply_code(code)` décider de l'effet (nouvelle
        feuille ou remplacement en place), mémorise les imports requis."""
        def _receive(code: str, imports: list) -> None:
            apply_code(code)
            self.add_pending_imports(imports)
            after_insert()
        self._on_open_dependency(_receive)

    def add_pending_imports(self, module_roots: list) -> None:
        for root in module_roots or []:
            if root and root not in self.pending_imports:
                self.pending_imports.append(root)
        self._refresh_imports_banner()

    def _refresh_imports_banner(self) -> None:
        if not self.pending_imports:
            self._imports_banner.set_visible(False)
            self._imports_banner.set_label("")
            return
        lines = "\n".join(
            (e.get("module") if isinstance(e, dict) else str(e)) for e in self.pending_imports)
        self._imports_banner.set_label(
            t("widgets/js_editor_widget.py:g:723:12") + lines)
        self._imports_banner.set_visible(True)
