"""Surfaces à la souris du studio de présentations : l'aperçu (sélection, déplacement, poignées, guides magnétiques) et la frise de temps
des animations. Les calculs sont dans presentation_edit.py ; la fenêtre propriétaire (presentation_studio.py) garde l'état."""
from __future__ import annotations
import math
import cairo
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gtk, Gdk, Pango
from .. import presentation_edit as pe

_GRIP = 7  # rayon de saisie d'une poignée (px)
_CURSORS = {"nw": "nw-resize", "n": "n-resize", "ne": "ne-resize", "e": "e-resize", "se": "se-resize", "s": "s-resize", "sw": "sw-resize", "w": "w-resize"}
_GEO = ("x", "y", "w", "h")
_KNOB = 26  # distance de la poignée de rotation au-dessus du cadre (px)
_MARGIN = 20  # marge de l'établi autour de la diapositive (px)
_ZMIN, _ZMAX = 0.1, 6.0  # bornes du zoom (1 = diapositive ajustée à la fenêtre)
_BENCH = (0.36, 0.37, 0.40)  # couleur de l'établi : distincte d'une diapositive blanche comme d'une diapositive noire


def _gesture(widget, begin, update, end):
    g = Gtk.GestureDrag(); g.connect("drag-begin", begin); g.connect("drag-update", update); g.connect("drag-end", end); widget.add_controller(g)


