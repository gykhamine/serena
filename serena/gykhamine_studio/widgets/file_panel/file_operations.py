"""file_operations — création, import, presse-papier, renommage, suppression, actions groupées.

Extrait de `widgets/file_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...erreurs import signaler_erreur
from ...popover_borne import borner_popover
import os, shutil
from pathlib import Path
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, GtkSource
from ...config import set_margins, enable_window_controls, apply_dark_source_scheme
from ...async_utils import run_async
from ...database import load_config

K = "widgets/file_panel/file_operations.py:"
_IMPORT_IGNORE = {".git", "__pycache__", "node_modules", ".venv", "venv"}


def _copy_tree(src: Path, dst: Path, overwrite: bool):
    """Copie un dossier en le FUSIONNANT avec l'existant -> (copiés, ignorés) ; un fichier déjà présent est gardé sauf `overwrite`."""
    done = skipped = 0
    for d, dirs, files in os.walk(src):
        dirs[:] = [x for x in dirs if x not in _IMPORT_IGNORE]
        out = dst / Path(d).relative_to(src); out.mkdir(parents=True, exist_ok=True)
        for f in files:
            o = out / f
            if o.exists() and not overwrite: skipped += 1; continue
            shutil.copy2(Path(d) / f, o); done += 1
    return done, skipped


from .retract import retracter_a_la_fermeture  # fermeture d'un dialogue (croix, Échap, Annuler) : l'explorateur se replie


