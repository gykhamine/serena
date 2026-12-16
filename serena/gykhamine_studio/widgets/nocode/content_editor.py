"""Éditeur multiligne du « Contenu » d'un template : GtkSource coloré, retours à la ligne conservés tels quels,
hauteur qui suit le texte. Garde les méthodes d'un Gtk.Entry (get_text, set_text, set_placeholder_text)."""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, GObject, GtkSource

from ...autoclose import installer as _installer_autoclose
from ...parser import resolve_gtksource_language, pick_gtksource_dark_scheme
from ..autosize_text import autosize_textview
from .syntax_palette import colorier_tampon


class ContentSourceEditor(Gtk.Box):
    __gsignals__ = {"changed": (GObject.SignalFlags.RUN_LAST, None, ())}

    def __init__(self, text: str = "", lang: str = "html", min_lines: int = 3):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.set_hexpand(True)
        self._hint = Gtk.Label(xalign=0, wrap=True, visible=False, css_classes=["dim-label"])
        self.append(self._hint)

        self.buffer = GtkSource.Buffer()
        language = resolve_gtksource_language(lang)
        if language is not None:
            self.buffer.set_language(language)
        scheme = pick_gtksource_dark_scheme()
        if scheme is not None:
            self.buffer.set_style_scheme(scheme)
        colorier_tampon(self.buffer, lang)
        self.buffer.set_text(text or "")

        self.view = GtkSource.View(buffer=self.buffer)
        self.view.set_monospace(True)
        self.view.set_show_line_numbers(True)
        self.view.set_auto_indent(True)
        self.view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.view.add_css_class("code-editor")
        _installer_autoclose(self.view, lang)
        self.append(autosize_textview(self.view, min_lines=min_lines))
        self.buffer.connect("changed", lambda *_: self.emit("changed"))

    def get_text(self) -> str:
        return self.buffer.get_text(*self.buffer.get_bounds(), True)

    def set_text(self, text: str):
        self.buffer.set_text(text or "")

    def set_placeholder_text(self, text: str):
        self._hint.set_label(text or "")
        self._hint.set_visible(bool(text))
