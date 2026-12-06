"""Pilote automatique : poursuite de point (pure pursuit) + vitesse adaptée à la courbure à venir. Pur Python.

C'est le modèle à copier pour écrire son propre pilote : une classe avec controls() -> Controls, appelée à chaque pas.
"""
from __future__ import annotations

import math

from .physics import clamp, wrap_angle
from .simulation import Controls, Simulation


class Autopilot:
    def __init__(self, sim: Simulation, skill: float = 0.9):
        self.sim = sim
        self.skill = clamp(skill, 0.3, 1.0)   # 1.0 = limite d'adhérence ; moins = conduite prudente

    def controls(self) -> Controls:
        s, v, tr = self.sim, self.sim.vehicle, self.sim.track
        regard = clamp(6.0 + abs(v.speed) * 0.7, 6.0, 40.0)
        cx, cy = tr.point_ahead(s.idx, regard)
        erreur = wrap_angle(math.atan2(cy - v.y, cx - v.x) - v.heading)
        braquage = clamp(erreur * 2.2, -1.0, 1.0)
        courbure = tr.curvature_ahead(s.idx, 20.0 + abs(v.speed) * 1.6)
        lat_max = v.spec.grip * 9.81 * 0.85 * self.skill
        cible = clamp(math.sqrt(lat_max / max(courbure * 1.0, 1e-3)), 9.0, 70.0) * (0.55 if s.offtrack else 1.0)
        if v.speed < cible:
            return Controls(throttle=clamp((cible - v.speed) / 4.0, 0.0, 1.0), brake=0.0, steer=braquage)
        return Controls(throttle=0.0, brake=clamp((v.speed - cible) / 5.0, 0.0, 1.0), steer=braquage)
