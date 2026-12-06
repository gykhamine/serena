"""Fenêtre du plugin : barre d'outils, vue, tableau de bord, clavier, boucle de simulation.

Contrat de l'application : SimWindow(parent=None, log_callback=None, on_open_in_editor=None) hérite de Gtk.Window.
S'ouvre en plein écran (comme le navigateur intégré), Échap ferme. Tous les textes viennent de i18n/*.json.
"""
from __future__ import annotations

import time
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from . import content, i18n, settings
from .api import AddonAPI
from .autopilot import Autopilot
from .host import RACINE, Host
from .physics import clamp
from .simulation import Controls, Simulation
from .telemetry import Recorder, format_time
from .view import SimView

T = i18n.t
HAUT, BAS, GAUCHE, DROITE, FREIN = {"up", "w", "z"}, {"down", "s"}, {"left", "q", "a"}, {"right", "d"}, {"space"}
TOUCHES_JEU = HAUT | BAS | GAUCHE | DROITE | FREIN
_CSS = "label.simhud { background: rgba(0,0,0,.55); color: #fff; padding: 8px 12px; border-radius: 8px; font-family: monospace; }"


def _css() -> None:
    p = Gtk.CssProvider()
    try:
        p.load_from_string(_CSS)
    except AttributeError:   # GTK < 4.12
        p.load_from_data(_CSS.encode("utf-8"))
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)


