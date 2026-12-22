"""Éditeur visuel EN ARBRE du contenu HTML/DTL — Serena
=================================================================
§ suite du 15/09/2026 : dernier morceau manquant du constructeur no-code
de templates — jusqu'ici, le CONTENU d'une balise isolée (widgets/
html_editor_widget.HtmlElementWidget.content_view) restait un simple
Gtk.TextView (texte libre), alors que le corps d'une fonction Python/C
est depuis longtemps un arbre de nœuds manipulables (logic_editor_widget/
native_editor_widget). Ce module comble l'écart pour le HTML/DTL, avec le
MÊME patron exact : ``HtmlContentLevel`` (récursif, un niveau = une liste
de html_ir.ContentNode frères) + ``HtmlContentEditorWidget`` (racine,
scroller + premier niveau) — toute la logique de parsing/régénération de
texte reste dans html_ir.py (parse_content/render_content), ce widget
n'est qu'une vue GTK dessus, sans aperçu séparé (comme les autres
éditeurs no-code "whole").

Les formulaires d'insertion existants ne sont PAS dupliqués : le choix
d'une balise HTML réutilise widgets.html_editor_widget.open_html_tag_picker
(même catalogue html_catalog.py, même popover) et le choix d'un tag
Django réutilise widgets.django_tag_catalog (catalogue déjà utilisé par
le Constructeur de Templates, widgets/django_templates_dialog.py) —
seule la mécanique d'INSERTION change (dans un ContentNode en mémoire ici,
au lieu d'une écriture chirurgicale sur disque là-bas)."""
from __future__ import annotations
from ..i18n import t, tf, t_const
from ..popover_borne import borner_popover
from .nocode.node_row import ranger_actions_sous

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from .. import html_ir
from ..ui_icons import set_icon_label
from . import html_catalog, django_tag_catalog
from .html_editor_widget import open_html_tag_picker, open_html_attr_picker
from .nocode.syntax_entry import NoCodeSyntaxEntry
from .nocode.content_editor import ContentSourceEditor
from .nocode.syntax_palette import colorier_element, mot_cle

_KIND_ICON = {
    "element": "🏷️", "django_block": "🔀", "django_tag": "🧬",
    "var": "🔤", "comment": "💬", "text": "📝",
}

# Tags Django conteneurs proposés à l'insertion — sous-ensemble ATOMIQUE
# de widgets/django_tag_catalog.py (pas les variantes combinées "if / else"
# ou "for / empty" du catalogue, qui n'existent que pour pré-remplir un
# gabarit texte : ici une branche s'ajoute après coup avec son propre
# bouton "＋ Sinon"/"＋ Vide", comme "＋ Ajouter Sinon" dans
# native_editor_widget.py). Le libellé/l'explication viennent du
# catalogue existant (django_tag_catalog.get_tag) — jamais retapés ici.
_DJANGO_CONTAINERS = [
    ("if", "condition"), ("for", "item in iterable"), ("block", "nom_du_bloc"),
    ("with", "nom=valeur"), ("autoescape", "on"), ("filter", "filtre"),
    ("spaceless", ""), ("verbatim", ""), ("comment", ""),
    ("ifchanged", ""), ("regroup", "iterable by attribut as groupes"),
]
# Tags Django auto-portés (sans corps) proposés à l'insertion.
_DJANGO_SELF_CLOSING = [
    ("include", '"fragment.html"'), ("csrf_token", ""), ("url", "'nom_de_vue'"),
    ("static", '"chemin/vers/fichier"'), ("load", "nom_librairie"), ("now", '"DATE_FORMAT"'),
    ("cycle", '"a" "b"'), ("firstof", "var1 var2"), ("widthratio", "valeur max 100"),
    ("templatetag", "openblock"), ("lorem", "2 p"), ("extends", '"base.html"'),
]
_BRANCH_LABEL = {"elif": "SINON SI", "else": "SINON", "empty": "SI VIDE"}
_BRANCH_ADD_LABEL = {"elif": "Ajouter Sinon si", "else": "Ajouter Sinon", "empty": "Ajouter Si vide"}


