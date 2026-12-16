"""Éditeur visuel d'une balise HTML isolée — Serena
=================================================================
§ demande du 14/09/2026 : « l'éditeur no-code des blocs de base balise
HTML doivent se construire comme des sélecteurs CSS ... pas besoin de
parcourir et afficher tous les templates, juste comme les blocs CSS.
Clone ce qui existe déjà et refactore-le. »

Avant ce module, un bloc "html_tag" (une balise HTML/Jinja racine déjà
isolée par le parseur, voir parser.py) rouvrait le Constructeur de
Templates ENTIER (django_templates_dialog.DjangoTemplateBuilderDialog :
scan du projet, colonne de tous les templates, arbre structurel complet)
juste pour éditer UNE balise — alors que le bloc contient déjà tout ce
qu'il faut (tag + attributs + contenu), exactement comme un bloc
css_selector contient déjà son sélecteur + ses déclarations.

Ce module édite donc le bloc EN MÉMOIRE (widgets/nocode/registry.py,
kind="whole", family="html", voir html_ir.py pour le parsing/la
reconstruction du texte), écrit via le bouton Enregistrer standard
(on_save_cb) comme les autres langages — plus de réouverture du
Constructeur de Templates pour ce cas.

Le bouton "🧩 Catalogue" réouvre le MÊME catalogue de balises que le
Constructeur de Templates (widgets/html_catalog.py, catégorie → balise →
attributs usuels) — jamais un second catalogue, même principe que
open_css_property_picker dans css_editor_widget.py."""
from __future__ import annotations
from ..i18n import t, tf

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw

from .. import html_ir
from . import html_catalog


def open_html_tag_picker(parent_window, on_apply, initial_tag: str = ""):
    """Popover catégorie → balise, MÊME UX que open_css_property_picker
    (css_editor_widget.py) : `on_apply(tag, attrs_presets)` reçoit le nom
    de balise choisi + ses attributs usuels ([(nom, valeur), ...])."""
    by_cat = html_catalog.catalog_by_category()
    win = Gtk.Window(transient_for=parent_window if isinstance(parent_window, Gtk.Window) else None)
    win.set_modal(True)
    win.set_default_size(420, 460)
    win.set_title(t("widgets/html_editor_widget.py:45:19"))
    win.set_decorated(False)  # plus d'en-tête : ✕/Échap via config
    from ..config import bind_window_close_controls, _install_failsafe_close_bar
    bind_window_close_controls(win)
    _install_failsafe_close_bar(win)

    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_top(12); box.set_margin_bottom(12)
    box.set_margin_start(12); box.set_margin_end(12)
    win.set_child(box)

    cat_dd = Gtk.DropDown(model=Gtk.StringList.new(html_catalog.categories_affichees()))
    tag_dd = Gtk.DropDown()
    doc_lbl = Gtk.Label(xalign=0, wrap=True, selectable=True, visible=False)
    explain_lbl = Gtk.Label(xalign=0, wrap=True)

    def _current_tags() -> list:
        cat = html_catalog.CATEGORIES[cat_dd.get_selected()]
        return by_cat.get(cat, [])

    def _refresh_explain(*_a):
        tags = _current_tags()
        idx = tag_dd.get_selected()
        if not tags or idx is None or idx >= len(tags) or idx < 0:
            doc_lbl.set_visible(False)
            explain_lbl.set_label("")
            return
        entry = tags[idx]
        explain_lbl.set_label(entry.explain_t)
        doc_lbl.set_label(entry.doc_url)

    def _refresh_tag_model(*_a):
        tags = _current_tags()
        names = [e.tag for e in tags] or [t("widgets/catalogues:aucune:balise")]
        tag_dd.set_model(Gtk.StringList.new(names))
        if initial_tag and initial_tag in names:
            tag_dd.set_selected(names.index(initial_tag))
        else:
            tag_dd.set_selected(0)
        _refresh_explain()

    # Pré-sélectionne la catégorie de initial_tag, si connue.
    if initial_tag:
        found = html_catalog.get_tag(initial_tag)
        if found:
            cat_idx = (html_catalog.CATEGORIES.index(found.category)
                       if found.category in html_catalog.CATEGORIES else 0)
            cat_dd.set_selected(cat_idx)

    cat_dd.connect("notify::selected", _refresh_tag_model)
    tag_dd.connect("notify::selected", _refresh_explain)
    _refresh_tag_model()

    box.append(Gtk.Label(label=t("widgets/html_editor_widget.py:94:32"), xalign=0))
    box.append(cat_dd)
    box.append(Gtk.Label(label=t("widgets/html_editor_widget.py:96:32"), xalign=0))
    box.append(tag_dd)
    box.append(explain_lbl)
    doc_btn = Gtk.Button(icon_name="help-contents-symbolic", halign=Gtk.Align.START)
    doc_btn.set_tooltip_text(t("widgets/html_editor_widget.py:100:30"))
    doc_btn.connect("clicked", lambda *_a: doc_lbl.set_visible(not doc_lbl.get_visible()))
    box.append(doc_btn)
    box.append(doc_lbl)

    apply_btn = Gtk.Button(icon_name="emblem-ok-symbolic", css_classes=["suggested-action"], halign=Gtk.Align.END)
    apply_btn.set_tooltip_text(t("widgets/html_editor_widget.py:106:32"))

    def _on_apply(*_a):
        tags = _current_tags()
        idx = tag_dd.get_selected()
        if not tags or idx is None or idx >= len(tags) or idx < 0:
            win.close(); return
        entry = tags[idx]
        on_apply(entry.tag, list(entry.attrs))
        win.close()

    apply_btn.connect("clicked", _on_apply)
    box.append(apply_btn)
    win.present()


