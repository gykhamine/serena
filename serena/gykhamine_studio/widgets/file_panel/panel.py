"""panel — panneau explorateur : construction, arbre, surveillance, projet.

Extrait de `widgets/file_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...erreurs import signaler_erreur
from ...i18n import t, tf
from pathlib import Path
from datetime import datetime
import gi
from ...i18n import t, tf
from ...ui_icons import set_glyph, icon_button, resolve, collapse_toggle
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Gdk, Pango
from ...config import global_log, set_margins
from ...async_utils import run_async, StaleGuard
from ...database import load_config, get_recent_projects

from .tree_scan import file_row_props, scan_project_tree, render_tree_text
from ...styles_unifie import fond_survol_arbre
from .file_operations import FileOperationsMixin
from .selection_menu import SelectionMenuMixin
from .search import FileSearchMixin


class FilePanel(FileOperationsMixin, SelectionMenuMixin, FileSearchMixin, Gtk.Box):
    def __init__(self, on_file_select, on_project_select, on_file_created, on_file_imported,
                 event_cb=None, on_forget_project=None, on_open_in_editor=None, on_file_deleted=None, on_open_workdir_project=None, on_update_project=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        # Aucun contenu (arbre de fichiers, barre de navigation, badges...) ne
        # doit jamais déborder visuellement du cadre du panneau, quelle que
        # soit sa largeur une fois redimensionné.
        self.set_overflow(Gtk.Overflow.HIDDEN)
        self.on_file_select = on_file_select
        self.on_project_select = on_project_select
        self.on_file_created = on_file_created
        self.on_file_imported = on_file_imported
        # Callback optionnel on_forget_project() — bouton ⏏️ « Oublier le
        # projet » de la barre de navigation (voir plus bas). Délégué à
        # app.py : seul endroit qui connaît le dossier de travail et le
        # marqueur .gscode_origin, donc seul capable de décider s'il faut
        # aussi supprimer une copie de travail en plus de décharger la vue
        # (voir GykhamineStudioApp._forget_project). None => bouton inactif.
        self.on_forget_project = on_forget_project
        # Callback optionnel on_update_project(Path) — bouton « Mettre à jour le projet » : ouvre le dialogue de mise à jour
        # (même moteur que celui du panneau de contrôle) avec le dossier du projet comme cible. None => bouton inactif.
        self.on_update_project = on_update_project
        self.on_open_workdir_project = on_open_workdir_project  # bouton « Ouvrir un projet du dossier de travail » (workdir/projects)
        # Callback optionnel on_open_in_editor(Path) — bouton « Éditer » du menu contextuel.
        # None => repli sur on_file_select (même effet que le double-clic).
        self.on_open_in_editor = on_open_in_editor
        # Callback optionnel on_file_deleted() — appelé une fois qu'un ou
        # plusieurs chemins de fichiers ont disparu de leur emplacement
        # d'origine (suppression simple/groupée, renommage, déplacement
        # groupé, ou "couper-coller"), pour que l'app retourne à la vue
        # principale (voir GykhamineStudioApp._go_home) au lieu de laisser
        # affichée une vue/un dialogue portant sur un fichier qui vient de
        # disparaître ou de changer de chemin. Jamais appelé pour une
        # création, un import ou un "copier-coller" (rien ne disparaît).
        # None => comportement inchangé.
        self.on_file_deleted = on_file_deleted
        # Callback optionnel event_cb(type, data) — vers app.event_bus.emit,
        # pour notifier les plugins abonnés (poll/webhook) qu'un changement
        # externe est survenu sur le disque. None => comportement inchangé.
        self.event_cb = event_cb
        self.project_root = None
        self.tree_store = Gtk.TreeStore(str, str, bool, bool)  # name, full_path, is_folder, selected
        self.show_hidden = False
        self.clipboard_action = None
        self.clipboard_path = None
        self.watcher = None
        self._tree_path_map = {}  # full_path -> TreePath for smart refresh
        self._hovered_tree_path = None  # Gtk.TreePath survolé (hover manuel, cf. plus bas)

        lbl = Gtk.Label(label=t("widgets/file_panel.py:257:31")); lbl.add_css_class("panel-title"); lbl.set_xalign(0); lbl.set_margin_start(12); lbl.set_margin_top(10); lbl.set_margin_bottom(6)
        self.append(lbl); self.append(Gtk.Separator())
        self.append(self.build_file_search_bar()); self.append(self.file_search_revealer)  # recherche : même principe que celle du panneau de contrôle

        self.stack = Gtk.Stack(); self.stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        
        scroll_files = Gtk.ScrolledWindow(); scroll_files.set_vexpand(True); scroll_files.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        # Overlay désactivé spécifiquement ici (indépendamment du réglage
        # global gtk-overlay-scrolling=True dans app.py) : dans ce panneau
        # étroit, une scrollbar overlay peut flotter par-dessus les lignes
        # du panneau voisin au lieu de rester confinée à sa propre zone.
        # En mode non-overlay, la scrollbar est un élément de mise en page
        # normal (jamais dessiné par-dessus un autre widget) — et comme la
        # CSS la réduit déjà à 0 (taille/marge/opacité), l'espace qu'elle
        # réserve reste nul : invisible ET non chevauchante.
        scroll_files.set_overlay_scrolling(False)
        self.scroll_files = scroll_files
        self.tree_view = Gtk.TreeView(model=self.tree_store, enable_grid_lines=Gtk.TreeViewGridLines.HORIZONTAL); self.tree_view.set_headers_visible(False); self.tree_view.add_css_class("file-tree-view")
        self.tree_view.set_enable_search(True)
        self.tree_view.set_search_column(0)
        self.select_mode = False

        self.select_renderer = Gtk.CellRendererToggle()
        self.select_renderer.connect("toggled", self._on_row_toggled)
        self.select_column = Gtk.TreeViewColumn("", self.select_renderer, active=3)
        self.select_column.set_visible(False)
        self.select_column.set_cell_data_func(self.select_renderer, self._on_select_cell_data)
        self.select_column.set_sizing(Gtk.TreeViewColumnSizing.FIXED)   # case à cocher seule : largeur fixe, jamais élargie par autre chose
        self.select_column.set_fixed_width(40)
        self.tree_view.append_column(self.select_column)

        renderer = Gtk.CellRendererText()
        renderer.set_property("ellipsize", Pango.EllipsizeMode.END)
        column = Gtk.TreeViewColumn(t("widgets/file_panel/panel.py:r:97:36"), renderer, text=0)
        # Sans plafond, la colonne grandit pour épouser le nom le plus long (pas de
        # scrollbar horizontale ici) et peut alors déborder du panneau et casser sa
        # mise en page dès qu'un fichier/dossier a un nom trop long. On fixe un
        # plafond et on laisse l'ellipsize ci-dessus tronquer proprement le texte.
        column.set_sizing(Gtk.TreeViewColumnSizing.GROW_ONLY)
        column.set_max_width(320)
        column.set_cell_data_func(renderer, self._on_tree_cell_data)
        self.tree_view.append_column(column)
        # Flèches de dépliage TOUJOURS dans la colonne du nom. Par défaut GTK les met dans la première colonne VISIBLE : en mode sélection
        # c'était la colonne des cases (élargie par l'indentation des dossiers dépliés), d'où un grand vide entre flèche et nom une fois
        # le mode quitté (suppression de plusieurs fichiers puis retour à la racine).
        self.tree_view.set_expander_column(column)
        self.tree_view.set_tooltip_column(0)
        self.tree_view.connect("row-activated", self._on_row_activated)
        self.gesture_click = Gtk.GestureClick.new(); self.gesture_click.set_button(Gdk.BUTTON_SECONDARY); self.gesture_click.connect("pressed", self._on_right_click)
        self.tree_view.add_controller(self.gesture_click)
        # Clic primaire : en mode sélection, taper n'importe où sur la ligne coche/décoche
        # l'élément (pas besoin de viser la petite case, pratique au doigt comme à la souris).
        self.gesture_select_click = Gtk.GestureClick.new(); self.gesture_select_click.set_button(Gdk.BUTTON_PRIMARY)
        self.gesture_select_click.connect("pressed", self._on_row_left_click)
        self.tree_view.add_controller(self.gesture_select_click)
        # Hover manuel : Gtk.TreeView (widget hérité) ne déclenche pas correctement le
        # pseudo-état CSS ":hover" par ligne comme le fait Gtk.ListBoxRow (utilisé pour
        # "Récents"), donc la règle CSS "treeview.view row:hover" ne s'applique jamais ici.
        # On suit la position de la souris nous-mêmes et on peint le fond de la ligne
        # survolée via "cell-background-rgba" dans _on_tree_cell_data (indépendant du CSS).
        self.motion_controller = Gtk.EventControllerMotion.new()
        self.motion_controller.connect("motion", self._on_tree_motion)
        self.motion_controller.connect("leave", self._on_tree_leave)
        self.tree_view.add_controller(self.motion_controller)
        scroll_files.set_child(self.tree_view)
        
        scroll_projs = Gtk.ScrolledWindow(); scroll_projs.set_vexpand(True); scroll_projs.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll_projs.set_overlay_scrolling(False)  # cf. commentaire sur scroll_files ci-dessus
        self.recent_list = Gtk.ListBox(); self.recent_list.add_css_class("file-list"); self.recent_list.connect("row-activated", self._on_project_selected)
        scroll_projs.set_child(self.recent_list)
        
        self.stack.add_named(scroll_files, "files"); self.stack.add_named(scroll_projs, "recent")
        self.append(self.stack)
        
        # Barre de navigation = matrice de boutons : 5 colonnes x 2 lignes (colonnes homogènes), tous toujours
        # visibles quelle que soit la largeur du panneau, sans jamais déborder de son cadre.
        nav_bar = Gtk.Grid()
        nav_bar.set_column_homogeneous(True)
        nav_bar.set_row_spacing(2)
        nav_bar.set_column_spacing(2)
        nav_bar.set_overflow(Gtk.Overflow.HIDDEN)
        set_margins(nav_bar, 4); nav_bar.set_margin_start(6); nav_bar.set_margin_end(6)
        btn_files = Gtk.Button(icon_name="folder-open-symbolic"); btn_files.set_tooltip_text(t("widgets/file_panel.py:315:71")); btn_files.add_css_class("flat"); btn_files.add_css_class("nav-icon-btn"); btn_files.connect("clicked", lambda *_: self.stack.set_visible_child_name("files"))
        btn_recent = Gtk.Button(icon_name="document-open-recent-symbolic"); btn_recent.set_tooltip_text(t("widgets/file_panel.py:316:73")); btn_recent.add_css_class("flat"); btn_recent.add_css_class("nav-icon-btn"); btn_recent.connect("clicked", lambda *_: self.stack.set_visible_child_name("recent"))
        # 📂 Ouvrir un projet du dossier de travail : sélecteur directement dans <dossier de travail>/projects
        btn_workdir = Gtk.Button(icon_name="folder-symbolic"); btn_workdir.set_tooltip_text(t("app/core.py:ouvrir_projet_workdir")); btn_workdir.add_css_class("flat"); btn_workdir.add_css_class("nav-icon-btn")
        btn_workdir.connect("clicked", lambda *_: self.on_open_workdir_project() if self.on_open_workdir_project else None)
        btn_new = Gtk.Button(icon_name="list-add-symbolic"); btn_new.set_tooltip_text(t("widgets/file_panel.py:317:67")); btn_new.add_css_class("flat"); btn_new.add_css_class("nav-icon-btn"); btn_new.connect("clicked", self._create_new_file)
        btn_import = Gtk.Button(icon_name="document-save-symbolic"); btn_import.set_tooltip_text(t("widgets/file_panel.py:318:73")); btn_import.add_css_class("flat"); btn_import.add_css_class("nav-icon-btn"); btn_import.connect("clicked", self._import_file)
        self.btn_hidden = Gtk.Button(icon_name="view-conceal-symbolic"); self.btn_hidden.set_tooltip_text(t("widgets/file_panel.py:319:83")); self.btn_hidden.add_css_class("flat"); self.btn_hidden.add_css_class("nav-icon-btn"); self.btn_hidden.connect("clicked", self._toggle_hidden_files)
        self.btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic"); self.btn_refresh.set_tooltip_text(t("widgets/file_panel.py:320:85")); self.btn_refresh.add_css_class("flat"); self.btn_refresh.add_css_class("nav-icon-btn"); self.btn_refresh.connect("clicked", self._on_refresh_clicked)
        self.btn_select_mode = Gtk.ToggleButton(icon_name="checkbox-checked-symbolic"); self.btn_select_mode.set_tooltip_text(t("widgets/file_panel.py:321:100")); self.btn_select_mode.add_css_class("flat"); self.btn_select_mode.add_css_class("nav-icon-btn"); self.btn_select_mode.connect("toggled", self._on_select_mode_toggled)
        btn_clean = Gtk.Button(icon_name="edit-clear-symbolic"); btn_clean.set_tooltip_text(t("widgets/file_panel/panel.py:138:93")); btn_clean.add_css_class("flat"); btn_clean.add_css_class("nav-icon-btn"); btn_clean.connect("clicked", self._clean_bak_files)
        # 🐍 Supprime tous les dossiers __pycache__ du projet en un clic (voir _clean_pycache)
        btn_pycache = Gtk.Button(icon_name="edit-delete-symbolic"); btn_pycache.set_tooltip_text(t("widgets/file_panel/panel.py:pycache_tip")); btn_pycache.add_css_class("flat"); btn_pycache.add_css_class("nav-icon-btn"); btn_pycache.connect("clicked", self._clean_pycache)
        # 🌳 Exporte l'arborescence du projet dans filetree.txt (racine du projet)
        btn_export_tree = Gtk.Button(icon_name="document-export-symbolic"); btn_export_tree.set_tooltip_text(t("widgets/file_panel/panel.py:141:99")); btn_export_tree.add_css_class("flat"); btn_export_tree.add_css_class("nav-icon-btn"); btn_export_tree.connect("clicked", self._export_file_tree)
        # ⏏️ « Oublier le projet » : décharge la vue (arbre, onglets, titre de
        # fenêtre...) et, si c'est une copie de travail (dossier de travail,
        # voir _open_project_path/_ORIGIN_MARKER dans app.py), la supprime
        # aussi du disque — jamais l'original s'il a été ouvert ailleurs.
        # Toute la décision/confirmation vit côté app.py (self.on_forget_project),
        # ce panneau ne fait que relayer le clic.
        btn_forget = Gtk.Button( icon_name="media-eject-symbolic")
        btn_forget.set_tooltip_text(t("widgets/file_panel/panel.py:146:37"))
        btn_forget.add_css_class("flat"); btn_forget.add_css_class("nav-icon-btn")
        btn_forget.connect("clicked", lambda *_: self.on_forget_project() if self.on_forget_project else None)
        # Deeper GitHub : envoi de fichiers sur GitHub (fenêtre à part, voir widgets/deeper.py)
        btn_github = icon_button("deeper_github", css_classes=["flat", "nav-icon-btn"])
        btn_github.connect("clicked", self._open_deeper_github)
        # Mettre à jour le projet ouvert (GitHub, .zip ou .gyboard) : même dialogue que le panneau de contrôle, cible = le projet
        btn_update = icon_button("project_update", css_classes=["flat", "nav-icon-btn"])
        btn_update.connect("clicked", self._open_project_update)
        # 🧱 Générer / Compiler (make · cmake) un projet C/C++ (fenêtre à part,
        # voir widgets/native_build_dialog.py)
        btn_build = icon_button("build_native", css_classes=["flat", "nav-icon-btn"])
        btn_build.connect("clicked", self._open_native_build)
        # 🚀 Déployer : compile le projet courant en .so (scripts/compiler_vers_so.py,
        # Nuitka) puis livre un .zip prêt à redéployer (voir widgets/deploy_compile_dialog.py)
        btn_deploy = Gtk.Button(icon_name="package-x-generic-symbolic"); btn_deploy.set_tooltip_text(t("widgets/file_panel/panel.py:168:40")); btn_deploy.add_css_class("flat"); btn_deploy.add_css_class("nav-icon-btn"); btn_deploy.connect("clicked", self._open_deploy_compile)
        # 📖 Livre de docstrings : les docstrings du projet en forme de livre, un clic ouvre le fichier dans l'éditeur (widgets/file_panel/livre_dialog.py)
        btn_livre = Gtk.Button(icon_name="accessories-dictionary-symbolic"); btn_livre.set_tooltip_text(t("widgets/file_panel/panel.py:livre_docstrings")); btn_livre.add_css_class("flat"); btn_livre.add_css_class("nav-icon-btn"); btn_livre.connect("clicked", self._open_livre)
        # 🗂️ Serena Hub : ajoute le dossier deploy/ (hub.json + description.txt) au projet, avant sa mise sur GitHub (voir deploy_hub.py)
        btn_hub_deploy = Gtk.Button(icon_name="folder-download-symbolic"); btn_hub_deploy.set_tooltip_text(t("widgets/file_panel/panel.py:deploy_hub_tip")); btn_hub_deploy.add_css_class("flat"); btn_hub_deploy.add_css_class("nav-icon-btn"); btn_hub_deploy.connect("clicked", self._ajouter_deploy_hub)
        # Créer le dépôt distant du projet ouvert : source au choix (GitHub, GitLab, Gitea…), puis commit et push
        btn_repo = Gtk.Button(icon_name="network-server-symbolic"); btn_repo.set_tooltip_text(t("widgets/create_remote_dialog.py:titre")); btn_repo.add_css_class("flat"); btn_repo.add_css_class("nav-icon-btn"); btn_repo.connect("clicked", self._open_create_repo)
        # Branches, commit, push : la fenêtre « Modifications » du panneau de contrôle, sur le projet ouvert
        btn_branches = Gtk.Button(icon_name="media-playlist-shuffle-symbolic"); btn_branches.set_tooltip_text(t("widgets/git_changes.py:titre")); btn_branches.add_css_class("flat"); btn_branches.add_css_class("nav-icon-btn"); btn_branches.connect("clicked", self._open_branches)
        # Forker un dépôt d'un autre depuis son URL : clone dans les projets, envoi sur mon compte (git_support.forker_depuis_url)
        btn_fork = Gtk.Button(icon_name="emblem-shared-symbolic"); btn_fork.set_tooltip_text(t("serveur_fichiers:page_fork_titre")); btn_fork.add_css_class("flat"); btn_fork.add_css_class("nav-icon-btn"); btn_fork.connect("clicked", self._forker_depot)
        for i, b in enumerate((btn_files, btn_recent, btn_workdir, btn_new, btn_import, self.btn_hidden, self.btn_refresh, self.btn_select_mode, btn_clean, btn_pycache, btn_export_tree, btn_forget, btn_github, btn_build, btn_deploy, btn_update, btn_livre, btn_hub_deploy, btn_repo, btn_branches, btn_fork)):
            nav_bar.attach(b, i % 5, i // 5, 1, 1)
        _arrow = collapse_toggle(nav_bar); _arrow.set_hexpand(True)  # boutons du panneau masqués au démarrage
        self.append(_arrow)
        self.append(nav_bar)

        # Barre d'actions groupées : n'apparaît qu'en mode Sélection (☑️), une fois
        # qu'au moins un fichier/dossier est coché.
        self.bulk_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        set_margins(self.bulk_bar, 6); self.bulk_bar.set_margin_start(8); self.bulk_bar.set_margin_end(8)
        self.bulk_count_label = Gtk.Label(); self.bulk_count_label.add_css_class("dim-label"); self.bulk_count_label.set_hexpand(True); self.bulk_count_label.set_xalign(0)
        btn_bulk_move = Gtk.Button(icon_name="list-add-symbolic"); btn_bulk_move.add_css_class("flat"); btn_bulk_move.add_css_class("nav-icon-btn"); btn_bulk_move.connect("clicked", self._bulk_move)
        btn_bulk_move.set_tooltip_text(t("widgets/file_panel.py:347:42"))
        btn_bulk_delete = Gtk.Button(icon_name="user-trash-symbolic"); btn_bulk_delete.add_css_class("flat"); btn_bulk_delete.add_css_class("nav-icon-btn"); btn_bulk_delete.add_css_class("destructive-action"); btn_bulk_delete.connect("clicked", self._bulk_delete)
        btn_bulk_delete.set_tooltip_text(t("widgets/file_panel.py:348:44"))
        btn_bulk_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_bulk_cancel.set_tooltip_text(t("widgets/file_panel.py:349:83")); btn_bulk_cancel.add_css_class("flat"); btn_bulk_cancel.add_css_class("nav-icon-btn"); btn_bulk_cancel.connect("clicked", lambda *_: self.btn_select_mode.set_active(False))
        self.bulk_bar.append(self.bulk_count_label); self.bulk_bar.append(btn_bulk_move); self.bulk_bar.append(btn_bulk_delete); self.bulk_bar.append(btn_bulk_cancel)
        self.bulk_bar.set_visible(False)
        self.append(self.bulk_bar)

        # Compteur de fichiers/dossiers
        # Deux moitiés égales : fichiers à gauche, dossiers à droite (icône + nombre seulement).
        stats_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, homogeneous=True)
        stats_bar.set_margin_start(12); stats_bar.set_margin_end(12); stats_bar.set_margin_bottom(6)
        def _stat_half(key, halign):
            half = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4, halign=halign)
            icon_name, tip = resolve(key)
            half.set_tooltip_text(tip)
            img = Gtk.Image.new_from_icon_name(icon_name); img.add_css_class("dim-label")
            lbl = Gtk.Label(label="0"); lbl.add_css_class("dim-label")
            half.append(img); half.append(lbl)
            stats_bar.append(half)
            return lbl
        self.stats_files_label = _stat_half("count_files", Gtk.Align.START)
        self.stats_dirs_label = _stat_half("count_dirs", Gtk.Align.END)
        self.append(stats_bar)

        # Raccourci clavier Ctrl+R pour rafraîchir
        key_controller = Gtk.EventControllerKey()
        key_controller.connect("key-pressed", self._on_key_pressed)
        self.add_controller(key_controller)

    def _log_message(self, msg):
        try:
            root = self.get_root()
            if root and hasattr(root, 'terminal_panel'):
                root.terminal_panel._log(msg)
            else:
                self._show_toast(msg)
        except Exception as e:
            global_log(tf("widgets/file_panel/panel.py:log:220:23", type(e).__name__, e))

    def start_watcher(self, root_path):
        if self.watcher: 
            self.watcher.stop()
            self.watcher = None
        if root_path:
            try:
                from ...watcher import FileWatcher
                self.watcher = FileWatcher(root_path, self._refresh_tree_idle)
                self.watcher.start()
            except Exception as e:
                self._log_message(tf("widgets/file_panel/panel.py:g:229:34", e))

    def _retract_files(self, *_):
        """Fin d'une action des boutons du panneau fichiers : retour à l'interface principale (colonne repliée), comme la
        suppression. Planifié (idle), jamais si un dialogue ou une autre vue est au premier plan (garde de _retract_origin)."""
        try:
            from ...config import _STACK_HOST
            app = _STACK_HOST.get("app")
            if app is not None:
                GLib.idle_add(lambda: app._retract_origin("filepanel") and False)
        except Exception:
            signaler_erreur()

    def _refresh_tree_idle(self):
        GLib.idle_add(self._refresh_tree)
        if self.event_cb:
            try:
                self.event_cb("file.changed", {"project": str(self.project_root) if self.project_root else None})
            except Exception:
                signaler_erreur()

    def _on_refresh_clicked(self, *_):
        """Rafraîchit manuellement l'arbre de fichiers via le bouton 🔄."""
        if not self.project_root:
            self._show_toast(t("widgets/file_panel/panel.py:213:30"))
            self._retract_files()
            return
        self._refresh_tree()
        now_str = datetime.now().strftime("%H:%M:%S")
        self.btn_refresh.set_tooltip_text(tf("widgets/file_panel.py:397:44", now_str))
        self._show_toast(t("widgets/file_panel/panel.py:218:26"))
        self._retract_files()

    def _open_deeper_github(self, *_):
        from ..deeper import open_deeper_github
        from .retract import retracter_a_la_fermeture
        win = open_deeper_github(self.get_root(), lambda: self.project_root)
        if win is not None and not getattr(win, "_gy_fp_retract", False):   # fermé = explorateur replié (une seule fois par fenêtre)
            win._gy_fp_retract = True; retracter_a_la_fermeture(win)

    def _open_native_build(self, *_):
        if not self.project_root:
            self._show_toast(t("widgets/file_panel/panel.py:213:30"))
            self._retract_files()
            return
        from ..native_build_dialog import NativeBuildDialog
        from .retract import retracter_a_la_fermeture
        retracter_a_la_fermeture(NativeBuildDialog(self.get_root(), self.project_root, log_callback=self._log_message)).present()  # fermé = explorateur replié

    def _open_project_update(self, *_):
        """Bouton « Mettre à jour le projet » : relaie vers l'app, qui ouvre le dialogue de mise à jour sur le dossier du projet."""
        if not self.project_root:
            self._show_toast(t("widgets/file_panel/panel.py:213:30"))
            self._retract_files()
            return
        if self.on_update_project:
            self.on_update_project(self.project_root)

    def _log_depuis_fil(self, msg):
        """Journal appelable depuis un fil de travail git : GTK n'est touché que par la boucle principale."""
        GLib.idle_add(lambda: self._log_message(msg) and False)

    def _open_branches(self, *_):
        if not self.project_root:
            self._show_toast(t("widgets/file_panel/panel.py:213:30"))
            self._retract_files()
            return
        from types import SimpleNamespace
        from ..git_changes import open_git_changes
        open_git_changes(SimpleNamespace(get_root=self.get_root, get_project_root=lambda: self.project_root,
                                         terminal=SimpleNamespace(_log=self._log_depuis_fil)))

    def _forker_depot(self, *_):
        import shutil, threading
        from ... import git_support
        from ...config import work_subdir
        git = shutil.which("git") or "git"
        comptes = list(dict.fromkeys(h for h, _u in git_support.list_logins()))
        if not comptes:
            self._show_toast(t("serveur_fichiers:page_depot_sans_login"))
            return
        dlg = Adw.MessageDialog(transient_for=self.get_root(), heading=t("serveur_fichiers:page_fork_titre"))
        champs = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        url, nom = Gtk.Entry(), Gtk.Entry()
        hote = Gtk.DropDown.new_from_strings(comptes)
        prive = Gtk.CheckButton(label=t("serveur_fichiers:page_fork_prive"), active=True)
        for cle_texte, champ in (("page_fork_url", url), ("page_fork_nom", nom), ("page_fork_hote", hote)):
            champs.append(Gtk.Label(label=t("serveur_fichiers:" + cle_texte), xalign=0, wrap=True))
            champs.append(champ)
        champs.append(prive)
        dlg.set_extra_child(champs)
        dlg.add_response("non", t("widgets/create_remote_dialog.py:annuler"))
        dlg.add_response("oui", t("serveur_fichiers:page_fork_bouton"))

        def fini(cle, cible, texte):
            self._show_toast(texte)
            app = self.get_root().get_application() if self.get_root() else None
            if app and cible and cle in ("ok", "sans_envoi"):
                app._open_project_path(Path(cible))     # le projet cloné s'ouvre : on peut travailler

        def travail(demande):
            cle, cible = "", ""
            try:
                cle, cible, web = git_support.forker_depuis_url(git, *demande, log=self._log_depuis_fil)
                texte = t("widgets/create_remote_dialog.py:" + cle) if cle.startswith("err_") else tf("serveur_fichiers:page_fork_" + {"url": "url_refusee", "nom": "nom_refuse"}.get(cle, cle), web or cible)
            except Exception:
                signaler_erreur()
                texte = t("widgets/create_remote_dialog.py:err_other")
            self._log_depuis_fil(texte)
            GLib.idle_add(lambda: fini(cle, cible, texte) and False)

        def reponse(_d, choix):
            if choix == "oui":
                demande = (url.get_text(), work_subdir("projects"), comptes[hote.get_selected()], nom.get_text(), prive.get_active())
                threading.Thread(target=travail, args=(demande,), daemon=True).start()
        dlg.connect("response", reponse)
        dlg.present()

    def _open_create_repo(self, *_):
        """Même fenêtre que le panneau de contrôle (widgets/create_remote_dialog.py). Projet déjà relié à « origin » : rien n'est remplacé."""
        if not self.project_root:
            self._show_toast(t("widgets/file_panel/panel.py:213:30"))
            self._retract_files()
            return
        import shutil
        from ... import git_support
        from ..create_remote_dialog import show_create_remote_dialog
        from .retract import retracter_a_la_fermeture
        git, root = shutil.which("git") or "git", str(self.project_root)
        if git_support.in_repo(root) and "origin" in git_support.run(git, root, ["remote"])[1].split():
            self._show_toast(t("serveur_fichiers:page_depot_lie"))
            return
        retracter_a_la_fermeture(show_create_remote_dialog(self.get_root(), git, root, self._log_depuis_fil,
                                                           lambda _ok, texte: self._show_toast(texte)))

    def _open_livre(self, *_):
        if not self.project_root:
            self._show_toast(t("widgets/file_panel/panel.py:213:30"))
            self._retract_files()
            return
        from .livre_dialog import show_livre_dialog
        show_livre_dialog(self.get_root(), self.project_root, self.on_open_in_editor or self.on_file_select)

    def _ajouter_deploy_hub(self, *_):
        """Ajoute <projet>/deploy/ (fiche du Serena Hub) : hub.json pré-rempli + description.txt, sans rien écraser (deploy_hub.py).
        hub.json s'ouvre ensuite dans l'éditeur pour être configuré ; logo.png et captures se déposent à la main dans deploy/."""
        if not self.project_root:
            self._show_toast(t("widgets/file_panel/panel.py:213:30"))
            self._retract_files()
            return
        from ... import authors, deploy_hub
        profil = authors.charger()
        authors.ajouter_au_projet(self.project_root, profil)
        try:
            res = deploy_hub.creer(self.project_root, authors.nom_complet(profil))
        except (OSError, ValueError) as e:
            self._show_toast(tf("widgets/file_panel/panel.py:deploy_hub_erreur", e))
            return
        self._refresh_tree()
        if res["crees"]:
            self._show_toast(tf("widgets/file_panel/panel.py:deploy_hub_ok", ", ".join(res["crees"])))
        else:
            self._show_toast(t("widgets/file_panel/panel.py:deploy_hub_deja"))
        if res["ignore"]:
            self._show_toast(t("widgets/file_panel/panel.py:deploy_hub_gitignore"))
        cible = res["dossier"] / "hub.json"
        if cible.is_file():
            (self.on_open_in_editor or self.on_file_select)(cible)

    def _open_deploy_compile(self, *_):
        if not self.project_root:
            self._show_toast(t("widgets/file_panel/panel.py:213:30"))
            self._retract_files()
            return
        from ..deploy_compile_dialog import DeployCompileDialog
        from .retract import retracter_a_la_fermeture
        retracter_a_la_fermeture(DeployCompileDialog(self.get_root(), self.project_root)).present()  # fermé = explorateur replié

    def _clean_pycache(self, *_):
        """Supprime tous les dossiers __pycache__ du projet (bouton 🐍), à tous les niveaux.

        Parcours et suppressions sur un thread d'arrière-plan (run_async), comme _clean_bak_files ; on ne descend pas dans .git, node_modules
        ni les environnements virtuels (.venv, venv), qui ne font pas partie du code du projet."""
        if not self.project_root:
            self._show_toast(t("widgets/file_panel/panel.py:232:30"))
            self._retract_files()
            return
        root = self.project_root

        def _work():
            import os, shutil
            found = []
            for cur, dirs, _files in os.walk(root):
                dirs[:] = [d for d in dirs if d not in (".git", "node_modules", ".venv", "venv")]
                if "__pycache__" in dirs:
                    found.append(os.path.join(cur, "__pycache__")); dirs.remove("__pycache__")
            errors = 0
            for d in found:
                try:
                    shutil.rmtree(d)
                except Exception:
                    errors += 1
            return found, errors

        def _on_done(result):
            found, errors = result
            if not found:
                self._show_toast(t("widgets/file_panel/panel.py:pycache_none"))
            else:
                self._show_toast(tf("widgets/file_panel/panel.py:pycache_done", len(found) - errors, len(found)))
                self._refresh_tree()
            self._retract_files()

        run_async(_work, on_done=_on_done)  # une erreur inattendue est journalisée par run_async

    def _clean_bak_files(self, *_):
        """Supprime tous les fichiers .bak du projet (bouton 🧹).

        Le parcours récursif (rglob) et les suppressions elles-mêmes sont
        coûteux sur un gros projet — lancés sur un thread d'arrière-plan
        (async_utils.run_async) pour ne jamais geler l'interface, sur le
        même principe que _refresh_tree ci-dessus."""
        if not self.project_root:
            self._show_toast(t("widgets/file_panel/panel.py:232:30"))
            self._retract_files()
            return
        root = self.project_root

        def _work():
            bak_files = list(root.rglob("*.bak"))
            errors = 0
            for f in bak_files:
                try:
                    f.unlink()
                except Exception:
                    errors += 1
            return bak_files, errors

        def _on_done(result):
            bak_files, errors = result
            if not bak_files:
                self._show_toast(t("widgets/file_panel/panel.py:249:34"))
                self._retract_files()
                return
            deleted = len(bak_files) - errors
            self._show_toast(tf("widgets/file_panel/panel.py:253:31", deleted, len(bak_files)))
            self._refresh_tree()
            self._retract_files()

        def _on_error(exc):
            self._log_message(tf("widgets/file_panel/panel.py:g:292:30", exc))
            self._retract_files()

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _export_file_tree(self, *_):
        """Exporte l'arborescence du projet dans filetree.txt, placé directement
        à la racine du projet (bouton 🌳 de la barre de navigation).

        Le parcours récursif (scan_project_tree, même fonction que l'arbre
        affiché à l'écran) et l'écriture du fichier tournent sur un thread
        d'arrière-plan (async_utils.run_async) pour ne jamais geler
        l'interface sur un gros projet — même principe que _clean_bak_files
        ci-dessus."""
        if not self.project_root:
            self._show_toast(t("widgets/file_panel/panel.py:232:30"))
            self._retract_files()
            return
        root = self.project_root
        show_hidden = self.show_hidden

        def _work():
            nodes = scan_project_tree(root, show_hidden)
            text = render_tree_text(root.name, nodes)
            target = root / "filetree.txt"
            target.write_text(text, encoding="utf-8")
            return target

        def _on_done(target):
            self._show_toast(tf("widgets/file_panel/panel.py:255:31", target.name))
            self._refresh_tree()
            self._retract_files()

        def _on_error(exc):
            self._log_message(tf("widgets/file_panel/panel.py:g:323:30", exc))
            self._retract_files()

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _on_key_pressed(self, controller, keyval, keycode, state):
        """Raccourcis clavier du panneau fichiers :
        - Ctrl+R : rafraîchir
        - Suppr  : supprimer l'élément sous le curseur clavier (haut/bas/gauche/
                   droite naviguent déjà nativement dans le Gtk.TreeView, tout
                   comme Entrée qui déclenche row-activated → ouverture)
        - F2     : renommer l'élément sous le curseur clavier
        Permet de piloter l'explorateur entièrement au clavier, sans souris."""
        if keyval == Gdk.KEY_r and (state & Gdk.ModifierType.CONTROL_MASK):
            self._on_refresh_clicked()
            return True
        if keyval in (Gdk.KEY_Delete, Gdk.KEY_KP_Delete):
            item = self._get_cursor_item()
            if item:
                full_path, name, is_folder = item
                self._delete_item(full_path, name, is_folder, None)
            return True
        if keyval == Gdk.KEY_F2:
            item = self._get_cursor_item()
            if item:
                full_path, name, is_folder = item
                self._rename_item(full_path, name, is_folder, None)
            return True
        return False

    def _get_cursor_item(self):
        """Retourne (full_path, name, is_folder) de la ligne actuellement sous
        le curseur clavier du Gtk.TreeView (déplacé par les flèches haut/bas),
        ou None si aucune ligne n'a le focus clavier."""
        path, _column = self.tree_view.get_cursor()
        if path is None:
            return None
        try:
            it = self.tree_store.get_iter(path)
        except Exception:
            return None
        name = self.tree_store.get_value(it, 0)
        full_path = self.tree_store.get_value(it, 1)
        is_folder = self.tree_store.get_value(it, 2)
        return full_path, name, is_folder

    def _update_stats_label(self):
        """Met à jour le compteur de fichiers/dossiers en bas du panneau."""
        n_files = 0
        n_dirs = 0
        def count(model, path, tree_iter, data):
            nonlocal n_files, n_dirs
            if model.get_value(tree_iter, 2):
                n_dirs += 1
            else:
                n_files += 1
            return False
        self.tree_store.foreach(count, None)
        self.stats_files_label.set_text(str(n_files))
        self.stats_dirs_label.set_text(str(n_dirs))

    def _refresh_tree(self):
        """Rafraîchissement intelligent : preserve expansion state, sélection et position de scroll.

        Le parcours récursif du disque (self._scan_tree) est la partie
        coûteuse sur un gros projet — lancé sur un thread d'arrière-plan
        (async_utils.run_async) pour ne jamais geler l'interface pendant
        un rafraîchissement (watcher déclenché en continu, clic sur 🔄...).
        Seule la construction du Gtk.TreeStore à partir du résultat (déjà
        collecté, aucune I/O restante) reste sur le thread principal, seul
        endroit où GTK peut être touché sans risque."""
        if not self.project_root:
            return

        # Save expansion state
        expanded_paths = set()
        def save_expansion(model, path, tree_iter, data):
            if self.tree_view.row_expanded(path):
                expanded_paths.add(model.get_value(tree_iter, 1))
            return False
        self.tree_store.foreach(save_expansion, None)

        # Save current selection (full paths) and scroll position
        selected_paths = {fp for fp, _, _ in self._get_selected_paths()}
        vadjustment = self.scroll_files.get_vadjustment()
        scroll_value = vadjustment.get_value() if vadjustment else None

        root = self.project_root
        show_hidden = self.show_hidden
        prev_guard = getattr(self, "_tree_scan_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()  # un scan précédent encore en vol devient obsolète
        guard = StaleGuard()
        self._tree_scan_guard = guard

        def _work():
            return self._scan_tree(root, show_hidden)

        def _on_done(scan_result):
            # Une autre demande de rafraîchissement (ou un changement de
            # projet) a pris le relais entre-temps : ce résultat est
            # obsolète, on l'ignore plutôt que d'écraser l'état courant.
            if guard.stale or self.project_root != root:
                return

            self.tree_store.clear()
            self._tree_path_map.clear()
            try:
                self._populate_tree_from_scan(scan_result, None)
            except Exception as e:
                self._log_message(tf("widgets/file_panel/panel.py:g:432:34", e))

            # Restore expansion state
            def restore_expansion(model, path, tree_iter, data):
                fp = model.get_value(tree_iter, 1)
                if fp in expanded_paths:
                    self.tree_view.expand_row(path, False)
                return False
            self.tree_store.foreach(restore_expansion, None)

            # Restore selection (cases cochées en mode sélection)
            if selected_paths:
                def restore_selection(model, path, tree_iter, data):
                    if model.get_value(tree_iter, 1) in selected_paths:
                        model.set_value(tree_iter, 3, True)
                    return False
                self.tree_store.foreach(restore_selection, None)
                self._update_bulk_bar()

            # Restore scroll position (après layout, sinon la valeur est ignorée)
            if scroll_value is not None:
                def _restore_scroll():
                    adj = self.scroll_files.get_vadjustment()
                    if adj: adj.set_value(min(scroll_value, adj.get_upper()))
                    return False
                GLib.idle_add(_restore_scroll)

            self._realign_tree_columns()
            self._update_stats_label()

        def _on_error(exc):
            if guard.stale:
                return
            self._log_message(tf("widgets/file_panel/panel.py:g:464:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _toggle_hidden_files(self, *_):
        self.show_hidden = not self.show_hidden
        if self.show_hidden: 
            set_glyph(self.btn_hidden, "👁")
            self.btn_hidden.set_tooltip_text(t("widgets/file_panel.py:512:46"))
        else: 
            set_glyph(self.btn_hidden, "🙈")
            self.btn_hidden.set_tooltip_text(t("widgets/file_panel.py:515:46"))
        
        if self.project_root: 
            self.load_project(self.project_root, load_config())
        self._retract_files()

    def _on_tree_cell_data(self, column, cell, model, tree_iter, data):
        name = model.get_value(tree_iter, 0); is_folder = model.get_value(tree_iter, 2)
        try:
            selectionne = self.tree_view.get_selection().iter_is_selected(tree_iter)
        except Exception:  # noqa: BLE001 — jamais bloquer le rendu d'une ligne
            selectionne = False
        text, bold, color = file_row_props(name, is_folder, selectionne)
        cell.set_property("weight", Pango.Weight.BOLD if bold else Pango.Weight.NORMAL)
        cell.set_property("text", text)
        cell.set_property("foreground", color)

        # Surbrillance de la ligne survolée (hover manuel, cf. commentaire sur
        # motion_controller plus haut) : on compare le chemin de cette ligne à celui
        # actuellement survolé et on peint (ou pas) le fond en conséquence.
        is_hovered = (
            self._hovered_tree_path is not None
            and model.get_path(tree_iter).compare(self._hovered_tree_path) == 0
        )
        if is_hovered:
            rgba = Gdk.RGBA(); rgba.parse(fond_survol_arbre())
            cell.set_property("cell-background-rgba", rgba)
        else:
            cell.set_property("cell-background-set", False)

    def _on_select_cell_data(self, column, cell, model, tree_iter, data):
        """Applique la même surbrillance de survol à la case à cocher du mode sélection,
        pour que toute la ligne (pas juste la colonne texte) réagisse au hover."""
        is_hovered = (
            self._hovered_tree_path is not None
            and model.get_path(tree_iter).compare(self._hovered_tree_path) == 0
        )
        if is_hovered:
            rgba = Gdk.RGBA(); rgba.parse(fond_survol_arbre())
            cell.set_property("cell-background-rgba", rgba)
        else:
            cell.set_property("cell-background-set", False)

    def _on_tree_motion(self, controller, x, y):
        """Détermine la ligne sous le curseur et redessine si elle a changé (hover manuel,
        cf. commentaire sur self.motion_controller à la création du TreeView)."""
        # PyGObject peut retourner soit (path, col, cx, cy), soit (True, path, col, cx, cy)
        # selon la version, ou None si le point ne touche aucune ligne : on gère les deux.
        result = self.tree_view.get_path_at_pos(int(x), int(y))
        new_path = None
        if result:
            first = result[0]
            if isinstance(first, bool):
                new_path = result[1] if first else None
            else:
                new_path = first
        old_path = self._hovered_tree_path
        if (old_path is None) != (new_path is None) or (
            old_path is not None and new_path is not None and old_path.compare(new_path) != 0
        ):
            self._hovered_tree_path = new_path
            self.tree_view.queue_draw()

    def _on_tree_leave(self, controller):
        if self._hovered_tree_path is not None:
            self._hovered_tree_path = None
            self.tree_view.queue_draw()

    def _on_row_activated(self, treeview, path, column):
        if self.select_mode:
            self._toggle_row_at_path(path)
            return
        model = treeview.get_model(); tree_iter = model.get_iter(path); full_path = model.get_value(tree_iter, 1); is_folder = model.get_value(tree_iter, 2)
        if is_folder:
            if treeview.row_expanded(path): treeview.collapse_row(path)
            else: treeview.expand_row(path, False)
        else:
            if Path(full_path).exists(): self.on_file_select(Path(full_path))

    def load_project(self, root: Path, config: dict):
        self.project_root = root
        self.tree_store.clear()
        self._tree_path_map.clear()

        # Scan disque en arrière-plan (voir _refresh_tree) — un gros projet
        # ne doit pas geler l'interface le temps de l'ouvrir.
        prev_guard = getattr(self, "_tree_scan_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._tree_scan_guard = guard
        show_hidden = self.show_hidden

        def _work():
            return self._scan_tree(root, show_hidden)

        def _on_done(scan_result):
            if guard.stale or self.project_root != root:
                return
            try:
                self._populate_tree_from_scan(scan_result, None)
                self._realign_tree_columns()
                self._load_recent_projects(config)
                self.start_watcher(root)
                self._update_stats_label()
            except Exception as e:
                self._log_message(tf("widgets/file_panel/panel.py:g:575:34", e))

        def _on_error(exc):
            if guard.stale:
                return
            self._log_message(tf("widgets/file_panel/panel.py:g:580:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def unload_project(self):
        """Décharge le projet affiché (bouton ⏏️ « Oublier le projet ») :
        arrête le watcher, vide l'arbre, repasse project_root à None.
        Ne touche à AUCUN fichier sur disque — voir
        GykhamineStudioApp._forget_project, seul endroit qui décide (et
        exécute) la suppression éventuelle d'une copie de travail."""
        if self.watcher:
            self.watcher.stop()
            self.watcher = None
        self.project_root = None
        self.tree_store.clear()
        self._tree_path_map.clear()
        self._update_stats_label()
        try:
            self._load_recent_projects(load_config())
        except Exception:
            signaler_erreur()

    def _scan_tree(self, directory: Path, show_hidden: bool) -> list:
        """Délègue à scan_project_tree (source unique, partagée avec Deeper)."""
        return scan_project_tree(directory, show_hidden)

    def _realign_tree_columns(self):
        """Recalcule la largeur des colonnes de l'arbre (la colonne du nom est en GROW_ONLY : sans cela elle garde la largeur atteinte pendant
        l'exploration ou le mode sélection). Exécuté une fois la mise en page faite ; jamais d'exception."""
        def _do():
            try:
                self.tree_view.columns_autosize()
            except Exception:
                signaler_erreur()
            return False
        GLib.idle_add(_do)

    def _populate_tree_from_scan(self, nodes: list, parent_iter):
        """Remplit self.tree_store (GTK, thread principal uniquement) à
        partir du résultat déjà collecté par _scan_tree() — aucune I/O
        disque restante ici, donc rapide même pour un grand projet."""
        for node in nodes:
            new_iter = self.tree_store.append(
                parent_iter, [node["name"], node["path"], node["is_folder"], False])
            self._tree_path_map[node["path"]] = new_iter
            if node["is_folder"] and node["children"]:
                self._populate_tree_from_scan(node["children"], new_iter)

    def get_file_path(self, file_name: str):
        """Retrouve le chemin complet d'un fichier par son nom."""
        for full_path, tree_iter in self._tree_path_map.items():
            if Path(full_path).name == file_name:
                return Path(full_path)
        return None

    def _load_recent_projects(self, config):
        while child := self.recent_list.get_first_child(): 
            self.recent_list.remove(child)
            
        for proj_path in get_recent_projects(config):
            path = Path(proj_path)
            if path.exists():
                row = Gtk.ListBoxRow()
                row._project_path = path
                
                lbl = Gtk.Label(label=tf("widgets/file_panel.py:680:40", path.name, path.parent))
                lbl.set_xalign(0)
                lbl.set_margin_start(16)
                lbl.set_margin_top(6)
                lbl.set_margin_bottom(6)
                lbl.set_ellipsize(Pango.EllipsizeMode.END)
                lbl.set_max_width_chars(35)
                lbl.add_css_class("file-item")
                
                row.set_child(lbl)
                self.recent_list.append(row)

    def _on_project_selected(self, lb, row):
        if hasattr(row, "_project_path"): self.on_project_select(row._project_path)

    def _show_error(self, msg: str):
        from ...notifications import notifier
        root = self.get_root()
        notifier(f"{msg}", root.get_child() if root and hasattr(root.get_child(), "add_toast") else None)

    def _show_toast(self, msg: str):
        from ...notifications import notifier
        root = self.get_root()
        notifier(msg, root.get_child() if root and hasattr(root.get_child(), "add_toast") else None)


# Tout ce que le panneau ouvre (dialogue, sélecteur natif, fiche, livre, build, déploiement…) le désigne comme ORIGINE : à la fin de
# l'interaction (fermeture ou annulation) l'explorateur se replie — voir retract.py. Un seul endroit, aucune méthode à retoucher.
from .retract import origine as _origine
for _nom in ("_create_new_file", "_show_import_folders", "_show_import_dialog", "_on_import_files_selected", "_show_import_dest_dialog",
             "_bulk_delete", "_bulk_move", "_on_bulk_move_dest", "_create_file_in_dir", "_rename_item", "_delete_item",
             "_show_open_with_dialog", "_on_fiche_clicked", "_open_deeper_github", "_open_native_build", "_open_livre",
             "_open_deploy_compile", "_ajouter_deploy_hub", "_open_create_repo", "_open_branches", "_forker_depot"):
    setattr(FilePanel, _nom, _origine(getattr(FilePanel, _nom)))
