"""Fenêtre d'autonomie complète : on tape un message, l'IA (réglée dans Paramètres › IA externe) agit sur l'ordinateur avec ses outils (commandes, fichiers)
et ses réponses s'affichent ; rien d'autre. Tout le fond est dans autonomy_agent.py ; cette fenêtre ne fait que parler et afficher."""
from __future__ import annotations
import threading
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk, Gdk, GLib, Pango
from ..ai_engine.chat_view import _ChatView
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
        self.agent = Agent(load_config, start_dir() if start_dir else GS_ROOT_DIR, self._emit, self._confirmer)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); self.set_child(root)
        bar = Gtk.Box(spacing=6, margin_start=8, margin_end=8, margin_top=6); root.append(bar)
        self._status = Gtk.Label(xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END); bar.append(self._status)
        new = Gtk.Button(label=t(P + "new")); new.connect("clicked", self._new); bar.append(new)
        self._view = Gtk.TextView(editable=False, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR, left_margin=10, right_margin=10, top_margin=6, bottom_margin=6)
        self._buf = self._view.get_buffer(); self._end = self._buf.create_mark(None, self._buf.get_end_iter(), False)
        for tag, props in _STYLES.values(): self._buf.create_tag(tag, **props)
        root.append(Gtk.ScrolledWindow(vexpand=True, child=self._view, margin_start=8, margin_end=8))
        # Même barre de saisie que les autres dialogues IA (micro, pause, terminer, annuler, spectrogramme, envoi) ; son fil de bulles est masqué.
        self._chat = _ChatView(on_send=self._on_send, get_config=load_config); self._chat.set_vexpand(False)
        self._chat._scroll.set_visible(False)
        self._chat.add_message = lambda text, **_: self._line("error", text)  # erreurs du micro : dans la conversation
        for side in ("start", "end", "bottom"): getattr(self._chat, "set_margin_" + side)(8)
        root.append(self._chat); self._entry = self._chat.entry
        self._stop = Gtk.Button(icon_name="media-playback-stop-symbolic", tooltip_text=t(P + "stop"), valign=Gtk.Align.END, visible=False)
        self._stop.add_css_class("destructive-action"); self._stop.connect("clicked", lambda *_: self.agent.stop()); self._chat._input_bar.append(self._stop)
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

    # ── confirmation Oui / Non avant chaque commande et chaque écriture de fichier (autonomy_agent.Agent._autoriser) ──────────
    def _confirmer(self, action, doit_arreter) -> bool:
        """Appelée depuis le fil de l'agent : pose la question dans le fil GTK et attend la réponse. « Arrêter » ou la fermeture de la fenêtre = refus."""
        if self._closed:
            return False
        ev, res = threading.Event(), {"ok": False, "dlg": None}
        GLib.idle_add(self._demander, action, res, ev)
        while not ev.wait(0.3):
            if doit_arreter() or self._closed:
                GLib.idle_add(self._fermer_demande, res, ev)
                return False
        return res["ok"]

    def _demander(self, action, res, ev):
        kind = action["kind"]
        if kind == "bash":
            titre, corps, detail = t(P + "ask_bash"), tf(P + "ask_cwd", action["cwd"]), action["command"]
        else:
            titre = t(P + ("ask_modify" if kind == "modify" else "ask_create_py" if action.get("python") else "ask_create"))
            corps, detail = action["path"], action.get("preview", "")
        dlg = Adw.MessageDialog(transient_for=self, heading=titre, body=corps)
        vue = Gtk.TextView(editable=False, cursor_visible=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR, left_margin=8, right_margin=8, top_margin=6, bottom_margin=6)
        vue.get_buffer().set_text(detail)
        dlg.set_extra_child(Gtk.ScrolledWindow(child=vue, min_content_height=120, max_content_height=360, min_content_width=560, propagate_natural_height=True))
        dlg.add_response("non", t(P + "ask_no")); dlg.add_response("oui", t(P + "ask_yes"))
        dlg.set_response_appearance("oui", Adw.ResponseAppearance.SUGGESTED)
        dlg.set_default_response("non"); dlg.set_close_response("non")   # Entrée ou fermeture = refus : jamais d'autorisation par réflexe

        def repondu(d, r):
            res["ok"] = (r == "oui"); ev.set()
        dlg.connect("response", repondu)
        res["dlg"] = dlg
        dlg.present()
        return False

    def _fermer_demande(self, res, ev):
        if res.get("dlg") is not None:
            res["dlg"].close()
        ev.set()
        return False

    def _refresh_status(self):
        cfg = load_config()
        if cfg.get("ia_autonomie_complete"):
            self._status.set_text(tf(P + "status_on", cfg.get("llama_modele_externe") or t(P + "local")))
        else:
            self._status.set_text(t(P + "status_off"))

    def _set_busy(self, busy):
        self._busy = busy; self._chat.btn_send.set_visible(not busy); self._stop.set_visible(busy); self._entry.set_sensitive(not busy)
        if not busy: self._entry.grab_focus()

    # ── actions ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
    def _new(self, *_):
        if self._busy: self.agent.stop()
        self.agent.reset(); self._buf.set_text(""); self._line("info", tf(P + "hello", self.agent.cwd))

    def _on_send(self, text):
        if self._busy: self._entry.set_text(text); return
        cfg = load_config(); self._refresh_status()
        if not cfg.get("ia_autonomie_complete"):
            self._entry.set_text(text); self._line("error", t(P + "need_switch")); return
        if not (cfg.get("llama_url_externe") or "").strip() and not cfg.get("llama_modele_externe"):
            self._entry.set_text(text); self._line("error", t(P + "need_ai")); return
        self._line("user", text); self._set_busy(True)

        def run():
            self.agent.ask(text)
            if not self._closed: GLib.idle_add(self._set_busy, False)
        threading.Thread(target=run, daemon=True).start()

    def _on_close(self, *_):
        self._closed = True; self.agent.stop()
        if self._chat._mic_recording: self._chat._on_mic_cancel_clicked()  # ne laisse pas le micro ouvert
        return False


def open_autonomy(app, *_):
    """Barre d'activité : une seule fenêtre ; dossier de travail de l'IA = projet ouvert, sinon dossier de travail de l'application."""
    win = getattr(app, "_autonomy_win", None)
    if win is not None and not win._closed:
        win.present(); return
    start = lambda: app.project_root or load_config().get("work_dir") or GS_ROOT_DIR
    app._autonomy_win = AutonomyWindow(app.win, start); app._autonomy_win.present()
