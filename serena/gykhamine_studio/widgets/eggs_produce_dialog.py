"""eggs_produce_dialog.py — Compilation de l'ISO (penguins-eggs, eggs produce).

Bouton de maintenance « compiler l'ISO » (barre de statut) : au clic, ce module
pilote seul la partie automatique (aucune confirmation préalable : la seule est celle
de `eggs produce`, ci-dessous), et fait remonter une VRAIE confirmation manuelle
dès que la commande elle-même pose une question :
  - au bout de `delay` secondes (configurable, mémorisé en config sous
    "eggs_delete_delay_seconds"), supprime les chemins listés dans
    conf/eggs_delete_list.txt (même mécanisme que la liste de nettoyage,
    voir maintenance_cleanup.py — réutilisé, pas dupliqué) ;
  - lance `eggs produce --clone --max --excludes static` dans un pty ; dès
    que sa sortie contient une question du type "[y/n]"/"[Y/n]"/"(oui/non)"
    (_PROMPT_RE), une boîte de dialogue s'ouvre avec un bouton PAR option
    RÉELLEMENT proposée par la commande (les options exactes détectées,
    pas un Oui/Non générique) ; cliquer envoie ce texte exact au process —
    jamais de réponse automatique, jamais de clavier brut à taper ;
  - fait avancer une barre de progression en repérant les lignes de
    progression mksquashfs ("N/M NN%") dans la sortie.
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf
import os, pty, re, select, threading
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

from ..config import set_margins, enable_window_controls, global_log, clean_pty_output
from ..database import load_config, save_config
from ..async_utils import run_async
from .. import maintenance_cleanup

EGGS_CMD = ["eggs", "produce", "--clone", "--max", "--excludes", "static"]
_SQUASHFS_PROGRESS = re.compile(r"(\d+)/(\d+)\s+(\d{1,3})%")
# Capture les options réelles d'une question type "[y/n]", "[Y/n]", "(oui/non)"...
# Menu interactif de type TUI (inquirer/oclif) : « ? Question / ❯ No / Yes / ↑↓ navigate • ⏎ select ».
# Ce n'est PAS un « [y/n] » : il faut envoyer des FLÈCHES puis Entrée, pas une lettre.
_TUI_FOOTER_RE = re.compile(r"navigate.{0,8}select")
_TUI_MARKERS = "❯>›»"
_PROMPT_RE = re.compile(r"[\[\(]\s*([A-Za-zÀ-ÿ]+(?:\s*/\s*[A-Za-zÀ-ÿ]+)+)\s*[\]\)]")


def parse_tui_select(tail: str):
    """Analyse la fin de la sortie (ANSI déjà retiré). Retourne (question,
    options, index_du_curseur) si un menu « navigate • select » est affiché,
    sinon None."""
    footers = list(_TUI_FOOTER_RE.finditer(tail))
    if not footers:
        return None
    before = tail[:footers[-1].start()]
    before = before.rsplit("\n", 1)[0] if "\n" in before else ""   # retire « ↑↓ » devant « navigate »
    lines = before.splitlines()
    q_idx = None
    for i in range(len(lines) - 1, -1, -1):
        if lines[i].lstrip().startswith("?"):
            q_idx = i
            break
    if q_idx is None:
        return None
    options, cursor = [], 0
    for line in lines[q_idx + 1:]:
        st = line.strip()
        if not st:
            continue
        if st[0] in _TUI_MARKERS:
            cursor = len(options)
            st = st[1:].strip()
        if st:
            options.append(st)
    if len(options) < 2:
        return None
    return lines[q_idx].strip().lstrip("?").strip(), options, cursor


def open_confirm(parent, toast_cb=None):
    """Lance la compilation directement : la seule confirmation est celle de `eggs produce` lui-même (boîte
    « Oui/Non » de _show_tui_dialog / _show_prompt_dialog). Le délai de suppression (config « eggs_delete_delay_seconds »,
    20 s par défaut) reste une fenêtre d'annulation : fermer la fenêtre avant la fin annule suppression et compilation."""
    delay = int(load_config().get("eggs_delete_delay_seconds", 20) or 20)
    EggsProduceDialog(parent, delay, toast_cb).present()


