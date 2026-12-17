"""Module généré automatiquement depuis widgets.py - Classe TerminalPanel"""
from ..erreurs import signaler_erreur
from ..i18n import tf
"""Module généré automatiquement depuis gy.py"""
import os, sys, re, signal, subprocess, threading, pty, select, fcntl, termios, struct, shutil, json, zipfile, csv, tempfile, time
from pathlib import Path
from datetime import datetime
import gi
from ..i18n import t
from ..ui_icons import set_glyph, icon_button
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, Gio, Gdk, Pango, GtkSource, GObject
from ..config import global_log, DEFAULT_CONFIG, VERSION, set_margins, as_session_user, clean_pty_output
from ..parser import parse_blocks
from ..ai_engine import BlockAIEngine, AIModificationDialog, LlamaSetupDialog, LogAnalyzerDialog, AICmdGeneratorDialog, BusinessProcessDialog
from ..terminal_tty import NativeTtyTerminal
from ..terminal_emu import TermEmulator, TermBufferView, attach_input, measure, pty_write
from ..terminal_readline import edit, complete, isearch, last_arg
from ..multiline_input import MultilineInput
from ..url_links import tag_urls, connect_url_clicks
from ..process_registry import REGISTRY
from ..fermeture_terminaux import reinscrire
from .process_manager_button import ProcessManagerButton
from ..shell_state import ShellState
from ..database import load_config, save_config, memory_record, add_recent_project, get_recent_projects, is_port_in_use, find_free_port, kill_process_on_port, _get_db_path, log_to_file

#  WIDGETS
# ═══════════════════════════════════════════════════════════════════════
TYPE_ICONS = {"import": "📦", "class": "🏛", "function": "⚡", "separator": "─", "comment": "💬", "other": "▪", "template": "🌐", "template_part": "🌐", "django_block": "🧩", "style": "🎨", "style_rule": "🎨", "script": "⚙️", "script_block": "⚡", "c_block": "⚙️"}



CommandInput = MultilineInput   # champ de saisie de texte long partagé (multiline_input.py) : même widget que la saisie des dialogues IA


class TabHandle:
    """Vue d'un onglet du terminal pour les fenêtres IA (même interface que le panneau, mais fixée sur cet onglet,
    même si l'utilisateur change d'onglet pendant que l'IA travaille ; onglet fermé -> onglet affiché)."""
    def __init__(self, panel, tab):
        self._panel, self._tab, self._engine = panel, tab, None
        self.get_project_root, self.get_config = panel.get_project_root, panel.get_config
    def _log(self, text, level=None): self._panel._log(text, level, self._tab)
    def _run_custom_command_text(self, cmd_text, as_root=None): self._panel._run_custom_command_text(cmd_text, self._tab, as_root)
    @property
    def ai_engine(self):
        if self._engine is None: self._engine = BlockAIEngine(config_getter=self._panel.get_config, log_callback=self._log)
        return self._engine


