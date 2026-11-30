"""Ligne de préférence pour choisir un périphérique/partition (ex: la
partition PostgreSQL) en SCANNANT les disques du système — aucune saisie
manuelle du chemin /dev/sdXN n'est possible, on ne peut que sélectionner
un élément détecté par le scan.
"""
from ..i18n import t
import gi
from ..i18n import tf
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib
from ..config import global_log
from ..block_devices import _list_block_devices_async, _human_size
from ..async_utils import StaleGuard


class PartitionPickerRow(Adw.ActionRow):
    """Même contrat que DirectoryPickerRow (`get_text()`), mais la valeur ne
    peut être obtenue qu'en scannant les disques puis en choisissant dans la
    liste — le champ est en lecture seule, pas de clavier."""

    def __init__(self, title, subtitle, initial_value=""):
        super().__init__(title=title, subtitle=subtitle)
        self.entry = Gtk.Entry()
        self.entry.set_text(initial_value or "")
        self.entry.set_editable(False)
        self.entry.set_can_focus(False)
        self.entry.set_placeholder_text(t("widgets/partition_picker_row.py:25:41"))
        self.entry.set_hexpand(True)
        self.add_suffix(self.entry)

        btn_clear = Gtk.Button(icon_name="window-close-symbolic")
        btn_clear.set_tooltip_text(t("widgets/partition_picker_row.py:30:36"))
        btn_clear.set_valign(Gtk.Align.CENTER)
        btn_clear.connect("clicked", lambda b: self.entry.set_text(""))
        self.add_suffix(btn_clear)

        btn_scan = Gtk.Button(icon_name="drive-harddisk-symbolic")
        btn_scan.set_tooltip_text(t("widgets/partition_picker_row.py:36:35"))
        btn_scan.set_valign(Gtk.Align.CENTER)
        btn_scan.connect("clicked", self._on_scan)
        self.add_suffix(btn_scan)

    def get_text(self):
        return self.entry.get_text()

    def _on_scan(self, btn):
        dlg = _DiskScanDialog(self.get_root(), on_selected=lambda path: self.entry.set_text(path))
        dlg.present(self.get_root())


