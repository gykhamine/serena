"""Bouton « Processus lancés » de l'en-tête du terminal : liste les processus lancés depuis l'application
(commandes du terminal, scripts) — en cours (arrêt en un clic) et terminés (gardés en mémoire pour la session)."""
import time
from ..popover_borne import borner_popover

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Pango

from ..i18n import t, tf
from ..ui_icons import icon_button, resolve
from ..config import set_margins
from ..process_registry import REGISTRY


def _duree(sec):
    sec = max(0, int(sec))
    h, reste = divmod(sec, 3600)
    m, s = divmod(reste, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


class ProcessManagerButton(Gtk.MenuButton):
    def __init__(self, css_classes=None):
        icon, tip = resolve("process_manager")
        super().__init__()
        for c in css_classes or []:
            self.add_css_class(c)
        self.set_tooltip_text(tip)
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        box.append(Gtk.Image.new_from_icon_name(icon))
        self._badge = Gtk.Label(css_classes=["caption"], visible=False)  # nombre de processus en cours
        box.append(self._badge)
        self.set_child(box)

        self._times, self._timer = {}, None  # id(item) -> (item, label durée) ; source du rafraîchissement
        self._pop = Gtk.Popover()
        borner_popover(self._pop)   # ne dépasse jamais la fenêtre
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(col, 8)
        col.set_size_request(340, -1)
        col.append(Gtk.Label(label=t("widgets/process_manager_button.py:title"), xalign=0, css_classes=["heading"]))
        self._list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_propagate_natural_height(True)
        scroller.set_max_content_height(320)
        scroller.set_child(self._list)
        col.append(scroller)
        foot = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, halign=Gtk.Align.END)
        self._btn_stop_all = icon_button("process_stop_all", css_classes=["flat"])
        self._btn_stop_all.connect("clicked", lambda *_: REGISTRY.kill_all())
        self._btn_clear = icon_button("process_clear", css_classes=["flat"])
        self._btn_clear.connect("clicked", lambda *_: REGISTRY.clear_finished())
        foot.append(self._btn_stop_all)
        foot.append(self._btn_clear)
        col.append(foot)
        self._pop.set_child(col)
        self.set_popover(self._pop)
        self._pop.connect("show", self._on_show)
        REGISTRY.connect(self._on_change)

    def _on_show(self, *_):
        self._rebuild()
        if self._timer is None:
            self._timer = GLib.timeout_add_seconds(1, self._tick)

    def _on_change(self):
        n = len(REGISTRY.running())
        self._badge.set_label(str(n))
        self._badge.set_visible(n > 0)
        if self._pop.get_visible():
            self._rebuild()

    def _tick(self):
        if not self._pop.get_visible():
            self._timer = None
            return False
        now = time.time()
        for item, lbl in self._times.values():
            if item["end"] is None:
                lbl.set_label(_duree(now - item["start"]))
        return True

    def _rebuild(self):
        child = self._list.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self._list.remove(child)
            child = nxt
        self._times = {}
        items = REGISTRY.items()
        if not items:
            self._list.append(Gtk.Label(label=t("widgets/process_manager_button.py:empty"), xalign=0, css_classes=["dim-label"]))
        for item in reversed(items):  # le plus récent en haut
            self._list.append(self._row(item))
        running = any(i["end"] is None for i in items)
        self._btn_stop_all.set_sensitive(running)
        self._btn_clear.set_sensitive(any(i["end"] is not None for i in items))

    def _row(self, item):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        proc, code = item["proc"], item["code"]
        if item["end"] is None:
            status = Gtk.Spinner(spinning=True)
            tip = tf("widgets/process_manager_button.py:running", proc.pid)
        elif code is not None and code < 0:
            status = Gtk.Image.new_from_icon_name("media-playback-stop-symbolic")
            tip = tf("widgets/process_manager_button.py:stopped", -code)
        else:
            status = Gtk.Image.new_from_icon_name("emblem-ok-symbolic" if code == 0 else "dialog-error-symbolic")
            tip = tf("widgets/process_manager_button.py:done", code)
        status.set_tooltip_text(tip)
        row.append(status)
        lbl = Gtk.Label(label=item["label"], xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END, max_width_chars=34)
        lbl.set_tooltip_text(item["label"])
        row.append(lbl)
        duree = (item["end"] or time.time()) - item["start"]
        dur = Gtk.Label(label=_duree(duree), css_classes=["dim-label", "caption"])
        self._times[id(item)] = (item, dur)
        row.append(dur)
        if item["end"] is None:
            btn = icon_button("process_stop", css_classes=["flat"])
            btn.connect("clicked", lambda *_: REGISTRY.kill(proc))
            row.append(btn)
        return row
