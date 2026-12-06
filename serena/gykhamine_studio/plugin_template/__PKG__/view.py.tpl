"""Vue GTK : dessin cairo de la piste, de la voiture, de la trace et de la mini-carte (aucune logique de jeu ici)."""
from __future__ import annotations

import math

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

HERBE, ASPHALTE, BORD, AXE = (0.18, 0.36, 0.20), (0.23, 0.23, 0.25), (0.95, 0.95, 0.95), (0.85, 0.75, 0.2)


def hex_rgb(code: str, defaut=(0.8, 0.2, 0.2)):
    try:
        c = code.lstrip("#")
        return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except (ValueError, IndexError):
        return defaut


class SimView(Gtk.DrawingArea):
    def __init__(self, api):
        super().__init__(hexpand=True, vexpand=True)
        self.api, self.sim = api, None
        self.camera = "follow"       # "follow" (caméra derrière la voiture) ou "map" (circuit entier)
        self.zoom = 1.0
        self.trail: list[tuple[float, float]] = []
        self.set_draw_func(self._draw)

    def set_sim(self, sim) -> None:
        self.sim = sim
        self.trail.clear()

    def push_trail(self) -> None:
        v = self.sim.vehicle
        if not self.trail or (v.x - self.trail[-1][0]) ** 2 + (v.y - self.trail[-1][1]) ** 2 > 4.0:
            self.trail.append((v.x, v.y))
            del self.trail[:-400]

    def _trace_axe(self, cr, tr) -> None:
        cr.move_to(*tr.center[0])
        for p in tr.center[1:]:
            cr.line_to(*p)
        cr.close_path()

    def _piste(self, cr, tr, detail: bool) -> None:
        cr.set_line_join(1)   # ROUND
        self._trace_axe(cr, tr)
        cr.set_source_rgb(*BORD)
        cr.set_line_width(tr.width + 1.6)
        cr.stroke()
        self._trace_axe(cr, tr)
        cr.set_source_rgb(*ASPHALTE)
        cr.set_line_width(tr.width)
        cr.stroke()
        if detail:
            self._trace_axe(cr, tr)
            cr.set_source_rgb(*AXE)
            cr.set_line_width(0.35)
            cr.set_dash([4.0, 6.0])
            cr.stroke()
            cr.set_dash([])
            x, y, h = tr.start_pose()                      # ligne de départ, perpendiculaire à l'axe
            nx, ny = -math.sin(h) * tr.width / 2, math.cos(h) * tr.width / 2
            cr.move_to(x - nx, y - ny)
            cr.line_to(x + nx, y + ny)
            cr.set_source_rgb(1, 1, 1)
            cr.set_line_width(1.6)
            cr.stroke()

    def _voiture(self, cr, v) -> None:
        s = v.spec
        cr.save()
        cr.translate(v.x, v.y)
        cr.rotate(v.heading)
        cr.set_source_rgba(0, 0, 0, 0.25)                  # ombre
        cr.rectangle(-s.length / 2 + 0.3, -s.width / 2 + 0.3, s.length, s.width)
        cr.fill()
        for dx in (-s.wheelbase / 2, s.wheelbase / 2):      # roues
            for dy in (-s.width / 2 - 0.05, s.width / 2 - 0.25):
                cr.save()
                cr.translate(dx, dy)
                if dx > 0:
                    cr.rotate(v.steer)
                cr.rectangle(-0.45, 0, 0.9, 0.3)
                cr.set_source_rgb(0.05, 0.05, 0.05)
                cr.fill()
                cr.restore()
        cr.rectangle(-s.length / 2, -s.width / 2, s.length, s.width)
        cr.set_source_rgb(*hex_rgb(s.color))
        cr.fill()
        cr.rectangle(s.length * 0.05, -s.width * 0.38, s.length * 0.22, s.width * 0.76)   # pare-brise
        cr.set_source_rgba(0.1, 0.15, 0.2, 0.9)
        cr.fill()
        cr.restore()

    def _minicarte(self, cr, w, h) -> None:
        tr, sim = self.sim.track, self.sim
        bx0, by0, bx1, by1 = tr.bounds
        mw, mh = 170.0, 120.0
        k = min(mw / (bx1 - bx0), mh / (by1 - by0))
        cr.save()
        cr.translate(w - mw - 14, h - mh - 14)
        cr.rectangle(-6, -6, mw + 12, mh + 12)
        cr.set_source_rgba(0, 0, 0, 0.45)
        cr.fill()
        cr.translate(-bx0 * k + (mw - (bx1 - bx0) * k) / 2, -by0 * k + (mh - (by1 - by0) * k) / 2)
        cr.scale(k, k)
        self._trace_axe(cr, tr)
        cr.set_source_rgb(0.8, 0.8, 0.8)
        cr.set_line_width(max(tr.width * 0.5, 3.0 / k))
        cr.stroke()
        cr.arc(sim.vehicle.x, sim.vehicle.y, 5.0 / k, 0, 2 * math.pi)
        cr.set_source_rgb(*hex_rgb(sim.vehicle.spec.color))
        cr.fill()
        cr.restore()

    def _draw(self, _area, cr, w, h) -> None:
        cr.set_source_rgb(*HERBE)
        cr.paint()
        sim = self.sim
        if sim is None:
            return
        tr, v = sim.track, sim.vehicle
        cr.save()
        cr.translate(w / 2, h / 2)
        if self.camera == "map":
            bx0, by0, bx1, by1 = tr.bounds
            k = min(w / (bx1 - bx0), h / (by1 - by0)) * 0.92 * self.zoom
            cr.scale(k, k)
            cr.translate(-(bx0 + bx1) / 2, -(by0 + by1) / 2)
        else:
            k = 7.0 * self.zoom
            cr.scale(k, k)
            cr.rotate(-math.pi / 2 - v.heading)             # la voiture pointe toujours vers le haut de l'écran
            cr.translate(-v.x, -v.y)
        self._piste(cr, tr, True)
        if len(self.trail) > 1:                              # trace de la voiture
            cr.move_to(*self.trail[0])
            for p in self.trail[1:]:
                cr.line_to(*p)
            cr.set_source_rgba(1, 1, 1, 0.18)
            cr.set_line_width(0.6)
            cr.stroke()
        self._voiture(cr, v)
        cr.restore()
        if self.camera != "map":
            self._minicarte(cr, w, h)
        for fn in self.api.overlays:                         # calques d'addons : fn(cr, view), en pixels écran
            cr.save()
            try:
                fn(cr, self)
            except Exception as e:   # noqa: BLE001 — un calque fautif ne casse jamais le dessin
                self.api.errors.append(f"overlay: {type(e).__name__}: {e}")
                del self.api.errors[:-50]
            cr.restore()
