"""Événements du plugin : hooks.on("lap", fn) abonne fn ; la simulation appelle hooks.emit("lap", ...). Pur Python.

EVENTS documente tous les événements émis et les arguments reçus par les abonnés.
"""
from __future__ import annotations

EVENTS = {
    "reset": "()                                   — simulation remise au départ",
    "step": "(sim, dt)                             — après chaque pas de simulation (≈ 60 fois par seconde)",
    "checkpoint": "(sim, numero)                   — point de contrôle franchi (1 à 3)",
    "lap": "(sim, numero, temps, meilleur)         — tour terminé ; meilleur=True si c'est le record",
    "offtrack": "(sim, dehors)                     — la voiture quitte (True) ou regagne (False) la piste",
    "finish": "(sim, temps_total)                  — dernier tour terminé",
    "autopilot": "(actif)                          — pilote automatique activé ou rendu au conducteur",
    "vehicle_changed": "(spec)                     — véhicule changé",
    "track_changed": "(spec)                       — circuit changé",
}


class Hooks:
    def __init__(self):
        self._abonnes: dict[str, list] = {}
        self.erreurs: list[str] = []   # un abonné fautif n'arrête jamais la simulation : l'erreur est gardée ici

    def on(self, event: str, fn):
        self._abonnes.setdefault(event, []).append(fn)
        return fn

    def off(self, event: str, fn) -> None:
        if fn in self._abonnes.get(event, []):
            self._abonnes[event].remove(fn)

    def emit(self, event: str, *args) -> None:
        for fn in list(self._abonnes.get(event, [])):
            try:
                fn(*args)
            except Exception as e:   # noqa: BLE001 — isolation volontaire des abonnés
                self.erreurs.append(f"{event}: {type(e).__name__}: {e}")
                del self.erreurs[:-50]
