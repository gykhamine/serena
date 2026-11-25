"""Socle partagé « logique de bloc » pour TOUS les éditeurs no-code.
=====================================================================
Ce module extrait, sous une forme réutilisable, exactement le même
découpage / structuration / affichage que l'éditeur de blocs
(widgets/block_editor_view.py + widgets/block_card.py) :

  • DÉCOUPAGE     : une unité (classe, formulaire, vue, template, tag) =
                    un bloc = une carte. Un champ/méthode/attribut = un
                    enfant de ce bloc — identique à la notion de
                    ``children`` du parseur (voir parser.py).
  • STRUCTURATION : dict de bloc {type, name, code, hierarchical_id,
                    children} — même schéma que parser.parse_blocks().
  • AFFICHAGE     : liste verticale unique de cartes repliables, barre
                    d'outils (compteur + recherche + tout déplier/tout
                    replier + ajouter), navigation clavier identique
                    (Haut/Bas/Origine/Fin/Entrée/Espace/Suppr/
                    Ctrl+Haut/Ctrl+Bas), mêmes classes CSS
                    (block-card, block-card-header, block-accent-bar,
                    block-selected, block-search-match), mêmes icônes
                    de TYPE_ICONS.

Seul le PARADIGME change : au lieu d'un GtkSource.View affichant du
code éditable, le corps d'une carte no-code est un formulaire (fourni
par l'appelant via ``body_builder``). Tout le reste — la carte, le
clavier, la recherche, le compteur, déplier/replier tout — est
RIGOUREUSEMENT le même code que l'éditeur de blocs, pas une
réimplémentation parallèle qui risquerait de diverger.
"""
from __future__ import annotations
import re
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, Gdk, Pango, GtkSource

from ..config import set_margins
from ..i18n import t, tf, t_const
from ..ui_icons import glyph_button
from ..parser import resolve_gtksource_language
from .nocode.syntax_palette import colorier_tampon

# Mêmes icônes que block_card.py / block_editor_view.py, complétées avec
# les types propres aux éditeurs no-code (un par « sorte de bloc no-code »).
TYPE_ICONS = {
    "import": "📦", "class": "🏛", "class_part": "🏛", "function": "⚡", "separator": "─",
    "comment": "💬", "other": "▪", "template": "🌐", "template_part": "🌐",
    "django_block": "🧩", "style": "🎨", "style_rule": "🎨",
    "script": "⚙️", "script_block": "⚡", "c_block": "⚙️",
    "logic_block": "🔁", "css_file": "🎨", "html_file": "🌐",
    "html_tag": "🏷️", "text": "📝",
    # No-code
    "model": "🏛", "form": "📋", "view": "🧩", "viewset": "🧩",
    "field": "🔡", "method": "⚡", "template_file": "🌐",
    "template_tag": "🏷️", "meta": "⚙️",
}

SEARCH_AUTO_EXPAND_LIMIT = 30


