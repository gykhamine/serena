"""search — barre de recherche de l'explorateur de fichiers.

Même fonctionnement que la barre du panneau de contrôle (widgets/control_panel/search.py) :
entrée de recherche + liste de résultats inline (Revealer, jamais de Popover, le focus reste dans la
recherche), insensible à la casse et aux accents, 30 résultats maximum (nom + chemin relatif),
Entrée = premier résultat, clic = aller à l'élément, Échap = fermer les résultats."""
import os
from pathlib import Path
import gi
from ...i18n import t, tf
from ...async_utils import run_async
from ...recherche_fichiers import CONTENT_MAX, normaliser, rang, scan_contents
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

class FileSearchMixin:
    """Méthodes de FilePanel : recherche d'un fichier ou dossier de l'arbre affiché."""

    @staticmethod
    def _fp_normalize(text):
        return normaliser(text)

    def build_file_search_bar(self):
        """Construit (une seule fois) la barre de recherche et son Revealer de résultats ; retourne la boîte
        de la barre, `self.file_search_revealer` est à placer juste dessous par l'appelant."""
        if getattr(self, "_file_search_bar_box", None) is not None:
            return self._file_search_bar_box
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)   # champ pleine largeur, case dessous : le champ ne se fait plus écraser
        box.set_margin_start(8); box.set_margin_end(8); box.set_margin_top(6); box.set_margin_bottom(4)

        self.file_search_entry = Gtk.SearchEntry()
        self.file_search_entry.set_placeholder_text(t("widgets/file_panel/search.py:placeholder"))
        self.file_search_entry.add_css_class("ctrl-search-entry")
        self.file_search_entry.set_hexpand(True)
        self.file_search_entry.connect("search-changed", self._on_file_search_changed)
        self.file_search_entry.connect("activate", self._on_file_search_activate)
        self.file_search_entry.connect("stop-search", lambda *_: self._hide_file_search_results())
        box.append(self.file_search_entry)
        self.file_search_content = Gtk.CheckButton(label=t("widgets/file_panel/search.py:content_mode"),
                                                   tooltip_text=t("widgets/file_panel/search.py:content_tip"))
        self.file_search_content.set_halign(Gtk.Align.START)
        self.file_search_content.connect("toggled", self._on_file_search_mode)
        box.append(self.file_search_content)

        self.file_search_listbox = Gtk.ListBox()
        self.file_search_listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self.file_search_listbox.add_css_class("ctrl-search-results")
        self.file_search_listbox.connect("row-activated", self._on_file_search_result_activated)
        self.file_search_listbox.set_can_focus(False)

        results_scroll = Gtk.ScrolledWindow()
        results_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        results_scroll.set_min_content_height(0)
        results_scroll.set_max_content_height(320)
        results_scroll.set_propagate_natural_height(True)
        results_scroll.set_can_focus(False)
        results_scroll.set_child(self.file_search_listbox)

        self.file_search_revealer = Gtk.Revealer()
        self.file_search_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        self.file_search_revealer.set_transition_duration(120)
        self.file_search_revealer.set_reveal_child(False)
        self.file_search_revealer.set_can_focus(False)
        self.file_search_revealer.set_child(results_scroll)

        self._file_search_bar_box = box
        return box

    def _hide_file_search_results(self):
        self.file_search_revealer.set_reveal_child(False)

    def _file_search_matches(self, query):
        """[(chemin complet, nom, chemin relatif)] des éléments de l'arbre affiché dont le nom contient la requête.
        Lit directement l'arbre courant : toujours à jour, rien à réindexer après un rafraîchissement."""
        root = self.project_root
        out = []
        for full_path in list(self._tree_path_map.keys()):
            name = Path(full_path).name
            if query in self._fp_normalize(name):
                try:
                    rel = str(Path(full_path).relative_to(root)) if root else full_path
                except ValueError:
                    rel = full_path
                out.append((full_path, name, rel))
        out.sort(key=lambda m: rang(m[1], query, m[2]))
        return out

    def _clear_search_rows(self):
        while (row := self.file_search_listbox.get_first_child()) is not None:
            self.file_search_listbox.remove(row)

    def _on_file_search_mode(self, check):
        """Case « Contenu des fichiers » : change le mode (noms / contenu) et relance la recherche en cours."""
        self.file_search_entry.set_placeholder_text(t("widgets/file_panel/search.py:" + ("placeholder_content" if check.get_active() else "placeholder")))
        self._on_file_search_changed(self.file_search_entry)

    def _search_row(self, main, sec, path):
        row_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        for txt, css in ((main, None), (sec, "ctrl-search-result-section")):
            if txt:
                lbl = Gtk.Label(label=txt, xalign=0, ellipsize=3)
                if css:
                    lbl.add_css_class(css)
                row_box.append(lbl)
        row = Gtk.ListBoxRow(child=row_box, can_focus=False)
        row._target_path = path
        self.file_search_listbox.append(row)

    def _search_contents(self, query):
        """Mode contenu : lecture des fichiers hors du fil UI ; un résultat périmé (frappe suivante) est ignoré."""
        token, root, hidden = self._fcs_token, self.project_root, self.show_hidden
        raw = self.file_search_entry.get_text().strip()
        self._search_row(t("widgets/file_panel/search.py:busy"), "", None)
        self.file_search_revealer.set_reveal_child(True)
        run_async(lambda: scan_contents(root, query, hidden, lambda: token != self._fcs_token, self._fp_normalize, raw),
                  lambda res: token == self._fcs_token and self._show_contents(res),
                  lambda e: token == self._fcs_token and (self._clear_search_rows(), self._search_row(str(e), "", None)))

    def _show_contents(self, res):
        self._clear_search_rows()
        root = self.project_root
        for p, n, txt in res[:CONTENT_MAX]:
            self._search_row(os.path.relpath(p, root) if root else p, tf("widgets/file_panel/search.py:line", n, txt), p)
        if len(res) > CONTENT_MAX:
            self._search_row(tf("widgets/file_panel/search.py:limit", CONTENT_MAX), "", None)
        if not res:
            self._search_row(t("widgets/file_panel/search.py:nocontent"), "", None)
        self._fcs_first = res[0][0] if res else None

    def _on_file_search_changed(self, entry):
        query = self._fp_normalize(entry.get_text())
        self._fcs_token = getattr(self, "_fcs_token", 0) + 1   # toute recherche de contenu en cours devient périmée
        self._fcs_first = None
        self._clear_search_rows()
        if not query:
            self.file_search_revealer.set_reveal_child(False)
            return
        if self.file_search_content.get_active():
            return self._search_contents(query)
        matches = self._file_search_matches(query)
        if not matches:
            self.file_search_revealer.set_reveal_child(False)
            return
        for full_path, name, rel in matches[:30]:
            row_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
            main_lbl = Gtk.Label(label=name); main_lbl.set_xalign(0)
            row_box.append(main_lbl)
            if rel and rel != name:
                sec_lbl = Gtk.Label(label=rel); sec_lbl.set_xalign(0)
                sec_lbl.add_css_class("ctrl-search-result-section")
                row_box.append(sec_lbl)
            row = Gtk.ListBoxRow()
            row.set_child(row_box)
            row.set_can_focus(False)
            row._target_path = full_path
            self.file_search_listbox.append(row)
        self.file_search_revealer.set_reveal_child(True)

    def _on_file_search_activate(self, entry):
        """Touche Entrée : va directement au premier résultat."""
        query = self._fp_normalize(entry.get_text())
        if not query:
            return
        if self.file_search_content.get_active():   # mode contenu : premier fichier trouvé
            if self._fcs_first:
                self._jump_to_file(self._fcs_first)
                self._hide_file_search_results()
            return
        matches = self._file_search_matches(query)
        if matches:
            self._jump_to_file(matches[0][0])
            self._hide_file_search_results()

    def _on_file_search_result_activated(self, listbox, row):
        path = getattr(row, "_target_path", None)
        self._hide_file_search_results()
        if path is not None:
            self._jump_to_file(path)

    def _jump_to_file(self, full_path):
        """Déplie les dossiers parents, sélectionne la ligne et la centre dans l'arbre ; le focus est rendu à la
        barre de recherche pour continuer la frappe."""
        tree_iter = self._tree_path_map.get(full_path)
        if tree_iter is None:
            return
        try:
            self.stack.set_visible_child_name("files")  # l'arbre doit être affiché (pas la liste « Récents »)
            path = self.tree_store.get_path(tree_iter)
            self.tree_view.expand_to_path(path)
            self.tree_view.get_selection().select_path(path)
            self.tree_view.set_cursor(path, None, False)
            self.tree_view.scroll_to_cell(path, None, True, 0.5, 0.0)
        except Exception:
            return
        self.file_search_entry.grab_focus()
