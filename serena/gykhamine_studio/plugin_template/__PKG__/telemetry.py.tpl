"""Télémétrie : enregistrement à 10 Hz, export CSV, mise en forme des temps. Pur Python."""
from __future__ import annotations

import csv
from pathlib import Path

CHAMPS = ["t", "lap", "x", "y", "heading", "speed_kmh", "steer", "lat_g", "offtrack"]


def format_time(sec: float | None) -> str:
    if sec is None:
        return "--:--.---"
    sec = max(0.0, sec)
    return f"{int(sec // 60):02d}:{sec % 60:06.3f}"


class Recorder:
    def __init__(self, hz: float = 10.0, maxi: int = 36000):
        self.pas, self.maxi = 1.0 / hz, maxi
        self.rows: list[list] = []
        self._next = 0.0

    def reset(self) -> None:
        self.rows.clear()
        self._next = 0.0

    def sample(self, sim) -> None:
        """À appeler à chaque pas : n'enregistre qu'une ligne tous les 1/hz s (abonné naturel de l'événement « step »)."""
        if sim.time + 1e-9 < self._next or len(self.rows) >= self.maxi:
            return
        self._next = sim.time + self.pas
        v = sim.vehicle
        self.rows.append([round(sim.time, 3), sim.lap, round(v.x, 2), round(v.y, 2), round(v.heading, 4), round(v.kmh, 2),
                          round(v.steer, 4), round(v.lat_g, 3), int(sim.offtrack)])

    def export_csv(self, chemin) -> Path:
        chemin = Path(chemin)
        chemin.parent.mkdir(parents=True, exist_ok=True)
        with open(chemin, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(CHAMPS)
            w.writerows(self.rows)
        return chemin
