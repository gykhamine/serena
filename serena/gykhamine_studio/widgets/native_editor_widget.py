"""Éditeur visuel de logique C/C++ imbriquée — Serena
=================================================================
Widget GTK4/Adwaita pour éditer un arbre native_ir.NativeNode : ajout,
suppression, réordonnancement et édition de conditions (si/sinon), de
boucles (pour/tant que) — imbriquées à profondeur illimitée — et
d'instructions simples saisies en C/C++ brut. Même patron exact que
widgets/logic_editor_widget.LogicEditorWidget (§3 du cahier des charges
Écriture « CONSTRUCTEUR LOW-CODE C/C++ » : NODE GRAPH — représentation
visuelle du code réel, jamais un format propriétaire séparé).

Toute la logique de manipulation d'arbre (découpage, régénération de
source) vit dans native_ir.py — ce widget n'est qu'une vue GTK récursive
dessus, sans aperçu séparé (non nécessaire pour ce bouton d'éditeur
no-code).
"""
from __future__ import annotations
from ..i18n import t, tf, t_const
from ..popover_borne import borner_popover
from .nocode.node_row import ranger_actions_sous

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from .. import native_ir
from . import var_panel, expression_builder
from .nocode.syntax_entry import NoCodeSyntaxEntry
from ..ui_icons import EMOJI_ICON_MAP
from .nocode.leaf_form import (
    build_leaf_form, build_leaf_field, build_branch_button, with_terminator, HEADER_LABEL)
from .nocode.syntax_palette import colorier_element, mot_cle, bloc_mot_cle

_KIND_ICON = {"if": "🔀", "for": "🔁", "while": "🔁", "switch": "🔀", "leaf": "▫️", "class": "🏛",
              "dowhile": "🔁", "try": "🧯", "catch": "🧯"}


# §correctif « en-tête de boucle for en texte brut » (réplique C, voir
# widgets/js_editor_widget.py::_for_header_parts) : la boucle for
# classique (init; condition; incrément) était éditée comme une seule
# ligne de code brute (node.header) — simple découpage/rejoint de la
# même chaîne, aucun changement dans native_ir.py.
def _for_header_parts(header: str) -> tuple[str, str, str]:
    parts = (header or "").split(";")
    while len(parts) < 3:
        parts.append("")
    return parts[0].strip(), parts[1].strip(), parts[2].strip()


def _for_header_join(init_text: str, cond_text: str, incr_text: str) -> str:
    return f"{init_text.strip()}; {cond_text.strip()}; {incr_text.strip()}"

_INSERTABLE = [
    ("if", "Si / Sinon"),
    ("for", "Boucle Pour (for)"),
    ("while", "Boucle Tant que (while)"),
    # §correctif « construction non reconnue » : switch/case/default
    # tombaient jusqu'ici en un seul "leaf" opaque (voir en-tête de
    # native_ir.py) — même profondeur d'édition que si/pour/tant que
    # désormais, jamais un second mécanisme (les cas réutilisent
    # NativeEditorLevel pour leur corps, §22).
    ("switch", "Aiguillage (switch / case)"),
    ("dowhile", "Boucle do...while (au moins un tour)"),
    ("try", "Essayer / Attraper (try / catch)"),
    ("catch", "Attraper une autre exception (catch)"),
    ("return", "Retourner (return)"),
    ("throw", "Lever une exception (throw)"),
    ("break", "Sortir de la boucle (break)"),
    ("continue", t("ui3.067")),
    ("ifstream", t("ui3.068")),
    ("leaf", "Instruction C/C++ simple"),
    # §correctif « pointeurs/structs tapés en texte brut » (19/09/2026) :
    # déclarer une variable (avec ou sans pointeur) était jusqu'ici noyé
    # dans « Instruction C/C++ simple » sans aucune reconnaissance — voir
    # widgets/nocode/leaf_form.py::_C_DECLARE/_build_declare_form pour le
    # formulaire (type + étoiles + nom) que ces 3 entrées ouvrent direct.
    ("declare", t("ui3.069")),
    ("malloc", "Allouer dynamiquement (malloc)"),
    ("free", t("ui3.070")),
    # §correctif « construction paresseuse » (même bug que côté Python/JS) :
    # un struct/class LOCAL n'est plus un "leaf" opaque — un nœud
    # récursif de plus, insérable À CHAQUE NIVEAU de l'arbre.
    ("class", t("ui3.071")),
    ("struct", t("ui3.072")),
]

