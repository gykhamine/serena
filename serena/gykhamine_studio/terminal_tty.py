"""Module généré automatiquement depuis gy.py"""
import os, pty, tty, termios, fcntl, struct, threading, select
import gi
from .i18n import t
from .i18n import tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gdk, Pango
from .config import global_log, enable_window_controls, clean_pty_output
from .async_utils import run_async
from .url_links import tag_urls, connect_url_clicks
from .process_registry import REGISTRY, PtyProcess
from .terminal_emu import TermEmulator, TermBufferView, attach_input, measure, pty_write

#  NATIVE TTY TERMINAL (POPUP)
# ═══════════════════════════════════════════════════════════════════════
class NativeTtyTerminal(Gtk.Window):
    def __init__(self, parent, title, command, cwd=None):
        super().__init__(title=title, transient_for=parent, default_width=960, default_height=650)
        self.add_css_class("rounded-dialog")
        self.command = command
        self.cwd = cwd
        self.pid = None
        self.master_fd = None
        self.is_running = False

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.set_child(box)

        # Barre de titre standard de l'app (bouton fermer explicite + Échap
        # + bouton de secours toujours visible + plein écran) au lieu d'une
        # simple Gtk.HeaderBar maison : cette dernière donnait un bouton
        # "Fermer" qui ne coupait pas proprement le processus tty (voir
        # _close_terminal ci-dessous, maintenant appelé via "close-request"
        # quel que soit le mécanisme de fermeture utilisé).
        enable_window_controls(self, title)
        self.connect("close-request", self._on_close_request)
        
        self.scrolled = Gtk.ScrolledWindow()
        self.scrolled.set_hexpand(True)
        self.scrolled.set_vexpand(True)
        box.append(self.scrolled)
        
        self.text_view = Gtk.TextView()
        self.text_view.set_editable(False)
        self.text_view.set_cursor_visible(False)  # le curseur est dessiné par l'émulateur (position réelle du programme)
        self.text_view.set_monospace(True)
        self.text_view.set_wrap_mode(Gtk.WrapMode.NONE)
        self.text_view.add_css_class("terminal-tty-view")
        
        from .styles_unifie import installer_css   # suit le thème du système (noir en sombre, blanc en clair)
        installer_css(lambda clair: ".terminal-tty-view, .terminal-tty-view text { background-color: %s; color: %s; } .terminal-tty-view { font-family: 'Fira Code', 'Consolas', 'Monaco', monospace; font-size: 14px; padding: 10px; }"
                      % (("#ffffff", "#000000") if clair else ("#000000", "#ffffff")))
        
        self.scrolled.set_child(self.text_view)
        self.buf = self.text_view.get_buffer()
        connect_url_clicks(self.text_view)  # URL cliquables (navigateur intégré)

        # Émulation terminal (terminal_emu.py) : la sortie du pty est interprétée comme par xterm
        # (vim, nano, htop, less, top... s'affichent tels quels) ; réponses du terminal -> self._send.
        self.emu = TermEmulator(24, 80, write=self._send)
        self.view = TermBufferView(self.buf, self.emu, view=self.text_view); self.view.start_blink()  # curseur clignotant (si le programme le veut)
        self._pending, self._plock, self._sched, self._size, self._follow = [], threading.Lock(), False, None, True

        # Saisie partagée avec le terminal principal : clavier complet, souris, molette, copier-coller (terminal_emu.attach_input)
        attach_input(self.text_view, lambda: self.view if self.is_running else None, self._send, on_key=lambda: setattr(self, "_follow", True))
        
        self.resize_controller = Gtk.EventControllerMotion()
        self.connect("notify::default-width", self._on_resize)
        self.connect("notify::default-height", self._on_resize)
        
        self.show()
        self._spawn_shell()
        self.text_view.grab_focus()
        GLib.timeout_add(150, self._on_resize)  # suit la taille réelle de la zone (colonnes/lignes) tant que le terminal tourne

    def _spawn_shell(self):
        self.pid, self.master_fd = pty.fork()
        if self.pid == 0:
            try:
                os.environ.update(TERM="xterm-256color", COLORTERM="truecolor")
                if "UTF-8" not in (os.environ.get("LC_ALL") or os.environ.get("LANG") or "").upper().replace("UTF8", "UTF-8"):
                    os.environ["LANG"] = "C.UTF-8"; os.environ.pop("LC_ALL", None)
                if self.cwd: os.chdir(self.cwd)
                if self.command: os.execvp("bash", ["bash", "-c", self.command])
                else: os.execvp("bash", ["bash"])
            except Exception as e:
                print(f"Exec error: {e}")
                os._exit(1)
        else:
            self.is_running = True
            self._reg = PtyProcess(self.pid)  # inscrit au gestionnaire de processus (le shell est chef de sa session)
            REGISTRY.add(self._reg, f"{self.get_title()} — {self.command}" if self.command else str(self.get_title()), "tty")
            fcntl.ioctl(self.master_fd, termios.TIOCSWINSZ, struct.pack("HHHH", self.emu.rows, self.emu.cols, 0, 0))
            threading.Thread(target=self._read_loop, daemon=True).start()

    def _read_loop(self):
        while self.is_running:
            try:
                r, _, _ = select.select([self.master_fd], [], [], 0.1)
                if r:
                    data = os.read(self.master_fd, 65536)
                    if not data:
                        self.is_running = False
                        GLib.idle_add(self._close_terminal)
                        break
                    with self._plock:
                        self._pending.append(data)
                        if not self._sched: self._sched = True; GLib.timeout_add(15, self._pump)
                    while sum(map(len, self._pending)) > (1 << 20) and self.is_running: select.select([], [], [], 0.02)  # freine un flot trop rapide
            except (OSError, ValueError):
                self.is_running = False
                break

    def _pump(self):
        """Thread GTK : donne la sortie reçue à l'émulateur (par lots) puis met l'écran à jour."""
        with self._plock:
            data, rest, n = b"".join(self._pending), [], 0
            if len(data) > 65536: data, rest = data[:65536], [data[65536:]]
            self._pending = rest; self._sched = bool(rest)
        if self.master_fd is None and not data: return False
        self.emu.feed(data)
        self.view.refresh(self.text_view, force=self._follow); self._follow = False
        return bool(rest)

    def _send(self, data):
        pty_write(self.master_fd, data, on_error=lambda: setattr(self, "is_running", False))

    def _on_resize(self, *args):
        """Colonnes/lignes réelles de la zone (police monospace mesurée) -> émulateur + pty (SIGWINCH automatique)."""
        if not self.is_running: return False
        cw, ch = measure(self.text_view)
        w, h = self.scrolled.get_width() - 20, self.scrolled.get_height() - 20  # 20 = padding CSS (2 x 10 px)
        if cw <= 0 or ch <= 0 or w < 60 or h < 40: return True
        size = (max(int(h // ch), 5), max(int(w // cw) - 1, 20))
        if size != self._size:
            self._size = size
            self.emu.resize(*size)
            try: fcntl.ioctl(self.master_fd, termios.TIOCSWINSZ, struct.pack("HHHH", size[0], size[1], 0, 0))
            except Exception as e:
                global_log(tf("terminal_tty.py:log:139:27", type(e).__name__, e))
            self._follow = True; self._pump()
        return True

    def _on_close_request(self, *_a):
        """Quel que soit le déclencheur (Échap, bouton de secours dans le
        contenu, bouton de la barre de titre...), on passe toujours par
        _close_terminal() pour ne jamais laisser le processus tty tourner
        en arrière-plan une fois la fenêtre fermée.

        Exception : un terminal marqué `keep_on_close` (shell du venv) n'est
        PAS tué par ✕ / Échap : il est réduit (barre des réduits), le shell
        continue et on le retrouve exactement où on l'avait laissé. Seuls
        `_gy_force_close` (bouton « éteindre », ✕ de la barre des réduits)
        ou la fin du shell le détruisent vraiment."""
        if getattr(self, "keep_on_close", False) and not getattr(self, "_gy_force_close", False) and self.is_running:
            from . import dialog_manager as _dm
            if not any(e["window"] is self for e in _dm.list_minimized()):
                _dm.minimize(self, str(self.get_title() or "TTY"))
            return True
        self._close_terminal()
        return True

    def _close_terminal(self, *args):
        """Tue le process tty et referme la fenêtre. os.waitpid() après le
        SIGKILL peut rester bloqué le temps que le noyau libère réellement
        le process (shell occupé dans un appel système non interruptible,
        enfants encore vivants...) : le kill + wait + close du fd sont donc
        lancés sur un thread d'arrière-plan (async_utils.run_async) pour ne
        jamais geler l'UI le temps que la fenêtre se referme — self.destroy()
        n'intervient qu'une fois ce nettoyage terminé, dans on_done, seul
        endroit où toucher le widget est sûr."""
        self.is_running = False; self.view.stop_blink()
        pid, master_fd = self.pid, self.master_fd
        reg = getattr(self, "_reg", None)
        self.pid, self.master_fd = None, None

        def _work():
            errors = []
            if pid:
                try:
                    os.kill(pid, 9); _, st = os.waitpid(pid, 0)
                    if reg: reg.returncode = os.waitstatus_to_exitcode(st)
                except Exception as e:
                    errors.append(e)
            if reg:
                if reg.returncode is None: reg.returncode = -9
                REGISTRY.finish(reg)
            if master_fd:
                try:
                    os.close(master_fd)
                except Exception as e:
                    errors.append(e)
            return errors

        def _on_done(errors):
            for e in errors:
                global_log(tf("terminal_tty.py:log:185:27", type(e).__name__, e))
            self.destroy()

        def _on_error(exc):
            global_log(tf("terminal_tty.py:log:189:23", type(exc).__name__, exc))
            self.destroy()

        run_async(_work, on_done=_on_done, on_error=_on_error)

# ═══════════════════════════════════════════════════════════════════════
