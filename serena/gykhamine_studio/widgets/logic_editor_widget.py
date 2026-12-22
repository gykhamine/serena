"""Éditeur visuel de logique imbriquée — Serena
=================================================================
Widget GTK4/Adwaita réutilisable par TOUS les éditeurs no-code de l'app
(actuellement DjangoViewsBuilderDialog pour le corps des vues,
DjangoAdminBuilderDialog pour ready() et les méthodes personnalisées de
ModelAdmin) pour éditer un arbre logic_ir.LogicNode : ajout, suppression,
réordonnancement et édition de conditions (si / sinon si / sinon), de
boucles (pour / tant que, avec leur sinon), d'exceptions (essayer / sauf /
sinon / finalement) et de branchements par motif (selon / cas) — le tout
imbriqué les uns dans les autres à profondeur illimitée, exactement comme
le permettrait du code Python écrit à la main. Les instructions simples
(feuilles) se saisissent directement en code, validé par `ast` à chaque
frappe — sauf celles issues de l'explorateur de dépendances (bouton
« 🧩 Appel d'une dépendance » du menu ➕, ou « 🔁 » pour en remplacer une
existante), dont le texte est entièrement produit par un formulaire :
aucune frappe de code Python n'est requise pour les insérer ni pour les
modifier ensuite.

Toute la logique de manipulation d'arbre (parsing, reconstruction,
régénération de source) vit dans logic_ir.py — ce widget n'est qu'une vue
GTK récursive dessus.
"""
from __future__ import annotations
from ..erreurs import journaliser_erreur
from ..popover_borne import borner_popover
import ast
from ..i18n import t, tf, t_const
from .nocode.node_row import ranger_actions_sous, empiler
from .nocode.ligne_adaptative import LigneAdaptative

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk

from .. import logic_ir
from ..graph_compiler import render_import_spec
from . import var_panel, expression_builder
from .nocode.syntax_entry import NoCodeSyntaxEntry
from ..ui_icons import EMOJI_ICON_MAP
from .nocode.syntax_palette import colorier_element, mot_cle, bloc_mot_cle

_KIND_ICON = {"if": "🔀", "for": "🔁", "while": "🔁", "try": "🧯", "match": "🎯",
              "leaf": "▫️", "def": "⚡", "class": "🏛", "with": "📂"}

_INSERTABLE = [
    ("if", "Si / Sinon si / Sinon"),
    ("for", "Boucle Pour"),
    ("while", "Boucle Tant que"),
    ("try", "Essayer / Sauf / Finalement"),
    ("match", "Selon / Cas"),
    # §correctif « construction paresseuse » : définir une fonction ou une
    # classe est une option de plus du même menu ➕, à n'importe quel
    # niveau de l'arbre — jamais un bouton/dialogue séparé. Le nœud créé
    # (kind="def"/"class") s'édite ensuite exactement comme "Si"/"Pour" :
    # sous-formulaire, corps imbriqué, insertion récursive.
    ("def", t("ui3.089")),
    ("async_def", t("ui3.090")),
    ("class", t("ui3.091")),
    ("with", "Avec contexte (with open(...) as f)"),
    ("async_with", "Avec contexte asynchrone (async with)"),
    # §2 : une option par type d'instruction simple reconnu (formulaire
    # dédié dès l'insertion, voir _LEAF_LABELS/_build_leaf_form) — le
    # dernier « Instruction Python simple » générique reste l'échappatoire
    # pour tout le reste (appel de fonction, with, etc.).
    ("assign", "Affecter (nom = valeur)"),
    ("ann_assign", "Affecter avec annotation (nom: type = valeur)"),
    ("aug_assign", "Affecter en combinant (+=, -=, ...)"),
    ("return", "Retourner (return)"),
    ("raise", "Lever une exception (raise)"),
    ("assert", t("ui3.092")),
    ("delete", "Supprimer (del)"),
    ("global", "Rendre une variable globale"),
    ("nonlocal", "Rendre une variable non locale"),
    ("yield", "Produire une valeur (yield)"),
    ("yield_from", t("ui3.093")),
    ("break_stmt", "Sortir de la boucle (break)"),
    ("continue_stmt", t("ui3.094")),
    ("pass_stmt", "Ne rien faire (pass)"),
    ("leaf", "Instruction Python simple (appel, autre...)"),
]

_FACTORY = {
    "if": logic_ir.new_if, "for": logic_ir.new_for, "while": logic_ir.new_while,
    "try": logic_ir.new_try, "match": logic_ir.new_match,
    "def": logic_ir.new_def, "async_def": logic_ir.new_async_def,
    "class": logic_ir.new_nested_class,
    "with": logic_ir.new_with, "async_with": logic_ir.new_async_with,
    # §instructions simples §2/3 : une entrée de fabrique par type, pour
    # que le menu « ➕ » insère directement le bon type d'instruction
    # avec son formulaire structurel dédié (voir _LEAF_LABELS/
    # _build_leaf_form plus bas) — le nœud résultant reste un
    # LogicNode.kind == "leaf" ordinaire, comme new_leaf("pass").
    "assign": logic_ir.new_assign, "ann_assign": logic_ir.new_ann_assign,
    "aug_assign": logic_ir.new_aug_assign, "return": logic_ir.new_return,
    "raise": logic_ir.new_raise, "assert": logic_ir.new_assert,
    "delete": logic_ir.new_delete, "global": logic_ir.new_global,
    "nonlocal": logic_ir.new_nonlocal, "yield": logic_ir.new_yield,
    "yield_from": logic_ir.new_yield_from, "break_stmt": logic_ir.new_break,
    "continue_stmt": logic_ir.new_continue, "pass_stmt": logic_ir.new_pass_stmt,
}

# §2 : libellé de formulaire par type d'instruction simple — voir
# logic_ir.leaf_statement_kind/get_leaf_fields/set_leaf_fields. Une
# feuille dont le type n'est pas dans ce dict (appel de fonction,
# cible d'affectation multiple, etc. — kind "expr" générique ou tout
# autre cas non couvert) retombe sur un NoCodeExpressionField :
# aucun champ de code brut ne reste visible dans l'éditeur no-code.
_LEAF_LABELS = {
    "assign": "Affecter",
    "ann_assign": t("ui3.085"),
    "aug_assign": t("ui3.086"),
    "return": "Retourner",
    "raise": "Lever",
    "assert": t("ui3.087"),
    "delete": "Supprimer",
    "global": "Rendre globale",
    "nonlocal": "Rendre non locale",
    "yield": "Produire (yield)",
    "yield_from": "Produire depuis",
    "break": "Sortir de la boucle",
    "continue": t("ui3.088"),
    "pass": "Ne rien faire",
}


def _for_target_text(node) -> str:
    s = node.summary
    if s.startswith("POUR ") and " DANS " in s:
        return s[len("POUR "):s.index(" DANS ")]
    return "item"


def _for_iter_text(node) -> str:
    s = node.summary
    if " DANS " in s:
        return s[s.index(" DANS ") + len(" DANS "):]
    return "items"


