"""Éditeur de .conf (racine de l'application) : les configurations par défaut de config.py.

Une ligne par réglage de DEFAULT_CONFIG (booléen = interrupteur, liste/dict = JSON) puis les liens des IA web
(WEB_AI_LINKS, menu de Deeper). Enregistrer écrit .conf (config.save_conf_file) ; il est relu au prochain démarrage
et devient les défauts, dossier de travail compris.
"""
from __future__ import annotations
from ..i18n import t, tf

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Pango

from .. import config as C
from ..config import set_margins, enable_window_controls, _close_hidden_window


class ConfDialog(Gtk.Window):
    """Modal d'édition de .conf."""

    def __init__(self, parent, toast_cb=None):
        super().__init__()
        self.set_default_size(760, 680)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/conf_dialog.py:r:26:37"))
        self._toast = toast_cb or (lambda _m: None)
        cfg, links = C.read_conf_file()
        self._rows = {}  # (section, clé) -> Gtk.Switch | Gtk.Entry
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(body, 12)
        for sec, title, src, base in (("config", t("widgets/conf_dialog.py:v:32:49"), cfg, C.DEFAULT_CONFIG),
                                      ("web_ai_links", t("widgets/conf_dialog.py:v:33:55"), links, C.WEB_AI_LINKS)):
            body.append(Gtk.Label(label=title, xalign=0, css_classes=["heading"], margin_top=8))
            for k, default in base.items():
                v = src.get(k, default)
                if isinstance(v, bool):
                    w = Gtk.Switch(active=v, halign=Gtk.Align.END, valign=Gtk.Align.CENTER)
                else:  # jamais de mot de passe/jeton en clair à l'écran
                    w = Gtk.Entry(text=C.conf_text(v), hexpand=True, visibility=not any(s in k for s in ("password", "token")))
                self._rows[(sec, k)] = w
                row = Gtk.Box(spacing=8)
                row.append(Gtk.Label(label=k, xalign=0, width_chars=26, max_width_chars=26, ellipsize=Pango.EllipsizeMode.END))
                row.append(w)
                body.append(row)
        save = Gtk.Button(icon_name="document-save-symbolic", css_classes=["suggested-action"], halign=Gtk.Align.END,
                          tooltip_text=t("widgets/conf_dialog.py:46:40"))
        save.connect("clicked", self._save)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.append(Gtk.ScrolledWindow(child=body, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER))
        set_margins(save, 8)
        root.append(save)
        self.set_child(root)
        self._saved = self._snapshot()

    def _snapshot(self):
        return {k: (w.get_active() if isinstance(w, Gtk.Switch) else w.get_text()) for k, w in self._rows.items()}

    def has_unsaved_changes(self):  # opt-in lu par config._ask_unsaved avant fermeture
        return self._snapshot() != self._saved

    def _save(self, *_):
        out = {"config": {}, "web_ai_links": {}}
        for (sec, k), w in self._rows.items():
            try:
                if isinstance(w, Gtk.Switch):
                    out[sec][k] = w.get_active()
                else:
                    out[sec][k] = w.get_text() if sec == "web_ai_links" else C.conf_value(C.DEFAULT_CONFIG[k], w.get_text())
            except ValueError as e:
                return self._toast(tf("widgets/conf_dialog.py:71:37", k, e))
        try:
            C.save_conf_file(out["config"], out["web_ai_links"])
        except OSError as e:
            return self._toast(tf("widgets/conf_dialog.py:75:33", e))
        self._toast(t("widgets/conf_dialog.py:75:21"))
        _close_hidden_window(self, force=True)  # Gtk.Window.close() est ignoré sur la fenêtre native masquée du canal stack
