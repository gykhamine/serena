"""db_archives — capsule, compression.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...i18n import t, tf
import sys, zipfile
from pathlib import Path
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
from ...config import global_log, set_margins, enable_window_controls, work_subdir
from ..responsive import buttons_as_list
from ...database import save_config
from ..terms_of_use_dialog import TermsOfUseDialog


class DbArchivesMixin:
    """Méthodes de ControlPanel : capsule, compression."""

    def _on_gy_path_changed(self, key: str, entry):
        self.gy_paths[key] = entry.get_text().strip()
        cfg = self.get_config()
        cfg["gy_capsule_path_1" if key == "sudo" else "gy_capsule_path_2"] = self.gy_paths[key]
        save_config(cfg)

    def _run_gy(self, rel_path: str, sudo=False):
        root = self.get_project_root()
        if not root: return
        gy_path = root / rel_path
        if not gy_path.exists(): return self.terminal._log(f"❌ Not found: {gy_path}")
        self._run_cmd(["sudo", sys.executable, str(gy_path)] if sudo else [sys.executable, str(gy_path)], cwd=str(gy_path.parent), name=f"gy_{rel_path}")

    def _open_gy_in_editor(self, key: str):
        root = self.get_project_root()
        if not root: return self.show_toast(t("widgets/control_panel/db_archives.py:215:45"))
        gy_path = root / self.gy_paths[key]
        if not gy_path.exists(): return self.show_toast(tf("widgets/control_panel/db_archives.py:218:58", gy_path))
        if self.on_open_in_editor:
            self.on_open_in_editor(gy_path)
        else:
            self.show_toast(t("widgets/control_panel/db_archives.py:221:29"))

    def _on_capsule_autorun_toggled(self, switch, state):
        cfg = self.get_config()
        cfg["gy_capsule_autorun"] = state
        save_config(cfg)
        return False

    def _open_terms_of_use(self, *_):
        """Ouvre le dialogue CGU (guide « détecter/générer/revendre » inclus
        en fin de texte), disponible en français/anglais/lingala/chinois
        (widgets/terms_of_use_dialog.py, contenu dans legal/terms_of_use.json)."""
        TermsOfUseDialog(self.get_root()).present()

    def _compress_project(self, *_):
        root = self.get_project_root()
        if not root: return self.terminal._log("❌ No project open")
        dialog = Gtk.Dialog(title=t("widgets/control_panel.py:6345:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_resizable(False)
        self._arm_dialog(dialog)
        dialog.set_default_size(-1, -1)
        enable_window_controls(dialog, "Save ZIP archive")
        content = dialog.get_content_area(); set_margins(content, 12); content.set_spacing(8)
        box_path = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        entry_path = Gtk.Entry(); entry_path.set_hexpand(True); entry_path.set_text(str(root.parent / f"{root.name}.zip"))
        btn_browse = Gtk.Button(icon_name="folder-open-symbolic"); box_path.append(entry_path); box_path.append(btn_browse)
        btn_browse.set_tooltip_text(t("widgets/control_panel.py:6350:39"))
        content.append(Gtk.Label(label=t("widgets/control_panel.py:6351:40"), xalign=0)); content.append(box_path)
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_save = Gtk.Button(icon_name="document-save-symbolic", tooltip_text=t("widgets/control_panel.py:6353:78")); btn_save.add_css_class("suggested-action")
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:6353:39"))
        btn_box.append(btn_cancel); btn_box.append(btn_save); content.append(btn_box)
        def on_browse(*_): Gtk.FileDialog(title=t("widgets/control_panel.py:6355:49")).select_folder(self.get_root(), None, lambda d, r: self._on_folder_selected(d, r, entry_path))
        def on_save(*_):
            zip_path = entry_path.get_text().strip()
            if not zip_path: return
            if not zip_path.endswith('.zip'): zip_path += '.zip'
            try:
                self.terminal._log(f"🗜 Compressing to {zip_path}...")
                with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    for file_path in root.rglob('*'):
                        if file_path.is_file() and not any(x in str(file_path) for x in ["__pycache__", ".git", "venv", "node_modules"]):
                            zipf.write(file_path, file_path.relative_to(root.parent))
                self.terminal._log(f"✅ Project compressed: {zip_path}"); self.show_toast(t("widgets/control_panel/db_archives.py:262:90")); dialog.destroy()
            except Exception as e: self.terminal._log(f"❌ Error: {e}"); self.show_toast(t("widgets/control_panel/db_archives.py:263:89"))
        btn_browse.connect("clicked", on_browse); btn_save.connect("clicked", on_save); btn_cancel.connect("clicked", lambda *_: dialog.destroy())
        buttons_as_list(content); dialog.present()

    def _on_folder_selected(self, dialog, result, entry):
        try:
            folder = dialog.select_folder_finish(result)
            if folder: entry.set_text(str(Path(folder.get_path()) / f"{self.get_project_root().name}.zip"))
        except Exception as e:
            global_log(tf("widgets/control_panel/db_archives.py:log:93:23", type(e).__name__, e))

    def _decompress_archive(self, *_):
        Gtk.FileDialog(title=t("widgets/control_panel.py:6377:30")).open(self.get_root(), None, self._retracting(self._on_decompress_selected))

    def _on_decompress_selected(self, dialog, result):
        try:
            file = dialog.open_finish(result)
            if not file: return
            archive_path, root = Path(file.get_path()), self.get_project_root()
            extract_to = root.parent if root else work_subdir("archives")
            self.terminal._log(f"📂 Decompressing {archive_path.name} to {extract_to}...")
            with zipfile.ZipFile(archive_path, 'r') as zipf: zipf.extractall(path=extract_to)
            self.terminal._log("✅ Decompression finished."); self.show_toast(t("widgets/control_panel/db_archives.py:285:78"))
        except Exception as e: self.terminal._log(f"❌ Error: {e}"); self.show_toast(t("widgets/control_panel/db_archives.py:286:85"))
