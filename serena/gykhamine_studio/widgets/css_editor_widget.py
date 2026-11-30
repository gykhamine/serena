"""Éditeur visuel d'un bloc CSS isolé — Serena
=================================================================
§ suite à l'échange du 13/09/2026 : les blocs css_selector/css_at_*
(corps entre accolades) et css_property/css_variable (déclaration seule)
s'éditent désormais EN MÉMOIRE + bouton Enregistrer, exactement comme les
blocs Python/JS/C — plus de réouverture du Constructeur de Templates pour
un simple bloc CSS (voir css_ir.py pour le parsing/la reconstruction du
texte, réutilisé tel quel, aucune logique dupliquée ici).

Le bouton "🧩 Propriété CSS" réouvre le MÊME catalogue que le Constructeur
de Templates (widgets/css_catalog.py, catégorie → propriété → valeurs
prédéfinies) — jamais un second catalogue, jamais de nom de propriété
tapé à la main pour ce chemin-là. La saisie libre reste possible ligne
par ligne (comme n'importe quel "leaf" ailleurs dans l'app) pour tout ce
qui dépasse une simple déclaration (règle imbriquée dans une at-rule,
commentaire...).
"""
from __future__ import annotations
from ..i18n import t

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw

from .. import css_ir
from . import css_catalog
from .nocode.syntax_entry import NoCodeSyntaxEntry


def open_css_property_picker(parent_window, on_apply, initial_prop: str = "", initial_value: str = ""):
    """Popover catégorie → propriété → valeurs prédéfinies, MÊME UX que
    l'onglet « 🎯 Sélecteurs CSS » du Constructeur de Templates
    (django_templates_dialog._populate_css_selectors_box) — simplement
    sans écriture disque : `on_apply(prop, value)` reçoit le résultat."""
    by_cat = css_catalog.catalog_by_category()
    win = Gtk.Window(transient_for=parent_window if isinstance(parent_window, Gtk.Window) else None)
    win.set_modal(True)
    win.set_default_size(420, 420)
    win.set_title(t("widgets/css_editor_widget.py:39:19"))
    win.set_decorated(False)  # plus d'en-tête : ✕/Échap via config
    from ..config import bind_window_close_controls, _install_failsafe_close_bar
    bind_window_close_controls(win)
    _install_failsafe_close_bar(win)

    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_top(12); box.set_margin_bottom(12)
    box.set_margin_start(12); box.set_margin_end(12)
    win.set_child(box)

    cat_dd = Gtk.DropDown(model=Gtk.StringList.new(css_catalog.categories_affichees()))
    prop_dd = Gtk.DropDown()
    doc_lbl = Gtk.Label(xalign=0, wrap=True, selectable=True, visible=False)
    presets_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
    presets_box.set_halign(Gtk.Align.START)
    value_entry = Gtk.Entry(hexpand=True, text=initial_value)

    def _clear_box(b: Gtk.Box):
        c = b.get_first_child()
        while c:
            n = c.get_next_sibling()
            b.remove(c)
            c = n

    def _current_props() -> list:
        cat = css_catalog.CATEGORIES[cat_dd.get_selected()]
        return by_cat.get(cat, [])

    def _refresh_explain(*_a):
        props = _current_props()
        idx = prop_dd.get_selected()
        _clear_box(presets_box)
        if not props or idx is None or idx >= len(props) or idx < 0:
            doc_lbl.set_visible(False)
            return
        entry = props[idx]
        doc_lbl.set_label(entry.doc_url)
        for preset in entry.presets:
            pbtn = Gtk.Button(label=preset, css_classes=["flat"])
            pbtn.connect("clicked", lambda _b, v=preset: value_entry.set_text(v))
            presets_box.append(pbtn)
        if not value_entry.get_text() and entry.presets:
            value_entry.set_text(entry.presets[0])

    def _refresh_property_model(*_a):
        props = _current_props()
        names = [p.prop for p in props] or [t("widgets/catalogues:aucune:propriete")]
        prop_dd.set_model(Gtk.StringList.new(names))
        if initial_prop and initial_prop in names:
            prop_dd.set_selected(names.index(initial_prop))
        else:
            prop_dd.set_selected(0)
        _refresh_explain()

    # Pré-sélectionne la catégorie de initial_prop, si connue.
    if initial_prop:
        found = css_catalog.get_property(initial_prop)
        if found:
            cat_idx = css_catalog.CATEGORIES.index(found.category) if found.category in css_catalog.CATEGORIES else 0
            cat_dd.set_selected(cat_idx)

    cat_dd.connect("notify::selected", _refresh_property_model)
    prop_dd.connect("notify::selected", _refresh_explain)
    _refresh_property_model()

    box.append(Gtk.Label(label=t("widgets/css_editor_widget.py:101:32"), xalign=0))
    box.append(cat_dd)
    box.append(Gtk.Label(label=t("widgets/css_editor_widget.py:103:32"), xalign=0))
    box.append(prop_dd)
    doc_btn = Gtk.Button(icon_name="help-contents-symbolic", halign=Gtk.Align.START)
    doc_btn.set_tooltip_text(t("widgets/css_editor_widget.py:106:30"))
    doc_btn.connect("clicked", lambda *_a: doc_lbl.set_visible(not doc_lbl.get_visible()))
    box.append(doc_btn)
    box.append(doc_lbl)
    box.append(Gtk.Label(label=t("widgets/css_editor_widget.py:110:32"), xalign=0, css_classes=["dim-label"]))
    box.append(presets_box)
    box.append(Gtk.Label(label=t("widgets/css_editor_widget.py:112:32"), xalign=0))
    box.append(value_entry)

    apply_btn = Gtk.Button(icon_name="emblem-ok-symbolic", css_classes=["suggested-action"], halign=Gtk.Align.END)
    apply_btn.set_tooltip_text(t("widgets/css_editor_widget.py:116:32"))

    def _on_apply(*_a):
        props = _current_props()
        idx = prop_dd.get_selected()
        if not props or idx is None or idx >= len(props) or idx < 0:
            win.close(); return
        prop = props[idx].prop
        value = value_entry.get_text().strip() or (props[idx].presets[0] if props[idx].presets else "")
        on_apply(prop, value)
        win.close()

    apply_btn.connect("clicked", _on_apply)
    box.append(apply_btn)
    win.present()


