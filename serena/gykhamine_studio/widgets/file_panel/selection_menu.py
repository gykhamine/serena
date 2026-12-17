"""selection_menu — mode sélection, clic droit, menus contextuels, ouvrir avec.

Extrait de `widgets/file_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...i18n import t
from ...popover_borne import borner_popover
from pathlib import Path
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk
from ...config import set_margins

from .open_with_dialog import show_open_with_dialog


class SelectionMenuMixin:
    """Méthodes de FilePanel : mode sélection, clic droit, menus contextuels, ouvrir avec."""

    def _get_selected_paths(self):
        """Retourne la liste des (full_path, name, is_folder) actuellement cochés."""
        items = []
        def collect(model, path, tree_iter, data):
            if model.get_value(tree_iter, 3):
                items.append((model.get_value(tree_iter, 1), model.get_value(tree_iter, 0), model.get_value(tree_iter, 2)))
            return False
        self.tree_store.foreach(collect, None)
        return items

    def _on_select_mode_toggled(self, btn):
        self.select_mode = btn.get_active()
        self.select_column.set_visible(self.select_mode)
        self._realign_tree_columns()   # colonnes recalculées : plus d'écart résiduel entre flèches et noms en quittant le mode
        if not self.select_mode:
            # On quitte le mode sélection : on décoche tout et on masque la barre d'actions.
            def uncheck(model, path, tree_iter, data):
                if model.get_value(tree_iter, 3):
                    model.set_value(tree_iter, 3, False)
                return False
            self.tree_store.foreach(uncheck, None)
            self.bulk_bar.set_visible(False)
        else:
            self._show_toast(t("widgets/file_panel/selection_menu.py:39:30"))

    def _toggle_row_at_path(self, path):
        it = self.tree_store.get_iter(path)
        current = self.tree_store.get_value(it, 3)
        self.tree_store.set_value(it, 3, not current)
        self._update_bulk_bar()

    def _on_row_toggled(self, renderer, path_str):
        self._toggle_row_at_path(Gtk.TreePath.new_from_string(path_str))

    def _on_row_left_click(self, gesture, n_press, x, y):
        if not self.select_mode:
            return
        result = self.tree_view.get_path_at_pos(int(x), int(y))
        if result is None: return
        path, column, cell_x, cell_y = result
        self._toggle_row_at_path(path)
        gesture.set_state(Gtk.EventSequenceState.CLAIMED)

    def _update_bulk_bar(self):
        count = len(self._get_selected_paths())
        if self.select_mode and count > 0:
            self.bulk_count_label.set_text(tf("widgets/file_panel.py:916:45", count))
            self.bulk_bar.set_visible(True)
        else:
            self.bulk_bar.set_visible(False)

    def _on_right_click(self, gesture, n_press, x, y):
        result = self.tree_view.get_path_at_pos(int(x), int(y))
        if result is None: return
        path, column, cell_x, cell_y = result
        model = self.tree_view.get_model(); tree_iter = model.get_iter(path)
        # En mode sélection, si l'élément cliqué est coché (ou qu'il y a d'autres
        # éléments cochés), on propose des actions groupées plutôt qu'un menu simple.
        if self.select_mode and self._get_selected_paths():
            self._show_bulk_context_menu(int(x), int(y))
            return
        self.tree_view.set_cursor(path)
        name = model.get_value(tree_iter, 0); full_path = model.get_value(tree_iter, 1); is_folder = model.get_value(tree_iter, 2)
        self._show_context_menu(int(x), int(y), full_path, name, is_folder)

    def _show_bulk_context_menu(self, x, y):
        popover = Gtk.Popover(); popover.set_parent(self.tree_view); popover.set_has_arrow(False)
        borner_popover(popover)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); set_margins(box, 0)
        btn_move = Gtk.Button(icon_name="list-add-symbolic"); btn_move.set_halign(Gtk.Align.FILL); btn_move.add_css_class("flat")
        btn_move.set_tooltip_text(t("widgets/file_panel.py:991:37"))
        btn_move.connect("clicked", lambda *_: (popover.popdown(), self._bulk_move()))
        btn_delete = Gtk.Button(icon_name="user-trash-symbolic"); btn_delete.set_halign(Gtk.Align.FILL); btn_delete.add_css_class("flat"); btn_delete.add_css_class("destructive-action")
        btn_delete.set_tooltip_text(t("widgets/file_panel.py:993:39"))
        btn_delete.connect("clicked", lambda *_: (popover.popdown(), self._bulk_delete()))
        box.append(btn_move); box.append(btn_delete); popover.set_child(box)
        rect = Gdk.Rectangle(); rect.x = x; rect.y = y; rect.width = 1; rect.height = 1; popover.set_pointing_to(rect); popover.popup()

    def _show_context_menu(self, x, y, full_path, name, is_folder):
        popover = Gtk.Popover(); popover.set_parent(self.tree_view); popover.set_has_arrow(False)
        borner_popover(popover)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); set_margins(box, 0)

        # ── Ouvrir avec / Ouvrir le dossier ──────────────────────────
        if is_folder:
            btn_open_fm = Gtk.Button(icon_name="folder-open-symbolic")
            btn_open_fm.set_tooltip_text(t("widgets/file_panel.py:1039:44"))
            btn_open_fm.set_halign(Gtk.Align.FILL); btn_open_fm.add_css_class("flat")
            btn_open_fm.connect("clicked", lambda *_: self._open_with_xdg(full_path, popover))
            box.append(btn_open_fm)
        else:
            btn_open_default = Gtk.Button(icon_name="folder-open-symbolic")
            btn_open_default.set_tooltip_text(t("widgets/file_panel.py:1044:49"))
            btn_open_default.set_halign(Gtk.Align.FILL); btn_open_default.add_css_class("flat")
            btn_open_default.connect("clicked", lambda *_: self._open_with_xdg(full_path, popover))
            box.append(btn_open_default)

            btn_open_folder = Gtk.Button(icon_name="folder-open-symbolic")
            btn_open_folder.set_tooltip_text(t("widgets/file_panel.py:1049:48"))
            btn_open_folder.set_halign(Gtk.Align.FILL); btn_open_folder.add_css_class("flat")
            btn_open_folder.connect("clicked", lambda *_: self._open_with_xdg(str(Path(full_path).parent), popover))
            box.append(btn_open_folder)
            
            # Bouton Éditer (nouveau, 20/09/2026) — ouvre le fichier dans BlockEditorView
            btn_edit = Gtk.Button(icon_name="document-edit-symbolic")
            btn_edit.set_tooltip_text(t("widgets/file_panel/selection_menu.py:119:39"))
            btn_edit.set_halign(Gtk.Align.FILL); btn_edit.add_css_class("flat"); btn_edit.add_css_class("suggested-action")
            btn_edit.connect("clicked", lambda *_: self._on_edit_file_clicked(full_path, popover))
            box.append(btn_edit)

            # Bouton Fiche : cartographie du fichier (utilise / utilisé par / fonctions / impact d'une modification)
            btn_fiche = Gtk.Button(icon_name="dialog-information-symbolic")
            btn_fiche.set_tooltip_text(t("widgets/file_panel/selection_menu.py:fiche_tip"))
            btn_fiche.set_halign(Gtk.Align.FILL); btn_fiche.add_css_class("flat")
            btn_fiche.connect("clicked", lambda *_: self._on_fiche_clicked(full_path, popover))
            box.append(btn_fiche)

        box.append(Gtk.Separator())

        if not is_folder:
            btn_copy = Gtk.Button(icon_name="edit-copy-symbolic"); btn_copy.set_halign(Gtk.Align.FILL); btn_copy.add_css_class("flat"); btn_copy.connect("clicked", lambda *_: self._set_clipboard("copy", full_path, popover))
            btn_copy.set_tooltip_text(t("widgets/file_panel.py:1057:41"))
            btn_cut = Gtk.Button(icon_name="edit-cut-symbolic"); btn_cut.set_halign(Gtk.Align.FILL); btn_cut.add_css_class("flat"); btn_cut.connect("clicked", lambda *_: self._set_clipboard("cut", full_path, popover))
            btn_cut.set_tooltip_text(t("widgets/file_panel.py:1058:40"))
            box.append(btn_copy); box.append(btn_cut)
        else:
            if self.clipboard_action and self.clipboard_path:
                btn_paste = Gtk.Button(icon_name="edit-paste-symbolic", tooltip_text=tf("widgets/file_panel.py:1063:47", self.clipboard_action)); btn_paste.set_halign(Gtk.Align.FILL); btn_paste.add_css_class("flat"); btn_paste.add_css_class("suggested-action"); btn_paste.connect("clicked", lambda *_: self._paste_clipboard(full_path, popover))
                box.append(btn_paste)
            btn_copy_dir = Gtk.Button(icon_name="edit-copy-symbolic"); btn_copy_dir.set_halign(Gtk.Align.FILL); btn_copy_dir.add_css_class("flat"); btn_copy_dir.connect("clicked", lambda *_: self._set_clipboard("copy", full_path, popover))
            btn_copy_dir.set_tooltip_text(t("widgets/file_panel.py:1064:45"))
            btn_cut_dir = Gtk.Button(icon_name="edit-cut-symbolic"); btn_cut_dir.set_halign(Gtk.Align.FILL); btn_cut_dir.add_css_class("flat"); btn_cut_dir.connect("clicked", lambda *_: self._set_clipboard("cut", full_path, popover))
            btn_cut_dir.set_tooltip_text(t("widgets/file_panel.py:1065:44"))
            box.append(btn_copy_dir); box.append(btn_cut_dir)
            
            # New file in this directory
            target_dir = full_path
            btn_new_here = Gtk.Button(icon_name="list-add-symbolic"); btn_new_here.set_halign(Gtk.Align.FILL); btn_new_here.add_css_class("flat"); btn_new_here.connect("clicked", lambda *_: self._create_file_in_dir(target_dir, popover))
            btn_new_here.set_tooltip_text(t("widgets/file_panel.py:1070:45"))
            box.append(btn_new_here)

            btn_import_here = Gtk.Button(icon_name="list-add-symbolic"); btn_import_here.set_halign(Gtk.Align.FILL); btn_import_here.add_css_class("flat"); btn_import_here.connect("clicked", lambda *_: (popover.popdown(), self._show_import_dialog(Path(full_path))))
            btn_import_here.set_tooltip_text(t("widgets/file_panel.py:1073:48"))
            box.append(btn_import_here)

        btn_rename = Gtk.Button(icon_name="document-edit-symbolic"); btn_rename.set_halign(Gtk.Align.FILL); btn_rename.add_css_class("flat"); btn_rename.connect("clicked", lambda *_: self._rename_item(full_path, name, is_folder, popover))
        btn_rename.set_tooltip_text(t("widgets/file_panel.py:1076:39"))
        btn_delete = Gtk.Button(icon_name="user-trash-symbolic"); btn_delete.set_halign(Gtk.Align.FILL); btn_delete.add_css_class("flat"); btn_delete.add_css_class("destructive-action"); btn_delete.connect("clicked", lambda *_: self._delete_item(full_path, name, is_folder, popover))
        btn_delete.set_tooltip_text(t("widgets/file_panel.py:1077:39"))
        box.append(btn_rename); box.append(btn_delete); popover.set_child(box)
        rect = Gdk.Rectangle(); rect.x = x; rect.y = y; rect.width = 1; rect.height = 1; popover.set_pointing_to(rect); popover.popup()

    def _open_with_xdg(self, path: str, popover=None):
        """Ouvre un dialogue de choix d'application (comme Nautilus 'Ouvrir avec')."""
        if popover:
            popover.popdown()
        self._show_open_with_dialog(path)

    def _show_open_with_dialog(self, path: str):
        """Dialogue personnalisé de choix d'application, style Nautilus."""
        show_open_with_dialog(self.get_root(), path, show_toast=self._show_toast)

    def _on_fiche_clicked(self, full_path: str, popover=None):
        """Bouton « Fiche » du menu contextuel : ouvre la fiche (dépendances, fonctions, impact) du fichier."""
        if popover:
            popover.popdown()
        if not self.project_root:
            self._show_toast(t("widgets/file_panel/selection_menu.py:fiche_no_project"))
            return
        from .fiche_dialog import show_fiche_dialog
        show_fiche_dialog(self.get_root(), self.project_root, full_path, self.on_open_in_editor or self.on_file_select)

    def _on_edit_file_clicked(self, full_path: str, popover=None):
        """Bouton « Éditer » du menu contextuel : on_open_in_editor si fourni, sinon on_file_select."""
        if popover:
            popover.popdown()
        cb = self.on_open_in_editor or self.on_file_select
        try:
            cb(Path(full_path))
        except Exception as e:
            self._show_error(tf("widgets/file_panel/selection_menu.py:r:178:29", e))