class LogicEditorLevel(Gtk.Box):
    """Un niveau (une liste de LogicNode frères) de l'arbre — récursif :
    chaque enfant direct et chaque branche (elif/else/except/finally/case)
    affiché instancie son propre LogicEditorLevel sur sa propre liste."""

    def __init__(self, nodes: list, on_change=None, depth: int = 0, request_dependency=None,
                 var_entries: list | None = None, var_syntax: str = "python",
                 root_nodes: list | None = None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.nodes = nodes
        # §détection auto des variables (prompt_iteration_expressions_variables
        # §2.1) : référence à la liste RACINE de l'arbre entier (même objet
        # que LogicEditorWidget.nodes, jamais une copie), transmise à tous
        # les niveaux (racine et imbriqués) — permet à
        # logic_ir.collect_declared_variables de scanner depuis la racine
        # jusqu'à self.nodes (identité de liste) pour calculer, à CE niveau
        # précis, les variables globales/locales visibles avant d'y insérer
        # une instruction de plus. None si le langage de cet éditeur n'a pas
        # encore de collect_declared_variables (C/JS/Bash — itérations
        # suivantes) : var_panel retombe alors sur l'ancien comportement.
        self.root_nodes = root_nodes if root_nodes is not None else nodes
        self.on_change = on_change or (lambda: None)
        self.depth = depth
        # §alignement bloc/no-code : même callback transmis à TOUS les
        # niveaux (racine, corps d'un si/pour/tant que, branches
        # elif/except/case) — l'insertion d'un appel de dépendance suit
        # donc exactement le même découpage que « Si », « Boucle Pour »,
        # etc. : elle atterrit dans LA liste de nœuds du niveau où
        # l'utilisateur a cliqué « ➕ », pas systématiquement en fin de
        # fonction/méthode.
        self.request_dependency = request_dependency
        # §fusion variables/instruction : même liste ``var_entries``
        # transmise à TOUS les niveaux (racine et imbriqués) — gérer ou
        # insérer une variable depuis le popover « ➕ Ajouter » d'un
        # niveau profond fonctionne exactement comme au niveau racine,
        # et la variable insérée atterrit dans LA liste de nœuds du
        # niveau où le popover a été ouvert.
        self.var_entries = var_entries
        self.var_syntax = var_syntax
        self.set_margin_start(16 if depth else 0)
        self._rebuild()

    def _notify(self):
        self.on_change()

    def _notify_and_rebuild(self):
        self._rebuild()
        self._notify()

    def _rebuild(self):
        # §unification « moteur partagé » (voir widgets/nocode/tree_ops.py) :
        # cet algorithme (un point d'insertion avant le tout premier nœud,
        # puis un point collé à la fin de chaque ligne déjà tracée) est
        # désormais le même pour Python/JS/C — plus de copier-coller à
        # trois endroits.
        from .nocode.tree_ops import rebuild_tree_level
        rebuild_tree_level(self)

    # -- construction d'une ligne pour un LogicNode --------------------------
    def _row_for(self, node, index: int, controls: bool = True) -> Gtk.Widget:
        wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        wrapper.add_css_class("logic-node-box")
        if node.kind != "leaf":
            bloc_mot_cle(wrapper)

        header = LigneAdaptative(spacing=6)   # une ligne si la place suffit, sinon en colonne : type, champs, contenu
        _kind_glyph = _KIND_ICON.get(node.kind, "▫️").replace("\ufe0f", "")
        _kind_icon_name = EMOJI_ICON_MAP.get(_kind_glyph)
        header.append(
            Gtk.Image.new_from_icon_name(_kind_icon_name) if _kind_icon_name
            else Gtk.Label(label=_KIND_ICON.get(node.kind, "▫️"))
        )

        if node.kind == "leaf":
            leaf_kind = logic_ir.leaf_statement_kind(node)
            if node.meta.get("dependency"):
                # §alignement bloc/no-code : cette feuille a été produite
                # par le formulaire de l'explorateur de dépendances, pas
                # tapée à la main — reste éditée par ce même formulaire
                # (bouton 🔁 ci-dessous), jamais par le formulaire par
                # type ajouté juste en dessous : les deux mécanismes ne
                # se disputent jamais la même feuille.
                entry = expression_builder.NoCodeExpressionField(
                    text=node.summary, language="python", hexpand=True,
                    get_declared_vars=lambda n=node: logic_ir.collect_declared_variables(
                        self.root_nodes, up_to_node=n))
                entry.connect("changed", lambda w: self._on_leaf_edited(node, w))
                header.append(entry)
                if self.request_dependency:
                    redo_btn = Gtk.Button(icon_name="view-refresh-symbolic")
                    redo_btn.set_tooltip_text(
                        t("widgets/logic_editor_widget.py:219:24"))
                    redo_btn.add_css_class("flat")
                    redo_btn.connect("clicked", lambda w, n=node: self._replace_dependency(n))
                    header.append(redo_btn)
            elif leaf_kind in _LEAF_LABELS:
                # §2 « instructions simples (feuilles) » — un formulaire
                # PAR TYPE d'instruction (voir logic_ir.get_leaf_fields/
                # set_leaf_fields), plus aucune frappe de code brut pour
                # ces types reconnus.
                self._build_leaf_form(node, header, leaf_kind)
            else:
                # Repli texte libre — appel de fonction, cible
                # d'affectation multiple, ou tout autre cas non couvert
                # par le formulaire ci-dessus (§docstring de module).
                entry = expression_builder.NoCodeExpressionField(
                    text=node.summary, language="python", hexpand=True,
                    get_declared_vars=lambda n=node: logic_ir.collect_declared_variables(
                        self.root_nodes, up_to_node=n))
                entry.connect("changed", lambda w: self._on_leaf_edited(node, w))
                header.append(entry)
        elif node.kind in ("if", "while"):
            prefix = "SI" if node.kind == "if" else "TANT QUE"
            header.append(mot_cle(t_const(prefix, "widgets/logic_editor_widget.py")))   # SI / TANT QUE suivent la langue
            current = node.summary.split(" ", 1)[1] if " " in node.summary else ""
            entry = expression_builder.NoCodeExpressionField(
                text=current, language="python", hexpand=True,
                get_declared_vars=lambda n=node: logic_ir.collect_declared_variables(
                    self.root_nodes, up_to_node=n))
            entry.connect("changed", lambda w: self._on_expr_edited(node, w))
            header.append(entry)
        elif node.kind == "for":
            header.append(mot_cle(t("widgets/logic_editor_widget.py:109:43")))
            target_e = Gtk.Entry(text=_for_target_text(node), width_chars=8)
            colorier_element(target_e, "variable")
            header.append(target_e)
            header.append(mot_cle(t("widgets/logic_editor_widget.py:112:43")))
            iter_e = expression_builder.NoCodeExpressionField(
                text=_for_iter_text(node), language="python", hexpand=True,
                get_declared_vars=lambda n=node: logic_ir.collect_declared_variables(
                    self.root_nodes, up_to_node=n),
                tooltip=t("widgets/logic_editor_widget.py:259:25"))
            header.append(iter_e)
            target_e.connect("changed", lambda w: self._on_for_edited(node, target_e, iter_e))
            iter_e.connect("changed", lambda w: self._on_for_edited(node, target_e, iter_e))
        elif node.kind == "match":
            header.append(mot_cle(t("widgets/logic_editor_widget.py:118:43")))
            current = node.summary.split(" ", 1)[1] if " " in node.summary else ""
            entry = expression_builder.NoCodeExpressionField(
                text=current, language="python", hexpand=True,
                get_declared_vars=lambda n=node: logic_ir.collect_declared_variables(
                    self.root_nodes, up_to_node=n))
            entry.connect("changed", lambda w: self._on_expr_edited(node, w))
            header.append(entry)
        elif node.kind == "def":
            is_async = isinstance(node.ast_node, ast.AsyncFunctionDef)
            header.append(mot_cle(t("widgets/logic_editor_widget.py:274:43") if is_async else "def"))
            name_e = Gtk.Entry(text=node.ast_node.name, width_chars=14)
            colorier_element(name_e, "function")
            name_e.set_tooltip_text(t("widgets/logic_editor_widget.py:276:37"))
            name_e.connect("changed", lambda w: self._on_def_name_edited(node, w))
            header.append(name_e)
            header.append(Gtk.Label(label="→"))
            ret_e = expression_builder.NoCodeExpressionField(
                text=logic_ir.return_annotation_text(node), language="python", hexpand=True,
                placeholder_text=t("widgets/logic_editor_widget.py:282:34"),
                get_declared_vars=lambda n=node: logic_ir.collect_declared_variables(
                    self.root_nodes, up_to_node=n))
            ret_e.set_tooltip_text(t("widgets/logic_editor_widget.py:285:36"))
            ret_e.connect("changed", lambda w: self._on_return_annotation_edited(node, w))
            header.append(ret_e)
        elif node.kind == "class":
            header.append(colorier_element(Gtk.Label(label="class"), "keyword"))
            name_e = Gtk.Entry(text=node.ast_node.name, width_chars=12, hexpand=True)
            colorier_element(name_e, "type")
            name_e.set_tooltip_text(t("widgets/logic_editor_widget.py:291:37"))
            name_e.connect("changed", lambda w: self._on_class_name_edited(node, w))
            header.append(name_e)
            # §1 « héritage de classe » : plus de champ texte libre
            # combiné — voir _build_bases_form (formulaire structurel
            # nom + arguments, ajouté sous l'en-tête comme _build_def_form
            # pour les paramètres d'une fonction).
        elif node.kind == "with":
            header.append(mot_cle(t("widgets/logic_editor_widget.py:299:43") if isinstance(node.ast_node, ast.AsyncWith) else t("widgets/logic_editor_widget.py:g:304:134")))
            ctx_text, var_text = logic_ir.get_with_item(node)
            ctx_e = expression_builder.NoCodeExpressionField(
                text=ctx_text, language="python", hexpand=True,
                placeholder_text=t("widgets/logic_editor_widget.py:303:34"),
                get_declared_vars=lambda n=node: logic_ir.collect_declared_variables(
                    self.root_nodes, up_to_node=n))
            var_e = Gtk.Entry(text=var_text, width_chars=8, placeholder_text=t("widgets/logic_editor_widget.py:306:78"))
            colorier_element(var_e, "variable")
            var_e.set_tooltip_text(t("widgets/logic_editor_widget.py:307:36"))
            header.append(ctx_e)
            header.append(mot_cle(t("widgets/logic_editor_widget.py:309:43")))
            header.append(var_e)
            for part_e in (ctx_e, var_e):
                part_e.connect("changed", lambda w, n=node, c=ctx_e, v=var_e: self._on_with_edited(n, c, v))
        else:  # try
            header.append(mot_cle(t("widgets/logic_editor_widget.py:124:43")))

        if node.kind in ("def", "class"):
            # §1 « décorateurs » : formulaire structurel (une ligne par
            # décorateur : nom + arguments, ⬆⬇✕ + bouton d'ajout — même
            # esprit que _build_def_form pour les paramètres), reconstruit
            # à chaque ouverture du popover pour refléter le nombre de
            # décorateurs à jour (ajout/suppression → rebuild du niveau
            # entier, donc du popover aussi, comme pour les paramètres).
            deco_btn = Gtk.MenuButton(icon_name="bookmark-new-symbolic", tooltip_text=t("widgets/logic_editor_widget.py:323:87"))
            deco_btn.add_css_class("flat")
            deco_pop = Gtk.Popover()
            borner_popover(deco_pop)   # ne dépasse jamais la fenêtre
            deco_pop.set_child(self._build_decorators_form(node))
            deco_btn.set_popover(deco_pop)
            header.append(deco_btn)

        if controls:
            up_btn = Gtk.Button(icon_name="go-up-symbolic")
            up_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:128:37"))
            up_btn.add_css_class("flat")
            up_btn.connect("clicked", lambda w: self._move(index, -1))
            down_btn = Gtk.Button(icon_name="go-down-symbolic")
            down_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:132:39"))
            down_btn.add_css_class("flat")
            down_btn.connect("clicked", lambda w: self._move(index, 1))
            del_btn = Gtk.Button(icon_name="user-trash-symbolic")
            del_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:136:38"))
            del_btn.add_css_class("flat")
            del_btn.connect("clicked", lambda w: self._delete(index))
            header.append(up_btn)
            header.append(down_btn)
            header.append(del_btn)

        wrapper.append(header)
        ranger_actions_sous(wrapper, header)   # boutons sous l'élément (pas au coin droit)

        if node.kind == "def":
            wrapper.append(self._build_def_form(node))
        if node.kind == "class":
            wrapper.append(self._build_bases_form(node))

        if node.kind != "leaf":
            body_level = LogicEditorLevel(
                node.children, self._notify, self.depth + 1, self.request_dependency,
                var_entries=self.var_entries, var_syntax=self.var_syntax,
                root_nodes=self.root_nodes)
            wrapper.append(body_level)

            for key, blist in list(node.branches.items()):
                if key == "elif":
                    sub = blist[0]
                    wrapper.append(mot_cle(t("widgets/logic_editor_widget.py:152:52"), xalign=0))
                    wrapper.append(self._row_for(sub, -1, controls=False))
                    rm = Gtk.Button(icon_name="user-trash-symbolic")
                    rm.set_tooltip_text(t("widgets/logic_editor_widget.py:154:43"))
                    rm.add_css_class("flat")
                    rm.set_halign(Gtk.Align.START)
                    rm.connect("clicked", lambda w, n=node: self._remove_branch(n, "elif"))
                    wrapper.append(rm)
                    continue
                header_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                if key.startswith("handler_"):
                    # §1 « type d'exception » : plus un libellé figé
                    # ("except Exception") — un vrai champ, voir
                    # logic_ir.set_handler_type (seule source de vérité
                    # pour la régénération, le libellé de branche n'est
                    # que le reflet affiché).
                    idx = int(key.split("::", 1)[0].split("_", 1)[1])
                    h = node.ast_node.handlers[idx]
                    header_row.append(mot_cle("except"))
                    type_e = expression_builder.NoCodeExpressionField(
                        text=logic_ir.unparse_expr(h.type), language="python", hexpand=True,
                        placeholder_text=t("widgets/logic_editor_widget.py:384:42"),
                        tooltip=t("widgets/logic_editor_widget.py:385:33"))
                    type_e.connect("changed", lambda w, n=node, i=idx:
                                    self._on_handler_type_edited(n, i, w))
                    header_row.append(type_e)
                    if h.name:
                        header_row.append(Gtk.Label(label=tf("widgets/logic_editor_widget.py:390:60", h.name)))
                elif key.startswith("case_"):
                    # §1 « motif de cas » : même principe, voir
                    # logic_ir.set_case_pattern — la garde SI, s'il y en
                    # a une, reste affichée en lecture seule pour
                    # l'instant (pas encore de formulaire dédié).
                    idx = int(key.split("::", 1)[0].split("_", 1)[1])
                    case = node.ast_node.cases[idx]
                    header_row.append(mot_cle(t("widgets/logic_editor_widget.py:398:55")))
                    pat_e = expression_builder.NoCodeExpressionField(
                        text=logic_ir.unparse_expr(case.pattern), language="python", hexpand=True,
                        placeholder_text="_", tooltip=t("widgets/logic_editor_widget.py:401:55"))
                    pat_e.connect("changed", lambda w, n=node, i=idx:
                                   self._on_case_pattern_edited(n, i, w))
                    header_row.append(pat_e)
                    if case.guard:
                        header_row.append(Gtk.Label(label=tf("widgets/logic_editor_widget.py:406:60", logic_ir.unparse_expr(case.guard))))
                else:
                    label = key.upper()
                    header_row.append(Gtk.Label(label=label, xalign=0, hexpand=True))
                rm = Gtk.Button(icon_name="user-trash-symbolic")
                rm.set_tooltip_text(t("widgets/logic_editor_widget.py:163:37"))
                rm.add_css_class("flat")
                rm.connect("clicked", lambda w, n=node, k=key: self._remove_branch(n, k))
                header_row.append(rm)
                wrapper.append(empiler(header_row))
                sub_level = LogicEditorLevel(
                    blist, self._notify, self.depth + 1, self.request_dependency,
                    var_entries=self.var_entries, var_syntax=self.var_syntax,
                    root_nodes=self.root_nodes)
                node.branches[key] = sub_level.nodes  # même liste, mutée en place
                wrapper.append(sub_level)

            branch_btn = self._branch_button(node)
            if branch_btn:
                wrapper.append(branch_btn)

        return wrapper

    def _build_def_form(self, node) -> Gtk.Widget:
        """Formulaire structurel des paramètres d'un nœud 'def' — une
        ligne par paramètre (nom / genre / annotation / défaut + ⬆⬇✕),
        plus un bouton d'ajout. Passe uniquement par
        logic_ir.get_params/add_param/remove_param/move_param/
        set_param_field — jamais par une signature texte complète
        retapée à la main (§structurel, comme decorators_text/
        set_decorators pour les décorateurs)."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        box.set_margin_start(24)
        kind_labels = ["normal", "positionnel seul", "*args", t("widgets/logic_editor_widget.py:v:444:62"), "**kwargs"]
        kind_map = ["pos", "pos_only", "vararg", "kwonly", "kwarg"]
        params = logic_ir.get_params(node)

        for i, p in enumerate(params):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)

            name_e = Gtk.Entry(text=p["name"], width_chars=10)
            colorier_element(name_e, "variable")
            name_e.set_tooltip_text(t("widgets/logic_editor_widget.py:447:37"))
            name_e.connect("changed", lambda w, idx=i:
                            self._on_param_field_edited(node, idx, "name", w.get_text()))
            row.append(name_e)

            kind_combo = Gtk.DropDown.new_from_strings(kind_labels)
            kind_combo.set_selected(kind_map.index(p["kind"]))
            kind_combo.set_tooltip_text(t("widgets/logic_editor_widget.py:454:41"))
            kind_combo.connect("notify::selected", lambda w, _p, idx=i:
                                self._on_param_kind_changed(node, idx, kind_map[w.get_selected()]))
            row.append(kind_combo)

            if p["kind"] not in ("vararg", "kwarg"):
                annot_e = expression_builder.NoCodeExpressionField(
                    text=p["annotation"], language="python", width_chars=8,
                    placeholder_text="type",
                    get_declared_vars=lambda n=node: logic_ir.collect_declared_variables(
                        self.root_nodes, up_to_node=n))
                annot_e.set_tooltip_text(t("widgets/logic_editor_widget.py:465:42"))
                annot_e.connect("changed", lambda w, idx=i:
                                 self._on_param_field_edited(node, idx, "annotation", w.get_text()))
                row.append(annot_e)

            if p["kind"] in ("pos", "pos_only", "kwonly"):
                # §1 « valeur par défaut » : construite sans taper de
                # code, même widget que les conditions/itérables/valeurs
                # de variable (voir expression_builder.NoCodeExpressionField).
                default_e = expression_builder.NoCodeExpressionField(
                    text=p["default"] or "", language="python", hexpand=True,
                    placeholder_text=t("widgets/logic_editor_widget.py:476:38"))
                default_e.set_tooltip_text(t("widgets/logic_editor_widget.py:477:44"))
                default_e.connect("changed", lambda w, idx=i:
                                   self._on_param_field_edited(node, idx, "default", w.get_text()))
                row.append(default_e)

            up_btn = Gtk.Button(icon_name="go-up-symbolic")
            up_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:485:37"))
            up_btn.add_css_class("flat")
            up_btn.connect("clicked", lambda w, idx=i: self._on_param_moved(node, idx, -1))
            row.append(up_btn)
            down_btn = Gtk.Button(icon_name="go-down-symbolic")
            down_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:490:39"))
            down_btn.add_css_class("flat")
            down_btn.connect("clicked", lambda w, idx=i: self._on_param_moved(node, idx, 1))
            row.append(down_btn)
            rm_btn = Gtk.Button(icon_name="user-trash-symbolic")
            rm_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:495:37"))
            rm_btn.add_css_class("flat")
            rm_btn.connect("clicked", lambda w, idx=i: self._on_param_removed(node, idx))
            row.append(rm_btn)

            box.append(empiler(row))

        add_btn = Gtk.Button(icon_name="list-add-symbolic")
        add_btn.set_halign(Gtk.Align.START)
        add_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:503:34"))
        add_btn.add_css_class("flat")
        add_btn.connect("clicked", lambda w: self._on_param_added(node))
        box.append(add_btn)
        return box

    def _on_param_field_edited(self, node, index, field, value):
        try:
            logic_ir.set_param_field(node, index, field, value)
            self._notify()
        except logic_ir.LogicSyntaxError:
            journaliser_erreur()  # champ encore incomplet en cours de frappe — pas de rebuild

    def _on_param_kind_changed(self, node, index, kind):
        # change la disposition de la ligne (annotation/défaut visibles
        # ou non selon le genre) -> reconstruction, contrairement aux
        # simples éditions de texte ci-dessus.
        try:
            logic_ir.set_param_field(node, index, "kind", kind)
            self._notify_and_rebuild()
        except logic_ir.LogicSyntaxError:
            journaliser_erreur()

    def _on_param_added(self, node):
        logic_ir.add_param(node, None)
        self._notify_and_rebuild()

    def _on_param_removed(self, node, index):
        logic_ir.remove_param(node, index)
        self._notify_and_rebuild()

    def _on_param_moved(self, node, index, delta):
        logic_ir.move_param(node, index, delta)
        self._notify_and_rebuild()

    def _remove_branch(self, node, key):
        # §1 « handler/case perdus à la suppression » : passe désormais
        # par logic_ir.remove_handler/remove_case quand la branche
        # correspond à un handler 'try' ou un cas 'match' réel, pour
        # retirer aussi l'entrée ast et renuméroter les suivantes —
        # jamais un simple pop du dict qui laissait stmt.handlers/
        # stmt.cases désynchronisés de node.branches.
        if key.startswith("handler_"):
            logic_ir.remove_handler(node, int(key.split("::", 1)[0].split("_", 1)[1]))
        elif key.startswith("case_"):
            logic_ir.remove_case(node, int(key.split("::", 1)[0].split("_", 1)[1]))
        else:
            node.branches.pop(key, None)
        self._notify_and_rebuild()

    def _branch_button(self, node):
        """Bouton pour ajouter une branche secondaire (sinon / sinon si /
        sauf / finalement / cas) — ce qui permet de construire
        l'imbrication complète, pas seulement le corps principal du bloc."""
        options = []
        if node.kind == "if":
            if "elif" not in node.branches and "else" not in node.branches:
                options = [(t("widgets/logic_editor_widget.py:v:565:28"), lambda: self._add_elif(node)),
                           (t("widgets/logic_editor_widget.py:v:566:28"), lambda: self._add_branch(node, "else"))]
        elif node.kind in ("for", "while") and "else" not in node.branches:
            options = [(t("widgets/logic_editor_widget.py:v:568:24"), lambda: self._add_branch(node, "else"))]
        elif node.kind == "try":
            if "else" not in node.branches:
                options.append((t("widgets/logic_editor_widget.py:v:571:32"), lambda: self._add_branch(node, "else")))
            if "finally" not in node.branches:
                options.append((t("widgets/logic_editor_widget.py:v:573:32"), lambda: self._add_branch(node, "finally")))
            options.append((t("widgets/logic_editor_widget.py:v:574:28"), lambda: self._add_handler(node)))
        elif node.kind == "match":
            options = [(t("widgets/logic_editor_widget.py:v:576:24"), lambda: self._add_case(node))]

        if not options:
            return None
        btn = Gtk.MenuButton(icon_name="list-add-symbolic", tooltip_text=t("widgets/logic_editor_widget.py:204:36"))
        btn.add_css_class("flat")
        # Même correctif clic-mort que _add_button() ci-dessus.
        btn.set_halign(Gtk.Align.START)
        popover = Gtk.Popover()
        borner_popover(popover)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for text, action in options:
            b = Gtk.Button(label=text)
            b.add_css_class("flat")

            def _make(a=action, p=popover):
                def _cb(w):
                    a()
                    p.popdown()
                    self._notify_and_rebuild()
                return _cb

            b.connect("clicked", _make())
            box.append(b)
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_propagate_natural_width(True)
        scroller.set_propagate_natural_height(True)
        scroller.set_min_content_width(180)
        scroller.set_min_content_height(60)
        scroller.set_max_content_height(320)
        scroller.set_child(box)
        popover.set_child(scroller)
        btn.set_popover(popover)
        return btn

    def _add_elif(self, node):
        node.branches["elif"] = [logic_ir.new_if()]

    def _add_branch(self, node, key):
        node.branches[key] = []

    def _add_handler(self, node):
        logic_ir.add_handler(node)

    def _add_case(self, node):
        logic_ir.add_case(node)

    # -- édition en place -----------------------------------------------------
    def _on_leaf_edited(self, node, widget):
        try:
            logic_ir.set_leaf_source(node, widget.get_text())
            widget.remove_css_class("logic-node-error")
        except logic_ir.LogicSyntaxError:
            widget.add_css_class("logic-node-error")
        self._notify()

    def _on_expr_edited(self, node, widget):
        try:
            logic_ir.set_expression(node, widget.get_text())
            widget.remove_css_class("logic-node-error")
        except logic_ir.LogicSyntaxError:
            widget.add_css_class("logic-node-error")
        self._notify()

    def _on_with_edited(self, node, ctx_e, var_e):
        try:
            logic_ir.set_with_item(node, ctx_e.get_text(), var_e.get_text())
            ctx_e.remove_css_class("logic-node-error")
            var_e.remove_css_class("logic-node-error")
        except logic_ir.LogicSyntaxError:
            ctx_e.add_css_class("logic-node-error")
            var_e.add_css_class("logic-node-error")
        self._notify()

    def _on_def_name_edited(self, node, widget):
        try:
            logic_ir.set_def_name(node, widget.get_text())
            widget.remove_css_class("logic-node-error")
        except logic_ir.LogicSyntaxError:
            widget.add_css_class("logic-node-error")
        self._notify()

    def _on_return_annotation_edited(self, node, widget):
        try:
            logic_ir.set_return_annotation(node, widget.get_text())
            widget.remove_css_class("logic-node-error")
        except logic_ir.LogicSyntaxError:
            widget.add_css_class("logic-node-error")
        self._notify()

    def _on_handler_type_edited(self, node, index, widget):
        try:
            logic_ir.set_handler_type(node, index, widget.get_text())
            widget.remove_css_class("logic-node-error")
        except logic_ir.LogicSyntaxError:
            widget.add_css_class("logic-node-error")
        self._notify()

    def _on_case_pattern_edited(self, node, index, widget):
        try:
            logic_ir.set_case_pattern(node, index, widget.get_text())
            widget.remove_css_class("logic-node-error")
        except logic_ir.LogicSyntaxError:
            widget.add_css_class("logic-node-error")
        self._notify()

    def _on_class_name_edited(self, node, widget):
        try:
            logic_ir.set_class_name(node, widget.get_text())
            widget.remove_css_class("logic-node-error")
        except logic_ir.LogicSyntaxError:
            widget.add_css_class("logic-node-error")
        self._notify()

    # -- §1 décorateurs — formulaire structurel (nom + arguments) -------------
    def _build_decorators_form(self, node) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_top(6)
        box.set_margin_bottom(6)
        box.set_margin_start(6)
        box.set_margin_end(6)
        box.set_size_request(340, -1)
        decs = logic_ir.get_decorators(node)
        if not decs:
            box.append(Gtk.Label(label=t("widgets/logic_editor_widget.py:695:40"),
                                  xalign=0, css_classes=["dim-label"]))
        for i, d in enumerate(decs):
            dec_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            dec_box.add_css_class("logic-node-box")
            header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            header.append(colorier_element(Gtk.Label(label="@"), "decorator"))
            name_e = Gtk.Entry(text=d["name"], width_chars=12, hexpand=True)
            colorier_element(name_e, "decorator")
            name_e.set_tooltip_text(t("widgets/logic_editor_widget.py:703:37"))
            name_e.connect("changed", lambda w, idx=i:
                            self._on_decorator_field_edited(node, idx, "name", w.get_text()))
            header.append(name_e)
            up_btn = Gtk.Button(icon_name="go-up-symbolic")
            up_btn.add_css_class("flat")
            up_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:709:37"))
            up_btn.connect("clicked", lambda w, idx=i: self._on_decorator_moved(node, idx, -1))
            header.append(up_btn)
            down_btn = Gtk.Button(icon_name="go-down-symbolic")
            down_btn.add_css_class("flat")
            down_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:714:39"))
            down_btn.connect("clicked", lambda w, idx=i: self._on_decorator_moved(node, idx, 1))
            header.append(down_btn)
            rm_btn = Gtk.Button(icon_name="user-trash-symbolic")
            rm_btn.add_css_class("flat")
            rm_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:719:37"))
            rm_btn.connect("clicked", lambda w, idx=i: self._on_decorator_removed(node, idx))
            header.append(rm_btn)
            dec_box.append(empiler(header))

            # §1 « arguments de décorateur » : plus un champ code libre
            # (« args ») — une ligne par argument (positionnel/mot-clé),
            # même patron que _build_bases_form pour l'héritage de
            # classe. Le texte d'appel combiné reste la représentation
            # interne (voir logic_ir.parse_call_args_text/
            # call_args_items_to_text) : on ne fait que le
            # redécomposer/recombiner ici, jamais retapé à la main.
            args_wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            args_wrap.set_margin_start(18)
            items = logic_ir.parse_call_args_text(d["args"])
            kind_labels = ["positionnel", t("widgets/logic_editor_widget.py:v:739:42")]
            kind_map = ["pos", "kw"]
            for j, it in enumerate(items):
                arow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
                kind_combo = Gtk.DropDown.new_from_strings(kind_labels)
                kind_combo.set_selected(kind_map.index(it["kind"]))
                kind_combo.set_tooltip_text(t("widgets/logic_editor_widget.py:740:45"))
                kind_combo.connect("notify::selected", lambda w, _p, idx=i, jdx=j:
                                    self._on_decorator_arg_kind_changed(node, idx, jdx, kind_map[w.get_selected()]))
                arow.append(kind_combo)
                if it["kind"] == "kw":
                    kname_e = Gtk.Entry(text=it["name"], width_chars=8, placeholder_text=t("widgets/logic_editor_widget.py:g:750:89"))
                    colorier_element(kname_e, "variable")
                    kname_e.connect("changed", lambda w, idx=i, jdx=j:
                                     self._on_decorator_arg_field_edited(node, idx, jdx, "name", w.get_text()))
                    arow.append(kname_e)
                    arow.append(Gtk.Label(label="="))
                val_e = expression_builder.NoCodeExpressionField(
                    text=it["value"], language="python", hexpand=True,
                    placeholder_text=t("widgets/logic_editor_widget.py:g:757:37"))
                val_e.connect("changed", lambda w, idx=i, jdx=j:
                               self._on_decorator_arg_field_edited(node, idx, jdx, "value", w.get_text()))
                arow.append(val_e)
                rm_arg = Gtk.Button(icon_name="user-trash-symbolic")
                rm_arg.add_css_class("flat")
                rm_arg.set_tooltip_text(t("widgets/logic_editor_widget.py:758:41"))
                rm_arg.connect("clicked", lambda w, idx=i, jdx=j:
                                self._on_decorator_arg_removed(node, idx, jdx))
                arow.append(rm_arg)
                args_wrap.append(empiler(arow))
            add_arg_btn = Gtk.Button(icon_name="list-add-symbolic")
            add_arg_btn.set_halign(Gtk.Align.START)
            add_arg_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:764:42"))
            add_arg_btn.add_css_class("flat")
            add_arg_btn.connect("clicked", lambda w, idx=i: self._on_decorator_arg_added(node, idx))
            args_wrap.append(add_arg_btn)
            dec_box.append(args_wrap)

            box.append(dec_box)
        add_btn = Gtk.Button(icon_name="list-add-symbolic")
        add_btn.set_halign(Gtk.Align.START)
        add_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:772:34"))
        add_btn.add_css_class("flat")
        add_btn.connect("clicked", lambda w: self._on_decorator_added(node))
        box.append(add_btn)
        return box

    def _decorator_args_items(self, node, index):
        decs = logic_ir.get_decorators(node)
        if not (0 <= index < len(decs)):
            return []
        return logic_ir.parse_call_args_text(decs[index]["args"])

    def _set_decorator_args_items(self, node, index, items):
        logic_ir.set_decorator_field(node, index, "args", logic_ir.call_args_items_to_text(items))

    def _on_decorator_arg_field_edited(self, node, index, arg_index, field, value):
        items = self._decorator_args_items(node, index)
        if not (0 <= arg_index < len(items)):
            return
        items[arg_index][field] = value
        try:
            self._set_decorator_args_items(node, index, items)
            self._notify()
        except logic_ir.LogicSyntaxError:
            journaliser_erreur()

    def _on_decorator_arg_kind_changed(self, node, index, arg_index, kind):
        items = self._decorator_args_items(node, index)
        if not (0 <= arg_index < len(items)):
            return
        items[arg_index]["kind"] = kind
        try:
            self._set_decorator_args_items(node, index, items)
        except logic_ir.LogicSyntaxError:
            journaliser_erreur()
        self._notify_and_rebuild()

    def _on_decorator_arg_added(self, node, index):
        items = self._decorator_args_items(node, index)
        items.append({"kind": "pos", "name": "", "value": "valeur"})
        try:
            self._set_decorator_args_items(node, index, items)
        except logic_ir.LogicSyntaxError:
            journaliser_erreur()
        self._notify_and_rebuild()

    def _on_decorator_arg_removed(self, node, index, arg_index):
        items = self._decorator_args_items(node, index)
        if 0 <= arg_index < len(items):
            items.pop(arg_index)
        try:
            self._set_decorator_args_items(node, index, items)
        except logic_ir.LogicSyntaxError:
            journaliser_erreur()
        self._notify_and_rebuild()

    def _on_decorator_field_edited(self, node, index, field, value):
        try:
            logic_ir.set_decorator_field(node, index, field, value)
            self._notify()
        except logic_ir.LogicSyntaxError:
            journaliser_erreur()  # champ encore incomplet en cours de frappe

    def _on_decorator_added(self, node):
        logic_ir.add_decorator(node, None)
        self._notify_and_rebuild()

    def _on_decorator_removed(self, node, index):
        logic_ir.remove_decorator(node, index)
        self._notify_and_rebuild()

    def _on_decorator_moved(self, node, index, delta):
        logic_ir.move_decorator(node, index, delta)
        self._notify_and_rebuild()

    # -- §1 héritage de classe — formulaire structurel (nom + arguments) ------
    def _build_bases_form(self, node) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        box.set_margin_start(24)
        kind_labels = ["base", t("widgets/logic_editor_widget.py:v:856:31")]
        kind_map = ["pos", "kw"]
        bases = logic_ir.get_bases(node)
        for i, b in enumerate(bases):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            kind_combo = Gtk.DropDown.new_from_strings(kind_labels)
            kind_combo.set_selected(kind_map.index(b["kind"]))
            kind_combo.set_tooltip_text(t("widgets/logic_editor_widget.py:858:41"))
            kind_combo.connect("notify::selected", lambda w, _p, idx=i:
                                self._on_base_kind_changed(node, idx, kind_map[w.get_selected()]))
            row.append(kind_combo)
            if b["kind"] == "kw":
                name_e = Gtk.Entry(text=b["name"], width_chars=10, placeholder_text=t("widgets/logic_editor_widget.py:863:85"))
                colorier_element(name_e, "variable")
                name_e.set_tooltip_text(t("widgets/logic_editor_widget.py:864:41"))
                name_e.connect("changed", lambda w, idx=i:
                                self._on_base_field_edited(node, idx, "name", w.get_text()))
                row.append(name_e)
                row.append(Gtk.Label(label="="))
            value_e = expression_builder.NoCodeExpressionField(
                text=b["value"], language="python", hexpand=True,
                placeholder_text=t("widgets/logic_editor_widget.py:871:34"),
                get_declared_vars=lambda n=node: logic_ir.collect_declared_variables(
                    self.root_nodes, up_to_node=n))
            value_e.connect("changed", lambda w, idx=i:
                             self._on_base_field_edited(node, idx, "value", w.get_text()))
            row.append(value_e)
            up_btn = Gtk.Button(icon_name="go-up-symbolic")
            up_btn.add_css_class("flat")
            up_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:879:37"))
            up_btn.connect("clicked", lambda w, idx=i: self._on_base_moved(node, idx, -1))
            row.append(up_btn)
            down_btn = Gtk.Button(icon_name="go-down-symbolic")
            down_btn.add_css_class("flat")
            down_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:884:39"))
            down_btn.connect("clicked", lambda w, idx=i: self._on_base_moved(node, idx, 1))
            row.append(down_btn)
            rm_btn = Gtk.Button(icon_name="user-trash-symbolic")
            rm_btn.add_css_class("flat")
            rm_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:889:37"))
            rm_btn.connect("clicked", lambda w, idx=i: self._on_base_removed(node, idx))
            row.append(rm_btn)
            box.append(empiler(row))
        add_btn = Gtk.Button(icon_name="list-add-symbolic")
        add_btn.set_halign(Gtk.Align.START)
        add_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:894:34"))
        add_btn.add_css_class("flat")
        add_btn.connect("clicked", lambda w: self._on_base_added(node))
        box.append(add_btn)
        return box

    def _on_base_field_edited(self, node, index, field, value):
        try:
            logic_ir.set_base_field(node, index, field, value)
            self._notify()
        except logic_ir.LogicSyntaxError:
            journaliser_erreur()

    def _on_base_kind_changed(self, node, index, kind):
        try:
            logic_ir.set_base_field(node, index, "kind", kind)
            self._notify_and_rebuild()
        except logic_ir.LogicSyntaxError:
            journaliser_erreur()

    def _on_base_added(self, node):
        logic_ir.add_base(node, None)
        self._notify_and_rebuild()

    def _on_base_removed(self, node, index):
        logic_ir.remove_base(node, index)
        self._notify_and_rebuild()

    def _on_base_moved(self, node, index, delta):
        logic_ir.move_base(node, index, delta)
        self._notify_and_rebuild()

    # -- §2 instructions simples — formulaire PAR TYPE d'instruction ----------
    def _build_leaf_form(self, node, header, kind: str) -> None:
        """Ajoute au ``header`` de cette feuille les champs structurés
        propres à son type (voir logic_ir.get_leaf_fields), et câble
        leur édition en direct vers logic_ir.set_leaf_fields. Les champs
        de valeur/condition/annotation utilisent NoCodeExpressionField ;
        les cibles et noms Python (identifiants simples) utilisent
        Gtk.Entry — aucun champ ne laisse apparaître de code brut."""
        header.append(Gtk.Label(label=t_const(_LEAF_LABELS[kind], "widgets/logic_editor_widget.py")))
        fields = logic_ir.get_leaf_fields(node)
        getters: dict = {}
        err_widgets: list = []

        def _declared_vars(n=node):
            return logic_ir.collect_declared_variables(self.root_nodes, up_to_node=n)

        def _apply(*_a):
            current = {name: getter() for name, getter in getters.items()}
            try:
                logic_ir.set_leaf_fields(node, current)
                for w in err_widgets:
                    w.remove_css_class("logic-node-error")
            except logic_ir.LogicSyntaxError:
                for w in err_widgets:
                    w.add_css_class("logic-node-error")
            self._notify()

        def _text_field(name, text, **kw):
            # Cibles/noms Python (identifiants) — pas d'expression, Gtk.Entry suffit.
            kw.pop("lang", None)
            w = Gtk.Entry(text=text, **kw)
            w.connect("changed", _apply)
            getters[name] = w.get_text
            err_widgets.append(w)
            return w

        def _expr_field(name, text, **kw):
            w = expression_builder.NoCodeExpressionField(
                text=text, language="python", get_declared_vars=_declared_vars, **kw)
            w.connect("changed", _apply)
            getters[name] = w.get_text
            err_widgets.append(w)
            return w

        if kind == "assign":
            header.append(_text_field("target", fields["target"], width_chars=12,
                                       placeholder_text=t("widgets/logic_editor_widget.py:g:977:56")))
            header.append(Gtk.Label(label="="))
            header.append(_expr_field("value", fields["value"], hexpand=True))
        elif kind == "ann_assign":
            header.append(_text_field("target", fields["target"], width_chars=10,
                                       placeholder_text=t("widgets/logic_editor_widget.py:g:982:56")))
            header.append(Gtk.Label(label=":"))
            header.append(_expr_field("annotation", fields["annotation"], width_chars=8,
                                       placeholder_text="type"))
            header.append(Gtk.Label(label="="))
            header.append(_expr_field("value", fields["value"], hexpand=True,
                                       placeholder_text=t("widgets/logic_editor_widget.py:983:57")))
        elif kind == "aug_assign":
            header.append(_text_field("target", fields["target"], width_chars=12,
                                       placeholder_text=t("widgets/logic_editor_widget.py:g:991:56")))
            op_dd = Gtk.DropDown(model=Gtk.StringList.new(logic_ir.AUG_ASSIGN_OPS))
            try:
                op_dd.set_selected(logic_ir.AUG_ASSIGN_OPS.index(fields["op"]))
            except ValueError:
                op_dd.set_selected(0)
            op_dd.connect("notify::selected", _apply)
            getters["op"] = lambda dd=op_dd: logic_ir.AUG_ASSIGN_OPS[dd.get_selected()]
            header.append(op_dd)
            header.append(_expr_field("value", fields["value"], hexpand=True))
        elif kind == "return":
            header.append(_expr_field("value", fields["value"], hexpand=True,
                                       placeholder_text=t("widgets/logic_editor_widget.py:998:57")))
        elif kind == "raise":
            header.append(_expr_field("exc", fields["exc"], hexpand=True,
                                       placeholder_text=t("widgets/logic_editor_widget.py:1001:57")))
            header.append(Gtk.Label(label=t("widgets/logic_editor_widget.py:g:1007:42")))
            header.append(_expr_field("cause", fields["cause"], placeholder_text=t("widgets/logic_editor_widget.py:1003:82")))
        elif kind == "assert":
            header.append(_expr_field("test", fields["test"], hexpand=True))
            header.append(Gtk.Label(label=","))
            header.append(_expr_field("msg", fields["msg"], placeholder_text=t("widgets/logic_editor_widget.py:1007:78")))
        elif kind == "delete":
            header.append(_text_field("targets", fields["targets"], hexpand=True,
                                       placeholder_text=t("widgets/logic_editor_widget.py:1010:57")))
        elif kind in ("global", "nonlocal"):
            header.append(_text_field("names", fields["names"], hexpand=True,
                                       placeholder_text=t("widgets/logic_editor_widget.py:1013:57")))
        elif kind == "yield":
            header.append(_expr_field("value", fields["value"], hexpand=True,
                                       placeholder_text=t("widgets/logic_editor_widget.py:1016:57")))
        elif kind == "yield_from":
            header.append(_expr_field("value", fields["value"], hexpand=True,
                                       placeholder_text=t("widgets/logic_editor_widget.py:1019:57")))
        # break/continue/pass : aucun champ, le libellé ci-dessus suffit.

    def _on_for_edited(self, node, target_e, iter_e):
        try:
            logic_ir.set_for_header(node, target_e.get_text(), iter_e.get_text())
            target_e.remove_css_class("logic-node-error")
            iter_e.remove_css_class("logic-node-error")
        except logic_ir.LogicSyntaxError:
            target_e.add_css_class("logic-node-error")
            iter_e.add_css_class("logic-node-error")
        self._notify()

    # -- structure (ajout / suppression / réordonnancement) -------------------
    def _add_button(self, at_index: int, compact: bool = False) -> Gtk.Widget:
        """Bouton « ➕ Ajouter » du menu d'insertion. `at_index` est la
        position EXACTE où le nœud choisi sera inséré dans self.nodes
        (0 = avant le tout premier nœud du niveau, len(self.nodes) = après
        le dernier — c'était l'unique comportement possible avant ce
        correctif). `compact=True` pour les points d'insertion entre deux
        nœuds déjà présents (icône seule, pour ne pas alourdir la liste) ;
        `compact=False` pour celui de fin de niveau, qui garde le libellé
        complet historique et sa traduction i18n existante."""
        if compact:
            btn = Gtk.MenuButton(icon_name="list-add-symbolic")
            btn.set_tooltip_text(t("widgets/logic_editor_widget.py:1044:34"))
            btn.add_css_class("flat")
            btn.add_css_class("logic-insert-here")
        else:
            btn = Gtk.MenuButton(icon_name="list-add-symbolic", tooltip_text=t("widgets/logic_editor_widget.py:268:36"))
            btn.add_css_class("flat")
        # §correctif clic-mort : sans halign explicite, ce bouton s'étirait
        # sur toute la largeur du ScrolledWindow parent (comportement par
        # défaut d'un enfant de Gtk.Box vertical) — sa zone cliquable
        # débordait donc jusque sous la bande de la scrollbar verticale
        # overlay (invisible mais toujours hit-testable dans sa gouttière
        # d'ancrage, cf. _harden_scrolled_window_scrollbars dans app.py, qui
        # ne neutralise que les Gtk.Scrollbar stricts) : un clic à droite du
        # libellé « ➕ Ajouter » atterrissait sur la scrollbar, pas sur le
        # bouton, donnant l'impression que le menu ne s'ouvrait jamais.
        # START ramène la zone cliquable à la largeur naturelle du bouton.
        btn.set_halign(Gtk.Align.START)
        popover = Gtk.Popover()
        borner_popover(popover)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for kind, text in _INSERTABLE:
            text = t_const(text, "widgets/logic_editor_widget.py")
            b = Gtk.Button(label=text)
            b.add_css_class("flat")
            b.connect("clicked", lambda w, k=kind, p=popover, idx=at_index: self._insert(k, p, idx))
            box.append(b)
        if self.request_dependency:
            # §alignement bloc/no-code : même position dans le même menu
            # que « Instruction Python simple » — seule différence, le
            # texte de l'appel est produit par un formulaire (l'explorateur
            # de dépendances) au lieu d'être tapé à la main. Le nœud résultant
            # est un logic_ir.LogicNode "leaf" ordinaire : éditable, déplaçable,
            # supprimable exactement comme n'importe quel autre.
            b = Gtk.Button( icon_name="view-grid-symbolic")
            b.set_tooltip_text(t("widgets/logic_editor_widget.py:1076:32"))
            b.add_css_class("flat")
            b.connect("clicked", lambda w, p=popover, idx=at_index: self._insert_dependency(p, idx))
            box.append(b)
        if self.var_entries is not None:
            # §fusion variables/instruction : gestion ET insertion des
            # variables directement dans ce même popover « ➕ Ajouter »
            # — plus de panneau séparé au-dessus de l'arbre.
            # §détection auto (§2.1) : scan RÉEL de l'arbre, positionnel —
            # jusqu'au nœud précis situé à `at_index` (variables visibles
            # juste AVANT le point d'insertion cliqué), ou jusqu'au bout du
            # niveau si `at_index` est en fin de liste. Python seul pour
            # l'instant (collect_declared_variables n'existe encore que
            # dans logic_ir.py) ; recalculé à chaque ouverture du popover,
            # donc toujours à jour même après édition d'un nœud plus haut.
            # §robustesse : une erreur dans le scan/la section variables ne
            # doit JAMAIS empêcher le menu « ➕ » de s'ouvrir avec ses
            # types d'instruction (déjà ajoutés ci-dessus) — section omise.
            try:
                target = self.nodes[at_index] if at_index < len(self.nodes) else self.nodes
                declared = (logic_ir.collect_declared_variables(self.root_nodes, up_to_node=target)
                            if self.var_syntax == "python" else None)
                box.append(var_panel.build_inline_var_section(
                    self.var_entries, self.var_syntax,
                    on_insert=lambda code, p=popover, idx=at_index: self._insert_var(code, p, idx),
                    declared_vars=declared,
                    on_insert_ref=lambda name, p=popover, idx=at_index: self._insert_var(name, p, idx),
                    request_dependency=self.request_dependency))
            except Exception as exc:
                print(f"⚠️ Section variables du menu Ajouter indisponible : {type(exc).__name__} - {exc}")
        # §correctif popover trop haut : ~25 entrées + section variables
        # dépassaient la hauteur de la fenêtre plein écran, le popover ne
        # pouvait plus être placé (menu « Ajouter » mort, alors que le menu
        # « branche », court, s'ouvrait). Hauteur bornée + défilement.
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

    def _insert_var(self, code: str, popover, at_index: int | None = None):
        idx = len(self.nodes) if at_index is None else at_index
        self.nodes.insert(idx, logic_ir.new_leaf(code))
        popover.popdown()
        self._notify_and_rebuild()

    def _insert(self, kind: str, popover, at_index: int | None = None):
        idx = len(self.nodes) if at_index is None else at_index
        try:
            node = _FACTORY[kind]()
        except Exception:
            node = logic_ir.new_leaf("pass")  # kind inconnu ou fabrique en échec : jamais de clic mort
        self.nodes.insert(min(idx, len(self.nodes)), node)
        popover.popdown()
        self._notify_and_rebuild()

    def _insert_dependency(self, popover, at_index: int | None = None):
        idx = len(self.nodes) if at_index is None else at_index
        popover.popdown()
        # Insertion dans self.nodes (LA liste de CE niveau précis — racine,
        # corps d'un bloc, ou branche elif/except/case), jamais dans la
        # liste racine d'un autre niveau : même granularité que _insert().
        # §correctif « ajout bloqué hors fin de fichier » : insert(idx, ...)
        # au lieu d'append() — idx est la position cliquée par
        # l'utilisateur, pas systématiquement la fin de la liste.
        def _apply(code: str) -> None:
            self.nodes.insert(idx, logic_ir.new_leaf(code, meta={"dependency": True}))
        self.request_dependency(_apply, self._notify_and_rebuild)

    def _replace_dependency(self, node) -> None:
        """Bouton « 🔁 » d'une feuille déjà issue de l'explorateur :
        rouvre le même formulaire et REMPLACE le contenu de CE nœud (même
        position dans l'arbre, mêmes ▲▼/🗑 autour) — jamais un nouveau
        nœud ajouté à côté."""
        def _apply(code: str) -> None:
            logic_ir.set_leaf_source(node, code)
            node.meta["dependency"] = True  # set_leaf_source ne touche pas meta ; explicite par sécurité
        self.request_dependency(_apply, self._notify_and_rebuild)

    def _delete(self, index: int):
        from .nocode.tree_ops import delete_node
        delete_node(self.nodes, index, on_restore=self._notify_and_rebuild)  # « Annuler » possible
        self._notify_and_rebuild()

    def _move(self, index: int, direction: int):
        from .nocode.tree_ops import move_node
        move_node(self.nodes, index, direction)
        self._notify_and_rebuild()


class LogicEditorWidget(Gtk.Box):
    """Widget racine à instancier dans un dialogue : englobe le niveau
    racine dans une zone défilable. Pas d'aperçu de code régénéré (non
    nécessaire pour ce bouton d'éditeur no-code) — la gestion des
    variables déclarées n'est plus un panneau séparé non plus : elle est
    fusionnée dans le même formulaire « ➕ Ajouter » que celui utilisé
    pour insérer Si/Pour/Tant que/Instruction simple/etc., à chaque
    niveau de l'arbre (racine et imbriqués).

    `on_open_dependency`, si fourni, aligne l'insertion d'un appel de
    dépendance externe (Python installé, commande système, header
    C/C++, fichier du projet) sur EXACTEMENT le même flux que les autres
    blocs (Si/Pour/Tant que/Essayer/Selon/Instruction simple) : elle
    apparaît comme une option de plus dans le menu « ➕ » de CHAQUE
    niveau de l'arbre (racine, corps d'un bloc, branche elif/except/
    case), et le nœud résultant est un `logic_ir.LogicNode` "leaf"
    ordinaire — éditable, déplaçable, supprimable comme n'importe quel
    autre. La seule différence avec une instruction tapée à la main :
    le texte de l'appel provient d'un formulaire (paramètres détectés
    de l'opération), jamais d'une frappe libre.

    Signature : `on_open_dependency(receive)` où `receive(code: str,
    imports: list[str])` est le callback à passer tel quel à
    `universal_builder_dialog.open_dependency_picker(..., on_insert_code=receive)`
    — c'est ce widget qui se charge ensuite d'insérer le nœud au bon
    niveau et de mémoriser les imports (`add_pending_imports`)."""

    def __init__(self, nodes: list, on_open_dependency=None, header_widget=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.nodes = nodes
        self._var_entries: list[dict] = []
        self.pending_imports: list = []
        self._on_open_dependency = on_open_dependency

        # §3.3 : bandeau d'imports toujours visible — même format que ce
        # que graph_compiler.ensure_imports_in_file() écrira réellement
        # ("import x" par module racine), mis à jour en direct dès qu'un
        # appel de dépendance est inséré via le menu "➕" d'un niveau.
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
        self.root_level = LogicEditorLevel(
            self.nodes, None,
            request_dependency=self._request_dependency if on_open_dependency else None,
            var_entries=self._var_entries, var_syntax="python",
        )
        inner.append(self.root_level)
        scroller.set_child(inner)
        self.append(scroller)

    def get_nodes(self) -> list:
        """Retourne l'arbre actuel (déjà à jour — chaque nœud est muté en
        place à chaque édition), prêt pour logic_ir.render_indented_body."""
        return self.nodes

    def _request_dependency(self, apply_code, after_insert) -> None:
        """Appelé par un `LogicEditorLevel` (n'importe lequel — racine ou
        imbriqué) quand l'utilisateur choisit « 🧩 Appel d'une dépendance »
        dans SON menu « ➕ », ou clique « 🔁 » sur une feuille déjà issue
        de l'explorateur. `apply_code(code)` décide de ce qui se passe du
        texte obtenu (ajouter une nouvelle feuille à un niveau précis, ou
        remplacer une feuille existante en place) — ce widget se charge
        uniquement d'ouvrir le formulaire et de mémoriser les imports."""
        def _receive(code: str, imports: list) -> None:
            apply_code(code)
            self.add_pending_imports(imports)
            after_insert()
        self._on_open_dependency(_receive)

    def add_pending_imports(self, module_roots: list) -> None:
        """Mémorise les imports requis par les appels de dépendance
        insérés (chaîne = nom de module racine ; dict {"module", "symbol",
        "alias"} = import ciblé et/ou aliasé choisi dans le formulaire de
        l'explorateur), pour écriture réelle par l'appelant au moment
        d'« Enregistrer » — jamais écrits immédiatement ici : tant que le
        corps de fonction/méthode n'est pas lui-même sauvegardé
        (l'utilisateur peut encore Annuler), ajouter les imports serait
        une seconde voie d'écriture désynchronisée de la vraie sauvegarde
        (§4/§28). Dédupliqué et cumulatif : insérer plusieurs appels
        générant le même import ne l'ajoute qu'une seule fois."""
        for root in module_roots or []:
            if root and root not in self.pending_imports:
                self.pending_imports.append(root)
        self._refresh_imports_banner()

    def _refresh_imports_banner(self) -> None:
        if not self.pending_imports:
            self._imports_banner.set_visible(False)
            self._imports_banner.set_label("")
            return
        lines = "\n".join(render_import_spec(m) for m in self.pending_imports)
        self._imports_banner.set_label(
            t("widgets/logic_editor_widget.py:g:1280:12") + lines)
        self._imports_banner.set_visible(True)
