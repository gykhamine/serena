"""Fenêtre d'autonomie complète : on tape un message, l'IA (réglée dans Paramètres › IA externe) agit sur l'ordinateur avec ses outils (commandes, fichiers)
et ses réponses s'affichent ; rien d'autre. Tout le fond est dans autonomy_agent.py ; cette fenêtre ne fait que parler et afficher."""
from __future__ import annotations
import threading
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Pango
from ..autonomy_agent import Agent
from ..config import enable_window_controls, GS_ROOT_DIR
from ..database import load_config
from ..i18n import t, tf

P = "widgets/autonomy_window.py:"
_STYLES = {  # type d'événement : (étiquette de ligne, propriétés de la zone de texte)
    "user": ("user", dict(weight=Pango.Weight.BOLD, foreground="#3584e4", pixels_above_lines=10)),
    "assistant": ("assistant", dict(pixels_above_lines=10)),
    "tool": ("tool", dict(family="monospace", foreground="#e5a50a", pixels_above_lines=6)),
    "result": ("result", dict(family="monospace", scale=0.9, foreground="#9a9996", left_margin=14)),
    "error": ("error", dict(weight=Pango.Weight.BOLD, foreground="#e01b24", pixels_above_lines=10)),
    "info": ("info", dict(style=Pango.Style.ITALIC, foreground="#9a9996")),
}


class AutonomyWindow(Gtk.Window):
    """Conversation avec une IA qui a la main sur l'ordinateur."""

    def __init__(self, parent, start_dir=None):
        super().__init__()
        self.set_default_size(900, 720)
        if parent: self.set_transient_for(parent)
        enable_window_controls(self, t(P + "title"))
        self._closed = False; self._busy = False
        self.agent = Agent(load_config, start_dir() if start_dir else GS_ROOT_DIR, self._emit)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); self.set_child(root)
        bar = Gtk.Box(spacing=6, margin_start=8, margin_end=8, margin_top=6); root.append(bar)
        self._status = Gtk.Label(xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END); bar.append(self._status)
        new = Gtk.Button(label=t(P + "new")); new.connect("clicked", self._new); bar.append(new)
        self._view = Gtk.TextView(editable=False, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR, left_margin=10, right_margin=10, top_margin=6, bottom_margin=6)
        self._buf = self._view.get_buffer(); self._end = self._buf.create_mark(None, self._buf.get_end_iter(), False)
        for tag, props in _STYLES.values(): self._buf.create_tag(tag, **props)
        root.append(Gtk.ScrolledWindow(vexpand=True, child=self._view, margin_start=8, margin_end=8))
        row = Gtk.Box(spacing=6, margin_start=8, margin_end=8, margin_bottom=8); root.append(row)
        self._entry = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, left_margin=8, right_margin=8, top_margin=6, bottom_margin=6)
        sc = Gtk.ScrolledWindow(child=self._entry, hexpand=True, min_content_height=64, max_content_height=220, propagate_natural_height=True); sc.add_css_class("card"); row.append(sc)
        keys = Gtk.EventControllerKey(); keys.connect("key-pressed", self._on_key); self._entry.add_controller(keys)
        self._send = Gtk.Button(label=t(P + "send"), valign=Gtk.Align.END); self._send.add_css_class("suggested-action"); self._send.connect("clicked", self._on_send); row.append(self._send)
        self._stop = Gtk.Button(label=t(P + "stop"), valign=Gtk.Align.END, visible=False); self._stop.add_css_class("destructive-action"); self._stop.connect("clicked", lambda *_: self.agent.stop()); row.append(self._stop)
        self.connect("close-request", self._on_close)
        self._refresh_status(); self._line("info", tf(P + "hello", self.agent.cwd)); self._entry.grab_focus()

    # ── affichage ────────────────────────────────────────────────────────────────────────────────────────────────────────────
    def _line(self, kind, text):
        end = self._buf.get_end_iter(); self._buf.insert_with_tags_by_name(end, ("\n" if self._buf.get_char_count() else "") + text, _STYLES[kind][0])
        self._buf.move_mark(self._end, self._buf.get_end_iter())
        GLib.idle_add(lambda: self._view.scroll_to_mark(self._end, 0, False, 0, 0) or False)

    def _emit(self, kind, text):
        """Appelé depuis le fil de l'agent : l'affichage se fait dans le fil de la fenêtre."""
        if not self._closed: GLib.idle_add(self._line, kind, text)

    def _refresh_status(self):
        cfg = load_config()
        if cfg.get("ia_autonomie_complete"):
            self._status.set_text(tf(P + "status_on", cfg.get("llama_modele_externe") or t(P + "local")))
        else:
            self._status.set_text(t(P + "status_off"))

    def _set_busy(self, busy):
        self._busy = busy; self._send.set_visible(not busy); self._stop.set_visible(busy); self._entry.set_sensitive(not busy)
        if not busy: self._entry.grab_focus()

    # ── actions ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
    def _new(self, *_):
        if self._busy: self.agent.stop()
        self.agent.reset(); self._buf.set_text(""); self._line("info", tf(P + "hello", self.agent.cwd))

    def _on_key(self, _c, keyval, _code, state):
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and not state & Gdk.ModifierType.SHIFT_MASK:
            self._on_send(); return True  # Entrée envoie, Maj+Entrée = nouvelle ligne
        return False

    def _on_send(self, *_):
        b = self._entry.get_buffer(); text = b.get_text(b.get_start_iter(), b.get_end_iter(), False).strip()
        if not text or self._busy: return
        cfg = load_config(); self._refresh_status()
        if not cfg.get("ia_autonomie_complete"):
            self._line("error", t(P + "need_switch")); return
        if not (cfg.get("llama_url_externe") or "").strip() and not cfg.get("llama_modele_externe"):
            self._line("error", t(P + "need_ai")); return
        b.set_text(""); self._line("user", text); self._set_busy(True)

        def run():
            self.agent.ask(text)
            if not self._closed: GLib.idle_add(self._set_busy, False)
        threading.Thread(target=run, daemon=True).start()

    def _on_close(self, *_):
        self._closed = True; self.agent.stop(); return False


def open_autonomy(app, *_):
    """Barre d'activité : une seule fenêtre ; dossier de travail de l'IA = projet ouvert, sinon dossier de travail de l'application."""
    win = getattr(app, "_autonomy_win", None)
    if win is not None and not win._closed:
        win.present(); return
    start = lambda: app.project_root or load_config().get("work_dir") or GS_ROOT_DIR
    app._autonomy_win = AutonomyWindow(app.win, start); app._autonomy_win.present()
