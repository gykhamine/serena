"""Dialogue de changement de langue.

Liste les langues disponibles (un fichier par code dans i18n_defaults/,
embarqué dans le code source — voir i18n.py), affiche la langue active,
et au clic sur « Appliquer » :
  1. sauvegarde le choix dans la config DB (clé "language", via
     save_config — même mécanisme que tous les autres réglages) ;
  2. reconstruit l'interface EN PLACE, dans le même processus, via
     app._rebuild_ui() (widgets/../app.py) : NE redémarre PLUS le processus
     (os.execv) — sur système live, remplacer le processus revient à
     "fermer l'application" aux yeux de GApplication, ce qui déclenchait le
     reboot de sécurité de _on_app_shutdown à chaque changement de langue.
     _rebuild_ui() recharge le catalogue i18n puis rappelle
     _build_main_window(), qui relit t()/tf() pour tout reconstruire dans
     la nouvelle langue — sans tenter de retraverser les widgets vivants un
     par un pour changer leur texte à chaud.
"""
from __future__ import annotations

import gi
from ..i18n import tf
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

from ..config import global_log, set_margins, enable_window_controls
from ..database import save_config
from .. import i18n
from ..i18n import t


class LanguageDialog(Gtk.Window):
    """Choix de la langue de l'interface — enregistre en base puis
    reconstruit l'interface en place (sans redémarrer le processus)."""

    def __init__(self, parent, config: dict):
        super().__init__()
        self.set_default_size(420, 260)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("i18n_dialog.py:0:0"))  # "🌐 Langue"

        self.config = config
        # Récupéré via la fenêtre parente (construite avec application=app
        # dans app.py) : c'est l'instance GykhamineStudioApp elle-même qui
        # porte _rebuild_ui(), pas cette fenêtre-ci.
        self._app = parent.get_application() if parent else None

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        set_margins(root, 16)
        self.set_child(root)

        root.append(Gtk.Label(label=t("i18n_dialog.py:0:1"), xalign=0))  # "Choisissez la langue de l'interface :"

        codes = i18n.available_languages()
        current = config.get("language", i18n.AUTO_LANGUAGE)
        if current not in codes:
            current = i18n.AUTO_LANGUAGE  # "auto" (ou langue disparue) : suit le système

        self._list = Gtk.ListBox()
        self._list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._list.add_css_class("boxed-list")
        self._rows_by_code: dict[str, Gtk.ListBoxRow] = {}
        for code in (i18n.AUTO_LANGUAGE, *codes):
            row = Gtk.ListBoxRow()
            label = t("widgets/language_dialog.py:auto:label") if code == i18n.AUTO_LANGUAGE else _LANGUAGE_NAMES.get(code, code)
            row.set_child(Gtk.Label(label=label, xalign=0, margin_top=8, margin_bottom=8, margin_start=8))
            self._list.append(row)
            self._rows_by_code[code] = row
            if code == current:
                self._list.select_row(row)
        root.append(self._list)

        self._keys_check = Gtk.CheckButton(label=t("i18n_dialog.py:0:6"))  # "Afficher les clés de traduction à la place des textes"
        self._keys_check.set_active(bool(config.get("i18n_show_keys", False)))
        root.append(self._keys_check)

        self.status_line = Gtk.Label(label="", xalign=0)
        root.append(self.status_line)

        btn_row = Gtk.Box(spacing=8)
        btn_apply = Gtk.Button(icon_name="emblem-ok-symbolic")  # "💾 Appliquer"
        btn_apply.set_tooltip_text(t("i18n_dialog.py:0:2"))
        btn_apply.add_css_class("suggested-action")
        btn_apply.connect("clicked", self._on_apply)
        btn_row.append(btn_apply)
        root.append(btn_row)

    def _selected_code(self) -> str | None:
        row = self._list.get_selected_row()
        if row is None:
            return None
        for code, r in self._rows_by_code.items():
            if r is row:
                return code
        return None

    def _on_apply(self, *_):
        code = self._selected_code()
        if not code:
            self.status_line.set_label(t("i18n_dialog.py:0:3"))  # "⚠️ Choisissez une langue."
            return
        keys_on = self._keys_check.get_active()
        if code == self.config.get("language", i18n.AUTO_LANGUAGE) and keys_on == bool(self.config.get("i18n_show_keys", False)):
            self.status_line.set_label(t("i18n_dialog.py:0:4"))  # "Cette langue est déjà active."
            return
        try:
            self.config["language"] = code
            self.config["i18n_show_keys"] = keys_on
            save_config(self.config)
            # _rebuild_ui() relit la langue dans la config EN MÉMOIRE de l'app
            # (self._app.config), pas en base : sans cette synchro il rechargeait
            # l'ancienne langue, et le prochain save_config(app.config) (ex.
            # Paramètres ⚙ > Enregistrer) écrasait aussi le choix en base.
            if self._app is not None and isinstance(getattr(self._app, "config", None), dict):
                self._app.config["language"] = code
                self._app.config["i18n_show_keys"] = keys_on
            self.status_line.set_label(t("i18n_dialog.py:0:5"))  # "✅ Langue appliquée."
            global_log(tf("widgets/language_dialog.py:log:118:23", code))
            if self._app is not None:
                GLib.timeout_add(150, self._app._rebuild_ui)
            self.destroy()
        except Exception as e:
            self.status_line.set_label(f"❌ {e}")
            global_log(tf("widgets/language_dialog.py:log:124:23", type(e).__name__, e))


_LANGUAGE_NAMES = {
    "fr": "🇫🇷 Français",
    "en": "🇬🇧 English",
    "es": "🇪🇸 Español",
    "de": "🇩🇪 Deutsch",
}
