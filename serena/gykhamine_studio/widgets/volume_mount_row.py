"""Ligne de préférence pour monter un volume/partition vers le chemin de
montage FIXE GY_VOLUME_MOUNT_POINT (gravé en dur dans config.py) — utile
quand le dossier de travail doit vivre sur une partition externe qui n'est
pas encore montée au moment de la configuration (ex: clé/disque "GY").

Réservé aux Paramètres (i18n déjà actif à ce stade) : réutilise le même
scanner de disques que PartitionPickerRow (_DiskScanDialog). Pour l'écran de
premier lancement (avant que le dossier de travail — et donc i18n — n'existe
encore), voir la variante tout-en-anglais intégrée directement dans
startup_paths_dialog.py.
"""
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw
from ..i18n import t, tf
from ..config import global_log, GY_VOLUME_MOUNT_POINT, mount_volume_at_async
from .partition_picker_row import _DiskScanDialog


class VolumeMountRow(Adw.ActionRow):
    """`on_mounted(mount_point)` est appelé après un montage réussi — permet
    par exemple de préremplir le champ dossier de travail avec ce chemin.
    `show_toast(msg)` est optionnel, pour un retour visuel immédiat."""

    def __init__(self, on_mounted=None, show_toast=None, title=None, subtitle=None, stack_route=True):
        super().__init__(
            title=title or t("widgets/volume_mount_row.py:1:1"),
            subtitle=subtitle or tf("widgets/volume_mount_row.py:1:2", GY_VOLUME_MOUNT_POINT),
        )
        self._stack_route = stack_route  # False hors interface principale (voir _DiskScanDialog)
        self.on_mounted = on_mounted
        self.show_toast = show_toast

        btn = Gtk.Button(icon_name="list-add-symbolic")
        btn.set_tooltip_text(t("widgets/volume_mount_row.py:1:3"))
        btn.set_valign(Gtk.Align.CENTER)
        btn.connect("clicked", self._on_choose)
        self.add_suffix(btn)

    def _on_choose(self, btn):
        dlg = _DiskScanDialog(self.get_root(), on_selected=self._on_device_selected, stack_route=self._stack_route)
        dlg.present(self.get_root())

    def _on_device_selected(self, device_path):
        # mount_volume_at() enchaîne des subprocess.run (dont potentiellement
        # `udisksctl mount`, droits utilisateur) pouvant rester bloqués en attente d'un mot
        # de passe ou d'un périphérique lent : on passe par la variante
        # asynchrone (config.mount_volume_at_async, async_utils.run_async)
        # pour ne jamais geler l'interface pendant le montage.
        def _on_done(ok, msg):
            global_log(("✅ " if ok else "❌ ") + msg)
            if self.show_toast:
                self.show_toast(msg)
            if ok and self.on_mounted:
                self.on_mounted(GY_VOLUME_MOUNT_POINT)

        mount_volume_at_async(device_path, on_done=_on_done)
