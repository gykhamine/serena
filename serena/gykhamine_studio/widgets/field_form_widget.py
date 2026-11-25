"""Formulaire structuré d'un attribut/champ de classe — Serena
=================================================================
§correctif « attributs en texte brut » : remplace la ligne unique où
l'utilisateur tapait `x: int = 0` (Python) ou `int x = 0;` (C/C++) par 3
champs séparés — nom, type, valeur par défaut — jamais la ponctuation qui
les relie. Même parse/render que param_list_widget.py/bases_list_widget.py,
mais un seul champ (pas une liste) puisqu'un membre "field" ne représente
qu'un seul attribut à la fois."""
from __future__ import annotations
from ..i18n import t

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk


def parse_field(text: str, lang: str) -> tuple[str, str, str]:
    """Retourne (nom, type, défaut)."""
    text = (text or "").strip()
    if lang == "c":
        if text.endswith(";"):
            text = text[:-1].strip()
        name_part, sep, default = text.partition("=")
        tokens = name_part.strip().replace("*", " * ").split()
        if len(tokens) >= 2:
            name = tokens[-1]
            ty = " ".join(tokens[:-1]).replace(" * ", "*")
        else:
            name, ty = name_part.strip(), ""
        return name, ty, default.strip()
    if lang == "js":
        if text.endswith(";"):
            text = text[:-1].strip()
        prefix = ""
        while True:
            if text.startswith("static "):
                prefix += "static "
                text = text[len("static "):].strip()
            elif text.startswith("#"):
                prefix += "#"
                text = text[1:].strip()
            else:
                break
        name_part, sep, default = text.partition("=")
        return prefix + name_part.strip(), "", default.strip()
    # python
    name_part, sep, default = text.partition("=")
    name, sep2, ty = name_part.partition(":")
    return name.strip(), ty.strip(), default.strip()


def render_field(name: str, type_: str, default: str, lang: str) -> str:
    name, type_, default = name.strip(), type_.strip(), default.strip()
    if not name:
        return ""
    if lang == "c":
        out = f"{type_ + ' ' if type_ else ''}{name}"
        if default:
            out += f" = {default}"
        return out + ";"
    if lang == "js":
        out = name
        if default:
            out += f" = {default}"
        return out + ";"
    out = name
    if type_:
        out += f": {type_}"
    if default:
        out += f" = {default}"
    return out


class FieldFormWidget(Gtk.Box):
    """Trois champs côte à côte : nom / type (optionnel) / défaut
    (optionnel). `on_change(raw_text)` est rappelé avec la ligne
    reconstruite à chaque modification."""

    def __init__(self, text: str, lang: str, on_change=None):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.lang = lang
        self.on_change = on_change or (lambda raw: None)
        name, type_, default = parse_field(text, lang)
        self._name, self._type, self._default = name, type_, default

        if lang == "c":
            self.type_e = Gtk.Entry(text=type_, placeholder_text=t("widgets/field_form_widget.py:86:66"),
                                     width_chars=10)
            self.type_e.connect("changed", self._on_edit)
            self.append(self.type_e)

        self.name_e = Gtk.Entry(text=name, placeholder_text=t("widgets/field_form_widget.py:91:61"),
                                 hexpand=True)
        self.name_e.connect("changed", self._on_edit)
        self.append(self.name_e)

        if lang == "python":
            self.type_e = Gtk.Entry(text=type_, placeholder_text=t("widgets/field_form_widget.py:97:66"),
                                     width_chars=10)
            self.type_e.connect("changed", self._on_edit)
            self.append(self.type_e)
        elif lang != "c":
            # js : pas de champ type (le langage n'en a pas) — champ
            # invisible conservé pour que _on_edit reste identique.
            self.type_e = Gtk.Entry(text="")
            self.type_e.set_visible(False)

        self.default_e = Gtk.Entry(text=default, placeholder_text=t("widgets/field_form_widget.py:107:67"),
                                    width_chars=12)
        self.default_e.connect("changed", self._on_edit)
        self.append(self.default_e)

    def _on_edit(self, *_a):
        raw = render_field(self.name_e.get_text(), self.type_e.get_text(),
                            self.default_e.get_text(), self.lang)
        self.on_change(raw)