def open_html_attr_picker(parent_window, tag: str, on_apply,
                           initial_name: str = "", initial_value: str = ""):
    """Popover d'attributs usuels pour LA balise déjà choisie
    (html_catalog.HtmlTagDef.attrs) — pendant du sélecteur de présets CSS
    (css_catalog.PropertyDef.presets), mais scopé à la balise courante
    plutôt qu'à une catégorie CSS."""
    entry = html_catalog.get_tag(tag)
    presets = entry.attrs if entry else []

    win = Gtk.Window(transient_for=parent_window if isinstance(parent_window, Gtk.Window) else None)
    win.set_modal(True)
    win.set_default_size(360, 420)
    win.set_title(tf("widgets/html_editor_widget.py:135:20", tag))
    win.set_decorated(False)  # plus d'en-tête : ✕/Échap via config
    from ..config import bind_window_close_controls, _install_failsafe_close_bar
    bind_window_close_controls(win)
    _install_failsafe_close_bar(win)

    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_top(12); box.set_margin_bottom(12)
    box.set_margin_start(12); box.set_margin_end(12)
    win.set_child(box)

    name_entry = Gtk.Entry(hexpand=True, text=initial_name)
    value_entry = Gtk.Entry(hexpand=True, text=initial_value)

    if presets:
        box.append(Gtk.Label(label=t("widgets/html_editor_widget.py:145:36"), xalign=0,
                              css_classes=["dim-label"]))
        presets_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        presets_box.set_halign(Gtk.Align.START)
        for pname, pval in presets:
            pbtn = Gtk.Button(label=pname, css_classes=["flat"])
            pbtn.connect("clicked", lambda _b, n=pname, v=pval: (
                name_entry.set_text(n), value_entry.set_text(v)))
            presets_box.append(pbtn)
        box.append(presets_box)

    # § 15/09/2026 « catalogue HTML exhaustif » : attributs UNIVERSELS
    # (html_catalog.GLOBAL_ATTRS) — toujours proposés, quelle que soit la
    # balise, en plus de ses présets spécifiques ci-dessus (jamais à leur
    # place : une balise <img> garde ses présets src/alt/loading ET peut
    # recevoir id/class/aria-*...).
    box.append(Gtk.Label(label=t("widgets/html_editor_widget.py:161:32"), xalign=0,
                          css_classes=["dim-label"]))
    global_scroll = Gtk.ScrolledWindow()
    global_scroll.set_max_content_height(120)
    global_scroll.set_propagate_natural_height(True)
    global_flow = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    row = None
    for i, (gname, gval) in enumerate(html_catalog.GLOBAL_ATTRS):
        if i % 3 == 0:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            global_flow.append(row)
        gbtn = Gtk.Button(label=gname, css_classes=["flat"])
        gbtn.connect("clicked", lambda _b, n=gname, v=gval: (
            name_entry.set_text(n), value_entry.set_text(v)))
        row.append(gbtn)
    global_scroll.set_child(global_flow)
    box.append(global_scroll)

    box.append(Gtk.Label(label=t("widgets/html_editor_widget.py:179:32"), xalign=0))
    box.append(name_entry)
    box.append(Gtk.Label(
        label=t("widgets/html_editor_widget.py:182:15"),
        xalign=0, css_classes=["dim-label"], wrap=True))
    box.append(value_entry)

    apply_btn = Gtk.Button(icon_name="emblem-ok-symbolic", css_classes=["suggested-action"], halign=Gtk.Align.END)
    apply_btn.set_tooltip_text(t("widgets/html_editor_widget.py:187:32"))

    def _on_apply(*_a):
        name = name_entry.get_text().strip()
        if not name:
            win.close(); return
        value = value_entry.get_text()
        on_apply(name, value if value else None)
        win.close()

    apply_btn.connect("clicked", _on_apply)
    box.append(apply_btn)
    win.present()


