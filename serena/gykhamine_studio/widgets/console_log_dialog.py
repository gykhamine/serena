"""
Console applicative — Serena.

Différence avec le "🖥 Terminal Log" du panneau principal : ce dernier
n'affiche que les messages que le code de l'appli envoie explicitement à
global_log()/_log(). Cette fenêtre-ci affiche TOUT ce que le processus
écrit réellement sur stdout/stderr (print() isolés, tracebacks Python non
interceptés, avertissements GTK/PyGObject "Gtk-WARNING **"...) — exactement
ce qu'on verrait en lançant le logiciel depuis un terminal. C'est ce flux-là
qui est perdu, invisible, quand l'appli est lancée depuis GNOME (icône ou
fichier .desktop, sans terminal attaché) : ce bouton comble ce trou.

La capture elle-même (redirection de sys.stdout/sys.stderr) est installée
une seule fois, au tout début du programme — voir install_console_capture()
dans config.py, appelé depuis __init__.py avant même l'import de app.py.
Cette fenêtre ne fait que lire le buffer déjà rempli et s'abonner aux
nouvelles lignes en direct tant qu'elle est ouverte.
"""
from __future__ import annotations
from ..i18n import t, tf
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, GtkSource

from ..async_utils import run_async
from ..config import (
    enable_window_controls, apply_dark_source_scheme, set_margins,
    get_console_buffer, register_console_listener, unregister_console_listener,
    clear_console_buffer, global_log,
)
# Même canal que le bouton "📤 Ouvrir dans l'Analyseur" du Terminal Log
# (widgets/terminal_panel.py::_open_log_analyzer_with_output) : on ne
# duplique pas de deuxième moteur d'explication, on réutilise celui-là.
from ..ai_engine import LogAnalyzerDialog


