"""Barre d'activité verticale façon VS Code — colonne d'icônes fixée sur le
bord gauche de la fenêtre. Objectif : les constructeurs no-code (Modèles,
Formulaires, Vues, Logique, Templates, URLs, Admin, Migrations, Middleware/
Celery, Natif C/C++, JavaScript, CSS, README, Documentation, Signals,
Templatetags) sont exposés en un clic, en permanence visibles, comme la
barre d'icônes de gauche de VS Code (Explorateur/Recherche/Git/Extensions/
Paramètres) — plutôt qu'enfouis dans une longue liste défilante du control
panel.

Ne duplique aucun dialogue : chaque bouton appelle directement les méthodes
publiques `open_*` déjà exposées par ControlPanel (widgets/control_panel.py).

Simple, comme demandé : un simple Gtk.Box vertical, les boutons empilés
un en dessous de l'autre dans l'ordre, dans un ScrolledWindow (scroll
vertical seulement, jamais horizontal) si la hauteur manque. (Une variante
en Gtk.FlowBox vertical, repliant sur plusieurs colonnes selon la hauteur
disponible, a été essayée mais donnait un rendu cassé : la deuxième colonne
débordait du cadre fixe de 48px.)

Boutons "Explorateur universel no-code" / "Utiliser une commande système" /
"Utiliser un module Python" retirés à la demande (leur infrastructure
partagée reste utilisée ailleurs, ex. le bouton "＋ Dépendance" des autres
constructeurs — voir universal_builder_dialog.py).
"""
from ..i18n import t, t_const
import gi
from ..i18n import tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
from ..ui_icons import glyph_button, set_glyph, collapse_toggle