class HtmlElementWidget(Gtk.Box):
    """kind="whole" — balise HTML isolée (bloc "html_tag"). Contrat
    identique à CssDeclarationWidget/NativeStructClassWidget :
    ``HtmlElementWidget(node)``, ``get_node()`` renvoie le noeud édité —
    block_card.py se charge de la régénération du texte complet via
    html_ir.render_element (voir _open_nocode_whole_dialog)."""

    def __init__(self, node=None, **_kw):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.node = node if node is not None else html_ir.new_element()

        # ── Balise ────────────────────────────────────────────────────
        tag_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.tag_entry = Gtk.Entry(text=self.node.tag, hexpand=True)
        self.tag_entry.add_css_class("gy-el-function")
        self.tag_entry.connect("changed", self._on_tag_changed)
        tag_row.append(Gtk.Label(label="<"))
        tag_row.append(self.tag_entry)
        tag_row.append(Gtk.Label(label=">"))
        pick_btn = Gtk.Button( icon_name="view-grid-symbolic")
        pick_btn.set_tooltip_text(t("widgets/html_editor_widget.py:221:35"))
        pick_btn.connect("clicked", self._pick_tag)
        tag_row.append(pick_btn)
        self.append(tag_row)

        # ── Attributs ─────────────────────────────────────────────────
        self.append(Gtk.Label(label=t("widgets/html_editor_widget.py:227:37"), xalign=0, css_classes=["control-section-title"]))
        self.attrs_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.append(self.attrs_box)
        self._rebuild_attrs()

        # ── Contenu ───────────────────────────────────────────────────
        # Masqué pour les balises auto-fermantes/void (img, br, input...)
        # — même règle que le formulaire d'insertion du Constructeur de
        # Templates (html_catalog.HtmlTagDef.void).
        # § 15/09/2026 : le contenu n'est plus un Gtk.TextView de texte
        # libre — html_ir.parse_content le transforme en arbre de
        # ContentNode (éléments imbriqués, blocs Django if/for/..., texte,
        # variables, commentaires), édité par
        # widgets.html_content_editor_widget.HtmlContentEditorWidget, MÊME
        # philosophie que le corps d'une fonction Python/C (arbre de
        # nœuds, jamais du texte plat) — voir l'en-tête de html_ir.py pour
        # le détail du parseur/rendu. Import différé (dépendance
        # circulaire : html_content_editor_widget importe déjà
        # open_html_tag_picker/open_html_attr_picker DE ce module-ci, même
        # patron que native_editor_widget.py -> native_struct_class_widget.py).
        from .html_content_editor_widget import HtmlContentEditorWidget
        self.content_label = Gtk.Label(label=t("widgets/html_editor_widget.py:248:46"), xalign=0, css_classes=["control-section-title"])
        self.append(self.content_label)
        self._content_nodes = html_ir.parse_content(self.node.content)
        self.content_editor = HtmlContentEditorWidget(self._content_nodes)
        self.append(self.content_editor)
        self._update_content_visibility()

    # ── Balise ────────────────────────────────────────────────────────
    def _on_tag_changed(self, widget):
        self.node.tag = widget.get_text().strip() or self.node.tag
        self.node.void = self.node.tag.lower() in html_ir.VOID_ELEMENTS
        self._update_content_visibility()

    def _pick_tag(self, *_a):
        def _apply(tag, attrs_presets):
            self.tag_entry.set_text(tag)
            self.node.void = tag.lower() in html_ir.VOID_ELEMENTS
            if not self.node.attrs and attrs_presets:
                for name, value in attrs_presets:
                    self.node.attrs.append(html_ir.HtmlAttr(name=name, value=value or None))
                self._rebuild_attrs()
            self._update_content_visibility()
        open_html_tag_picker(self.get_root(), _apply, initial_tag=self.node.tag)

    def _update_content_visibility(self):
        show = not self.node.void
        self.content_label.set_visible(show)
        self.content_editor.set_visible(show)

    # ── Attributs ─────────────────────────────────────────────────────
    def _rebuild_attrs(self):
        child = self.attrs_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.attrs_box.remove(child)
            child = nxt
        for i, attr in enumerate(self.node.attrs):
            self.attrs_box.append(self._attr_row(i, attr))
        add_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        add_btn = Gtk.Button(icon_name="list-add-symbolic", css_classes=["flat"])
        add_btn.set_tooltip_text(t("widgets/html_editor_widget.py:288:34"))
        add_btn.connect("clicked", lambda *_: self._add_attr())
        add_row.append(add_btn)
        pick_btn = Gtk.Button(icon_name="view-grid-symbolic", css_classes=["flat"])
        pick_btn.set_tooltip_text(t("widgets/html_editor_widget.py:292:35"))
        pick_btn.connect("clicked", lambda *_: self._pick_attr())
        add_row.append(pick_btn)
        self.attrs_box.append(add_row)

    def _attr_row(self, index: int, attr) -> Gtk.Widget:
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        name_entry = Gtk.Entry(text=attr.name, width_chars=14)
        name_entry.connect("changed", lambda w, i=index: self._on_attr_name(i, w))
        value_entry = Gtk.Entry(text=attr.value or "", hexpand=True,
                                 placeholder_text=t("widgets/html_editor_widget.py:302:51"))
        if attr.name in ("id", "class"):
            for champ in (name_entry, value_entry):
                champ.add_css_class("gy-el-constant" if attr.name == "id" else "gy-el-string")
        value_entry.connect("changed", lambda w, i=index: self._on_attr_value(i, w))
        row.append(name_entry)
        row.append(Gtk.Label(label="="))
        row.append(value_entry)
        del_btn = Gtk.Button(icon_name="user-trash-symbolic", css_classes=["flat"])
        del_btn.set_tooltip_text(t("widgets/html_editor_widget.py:308:34"))
        del_btn.connect("clicked", lambda *_a, i=index: self._delete_attr(i))
        row.append(del_btn)
        return row

    def _on_attr_name(self, index: int, widget):
        if 0 <= index < len(self.node.attrs):
            self.node.attrs[index].name = widget.get_text().strip()

    def _on_attr_value(self, index: int, widget):
        if 0 <= index < len(self.node.attrs):
            text = widget.get_text()
            self.node.attrs[index].value = text if text else None

    def _delete_attr(self, index: int):
        if 0 <= index < len(self.node.attrs):
            del self.node.attrs[index]
        self._rebuild_attrs()

    def _add_attr(self):
        self.node.attrs.append(html_ir.HtmlAttr(name="", value=""))
        self._rebuild_attrs()

    def _pick_attr(self):
        def _apply(name, value):
            self.node.attrs.append(html_ir.HtmlAttr(name=name, value=value))
            self._rebuild_attrs()
        open_html_attr_picker(self.get_root(), self.node.tag, _apply)

    # ── Contrat kind="whole" ─────────────────────────────────────────
    def get_node(self):
        # § 15/09/2026 : régénère le texte du contenu depuis l'arbre
        # (html_ir.render_content), plus depuis un buffer de texte libre —
        # l'arbre lui-même (self._content_nodes) est muté en place par
        # HtmlContentEditorWidget à chaque édition (même contrat que
        # get_nodes() sur NativeEditorWidget/LogicEditorWidget).
        if not self.node.void:
            self.node.content = html_ir.render_content(self.content_editor.get_nodes())
        return self.node