class CssEditorWidget(Gtk.Box):
    """kind="body" — corps d'un css_selector/css_at_* (liste de
    déclarations/règles imbriquées top-level). Contrat identique à
    LogicEditorWidget/JsEditorWidget/NativeEditorWidget : construit avec
    ``nodes`` (liste de css_ir.CssNode), ``get_nodes()`` renvoie la liste
    éditée — block_card.py se charge de la régénération du texte complet
    via css_ir.render_indented_body, comme pour les autres langages."""

    def __init__(self, nodes=None, **_kw):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.nodes = nodes if nodes is not None else []
        scroller = Gtk.ScrolledWindow(vexpand=True)
        self.list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        scroller.set_child(self.list_box)
        self.append(scroller)
        self._rebuild_rows()

    def _row_text(self, node: css_ir.CssNode) -> str:
        if node.kind == "decl":
            return f"{node.prop}: {node.value};"
        return node.raw

    def _rebuild_rows(self):
        child = self.list_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.list_box.remove(child)
            child = nxt
        for i, node in enumerate(self.nodes):
            self.list_box.append(self._row_for(i, node))
        self.list_box.append(self._add_bar())

    def _row_for(self, index: int, node: css_ir.CssNode) -> Gtk.Widget:
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        if node.kind == "decl":
            # §correctif « ligne CSS en texte brut » : plus de champ unique
            # "prop: value;" à taper/relire comme une chaîne — la propriété
            # ne se choisit plus que via le catalogue (jamais tapée), seule
            # la valeur reste un champ libre assisté par les préréglages du
            # catalogue (même principe que open_css_property_picker, mais
            # affiché en ligne plutôt qu'en popup séparée).
            row.append(self._decl_row(index, node))
        else:
            entry = Gtk.Entry(text=self._row_text(node), hexpand=True)
            entry.set_tooltip_text(t("widgets/css_editor_widget.py:177:36"))
            entry.connect("changed", lambda w, i=index: self._on_edit(i, w))
            row.append(entry)
        up_btn = Gtk.Button(icon_name="go-up-symbolic", css_classes=["flat"])
        up_btn.set_tooltip_text(t("widgets/css_editor_widget.py:tip_up"))
        up_btn.connect("clicked", lambda w, i=index: self._move(i, -1))
        down_btn = Gtk.Button(icon_name="go-down-symbolic", css_classes=["flat"])
        down_btn.set_tooltip_text(t("widgets/css_editor_widget.py:tip_down"))
        down_btn.connect("clicked", lambda w, i=index: self._move(i, 1))
        del_btn = Gtk.Button(icon_name="user-trash-symbolic", css_classes=["flat"])
        del_btn.set_tooltip_text(t("widgets/css_editor_widget.py:185:34"))
        del_btn.connect("clicked", lambda w, i=index: self._delete(i))
        row.append(up_btn); row.append(down_btn); row.append(del_btn)
        return row

    def _decl_row(self, index: int, node: css_ir.CssNode) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        prop_btn = Gtk.Button(label=node.prop or t("widgets/css_editor_widget.py:g:197:49"), hexpand=False)
        prop_btn.add_css_class("flat")
        prop_btn.set_tooltip_text(t("widgets/css_editor_widget.py:194:35"))
        prop_btn.connect("clicked", lambda w, i=index: self._pick(i))
        box.append(prop_btn)
        box.append(Gtk.Label(label=":"))
        value_entry = Gtk.Entry(text=node.value, hexpand=True)
        value_entry.set_tooltip_text(t("widgets/css_editor_widget.py:199:38"))
        value_entry.connect("changed", lambda w, i=index: self._on_value_edit(i, w))
        box.append(value_entry)
        # Préréglages en ligne (mêmes valeurs que le catalogue popover),
        # pour poser la valeur en un clic sans taper de texte.
        found = css_catalog.get_property(node.prop) if node.prop else None
        if found and found.presets:
            for preset in found.presets[:4]:
                pbtn = Gtk.Button(label=preset, css_classes=["flat"])
                pbtn.connect("clicked", lambda w, v=preset, e=value_entry: e.set_text(v))
                box.append(pbtn)
        return box

    def _add_bar(self) -> Gtk.Widget:
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        add_btn = Gtk.Button(icon_name="list-add-symbolic", css_classes=["flat"])
        add_btn.set_tooltip_text(t("widgets/css_editor_widget.py:215:34"))
        add_btn.connect("clicked", lambda w: self._insert_blank())
        bar.append(add_btn)
        pick_btn = Gtk.Button(icon_name="view-grid-symbolic", css_classes=["flat"])
        pick_btn.set_tooltip_text(t("widgets/css_editor_widget.py:219:35"))
        pick_btn.connect("clicked", lambda w: self._pick_new())
        bar.append(pick_btn)
        return bar

    # -- édition texte libre : reparse la ligne au moment de la lecture
    #    (get_nodes), exactement comme un "leaf" Python est revalidé par
    #    ast au moment de l'enregistrement — jamais de synchro live
    #    prop/value séparée qui pourrait diverger du texte affiché.
    def _on_edit(self, index: int, widget):
        text = widget.get_text()
        parsed = css_ir.parse_block(text)
        self.nodes[index] = parsed[0] if len(parsed) == 1 else css_ir.CssNode(kind="raw", raw=text)

    def _on_value_edit(self, index: int, widget):
        node = self.nodes[index]
        if node.kind == "decl":
            node.value = widget.get_text()

    def _pick(self, index: int):
        current = self.nodes[index]
        def _apply(prop, value):
            if current.kind == "decl":
                current.prop = prop
                current.value = value
            else:
                self.nodes[index] = css_ir.new_decl(prop, value)
            self._rebuild_rows()
        open_css_property_picker(
            self.get_root(), _apply,
            initial_prop=current.prop if current.kind == "decl" else "",
            initial_value=current.value if current.kind == "decl" else "",
        )

    def _pick_new(self):
        def _apply(prop, value):
            self.nodes.append(css_ir.new_decl(prop, value))
            self._rebuild_rows()
        open_css_property_picker(self.get_root(), _apply)

    def _move(self, index: int, direction: int):
        j = index + direction
        if 0 <= index < len(self.nodes) and 0 <= j < len(self.nodes):
            self.nodes[index], self.nodes[j] = self.nodes[j], self.nodes[index]
        self._rebuild_rows()

    def _delete(self, index: int):
        if 0 <= index < len(self.nodes):
            del self.nodes[index]
        self._rebuild_rows()

    def _insert_blank(self):
        self.nodes.append(css_ir.new_decl("", ""))
        self._rebuild_rows()

    def get_nodes(self):
        return self.nodes


