"""Éditeur structuré de paramètres de fonction/méthode — Serena
=================================================================
§correctif « signatures en texte brut » : remplace le champ unique où
l'utilisateur tapait `self, x, y=0` (ou `int x, int y = 0`, ou
`x, y = 0`) par une VRAIE liste de lignes — une par paramètre — avec des
champs séparés (nom / type / valeur par défaut selon le langage) et des
boutons ➕/🗑/▲▼, même patron que toutes les autres listes éditables de
l'app (import_list_widget.py, PyClassMemberLevel, ClassMemberLevel...).

L'utilisateur ne tape jamais la virgule de séparation, les parenthèses,
ni la syntaxe `nom: type = valeur` / `type nom = valeur` — seulement les
valeurs (nom du paramètre, type, valeur par défaut), qui SONT propres à
la logique métier de la fonction éditée. Tout le reste (ponctuation,
ordre des morceaux selon le langage) est reconstruit par `get_raw()`.

Un seul widget, `lang` ("python" / "c" / "js") pilote quels sous-champs
sont affichés :
  - python : [nom] [: type] [= défaut]   (type et défaut optionnels)
  - c/cpp  : [type] [nom] [= défaut]     (type obligatoire, texte libre —
             trop de formes valables en C/C++ pour un catalogue fermé,
             mais c'est une VALEUR posée dans un champ dédié, plus jamais
             mélangée à la ponctuation de la signature entière)
  - js     : [...] [nom] [= défaut]      (case à cocher paramètre-reste)

Le parsing depuis un texte brut existant (`parse_raw`) reste volontairement
naïf (simple découpe par virgule, même convention que
widgets/use_dialog.py::params_from_raw et le reste du projet, §10 : jamais
sur-interprété) : suffisant pour rouvrir une signature déjà écrite dans ce
même formulaire, pas un vrai parseur de langage.
"""
from __future__ import annotations
from ..i18n import t
from ..ui_icons import icon_button, icon_toggle_button

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from .nocode.node_row import build_node_row
from .nocode.syntax_palette import colorier_element


class ParamRow:
    """Un paramètre : `type`/`default` restent vides si non utilisés par
    le langage courant ou non fournis par l'utilisateur."""

    def __init__(self, name: str = "", type_: str = "", default: str = "",
                 rest: bool = False):
        self.name = name
        self.type = type_
        self.default = default
        self.rest = rest  # JS uniquement : paramètre `...nom`


def parse_raw(raw: str, lang: str) -> list[ParamRow]:
    """Découpe un texte de paramètres déjà écrit (signature existante ou
    reprise d'un ancien champ libre) en lignes structurées — best effort,
    jamais bloquant : un morceau non reconnu retombe en simple `name`."""
    rows: list[ParamRow] = []
    for part in (raw or "").split(","):
        part = part.strip()
        if not part or part == "*":
            continue
        name, sep, default = part.partition("=")
        name, default = name.strip(), default.strip()
        if lang == "python":
            nm, sep2, ty = name.partition(":")
            if sep2:
                rows.append(ParamRow(nm.strip(), ty.strip(), default))
            else:
                rows.append(ParamRow(name, "", default))
        elif lang == "js":
            rest = name.startswith("...")
            if rest:
                name = name[3:].strip()
            rows.append(ParamRow(name, "", default, rest=rest))
        else:  # c / cpp : dernier "mot" = nom, reste = type
            tokens = name.replace("*", " * ").replace("&", " & ").split()
            if len(tokens) >= 2:
                nm = tokens[-1]
                ty = " ".join(tokens[:-1]).replace(" * ", "*").replace(" & ", "&")
                rows.append(ParamRow(nm, ty, default))
            else:
                rows.append(ParamRow(name, "", default))
    return rows


def render_raw(rows: list[ParamRow], lang: str) -> str:
    """Reconstruit le texte brut de la liste de paramètres — l'inverse de
    `parse_raw`, jamais l'utilisateur ne tape lui-même cette syntaxe."""
    parts = []
    for r in rows:
        if not r.name.strip():
            continue
        if lang == "python":
            p = r.name.strip()
            if r.type.strip():
                p += f": {r.type.strip()}"
            if r.default.strip():
                p += f" = {r.default.strip()}"
        elif lang == "js":
            p = ("..." if r.rest else "") + r.name.strip()
            if r.default.strip() and not r.rest:
                p += f" = {r.default.strip()}"
        else:  # c / cpp
            p = f"{r.type.strip()} {r.name.strip()}".strip()
            if r.default.strip():
                p += f" = {r.default.strip()}"
        parts.append(p)
    return ", ".join(parts)


class ParamListEditor(Gtk.Box):
    """Widget racine : une ligne par paramètre, ➕ en bas, jamais de champ
    texte représentant la liste entière."""

    def __init__(self, raw: str, lang: str, on_change=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.lang = lang
        self.on_change = on_change or (lambda: None)
        self.rows: list[ParamRow] = parse_raw(raw, lang)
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
        add_btn.set_tooltip_text(t("widgets/param_list_widget.py:137:34"))
        add_btn.add_css_class("flat")
        add_btn.set_halign(Gtk.Align.START)
        add_btn.connect("clicked", lambda w: self._insert())
        self.append(add_btn)

    def _row_for(self, row: ParamRow, index: int) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)

        if self.lang == "c":
            ty = Gtk.Entry(text=row.type, placeholder_text=t("widgets/param_list_widget.py:147:60"),
                            width_chars=10)
            colorier_element(ty, "type")
            ty.connect("changed", lambda w, r=row: self._set(r, "type", w.get_text()))
            box.append(ty)

        if self.lang == "js":
            rest_btn = icon_toggle_button("js_rest_param")
            rest_btn.set_active(row.rest)
            rest_btn.connect("toggled", lambda w, r=row: self._set(r, "rest", w.get_active()))
            box.append(rest_btn)

        name = Gtk.Entry(text=row.name, placeholder_text=t("widgets/param_list_widget.py:158:58"),
                          width_chars=18)
        colorier_element(name, "variable")
        name.connect("changed", lambda w, r=row: self._set(r, "name", w.get_text()))
        box.append(name)

        if self.lang == "python":
            ty = Gtk.Entry(text=row.type, placeholder_text=t("widgets/param_list_widget.py:164:60"),
                            width_chars=10)
            colorier_element(ty, "type")
            ty.connect("changed", lambda w, r=row: self._set(r, "type", w.get_text()))
            box.append(ty)

        if not (self.lang == "js" and row.rest):
            default = Gtk.Entry(text=row.default,
                                 placeholder_text=t("widgets/param_list_widget.py:171:51"),
                                 width_chars=10)
            colorier_element(default, "constant")
            default.connect("changed", lambda w, r=row: self._set(r, "default", w.get_text()))
            box.append(default)

        # build_node_row (§uniformisation 17/09/2026) : table à colonnes
        # (type/nom/défaut), alignement constant -> boutons grisés aux
        # bords plutôt qu'absents (même choix que l'arbre de structure).
        return build_node_row(
            "🔧", box,
            on_move_up=(lambda i=index: self._move(i, -1)) if len(self.rows) > 1 else None,
            on_move_down=(lambda i=index: self._move(i, 1)) if len(self.rows) > 1 else None,
            on_delete=lambda i=index: self._delete(i),
            delete_tooltip=t("widgets/param_list_widget.py:r:185:27"),
            up_sensitive=index > 0, down_sensitive=index < len(self.rows) - 1)

    def _set(self, row: ParamRow, attr: str, value):
        setattr(row, attr, value)
        self._notify()

    def _insert(self):
        self.rows.append(ParamRow())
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