def open_django_tag_picker(parent_window, on_apply):
    """Popover catégorie(conteneur/auto-porté) -> tag Django, réutilisant
    les explications/liens de doc de widgets/django_tag_catalog.py (jamais
    un second texte explicatif) — `on_apply(tag, is_container, header)`."""
    win = Gtk.Window(transient_for=parent_window if isinstance(parent_window, Gtk.Window) else None)
    win.set_modal(True)
    win.set_default_size(420, 460)
    win.set_title(t("widgets/html_content_editor_widget.py:71:19"))
    win.set_decorated(False)  # plus d'en-tête : ✕/Échap via config
    from ..config import bind_window_close_controls, _install_failsafe_close_bar
    bind_window_close_controls(win)
    _install_failsafe_close_bar(win)

    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_top(12); box.set_margin_bottom(12)
    box.set_margin_start(12); box.set_margin_end(12)
    win.set_child(box)

    kind_dd = Gtk.DropDown(model=Gtk.StringList.new([t("widgets/html_content_editor_widget.py:g:83:53"), t("widgets/html_content_editor_widget.py:g:83:84")]))
    tag_dd = Gtk.DropDown()
    explain_lbl = Gtk.Label(xalign=0, wrap=True)
    doc_lbl = Gtk.Label(xalign=0, wrap=True, selectable=True, visible=False)

    def _current_entries():
        return _DJANGO_CONTAINERS if kind_dd.get_selected() == 0 else _DJANGO_SELF_CLOSING

    def _refresh_explain(*_a):
        entries = _current_entries()
        idx = tag_dd.get_selected()
        if not entries or idx is None or idx >= len(entries) or idx < 0:
            explain_lbl.set_label(""); doc_lbl.set_visible(False)
            return
        tag_name, _default_header = entries[idx]
        cat_entry = django_tag_catalog.get_tag(tag_name)
        explain_lbl.set_label(cat_entry.explain_t if cat_entry else "")
        doc_lbl.set_label(cat_entry.doc_url if cat_entry else "")

    def _refresh_tag_model(*_a):
        entries = _current_entries()
        tag_dd.set_model(Gtk.StringList.new([t for t, _ in entries]))
        tag_dd.set_selected(0)
        _refresh_explain()

    kind_dd.connect("notify::selected", _refresh_tag_model)
    tag_dd.connect("notify::selected", _refresh_explain)
    _refresh_tag_model()

    box.append(Gtk.Label(label=t("widgets/html_content_editor_widget.py:107:32"), xalign=0))
    box.append(kind_dd)
    box.append(Gtk.Label(label=t("widgets/html_content_editor_widget.py:109:32"), xalign=0))
    box.append(tag_dd)
    box.append(explain_lbl)
    doc_btn = Gtk.Button(icon_name="help-contents-symbolic", halign=Gtk.Align.START)
    doc_btn.set_tooltip_text(t("widgets/html_content_editor_widget.py:113:30"))
    doc_btn.connect("clicked", lambda *_a: doc_lbl.set_visible(not doc_lbl.get_visible()))
    box.append(doc_btn)
    box.append(doc_lbl)

    apply_btn = Gtk.Button(icon_name="emblem-ok-symbolic", css_classes=["suggested-action"], halign=Gtk.Align.END)
    apply_btn.set_tooltip_text(t("widgets/html_content_editor_widget.py:119:32"))

    def _on_apply(*_a):
        entries = _current_entries()
        idx = tag_dd.get_selected()
        if not entries or idx is None or idx >= len(entries) or idx < 0:
            win.close(); return
        tag_name, default_header = entries[idx]
        on_apply(tag_name, kind_dd.get_selected() == 0, default_header)
        win.close()

    apply_btn.connect("clicked", _on_apply)
    box.append(apply_btn)
    win.present()


