"""Éditeur graphique du dossier de travail et de la partition de montage du .env de démarrage (GSC_WORK_DIR, GSC_VOLUME_MOUNTS).

Le .env lu au démarrage (config.ENV_PATH) vit dans le logiciel, donc sur /run/initramfs/live en système live, souvent en lecture
seule. Enregistrer : (1) la partition qui porte le fichier est remontée en lecture-écriture (déjà inscriptible : on passe ; ISO/squashfs :
refus clair), (2) le fichier est écrit, (3) elle reste en lecture-écriture. Au lancement suivant, mount_env_volumes monte la partition
(déjà montée : on passe) et le dossier de travail est retrouvé. Dossier vide = ligne désactivée ; partition vide = aucun montage.
"""
from __future__ import annotations
import os
from ..i18n import t, tf

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Pango, Gio

from .. import config as C
from ..async_utils import run_async
from ..config import set_margins, enable_window_controls, _close_hidden_window
from .partition_picker_row import _DiskScanDialog


class EnvMountDialog(Gtk.Window):
    """Deux champs (dossier de travail, partition) + Enregistrer ; tout est écrit dans le .env lu au démarrage."""

    def __init__(self, parent, toast_cb=None):
        super().__init__()
        self.set_default_size(560, 380)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/env_mount_dialog.py:title"))
        self._toast = toast_cb or (lambda _m: None)
        self._wd, self._vols = C.env_startup_read()
        self._wd_row = Adw.EntryRow(title=t("widgets/env_mount_dialog.py:work_dir"), text=self._wd)
        self._wd_row.set_tooltip_text(t("widgets/env_mount_dialog.py:work_dir_tip"))
        browse = Gtk.Button(icon_name="folder-open-symbolic", valign=Gtk.Align.CENTER, css_classes=["flat"], tooltip_text=t("widgets/env_mount_dialog.py:browse"))
        browse.connect("clicked", self._browse)
        self._wd_row.add_suffix(browse)
        self._dev_row = Adw.EntryRow(title=t("widgets/env_mount_dialog.py:partition"), text=C.env_volume_id(self._vols))
        self._dev_row.set_tooltip_text(t("widgets/env_mount_dialog.py:partition_tip"))
        scan = Gtk.Button(icon_name="drive-harddisk-symbolic", valign=Gtk.Align.CENTER, css_classes=["flat"], tooltip_text=t("widgets/env_mount_dialog.py:scan"))
        scan.connect("clicked", lambda *_: _DiskScanDialog(self, on_selected=self._picked, stack_route=False).present(self))
        self._dev_row.add_suffix(scan)
        group = Adw.PreferencesGroup(description=t("widgets/env_mount_dialog.py:desc"))
        group.add(self._wd_row)
        group.add(self._dev_row)
        info = Gtk.Label(label=tf("widgets/env_mount_dialog.py:path", str(C.ENV_PATH)), xalign=0, wrap=True, selectable=True, wrap_mode=Pango.WrapMode.WORD_CHAR, css_classes=["dim-label"])
        self._status = Gtk.Label(xalign=0, wrap=True)
        self._save = Gtk.Button(label=t("widgets/env_mount_dialog.py:save"), css_classes=["suggested-action"], halign=Gtk.Align.END, tooltip_text=t("widgets/env_mount_dialog.py:save_tip"))
        self._save.connect("clicked", self._on_save)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        for w in (group, info, self._status, self._save):
            root.append(w)
        set_margins(root, 16)
        self.set_child(root)

    def _browse(self, *_):
        dev = self._dev_row.get_text().strip()   # findmnt : jamais sur le thread GTK ; partition vide ou pas montée : "" (sélecteur simple)
        run_async(lambda: C._mounted_path(dev) if dev else "", on_done=self._open_chooser, on_error=lambda _e: self._open_chooser(""))

    def _open_chooser(self, reel):
        dlg = Gtk.FileDialog(title=t("widgets/env_mount_dialog.py:work_dir"))
        cur = self._wd_row.get_text().strip()
        start = cur if os.path.isabs(cur) else os.path.join(reel, cur) if reel else ""
        start = start if start and os.path.isdir(start) else reel
        if start:
            dlg.set_initial_folder(Gio.File.new_for_path(start))
        dlg.select_folder(self, None, lambda d, r: self._folder_picked(d, r, reel))

    def _folder_picked(self, dlg, res, reel):
        try:
            folder = dlg.select_folder_finish(res)
        except Exception:   # fenêtre fermée sans choix : rien à faire
            return
        path = folder.get_path() if folder else ""
        roots = (r.rstrip("/") for r in (reel, C.GY_VOLUME_MOUNT_POINT) if r and r.rstrip("/")) if self._dev_row.get_text().strip() else ()   # relatif seulement avec une partition : sans elle rebaser_work_dir n'y toucherait pas
        for root in roots:   # sur la partition : chemin relatif, stable d'un démarrage à l'autre (rebaser_work_dir)
            if path.startswith(root + "/"):
                path = path[len(root) + 1:]
                break
        if path:
            self._wd_row.set_text(path)

    def _picked(self, dev):
        self._dev_row.set_text(C.device_ident(dev))

    def has_unsaved_changes(self):  # opt-in lu par config._ask_unsaved avant fermeture
        return (self._wd_row.get_text().strip(), self._dev_row.get_text().strip()) != (self._wd.strip(), C.env_volume_id(self._vols))

    def _on_save(self, *_):
        wd, dev = self._wd_row.get_text().strip(), self._dev_row.get_text().strip()
        self._save.set_sensitive(False)
        self._status.set_text(t("widgets/env_mount_dialog.py:working"))   # remontage + écriture : peut attendre sudo/pkexec, jamais sur le thread GTK
        run_async(lambda: C.env_startup_save(wd, dev, self._vols), on_done=self._done, on_error=lambda e: self._done((False, ("widgets/env_mount_dialog.py:write_error", str(e)))))

    def _done(self, res):
        ok, info = res
        self._save.set_sensitive(True)
        msg = tf(info[0], info[1]) if info else ""
        self._status.set_text(msg)
        if not ok:
            return self._toast(msg or t("widgets/env_mount_dialog.py:write_error"))
        self._wd, self._vols = C.env_startup_read()
        self._toast(t("widgets/env_mount_dialog.py:saved") + (" — " + msg if msg else ""))
        _close_hidden_window(self, force=True)
