"""Visionneuse PDF native : Poppler (poppler-glib) rend chaque page sur Cairo, GTK4 les affiche.

Aucun WebKit ni processus externe. Fedora : le typelib Poppler-0.18 est fourni par le paquet poppler-glib.
Si Poppler est absent, try_import_poppler() renvoie None et l'appelant retombe sur « Ouvrir avec... ».
"""
import math
from pathlib import Path

import gi
from ..i18n import t
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, Gio, GLib


def try_import_poppler():
    """Retourne le module Poppler (typelib 0.18) ou None s'il n'est pas installé."""
    try:
        gi.require_version("Poppler", "0.18")
        from gi.repository import Poppler  # noqa
        return Poppler
    except Exception:
        return None


class PdfViewer(Gtk.Box):
    """Pages en défilement vertical, zoom − / + / ajuster à la largeur, Ctrl + molette."""

    _BASE = 96.0 / 72.0          # points PDF -> pixels écran à 100 %
    _ZMIN, _ZMAX = 0.25, 4.0

    def __init__(self, poppler):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._poppler = poppler
        self._doc = None
        self._sizes = []          # (largeur, hauteur) de chaque page en points
        self._areas = []
        self._zoom = 1.0
        self.set_vexpand(True)
        self.set_hexpand(True)

        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        bar.set_margin_start(8); bar.set_margin_end(8); bar.set_margin_top(4); bar.set_margin_bottom(4)
        for icon, tip, cb in (
            ("zoom-out-symbolic", "Zoom −", lambda *_: self._set_zoom(self._zoom / 1.25)),
            ("zoom-in-symbolic", "Zoom +", lambda *_: self._set_zoom(self._zoom * 1.25)),
            ("zoom-fit-best-symbolic", t("widgets/pdf_viewer.py:v:45:39"), lambda *_: self.fit_width()),
        ):
            b = Gtk.Button.new_from_icon_name(icon)
            b.add_css_class("flat")
            b.set_tooltip_text(tip)
            b.connect("clicked", cb)
            bar.append(b)
        self._info = Gtk.Label(xalign=0)
        self._info.add_css_class("dim-label")
        self._info.set_hexpand(True)
        bar.append(self._info)
        self.append(bar)

        self._pages_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self._pages_box.set_halign(Gtk.Align.CENTER)
        self._pages_box.set_margin_top(8); self._pages_box.set_margin_bottom(8)
        self._scroll = Gtk.ScrolledWindow()
        self._scroll.set_vexpand(True)
        self._scroll.set_hexpand(True)
        self._scroll.set_child(self._pages_box)
        wheel = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.VERTICAL)
        wheel.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        wheel.connect("scroll", self._on_wheel)
        self._scroll.add_controller(wheel)
        # Clavier : les pages sont des DrawingArea non focalisables, donc rien ne
        # donnait le focus au ScrolledWindow → flèches/PgUp/PgDn ne faisaient rien.
        self._scroll.set_focusable(True)
        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect("key-pressed", self._on_key)
        self._scroll.add_controller(keys)
        click = Gtk.GestureClick()
        click.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        click.connect("pressed", lambda *_: self._scroll.grab_focus())
        self._scroll.add_controller(click)
        self.append(self._scroll)

    # ── chargement ───────────────────────────────────────────────────
    def load(self, path: Path) -> bool:
        """Charge le PDF. False si illisible ou chiffré (l'état précédent n'est alors pas modifié)."""
        try:
            doc = self._poppler.Document.new_from_file(Gio.File.new_for_path(str(path)).get_uri(), None)
            n = doc.get_n_pages()
            sizes = [doc.get_page(i).get_size() for i in range(n)]
        except Exception:
            return False
        if n == 0:
            return False
        self.clear()
        self._doc = doc
        self._sizes = sizes
        for i in range(n):
            area = Gtk.DrawingArea()
            area.set_draw_func(self._draw_page, i)
            self._pages_box.append(area)
            self._areas.append(area)
        self._zoom = 1.0
        self._apply_zoom()
        self._scroll.get_vadjustment().set_value(0)
        self._fit_src = GLib.timeout_add(60, self._fit_when_ready, 8)
        return True

    def clear(self):
        """Libère les pages et le document (aussi appelé quand le viewer est masqué) : plus aucun minuteur ni reste de zoom."""
        src = getattr(self, '_fit_src', 0)
        if src:
            GLib.source_remove(src)
            self._fit_src = 0
        child = self._pages_box.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self._pages_box.remove(child)
            child = nxt
        self._areas = []
        self._sizes = []
        self._doc = None
        self._zoom = 1.0
        self._info.set_text("")

    # ── zoom ─────────────────────────────────────────────────────────
    def _apply_zoom(self):
        s = self._BASE * self._zoom
        for area, (w, h) in zip(self._areas, self._sizes):
            area.set_content_width(math.ceil(w * s))
            area.set_content_height(math.ceil(h * s))
            area.queue_draw()
        self._info.set_text(f"{len(self._areas)} page(s) — {round(self._zoom * 100)} %")

    def _set_zoom(self, z: float):
        self._zoom = max(self._ZMIN, min(self._ZMAX, z))
        self._apply_zoom()

    def fit_width(self):
        if not self._sizes:
            return
        avail = self._scroll.get_width() - 32
        if avail > 50:
            self._set_zoom(avail / (max(w for w, _ in self._sizes) * self._BASE))

    def _fit_when_ready(self, tries):
        """La largeur n'est connue qu'après la première allocation : on réessaie brièvement."""
        self._fit_src = 0
        if not self._sizes:
            return False
        if self._scroll.get_width() > 50:
            self.fit_width()
            return False
        if tries > 0:
            self._fit_src = GLib.timeout_add(60, self._fit_when_ready, tries - 1)
        return False

    def focus_pages(self):
        """Donne le focus clavier à la zone des pages (appelé à l'ouverture du PDF)."""
        self._scroll.grab_focus()
        return False

    def _on_key(self, _ctl, keyval, _keycode, state):
        """Flèches, PgUp/PgDn, Espace, Début/Fin pour défiler ; Ctrl + / − / 0 pour le zoom."""
        adj = self._scroll.get_vadjustment()
        ctrl = bool(state & Gdk.ModifierType.CONTROL_MASK)
        shift = bool(state & Gdk.ModifierType.SHIFT_MASK)
        if ctrl:
            if keyval in (Gdk.KEY_plus, Gdk.KEY_equal, Gdk.KEY_KP_Add):
                self._set_zoom(self._zoom * 1.25)
                return True
            if keyval in (Gdk.KEY_minus, Gdk.KEY_KP_Subtract):
                self._set_zoom(self._zoom / 1.25)
                return True
            if keyval in (Gdk.KEY_0, Gdk.KEY_KP_0):
                self.fit_width()
                return True
            return False
        line, page = 60.0, max(adj.get_page_size() * 0.9, 60.0)
        if keyval in (Gdk.KEY_Down, Gdk.KEY_KP_Down):
            delta = line
        elif keyval in (Gdk.KEY_Up, Gdk.KEY_KP_Up):
            delta = -line
        elif keyval in (Gdk.KEY_Page_Down, Gdk.KEY_KP_Page_Down):
            delta = page
        elif keyval in (Gdk.KEY_Page_Up, Gdk.KEY_KP_Page_Up):
            delta = -page
        elif keyval == Gdk.KEY_space:
            delta = -page if shift else page
        elif keyval in (Gdk.KEY_Home, Gdk.KEY_KP_Home):
            adj.set_value(adj.get_lower())
            return True
        elif keyval in (Gdk.KEY_End, Gdk.KEY_KP_End):
            adj.set_value(adj.get_upper() - adj.get_page_size())
            return True
        elif keyval in (Gdk.KEY_Right, Gdk.KEY_Left):
            hadj = self._scroll.get_hadjustment()
            hadj.set_value(hadj.get_value() + (line if keyval == Gdk.KEY_Right else -line))
            return True
        else:
            return False
        adj.set_value(max(adj.get_lower(), min(adj.get_upper() - adj.get_page_size(), adj.get_value() + delta)))
        return True

    def _on_wheel(self, ctl, _dx, dy):
        if ctl.get_current_event_state() & Gdk.ModifierType.CONTROL_MASK:
            self._set_zoom(self._zoom * (1.1 if dy < 0 else 1 / 1.1))
            return True
        return False

    # ── rendu ────────────────────────────────────────────────────────
    def _draw_page(self, _area, cr, width, height, index):
        if self._doc is None or index >= len(self._sizes):
            return
        w, h = self._sizes[index]
        cr.set_source_rgb(1, 1, 1)
        cr.paint()
        cr.scale(width / w, height / h)
        self._doc.get_page(index).render(cr)