class ConsoleLogDialog(Gtk.Window):
    """Fenêtre autonome : miroir en direct de tout ce que le logiciel
    écrit sur sa propre sortie standard/erreur (stdout/stderr)."""

    def __init__(self, parent=None, ai_engine=None):
        super().__init__()
        self.set_default_size(1000, 700)
        if parent:
            self.set_transient_for(parent)
        # Optionnel : sans lui, le bouton 💡 Expliquer reste présent mais
        # signale simplement que l'IA n'est pas initialisée (voir _on_explain).
        self.ai_engine = ai_engine
        enable_window_controls(self, "🖵 Console applicative (stdout / stderr)")

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        info = Gtk.Label(
            label=(t("widgets/console_log_dialog.py:52:19")),
            xalign=0, wrap=True, css_classes=["dim-label"],
        )
        set_margins(info, 10)
        root.append(info)
        root.append(Gtk.Separator())

        # ── Barre d'actions ──
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        set_margins(bar, 8)
        self.btn_pause = Gtk.ToggleButton(icon_name="media-playback-pause-symbolic")
        self.btn_pause.set_tooltip_text(t("widgets/console_log_dialog.py:63:41"))
        bar.append(self.btn_pause)

        btn_copy = Gtk.Button(icon_name="edit-copy-symbolic")
        btn_copy.set_tooltip_text(t("widgets/console_log_dialog.py:66:37"))
        btn_copy.connect("clicked", self._on_copy)
        bar.append(btn_copy)

        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/console_log_dialog.py:70:37"))
        btn_save.connect("clicked", self._on_save)
        bar.append(btn_save)

        btn_clear = Gtk.Button(icon_name="edit-clear-all-symbolic")
        btn_clear.set_tooltip_text(t("widgets/console_log_dialog.py:75:36"))
        btn_clear.connect("clicked", self._on_clear)
        bar.append(btn_clear)

        btn_explain = Gtk.Button(icon_name="system-run-symbolic")
        btn_explain.add_css_class("btn-ai")
        btn_explain.set_tooltip_text(t("widgets/console_log_dialog.py:90:38"))
        btn_explain.connect("clicked", self._on_explain)
        bar.append(btn_explain)

        spacer = Gtk.Box(); spacer.set_hexpand(True)
        bar.append(spacer)

        self.lbl_status = Gtk.Label(label="", css_classes=["dim-label"])
        bar.append(self.lbl_status)

        root.append(bar)
        root.append(Gtk.Separator())

        # ── Vue console ──
        self.view = GtkSource.View()
        self.view.set_editable(False)
        self.view.set_monospace(True)
        self.view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.view.set_cursor_visible(False)
        self.view.set_show_line_numbers(False)
        self.view.add_css_class("log-view")
        self.buf = self.view.get_buffer()
        apply_dark_source_scheme(self.buf)
        self.buf.create_tag("stderr-line", foreground="#e74c3c")

        scroll = Gtk.ScrolledWindow()
        scroll.set_hexpand(True); scroll.set_vexpand(True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_child(self.view)
        root.append(scroll)

        # Préremplissage avec tout ce qui a déjà été capturé avant
        # l'ouverture de cette fenêtre (dès le lancement du logiciel).
        self._append_text(get_console_buffer())
        self._set_status()

        # Abonnement live : chaque nouvelle écriture sur stdout/stderr
        # arrive ici, potentiellement depuis n'importe quel thread — d'où
        # le passage systématique par GLib.idle_add.
        register_console_listener(self._on_new_data)
        self.connect("destroy", self._on_destroy)

    # ────────────────────────────────────────────────────────────────
    def _on_new_data(self, data: str):
        GLib.idle_add(self._append_text, data)

    def _append_text(self, data: str):
        if not data:
            return False
        end = self.buf.get_end_iter()
        self.buf.insert(end, data)
        if not self.btn_pause.get_active():
            adj = self.view.get_parent().get_vadjustment()
            if adj:
                adj.set_value(adj.get_upper())
        self._set_status()
        return False  # ne pas répéter (usage GLib.idle_add ponctuel)

    def _set_status(self):
        n = self.buf.get_line_count()
        self.lbl_status.set_label(tf("widgets/console_log_dialog.py:136:36", n))

    def _on_destroy(self, *_):
        unregister_console_listener(self._on_new_data)

    # ────────────────────────────────────────────────────────────────
    def _get_text(self) -> str:
        s, e = self.buf.get_start_iter(), self.buf.get_end_iter()
        return self.buf.get_text(s, e, True)

    def _on_copy(self, *_):
        self.get_clipboard().set(self._get_text())

    def _on_save(self, *_):
        text = self._get_text()
        d = Gtk.FileDialog(title=t("widgets/console_log_dialog.py:150:34"))
        d.set_initial_name("gykhamine_console.log")
        from ..config import start_in_work_dir; start_in_work_dir(d, "logs")
        def _cb(dialog, result):
            try:
                gfile = dialog.save_finish(result)
                if not gfile:
                    return
            except Exception:
                return
            # Écriture (le journal peut être volumineux) sur un thread
            # d'arrière-plan (async_utils.run_async) : jamais de disque
            # touché sur le thread GTK.
            run_async(lambda: Path(gfile.get_path()).write_text(text, encoding="utf-8"))
        d.save(self, None, _cb)

    def _on_clear(self, *_):
        self.buf.set_text("")
        clear_console_buffer()
        self._set_status()

    # ── Explication IA (canal partagé avec le Terminal Log) ─────────────
    def _on_explain(self, *_):
        if not self.ai_engine:
            global_log(t("widgets/console_log_dialog.py:log:188:23"))
            return
        text = self._get_text()
        if not text.strip():
            global_log(t("widgets/console_log_dialog.py:log:192:23"))
            return
        # Même mécanisme que le bouton "📤 Ouvrir dans l'Analyseur" du
        # Terminal Log : LogAnalyzerDialog + ai_engine.process_modification
        # en mode "log_analysis" — aucun nouveau moteur, juste ce bouton.
        dialog = LogAnalyzerDialog(self, self.ai_engine, global_log, initial_logs=text)
        dialog.present()