class BlockListToolbar(Gtk.Box):
    """Barre d'outils identique à celle de l'éditeur de blocs : libellé,
    badge de compteur, champ de recherche, ➕ Ajouter, ⬇ Tout déplier,
    ⬆ Tout replier. L'appelant fournit les callbacks ; ce widget ne fait
    aucune hypothèse sur le contenu (modèles, formulaires, vues…)."""

    def __init__(self, label_text: str, on_search_changed, on_add=None,
                 on_expand_all=None, on_collapse_all=None, add_tooltip=""):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        set_margins(self, 8)

        self.append(Gtk.Label(label=label_text, css_classes=["toolbar-label"]))
        self.lbl_count = Gtk.Label(label="0")
        self.lbl_count.add_css_class("block-count-badge")
        self.append(self.lbl_count)

        # Bouton bascule : la recherche + les boutons qui la suivent sont
        # encombrants et masqués par défaut pour laisser toute la place au
        # bloc (la liste de cartes en dessous). Un clic les fait apparaître
        # (on peut alors chercher / ajouter / tout déplier / tout replier),
        # un second clic les fait redisparaître.
        self.btn_toggle_search = Gtk.ToggleButton(icon_name="edit-find-symbolic")
        self.btn_toggle_search.set_tooltip_text(t("widgets/block_list_shell.py:toggle_search"))
        self.btn_toggle_search.add_css_class("toolbar-btn")
        self.btn_toggle_search.connect("toggled", self._on_toggle_search)
        self.append(self.btn_toggle_search)

        # Boîte regroupant la recherche et les boutons qui la suivent —
        # masquée tant que btn_toggle_search n'est pas activé.
        self._search_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._search_box.set_hexpand(True)
        self._search_box.set_visible(False)
        self.append(self._search_box)

        self.search_entry = Gtk.Entry()
        self.search_entry.set_placeholder_text(t("widgets/block_list_shell.py:search"))
        self.search_entry.set_hexpand(True)
        self._debounce_id = None

        def _debounced(entry):
            if self._debounce_id is not None:
                GLib.source_remove(self._debounce_id)

            def _fire():
                self._debounce_id = None
                on_search_changed(entry)
                return False
            self._debounce_id = GLib.timeout_add(250, _fire)

        self.search_entry.connect("changed", _debounced)
        self._search_box.append(self.search_entry)

        if on_add is not None:
            btn_add = Gtk.Button(icon_name="list-add-symbolic")
            btn_add.set_tooltip_text(add_tooltip or t("widgets/block_list_shell.py:add"))
            btn_add.add_css_class("ctrl-btn-start")
            btn_add.connect("clicked", on_add)
            self._search_box.append(btn_add)

        if on_expand_all is not None:
            btn = Gtk.Button(icon_name="go-down-symbolic")
            btn.set_tooltip_text(t("widgets/block_list_shell.py:103:34"))
            btn.add_css_class("toolbar-btn")
            btn.connect("clicked", on_expand_all)
            self._search_box.append(btn)

        if on_collapse_all is not None:
            btn = Gtk.Button(icon_name="go-up-symbolic")
            btn.set_tooltip_text(t("widgets/block_list_shell.py:110:34"))
            btn.add_css_class("toolbar-btn")
            btn.connect("clicked", on_collapse_all)
            self._search_box.append(btn)

    def _on_toggle_search(self, btn):
        self._search_box.set_visible(btn.get_active())

    def set_count(self, n: int):
        self.lbl_count.set_text(str(n))


