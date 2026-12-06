"""Circuit : courbe fermée lissée (Catmull-Rom) construite depuis quelques points de contrôle. Pur Python."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .physics import wrap_angle


@dataclass
class TrackSpec:
    id: str
    name: str = ""
    points: list = field(default_factory=list)   # [[x, y], ...] en mètres, boucle fermée (le dernier rejoint le premier)
    width: float = 14.0                          # largeur de la piste, m
    laps: int = 3

    @classmethod
    def from_dict(cls, d: dict) -> "TrackSpec":
        return cls(id=str(d["id"]), name=str(d.get("name") or d["id"]), points=[list(map(float, p)) for p in d.get("points", [])],
                   width=float(d.get("width", 14.0)), laps=int(d.get("laps", 3)))


def _catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return tuple(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3)
                 for a, b, c, d in zip(p0, p1, p2, p3))


class Track:
    def __init__(self, spec: TrackSpec, samples: int = 24):
        if len(spec.points) < 3:
            raise ValueError("a track needs at least 3 points")
        self.spec, self.width = spec, spec.width
        pts, m, c = spec.points, len(spec.points), []
        for i in range(m):
            p0, p1, p2, p3 = pts[(i - 1) % m], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
            c += [_catmull(p0, p1, p2, p3, k / samples) for k in range(samples)]
        self.center = c
        self.n = len(c)
        self.cum = [0.0]
        for i in range(1, self.n):
            self.cum.append(self.cum[-1] + math.dist(c[i - 1], c[i]))
        self.length = self.cum[-1] + math.dist(c[-1], c[0])
        self.headings = [math.atan2(c[(i + 1) % self.n][1] - c[i][1], c[(i + 1) % self.n][0] - c[i][0]) for i in range(self.n)]
        xs, ys = [p[0] for p in c], [p[1] for p in c]
        self.bounds = (min(xs) - self.width, min(ys) - self.width, max(xs) + self.width, max(ys) + self.width)

    def start_pose(self) -> tuple[float, float, float]:
        return self.center[0][0], self.center[0][1], self.headings[0]

    def nearest(self, x: float, y: float, hint: int | None = None) -> tuple[int, float, float]:
        """(indice du point le plus proche, distance à l'axe, décalage signé : > 0 à droite de l'axe dans le sens de marche).

        Avec `hint` (indice précédent) la recherche se limite à une fenêtre autour ; elle retombe sur le tour complet si la voiture s'est éloignée.
        """
        def meilleur(rng):
            bi, bd = 0, float("inf")
            for i in rng:
                cx, cy = self.center[i % self.n]
                d = (cx - x) ** 2 + (cy - y) ** 2
                if d < bd:
                    bi, bd = i % self.n, d
            return bi, bd
        if hint is not None:
            i, d = meilleur(range(hint - 30, hint + 31))
            if d > (self.width * 2.5) ** 2:
                i, d = meilleur(range(self.n))
        else:
            i, d = meilleur(range(self.n))
        cx, cy = self.center[i]
        h = self.headings[i]
        lat = -(x - cx) * math.sin(h) + (y - cy) * math.cos(h)          # produit vectoriel (tangente x écart) : + = à droite (y vers le bas)
        return i, math.sqrt(d), lat

    def point_ahead(self, idx: int, distance: float) -> tuple[float, float]:
        """Point de l'axe situé `distance` mètres devant l'indice `idx`."""
        s = (self.cum[idx] + distance) % self.length
        lo, hi = 0, self.n - 1
        while lo < hi:                                                   # recherche dichotomique dans les abscisses curvilignes
            mid = (lo + hi + 1) // 2
            if self.cum[mid] <= s:
                lo = mid
            else:
                hi = mid - 1
        return self.center[lo]

    def curvature_ahead(self, idx: int, span: float) -> float:
        """Plus forte courbure (rad/m) sur les `span` prochains mètres : sert au pilote automatique pour choisir sa vitesse."""
        pas, worst = 6.0, 0.0
        h0 = self.headings[idx]
        d = pas
        while d <= span:
            j = self._index_at((self.cum[idx] + d) % self.length)
            worst = max(worst, abs(wrap_angle(self.headings[j] - h0)) / d)
            d += pas
        return worst

    def _index_at(self, s: float) -> int:
        lo, hi = 0, self.n - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.cum[mid] <= s:
                lo = mid
            else:
                hi = mid - 1
        return lo