class Canvas(Gtk.Overlay):
    """Image de la diapositive surmontée d'un calque transparent qui reçoit la souris et dessine la sélection."""

    def __init__(self, studio):
        super().__init__(vexpand=True, hexpand=True)
        self.s = studio; self.mode = None; self.guides = []; self.band = None; self.zoom = 1.0; self.pan = [0.0, 0.0]; self._ptr = None
        self.picture = Gtk.Picture(can_shrink=True, content_fit=Gtk.ContentFit.CONTAIN); self.set_child(self.picture)
        self.picture.set_visible(False)   # l'image de la diapositive est peinte par le calque ci-dessous (cairo) : le Gtk.Picture restait vide chez certains utilisateurs
        self._surf = None; self._surf_buf = None
        self.area = Gtk.DrawingArea(focusable=True); self.area.set_draw_func(self._draw); self.add_overlay(self.area)
        _gesture(self.area, self._begin, self._update, self._end)
        click = Gtk.GestureClick(); click.connect("pressed", self._pressed); self.area.add_controller(click)
        move = Gtk.EventControllerMotion(); move.connect("motion", self._hover); self.area.add_controller(move)
        scroll = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.BOTH_AXES); scroll.connect("scroll", self._scroll); self.area.add_controller(scroll)
        self.area.connect("resize", lambda *_: self.s.canvas_resized())

    def show_image(self, img):
        """Image PIL (RGB) de la diapositive : convertie en surface cairo et peinte par _draw, à la place exacte où se dessinent la sélection et les poignées."""
        from PIL import Image
        w, h = img.size; r, g, b = img.convert("RGB").split()
        buf = bytearray(Image.merge("RGBA", (b, g, r, Image.new("L", (w, h), 255))).tobytes())   # cairo ARGB32 little-endian : octets B, G, R, A
        self._surf_buf = buf; self._surf = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, w, h, w * 4)
        self.area.queue_draw()

    def _rect(self):
        """Zone réellement occupée par la diapositive dans le widget (zoom et décalage compris)."""
        aw, ah = self.area.get_width(), self.area.get_height()
        _x, _y, w, h = pe.fit(max(1, aw - 2 * _MARGIN), max(1, ah - 2 * _MARGIN), *self.s.slide_size())
        w *= self.zoom; h *= self.zoom
        return ((aw - w) / 2 + self.pan[0], (ah - h) / 2 + self.pan[1], w, h)

    def render_scale(self):
        """Échelle de rendu de l'aperçu : suit la taille affichée pour rester net quand on zoome."""
        w = self._rect()[2]; W = self.s.slide_size()[0]
        return min(1.0, max(0.25, round(w / W * 1.25, 2)))

    def set_zoom(self, z, anchor=None):
        """Zoom/dézoom ; le point `anchor` (x, y en pixels) reste sous la souris, sinon le centre."""
        aw, ah = self.area.get_width(), self.area.get_height(); z = max(_ZMIN, min(_ZMAX, z))
        ox, oy, w, h = self._rect(); ax, ay = anchor if anchor else (aw / 2, ah / 2)
        fx, fy = (ax - ox) / w, (ay - oy) / h; old = self.zoom; self.zoom = z; nw, nh = w * z / old, h * z / old
        self.pan = [ax - fx * nw - (aw - nw) / 2, ay - fy * nh - (ah - nh) / 2]
        if abs(z - 1.0) < 0.02: self.zoom = 1.0; self.pan = [0.0, 0.0]
        self._clamp(); self.area.queue_draw(); self.s.zoom_changed()

    def zoom_by(self, factor, anchor=None):
        self.set_zoom(self.zoom * factor, anchor)

    def fit(self):
        self.zoom = 1.0; self.pan = [0.0, 0.0]; self.area.queue_draw(); self.s.zoom_changed()

    def _clamp(self):
        """La diapositive ne peut pas sortir entièrement de l'établi."""
        aw, ah = self.area.get_width(), self.area.get_height(); _x, _y, w, h = self._rect()
        lx, ly = max(0.0, (w + aw) / 2 - 40), max(0.0, (h + ah) / 2 - 40)
        self.pan = [max(-lx, min(lx, self.pan[0])), max(-ly, min(ly, self.pan[1]))]

    def _scroll(self, c, dx, dy):
        mods = c.get_current_event_state()
        if mods & Gdk.ModifierType.CONTROL_MASK:   # Ctrl + molette : zoom autour du pointeur
            self.zoom_by(1.1 ** (-dy), self._ptr); return True
        shift = bool(mods & Gdk.ModifierType.SHIFT_MASK)   # molette : défilement ; Maj + molette : défilement horizontal
        if shift: dx, dy = dy, dx
        self.pan[0] -= dx * 40; self.pan[1] -= dy * 40; self._clamp(); self.area.queue_draw(); return True

    def _px(self, box):
        ox, oy, w, h = self._rect()
        return (ox + box[0] * w / 100, oy + box[1] * h / 100, box[2] * w / 100, box[3] * h / 100)

    def _pct(self, x, y):
        ox, oy, w, h = self._rect()
        return (x - ox) * 100 / w, (y - oy) * 100 / h

    def _frame(self):
        """Cadre de la sélection en pixels et son angle (celui de l'élément s'il est seul)."""
        sel = self.s.sel
        return self._px(pe.bbox(self.s.els, sel)), self.s.els[sel[0]].get("rot", 0) if len(sel) == 1 else 0

    def _grips(self):
        (bx, by, bw, bh), rot = self._frame(); c = (bx + bw / 2, by + bh / 2)
        pts = {k: (bx + bw * fx, by + bh * fy) for k, (fx, fy) in pe.HANDLES.items()}; pts["rot"] = (c[0], by - _KNOB)
        return {k: pe.turn(*p, *c, rot) for k, p in pts.items()}

    def _handle_at(self, x, y):
        if not self.s.sel:
            return None
        return next((k for k, (hx, hy) in self._grips().items() if abs(hx - x) <= _GRIP and abs(hy - y) <= _GRIP), None)

    def _hit(self, x, y):
        w, h = self._rect()[2:]
        return pe.hit(self.s.els, *self._pct(x, y), h / w)

    def _hover(self, _c, x, y):
        self._ptr = (x, y); h = self._handle_at(x, y)
        self.area.set_cursor_from_name(_CURSORS.get(h, "grab") if h else "move" if self._hit(x, y) is not None else "default")

    def _pressed(self, _g, n, x, y):
        self.area.grab_focus()
        i = self._hit(x, y)
        if n == 2 and i is not None:  # double-clic : l'élément seul (même dans un groupe), puis saisie du texte
            self.mode = None; self.s.select([i], exact=True); self.s.focus_editor()

    def _begin(self, g, x, y):
        self.area.grab_focus(); self.mode = None
        if self.s.playing:
            return
        els = self.s.els; self.start = (x, y); self.moved = False
        mods = g.get_current_event_state(); add = bool(mods & (Gdk.ModifierType.SHIFT_MASK | Gdk.ModifierType.CONTROL_MASK))
        handle = self._handle_at(x, y); i = self._hit(x, y); self.clicked = i
        if handle:
            self.mode = handle
        elif i is not None and add:
            unit = set(pe.expand(els, [i])); cur = set(self.s.sel)
            return self.s.select(cur - unit if unit <= cur else cur | unit)
        elif i is not None:
            self.mode = "move"
            if i not in self.s.sel:
                self.s.select([i])
        else:
            self.mode = "band"; self.s.select([]); return
        self.ids = list(self.s.sel); self.box0 = pe.bbox(els, self.ids)
        self.orig = {j: {k: els[j][k] for k in (*_GEO, "rot") if k in els[j]} for j in self.ids}
        self.frame, self.rot = self._frame()

    def _update(self, g, offx, offy):
        if not self.mode or (not self.moved and abs(offx) + abs(offy) < 3):
            return
        self.moved = True; _ox, _oy, w, h = self._rect(); els = self.s.els
        if self.mode == "band":
            self.band = (*self.start, self.start[0] + offx, self.start[1] + offy); return self.area.queue_draw()
        mods = g.get_current_event_state(); free = bool(mods & Gdk.ModifierType.ALT_MASK); keep = bool(mods & Gdk.ModifierType.SHIFT_MASK)
        dx, dy = offx * 100 / w, offy * 100 / h; tol = (_GRIP * 100 / w, _GRIP * 100 / h)
        for j, geo in self.orig.items():
            els[j].update(geo)
        others = [tuple(e[k] for k in _GEO) for j, e in enumerate(els) if j not in self.ids]
        if self.mode == "rot":
            bx, by, bw, bh = self.frame; cx, cy = bx + bw / 2, by + bh / 2
            def angle(x, y): return math.degrees(math.atan2(y - cy, x - cx))
            deg = angle(self.start[0] + offx, self.start[1] + offy) - angle(*self.start); total = self.rot + deg
            step = 15 if keep else 45; near = round(total / step) * step
            if keep or (not free and abs(total - near) <= 3):
                deg = near - self.rot
            pe.rotate(els, self.ids, deg, h / w); self.guides = []
        elif self.rot:
            ox, oy = self._rect()[:2]
            bx, by, bw, bh = pe.resize_rotated(self.frame, self.mode, offx, offy, self.rot, keep) if self.mode != "move" else (self.frame[0] + offx, self.frame[1] + offy, *self.frame[2:])
            els[self.ids[0]].update(x=round((bx - ox) * 100 / w, 3), y=round((by - oy) * 100 / h, 3), w=round(bw * 100 / w, 3), h=round(bh * 100 / h, 3))
            return self.s.redraw_soon()
        elif self.mode == "move":
            if keep:  # Maj : déplacement droit
                dx, dy = (dx, 0) if abs(offx) > abs(offy) else (0, dy)
            new = (self.box0[0] + dx, self.box0[1] + dy, *self.box0[2:])
            sx, sy, self.guides = (0, 0, []) if free else pe.snap(new, others, tol)
            new = (new[0] + sx, new[1] + sy, *new[2:])
        else:
            new = pe.resize(self.box0, self.mode, dx, dy, keep); self.guides = []
            if not free and not keep:
                hx, hy = pe.HANDLES[self.mode]
                sx, sy, self.guides = pe.snap(new, others, tol, tuple(() if f == .5 else (f,) for f in (hx, hy)))
                new = pe.resize(self.box0, self.mode, dx + sx, dy + sy)
        if self.mode != "rot":
            pe.place(els, self.ids, self.box0, new)
        self.s.redraw_soon()

    def _end(self, *_):
        mode, self.mode = self.mode, None; self.guides = []; band, self.band = self.band, None
        if mode == "band" and band:
            self.s.select(pe.inside(self.s.els, *self._pct(*band[:2]), *self._pct(*band[2:])))
        elif mode and self.moved:
            self.s.commit(fields=True)
        elif mode == "move" and self.clicked is not None:
            self.s.select([self.clicked])
        self.area.queue_draw()

    def _draw(self, _a, cr, aw, ah):
        cr.set_source_rgb(*_BENCH); cr.paint()   # établi gris : on voit toujours où finit la diapositive, même blanche
        ox, oy, w, h = self._rect()
        cr.set_source_rgba(0, 0, 0, 0.35); cr.rectangle(ox + 3, oy + 4, w, h); cr.fill()   # ombre portée
        if self._surf is not None:
            cr.save(); cr.translate(ox, oy); cr.scale(w / self._surf.get_width(), h / self._surf.get_height())
            cr.set_source_surface(self._surf, 0, 0); cr.get_source().set_filter(cairo.FILTER_BILINEAR); cr.paint(); cr.restore()
        cr.set_line_width(1); cr.set_source_rgba(0.1, 0.1, 0.12, 1); cr.rectangle(ox - 0.5, oy - 0.5, w + 1, h + 1); cr.stroke()   # filet autour de la diapositive
        W, H = self.s.slide_size(); label = f"{W} × {H} px   {round(w / W * 100)} %"
        cr.set_font_size(11); ext = cr.text_extents(label); cr.set_source_rgba(0, 0, 0, 0.45); cr.rectangle(6, ah - 22, ext.width + 12, 18); cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.9); cr.move_to(12, ah - 9); cr.show_text(label)   # taille réelle du canevas et zoom d'affichage
        if self.s.playing:
            return
        els = self.s.els; cr.set_line_width(1)
        blue = (0.21, 0.52, 0.89, 1)
        for j in self.s.sel:
            bx, by, bw, bh = self._px(tuple(els[j][k] for k in _GEO))
            cr.save(); cr.translate(bx + bw / 2, by + bh / 2); cr.rotate(math.radians(els[j].get("rot", 0)))
            cr.set_source_rgba(*blue); cr.set_dash([4, 3]); cr.rectangle(-bw / 2, -bh / 2, bw, bh); cr.stroke(); cr.restore()
        cr.set_dash([])
        if self.s.sel:
            for key, (x, y) in self._grips().items():
                if key == "rot": cr.arc(x, y, 5, 0, 2 * math.pi)
                else: cr.rectangle(x - 4, y - 4, 8, 8)
                cr.set_source_rgba(1, 1, 1, 1); cr.fill_preserve(); cr.set_source_rgba(*blue); cr.stroke()
        ox, oy, w, h = self._rect(); cr.set_source_rgba(1, 0.2, 0.6, 1)
        for axis, pos in self.guides:
            if axis == 0:
                cr.move_to(ox + pos * w / 100, oy); cr.line_to(ox + pos * w / 100, oy + h)
            else:
                cr.move_to(ox, oy + pos * h / 100); cr.line_to(ox + w, oy + pos * h / 100)
            cr.stroke()
        if self.band:
            x0, y0, x1, y1 = self.band; cr.rectangle(x0, y0, x1 - x0, y1 - y0); cr.set_source_rgba(0.21, 0.52, 0.89, 0.2); cr.fill()


