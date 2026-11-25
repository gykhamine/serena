"""
Exploration système (lecture seule) — Serena.

Trois onglets, aucun chargement massif (même stratégie paresseuse que la
lecture de la RAM : on avance morceau par morceau, jamais tout d'un coup) :
  📂 Exploration   : racine « / », dossier après dossier via `ls` (options de ls
                     configurables, pages de LS_PAGE lignes) ; jamais d'écriture.
  👁 Visualisation : fichier texte → GtkSource ; tout le reste → grille binaire
                     (octal / hexadécimal / binaire × 8 / 32 / 64 bits) remplie
                     colonne après colonne (la 1re colonne d'abord, puis la
                     suivante…), cellules éditables, Remplacer ou Enregistrer sous.
  🤖 IA            : AIExplainPane (le corps du bouton 💡 Expliquer, partagé) avec
                     sa plage de lignes (LineRangeBar, partagée avec l'Analyseur de logs).
"""
from __future__ import annotations
from ..i18n import t, tf, t_const
from ..ui_icons import tab_label_box
import codecs, itertools, os, re, shlex, shutil, stat, subprocess

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, GtkSource, Pango

from ..config import set_margins, enable_window_controls, table_row
from ..ui_icons import icon_toggle_button, glyph_button
from ..async_utils import run_async
from ..ai_engine import AIExplainPane

LS_PAGE, LS_MAX = 500, 20000          # lignes affichées par page / lues au maximum
TEXT_MAX = 2 * 1024 * 1024            # au-delà : texte tronqué, lecture seule
ROWS, COLS_PAGE = 16, 32              # grille binaire : hauteur / colonnes chargées par lot
BASES = {"Octal": ("o", 3, 8), "Hexadécimal": ("x", 4, 16), "Binaire": ("b", 1, 2)}  # (format, bits/chiffre, base)
NBYTES = (1, 4, 8)                    # 8 / 32 / 64 bits
_PERM = re.compile(r"[-dlcbpsD?][-rwxsStT?]{9}[.+@]?$")


def _split_ls(line):
    """Colonnes d'une ligne `ls -l` : [inode/blocs], droits, liens, proprietaire, groupe,
    taille (« majeur, mineur » pour un peripherique), date, nom ; autre format -> [ligne]."""
    p = line.split(None, 16)
    k = next((i for i, w in enumerate(p[:3]) if _PERM.match(w)), None)
    if k is None or len(p) < k + 9:
        return [line]
    s = k + 4 + p[k + 4].endswith(",")
    nd = 2 if "-" in p[s + 1] else 3          # date ISO (2 mots) ou « mois jour heure » (3 mots)
    p = line.split(None, s + 1 + nd)
    if len(p) <= s + 1 + nd:
        return [line]
    return ([" ".join(p[:k])] if k else []) + p[k:k + 4] + [" ".join(p[k + 4:s + 1]), " ".join(p[s + 1:s + 1 + nd]), p[-1]]


