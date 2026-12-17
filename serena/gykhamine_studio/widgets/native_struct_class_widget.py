"""Éditeur visuel de struct/class/template C++ — Serena
=================================================================
Complète native_editor_widget.py (qui édite le CORPS d'une fonction) avec
l'édition de la DÉFINITION d'un struct/class : champs, méthodes (dont le
corps est réédité récursivement via NativeEditorLevel — jamais un second
éditeur de logique dupliqué, §4), spécificateurs d'accès, et paramètres de
template génériques (typename T, ...).

Même patron exact que NativeEditorWidget : toute la logique d'arbre vit
dans native_ir.py (StructClassNode/ClassMember/parse_struct_or_class/
render_struct_class) — ce widget n'est qu'une vue GTK récursive dessus,
sans aperçu séparé (non nécessaire pour ce bouton d'éditeur no-code).
"""
from __future__ import annotations
from ..i18n import tf
from ..i18n import t, t_const
from ..popover_borne import borner_popover
from .nocode.node_row import ranger_actions_sous

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from .. import native_ir
from .native_editor_widget import NativeEditorLevel
from .signature_form_widget import SignatureFormWidget
from .field_form_widget import FieldFormWidget
from .bases_list_widget import BasesListEditor
from .nocode.syntax_palette import colorier_element

_MEMBER_ICON = {"field": "▪️", "method": "🔧", "access": "🔑", "leaf": "▫️"}

_INSERTABLE_MEMBERS = [
    ("field", "Champ (field)"),
    ("method", t("ui3.103")),
    ("access", t("ui3.104")),
]


class ClassMemberLevel(Gtk.Box):
    """Liste éditable des membres d'un struct/class — un seul niveau (les
    struct/class C++ n'imbriquent pas de sous-niveau de MEMBRES ; le corps
    d'une méthode, lui, est un NativeEditorLevel classique récursif)."""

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
            field_form = FieldFormWidget(member.text, "c",
                                          lambda raw, m=member: self._on_text_edited_raw(m, raw))
            field_form.set_hexpand(True)
            header.append(field_form)
        elif member.kind == "access":
            dropdown = Gtk.DropDown.new_from_strings(["public", "private", "protected"])
            current = (member.text or "").strip().rstrip(":").strip() or "public"
            options = ["public", "private", "protected"]
            dropdown.set_selected(options.index(current) if current in options else 0)
            dropdown.connect(
                "notify::selected",
                lambda w, _p, m=member: self._on_text_edited_raw(m, f"{options[w.get_selected()]}:"))
            header.append(dropdown)
        elif member.kind == "leaf":
            # Zone non reconnue — aucun formulaire structuré possible ici
            # (pas de structure à projeter, §22) : reste l'échappatoire
            # texte, préservée telle quelle.
            entry = Gtk.Entry(text=member.text, hexpand=True)
            entry.set_tooltip_text(t("widgets/native_struct_class_widget.py:97:36"))
            entry.connect("changed", lambda w, m=member: self._on_text_edited(m, w))
            header.append(entry)
        elif member.kind == "method":
            pass  # le formulaire de signature complet est ajouté ci-dessous (wrapper), pas ici

        del_btn = Gtk.Button(icon_name="user-trash-symbolic")
        del_btn.set_tooltip_text(t("widgets/native_struct_class_widget.py:104:34"))
        del_btn.add_css_class("flat")
        del_btn.connect("clicked", lambda w, i=index: self._delete(i))
        up_btn = Gtk.Button(icon_name="go-up-symbolic")
        up_btn.set_tooltip_text(t("widgets/native_struct_class_widget.py:tip_up"))
        up_btn.add_css_class("flat")
        up_btn.connect("clicked", lambda w, i=index: self._move(i, -1))
        down_btn = Gtk.Button(icon_name="go-down-symbolic")
        down_btn.set_tooltip_text(t("widgets/native_struct_class_widget.py:tip_down"))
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
                member.signature, "c",
                lambda raw, m=member: self._on_signature_edited_raw(m, raw))
            sig_wrap.append(sig_form)
            wrapper.append(sig_wrap)

            var_entries = self._member_var_entries.setdefault(id(member), [])
            body_level = NativeEditorLevel(
                member.body, self._notify, depth=1,
                var_entries=var_entries, var_syntax="c")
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
            btn.set_tooltip_text(t("widgets/native_struct_class_widget.py:150:34"))
            btn.add_css_class("flat")
            btn.add_css_class("logic-insert-here")
        else:
            btn = Gtk.MenuButton()
            btn.set_icon_name("list-add-symbolic")
            btn.set_tooltip_text(t("widgets/native_struct_class_widget.py:156:34"))
            btn.add_css_class("flat")
        btn.set_halign(Gtk.Align.START)
        popover = Gtk.Popover()
        borner_popover(popover)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for kind, text in _INSERTABLE_MEMBERS:
            text = t_const(text, "widgets/native_struct_class_widget.py")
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
            self.members.insert(idx, native_ir.new_field())
        elif kind == "method":
            self.members.insert(idx, native_ir.new_method())
        elif kind == "access":
            self.members.insert(idx, native_ir.new_access())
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


class NativeStructClassWidget(Gtk.Box):
    """Widget racine : en-tête (mot-clé struct/class, nom, paramètres de
    template, bases) + membres éditables, sans aperçu de code régénéré
    (non nécessaire pour ce bouton d'éditeur no-code)."""

    def __init__(self, node: native_ir.StructClassNode):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.node = node

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.kw_toggle = Gtk.ToggleButton(label=node.keyword)
        self.kw_toggle.set_active(node.keyword == "class")
        self.kw_toggle.connect("toggled", self._on_kw_toggled)
        header.append(self.kw_toggle)

        name_entry = Gtk.Entry(text=node.name, hexpand=True)
        colorier_element(name_entry, "type")
        name_entry.set_tooltip_text(t("widgets/native_struct_class_widget.py:209:37"))
        name_entry.connect("changed", lambda w: self._set("name", w.get_text()))
        header.append(name_entry)
        self.append(header)

        tpl_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        tpl_row.append(Gtk.Label(label=t("widgets/native_struct_class_widget.py:215:40")))
        tpl_entry = Gtk.Entry(text=node.template_params, hexpand=True,
                               placeholder_text=t("widgets/native_struct_class_widget.py:217:49"))
        colorier_element(tpl_entry, "type")
        tpl_entry.connect("changed", lambda w: self._set("template_params", w.get_text()))
        tpl_row.append(tpl_entry)
        tpl_row.append(Gtk.Label(label=">"))
        self.append(tpl_row)

        bases_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        bases_row.append(Gtk.Label(label=t("widgets/native_struct_class_widget.py:224:42")))
        bases_editor = BasesListEditor(node.bases, "c", None)
        bases_editor.on_change = lambda be=bases_editor: self._set("bases", be.get_raw())
        bases_row.append(bases_editor)
        self.append(bases_row)

        scroller = Gtk.ScrolledWindow(vexpand=True)
        self.member_level = ClassMemberLevel(node.members, None)
        scroller.set_child(self.member_level)
        self.append(scroller)

    def _on_kw_toggled(self, btn):
        self.node.keyword = "class" if btn.get_active() else "struct"
        btn.set_label(self.node.keyword)

    def _set(self, attr: str, value: str):
        setattr(self.node, attr, value)

    def get_node(self) -> native_ir.StructClassNode:
        return self.node