class Timeline(Gtk.DrawingArea):
    """Une ligne par élément : la barre va du délai à la fin de l'animation ; glisser la barre ou son bord droit ; cliquer ailleurs = tête de lecture."""
    LEFT, ROW = 130, 18
    BARS = (("delay", "dur", "anim"), ("emph_delay", "emph_dur", "emph"), ("out_delay", "out_dur", "out"))
    COLORS = ((0.21, 0.52, 0.89, 1), (1.0, 0.47, 0.0, 1), (0.88, 0.11, 0.14, 1))   # bleu : entrée, orange : accentuation, rouge : sortie

    def __init__(self, studio):
        super().__init__(hexpand=True)
        self.s = studio; self.drag = None; self.keys = ("delay", "dur")
        self.set_draw_func(self._draw); _gesture(self, self._begin, self._update, self._end)

    def refresh(self):
        self.set_content_height((len(self.s.els) + 1) * self.ROW + 4); self.queue_draw()

    def _k(self):
        return max(1.0, self.get_width() - self.LEFT - 10) / max(0.1, self.s.sl["duration"])  # pixels par seconde

    def _begin(self, _g, x, y):
        self.start = x; i = int(y // self.ROW) - 1; k = self._k()
        if 0 <= i < len(self.s.els):
            self.s.select([i])
            e = self.s.els[i]
            for dk, uk, ak in self.BARS:   # entrée, accentuation, sortie
                a = self.LEFT + e[dk] * k; b = a + e[uk] * k
                if e.get(ak, "none") != "none" and a - 4 <= x <= b + 6:
                    self.keys = (dk, uk); self.drag = (e, "end" if x >= b - 6 else "move", e[dk], e[uk]); return
            if x < self.LEFT:
                self.drag = None; return
        self.drag = "head"; self._head(x)

    def _head(self, x):
        self.s.set_time((x - self.LEFT) / self._k())

    def _update(self, _g, offx, _offy):
        if self.drag == "head":
            self._head(self.start + offx)
        elif self.drag:
            pe.retime(*self.drag, offx / self._k(), self.s.sl["duration"], self.keys); self.s.redraw_soon(); self.queue_draw()

    def _end(self, *_):
        if self.drag and self.drag != "head":
            self.s.commit(fields=True)
        self.drag = None

    def _draw(self, _a, cr, w, h):
        k = self._k(); total = self.s.sl["duration"]; ink = self.get_color(); cr.set_font_size(11)
        def text(x, y, s, alpha=1.0):
            cr.set_source_rgba(ink.red, ink.green, ink.blue, alpha); cr.move_to(x, y); cr.show_text(s)
        step = next((v for v in (0.5, 1, 2, 5, 10, 30, 60) if v * k >= 40), 120); n = 0
        while n * step <= total:
            text(self.LEFT + n * step * k, 12, f"{n * step:g}s", 0.7); n += 1
        for i, e in enumerate(self.s.els):
            y = (i + 1) * self.ROW
            if i in self.s.sel:
                cr.set_source_rgba(0.21, 0.52, 0.89, 0.25); cr.rectangle(0, y, w, self.ROW); cr.fill()
            text(4, y + 13, self.s.el_label(e)[:20])
            if all(e.get(ak, "none") == "none" for _d, _u, ak in self.BARS):
                cr.set_source_rgba(0.5, 0.5, 0.5, 0.3); cr.rectangle(self.LEFT, y + 3, total * k, self.ROW - 6); cr.fill()
            for (dk, uk, ak), col in zip(self.BARS, self.COLORS):
                if e.get(ak, "none") != "none":
                    cr.set_source_rgba(*col); cr.rectangle(self.LEFT + e[dk] * k, y + 3, e[uk] * k, self.ROW - 6); cr.fill()
        cr.set_source_rgba(1, 0.4, 0.2, 1); cr.rectangle(self.LEFT + self.s.time() * k, 0, 2, h); cr.fill()
