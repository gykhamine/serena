"""shell — barre d'état, raccourcis, focus, onglets, panneaux, dialogues simples.

Extrait de `app.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from pathlib import Path
from ..popover_borne import borner_popover
from ..i18n import t
import gi
from ..i18n import tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Pango
from ..config import set_margins, global_log
from ..ui_icons import icon_button, icon_toggle_button
from ..widgets import SettingsDialog, ProjectDashboardDialog, ConsoleLogDialog
from ..dialog_manager import MinimizedDialogsBar, add_listener, remove_listener, list_minimized
from ..widgets.wallpaper_dialog import WallpaperSlideshowDialog
from ..widgets.prompt_manager_dialog import PromptManagerDialog
from ..widgets.crypto_dialog import CryptoDialog
from ..widgets.update_dialog import UpdateDialog
from ..widgets.wifi_connect_dialog import WifiConnectDialog
from ..widgets.responsive import RigidPane
from ..widgets.notebook_launcher import open_notebook
from ..widgets.flowbox_borne import borner_flowbox


class _TextButton(Gtk.Button):
    """Texte de la barre de statut devenu bouton : s'affiche comme un libellé (mêmes méthodes), et un clic ouvre une
    bulle avec le texte COMPLET (`full_text`, sinon le texte affiché) quand il est abrégé par « … »."""

    def __init__(self, label=""):
        super().__init__(css_classes=["flat"], valign=Gtk.Align.CENTER)
        self._lbl = Gtk.Label(label=label, xalign=0)
        self._lbl.add_css_class("dim-label")
        self.set_child(self._lbl)
        self.full_text = None
        self.connect("clicked", self._show_full)

    def set_text(self, text): self._lbl.set_text(text)
    def get_text(self): return self._lbl.get_text()
    def set_ellipsize(self, mode): self._lbl.set_ellipsize(mode)
    def set_max_width_chars(self, n): self._lbl.set_max_width_chars(n)
    def set_wrap(self, on): self._lbl.set_wrap(on)

    def _show_full(self, *_):
        text = self.full_text or self.get_text()
        if not text: return
        pop = Gtk.Popover(autohide=True)
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        lbl = Gtk.Label(label=text, selectable=True, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, max_width_chars=80, xalign=0)
        lbl.set_margin_start(8); lbl.set_margin_end(8); lbl.set_margin_top(6); lbl.set_margin_bottom(6)
        pop.set_child(lbl); pop.set_parent(self)
        pop.connect("closed", lambda p: GLib.idle_add(p.unparent))
        pop.popup()


class _StackSlot(Gtk.Box):
    """Page de dialogue du stack principal : taille MINIMALE nulle. Gtk.Stack (homogène) réclame le minimum du plus
    grand enfant, même caché/réduit : le contenu d'un dialogue (Gestion Système & Réseau...) imposait sa taille à la
    fenêtre principale, qui rétrécissait/débordait de l'écran (boutons du bas inaccessibles). Taille naturelle inchangée."""
    def __init__(self, *args, **kwargs):
        # Le contenu du dialogue défile (horizontal + vertical) quand l'écran est plus petit que lui (portrait) :
        # plus rien de rogné ni d'inaccessible.
        super().__init__(*args, **kwargs)
        self._inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True, vexpand=True)
        _sw = Gtk.ScrolledWindow(hexpand=True, vexpand=True, hscrollbar_policy=Gtk.PolicyType.AUTOMATIC,
                                 vscrollbar_policy=Gtk.PolicyType.AUTOMATIC)
        _sw.set_child(self._inner)
        Gtk.Box.append(self, _sw)

    def append(self, child):  # les appelants (config.py) ajoutent le contenu du dialogue : zone défilante
        self._inner.append(child)

    def do_measure(self, orientation, for_size):
        _mn, nat, _mb, _nb = self.get_layout_manager().measure(self, orientation, for_size)
        return 0, nat, -1, -1