class ActivityBar(Gtk.Box):
    """Colonne étroite (48px, peut s'élargir par colonnes de 48px si besoin)
    d'icônes-boutons. `control_panel` fournit les méthodes `open_*` pour les
    constructeurs no-code ; les callbacks
    `on_toggle_explorer`/`on_toggle_panel`/`on_toggle_terminal`/`on_settings`
    couvrent les mêmes actions que les boutons ☰/⚙/🖥 déjà présents dans
    la headerbar de app.py, pour rester cohérent avec les raccourcis F8/F9/F12
    existants plutôt que d'introduire un second système de visibilité."""

    def __init__(self, control_panel, on_toggle_explorer=None, on_toggle_panel=None,
                 on_toggle_terminal=None, on_settings=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.add_css_class("activity-bar")
        self.set_hexpand(False)
        self.set_vexpand(True)
        self.set_size_request(48, -1)
        # Aucun enfant (icône, séparateur...) ne doit jamais déborder visuellement
        # de cette colonne, quelle que soit la hauteur de la fenêtre.
        self.set_overflow(Gtk.Overflow.HIDDEN)

        # ── Vues / panneaux (équivalent Explorateur/Recherche/Terminal de VS
        # Code) : toujours en haut, une seule colonne fixe, jamais scrollée.
        top = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        top.add_css_class("gy-band")  # bandeau commun ; une cellule à bordure colorée par vue
        self.append(top)
        for _cb, _ic, _key, _cls in ((on_toggle_explorer, "📁", "widgets/activity_bar.py:g:58:42", "gy-band-files"),
                                     (on_toggle_panel, "🧰", "widgets/activity_bar.py:g:59:42", "gy-band-ctrl"),
                                     (on_toggle_terminal, "🖥", "widgets/activity_bar.py:r:62:42", "gy-band-term")):
            if _cb is not None:
                _cell = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); _cell.add_css_class("gy-band-cell"); _cell.add_css_class(_cls)
                self._add_button(_cell, _ic, t(_key), _cb); top.append(_cell)

        # ── Constructeurs no-code — même ordre que la section « Éditeurs
        # Django » du control panel (structure de données → logique →
        # routage → admin → config → outils transverses).
        # NOTE dédoublonnage icônes : "Constructeur Natif C/C++" utilisait
        # ⚙️ (engrenage), strictement le même glyphe que "Paramètres du
        # projet" tout en bas de cette même barre (⚙ sans variateur —
        # visuellement identique) → confusion entre 2 boutons différents
        # dans la même colonne. Remplacé par 🔩, non utilisé ailleurs dans
        # cette barre.
        # Second passage (audit croisé avec block_card.py, toujours visible
        # en même temps que cette barre pendant l'édition) : "Migrations
        # Django" utilisait 🧬, exactement l'icône déjà établie partout
        # ailleurs dans l'app (45+ occurrences) pour « Éditer la logique /
        # no-code » (bouton 🧬 de BlockCard, boutons « 🧬 Éditer la logique »
        # de tous les constructeurs Django/JS/C). Migrations n'a aucun
        # rapport avec l'édition de logique → remplacé par 🪜 (chaque
        # migration = une marche/étape), et même changement répercuté dans
        # le titre + le résumé de widgets/django_migrations_dialog.py pour
        # rester cohérent. Le bouton "Constructeur Admin / AppConfig" (🛠)
        # entrait aussi en collision avec le bouton "Compiler" de
        # block_card.py (🛠️ — même glyphe de base, avec/sans variateur) :
        # c'est ce dernier qui a été changé (🔨), car contextuel à un seul
        # bloc C/C++ plutôt que la navigation globale de cette barre.
        no_code_buttons = [
            ("🏗", t("widgets/activity_bar.py:v:89:21"), control_panel.open_models_builder),
            ("📋", t("widgets/activity_bar.py:v:90:21"), control_panel.open_forms_builder),
            ("🧩", t("widgets/activity_bar.py:v:91:21"), control_panel.open_views_builder),
            ("🧠", t("widgets/activity_bar.py:v:92:21"), control_panel.open_logic_builder),
            ("🧭", t("widgets/activity_bar.py:v:93:21"), control_panel.open_templates_builder),
            ("🔗", t("widgets/activity_bar.py:v:94:21"), control_panel.open_middleware_celery),
            ("🌐", t("widgets/activity_bar.py:v:95:21"), control_panel.open_urls_editor),
            ("🛠", t("widgets/activity_bar.py:v:96:21"), control_panel.open_admin_builder),
            ("🪜", "Migrations Django", control_panel.open_migrations),
            ("🤖", t("widgets/activity_bar.py:v:98:21"), control_panel.open_ia_model_builder),
            ("🔩", t("widgets/activity_bar.py:v:99:21"), control_panel.open_native_builder),
            ("📜", t("widgets/activity_bar.py:v:100:21"), control_panel.open_js_builder),
            ("🎨", t("widgets/activity_bar.py:v:101:21"), control_panel.open_css_builder),
            ("📝", t("widgets/activity_bar.py:v:102:21"), control_panel.open_readme_builder),
            # Ex-section « Éditeurs Django » du control panel, 2 derniers
            # outils déplacés ici (ne dupliquaient rien, mais restaient les
            # seuls boutons encore dans le control panel). Boutons "Utiliser
            # une commande système" / "Utiliser un module Python" /
            # "Explorateur universel no-code" retirés à la demande, avec
            # leurs points d'entrée dans control_panel.py et use_dialog.py
            # (l'infrastructure partagée derrière — UniversalBuilderDialog,
            # shell_command_analyzer, external_module_inspector — reste en
            # place car réutilisée ailleurs, ex. le bouton "＋ Dépendance").
            ("🔔", "Signals Builder", control_panel.open_signals_builder),
            ("🏷️", "Templatetags Builder", control_panel.open_templatetags_builder),
        ]
        # Simple Gtk.Box vertical — même principe que la section `top`
        # ci-dessus (toggle Explorateur/Panneau/Terminal) : les boutons
        # s'empilent un en dessous de l'autre, un point c'est tout. Le
        # FlowBox vertical essayé précédemment repliait sur plusieurs
        # colonnes dès que la hauteur manquait, ce qui débordait du cadre
        # de 48px et donnait un rendu cassé (grille de lignes visible à
        # l'écran).
        no_code_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for icon, tooltip, handler in no_code_buttons:
            self._add_button(no_code_box, icon, tooltip, handler)
        # Scrollable verticalement (jamais horizontalement, la barre reste
        # à 48px de large) : si la fenêtre est trop basse pour les 18
        # boutons, on scrolle au lieu de les tasser ou de déborder.
        no_code_scroller = Gtk.ScrolledWindow()
        no_code_scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        no_code_scroller.set_vexpand(True)
        no_code_scroller.set_hexpand(False)
        # Sans ça, un GtkScrolledWindow ne connaît pas la largeur naturelle
        # de son enfant et se réduit à 0px (la barre entière disparaissait) :
        # on fixe explicitement 48px, largeur des boutons de la barre.
        no_code_scroller.set_min_content_width(48)
        no_code_scroller.set_propagate_natural_width(True)
        no_code_scroller.set_child(no_code_box)
        self.append(collapse_toggle(no_code_scroller))  # flèche : constructeurs no-code masqués au démarrage
        self.append(no_code_scroller)

        if on_settings is not None:
            bottom = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            bottom.set_valign(Gtk.Align.END)  # reste en bas même quand les no-code sont masqués
            # Un seul des deux prend l'espace libre : le défileur des no-code quand il est affiché (sinon les deux
            # se partageaient la hauteur à moitié et les boutons étaient tassés), le bas de barre quand il est masqué.
            _sync_bottom = lambda *_: bottom.set_vexpand(not no_code_scroller.get_visible())
            no_code_scroller.connect("notify::visible", _sync_bottom); _sync_bottom()
            self.append(bottom)
            self._add_separator(bottom)
            self._add_button(bottom, "⚙", t("widgets/activity_bar.py:g:143:44"), on_settings)
            self._add_button(bottom, "🔧", "Configuration Django (settings.py)", control_panel.open_settings_editor)

    def _make_button(self, icon, tooltip, handler):
        btn = glyph_button(icon, tooltip)
        btn.add_css_class("activity-bar-btn")
        btn.add_css_class("flat")
        btn.set_tooltip_text(tooltip)
        btn.connect("clicked", handler)
        return btn

    def _add_button(self, container, icon, tooltip, handler):
        btn = self._make_button(icon, tooltip, handler)
        container.append(btn)
        return btn

    def _add_separator(self, container):
        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        sep.set_margin_top(4)
        sep.set_margin_bottom(4)
        sep.set_margin_start(8)
        sep.set_margin_end(8)
        container.append(sep)


