"""automation_editor.py — Éditeur no-code des automatisations de démarrage (voir automation.py).

À gauche : les actions de démarrage prêtes (réseau, migrations, services), recherchables ; elles s'exécutent en arrière-plan, sans fenêtre ni clic.
À droite : les étapes choisies, dans l'ordre, avec un champ par paramètre. « Enregistrer » génère le script
Python ; s'il est activé, il se lance à chaque démarrage de l'application (serveur qui se configure seul)."""
from __future__ import annotations
from ..i18n import t, tf

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk

from .. import automation
from ..async_utils import run_async
from ..config import set_margins, enable_window_controls

K = "widgets/automation_editor.py:"
_GROUPS = {"reseau": "group_reseau", "systeme": "group_systeme", "securite": "group_securite", "django": "group_django",
           "services": "group_services", "controles": "group_controles", "ia": "group_ia"}


class AutomationEditorDialog(Gtk.Window):
    def __init__(self, parent=None, toast_cb=None, app=None):
        super().__init__()
        # Pas d'exemption : comme les autres dialogues, la fenêtre s'ouvre dans le canal stack principal (config._should_use_stack).
        self.set_default_size(1250, 780)
        self.set_modal(False)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t(K + "title"))
        self._toast, self._app = toast_cb or (lambda _m: None), app
        self._catalog, saved = [], automation.load()
        self._steps = saved["steps"]

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(root, 10)
        self.set_child(root)
        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL, vexpand=True, position=520)
        root.append(paned)

        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self._search = Gtk.SearchEntry(placeholder_text=t(K + "search"))
        self._search.connect("search-changed", lambda *_: self._fill_results())
        self._info = Gtk.Label(label=t(K + "scanning"), xalign=0, css_classes=["dim-label"])
        self._results = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, activate_on_single_click=False)
        self._results.connect("row-activated", self._on_add)
        scroll = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        scroll.set_child(self._results)
        for w in (self._search, self._info, scroll):
            left.append(w)
        paned.set_start_child(left)

        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        right.append(Gtk.Label(label=t(K + "steps"), xalign=0, css_classes=["heading"]))
        self._steps_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        scroll2 = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        scroll2.set_child(self._steps_box)
        right.append(scroll2)
        paned.set_end_child(right)

        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._enable = Gtk.CheckButton(label=t(K + "enable"), active=saved["enabled"], hexpand=True)
        bar.append(self._enable)
        bar.append(Gtk.Label(label=t(K + "interval")))
        self._interval = Gtk.SpinButton.new_with_range(0, 1440, 1)
        self._interval.set_value(saved["interval"])
        self._auto = saved.get("auto", False)          # chaîne du mode absence : l'intervalle suit le .env tant qu'on ne le change pas ici
        self._interval.connect("value-changed", lambda *_: setattr(self, "_auto", False))
        bar.append(self._interval)
        for icon, key, cb in (("weather-clear-night-symbolic", "absence", self._on_absence), ("document-save-symbolic", "save", self._on_save),
                              ("media-playback-start-symbolic", "run", self._on_run)):
            b = Gtk.Button(icon_name=icon, tooltip_text=t(K + key))
            b.connect("clicked", cb)
            bar.append(b)
        root.append(bar)

        self._refresh_steps()
        run_async(automation.catalogue, on_done=self._on_scanned, on_error=lambda e: self._info.set_text(str(e)))

    # ── catalogue (gauche) ─────────────────────────────────────────────
    def _on_scanned(self, entries):
        self._catalog = entries
        self._fill_results()

    @staticmethod
    def _label(e):
        return automation.titre_action(e["name"]) if e["mod"] in automation.MODULES_ACTIONS else f"{e['mod']}.{e['cls'] + '.' if e['cls'] else ''}{e['name']}"   # action de démarrage : son nom seul

    def _fill_results(self):
        words = self._search.get_text().lower().split()
        hits = [e for e in self._catalog if all(w in (self._label(e) + " " + e["name"] + " " + e["doc"] + " " + e.get("groupe", "")).lower() for w in words)]
        self._info.set_text(tf(K + "count", len(hits)) if hits else t(K + "none"))
        while (row := self._results.get_first_child()) is not None:
            self._results.remove(row)
        groupe = None
        for e in hits:
            if e.get("groupe") != groupe:
                groupe = e.get("groupe")
                head = Gtk.ListBoxRow(activatable=False, selectable=False,
                                      child=Gtk.Label(label=t(K + _GROUPS[groupe]), xalign=0, css_classes=["title-4"], margin_top=8, margin_start=4))
                self._results.append(head)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            set_margins(box, 4)
            box.append(Gtk.Label(label=self._label(e), xalign=0, wrap=True, css_classes=["heading"]))
            box.append(Gtk.Label(label=e["sig"] + (" — " + e["doc"] if e["doc"] else ""), xalign=0, wrap=True, css_classes=["caption", "dim-label"]))
            row = Gtk.ListBoxRow(child=box, tooltip_text=t(K + "add"))
            row._entry = e
            self._results.append(row)

    def _on_add(self, _lb, row):
        e = getattr(row, "_entry", None)
        if e is None:                                   # titre de groupe
            return
        self._steps.append({"mod": e["mod"], "cls": e["cls"], "name": e["name"], "args": {}, "params": e["params"]})
        self._refresh_steps()

    # ── étapes (droite) ────────────────────────────────────────────────
    def _refresh_steps(self):
        while (child := self._steps_box.get_first_child()) is not None:
            self._steps_box.remove(child)
        if not self._steps:
            self._steps_box.append(Gtk.Label(label=t(K + "empty"), wrap=True, xalign=0, css_classes=["dim-label"]))
        for i, s in enumerate(self._steps):
            self._steps_box.append(self._step_row(i, s))

    def _move(self, i, d):
        j = i + d
        if 0 <= j < len(self._steps):
            self._steps[i], self._steps[j] = self._steps[j], self._steps[i]
            self._refresh_steps()

    def _remove(self, i):
        del self._steps[i]
        self._refresh_steps()

    def _step_row(self, i, s):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, css_classes=["card"])
        set_margins(card, 6)
        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        head.append(Gtk.Label(label=f"{i + 1}. {self._label(s)}", xalign=0, hexpand=True, wrap=True, css_classes=["heading"]))
        for icon, key, cb in (("go-up-symbolic", "up", lambda *_: self._move(i, -1)), ("go-down-symbolic", "down", lambda *_: self._move(i, 1)),
                              ("user-trash-symbolic", "remove", lambda *_: self._remove(i))):
            b = Gtk.Button(icon_name=icon, tooltip_text=t(K + key), css_classes=["flat"])
            b.connect("clicked", cb)
            head.append(b)
        card.append(head)
        opts = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for key, default, hi in (("retries", 3, 20), ("pause", 5, 600), ("timeout", 120, 3600)):
            sp = Gtk.SpinButton.new_with_range(0 if key == "timeout" else 1 if key == "retries" else 0, hi, 1)
            sp.set_value(s.get(key, default))
            sp.connect("value-changed", lambda w, k=key: s.__setitem__(k, int(w.get_value())))
            opts.append(Gtk.Label(label=t(K + key), css_classes=["caption", "dim-label"]))
            opts.append(sp)
        card.append(opts)
        for p in s["params"]:
            line = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            brut = str(s["args"].get(p["name"], "")).strip()
            if p["default"] in ("True", "False") and brut in ("", "True", "False"):   # booléen : case à cocher (vide = valeur par défaut)
                defaut = p["default"] == "True"
                chk = Gtk.CheckButton(label=automation.nom_param(p["name"]), active=(brut == "True") if brut else defaut)
                chk.connect("toggled", lambda w, n=p["name"], d=defaut: s["args"].__setitem__(n, "" if w.get_active() == d else str(w.get_active())))
                line.append(chk)
                card.append(line)
                continue
            line.append(Gtk.Label(label=automation.nom_param(p["name"]), xalign=0, width_chars=16))
            entry = Gtk.Entry(hexpand=True, text=s["args"].get(p["name"], ""),
                              placeholder_text=t(K + "required") if p["default"] is None else tf(K + "default", p["default"]))
            entry.connect("changed", lambda e, n=p["name"]: s["args"].__setitem__(n, e.get_text()))
            line.append(entry)
            card.append(line)
        return card

    def _on_absence(self, *_):
        """Charge la chaîne « laisser le logiciel seul » d'après le .env (Wi-Fi, réseau, Tor, Dev Server) ; rien n'est écrit avant « Enregistrer »."""
        self._steps[:], minutes = automation.plan_absence()
        self._enable.set_active(True)
        self._interval.set_value(minutes)
        self._auto = True                                # posé APRÈS set_value (qui le remet à False)
        self._refresh_steps()
        self._toast(tf(K + "absence_ok", len(self._steps), minutes))

    # ── enregistrement / lancement ─────────────────────────────────────
    def _on_save(self, *_):
        try:
            automation.save(self._enable.get_active(), self._steps, int(self._interval.get_value()), self._auto)
        except Exception as e:
            self._toast(tf(K + "error", e))
            return False
        self._toast(tf(K + "saved", automation.script_path()))
        return True

    def _on_run(self, *_):
        if self._on_save() and self._app is not None and automation.start(self._app):
            self._toast(t(K + "started"))
