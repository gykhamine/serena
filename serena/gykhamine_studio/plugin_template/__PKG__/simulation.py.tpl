"""Simulation : véhicule + circuit + chronométrage (points de contrôle, tours, record). Pur Python, sans GTK."""
from __future__ import annotations

from dataclasses import dataclass

from .hooks import Hooks
from .physics import Vehicle, VehicleSpec
from .track import Track, TrackSpec

GRIP_HORS_PISTE = 0.45
TRAINEE_HORS_PISTE = 3.0


@dataclass
class Controls:
    throttle: float = 0.0   # [0, 1]
    brake: float = 0.0      # [0, 1]
    steer: float = 0.0      # [-1, 1], positif = droite


def passed(prev: int, cur: int, target: int, n: int) -> bool:
    """Vrai si l'indice `target` a été franchi (dans le sens de marche) entre `prev` et `cur`, bouclage compris."""
    avance = (cur - prev) % n
    return 0 < avance < n // 4 and 0 < (target - prev) % n <= avance


class Simulation:
    def __init__(self, vehicle_spec: VehicleSpec, track_spec: TrackSpec, hooks: Hooks | None = None, laps: int | None = None):
        self.hooks = hooks or Hooks()
        self.vehicle = Vehicle(vehicle_spec)
        self.track = Track(track_spec)
        self.laps = laps or track_spec.laps
        n = self.track.n
        self._cps = [n // 4, n // 2, 3 * n // 4, 0]   # 3 points de contrôle puis la ligne d'arrivée
        self.reset()

    def reset(self) -> None:
        self.vehicle.reset(*self.track.start_pose())
        self.time = 0.0
        self.lap = 1
        self.lap_start = 0.0
        self.lap_times: list[float] = []
        self.best: float | None = None
        self.next_cp = 0
        self.idx, self.dist, self.lateral = self.track.nearest(self.vehicle.x, self.vehicle.y)
        self.offtrack = False
        self.finished = False
        self.distance = 0.0
        self.hooks.emit("reset")

    @property
    def lap_time(self) -> float:
        return self.time - self.lap_start

    def step(self, dt: float, controls: Controls) -> None:
        if self.finished:
            return
        v = self.vehicle
        grip, drag = (GRIP_HORS_PISTE, TRAINEE_HORS_PISTE) if self.offtrack else (1.0, 1.0)
        x0, y0 = v.x, v.y
        v.step(dt, controls.throttle, controls.brake, controls.steer, grip, drag)
        self.distance += ((v.x - x0) ** 2 + (v.y - y0) ** 2) ** 0.5
        self.time += dt
        prev = self.idx
        self.idx, self.dist, self.lateral = self.track.nearest(v.x, v.y, prev)
        dehors = abs(self.lateral) > self.track.width / 2
        if dehors != self.offtrack:
            self.offtrack = dehors
            self.hooks.emit("offtrack", self, dehors)
        if passed(prev, self.idx, self._cps[self.next_cp], self.track.n):
            self.next_cp += 1
            if self.next_cp < 4:
                self.hooks.emit("checkpoint", self, self.next_cp)
            else:
                self._tour_termine()
        self.hooks.emit("step", self, dt)

    def _tour_termine(self) -> None:
        temps = self.lap_time
        self.lap_times.append(temps)
        record = self.best is None or temps < self.best
        if record:
            self.best = temps
        self.next_cp = 0
        self.hooks.emit("lap", self, self.lap, temps, record)
        if self.lap >= self.laps:
            self.finished = True
            self.hooks.emit("finish", self, sum(self.lap_times))
        else:
            self.lap += 1
            self.lap_start = self.time
