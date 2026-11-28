"""Éditeur structuré des bases d'héritage — Serena
=================================================================
§correctif « héritage en texte brut » : remplace le champ unique où
l'utilisateur tapait `Base1, Base2` (Python) ou `: public Base1, private
Base2` (C++) par une liste de lignes — une par classe de base — avec un
champ nom par ligne et, en C++, un menu déroulant du spécificateur
d'accès (jamais tapé à la main). Même patron que param_list_widget.py /
decorator_list_widget.py.

`lang="python"` : chaque ligne = juste un nom de classe.
`lang="c"`      : chaque ligne = spécificateur (public/private/protected)
                  + nom de classe (le `:` et les virgules sont générés)."""
from __future__ import annotations
from ..i18n import t

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from .nocode.node_row import build_node_row

_ACCESS = ["public", "private", "protected"]


class BaseRow:
    def __init__(self, name: str = "", access: str = "public", virtual: bool = False):
        self.name = name
        self.access = access
        self.virtual = virtual


def parse_raw(raw: str, lang: str) -> list[BaseRow]:
    raw = (raw or "").strip()
    if raw.startswith(":"):
        raw = raw[1:].strip()
    rows = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        if lang == "c":
            tokens = part.split()
            access, virtual = "public", False
            while tokens and tokens[0] in ("public", "private", "protected", "virtual"):
                if tokens[0] == "virtual":
                    virtual = True
                else:
                    access = tokens[0]
                tokens.pop(0)
            rows.append(BaseRow(" ".join(tokens), access, virtual))
        else:
            rows.append(BaseRow(part))
    return rows


def render_raw(rows: list[BaseRow], lang: str) -> str:
    parts = []
    for r in rows:
        if not r.name.strip():
            continue
        if lang == "c":
            prefix = ("virtual " if r.virtual else "") + r.access
            parts.append(f"{prefix} {r.name.strip()}")
        else:
            parts.append(r.name.strip())
    if not parts:
        return ""
    return (": " + ", ".join(parts)) if lang == "c" else ", ".join(parts)


class BasesListEditor(Gtk.Box):
    """Widget racine : une ligne par classe de base, ➕ en bas."""

    def __init__(self, raw: str, lang: str, on_change=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.lang = lang
        self.on_change = on_change or (lambda: None)
        self.rows: list[BaseRow] = parse_raw(raw, lang)
        self._rebuild()

    def get_raw(self) -> str:
        return render_raw(self.rows, self.lang)

    def _notify(self):
        self.on_change()

    def _rebuild(self):
        child = self.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.remove(child)
            child = nxt
        for i, row in enumerate(self.rows):
            self.append(self._row_for(row, i))
        add_btn = Gtk.Button( icon_name="list-add-symbolic")
        add_btn.set_tooltip_text(t("widgets/bases_list_widget.py:95:34"))
        add_btn.add_css_class("flat")
        add_btn.set_halign(Gtk.Align.START)
        add_btn.connect("clicked", lambda w: self._insert())
        self.append(add_btn)

    def _row_for(self, row: BaseRow, index: int) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)

        if self.lang == "c":
            dropdown = Gtk.DropDown.new_from_strings(_ACCESS)
            dropdown.set_selected(_ACCESS.index(row.access) if row.access in _ACCESS else 0)
            dropdown.connect("notify::selected",
                              lambda w, _p, r=row: self._set(r, "access", _ACCESS[w.get_selected()]))
            box.append(dropdown)

            virtual_btn = Gtk.ToggleButton(label="virtual", active=row.virtual)
            virtual_btn.connect("toggled", lambda w, r=row: self._set(r, "virtual", w.get_active()))
            box.append(virtual_btn)

        name = Gtk.Entry(text=row.name, placeholder_text=t("widgets/bases_list_widget.py:115:58"),
                          hexpand=True)
        name.connect("changed", lambda w, r=row: self._set(r, "name", w.get_text()))
        box.append(name)

        # build_node_row (§uniformisation 17/09/2026) : table à colonnes,
        # alignement constant -> boutons grisés aux bords.
        return build_node_row(
            "🧱", box,
            on_move_up=lambda i=index: self._move(i, -1),
            on_move_down=lambda i=index: self._move(i, 1),
            on_delete=lambda i=index: self._delete(i),
            up_sensitive=index > 0, down_sensitive=index < len(self.rows) - 1)

    def _set(self, row: BaseRow, attr: str, value):
        setattr(row, attr, value)
        self._notify()

    def _insert(self):
        self.rows.append(BaseRow())
        self._rebuild()
        self._notify()

    def _delete(self, index: int):
        if 0 <= index < len(self.rows):
            del self.rows[index]
        self._rebuild()
        self._notify()

    def _move(self, index: int, direction: int):
        j = index + direction
        if 0 <= index < len(self.rows) and 0 <= j < len(self.rows):
            self.rows[index], self.rows[j] = self.rows[j], self.rows[index]
        self._rebuild()
        self._notify()
