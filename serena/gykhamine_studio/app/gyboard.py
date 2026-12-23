"""gyboard — export, ouverture et sauvegarde .gyboard.

Extrait de `app.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
import threading
from pathlib import Path
from ..i18n import t, tf
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gio
from ..ui_icons import set_icon_label
from ..config import set_margins, global_log, enable_window_controls, start_in_work_dir
from ..database import save_config, add_recent_project
from .. import gyboard


class GyboardMixin:
    """Méthodes de GykhamineStudioApp : export, ouverture et sauvegarde .gyboard."""

    # ── DISTRIBUTION .gyboard (livrable auto-contenu, façon .pbix) ────
    def _export_project_as_gyboard(self, *_):
        """Étape 1 : demander si le livrable doit être chiffré (AES-256, via
        gyboard.pack_project) ou distribué en clair, avant de choisir le
        chemin de destination. Sans ce choix, pack_project() était toujours
        appelé sans mot de passe : impossible de produire un livrable chiffré
        depuis l'interface, alors que le moteur (gyboard.py) le supporte déjà."""
        if not self.project_root:
            self._show_toast(t("app/gyboard.py:27:30")); return

        dlg = Gtk.Dialog(title=t("app.py:1426:32"), transient_for=self.win)
        dlg.set_default_size(420, 200)
        enable_window_controls(dlg, "Exporter en .gyboard")
        box = dlg.get_content_area(); box.set_spacing(10); set_margins(box, 14)

        row_sw = Gtk.Box(spacing=8)
        sw_encrypt = Gtk.Switch(); sw_encrypt.set_valign(Gtk.Align.CENTER)
        row_sw.append(sw_encrypt)
        row_sw.append(Gtk.Label(label=t("app.py:1434:39"), xalign=0))
        box.append(row_sw)

        row_pass = Gtk.Box(spacing=8)
        row_pass.append(Gtk.Label(label=t("app.py:1438:41")))
        pass_entry = Gtk.PasswordEntry()
        pass_entry.set_hexpand(True)
        pass_entry.set_show_peek_icon(True)
        pass_entry.set_sensitive(False)
        row_pass.append(pass_entry)
        box.append(row_pass)

        lbl_hint = Gtk.Label(
            label=t("app/gyboard.py:50:18"),
            xalign=0, wrap=True)
        lbl_hint.add_css_class("dim-label")
        box.append(lbl_hint)

        sw_encrypt.connect("state-set", lambda s, state: (pass_entry.set_sensitive(state), False)[1])

        btn_cancel = dlg.add_button(t("app/gyboard.py:g:57:36"), Gtk.ResponseType.CANCEL)
        set_icon_label(btn_cancel, "✕", t("app/gyboard.py:g:58:42"), xalign=0.5)
        btn_continue = dlg.add_button(t("ui3.015"), Gtk.ResponseType.OK)
        set_icon_label(btn_continue, "▷", "Continuer…", xalign=0.5)
        btn_continue.add_css_class("suggested-action")

        def _on_resp(d, resp):
            if resp != Gtk.ResponseType.OK:
                self._fin(d); return
            encrypt = sw_encrypt.get_active()
            pwd = pass_entry.get_text()
            if encrypt and not pwd:
                self._show_toast(t("app/gyboard.py:72:34"))
                return  # laisser le dialog ouvert
            self._fin(d)
            self._pending_gyboard_export_password = pwd if encrypt else ""
            file_dialog = Gtk.FileDialog(title=t("app.py:1471:48"), initial_name=f"{self.project_root.name}{gyboard.GYBOARD_EXT}")
            start_in_work_dir(file_dialog, "gyboard")   # export .gyboard : <dossier de travail>/gyboard
            file_dialog.save(self.win, None, lambda *a: (self._on_gyboard_export_path_chosen(*a), self._fin()))

        dlg.connect("response", _on_resp)
        dlg.present()

    def _on_gyboard_export_path_chosen(self, dialog, result):
        pwd = getattr(self, "_pending_gyboard_export_password", "")
        try:
            file = dialog.save_finish(result)
            if not file: return
            dest = Path(file.get_path())
            if dest.suffix != gyboard.GYBOARD_EXT:
                dest = dest.with_suffix(gyboard.GYBOARD_EXT)
            self._show_toast(t("app/gyboard.py:90:30"))
            def _thread():
                try:
                    gyboard.pack_project(self.project_root, dest, password=pwd)
                    label = t("app.py:1489:29") if pwd else "en clair"
                    GLib.idle_add(self._show_toast, tf("app/gyboard.py:r:92:52", label, dest.name))
                except Exception as e:
                    GLib.idle_add(self._show_toast, tf("app/gyboard.py:r:94:52", e))
                    global_log(tf("app/gyboard.py:log:95:31", type(e).__name__, e))
            threading.Thread(target=_thread, daemon=True).start()
        except Exception as e:
            global_log(tf("app/gyboard.py:log:98:23", type(e).__name__, e))

    def _open_gyboard_dialog(self, *_):
        file_dialog = Gtk.FileDialog(title=t("app.py:1625:44"))
        gyboard_filter = Gtk.FileFilter(); gyboard_filter.set_name(t("app.py:keys:filter_gyboard")); gyboard_filter.add_pattern(f"*{gyboard.GYBOARD_EXT}")
        filter_list = Gio.ListStore.new(Gtk.FileFilter); filter_list.append(gyboard_filter)
        file_dialog.set_filters(filter_list)
        file_dialog.open(self.win, None, lambda *a: (self._on_gyboard_file_selected(*a), self._fin()))

    def _on_gyboard_file_selected(self, dialog, result):
        try:
            file = dialog.open_finish(result)
            if not file: return
            gyboard_path = Path(file.get_path())
        except Exception as e:
            global_log(tf("app/gyboard.py:log:113:23", type(e).__name__, e)); return
        self._open_gyboard_file(gyboard_path)

    def _open_gyboard_file(self, gyboard_path: Path, silent: bool = False):
        """Décompresse et ouvre un .gyboard en mémoire. Partagé entre le sélecteur
        de fichier (_on_gyboard_file_selected) et la réouverture automatique au
        démarrage (_load_startup_project) : dans les deux cas on mémorise le
        fichier .gyboard SOURCE (last_gyboard_path), jamais le dossier temporaire
        d'extraction, pour pouvoir le retrouver et le redécompresser à chaque lancement.

        Si le livrable est chiffré, le mot de passe est demandé ici (jamais
        stocké — voir gyboard.py). Au démarrage silencieux (silent=True), on ne
        peut pas bloquer avec une popup : on abandonne la réouverture auto et on
        laisse l'utilisateur le rouvrir lui-même depuis « Récents »."""
        if gyboard.is_encrypted(gyboard_path):
            if silent:
                global_log(tf("app/gyboard.py:log:129:27", gyboard_path.name))
                return
            self._prompt_gyboard_password(gyboard_path)
            return
        self._unpack_and_open_gyboard(gyboard_path, password="", silent=silent)

    def _prompt_gyboard_password(self, gyboard_path: Path):
        dlg = Gtk.Dialog(title=t("app.py:1660:32"), transient_for=self.win)
        dlg.set_default_size(380, 140)
        enable_window_controls(dlg, t("app/gyboard.py:r:138:36"))
        box = dlg.get_content_area(); box.set_spacing(10); set_margins(box, 14)
        box.append(Gtk.Label(label=tf("app.py:1670:37", gyboard_path.name), xalign=0))
        row = Gtk.Box(spacing=8)
        row.append(Gtk.Label(label=t("app.py:1666:36")))
        pass_entry = Gtk.PasswordEntry()
        pass_entry.set_hexpand(True)
        pass_entry.set_show_peek_icon(True)
        pass_entry.set_activates_default(True)
        row.append(pass_entry)
        box.append(row)
        set_icon_label(dlg.add_button(t("app/gyboard.py:g:149:38"), Gtk.ResponseType.CANCEL), "✕", t("app/gyboard.py:g:149:82"), xalign=0.5)
        btn_ok = dlg.add_button(t("app/gyboard.py:g:150:32"), Gtk.ResponseType.OK)
        set_icon_label(btn_ok, "📂", t("app/gyboard.py:g:151:39"), xalign=0.5)
        btn_ok.add_css_class("suggested-action")
        dlg.set_default_response(Gtk.ResponseType.OK)

        def _on_resp(d, resp):
            if resp != Gtk.ResponseType.OK:
                self._fin(d); return
            pwd = pass_entry.get_text()
            if not pwd:
                self._show_toast(t("app/gyboard.py:163:34")); return
            self._fin(d)
            self._unpack_and_open_gyboard(gyboard_path, password=pwd, silent=False)

        dlg.connect("response", _on_resp)
        dlg.present()

    def _unpack_and_open_gyboard(self, gyboard_path: Path, password: str, silent: bool):
        if not silent:
            self._show_toast(tf("app/gyboard.py:172:31", gyboard_path.name))
        def _thread():
            try:
                workdir = gyboard.unpack_to_memory(gyboard_path, password)
                def _apply():
                    # N'importe quel .gyboard peut être ouvert (pas seulement Django) —
                    # _load_project détecte et active le mode Django si applicable.
                    # Nettoie l'ancien dossier de travail si un autre .gyboard était déjà ouvert
                    if self._gyboard_workdir and self._gyboard_workdir != workdir:
                        gyboard.cleanup_workdir(self._gyboard_workdir)
                    self._gyboard_source_path = gyboard_path
                    self._gyboard_workdir = workdir
                    self._gyboard_password = password  # réutilisé par repack_from_memory (save/autosave) pour que le livrable reste chiffré s'il l'était
                    self._load_project(workdir, is_gyboard_workdir=True)
                    self.config["last_gyboard_path"] = str(gyboard_path)
                    from .. import etat_session
                    etat_session.noter_projet(gyboard_path, workdir)
                    self._reprendre_fichier(gyboard_path, workdir)
                    # C'est le fichier .gyboard SOURCE (pas le dossier temporaire) qui
                    # doit apparaître dans "Récents" et servir de filet de sécurité au
                    # prochain démarrage — voir _open_recent_entry.
                    add_recent_project(str(gyboard_path), self.config)
                    save_config(self.config)
                    self._show_toast(tf("app/gyboard.py:192:39", gyboard_path.name))
                GLib.idle_add(_apply)
            except Exception as e:
                GLib.idle_add(self._show_toast, tf("app/gyboard.py:r:192:48", e))
                global_log(tf("app/gyboard.py:log:193:27", type(e).__name__, e))
        threading.Thread(target=_thread, daemon=True).start()

    def _autosave_gyboard_tick(self):
        """Appelé toutes les 60s par GLib : recompresse silencieusement le .gyboard
        ouvert (si un projet .gyboard est chargé et qu'aucune sauvegarde n'est déjà
        en cours). Retourne toujours True pour que le timer continue."""
        if self._gyboard_source_path and self.project_root == self._gyboard_workdir and not self._gyboard_autosave_busy:
            self._save_to_gyboard(is_autosave=True)
        return True

    def _save_to_gyboard(self, *_, is_autosave=False):
        if not self._gyboard_source_path or not self.project_root or self.project_root != self._gyboard_workdir:
            if not is_autosave:
                self._show_toast(t("app/gyboard.py:210:34"))
            return
        # Recompresser ne fait que zipper ce qui est RÉELLEMENT sur le disque du
        # dossier de travail : si le fichier actuellement ouvert dans l'éditeur a
        # des modifications non écrites (pas de Ctrl+S), elles seraient absentes
        # du .gyboard sans ça — d'où l'impression que "la sauvegarde n'a aucun
        # effet" en rouvrant le fichier plus tard.
        self.editor_view._save_current_editor_state()
        if self.editor_view._modified:
            self.editor_view._save_file()
        if not is_autosave:
            self._show_toast(t("app/gyboard.py:221:30"))
        self._gyboard_autosave_busy = True
        def _thread():
            try:
                gyboard.repack_from_memory(self.project_root, self._gyboard_source_path,
                                            password=getattr(self, "_gyboard_password", ""))
                if is_autosave:
                    GLib.idle_add(lambda: global_log(tf("app/gyboard.py:log:225:53", self._gyboard_source_path.name)))
                else:
                    GLib.idle_add(self._show_toast, tf("app/gyboard.py:r:227:52", self._gyboard_source_path.name))
            except Exception as e:
                GLib.idle_add(self._show_toast, tf("app/gyboard.py:r:229:48", e))
                global_log(tf("app/gyboard.py:log:230:27", type(e).__name__, e))
            finally:
                self._gyboard_autosave_busy = False
        threading.Thread(target=_thread, daemon=True).start()