class TerminalPanel(Gtk.Box):
    def __init__(self, get_project_root, get_config, show_toast, on_open_console=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.get_project_root, self.get_config, self.show_toast = get_project_root, get_config, show_toast
        self._on_open_console = on_open_console  # même callback que le bouton « Console » du Control Panel (une seule implémentation)
        # Mode d'exécution des commandes tapées dans ce terminal : False =
        # utilisateur de la session graphique réelle (PAR DÉFAUT ; obligatoire
        # pour les commandes GUI comme `nautilus`, qui refusent ou se
        # comportent mal en root), True = root (l'appli tournant déjà en root
        # pour ses propres besoins système). Le toggle dans la barre de
        # commande bascule cette valeur.
        self._run_as_root = False
        # Processus lancés : registre partagé process_registry.REGISTRY (bouton ⏹ Interrompre + gestionnaire de processus)
        self.add_css_class("terminal-panel"); self._build()
        self.ai_engine = BlockAIEngine(config_getter=self.get_config, log_callback=self._log)
        for ligne in reinscrire(): self._log(ligne, "success")  # serveurs restés allumés pendant le redémarrage

    def _build(self):
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8); header.set_margin_start(8); header.set_margin_end(8); header.set_margin_top(4); header.set_margin_bottom(4)
        header.append(Gtk.Label(label=t("widgets/terminal_panel.py:32:39"), css_classes=["terminal-title"]))
        spacer = Gtk.Box(); spacer.set_hexpand(True); header.append(spacer)
        btn_analyze = Gtk.Button(icon_name="utilities-terminal-symbolic")
        btn_analyze.set_tooltip_text(t("widgets/terminal_panel.py:34:40"))
        btn_analyze.add_css_class("ctrl-btn-small")
        btn_analyze.connect("clicked", lambda *_: self._open_log_analyzer())
        header.append(btn_analyze)
        btn_open_analyzer = Gtk.Button(icon_name="document-open-symbolic")
        btn_open_analyzer.add_css_class("ctrl-btn-small")
        btn_open_analyzer.set_tooltip_text(t("widgets/terminal_panel.py:47:59"))
        btn_open_analyzer.connect("clicked", lambda *_: self._open_log_analyzer_with_output())
        header.append(btn_open_analyzer)
        btn_gen_cmd = Gtk.Button(icon_name="applications-science-symbolic")
        btn_gen_cmd.set_tooltip_text(t("widgets/terminal_panel.py:38:40"))
        btn_gen_cmd.add_css_class("ctrl-btn-small")
        btn_gen_cmd.connect("clicked", lambda *_: self._open_ai_cmd_generator())
        header.append(btn_gen_cmd)
        if self._on_open_console:
            btn_console = icon_button("open_console", css_classes=["ctrl-btn-small"])
            btn_console.connect("clicked", lambda *_: self._on_open_console())
            header.append(btn_console)
        header.append(ProcessManagerButton(css_classes=["ctrl-btn-small"]))  # gestionnaire de processus : liste + arrêt en un clic
        btn_clear = Gtk.Button(icon_name="edit-clear-symbolic"); btn_clear.add_css_class("ctrl-btn-small"); btn_clear.connect("clicked", lambda *_: self._log_buffer().set_text(""))
        btn_clear.set_tooltip_text(t("widgets/terminal_panel.py:42:38"))
        header.append(btn_clear); self.append(header); self.append(Gtk.Separator())
        
        # Onglets (comme VS Code) : un onglet = une session ; une commande bloquante (pydoc, serveur…) occupe son onglet,
        # « + » en ouvre un autre. Le contenu de chaque onglet est créé par _new_tab (mêmes tags de couleur qu'avant).
        self._tabs, self._tab_n = [], 0
        self._nb = Gtk.Notebook(); self._nb.set_scrollable(True); self._nb.set_hexpand(True); self._nb.set_vexpand(True)
        btn_new_tab = Gtk.Button(icon_name="tab-new-symbolic"); btn_new_tab.add_css_class("ctrl-btn-small"); btn_new_tab.set_tooltip_text(t("widgets/terminal_panel.py:tab_new"))
        btn_new_tab.connect("clicked", self._new_tab); self._nb.set_action_widget(btn_new_tab, Gtk.PackType.END)
        self._new_tab()
        self.append(self._nb)
        
        self.append(Gtk.Separator())
        term_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6); term_box.set_margin_top(4); term_box.set_margin_bottom(4); term_box.set_margin_start(8); term_box.set_margin_end(8)
        self.btn_priv_toggle = Gtk.Button()
        self.btn_priv_toggle.add_css_class("ctrl-btn-small")
        self.btn_priv_toggle.connect("clicked", self._on_toggle_priv_mode)
        self._update_priv_toggle_label()
        term_box.append(self.btn_priv_toggle)
        prompt = Gtk.Label(label="➜", css_classes=["terminal-prompt"]); term_box.append(prompt); self._prompt = prompt  # devient « (reverse-i-search)` ' » pendant Ctrl+R
        # Champ de saisie de texte long (plusieurs lignes : on y colle un script bash) ; Entrée exécute, Maj+Entrée = nouvelle ligne
        self.cmd_entry = CommandInput(); self.cmd_entry.set_placeholder_text(t("widgets/terminal_panel.py:78:75")); self.cmd_entry.set_tooltip_text(t("widgets/terminal_panel.py:input_hint")); self.cmd_entry.connect("submit", self._run_custom_command)
        btn_run = Gtk.Button(icon_name="media-playback-start-symbolic"); btn_run.add_css_class("ctrl-btn-start"); btn_run.connect("clicked", self._run_custom_command)
        btn_run.set_tooltip_text(t("widgets/terminal_panel.py:tip_run"))
        btn_stop = Gtk.Button(icon_name="media-playback-stop-symbolic"); btn_stop.set_tooltip_text(t("widgets/terminal_panel.py:103:100")); btn_stop.add_css_class("ctrl-btn-small"); btn_stop.connect("clicked", self._stop_commands)
        term_box.append(self.cmd_entry); term_box.append(btn_run); term_box.append(btn_stop); self.append(term_box)
        for w in (self.btn_priv_toggle, prompt, btn_run, btn_stop): w.set_valign(Gtk.Align.END)  # le champ grandit : les boutons restent alignés sur sa dernière ligne

        # ── Navigation clavier ──────────────────────────────────────────────
        # Haut/Bas dans le champ de commande rappellent l'historique (comme un
        # vrai shell) ; Ctrl+L (depuis n'importe quel point du panneau) efface
        # le log, équivalent clavier du bouton 🗑 Clear.
        self._cmd_history = []        # commandes exécutées, dans l'ordre chronologique
        self._cmd_history_idx = None  # position courante dans l'historique (None = pas en cours de rappel)
        self._kill, self._kchain, self._is, self._la, self._tab_seen = "", False, None, None, None  # presse-papiers de coupe (Ctrl+K/U/W), recherche Ctrl+R, Alt+., double Tab
        # Pendant un programme plein écran, les touches tapées dans le champ vont au programme (clavier complet, collage protégé).
        attach_input(self.cmd_entry, self._fs_tbv, lambda d: self._fs_send(self._cur(), d), mouse=False)
        entry_key_ctrl = Gtk.EventControllerKey(); entry_key_ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        entry_key_ctrl.connect("key-pressed", self._on_cmd_entry_key_pressed)
        self.cmd_entry.add_controller(entry_key_ctrl)
        panel_key_ctrl = Gtk.EventControllerKey()
        panel_key_ctrl.connect("key-pressed", self._on_panel_key_pressed)
        self.add_controller(panel_key_ctrl)
        self._nb.connect("switch-page", self._on_tab_switched)

    def _update_priv_toggle_label(self):
        if self._run_as_root:
            set_glyph(self.btn_priv_toggle, "🔐")
            self.btn_priv_toggle.set_tooltip_text(t("widgets/terminal_panel.py:122:51"))
        else:
            set_glyph(self.btn_priv_toggle, "👤")
            self.btn_priv_toggle.set_tooltip_text(t("widgets/terminal_panel.py:125:51"))

    def _on_toggle_priv_mode(self, *_):
        self._run_as_root = not self._run_as_root
        self._update_priv_toggle_label()
        mode = "root" if self._run_as_root else "utilisateur"
        self._log(tf("widgets/terminal_panel.py:r:136:18", mode), level="warning")

    def _log_buffer(self):
        """Tampon du journal de l'onglet affiché (pendant un programme plein écran la vue montre l'écran émulé, pas le journal)."""
        return self._cur().get("log_buf") or self.log_view.get_buffer()

    def _on_panel_key_pressed(self, controller, keyval, keycode, state):
        if keyval in (Gdk.KEY_l, Gdk.KEY_L) and (state & Gdk.ModifierType.CONTROL_MASK):
            self._log_buffer().set_text("")
            return True
        return self._term_key(keyval, state)

    def _on_cmd_entry_key_pressed(self, controller, keyval, keycode, state):
        M, e, tab = Gdk.ModifierType, self.cmd_entry, self._cur()
        if self._term_key(keyval, state, e): return True
        if keyval in (Gdk.KEY_c, Gdk.KEY_C) and (state & M.CONTROL_MASK) and not state & (M.SHIFT_MASK | M.ALT_MASK) and not e.has_selection():
            if tab["busy"]: self._interrupt(tab)   # Ctrl+C = vrai SIGINT (^C) comme dans un terminal Linux
            elif e.get_text(): self._log("^C", "log", tab); e.set_text(""); self._cmd_history_idx = None   # ligne en cours abandonnée
            return True
        if keyval in (Gdk.KEY_d, Gdk.KEY_D) and (state & M.CONTROL_MASK) and tab["busy"] and tab.get("master") is not None and not e.get_text():
            self._fs_send(tab, b"\x04"); return True  # Ctrl+D sur un champ vide : fin de saisie (EOF) pour le programme en cours
        if e.get_visibility() and self._readline_key(controller, keyval, state, e, tab): return True
        if state & (M.SHIFT_MASK | M.CONTROL_MASK | M.ALT_MASK): return False
        # Haut/Bas : historique, seulement depuis la première / dernière ligne du champ (ailleurs ils déplacent le curseur dans le texte)
        if keyval == Gdk.KEY_Up and e.at_first_line():
            if self._cmd_history:
                if self._cmd_history_idx is None:
                    self._cmd_history_idx = len(self._cmd_history) - 1
                elif self._cmd_history_idx > 0:
                    self._cmd_history_idx -= 1
                e.set_text(self._cmd_history[self._cmd_history_idx]); e.set_position(-1)
            return True
        if keyval == Gdk.KEY_Down and e.at_last_line() and self._cmd_history_idx is not None:
            if self._cmd_history_idx < len(self._cmd_history) - 1:
                self._cmd_history_idx += 1
                e.set_text(self._cmd_history[self._cmd_history_idx])
            else:
                self._cmd_history_idx = None
                e.set_text("")
            e.set_position(-1); return True
        return False

    # ── Raccourcis d'un terminal Linux classique (logique pure : terminal_readline.py) ──────────────────
    _RL_CTRL = {"a": "home", "e": "end", "b": "left", "f": "right", "k": "kill_eol", "u": "kill_bol", "w": "kill_word_back", "t": "transpose", "h": "backspace"}
    _RL_ALT = {"b": "word_left", "f": "word_right", "d": "kill_word_fwd", "BackSpace": "kill_word_back_alt"}

    def _term_key(self, keyval, state, e=None):
        """Onglets (Ctrl+Maj+T / Ctrl+Maj+W, Ctrl+PgHaut/PgBas, Ctrl+Tab), défilement (Maj+PgHaut/PgBas), copier/coller (Ctrl+Maj+C / V)."""
        M = Gdk.ModifierType; ctrl, shift = bool(state & M.CONTROL_MASK), bool(state & M.SHIFT_MASK)
        n = Gdk.keyval_name(keyval) or ""; k = n.lower() if len(n) == 1 else n
        if state & M.ALT_MASK: return False
        if ctrl and shift and k == "t": self._new_tab(); return True
        if ctrl and shift and k == "w": self._close_tab(self._cur()); return True
        step = (1 if k in ("Page_Down", "Tab") else -1 if k in ("Page_Up", "ISO_Left_Tab") else 0) if ctrl and (not shift or k == "ISO_Left_Tab") else 0
        if step:
            self._nb.set_current_page((self._nb.get_current_page() + step) % self._nb.get_n_pages()); self.cmd_entry.grab_focus(); return True
        if shift and not ctrl and k in ("Page_Up", "Page_Down"):
            adj = self._cur()["scroll"].get_vadjustment(); adj.set_value(adj.get_value() + (0.9 if k == "Page_Down" else -0.9) * adj.get_page_size()); return True
        if ctrl and shift and k == "c":
            for v in ((e.tv,) if e is not None else ()) + (self._cur()["view"],):
                if v.get_buffer().get_has_selection(): v.get_buffer().copy_clipboard(v.get_clipboard()); break
            return True
        if ctrl and shift and k == "v" and self.cmd_entry.get_visibility(): self.cmd_entry.grab_focus(); self.cmd_entry.paste(); return True
        return False

    def _interrupt(self, tab):
        """Ctrl+C : ^C envoyé par le pty (SIGINT, le programme le gère) ; deux fois en moins de 1,5 s : arrêt forcé (⏹)."""
        now = time.monotonic()
        if tab.get("master") is not None and now - tab.get("ctrlc", 0) > 1.5: self._fs_send(tab, b"\x03")
        else: self._stop_commands()
        tab["ctrlc"] = now

    def _readline_key(self, controller, keyval, state, e, tab):
        """Édition façon readline/bash dans le champ (Ctrl+A/E/B/F/K/U/W/T/Y/D/H, Alt+B/F/D/Retour/.), Tab = complétion, Ctrl+R = recherche, Ctrl+P/N, Ctrl+\\."""
        M = Gdk.ModifierType; ctrl, alt, shift = bool(state & M.CONTROL_MASK), bool(state & M.ALT_MASK), bool(state & M.SHIFT_MASK)
        n = Gdk.keyval_name(keyval) or ""; k = n.lower() if len(n) == 1 else n
        chain, self._kchain, la, self._la = self._kchain, False, self._la, None
        if self._is is not None:
            r = self._isearch_key(keyval, n, k, ctrl, alt, e)
            if r is not None: return r
        if n.startswith(("Shift", "Control", "Alt", "Meta", "Super", "Caps", "ISO_Level3")): return False
        pos, text = e.cursor(), e.get_text()
        if k == "Tab" and not (ctrl or alt or shift): self._complete_tab(e, tab); return True   # Tab ne quitte jamais le champ
        if ctrl and not alt and not shift:
            if k == "r": self._is = {"q": "", "i": len(self._cmd_history), "orig": text, "fwd": False, "fail": False}; self._isearch_show(); return True
            if k == "backslash" and tab["busy"]: self._fs_send(tab, b"\x1c"); return True   # SIGQUIT
            if k in ("p", "n"):
                if not self._on_cmd_entry_key_pressed(controller, Gdk.KEY_Up if k == "p" else Gdk.KEY_Down, 0, 0):
                    e.tv.emit("move-cursor", Gtk.MovementStep.DISPLAY_LINES, -1 if k == "p" else 1, False)
                return True
            if k == "y": e.splice(pos, pos, self._kill, pos + len(self._kill)); return True
            if k == "d":
                if text: self._kchain = False; r = edit("delete_char", text, pos); r and e.splice(r[0], r[1], r[2], r[3]); return True
                if not tab["busy"] and len(self._tabs) > 1: self._close_tab(tab)   # Ctrl+D sur ligne vide, rien en cours : « exit »
                return True
        if alt and not ctrl and not shift and k == "period":   # Alt+. : dernier mot de la commande précédente (répété : de la précédente encore)
            nb = la["n"] + 1 if la and la["end"] == pos else 0; w = last_arg(self._cmd_history, nb)
            if w is not None: a = la["start"] if la and la["end"] == pos else pos; e.splice(a, pos, w, a + len(w)); self._la = {"n": nb, "start": a, "end": a + len(w)}
            return True
        cmd = (self._RL_CTRL if ctrl and not alt and not shift else self._RL_ALT if alt and not ctrl and not shift else {}).get(k)
        if not cmd: return False
        r = edit(cmd, text, pos)
        if r:
            a, b, new, cur, kill, d = r; e.splice(a, b, new, cur)
            if kill: self._kill = (kill + self._kill if d == "b" else self._kill + kill) if chain else kill; self._kchain = True
        return True

    def _complete_tab(self, e, tab):
        """Tab : complète commande / fichier / $VARIABLE (dossier de l'onglet) ; 2e Tab sans progrès : liste des possibilités, comme bash."""
        if tab["busy"] or tab["awaiting"] is not None: return   # le champ ne contient pas une commande de shell
        text, pos, sh = e.get_text(), e.cursor(), tab["sh"]
        env = {**os.environ, **{kk: v for kk, v in sh.env.items() if v is not None}}
        a, rep, cands = complete(text, pos, sh.start_dir(self.get_project_root()), env, re.findall(r"^alias (?:-- )?([^=\s]+)=", sh.rc, re.M))
        if rep is not None: e.splice(a, pos, rep, a + len(rep)); self._tab_seen = (e.get_text(), e.cursor()); return
        if 0 < len(cands) <= 200 and self._tab_seen == (text, pos):
            w = max(map(len, cands)) + 2; c = max(1, 100 // w); r = -(-len(cands) // c)
            self._log("\n" + "\n".join("".join(x.ljust(w) for x in cands[i::r]).rstrip() for i in range(r)), "log", tab)
        self._tab_seen = (text, pos)

    def _isearch_show(self):
        s = self._is; self._prompt.set_text(("(failed " if s["fail"] else "(") + ("forward" if s["fwd"] else "reverse") + "-i-search)`" + s["q"] + "':")

    def _isearch_find(self, e, start, step):
        s = self._is; i = isearch(self._cmd_history, s["q"], start, step); s["fail"] = bool(s["q"]) and i is None
        if i is not None: s["i"] = i; e.set_text(self._cmd_history[i]); e.set_position(-1)
        self._isearch_show()

    def _isearch_key(self, keyval, n, k, ctrl, alt, e):
        """Touche pendant Ctrl+R/Ctrl+S. Vrai/Faux = touche traitée ou laissée au champ ; None = recherche terminée, la touche s'applique normalement."""
        if n.startswith(("Shift", "Control", "Alt", "Meta", "Super", "Caps", "ISO_Level3")): return False
        s = self._is; fin = lambda restore: (setattr(self, "_is", None), self._prompt.set_text("➜"), restore and (e.set_text(s["orig"]), e.set_position(-1)))
        if ctrl and k in ("r", "s"): s["fwd"] = k == "s"; self._isearch_find(e, s["i"] + (1 if s["fwd"] else -1), 1 if s["fwd"] else -1); return True
        if n == "Escape" or (ctrl and k in ("g", "c")): fin(True); return True
        if n == "BackSpace":
            s["q"] = s["q"][:-1]
            if s["q"]: self._isearch_find(e, len(self._cmd_history) - 1, -1)
            else: s["i"], s["fail"] = len(self._cmd_history), False; e.set_text(s["orig"]); e.set_position(-1); self._isearch_show()
            return True
        u = Gdk.keyval_to_unicode(keyval)
        if not ctrl and not alt and u >= 32 and u != 127: s["q"] += chr(u); self._isearch_find(e, s["i"], 1 if s["fwd"] else -1); return True
        fin(False); self._cmd_history_idx = None
        return False if n in ("Return", "KP_Enter", "ISO_Enter") else None

    def _handle(self, tab):
        """Poignée liée à UN onglet : journal, commandes et moteur IA des fenêtres IA vont toujours à cet onglet."""
        if not tab.get("handle"): tab["handle"] = TabHandle(self, tab)
        return tab["handle"]

    def _open_log_analyzer(self, *_):
        h = self._handle(self._cur())
        dialog = LogAnalyzerDialog(self.get_root(), h.ai_engine, h._log)
        dialog.present()

    def _open_log_analyzer_with_output(self, *_):
        """Ouvre l'Analyseur de Logs IA avec le contenu déjà présent dans ce
        Terminal Log (self.log_view) pré-chargé — évite le copier/coller
        manuel demandé jusqu'ici par le bouton "🔍 Analyseur Logs IA"."""
        tab = self._cur(); h = self._handle(tab); buf = tab.get("log_buf") or tab["view"].get_buffer()
        current_output = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)
        dialog = LogAnalyzerDialog(self.get_root(), h.ai_engine, h._log, initial_logs=current_output)
        dialog.present()

    def _open_ai_cmd_generator(self, *_):
        dialog = AICmdGeneratorDialog(self.get_root(), self._handle(self._cur()))
        dialog.present()

    # Règles de classification déterministes (aucun tirage au sort) : on
    # regarde d'abord les motifs les plus précis ("Finished (code N)"),
    # puis les préfixes/emoji déjà utilisés partout dans ce fichier
    # (💻 $, ✅, ❌), puis des mots-clés génériques d'erreur/avertissement.
    # Une ligne qui ne correspond à rien de connu reste "log" (bleu par défaut).
    _LOG_LEVEL_PATTERNS = (
        (re.compile(r"finished \(code (-?\d+)\)", re.IGNORECASE), None),  # cas spécial, traité à part
        (re.compile(r"^✅"), "success"),
        (re.compile(r"^❌"), "error"),
        (re.compile(r"^⚠"), "warning"),
        (re.compile(r"^💻\s*\$"), "command"),
        (re.compile(r"\btraceback\b|\berreur\b|\berror\b", re.IGNORECASE), "error"),
        (re.compile(r"\bavertissement\b|\bwarning\b", re.IGNORECASE), "warning"),
    )

    def _classify_log_level(self, text: str) -> str:
        t = text.strip()
        m = re.search(r"finished \(code (-?\d+)\)", t, re.IGNORECASE)
        if m:
            return "success" if m.group(1) == "0" else "error"
        for pattern, level in self._LOG_LEVEL_PATTERNS:
            if level and pattern.search(t):
                return level
        return "log"

    def _log(self, text: str, level: str = None, tab=None):
        lvl = level or self._classify_log_level(text)
        tag_name = {"error": "log-error", "success": "log-success", "warning": "log-warning", "command": "log-command"}.get(lvl, "log-default")
        def _append():
            tb = tab if tab in self._tabs else self._cur()   # sans onglet précisé (ou onglet fermé) (logs de l'application) : l'onglet affiché
            view = tb["view"]; buf = tb.get("log_buf") or view.get_buffer()  # journal réel, même pendant un programme plein écran
            start_offset = buf.get_end_iter().get_offset()
            buf.insert(buf.get_end_iter(), f"[{datetime.now().strftime('%H:%M:%S')}] {text}\n")
            buf.apply_tag_by_name(tag_name, buf.get_iter_at_offset(start_offset), buf.get_end_iter())
            tag_urls(buf, start_offset)
            if not tb.get("log_buf"): adj = view.get_parent().get_vadjustment(); adj.set_value(adj.get_upper())
            if tb is not self._cur(): tb["unread"] = True; self._refresh_title(tb)
            # Tout log ramène le focus au terminal (point de passage unique
            # app/shell.py::_focus_terminal_panel — réduit un dialogue du
            # stack sans jamais le fermer, contexte conservé).
            win = self.get_root()
            focus_terminal = getattr(win, "_focus_terminal_panel", None)
            if focus_terminal is not None:
                focus_terminal()
        GLib.idle_add(_append); log_to_file(self.get_config(), text)

    # ── Onglets ─────────────────────────────────────────────────────────────────────
    @property
    def log_view(self):
        return self._cur()["view"]

    def _cur(self):
        page = self._nb.get_nth_page(self._nb.get_current_page())
        return next((x for x in self._tabs if x["scroll"] is page), self._tabs[0])

    def _new_tab(self, *_):
        self._tab_n += 1
        view = GtkSource.View()
        view.set_editable(False); view.set_monospace(True); view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        view.set_cursor_visible(False); view.set_show_line_numbers(False); view.add_css_class("log-view")
        # Coloration : logique fixe (aucun langage/thème GtkSource), une seule fois par ligne, via des TextTag à couleur fixe.
        buf = view.get_buffer()
        # Couleurs pensées pour le fond sombre : en thème BLANC elles sont assombries (teinte gardée), sinon bleu pâle sur blanc = illisible.
        try:
            from ..styles_unifie import est_clair, _clair
            clair = bool(est_clair())
        except Exception:
            clair, _clair = False, None
        for name, color in (("log-error", "#e74c3c"), ("log-success", "#2ecc71"), ("log-warning", "#f39c12")):   # états : couleurs sémantiques
            buf.create_tag(name, foreground=_clair(color, texte=True) if clair else color)
        # Texte normal : noir en thème blanc, blanc en thème noir (plus de bleu) ; les commandes tapées restent repérables en gras.
        texte = "#000000" if clair else "#ffffff"
        buf.create_tag("log-command", foreground=texte, weight=Pango.Weight.BOLD)
        buf.create_tag("log-default", foreground=texte)
        # Les couleurs des tags sont fixées à la création : si le thème change ensuite (ou était mal détecté au démarrage), le texte
        # restait blanc sur fond blanc (le fond, lui, suit le CSS). On les repose à chaque changement de thème.
        # Référence faible sur la VUE (gardée par l'onglet) et non sur le tampon : l'enveloppe Python du tampon est libérée dès la fin
        # de cette méthode, le rappel se retirait alors au premier changement de thème.
        view._gy_log_buf = buf
        def _recolorer(_wview=__import__("weakref").ref(view)):
            v = _wview()
            if v is None: return False   # onglet fermé : le rappel se retire
            b = v._gy_log_buf
            from ..styles_unifie import est_clair as _ec, _clair as _cl
            c = bool(_ec()); table = b.get_tag_table()
            for _n, _col in (("log-error", "#e74c3c"), ("log-success", "#2ecc71"), ("log-warning", "#f39c12")):
                _tg = table.lookup(_n)
                if _tg is not None: _tg.set_property("foreground", _cl(_col, texte=True) if c else _col)
            for _n in ("log-command", "log-default"):
                _tg = table.lookup(_n)
                if _tg is not None: _tg.set_property("foreground", "#000000" if c else "#ffffff")
            _tg = table.lookup("gs-url")
            if _tg is not None: _tg.set_property("foreground", "#005a9e" if c else "#6bcfff")
            tbv = getattr(v, "_gy_tbv", None)   # programme plein écran en cours : couleurs par défaut reposées aussi
            if tbv is not None:
                tbv.fg, tbv.bg = ("#000000", _cl("#1a1c1f")) if c else ("#ffffff", "#1a1c1f")
                tbv.emu.mark_all(); tbv.refresh(v)
            return True
        try:
            from ..styles_unifie import au_changement_theme
            au_changement_theme(_recolorer); _recolorer()   # _recolorer() aussi tout de suite : aligne les tags sur le thème réel
        except Exception:
            signaler_erreur()
        connect_url_clicks(view)  # créé APRÈS les tags de niveau : sa couleur l'emporte ; clic = ouverture dans le navigateur
        _recolorer()   # couleur des liens selon le thème
        scroll = Gtk.ScrolledWindow(); scroll.set_hexpand(True); scroll.set_vexpand(True); scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); scroll.set_child(view)
        tab = {"view": view, "scroll": scroll, "n": self._tab_n, "name": tf("widgets/terminal_panel.py:tab_name", self._tab_n), "busy": 0, "awaiting": None, "prompt": "", "secret": False, "unread": False, "procs": [], "fs": False, "emu": None, "tbv": None, "log_buf": None, "fs_q": [], "handle": None, "sh": ShellState()}
        attach_input(view, lambda t=tab: t["tbv"] if t["fs"] and t["emu"] is not None else None, lambda d, t=tab: self._fs_send(t, d))  # clavier/souris/molette/collage -> programme plein écran
        title = Gtk.Label(label=tab["name"]); close = Gtk.Button(icon_name="window-close-symbolic"); close.add_css_class("flat"); close.add_css_class("circular")
        close.set_tooltip_text(t("widgets/terminal_panel.py:tip_tab_close"))
        close.connect("clicked", lambda *_: self._close_tab(tab))
        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4); head.append(title); head.append(close)
        tab["title"] = title; self._tabs.append(tab)
        self._nb.set_current_page(self._nb.append_page(scroll, head))
        if hasattr(self, "cmd_entry"): self.cmd_entry.grab_focus()
        return tab

    def _close_tab(self, tab):
        if len(self._tabs) < 2: return  # toujours au moins un onglet
        if tab["tbv"] is not None: tab["tbv"].stop_blink()
        for pr in tab["procs"]:
            if pr.poll() is None: REGISTRY.kill(pr)  # fermer l'onglet = arrêter ce qu'il exécute (comme VS Code)
        self._nb.remove_page(self._nb.page_num(tab["scroll"])); self._tabs.remove(tab)

    def _refresh_title(self, tab):
        tab["title"].set_text(("❓ " if tab["awaiting"] is not None else "⏳ " if tab["busy"] else "") + ("● " if tab["unread"] else "") + tab["name"])

    def _on_tab_switched(self, nb, page, num):
        tab = next((x for x in self._tabs if x["scroll"] is page), None)
        if tab: tab["unread"] = False; self._refresh_title(tab); self._sync_entry(tab)

    def _sync_entry(self, tab=None):
        """Zone de saisie = reflet de l'onglet affiché : invite en attente (masquée si mot de passe), commande en cours, ou libre."""
        tab = tab or self._cur(); e = self.cmd_entry
        vis = not (tab["awaiting"] is not None and tab["secret"])
        if vis != e.get_visibility(): e.set_text("")
        e.set_visibility(vis)
        if tab["awaiting"] is not None: e.set_placeholder_text(tab["prompt"][-60:])
        elif tab["busy"]: e.set_placeholder_text(t("widgets/terminal_panel.py:tab_busy_hint"))
        else: e.set_placeholder_text(t("widgets/terminal_panel.py:78:75"))

    def _run_custom_command_text(self, cmd_text, tab=None, as_root=None):
        tab = tab if tab in self._tabs else self._cur()
        if tab["busy"]: tab = self._new_tab()  # appel programmatique : jamais deux commandes dans le même onglet
        tab["busy"] += 1; tab["name"] = f"{tab['n']}: {cmd_text.strip().split(chr(10), 1)[0][:18]}"; self._refresh_title(tab); self._sync_entry(tab)
        self._log("💻 $ " + cmd_text.replace("\n", "\n> "), level="command", tab=tab)  # script de plusieurs lignes : continuation « > » comme un shell
        root = self.get_project_root()
        run_as_root = self._run_as_root if as_root is None else bool(as_root)   # as_root=True : cette commande en root, quel que soit le réglage de l'onglet
        other_user = os.geteuid() == 0 and not run_as_root
        sh = tab["sh"]; script, wd, start = sh.prepare(cmd_text, root, run_as_root, other_user)  # l'onglet garde dossier, variables, alias… d'une commande à l'autre (cd, export…)
        def _thread():
            try:
                env = os.environ.copy(); env["PYTHONUNBUFFERED"] = "1"; env["DJANGO_COLORS"] = "nocolor"
                # Exécution sous pty (comme un vrai terminal Linux) : sudo/ssh/pydoc… peuvent
                # demander mot de passe ou réponse ; stdout+stderr fusionnés dans un seul flux.
                master, slave = pty.openpty()
                fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 200, 0, 0))
                kw = dict(cwd=start, stdin=slave, stdout=slave, stderr=slave, env=env, start_new_session=True, preexec_fn=lambda: fcntl.ioctl(0, termios.TIOCSCTTY, 0))
                if run_as_root or os.geteuid() != 0:
                    # Comportement historique : on lance tel quel (déjà root
                    # si l'appli tourne en root, sinon déjà utilisateur normal).
                    proc = subprocess.Popen(script, shell=True, executable="/bin/bash", **kw)
                else:
                    # Mode utilisateur explicite alors que l'appli tourne en
                    # root : on redescend dans la session graphique réelle
                    # (nécessaire pour les commandes GUI comme `nautilus`,
                    # qui refusent de démarrer en root).
                    proc = subprocess.Popen(as_session_user(["bash", "-c", script]), shell=False, **kw)
                os.close(slave)
                REGISTRY.add(proc, cmd_text, "terminal"); tab["procs"].append(proc)
                tab["master"], tab["size"] = master, None; GLib.idle_add(self._apply_winsize, tab)
                self._pty_pump(proc, master, tab)
                tab["master"] = None
                try: os.close(master)
                except OSError: signaler_erreur()
                proc.wait()
                REGISTRY.finish(proc)
                new_cwd = sh.collect(wd)
                if new_cwd: GLib.idle_add(self._log, f"📂 {new_cwd}", "log", tab)  # `cd` : le nouveau dossier de l'onglet
                if proc.returncode == 0:
                    GLib.idle_add(self._log, f"✅ Finished (code {proc.returncode})", "success", tab)
                else:
                    GLib.idle_add(self._log, f"❌ Finished (code {proc.returncode})", "error", tab)
            except Exception as e: GLib.idle_add(self._log, f"❌ Error: {e}", "error", tab)
            finally: sh.cleanup(wd); GLib.idle_add(self._tab_done, tab)
        threading.Thread(target=_thread, daemon=True).start()

    # Un programme plein écran (vim, nano, htop, less, top, mc...) annonce l'écran alternatif ou le clavier d'application
    _FS_RE = re.compile(rb"\x1b\[\?(?:1049|1047|47|1)h")

    def _fs_size(self, tab):
        cw, ch = measure(tab["view"]); w, h = tab["scroll"].get_width() - 16, tab["scroll"].get_height() - 16  # 16 = padding CSS de .log-view
        return (max(int(h // ch), 5), max(int(w // cw) - 1, 20)) if cw > 0 and ch > 0 and w > 50 and h > 20 else (24, 80)

    def _fs_tbv(self):
        """Affichage émulé de l'onglet affiché s'il exécute un programme plein écran, sinon None."""
        t = self._cur()
        return t["tbv"] if t["fs"] and t["emu"] is not None else None

    def _fs_send(self, tab, data):
        pty_write(tab.get("master"), data)

    def _fs_enter(self, tab):
        """L'onglet affiche l'écran du programme (émulation xterm) à la place du journal ; le journal revient à la sortie."""
        if tab["emu"] is not None or not tab["fs"]: return
        view = tab["view"]; rows, cols = self._fs_size(tab)
        fsbuf = GtkSource.Buffer(); fsbuf.set_highlight_syntax(False); fsbuf.set_highlight_matching_brackets(False)
        try:   # programme plein écran : mêmes couleurs que le journal, foncées sur fond blanc en thème blanc
            from ..styles_unifie import est_clair, _clair
            _fs_fg, _fs_bg = ("#000000", _clair("#1a1c1f")) if est_clair() else ("#ffffff", "#1a1c1f")   # texte noir en thème blanc, blanc en thème noir
        except Exception:
            _fs_fg, _fs_bg = "#ffffff", "#1a1c1f"
        tab["emu"] = TermEmulator(rows, cols, write=lambda d, t=tab: self._fs_send(t, d)); tab["tbv"] = TermBufferView(fsbuf, tab["emu"], fg=_fs_fg, bg=_fs_bg, view=view)  # couleurs par défaut = celles du journal (.log-view)
        view._gy_tbv = tab["tbv"]
        tab["log_buf"], tab["wrap"], tab["size"] = view.get_buffer(), view.get_wrap_mode(), None
        view.set_buffer(fsbuf); view.set_wrap_mode(Gtk.WrapMode.NONE); view.grab_focus()
        # Le programme reste DANS l'espace alloué au terminal : défilement horizontal externe (la largeur du contenu ne réclame jamais
        # de place), tout ce qui dépasserait est rogné. La grille a exactement les colonnes/lignes de cette zone.
        tab["scroll"].set_policy(Gtk.PolicyType.EXTERNAL, Gtk.PolicyType.AUTOMATIC); tab["scroll"].set_overflow(Gtk.Overflow.HIDDEN); tab["tbv"].start_blink()
        GLib.idle_add(self._apply_winsize, tab)

    def _fs_feed(self, tab, data):
        tab["fs_q"].append(data)
        if len(tab["fs_q"]) == 1: GLib.timeout_add(15, self._fs_flush, tab)  # regroupe les rafales : une mise à jour d'écran par ~15 ms

    def _fs_flush(self, tab):
        data, tab["fs_q"] = b"".join(tab["fs_q"]), []
        if tab["emu"] is None:  # programme déjà terminé : ce qui reste est du texte normal
            for ln in clean_pty_output(data.decode("utf-8", errors="replace")).split("\n"):
                if ln.strip(): self._log(ln.rstrip(), None, tab)
            return False
        self._apply_winsize(tab); tab["emu"].feed(data); tab["tbv"].refresh(tab["view"])
        if not tab["emu"].alt and not tab["emu"].app_cursor: self._fs_leave(tab)  # le programme a rendu l'écran
        return False

    def _fs_leave(self, tab):
        tab["fs"] = False
        if tab["emu"] is None: return
        if tab["fs_q"]: tab["emu"].feed(b"".join(tab["fs_q"])); tab["fs_q"] = []
        view = tab["view"]; tab["tbv"].stop_blink(); tab["scroll"].set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        view.set_buffer(tab["log_buf"]); view.set_wrap_mode(tab["wrap"])
        tab["emu"] = tab["tbv"] = tab["log_buf"] = view._gy_tbv = None; tab["size"] = None
        adj = view.get_parent().get_vadjustment(); adj.set_value(adj.get_upper())
        if tab is self._cur(): self.cmd_entry.grab_focus()

    _PROMPT_END_RE = re.compile(r"[:?>\]\)]\s*$")
    _SECRET_RE = re.compile(r"pass(word|phrase)|mot de passe|passcode|\bPIN\b", re.IGNORECASE)

    def _pty_pump(self, proc, master, tab):
        """Lit le pty : lignes complètes -> log de l'onglet ; fragment sans \n qui se termine par un
        signe d'invite (: ? > ] )) après 0,4 s de silence -> zone de saisie (_pty_prompt)."""
        buf = ""
        while True:
            try: ready = select.select([master], [], [], 0.4)[0]
            except (OSError, ValueError): break
            if not ready: GLib.idle_add(self._apply_winsize, tab)  # suit le redimensionnement de l'onglet
            if ready:
                try: data = os.read(master, 4096)
                except OSError: break
                if not data: break
                if tab["fs"]: GLib.idle_add(self._fs_feed, tab, data); continue  # programme plein écran : octets bruts vers l'émulateur
                if self._FS_RE.search(data):
                    if buf.strip(): GLib.idle_add(self._log, buf.rstrip(), None, tab); buf = ""
                    tab["fs"] = True; GLib.idle_add(self._fs_enter, tab); GLib.idle_add(self._fs_feed, tab, data); continue
                *lines, buf = (buf + clean_pty_output(data.decode("utf-8", errors="replace"))).split("\n")
                for ln in lines:
                    if ln.strip(): GLib.idle_add(self._log, ln.rstrip(), None, tab)
            elif buf.strip():
                if proc.poll() is None and self._PROMPT_END_RE.search(buf): GLib.idle_add(self._pty_prompt, tab, master, buf)
                else: GLib.idle_add(self._log, buf.rstrip(), None, tab)
                buf = ""
        if buf.strip(): GLib.idle_add(self._log, buf.rstrip(), None, tab)
        if tab["fs"]: GLib.idle_add(self._fs_leave, tab)
        GLib.idle_add(self._end_input_mode, tab, master)

    def _pty_prompt(self, tab, master, text):
        self._log(text.rstrip(), level="warning", tab=tab)
        tab["awaiting"], tab["prompt"], tab["secret"] = master, text.strip(), bool(self._SECRET_RE.search(text))
        self._refresh_title(tab)
        if tab is self._cur():
            self._sync_entry(tab); self.cmd_entry.set_text(""); GLib.timeout_add(200, lambda: self.cmd_entry.grab_focus() and False)

    def _end_input_mode(self, tab, master=None):
        if master is not None and tab["awaiting"] != master: return
        tab["awaiting"] = None; self._refresh_title(tab)
        if tab is self._cur(): self._sync_entry(tab)

    def _apply_winsize(self, tab):
        """Applique au pty de l'onglet la taille réelle de son affichage (colonnes moins le préfixe horodaté « [hh:mm:ss] »)."""
        m, v = tab.get("master"), tab["view"]
        if tab.get("emu") is not None:  # programme plein écran : colonnes/lignes réelles, sans préfixe horodaté
            size = self._fs_size(tab)
            if m is not None and size != tab.get("size"):
                tab["size"] = size; tab["emu"].resize(*size)
                try: fcntl.ioctl(m, termios.TIOCSWINSZ, struct.pack("HHHH", size[0], size[1], 0, 0))
                except OSError: signaler_erreur()
                tab["tbv"].refresh(v, force=True)
            return False
        w, h = v.get_width(), v.get_height()
        if m is None or w < 50 or h < 20: return False
        cw, ch = v.create_pango_layout("M").get_pixel_size()
        size = (max(h // max(ch, 1), 5), max(w // max(cw, 1) - 11, 20))
        if size != tab.get("size"):
            tab["size"] = size
            try: fcntl.ioctl(m, termios.TIOCSWINSZ, struct.pack("HHHH", size[0], size[1], 0, 0))
            except OSError: signaler_erreur()
        return False

    def _tab_done(self, tab):
        tab["busy"] = max(0, tab["busy"] - 1); tab["procs"] = [pr for pr in tab["procs"] if pr.poll() is None]
        self._refresh_title(tab)
        if tab is self._cur(): self._sync_entry(tab)

    def _stop_commands(self, *_):
        # Arrête les commandes de l'onglet affiché (SIGTERM puis SIGKILL sur tout le groupe) ; tout arrêter : gestionnaire de processus.
        tab = self._cur(); run = [pr for pr in tab["procs"] if pr.poll() is None]
        for pr in run: REGISTRY.kill(pr)
        self._log(t("widgets/terminal_panel.py:stopped") if run else t("widgets/terminal_panel.py:r:268:55"), "error", tab)

    def _run_custom_command(self, *_):
        tab = self._cur(); fd = tab["awaiting"]
        if fd is not None:  # le programme de cet onglet attend une réponse : la saisie lui est envoyée telle quelle
            txt = self.cmd_entry.get_text(); self.cmd_entry.set_text(""); self._end_input_mode(tab)
            pty_write(fd, (txt + "\n").encode())  # plusieurs lignes collées : envoyées d'un bloc (en arrière-plan si volumineux)
            return
        if tab["busy"] and tab.get("master") is not None:  # programme en cours sous pty (input() sans signe d'invite, etc.) : la saisie lui est envoyée, comme dans un vrai terminal
            txt = self.cmd_entry.get_text(); self.cmd_entry.set_text("")
            pty_write(tab["master"], (txt + "\n").encode()); return
        if tab["busy"]:  # commande bloquante en cours dans cet onglet : on attend, ou « + » pour un nouvel onglet
            self._log(t("widgets/terminal_panel.py:tab_busy_log"), "warning", tab); return
        cmd_text = self.cmd_entry.get_text().replace("\r\n", "\n").replace("\r", "\n").strip()  # collage de Windows : \r\n -> \n
        if not cmd_text: return
        if not self._cmd_history or self._cmd_history[-1] != cmd_text:
            self._cmd_history.append(cmd_text)
        self._cmd_history_idx = None
        self._run_custom_command_text(cmd_text)
        self.cmd_entry.set_text("")


