"""Éditeur du fichier .env (écrit dans <dossier de travail>/env/.env, lu au démarrage dans <paquet>/env/.env ; voir env_file.py), ouvert depuis la page de configuration.

Le fichier absent n'est jamais créé tout seul : l'éditeur propose alors le texte complet des valeurs par défaut,
et Enregistrer le crée. Le .env enregistré est lu au prochain démarrage (ses lignes actives l'emportent sur la base).
« Valeurs par défaut » remplace le texte affiché par les défauts courants (rien n'est écrit avant Enregistrer).
"""
from __future__ import annotations
from ..i18n import t, tf

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Pango

from .. import config as C
from ..config import set_margins, enable_window_controls, _close_hidden_window


class EnvDialog(Gtk.Window):
    """Fenêtre d'édition du .env : texte brut, validation à l'enregistrement."""

    def __init__(self, parent, toast_cb=None):
        super().__init__()
        self.set_default_size(900, 700)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/env_dialog.py:title"))
        self._toast = toast_cb or (lambda _m: None)
        try:
            self._disk_text = C.env_edit_path().read_text(encoding="utf-8")
            exists = True
        except OSError:
            self._disk_text, exists = "", False
        self._buf = Gtk.TextBuffer()
        self._buf.set_text(self._disk_text if exists else C.env_default_text())
        view = Gtk.TextView(buffer=self._buf, monospace=True, wrap_mode=Gtk.WrapMode.NONE, top_margin=6, bottom_margin=6,
                            left_margin=8, right_margin=8)
        info = Gtk.Label(label=tf("widgets/env_dialog.py:path", str(C.env_write_path())) + "  →  " + str(C.ENV_PATH) + ("" if exists else "  —  " + t("widgets/env_dialog.py:missing")),
                         xalign=0, wrap=True, selectable=True, wrap_mode=Pango.WrapMode.WORD_CHAR)
        defaults = Gtk.Button(label=t("widgets/env_dialog.py:defaults"), tooltip_text=t("widgets/env_dialog.py:defaults_tip"))
        defaults.connect("clicked", lambda *_: self._buf.set_text(C.env_default_text()))
        save = Gtk.Button(icon_name="document-save-symbolic", css_classes=["suggested-action"], tooltip_text=t("widgets/env_dialog.py:save_tip"))
        save.connect("clicked", self._save)
        bar = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        bar.append(defaults)
        bar.append(save)
        set_margins(bar, 8)
        set_margins(info, 8)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.append(info)
        root.append(Gtk.ScrolledWindow(child=view, vexpand=True, hexpand=True))
        root.append(bar)
        self.set_child(root)

    def _text(self) -> str:
        return self._buf.get_text(self._buf.get_start_iter(), self._buf.get_end_iter(), False)

    def has_unsaved_changes(self):  # opt-in lu par config._ask_unsaved avant fermeture
        return self._text() != self._disk_text and (C.env_edit_path().exists() or self._text() != C.env_default_text())

    def _save(self, *_):
        text = self._text()
        if not text.endswith("\n"):
            text += "\n"
        problems = C.validate_env_text(text)
        try:
            C.env_file.write_text(C.env_write_path(), text)
        except OSError as e:
            return self._toast(tf("widgets/env_dialog.py:write_error", e))
        self._disk_text = text
        ok, info = C.env_startup_write()   # copie le fichier enregistré vers ENV_PATH, lu au démarrage
        if not ok:
            return self._toast(tf("widgets/env_dialog.py:startup_not_written", str(info[1] if info else "")))
        self._toast(t("widgets/env_dialog.py:saved") + (" — " + tf("widgets/env_dialog.py:ignored", ", ".join(problems[:3])) if problems else ""))
        _close_hidden_window(self, force=True)  # Gtk.Window.close() est ignoré sur la fenêtre native masquée du canal stack
