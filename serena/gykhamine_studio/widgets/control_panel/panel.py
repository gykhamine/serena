"""panel — ControlPanel : construction de l'interface et cartes de services.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ..responsive import suivre_taille
from ...erreurs import signaler_erreur
from ...i18n import t
from ...i18n import t, tf
import threading, time, unicodedata
from pathlib import Path
import gi
from ...i18n import t, tf
from ...ui_icons import glyph_button, tab_label_box
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, GObject
from ..responsive import buttons_as_list
from ...config import set_margins
from ..project_graph import build_global_graph, GlobalProjectGraph

from .launchers import LaunchersMixin
from .search import SearchMixin
from .ai_services import AiServicesMixin
from .model_rotation_ui import ModelRotationMixin
from .django_commands import DjangoCommandsMixin
from .assistance_django import AssistanceDjangoMixin
from .super_admin_dialog import SuperAdminMixin
from .web_ops import WebOpsMixin
from .web_cluster import WebClusterMixin
from .docker_commands import DockerCommandsMixin
from .gnome_shell_commands import GnomeShellCommandsMixin
from .git_commands import GitCommandsMixin
from .git_server_panel import GitServerMixin
from .servers import ServersMixin
from .system_network import SystemNetworkMixin
from .system_dns_hosts import SystemDnsHostsMixin
from .system_tor import SystemTorMixin
from .system_packages import SystemPackagesMixin
from .postgres import PostgresMixin
from .redis_service import RedisServiceMixin
from .coturn_service import CoturnServiceMixin
from .file_server import FileServerMixin
from .cluster_dns_dhcp import ClusterDnsDhcpMixin
from .nginx_ssh import NginxSshMixin
from .nfs_server import NfsServerMixin
from .nfs_replication import NfsReplicationMixin
from .venv_antimicrox import VenvAntimicroxMixin
from .plugins import PluginsMixin
from .db_archives import DbArchivesMixin
from .dashboard import DashboardMixin
from .webkit_dashboard import WebkitDashboardMixin
from .service_state import ServiceStateMixin


class _RevealingTerminal:
    """Terminal vu par le Control Panel : un message émis juste après un clic/Entrée dans le
    panneau ramène l'interface principale avec le terminal ouvert (on_reveal) ; le reste délègue."""

    def __init__(self, term, panel):
        self._term, self._panel = term, panel

    def __getattr__(self, name):
        return getattr(self._term, name)

    def _log(self, *args, **kwargs):
        if time.monotonic() - self._panel._term_armed < 8 and self._panel._on_reveal_terminal:
            self._panel._term_armed = 0.0
            GLib.idle_add(lambda: self._panel._on_reveal_terminal(True) and False)  # thread GTK, même appelé d'un worker ; True = depuis le panneau OU un de ses dialogues
        return self._term._log(*args, **kwargs)


