"""search — barre et index de recherche du panneau.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
import gi
from ...i18n import t
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib


class SearchMixin:
    """Méthodes de ControlPanel : barre et index de recherche du panneau."""

    def build_search_bar(self):
        """Construit (une seule fois) et retourne la barre de recherche à
        placer par l'appelant (app.py) au-dessus du ScrolledWindow qui
        contient ce panneau — elle reste ainsi toujours visible, même
        lorsque l'utilisateur a fait défiler la liste des boutons."""
        if getattr(self, "_search_bar_box", None) is not None:
            return self._search_bar_box

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        box.set_margin_start(8); box.set_margin_end(8)
        box.set_margin_top(6); box.set_margin_bottom(4)

        self.search_entry = Gtk.SearchEntry()
        self.search_entry.set_placeholder_text(t("widgets/control_panel.py:150:48"))
        self.search_entry.add_css_class("ctrl-search-entry")
        self.search_entry.set_hexpand(True)
        self.search_entry.connect("search-changed", self._on_search_changed)
        self.search_entry.connect("activate", self._on_search_activate)
        self.search_entry.connect("stop-search", lambda *_: self._hide_search_results())
        box.append(self.search_entry)

        # Résultats dans un Revealer inline (pas de Popover) — le Revealer
        # n'interagit jamais avec le système de focus GTK : le focus reste
        # toujours sur le search_entry pendant toute la frappe.
        self.search_results_listbox = Gtk.ListBox()
        self.search_results_listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self.search_results_listbox.add_css_class("ctrl-search-results")
        self.search_results_listbox.connect("row-activated", self._on_search_result_activated)
        self.search_results_listbox.set_can_focus(False)

        results_scroll = Gtk.ScrolledWindow()
        results_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        results_scroll.set_min_content_height(0)
        results_scroll.set_max_content_height(320)
        results_scroll.set_propagate_natural_height(True)
        results_scroll.set_can_focus(False)
        results_scroll.set_child(self.search_results_listbox)

        self.search_revealer = Gtk.Revealer()
        self.search_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        self.search_revealer.set_transition_duration(120)
        self.search_revealer.set_reveal_child(False)
        self.search_revealer.set_can_focus(False)
        self.search_revealer.set_child(results_scroll)

        self._search_bar_box = box
        return box

    def get_search_revealer(self):
        """Retourne le Revealer de résultats à insérer dans ctrl_container."""
        return self.search_revealer

    def _hide_search_results(self):
        self.search_revealer.set_reveal_child(False)

    def _build_search_index(self):
        """Parcourt récursivement tous les widgets du panneau pour indexer
        chaque bouton par son libellé, en retenant le titre de section
        (dernier `.control-section-title` rencontré) pour l'affichage."""
        self._searchable_controls = [
            (cd, self._normalize(cd._card_title), cd._card_title, "Section")
            for cd in getattr(self, "_cards", []) if cd._card_title.strip()]
        BUTTON_TYPES = (Gtk.Button, Gtk.ToggleButton, Gtk.CheckButton, Gtk.LinkButton)
        current_section = ""

        def collect(widget):
            child = widget.get_first_child()
            while child is not None:
                if isinstance(child, Gtk.Label) and child.has_css_class("control-section-title"):
                    nonlocal_holder["section"] = child.get_label() or ""
                elif isinstance(child, BUTTON_TYPES):
                    label = child.get_label() or (child.get_tooltip_text() or "").split(" — ")[0]
                    if label.strip():
                        self._searchable_controls.append((child, self._normalize(label), label, nonlocal_holder["section"]))
                collect(child)
                child = child.get_next_sibling()

        nonlocal_holder = {"section": current_section}
        collect(self)

    def _on_search_changed(self, entry):
        query = self._normalize(entry.get_text())
        while True:
            row = self.search_results_listbox.get_first_child()
            if row is None:
                break
            self.search_results_listbox.remove(row)

        if not query:
            self.search_revealer.set_reveal_child(False)
            return

        matches = [(w, lbl, section) for (w, norm, lbl, section) in self._searchable_controls if query in norm]
        if not matches:
            self.search_revealer.set_reveal_child(False)
            return

        for widget, label, section in matches[:30]:
            row_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
            main_lbl = Gtk.Label(label=label); main_lbl.set_xalign(0)
            row_box.append(main_lbl)
            if section:
                sec_lbl = Gtk.Label(label=section); sec_lbl.set_xalign(0)
                sec_lbl.add_css_class("ctrl-search-result-section")
                row_box.append(sec_lbl)
            row = Gtk.ListBoxRow()
            row.set_child(row_box)
            row.set_can_focus(False)
            row._target_widget = widget
            self.search_results_listbox.append(row)

        self.search_revealer.set_reveal_child(True)

        # Pas de grab_focus nécessaire : le Revealer ne touche jamais au focus.

    def _on_search_activate(self, entry):
        """Touche Entrée : va directement au premier résultat trouvé."""
        query = self._normalize(entry.get_text())
        if not query:
            return
        for widget, norm, label, section in self._searchable_controls:
            if query in norm:
                self._jump_to_widget(widget)
                self._hide_search_results()
                return

    def _on_search_result_activated(self, listbox, row):
        widget = getattr(row, "_target_widget", None)
        self._hide_search_results()
        if widget is not None:
            self._jump_to_widget(widget)

    def _jump_to_widget(self, widget):
        """Amène le widget visé dans le viewport (scroll automatique via
        grab_focus) et le fait clignoter brièvement. Le focus est
        immédiatement rendu au search_entry pour continuer la frappe."""
        self._reveal_widget(widget)  # tableau de bord : ouvrir d'abord la section visée
        sw = widget.get_ancestor(Gtk.ScrolledWindow)
        if hasattr(widget, "_card_title") and sw is not None:  # carte : défilement direct
            vp = sw.get_child(); ok, r = widget.compute_bounds(vp.get_child() if isinstance(vp, Gtk.Viewport) else vp)
            adj = sw.get_vadjustment()
            if ok: adj.set_value(max(0, min(r.get_y(), adj.get_upper() - adj.get_page_size())))
        else:
            widget.grab_focus()
        self.search_entry.grab_focus()
        widget.add_css_class("search-highlight")
        if self._search_highlight_timeout_id is not None:
            GLib.source_remove(self._search_highlight_timeout_id)

        def _clear():
            widget.remove_css_class("search-highlight")
            self._search_highlight_timeout_id = None
            return False

        self._search_highlight_timeout_id = GLib.timeout_add(1500, _clear)
