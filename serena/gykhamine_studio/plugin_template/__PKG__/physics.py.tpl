"""Physique du véhicule : modèle « bicyclette » cinématique + limite d'adhérence. Pur Python, unités SI (m, s, kg, N).

Repère écran : x vers la droite, y vers le BAS, cap 0 = +x ; un braquage positif tourne vers la droite (cap croissant).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, fields


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v


def wrap_angle(a: float) -> float:
    """Angle ramené dans [-pi, pi]."""
    return (a + math.pi) % (2 * math.pi) - math.pi


@dataclass
class VehicleSpec:
    id: str
    name: str = ""
    mass: float = 1200.0          # kg
    engine_force: float = 9000.0  # N (poussée maximale)
    brake_force: float = 14000.0  # N
    drag: float = 0.42            # traînée aérodynamique : N par (m/s)^2
    rolling: float = 12.0         # résistance au roulement : N par (m/s)
    wheelbase: float = 2.6        # m
    max_steer: float = 0.55       # rad, braquage maximal à l'arrêt
    grip: float = 1.1             # adhérence latérale maximale, en g
    length: float = 4.4           # m (dessin)
    width: float = 1.9            # m (dessin)
    color: str = "#d62f2f"        # couleur de carrosserie (dessin)

    @classmethod
    def from_dict(cls, d: dict) -> "VehicleSpec":
        noms = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in d.items() if k in noms})


class Vehicle:
    """État dynamique d'un véhicule (position, cap, vitesse, braquage) et son pas d'intégration."""

    def __init__(self, spec: VehicleSpec):
        self.spec = spec
        self.reset(0.0, 0.0, 0.0)

    def reset(self, x: float, y: float, heading: float) -> None:
        self.x, self.y, self.heading = x, y, heading
        self.speed = 0.0       # m/s, négatif = marche arrière
        self.steer = 0.0       # rad, braquage réel des roues
        self.lat_g = 0.0       # accélération latérale ressentie, en g
        self.skidding = False  # adhérence dépassée

    def step(self, dt: float, throttle: float, brake: float, steer_input: float,
             grip_mult: float = 1.0, drag_mult: float = 1.0) -> None:
        """throttle, brake dans [0, 1] ; steer_input dans [-1, 1] ; grip_mult/drag_mult décrivent le sol (herbe : 0.45 / 3)."""
        s = self.spec
        limite = s.max_steer / (1.0 + (abs(self.speed) / 22.0) ** 2)   # braquage utile qui diminue avec la vitesse
        cible = clamp(steer_input, -1, 1) * limite
        pas = 3.2 * dt
        self.steer += clamp(cible - self.steer, -pas, pas)

        force = s.engine_force * clamp(throttle, 0, 1)
        if self.speed > 0.2:
            force -= s.brake_force * clamp(brake, 0, 1)
        elif brake > 0:                                                # arrêté + frein = marche arrière douce
            force -= s.engine_force * 0.35 * clamp(brake, 0, 1)
        force -= s.drag * drag_mult * self.speed * abs(self.speed) + s.rolling * drag_mult * self.speed
        self.speed += force / s.mass * dt
        if throttle <= 0 and brake <= 0 and abs(self.speed) < 0.05:
            self.speed = 0.0
        self.speed = clamp(self.speed, -8.0, 90.0)

        lacet = self.speed * math.tan(self.steer) / s.wheelbase
        lat = self.speed * lacet                                        # m/s^2
        lat_max = s.grip * grip_mult * 9.81
        self.skidding = abs(lat) > lat_max
        if self.skidding:                                              # sous-virage : le lacet est borné, la vitesse se perd
            k = lat_max / abs(lat)
            lacet *= k
            self.speed *= 1.0 - (1.0 - k) * dt * 1.5
            lat = math.copysign(lat_max, lat)
        self.lat_g = lat / 9.81
        self.heading = wrap_angle(self.heading + lacet * dt)
        self.x += math.cos(self.heading) * self.speed * dt
        self.y += math.sin(self.heading) * self.speed * dt

    @property
    def kmh(self) -> float:
        return self.speed * 3.6
