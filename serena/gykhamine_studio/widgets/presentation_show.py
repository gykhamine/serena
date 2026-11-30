"""Diaporama plein écran du studio de présentations, comme F5 dans PowerPoint : la fenêtre prend tout l'écran, les animations jouent à l'arrivée de
chaque diapositive, puis on avance ou on recule au clavier (flèches, < et >, espace, Entrée, Page suiv./préc., Début, Fin), à la souris (clic, molette) ;
Échap quitte, F11 bascule le plein écran, B/W écran noir/blanc. Le rendu est celui de presentation_core (le même que l'aperçu et l'export)."""
from __future__ import annotations
import time
import cairo
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gtk, Gdk, GLib
from .. import presentation_core as pc
from .. import presentation_edit as pe
from ..config import journaliser_erreur
from ..i18n import t

P = "widgets/presentation_show.py:"
_NEXT = (Gdk.KEY_Right, Gdk.KEY_Down, Gdk.KEY_Page_Down, Gdk.KEY_space, Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_KP_Right, Gdk.KEY_KP_Down, Gdk.KEY_KP_Page_Down, Gdk.KEY_Tab, Gdk.KEY_n, Gdk.KEY_greater)
_PREV = (Gdk.KEY_Left, Gdk.KEY_Up, Gdk.KEY_Page_Up, Gdk.KEY_BackSpace, Gdk.KEY_KP_Left, Gdk.KEY_KP_Up, Gdk.KEY_KP_Page_Up, Gdk.KEY_ISO_Left_Tab, Gdk.KEY_p, Gdk.KEY_less)
_TICK = 40       # ms entre deux images pendant une animation
_ANIM_SCALE = 0.5  # échelle de rendu pendant une animation (l'image finale est rendue à pleine définition)