_INSERTABLE = [
    ("element", "🏷️ Balise HTML…"),
    ("django_container", "🔀 Tag Django (conteneur)…"),
    ("django_tag", t("ui2.050")),
    ("var", "🔤 Variable {{ … }}"),
    ("comment_html", "💬 Commentaire HTML"),
    ("comment_dtl", "💬 Commentaire Django {# #}"),
    ("text", "📝 Texte libre"),
]


class HtmlContentLevel(Gtk.Box):
    """Un niveau (une liste de ContentNode frères) de l'arbre — récursif :
    chaque enfant "element"/"django_block" (corps principal + chaque
    branche elif/else/empty) instancie son propre HtmlContentLevel sur sa
    propre liste, exactement comme NativeEditorLevel/LogicEditorLevel."""

    def __init__(self, nodes: list, on_change=None, depth: int = 0):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.nodes = nodes
        self.on_change = on_change or (lambda: None)
        self.depth = depth
        self.set_margin_start(16 if depth else 0)
        self._rebuild()

    def _notify(self):
        self.on_change()

    def _notify_and_rebuild(self):
        self._rebuild()
        self._notify()

    def _rebuild(self):
        # §même correctif que native_editor_widget.py/logic_editor_widget.py
        # « ajout bloqué hors fin de fichier » : un point d'insertion avant
        # CHAQUE nœud existant, plus celui de fin de niveau.
        child = self.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.remove(child)
            child = nxt
        for i, node in enumerate(self.nodes):
            self.append(self._add_button(i, compact=True))
            self.append(self._row_for(node, i))
        self.append(self._add_button(len(self.nodes)))

    # -- construction d'une ligne pour un ContentNode ------------------------
    def _row_for(self, node, index: int) -> Gtk.Widget:
        wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        wrapper.add_css_class("logic-node-box")

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        header.append(Gtk.Label(label=_KIND_ICON.get(node.kind, "▫️")))

        if node.kind == "text":
            entry = ContentSourceEditor(node.text, min_lines=2)
            entry.set_tooltip_text(t("widgets/html_content_editor_widget.py:190:78"))
            entry.connect("changed", lambda w, n=node: self._on_text_edited(n, w))
            header.append(entry)
        elif node.kind == "comment":
            style_lbl = "<!-- -->" if node.comment_style != "dtl" else "{# #}"
            header.append(Gtk.Label(label=style_lbl))
            entry = ContentSourceEditor(node.text, min_lines=1)
            entry.connect("changed", lambda w, n=node: self._on_comment_edited(n, w))
            header.append(entry)
        elif node.kind == "var":
            header.append(Gtk.Label(label="{{"))
            entry = colorier_element(Gtk.Entry(text=node.header, hexpand=True), "variable")
            entry.set_tooltip_text(t("widgets/html_content_editor_widget.py:202:36"))
            entry.connect("changed", lambda w, n=node: self._on_header_edited(n, w))
            header.append(entry)
            header.append(Gtk.Label(label="}}"))
        elif node.kind == "django_tag":
            header.append(mot_cle("{% " + node.tag))
            entry = Gtk.Entry(text=node.header, hexpand=True)
            entry.connect("changed", lambda w, n=node: self._on_header_edited(n, w))
            header.append(entry)
            header.append(Gtk.Label(label="%}"))
        elif node.kind == "django_block":
            header.append(mot_cle("{% " + node.tag))
            entry = Gtk.Entry(text=node.header, hexpand=True)
            entry.set_tooltip_text(t("widgets/html_content_editor_widget.py:215:36"))
            entry.connect("changed", lambda w, n=node: self._on_header_edited(n, w))
            header.append(entry)
            header.append(Gtk.Label(label="%}"))
        elif node.kind == "element":
            tag_entry = colorier_element(Gtk.Entry(text=node.tag, width_chars=10), "function")
            tag_entry.connect("changed", lambda w, n=node: self._on_tag_edited(n, w))
            header.append(Gtk.Label(label="<"))
            header.append(tag_entry)
            attrs_btn = Gtk.MenuButton(icon_name="document-properties-symbolic")
            attrs_btn.set_tooltip_text(tf("widgets/html_content_editor_widget.py:226:41", len(node.attrs)) if node.attrs else t("ui3.021"))
            attrs_btn.set_popover(self._attrs_popover(node))
            header.append(attrs_btn)
            pick_btn = Gtk.Button(icon_name="view-grid-symbolic", css_classes=["flat"])
            pick_btn.set_tooltip_text(t("widgets/html_content_editor_widget.py:229:39"))
            pick_btn.connect("clicked", lambda *_a, n=node: self._pick_element_tag(n))
            header.append(pick_btn)
            header.append(Gtk.Label(label=">", hexpand=True))

        up_btn = Gtk.Button(icon_name="go-up-symbolic", css_classes=["flat"])
        up_btn.set_tooltip_text(t("widgets/html_content_editor_widget.py:235:33"))
        up_btn.connect("clicked", lambda w, i=index: self._move(i, -1))
        down_btn = Gtk.Button(icon_name="go-down-symbolic", css_classes=["flat"])
        down_btn.set_tooltip_text(t("widgets/html_content_editor_widget.py:238:35"))
        down_btn.connect("clicked", lambda w, i=index: self._move(i, 1))
        del_btn = Gtk.Button(icon_name="user-trash-symbolic", css_classes=["flat"])
        del_btn.set_tooltip_text(t("widgets/html_content_editor_widget.py:241:34"))
        del_btn.connect("clicked", lambda w, i=index: self._delete(i))
        header.append(up_btn); header.append(down_btn); header.append(del_btn)
        wrapper.append(header)
        ranger_actions_sous(wrapper, header)   # boutons sous l'élément (pas au coin droit)

        # -- corps récursif (élément / bloc Django) --------------------------
        if node.kind == "element" and not node.void:
            body_level = HtmlContentLevel(node.children, self._notify, self.depth + 1)
            wrapper.append(body_level)
        elif node.kind == "django_block":
            body_level = HtmlContentLevel(node.children, self._notify, self.depth + 1)
            wrapper.append(body_level)
            for allowed in html_ir.ALLOWED_BRANCHES.get(node.tag, ()):
                existing = [b for b in node.branches if b.keyword == allowed]
                for br in existing:
                    wrapper.append(self._branch_row(node, br))
                if allowed != "else" or not any(b.keyword == "else" for b in node.branches):
                    add_btn = Gtk.Button(css_classes=["flat"])
                    set_icon_label(add_btn, "＋", t_const(_BRANCH_ADD_LABEL.get(allowed, allowed), "widgets/html_content_editor_widget.py"))
                    add_btn.connect("clicked", lambda w, n=node, kw=allowed: self._add_branch(n, kw))
                    wrapper.append(add_btn)

        return wrapper

    def _branch_row(self, node, branch) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        row.append(Gtk.Label(label=t_const(_BRANCH_LABEL.get(branch.keyword, branch.keyword), "widgets/html_content_editor_widget.py")))
        if branch.keyword == "elif":
            entry = Gtk.Entry(text=branch.header, hexpand=True)
            entry.connect("changed", lambda w, b=branch: setattr(b, "header", w.get_text()) or self._notify())
            row.append(entry)
        rm = Gtk.Button(icon_name="user-trash-symbolic", css_classes=["flat"])
        rm.set_tooltip_text(tf("widgets/html_content_editor_widget.py:275:30", branch.keyword))
        rm.connect("clicked", lambda w, n=node, b=branch: self._remove_branch(n, b))
        row.append(rm)
        box.append(row)
        branch_level = HtmlContentLevel(branch.children, self._notify, self.depth + 1)
        box.append(branch_level)
        return box

    def _add_branch(self, node, keyword: str):
        node.branches.append(html_ir.DjangoBranch(keyword=keyword, children=[html_ir.new_text_node("")]))
        self._notify_and_rebuild()

    def _remove_branch(self, node, branch):
        if branch in node.branches:
            node.branches.remove(branch)
        self._notify_and_rebuild()

    # -- attributs d'un élément imbriqué (même popover que le "whole") -------
    def _attrs_popover(self, node) -> Gtk.Popover:
        popover = Gtk.Popover()
        borner_popover(popover)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.set_margin_top(8); box.set_margin_bottom(8)
        box.set_margin_start(8); box.set_margin_end(8)
        for i, attr in enumerate(node.attrs):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            name_e = Gtk.Entry(text=attr.name, width_chars=10)
            name_e.connect("changed", lambda w, n=node, i=i: self._on_attr_name(n, i, w))
            val_e = Gtk.Entry(text=attr.value or "", hexpand=True)
            if attr.name in ("id", "class"):
                genre = "constant" if attr.name == "id" else "string"
                colorier_element(name_e, genre); colorier_element(val_e, genre)
            val_e.connect("changed", lambda w, n=node, i=i: self._on_attr_value(n, i, w))
            del_b = Gtk.Button(icon_name="user-trash-symbolic", css_classes=["flat"])
            del_b.set_tooltip_text(t("widgets/html_content_editor_widget.py:tip_del_attr"))
            del_b.connect("clicked", lambda *_a, n=node, i=i, p=popover: self._del_attr(n, i, p))
            row.append(name_e); row.append(Gtk.Label(label="=")); row.append(val_e); row.append(del_b)
            box.append(row)
        add_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        add_b = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=t("widgets/html_content_editor_widget.py:308:72"), css_classes=["flat"])
        add_b.set_halign(Gtk.Align.START)
        add_b.connect("clicked", lambda *_a, n=node, p=popover: self._add_attr(n, p))
        pick_b = Gtk.Button(icon_name="view-grid-symbolic", css_classes=["flat"])
        pick_b.set_tooltip_text(t("widgets/html_content_editor_widget.py:311:33"))
        pick_b.connect("clicked", lambda *_a, n=node, p=popover: self._pick_attr(n, p))
        add_row.append(add_b); add_row.append(pick_b)
        box.append(add_row)
        popover.set_child(box)
        return popover

    def _on_attr_name(self, node, i, widget):
        if 0 <= i < len(node.attrs):
            node.attrs[i].name = widget.get_text().strip()
        self._notify()

    def _on_attr_value(self, node, i, widget):
        if 0 <= i < len(node.attrs):
            text = widget.get_text()
            node.attrs[i].value = text if text else None
        self._notify()

    def _del_attr(self, node, i, popover):
        if 0 <= i < len(node.attrs):
            del node.attrs[i]
        popover.popdown()
        self._notify_and_rebuild()

    def _add_attr(self, node, popover):
        node.attrs.append(html_ir.HtmlAttr(name="", value=""))
        popover.popdown()
        self._notify_and_rebuild()

    def _pick_attr(self, node, popover):
        def _apply(name, value):
            node.attrs.append(html_ir.HtmlAttr(name=name, value=value))
            self._notify_and_rebuild()
        popover.popdown()
        open_html_attr_picker(self.get_root(), node.tag, _apply)

    def _pick_element_tag(self, node):
        def _apply(tag, attrs_presets):
            node.tag = tag
            node.void = tag.lower() in html_ir.VOID_ELEMENTS
            if node.void:
                node.children = []
            elif not node.children:
                node.children = [html_ir.new_text_node("")]
            if not node.attrs and attrs_presets:
                for name, value in attrs_presets:
                    node.attrs.append(html_ir.HtmlAttr(name=name, value=value or None))
            self._notify_and_rebuild()
        open_html_tag_picker(self.get_root(), _apply, initial_tag=node.tag)

    # -- édition en place ------------------------------------------------------
    def _on_text_edited(self, node, widget):
        node.text = widget.get_text()
        self._notify()

    def _on_comment_edited(self, node, widget):
        node.text = widget.get_text()
        self._notify()

    def _on_header_edited(self, node, widget):
        node.header = widget.get_text()
        self._notify()

    def _on_tag_edited(self, node, widget):
        tag = widget.get_text().strip()
        if tag:
            node.tag = tag
            node.void = tag.lower() in html_ir.VOID_ELEMENTS
        self._notify()

    # -- structure (ajout / suppression / réordonnancement) --------------------
    def _add_button(self, at_index: int, compact: bool = False) -> Gtk.Widget:
        if compact:
            btn = Gtk.MenuButton(icon_name="list-add-symbolic")
            btn.set_tooltip_text(t("widgets/html_content_editor_widget.py:385:34"))
            btn.add_css_class("flat")
            btn.add_css_class("logic-insert-here")
        else:
            btn = Gtk.MenuButton()
            btn.set_icon_name("list-add-symbolic")
            btn.set_tooltip_text(t("widgets/html_content_editor_widget.py:391:34"))
            btn.add_css_class("flat")
        btn.set_halign(Gtk.Align.START)
        popover = Gtk.Popover()
        borner_popover(popover)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for kind, text in _INSERTABLE:
            text = t_const(text, "widgets/html_content_editor_widget.py")
            b = Gtk.Button(label=text, css_classes=["flat"])
            b.connect("clicked", lambda w, k=kind, p=popover, idx=at_index: self._insert(k, p, idx))
            box.append(b)
        popover.set_child(box)
        btn.set_popover(popover)
        return btn

    def _insert(self, kind: str, popover, at_index: int):
        popover.popdown()
        if kind == "text":
            self.nodes.insert(at_index, html_ir.new_text_node(""))
            self._notify_and_rebuild()
        elif kind == "var":
            self.nodes.insert(at_index, html_ir.new_var_node("variable"))
            self._notify_and_rebuild()
        elif kind == "comment_html":
            self.nodes.insert(at_index, html_ir.new_comment_node("html"))
            self._notify_and_rebuild()
        elif kind == "comment_dtl":
            self.nodes.insert(at_index, html_ir.new_comment_node("dtl"))
            self._notify_and_rebuild()
        elif kind == "django_tag":
            def _apply(tag, is_container, header, idx=at_index):
                self.nodes.insert(idx, html_ir.new_django_tag_node(tag, header))
                self._notify_and_rebuild()
            open_django_tag_picker(self.get_root(), lambda t, c, h: _apply(t, c, h) if not c else None)
        elif kind == "django_container":
            def _apply(tag, is_container, header, idx=at_index):
                self.nodes.insert(idx, html_ir.new_django_block_node(tag, header))
                self._notify_and_rebuild()
            open_django_tag_picker(self.get_root(), lambda t, c, h: _apply(t, c, h) if c else None)
        elif kind == "element":
            def _apply(tag, attrs_presets, idx=at_index):
                node = html_ir.new_element_content_node(tag)
                for name, value in attrs_presets:
                    node.attrs.append(html_ir.HtmlAttr(name=name, value=value or None))
                self.nodes.insert(idx, node)
                self._notify_and_rebuild()
            open_html_tag_picker(self.get_root(), _apply)

    def _delete(self, index: int):
        if 0 <= index < len(self.nodes):
            del self.nodes[index]
        self._notify_and_rebuild()

    def _move(self, index: int, direction: int):
        j = index + direction
        if 0 <= index < len(self.nodes) and 0 <= j < len(self.nodes):
            self.nodes[index], self.nodes[j] = self.nodes[j], self.nodes[index]
        self._notify_and_rebuild()


class HtmlContentEditorWidget(Gtk.Box):
    """Widget racine à instancier dans HtmlElementWidget (widgets/
    html_editor_widget.py) à la place du Gtk.TextView de contenu brut —
    même contrat que NativeEditorWidget/LogicEditorWidget : ``get_nodes()``
    renvoie l'arbre à jour (muté en place), prêt pour
    html_ir.render_content."""

    def __init__(self, nodes: list, on_change=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.nodes = nodes
        scroller = Gtk.ScrolledWindow(vexpand=True)
        scroller.set_min_content_height(160)
        self.root_level = HtmlContentLevel(self.nodes, on_change)
        scroller.set_child(self.root_level)
        self.append(scroller)

    def get_nodes(self) -> list:
        return self.nodes