class _DiskScanDialog(Adw.Dialog):
    """Liste les disques/partitions détectés et laisse l'utilisateur cliquer
    sur l'un d'eux pour le sélectionner. Rien n'est saisissable à la main."""

    _gy_stack_route = True  # page du stack principal, pas un panneau superposé (config._route_adw_dialog)

    def __init__(self, parent_window, on_selected, stack_route=True):
        super().__init__()
        self._gy_stack_route = stack_route  # False : pas d'interface principale derrière, le dialogue reste une fenêtre devant
        self.set_title(t("widgets/partition_picker_row.py:55:24"))
        self.set_content_width(520)
        self.set_content_height(480)
        self.on_selected = on_selected

        toolbar_view = Adw.ToolbarView()

        # Bouton fermer + action de rescan, descendus sous la barre de
        # titre (et non plus dedans) : toutes les fenêtres de l'app
        # suivent désormais la même disposition.
        actions_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        actions_row.set_halign(Gtk.Align.END)
        actions_row.set_margin_top(8)
        actions_row.set_margin_start(12)
        actions_row.set_margin_end(12)
        from ..dialog_manager import install_minimize_button
        if stack_route: install_minimize_button(self, actions_row)  # Réduire seul : la fermeture passe par le gestionnaire de contexte
        else:
            btn_close = Gtk.Button(icon_name="window-close-symbolic"); btn_close.add_css_class("flat"); btn_close.connect("clicked", lambda *_: self.close()); actions_row.prepend(btn_close)
            btn_close.set_tooltip_text(t("widgets/partition_picker_row.py:tip_close"))
        btn_rescan = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_rescan.set_tooltip_text(t("widgets/partition_picker_row.py:74:39"))
        btn_rescan.connect("clicked", lambda b: self._populate())
        actions_row.append(btn_rescan)
        toolbar_view.add_top_bar(actions_row)

        self.listbox = Gtk.ListBox(css_classes=["boxed-list"])
        self.listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self.listbox.set_margin_top(12)
        self.listbox.set_margin_bottom(12)
        self.listbox.set_margin_start(12)
        self.listbox.set_margin_end(12)

        scroller = Gtk.ScrolledWindow(vexpand=True)
        scroller.set_child(self.listbox)

        toolbar_view.set_content(scroller)
        self.set_child(toolbar_view)

        self._populate()

    def _populate(self):
        child = self.listbox.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self.listbox.remove(child)
            child = nxt

        # Scan des disques (lectures /sys/block, /proc/mounts...) potentiellement
        # sensible sur une machine à nombreux disques/partitions : effectué sur
        # un thread d'arrière-plan (block_devices._list_block_devices_async, elle
        # même bâtie sur async_utils.run_async) pour ne jamais geler ce dialogue
        # pendant le scan/rescan. Jeton de fraîcheur (StaleGuard) : un rescan
        # cliqué avant la fin d'un scan précédent invalide ce dernier.
        prev_guard = getattr(self, "_scan_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._scan_guard = guard

        row_loading = Adw.ActionRow(title=t("widgets/partition_picker_row.py:97:39"))
        self.listbox.append(row_loading)

        def _on_done(devices, _g=guard):
            if _g.stale:
                return
            self._populate_from_devices(devices)

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            global_log(tf("widgets/partition_picker_row.py:log:130:23", type(exc).__name__, exc))
            self._populate_from_devices([])

        _list_block_devices_async(on_done=_on_done, on_error=_on_error)

    def _populate_from_devices(self, devices):
        child = self.listbox.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self.listbox.remove(child)
            child = nxt

        if not devices:
            row = Adw.ActionRow(title=t("widgets/partition_picker_row.py:97:39"))
            self.listbox.append(row)
            return

        for dev in devices:
            nom = dev.get("label") or ""   # nom de la partition (système de fichiers ou GPT)
            subtitle_parts = ([dev["path"]] if nom else []) + [_human_size(dev["size_bytes"])]
            if dev.get("model"):
                subtitle_parts.append(dev["model"])
            if dev.get("removable"):
                subtitle_parts.append(t("widgets/partition_picker_row.py:removable"))
            if dev.get("mounted"):
                subtitle_parts.append(t("widgets/partition_picker_row.py:v:151:38"))
                if dev.get("mountpoint"):
                    subtitle_parts.append(dev["mountpoint"])
            esc = GLib.markup_escape_text   # titre/sous-titre Adw : balisage Pango (un « & » dans un nom casserait la ligne)
            row = Adw.ActionRow(title=esc(nom or dev["path"]), subtitle=esc(" · ".join(subtitle_parts)))
            row.set_activatable(True)
            icon = Gtk.Image.new_from_icon_name(
                "drive-removable-media-symbolic" if dev.get("is_partition") else "drive-harddisk-symbolic"
            )
            row.add_prefix(icon)
            row.connect("activated", self._on_row_activated, dev["path"])
            self.listbox.append(row)

    def _on_row_activated(self, row, device_path):
        # Retour visuel immédiat (vert, cohérent avec .status-dot-on / succès
        # ailleurs dans le thème) avant fermeture, pour confirmer la sélection.
        row.add_css_class("device-row-picked")
        self.on_selected(device_path)
        GLib.timeout_add(150, self.close)


class DiskMountDialog(_DiskScanDialog):
    """Monteur de disques (barre système) : même liste que le sélecteur de partition (noms, tailles, points de montage) ;
    un clic sur une partition la monte, ou la démonte si elle l'est déjà."""

    def __init__(self, parent_window, show_toast, stack_route=True):
        self._show_toast, self._devs = show_toast, {}
        super().__init__(parent_window, on_selected=lambda p: None, stack_route=stack_route)
        self.set_title(t("widgets/partition_picker_row.py:mount:title"))

    def _populate_from_devices(self, devices):
        self._devs = {d["path"]: d for d in devices}
        super()._populate_from_devices(devices)

    def _on_row_activated(self, row, device_path):
        dev = self._devs.get(device_path)
        if not dev:
            return
        if not dev.get("is_partition") and any(d.get("is_partition") and d["path"].startswith(device_path) for d in self._devs.values()):
            return self._show_toast(t("widgets/partition_picker_row.py:mount:disk"))   # disque partitionné : on monte ses partitions
        row.set_sensitive(False)
        nom = dev.get("label") or device_path
        from ..block_devices import toggle_mount
        from ..async_utils import run_async
        def _fin(res, _n=nom, _m=dev.get("mounted")):
            ok, info = res
            self._show_toast(tf("widgets/partition_picker_row.py:mount:ok", _n, info) if ok and not _m
                             else tf("widgets/partition_picker_row.py:mount:umok", _n) if ok
                             else tf("widgets/partition_picker_row.py:mount:err", _n, info))
            self._populate()
        run_async(lambda: toggle_mount(dev), on_done=_fin, on_error=lambda e: (self._show_toast(tf("widgets/partition_picker_row.py:mount:err", nom, e)), self._populate()))