class CssDeclarationWidget(Gtk.Box):
    """kind="whole" — bloc css_property/css_variable : LE bloc entier est
    une seule déclaration (comme NativeStructClassWidget pour une classe
    C/C++). Contrat : ``CssDeclarationWidget(node)``, ``get_node()``."""

    def __init__(self, node, **_kw):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.node = node if node is not None else css_ir.new_decl()
        self._box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.append(self._box)
        self._rebuild()

    def _rebuild(self):
        # §correctif « ligne CSS en texte brut » (réplique du bloc de
        # déclarations, voir CssEditorWidget._decl_row) : la propriété ne
        # se choisit plus que par le catalogue, seule la valeur reste un
        # champ libre assisté par les préréglages.
        child = self._box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._box.remove(child)
            child = nxt
        if self.node.kind != "decl":
            self.node = css_ir.new_decl()
        prop_btn = Gtk.Button(label=self.node.prop or t("widgets/css_editor_widget.py:g:307:54"))
        prop_btn.add_css_class("flat")
        prop_btn.set_tooltip_text(t("widgets/css_editor_widget.py:304:35"))
        prop_btn.connect("clicked", self._pick)
        self._box.append(prop_btn)
        self._box.append(Gtk.Label(label=":"))
        value_entry = Gtk.Entry(text=self.node.value, hexpand=True)
        value_entry.set_tooltip_text(t("widgets/css_editor_widget.py:309:38"))
        value_entry.connect("changed", self._on_value_edit)
        self._box.append(value_entry)
        found = css_catalog.get_property(self.node.prop) if self.node.prop else None
        if found and found.presets:
            for preset in found.presets[:4]:
                pbtn = Gtk.Button(label=preset, css_classes=["flat"])
                pbtn.connect("clicked", lambda w, v=preset, e=value_entry: e.set_text(v))
                self._box.append(pbtn)

    def _on_value_edit(self, widget):
        self.node.value = widget.get_text()

    def _pick(self, *_a):
        current = self.node
        def _apply(prop, value):
            self.node.prop = prop
            self.node.value = value
            self._rebuild()
        open_css_property_picker(
            self.get_root(), _apply,
            initial_prop=current.prop if current.kind == "decl" else "",
            initial_value=current.value if current.kind == "decl" else "",
        )

    def get_node(self):
        return self.node