class PluginActivityBar(Gtk.Box):
    """Barre d'activité verticale — même style et même largeur fixe
    (48px) que ActivityBar ci-dessus — mais réservée aux PLUGINS
    installés (widgets/plugin_loader.py), fixée sur le bord DROIT de la
    fenêtre (ActivityBar reste seule à gauche, pour les constructeurs
    no-code — jamais mélangés dans la même colonne).

    Un bouton 🔌 par plugin détecté dans le dossier plugins/, ouvrant
    directement son dialogue au clic — réutilise TEL QUEL
    ControlPanel._open_plugin_dialog (jamais un second système de
    chargement de plugin, cf. plugin_loader.py). Boutons 🔄/➕ en bas :
    mêmes actions (_rescan_plugins/_install_plugin) que la section
    « Plugins » du panneau de contrôle — jamais dupliquées, juste un
    second point d'entrée vers le même code.

    `refresh()` reconstruit la liste des boutons depuis le disque ; se
    déclenche automatiquement à chaque install/désinstall/rescan géré par
    le control panel une fois cette barre enregistrée via
    `control_panel.register_plugin_bar(self)` (voir app.py).

    `on_toggle_api_enabled` (optionnel) : callback du Gtk.Switch qui active/
    désactive ENTIÈREMENT le serveur API plugins (voir plugin_api_server.py).
    `on_open_api_config` (optionnel) : callback du bouton ⚙️ qui ouvre la
    modale de configuration (type d'exposition local/réseau local/.onion +
    gestion du jeton).

    `on_toggle_update_enabled` / `on_open_update_config` (optionnels) :
    mêmes rôles, mais pour le canal de mise à jour de projet (voir
    project_update_server.py) — serveur INDÉPENDANT du précédent (port,
    jeton et mode d'exposition propres), affiché dans un second groupe
    switch + bouton 🛰️ juste en dessous.

    Dans les deux cas la barre elle-même ne décide jamais du mode ni ne
    génère de jeton, elle se contente d'afficher l'état déjà en config et de
    déléguer à l'app. `refresh_api_state()` / `refresh_update_state()`
    relisent la config (activé ?, mode courant) et mettent à jour le switch
    et l'info-bulle du bouton correspondant ; appelées au constructeur et
    par l'app après chaque changement."""

    _API_MODE_ICON = {"local": "🔒", "network": "🌐", "onion": "🧅"}
    _API_MODE_LABEL = {
        "local":   "local uniquement (127.0.0.1)",
        "network": "réseau local (HTTPS)",
        "onion":   "service .onion indépendant",
    }

    def __init__(self, control_panel, on_toggle_api_enabled=None, on_open_api_config=None,
                 on_toggle_update_enabled=None, on_open_update_config=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.control_panel = control_panel
        self.add_css_class("activity-bar")
        self.set_hexpand(False)
        self.set_vexpand(True)
        self.set_size_request(48, -1)
        self.set_overflow(Gtk.Overflow.HIDDEN)

        self._plugins_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        # Scrollable verticalement (jamais horizontalement) — même raison
        # que le ScrolledWindow des constructeurs no-code dans ActivityBar :
        # le nombre de plugins installés n'est pas borné.
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_vexpand(True)
        scroller.set_hexpand(False)
        scroller.set_min_content_width(48)
        scroller.set_propagate_natural_width(True)
        scroller.set_child(self._plugins_box)
        self._arrow = None  # posée après la construction de `bottom` (voir plus bas)
        self.append(scroller)

        bottom = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.append(bottom)
        self._add_separator(bottom)
        self._add_button(bottom, "🔄", t("widgets/activity_bar.py:g:240:41"), self.control_panel._rescan_plugins)
        self._add_button(bottom, "➕", t("widgets/activity_bar.py:v:242:40"), self.control_panel._install_plugin)

        self._arrow = collapse_toggle(scroller, bottom)  # plugins masqués au démarrage
        self.prepend(self._arrow)

        def _sync_collapsed(*_):
            """Replié : la barre ne garde que la flèche (ni 48 px de large, ni colonne pleine hauteur) et libère l'espace."""
            shown = scroller.get_visible()
            self.set_size_request(48 if shown else -1, -1)
            self.set_vexpand(shown)
            self.set_valign(Gtk.Align.FILL if shown else Gtk.Align.START)
        self._arrow.connect("clicked", _sync_collapsed)   # après le gestionnaire de collapse_toggle (connecté avant)
        _sync_collapsed()
        self._api_switch, self._api_config_btn = self._build_toggle_group(
            bottom, on_toggle_api_enabled, on_open_api_config, "⚙️")
        self._update_switch, self._update_config_btn = self._build_toggle_group(
            bottom, on_toggle_update_enabled, on_open_update_config, "🛰️")

        if self._api_switch is not None or self._api_config_btn is not None:
            self.refresh_api_state()
        if self._update_switch is not None or self._update_config_btn is not None:
            self.refresh_update_state()

    def _build_toggle_group(self, container, on_toggle, on_open_config, config_icon):
        """Construit un groupe switch + bouton de configuration (utilisé
        deux fois : API plugins et canal de mise à jour de projet). Ne fait
        rien et renvoie (None, None) si ni l'un ni l'autre callback n'est
        fourni — un canal absent n'ajoute aucun bouton."""
        if on_toggle is None and on_open_config is None:
            return None, None

        self._add_separator(container)
        switch = None
        config_btn = None

        if on_toggle is not None:
            switch_wrap = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
            switch_wrap.set_halign(Gtk.Align.CENTER)
            switch_wrap.set_margin_top(2)
            switch_wrap.set_margin_bottom(2)
            switch = Gtk.Switch()
            switch.connect("state-set", on_toggle)
            switch_wrap.append(switch)
            container.append(switch_wrap)

        if on_open_config is not None:
            config_btn = self._add_button(container, config_icon, "", on_open_config)

        return switch, config_btn

    def refresh_api_state(self) -> None:
        """Relit `plugin_api_enabled`/`plugin_api_mode` en config et met à
        jour le switch et l'info-bulle du bouton ⚙️ en conséquence. Appelé
        au constructeur et par l'app après chaque changement (activation/
        désactivation, ou changement de mode depuis la modale de
        configuration) — cette barre ne décide jamais elle-même de l'état,
        elle se contente d'afficher celui déjà en config."""
        cfg = self.control_panel.get_config()
        enabled = cfg.get("plugin_api_enabled", False)
        mode = cfg.get("plugin_api_mode", "local")
        mode_label = t_const(self._API_MODE_LABEL.get(mode, mode), "widgets/activity_bar.py")

        if self._api_switch is not None:
            self._api_switch.set_active(enabled)
            self._api_switch.set_state(enabled)
            self._api_switch.set_tooltip_text(
                tf("widgets/activity_bar.py:v:297:16",
                   t("widgets/activity_bar.py:g:296:33") if enabled else t("widgets/activity_bar.py:g:296:60"), mode_label))

        if self._api_config_btn is not None:
            icon = self._API_MODE_ICON.get(mode, "🔒") if enabled else "🔌"
            set_glyph(self._api_config_btn, "⚙️")
            self._api_config_btn.set_tooltip_text(
                tf("widgets/activity_bar.py:v:304:16", icon, mode_label, t("widgets/activity_bar.py:g:304:19") if enabled else t("widgets/activity_bar.py:g:304:46")))

    def refresh_update_state(self) -> None:
        """Même rôle que `refresh_api_state()` ci-dessus, mais pour le canal
        de mise à jour de projet (`project_update_enabled`/
        `project_update_mode`) — état totalement indépendant."""
        cfg = self.control_panel.get_config()
        enabled = cfg.get("project_update_enabled", False)
        mode = cfg.get("project_update_mode", "local")
        mode_label = t_const(self._API_MODE_LABEL.get(mode, mode), "widgets/activity_bar.py")

        if self._update_switch is not None:
            self._update_switch.set_active(enabled)
            self._update_switch.set_state(enabled)
            self._update_switch.set_tooltip_text(
                tf("widgets/activity_bar.py:g:319:16", t("widgets/activity_bar.py:g:319:53") if enabled else t("widgets/activity_bar.py:g:319:79"), mode_label))

        if self._update_config_btn is not None:
            icon = self._API_MODE_ICON.get(mode, "🔒") if enabled else "🔌"
            set_glyph(self._update_config_btn, "🛰️")
            self._update_config_btn.set_tooltip_text(
                tf("widgets/activity_bar.py:g:326:16", icon, mode_label, t("widgets/activity_bar.py:g:327:19") if enabled else t("widgets/activity_bar.py:g:327:45")))

    def refresh(self) -> None:
        from .plugin_loader import get_plugins_dir, list_plugin_files, load_plugin

        child = self._plugins_box.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self._plugins_box.remove(child)
            child = nxt

        plugins_dir = get_plugins_dir(self.control_panel.get_config())
        files = list_plugin_files(plugins_dir)
        if not files:
            return
        for idx, path in enumerate(files, start=1):
            dialog_cls, display_name, error = load_plugin(path)
            btn = Gtk.Button(icon_name="dialog-warning-symbolic" if error else None)
            if not error:
                btn.set_label(str(idx))
            btn.add_css_class("activity-bar-btn")
            btn.add_css_class("flat")
            btn.set_tooltip_text(error or display_name or path.stem)
            if error:
                btn.set_sensitive(False)
            else:
                btn.connect("clicked", lambda *_a, p=path: self.control_panel._open_plugin_dialog(p))
            # Clic droit → popover Désinstaller (même action que le 🗑 de l'ancienne
            # liste du control panel, adapté à la barre verticale 48px).
            gesture = Gtk.GestureClick.new()
            gesture.set_button(3)
            gesture.connect("pressed", self._on_plugin_btn_right_click, btn, path)
            btn.add_controller(gesture)
            self._plugins_box.append(btn)

    def _on_plugin_btn_right_click(self, gesture, n_press, x, y, btn, path):
        popover = Gtk.Popover()
        popover.set_parent(btn)
        popover.set_autohide(True)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        box.set_margin_top(4); box.set_margin_bottom(4)
        box.set_margin_start(6); box.set_margin_end(6)
        lbl = Gtk.Label(label=path.stem)
        lbl.add_css_class("dim-label")
        lbl.set_xalign(0)
        box.append(lbl)
        box.append(Gtk.Separator())
        btn_del = Gtk.Button( icon_name="user-trash-symbolic")
        btn_del.set_tooltip_text(t("widgets/activity_bar.py:374:34"))
        btn_del.add_css_class("destructive-action")
        btn_del.connect("clicked", lambda *_: (popover.popdown(), self.control_panel._confirm_remove_plugin(path)))
        box.append(btn_del)
        popover.set_child(box)
        popover.popup()

    def _make_button(self, icon, tooltip, handler):
        btn = glyph_button(icon, tooltip)
        btn.add_css_class("activity-bar-btn")
        btn.add_css_class("flat")
        btn.set_tooltip_text(tooltip)
        btn.connect("clicked", handler)
        return btn

    def _add_button(self, container, icon, tooltip, handler):
        btn = self._make_button(icon, tooltip, handler)
        container.append(btn)
        return btn

    def _add_separator(self, container):
        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        sep.set_margin_top(4)
        sep.set_margin_bottom(4)
        sep.set_margin_start(8)
        sep.set_margin_end(8)
        container.append(sep)