class FileOperationsMixin:
    """Méthodes de FilePanel : création, import, presse-papier, renommage, suppression, actions groupées."""

    def _create_new_file(self, *_):
        if not self.project_root: return self._show_error(t("widgets/file_panel/file_operations.py:r:20:58"))
        dialog = Gtk.Dialog(title=t("widgets/file_panel.py:696:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_default_size(400, 250)
        enable_window_controls(dialog, t("widgets/file_panel/file_operations.py:r:22:39"))
        content = dialog.get_content_area(); content.set_spacing(8); set_margins(content, 12)
        content.append(Gtk.Label(label=t("widgets/file_panel.py:699:40"), xalign=0))
        entry = Gtk.Entry(); entry.set_placeholder_text(t("widgets/file_panel.py:700:57")); content.append(entry)
        content.append(Gtk.Label(label=t("widgets/file_panel.py:701:40"), xalign=0, margin_top=8))
        text_buf = GtkSource.Buffer()
        apply_dark_source_scheme(text_buf)
        text_view = GtkSource.View.new_with_buffer(text_buf)
        text_view.set_size_request(-1, 100)
        text_view.set_show_line_numbers(True)
        text_view.set_monospace(True)
        
        lang_mgr = GtkSource.LanguageManager.get_default()
        lang_py = lang_mgr.get_language("python")
        if lang_py: text_buf.set_language(lang_py)
        
        scroll = Gtk.ScrolledWindow(); scroll.set_child(text_view); content.append(scroll)
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_create = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=t("widgets/file_panel.py:715:81")); btn_create.add_css_class("suggested-action")
        btn_cancel.set_tooltip_text(t("widgets/file_panel.py:715:39"))
        btn_box.append(btn_cancel); btn_box.append(btn_create); content.append(btn_box)
        def on_create(*_):
            filename = entry.get_text().strip()
            if not filename: return self._show_error(t("widgets/file_panel/file_operations.py:r:45:53"))
            filepath = self.project_root / filename
            if filepath.exists(): return self._show_error(tf("widgets/file_panel/file_operations.py:r:47:58", filename))
            text = text_buf.get_text(text_buf.get_start_iter(), text_buf.get_end_iter(), True) or f"# {filename}\n"

            # Écriture disque sur un thread d'arrière-plan (async_utils.run_async) :
            # le dialogue reste ouvert tant que rien n'a été tenté (nom vide,
            # fichier déjà existant, ci-dessus) pour laisser corriger la saisie,
            # mais se ferme systématiquement une fois l'écriture tentée, succès
            # ou échec — même règle que les autres dialogues de confirmation du
            # panneau fichiers (création dans un dossier, suppression, import).
            def _work():
                filepath.write_text(text, encoding='utf-8')

            def _on_done(_result):
                # Le dialogue se rétracte D'ABORD, dès que l'écriture a
                # réussi — avant tout rafraîchissement — pour ne jamais
                # rester ouvert si load_project()/on_file_created() lève
                # une exception après coup (voir _delete_item plus bas,
                # même correctif appliqué à tous les dialogues du panneau).
                self._fin(dialog)
                self.on_file_created(filepath); self.load_project(self.project_root, load_config())
                self._retract_after_open()   # le repli attend la fin de l'ouverture du fichier

            def _on_error(exc):
                self._fin(dialog)
                self._log_message(tf("widgets/file_panel/file_operations.py:g:70:34", exc))
                self._show_error(tf("widgets/file_panel/file_operations.py:r:71:33", exc))

            run_async(_work, on_done=_on_done, on_error=_on_error)
        btn_create.connect("clicked", on_create); entry.connect("activate", lambda *_: btn_create.emit("clicked")); from .retract import retracter_a_la_fermeture; retracter_a_la_fermeture(dialog)  # fermé par la croix, Échap ou Annuler : l'explorateur se replie
        self._esc_ferme(dialog); btn_cancel.connect("clicked", lambda *_: self._fin(dialog)); dialog.present()

    def _import_file(self, btn=None, *_):
        """Bouton Importer : un petit menu — des fichiers (sélection multiple) ou un / plusieurs dossiers entiers."""
        if not self.project_root: return self._show_error(t("widgets/file_panel/file_operations.py:r:77:58"))
        if not isinstance(btn, Gtk.Widget): return self._show_import_dialog(self.project_root)
        pop = getattr(self, "_imp_pop", None)
        if pop is None:
            pop = self._imp_pop = Gtk.Popover(); pop.set_parent(btn)
            borner_popover(pop)   # ne dépasse jamais la fenêtre
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2); set_margins(box, 4)
            for key, icon, fn in (("import_files", "document-open-symbolic", lambda: self._show_import_dialog(self.project_root)),
                                  ("import_folder", "folder-open-symbolic", lambda: self._show_import_folders(self.project_root))):
                b = Gtk.Button(css_classes=["flat"], child=Gtk.Box(spacing=8))
                b.get_child().append(Gtk.Image.new_from_icon_name(icon)); b.get_child().append(Gtk.Label(label=t(K + key), xalign=0))
                b.connect("clicked", lambda _b, fn=fn: (pop.popdown(), fn())); box.append(b)
            pop.set_child(box)
        pop.popup()

    def _show_import_folders(self, target_dir: Path):
        """Sélecteur de dossier(s) (plusieurs d'un coup si GTK >= 4.12) puis même dialogue de destination que pour les fichiers."""
        dlg = Gtk.FileDialog(title=t(K + "pick_folders"))
        multi = hasattr(dlg, "select_multiple_folders")
        def done(d, r):
            try:
                res = d.select_multiple_folders_finish(r) if multi else d.select_folder_finish(r)
            except Exception:
                return
            items = [res.get_item(i) for i in range(res.get_n_items())] if multi and res else [res] if res else []
            src = [Path(f.get_path()) for f in items if f is not None and f.get_path()]
            if src: self._show_import_dest_dialog(src, target_dir)
        cb = self._retracting(done)
        (dlg.select_multiple_folders if multi else dlg.select_folder)(self.get_root(), None, cb)

    def _fin(self, dlg):
        """Fin d'interaction d'un dialogue du panneau : fermeture puis rétractation du File Panel (comme la suppression).

        La fermeture est VÉRIFIÉE : si la page du dialogue est encore dans la vue principale après close_routed (fermeture refusée, ignorée ou
        interrompue), elle est retirée de force — un dialogue de l'explorateur ne peut plus rester affiché."""
        from gi.repository import GLib
        from ...config import _STACK_HOST, close_routed
        try: close_routed(dlg)
        finally:
            GLib.idle_add(lambda: _STACK_HOST["app"]._retract_origin("filepanel") and False if _STACK_HOST.get("app") else False)  # planifiée même si destroy() échoue
            GLib.idle_add(lambda: self._verifier_fermeture(dlg) and False)

    def _verifier_fermeture(self, dlg):
        """Filet de sécurité de _fin : retire la page du dialogue et détruit la fenêtre s'ils existent encore."""
        from ...config import _STACK_HOST, _log_swallowed
        try:
            slot = getattr(dlg, "_gy_stack_slot", None)
            if slot is not None and slot.get_parent() is not None and _STACK_HOST.get("close_slot"):
                _STACK_HOST["close_slot"](slot)
            if dlg.get_visible():   # fenêtre native non routée encore affichée
                dlg.destroy()
        except Exception:
            _log_swallowed("vérification de la fermeture d'un dialogue de l'explorateur")

    def _esc_ferme(self, dlg):
        """Échap ferme le dialogue (annulation) : le contenu d'un dialogue routé vit dans la vue principale, la fenêtre native cachée ne reçoit plus les touches."""
        from gi.repository import Gdk
        ctrl = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        ctrl.connect("key-pressed", lambda _c, val, *_a: (self._fin(dlg), True)[1] if val == Gdk.KEY_Escape else False)
        dlg.get_content_area().add_controller(ctrl)

    def _retract_after_open(self, tries=8):
        """Replie l'explorateur UNE FOIS la création terminée (fichier ouvert dans l'éditeur, arbre rechargé).

        Pour une création, le repli planifié par _fin() part pendant que le dialogue se ferme : la garde de _retract_origin le refuse tant que la
        vue affichée n'est pas revenue sur l'IDE, et rien ne le relance ensuite. On réessaie donc à courts intervalles jusqu'au retour sur l'IDE."""
        from gi.repository import GLib
        from ...config import _STACK_HOST
        app = _STACK_HOST.get("app")
        if app is None: return
        left = {"n": tries}

        def _try():
            if not getattr(app, "left_visible", False): return False   # déjà replié
            if app._main_stack.get_visible_child_name() == "ide":
                app._retract_origin("filepanel"); return False
            left["n"] -= 1
            return left["n"] > 0
        GLib.timeout_add(150, _try)

    def _retracting(self, callback):
        """Rappel d'un sélecteur natif (Gtk.FileDialog) suivi de la rétractation du File Panel, annulation comprise."""
        from ...config import retract_after, _STACK_HOST
        return retract_after(callback, lambda: _STACK_HOST["app"]._retract_origin("filepanel") if _STACK_HOST.get("app") else None)

    def _show_import_dialog(self, target_dir: Path):
        """Ouvre un sélecteur de fichier(s) puis propose de choisir le sous-dossier de destination."""
        Gtk.FileDialog(title=t("widgets/file_panel.py:737:30")).open_multiple(
            self.get_root(), None,
            self._retracting(lambda d, r: self._on_import_files_selected(d, r, target_dir))
        )

    def _on_import_files_selected(self, dialog, result, target_dir: Path):
        try:
            files = dialog.open_multiple_finish(result)
        except Exception:
            return
        if not files or files.get_n_items() == 0:
            return
        src_paths = [Path(files.get_item(i).get_path()) for i in range(files.get_n_items())]
        self._show_import_dest_dialog(src_paths, target_dir)

    def _show_import_dest_dialog(self, src_paths: list, default_dir: Path):
        """Dialog de sélection du dossier de destination + aperçu des fichiers à copier."""
        dlg = Gtk.Dialog(title=t("widgets/file_panel.py:754:32"), transient_for=self.get_root())
        dlg.add_css_class("rounded-dialog")
        dlg.set_default_size(480, 340)
        enable_window_controls(dlg, t("widgets/file_panel/file_operations.py:r:107:36"))
        content = dlg.get_content_area()
        content.set_spacing(8); set_margins(content, 12)

        # Liste des fichiers à importer
        content.append(Gtk.Label(
            label=tf("widgets/file_panel.py:764:20", len(src_paths)), xalign=0))
        scroll = Gtk.ScrolledWindow(); scroll.set_min_content_height(80)
        lb = Gtk.ListBox(); lb.set_selection_mode(Gtk.SelectionMode.NONE)
        lb.add_css_class("boxed-list")
        for p in src_paths:
            row = Gtk.ListBoxRow(); row.set_selectable(False)
            _fb = Gtk.Box(spacing=6, margin_top=2, margin_bottom=2)
            _fb.append(Gtk.Image.new_from_icon_name("folder-symbolic" if p.is_dir() else "text-x-generic-symbolic"))
            _fb.append(Gtk.Label(label=p.name, xalign=0))
            row.set_child(_fb)
            lb.append(row)
        scroll.set_child(lb); content.append(scroll)

        # Sélecteur de dossier cible
        content.append(Gtk.Label(label=t("widgets/file_panel.py:774:40"), xalign=0, margin_top=6))
        dest_row = Gtk.Box(spacing=6)

        # Construire la liste des sous-dossiers du projet
        subfolders = [self.project_root]
        if self.project_root:
            for p in sorted(self.project_root.rglob("*")):
                if p.is_dir() and p.name not in {"__pycache__", ".git", "node_modules",
                                                   ".venv", "venv", "dist", "build"}:
                    subfolders.append(p)
        folder_labels = [str(p.relative_to(self.project_root.parent)) for p in subfolders]
        combo = Gtk.DropDown.new_from_strings(folder_labels)
        # Pré-sélectionner default_dir
        for i, p in enumerate(subfolders):
            if p == default_dir:
                combo.set_selected(i); break
        combo.set_hexpand(True)
        btn_browse_dest = Gtk.Button(icon_name="folder-open-symbolic")
        btn_browse_dest.set_tooltip_text(t("widgets/file_panel.py:792:42"))

        dest_row.append(combo); dest_row.append(btn_browse_dest)
        content.append(dest_row)

        # Gestion des conflits
        overwrite_check = Gtk.CheckButton(label=t("widgets/file_panel.py:798:49"))
        overwrite_check.set_active(False)
        content.append(overwrite_check)

        # Statut
        status_label = Gtk.Label(label="", xalign=0)
        status_label.add_css_class("dim-label")
        content.append(status_label)

        # Boutons
        btn_box = Gtk.Box(spacing=6); btn_box.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/file_panel.py:809:39"))
        btn_ok = Gtk.Button(icon_name="emblem-ok-symbolic"); btn_ok.add_css_class("suggested-action")
        btn_ok.set_tooltip_text(t("widgets/file_panel.py:810:35"))
        btn_box.append(btn_cancel); btn_box.append(btn_ok)
        content.append(btn_box)

        # Dossier courant sélectionné (peut être modifié via parcourir)
        selected_dir = [default_dir]

        def on_browse_dest(*_):
            Gtk.FileDialog(title=t("widgets/file_panel.py:818:34")).select_folder(
                dlg, None,
                lambda d, r: _on_dest_chosen(d, r)
            )

        def _on_dest_chosen(d, r):
            try:
                f = d.select_folder_finish(r)
                if f:
                    selected_dir[0] = Path(f.get_path())
                    status_label.set_text(f"→ {selected_dir[0]}")
            except Exception:
                signaler_erreur()

        def on_import(*_):
            dst_dir = selected_dir[0]
            overwrite = overwrite_check.get_active()

            # Copie des fichiers (potentiellement gros/nombreux) sur un thread
            # d'arrière-plan (async_utils.run_async) — ne doit pas geler
            # l'interface le temps de la copie.
            def _work():
                errors, skipped, done = [], [], []
                for src in src_paths:
                    dst = dst_dir / src.name
                    try:
                        if src.is_dir():   # dossier : copié en entier, fusionné avec un dossier du même nom
                            if dst == src or src in dst.parents:
                                raise ValueError(t(K + "err_inside"))
                            n, sk = _copy_tree(src, dst, overwrite)
                            done.extend([dst] * n); skipped.extend([src.name] * sk); continue
                        if dst.exists() and not overwrite:
                            skipped.append(src.name); continue
                        shutil.copy2(src, dst)
                        done.append(dst)
                    except Exception as e:
                        errors.append(f"{src.name}: {e}")
                return errors, skipped, done

            def _on_done(result):
                errors, skipped, done = result
                self._fin(dlg)
                if len(done) == 1 and len(src_paths) == 1 and not src_paths[0].is_dir():   # un seul fichier : ouvert comme avant ; lot ou dossier : jamais N onglets
                    self.on_file_imported(done[0])
                self.load_project(self.project_root, load_config())
                parts = []
                if done:    parts.append(tf("widgets/file_panel/file_operations.py:r:214:41", len(done)))
                if skipped: parts.append(tf("widgets/file_panel/file_operations.py:v:215:41", len(skipped)))
                if errors:  parts.append(tf("widgets/file_panel/file_operations.py:r:216:41", len(errors)))
                self._show_toast(" — ".join(parts))
                for err in errors:
                    self._log_message(f"Import : {err}")

            def _on_error(exc):
                self._fin(dlg)
                self._log_message(tf("widgets/file_panel/file_operations.py:g:223:34", exc))

            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_browse_dest.connect("clicked", on_browse_dest)
        btn_ok.connect("clicked", on_import)
        btn_cancel.connect("clicked", lambda *_: self._fin(dlg))
        self._esc_ferme(dlg); retracter_a_la_fermeture(dlg)
        dlg.present()

    def _bulk_delete(self, *_):
        items = self._get_selected_paths()
        if len(items) < 1: return
        dialog = Gtk.Dialog(title=t("widgets/file_panel.py:923:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_default_size(380, 160)
        enable_window_controls(dialog, t("widgets/file_panel/file_operations.py:r:236:39"))
        content = dialog.get_content_area(); content.set_spacing(8); set_margins(content, 12)
        content.append(Gtk.Label(label=tf("widgets/file_panel.py:927:41", len(items)), xalign=0, margin_bottom=8))
        content.append(Gtk.Label(label=t("widgets/file_panel.py:927:40"), xalign=0, css_classes=["dim-label"]))
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_delete = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=t("widgets/file_panel.py:929:81")); btn_delete.add_css_class("destructive-action")
        btn_cancel.set_tooltip_text(t("widgets/file_panel.py:929:39"))
        btn_box.append(btn_cancel); btn_box.append(btn_delete); content.append(btn_box)
        def on_delete(*_):
            # shutil.rmtree sur un gros dossier (ou une longue liste
            # d'éléments) est coûteux : suppressions effectuées sur un
            # thread d'arrière-plan (async_utils.run_async) — _log_message
            # touche des widgets (terminal/toast) donc reste appelé
            # uniquement depuis on_done, jamais depuis _work.
            def _work():
                errors = []
                for full_path, name, is_folder in items:
                    try:
                        path = Path(full_path)
                        if path.is_dir(): shutil.rmtree(path)
                        else: path.unlink()
                    except Exception as e:
                        errors.append(tf("widgets/file_panel/file_operations.py:r:258:38", name, e))
                return errors

            def _on_done(errors):
                # Rétractation d'abord : le dialogue ne doit jamais rester
                # ouvert à cause d'une exception dans le rafraîchissement
                # qui suit (load_project/toast), une fois la suppression
                # elle-même déjà tentée — voir _delete_item ci-dessous.
                self._fin(dialog)
                for msg in errors:
                    self._log_message(msg)
                self.btn_select_mode.set_active(False)
                self.load_project(self.project_root, load_config())
                self._show_toast(tf("widgets/file_panel/file_operations.py:251:35", len(items) - len(errors), len(items)))
                if self.on_file_deleted is not None:
                    self.on_file_deleted()

            def _on_error(exc):
                self._log_message(tf("widgets/file_panel/file_operations.py:g:276:34", exc))
                self._fin(dialog)

            run_async(_work, on_done=_on_done, on_error=_on_error)
        btn_delete.connect("clicked", on_delete); btn_cancel.connect("clicked", lambda *_: self._fin(dialog))
        self._esc_ferme(dialog); retracter_a_la_fermeture(dialog); dialog.present()

    def _bulk_move(self, *_):
        items = self._get_selected_paths()
        if len(items) < 1: return
        Gtk.FileDialog(title=t("widgets/file_panel.py:950:30")).select_folder(self.get_root(), None, self._retracting(lambda d, r: self._on_bulk_move_dest(d, r, items)))

    def _on_bulk_move_dest(self, dialog, result, items):
        try:
            folder = dialog.select_folder_finish(result)
            if not folder: return
            dest_dir = Path(folder.get_path())
        except Exception as e:
            self._log_message(tf("widgets/file_panel/file_operations.py:g:293:30", e)); return

        # shutil.move sur plusieurs éléments (potentiellement volumineux)
        # est coûteux : déplacé sur un thread d'arrière-plan (voir
        # async_utils.run_async, même stratégie que _bulk_delete ci-dessus).
        def _work():
            errors = []
            for full_path, name, is_folder in items:
                src = Path(full_path)
                dst = dest_dir / src.name
                if src.resolve() == dst.resolve() or str(dest_dir.resolve()).startswith(str(src.resolve())):
                    errors.append(None); continue
                try:
                    shutil.move(str(src), str(dst))
                except Exception as e:
                    errors.append(tf("widgets/file_panel/file_operations.py:r:308:34", name, e))
            return errors

        def _on_done(errors):
            for msg in errors:
                if msg:
                    self._log_message(msg)
            self.btn_select_mode.set_active(False)
            self.load_project(self.project_root, load_config())
            self._show_toast(tf("widgets/file_panel/file_operations.py:296:31", len(items) - len(errors), len(items)))
            # Même logique que _delete_item/_bulk_delete/_rename_item : les
            # anciens chemins disparaissent, donc toute vue/dialogue encore
            # ouvert dessus doit être abandonné.
            if self.on_file_deleted is not None:
                self.on_file_deleted()

        def _on_error(exc):
            self._log_message(tf("widgets/file_panel/file_operations.py:g:325:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _set_clipboard(self, action, path, popover):
        self.clipboard_action = action
        self.clipboard_path = path
        popover.popdown()
        self._show_toast(f"{Path(path).name} ({action})")

    def _paste_clipboard(self, target_dir, popover):
        popover.popdown()
        if not self.clipboard_action or not self.clipboard_path:
            return
        src = Path(self.clipboard_path)
        dst = Path(target_dir) / src.name
        
        if src.resolve() == dst.resolve() or str(src.resolve()) in str(dst.resolve()):
            self._show_error(t("widgets/file_panel/file_operations.py:r:343:29"))
            return

        # copytree/copy2/move peuvent être longs (gros dossier/fichier) :
        # exécutés sur un thread d'arrière-plan (async_utils.run_async).
        action = self.clipboard_action

        def _work():
            if action == "copy":
                if src.is_dir():
                    shutil.copytree(src, dst)
                else:
                    shutil.copy2(src, dst)
            elif action == "cut":
                shutil.move(str(src), str(dst))

        def _on_done(_result):
            if action == "copy":
                self._show_toast(tf("widgets/file_panel/file_operations.py:335:35", dst.name))
            elif action == "cut":
                self.clipboard_action = None
                self.clipboard_path = None
                self._show_toast(tf("widgets/file_panel/file_operations.py:339:35", dst.name))
                # Même logique que _delete_item/_bulk_delete/_rename_item/
                # _bulk_move : un "cut" fait disparaître le chemin source,
                # donc toute vue/dialogue encore ouvert dessus doit être
                # abandonné. Le "copy" ne supprime rien : rien à faire ici.
                if self.on_file_deleted is not None:
                    self.on_file_deleted()
            self.load_project(self.project_root, load_config())

        def _on_error(exc):
            self._log_message(tf("widgets/file_panel/file_operations.py:g:375:30", exc))
            self._show_error(tf("widgets/file_panel/file_operations.py:r:376:29", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _create_file_in_dir(self, target_dir, popover):
        popover.popdown()
        dialog = Gtk.Dialog(title=t("widgets/file_panel.py:1093:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_default_size(350, 150)
        enable_window_controls(dialog, t("widgets/file_panel/file_operations.py:r:383:39"))
        content = dialog.get_content_area(); content.set_spacing(8); set_margins(content, 12)
        content.append(Gtk.Label(label=t("widgets/file_panel.py:1096:40"), xalign=0))
        entry = Gtk.Entry(); entry.set_placeholder_text(t("widgets/file_panel.py:1097:57")); entry.set_activates_default(True); content.append(entry)
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_create = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=t("widgets/file_panel.py:1099:81")); btn_create.add_css_class("suggested-action")
        btn_cancel.set_tooltip_text(t("widgets/file_panel.py:1099:39"))
        btn_box.append(btn_cancel); btn_box.append(btn_create); content.append(btn_box)
        def on_create(*_):
            filename = entry.get_text().strip()
            if not filename: return self._show_error(t("widgets/file_panel/file_operations.py:r:393:53"))
            filepath = Path(target_dir) / filename
            if filepath.exists(): return self._show_error(tf("widgets/file_panel/file_operations.py:r:395:58", filename))

            def _work():
                filepath.write_text("", encoding='utf-8')

            def _on_done(_result):
                self._fin(dialog)
                self.on_file_created(filepath); self.load_project(self.project_root, load_config())
                self._retract_after_open()   # le repli attend la fin de l'ouverture du fichier

            def _on_error(exc):
                self._fin(dialog)
                self._show_error(tf("widgets/file_panel/file_operations.py:r:406:33", exc))

            run_async(_work, on_done=_on_done, on_error=_on_error)
        btn_create.connect("clicked", on_create); entry.connect("activate", lambda *_: btn_create.emit("clicked")); from .retract import retracter_a_la_fermeture; retracter_a_la_fermeture(dialog)  # fermé par la croix, Échap ou Annuler : l'explorateur se replie
        self._esc_ferme(dialog); btn_cancel.connect("clicked", lambda *_: self._fin(dialog)); dialog.present()

    def _rename_item(self, full_path, old_name, is_folder, popover):
        if popover is not None:
            popover.popdown()
        dialog = Gtk.Dialog(title=t("widgets/file_panel.py:1116:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_default_size(350, 150)
        enable_window_controls(dialog, t("widgets/file_panel/file_operations.py:rename_title"))
        content = dialog.get_content_area(); content.set_spacing(8); set_margins(content, 12)
        content.append(Gtk.Label(label=tf("widgets/file_panel.py:1120:41", old_name), xalign=0))
        entry = Gtk.Entry(); entry.set_text(old_name); entry.set_activates_default(True); content.append(entry)
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_rename = Gtk.Button(icon_name="document-edit-symbolic", tooltip_text=t("widgets/file_panel.py:1122:81")); btn_rename.add_css_class("suggested-action")
        btn_cancel.set_tooltip_text(t("widgets/file_panel.py:1122:39"))
        btn_box.append(btn_cancel); btn_box.append(btn_rename); content.append(btn_box)
        def on_rename(*_):
            new_name = entry.get_text().strip()
            if not new_name or new_name == old_name: self._fin(dialog); return
            if "/" in new_name or "\\" in new_name: self._show_error(t("widgets/file_panel/file_operations.py:r:426:69")); return
            new_path = Path(full_path).parent / new_name
            if new_path.exists(): self._show_error(tf("widgets/file_panel/file_operations.py:r:428:51", new_name)); return
            try:
                Path(full_path).rename(new_path); self.load_project(self.project_root, load_config()); self._show_toast(tf("widgets/file_panel/file_operations.py:396:122", new_name))
                # Même logique que _delete_item/_bulk_delete : l'ancien
                # chemin disparaît, donc toute vue/dialogue encore ouvert
                # dessus doit être abandonné (voir on_file_deleted plus haut).
                if self.on_file_deleted is not None:
                    self.on_file_deleted()
            except Exception as e: 
                self._log_message(tf("widgets/file_panel/file_operations.py:g:437:34", e))
                self._show_error(tf("widgets/file_panel/file_operations.py:r:438:33", e))
            self._fin(dialog)
        btn_rename.connect("clicked", on_rename); entry.connect("activate", lambda *_: btn_rename.emit("clicked")); btn_cancel.connect("clicked", lambda *_: self._fin(dialog))
        self._esc_ferme(dialog); retracter_a_la_fermeture(dialog); dialog.present()

    def _delete_item(self, full_path, name, is_folder, popover):
        if popover is not None:
            popover.popdown()
        dialog = Gtk.Dialog(title=t("widgets/file_panel.py:1141:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_default_size(350, 150)
        enable_window_controls(dialog, t("widgets/file_panel/file_operations.py:r:446:39"))
        content = dialog.get_content_area(); content.set_spacing(8); set_margins(content, 12)
        content.append(Gtk.Label(label=tf("widgets/file_panel.py:1145:41", name), xalign=0, margin_bottom=8))
        content.append(Gtk.Label(label=t("widgets/file_panel.py:1145:40"), xalign=0, css_classes=["dim-label"]))
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_delete = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=t("widgets/file_panel.py:1147:81")); btn_delete.add_css_class("destructive-action")
        btn_cancel.set_tooltip_text(t("widgets/file_panel.py:1147:39"))
        btn_box.append(btn_cancel); btn_box.append(btn_delete); content.append(btn_box)
        def on_delete(*_):
            # shutil.rmtree peut être long sur un gros dossier : exécuté sur
            # un thread d'arrière-plan (async_utils.run_async).
            def _work():
                path = Path(full_path)
                if path.is_dir(): shutil.rmtree(path)
                else: path.unlink()

            def _on_done(_result):
                # Rétractation D'ABORD : la suppression a déjà eu lieu, donc
                # ce dialogue de confirmation n'a plus lieu d'être affiché,
                # quoi qu'il arrive ensuite dans load_project()/show_toast()
                # (dialogue signalé comme « restant là » après suppression
                # alors que déjà validée — c'était le cas si l'un des deux
                # levait une exception avant d'atteindre self._fin(dialog)).
                self._fin(dialog)
                self.load_project(self.project_root, load_config()); self._show_toast(tf("widgets/file_panel/file_operations.py:424:88", name))
                if self.on_file_deleted is not None:
                    self.on_file_deleted()

            def _on_error(exc):
                self._log_message(tf("widgets/file_panel/file_operations.py:g:475:34", exc))
                self._show_error(tf("widgets/file_panel/file_operations.py:r:476:33", exc))
                self._fin(dialog)

            run_async(_work, on_done=_on_done, on_error=_on_error)
        btn_delete.connect("clicked", on_delete); btn_cancel.connect("clicked", lambda *_: self._fin(dialog))
        self._esc_ferme(dialog); retracter_a_la_fermeture(dialog); dialog.present()