_FACTORY = {
    "if": native_ir.new_if, "for": native_ir.new_for, "while": native_ir.new_while,
    "switch": native_ir.new_switch,
    "dowhile": native_ir.new_dowhile, "try": native_ir.new_try,
    "catch": lambda: native_ir.new_try()[1],
    "return": lambda: native_ir.new_leaf("return valeur;"),
    "throw": lambda: native_ir.new_leaf("throw std::runtime_error(\"message\");"),
    "break": lambda: native_ir.new_leaf("break;"), "continue": lambda: native_ir.new_leaf("continue;"),
    "ifstream": lambda: native_ir.new_leaf("std::ifstream fichier(\"fichier\");"),
    "declare": lambda: native_ir.new_leaf("int nom = 0;"),
    "malloc": lambda: native_ir.new_leaf("Type *nom = malloc(sizeof(Type));"),
    "free": lambda: native_ir.new_leaf("free(nom);"),
    "class": native_ir.new_local_class, "struct": lambda: native_ir.new_local_class("struct"),
}


class NativeEditorLevel(Gtk.Box):
    """Un niveau (une liste de NativeNode frères) de l'arbre — récursif :
    chaque enfant direct et chaque branche "else" affichée instancie son
    propre NativeEditorLevel sur sa propre liste."""

    def __init__(self, nodes: list, on_change=None, depth: int = 0,
                 var_entries: list | None = None, var_syntax: str = "c",
                 root_nodes: list | None = None, params: list | None = None,
                 request_dependency=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.nodes = nodes
        # §correctif « dépendance dans le contexte du code C » (réplique C,
        # même principe que logic_editor_widget.LogicEditorLevel.
        # request_dependency) : même callback transmis à TOUS les niveaux
        # (racine, corps d'un si/pour/tant que/case) — l'insertion d'un
        # appel de dépendance atterrit donc dans LA liste de nœuds du
        # niveau où l'utilisateur a cliqué « ＋ Ajouter », exactement comme
        # « Si »/« Boucle Pour »/etc.
        self.request_dependency = request_dependency
        # §détection auto des variables (prompt_iteration_expressions_variables
        # §2.1, réplique C — même principe que logic_editor_widget.py) :
        # référence à la liste RACINE de l'arbre entier (même objet, jamais
        # une copie), transmise à tous les niveaux, pour permettre à
        # native_ir.collect_declared_variables de scanner depuis la racine
        # jusqu'à self.nodes (identité de liste).
        self.root_nodes = root_nodes if root_nodes is not None else nodes
        # Noms de paramètres de LA fonction éditée (native_ir.param_names_
        # from_raw(fn.params_raw), calculé une seule fois par l'appelant) —
        # transmis tel quel à tous les niveaux, toujours visibles.
        self.params = params
        self.on_change = on_change or (lambda: None)
        self.depth = depth
        # §fusion variables/instruction : même liste ``var_entries`` transmise
        # à TOUS les niveaux (racine et imbriqués), cf. logic_editor_widget.py.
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
        # §unification « père spirituel Python » (voir
        # widgets/nocode/tree_ops.py) : même moteur de reconstruction que
        # logic_editor_widget.py — un point d'insertion avant le tout
        # premier nœud, puis un point collé à la fin de chaque ligne déjà
        # tracée (au lieu d'une rangée de boutons tous détachés en haut du
        # niveau, ancien rendu C désormais aligné sur Python).
        from .nocode.tree_ops import rebuild_tree_level
        rebuild_tree_level(self)

    # -- construction d'une ligne pour un NativeNode --------------------------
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

        if node.kind == "leaf" and not node.meta.get("dependency") and build_leaf_form(
                node, header, "c", lambda n=node: native_ir.collect_declared_variables(
                    self.root_nodes, up_to_node=n, params=self.params), self._notify):
            pass  # formulaire structuré, comme Python (widgets/nocode/leaf_form.py)
        elif node.kind == "leaf":
            entry = build_leaf_field(node, "c", lambda n=node: native_ir.collect_declared_variables(
                self.root_nodes, up_to_node=n, params=self.params))
            entry.connect("changed", lambda w: self._on_leaf_edited(node, w))
            header.append(entry)
            if node.meta.get("dependency") and self.request_dependency:
                # §correctif « dépendance dans le contexte du code C »
                # (réplique C, voir logic_editor_widget.py même bloc) :
                # cette feuille a été produite par le formulaire de
                # l'explorateur de dépendances, pas tapée à la main —
                # proposer de la RE-produire par le même formulaire.
                redo_btn = Gtk.Button(icon_name="view-refresh-symbolic")
                redo_btn.set_tooltip_text(
                    t("widgets/native_editor_widget.py:179:20"))
                redo_btn.add_css_class("flat")
                redo_btn.connect("clicked", lambda w, n=node: self._replace_dependency(n))
                header.append(redo_btn)
        elif node.kind in ("if", "while", "dowhile"):
            # §3 (portage C de l'expression_builder no-code) : même
            # NoCodeExpressionField que Python/JS — la redécomposition en
            # champs reste réservée à Python (pas de parseur ast pour le
            # C ici) ; l'expression existante retombe sur un unique
            # terme "valeur littérale" à l'ouverture (voir
            # expression_builder._initial_state_for), jamais perdue.
            header.append(mot_cle(t_const(HEADER_LABEL[node.kind], "widgets/nocode/leaf_form.py")))
            entry = expression_builder.NoCodeExpressionField(
                text=node.header, language="c", hexpand=True,
                get_declared_vars=lambda n=node: native_ir.collect_declared_variables(
                    self.root_nodes, up_to_node=n, params=self.params))
            entry.connect("changed", lambda w: self._on_header_edited(node, w))
            header.append(entry)
        elif node.kind == "for":
            init_text, cond_text, incr_text = _for_header_parts(node.header)
            header.append(mot_cle(t("widgets/native_editor_widget.py:199:43")))
            init_e = NoCodeSyntaxEntry(text=init_text, lang="c", width_chars=10,
                                        placeholder_text=t("widgets/native_editor_widget.py:201:58"))
            init_e.set_tooltip_text(t("widgets/native_editor_widget.py:202:37"))
            header.append(init_e)
            header.append(mot_cle(t("widgets/native_editor_widget.py:204:43")))
            cond_e = expression_builder.NoCodeExpressionField(
                text=cond_text, language="c", hexpand=True,
                get_declared_vars=lambda n=node: native_ir.collect_declared_variables(
                    self.root_nodes, up_to_node=n, params=self.params),
                tooltip=t("widgets/native_editor_widget.py:209:25"))
            header.append(cond_e)
            header.append(mot_cle(t("widgets/native_editor_widget.py:211:43")))
            incr_e = NoCodeSyntaxEntry(text=incr_text, lang="c", width_chars=8,
                                        placeholder_text=t("widgets/native_editor_widget.py:213:58"))
            incr_e.set_tooltip_text(t("widgets/native_editor_widget.py:214:37"))
            header.append(incr_e)
            for part_e in (init_e, cond_e, incr_e):
                part_e.connect("changed", lambda w, n=node, ie=init_e, ce=cond_e, xe=incr_e:
                                self._on_for_parts_edited(n, ie, ce, xe))
        elif node.kind == "switch":
            # Équivalent C du SELON Python — même conversion no-code.
            header.append(mot_cle(t("widgets/native_editor_widget.py:221:43")))
            entry = expression_builder.NoCodeExpressionField(
                text=node.header, language="c", hexpand=True,
                get_declared_vars=lambda n=node: native_ir.collect_declared_variables(
                    self.root_nodes, up_to_node=n, params=self.params),
                placeholder_text=t("widgets/native_editor_widget.py:226:34"))
            entry.connect("changed", lambda w: self._on_header_edited(node, w))
            header.append(entry)
        elif node.kind == "catch":
            header.append(mot_cle(t("widgets/native_editor_widget.py:230:43")))
            err_e = Gtk.Entry(text=node.header, hexpand=True, placeholder_text=t("widgets/native_editor_widget.py:231:80"))
            colorier_element(err_e, "variable")
            err_e.set_tooltip_text(t("widgets/native_editor_widget.py:232:36"))
            err_e.connect("changed", lambda w: self._on_header_edited(node, w))
            header.append(err_e)
        elif node.kind == "try":
            header.append(mot_cle(t("widgets/native_editor_widget.py:236:43")))
        elif node.kind == "class":
            kw_toggle = Gtk.ToggleButton(label=node.nested.keyword, active=(node.nested.keyword == "class"))
            kw_toggle.connect("toggled", lambda w, n=node: self._on_local_kw_toggled(n, w))
            header.append(kw_toggle)
            name_e = Gtk.Entry(text=node.nested.name, hexpand=True)
            colorier_element(name_e, "type")
            name_e.set_tooltip_text(t("widgets/native_editor_widget.py:242:37"))
            name_e.connect("changed", lambda w, n=node: self._on_local_name_edited(n, w))
            header.append(name_e)

        up_btn = Gtk.Button(icon_name="go-up-symbolic")
        up_btn.set_tooltip_text(t("widgets/native_editor_widget.py:247:33"))
        up_btn.add_css_class("flat")
        up_btn.connect("clicked", lambda w: self._move(index, -1))
        down_btn = Gtk.Button(icon_name="go-down-symbolic")
        down_btn.set_tooltip_text(t("widgets/native_editor_widget.py:251:35"))
        down_btn.add_css_class("flat")
        down_btn.connect("clicked", lambda w: self._move(index, 1))
        del_btn = Gtk.Button(icon_name="user-trash-symbolic")
        del_btn.set_tooltip_text(t("widgets/native_editor_widget.py:255:34"))
        del_btn.add_css_class("flat")
        del_btn.connect("clicked", lambda w: self._delete(index))
        header.append(up_btn)
        header.append(down_btn)
        header.append(del_btn)

        wrapper.append(header)
        ranger_actions_sous(wrapper, header)   # boutons sous l'élément (pas au coin droit)

        if node.kind == "class":
            # Classe/struct locale : ses MEMBRES (champs/méthodes/accès),
            # pas une liste de NativeNode — même widget que
            # native_struct_class_widget.py pour un struct/class de haut
            # niveau, jamais un second composant dupliqué (§22). Import
            # différé (dépendance circulaire : ce module fournit déjà
            # NativeEditorLevel à native_struct_class_widget.py).
            from .native_struct_class_widget import ClassMemberLevel
            member_level = ClassMemberLevel(node.nested.members, self._notify)
            member_level.set_margin_start(16)
            wrapper.append(member_level)
        elif node.kind == "switch":
            cases_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            cases_box.set_margin_start(16)
            for ci, case in enumerate(node.cases):
                cases_box.append(self._case_row_for(node, case, ci))
            opts = [(t("widgets/native_editor_widget.py:v:291:21"), lambda n=node: self._add_case(n))]
            if not any(c.label == "default" for c in node.cases):
                opts.append((t("widgets/native_editor_widget.py:v:293:29"), lambda n=node: self._add_default_case(n)))
            cases_box.append(build_branch_button(opts))
            wrapper.append(cases_box)
        elif node.kind != "leaf":
            body_level = NativeEditorLevel(
                node.children, self._notify, self.depth + 1,
                var_entries=self.var_entries, var_syntax=self.var_syntax,
                root_nodes=self.root_nodes, params=self.params,
                request_dependency=self.request_dependency)
            wrapper.append(body_level)

            if node.kind == "if":
                if "else" in node.branches:
                    else_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                    else_header.append(mot_cle(t("widgets/native_editor_widget.py:296:56"), xalign=0, hexpand=True))
                    rm = Gtk.Button(icon_name="user-trash-symbolic")
                    rm.set_tooltip_text(t("widgets/native_editor_widget.py:298:41"))
                    rm.add_css_class("flat")
                    rm.connect("clicked", lambda w, n=node: self._remove_else(n))
                    else_header.append(rm)
                    wrapper.append(else_header)
                    else_level = NativeEditorLevel(
                        node.branches["else"], self._notify, self.depth + 1,
                        var_entries=self.var_entries, var_syntax=self.var_syntax,
                        root_nodes=self.root_nodes, params=self.params,
                        request_dependency=self.request_dependency)
                    node.branches["else"] = else_level.nodes
                    wrapper.append(else_level)
                else:
                    wrapper.append(build_branch_button([
                        (t("widgets/native_editor_widget.py:g:323:25"), lambda n=node: self._add_else(n, True)),
                        (t("widgets/native_editor_widget.py:g:324:25"), lambda n=node: self._add_else(n))]))

        return wrapper

    def _add_else(self, node, elif_: bool = False):
        node.branches["else"] = [native_ir.new_if() if elif_ else native_ir.new_leaf()]
        self._notify_and_rebuild()

    def _remove_else(self, node):
        node.branches.pop("else", None)
        self._notify_and_rebuild()

    # -- switch / case ---------------------------------------------------------
    def _case_row_for(self, node, case, index: int) -> Gtk.Widget:
        """Une ligne « case X: »/« default: » — même patron (▲▼🗑) que
        les autres nœuds, avec son propre NativeEditorLevel récursif pour
        le corps (le fallthrough — un case vide avant le suivant — est
        donc naturel : il suffit de ne rien ajouter dans ce niveau)."""
        wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        wrapper.add_css_class("logic-node-box")

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        header.append(Gtk.Label(label="🏷"))
        if case.label == "default":
            header.append(mot_cle(t("widgets/native_editor_widget.py:337:43"), hexpand=True, xalign=0))
        else:
            header.append(Gtk.Label(label=t("widgets/native_editor_widget.py:339:43")))
            # Le label complet est stocké avec son préfixe "case " — on
            # n'expose que la valeur testée à l'édition, jamais le mot-clé.
            value = case.label[len("case "):] if case.label.startswith("case ") else case.label
            entry = expression_builder.NoCodeExpressionField(
                text=value, language="c", hexpand=True, placeholder_text=t("widgets/native_editor_widget.py:344:74"),
                get_declared_vars=lambda n=node: native_ir.collect_declared_variables(
                    self.root_nodes, up_to_node=n, params=self.params),
                tooltip=t("widgets/native_editor_widget.py:347:25"))
            entry.connect("changed", lambda w, c=case: self._on_case_label_edited(c, w))
            header.append(entry)

        up_btn = Gtk.Button(icon_name="go-up-symbolic")
        up_btn.set_tooltip_text(t("widgets/native_editor_widget.py:352:33"))
        up_btn.add_css_class("flat")
        up_btn.connect("clicked", lambda w, n=node, i=index: self._move_case(n, i, -1))
        down_btn = Gtk.Button(icon_name="go-down-symbolic")
        down_btn.set_tooltip_text(t("widgets/native_editor_widget.py:356:35"))
        down_btn.add_css_class("flat")
        down_btn.connect("clicked", lambda w, n=node, i=index: self._move_case(n, i, 1))
        del_btn = Gtk.Button(icon_name="user-trash-symbolic")
        del_btn.set_tooltip_text(t("widgets/native_editor_widget.py:360:34"))
        del_btn.set_tooltip_text(t("widgets/native_editor_widget.py:361:34"))
        del_btn.add_css_class("flat")
        del_btn.connect("clicked", lambda w, n=node, i=index: self._remove_case(n, i))
        header.append(up_btn)
        header.append(down_btn)
        header.append(del_btn)
        wrapper.append(header)
        ranger_actions_sous(wrapper, header)   # boutons sous l'élément (pas au coin droit)

        body_level = NativeEditorLevel(
            case.children, self._notify, self.depth + 1,
            var_entries=self.var_entries, var_syntax=self.var_syntax,
            root_nodes=self.root_nodes, params=self.params,
            request_dependency=self.request_dependency)
        wrapper.append(body_level)
        return wrapper

    def _on_case_label_edited(self, case, widget):
        value = widget.get_text().strip()
        case.label = tf("widgets/native_editor_widget.py:380:23", value) if value else "case 0"
        self._notify()

    def _add_case(self, node):
        node.cases.append(native_ir.new_switch_case(f"case {len(node.cases)}"))
        self._notify_and_rebuild()

    def _add_default_case(self, node):
        node.cases.append(native_ir.SwitchCase(label="default", children=[native_ir.new_leaf("break;")]))
        self._notify_and_rebuild()

    def _remove_case(self, node, index: int):
        if 0 <= index < len(node.cases):
            del node.cases[index]
        self._notify_and_rebuild()

    def _move_case(self, node, index: int, direction: int):
        j = index + direction
        if 0 <= index < len(node.cases) and 0 <= j < len(node.cases):
            node.cases[index], node.cases[j] = node.cases[j], node.cases[index]
        self._notify_and_rebuild()

    # -- édition en place -----------------------------------------------------
    def _on_leaf_edited(self, node, widget):
        node.text = with_terminator(widget.get_text())
        widget.remove_css_class("logic-node-error")
        self._notify()

    def _on_header_edited(self, node, widget):
        node.header = widget.get_text()
        widget.remove_css_class("logic-node-error")
        self._notify()

    def _on_for_parts_edited(self, node, init_e, cond_e, incr_e):
        node.header = _for_header_join(init_e.get_text(), cond_e.get_text(), incr_e.get_text())
        self._notify()

    def _on_local_kw_toggled(self, node, widget):
        node.nested.keyword = "class" if widget.get_active() else "struct"
        widget.set_label(node.nested.keyword)
        self._notify()

    def _on_local_name_edited(self, node, widget):
        name = widget.get_text().strip() or "MaClasseLocale"
        node.nested.name = name
        node.header = name
        self._notify()

    # -- structure (ajout / suppression / réordonnancement) -------------------
    def _add_button(self, at_index: int, compact: bool = False) -> Gtk.Widget:
        """`at_index` = position exacte d'insertion dans self.nodes
        (réplique C du correctif « ajout bloqué hors fin de fichier », voir
        logic_editor_widget.py::_add_button). `compact=True` entre deux
        nœuds existants (icône seule) ; `compact=False` en fin de niveau
        (libellé complet historique)."""
        if compact:
            btn = Gtk.MenuButton(icon_name="list-add-symbolic")
            btn.set_tooltip_text(t("widgets/native_editor_widget.py:436:34"))
            btn.add_css_class("flat")
            btn.add_css_class("logic-insert-here")
        else:
            btn = Gtk.MenuButton()
            btn.set_icon_name("list-add-symbolic")
            btn.set_tooltip_text(t("widgets/native_editor_widget.py:442:34"))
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
            text = t_const(text, "widgets/native_editor_widget.py")
            b = Gtk.Button(label=text)
            b.add_css_class("flat")
            b.connect("clicked", lambda w, k=kind, p=popover, idx=at_index: self._insert(k, p, idx))
            box.append(b)
        if self.request_dependency:
            # §correctif « dépendance dans le contexte du code C »
            # (réplique C, même position/texte que logic_editor_widget.py) :
            # le nœud résultant est un native_ir.NativeNode "leaf" ordinaire
            # — éditable, déplaçable, supprimable comme n'importe quel
            # autre. Seule différence avec une instruction tapée à la main :
            # le texte de l'appel provient d'un formulaire (l'explorateur
            # de dépendances, restreint à C/C++/commande système ici —
            # voir universal_builder_dialog.open_dependency_picker(
            # target_language="c")).
            b = Gtk.Button( icon_name="view-grid-symbolic")
            b.set_tooltip_text(t("widgets/native_editor_widget.py:467:32"))
            b.add_css_class("flat")
            b.connect("clicked", lambda w, p=popover, idx=at_index: self._insert_dependency(p, idx))
            box.append(b)
        if self.var_entries is not None:
            # §fusion variables/instruction : même principe que
            # logic_editor_widget.py — plus de panneau séparé.
            # §détection auto (§2.1, réplique C) : scan RÉEL de l'arbre,
            # positionnel — jusqu'au nœud précis à `at_index` (variables
            # visibles juste avant le point d'insertion cliqué), ou jusqu'au
            # bout du niveau si en fin de liste. Recalculé à chaque
            # ouverture du popover.
            target = self.nodes[at_index] if at_index < len(self.nodes) else self.nodes
            declared = native_ir.collect_declared_variables(
                self.root_nodes, up_to_node=target, params=self.params)
            box.append(var_panel.build_inline_var_section(
                self.var_entries, self.var_syntax,
                on_insert=lambda code, p=popover, idx=at_index: self._insert_var(code, p, idx),
                declared_vars=declared,
                on_insert_ref=lambda name, p=popover, idx=at_index: self._insert_var(name, p, idx),
                request_dependency=self.request_dependency))
        # §correctif « menu Ajouter mal défini » (19/09/2026, réplique du
        # correctif déjà fait côté Python — logic_editor_widget.py::
        # _add_button) : sans borne de hauteur, ce popover pouvait dépasser
        # la hauteur de la fenêtre en plein écran et ne plus pouvoir être
        # placé du tout — le bouton semblait alors mort, alors que le menu
        # « ＋ Ajouter une branche » (court, jamais concerné) s'ouvrait
        # normalement. Hauteur bornée + défilement, comme côté Python.
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_propagate_natural_width(True)
        scroller.set_propagate_natural_height(True)
        scroller.set_max_content_height(480)
        scroller.set_child(box)
        popover.set_child(scroller)
        btn.set_popover(popover)
        return btn

    def _insert(self, kind: str, popover, at_index: int | None = None):
        idx = len(self.nodes) if at_index is None else at_index
        node = _FACTORY[kind]() if kind in _FACTORY else native_ir.new_leaf()
        self.nodes[idx:idx] = node if isinstance(node, list) else [node]  # try = [try, catch]
        popover.popdown()
        self._notify_and_rebuild()

    def _insert_var(self, code: str, popover, at_index: int | None = None):
        idx = len(self.nodes) if at_index is None else at_index
        self.nodes.insert(idx, native_ir.new_leaf(code))
        popover.popdown()
        self._notify_and_rebuild()

    def _insert_dependency(self, popover, at_index: int | None = None):
        """Réplique C de logic_editor_widget.LogicEditorLevel._insert_dependency
        — insertion dans self.nodes (LA liste de CE niveau précis), à
        l'index exact cliqué, jamais systématiquement en fin de fonction."""
        idx = len(self.nodes) if at_index is None else at_index
        popover.popdown()

        def _apply(code: str) -> None:
            self.nodes.insert(idx, native_ir.new_leaf(code, meta={"dependency": True}))
        self.request_dependency(_apply, self._notify_and_rebuild)

    def _replace_dependency(self, node) -> None:
        """Bouton « 🔁 » d'une feuille déjà issue de l'explorateur : rouvre
        le même formulaire et REMPLACE le contenu de CE nœud (même
        position dans l'arbre, mêmes ▲▼🗑 autour) — jamais un nouveau nœud
        ajouté à côté (réplique C de logic_editor_widget.py)."""
        def _apply(code: str) -> None:
            native_ir.set_leaf_text(node, code)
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


class NativeEditorWidget(Gtk.Box):
    """Widget racine à instancier dans un dialogue : englobe le niveau
    racine dans une zone défilable, sans aperçu de code régénéré (non
    nécessaire pour ce bouton d'éditeur no-code). Les variables déclarées
    ne sont plus un panneau séparé : elles sont fusionnées dans le même
    formulaire « ➕ Ajouter » que celui utilisé pour insérer Si/Pour/Tant
    que/Instruction simple/etc., à chaque niveau de l'arbre (racine et
    imbriqués).

    `on_open_dependency`, si fourni (§correctif « dépendance dans le
    contexte du code C » — auparavant NativeEditorWidget ne proposait pas
    encore le « 🧩 Appel d'une dépendance », voir widgets/block_card.py),
    aligne l'insertion d'un appel de dépendance externe (en-tête C/C++,
    fichier du projet, commande système) sur EXACTEMENT le même flux que
    logic_editor_widget.LogicEditorWidget côté Python : elle apparaît
    comme une option de plus dans le menu « ＋ Ajouter » de CHAQUE niveau
    de l'arbre, et le nœud résultant est un native_ir.NativeNode "leaf"
    ordinaire. Signature identique : `on_open_dependency(receive)` où
    `receive(code, imports)` est le callback à passer à
    `universal_builder_dialog.open_dependency_picker(..., target_language="c",
    on_insert_code=receive)`."""

    def __init__(self, nodes: list, params_raw: str = "", on_open_dependency=None,
                 header_widget=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.nodes = nodes
        self._var_entries: list[dict] = []
        self.pending_imports: list = []
        self._on_open_dependency = on_open_dependency
        # §détection auto (§2.1, réplique C) : noms de paramètres de LA
        # fonction éditée, extraits une seule fois ici (native_ir reste
        # générique/sans dépendance à NativeFunctionSchema, §22).
        self._params = native_ir.param_names_from_raw(params_raw)

        # §correctif « dépendance dans le contexte du code C » (réplique de
        # LogicEditorWidget._imports_banner) : une commande système insérée
        # ici peut requérir un en-tête C (ex. <stdlib.h> pour system(), voir
        # callable_operation.BACKEND_C_SYSTEM) — affiché de la même façon
        # qu'un import Python en attente, écrit réellement à l'Enregistrement
        # par widgets/block_card.py via graph_compiler.ensure_includes_in_file
        # (jamais ensure_imports_in_file, syntaxe Python).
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
        self.root_level = NativeEditorLevel(
            self.nodes, None, var_entries=self._var_entries, var_syntax="c",
            params=self._params,
            request_dependency=self._request_dependency if on_open_dependency else None)
        inner.append(self.root_level)
        scroller.set_child(inner)
        self.append(scroller)

    def get_nodes(self) -> list:
        """Retourne l'arbre actuel (déjà à jour — chaque nœud est muté en
        place à chaque édition), prêt pour native_ir.render_indented_body."""
        return self.nodes

    def _request_dependency(self, apply_code, after_insert) -> None:
        """Réplique C de LogicEditorWidget._request_dependency — appelé par
        un `NativeEditorLevel` (racine ou imbriqué) quand l'utilisateur
        choisit « 🧩 Appel d'une dépendance » dans SON menu « ＋ Ajouter »,
        ou clique « 🔁 » sur une feuille déjà issue de l'explorateur."""
        def _receive(code: str, imports: list) -> None:
            apply_code(code)
            self.add_pending_imports(imports)
            after_insert()
        self._on_open_dependency(_receive)

    def add_pending_imports(self, headers: list) -> None:
        """Mémorise les en-têtes C requis par les appels de dépendance
        insérés (ex. "stdlib.h" pour system(), voir BACKEND_C_SYSTEM),
        pour écriture réelle par l'appelant au moment d'« Enregistrer » —
        jamais écrits immédiatement ici, même principe que
        LogicEditorWidget.add_pending_imports (l'utilisateur peut encore
        Annuler tant que le corps n'est pas lui-même sauvegardé)."""
        for header in headers or []:
            if header and header not in self.pending_imports:
                self.pending_imports.append(header)
        self._refresh_imports_banner()

    def _refresh_imports_banner(self) -> None:
        if not self.pending_imports:
            self._imports_banner.set_visible(False)
            self._imports_banner.set_label("")
            return
        lines = "\n".join(f"#include <{h}>" for h in self.pending_imports)
        self._imports_banner.set_label(
            t("widgets/native_editor_widget.py:g:659:12") + lines)
        self._imports_banner.set_visible(True)