class ControlPanel(ServiceStateMixin, LaunchersMixin, SearchMixin, AiServicesMixin, ModelRotationMixin, DjangoCommandsMixin, AssistanceDjangoMixin, SuperAdminMixin, WebOpsMixin, WebClusterMixin, DockerCommandsMixin, GitCommandsMixin, GitServerMixin, GnomeShellCommandsMixin, ServersMixin, SystemNetworkMixin, SystemDnsHostsMixin, SystemTorMixin, SystemPackagesMixin, PostgresMixin, RedisServiceMixin, CoturnServiceMixin, FileServerMixin, ClusterDnsDhcpMixin, NginxSshMixin, NfsServerMixin, NfsReplicationMixin, VenvAntimicroxMixin, PluginsMixin, DbArchivesMixin, DashboardMixin, WebkitDashboardMixin, Gtk.Box):
    def __init__(self, get_project_root, get_config, show_toast, terminal_panel, on_export_gyboard=None, on_open_gyboard=None, on_save_gyboard=None, on_recent_changed=None, on_open_in_editor=None, on_load_project=None, ai_engine=None, on_show_ip_qr=None, on_open_wifi=None, on_open_dashboard=None, on_open_update=None, on_open_crypto=None, on_open_console=None, on_open_wallpaper=None, on_reveal_terminal=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.set_hexpand(True)
        self.set_halign(Gtk.Align.FILL)
        self.get_project_root, self.get_config, self.show_toast, self.terminal = get_project_root, get_config, show_toast, _RevealingTerminal(terminal_panel, self)
        self._on_reveal_terminal, self._term_armed = on_reveal_terminal, 0.0
        self._arm_terminal_reveal = lambda *_: setattr(self, "_term_armed", time.monotonic())
        _click = Gtk.GestureClick(propagation_phase=Gtk.PropagationPhase.CAPTURE); _click.connect("pressed", self._arm_terminal_reveal); self.add_controller(_click)
        _key = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE); self.add_controller(_key)
        _key.connect("key-pressed", lambda _c, kv, *_: self._arm_terminal_reveal() if Gdk.keyval_name(kv) in ("Return", "KP_Enter", "space") else None)
        # Armement garanti : tout « clicked » d'un bouton du panneau arme le retour au terminal AVANT ses gestionnaires
        # (le contrôleur CAPTURE ci-dessus ne suffisait pas : seuls les boutons passant par _run_cmd, qui arme à la main,
        # ramenaient au terminal — Arrêter, bases de données, IA, etc. restaient sans effet visible).
        from gi.repository import GObject
        def _arm_on_click(btn, *_a):
            try:
                if btn.is_ancestor(self): self._arm_terminal_reveal()
            except Exception: signaler_erreur()
            return True  # garder le hook
        GObject.add_emission_hook(Gtk.Button, "clicked", _arm_on_click)
        self.ai_engine = ai_engine  # requis par DisasmDialog (bouton 💡 Expliquer → open_explain_dialog)
        self.on_export_gyboard, self.on_open_gyboard, self.on_save_gyboard = on_export_gyboard, on_open_gyboard, on_save_gyboard
        self.on_recent_changed = on_recent_changed
        self.on_open_in_editor = on_open_in_editor
        self.on_load_project = on_load_project
        self._on_show_ip_qr = on_show_ip_qr
        self._on_open_wifi = on_open_wifi
        self._on_open_dashboard = on_open_dashboard
        self._on_open_update = on_open_update
        self._on_open_crypto = on_open_crypto
        self._on_open_console = on_open_console
        self._on_open_wallpaper = on_open_wallpaper
        self.sessions, self.current_session, self.processes = {}, None, {}
        self.dev_port_label, self.gunicorn_port_label, self.uvicorn_port_label = None, None, None
        self._onion_address, self._onion_service_name = None, None  # adresse .onion active (cache — voir _detect_active_urls)
        self._onion_scheme = "http"  # http (port 80) ou https (port 443, Gunicorn+SSL) — reflète le HiddenServicePort réel (voir _refresh_hidden_service_dot)
        self._status_dots = {}
        self._antimicrox_dialog = None
        self._antimicrox_procs = {}  # {controller_guid: Popen} — un process par manette, pour pouvoir en tuer/relancer un seul sans toucher aux autres
        self._nfs_repl_thread = None
        # Graphe global (§178/§179) : recoupement Vues↔Templates,
        # Models↔Forme, Models↔Admin. Reconstruit à la demande (voir
        # get_project_graph()) plutôt que tenu à jour en continu, car aucun
        # des 6 modules n'émet de signal de changement vers les autres.
        self._project_graph_cache: GlobalProjectGraph | None = None
        self._project_graph_cache_root: Path | None = None
        self._nfs_repl_stop_event = None  # non None ⇒ boucle de réplication NFS entrante active (cette instance est redondante)
        self._nfsd_thread = None
        self._nfsd_stop_event = None  # non None ⇒ serveur de réplication NFS (socket Python) actif sur cette instance
        self._nfsd_auth_failures = {}  # ip -> [timestamps des échecs d'AUTH récents] (anti brute-force)
        self._nfsd_banned_ips = {}  # ip -> timestamp de fin de bannissement temporaire
        self._nfsd_ban_count = {}  # ip -> nombre de bannissements déjà subis (pour durée de ban croissante)
        self._nfsd_auth_last_cleanup = 0.0  # dernier nettoyage des entrées anti brute-force périmées
        self._nfs_sync_lock = threading.Lock()  # sérialise toute opération d'écriture sur export_dir (boucle auto, vérif manuelle, promotion...)
        self._nfs_write_locks = {}  # chemin relatif -> threading.Lock, pour sérialiser les accès concurrents à UN MÊME fichier
        self._nfs_write_locks_guard = threading.Lock()  # protège la création/le nettoyage de _nfs_write_locks lui-même
        self._searchable_controls = []  # [(widget, texte_normalisé, libellé_affiché, section)] — peuplé par _build_search_index()
        self._search_highlight_timeout_id = None
        set_margins(self, 8); self._build()
        buttons_as_list(self)  # tous les groupes de boutons en matrice adaptative (voir responsive.py)
        self._group_into_cards()  # une carte encadrée par section (titre `.control-section-title`)
        self._build_webkit_dashboard_card()  # carte HUD (WebView) ajoutée à self._cards/_cards_flow, comme les autres
        self._build_search_index()
        self._start_service_state_sync()  # voyants des serveurs = etat reel
        self._start_ai_services_sync()  # voyants/boutons Arreter = etat reel des services IA
        self._build_dashboard()  # tableau de bord : une tuile par carte (après l'index : les tuiles ne sont pas indexées)

        # Navigation clavier entre boutons : générique, voir
        # config.install_global_keyboard_nav (Haut/Bas/Origine/Fin/Entrée).

        # Corrige le survol qui reste figé sur plusieurs boutons à la fois
        # (voir config.fix_stuck_hover) — ce panneau est très dense en
        # petits boutons collés (Check, Kill port, Dev Server, Gunicorn...).
        from ...config import fix_stuck_hover
        fix_stuck_hover(self)

    # ── Points d'entrée publics des constructeurs no-code ──────────────────
    # Extraits des lambdas des boutons de la section « Éditeurs Django »
    # ci-dessous pour pouvoir être appelés directement depuis la barre
    # d'activité (widgets/activity_bar.py), sans passer par le control panel
    # (qui reste replié par défaut) — même dialogues, même comportement.
    #
    # `_require_project` centralise le garde-fou "aucun projet ouvert" :
    # chaque dialogue le gère déjà lui-même (affiche "Aucun projet ouvert."
    # à l'intérieur de la fenêtre), mais ouvrir toute une fenêtre pour ça
    # est lourd pour un simple clic prématuré — un toast suffit et évite de
    # construire un dialogue pour rien. Doc Master ne nécessite pas de
    # projet et ne passe donc pas par ce garde.
    def _require_project(self) -> Path | None:
        root = self.get_project_root()
        if not root:
            self.show_toast(t("widgets/control_panel/panel.py:111:29"))
            return None
        return root

    def get_project_graph(self, force_refresh: bool = False) -> GlobalProjectGraph | None:
        """Construit (ou renvoie depuis le cache) le graphe global reliant
        Vues↔Templates, Models↔Forme et Models↔Admin — cahier §178/§179.

        Reconstruit automatiquement si le projet actif a changé depuis le
        dernier appel ; `force_refresh=True` force une reconstruction même
        pour le même projet (à appeler après une sauvegarde dans un des 6
        modules, pour que les autres voient l'état à jour). Ne lève jamais
        d'exception : un module cassé fait remonter des diagnostics dans le
        graphe plutôt que de faire planter l'appelant — retourne None
        seulement si aucun projet n'est ouvert.
        """
        root = self.get_project_root()
        if not root:
            return None
        root = Path(root)
        if (not force_refresh and self._project_graph_cache is not None
                and self._project_graph_cache_root == root):
            return self._project_graph_cache
        try:
            graph = build_global_graph(root)
        except Exception as exc:
            self.terminal._log(tf("ui.053", exc))
            return None
        self._project_graph_cache = graph
        self._project_graph_cache_root = root
        return graph

    def _arm_dialog(self, dialog):
        """Étend à `dialog` (fenêtre séparée) le même détecteur de clic/Entrée
        que celui posé sur le panneau principal (voir `_arm_terminal_reveal` et
        `_RevealingTerminal`) : sans ça, un clic à l'intérieur d'un Gtk.Dialog
        ouvert par le panneau (Create Super User, dumpdata, kill port...) n'arme
        jamais `_term_armed` — ce clic se produit dans une fenêtre différente,
        invisible au contrôleur CAPTURE posé sur `self` — et l'interface
        principale n'est donc jamais ramenée automatiquement après l'action, même
        si `terminal._log` est bien appelé ensuite. Un seul appel, juste après la
        construction du dialogue, suffit à corriger tous les boutons de ce
        dialogue (Entrée y compris)."""
        _click = Gtk.GestureClick(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        _click.connect("pressed", self._arm_terminal_reveal)
        dialog.add_controller(_click)
        _key = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        _key.connect("key-pressed", lambda _c, kv, *_: self._arm_terminal_reveal() if Gdk.keyval_name(kv) in ("Return", "KP_Enter", "space") else None)
        dialog.add_controller(_key)
        GLib.idle_add(self._arm_dialog_content, dialog)
        if not hasattr(dialog, "get_content_area") and GObject.signal_lookup("response", type(dialog)):  # Adw.MessageDialog : fenêtre native, hors stack -> pas de page à refermer (Gtk.Window : pas de signal « response »)
            dialog.connect("response", self._retract_panel)

    def _retour_terminal(self, *_):
        """POINT D'ENTRÉE UNIQUE du retour au terminal d'une action lancée depuis le panneau ou l'un de ses dialogues :
        arme le retour puis ramène l'interface principale, terminal ouvert (un dialogue du panneau resté devant est réduit),
        sans attendre la première ligne de sortie (qui peut venir après une authentification pkexec ou un long traitement)."""
        from ... import automation
        if automation.sans_fenetre():  # étape d'automatisation : l'interface ne change pas de vue
            return
        self._arm_terminal_reveal()
        GLib.idle_add(lambda: (self._on_reveal_terminal and self._on_reveal_terminal(True)) and False)

    def _retract_panel(self, *_):
        """Fin d'une interaction du panneau hors stack (Adw.MessageDialog, Gtk.AlertDialog) : retour à l'interface
        principale, comme le fait déjà la fermeture d'un dialogue routé (app/shell.py::_close_main_view)."""
        GLib.idle_add(lambda: (self._on_reveal_terminal and self._on_reveal_terminal()) and False)

    def _retracting(self, callback):
        """Rappel d'un sélecteur natif (Gtk.FileDialog) suivi de la rétractation du panneau, annulation comprise."""
        from ...config import retract_after
        return retract_after(callback, self._retract_panel)

    def _arm_dialog_content(self, dialog):
        """Un dialogue routé dans le stack (config._defer_native_show) voit son contenu quitter la fenêtre
        native : les contrôleurs posés sur la fenêtre ne reçoivent plus aucun clic, `_term_armed` n'était jamais
        armé et l'interface ne se rétractait pas (Créer un superutilisateur, dumpdata, kill port...). On les
        repose sur le contenu déplacé (jusqu'à la page du stack). Le contenu sans zone défilante est aussi
        centré par rapport à l'écran (halign/valign CENTER, aucune dimension fixe). Appelé une seule fois."""
        get_ca = getattr(dialog, "get_content_area", None)  # Adw.MessageDialog n'en a pas (fenêtre native, contrôleurs déjà valides)
        content = get_ca() if get_ca else None
        if content is None:
            slot = getattr(dialog, "_gy_stack_slot", None)  # Gtk.Window routée (Llama, Tor, Wireshark...) : son contenu est la page du stack
            if slot is not None:
                _click = Gtk.GestureClick(propagation_phase=Gtk.PropagationPhase.CAPTURE)
                _click.connect("pressed", self._arm_terminal_reveal)
                slot.add_controller(_click)
                _key = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
                _key.connect("key-pressed", lambda _c, kv, *_: self._arm_terminal_reveal() if Gdk.keyval_name(kv) in ("Return", "KP_Enter", "space") else None)
                slot.add_controller(_key)
            return False
        top = content
        while top.get_parent() is not None and not isinstance(top.get_parent(), (Gtk.Window, Gtk.Stack)):
            top = top.get_parent()
        _click = Gtk.GestureClick(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        _click.connect("pressed", self._arm_terminal_reveal)
        top.add_controller(_click)
        _key = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        _key.connect("key-pressed", lambda _c, kv, *_: self._arm_terminal_reveal() if Gdk.keyval_name(kv) in ("Return", "KP_Enter", "space") else None)
        top.add_controller(_key)
        _heavy = (Gtk.ScrolledWindow, Gtk.TextView, Gtk.ListView, Gtk.ColumnView, Gtk.Notebook, Gtk.Paned)
        todo, heavy = [content], False
        while todo and not heavy:
            w = todo.pop()
            heavy = isinstance(w, _heavy)
            c = w.get_first_child()
            while c is not None:
                todo.append(c); c = c.get_next_sibling()
        if not heavy:
            content.set_halign(Gtk.Align.FILL); content.set_hexpand(True); content.set_valign(Gtk.Align.CENTER)
        return False

    def _group_into_cards(self):
        """Regroupe les enfants de `self` en cartes encadrées (`.ctrl-card`) : un
        `.control-section-title` ouvre une carte, le titre suivant ou un Gtk.Separator
        la ferme (les séparateurs, devenus inutiles, sont retirés). Les widgets sont
        seulement re-parentés : aucune référence, aucun signal, aucun bouton ne change.

        Les cartes ne s'empilent plus en une seule colonne verticale : elles sont
        posées dans un Gtk.FlowBox (self._cards_flow) qui les range en matrice —
        plusieurs colonnes de cartes côte à côte quand la largeur disponible le
        permet (page pleine largeur du canal stack, §20/09/2026), repli automatique
        à une colonne si la place manque, sans dépendre d'un nombre codé en dur."""
        self._cards, card = [], None
        kids, c = [], self.get_first_child()
        while c is not None:
            kids.append(c); c = c.get_next_sibling()
        for w in kids:
            self.remove(w)
            if isinstance(w, Gtk.Separator):
                card = None; continue
            is_title = isinstance(w, Gtk.Label) and w.has_css_class("control-section-title")
            if is_title or card is None:
                card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
                card.add_css_class("ctrl-card")
                card._card_title = (w.get_label() or "") if is_title else ""
                # Aucune largeur codée en dur (l'écran peut changer de taille) : la carte prend la
                # largeur naturelle de son contenu et se centre ; c'est le FlowBox qui décide du
                # nombre de colonnes.
                card.set_halign(Gtk.Align.FILL)
                card.set_valign(Gtk.Align.START)
                card.set_hexpand(True)
                self._cards.append(card)
            if isinstance(w, Gtk.Label):
                w.set_xalign(0.5); w.set_justify(Gtk.Justification.CENTER)  # tout centré (titres, descriptions)
            elif not isinstance(w, (Gtk.FlowBox, Gtk.ScrolledWindow, Gtk.TextView, Gtk.Notebook, Gtk.Paned)):
                w.set_halign(Gtk.Align.FILL); w.set_hexpand(True)  # boutons/rangées : occupent toute la largeur de la carte, donc suivent le redimensionnement
            card.append(w)

        self._cards_flow = Gtk.FlowBox()
        self._cards_flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self._cards_flow.set_homogeneous(True)  # toutes les cartes ont la même largeur : celle de leur colonne
        self._cards_flow.set_row_spacing(10)
        self._cards_flow.set_column_spacing(10)
        self._cards_flow.set_valign(Gtk.Align.START)
        # halign=CENTER manquait ici (déjà présent sur self._dash_flow, voir
        # _build_dashboard) : sans lui, le FlowBox occupe toute la largeur
        # disponible mais tasse ses cartes à gauche dès qu'une ligne n'est pas
        # complètement remplie — d'où le "tout est encore à gauche" alors que
        # les libellés/textes, eux, étaient bien centrés individuellement.
        self._cards_flow.set_halign(Gtk.Align.FILL)
        self._cards_flow.set_hexpand(True)
        self._cards_flow.set_max_children_per_line(4)
        self._cards_flow.set_min_children_per_line(1)
        self._flow_width = -1
        suivre_taille(self, self._adapt_cards_columns)
        for card in self._cards:
            self._cards_flow.append(card)
        self.append(self._cards_flow)

    def _adapt_cards_columns(self, widget, _clock):
        """Nombre de colonnes de cartes recalculé à chaque changement de largeur : au plus un quart de la largeur par carte,
        moins de colonnes si le contenu d'une carte est plus large. Aucune dimension en pixels codée en dur."""
        width = self.get_width()
        if width <= 0 or width == self._flow_width:
            return GLib.SOURCE_CONTINUE
        self._flow_width = width
        widest = max((card.measure(Gtk.Orientation.HORIZONTAL, -1)[1] for card in self._cards), default=1)
        cols = max(1, min(len(self._cards), 4, width // max(widest, width // 4, 1)))
        self._cards_flow.set_max_children_per_line(cols)
        self._cards_flow.set_min_children_per_line(cols)
        return GLib.SOURCE_CONTINUE

    # ── Recherche de bouton par nom ───────────────────────────────────────
    # Le panneau de contrôle contient énormément de boutons répartis sur de
    # nombreuses sections ; plutôt que de faire défiler toute la liste pour
    # en retrouver un, une barre de recherche (placée hors de la zone de
    # défilement par app.py, via `build_search_bar()`) permet de taper son
    # nom et d'être amené directement dessus (focus + surbrillance).
    @staticmethod
    def _normalize(text):
        """Minuscule + accents supprimés, pour une recherche insensible à la
        casse et aux accents (« sauvegarde » retrouve « Sauvegarde », etc.)."""
        if not text:
            return ""
        decomposed = unicodedata.normalize("NFKD", text)
        return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()

    def _add_config_group(self, title, entries, *, icon_name: str | None = None):
        """Ajoute une catégorie de boutons dans la section Configuration : un
        sous-titre suivi d'un Gtk.FlowBox. Contrairement à un empilement vertical
        (un Gtk.Box avec des boutons hexpand=True, un par ligne), le FlowBox
        s'adapte au cadre réellement disponible : il place plusieurs boutons par
        ligne si le panneau est assez large, et repasse à une seule colonne si on
        le rétrécit — sans jamais dépendre d'un nombre de colonnes codé en dur.

        icon_name absent (par défaut) : comportement historique inchangé — `title`
        reste un Gtk.Label brut et chaque entrée est (libellé « emoji texte »,
        tooltip, callback) passée à glyph_button() (icône déduite de l'emoji en
        tête du libellé, texte reporté en tooltip).
        icon_name fourni : titre affiché avec une vraie icône GTK (tab_label_box,
        pas d'emoji) et entries devient (icon_name, tooltip déjà passé par t(),
        callback) — bouton icône construit directement, sans passer par
        glyph_button() ni par un emoji intermédiaire."""
        if icon_name:
            title_box = tab_label_box(icon_name, title)
            title_box.add_css_class("dim-label"); title_box.set_halign(Gtk.Align.START); title_box.set_margin_top(6)
            self.append(title_box)
        else:
            lbl = Gtk.Label(label=title); lbl.add_css_class("dim-label"); lbl.set_xalign(0); lbl.set_margin_top(6)
            self.append(lbl)
        flow = Gtk.FlowBox()
        flow.set_selection_mode(Gtk.SelectionMode.NONE)
        flow.set_homogeneous(True)
        flow.set_row_spacing(6); flow.set_column_spacing(6)
        flow.set_max_children_per_line(3)
        flow.set_min_children_per_line(1)
        if icon_name:
            for entry_icon, tip, cb in entries:
                btn = Gtk.Button(icon_name=entry_icon); btn.add_css_class("ctrl-btn")
                btn.set_tooltip_text(tip)
                btn.connect("clicked", cb)
                flow.append(btn)
        else:
            for label, tip, cb in entries:
                btn = glyph_button(label, tip); btn.add_css_class("ctrl-btn")
                btn.connect("clicked", cb)
                flow.append(btn)
        self.append(flow)

    def _build(self):
        self.session_label = Gtk.Label(label=t("widgets/control_panel.py:306:46")); self.session_label.add_css_class("control-section-title"); self.session_label.set_xalign(0); self.append(self.session_label)
        
        # FlowBox plutôt qu'un Gtk.Box horizontal fixe : avec 5 boutons de longueurs
        # variées, une simple ligne déborde dès que le panneau est un peu rétréci.
        # Le FlowBox replie automatiquement les boutons à la ligne suivante selon
        # la largeur réellement disponible, sans jamais dépasser le cadre.
        port_box = Gtk.FlowBox(); port_box.set_margin_bottom(8)
        port_box.set_selection_mode(Gtk.SelectionMode.NONE)
        port_box.set_row_spacing(6); port_box.set_column_spacing(6)
        port_box.set_max_children_per_line(5); port_box.set_min_children_per_line(1)
        for label, cb in [("🔍 Check", self._check_ports), ("🔫 Kill port", self._kill_port_dialog), ("🔓 FW Allow", self._ufw_allow_dialog), ("🌐 URLs Accessibles", self._show_open_browser_dialog), (t("widgets/control_panel/panel.py:v:397:208"), self._show_servers_manager_dialog)]:
            btn = glyph_button(label); btn.add_css_class("ctrl-btn-small"); btn.connect("clicked", cb); port_box.append(btn)
        self.append(port_box)
        
        lbl1 = Gtk.Label(label=t("widgets/control_panel.py:320:32")); lbl1.add_css_class("control-section-title"); lbl1.set_xalign(0); self.append(lbl1)
        self._add_service_row("runserver", "▶ Dev Server", self._start_devserver, self._stop_service_factory("runserver"))
        self.dev_port_label = Gtk.Label(label=t("widgets/control_panel.py:322:47")); self.dev_port_label.add_css_class("ctrl-btn-small"); self.dev_port_label.set_xalign(0); self.append(self.dev_port_label)
        
        self._add_service_row("gunicorn", "▶ Gunicorn", self._start_gunicorn, self._stop_service_factory("gunicorn"))

        row_prepare_tor_env = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._btn_prepare_tor_env = Gtk.Button(icon_name="emblem-system-symbolic")
        btn_prepare_env_top = self._btn_prepare_tor_env
        btn_prepare_env_top.add_css_class("ctrl-btn-small")
        btn_prepare_env_top.set_hexpand(True)
        btn_prepare_env_top.set_tooltip_text(t("widgets/control_panel.py:tor:prepare_env_btn_tip"))
        btn_prepare_env_top.connect("clicked", lambda *_: self._prepare_tor_env())
        row_prepare_tor_env.append(btn_prepare_env_top)
        self.append(row_prepare_tor_env)

        self.gunicorn_port_label = Gtk.Label(label=t("widgets/control_panel.py:325:52")); self.gunicorn_port_label.add_css_class("ctrl-btn-small"); self.gunicorn_port_label.set_xalign(0); self.append(self.gunicorn_port_label)

        row_gunicorn_tor = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        dot_gunicorn_tor = Gtk.Label(label="⬤"); dot_gunicorn_tor.add_css_class("status-dot-off")
        self._register_dot("hidden_service", dot_gunicorn_tor)
        self._btn_gunicorn_tor = Gtk.Button(icon_name="media-playback-start-symbolic")
        btn_gunicorn_tor = self._btn_gunicorn_tor
        btn_gunicorn_tor.add_css_class("ctrl-btn-tor-start")
        btn_gunicorn_tor.set_hexpand(True)
        btn_gunicorn_tor.set_tooltip_text(t("widgets/control_panel.py:331:1"))
        btn_gunicorn_tor.connect("clicked", self._start_gunicorn_and_expose_tor)
        self._btn_gunicorn_tor_stop = Gtk.Button(icon_name="media-playback-stop-symbolic")
        btn_gunicorn_tor_stop = self._btn_gunicorn_tor_stop
        btn_gunicorn_tor_stop.add_css_class("ctrl-btn-tor-stop")
        btn_gunicorn_tor_stop.set_tooltip_text(t("widgets/control_panel.py:django:gunicorn_tor_stop_tip"))
        btn_gunicorn_tor_stop.connect("clicked", self._stop_hidden_service)
        row_gunicorn_tor.append(dot_gunicorn_tor); row_gunicorn_tor.append(btn_gunicorn_tor); row_gunicorn_tor.append(btn_gunicorn_tor_stop)
        self.append(row_gunicorn_tor)
        GLib.idle_add(self._refresh_hidden_service_dot)

        # ── Uvicorn (ASGI) — même patron que Gunicorn juste au-dessus :
        # port libre ou distribution Load Balancer, SSL déjà généré, Tor
        # via un service .onion distinct (widgets/control_panel/servers.py).
        self._add_service_row("uvicorn", "▶ Uvicorn", self._start_uvicorn, self._stop_service_factory("uvicorn"))
        self.uvicorn_port_label = Gtk.Label(label=t("widgets/control_panel/panel.py:uvicorn:port_label_default"))
        self.uvicorn_port_label.add_css_class("ctrl-btn-small"); self.uvicorn_port_label.set_xalign(0)
        self.append(self.uvicorn_port_label)

        row_uvicorn_tor = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        dot_uvicorn_tor = Gtk.Label(label="⬤"); dot_uvicorn_tor.add_css_class("status-dot-off")
        self._register_dot("hidden_service_uvicorn", dot_uvicorn_tor)
        btn_uvicorn_tor = Gtk.Button(icon_name="media-playback-start-symbolic")
        btn_uvicorn_tor.add_css_class("ctrl-btn-tor-start")
        btn_uvicorn_tor.set_hexpand(True)
        btn_uvicorn_tor.set_tooltip_text(t("widgets/control_panel/panel.py:uvicorn:tor_start_tip"))
        btn_uvicorn_tor.connect("clicked", self._start_uvicorn_and_expose_tor)
        btn_uvicorn_tor_stop = Gtk.Button(icon_name="media-playback-stop-symbolic")
        btn_uvicorn_tor_stop.add_css_class("ctrl-btn-tor-stop")
        btn_uvicorn_tor_stop.set_tooltip_text(t("widgets/control_panel/panel.py:uvicorn:tor_stop_tip"))
        btn_uvicorn_tor_stop.connect("clicked", self._stop_hidden_service_uvicorn)
        row_uvicorn_tor.append(dot_uvicorn_tor); row_uvicorn_tor.append(btn_uvicorn_tor); row_uvicorn_tor.append(btn_uvicorn_tor_stop)
        self.append(row_uvicorn_tor)

        row_relay = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        dot_relay = Gtk.Label(label="⬤"); dot_relay.add_css_class("status-dot-off")
        self._register_dot("tor_relay", dot_relay)
        self._btn_relay_direct = Gtk.Button(icon_name="media-playback-start-symbolic")
        btn_relay_direct = self._btn_relay_direct
        btn_relay_direct.add_css_class("ctrl-btn-tor-start")
        btn_relay_direct.set_hexpand(True)
        btn_relay_direct.set_tooltip_text(t("widgets/control_panel.py:django:relay_start_tip"))
        btn_relay_direct.connect("clicked", self._start_tor_relay_default)
        self._btn_relay_direct_stop = Gtk.Button(icon_name="media-playback-stop-symbolic")
        btn_relay_direct_stop = self._btn_relay_direct_stop
        btn_relay_direct_stop.add_css_class("ctrl-btn-tor-stop")
        btn_relay_direct_stop.set_tooltip_text(t("widgets/control_panel.py:django:relay_stop_tip"))
        btn_relay_direct_stop.connect("clicked", self._stop_tor_relay_default)
        row_relay.append(dot_relay); row_relay.append(btn_relay_direct); row_relay.append(btn_relay_direct_stop)
        self.append(row_relay)
        GLib.idle_add(self._refresh_tor_relay_dot)
        
        sep = Gtk.Separator(); sep.set_margin_top(8); sep.set_margin_bottom(4); self.append(sep)
        
        lbl2 = Gtk.Label(label=t("widgets/control_panel.py:329:32")); lbl2.add_css_class("control-section-title"); lbl2.set_xalign(0); self.append(lbl2)

        # ── Sous-section makemigrations ──
        lbl_mm = Gtk.Label(label=t("widgets/control_panel.py:332:34")); lbl_mm.add_css_class("dim-label"); lbl_mm.set_xalign(0); lbl_mm.set_margin_top(4); self.append(lbl_mm)
        grid_mm = Gtk.Grid(); grid_mm.set_column_spacing(6); grid_mm.set_row_spacing(6)
        mm_cmds = [
            ("📐 makemigrations",        "makemigrations",        t("widgets/control_panel/panel.py:v:486:68")),
            ("🔀 --merge",               "makemigrations_merge",  t("widgets/control_panel/panel.py:v:487:68")),
            ("✅ --check",               "makemigrations_check",  t("widgets/control_panel/panel.py:v:488:67")),
            ("🔍 --dry-run",             "makemigrations_dryrun", t("widgets/control_panel/panel.py:v:489:68")),
            ("📄 --empty",               "makemigrations_empty",  t("widgets/control_panel/panel.py:v:490:68")),
        ]
        for idx, (label, cmd, tip) in enumerate(mm_cmds):
            btn = glyph_button(label, tip); btn.add_css_class("ctrl-btn")
            btn.connect("clicked", lambda _, c=cmd: self._run_django_special(c))
            grid_mm.attach(btn, idx % 3, idx // 3, 1, 1)
        self.append(grid_mm)

        # ── Sous-section migrate ──
        lbl_mig = Gtk.Label(label=t("widgets/control_panel.py:348:35")); lbl_mig.add_css_class("dim-label"); lbl_mig.set_xalign(0); lbl_mig.set_margin_top(6); self.append(lbl_mig)
        grid_mig = Gtk.Grid(); grid_mig.set_column_spacing(6); grid_mig.set_row_spacing(6)
        mig_cmds = [
            ("⬆ migrate",               "migrate",               t("widgets/control_panel/panel.py:v:502:67")),
            ("✅ --check",               "migrate_check",         t("widgets/control_panel/panel.py:v:503:67")),
            ("🗺 --plan",                "migrate_plan",          t("widgets/control_panel/panel.py:v:504:68")),
            ("🎭 --fake",                "migrate_fake",          t("widgets/control_panel/panel.py:v:505:68")),
            ("🎭 --fake-initial",        "migrate_fake_initial",  t("widgets/control_panel/panel.py:v:506:68")),
            ("🔄 --run-syncdb",          "migrate_syncdb",        t("widgets/control_panel/panel.py:v:507:68")),
        ]
        for idx, (label, cmd, tip) in enumerate(mig_cmds):
            btn = glyph_button(label, tip); btn.add_css_class("ctrl-btn")
            btn.connect("clicked", lambda _, c=cmd: self._run_django_special(c))
            grid_mig.attach(btn, idx % 3, idx // 3, 1, 1)
        self.append(grid_mig)

        # ── Autres commandes manage.py ──
        lbl_other = Gtk.Label(label=t("widgets/control_panel.py:365:37")); lbl_other.add_css_class("dim-label"); lbl_other.set_xalign(0); lbl_other.set_margin_top(6); self.append(lbl_other)
        grid = Gtk.Grid(); grid.set_column_spacing(6); grid.set_row_spacing(6)
        commands = [
            ("🆕 startproject", "startproject"), ("📱 New App", "startapp"),
            ("👤 superuser", "createsuperuser"), ("🐚 shell", "shell"),
            ("🗄 dbshell", "dbshell"), ("📦 collectstatic", "collectstatic"),
            ("✅ check", "check"), ("📜 showmigrations", "showmigrations"), ("🧹 flush", "flush"),
            ("🗃 createcachetable", "createcachetable"), ("🧪 test", "test"),
        ]
        for idx, (label, cmd) in enumerate(commands):
            btn = glyph_button(label); btn.add_css_class("ctrl-btn")
            if cmd == "createsuperuser":
                btn.connect("clicked", lambda *_: self._show_createsuperuser_dialog())
            elif cmd == "startapp":
                btn.connect("clicked", lambda *_: self._show_startapp_dialog())
            elif cmd == "startproject":
                btn.connect("clicked", lambda *_: self._show_startproject_dialog())
            elif cmd == "test":
                btn.set_tooltip_text(t("widgets/control_panel/panel.py:test_tip"))
                btn.connect("clicked", lambda *_: self._run_django_special("test"))
            else:
                btn.connect("clicked", lambda _, c=cmd: self._run_manage_command(c))
            grid.attach(btn, idx % 3, idx // 3, 1, 1)
        self.append(grid)
        self._build_assistance_section()  # assistance Django (widgets/control_panel/assistance_django.py)

        # ── Sauvegarde & maintenance BDD (ne jamais perdre les données lors
        # d'une mise à jour) — 7 commandes standard manage.py, aucune ne fait
        # doublon avec les sections ci-dessus (makemigrations/migrate déjà
        # gérées plus haut, showmigrations/collectstatic/flush déjà dans
        # "Autres commandes"). Certaines exigent des paramètres (dumpdata,
        # loaddata, sqlmigrate, squashmigrations → boîte de dialogue),
        # d'autres se lancent sans aucune saisie (inspectdb, clearsessions,
        # diffsettings), comme check/showmigrations plus haut.
        lbl_backup = Gtk.Label(label=t("widgets/control_panel.py:395:38")); lbl_backup.add_css_class("dim-label"); lbl_backup.set_xalign(0); lbl_backup.set_margin_top(6); self.append(lbl_backup)
        grid_backup = Gtk.Grid(); grid_backup.set_column_spacing(6); grid_backup.set_row_spacing(6)
        backup_cmds = [
            ("💾 dumpdata",          "dumpdata",          t("widgets/control_panel/panel.py:v:549:60")),
            ("📥 loaddata",          "loaddata",          t("widgets/control_panel/panel.py:v:550:60")),
            ("🧾 sqlmigrate",        "sqlmigrate",        t("widgets/control_panel/panel.py:v:551:60")),
            ("🗜 squashmigrations",  "squashmigrations",  t("widgets/control_panel/panel.py:v:552:60")),
            ("🔍 inspectdb",         "inspectdb",         t("widgets/control_panel/panel.py:v:553:60")),
            ("🧹 clearsessions",     "clearsessions",     t("widgets/control_panel/panel.py:v:554:60")),
            ("⚖️ diffsettings",      "diffsettings",      t("widgets/control_panel/panel.py:v:555:62")),
        ]
        for idx, (label, cmd, tip) in enumerate(backup_cmds):
            btn = glyph_button(label, tip); btn.add_css_class("ctrl-btn")
            btn.connect("clicked", lambda _, c=cmd: self._run_django_special(c))
            grid_backup.attach(btn, idx % 3, idx // 3, 1, 1)
        self.append(grid_backup)
        
        self._build_docker_section()  # carte « Docker » (widgets/control_panel/docker_commands.py)
        self._build_git_section()  # carte « Git » (widgets/control_panel/git_commands.py)
        self._build_gnome_shell_section()  # carte « GNOME Shell » (widgets/control_panel/gnome_shell_commands.py)
        sep_db = Gtk.Separator(); sep_db.set_margin_top(8); sep_db.set_margin_bottom(4); self.append(sep_db)
        lbl_db = Gtk.Label(label=t("widgets/control_panel.py:413:34")); lbl_db.add_css_class("control-section-title"); lbl_db.set_xalign(0); self.append(lbl_db)

        # Cette section regroupait 16 boutons empilés à la verticale, un par ligne,
        # sans logique visible entre eux (IA, réseau, sécurité, système, disques
        # mélangés) — une longue liste dans laquelle le client se perdait. On les
        # répartit maintenant en petites catégories thématiques, chacune affichée
        # dans un FlowBox : les boutons s'alignent en autant de colonnes que la
        # largeur du panneau le permet (1 seule colonne quand il est étroit, 2-3
        # quand il est élargi), au lieu d'un empilement figé sur une seule colonne.
        config_groups = [
            ("🧠 Intelligence artificielle", [
                ("⚙️ Prompts IA", t("widgets/control_panel/panel.py:v:575:38"), self._open_prompt_manager),
                ("🧠 Cache IA", t("widgets/control_panel/panel.py:v:576:34"), self._open_cache_manager),
            ]),
            # NOTE (séparation app/extensions) : les groupes "Système & bureau"
            # et "Disques & montage" restent retirés d'ici — ce sont toujours des
            # extensions (voir dossier extensions_disponibles/ à la racine de la
            # distribution, à installer manuellement dans le dossier plugins/ via
            # la section "Plugins" ci-dessous). Désassembleur, SELinux et
            # Wireshark, eux, ont été explicitement réintégrés au Panneau de
            # contrôle (décision revenant sur leur passage en extension) — ne
            # pas les retirer à nouveau sans confirmation.
            (t("widgets/control_panel/panel.py:v:586:13"), [
                (t("widgets/control_panel/panel.py:v:587:17"), t("widgets/control_panel/panel.py:w:587:63"), self._open_disasm),
                ("🔒 SELinux", t("widgets/control_panel/panel.py:v:588:33"), self._open_selinux),
                (t("widgets/control_panel/panel.py:v:589:17"), t("widgets/control_panel/panel.py:w:589:63"), self._open_system_explorer),
                ("🦈 Wireshark", t("widgets/control_panel/panel.py:v:590:35"), self._open_wireshark),
            ]),
            (t("widgets/control_panel/panel.py:v:592:13"), [
                ("🗄 Gestionnaire DB", t("widgets/control_panel/panel.py:v:593:41"), self._open_db_manager),
            ]),
        ]
        for group_title, entries in config_groups:
            self._add_config_group(group_title, entries)

        
        # === NOUVEAU : Section SSL ===
        sep_ssl = Gtk.Separator(); sep_ssl.set_margin_top(8); sep_ssl.set_margin_bottom(4); self.append(sep_ssl)
        lbl_ssl = Gtk.Label(label=t("widgets/control_panel.py:467:35")); lbl_ssl.add_css_class("control-section-title"); lbl_ssl.set_xalign(0); self.append(lbl_ssl)
        
        row_ssl = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_gen_ssl = Gtk.Button(icon_name="channel-secure-symbolic")
        btn_gen_ssl.add_css_class("ctrl-btn")
        btn_gen_ssl.set_hexpand(True)
        btn_gen_ssl.set_tooltip_text(t("widgets/control_panel.py:473:38"))
        btn_gen_ssl.connect("clicked", self._generate_ssl)
        row_ssl.append(btn_gen_ssl)
        btn_disable_ssl = Gtk.Button(icon_name="changes-allow-symbolic")
        btn_disable_ssl.add_css_class("ctrl-btn")
        btn_disable_ssl.set_hexpand(True)
        btn_disable_ssl.set_tooltip_text(t("widgets/control_panel.py:ssl:disable_btn_tip"))
        btn_disable_ssl.connect("clicked", self._disable_ssl)
        row_ssl.append(btn_disable_ssl)
        btn_reenable_ssl = Gtk.Button(icon_name="changes-prevent-symbolic")
        btn_reenable_ssl.add_css_class("ctrl-btn")
        btn_reenable_ssl.set_hexpand(True)
        btn_reenable_ssl.set_tooltip_text(t("widgets/control_panel.py:ssl:reenable_btn_tip"))
        btn_reenable_ssl.connect("clicked", self._reenable_ssl)
        row_ssl.append(btn_reenable_ssl)
        self.append(row_ssl)
        # ============================
        
        sep_pg = Gtk.Separator(); sep_pg.set_margin_top(8); sep_pg.set_margin_bottom(4); self.append(sep_pg)
        lbl_pg = Gtk.Label(label=t("widgets/control_panel.py:480:34")); lbl_pg.add_css_class("control-section-title"); lbl_pg.set_xalign(0); self.append(lbl_pg)
        pg_config_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_init = Gtk.Button(icon_name="drive-multidisk-symbolic"); btn_init.add_css_class("ctrl-btn"); btn_init.set_hexpand(True); btn_init.connect("clicked", self._run_pg_initdb); pg_config_box.append(btn_init)
        btn_init.set_tooltip_text(t("widgets/control_panel.py:482:37"))
        btn_create = Gtk.Button(icon_name="document-new-symbolic"); btn_create.add_css_class("ctrl-btn"); btn_create.set_hexpand(True); btn_create.connect("clicked", self._run_pg_creatdb); pg_config_box.append(btn_create)
        btn_create.set_tooltip_text(t("widgets/control_panel.py:483:39"))
        self.append(pg_config_box)
        self._add_custom_service_row("postgresql", t("widgets/control_panel/panel.py:r:634:51"), self._run_pg_rundb, self._run_pg_stopdb)

        pg_backup_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_pg_backup = Gtk.Button(icon_name="document-save-symbolic")
        btn_pg_backup.add_css_class("ctrl-btn"); btn_pg_backup.set_hexpand(True)
        btn_pg_backup.set_tooltip_text(t("widgets/control_panel.py:490:40"))
        btn_pg_backup.connect("clicked", self._run_pg_backup)
        pg_backup_box.append(btn_pg_backup)

        btn_pg_restore = Gtk.Button(icon_name="document-revert-symbolic")
        btn_pg_restore.add_css_class("ctrl-btn"); btn_pg_restore.set_hexpand(True)
        btn_pg_restore.set_tooltip_text(t("widgets/control_panel.py:496:41"))
        btn_pg_restore.connect("clicked", self._run_pg_restore)
        pg_backup_box.append(btn_pg_restore)

        # Dossier de sortie des sauvegardes — configurable (par défaut
        # <dossier de travail>/backups/postgres, pour savoir où les retrouver/les placer
        # soi-même : ex. un dossier synchronisé/partagé).
        pg_backup_dir_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        pg_backup_dir_row.set_margin_top(4)
        pg_backup_dir_row.append(Gtk.Label(label=t("widgets/control_panel.py:505:50")))
        from ...config import work_subdir
        default_backup_dir = str(work_subdir("backups", "postgres"))
        cfg_pg = self.get_config()
        self.entry_pg_backup_dir = Gtk.Entry()
        self.entry_pg_backup_dir.set_text(cfg_pg.get("pg_backup_dir", "") or default_backup_dir)
        self.entry_pg_backup_dir.set_hexpand(True)
        self.entry_pg_backup_dir.set_tooltip_text(t("widgets/control_panel.py:511:51"))
        self.entry_pg_backup_dir.connect("changed", self._on_pg_backup_dir_changed)
        pg_backup_dir_row.append(self.entry_pg_backup_dir)
        btn_pg_backup_dir = Gtk.Button(icon_name="folder-open-symbolic", css_classes=["ctrl-btn-small"])
        btn_pg_backup_dir.set_tooltip_text(t("widgets/control_panel.py:515:44"))
        btn_pg_backup_dir.connect("clicked", self._browse_pg_backup_dir)
        pg_backup_dir_row.append(btn_pg_backup_dir)
        self.append(pg_backup_dir_row)

        # Sauvegarde automatique : ne pas attendre le clic — un timer relance
        # _run_pg_backup() (déjà en thread, donc la compression .zip ne bloque
        # jamais l'UI) toutes les N minutes tant que le switch est actif.
        pg_auto_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        pg_auto_box.set_margin_top(4)
        self.sw_pg_auto_backup = Gtk.Switch(active=cfg_pg.get("pg_auto_backup_enabled", False))
        self.sw_pg_auto_backup.set_valign(Gtk.Align.CENTER)
        self.sw_pg_auto_backup.connect("state-set", self._on_pg_auto_backup_toggled)
        pg_auto_box.append(self.sw_pg_auto_backup)
        pg_auto_box.append(Gtk.Label(label=t("widgets/control_panel.py:529:44")))
        self.spin_pg_auto_interval = Gtk.SpinButton.new_with_range(1, 1440, 1)
        self.spin_pg_auto_interval.set_value(cfg_pg.get("pg_auto_backup_interval_min", 60))
        self.spin_pg_auto_interval.connect("value-changed", self._on_pg_auto_backup_interval_changed)
        pg_auto_box.append(self.spin_pg_auto_interval)
        pg_auto_box.append(Gtk.Label(label=t("widgets/control_panel.py:keys:unit_minutes")))
        self.append(pg_auto_box)
        self._pg_last_auto_backup = time.time()
        GLib.timeout_add_seconds(60, self._pg_auto_backup_tick)

        btn_pg_reset = Gtk.Button(icon_name="edit-clear-all-symbolic")
        btn_pg_reset.add_css_class("ctrl-btn-warn"); btn_pg_reset.set_hexpand(True)
        btn_pg_reset.set_tooltip_text(t("widgets/control_panel.py:541:39"))
        btn_pg_reset.connect("clicked", self._run_pg_reset)
        pg_backup_box.append(btn_pg_reset)
        self.append(pg_backup_box)

        sep_pg_repl = Gtk.Separator(); sep_pg_repl.set_margin_top(8); sep_pg_repl.set_margin_bottom(4); self.append(sep_pg_repl)
        lbl_pg_repl = Gtk.Label(label=t("widgets/control_panel.py:547:39")); lbl_pg_repl.add_css_class("control-section-title"); lbl_pg_repl.set_xalign(0); self.append(lbl_pg_repl)
        hint_pg_repl = Gtk.Label(label=t("widgets/control_panel.py:548:40"))
        hint_pg_repl.add_css_class("dim-label"); hint_pg_repl.set_xalign(0); hint_pg_repl.set_wrap(True); self.append(hint_pg_repl)
        pg_repl_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_pg_primary = Gtk.Button(icon_name="network-transmit-symbolic")
        btn_pg_primary.add_css_class("ctrl-btn"); btn_pg_primary.set_hexpand(True)
        btn_pg_primary.set_tooltip_text(t("widgets/control_panel.py:553:41"))
        btn_pg_primary.connect("clicked", self._run_pg_setup_primary)
        pg_repl_box.append(btn_pg_primary)

        btn_pg_standby = Gtk.Button(icon_name="network-receive-symbolic")
        btn_pg_standby.add_css_class("ctrl-btn-warn"); btn_pg_standby.set_hexpand(True)
        btn_pg_standby.set_tooltip_text(t("widgets/control_panel.py:559:41"))
        btn_pg_standby.connect("clicked", self._run_pg_setup_standby)
        pg_repl_box.append(btn_pg_standby)
        self.append(pg_repl_box)

        pg_repl_box2 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_pg_promote = Gtk.Button(icon_name="go-up-symbolic")
        btn_pg_promote.add_css_class("ctrl-btn-warn"); btn_pg_promote.set_hexpand(True)
        btn_pg_promote.set_tooltip_text(t("widgets/control_panel.py:567:41"))
        btn_pg_promote.connect("clicked", self._run_pg_promote)
        pg_repl_box2.append(btn_pg_promote)

        btn_pg_repl_status = Gtk.Button(icon_name="dialog-information-symbolic")
        btn_pg_repl_status.add_css_class("ctrl-btn"); btn_pg_repl_status.set_hexpand(True)
        btn_pg_repl_status.set_tooltip_text(t("widgets/control_panel.py:573:45"))
        btn_pg_repl_status.connect("clicked", self._run_pg_repl_status)
        pg_repl_box2.append(btn_pg_repl_status)

        btn_pg_conn_info = Gtk.Button(icon_name="network-idle-symbolic")
        btn_pg_conn_info.add_css_class("ctrl-btn"); btn_pg_conn_info.set_hexpand(True)
        btn_pg_conn_info.set_tooltip_text(t("widgets/control_panel/panel.py:611:16"))
        btn_pg_conn_info.connect("clicked", self._show_pg_connection_info)
        pg_repl_box2.append(btn_pg_conn_info)
        self.append(pg_repl_box2)

        sep_redis = Gtk.Separator(); sep_redis.set_margin_top(8); sep_redis.set_margin_bottom(4); self.append(sep_redis)
        lbl_redis = Gtk.Label(label=t("widgets/control_panel.py:579:37")); lbl_redis.add_css_class("control-section-title"); lbl_redis.set_xalign(0); self.append(lbl_redis)
        self._add_custom_service_row("redis", t("widgets/control_panel/panel.py:r:735:46"), self._run_redis_start, self._run_redis_stop)

        lbl_redis_repl = Gtk.Label(label=t("widgets/control_panel.py:582:42")); lbl_redis_repl.add_css_class("control-section-title"); lbl_redis_repl.set_xalign(0); lbl_redis_repl.set_margin_top(6); self.append(lbl_redis_repl)
        hint_redis_repl = Gtk.Label(label=t("widgets/control_panel.py:583:43"))
        hint_redis_repl.add_css_class("dim-label"); hint_redis_repl.set_xalign(0); hint_redis_repl.set_wrap(True); self.append(hint_redis_repl)

        redis_repl_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_redis_primary = Gtk.Button(icon_name="network-transmit-symbolic")
        btn_redis_primary.add_css_class("ctrl-btn"); btn_redis_primary.set_hexpand(True)
        btn_redis_primary.set_tooltip_text(t("widgets/control_panel.py:589:44"))
        btn_redis_primary.connect("clicked", self._run_redis_setup_primary)
        redis_repl_box.append(btn_redis_primary)

        btn_redis_replica = Gtk.Button(icon_name="network-receive-symbolic")
        btn_redis_replica.add_css_class("ctrl-btn-warn"); btn_redis_replica.set_hexpand(True)
        btn_redis_replica.set_tooltip_text(t("widgets/control_panel.py:595:44"))
        btn_redis_replica.connect("clicked", self._run_redis_setup_replica)
        redis_repl_box.append(btn_redis_replica)
        self.append(redis_repl_box)

        redis_repl_box2 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_redis_promote = Gtk.Button(icon_name="go-up-symbolic")
        btn_redis_promote.add_css_class("ctrl-btn-warn"); btn_redis_promote.set_hexpand(True)
        btn_redis_promote.set_tooltip_text(t("widgets/control_panel.py:603:44"))
        btn_redis_promote.connect("clicked", self._run_redis_promote)
        redis_repl_box2.append(btn_redis_promote)

        btn_redis_repl_status = Gtk.Button(icon_name="dialog-information-symbolic")
        btn_redis_repl_status.add_css_class("ctrl-btn"); btn_redis_repl_status.set_hexpand(True)
        btn_redis_repl_status.set_tooltip_text(t("widgets/control_panel.py:609:48"))
        btn_redis_repl_status.connect("clicked", self._run_redis_repl_status)
        redis_repl_box2.append(btn_redis_repl_status)

        btn_redis_conn_info = Gtk.Button(icon_name="network-idle-symbolic")
        btn_redis_conn_info.add_css_class("ctrl-btn"); btn_redis_conn_info.set_hexpand(True)
        btn_redis_conn_info.set_tooltip_text(t("widgets/control_panel/panel.py:660:16"))
        btn_redis_conn_info.connect("clicked", self._show_redis_connection_info)
        redis_repl_box2.append(btn_redis_conn_info)
        self.append(redis_repl_box2)

        sep_coturn = Gtk.Separator(); sep_coturn.set_margin_top(8); sep_coturn.set_margin_bottom(4); self.append(sep_coturn)
        lbl_coturn = Gtk.Label(label=t("widgets/control_panel/panel.py:g:754:37")); lbl_coturn.add_css_class("control-section-title"); lbl_coturn.set_xalign(0); self.append(lbl_coturn)
        self._add_custom_service_row("coturn", t("widgets/control_panel/panel.py:r:777:47"), self._run_coturn_start, self._run_coturn_stop)

        self._build_file_server_section()

        sep_cd = Gtk.Separator(); sep_cd.set_margin_top(8); sep_cd.set_margin_bottom(4); self.append(sep_cd)
        lbl_cd = Gtk.Label(label=t("cluster_dns_dhcp.py:section")); lbl_cd.add_css_class("control-section-title"); lbl_cd.set_xalign(0); self.append(lbl_cd)
        self._add_custom_service_row("cluster_dns", t("cluster_dns_dhcp.py:service"), self._run_cluster_dns_start, self._run_cluster_dns_stop)
        btn_cd = Gtk.Button(icon_name="preferences-system-symbolic"); btn_cd.add_css_class("ctrl-btn"); btn_cd.set_tooltip_text(t("cluster_dns_dhcp.py:t_config"))
        btn_cd.connect("clicked", self._show_cluster_dns_dialog); self.append(btn_cd)

        sep_nfs_s = Gtk.Separator(); sep_nfs_s.set_margin_top(8); sep_nfs_s.set_margin_bottom(4); self.append(sep_nfs_s)
        lbl_nfs_s = Gtk.Label(label=t("widgets/control_panel.py:615:37")); lbl_nfs_s.add_css_class("control-section-title"); lbl_nfs_s.set_xalign(0); self.append(lbl_nfs_s)
        self._add_custom_service_row("nfs_server", t("widgets/control_panel/panel.py:r:781:51"), self._run_nfs_server_start, self._run_nfs_server_stop)
        
        sep_nfs_c = Gtk.Separator(); sep_nfs_c.set_margin_top(8); sep_nfs_c.set_margin_bottom(4); self.append(sep_nfs_c)
        lbl_nfs_c = Gtk.Label(label=t("widgets/control_panel.py:619:37")); lbl_nfs_c.add_css_class("control-section-title"); lbl_nfs_c.set_xalign(0); self.append(lbl_nfs_c)
        self._add_custom_service_row("nfs_client", t("widgets/control_panel/panel.py:r:785:51"), self._run_nfs_client_mount, self._run_nfs_client_umount)

        lbl_nfs_repl = Gtk.Label(label=t("widgets/control_panel.py:622:40")); lbl_nfs_repl.add_css_class("control-section-title"); lbl_nfs_repl.set_xalign(0); lbl_nfs_repl.set_margin_top(6); self.append(lbl_nfs_repl)
        hint_nfs_repl = Gtk.Label(label=t("widgets/control_panel.py:623:41"))
        hint_nfs_repl.add_css_class("dim-label"); hint_nfs_repl.set_xalign(0); hint_nfs_repl.set_wrap(True); self.append(hint_nfs_repl)

        nfs_repl_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_nfs_primary = Gtk.Button(icon_name="network-transmit-symbolic")
        btn_nfs_primary.add_css_class("ctrl-btn"); btn_nfs_primary.set_hexpand(True)
        btn_nfs_primary.set_tooltip_text(t("widgets/control_panel.py:629:42"))
        btn_nfs_primary.connect("clicked", self._run_nfs_setup_primary)
        nfs_repl_box.append(btn_nfs_primary)

        btn_nfs_replica = Gtk.Button(icon_name="network-receive-symbolic")
        btn_nfs_replica.add_css_class("ctrl-btn-warn"); btn_nfs_replica.set_hexpand(True)
        btn_nfs_replica.set_tooltip_text(t("widgets/control_panel.py:635:42"))
        btn_nfs_replica.connect("clicked", self._run_nfs_setup_replica)
        nfs_repl_box.append(btn_nfs_replica)
        self.append(nfs_repl_box)

        nfs_repl_box2 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_nfs_promote = Gtk.Button(icon_name="go-up-symbolic")
        btn_nfs_promote.add_css_class("ctrl-btn-warn"); btn_nfs_promote.set_hexpand(True)
        btn_nfs_promote.set_tooltip_text(t("widgets/control_panel.py:643:42"))
        btn_nfs_promote.connect("clicked", self._run_nfs_promote)
        nfs_repl_box2.append(btn_nfs_promote)

        btn_nfs_repl_status = Gtk.Button(icon_name="dialog-information-symbolic")
        btn_nfs_repl_status.add_css_class("ctrl-btn"); btn_nfs_repl_status.set_hexpand(True)
        btn_nfs_repl_status.set_tooltip_text(t("widgets/control_panel.py:649:46"))
        btn_nfs_repl_status.connect("clicked", self._run_nfs_repl_status)
        nfs_repl_box2.append(btn_nfs_repl_status)

        btn_nfs_conn_info = Gtk.Button(icon_name="network-idle-symbolic")
        btn_nfs_conn_info.add_css_class("ctrl-btn"); btn_nfs_conn_info.set_hexpand(True)
        btn_nfs_conn_info.set_tooltip_text(t("widgets/control_panel/panel.py:710:16"))
        btn_nfs_conn_info.connect("clicked", self._show_nfs_connection_info)
        nfs_repl_box2.append(btn_nfs_conn_info)
        self.append(nfs_repl_box2)

        nfs_repl_box3 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_nfs_verify = Gtk.Button(icon_name="emblem-ok-symbolic")
        btn_nfs_verify.add_css_class("ctrl-btn"); btn_nfs_verify.set_hexpand(True)
        btn_nfs_verify.set_tooltip_text(t("widgets/control_panel.py:657:41"))
        btn_nfs_verify.connect("clicked", self._run_nfs_verify_integrity)
        nfs_repl_box3.append(btn_nfs_verify)
        self.append(nfs_repl_box3)
        
        sep_nginx = Gtk.Separator(); sep_nginx.set_margin_top(8); sep_nginx.set_margin_bottom(4); self.append(sep_nginx)
        lbl_nginx = Gtk.Label(label=t("widgets/control_panel.py:663:37")); lbl_nginx.add_css_class("control-section-title"); lbl_nginx.set_xalign(0); self.append(lbl_nginx)
        nginx_ctrl_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_nginx_config = Gtk.Button(icon_name="network-server-symbolic"); btn_nginx_config.add_css_class("ctrl-btn"); btn_nginx_config.set_hexpand(True); btn_nginx_config.connect("clicked", self._show_nginx_config_dialog)
        btn_nginx_config.set_tooltip_text(t("widgets/control_panel.py:665:45"))
        btn_nginx_restart = Gtk.Button(icon_name="view-refresh-symbolic"); btn_nginx_restart.add_css_class("ctrl-btn-warn"); btn_nginx_restart.set_hexpand(True); btn_nginx_restart.connect("clicked", self._run_nginx_restart)
        btn_nginx_restart.set_tooltip_text(t("widgets/control_panel.py:666:46"))
        nginx_ctrl_box.append(btn_nginx_config); nginx_ctrl_box.append(btn_nginx_restart)
        self.append(nginx_ctrl_box)
        self._add_custom_service_row("nginx", t("widgets/control_panel/panel.py:r:842:46"), self._run_nginx_start, self._run_nginx_stop)
        
        sep_ssh = Gtk.Separator(); sep_ssh.set_margin_top(8); sep_ssh.set_margin_bottom(4); self.append(sep_ssh)
        lbl_ssh = Gtk.Label(label=t("widgets/control_panel.py:672:35")); lbl_ssh.add_css_class("control-section-title"); lbl_ssh.set_xalign(0); self.append(lbl_ssh)
        ssh_ctrl_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_ssh_config = Gtk.Button(icon_name="utilities-terminal-symbolic"); btn_ssh_config.add_css_class("ctrl-btn"); btn_ssh_config.set_hexpand(True); btn_ssh_config.connect("clicked", self._show_ssh_config_dialog)
        btn_ssh_config.set_tooltip_text(t("widgets/control_panel.py:674:43"))
        btn_ssh_server = Gtk.Button(icon_name="media-playback-start-symbolic"); btn_ssh_server.add_css_class("ctrl-btn-start"); btn_ssh_server.set_hexpand(True); btn_ssh_server.connect("clicked", self._run_ssh_server_start)
        btn_ssh_server.set_tooltip_text(t("widgets/control_panel.py:675:43"))
        ssh_ctrl_box.append(btn_ssh_config); ssh_ctrl_box.append(btn_ssh_server)
        self.append(ssh_ctrl_box)
        self._add_custom_service_row("ssh_client", "🔗 Connect Client (TTY)", self._run_ssh_client_connect, self._run_ssh_client_disconnect_dummy)
        
        sep_venv = Gtk.Separator(); sep_venv.set_margin_top(8); sep_venv.set_margin_bottom(4); self.append(sep_venv)
        lbl_venv = Gtk.Label(label=t("widgets/control_panel.py:681:36")); lbl_venv.add_css_class("control-section-title"); lbl_venv.set_xalign(0); self.append(lbl_venv)
        venv_ctrl_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_venv_create = Gtk.Button(icon_name="document-new-symbolic"); btn_venv_create.add_css_class("ctrl-btn"); btn_venv_create.set_hexpand(True); btn_venv_create.connect("clicked", self._run_venv_create)
        btn_venv_create.set_tooltip_text(t("widgets/control_panel.py:683:44"))
        btn_venv_install = Gtk.Button(icon_name="package-x-generic-symbolic"); btn_venv_install.add_css_class("ctrl-btn"); btn_venv_install.set_hexpand(True); btn_venv_install.connect("clicked", self._show_venv_install_dialog)
        btn_venv_install.set_tooltip_text(t("widgets/control_panel.py:684:45"))
        btn_venv_del = Gtk.Button(icon_name="user-trash-symbolic"); btn_venv_del.add_css_class("ctrl-btn-stop"); btn_venv_del.set_hexpand(True); btn_venv_del.connect("clicked", self._run_venv_delete)
        btn_venv_del.set_tooltip_text(t("widgets/control_panel.py:685:41"))
        venv_ctrl_box.append(btn_venv_create); venv_ctrl_box.append(btn_venv_install); venv_ctrl_box.append(btn_venv_del)
        self.append(venv_ctrl_box)
        self._add_custom_service_row("venv_activate", "⚡ Activate Shell (TTY)", self._run_venv_activate, self._run_venv_deactivate_dummy)
        
        # ── Outils généraux (boutons déplacés depuis le header) ──────────
        sep_hdr = Gtk.Separator(); sep_hdr.set_margin_top(8); sep_hdr.set_margin_bottom(4); self.append(sep_hdr)
        lbl_hdr = Gtk.Label(label=t("widgets/control_panel/panel.py:670:35")); lbl_hdr.add_css_class("control-section-title"); lbl_hdr.set_xalign(0); self.append(lbl_hdr)
        grid_hdr = Gtk.Grid(column_spacing=4, row_spacing=4, hexpand=True)
        _hdr_btns = [
            ("📊 Dashboard",    t("widgets/control_panel/panel.py:v:873:34"),                         self._on_open_dashboard),
            (t("widgets/control_panel/panel.py:v:874:13"),  t("widgets/control_panel/panel.py:v:874:35"),      self._on_open_update),
            ("🔐 Crypto",       t("widgets/control_panel/panel.py:v:875:34"),   self._on_open_crypto),
            ("🖵 Console",      t("ui2.083"),  self._on_open_console),
            (t("widgets/control_panel/panel.py:v:877:13"), t("widgets/control_panel/panel.py:v:877:38"),                       self._on_open_wallpaper),
            ("📡 IP / QR",      t("widgets/control_panel/panel.py:v:878:34"),    self._on_show_ip_qr),
            ("📶 WiFi",         t("widgets/control_panel/panel.py:v:879:34"),                     self._on_open_wifi),
        ]
        for idx, (lbl, tip, cb) in enumerate(_hdr_btns):
            b = glyph_button(lbl, tip); b.add_css_class("ctrl-btn"); b.set_hexpand(True)
            if cb: b.connect("clicked", lambda _, c=cb: c())
            grid_hdr.attach(b, idx % 2, idx // 2, 1, 1)
        self.append(grid_hdr)

        sep_tools = Gtk.Separator(); sep_tools.set_margin_top(8); sep_tools.set_margin_bottom(4); self.append(sep_tools)
        lbl_tools = Gtk.Label(label=t("widgets/control_panel.py:691:37")); lbl_tools.add_css_class("control-section-title"); lbl_tools.set_xalign(0); self.append(lbl_tools)
        tools_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        tools_box.set_hexpand(True)
        btn_process = Gtk.Button(icon_name="media-playlist-shuffle-symbolic")
        btn_process.add_css_class("ctrl-btn-warn")
        btn_process.set_hexpand(True)
        btn_process.set_tooltip_text(t("widgets/control_panel.py:703:38"))
        btn_process.connect("clicked", self._open_business_process)
        tools_box.append(btn_process)

        btn_project_gen = Gtk.Button(icon_name="applications-development-symbolic")
        btn_project_gen.add_css_class("ctrl-btn-warn")
        btn_project_gen.set_hexpand(True)
        btn_project_gen.set_tooltip_text(
            t("widgets/control_panel/panel.py:703:12")
        )
        btn_project_gen.connect("clicked", self._open_project_generator)
        tools_box.append(btn_project_gen)

        # NOTE (séparation app/extensions) : "🩻 Désassembleur", "🏁 Benchmark PC"
        # et "🔌 ESP32/MicroPython" ont été retirés d'ici — ce sont désormais des
        # extensions (voir extensions_disponibles/ à la racine + section Plugins).

        # NOUVEAU: Bouton Gestion Système & Réseau
        btn_sys = Gtk.Button(icon_name="computer-symbolic")
        btn_sys.add_css_class("ctrl-btn")
        btn_sys.set_hexpand(True)
        btn_sys.set_tooltip_text(t("widgets/control_panel.py:728:34"))
        btn_sys.connect("clicked", self._show_system_manager_dialog)
        tools_box.append(btn_sys)

        self.append(tools_box)

        # Les plugins sont gérés exclusivement par PluginActivityBar (bord droit).
        # Le control panel conserve les méthodes (_install_plugin, _rescan_plugins,
        # _open_plugin_dialog, etc.) car elles sont appelées par activity_bar.py.
        self._plugin_bar = None
        self._known_plugin_files = set()
        self._refresh_plugins()

        sep_ext = Gtk.Separator(); sep_ext.set_margin_top(8); sep_ext.set_margin_bottom(4); self.append(sep_ext)
        lbl_ext = Gtk.Label(label=t("widgets/control_panel.py:783:35")); lbl_ext.add_css_class("control-section-title"); lbl_ext.set_xalign(0); self.append(lbl_ext)

        btn_antimicrox = Gtk.Button(icon_name="input-gaming-symbolic")
        btn_antimicrox.add_css_class("ctrl-btn"); btn_antimicrox.set_hexpand(True)
        btn_antimicrox.set_tooltip_text(t("widgets/control_panel.py:787:41"))
        btn_antimicrox.connect("clicked", self._show_antimicrox_dialog)
        self.append(btn_antimicrox)

        btn_antimicrox_close = Gtk.Button(icon_name="window-close-symbolic")
        btn_antimicrox_close.add_css_class("ctrl-btn"); btn_antimicrox_close.set_hexpand(True)
        btn_antimicrox_close.set_tooltip_text(t("widgets/control_panel.py:793:47"))
        btn_antimicrox_close.connect("clicked", self._close_antimicrox)
        self.append(btn_antimicrox_close)

        btn_pip_folder = Gtk.Button(icon_name="folder-open-symbolic")
        btn_pip_folder.add_css_class("ctrl-btn"); btn_pip_folder.set_hexpand(True)
        btn_pip_folder.set_tooltip_text(t("widgets/control_panel.py:799:41"))
        btn_pip_folder.connect("clicked", self._show_pip_install_folder_dialog)
        self.append(btn_pip_folder)

        sep3 = Gtk.Separator(); sep3.set_margin_top(8); sep3.set_margin_bottom(4); self.append(sep3)
        lbl4 = Gtk.Label(label=t("widgets/control_panel.py:804:32")); lbl4.add_css_class("control-section-title"); lbl4.set_xalign(0); self.append(lbl4)

        cfg_paths = self.get_config()
        self.gy_paths = {
            "sudo": cfg_paths.get("gy_capsule_path_1", "Gykhamine/1/gy.py"),
            "user": cfg_paths.get("gy_capsule_path_2", "Gykhamine/2/gy.py"),
        }
        for key, label, sudo in [("sudo", "🔑 /1/gy.py", True), ("user", "👤 /2/gy.py", False)]:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            entry = Gtk.Entry(); entry.set_text(self.gy_paths[key]); entry.set_hexpand(True)
            entry.set_tooltip_text(t("widgets/control_panel.py:814:36"))
            entry.connect("changed", lambda e, k=key: self._on_gy_path_changed(k, e))
            btn = glyph_button(label); btn.set_tooltip_text(tf("widgets/control_panel.py:817:37", label)); btn.add_css_class("ctrl-btn-warn" if sudo else "ctrl-btn")
            btn.connect("clicked", lambda *_, k=key, s=sudo: self._run_gy(self.gy_paths[k], s))
            btn_edit = Gtk.Button( icon_name="document-edit-symbolic")
            btn_edit.set_tooltip_text(t("widgets/control_panel.py:819:39"))
            btn_edit.add_css_class("ctrl-btn-small")
            btn_edit.connect("clicked", lambda *_, k=key: self._open_gy_in_editor(k))
            row.append(entry); row.append(btn); row.append(btn_edit)
            self.append(row)

        autorun_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        autorun_row.set_margin_top(4)
        self.switch_capsule_autorun = Gtk.Switch()
        self.switch_capsule_autorun.set_active(bool(cfg_paths.get("gy_capsule_autorun", False)))
        self.switch_capsule_autorun.set_valign(Gtk.Align.CENTER)
        self.switch_capsule_autorun.connect("state-set", self._on_capsule_autorun_toggled)
        autorun_row.append(self.switch_capsule_autorun)
        autorun_lbl = Gtk.Label(label=t("widgets/control_panel.py:832:39")); autorun_lbl.set_xalign(0)
        autorun_row.append(autorun_lbl)
        self.append(autorun_row)
        
        sep4 = Gtk.Separator(); sep4.set_margin_top(8); sep4.set_margin_bottom(4); self.append(sep4)
        lbl_arch = Gtk.Label(label=t("widgets/control_panel.py:837:36")); lbl_arch.add_css_class("control-section-title"); lbl_arch.set_xalign(0); self.append(lbl_arch)
        row_arch = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_compress = Gtk.Button(icon_name="package-x-generic-symbolic"); btn_compress.add_css_class("ctrl-btn"); btn_compress.connect("clicked", self._compress_project)
        btn_compress.set_tooltip_text(t("widgets/control_panel.py:839:41"))
        btn_decompress = Gtk.Button(icon_name="document-open-symbolic"); btn_decompress.add_css_class("ctrl-btn"); btn_decompress.connect("clicked", self._decompress_archive)
        btn_decompress.set_tooltip_text(t("widgets/control_panel.py:840:43"))
        row_arch.append(btn_compress); row_arch.append(btn_decompress); self.append(row_arch)
        
        sep5 = Gtk.Separator(); sep5.set_margin_top(8); sep5.set_margin_bottom(4); self.append(sep5)
        lbl_ai = Gtk.Label(label=t("widgets/control_panel.py:844:34")); lbl_ai.add_css_class("control-section-title"); lbl_ai.set_xalign(0); self.append(lbl_ai)
        llama_status_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_bottom=6)
        self.llama_lamp = Gtk.Label(label="⬤"); self.llama_lamp.add_css_class("status-dot-off"); self._register_dot("llama", self.llama_lamp)
        self.llama_lamp.set_tooltip_text(t("widgets/control_panel.py:847:42"))
        self.llama_status_text = Gtk.Label(label=t("widgets/control_panel.py:848:50"), css_classes=["dim-label"])
        llama_status_box.append(self.llama_lamp)
        llama_status_box.append(self.llama_status_text)
        self.append(llama_status_box)
        llama_ctrl_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.btn_setup_llama = Gtk.Button(icon_name="brain-symbolic", tooltip_text=t("widgets/control_panel.py:853:49"))
        self.btn_setup_llama.add_css_class("ctrl-btn-warn")
        self.btn_setup_llama.connect("clicked", self._open_llama_setup)
        llama_ctrl_box.append(self.btn_setup_llama)
        self.btn_stop_llama = Gtk.Button(icon_name="media-playback-stop-symbolic", tooltip_text=t("widgets/control_panel.py:857:48"))
        self.btn_stop_llama.add_css_class("ctrl-btn-stop")
        self.btn_stop_llama.set_sensitive(False)
        self.btn_stop_llama.connect("clicked", self._stop_llama)
        llama_ctrl_box.append(self.btn_stop_llama)
        self.append(llama_ctrl_box)
        self.append(self._build_ai_list("llama"))

        sep_whisper = Gtk.Separator(); sep_whisper.set_margin_top(8); sep_whisper.set_margin_bottom(4); self.append(sep_whisper)
        lbl_stt = Gtk.Label(label=t("widgets/control_panel.py:865:35")); lbl_stt.add_css_class("control-section-title"); lbl_stt.set_xalign(0); self.append(lbl_stt)
        whisper_status_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_bottom=6)
        self.whisper_lamp = Gtk.Label(label="⬤"); self.whisper_lamp.add_css_class("status-dot-off"); self._register_dot("whisper", self.whisper_lamp)
        self.whisper_lamp.set_tooltip_text(t("widgets/control_panel.py:868:44"))
        self.whisper_status_text = Gtk.Label(label=t("widgets/control_panel.py:869:52"), css_classes=["dim-label"])
        whisper_status_box.append(self.whisper_lamp)
        whisper_status_box.append(self.whisper_status_text)
        self.append(whisper_status_box)
        whisper_ctrl_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.btn_setup_whisper = Gtk.Button(icon_name="audio-input-microphone-symbolic", tooltip_text=t("widgets/control_panel.py:874:51"))
        self.btn_setup_whisper.add_css_class("ctrl-btn-warn")
        self.btn_setup_whisper.connect("clicked", self._open_whisper_setup)
        whisper_ctrl_box.append(self.btn_setup_whisper)
        self.btn_stop_whisper = Gtk.Button(icon_name="media-playback-stop-symbolic", tooltip_text=t("widgets/control_panel.py:878:50"))
        self.btn_stop_whisper.add_css_class("ctrl-btn-stop")
        self.btn_stop_whisper.set_sensitive(False)
        self.btn_stop_whisper.connect("clicked", self._stop_whisper)
        whisper_ctrl_box.append(self.btn_stop_whisper)
        self.append(whisper_ctrl_box)
        self.append(self._build_ai_list("whisper"))

        sep_crispasr = Gtk.Separator(); sep_crispasr.set_margin_top(8); sep_crispasr.set_margin_bottom(4); self.append(sep_crispasr)
        lbl_tts = Gtk.Label(label=t("widgets/control_panel.py:886:35")); lbl_tts.add_css_class("control-section-title"); lbl_tts.set_xalign(0); self.append(lbl_tts)
        crispasr_status_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_bottom=6)
        self.crispasr_lamp = Gtk.Label(label="⬤"); self.crispasr_lamp.add_css_class("status-dot-off"); self._register_dot("crispasr", self.crispasr_lamp)
        self.crispasr_lamp.set_tooltip_text(t("widgets/control_panel.py:889:45"))
        self.crispasr_status_text = Gtk.Label(label=t("widgets/control_panel.py:890:53"), css_classes=["dim-label"])
        crispasr_status_box.append(self.crispasr_lamp)
        crispasr_status_box.append(self.crispasr_status_text)
        self.append(crispasr_status_box)
        crispasr_ctrl_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.btn_setup_crispasr = Gtk.Button(icon_name="audio-speakers-symbolic", tooltip_text=t("widgets/control_panel.py:895:52"))
        self.btn_setup_crispasr.add_css_class("ctrl-btn-warn")
        self.btn_setup_crispasr.connect("clicked", self._open_crispasr_setup)
        crispasr_ctrl_box.append(self.btn_setup_crispasr)
        self.btn_stop_crispasr = Gtk.Button(icon_name="media-playback-stop-symbolic", tooltip_text=t("widgets/control_panel.py:899:51"))
        self.btn_stop_crispasr.add_css_class("ctrl-btn-stop")
        self.btn_stop_crispasr.set_sensitive(False)
        self.btn_stop_crispasr.connect("clicked", self._stop_crispasr)
        crispasr_ctrl_box.append(self.btn_stop_crispasr)
        self.append(crispasr_ctrl_box)
        self.append(self._build_ai_list("crispasr_tts"))

        sep6 = Gtk.Separator(); sep6.set_margin_top(8); sep6.set_margin_bottom(4); self.append(sep6)
        btn_stop_all = Gtk.Button(icon_name="media-playback-stop-symbolic"); btn_stop_all.add_css_class("ctrl-btn-stop"); btn_stop_all.connect("clicked", self._stop_all_services); self.append(btn_stop_all)
        btn_stop_all.set_tooltip_text(t("widgets/control_panel.py:907:41"))

        # ... code existant ...

        # ── Éditeurs Django : section retirée du control panel. Les 13
        # constructeurs no-code restants (Modèles, Formulaires, Vues,
        # Logique, Templates, URLs, Admin, Migrations, Middleware/Celery,
        # Natif C/C++, JavaScript,
        # Signals Builder, Templatetags Builder) s'affichent désormais tous
        # en permanence dans la barre d'activité à gauche (ActivityBar, voir
        # widgets/activity_bar.py), qui appelle directement les mêmes
        # méthodes open_*() sur self — rien n'a changé côté logique,
        # uniquement l'emplacement des boutons dans l'UI.
        # (Les boutons "Explorateur universel no-code" / "Utiliser une
        # commande système" / "Utiliser un module Python" ont depuis été
        # retirés de la barre d'activité elle-même, à la demande — voir
        # activity_bar.py.) ──

        # ... suite du code existant ...

    def _register_dot(self, name, dot):
        """Enregistre un ⬤ de statut sous `name` — plusieurs indicateurs
        (ex. un dans la section Django/Gunicorn, un autre dans l'onglet
        Support Tor) peuvent partager le même statut ; tous sont mis à jour
        ensemble par _set_dot."""
        self._status_dots = getattr(self, "_status_dots", {})
        self._status_dots.setdefault(name, []).append(dot)

    def _add_service_row(self, name, label, start_cb, stop_cb):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        dot = Gtk.Label(label="⬤"); dot.add_css_class("status-dot-off"); self._register_dot(name, dot)
        btn_start = glyph_button(label)
        btn_start.add_css_class("ctrl-btn-start")
        btn_start.set_hexpand(True)
        btn_start.connect("clicked", start_cb)
        btn_stop = Gtk.Button(icon_name="media-playback-stop-symbolic", tooltip_text=tf("widgets/control_panel/panel.py:898:87", label.partition(' ')[2]))
        btn_stop.add_css_class("ctrl-btn-stop")
        btn_stop.set_hexpand(True)
        btn_stop.connect("clicked", lambda *_: stop_cb())
        row.append(dot); row.append(btn_start); row.append(btn_stop); self.append(row)

    def _add_custom_service_row(self, name, label, start_cb, stop_cb):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        dot = Gtk.Label(label="⬤"); dot.add_css_class("status-dot-off"); self._register_dot(name, dot)
        btn_start = glyph_button(label)
        btn_start.add_css_class("ctrl-btn-start")
        btn_start.set_hexpand(True)
        btn_start.connect("clicked", start_cb)
        btn_stop = Gtk.Button(icon_name="media-playback-stop-symbolic")
        btn_stop.set_tooltip_text(t("widgets/control_panel.py:957:37"))
        btn_stop.add_css_class("ctrl-btn-stop")
        btn_stop.set_hexpand(True)
        btn_stop.connect("clicked", lambda *_: stop_cb())
        row.append(dot); row.append(btn_start); row.append(btn_stop); self.append(row)

    def _set_dot(self, name, running: bool):
        for dot in self._status_dots.get(name, []):
            dot.remove_css_class("status-dot-on" if not running else "status-dot-off")
            dot.add_css_class("status-dot-off" if not running else "status-dot-on")