class SystemExplorerDialog(Gtk.Window):
    def __init__(self, parent=None, ai_engine=None, log_callback=None):
        super().__init__()
        self.set_default_size(1150, 780)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/system_explorer_dialog.py:r:59:37"))
        self.log = log_callback or (lambda *_: None)
        self._dir, self._path, self._patches, self._is_text = "/", None, {}, True
        self._lines, self._names, self._off, self._cols, self._hex_off = [], [], 0, 0, 0
        self.nb = Gtk.Notebook()
        self.set_child(self.nb)
        self.nb.append_page(self._build_tab_ls(), tab_label_box("folder-open-symbolic", "Exploration"))
        self.nb.append_page(self._build_tab_view(), tab_label_box("view-reveal-symbolic", "Visualisation"))
        self.pane = AIExplainPane(None, ai_engine, auto=False)
        self.nb.append_page(self.pane, tab_label_box("system-run-symbolic", "IA"))
        self._ls("/")

    # ── Onglet 1 : exploration (ls) ─────────────────────────────────────
    def _build_tab_ls(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(box, 10)
        bar = Gtk.Box(spacing=6)
        self.e_path = Gtk.Entry(text="/", hexpand=True)
        self.e_path.connect("activate", lambda *_: self._open(self.e_path.get_text()))
        self.e_opts = Gtk.Entry(text=t("widgets/system_explorer_dialog.py:77:38"), width_chars=30,
                                tooltip_text=t("widgets/system_explorer_dialog.py:78:46"))
        self.e_opts.connect("activate", lambda *_: self._ls(self._dir))
        self.lbl_ls = Gtk.Label(css_classes=["dim-label"])
        for w in (self._btn("⬆", lambda *_: self._ls(os.path.dirname(self._dir.rstrip("/")) or "/")),
                  self.e_path, self.e_opts, self._btn("▶ Lister", lambda *_: self._ls(self.e_path.get_text())),
                  self._btn("◀", lambda *_: self._page(-1)), self._btn("▷", lambda *_: self._page(1)), self.lbl_ls,
                  self._btn("💡 Expliquer", lambda *_: self._explain(self._dir, "shell", "\n".join(self._lines)))):
            bar.append(w)
        box.append(bar)
        self.lb = Gtk.ListBox()
        self.lb.connect("row-activated", lambda _lb, row: self._names[row.idx] and self._open(os.path.join(self._dir, self._names[row.idx])))
        sw = Gtk.ScrolledWindow(vexpand=True)
        sw.set_child(self.lb)
        box.append(sw)
        return box

    @staticmethod
    def _btn(label, cb):
        b = glyph_button(label)
        b.connect("clicked", cb)
        return b

    def _ls(self, path):
        """Un seul dossier à la fois : `ls <options>` pour l'affichage + `ls` en colonne unique pour les noms."""
        opts, self._dir, self._off = shlex.split(self.e_opts.get_text()), path, 0
        self.e_path.set_text(path)

        def run(extra):
            p = subprocess.Popen(["ls", *opts, *extra, "--", path], stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, errors="replace")
            out = [l.rstrip("\n") for l in itertools.islice(p.stdout, LS_MAX)]
            p.kill()
            return out
        run_async(lambda: (run([]), run(["--format=single-column", "--quoting-style=literal"])),
                  on_done=self._ls_done, on_error=lambda e: self.lbl_ls.set_label(f"❌ {e}"))

    def _ls_done(self, res):
        lines, names = res
        if lines and lines[0].startswith("total "):
            lines = lines[1:]
        if names and names[0].startswith("total "):
            names = names[1:]
        self._lines, self._names = lines, (names if len(names) == len(lines) else [None] * len(lines))
        self._render_ls()

    def _page(self, step):
        self._off = max(0, min(self._off + step * LS_PAGE, max(len(self._lines) - 1, 0)))
        self._render_ls()

    def _render_ls(self):
        while (r := self.lb.get_row_at_index(0)):
            self.lb.remove(r)
        end, groups = min(self._off + LS_PAGE, len(self._lines)), []
        for i in range(self._off, end):
            row = Gtk.ListBoxRow()
            row.idx = i
            row.set_child(table_row(_split_ls(self._lines[i]), groups, mono=True))
            self.lb.append(row)
        self.lbl_ls.set_label(f"{self._off + 1}–{end} / {len(self._lines)}")

    def _open(self, path):
        self._ls(path) if os.path.isdir(path) else self._load_file(path)

    # ── Onglet 2 : visualisation / édition ──────────────────────────────
    def _build_tab_view(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(box, 10)
        bar = Gtk.Box(spacing=6)
        self.lbl_file = Gtk.Label(xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.MIDDLE, css_classes=["dim-label"])
        self.dd_base = Gtk.DropDown.new_from_strings([t_const(k, "widgets/system_explorer_dialog.py") for k in BASES])
        self.dd_bits = Gtk.DropDown.new_from_strings(["8 bits", "32 bits", "64 bits"])
        self.dd_base.set_selected(1)
        for dd in (self.dd_base, self.dd_bits):
            dd.connect("notify::selected", self._grid_reset)
        self.tg_hex = icon_toggle_button("hex_view")
        self.tg_hex.connect("toggled", self._on_tg_hex)
        self.box_save = Gtk.Box(spacing=6)
        for w in (self._btn(t("widgets/system_explorer_dialog.py:r:156:28"), lambda *_: self._save()),
                  self._btn(t("widgets/system_explorer_dialog.py:r:157:28"), self._save_as)):
            self.box_save.append(w)
        for w in (self.lbl_file, self.dd_base, self.dd_bits, self._btn("⏭ Colonnes", self._more_cols), self.box_save,
                  self.tg_hex, self._btn("💡 Expliquer", self._explain_file)):
            bar.append(w)
        box.append(bar)
        self.src = GtkSource.View()
        self.src.set_monospace(True)
        self.src.set_show_line_numbers(True)
        self.grid = Gtk.Grid(column_spacing=2, row_spacing=2)
        self.sw_bin = Gtk.ScrolledWindow()
        self.sw_bin.set_child(self.grid)
        self.sw_bin.connect("edge-reached", lambda _s, pos: pos == Gtk.PositionType.RIGHT and self._more_cols())
        sw_txt = Gtk.ScrolledWindow()
        sw_txt.set_child(self.src)
        self.stack = Gtk.Stack(vexpand=True)
        self.stack.add_named(sw_txt, "text")
        self.stack.add_named(self.sw_bin, "bin")
        self.hex = GtkSource.View()
        self.hex.set_editable(False)
        self.hex.set_monospace(True)
        self.hex.set_show_line_numbers(True)
        sw_hex = Gtk.ScrolledWindow()
        sw_hex.set_child(self.hex)
        sw_hex.connect("edge-reached", lambda _s, pos: pos == Gtk.PositionType.BOTTOM and self._more_hex())
        self.stack.add_named(sw_hex, "hex")
        box.append(self.stack)
        self.lbl_st = Gtk.Label(xalign=0, css_classes=["dim-label"])
        box.append(self.lbl_st)
        return box

    def _load_file(self, path):
        self._path, self._patches = path, {}
        try:
            if not stat.S_ISREG(os.stat(path).st_mode):
                raise OSError(t("widgets/system_explorer_dialog.py:r:192:30"))
            size = os.path.getsize(path)
            with open(path, "rb") as f:
                data = f.read(TEXT_MAX)
        except OSError as e:
            self.lbl_st.set_label(f"❌ {e}")
            return
        try:
            txt = None if b"\0" in data[:8192] else codecs.getincrementaldecoder("utf-8")().decode(data, final=size <= TEXT_MAX)
        except UnicodeDecodeError:
            txt = None
        self._is_text = txt is not None
        self.lbl_file.set_label(tf("widgets/system_explorer_dialog.py:204:34", path, size))
        self.box_save.set_sensitive(not (self._is_text and size > TEXT_MAX))
        self.lbl_st.set_label(t("widgets/system_explorer_dialog.py:205:31") if self._is_text and size > TEXT_MAX else "")
        if self._is_text:
            buf = self.src.get_buffer()
            buf.set_text(txt)
            buf.set_language(GtkSource.LanguageManager.get_default().guess_language(os.path.basename(path), None))
            self.src.set_editable(size <= TEXT_MAX)
        self.tg_hex.set_active(False)
        self.stack.set_visible_child_name("text" if self._is_text else "bin")
        self._grid_reset()
        self.nb.set_current_page(1)

    # Grille binaire : cellule i = octets [i*nb, (i+1)*nb) ; colonne x = i // ROWS, ligne y = i % ROWS
    def _fmt(self):
        spec, k, base = list(BASES.values())[self.dd_base.get_selected()]
        nb = NBYTES[self.dd_bits.get_selected()]
        return nb, spec, -(-nb * 8 // k), base

    def _grid_reset(self, *_):
        self._cols = 0
        while (c := self.grid.get_first_child()):
            self.grid.remove(c)
        for y in range(ROWS):
            self.grid.attach(Gtk.Label(label=str(y), css_classes=["dim-label"]), 0, y + 1, 1, 1)
        self._more_cols()

    def _read_patched(self, off, n):
        with open(self._path, "rb") as f:
            f.seek(off)
            data = bytearray(f.read(n))
        for o, b in self._patches.items():            # modifications non enregistrées par-dessus
            rel = o - off
            if 0 <= rel < len(data):
                data[rel:rel + len(b)] = b[:len(data) - rel]
        return data

    def _on_tg_hex(self, tg):
        if self._is_text or not self._path:
            return
        if tg.get_active():
            self.hex.get_buffer().set_text("")
            self._hex_off = 0
            self._more_hex()
        self.stack.set_visible_child_name("hex" if tg.get_active() else "bin")

    def _more_hex(self):
        if not self._path or self._is_text:
            return
        d = self._read_patched(self._hex_off, 65536)   # 4096 lignes à la fois
        if d:
            buf = self.hex.get_buffer()
            buf.insert(buf.get_end_iter(), self._hex_lines(d, self._hex_off) + "\n")
            self._hex_off += len(d)

    def _more_cols(self, *_):
        if self.tg_hex.get_active():
            return self._more_hex()
        if not self._path or self._is_text:
            return
        nb, spec, digits, _base = self._fmt()
        first = self._cols * ROWS
        data = self._read_patched(first * nb, ROWS * COLS_PAGE * nb)
        for j in range(0, len(data), nb):
            i = first + j // nb
            x, y = divmod(i, ROWS)
            if y == 0:
                self.grid.attach(Gtk.Label(label=f"{i * nb:X}", css_classes=["dim-label"]), x + 1, 0, 1, 1)
            e = Gtk.Entry(text=format(int.from_bytes(data[j:j + nb].ljust(nb, b"\0"), "little"), f"0{digits}{spec}"),
                          width_chars=digits, max_width_chars=digits, css_classes=["monospace"])
            e.connect("changed", self._on_cell, i)
            self.grid.attach(e, x + 1, y + 1, 1, 1)
        self._cols += COLS_PAGE

    def _on_cell(self, e, i):
        nb, _spec, _digits, base = self._fmt()
        try:
            b = int(e.get_text() or "0", base).to_bytes(nb, "little")
        except (ValueError, OverflowError):
            e.add_css_class("error")
            return
        e.remove_css_class("error")
        self._patches.pop(i * nb, None)                # le dernier écrit passe en dernier
        self._patches[i * nb] = b

    # ── Enregistrement : Remplacer (dest=None) ou Enregistrer sous ──────
    def _save(self, dest=None):
        target = dest or self._path
        try:
            if self._is_text:
                buf = self.src.get_buffer()
                with open(target, "w", encoding="utf-8", newline="") as f:
                    f.write(buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True))
            else:
                if dest:
                    shutil.copyfile(self._path, dest)  # on recopie le binaire tel quel…
                size = os.path.getsize(target)
                with open(target, "r+b") as f:         # …puis on n'écrit que les cellules modifiées
                    for off, b in self._patches.items():
                        f.seek(off)
                        f.write(b[:max(0, size - off)])
                if not dest:
                    self._patches.clear()
            self.lbl_st.set_label(tf("widgets/system_explorer_dialog.py:307:36", target))
            self.log(tf("widgets/system_explorer_dialog.py:r:308:21", target))
        except OSError as e:
            self.lbl_st.set_label(f"❌ {e}")

    def _save_as(self, *_):
        d = Gtk.FileDialog(title=t("widgets/system_explorer_dialog.py:312:34"))
        d.set_initial_name(os.path.basename(self._path or "fichier"))

        def _cb(dialog, result):
            try:
                gfile = dialog.save_finish(result)
            except Exception:
                return
            if gfile:
                self._save(gfile.get_path())
        d.save(self, None, _cb)

    # ── Onglet 3 : IA (bouton 💡 Expliquer) ─────────────────────────────
    def _explain_file(self, *_):
        if not self._path:
            return
        if self._is_text:
            buf = self.src.get_buffer()
            text, lang = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True), buf.get_language()
        else:                                          # l'IA reçoit exactement le texte hexadécimal affiché
            self.tg_hex.set_active(True)
            hb = self.hex.get_buffer()
            text, lang = hb.get_text(hb.get_start_iter(), hb.get_end_iter(), True), None
        self._explain(self._path, "other", text, lang.get_id() if lang else "text")

    @staticmethod
    def _hex_lines(d, base=0):
        return "\n".join(f"{base + o:08x}  {d[o:o + 16].hex(' ')}" for o in range(0, len(d), 16))

    def _explain(self, name, kind, text, lang=None):
        self.pane.set_block({"name": name, "type": kind, "code": text, "lang": lang, "path": self._path})
        self.nb.set_current_page(2)
