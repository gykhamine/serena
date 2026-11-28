"""Éditeur de la page de garde d'un notebook (établissement, formation, année, type de travail, titre, auteurs nom/prénom/matricule, encadrant,
organisation, lieu, date, version, logo, options du sommaire). Le résultat est un dictionnaire notebook_core.new_cover() que l'appelant range dans
les métadonnées du .ipynb ; l'écran, le PDF et le DOCX le lisent par notebook_core.cover_lines (une seule source)."""
from __future__ import annotations
import base64, copy
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gtk, Gdk, Gio, GLib
from .. import notebook_core as nbc
from ..config import enable_window_controls, set_margins
from ..i18n import t
from ..ui_icons import icon_button

K = "widgets/notebook_cover.py:"
_MAX_LOGO = 2 * 1024 * 1024


class CoverDialog(Gtk.Window):
    """`on_apply(cover)` est appelé avec la page de garde saisie quand l'utilisateur clique sur Appliquer."""

    def __init__(self, parent, cover, on_apply):
        super().__init__(modal=True, default_width=680, default_height=760)
        if parent: self.set_transient_for(parent)
        enable_window_controls(self, t(K + "title"))
        self.cv, self._apply, self._rows, self._f = copy.deepcopy(cover), on_apply, [], {}
        self._logo, self._logo_name = self.cv.get("logo") or "", self.cv.get("logo_name") or ""
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12); set_margins(page, 12)
        self.on = Gtk.CheckButton(label=t(K + "o_enabled"), active=bool(self.cv.get("enabled", True))); page.append(self.on)
        page.append(self._section("sec_school", self._grid((("institution", "f_institution", None), ("department", "f_department", None), ("formation", "f_formation", None),
                                                           ("course", "f_course", None), ("academic_year", "f_year", "ph_year")))))
        page.append(self._section("sec_work", self._work()))
        page.append(self._section("sec_authors", self._authors()))
        page.append(self._section("sec_more", self._grid((("supervisor", "f_supervisor", None), ("client", "f_client", None), ("place", "f_place", None),
                                                          ("date", "f_date", "ph_date"), ("version", "f_version", "ph_version")))))
        self.toc = Gtk.CheckButton(label=t(K + "o_toc"), active=bool(self.cv.get("toc", True)))
        self.brk = Gtk.CheckButton(label=t(K + "o_break"), active=bool(self.cv.get("break_h1")))
        opts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); opts.append(self.toc); opts.append(self.brk)
        page.append(self._section("sec_options", opts))
        bar = Gtk.Box(spacing=8, halign=Gtk.Align.END); set_margins(bar, 10)
        cancel = Gtk.Button(label=t(K + "cancel")); cancel.connect("clicked", lambda *_: self.close())
        ok = Gtk.Button(label=t(K + "apply"), css_classes=["suggested-action"]); ok.connect("clicked", self._ok)
        bar.append(cancel); bar.append(ok)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.append(Gtk.ScrolledWindow(child=page, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)); root.append(bar)
        self.set_child(root)

    # construction --------------------------------------------------------------------------------------------------------
    @staticmethod
    def _section(key, child):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        h = Gtk.Label(label=t(K + key), xalign=0); h.add_css_class("heading"); box.append(h); box.append(child); return box

    def _grid(self, fields, grid=None, row0=0):
        g = grid or Gtk.Grid(row_spacing=6, column_spacing=10)
        for i, (key, lab, ph) in enumerate(fields, row0):
            e = Gtk.Entry(text=str(self.cv.get(key) or ""), hexpand=True)
            if ph: e.set_placeholder_text(t(K + ph))
            g.attach(Gtk.Label(label=t(K + lab), xalign=0), 0, i, 1, 1); g.attach(e, 1, i, 1, 1); self._f[key] = e
        return g

    def _work(self):
        g = Gtk.Grid(row_spacing=6, column_spacing=10)
        self.kind = Gtk.DropDown.new_from_strings([t("notebook_core.py:wt_" + k) for k in nbc.WORK_TYPES])
        self.kind.set_hexpand(True)
        cur = self.cv.get("work_type") if self.cv.get("work_type") in nbc.WORK_TYPES else "project"
        self.kind.set_selected(nbc.WORK_TYPES.index(cur))
        g.attach(Gtk.Label(label=t(K + "f_type"), xalign=0), 0, 0, 1, 1); g.attach(self.kind, 1, 0, 1, 1)
        self._grid((("work_type_custom", "f_type_custom", None),), g, 1)
        custom = (g.get_child_at(0, 1), g.get_child_at(1, 1))
        sync = lambda *_: [w.set_visible(nbc.WORK_TYPES[self.kind.get_selected()] == "other") for w in custom]
        self.kind.connect("notify::selected", sync); sync()
        self._grid((("title", "f_title", None), ("subtitle", "f_subtitle", None)), g, 2)
        self.logo_lab = Gtk.Label(xalign=0, hexpand=True, ellipsize=3); self._logo_show()
        pick = Gtk.Button(label=t(K + "logo_pick")); pick.connect("clicked", self._pick_logo)
        clr = icon_button("nb_delete", css_classes=["flat"], tooltip_override=t(K + "logo_clear")); clr.connect("clicked", self._clear_logo)
        row = Gtk.Box(spacing=6); row.append(self.logo_lab); row.append(pick); row.append(clr)
        g.attach(Gtk.Label(label=t(K + "f_logo"), xalign=0), 0, 4, 1, 1); g.attach(row, 1, 4, 1, 1)
        return g

    def _authors(self):
        self.au_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        for a in (self.cv.get("authors") or [{}]): self._add_author(a)
        add = icon_button("nb_add", label=t(K + "a_add"), css_classes=["flat"], tooltip_override=t(K + "a_add")); add.connect("clicked", lambda *_: self._add_author({}))
        add.set_halign(Gtk.Align.START)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); box.append(self.au_box); box.append(add); return box

    def _add_author(self, a):
        row = Gtk.Box(spacing=6)
        es = []
        for key, ph in (("first", "a_first"), ("last", "a_last"), ("id", "a_id")):
            e = Gtk.Entry(text=str(a.get(key) or ""), placeholder_text=t(K + ph), hexpand=True); row.append(e); es.append(e)
        rm = icon_button("nb_delete", css_classes=["flat"], tooltip_override=t(K + "a_remove"))
        rec = (row, *es); rm.connect("clicked", lambda *_: (self.au_box.remove(row), self._rows.remove(rec))); row.append(rm)
        self._rows.append(rec); self.au_box.append(row)

    # logo ----------------------------------------------------------------------------------------------------------------
    def _logo_show(self):
        self.logo_lab.set_label(self._logo_name or t(K + "logo_none"))

    def _clear_logo(self, *_):
        self._logo = self._logo_name = ""; self._logo_show()

    def _pick_logo(self, *_):
        d = Gtk.FileDialog(title=t(K + "logo_title")); f = Gtk.FileFilter(); f.set_name(t(K + "logo_filter"))
        for p in ("*.png", "*.jpg", "*.jpeg"): f.add_pattern(p)
        ls = Gio.ListStore.new(Gtk.FileFilter); ls.append(f); d.set_filters(ls)
        def done(dd, res):
            try: fl = dd.open_finish(res)
            except GLib.Error: return
            if not (fl and fl.get_path()): return
            p = Path(fl.get_path())
            try:
                raw = p.read_bytes()
                if len(raw) > _MAX_LOGO: return self._notice(t(K + "logo_big"))
                Gdk.Texture.new_from_bytes(GLib.Bytes.new(raw))  # image lisible ? (sinon GLib.Error)
                self._logo, self._logo_name = base64.b64encode(raw).decode("ascii"), p.name; self._logo_show()
            except (OSError, GLib.Error) as e:
                self._notice(str(e))
        d.open(self, None, done)

    def _notice(self, msg):
        self.logo_lab.set_label(msg)

    # validation ----------------------------------------------------------------------------------------------------------
    def _ok(self, *_):
        c = self.cv; c["enabled"] = self.on.get_active()
        for k, e in self._f.items(): c[k] = e.get_text().strip()
        c["work_type"] = nbc.WORK_TYPES[self.kind.get_selected()]
        c["authors"] = [{"first": f.get_text().strip(), "last": l.get_text().strip(), "id": i.get_text().strip()} for _r, f, l, i in self._rows if f.get_text().strip() or l.get_text().strip()]
        c["logo"], c["logo_name"] = self._logo, self._logo_name
        c["toc"], c["break_h1"] = self.toc.get_active(), self.brk.get_active()
        self._apply(c); self.close()
