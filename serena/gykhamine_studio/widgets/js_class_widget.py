"""Éditeur visuel de class JavaScript — Serena
=================================================================
Même patron exact que py_class_widget.py (Python) et
native_struct_class_widget.py (C++) : toute la logique d'arbre vit dans
js_ir.py (JsClassNode/ClassMember/parse_class/render_class), ce widget
n'est qu'une vue GTK récursive dessus. Le corps de chaque méthode est réédité
récursivement via JsEditorLevel — jamais un second éditeur de logique
dupliqué (§4)."""
from __future__ import annotations
from ..i18n import tf
from ..i18n import t, t_const
from ..popover_borne import borner_popover
from .nocode.node_row import ranger_actions_sous

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from .. import js_ir
from .js_editor_widget import JsEditorLevel
from .signature_form_widget import SignatureFormWidget
from .field_form_widget import FieldFormWidget
from .nocode.syntax_palette import colorier_element

_MEMBER_ICON = {"field": "▪️", "method": "🔧", "leaf": "▫️"}

_INSERTABLE_MEMBERS = [
    ("field", t("ui3.102")),
    ("method", t("ui3.103")),
]


class JsClassMemberLevel(Gtk.Box):
    """Liste éditable des membres d'une classe — un seul niveau (le corps
    d'une méthode, lui, est un JsEditorLevel classique récursif)."""

    def __init__(self, members: list, on_change=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.members = members
        self.on_change = on_change or (lambda: None)
        # §fusion variables/instruction : une liste de variables propre à
        # CHAQUE méthode (indexée par identité du membre) — cf.
        # py_class_widget.PyClassMemberLevel pour le détail du principe.
        self._member_var_entries: dict[int, list] = {}
        self._rebuild()

    def _notify(self):
        self.on_change()

    def _notify_and_rebuild(self):
        self._rebuild()
        self._notify()

    def _rebuild(self):
        child = self.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.remove(child)
            child = nxt
        # §correctif « ajout bloqué au milieu de la classe » — voir
        # py_class_widget.py / logic_editor_widget.py::_rebuild : un point
        # d'insertion avant chaque membre, plus un après le dernier.
        for i, m in enumerate(self.members):
            self.append(self._add_button(i, compact=True))
            self.append(self._row_for(m, i))
        self.append(self._add_button(len(self.members)))

    def _row_for(self, member, index: int) -> Gtk.Widget:
        wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        wrapper.add_css_class("logic-node-box")

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        header.append(Gtk.Label(label=_MEMBER_ICON.get(member.kind, "▫️")))

        if member.kind == "field":
            field_form = FieldFormWidget(member.text, "js",
                                          lambda raw, m=member: self._on_text_edited_raw(m, raw))
            field_form.set_hexpand(True)
            header.append(field_form)
        elif member.kind == "leaf":
            entry = Gtk.Entry(text=member.text, hexpand=True)
            entry.set_tooltip_text(
                t("widgets/js_class_widget.py:g:79:16"))
            entry.connect("changed", lambda w, m=member: self._on_text_edited(m, w))
            header.append(entry)
        elif member.kind == "method":
            pass  # le formulaire de signature complet est ajouté ci-dessous (wrapper), pas ici

        del_btn = Gtk.Button(icon_name="user-trash-symbolic")
        del_btn.set_tooltip_text(t("widgets/js_class_widget.py:85:34"))
        del_btn.add_css_class("flat")
        del_btn.connect("clicked", lambda w, i=index: self._delete(i))
        up_btn = Gtk.Button(icon_name="go-up-symbolic")
        up_btn.set_tooltip_text(t("widgets/js_class_widget.py:tip_up"))
        up_btn.add_css_class("flat")
        up_btn.connect("clicked", lambda w, i=index: self._move(i, -1))
        down_btn = Gtk.Button(icon_name="go-down-symbolic")
        down_btn.set_tooltip_text(t("widgets/js_class_widget.py:tip_down"))
        down_btn.add_css_class("flat")
        down_btn.connect("clicked", lambda w, i=index: self._move(i, 1))
        header.append(up_btn)
        header.append(down_btn)
        header.append(del_btn)
        wrapper.append(header)
        ranger_actions_sous(wrapper, header)   # boutons sous l'élément (pas au coin droit)

        if member.kind == "method":
            sig_wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            sig_wrap.set_margin_start(16)
            sig_form = SignatureFormWidget(
                member.signature, "js",
                lambda raw, m=member: self._on_signature_edited_raw(m, raw))
            sig_wrap.append(sig_form)
            wrapper.append(sig_wrap)

            var_entries = self._member_var_entries.setdefault(id(member), [])
            body_level = JsEditorLevel(
                member.body, self._notify, depth=1,
                var_entries=var_entries, var_syntax="js")
            wrapper.append(body_level)

        return wrapper

    def _on_text_edited(self, member, widget):
        member.text = widget.get_text()
        self._notify()

    def _on_text_edited_raw(self, member, raw: str):
        member.text = raw
        self._notify()

    def _on_signature_edited_raw(self, member, raw: str):
        member.signature = raw
        self._notify()

    def _add_button(self, at_index: int, compact: bool = False) -> Gtk.Widget:
        if compact:
            btn = Gtk.MenuButton(icon_name="list-add-symbolic")
            btn.set_tooltip_text(t("widgets/js_class_widget.py:131:34"))
            btn.add_css_class("flat")
            btn.add_css_class("logic-insert-here")
        else:
            btn = Gtk.MenuButton()
            btn.set_icon_name("list-add-symbolic")
            btn.set_tooltip_text(t("widgets/js_class_widget.py:137:34"))
            btn.add_css_class("flat")
        btn.set_halign(Gtk.Align.START)
        popover = Gtk.Popover()
        borner_popover(popover)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for kind, text in _INSERTABLE_MEMBERS:
            text = t_const(text, "widgets/js_class_widget.py")
            b = Gtk.Button(label=text)
            b.add_css_class("flat")
            b.connect("clicked", lambda w, k=kind, p=popover, idx=at_index: self._insert(k, p, idx))
            box.append(b)
        popover.set_child(box)
        btn.set_popover(popover)
        return btn

    def _insert(self, kind: str, popover, at_index: int | None = None):
        idx = len(self.members) if at_index is None else at_index
        if kind == "field":
            self.members.insert(idx, js_ir.new_field())
        elif kind == "method":
            self.members.insert(idx, js_ir.new_method())
        popover.popdown()
        self._notify_and_rebuild()

    def _delete(self, index: int):
        if 0 <= index < len(self.members):
            del self.members[index]
        self._notify_and_rebuild()

    def _move(self, index: int, direction: int):
        j = index + direction
        if 0 <= index < len(self.members) and 0 <= j < len(self.members):
            self.members[index], self.members[j] = self.members[j], self.members[index]
        self._notify_and_rebuild()


class JsClassWidget(Gtk.Box):
    """Widget racine : en-tête (nom, extends) + membres éditables, sans
    aperçu de code régénéré (non nécessaire pour ce bouton d'éditeur
    no-code)."""

    def __init__(self, node: js_ir.JsClassNode):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.node = node

        # Préfixe ES module (export / export default) — préservé par
        # js_ir.parse_class/render_class (§correctif : sans ces cases, la
        # classe la plus courante en pratique, "export class Foo {}",
        # n'était même pas reconnue par le bouton 🧬).
        export_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        chk_export = Gtk.CheckButton(label="export", active=node.export or node.export_default)
        chk_default = Gtk.CheckButton(label="default", active=node.export_default,
                                       sensitive=(node.export or node.export_default))
        chk_export.set_tooltip_text(t("widgets/js_class_widget.py:189:37"))
        chk_default.set_tooltip_text(t("widgets/js_class_widget.py:190:38"))

        def _on_export_toggled(w):
            active = w.get_active()
            self._set("export", active)
            chk_default.set_sensitive(active)
            if not active:
                chk_default.set_active(False)
        chk_export.connect("toggled", _on_export_toggled)
        chk_default.connect("toggled", lambda w: self._set("export_default", w.get_active()))
        export_row.append(chk_export)
        export_row.append(chk_default)
        self.append(export_row)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        header.append(colorier_element(Gtk.Label(label="class"), "keyword"))
        name_entry = Gtk.Entry(text=node.name, hexpand=True)
        colorier_element(name_entry, "type")
        name_entry.set_tooltip_text(t("widgets/js_class_widget.py:207:37"))
        name_entry.connect("changed", lambda w: self._set("name", w.get_text()))
        header.append(name_entry)
        self.append(header)

        bases_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        bases_row.append(colorier_element(Gtk.Label(label="extends"), "keyword"))
        bases_entry = Gtk.Entry(text=node.bases, hexpand=True,
                                 placeholder_text=t("widgets/js_class_widget.py:215:51"))
        colorier_element(bases_entry, "type")
        bases_entry.connect("changed", lambda w: self._set("bases", w.get_text()))
        bases_row.append(bases_entry)
        self.append(bases_row)

        scroller = Gtk.ScrolledWindow(vexpand=True)
        self.member_level = JsClassMemberLevel(node.members, None)
        scroller.set_child(self.member_level)
        self.append(scroller)

    def _set(self, attr: str, value: str):
        setattr(self.node, attr, value)

    def get_node(self) -> js_ir.JsClassNode:
        return self.node