class SimWindow(Gtk.Window):
    def __init__(self, parent=None, log_callback=None, on_open_in_editor=None):
        super().__init__()
        self.host = Host(parent, log_callback, on_open_in_editor)
        self.api = AddonAPI(self.host)
        self.hooks = self.api.hooks
        self.cfg = self.api.settings
        self.recorder = Recorder()
        self.keys: set[str] = set()
        self.steer_in = 0.0
        self.paused = False
        self._last = None
        self._hud_t = 0.0
        self._silence = False
        self.hooks.on("step", lambda sim, dt: self.recorder.sample(sim))
        self.hooks.on("reset", self.recorder.reset)
        self.hooks.on("lap", self._sur_tour)
        self.hooks.on("finish", lambda sim, total: self.host.toast(T("toast.finished", format_time(total))))
        self.api.load_addons()
        for e in self.api.errors:
            self.host.log(T("log.addon_error", e))

        self.set_title(T("window_title"))
        self.set_default_size(1100, 700)
        if parent is not None:
            try:
                self.set_transient_for(parent)
            except Exception:
                pass
        self.host.window_controls(self, T("window_title"))
        _css()

        self.view = SimView(self.api)
        self.view.camera, self.view.zoom = self.cfg.get("camera", "follow"), float(self.cfg.get("zoom", 1.0))
        self.vehicles = content.load_vehicles(self.api.extra_vehicles)
        self.tracks = content.load_tracks(self.api.extra_tracks)
        self.hud = Gtk.Label(xalign=0, halign=Gtk.Align.START, valign=Gtk.Align.START, margin_top=12, margin_start=12, css_classes=["simhud"])
        self.hud.set_use_markup(True)
        ov = Gtk.Overlay(child=self.view)
        ov.add_overlay(self.hud)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.append(self._barre())
        root.append(ov)
        self.set_child(root)

        k = Gtk.EventControllerKey()
        k.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)   # le clavier de jeu passe avant les listes déroulantes
        k.connect("key-pressed", self._key_down)
        k.connect("key-released", self._key_up)
        root.add_controller(k)   # la fenêtre native est routée dans la page principale : le clavier se capte sur le contenu
        self.view.set_focusable(True)
        self.connect("close-request", self._fermeture)
        self.connect("destroy", lambda *_: self._regler_plein_ecran(False))
        self._demarrer()
        self.view.add_tick_callback(self._tick)
        self.maximize()
        self._fs_essais = 0
        GLib.timeout_add(150, self._entrer_plein_ecran)

    # ── construction ────────────────────────────────────────────────────────
    def _bouton(self, icon: str, tip_key: str, cb, toggle: bool = False):
        b = Gtk.ToggleButton() if toggle else Gtk.Button()
        b.set_icon_name(icon)
        b.set_tooltip_text(T(tip_key))
        b.set_focusable(False)
        b.connect("toggled" if toggle else "clicked", cb)
        return b

    def _choix(self, items, courant: str, cb, tip_key: str):
        dd = Gtk.DropDown.new_from_strings([x.name for x in items])
        dd.set_selected(next((i for i, x in enumerate(items) if x.id == courant), 0))
        dd.set_tooltip_text(T(tip_key))
        dd.set_focusable(False)
        dd.connect("notify::selected", cb)
        return dd

    def _barre(self):
        bar = Gtk.Box(spacing=6, margin_top=6, margin_bottom=6, margin_start=8, margin_end=8)
        self.btn_pause = self._bouton("media-playback-pause-symbolic", "tip.pause", lambda *_: self._pause())
        self.btn_auto = self._bouton("applications-engineering-symbolic", "tip.autopilot", self._auto_toggle, toggle=True)
        self.dd_veh = self._choix(self.vehicles, self.cfg.get("vehicle", ""), lambda *_: self._changer(), "tip.vehicle")
        self.dd_trk = self._choix(self.tracks, self.cfg.get("track", ""), lambda *_: self._changer(), "tip.track")
        for w in (self.btn_pause, self._bouton("view-refresh-symbolic", "tip.reset", lambda *_: self._reset()), self.btn_auto,
                  self.dd_veh, self.dd_trk,
                  self._bouton("camera-video-symbolic", "tip.camera", lambda *_: self._camera()),
                  self._bouton("document-save-symbolic", "tip.export", lambda *_: self._export()),
                  self._bouton("help-browser-symbolic", "tip.docs", lambda *_: self._docs()),
                  self._bouton("dialog-information-symbolic", "tip.controls", lambda *_: self._aide_touches())):
            bar.append(w)
        for b in self.api.toolbar_buttons:                         # boutons ajoutés par les addons
            bar.append(self._bouton(b["icon"], b["label_key"], lambda _w, fn=b["fn"]: self._appel(fn)))
        bar.append(Gtk.Box(hexpand=True))
        bar.append(self._bouton("window-close-symbolic", "tip.close", lambda *_: self.close()))
        return bar

    # ── simulation ──────────────────────────────────────────────────────────
    def _selection(self):
        v = self.vehicles[self.dd_veh.get_selected()] if self.vehicles else None
        t = self.tracks[self.dd_trk.get_selected()] if self.tracks else None
        return v, t

    def _demarrer(self) -> None:
        v, t = self._selection()
        self.sim = Simulation(v, t, hooks=self.hooks)
        self.pilote = Autopilot(self.sim, float(self.cfg.get("autopilot_skill", 0.9)))
        self.api.sim = self.sim
        self.view.set_sim(self.sim)
        self.steer_in = 0.0

    def _changer(self) -> None:
        if self._silence:
            return
        v, t = self._selection()
        old = self.sim
        self._demarrer()
        if old.vehicle.spec.id != v.id:
            self.hooks.emit("vehicle_changed", v)
        if old.track.spec.id != t.id:
            self.hooks.emit("track_changed", t)

    def _reset(self) -> None:
        self.sim.reset()
        self.view.trail.clear()
        self.steer_in = 0.0

    def _pause(self) -> None:
        self.paused = not self.paused
        self.btn_pause.set_icon_name("media-playback-start-symbolic" if self.paused else "media-playback-pause-symbolic")

    def _auto_toggle(self, btn) -> None:
        self.hooks.emit("autopilot", btn.get_active())

    def _camera(self) -> None:
        self.view.camera = "map" if self.view.camera == "follow" else "follow"

    def _entrer_plein_ecran(self) -> bool:
        """Réessaie (max 40 x 150 ms) jusqu'à ce que la page du plugin soit au premier plan, puis plein écran."""
        self._fs_essais += 1
        if self._regler_plein_ecran(True) or self._fs_essais >= 40:
            self.view.grab_focus()
            return False
        return True

    def _regler_plein_ecran(self, on: bool) -> bool:
        """Plein écran obligatoire, comme le navigateur : masque en-tête, bandeau et barre de statut de l'application."""
        app = self.host.app
        if app is None or on == getattr(self, "_fs", False):
            return True
        try:
            ok = app._plugin_plein_ecran(self, on)   # même mécanisme que l'interface GTK du projet
        except Exception as e:   # noqa: BLE001
            self.host.log(T("log.fullscreen_error", f"{type(e).__name__}: {e}"))
            return True
        if ok:
            self._fs = on
        return ok

    def _appel(self, fn) -> None:
        try:
            fn()
        except Exception as e:   # noqa: BLE001 — un addon fautif ne ferme pas la fenêtre
            self.host.log(T("log.addon_error", f"{type(e).__name__}: {e}"))

    def _sur_tour(self, sim, numero, temps, record) -> None:
        self.host.log(T("log.lap", numero, format_time(temps)) + (" ★" if record else ""))

    # ── clavier ─────────────────────────────────────────────────────────────
    def _key_down(self, _c, keyval, _kc, _state) -> bool:
        nom = (Gdk.keyval_name(keyval) or "").lower()
        if nom == "escape":
            self.close()
            return True
        if nom == "f1":
            self._docs()
            return True
        if nom in TOUCHES_JEU:
            if self.btn_auto.get_active():
                self.btn_auto.set_active(False)                   # toute commande du conducteur reprend le contrôle
            self.keys.add(nom)
            return True
        action = {"p": self._pause, "r": self._reset, "c": self._camera, "t": lambda: self.btn_auto.set_active(not self.btn_auto.get_active()),
                  "e": self._export}.get(nom)
        if action:
            action()
            return True
        lie = self.api.key_bindings.get(nom)
        if lie:
            self._appel(lie["fn"])
            return True
        return False

    def _key_up(self, _c, keyval, _kc, _state) -> None:
        self.keys.discard((Gdk.keyval_name(keyval) or "").lower())

    def _manuel(self, dt: float) -> Controls:
        cible = (1.0 if self.keys & DROITE else 0.0) - (1.0 if self.keys & GAUCHE else 0.0)
        vitesse = 6.0 if cible == 0 or cible * self.steer_in < 0 else 4.0
        self.steer_in += clamp(cible - self.steer_in, -vitesse * dt, vitesse * dt)
        return Controls(1.0 if self.keys & HAUT else 0.0, 1.0 if self.keys & (BAS | FREIN) else 0.0, self.steer_in)

    # ── boucle ──────────────────────────────────────────────────────────────
    def _tick(self, _w, clock) -> bool:
        maintenant = clock.get_frame_time() / 1e6
        dt = 0.0 if self._last is None else clamp(maintenant - self._last, 0.0, 0.05)
        self._last = maintenant
        if not self.paused and dt > 0:
            n = 2 if dt > 0.02 else 1
            for _ in range(n):
                self.sim.step(dt / n, self.pilote.controls() if self.btn_auto.get_active() else self._manuel(dt / n))
            self.view.push_trail()
        self.view.queue_draw()
        if maintenant - self._hud_t > 0.1:
            self._hud_t = maintenant
            self.hud.set_markup(self._texte_hud())
        return GLib.SOURCE_CONTINUE

    def _texte_hud(self) -> str:
        s, esc = self.sim, GLib.markup_escape_text
        etat = (T("hud.finished") if s.finished else T("hud.paused") if self.paused else
                T("hud.autopilot") if self.btn_auto.get_active() else T("hud.offtrack") if s.offtrack else T("hud.manual"))
        lignes = [f"<big><b>{s.vehicle.kmh:5.0f}</b></big> {T('hud.kmh')}", T("hud.lap", s.lap, s.laps), T("hud.time", format_time(s.lap_time)),
                  T("hud.last", format_time(s.lap_times[-1] if s.lap_times else None)), T("hud.best", format_time(s.best)), etat]
        out = [lignes[0]] + [esc(x) for x in lignes[1:]]
        for it in self.api.hud_items:                              # lignes ajoutées par les addons
            try:
                out.append(esc(str(it["fn"]())))
            except Exception as e:   # noqa: BLE001
                out.append(esc(f"{it['id']}: {e}"))
        return "\n".join(out)

    # ── actions ─────────────────────────────────────────────────────────────
    def _export(self) -> None:
        chemin = self.recorder.export_csv(self.host.exports_dir() / time.strftime("telemetry_%Y%m%d_%H%M%S.csv"))
        self.host.toast(T("toast.exported", chemin))
        self.host.open_in_editor(chemin)

    def _docs(self) -> None:
        lang = RACINE / f"README.{i18n.language()}.md"
        cible = lang if lang.is_file() else RACINE / "README.md"
        if not self.host.open_in_editor(cible):
            self.host.toast(T("toast.docs", cible))

    def _aide_touches(self) -> None:
        dlg = Gtk.AlertDialog()
        dlg.set_message(T("help.title"))
        extra = [f"{k.upper()} : {T(v['label_key'])}" for k, v in self.api.key_bindings.items() if v["label_key"]]
        dlg.set_detail("\n".join([T("help.keys")] + extra))
        dlg.set_buttons([T("help.ok")])
        dlg.show(self)

    def _fermeture(self, *_) -> bool:
        v, t = self._selection()
        self.cfg.update({"vehicle": v.id, "track": t.id, "camera": self.view.camera, "zoom": self.view.zoom})
        settings.save(self.cfg)
        return False
