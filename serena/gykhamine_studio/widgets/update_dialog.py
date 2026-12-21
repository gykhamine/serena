"""Dialog de mise à jour .gyboard / .zip — Serena
======================================================
Deux onglets (plus « Installation » hors mode projet) :
  • Fichier .gyboard / .zip — choisir un fichier local (.gyboard OU .zip,
                            chiffré via gyboard.encrypt_file ou en clair), entrer
                            le mot de passe si chiffré, voir le diff, appliquer.
                            Le moteur (gyboard.py/updater.py) ne se fie jamais à
                            l'extension : is_encrypted() regarde le CONTENU
                            (ZIP valide ou non), donc un .zip chiffré ou un
                            .gyboard en clair fonctionnent tout aussi bien.
  • GitHub               — saisir l'URL du dépôt + branche, voir le diff, appliquer

Flow :
  1. Choisir la source (fichier ou GitHub) → "Analyser"
  2. Le moteur (updater.py) calcule le diff en thread
  3. Un TreeView affiche le résumé : ajouts, mises à jour, suppressions, conservés
  4. "Appliquer la mise à jour" lance l'application en thread avec barre de progression
  5. Résumé final + fermeture

Installation initiale :
  Depuis le même dialog, onglet « Installation » : choisir le dossier cible,
  extraire, mémoriser le chemin dans config.

Éléments absents de la source :
  Sous le tableau des différences, les éléments du dossier mis à jour qui ne sont pas dans la source (un dossier absent = UNE ligne) ont deux cases :
  « Supprimer » (copie dans .gyboard_corbeille d'abord) et « Omettre » (oublié volontairement, mémorisé par dossier : ni supprimé, ni écrasé, et le
  contenu de la source n'y entre jamais). Par défaut rien n'est touché. Voir widgets/orphan_choice.py et maj_choix.py.

Mode projet (target_dir) :
  Le gestionnaire de fichiers ouvre ce même dialog avec le dossier du projet
  comme cible : mêmes onglets de mise à jour, même moteur (updater.py), dossier
  cible pré-rempli, onglet d'installation masqué, et le dossier d'installation
  de Serena mémorisé dans la config n'est jamais modifié.
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t
from ..ui_icons import tab_label_box
import threading
from pathlib import Path

import gi
from ..i18n import tf
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Gio

from ..config import global_log, set_margins, enable_window_controls, work_subdir
from ..async_utils import run_async, StaleGuard
from ..database import load_config, save_config
from .. import gyboard, maj_choix, updater
from .orphan_choice import OrphanChoice, bouton_omis, confirmer_suppression, monter_onglet, sauver_omis


# ── Constante de config pour le dossier d'installation ───────────────────────
INSTALL_DIR_KEY = "gyboard_install_dir"
INSTALL_PASS_KEY = "gyboard_install_password"   # jamais stocké en clair réellement, placeholder


class UpdateDialog(Gtk.Dialog):
    """Dialog principal de mise à jour / installation .gyboard."""

    def __init__(self, parent: Gtk.Window, config: dict, on_installed=None, target_dir=None):
        super().__init__(title=t("widgets/update_dialog.py:title_project" if target_dir else "widgets/update_dialog.py:42:32"),
                         transient_for=parent)
        self.config      = config
        self._target     = Path(target_dir) if target_dir else None   # mode projet : dossier du projet à mettre à jour
        self.on_installed = on_installed   # callback(install_dir: Path) après install/update
        self.set_default_size(820, 720)
        enable_window_controls(self, t("widgets/update_dialog.py:r:56:37"))

        content = self.get_content_area()
        content.set_spacing(0)

        # ── Notebook ──
        self._nb = Gtk.Notebook()
        self._nb.set_vexpand(True)
        set_margins(self._nb, 0)
        content.append(self._nb)

        self._build_gyboard_tab()
        self._build_github_tab()
        if not self._target:   # l'installation initiale concerne Serena, pas un projet déjà ouvert
            self._build_install_tab()
        if self._target:   # mode projet : la cible est imposée (dossier du projet / de travail), seule la SOURCE se choisit
            for e, b in ((self._gb_dst_entry, self._gb_dst_btn), (self._gh_dst_entry, self._gh_dst_btn)):
                e.set_editable(False); e.set_can_focus(False); b.set_visible(False)

        # ── Journal : son propre onglet (plus de zone écrasée en bas par le défilement) ; seule la barre de progression reste sous les onglets ──
        self._progress = Gtk.ProgressBar()
        self._progress.set_visible(False)
        set_margins(self._progress, 8)
        content.append(self._progress)

        self._log_store = Gtk.ListStore(str)
        self._log_view  = Gtk.TreeView(model=self._log_store, enable_grid_lines=Gtk.TreeViewGridLines.HORIZONTAL)
        self._log_view.set_headers_visible(False)
        self._log_view.append_column(
            Gtk.TreeViewColumn("", Gtk.CellRendererText(), text=0))
        sw_log = Gtk.ScrolledWindow()
        sw_log.set_vexpand(True)
        sw_log.set_hexpand(True)
        sw_log.set_child(self._log_view)
        self._log_tab_lbl = Gtk.Label(label=t("widgets/update_dialog.py:tab_log"))
        self._log_page = sw_log
        self._nb.append_page(sw_log, self._log_tab_lbl)
        self._nb.connect("switch-page", self._on_switch_page)

        self.present()

    # ─────────────────────────────────────────────────────────────────────────
    # Onglet 1 — Mise à jour depuis fichier .gyboard
    # ─────────────────────────────────────────────────────────────────────────

    def _build_gyboard_tab(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 12)

        # Source : sélecteur de fichier .gyboard
        row_src = Gtk.Box(spacing=8)
        lbl = Gtk.Label(label=t("widgets/update_dialog.py:lbl_src")); lbl.set_xalign(0)
        lbl.set_width_chars(18)
        self._gb_path_entry = Gtk.Entry()
        self._gb_path_entry.set_hexpand(True)
        self._gb_path_entry.set_placeholder_text(t("widgets/update_dialog.py:ph_src"))
        btn_browse = Gtk.Button(icon_name="view-more-symbolic")
        btn_browse.set_tooltip_text(t("widgets/update_dialog.py:98:39"))
        btn_browse.connect("clicked", self._browse_gyboard)
        btn_browse_dir = Gtk.Button(icon_name="folder-open-symbolic")   # dossier comme source, comme la mise à jour de Serena
        btn_browse_dir.set_tooltip_text(t("widgets/update_dialog.py:tip_browse_src_dir"))
        btn_browse_dir.connect("clicked", self._browse_gyboard_dir)
        row_src.append(lbl); row_src.append(self._gb_path_entry); row_src.append(btn_browse); row_src.append(btn_browse_dir)
        box.append(row_src)

        # Mot de passe (si chiffré)
        row_pass = Gtk.Box(spacing=8)
        lbl2 = Gtk.Label(label=t("widgets/update_dialog.py:105:32")); lbl2.set_xalign(0)
        lbl2.set_width_chars(18)
        self._gb_pass_entry = Gtk.PasswordEntry()
        self._gb_pass_entry.set_hexpand(True)
        self._gb_pass_entry.set_show_peek_icon(True)
        self._gb_pass_entry.set_tooltip_text(t("widgets/update_dialog.py:110:46"))
        row_pass.append(lbl2); row_pass.append(self._gb_pass_entry)
        box.append(row_pass)

        # Dossier d'installation cible
        row_dst = Gtk.Box(spacing=8)
        lbl3 = Gtk.Label(label=t("widgets/update_dialog.py:116:32")); lbl3.set_xalign(0)
        lbl3.set_width_chars(18)
        self._gb_dst_entry = Gtk.Entry()
        self._gb_dst_entry.set_hexpand(True)
        self._gb_dst_entry.set_text(self._default_dst())
        self._gb_dst_entry.set_placeholder_text(t("widgets/update_dialog.py:121:49"))
        btn_dst = Gtk.Button(icon_name="folder-open-symbolic")
        btn_dst.set_tooltip_text(t("widgets/update_dialog.py:tip_browse_dst"))
        btn_dst.connect("clicked", self._browse_install_dir_gb)
        self._gb_dst_btn = btn_dst
        row_dst.append(lbl3); row_dst.append(self._gb_dst_entry); row_dst.append(btn_dst)
        box.append(row_dst)

        # Boutons Analyser
        btn_row = Gtk.Box(spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_row.append(bouton_omis(self, self.config, lambda: Path(self._gb_dst_entry.get_text().strip() or ".")))
        btn_diff = Gtk.Button(icon_name="list-add-symbolic")
        btn_diff.set_tooltip_text(t("widgets/update_dialog.py:130:37"))
        btn_diff.add_css_class("suggested-action")
        btn_diff.connect("clicked", self._diff_gyboard)
        btn_row.append(btn_diff)
        box.append(btn_row)

        # TreeView diff
        self._gb_diff_store, self._gb_diff_view = self._make_diff_tree()
        sw = Gtk.ScrolledWindow(); sw.set_vexpand(True); sw.set_child(self._gb_diff_view)
        # Deux sous-onglets pleine place : les modifications, puis les éléments absents de la source (Supprimer / Omettre)
        sub = Gtk.Notebook(); sub.set_vexpand(True)
        sub.append_page(sw, tab_label_box("view-list-symbolic", t("widgets/update_dialog.py:tab_changes")))
        self._gb_orph = OrphanChoice(".gyboard_corbeille")
        monter_onglet(sub, self._gb_orph)
        box.append(sub)

        # Bouton Appliquer
        apply_row = Gtk.Box(spacing=8)
        apply_row.set_halign(Gtk.Align.END)
        self._gb_apply_btn = Gtk.Button(icon_name="software-update-available-symbolic", tooltip_text=t("widgets/update_dialog.py:144:47"))
        self._gb_apply_btn.add_css_class("destructive-action")
        self._gb_apply_btn.set_sensitive(False)
        self._gb_apply_btn.connect("clicked", self._apply_gyboard)
        apply_row.append(self._gb_apply_btn)
        box.append(apply_row)

        self._nb.append_page(box, tab_label_box("document-open-symbolic", t("widgets/update_dialog.py:151:51")))
        self._gb_report: updater.UpdateReport | None = None

    # ─────────────────────────────────────────────────────────────────────────
    # Onglet 2 — Mise à jour depuis GitHub
    # ─────────────────────────────────────────────────────────────────────────

    def _build_github_tab(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 12)

        row_url = Gtk.Box(spacing=8)
        lbl = Gtk.Label(label=t("widgets/update_dialog.py:163:31")); lbl.set_xalign(0); lbl.set_width_chars(18)
        self._gh_url_entry = Gtk.Entry()
        self._gh_url_entry.set_hexpand(True)
        self._gh_url_entry.set_text((self.config.get("project_update_repo") or "").strip())   # mémorisé, comme serena_update_repo
        self._gh_url_entry.set_placeholder_text(t("widgets/update_dialog.py:166:49"))
        row_url.append(lbl); row_url.append(self._gh_url_entry)
        box.append(row_url)

        row_branch = Gtk.Box(spacing=8)
        lbl2 = Gtk.Label(label=t("widgets/update_dialog.py:171:32")); lbl2.set_xalign(0); lbl2.set_width_chars(18)
        self._gh_branch_entry = Gtk.Entry()
        self._gh_branch_entry.set_text((self.config.get("project_update_branch") or "").strip())   # vide = branche par défaut du dépôt (comme Serena)
        self._gh_branch_entry.set_hexpand(True)
        row_branch.append(lbl2); row_branch.append(self._gh_branch_entry)
        box.append(row_branch)

        row_dst = Gtk.Box(spacing=8)
        lbl3 = Gtk.Label(label=t("widgets/update_dialog.py:179:32")); lbl3.set_xalign(0); lbl3.set_width_chars(18)
        self._gh_dst_entry = Gtk.Entry()
        self._gh_dst_entry.set_hexpand(True)
        self._gh_dst_entry.set_text(self._default_dst())
        self._gh_dst_entry.set_placeholder_text(t("widgets/update_dialog.py:183:49"))
        btn_dst = Gtk.Button(icon_name="folder-open-symbolic")
        btn_dst.set_tooltip_text(t("widgets/update_dialog.py:tip_browse_dst"))
        btn_dst.connect("clicked", self._browse_install_dir_gh)
        self._gh_dst_btn = btn_dst
        row_dst.append(lbl3); row_dst.append(self._gh_dst_entry); row_dst.append(btn_dst)
        box.append(row_dst)

        btn_row = Gtk.Box(spacing=8); btn_row.set_halign(Gtk.Align.END)
        btn_row.append(bouton_omis(self, self.config, lambda: Path(self._gh_dst_entry.get_text().strip() or ".")))
        btn_diff = Gtk.Button(icon_name="list-add-symbolic")
        btn_diff.set_tooltip_text(t("widgets/update_dialog.py:190:37"))
        btn_diff.add_css_class("suggested-action")
        btn_diff.connect("clicked", self._diff_github)
        btn_row.append(btn_diff)
        box.append(btn_row)

        self._gh_diff_store, self._gh_diff_view = self._make_diff_tree()
        sw = Gtk.ScrolledWindow(); sw.set_vexpand(True); sw.set_child(self._gh_diff_view)
        sub = Gtk.Notebook(); sub.set_vexpand(True)
        sub.append_page(sw, tab_label_box("view-list-symbolic", t("widgets/update_dialog.py:tab_changes")))
        self._gh_orph = OrphanChoice(".gyboard_corbeille")
        monter_onglet(sub, self._gh_orph)
        box.append(sub)

        apply_row = Gtk.Box(spacing=8); apply_row.set_halign(Gtk.Align.END)
        self._gh_apply_btn = Gtk.Button(icon_name="software-update-available-symbolic", tooltip_text=t("widgets/update_dialog.py:201:47"))
        self._gh_apply_btn.add_css_class("destructive-action")
        self._gh_apply_btn.set_sensitive(False)
        self._gh_apply_btn.connect("clicked", self._apply_github)
        apply_row.append(self._gh_apply_btn)
        box.append(apply_row)

        self._nb.append_page(box, tab_label_box("software-update-available-symbolic", t("widgets/update_dialog.py:208:51")))
        self._gh_report: updater.UpdateReport | None = None

    # ─────────────────────────────────────────────────────────────────────────
    # Onglet 3 — Installation initiale
    # ─────────────────────────────────────────────────────────────────────────

    def _build_install_tab(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 12)

        lbl_intro = Gtk.Label()
        lbl_intro.set_markup(
            t("widgets/update_dialog.py:232:12")
        )
        lbl_intro.set_xalign(0); lbl_intro.set_wrap(True)
        box.append(lbl_intro)

        # Fichier source
        row_src = Gtk.Box(spacing=8)
        lbl = Gtk.Label(label=t("widgets/update_dialog.py:230:31")); lbl.set_xalign(0); lbl.set_width_chars(18)
        self._inst_src_entry = Gtk.Entry()
        self._inst_src_entry.set_hexpand(True)
        self._inst_src_entry.set_placeholder_text(t("widgets/update_dialog.py:233:51"))
        btn_browse = Gtk.Button(icon_name="folder-open-symbolic")
        btn_browse.set_tooltip_text(t("widgets/update_dialog.py:234:39"))
        btn_browse.connect("clicked", self._browse_install_src)
        row_src.append(lbl); row_src.append(self._inst_src_entry); row_src.append(btn_browse)
        box.append(row_src)

        # Mot de passe
        row_pass = Gtk.Box(spacing=8)
        lbl2 = Gtk.Label(label=t("widgets/update_dialog.py:241:32")); lbl2.set_xalign(0); lbl2.set_width_chars(18)
        self._inst_pass_entry = Gtk.PasswordEntry()
        self._inst_pass_entry.set_hexpand(True)
        self._inst_pass_entry.set_show_peek_icon(True)
        self._inst_pass_entry.set_tooltip_text(t("widgets/update_dialog.py:245:48"))
        row_pass.append(lbl2); row_pass.append(self._inst_pass_entry)
        box.append(row_pass)

        # Dossier d'installation
        row_dst = Gtk.Box(spacing=8)
        lbl3 = Gtk.Label(label=t("widgets/update_dialog.py:251:32")); lbl3.set_xalign(0); lbl3.set_width_chars(18)
        self._inst_dst_entry = Gtk.Entry()
        self._inst_dst_entry.set_hexpand(True)
        self._inst_dst_entry.set_text(str(work_subdir("projects")))   # par défaut : <dossier de travail>/projects
        btn_dst = Gtk.Button(icon_name="view-more-symbolic")
        btn_dst.set_tooltip_text(t("widgets/update_dialog.py:255:36"))
        btn_dst.connect("clicked", self._browse_install_dst)
        row_dst.append(lbl3); row_dst.append(self._inst_dst_entry); row_dst.append(btn_dst)
        box.append(row_dst)

        btn_row = Gtk.Box(spacing=8); btn_row.set_halign(Gtk.Align.END)
        btn_install = Gtk.Button(icon_name="list-add-symbolic")
        btn_install.set_tooltip_text(t("widgets/update_dialog.py:261:40"))
        btn_install.add_css_class("suggested-action")
        btn_install.connect("clicked", self._do_install)
        btn_row.append(btn_install)
        box.append(btn_row)

        self._nb.append_page(box, tab_label_box("list-add-symbolic", t("widgets/update_dialog.py:267:51")))

    # ─────────────────────────────────────────────────────────────────────────
    # Helpers UI
    # ─────────────────────────────────────────────────────────────────────────

    def _default_dst(self) -> str:
        """Dossier cible proposé : le projet en mode projet, sinon l'installation mémorisée."""
        return str(self._target) if self._target else self.config.get(INSTALL_DIR_KEY, "")

    def _remember_dst(self, dst: str) -> None:
        """Mémorise le dossier d'installation de Serena (jamais en mode projet : la cible y est le projet)."""
        if self._target:
            return
        self.config[INSTALL_DIR_KEY] = dst
        save_config(self.config)

    def _confirmer_puis(self, supprimer: list, suite) -> None:
        """Éléments cochés « Supprimer » : confirmation (copie gardée en corbeille) avant d'appliquer ; sinon applique directement."""
        if not supprimer:
            suite()
            return
        confirmer_suppression(self, tf("widgets/orphan_choice.py:confirm_title", len(supprimer)),
                              tf("widgets/orphan_choice.py:confirm_detail", ".gyboard_corbeille"),
                              t("widgets/orphan_choice.py:confirm_cancel"), t("widgets/orphan_choice.py:confirm_ok"), suite)

    def _make_diff_tree(self):
        store = Gtk.ListStore(str, str, str)   # nom d'icône symbolique, chemin, raison
        view  = Gtk.TreeView(model=store, enable_grid_lines=Gtk.TreeViewGridLines.BOTH)
        view.set_headers_visible(True)
        for idx, title in enumerate(["", t("widgets/update_dialog.py:v:290:41"), "Raison"]):
            renderer = Gtk.CellRendererPixbuf() if idx == 0 else Gtk.CellRendererText()
            col = Gtk.TreeViewColumn(title, renderer, **({"icon_name": 0} if idx == 0 else {"text": idx}))
            if idx == 1:
                col.set_expand(True)
            view.append_column(col)
        return store, view

    def _action_icon(self, action: str) -> str:
        """Icône symbolique (jamais un emoji) de l'action du diff."""
        return {"add": "list-add-symbolic", "update": "view-refresh-symbolic",
                "delete": "user-trash-symbolic", "keep": "object-select-symbolic"}.get(action, "dialog-question-symbolic")

    def _populate_diff(self, store: Gtk.ListStore, report: updater.UpdateReport):
        store.clear()
        # Trier : add, update, delete, keep
        order = {"add": 0, "update": 1, "delete": 2, "keep": 3}
        for fa in sorted(report.actions, key=lambda a: order.get(a.action, 9)):
            store.append([self._action_icon(fa.action), fa.rel, fa.reason])

    def _log(self, msg: str):
        def _do():
            self._log_store.append([msg])
            # Scroll to end
            n = self._log_store.iter_n_children(None)
            if n:
                it = self._log_store.iter_nth_child(None, n - 1)
                self._log_view.scroll_to_cell(
                    self._log_store.get_path(it), None, False, 0, 0)
            if self._nb.get_current_page() != self._nb.page_num(self._log_page):
                self._log_tab_lbl.set_text(t("widgets/update_dialog.py:tab_log") + " •")   # nouveau message : l'onglet l'indique
        GLib.idle_add(_do)

    def _on_switch_page(self, _nb, page, _num):
        if page is self._log_page:
            self._log_tab_lbl.set_text(t("widgets/update_dialog.py:tab_log"))

    def _set_busy(self, busy: bool):
        self._progress.set_visible(busy)
        if busy:
            self._progress.pulse()
            GLib.timeout_add(120, self._pulse_tick)

    def _pulse_tick(self):
        if self._progress.get_visible():
            self._progress.pulse()
            return True
        return False

    def _open_folder_dialog(self, callback, title=t("widgets/update_dialog.py:317:51")):
        dlg = Gtk.FileDialog()
        dlg.set_title(title)
        dlg.select_folder(self.get_transient_for(), None, callback)

    def _open_file_dialog(self, callback, title=t("widgets/update_dialog.py:322:49")):
        dlg = Gtk.FileDialog()
        dlg.set_title(title)
        # Un .gyboard chiffré n'est plus reconnaissable comme ZIP par son contenu
        # (voir gyboard.is_encrypted) : le filtre se fie donc à l'EXTENSION du nom
        # de fichier, pas au contenu — c'est pourquoi .zip doit être listé
        # explicitement ici en plus de .gyboard, sinon les .zip restent invisibles
        # dans le sélecteur même si le moteur (gyboard.py/updater.py) les accepte
        # déjà tous les deux indifféremment une fois le chemin fourni.
        ff = Gtk.FileFilter(); ff.set_name(".gyboard / .zip")
        ff.add_pattern("*.gyboard"); ff.add_pattern("*.zip")
        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(ff)
        dlg.set_filters(filters)
        dlg.open(self.get_transient_for(), None, callback)

    # ─────────────────────────────────────────────────────────────────────────
    # Actions — Onglet 1 (.gyboard)
    # ─────────────────────────────────────────────────────────────────────────

    def _browse_gyboard(self, *_):
        def cb(dlg, res):
            try:
                f = dlg.open_finish(res)
                self._gb_path_entry.set_text(f.get_path())
            except Exception:
                signaler_erreur()
        self._open_file_dialog(cb)

    def _browse_gyboard_dir(self, *_):
        def cb(dlg, res):
            try:
                f = dlg.select_folder_finish(res)
                self._gb_path_entry.set_text(f.get_path())
            except GLib.Error:
                return   # choix annulé
            except Exception:
                signaler_erreur()
        self._open_folder_dialog(cb, t("widgets/update_dialog.py:tip_browse_src_dir"))

    def _browse_install_dir_gb(self, *_):
        def cb(dlg, res):
            try:
                f = dlg.select_folder_finish(res)
                self._gb_dst_entry.set_text(f.get_path())
            except Exception:
                signaler_erreur()
        self._open_folder_dialog(cb)

    def _diff_gyboard(self, *_):
        src  = self._gb_path_entry.get_text().strip()
        dst  = self._gb_dst_entry.get_text().strip()
        pwd  = self._gb_pass_entry.get_text()
        if not src or not dst:
            self._log(t("widgets/update_dialog.py:r:377:22")); return
        self._set_busy(True)
        self._gb_apply_btn.set_sensitive(False)
        self._gb_orph.vider()
        self._log(tf("widgets/update_dialog.py:r:380:18", Path(src).name, dst))
        omis = maj_choix.omis_de(self.config, dst)   # éléments omis mémorisés pour ce dossier : ignorés dans les deux sens

        # Calcul du diff (lecture/déchiffrement du .gyboard/.zip, potentiellement
        # volumineux) sur un thread d'arrière-plan (async_utils.run_async).
        # StaleGuard : un second clic sur « Analyser » avant la fin du premier
        # invalide ce dernier au lieu de laisser deux rapports se mélanger.
        prev_guard = getattr(self, "_gb_diff_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._gb_diff_guard = guard

        def _work():
            return updater.diff_gyboard(Path(src), Path(dst), pwd, omis=omis)

        def _on_done(report, _g=guard):
            if _g.stale:
                return
            self._progress.set_visible(False)
            self._gb_report = report
            if report.error:
                self._log(str(report.error)); return
            self._populate_diff(self._gb_diff_store, report)
            self._gb_orph.remplir(report.entrees)
            adds = len(report.adds); upd = len(report.updates); dels = len(report.deletes)
            self._log(tf("widgets/update_dialog.py:r:404:22", adds, upd, dels, report.version_dst, report.version_src))
            self._gb_apply_btn.set_sensitive(adds + upd + dels > 0 or bool(report.entrees))

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            self._progress.set_visible(False)
            self._log(tf("widgets/update_dialog.py:r:412:22", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _apply_gyboard(self, *_):
        supprimer, omettre = self._gb_orph.choix_fichiers()   # cases « Supprimer » / « Omettre » ; par défaut aucune
        self._confirmer_puis(supprimer, lambda: self._lancer_gyboard(supprimer, omettre))

    def _lancer_gyboard(self, supprimer: list, omettre: set):
        src = self._gb_path_entry.get_text().strip()
        dst = self._gb_dst_entry.get_text().strip()
        pwd = self._gb_pass_entry.get_text()
        omis = maj_choix.omis_de(self.config, dst) | set(omettre)
        self._gb_apply_btn.set_sensitive(False)
        self._set_busy(True)
        self._log(t("widgets/update_dialog.py:r:422:18"))

        # Application réelle (copie/suppression de fichiers, potentiellement
        # nombreux) sur un thread d'arrière-plan (async_utils.run_async).
        def _work():
            return updater.update_from_gyboard(
                Path(src), Path(dst), pwd,
                progress_cb=self._log, omis=omis, supprimer=supprimer
            )

        def _on_done(report):
            self._progress.set_visible(False)
            if report.error:
                self._log(tf("widgets/update_dialog.py:r:435:26", report.error))
            else:
                # Mémoriser le dossier d'installation dans la config (sauf en mode projet)
                self._remember_dst(dst)
                if omettre:
                    sauver_omis(self.config, dst, omis)   # éléments omis : mémorisés pour ce dossier
                self._gb_orph.vider()
                self._log(tf("widgets/update_dialog.py:r:440:26", report.version_src))
                if self.on_installed:
                    self.on_installed(Path(dst))

        def _on_error(exc):
            self._progress.set_visible(False)
            self._log(tf("widgets/update_dialog.py:r:446:22", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    # ─────────────────────────────────────────────────────────────────────────
    # Actions — Onglet 2 (GitHub)
    # ─────────────────────────────────────────────────────────────────────────

    def _browse_install_dir_gh(self, *_):
        def cb(dlg, res):
            try:
                f = dlg.select_folder_finish(res)
                self._gh_dst_entry.set_text(f.get_path())
            except Exception:
                signaler_erreur()
        self._open_folder_dialog(cb)

    def _diff_github(self, *_):
        url    = self._gh_url_entry.get_text().strip()
        branch = self._gh_branch_entry.get_text().strip()   # vide : git clone sans --branch, comme la mise à jour de Serena
        dst    = self._gh_dst_entry.get_text().strip()
        if not url or not dst:
            self._log(t("widgets/update_dialog.py:r:468:22")); return
        try:
            self.config.update({"project_update_repo": url, "project_update_branch": branch}); save_config(self.config)
        except Exception:
            signaler_erreur()
        self._set_busy(True)
        self._gh_apply_btn.set_sensitive(False)
        self._gh_orph.vider()
        self._log(tf("widgets/update_dialog.py:r:471:18", url, branch))
        omis = maj_choix.omis_de(self.config, dst)   # éléments omis mémorisés pour ce dossier : ignorés dans les deux sens

        # Requête réseau (clone/téléchargement GitHub) sur un thread
        # d'arrière-plan (async_utils.run_async). StaleGuard : un second clic
        # sur « Analyser » avant la fin du premier invalide ce dernier.
        prev_guard = getattr(self, "_gh_diff_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._gh_diff_guard = guard

        def _work():
            return updater.diff_github(url, branch, Path(dst), self._log, omis=omis)

        def _on_done(report, _g=guard):
            if _g.stale:
                return
            self._progress.set_visible(False)
            self._gh_report = report
            if report.error:
                self._log(str(report.error)); return
            self._populate_diff(self._gh_diff_store, report)
            self._gh_orph.remplir(report.entrees)
            adds = len(report.adds); upd = len(report.updates); dels = len(report.deletes)
            self._log(tf("widgets/update_dialog.py:r:494:22", adds, upd, dels, report.version_dst, report.version_src))
            self._gh_apply_btn.set_sensitive(adds + upd + dels > 0 or bool(report.entrees))

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            self._progress.set_visible(False)
            self._log(tf("widgets/update_dialog.py:r:502:22", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _apply_github(self, *_):
        supprimer, omettre = self._gh_orph.choix_fichiers()   # cases « Supprimer » / « Omettre » ; par défaut aucune
        self._confirmer_puis(supprimer, lambda: self._lancer_github(supprimer, omettre))

    def _lancer_github(self, supprimer: list, omettre: set):
        url    = self._gh_url_entry.get_text().strip()
        branch = self._gh_branch_entry.get_text().strip()   # vide : git clone sans --branch, comme la mise à jour de Serena
        dst    = self._gh_dst_entry.get_text().strip()
        omis   = maj_choix.omis_de(self.config, dst) | set(omettre)
        self._gh_apply_btn.set_sensitive(False)
        self._set_busy(True)
        self._log(t("widgets/update_dialog.py:r:512:18"))

        # Téléchargement + application (réseau + copie de fichiers) sur un
        # thread d'arrière-plan (async_utils.run_async).
        def _work():
            return updater.update_from_github(url, branch, Path(dst), self._log, omis=omis, supprimer=supprimer)

        def _on_done(report):
            self._progress.set_visible(False)
            if report.error:
                self._log(tf("widgets/update_dialog.py:r:522:26", report.error))
            else:
                self._remember_dst(dst)
                if omettre:
                    sauver_omis(self.config, dst, omis)   # éléments omis : mémorisés pour ce dossier
                self._gh_orph.vider()
                self._log(tf("widgets/update_dialog.py:r:526:26", report.version_src))
                if self.on_installed:
                    self.on_installed(Path(dst))

        def _on_error(exc):
            self._progress.set_visible(False)
            self._log(tf("widgets/update_dialog.py:r:532:22", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    # ─────────────────────────────────────────────────────────────────────────
    # Actions — Onglet 3 (Installation)
    # ─────────────────────────────────────────────────────────────────────────

    def _browse_install_src(self, *_):
        def cb(dlg, res):
            try:
                f = dlg.open_finish(res)
                self._inst_src_entry.set_text(f.get_path())
            except Exception:
                signaler_erreur()
        self._open_file_dialog(cb)

    def _browse_install_dst(self, *_):
        def cb(dlg, res):
            try:
                f = dlg.select_folder_finish(res)
                self._inst_dst_entry.set_text(f.get_path())
            except Exception:
                signaler_erreur()
        self._open_folder_dialog(cb)

    def _do_install(self, *_):
        src = self._inst_src_entry.get_text().strip()
        dst = self._inst_dst_entry.get_text().strip()
        pwd = self._inst_pass_entry.get_text()
        if not src or not dst:
            self._log(t("widgets/update_dialog.py:r:563:22")); return
        self._set_busy(True)
        self._log(tf("widgets/update_dialog.py:r:565:18", Path(src).name, dst))

        # Extraction/déchiffrement du .gyboard/.zip sur un thread
        # d'arrière-plan (async_utils.run_async).
        def _work():
            return gyboard.install_gyboard(Path(src), Path(dst), pwd)

        def _on_done(install_dir):
            self._progress.set_visible(False)
            self.config[INSTALL_DIR_KEY] = str(install_dir)
            save_config(self.config)
            self._log(tf("widgets/update_dialog.py:r:576:22", install_dir))
            # Pré-remplir les champs des onglets MAJ
            self._gb_dst_entry.set_text(str(install_dir))
            self._gh_dst_entry.set_text(str(install_dir))
            if self.on_installed:
                self.on_installed(install_dir)

        def _on_error(exc):
            self._progress.set_visible(False)
            self._log(tf("widgets/update_dialog.py:r:585:22", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)