class NoCodeBlockCard(Gtk.Box):
    """Carte de bloc no-code — même header, même barre d'accent, même
    navigation clavier que BlockCard (widgets/block_card.py), mais le
    corps repliable est un formulaire fourni par l'appelant au lieu
    d'un GtkSource.View de code brut.

    ``block`` : dict {type, name, code, hierarchical_id} — ``code`` sert
    uniquement à la recherche et à l'aperçu lecture-seule (le formulaire
    est la seule interface d'édition réelle : il persiste lui-même ses
    changements, exactement comme les formulaires actuels des dialogues
    no-code, aucune extraction de texte n'est nécessaire ici).

    ``body_builder(block) -> Gtk.Widget`` : construit le formulaire
    d'édition, appelé une seule fois, à la première ouverture (lazy),
    puis mis en cache.
    """

    def __init__(self, block: dict, body_builder, on_delete_cb=None,
                 on_move_cb=None, on_select_cb=None, can_delete=True,
                 can_move=True, view_code_title="", code_lang="python",
                 extra_actions=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.block = block
        self.body_builder = body_builder
        self.on_delete_cb = on_delete_cb
        self.on_move_cb = on_move_cb
        self.on_select_cb = on_select_cb
        self.can_delete = can_delete
        self.can_move = can_move
        self.view_code_title = view_code_title
        self.code_lang = code_lang
        # Boutons additionnels dans le header, propres à un éditeur no-code
        # particulier (ex. bouton "🗂 Table" du constructeur de modèles) —
        # liste de (icône, tooltip, callback(block)). Optionnel : ne change
        # rien pour les appelants existants qui ne le fournissent pas.
        self.extra_actions = extra_actions or []
        self.selected = False
        self.expanded = False
        self._auto_expanded_by_search = False
        self._body_widget = None

        self.add_css_class("block-card")
        self._build_header()
        self._build_body_slot()

    # ── HEADER (reproduction fidèle de BlockCard._build_header) ─────────
    def _build_header(self):
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        header.add_css_class("block-card-header")
        set_margins(header, 8)
        header.set_margin_start(12)

        icon = TYPE_ICONS.get(self.block.get("type", ""), "▪")
        header.append(Gtk.Label(label=icon, css_classes=["block-icon"]))

        badge = Gtk.Label(label=self.block.get("type", "").upper())
        badge.add_css_class("block-badge")
        badge.add_css_class(f"badge-{self.block.get('type', 'other')}")
        header.append(badge)

        name_text = self.block.get("hierarchical_id", "")
        block_name = t_const(self.block.get("name", ""), "parser.py")  # noms de blocs français du parseur : traduits à l'affichage
        display = f"{name_text}  {block_name}" if (block_name and name_text and block_name != name_text) else (block_name or name_text or t("widgets/block_card.py:tip:bloc"))
        lbl_name = Gtk.Label(label=display)
        lbl_name.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        lbl_name.set_hexpand(True)
        lbl_name.set_xalign(0)
        lbl_name.add_css_class("block-name")
        lbl_name.set_tooltip_text(block_name)
        header.append(lbl_name)
        self.lbl_name = lbl_name
        self._name_display_text = display

        if self.can_move:
            btn_up = Gtk.Button(icon_name="go-up-symbolic")
            btn_up.set_tooltip_text(t("widgets/block_list_shell.py:194:37"))
            btn_up.add_css_class("block-action-btn")
            btn_up.connect("clicked", lambda *_: self._move(-1))
            btn_down = Gtk.Button(icon_name="go-down-symbolic")
            btn_down.set_tooltip_text(t("widgets/block_list_shell.py:198:39"))
            btn_down.add_css_class("block-action-btn")
            btn_down.connect("clicked", lambda *_: self._move(1))
            header.append(btn_up)
            header.append(btn_down)

        for icon, tooltip, callback in self.extra_actions:
            btn_extra = glyph_button(icon, tooltip)
            btn_extra.add_css_class("block-action-btn")
            btn_extra.connect("clicked", lambda *_x, _cb=callback: _cb(self.block))
            header.append(btn_extra)

        if self.view_code_title:
            btn_view = Gtk.Button(icon_name="view-reveal-symbolic")
            btn_view.set_tooltip_text(t("widgets/block_list_shell.py:212:39"))
            btn_view.add_css_class("block-action-btn")
            btn_view.connect("clicked", self._view_generated_code)
            header.append(btn_view)

        btn_edit = Gtk.Button(icon_name="document-edit-symbolic")
        btn_edit.set_tooltip_text(t("widgets/block_list_shell.py:218:35"))
        btn_edit.add_css_class("block-action-btn")
        btn_edit.add_css_class("btn-edit")
        btn_edit.connect("clicked", self._toggle_edit)
        header.append(btn_edit)

        if self.can_delete:
            btn_del = Gtk.Button(icon_name="window-close-symbolic")
            btn_del.set_tooltip_text(t("widgets/block_list_shell.py:226:38"))
            btn_del.add_css_class("block-action-btn")
            btn_del.add_css_class("btn-delete")
            btn_del.connect("clicked", self._do_delete)
            header.append(btn_del)

        gesture = Gtk.GestureClick.new()
        gesture.set_button(1)
        gesture.connect("released", self._on_header_click)
        header.add_controller(gesture)

        header.set_can_focus(True)
        header.set_focusable(True)
        self.header = header
        header_key_ctrl = Gtk.EventControllerKey()
        header_key_ctrl.connect("key-pressed", self._on_header_key_pressed)
        header.add_controller(header_key_ctrl)

        self.append(header)

        bar = Gtk.Box()
        bar.set_size_request(-1, 2)
        bar.add_css_class("block-accent-bar")
        bar.add_css_class(f"accent-{self.block.get('type', 'other')}")
        self.append(bar)

    def _build_body_slot(self):
        self.body_slot = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(self.body_slot, 0)
        self.body_slot.set_margin_start(12)
        self.body_slot.set_margin_end(12)
        self.body_slot.set_margin_bottom(8)
        self.body_slot.set_visible(False)
        self.append(self.body_slot)

    # ── Clic / sélection ─────────────────────────────────────────────
    def _on_header_click(self, gesture, n_press, x, y):
        self.header.grab_focus()
        if self.on_select_cb:
            self.on_select_cb(self)

    def set_selected(self, selected: bool):
        self.selected = selected
        if selected:
            self.add_css_class("block-selected")
        else:
            self.remove_css_class("block-selected")

    # ── Navigation clavier (reproduction fidèle de BlockCard) ────────
    def _on_header_key_pressed(self, controller, keyval, keycode, state):
        ctrl = bool(state & Gdk.ModifierType.CONTROL_MASK)
        if keyval == Gdk.KEY_Down:
            if ctrl:
                self._move(1)
            else:
                nxt = self.get_next_sibling()
                while nxt is not None and (not hasattr(nxt, "header") or not nxt.get_visible()):
                    nxt = nxt.get_next_sibling()
                if nxt is not None:
                    if self.on_select_cb:
                        self.on_select_cb(nxt)
                    nxt.header.grab_focus()
            return True
        if keyval == Gdk.KEY_Up:
            if ctrl:
                self._move(-1)
            else:
                prv = self.get_prev_sibling()
                while prv is not None and (not hasattr(prv, "header") or not prv.get_visible()):
                    prv = prv.get_prev_sibling()
                if prv is not None:
                    if self.on_select_cb:
                        self.on_select_cb(prv)
                    prv.header.grab_focus()
            return True
        if keyval == Gdk.KEY_Home:
            parent = self.get_parent()
            first = parent.get_first_child() if parent is not None else None
            while first is not None and (not hasattr(first, "header") or not first.get_visible()):
                first = first.get_next_sibling()
            if first is not None:
                if self.on_select_cb:
                    self.on_select_cb(first)
                first.header.grab_focus()
            return True
        if keyval == Gdk.KEY_End:
            parent = self.get_parent()
            child = parent.get_first_child() if parent is not None else None
            last = None
            while child is not None:
                if hasattr(child, "header") and child.get_visible():
                    last = child
                child = child.get_next_sibling()
            if last is not None:
                if self.on_select_cb:
                    self.on_select_cb(last)
                last.header.grab_focus()
            return True
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space):
            if self.on_select_cb:
                self.on_select_cb(self)
            self._toggle_edit()
            return True
        if keyval in (Gdk.KEY_Delete, Gdk.KEY_KP_Delete) and self.can_delete:
            self._do_delete()
            return True
        return False

    # ── Déplier / replier (construction paresseuse du formulaire) ────
    def _toggle_edit(self, *_):
        if not self.expanded and self._body_widget is None:
            self._body_widget = self.body_builder(self.block)
            self.body_slot.append(self._body_widget)
        self.expanded = not self.expanded
        self.body_slot.set_visible(self.expanded)

    def _view_generated_code(self, *_):
        dialog = Gtk.Dialog(title=self.view_code_title or t_const(self.block.get("name", ""), "parser.py"), transient_for=self.get_root())
        dialog.add_css_class("rounded-dialog")
        dialog.set_default_size(700, 450)
        from ..config import enable_window_controls, apply_dark_source_scheme
        enable_window_controls(dialog, self.view_code_title or t_const(self.block.get("name", ""), "parser.py"))
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)
        scroll.set_hexpand(True)
        tv = GtkSource.View()
        tv.set_editable(False)
        tv.set_monospace(True)
        tv.set_wrap_mode(Gtk.WrapMode.WORD)
        tv.set_show_line_numbers(True)
        tv.add_css_class("code-editor")
        buf = GtkSource.Buffer()
        language = resolve_gtksource_language(self.code_lang)
        if language is not None:
            buf.set_language(language)
        apply_dark_source_scheme(buf)
        colorier_tampon(buf, self.code_lang)
        buf.set_text(self.block.get("code", ""))
        tv.set_buffer(buf)
        scroll.set_child(tv)
        dialog.get_content_area().append(scroll)
        dialog.present()

    def _do_delete(self, *_):
        if self.on_delete_cb:
            self.on_delete_cb(self.block)

    def _move(self, direction):
        if self.on_move_cb:
            self.on_move_cb(self.block, direction)

    # ── Recherche (reproduction fidèle de _on_block_search_changed) ──
    def highlight_name_match(self, query):
        if not query:
            self.lbl_name.set_text(self._name_display_text)
            return
        text = self._name_display_text
        idx = text.lower().find(query.lower())
        if idx < 0:
            self.lbl_name.set_text(text)
            return
        before, match, after = text[:idx], text[idx:idx + len(query)], text[idx + len(query):]
        self.lbl_name.set_markup(tf("widgets/block_list_shell.py:388:35", GLib.markup_escape_text(before), GLib.markup_escape_text(match), GLib.markup_escape_text(after)))


