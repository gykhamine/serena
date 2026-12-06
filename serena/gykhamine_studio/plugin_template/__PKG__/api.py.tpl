"""API d'extension du plugin : tout ce qu'un addon (addons/*.py) peut ajouter à l'application, sans toucher au code de base.

Un addon est un module de addons/ qui définit `register(api)`. Il reçoit ce même objet `api` et peut :
  api.on(event, fn)                              s'abonner à un événement de hooks.EVENTS
  api.add_toolbar_button(id, label_key, fn, icon) ajouter un bouton à la barre d'outils (fn() est appelée au clic)
  api.add_hud_item(id, fn)                       ajouter une ligne au tableau de bord : fn() -> texte
  api.bind_key(key, fn, label_key)               lier une touche (nom Gdk en minuscules : "h", "f5"…) à fn()
  api.add_overlay(fn)                            dessiner par-dessus la vue : fn(cr, view) (cairo)
  api.register_vehicle(dict) / register_track(dict)   ajouter du contenu (mêmes champs que content/*.json)
  api.t(key, *args)                              traduire avec les catalogues i18n/ du plugin
  api.sim / api.host / api.settings              simulation courante, pont vers l'application, réglages

Pur Python (la fenêtre GTK lit les enregistrements ; rien ici n'importe GTK) : testable sans interface.
"""
from __future__ import annotations

import importlib
import pkgutil

from . import i18n, settings as _settings
from .hooks import Hooks


class AddonAPI:
    def __init__(self, host=None, hooks: Hooks | None = None):
        self.host = host
        self.hooks = hooks or Hooks()
        self.sim = None                       # renseigné par la fenêtre à chaque changement de simulation
        self.settings = _settings.load()
        self.toolbar_buttons: list[dict] = []
        self.hud_items: list[dict] = []
        self.key_bindings: dict[str, dict] = {}
        self.overlays: list = []
        self.extra_vehicles: list[dict] = []
        self.extra_tracks: list[dict] = []
        self.errors: list[str] = []

    def t(self, key: str, *args, **kw) -> str:
        return i18n.t(key, *args, **kw)

    def on(self, event: str, fn):
        return self.hooks.on(event, fn)

    def add_toolbar_button(self, ident: str, label_key: str, fn, icon: str = "applications-other-symbolic") -> None:
        self.toolbar_buttons.append({"id": ident, "label_key": label_key, "fn": fn, "icon": icon})

    def add_hud_item(self, ident: str, fn) -> None:
        self.hud_items.append({"id": ident, "fn": fn})

    def bind_key(self, key: str, fn, label_key: str = "") -> None:
        self.key_bindings[key.lower()] = {"fn": fn, "label_key": label_key}

    def add_overlay(self, fn) -> None:
        self.overlays.append(fn)

    def register_vehicle(self, spec: dict) -> None:
        self.extra_vehicles.append(spec)

    def register_track(self, spec: dict) -> None:
        self.extra_tracks.append(spec)

    def load_addons(self) -> list[str]:
        """Charge chaque module de addons/ (hors noms commençant par _) ; une erreur est notée dans self.errors, jamais levée."""
        from . import addons
        charges = []
        for info in pkgutil.iter_modules(addons.__path__):
            if info.name.startswith("_"):
                continue
            try:
                mod = importlib.import_module(f"{addons.__name__}.{info.name}")
                mod.register(self)
                charges.append(info.name)
            except Exception as e:   # noqa: BLE001 — un addon cassé ne doit pas empêcher le plugin de démarrer
                self.errors.append(f"{info.name}: {type(e).__name__}: {e}")
        return charges