class SlideShow(Gtk.Window):
    """Fenêtre plein écran : la diapositive `self.i` (n = écran de fin), son temps local `self._t`, sa dernière image sous forme de surface cairo."""

    def __init__(self, parent, deck, start=0, on_close=None):
        super().__init__(title=t(P + "title"))
        self.deck = deck; self.n = len(deck["slides"]); self.i = max(0, min(start, self.n - 1)); self._on_close = on_close
        self._t = 0.0; self._timer = 0; self._fwd = False; self._blank = None; self._surf = None; self._buf = None; self._cache = {}
        self._hint = time.monotonic() + 3.5; self._help = self._hint; self._cursor = 0; self._acc = [0.0]
        for s in deck["slides"]: self._acc.append(self._acc[-1] + s["duration"])
        if parent: self.set_transient_for(parent)
        self.area = Gtk.DrawingArea(focusable=True, hexpand=True, vexpand=True); self.area.set_draw_func(self._draw); self.set_child(self.area)
        keys = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE); keys.connect("key-pressed", self._key); self.add_controller(keys)
        click = Gtk.GestureClick(button=0); click.connect("pressed", self._click); self.area.add_controller(click)
        scroll = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.VERTICAL); scroll.connect("scroll", self._wheel); self.area.add_controller(scroll)
        move = Gtk.EventControllerMotion(); move.connect("motion", self._motion); self.area.add_controller(move)
        self.area.connect("resize", lambda *_: self._resized())
        self.connect("close-request", self._closing)
        self.fullscreen()

    def present(self):
        super().present(); self.fullscreen(); self.area.grab_focus(); self._enter(self.i, forward=False); self._hide_cursor_soon()

    # ── navigation ───────────────────────────────────────────────────────────────────────────────────────────────────────────
    def _stop_timer(self):
        if self._timer: GLib.source_remove(self._timer); self._timer = 0

    def _anim_end(self, i):
        """Durée des animations d'entrée de la diapositive i (et de sa transition)."""
        sl = self.deck["slides"][i]; ends = [e.get("delay", 0) + e.get("dur", 0.8) for e in sl["elements"] if e.get("anim", "none") != "none"]
        return max([pc.TRANS if i and sl.get("transition", "none") != "none" else 0.0, *ends])

    def _enter(self, i, forward=True):
        """Arrive sur la diapositive i : animations jouées depuis le début (en avançant), image finale directement (en reculant ou saut)."""
        self._stop_timer(); self.i = max(0, min(i, self.n)); self._blank = None; self._t = 0.0; self._fwd = forward; self._hint = max(self._hint, time.monotonic() + 1.5)
        if self.i < self.n and forward and self._anim_end(self.i) > 0.01:
            self._timer = GLib.timeout_add(_TICK, self._tick)
        self._render(final=not self._timer); self._hint_redraw()

    def _tick(self):
        self._t += _TICK / 1000
        if self._t >= self._anim_end(self.i):
            self._timer = 0; self._render(final=True); return False
        self._render(final=False); return True

    def _go(self, d):
        if self._timer and d > 0:   # clic pendant une animation : on l'achève au lieu de passer à la suite
            self._stop_timer(); return self._render(final=True)
        j = self.i + d
        if j > self.n or j < 0: return
        if j == self.n and self.i == self.n: return self.close()   # clic sur l'écran de fin : on quitte
        self._enter(j, forward=d > 0)

    def _jump(self, i):
        self._enter(i, forward=False)

    # ── rendu ────────────────────────────────────────────────────────────────────────────────────────────────────────────────
    def _scale(self, final):
        W, H = pc.size(self.deck); aw, ah = self.area.get_width(), self.area.get_height()
        k = min(1.0, min(aw / W, ah / H)) if aw > 1 and ah > 1 else 0.5
        return round(k if final else min(k, _ANIM_SCALE), 3)

    def _surface(self, img):
        from PIL import Image
        w, h = img.size; r, g, b = img.convert("RGB").split()
        self._buf = bytearray(Image.merge("RGBA", (b, g, r, Image.new("L", (w, h), 255))).tobytes())
        return cairo.ImageSurface.create_for_data(self._buf, cairo.FORMAT_ARGB32, w, h, w * 4)

    def _render(self, final):
        if self.i >= self.n:
            self._surf = None; return self.area.queue_draw()
        try:
            k = self._scale(final)
            if final:
                key = (self.i, k)
                if key not in self._cache:
                    if len(self._cache) > 5: self._cache.pop(next(iter(self._cache)))
                    self._cache[key] = self._surface(pc.render_frame(self.deck, self.i, 1e9, k))
                self._surf = self._cache[key]
            else:   # animation : image calculée à l'instant courant, transition depuis la diapositive précédente comprise
                lt = min(self._t, self.deck["slides"][self.i]["duration"] - 0.01)
                self._surf = self._surface(pc.frame_at(self.deck, self._acc[self.i] + max(0.0, lt), k))
        except ImportError:
            self._surf = None
        except Exception:
            journaliser_erreur(); self._surf = None
        self.area.queue_draw()

    def _resized(self):
        self._cache.clear()
        if not self._timer: self._render(final=True)

    def _draw(self, _a, cr, aw, ah):
        cr.set_source_rgb(0, 0, 0); cr.paint()
        if self._blank == "white": cr.set_source_rgb(1, 1, 1); cr.paint(); return
        if self._blank == "black": return
        cr.select_font_face("sans-serif"); cr.set_font_size(max(12, ah / 40))
        if self.i >= self.n:
            self._text(cr, t(P + "end"), aw / 2, ah / 2, center=True); return
        if self._surf is not None:
            ox, oy, w, h = pe.fit(aw, ah, *pc.size(self.deck))
            cr.save(); cr.translate(ox, oy); cr.scale(w / self._surf.get_width(), h / self._surf.get_height())
            cr.set_source_surface(self._surf, 0, 0); cr.get_source().set_filter(cairo.FILTER_BILINEAR); cr.paint(); cr.restore()
        if time.monotonic() < self._hint:   # aide et numéro de diapositive, quelques secondes seulement
            self._text(cr, f"{self.i + 1} / {self.n}", aw - 16, ah - 16, right=True)
            if time.monotonic() < self._help: self._text(cr, t(P + "hint"), 16, ah - 16)

    def _text(self, cr, s, x, y, center=False, right=False):
        ext = cr.text_extents(s); x0 = x - ext.width / 2 if center else x - ext.width if right else x
        cr.set_source_rgba(0, 0, 0, 0.55); cr.rectangle(x0 - 8, y - ext.height - 8, ext.width + 16, ext.height + 16); cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.92); cr.move_to(x0, y); cr.show_text(s)

    def _hint_redraw(self):
        GLib.timeout_add(max(100, int((self._hint - time.monotonic()) * 1000) + 60), lambda: (self.area.queue_draw(), False)[1])

    # ── clavier, souris ─────────────────────────────────────────────────────────────────────────────────────────────────────
    def _key(self, _c, val, _code, mods):
        low = Gdk.keyval_to_lower(val)
        if val in _NEXT and not (val == Gdk.KEY_Tab and mods & Gdk.ModifierType.SHIFT_MASK): self._go(1)
        elif val in _PREV or (val == Gdk.KEY_Tab and mods & Gdk.ModifierType.SHIFT_MASK): self._go(-1)
        elif val in (Gdk.KEY_Home, Gdk.KEY_KP_Home): self._jump(0)
        elif val in (Gdk.KEY_End, Gdk.KEY_KP_End): self._jump(self.n - 1)
        elif val in (Gdk.KEY_Escape, Gdk.KEY_q) or low == Gdk.KEY_q: self.close()
        elif val == Gdk.KEY_F11: self.unfullscreen() if self.is_fullscreen() else self.fullscreen()
        elif low in (Gdk.KEY_b, Gdk.KEY_period, Gdk.KEY_w, Gdk.KEY_comma):   # B ou . : écran noir ; W ou , : écran blanc ; la même touche revient à la diapositive
            want = "black" if low in (Gdk.KEY_b, Gdk.KEY_period) else "white"; self._blank = None if self._blank == want else want; self.area.queue_draw()
        else: return False
        return True

    def _click(self, g, _n, _x, _y):
        self.area.grab_focus(); b = g.get_current_button()
        if b == 1: self._go(1)
        elif b == 3: self._go(-1)

    def _wheel(self, _c, _dx, dy):
        self._go(1 if dy > 0 else -1); return True

    def _motion(self, *_):
        self.area.set_cursor(None); self._hide_cursor_soon()

    def _hide_cursor_soon(self):
        """Le pointeur disparaît après 2 s d'immobilité, comme en présentation."""
        if self._cursor: GLib.source_remove(self._cursor)
        def hide():
            self._cursor = 0; self.area.set_cursor(Gdk.Cursor.new_from_name("none")); return False
        self._cursor = GLib.timeout_add(2000, hide)

    def _closing(self, *_):
        self._stop_timer()
        if self._cursor: GLib.source_remove(self._cursor); self._cursor = 0
        if self._on_close: self._on_close(min(self.i, self.n - 1))
        return False