def apply_block_search(cards: list, query: str, auto_expand_limit: int = SEARCH_AUTO_EXPAND_LIMIT, toast_cb=None):
    """Filtre une liste de NoCodeBlockCard selon le nom ou le code généré —
    exactement la même logique que BlockEditorView._on_block_search_changed :
    ouvre automatiquement les blocs correspondants, referme les autres,
    surligne le nom trouvé."""
    query = (query or "").strip().lower()
    match_count = 0
    expanded_count = 0
    for card in cards:
        block = card.block
        if not query:
            card.set_visible(True)
            card.highlight_name_match(None)
            if card._auto_expanded_by_search:
                if card.expanded:
                    card._toggle_edit()
                card._auto_expanded_by_search = False
            continue
        name = (block.get("name", "") + " " + t_const(block.get("name", ""), "parser.py")).lower()  # nom d'origine et nom affiché
        code = block.get("code", "").lower()
        hid = block.get("hierarchical_id", "")
        is_num_query = bool(re.fullmatch(r"[\d.]+", query))
        match = (hid == query) if is_num_query else (query in name or query in code)
        card.set_visible(match)
        if match:
            match_count += 1
            card.add_css_class("block-search-match")
            card.highlight_name_match(query if query in name else None)
            if expanded_count < auto_expand_limit:
                if not card.expanded:
                    card._auto_expanded_by_search = True
                    card._toggle_edit()
                expanded_count += 1
            else:
                if card.expanded and card._auto_expanded_by_search:
                    card._toggle_edit()
                    card._auto_expanded_by_search = False
        else:
            card.remove_css_class("block-search-match")
            card.highlight_name_match(None)
            if card.expanded:
                card._toggle_edit()
            card._auto_expanded_by_search = False
    if toast_cb and query and match_count > auto_expand_limit:
        toast_cb(tf("widgets/block_list_shell.py:435:19", match_count))
    return match_count


def expand_all(cards: list):
    for card in cards:
        if not card.expanded:
            card._toggle_edit()


def collapse_all(cards: list):
    for card in cards:
        if card.expanded:
            card._toggle_edit()


def handle_list_key_nav(cards: list, keyval, on_select_cb, get_root):
    """Reproduction de BlockEditorView._on_blocks_key_pressed : si aucune
    carte n'a le focus, amorce la navigation clavier sur la première/
    dernière carte visible."""
    if keyval not in (Gdk.KEY_Up, Gdk.KEY_Down):
        return False
    visible = [c for c in cards if c.get_visible()]
    if not visible:
        return False
    root = get_root()
    focused = root.get_focus() if root else None
    for card in visible:
        if focused is not None and focused is card.header:
            return False
    target = visible[0] if keyval == Gdk.KEY_Down else visible[-1]
    if on_select_cb:
        on_select_cb(target)
    target.header.grab_focus()
    return True