class EggsProduceDialog(Gtk.Window):
    """Fenêtre autonome : suppression différée puis compilation + barre de progression."""

    def __init__(self, parent, delay_seconds: int, toast_cb=None):
        super().__init__()
        self.set_default_size(640, 420)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, "eggs produce — compilation de l'ISO")
        self._toast = toast_cb or (lambda _m: None)
        self._pid = None
        self._fd = None
        self._prompt_open = False
        self._tui_ignore = False   # vrai juste après une réponse : ignore les redessins du menu
        self._tail = ""            # fin de la sortie nettoyée (le menu arrive en plusieurs morceaux)
        self._running = True

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(root, 12)

        self._status = Gtk.Label(label=tf("widgets/eggs_produce_dialog.py:97:41", delay_seconds), xalign=0)
        root.append(self._status)

        self._bar = Gtk.ProgressBar(show_text=True)
        root.append(self._bar)

        self._buffer = Gtk.TextBuffer()
        view = Gtk.TextView(buffer=self._buffer, editable=False, monospace=True,
                             wrap_mode=Gtk.WrapMode.WORD_CHAR)
        scroll = Gtk.ScrolledWindow(child=view, vexpand=True)
        root.append(scroll)

        self.set_child(root)
        self.connect("close-request", self._on_close_request)

        GLib.timeout_add_seconds(max(0, delay_seconds), self._do_delete_then_launch)

    def _do_delete_then_launch(self):
        if not self._running: return False   # fenêtre fermée pendant le délai : rien n'est supprimé ni lancé
        targets = maintenance_cleanup.eggs_delete_targets()
        cleared, errors = maintenance_cleanup.wipe_paths(targets)
        for e in errors:
            global_log(tf("widgets/eggs_produce_dialog.py:log:127:23", e))
        self._status.set_text(tf("widgets/eggs_produce_dialog.py:119:32", cleared))
        self._spawn()
        return False  # GLib.timeout_add_seconds : ne pas répéter

    def _spawn(self):
        self._pid, self._fd = pty.fork()
        if self._pid == 0:
            try:
                os.execvp(EGGS_CMD[0], EGGS_CMD)
            except Exception as e:
                print(f"Exec error: {e}")
                os._exit(1)
        else:
            threading.Thread(target=self._read_loop, daemon=True).start()

    def _read_loop(self):
        while self._running:
            try:
                r, _, _ = select.select([self._fd], [], [], 0.1)
                if not r:
                    continue
                data = os.read(self._fd, 4096)
                if not data:
                    self._running = False
                    GLib.idle_add(self._on_finished)
                    break
                text = clean_pty_output(data.decode("utf-8", errors="replace"))
                GLib.idle_add(self._on_output, text)
            except OSError:
                self._running = False
                GLib.idle_add(self._on_finished)
                break

    def _on_output(self, text):
        end = self._buffer.get_end_iter()
        self._buffer.insert(end, text)

        self._tail = (self._tail + text)[-3000:]
        tui = None
        if self._tui_ignore:
            if not _TUI_FOOTER_RE.search(text):
                self._tui_ignore = False   # le menu a disparu : on peut en détecter un nouveau
        elif not self._prompt_open:
            tui = parse_tui_select(self._tail)
            if tui:
                self._show_tui_dialog(*tui)
        if not tui and not self._prompt_open and not self._tui_ignore:
            m = _PROMPT_RE.search(text)
            if m:
                self._show_prompt_dialog(m.group(1), text)

        matches = list(_SQUASHFS_PROGRESS.finditer(text))
        if matches:
            pct = int(matches[-1].group(3))
            self._bar.set_fraction(min(1.0, pct / 100))
            self._bar.set_text(f"{pct}%")

    def _show_prompt_dialog(self, options_str, context_text):
        """`eggs produce` attend une réponse : une boîte de dialogue reprend
        les options EXACTES trouvées dans sa sortie (ex. "Y"/"n" et pas un
        Oui/Non générique) ; l'utilisateur choisit, sa réponse littérale est
        envoyée telle quelle au process — jamais de réponse automatique."""
        options = [o.strip() for o in options_str.split("/") if o.strip()]
        if not options:
            return
        self._prompt_open = True
        dlg = Adw.MessageDialog(
            transient_for=self,
            heading=t("widgets/eggs_produce_dialog.py:177:21"),
            body=context_text.strip()[-500:],
        )
        for opt in options:
            dlg.add_response(opt, opt)
        dlg.set_default_response(options[0])
        dlg.set_close_response(options[-1])
        dlg.connect("response", self._on_prompt_response)
        dlg.present()

    def _show_tui_dialog(self, question, options, cursor):
        """Menu à flèches (« Select yes to continue… No / Yes ») : un bouton par
        option réelle ; le choix est transmis en flèches + Entrée."""
        self._prompt_open = True
        self._tail = ""
        dlg = Adw.MessageDialog(
            transient_for=self,
            heading=t("widgets/eggs_produce_dialog.py:177:21"),
            body=question or " / ".join(options),
        )
        for i, opt in enumerate(options):
            dlg.add_response(str(i), opt)
        dlg.set_default_response(str(cursor))
        dlg.set_close_response(str(cursor))   # fermer = garder l'option par défaut (No)
        dlg.connect("response", lambda _d, r: self._on_tui_response(r, cursor))
        dlg.present()

    def _on_tui_response(self, response, cursor):
        self._prompt_open = False
        self._tui_ignore = True
        if not (response and self._fd):
            return
        try:
            delta = int(response) - cursor
        except ValueError:
            return
        keys = ("\x1b[B" if delta > 0 else "\x1b[A") * abs(delta) + "\r"
        try:
            os.write(self._fd, keys.encode())
        except OSError:
            signaler_erreur()

    def _on_prompt_response(self, _dlg, response):
        self._prompt_open = False
        if response and self._fd:
            try:
                os.write(self._fd, (response + "\n").encode())
            except OSError:
                signaler_erreur()

    def _on_finished(self):
        self._status.set_text(t("widgets/eggs_produce_dialog.py:196:31"))
        self._bar.set_fraction(1.0)
        self._bar.set_text("100%")
        self._toast(t("widgets/eggs_produce_dialog.py:199:21"))

    def _on_close_request(self, *_a):
        """Même principe que NativeTtyTerminal (terminal_tty.py) : kill +
        waitpid peuvent bloquer, donc passés sur un thread d'arrière-plan
        pour ne jamais geler l'UI le temps que la fenêtre se referme."""
        self._running = False
        pid, fd = self._pid, self._fd
        self._pid, self._fd = None, None

        def _work():
            errors = []
            if pid:
                try:
                    os.kill(pid, 9); os.waitpid(pid, 0)
                except Exception as e:
                    errors.append(e)
            if fd:
                try:
                    os.close(fd)
                except Exception as e:
                    errors.append(e)
            return errors

        def _on_done(errors):
            for e in errors:
                global_log(tf("widgets/eggs_produce_dialog.py:log:276:27", type(e).__name__, e))
            self.destroy()

        run_async(_work, on_done=_on_done, on_error=lambda e: self.destroy())
        return True
