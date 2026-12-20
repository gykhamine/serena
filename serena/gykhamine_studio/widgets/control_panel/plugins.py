"""plugins — installation, liste et suppression des plugins.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...i18n import t
from ...i18n import t, tf
import threading, shutil, time, traceback
from pathlib import Path
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from ...config import set_margins, enable_window_controls
from ..responsive import buttons_as_list
from ..plugin_loader import get_plugins_dir, list_plugin_files, load_plugin
from ..plugin_install import install_from_github, noter as plugin_install_noter, install_sources, plugin_id, remove_plugin
from ... import remote_fetch
from ...extensions import annoncer_fenetre


class PluginsMixin:
    """Méthodes de ControlPanel : installation, liste et suppression des plugins."""

    # ── Système de plugins ──────────────────────────────────────────────
    # Un plugin est un fichier .py du dossier plugins/, suivant le même
    # contrat que les dialogues intégrés ci-dessus (Wireshark, NMap, Polkit…) :
    # une classe Gtk.Window(parent=None, log_callback=None, on_open_in_editor=None).
    # N'importe lequel de ces fichiers widgets/*_dialog.py peut donc être
    # copié tel quel dans plugins/ pour devenir un plugin fonctionnel.
    #
    # Un plugin étant un SIMPLE FICHIER, l'installation peut en prendre :
    #   - un seul, ou plusieurs à la fois, choisis à la main ;
    #   - tous ceux trouvés dans un dossier (récursivement) ;
    #   - un fichier .py ou une archive ZIP distants, via wget (ou repli
    #     pur Python) ou via Tor (torpy) — exactement les mêmes mécanismes
    #     que le bouton « Cloner un projet » (voir remote_fetch.py).
    def _install_plugin(self, *_):
        """Point d'entrée : propose les 3 sources possibles."""
        dlg = Gtk.Dialog(title=t("widgets/control_panel.py:5899:19"), transient_for=self.get_root())
        self._arm_dialog(dlg)
        dlg.set_resizable(False)
        dlg.set_default_size(-1, -1)
        enable_window_controls(dlg, t("widgets/control_panel/plugins.py:v:40:36"))
        box = dlg.get_content_area(); box.set_spacing(10); set_margins(box, 14)
        box.append(Gtk.Label(
            label=t("widgets/control_panel/plugins.py:40:19"),
            xalign=0, wrap=True))

        btn_files = Gtk.Button( icon_name="text-x-generic-symbolic")
        btn_files.set_tooltip_text(t("widgets/control_panel/plugins.py:44:36"))
        btn_folder = Gtk.Button( icon_name="folder-symbolic")
        btn_folder.set_tooltip_text(t("widgets/control_panel/plugins.py:46:37"))
        btn_url = Gtk.Button( icon_name="network-wireless-symbolic")
        btn_url.set_tooltip_text(t("widgets/control_panel/plugins.py:48:34"))
        btn_github = Gtk.Button(icon_name="folder-download-symbolic")   # dépôt GitHub : même dialogue que l'adresse distante, type déjà choisi
        btn_github.set_tooltip_text(t("widgets/control_panel/plugins.py:btn_github"))
        for b in (btn_files, btn_folder, btn_url, btn_github):
            b.set_hexpand(True)
            box.append(b)

        def _go_files(*_):
            dlg.close(); self._install_plugin_pick_files()

        def _go_folder(*_):
            dlg.close(); self._install_plugin_pick_folder()

        def _go_url(*_):
            dlg.close(); self._install_plugin_from_url_dialog()

        btn_files.connect("clicked", _go_files)
        btn_folder.connect("clicked", _go_folder)
        btn_url.connect("clicked", _go_url)
        btn_github.connect("clicked", lambda *_: (dlg.close(), self._install_plugin_from_url_dialog("github")))

        btn_close = Gtk.Button(icon_name="window-close-symbolic")
        btn_close.set_tooltip_text(t("widgets/control_panel/plugins.py:67:36"))
        btn_close.connect("clicked", lambda *_: dlg.close())
        box.append(btn_close)
        buttons_as_list(box)
        dlg.present()

    def _install_plugin_pick_files(self):
        """Sélection d'un ou plusieurs fichiers .py locaux."""
        fc = Gtk.FileChooserDialog(
            title=t("widgets/control_panel/plugins.py:76:19"),
            transient_for=self.get_root(),
            action=Gtk.FileChooserAction.OPEN,
        )
        fc.set_select_multiple(True)
        fc.add_button(t("widgets/control_panel/plugins.py:g:84:22"), Gtk.ResponseType.CANCEL)
        fc.add_button(t("widgets/control_panel/plugins.py:v:85:22"), Gtk.ResponseType.ACCEPT)
        py_filter = Gtk.FileFilter(); py_filter.set_name(t("widgets/control_panel/plugins.py:filter_plugin")); py_filter.add_pattern("*.py"); py_filter.add_pattern("*.zip")
        fc.add_filter(py_filter)

        def _on_response(dlg, response):
            if response == Gtk.ResponseType.ACCEPT:
                model = fc.get_files()
                paths = []
                for i in range(model.get_n_items()):
                    gfile = model.get_item(i)
                    if gfile and gfile.get_path():
                        paths.append(Path(gfile.get_path()))
                if paths:
                    self._install_plugin_sources(paths)
            dlg.destroy()

        fc.connect("response", _on_response)
        fc.present()

    def _install_plugin_pick_folder(self):
        """Sélection d'un dossier local : tous les .py qu'il contient
        (récursivement) sont installés — plusieurs plugins d'un coup."""
        fc = Gtk.FileChooserDialog(
            title=t("widgets/control_panel/plugins.py:105:19"),
            transient_for=self.get_root(),
            action=Gtk.FileChooserAction.SELECT_FOLDER,
        )
        fc.add_button(t("widgets/control_panel/plugins.py:g:112:22"), Gtk.ResponseType.CANCEL)
        fc.add_button(t("widgets/control_panel/plugins.py:v:113:22"), Gtk.ResponseType.ACCEPT)

        def _on_response(dlg, response):
            if response == Gtk.ResponseType.ACCEPT:
                gfile = fc.get_file()
                if gfile and gfile.get_path():
                    self._install_plugin_sources([Path(gfile.get_path())])
            dlg.destroy()

        fc.connect("response", _on_response)
        fc.present()

    def _install_plugin_from_url_dialog(self, preset="py"):
        """Installation à distance : fichier .py isolé (raw GitHub…) ou
        archive ZIP (peut contenir plusieurs plugins), le tout pouvant
        passer par Tor (torpy, sans dépendance système) si la source est
        un .onion ou si l'utilisateur le demande — mêmes mécanismes que
        le dialogue « Cloner un projet »."""
        dlg = Gtk.Dialog(title=t("widgets/control_panel/plugins.py:128:32"), transient_for=self.get_root())
        self._arm_dialog(dlg)
        dlg.set_resizable(False)
        dlg.set_default_size(-1, -1)
        enable_window_controls(dlg, t("widgets/control_panel/plugins.py:r:135:36"))
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 14)

        box.append(Gtk.Label(label=t("widgets/control_panel/plugins.py:134:36"), xalign=0))
        combo_type = Gtk.ComboBoxText()
        combo_type.append("py", t("widgets/control_panel/plugins.py:v:140:32"))
        combo_type.append("zip", t("ui3.051"))
        combo_type.append("github", t("widgets/control_panel/plugins.py:github_type"))   # dépôt GitHub : avec ou sans git
        combo_type.set_active_id(preset)
        box.append(combo_type)

        box.append(Gtk.Label(label=t("widgets/control_panel/plugins.py:141:36"), xalign=0))
        entry_url = Gtk.Entry(placeholder_text=t("widgets/control_panel/plugins.py:142:48"))
        entry_url.set_hexpand(True)
        box.append(entry_url)

        check_tor = Gtk.CheckButton(label=t("widgets/control_panel/plugins.py:146:43"))
        box.append(check_tor)
        lbl_hint = Gtk.Label(xalign=0, wrap=True)
        lbl_hint.add_css_class("dim-label")
        lbl_hint.set_text(
            t("widgets/control_panel/plugins.py:152:12")
        )
        box.append(lbl_hint)

        progress = Gtk.ProgressBar(); progress.set_visible(False)
        box.append(progress)
        status_lbl = Gtk.Label(label="", xalign=0); status_lbl.set_wrap(True)
        box.append(status_lbl)

        btn_row = Gtk.Box(spacing=8); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/control_panel/plugins.py:164:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_ok = Gtk.Button( css_classes=["suggested-action"], icon_name="object-select-symbolic")
        btn_ok.set_tooltip_text(t("widgets/control_panel/plugins.py:167:33"))
        btn_row.append(btn_cancel); btn_row.append(btn_ok)
        box.append(btn_row)

        _ph_defaut, _hint_defaut = entry_url.get_placeholder_text(), lbl_hint.get_text()

        def _sync_type(*_):   # le type « dépôt GitHub » change l'exemple d'adresse et l'aide
            gh = combo_type.get_active_id() == "github"
            entry_url.set_placeholder_text(t("widgets/control_panel/plugins.py:github_placeholder") if gh else _ph_defaut)
            lbl_hint.set_text(t("widgets/control_panel/plugins.py:github_hint") if gh else _hint_defaut)
        combo_type.connect("changed", _sync_type)
        _sync_type()

        def _sync_tor_from_url(*_):
            if remote_fetch.is_onion_url(entry_url.get_text().strip()):
                check_tor.set_active(True)
        entry_url.connect("changed", _sync_tor_from_url)

        def _pulse():
            if progress.get_visible():
                progress.pulse()
                return True
            return False

        def _do_install(*_):
            url     = entry_url.get_text().strip()
            kind    = combo_type.get_active_id()
            via_tor = check_tor.get_active()
            if not url:
                status_lbl.set_text(t("widgets/control_panel/plugins.py:187:37"))
                return
            btn_ok.set_sensitive(False); btn_cancel.set_sensitive(False)
            progress.set_visible(True)
            GLib.timeout_add(120, _pulse)

            plugins_dir = get_plugins_dir(self.get_config())

            def _on_success(installed_names):
                progress.set_visible(False)
                dlg.close()
                label = ", ".join(installed_names) if len(installed_names) <= 4 else tf("widgets/control_panel/plugins.py:r:200:85", len(installed_names))
                self.show_toast(tf("widgets/control_panel/plugins.py:200:34", label))
                self.terminal._log(tf("widgets/control_panel/plugins.py:r:202:35", url, ', '.join(installed_names)))
                self._refresh_plugins()

            def _on_error(msg):
                progress.set_visible(False)
                status_lbl.set_text(f"❌ {msg}")
                btn_ok.set_sensitive(True); btn_cancel.set_sensitive(True)

            def _thread():
                tmpd = plugins_dir / f".__download_{int(time.time() * 1000)}"
                try:
                    tmpd.mkdir(parents=True, exist_ok=True)
                    if kind == "github":   # dépôt : un plugin par dossier plugin.json, sinon règle habituelle (plugin_install.py)
                        installed = install_from_github(plugins_dir, url, via_tor=via_tor, ask_credentials=self.get_config().get("git_clone_ask_credentials", True))
                        if not installed:
                            GLib.idle_add(_on_error, t("widgets/control_panel/plugins.py:r:224:57"))
                            return
                        GLib.idle_add(_on_success, installed)
                        return
                    name = url.rstrip("/").split("/")[-1].split("?")[0] or "plugin"
                    if kind == "zip":
                        name += "" if name.lower().endswith(".zip") else ".zip"
                    elif not name.endswith(".py"):
                        name += ".py"
                    dest = tmpd / name
                    if via_tor:
                        remote_fetch.download_file_via_torpy(url, dest)
                    else:
                        remote_fetch.download_file_plain(url, dest)
                    installed = install_sources(plugins_dir, [dest])   # un dossier par plugin, activé au rafraîchissement
                    plugin_install_noter(plugins_dir, installed, "url", url)   # source mémorisée = l'adresse (mise à jour), pas le fichier temporaire
                    if not installed:
                        GLib.idle_add(_on_error, t("widgets/control_panel/plugins.py:r:224:57"))
                        return
                    GLib.idle_add(_on_success, installed)
                except Exception as e:
                    GLib.idle_add(_on_error, str(e))
                finally:
                    shutil.rmtree(tmpd, ignore_errors=True)

            threading.Thread(target=_thread, daemon=True).start()

        btn_ok.connect("clicked", _do_install)
        entry_url.connect("activate", _do_install)
        buttons_as_list(box)
        dlg.present()

    def _unique_plugin_dest(self, plugins_dir: Path, name: str) -> Path:
        """Chemin de destination libre dans plugins_dir pour `name`, en
        suffixant _2, _3… si un fichier du même nom existe déjà (jamais
        d'écrasement silencieux d'un plugin déjà installé)."""
        dest = plugins_dir / name
        if not dest.exists():
            return dest
        stem, suffix = Path(name).stem, Path(name).suffix
        n = 2
        while (plugins_dir / f"{stem}_{n}{suffix}").exists():
            n += 1
        return plugins_dir / f"{stem}_{n}{suffix}"

    def _install_plugin_sources(self, sources: list):
        """Installe une liste de sources locales — chacune étant soit un
        fichier .py, soit un dossier (tous les .py qu'il contient,
        récursivement, sont alors installés). Un seul point d'entrée pour
        fichier(s) unique(s), sélection multiple, et dossier."""
        plugins_dir = get_plugins_dir(self.get_config())
        try:   # un dossier par plugin : fichier seul -> dossier créé, dossier -> copié, zip -> décompressé (plugin_install.py)
            installed = install_sources(plugins_dir, sources)
        except Exception as e:
            self.show_toast(tf("widgets/control_panel/plugins.py:285:34", ", ".join(Path(s).name for s in sources), e))
            return
        if not installed:
            self.show_toast(t("widgets/control_panel/plugins.py:275:29"))
            return
        if installed:
            label = ", ".join(installed) if len(installed) <= 4 else tf("widgets/control_panel/plugins.py:r:288:69", len(installed))
            self.show_toast(tf("widgets/control_panel/plugins.py:288:30", label))
            self.terminal._log(tf("widgets/control_panel/plugins.py:r:290:31", plugins_dir, ', '.join(installed)))
            self._refresh_plugins()

    def _do_install_plugin(self, src: Path):
        """Point d'entrée conservé pour compatibilité (API plugin
        /control/install_plugin, anciens appelants) : `src` peut être UN
        fichier .py, ou UN dossier — dans ce dernier cas, tous les .py
        qu'il contient sont installés en une fois."""
        self._install_plugin_sources([src])

    def _rescan_plugins(self, *_):
        """Bouton 🔄 Rescanner : relit le dossier plugins/ depuis le disque
        pour détecter les fichiers .py ajoutés à la main (copiés directement
        dans le dossier par un gestionnaire de fichiers, scp, etc.), sans
        être passés par « Installer un plugin ». Donne un retour visible
        (toast) sur le nombre de nouveautés trouvées."""
        plugins_dir = get_plugins_dir(self.get_config())
        files = list_plugin_files(plugins_dir)
        current_names = {plugin_id(p) for p in files}
        new_names = current_names - self._known_plugin_files
        removed_names = self._known_plugin_files - current_names

        self._refresh_plugins()

        if new_names:
            label = ", ".join(sorted(new_names))
            self.show_toast(tf("widgets/control_panel/plugins.py:315:30", len(new_names), label))
            self.terminal._log(tf("widgets/control_panel/plugins.py:r:317:31", plugins_dir, label))
        elif removed_names:
            self.show_toast(tf("widgets/control_panel/plugins.py:318:30", len(removed_names)))
        else:
            self.show_toast(tf("widgets/control_panel/plugins.py:320:30", len(current_names)))

    def register_plugin_bar(self, plugin_bar) -> None:
        """Enregistre la barre d'activité dédiée aux plugins (bord droit,
        voir widgets/activity_bar.PluginActivityBar) pour qu'elle soit
        rafraîchie automatiquement à chaque install/désinstall/rescan géré
        ici — jamais un second système de suivi des plugins, juste un
        observateur de plus notifié par _refresh_plugins()."""
        self._plugin_bar = plugin_bar
        plugin_bar.refresh()

    def _refresh_plugins(self):
        """Met à jour le suivi des plugins et notifie la PluginActivityBar.
        L'UI des plugins est gérée exclusivement par PluginActivityBar
        (activity_bar.py) — plus de liste dans le control panel."""
        plugins_dir = get_plugins_dir(self.get_config())
        files = list_plugin_files(plugins_dir)
        self._known_plugin_files = {plugin_id(p) for p in files}
        self._build_search_index()
        if self._plugin_bar is not None:
            self._plugin_bar.refresh()

    def _build_plugin_row(self, path: Path):
        dialog_cls, display_name, error = load_plugin(path)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)

        btn = Gtk.Button()
        if error:
            btn.set_child(Gtk.Image.new_from_icon_name("dialog-warning-symbolic"))
        else:
            btn.set_label(display_name)
        btn.add_css_class("ctrl-btn" if not error else "ctrl-btn-warn")
        btn.set_hexpand(True)
        if error:
            btn.set_tooltip_text(tf("widgets/control_panel.py:5989:35", error))
            btn.set_sensitive(False)
        else:
            btn.set_tooltip_text(tf("widgets/control_panel.py:5992:35", display_name, path.name))
            btn.connect("clicked", lambda *_, p=path: self._open_plugin_dialog(p))
        row.append(btn)

        btn_del = Gtk.Button(icon_name="user-trash-symbolic")
        btn_del.add_css_class("ctrl-btn-stop")
        btn_del.set_tooltip_text(tf("widgets/control_panel.py:5998:35", path.name))
        btn_del.connect("clicked", lambda *_, p=path: self._confirm_remove_plugin(p))
        row.append(btn_del)
        return row

    def _open_plugin_dialog(self, path: Path):
        dialog_cls, display_name, error = load_plugin(path)
        if error or dialog_cls is None:
            self.show_toast(tf("widgets/control_panel/plugins.py:371:30", error))
            self.terminal._log(tf("widgets/control_panel/plugins.py:r:373:31", path.name, error))
            self._refresh_plugins()
            return
        try:
            dlg = dialog_cls(parent=self.get_root(), log_callback=self.terminal._log, on_open_in_editor=self.on_open_in_editor)
        except TypeError:
            # Le plugin n'a pas exactement la signature standard — on retente
            # avec des arguments réduits plutôt que de bloquer l'utilisateur.
            try:
                dlg = dialog_cls(self.get_root())
            except TypeError:
                try:
                    dlg = dialog_cls()
                except Exception as e:
                    self.show_toast(tf("widgets/control_panel/plugins.py:386:38", e))
                    self.terminal._log(tf("widgets/control_panel/plugins.py:r:388:39", path.name, e))
                    return
        except Exception as e:
            self.show_toast(tf("widgets/control_panel/plugins.py:390:30", display_name, e))
            self.terminal._log(tf("widgets/control_panel/plugins.py:r:392:31", path.name, traceback.format_exc()))
            return
        try:
            dlg.present()
        except Exception as e:
            self.show_toast(tf("widgets/control_panel/plugins.py:396:30", e))
            return
        annoncer_fenetre(dlg, "plugin", plugin_id(path))   # les extensions (extensions.py : api.on_window) atteignent désormais cette fenêtre

    def _confirm_remove_plugin(self, path: Path):
        dlg = Gtk.AlertDialog()
        dlg.set_message(t("widgets/control_panel.py:keys:confirm_uninstall_plugin"))
        dlg.set_detail(tf("widgets/control_panel/plugins.py:r:402:23", path.name))
        dlg.set_buttons([t("widgets/control_panel/plugins.py:g:403:25"), t("widgets/control_panel/plugins.py:g:403:36")])
        dlg.set_cancel_button(0)
        dlg.set_default_button(0)

        def _resp(d, result):
            try:
                idx = d.choose_finish(result)
            except Exception:
                self._retract_panel()
                return
            if idx == 1:
                self._do_remove_plugin(path)
            self._retract_panel()

        dlg.choose(self.get_root(), None, _resp)

    def _do_remove_plugin(self, path: Path):
        try:
            remove_plugin(path)   # dossier entier pour un plugin-dossier
        except Exception as e:
            self.show_toast(tf("widgets/control_panel/plugins.py:420:30", e))
            return
        self.show_toast(tf("widgets/control_panel/plugins.py:422:26", plugin_id(path)))
        self.terminal._log(tf("widgets/control_panel/plugins.py:r:426:27", path))
        self._refresh_plugins()
