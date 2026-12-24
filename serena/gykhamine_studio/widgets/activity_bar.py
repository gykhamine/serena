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

Les boutons d'activité restent empilés dans la colonne. Les constructeurs
no-code s'ouvrent, via le bouton ⇄, dans une GRILLE de boutons (Gtk.FlowBox
dans un popover, comme l'historique du navigateur) : plus de liste défilante
dans la colonne étroite (rognage des boutons, scrollbar par-dessus).

Boutons "Explorateur universel no-code" / "Utiliser une commande système" /
"Utiliser un module Python" retirés à la demande (leur infrastructure
partagée reste utilisée ailleurs, ex. le bouton "＋ Dépendance" des autres
constructeurs — voir universal_builder_dialog.py).
"""
import threading

from ..erreurs import signaler_erreur
from ..etat_systeme import CLES_SYSTEME, rapport
from ..i18n import t, t_const
from ..popover_borne import borner_popover
import gi
from ..i18n import tf
gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk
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
                 on_toggle_terminal=None, on_settings=None, on_notebook=None, on_presentations=None, on_autonomy=None, on_manuel=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.add_css_class("activity-bar")
        self.set_hexpand(False)
        self.set_vexpand(True)
        # Largeur : un bouton (48 px) + bordure/padding de cellule + marge du bandeau = ~62 px. Aucune scrollbar dans cette
        # colonne (voir plus bas, comme la v34) : rien ne se superpose aux boutons ni ne leur prend de la place.
        self.set_size_request(64, -1)

        # ── Vues / panneaux (équivalent Explorateur/Recherche/Terminal de VS
        # Code) : toujours en haut, une seule colonne fixe, jamais scrollée.
        top = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        top.add_css_class("gy-band")  # bandeau commun ; une cellule à bordure colorée par vue
        toggle_row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, vexpand=False, valign=Gtk.Align.START); self.append(toggle_row)  # bouton de bascule, hauteur d'un bouton, rien de plus
        top.set_valign(Gtk.Align.START)
        for _cb, _ic, _key, _cls in ((on_toggle_explorer, "📁", "widgets/activity_bar.py:g:58:42", "gy-band-files"),
                                     (on_toggle_panel, "🧰", "widgets/activity_bar.py:g:59:42", "gy-band-ctrl"),
                                     (on_toggle_terminal, "🖥", "widgets/activity_bar.py:r:62:42", "gy-band-term"),
                                     (on_notebook, "📓", "widgets/activity_bar.py:notebook", "gy-band-nb"),
                                     (on_presentations, "🎬", "widgets/activity_bar.py:presentations", "gy-band-nb"),
                                     (on_autonomy, "🦾", "widgets/activity_bar.py:autonomy", "gy-band-nb"),
                                     (on_manuel, "📖", "widgets/activity_bar.py:manuel", "gy-band-nb")):   # notebook natif, après le terminal, bordure rose, distincte du orange du Control Panel ; 📖 = manuel système, même bordure que les autres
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
            ("🪜", t("widgets/activity_bar.py:migrations"), control_panel.open_migrations),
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
            ("🔔", t("widgets/activity_bar.py:signals"), control_panel.open_signals_builder),
            ("🏷️", t("widgets/activity_bar.py:templatetags"), control_panel.open_templatetags_builder),
        ]
        # Bascule ⇄ : au clic, une GRILLE de boutons (Gtk.FlowBox dans un popover, comme l'historique du navigateur) avec tous les
        # constructeurs no-code. Plus de liste défilante dans la colonne étroite (c'était elle qui rognait les boutons et laissait
        # un blanc/une scrollbar par-dessus) : la colonne ne garde que les boutons d'activité.
        grid = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, min_children_per_line=3, max_children_per_line=4,
                           column_spacing=4, row_spacing=4)
        grid.add_css_class("gy-band")  # même bandeau que les boutons d'activité : icônes lisibles en thème clair comme en sombre
        for _side in ("top", "bottom", "start", "end"):
            getattr(grid, "set_margin_" + _side)(6)
        pop = Gtk.Popover(); cells = []
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        for icon, tooltip, handler in no_code_buttons:   # chaque bouton dans une cellule à bordure, comme les boutons d'activité
            _cell = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); _cell.add_css_class("gy-band-cell"); _cell.add_css_class("gy-band-ctrl"); _cell.add_css_class("gy-nocode-cell")
            self._add_button(_cell, icon, tooltip, lambda b, h=handler: (pop.popdown(), h(b))[1]).set_vexpand(True)   # la grille se referme dès qu'on choisit
            grid.append(_cell); cells.append(_cell)
        # Règle « POPOVERS GTK » : enveloppe ScrolledWindow (jamais de carré vide) ; le défilement ne sert que sur un très petit écran.
        grid_scroll = Gtk.ScrolledWindow(child=grid, hscrollbar_policy=Gtk.PolicyType.NEVER, vscrollbar_policy=Gtk.PolicyType.AUTOMATIC)
        grid_scroll.set_propagate_natural_width(True); grid_scroll.set_propagate_natural_height(True)
        grid_scroll.set_min_content_height(60)
        pop.set_child(grid_scroll)

        def _fit(*_):
            """AUCUNE taille fixe : à chaque ouverture, colonnes et taille des boutons se recalculent sur l'espace de la fenêtre (portrait, petite fenêtre : pas de débordement)."""
            root = self.get_root(); n = len(cells)
            if root is None or not n: return
            W = (root.get_width() or root.get_default_size()[0]) - self.get_width() - 48   # à droite de la colonne, marges et flèche déduites
            H = (root.get_height() or root.get_default_size()[1]) - 60
            def taille(c): return max(24, int(min(72, (W - 4 * (c - 1)) / c, (H - 8 * (-(-n // c) - 1)) / -(-n // c))))   # cellule carrée ; entre-cellules : 4 px en largeur, 8 px en hauteur (marges comprises)
            c = max(range(1, n + 1), key=lambda k: (taille(k), -abs(k - 4)))   # la plus grande cellule ; à taille égale, la grille la plus carrée
            sz = taille(c)
            for cl in cells: cl.set_size_request(sz, sz)
            for k in ("s", "m", "l"): grid.remove_css_class("gy-fluid-" + k)
            grid.add_css_class("gy-fluid-" + ("s" if sz < 40 else "l" if sz >= 60 else "m"))
            grid.set_max_children_per_line(c); grid.set_min_children_per_line(c)
            grid_scroll.set_max_content_width(max(60, int(W))); grid_scroll.set_max_content_height(max(60, int(H)))   # filet de sécurité : défilement plutôt que débordement
        pop.connect("show", _fit)
        top.set_vexpand(True)   # les boutons d'activité en haut ; le bas de barre (réglages) reste en bas
        self.append(top)
        _bascule = Gtk.MenuButton(label="⇄", direction=Gtk.ArrowType.RIGHT); _bascule.set_popover(pop)   # la grille s'ouvre à droite de la colonne
        for _w in (_bascule, _bascule.get_first_child()):
            if _w is not None: _w.add_css_class("flat"); _w.add_css_class("gy-collapse-btn")   # même style que l'ancienne flèche masquer/afficher (18 px)
        _bascule.set_tooltip_text(t("widgets/activity_bar.py:show_nocode"))
        toggle_row.append(_bascule)

        if on_settings is not None:
            bottom = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            bottom.set_valign(Gtk.Align.END)  # toujours en bas de la colonne
            bottom.set_vexpand(False)  # `top` prend l'espace libre ; le bas de barre reste en bas
            self.append(bottom)
            self._add_separator(bottom)
            bottom.append(self._bouton_systeme())
            self._add_button(bottom, "⚙", t("widgets/activity_bar.py:g:143:44"), on_settings)
            self._add_button(bottom, "🔧", t("widgets/activity_bar.py:settings_py"), control_panel.open_settings_editor)

    def _bouton_systeme(self):
        """Pourcentage de batterie ; au clic, batterie, durée de fonctionnement, volumes et débits (etat_systeme.py)."""
        textes = {k: t("serveur_fichiers:page_" + k) for k in CLES_SYSTEME}
        texte = Gtk.Label(label="…", xalign=0, selectable=True, wrap=True)
        for bord in ("top", "bottom", "start", "end"):
            getattr(texte, "set_margin_" + bord)(10)
        pop = Gtk.Popover()
        pop.set_child(Gtk.ScrolledWindow(child=texte, propagate_natural_width=True, propagate_natural_height=True,
                                         min_content_width=320, hscrollbar_policy=Gtk.PolicyType.NEVER))
        borner_popover(pop)
        bouton = Gtk.MenuButton(label="📊", direction=Gtk.ArrowType.RIGHT)
        bouton.set_popover(pop)
        bouton.set_tooltip_text(textes["sys_titre"])
        bouton.add_css_class("flat")
        occupe = [False]

        def appliquer(r):
            occupe[0] = False
            if r is not None:
                bouton.set_label("📊" if r["batterie"] is None else f"{r['batterie']}%")
                if r["texte"]:
                    texte.set_text(r["texte"])
            return False

        def relever(delai):
            if not occupe[0]:      # une mesure à la fois, hors du fil de l'interface
                occupe[0] = True

                def travail():
                    try:
                        r = rapport(textes, delai)
                    except Exception:      # noqa: BLE001 — l'interface ne dépend pas de cette mesure
                        signaler_erreur()
                        r = None
                    GLib.idle_add(appliquer, r)
                threading.Thread(target=travail, daemon=True).start()
            return True

        def rafraichir():
            if not pop.get_visible():
                return False
            return relever(1.0)

        def ouvert(*_):
            relever(1.0)
            GLib.timeout_add(2000, rafraichir)
        pop.connect("show", ouvert)
        relever(0)
        GLib.timeout_add_seconds(60, relever, 0)
        return bouton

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
        "network": t("ui3.065"),
        "onion":   t("ui3.066"),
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

        # Plugins : GRILLE de boutons (Gtk.FlowBox dans un popover), exactement comme la matrice des constructeurs no-code de
        # ActivityBar (bouton ⇄) — plus de ScrolledWindow dans la colonne étroite : quel que soit le nombre de plugins installés,
        # aucune barre de défilement ne vient se superposer aux boutons. Les cellules sont recalculées à chaque ouverture.
        self._plugins_box = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, min_children_per_line=3,
                                        max_children_per_line=4, column_spacing=4, row_spacing=4)
        self._plugins_box.add_css_class("gy-band")
        for _side in ("top", "bottom", "start", "end"):
            getattr(self._plugins_box, "set_margin_" + _side)(6)
        self._grid_scroll = Gtk.ScrolledWindow(child=self._plugins_box, hscrollbar_policy=Gtk.PolicyType.NEVER,
                                               vscrollbar_policy=Gtk.PolicyType.AUTOMATIC)   # filet de sécurité (très petit écran) seulement
        self._grid_scroll.set_propagate_natural_width(True); self._grid_scroll.set_propagate_natural_height(True)
        self._grid_scroll.set_min_content_height(60)
        self._plugin_pop = Gtk.Popover(); self._plugin_pop.set_child(self._grid_scroll)
        borner_popover(self._plugin_pop)   # ne dépasse jamais la fenêtre
        self._plugin_cells = []
        self._plugin_pop.connect("show", self._fit_plugin_grid)

        self._arrow = Gtk.MenuButton(label="⇄", direction=Gtk.ArrowType.LEFT); self._arrow.set_popover(self._plugin_pop)   # la grille s'ouvre à gauche de la colonne
        for _w in (self._arrow, self._arrow.get_first_child()):
            if _w is not None: _w.add_css_class("flat"); _w.add_css_class("gy-collapse-btn")
        self._arrow.set_tooltip_text(t("widgets/activity_bar.py:show_plugins"))
        self.append(self._arrow)
        _spacer = Gtk.Box(); _spacer.set_vexpand(True); self.append(_spacer)   # le bas de barre (🔄 ➕ + serveurs) reste en bas

        bottom = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.append(bottom)
        self._add_separator(bottom)
        self._add_button(bottom, "🔄", t("widgets/activity_bar.py:g:240:41"), self.control_panel._rescan_plugins)
        self._add_button(bottom, "➕", t("widgets/activity_bar.py:v:242:40"), self.control_panel._install_plugin)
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
        from .plugin_loader import get_plugins_dir, list_plugin_files, load_plugin, plugin_id

        self._plugins_box.remove_all()
        self._plugin_cells = []

        plugins_dir = get_plugins_dir(self.control_panel.get_config())
        files = list_plugin_files(plugins_dir)
        self._arrow.set_visible(bool(files))   # aucun plugin : pas de bouton de grille
        if not files:
            return
        for idx, path in enumerate(files, start=1):
            dialog_cls, display_name, error = load_plugin(path)
            btn = Gtk.Button(icon_name="dialog-warning-symbolic" if error else None)
            if not error:
                btn.set_label(str(idx))
            btn.add_css_class("activity-bar-btn")
            btn.add_css_class("flat")
            btn.set_vexpand(True)
            btn.set_tooltip_text(error or display_name or plugin_id(path))
            if error:
                btn.set_sensitive(False)
            else:
                btn.connect("clicked", lambda *_a, p=path: (self._plugin_pop.popdown(), self.control_panel._open_plugin_dialog(p)))
            # Clic droit → popover Désinstaller (même action que le 🗑 de l'ancienne
            # liste du control panel, adapté à la grille).
            gesture = Gtk.GestureClick.new()
            gesture.set_button(3)
            gesture.connect("pressed", self._on_plugin_btn_right_click, btn, path)
            btn.add_controller(gesture)
            cell = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)   # cellule à bordure, comme les constructeurs no-code
            cell.add_css_class("gy-band-cell"); cell.add_css_class("gy-band-ctrl"); cell.add_css_class("gy-nocode-cell")
            cell.append(btn)
            self._plugins_box.append(cell); self._plugin_cells.append(cell)

    def _fit_plugin_grid(self, *_):
        """Même calcul que la grille no-code (ActivityBar._fit) : aucune taille fixe, colonnes et taille de cellule recalculées
        à chaque ouverture sur l'espace réel de la fenêtre (portrait, petite fenêtre, nombre de plugins quelconque)."""
        cells = self._plugin_cells; n = len(cells); root = self.get_root()
        if root is None or not n: return
        W = (root.get_width() or root.get_default_size()[0]) - self.get_width() - 48
        H = (root.get_height() or root.get_default_size()[1]) - 60
        def taille(c): return max(24, int(min(72, (W - 4 * (c - 1)) / c, (H - 8 * (-(-n // c) - 1)) / -(-n // c))))
        c = max(range(1, n + 1), key=lambda k: (taille(k), -abs(k - 4)))
        sz = taille(c)
        for cl in cells: cl.set_size_request(sz, sz)
        for k in ("s", "m", "l"): self._plugins_box.remove_css_class("gy-fluid-" + k)
        self._plugins_box.add_css_class("gy-fluid-" + ("s" if sz < 40 else "l" if sz >= 60 else "m"))
        self._plugins_box.set_max_children_per_line(c); self._plugins_box.set_min_children_per_line(c)
        self._grid_scroll.set_max_content_width(max(60, int(W))); self._grid_scroll.set_max_content_height(max(60, int(H)))

    def _on_plugin_btn_right_click(self, gesture, n_press, x, y, btn, path):
        popover = Gtk.Popover()
        borner_popover(popover)   # ne dépasse jamais la fenêtre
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
