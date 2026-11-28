"""Dialogue « CGU ».

Affiche un unique document long (Conditions Générales d'Utilisation, guide
de revente inclus en fin de texte), disponible en 4 langues (fr / en / ln /
zh — voir legal/terms_of_use.json).

Volontairement indépendant du système i18n global de l'application
(t()/tf(), langue active choisie dans widgets/language_dialog.py) : c'est
un document, pas des libellés d'interface, et l'Utilisateur doit pouvoir
le relire dans une langue différente de celle de l'app sans changer toute
l'interface. Le sélecteur de langue ci-dessous est donc local à ce
dialogue uniquement.
"""
from __future__ import annotations

import gi
from ..i18n import tf
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw

from ..config import global_log, set_margins, enable_window_controls
from .. import i18n
from ..i18n import t
from ..legal import DOC_LANGUAGES, lang_label, load_doc


class TermsOfUseDialog(Gtk.Window):
    """Fenêtre affichant les CGU (guide de revente inclus), en 4 langues."""

    def __init__(self, parent):
        super().__init__()
        self.set_default_size(900, 720)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("terms_of_use_dialog.py:0:0"))  # "📜 Conditions d'utilisation"

        self._terms = load_doc("terms_of_use")

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(root, 14)
        self.set_child(root)

        # --- Sélecteur de langue (local à ce dialogue) ---
        lang_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        lang_row.append(Gtk.Label(label=t("terms_of_use_dialog.py:0:1"), xalign=0))  # "🌐 Langue du document :"
        self._lang_dropdown = Gtk.DropDown.new_from_strings(
            [lang_label(code) for code in DOC_LANGUAGES]
        )
        default_code = i18n.current_language()
        start_index = DOC_LANGUAGES.index(default_code) if default_code in DOC_LANGUAGES else 0
        self._lang_dropdown.set_selected(start_index)
        self._lang_dropdown.connect("notify::selected", self._on_lang_changed)
        lang_row.append(self._lang_dropdown)
        root.append(lang_row)

        # --- Document unique ---
        self._terms_view = self._make_text_view()
        root.append(self._wrap_scroll(self._terms_view))

        self._refresh_text(DOC_LANGUAGES[start_index])


    @staticmethod
    def _make_text_view() -> Gtk.TextView:
        view = Gtk.TextView()
        view.set_editable(False)
        view.set_cursor_visible(False)
        view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        set_margins(view, 10)
        return view

    @staticmethod
    def _wrap_scroll(view: Gtk.TextView) -> Gtk.ScrolledWindow:
        scroller = Gtk.ScrolledWindow()
        scroller.set_child(view)
        scroller.set_vexpand(True)
        return scroller

    def _on_lang_changed(self, dropdown, *_):
        idx = dropdown.get_selected()
        if 0 <= idx < len(DOC_LANGUAGES):
            self._refresh_text(DOC_LANGUAGES[idx])

    def _refresh_text(self, code: str) -> None:
        try:
            terms_text = self._terms.get(code) or self._terms.get("fr", "")
            self._terms_view.get_buffer().set_text(terms_text)
        except Exception as e:
            global_log(tf("widgets/terms_of_use_dialog.py:log:89:23", code, type(e).__name__, e))
