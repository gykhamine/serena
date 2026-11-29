"""Visionneuse de datasets (CSV, TSV, Excel) : tableau en LECTURE SEULE pour regarder les données avant de les traiter. Aucune édition, aucune écriture.
Lecture par dataset_core (sans dépendance) dans un fil ; tableau Gtk.ColumnView virtualisé, recherche, tri par colonne, choix de la feuille Excel."""
from __future__ import annotations
import threading
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, GObject, Gio, Pango
from .. import dataset_core as dc
from ..config import enable_window_controls, set_margins
from ..i18n import t, tf


class _Row(GObject.Object):
    def __init__(self, n, cells):
        super().__init__(); self.n, self.cells, self.low = n, cells, "\t".join(cells).lower()


def _key(s):
    try: return (0, float(s.replace(",", ".")), "")
    except ValueError: return (1, 0.0, s.lower())


class DatasetViewer(Gtk.Window):
    def __init__(self, parent, path):
        super().__init__()
        self.path, self._token, self._rows, self._sheet = Path(path), 0, [], 0
        self.set_default_size(1100, 720)
        if parent: self.set_transient_for(parent)
        enable_window_controls(self, tf("widgets/dataset_viewer.py:title", self.path.name))
        bar = Gtk.Box(spacing=6); set_margins(bar, 6)
        self.sheet_dd = Gtk.DropDown(visible=False); self._sheet_h = self.sheet_dd.connect("notify::selected", self._sheet_changed)
        self.search = Gtk.SearchEntry(placeholder_text=t("widgets/dataset_viewer.py:search"), hexpand=True); self.search.connect("search-changed", self._refilter)
        self.hdr = Gtk.CheckButton(label=t("widgets/dataset_viewer.py:header_row"), active=True); self.hdr.connect("toggled", lambda *_: self._build())
        for w in (self.sheet_dd, self.search, self.hdr): bar.append(w)
        self.view = Gtk.ColumnView(show_row_separators=True, show_column_separators=True, reorderable=False)
        self.status = Gtk.Label(xalign=0, css_classes=["dim-label"]); set_margins(self.status, 6)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.append(bar); box.append(Gtk.ScrolledWindow(child=self.view, vexpand=True, hexpand=True)); box.append(self.status); self.set_child(box)
        self._filter = Gtk.CustomFilter.new(self._match)
        self._load()

    # lecture ---------------------------------------------------------------------------------------------------------------------
    def _load(self, sheet=0):
        self._token += 1; tok = self._token; self._sheet = sheet
        self.status.set_label(t("widgets/dataset_viewer.py:loading"))
        def work():
            try:
                names = dc.sheet_names(self.path) if tok == 1 else None
                rows, cut = dc.read_table(self.path, sheet)
                res = (names, rows, cut, None)
            except dc.TableError as e: res = (None, [], False, e)
            except Exception as e: res = (None, [], False, dc.TableError("read", str(e)))
            GLib.idle_add(self._loaded, tok, *res)
        threading.Thread(target=work, daemon=True).start()

    def _loaded(self, tok, names, rows, cut, err):
        if tok != self._token: return False
        if err is not None:
            self.status.set_label(tf("widgets/dataset_viewer.py:err_" + err.code, self.path.name, err.detail)); return False
        if names:
            self.sheet_dd.handler_block(self._sheet_h); self.sheet_dd.set_model(Gtk.StringList.new(names)); self.sheet_dd.set_selected(self._sheet)
            self.sheet_dd.handler_unblock(self._sheet_h); self.sheet_dd.set_visible(len(names) > 1)
        self._rows, self._cut = rows, cut
        self._build(); return False

    def _sheet_changed(self, dd, _p): self._load(dd.get_selected())

    # tableau ---------------------------------------------------------------------------------------------------------------------
    def _build(self):
        while (c := self.view.get_columns().get_item(0)) is not None: self.view.remove_column(c)
        rows = self._rows
        if not rows: self.view.set_model(None); self.status.set_label(t("widgets/dataset_viewer.py:empty")); return
        head = self.hdr.get_active()
        names = [h or f"#{i + 1}" for i, h in enumerate(rows[0])] if head else [str(i + 1) for i in range(len(rows[0]))]
        store = Gio.ListStore.new(_Row)
        for n, r in enumerate(rows[1:] if head else rows, 1): store.append(_Row(n, r))
        self._store = store
        self.view.append_column(self._column("#", None))
        for i, name in enumerate(names): self.view.append_column(self._column(name, i))
        self._fmodel = Gtk.FilterListModel(model=store, filter=self._filter)
        sm = Gtk.SortListModel(model=self._fmodel, sorter=self.view.get_sorter())
        self.view.set_model(Gtk.NoSelection(model=sm)); self._count()

    def _column(self, title, i):
        f = Gtk.SignalListItemFactory()
        def setup(_f, li): li.set_child(Gtk.Label(xalign=1 if i is None else 0, ellipsize=Pango.EllipsizeMode.END, max_width_chars=40, css_classes=["monospace"] + (["dim-label"] if i is None else [])))
        def bind(_f, li):
            r = li.get_item(); li.get_child().set_label(str(r.n) if i is None else r.cells[i])
            if i is not None: li.get_child().set_tooltip_text(r.cells[i] if len(r.cells[i]) > 40 else None)
        f.connect("setup", setup); f.connect("bind", bind)
        col = Gtk.ColumnViewColumn(title=title.replace("_", "__"), factory=f, resizable=True, fixed_width=70 if i is None else -1)
        col.set_sorter(Gtk.CustomSorter.new(lambda a, b, _d, i=i: (lambda x, y: (x > y) - (x < y))(*((a.n, b.n) if i is None else (_key(a.cells[i]), _key(b.cells[i]))))))
        return col

    def _match(self, row): q = self.search.get_text().strip().lower(); return not q or q in row.low

    def _refilter(self, *_):
        if getattr(self, "_fmodel", None) is not None: self._filter.changed(Gtk.FilterChange.DIFFERENT); self._count()

    def _count(self):
        n, m = self._fmodel.get_n_items(), len(self._rows[0]) if self._rows else 0
        total = len(self._store)
        s = tf("widgets/dataset_viewer.py:status", n, m) if n == total else tf("widgets/dataset_viewer.py:status_filtered", n, total, m)
        self.status.set_label(s + (" — " + tf("widgets/dataset_viewer.py:truncated", dc.MAX_ROWS) if self._cut else ""))


def open_dataset(parent, path):
    DatasetViewer(parent, path).present()


def pick_dataset(parent, start=None):
    """Sélecteur de fichier (CSV, TSV, Excel) puis visionneuse."""
    f = Gtk.FileFilter(); f.set_name(t("widgets/dataset_viewer.py:filter"))
    for e in dc.EXTENSIONS: f.add_pattern("*" + e); f.add_pattern("*" + e.upper())
    dlg = Gtk.FileDialog(title=t("widgets/dataset_viewer.py:pick"), default_filter=f)
    if start and Path(start).is_dir(): dlg.set_initial_folder(Gio.File.new_for_path(str(start)))
    def done(d, res):
        try: g = d.open_finish(res)
        except GLib.Error: return
        if g and g.get_path(): open_dataset(parent, g.get_path())
    dlg.open(parent, None, done)