class ShellMixin:
    """Méthodes de GykhamineStudioApp : barre d'état, raccourcis, focus, onglets, panneaux, dialogues simples."""

    def _build_status_bar(self):
        """Barre de statut professionnelle en bas de la fenêtre, plus — sur une 2e ligne dédiée juste en dessous —
        la bande des contextes réduits (dialogues minimisés, dialog_manager.py).

        (25/09/2026) Avant : la bande de contexte et la famille maintenance se disputaient un SEUL emplacement à
        bascule dans la barre du haut — dès que la famille maintenance apparaissait (mode persistant), les deux se
        mélangeaient et masquer les contextes n'était possible qu'en fermant (discard_all) tous les dialogues
        réduits. Désormais : la bande de contexte a sa propre ligne, toujours à gauche, toujours en bas de la
        fenêtre ; un bouton dédié la replie/déplie SANS jamais toucher aux dialogues qu'elle liste (ils restent
        réduits, actifs en arrière-plan, tant qu'on ne clique pas « fermer » sur un chip précis) ; quand elle est
        dépliée, elle occupe seule toute la largeur de sa ligne (plus aucun bouton mélangé à côté).
        """
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._status_narrow, self._status_bar_row2, self._status_flow = False, None, None

        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        bar.add_css_class("status-bar")
        set_margins(bar, 4)
        bar.set_margin_start(12)
        bar.set_margin_end(12)

        # Bouton « Dossier de travail » : change à chaud le dossier de travail
        # (voir _change_work_dir), sans redémarrer l'application.
        btn_workdir = Gtk.Button(icon_name="folder-open-symbolic", css_classes=["flat"])
        btn_workdir.set_tooltip_text(t("app/shell.py:35:38"))
        btn_workdir.connect("clicked", self._change_work_dir)
        bar.append(btn_workdir)

        # Bouton « espace pour les informations » : la barre porte tant de boutons d'outils que le nom
        # du projet / du fichier s'y affiche à l'étroit. Actif = la famille d'outils (maintenance + système)
        # est masquée et le nom du projet/fichier occupe toute la place ; le même bouton la réaffiche.
        self._btn_focus_info = icon_toggle_button("status_bar_focus_info", css_classes=["flat"])
        self._btn_focus_info.connect("toggled", self._on_focus_info_toggled)
        bar.append(self._btn_focus_info)

        # Bouton repli/déploiement de la bande de contexte — masqué tant qu'aucun dialogue
        # n'est réduit (rien à replier/déplier). Ne fait QUE montrer/cacher la bande
        # (Gtk.Revealer ci-dessous) : jamais discard_all(), les dialogues réduits restent
        # ouverts en arrière-plan quel que soit l'état de ce bouton.
        self._btn_ctx_toggle = icon_toggle_button("status_bar_ctx_toggle", css_classes=["flat"])
        self._btn_ctx_toggle.set_visible(False)
        self._btn_ctx_toggle.connect(
            "toggled", lambda b: self._ctx_revealer.set_reveal_child(b.get_active()))
        bar.append(self._btn_ctx_toggle)

        # Famille « maintenance » (discrète) : racine de l'application comme projet, .conf.
        # Visible en mode persistant seulement : absente en live (voir plus bas).
        maint_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        for key, cb in (("maint_app_root", self._open_app_root), ("maint_conf", self._open_conf_dialog)):
            btn = icon_button(key, css_classes=["flat"])
            btn.connect("clicked", cb)
            maint_box.append(btn)
        self._btn_lid = icon_toggle_button("maint_lid", css_classes=["flat"])
        self._btn_lid.set_sensitive(False)  # rendu actif par la lecture asynchrone de l'état réel (logind)
        self._btn_lid.connect("toggled", self._on_lid_toggled)
        maint_box.append(self._btn_lid)
        self._sync_lid_button()
        for key, cb in (("maint_cleanup", self._run_maintenance_cleanup),
                        ("maint_cleanup_list", self._open_cleanup_list_editor),
                        ("maint_services_reset", self._confirm_services_reset),
                        ("maint_nuitka_exclude", self._open_nuitka_exclude_editor),
                        ("maint_sudoers", self._open_sudoers_editor),
                        ("maint_polkit", self._open_polkit_editor),
                        ("maint_selinux", self._open_selinux_editor),
                        ("maint_i18n", self._open_i18n_translations_editor),
                        ("maint_eggs_delete_list", self._open_eggs_delete_list_editor),
                        ("maint_eggs_produce", self._open_eggs_produce),
                        ("maint_gnome_ext", self._open_gnome_extensions_installer)):
            btn = icon_button(key, css_classes=["flat"])
            btn.connect("clicked", cb)
            maint_box.append(btn)

        # Famille maintenance absente en live (utilisateur final) : retirée à chaud, les outils système ci-dessous restent.
        from ..gy_machine import is_live_system
        while is_live_system() and maint_box.get_first_child() is not None:
            maint_box.remove(maint_box.get_first_child())

        # Outils système : visibles pour tous.
        if maint_box.get_first_child() is not None:
            _sep_sys = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
            _sep_sys.set_margin_top(2); _sep_sys.set_margin_bottom(2)
            maint_box.append(_sep_sys)
        for key, cmd in (("sys_gestfile", "gestfile"), ("sys_consol", "consol"), ("sys_text", "text"),
                         ("sys_disk", "disk"), ("sys_monitor", "monitor"), ("sys_tw", "tw"),
                         ("sys_etx", "etx"), ("sys_antimicrox", "antimicrox"),
                         ("sys_coder", "coder"), ("sys_gy", "gy")):
            btn = icon_button(key, css_classes=["flat"])
            btn.connect("clicked", lambda _b, c=cmd: self._ask_tool_mode(c))   # demande : mode utilisateur ou sudo
            maint_box.append(btn)
        btn = icon_button("sys_notebook", css_classes=["flat"])  # Jupyter dans le terminal, dossier au choix
        btn.connect("clicked", lambda _b: open_notebook(self))
        maint_box.append(btn)
        btn = icon_button("sys_mount", css_classes=["flat"])  # monteur de disques : partitions nommées, un clic monte/démonte
        btn.connect("clicked", self._open_disk_mounter)
        maint_box.append(btn)
        btn = icon_button("sys_env_mount", css_classes=["flat"])  # .env de démarrage : dossier de travail + partition, sa propre interface
        btn.connect("clicked", self._open_env_mount)
        maint_box.append(btn)
        btn = icon_button("sys_find_module", css_classes=["flat"])  # chercheur : l'IA propose modules/commandes, le système vérifie
        btn.connect("clicked", self._open_module_finder)
        maint_box.append(btn)
        btn = icon_button("sys_automation", css_classes=["flat"])
        btn.connect("clicked", self._open_automation_editor)
        maint_box.append(btn)

        tools = maint_box
        if maint_box.get_first_child() is not None:
            # Enveloppe unique : un bouton ouvre une bulle (comme les chemins du projet / du fichier) qui contient
            # tous les boutons d'outils en grille. Plus de ScrolledWindow dans la barre (espaces parasites GTK).
            from ..ui_icons import resolve
            tools = Gtk.MenuButton(icon_name=resolve("status_bar_tools")[0], css_classes=["flat"],
                                   valign=Gtk.Align.CENTER, direction=Gtk.ArrowType.UP)
            tools.set_tooltip_text(resolve("status_bar_tools")[1])
            pop = Gtk.Popover(autohide=True)
            borner_popover(pop)   # ne dépasse jamais la fenêtre
            flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=False, min_children_per_line=1,
                               max_children_per_line=8, column_spacing=4, row_spacing=4)
            set_margins(flow, 6)
            kid = maint_box.get_first_child()
            while kid is not None:
                nxt = kid.get_next_sibling()
                maint_box.remove(kid)
                if isinstance(kid, Gtk.Separator):
                    flow.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL, hexpand=True))  # maintenance | système
                else:
                    flow.append(kid)
                    if isinstance(kid, Gtk.Button) and not isinstance(kid, Gtk.ToggleButton):
                        kid.connect("clicked", lambda _b: pop.popdown())  # action lancée : la bulle se referme
                kid = nxt
            borner_flowbox(flow, 8)
            pop.set_child(flow)
            tools.set_popover(pop)
            bar.append(tools)
        self._status_tools_box = tools
        self._status_maint_box = maint_box
        self._status_tools_scroller = None  # plus de défilement : outils dans une bulle

        self.status_project = _TextButton(t("app.py:410:47"))
        bar.append(self.status_project)

        sep1 = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        sep1.set_margin_top(2)
        sep1.set_margin_bottom(2)
        bar.append(sep1)

        self.status_file = _TextButton("")
        bar.append(self.status_file)

        sep2 = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        sep2.set_margin_top(2)
        sep2.set_margin_bottom(2)
        bar.append(sep2)

        self.status_info = _TextButton("")
        bar.append(self.status_info)

        spacer = Gtk.Box()
        spacer.set_hexpand(True)  # les outils sont un simple bouton : l'espace libre va au séparateur
        bar.append(spacer)

        self.status_encoding = Gtk.Label(label=t("app.py:439:48"))
        self.status_encoding.set_xalign(1)
        self.status_encoding.add_css_class("dim-label")
        bar.append(self.status_encoding)

        sep3 = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        sep3.set_margin_top(2)
        sep3.set_margin_bottom(2)
        bar.append(sep3)

        self.status_lang = Gtk.Label(label="")
        self.status_lang.set_xalign(1)
        self.status_lang.add_css_class("dim-label")
        bar.append(self.status_lang)

        # Formation : ouvre le dossier formation/ du projet ouvert — à
        # l'opposé de la famille de maintenance (celle-ci à l'extrémité
        # gauche de la barre), donc ici à l'extrémité droite ; bouton rouge
        # (destructive-action), toujours visible.
        btn_docs = icon_button("official_docs", destructive=True, css_classes=["flat"])
        btn_docs.connect("clicked", self._open_official_docs)
        bar.append(btn_docs)
        # Références pour _status_bar_adapt (portrait : barre en 2 rangées, outils à la ligne)
        self._status_bar_row1, self._status_outer, self._status_spacer = bar, outer, spacer
        self._status_row2 = [self.status_project, sep1, self.status_file, sep2, self.status_info, spacer,
                             self.status_encoding, sep3, self.status_lang, btn_docs]

        # Par défaut (boutons d'outils visibles) les noms s'abrègent avec « … » au lieu de pousser la
        # fenêtre ; le bouton « espace pour les informations » supprime cette abréviation.
        for _lbl in (self.status_project, self.status_file, self.status_info):
            _lbl.set_ellipsize(Pango.EllipsizeMode.END)
            _lbl.set_max_width_chars(-1)

        outer.append(bar)

        # ── 2e ligne, dédiée : la bande des contextes réduits, seule sur sa ligne (« prend
        # tout l'espace » — plus aucun bouton mélangé à côté), à gauche, en bas. Repliée par
        # défaut ; le Revealer anime son ouverture/fermeture, pilotée UNIQUEMENT par
        # self._btn_ctx_toggle ci-dessus (jamais par le nombre de dialogues encore réduits).
        self.minimized_dialogs_bar = MinimizedDialogsBar()
        self.minimized_dialogs_bar.set_hexpand(True)
        ctx_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        ctx_row.add_css_class("status-bar")
        set_margins(ctx_row, 4)
        ctx_row.set_margin_start(12)
        ctx_row.set_margin_end(12)
        ctx_row.append(self.minimized_dialogs_bar)
        self._ctx_revealer = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN,
                                           transition_duration=150)
        self._ctx_revealer.set_child(ctx_row)
        self._ctx_revealer.set_reveal_child(False)
        outer.append(Gtk.Separator())
        outer.append(self._ctx_revealer)

        # Un dialogue vient d'être réduit : la bande s'affiche (c'est par elle qu'on le
        # restaure/ferme) — mais SEULEMENT sur une réduction nouvelle, jamais sur une simple
        # variation du compte due à une restauration/fermeture : replier la bande à la main
        # (bouton ci-dessus) ne la fait donc plus jamais rouvrir toute seule. Bouton masqué
        # (et bande repliée) dès qu'il n'y a plus aucun contexte réduit à afficher.
        _n_min = [0]

        def _on_minimized_change():
            n = len(list_minimized())
            self._btn_ctx_toggle.set_visible(n > 0)
            if n > _n_min[0]:
                self._btn_ctx_toggle.set_active(True)
            elif n == 0:
                self._btn_ctx_toggle.set_active(False)
            _n_min[0] = n
        if getattr(self, "_bar_listener", None):
            remove_listener(self._bar_listener)  # interface reconstruite : pas d'écouteur orphelin
        self._bar_listener = _on_minimized_change
        add_listener(_on_minimized_change)
        _on_minimized_change()  # état initial (interface reconstruite avec des contextes déjà réduits)
        GLib.idle_add(lambda: self._status_bar_adapt(bool(getattr(getattr(self, "_reflow", None), "_narrow", False))) and False)

        return outer

    def _status_bar_adapt(self, narrow):
        """Portrait / petit écran : la barre du bas passe sur 2 rangées (outils en haut, projet/fichier/infos en bas)
        et les boutons d'outils (famille maintenance + système) reviennent à la ligne au lieu de défiler. Seuls des
        déplacements réversibles : tout est remis tel quel (même ordre, mêmes signaux) au retour en large."""
        outer, row1 = getattr(self, "_status_outer", None), getattr(self, "_status_bar_row1", None)
        if outer is None or row1 is None or narrow == getattr(self, "_status_narrow", False):
            return
        self._status_narrow = narrow
        items, spacer = self._status_row2, self._status_spacer
        mb, sw = self._status_maint_box, self._status_tools_scroller
        if narrow:
            row2 = getattr(self, "_status_bar_row2", None)
            if row2 is None:
                row2 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                row2.add_css_class("status-bar")
                set_margins(row2, 4)
                row2.set_margin_start(12)
                row2.set_margin_end(12)
                self._status_bar_row2 = row2
            for w in items:
                row1.remove(w)
                row2.append(w)
            self._status_spacer_hexpand = spacer.get_hexpand()
            spacer.set_hexpand(True)
            outer.insert_child_after(row2, row1)
            if sw is not None:
                flow = getattr(self, "_status_flow", None)
                if flow is None:
                    flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=False, hexpand=True,
                                       valign=Gtk.Align.CENTER, min_children_per_line=1, max_children_per_line=60,
                                       column_spacing=4, row_spacing=2)
                    self._status_flow = flow
                kids, c = [], mb.get_first_child()
                while c is not None:
                    kids.append(c)
                    c = c.get_next_sibling()
                self._status_tool_kids = [(k, k.get_visible()) for k in kids]
                for k in kids:
                    mb.remove(k)
                    flow.append(k)
                    if isinstance(k, Gtk.Separator):
                        k.set_visible(False)  # un séparateur vertical n'a plus de sens dans une grille qui revient à la ligne
                borner_flowbox(flow, 60)
                sw.set_child(flow)
                sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.NEVER)
        else:
            if sw is not None and getattr(self, "_status_flow", None) is not None:
                for k, vis in self._status_tool_kids:
                    self._status_flow.remove(k)
                    mb.append(k)
                    k.set_visible(vis)
                sw.set_child(mb)
                sw.set_policy(Gtk.PolicyType.EXTERNAL, Gtk.PolicyType.NEVER)
            row2 = self._status_bar_row2
            for w in items:
                row2.remove(w)
                row1.append(w)
            spacer.set_hexpand(self._status_spacer_hexpand)
            outer.remove(row2)

    def _on_focus_info_toggled(self, btn):
        """Bouton « espace pour les informations » de la barre du bas : masque/réaffiche les boutons
        d'outils pour que le nom du projet et du fichier disposent de toute la largeur."""
        on = btn.get_active()
        box = getattr(self, "_status_tools_box", None)
        if box is not None:
            box.set_visible(not on)
        for lbl in (self.status_project, self.status_file, self.status_info):
            lbl.set_wrap(False)
            lbl.set_ellipsize(Pango.EllipsizeMode.NONE if on else Pango.EllipsizeMode.END)

    def _update_status_bar(self, file_path=None, info=None):
        """Met à jour la barre de statut."""
        if file_path:
            p = Path(file_path)
            self.status_file.set_text(f"📄 {p.name}")
            self.status_info.set_text(f"{p.parent}")
            self.status_file.full_text = self.status_info.full_text = str(p)  # clic sur le nom ou le dossier : chemin complet
            # Detect language from extension
            from ..parser import get_gtksource_lang_id
            ext = p.suffix.lstrip('.').lower()
            lang_id = get_gtksource_lang_id(ext)
            self.status_lang.set_text(lang_id.upper())
        elif info:
            self.status_info.set_text(info)

    def _contexte_clavier(self) -> str:
        """Où se trouve l'utilisateur : 'terminal' (focus dans le panneau terminal), 'browser' (focus dans le navigateur,
        ou navigateur affiché) ou 'ide' (interface principale : explorateur, éditeur, panneaux)."""
        zones = ((getattr(self, "terminal_panel", None), "terminal"), (getattr(self, "embedded_browser", None), "browser"))
        w = self.win.get_focus()
        while w is not None:
            for zone, nom in zones:
                if zone is not None and w is zone:
                    return nom
            w = w.get_parent()
        return "browser" if self._main_stack.get_visible_child_name() == "browser" else "ide"

    def _raccourci(self, ide, navigateur=None):
        """Action de raccourci propre à son CONTEXTE : `ide` dans l'interface principale, `navigateur` (facultatif)
        dans le navigateur ; dans le terminal — et dans le navigateur sans équivalent — la touche n'est pas prise
        (retour False) et reste à l'élément qui a le focus (Ctrl+W, Ctrl+Z, Ctrl+S... appartiennent alors au terminal)."""
        def _cb(*_a):
            ctx = self._contexte_clavier()
            if ctx == "ide":
                return ide()
            if ctx == "browser" and navigateur is not None:
                return navigateur()
            return False
        return _cb

    def _setup_keyboard_shortcuts(self):
        """Configure les raccourcis clavier globaux."""
        # Ctrl+S = Save
        key_ctrl_s = Gtk.ShortcutTrigger.parse_string("<Control>s")
        action_save = Gtk.CallbackAction.new(self._raccourci(lambda: self.editor_view._save_file()))
        self.win.add_shortcut(Gtk.Shortcut.new(key_ctrl_s, action_save))

        # Ctrl+Z = Undo
        key_ctrl_z = Gtk.ShortcutTrigger.parse_string("<Control>z")
        action_undo = Gtk.CallbackAction.new(self._raccourci(lambda: self.editor_view._undo()))
        self.win.add_shortcut(Gtk.Shortcut.new(key_ctrl_z, action_undo))

        # Ctrl+Shift+Z = Redo
        key_ctrl_sz = Gtk.ShortcutTrigger.parse_string("<Control><Shift>z")
        action_redo = Gtk.CallbackAction.new(self._raccourci(lambda: self.editor_view._redo()))
        self.win.add_shortcut(Gtk.Shortcut.new(key_ctrl_sz, action_redo))

        # Ctrl+W = fermer l'onglet/fichier de L'ENDROIT où l'on est : fichier de l'éditeur dans l'interface principale,
        # onglet du navigateur dans le navigateur, rien dans le terminal (la touche reste au terminal).
        key_ctrl_w = Gtk.ShortcutTrigger.parse_string("<Control>w")
        action_close_tab = Gtk.CallbackAction.new(self._raccourci(
            self._close_active_tab, lambda: self.embedded_browser.raccourci_fermer_onglet()))
        self.win.add_shortcut(Gtk.Shortcut.new(key_ctrl_w, action_close_tab))

        # Ctrl+Tab = Next tab
        key_ctrl_tab = Gtk.ShortcutTrigger.parse_string("<Control>Tab")
        action_next_tab = Gtk.CallbackAction.new(self._raccourci(
            lambda: self._switch_tab(1), lambda: self.embedded_browser.raccourci_onglet(1)))
        self.win.add_shortcut(Gtk.Shortcut.new(key_ctrl_tab, action_next_tab))

        # Ctrl+Shift+Tab = Previous tab
        key_ctrl_stab = Gtk.ShortcutTrigger.parse_string("<Control><Shift>Tab")
        action_prev_tab = Gtk.CallbackAction.new(self._raccourci(
            lambda: self._switch_tab(-1), lambda: self.embedded_browser.raccourci_onglet(-1)))
        self.win.add_shortcut(Gtk.Shortcut.new(key_ctrl_stab, action_prev_tab))

        # Ctrl+N = New file
        key_ctrl_n = Gtk.ShortcutTrigger.parse_string("<Control>n")
        action_new = Gtk.CallbackAction.new(self._raccourci(lambda: self.file_panel._create_new_file()))
        self.win.add_shortcut(Gtk.Shortcut.new(key_ctrl_n, action_new))

        # F5 = Run
        key_f5 = Gtk.ShortcutTrigger.parse_string("F5")
        action_run = Gtk.CallbackAction.new(self._raccourci(
            lambda: self.editor_view._run_current_file(), lambda: self.embedded_browser.raccourci_recharger()))
        self.win.add_shortcut(Gtk.Shortcut.new(key_f5, action_run))

        # F11 : retiré (§correctif « interface toujours plein écran » —
        # plus aucun raccourci ne doit permettre de sortir du plein écran).

        # F9 = Toggle left panel
        key_f9 = Gtk.ShortcutTrigger.parse_string("F9")
        action_lp = Gtk.CallbackAction.new(lambda *_: self._toggle_left_panel())
        self.win.add_shortcut(Gtk.Shortcut.new(key_f9, action_lp))

        # F12 = Toggle terminal
        key_f12 = Gtk.ShortcutTrigger.parse_string("F12")
        action_tp = Gtk.CallbackAction.new(lambda *_: self._terminal_shortcut())
        self.win.add_shortcut(Gtk.Shortcut.new(key_f12, action_tp))

        # F8 = Toggle right panel
        key_f8 = Gtk.ShortcutTrigger.parse_string("F8")
        action_rp = Gtk.CallbackAction.new(lambda *_: self._toggle_right_panel())
        self.win.add_shortcut(Gtk.Shortcut.new(key_f8, action_rp))

        # Ctrl+P = Open project
        key_ctrl_p = Gtk.ShortcutTrigger.parse_string("<Control>p")
        action_open = Gtk.CallbackAction.new(self._raccourci(lambda: self._open_project_dialog()))
        self.win.add_shortcut(Gtk.Shortcut.new(key_ctrl_p, action_open))

        # Navigation clavier entre grandes zones de l'app, pour ne pas dépendre
        # de la souris pour changer de contexte : Alt+1..4 donnent directement
        # le focus clavier à l'explorateur de fichiers, l'éditeur de blocs, le
        # panneau de contrôle et le terminal — une fois dans l'une de ces zones,
        # chacune gère ensuite sa propre navigation interne (flèches, Tab,
        # raccourcis dédiés — cf. file_panel.py/block_card.py/control_panel.py/
        # terminal_panel.py).
        key_alt_1 = Gtk.ShortcutTrigger.parse_string("<Alt>1")
        action_focus_files = Gtk.CallbackAction.new(lambda *_: self._focus_file_panel())
        self.win.add_shortcut(Gtk.Shortcut.new(key_alt_1, action_focus_files))

        key_alt_2 = Gtk.ShortcutTrigger.parse_string("<Alt>2")
        action_focus_editor = Gtk.CallbackAction.new(lambda *_: self._focus_editor_panel())
        self.win.add_shortcut(Gtk.Shortcut.new(key_alt_2, action_focus_editor))

        key_alt_3 = Gtk.ShortcutTrigger.parse_string("<Alt>3")
        action_focus_ctrl = Gtk.CallbackAction.new(lambda *_: self._focus_control_panel())
        self.win.add_shortcut(Gtk.Shortcut.new(key_alt_3, action_focus_ctrl))

        key_alt_4 = Gtk.ShortcutTrigger.parse_string("<Alt>4")
        action_focus_term = Gtk.CallbackAction.new(lambda *_: self._focus_terminal_panel())
        self.win.add_shortcut(Gtk.Shortcut.new(key_alt_4, action_focus_term))

        # Alt+5 = navigateur de test ; Alt+Gauche = vue précédente (dialogue : réduit, jamais fermé).
        for combo, cb in (("<Alt>5", lambda: self._open_embedded_browser() if self._main_stack.get_visible_child_name() != "browser" else None),
                          ("<Alt>Left", self._go_back)):
            self.win.add_shortcut(Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string(combo),
                                                   Gtk.CallbackAction.new(lambda *_a, cb=cb: (cb(), True)[1])))

        # Alt+Droite : page suivante du site affiché dans le navigateur (sinon la touche reste à l'élément qui a le focus).
        self.win.add_shortcut(Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string("<Alt>Right"),
                                               Gtk.CallbackAction.new(lambda *_a: self._browser_history_step(1))))

    def _browser_history_step(self, step):
        """Navigateur affiché et historique du site disponible : page précédente (-1) / suivante (+1) ; True si fait."""
        if self._main_stack.get_visible_child_name() != "browser":
            return False
        try:
            wv = self.embedded_browser._webview
            if step < 0 and wv.can_go_back():
                wv.go_back()
            elif step > 0 and wv.can_go_forward():
                wv.go_forward()
            else:
                return False
            return True
        except Exception:
            return False

    def _show_ide(self):
        """Explorateur, éditeur et terminal ne vivent que dans la page « ide » : y revenir avant d'y agir
        (sinon focus/ouverture invisibles). Un dialogue affiché est réduit (retrouvable), jamais fermé."""
        page = self._main_stack.get_visible_child()
        if getattr(page, "_gy_stack_window", None) is not None:
            from .. import dialog_manager
            dialog_manager.minimize(page._gy_stack_window)
        cur = self._main_stack.get_visible_child_name()
        if cur != "ide":
            if not hasattr(self, "_stack_views"):
                self._stack_views = ["ide"]
            self._stack_views.append(cur)  # Alt+Gauche y ramène
            self._stack_show("ide")
        self.right_visible = False

    def _go_back(self):
        """Alt+Gauche : dans le navigateur, page précédente du site tant qu'il en existe une ; sinon vue précédente
        de l'historique (panneau, navigateur, réglages...)."""
        if self._browser_history_step(-1):
            return
        page = self._main_stack.get_visible_child()
        if getattr(page, "_gy_stack_window", None) is not None:
            from .. import dialog_manager
            dialog_manager.minimize(page._gy_stack_window)
        elif getattr(self, "_stack_views", None):
            self._close_main_view()
        self.right_visible = self._main_stack.get_visible_child_name() == "controlpanel"

    def _terminal_shortcut(self, *_):
        """F12 / barre d'activité : hors de l'IDE, ramène d'abord à l'IDE et ouvre le terminal (jamais un
        basculement invisible) ; dans l'IDE, bascule comme avant."""
        if self._main_stack.get_visible_child_name() != "ide":
            self._show_ide()
            if self.terminal_visible:
                return
        self._toggle_terminal_panel()

    def _focus_file_panel(self):
        """Alt+1 : donne le focus clavier à l'explorateur de fichiers (le
        Gtk.TreeView gère ensuite nativement haut/bas/gauche/droite/Entrée,
        et file_panel.py ajoute Suppr/F2 — cf. _on_key_pressed)."""
        try:
            self._show_ide()
            if not self.left_visible:
                self._toggle_left_panel()
            self.file_panel.tree_view.grab_focus()
        except Exception as e:
            global_log(tf("app/shell.py:log:587:23", type(e).__name__, e))

    def _focus_editor_panel(self):
        """Alt+2 : donne le focus clavier au premier bloc de l'éditeur (son
        header gère ensuite haut/bas/Origine/Fin/Entrée/Suppr — cf.
        block_card.py, _on_header_key_pressed)."""
        try:
            self._show_ide()
            first_card = self.editor_view.blocks_box.get_first_child()
            if first_card is not None and hasattr(first_card, "header"):
                first_card.header.grab_focus()
            else:
                self.editor_view.grab_focus()
        except Exception as e:
            global_log(tf("app/shell.py:log:601:23", type(e).__name__, e))

    def _focus_control_panel(self):
        """Alt+3 : donne le focus clavier au champ de recherche du panneau de
        contrôle (le plus rapide pour atteindre n'importe quel bouton au
        clavier) ; haut/bas/Origine/Fin y naviguent ensuite entre boutons —
        cf. config.install_global_keyboard_nav."""
        try:
            if self._main_stack.get_visible_child_name() != "controlpanel":  # état réel du stack, pas right_visible (périmé après Accueil/Réduire)
                self._switch_main("controlpanel")
            self.right_visible = True
            if hasattr(self.control_panel, "search_entry"):
                self.control_panel.search_entry.grab_focus()
            else:
                self.control_panel.grab_focus()
        except Exception as e:
            global_log(tf("app/shell.py:log:617:23", type(e).__name__, e))

    def _focus_terminal_panel(self):
        """Alt+4 : donne le focus clavier au champ de commande du terminal
        (haut/bas y rappellent l'historique, Ctrl+L efface le log — cf.
        terminal_panel.py)."""
        try:
            self._show_ide()
            if not self.terminal_visible:
                self._toggle_terminal_panel()
            self.terminal_panel.cmd_entry.grab_focus()
        except Exception as e:
            global_log(tf("app/shell.py:log:629:23", type(e).__name__, e))

    def _close_active_tab(self):
        if self.editor_view.active_tab_path:
            self.editor_view._close_tab(self.editor_view.active_tab_path)

    def _switch_tab(self, direction):
        tabs = list(self.editor_view.open_tabs.keys())
        if not tabs:
            return
        if self.editor_view.active_tab_path in tabs:
            idx = tabs.index(self.editor_view.active_tab_path)
            new_idx = (idx + direction) % len(tabs)
            self.editor_view._activate_tab(tabs[new_idx])

    # ── PANEL TOGGLES ────────────────────────────────────────────────
    def _toggle_fullscreen(self, *_):
        # §correctif « interface toujours maximisée » : conservée pour
        # compatibilité (ancien bouton/raccourci/API retirés ailleurs)
        # mais ne fait plus jamais sortir de l'état maximisé — jamais un
        # second mécanisme de bascule qui contredirait le verrouillage.
        # Maximisé (et non fullscreen()) pour rester aligné sur GNOME :
        # barre supérieure et barre de titre restent visibles.
        self.is_fullscreen = True
        self.win.maximize()

    def _toggle_left_panel(self, *_):
        self.left_visible = not self.left_visible
        if self.left_visible:
            self.file_panel.set_visible(True); GLib.idle_add(lambda: self.main_paned.set_position(self._left_pos) and False)
        else:
            self._left_pos = self.main_paned.get_position(); self.main_paned.set_position(0)

    def _toggle_right_panel(self, *_):
        """Bascule le panneau de contrôle en page pleine largeur du canal
        stack — même principe que _open_embedded_browser — plutôt que de le
        replier en colonne étroite à côté de l'éditeur (trop à l'étroit vu
        le nombre de cartes, §20/09/2026)."""
        if self._main_stack.get_visible_child_name() == "controlpanel":
            self._close_main_view()
        else:
            self._switch_main("controlpanel")
        self.right_visible = self._main_stack.get_visible_child_name() == "controlpanel"

    def _reveal_terminal_from_panel(self, force=False):
        """Action du Control Panel qui écrit au terminal : retour direct à l'interface principale,
        terminal ouvert (même s'il était fermé). Le panneau reste une page conservée du stack.
        force=True (sortie d'une action lancée depuis le panneau OU depuis un de ses dialogues : Llama, Whisper, Tor...) :
        un dialogue ouvert par le panneau est RÉDUIT (page conservée, barre des réduits), jamais fermé ; autre vue = intouchée."""
        page = self._main_stack.get_visible_child()
        win = getattr(page, "_gy_stack_window", None)
        from ..terminal_tty import NativeTtyTerminal
        if isinstance(win, NativeTtyTerminal):
            return  # un shell interactif (venv, pip install, Django, SSH) vient de s'ouvrir : on le laisse à l'écran
        if force and win is not None and getattr(page, "_gy_panel", None) == "controlpanel":
            from .. import dialog_manager
            dialog_manager.minimize(win)
        cur = self._main_stack.get_visible_child_name()
        if force and cur == "ide":  # déjà revenu à l'IDE : seul le terminal fermé est rouvert
            if not self.terminal_visible:
                self._toggle_terminal_panel()
            return
        if cur != "controlpanel":
            return  # un dialogue ou une autre vue est au premier plan : on ne l'arrache pas
        self._show_ide()  # historique gardé : Alt+Gauche ou le bouton de la notification ramène au panneau
        if not self.terminal_visible:
            self._toggle_terminal_panel()
        try:
            from ..notifications import notifier
            notifier(t("app/shell.py:nav:resultat"), self.toast_overlay, t("app/shell.py:nav:retour_panneau"),
                     lambda: self._switch_main("controlpanel")
                     if self._main_stack.get_visible_child_name() != "controlpanel" else None)
        except Exception as e:
            global_log(tf("app/shell.py:log:699:23", type(e).__name__, e))

    def _fin(self, dlg=None, retract_files=False):
        """Fin d'une action des boutons d'en-tête : dialogue fermé (si fourni) puis retour à l'interface principale (IDE),
        rien d'autre. retract_files=True : action venue du File Panel (« Oublier le projet »), qui se rétracte comme la suppression."""
        if dlg is not None:  # close() est ignoré sur la fenêtre native masquée d'un dialogue routé dans le stack : fermeture réelle (config._close_hidden_window)
            from ..config import _close_hidden_window
            (getattr(dlg, "_gy_close", None) or _close_hidden_window)(dlg, True)
        if retract_files:
            GLib.idle_add(lambda: self._retract_origin("filepanel") and False)
        else:
            def _home():  # jamais d'arrachement d'un dialogue/d'une vue affichée volontairement : seulement le résidu vide
                if (self._main_stack.get_visible_child_name() or "ide") != "ide" and dlg is not None:
                    self._show_ide()
                return False
            GLib.idle_add(_home)

    def _retract_origin(self, panel):
        """Fin d'une interaction ouverte depuis un panneau : le panneau se rétracte. Control Panel = retour à l'IDE, terminal
        ouvert ; File Panel = colonne de gauche repliée. Jamais si un dialogue ou une autre vue est au premier plan."""
        if panel == "controlpanel":
            self._reveal_terminal_from_panel()  # sa propre garde : la vue affichée doit être le panneau
        elif panel == "filepanel" and self._main_stack.get_visible_child_name() == "ide" and self.left_visible:
            self._toggle_left_panel()

    def _toggle_terminal_panel(self, *_):
        # § correctif hauteur terminal (signalé 22/09/2026) : le code
        # précédent posait une POSITION ABSOLUE depuis le haut du Paned
        # (self._terminal_pos, ex. 600). Sur une fenêtre pas assez haute
        # (position demandée > hauteur réellement allouée au Paned), GTK
        # plafonne silencieusement cette position à la hauteur totale —
        # le terminal (end_child) se retrouvait alors avec 0 px, quelle
        # que soit la taille de la fenêtre. On calcule désormais la
        # position à partir de la hauteur RÉELLE du Paned au moment de
        # l'ouverture, moins la hauteur voulue pour le terminal
        # (self._terminal_height, par défaut 70px) : le terminal obtient
        # toujours au moins cette hauteur, jamais 0.
        self.terminal_visible = not self.terminal_visible
        if self.terminal_visible:
            if not self._terminal_inserted:
                self.outer_paned.set_end_child(RigidPane(self.terminal_panel))
                self._terminal_inserted = True
            self.terminal_panel.set_visible(True)
            def _apply_terminal_height():
                total = self.outer_paned.get_height()
                if total <= 0:
                    GLib.idle_add(_apply_terminal_height)  # pas encore réalisé : réessaie au tour suivant
                    return False
                # §correctif hauteur terminal (25/09/2026, signalé : "on ne
                # peut pratiquement rien voir") : self._terminal_height vaut
                # None tant que l'utilisateur ne l'a jamais fermé lui-même
                # (donc jamais redimensionné) — la toute première ouverture
                # prend 70% de la hauteur disponible au lieu du plancher de
                # 70px (voir app/core.py) ; ensuite, la hauteur mémorisée à
                # la fermeture (ci-dessous) est reprise telle quelle.
                height = self._terminal_height or round(total * 0.7)
                self.outer_paned.set_position(max(0, total - height))
                return False
            GLib.idle_add(_apply_terminal_height)
        else:
            total = self.outer_paned.get_height()
            if total > 0:
                # Mémorise la hauteur réelle du terminal (pas sa position
                # depuis le haut) pour la restituer telle quelle au prochain
                # F12/clic, avec un plancher de 70px.
                self._terminal_height = max(70, total - self.outer_paned.get_position())
            self.terminal_panel.set_visible(False)
            GLib.idle_add(lambda: self.outer_paned.set_position(10000) and False)

    def _reflow_targets(self):
        """Racines à examiner par Reflow : le contenu de la page affichée du stack principal."""
        st = self._main_stack
        name, pg = st.get_visible_child_name() or "", st.get_visible_child()
        if name == "ide":
            return [getattr(self, "file_panel", None), getattr(self, "editor_view", None),
                    getattr(self, "terminal_panel", None)]
        if name.startswith("_dlg_"):
            return [getattr(pg, "_inner", None)]
        return [pg]

    # ── RESPONSIVE LAYOUT ────────────────────────────────────────────
    def _on_window_resize(self, width, height, device_class, is_portrait):
        """Appelé uniquement quand le gabarit change réellement (pas à chaque pixel).
        GTK4 n'a pas de media-queries CSS : c'est ici qu'on pilote l'équivalent,
        en posant des classes CSS sur la fenêtre et en réorganisant les panneaux."""
        bucket = (device_class, is_portrait)
        if bucket == self._responsive_bucket:
            return
        self._responsive_bucket = bucket

        # Classes CSS pilotées par le code : styles.py peut s'appuyer dessus
        # comme le ferait un @media en CSS web.
        for cls in ("device-mobile", "device-tablet", "device-desktop", "orientation-portrait", "orientation-landscape"):
            self.win.remove_css_class(cls)
        self.win.add_css_class(f"device-{device_class}")
        self.win.add_css_class("orientation-portrait" if is_portrait else "orientation-landscape")

        # Zone centrale (éditeur / console) : empilée en portrait, côte à côte en paysage
        self.content_paned.set_orientation(Gtk.Orientation.VERTICAL if is_portrait else Gtk.Orientation.HORIZONTAL)

        # En-tête compact dès que l'écran n'est plus de type bureau (portrait tactile compris) : titre et
        # séparateurs masqués ; sur téléphone, les boutons .gyboard aussi.
        compact = device_class != "desktop"
        _lbl = getattr(self, "_hdr_title_lbl", None)
        if _lbl is not None:
            _lbl.set_visible(not compact)
        for _w in getattr(self, "_hdr_seps", []):
            _w.set_visible(not compact)
        for _w in getattr(self, "_hdr_gyboard_btns", []):
            _w.set_visible(device_class != "mobile")

        if getattr(self, "_reflow", None) is not None:
            self._reflow.set_narrow(compact)  # réorganise (ou restitue) tout le contenu affiché
        self._status_bar_adapt(compact)  # barre du bas : 2 rangées, outils à la ligne

        # Mobile OU portrait de type tablette : replie l'explorateur (rouvrable par la barre d'activité) pour
        # laisser toute la largeur à l'éditeur
        if device_class == "mobile" or (device_class == "tablet" and is_portrait):
            if self.left_visible:
                self._left_hidden_by_responsive = True
                self._toggle_left_panel()
        elif self._left_hidden_by_responsive and not self.left_visible:
            self._left_hidden_by_responsive = False
            self._toggle_left_panel()

    # ── PROJECT / FILE ───────────────────────────────────────────────
    def _open_project_dialog(self, *_):
        Gtk.FileDialog(title=t("app.py:1315:30")).select_folder(self.win, None, lambda *a: (self._on_project_selected(*a), self._fin()))

    def _open_project_dashboard(self, *_):
        if not self.project_root:
            self._show_toast(t("app/shell.py:394:30"))
            return
        dlg = ProjectDashboardDialog(self.win, self.project_root, show_toast=self._show_toast,
                                      on_open_in_editor=self._open_in_ide)
        dlg.present()

    def _open_prompt_manager(self, *_):
        dlg = PromptManagerDialog(self.win, show_toast=self._show_toast)
        dlg.present()

    def _open_crypto_dialog(self, *_):
        dlg = CryptoDialog(parent=self.win, log_callback=global_log)
        dlg.present()

    def _open_console_dialog(self, *_):
        dlg = ConsoleLogDialog(parent=self.win, ai_engine=self.ai_engine)
        dlg.present()

    def _open_wallpaper_slideshow(self, *_):
        dlg = WallpaperSlideshowDialog(
            parent=self.win,
            get_config=lambda: self.config,
            log_callback=lambda msg: self.terminal_panel._log(msg),
        )
        dlg.present()

    def _open_wifi_dialog(self, *_):
        dlg = WifiConnectDialog(parent=self.win, get_config=lambda: self.config,
                                 show_toast=self._show_toast, log_callback=global_log)
        dlg.present()

    def _open_update_dialog(self, *_):
        UpdateDialog(
            parent=self.win,
            config=self.config,
            on_installed=lambda install_dir: self._show_toast(
                tf("app/shell.py:g:649:16", install_dir)
            ),
        )

    def _open_project_update_dialog(self, project_root):
        """Bouton « Mettre à jour le projet » du gestionnaire de fichiers : même dialogue et même moteur (updater.py)
        que le panneau de contrôle, mais la cible est le dossier du projet ouvert, pas l'installation de Serena."""
        # Projet ouvert depuis un .gyboard : le dossier cible est son extraction en mémoire ; la mise à jour doit donc finir DANS le .gyboard
        # (recompression immédiate, mot de passe conservé). Projet ouvert depuis un dossier : mise à jour directe du dossier, comme Serena.
        en_gyboard = bool(getattr(self, "_gyboard_source_path", None) and getattr(self, "_gyboard_workdir", None)
                          and Path(project_root).resolve() == Path(self._gyboard_workdir).resolve())
        if en_gyboard:
            try:   # les modifications non écrites de l'éditeur ne doivent pas être écrasées ni perdues
                self.editor_view._save_current_editor_state()
                if self.editor_view._modified:
                    self.editor_view._save_file()
            except Exception:
                global_log(tf("app/shell.py:maj_gyboard_editeur", self._gyboard_source_path.name))

        def _apres(dossier):
            self._show_toast(tf("app/shell.py:g:649:16", dossier))
            if self.project_root and Path(dossier).resolve() == Path(self.project_root).resolve():
                self.file_panel.load_project(self.project_root, self.config)   # l'arbre reflète les fichiers mis à jour
                if en_gyboard and self.project_root == self._gyboard_workdir:
                    self._save_to_gyboard()   # le .gyboard d'origine reçoit la mise à jour tout de suite (pas seulement à l'autosave de 60 s)
        UpdateDialog(parent=self.win, config=self.config, on_installed=_apres, target_dir=project_root)

    # ── NAVIGATION STACK PRINCIPAL (ide / browser / settings / dialogues) ──

    def _init_stack_host(self):
        """Enregistre ce stack comme canal unique pour tous les dialogues.
        Appelé une seule fois après la construction du _main_stack."""
        from ..config import register_stack_host, _STACK_HOST
        register_stack_host(
            make_slot=self._stack_make_slot,
            close_slot=self._close_main_view,
            refocus_slot=self._stack_refocus_slot,
            park_slot=self._stack_park_slot,
        )
        _STACK_HOST["app"] = self  # Deeper (widgets/deeper.py) y retrouve le navigateur principal
        # Marquer les fenêtres permanentes comme exemptées
        self.win._gy_stack_exempt = True
        if getattr(self, "_startup_host_win", None) is not None:
            self._startup_host_win._gy_stack_exempt = True

    def _stack_make_slot(self, title=""):
        """Crée une page temporaire dans le _main_stack et bascule dessus.
        Retourne la Gtk.Box vide dans laquelle injecter le contenu du dialogue."""
        import time
        name = f"_dlg_{int(time.monotonic() * 1000) % 1000000}"
        box = _StackSlot(orientation=Gtk.Orientation.VERTICAL, hexpand=True, vexpand=True)
        box.set_overflow(Gtk.Overflow.HIDDEN)  # contenu plus grand que la fenêtre : rogné, jamais débordant
        self._main_stack.add_named(box, name)
        origin, focus, fp = self._main_stack.get_visible_child_name(), self.win.get_focus(), getattr(self, "file_panel", None)
        # Panneau d'origine (rétractation en fin d'interaction) : Control Panel = sa vue ; File Panel = vue IDE + focus dans sa colonne
        from ..widgets.file_panel.retract import FENETRE_ORIGINE
        fp_recent = time.monotonic() - getattr(self, "_fp_stamp", -1e9) < FENETRE_ORIGINE  # action de l'explorateur juste avant (le focus ne suffit pas : sélecteur natif, menu contextuel, import lent)
        box._gy_panel = ("controlpanel" if origin == "controlpanel" else
                         "filepanel" if origin == "ide" and fp is not None and ((focus is not None and focus.is_ancestor(fp)) or fp_recent) else None)
        self._fp_stamp = -1e9  # marque consommée : un autre dialogue ouvert ensuite ailleurs ne s'y rattache pas
        cp = getattr(self, "control_panel", None)
        if cp is not None:
            cp._term_armed = 0.0  # l'ouverture d'un dialogue n'est pas la sortie d'une action : le retour ne s'arme qu'après un clic DANS le dialogue
        try:  # routeur de navigation : mémorise vue + élément d'origine (celui qui ouvre ce dialogue)
            from ..nav_router import note_opener
            note_opener(box, self._main_stack.get_visible_child_name(), self.win.get_focus())
        except Exception:
            from ..config import _log_swallowed
            _log_swallowed("routeur de navigation : ouvreur non mémorisé")  # non critique : jamais bloquer l'ouverture
        self._switch_main(name)
        GLib.idle_add(lambda: self._projet_gtk_sync() and False)   # après le routage : la barre ✕/🗕 de la page existe
        return box

    def _stack_refocus_slot(self, slot) -> bool:
        """Rebascule sur une page déjà créée par _stack_make_slot (dialogue
        singleton rouvert via .present() — voir config.bring_stack_dialog_to_front).
        Renvoie False si la page a été fermée depuis (slot retiré du stack) :
        l'appelant recrée alors le dialogue normalement."""
        if slot.get_parent() is not self._main_stack:
            return False
        page = self._main_stack.get_page(slot)
        name = page.get_name() if page is not None else None
        if not name:
            return False
        # _switch_main() referme la vue si on lui redonne le nom déjà affiché
        # (comportement "bascule" voulu pour un bouton toolbar) — mais ici on
        # veut juste ramener le dialogue au premier plan, jamais le fermer.
        if self._main_stack.get_visible_child_name() != name:
            self._switch_main(name)
        return True

    def _go_home(self, *_):
        """Accueil : réduit le dialogue affiché (barre des réduits, vue conservée) puis revient à l'IDE.
        Les autres vues (navigateur, réglages) gardent leur page et sont simplement quittées."""
        page = self._main_stack.get_visible_child()
        win = getattr(page, "_gy_stack_window", None)
        if win is not None:
            from .. import dialog_manager
            dialog_manager.minimize(win)
        self._stack_views = ["ide"]
        self._stack_show("ide")

    def _stack_show(self, name):
        """Bascule de vue ; sans fondu quand un dialogue (_dlg_*) est concerné (fondu = fenêtre translucide)."""
        cur = self._main_stack.get_visible_child_name() or ""
        if name != "browser":
            self.embedded_browser.set_page_fullscreen(False)  # jamais d'en-tête masqué hors du navigateur
        dlg = name.startswith("_dlg_") or cur.startswith("_dlg_")
        self._main_stack.set_visible_child_full(
            name, Gtk.StackTransitionType.NONE if dlg else Gtk.StackTransitionType.CROSSFADE)

    def _stack_park_slot(self, slot):
        """Réduire : revient à la vue précédente, la page du dialogue reste dans le stack (vue conservée)."""
        if slot.get_parent() is not self._main_stack:
            return
        name = self._main_stack.get_page(slot).get_name()
        if self._main_stack.get_visible_child_name() != name:
            return
        prev = self._stack_views.pop() if getattr(self, "_stack_views", None) else "ide"
        self._stack_show(prev if self._main_stack.get_child_by_name(prev) else "ide")
        if getattr(slot, "_gy_panel", None) == "filepanel":  # dialogue ouvert depuis le File Panel (GitHub, build, déployer...) réduit : interaction finie, colonne repliée
            GLib.idle_add(lambda: self._retract_origin("filepanel") and False)

    def _switch_main(self, name):
        """Bascule vers une vue du stack principal en mémorisant la précédente."""
        if not hasattr(self, "_stack_views"):
            self._stack_views = ["ide"]
        page = self._main_stack.get_visible_child()
        if (not name.startswith("_dlg_") and name != self._main_stack.get_visible_child_name()
                and getattr(page, "_gy_stack_window", None) is not None):
            from .. import dialog_manager  # quitter un dialogue vers une grande vue = le réduire (retrouvable), jamais une page orpheline
            dialog_manager.minimize(page._gy_stack_window)
        current = self._main_stack.get_visible_child_name()
        if current == name:
            if page is self._main_stack.get_visible_child():  # vraie bascule, pas l'effet de la réduction ci-dessus
                self._close_main_view()
            return
        self._stack_views.append(current)
        self._stack_show(name)

    def _close_main_view(self, slot=None):
        """Revient à la vue précédente (ou 'ide' par défaut). Avec `slot` : ferme cette page précise ;
        si elle est réduite (pas affichée), on la retire sans changer la vue courante."""
        if not hasattr(self, "_stack_views"):
            self._stack_views = ["ide"]
        if slot is not None:
            if slot.get_parent() is not self._main_stack:
                return
            name = self._main_stack.get_page(slot).get_name()
            if self._main_stack.get_visible_child_name() != name:
                self._main_stack.remove(slot)
                self._stack_views = [v for v in self._stack_views if v != name]
                return
        prev = self._stack_views.pop() if self._stack_views else "ide"
        # Supprimer les pages temporaires (_dlg_*) quand on les quitte
        current = self._main_stack.get_visible_child_name() or ""
        self._stack_show(prev if self._main_stack.get_child_by_name(prev) else "ide")
        if current.startswith("_dlg_"):
            child = self._main_stack.get_child_by_name(current)
            if child is not None:
                # Dialogue ouvert depuis le Control Panel (origine mémorisée par nav_router.note_opener) : sa fin
                # d'interaction rétracte l'interface comme une action du panneau, sans dépendre d'un message terminal.
                panel = getattr(child, "_gy_panel", None)
                self._main_stack.remove(child)
                if panel:
                    GLib.idle_add(lambda: self._retract_origin(panel) and False)

    def _on_browser_fullscreen(self, on: bool):
        """Plein écran de la page du navigateur intégré (pas de la fenêtre) : masque en-tête,
        bandeau du dossier de travail et barre de statut pour que la WebView prenne 100 %."""
        if on:
            self._fs_banner_revealed = self.workdir_banner.get_revealed()
            self.workdir_banner.set_revealed(False)
        else:
            self.workdir_banner.set_revealed(getattr(self, "_fs_banner_revealed", False))
        self._main_header.set_visible(not on)
        self._status_sep.set_visible(not on)
        self.status_bar.set_visible(not on)

    # ── Plein écran du canal stack : toutes les pages routées (dialogues, plugins, interface GTK du projet) ──
    def _plugin_plein_ecran(self, win, on: bool) -> bool:
        """Plein écran demandé pour la page d'un plugin. Renvoie True quand l'état est appliqué (faux tant qu'elle n'est pas au premier plan)."""
        slot = getattr(win, "_gy_stack_slot", None)
        if slot is None:
            return False
        slot._gy_fs = bool(on)
        self._projet_gtk_sync()
        return slot is self._main_stack.get_visible_child()

    def _projet_gtk_plein_ecran(self, on: bool):
        """Choix du plein écran de la page de dialogue affichée (mémorisé sur la page) ; sans effet hors du canal."""
        if (self._main_stack.get_visible_child_name() or "").startswith("_dlg_"):
            self._main_stack.get_visible_child()._gy_fs = bool(on)
        self._projet_gtk_sync()

    def _projet_gtk_bascule_fs(self, *_):
        self._projet_gtk_plein_ecran(not getattr(self, "_gtk_fs", False))

    def _projet_gtk_sync(self, *_):
        """Applique l'état de la page affichée : plein écran par défaut pour tout dialogue (en-tête, bandeau, barre de statut et
        barre ✕/🗕 masqués ; la fenêtre n'est jamais mise en fullscreen()). Bouton flottant visible sur les pages du canal."""
        dlg = (self._main_stack.get_visible_child_name() or "").startswith("_dlg_")
        page = self._main_stack.get_visible_child()
        fs = dlg and getattr(page, "_gy_fs", True)
        if fs != getattr(self, "_gtk_fs", False):
            self._gtk_fs = fs
            self._on_browser_fullscreen(fs)
        bar = getattr(getattr(page, "_gy_stack_window", None), "_gy_close_bar", None) if dlg else None
        if bar is not None:
            bar.set_visible(not fs)
        btn = getattr(self, "_btn_gtk_fs", None)
        if btn is None:
            return
        btn.set_visible(dlg)
        btn.set_icon_name("view-restore-symbolic" if fs else "view-fullscreen-symbolic")
        btn.set_tooltip_text(t("app/shell.py:projet_gtk:fs_exit") if fs else t("app/shell.py:projet_gtk:fs_enter"))

    def _projet_gtk_bouton(self, *_):
        """Bouton d'en-tête : depuis l'interface du projet → retour à l'interface principale (page conservée, retrouvable) ;
        ailleurs → l'interface du projet (lancée si besoin), en plein écran si le réglage le demande."""
        win = self._projet_gtk_vivante()
        if win is not None and win._gy_stack_slot is self._main_stack.get_visible_child():
            self._go_home()
        else:
            self._projet_gtk_lancer()

    def _open_embedded_browser(self, *_):
        """Bascule entre la vue courante et le navigateur intégré (Gtk.Stack)."""
        if self._main_stack.get_visible_child_name() == "browser":
            self.embedded_browser.set_page_fullscreen(False)  # ne jamais quitter la page en laissant l'en-tête masqué
            self._close_main_view()
        else:
            self._switch_main("browser")
            wv, url = self.embedded_browser._webview, self.embedded_browser._project_url()
            if wv is not None and not wv.get_uri():  # onglet vierge : le serveur web actif, sinon la dernière page vue
                from ..reprise_session import derniere_page
                url = url or derniere_page("navigateur")
                if url:
                    self.embedded_browser.navigate_to(url)

    def open_url_in_browser(self, url, new_tab=True):
        """POINT UNIQUE : ouvre `url` dans le navigateur intégré (nouvel onglet par défaut) depuis n'importe quelle vue
        (terminal, onglet IA, éditeur...). Ne bascule jamais « en retour » : si le navigateur est déjà affiché, on y reste."""
        br = getattr(self, "embedded_browser", None)
        if br is None or not url:
            return False
        if self._main_stack.get_visible_child_name() != "browser":
            self._switch_main("browser")
        (br.open_in_new_tab if new_tab else br.navigate_to)(url)
        return True

    def open_url_in_browser_fullscreen(self, url):
        """Navigateur intégré sur `url`, puis plein écran de la page (même mécanisme que son bouton plein écran) : Échap ou le bouton en sort."""
        if not self.open_url_in_browser(url):
            return False
        self.embedded_browser.set_page_fullscreen(True)
        return True

    def _open_settings(self, *_):
        """Settings dans le stack principal : construit (ou rebascule) le panneau."""
        if self._main_stack.get_visible_child_name() == "settings":
            self._close_main_view()
            return
        box = self._settings_box
        while (c := box.get_first_child()) is not None:
            box.remove(c)
        dlg = SettingsDialog(self.win, self.config, self._on_settings_saved,
                             on_close=self._close_main_view)
        child = dlg.get_child()
        if child is not None:
            dlg.set_child(None)
            box.append(child)
        self._switch_main("settings")
