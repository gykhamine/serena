"""core — classe principale : cycle de vie et fenêtre principale.

Extrait de `app.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
import os, sys, threading, tempfile
from ..popover_borne import borner_popover
from pathlib import Path
from .. import i18n
from ..i18n import t
import gi
from ..i18n import tf
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Gio, Gdk
from ..config import APP_ID, LOGO_PATH, GS_ROOT_DIR, register_logger, global_log, apply_work_dir, build_window_bar, read_env_overrides
from ..dialog_manager import install_minimize_button
from ..database import load_config, save_config, get_recent_projects, get_last_work_dir, save_last_work_dir
from ..ai_engine import BlockAIEngine
from ..widgets import (
    FilePanel, TerminalPanel, ControlPanel, BlockEditorView, SettingsDialog, TokenCounterWidget,
    ActivityBar, PluginActivityBar, EmbeddedBrowser,
)
from ..widgets.responsive import ResponsiveRoot, RigidPane, MinZero, Reflow, free_paned
from ..styles import CSS
from ..text_zoom import zoom_control
from ..styles_unifie import installer as _installer_theme_unifie
from ..plugin_api_server import PluginAPIServer, acces_interne
from ..project_update_server import ProjectUpdateServer
from ..event_bus import EventBus

from .servers import ServersMixin
from .shell import ShellMixin
from .network import NetworkMixin
from .projects import ProjectsMixin
from .gyboard import GyboardMixin
from .workspace import WorkspaceMixin


# Instance principale : le PID du premier processus gscode est posé dans l'environnement, que tout processus lancé depuis
# gscode (terminal intégré, bouton Exécuter, sous-processus) hérite. Un gscode lancé DEPUIS gscode (ex. Exécuter sur gy.py d'un
# projet) voit donc un PID différent du sien : c'est une instance imbriquée, qui ne doit jamais redémarrer la machine.
os.environ.setdefault("GSC_INSTANCE_PID", str(os.getpid()))


class GykhamineStudioApp(ServersMixin, ShellMixin, NetworkMixin, ProjectsMixin, GyboardMixin, WorkspaceMixin, Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.config = None
        self.project_root = None
        self.project_is_django = False
        # §correctif « interface toujours maximisée » : verrouillé sur
        # True dès la construction — plus de bascule utilisateur possible
        # (voir _setup_keyboard_shortcuts et le header : bouton/F11 retirés)
        # ni de sortie via l'API plugin (voir plugin_api_server.py::/ui/fullscreen).
        # Fenêtre maximisée (jamais en plein écran natif) pour rester
        # alignée sur le comportement standard de GNOME : barre supérieure
        # et barre de titre restent visibles.
        self.is_fullscreen = True
        # Cache QR codes : (data, fill) → chemin PNG temporaire
        self._qr_cache: dict = {}
        # Verrou "démarrage déjà effectué" : GApplication rappelle le signal
        # "activate" sur CETTE MÊME instance à chaque nouvelle tentative de
        # lancement (icône relancée, activation D-Bus...) — l'app est
        # mono-instance par défaut (pas de flag NON_UNIQUE). Sans ce verrou,
        # _on_activate rejouait alors tout le flux à chaque réactivation, y
        # compris l'écran des conditions d'utilisation, qui pouvait donc
        # réapparaître PAR-DESSUS une session en cours. Voir _on_activate.
        self._startup_done = False
        # Bus d'événements pour les plugins qui veulent du push (opt-in,
        # via long-polling ou webhook) plutôt que du pur polling REST —
        # voir event_bus.py et les routes /events/* de plugin_api_server.py.
        self.event_bus = EventBus()
        self.plugin_api_server: PluginAPIServer | None = None
        self.project_update_server: ProjectUpdateServer | None = None
        self.connect("activate", self._on_activate)
        # Système live : la fermeture de l'app (quelle qu'en soit la cause —
        # fenêtre fermée, raccourci de fermeture, self.quit() ailleurs dans
        # le code) déclenche un reboot. On se
        # branche sur le signal "shutdown" de GApplication plutôt que sur
        # le close-request d'une seule fenêtre : il se déclenche une fois
        # pour de bon quelle que soit la façon dont l'app se termine, sans
        # avoir à intercepter chaque fenêtre individuellement.
        # Limite connue : ne couvre que l'arrêt normal du processus GLib —
        # un SIGKILL ou une coupure d'alimentation ne déclenchent rien ici,
        # ce qui est inévitable pour tout code s'exécutant en espace
        # utilisateur.
        self.connect("shutdown", self._on_app_shutdown)

    def _on_app_shutdown(self, _app):
        # Instance imbriquée (lancée depuis le terminal intégré / le bouton Exécuter d'une instance gscode déjà ouverte) :
        # sa fermeture, même sur une erreur au démarrage, ne concerne pas la session. Jamais de reboot dans ce cas.
        if os.environ.get("GSC_INSTANCE_PID") != str(os.getpid()):
            global_log("nested instance shutdown (started from gscode): no machine reboot")
            return
        try:
            from ..gy_machine import is_live_system
            if not is_live_system():
                # Installation persistante : fermeture normale de l'app,
                # comme n'importe quel logiciel installé — le
                # verrouillage/reboot ne concerne que le système live.
                return
        except Exception as e:
            global_log(tf("app/core.py:log:93:23", e))
            return

        global_log(t("app/core.py:log:96:19"))
        if self.plugin_api_server:
            self.plugin_api_server.stop()
        if self.project_update_server:
            self.project_update_server.stop()
        os.system("reboot")

    def _on_activate(self, app):
        from ..ui_icons import register_bundled_icons
        register_bundled_icons()  # icônes de icon/ en repli du thème système (boutons sans icône)
        # Réactivation (pas premier démarrage) : GApplication rappelle ce
        # handler à chaque nouvelle tentative de lancement du process alors
        # qu'une instance tourne déjà (icône, D-Bus, autostart...). Les
        # conditions d'utilisation ont déjà été acceptées lors du tout premier
        # passage ci-dessous : on se contente de ramener au premier plan la
        # fenêtre déjà construite (comportement standard d'une appli
        # mono-instance relancée), sans rejouer la page de configuration de
        # démarrage ni aucun autre effet de bord du flux ci-dessous.
        if self._startup_done:
            win = getattr(self, "win", None) or getattr(self, "_startup_host_win", None) or self.get_active_window()
            if win is not None:
                win.present()
            return
        self._startup_done = True

        from ..config import VERROU_DEMARRAGE   # verrou lecture seule du dernier dossier de travail, levé à l'import de config
        if VERROU_DEMARRAGE:
            global_log(tf(*VERROU_DEMARRAGE))

        # CSS global theme (nécessaire au panneau de configuration comme à l'app)
        _installer_theme_unifie(CSS)   # feuille principale + texte bleu + sélection explicite (priorité USER) ; suit le thème du système (sombre/blanc)

        # STABILITÉ UI : le mode NON-overlay (gtk-overlay-scrolling=False)
        # fait réserver à chaque scrollbar sa propre gouttière de mise en
        # page (au lieu de flotter par-dessus le contenu). Combiné aux
        # règles CSS "scrollbar/trough/slider { min-width/min-height: 0 }"
        # (voir styles.py), l'intention était d'obtenir une gouttière
        # réduite à zéro — mais cette gouttière est réservée par GTK AVANT
        # que la CSS ne s'applique selon l'état (survol/actif/désactivé) et
        # le thème, ce qui laissait par endroits un espace vide résiduel au
        # scroll (cf. les deux correctifs CSS successifs ci-dessus, jamais
        # totalement suffisants). Comme aucune scrollbar ne doit de toute
        # façon jamais être visible dans cette appli (déjà géré par
        # opacity:0 en CSS), on repasse en mode overlay : les barres
        # flottent par-dessus le contenu et ne réservent plus aucun espace
        # de mise en page, quel que soit leur état — plus rien à corriger
        # au cas par cas. (Le point resté ouvert — une scrollbar overlay
        # invisible pouvait quand même intercepter un clic par-dessus un
        # bouton/texte — est traité plus haut via can_target=False, cf.
        # _hardened_scrolled_window_init.)
        # §10/09/2026 (demande explicite) : overlay désactivé — chaque
        # scrollbar reprend sa propre gouttière de mise en page (non-overlay)
        # au lieu de flotter par-dessus le contenu, pour ne plus jamais
        # intercepter un clic destiné à un bouton/texte situé dessous.
        # La gouttière résiduelle n'est plus un problème : styles.py lui
        # donne désormais une largeur/hauteur fixe de 3px (au lieu de 0),
        # donc plus d'espace vide imprévisible ni de superposition.
        gtk_settings = Gtk.Settings.get_default()
        if gtk_settings:
            gtk_settings.set_property("gtk-overlay-scrolling", False)
            gtk_settings.set_property("gtk-enable-animations", False)

        # Catalogue de langue — bundlé DANS le paquet lui-même
        # (i18n_defaults/), lu directement à cet emplacement (aucune copie
        # vers le dossier de travail) : chargé dès maintenant pour que la
        # page de configuration ci-dessous (t()/tf()) s'affiche déjà dans
        # la bonne langue, même au tout premier lancement. Une fois le
        # dossier de travail validé, _on_work_dir_confirmed recharge
        # uniquement la langue réellement enregistrée par l'utilisateur
        # (load_language) — LANGUES_DIR lui-même ne change jamais.
        i18n.init_default_catalog()
        i18n.load_language(i18n.AUTO_LANGUAGE)  # langue du système, anglais si absente

        # Conditions d'utilisation : TOUTE PREMIÈRE interface montrée, avant la page de configuration / dossier de travail.
        last_wd = read_env_overrides().get("work_dir") or get_last_work_dir()   # .env : work_dir actif = prioritaire
        self._after_terms_accepted(app, last_wd)   # démarrage direct : plus d'écran de conditions bloquant

    def _after_terms_accepted(self, app, last_wd: str):
        """Suite du démarrage une fois les conditions d'utilisation acceptées."""
        # Dossier de travail : PREMIÈRE action APRÈS les conditions d'utilisation, avant tout
        # le reste. Tant qu'il n'est pas connu, aucune DB ne peut être
        # ouverte : pas d'écran de démarrage séparé/simplifié — c'est
        # directement la page de configuration COMPLÈTE (SettingsDialog, la
        # même qu'ensuite depuis l'engrenage ⚙) qui s'affiche, à CHAQUE
        # démarrage, avec le dossier de travail en tout premier groupe et en
        # priorité absolue (voir widgets/settings_dialog.py : les champs
        # dérivés — DB, logs, plugins, modèles IA — se resynchronisent en
        # direct dès que ce champ change). Rien d'autre (fenêtre principale,
        # accès DB en dehors de celui ci-dessous) n'est construit tant
        # qu'elle n'a pas été validée.
        #
        # IMPORTANT — ordre : apply_work_dir(last_wd) DOIT être appelé AVANT
        # load_config() ci-dessous. Sans ça, load_config() (qui sert à
        # pré-remplir cette page avec "la config déjà en DB") interrogerait
        # encore l'emplacement par défaut (GS_ROOT_DIR/db/...) au lieu de la
        # base du dossier de travail réellement mémorisé la dernière fois —
        # incohérent dès que ce dossier n'est pas le dossier par défaut
        # (ex. volume externe). apply_work_dir() ne fait qu'aligner les
        # chemins dérivés sur ce dossier ; il est réappliqué (idempotent)
        # une fois le formulaire validé, avec le dossier éventuellement
        # changé entre-temps — voir _on_startup_settings_saved.
        # Le dossier de travail mémorisé peut ne plus exister (volume/clé
        # USB débranché, dossier déplacé ou supprimé depuis) : `last_wd`
        # non vide ne veut PAS dire "trouvable". Priorité absolue au
        # dossier de travail — tant qu'il n'est pas confirmé PRÉSENT sur le
        # disque, on ne lit (load_config) ni n'écrit (apply_work_dir →
        # _init_db mkdir) RIEN automatiquement, pour ne jamais fabriquer en
        # silence une base/arborescence à un emplacement fantôme.
        work_dir_found = bool(last_wd) and Path(last_wd).is_dir()
        if work_dir_found:
            apply_work_dir(last_wd)
            pre_config = load_config()
            pre_config.setdefault('work_dir', last_wd)
        else:
            pre_config = {}
            if last_wd:
                # On pré-remplit quand même le champ avec l'ancien chemin
                # (pour que le client puisse remonter le volume ou corriger
                # le chemin), sans jamais charger/écrire sa config tant
                # qu'il n'a pas été revalidé.
                pre_config['work_dir'] = last_wd
                global_log(tf("app/core.py:log:304:27", last_wd))
        self._work_dir_configured = work_dir_found
        # Démarrage direct : la configuration enregistrée (ou par défaut) est validée d'office, sans page bloquante.
        if not work_dir_found:
            pre_config.pop('work_dir', None)
        self._on_startup_settings_saved(pre_config)

    def _on_startup_settings_saved(self, config: dict):
        """Callback de la page de configuration affichée au démarrage (la
        même SettingsDialog complète qu'ensuite depuis ⚙) : persiste le
        dossier de travail (priorité absolue) et tous les autres champs du
        formulaire, puis initialise l'application."""
        from ..database import save_config as db_save_config
        work_dir = (config.get('work_dir') or '').strip() or str(GS_ROOT_DIR)
        if not save_last_work_dir(work_dir):   # verrou impossible à lever : retour au dossier par défaut (~/Gykhamine)
            work_dir = str(GS_ROOT_DIR)
            save_last_work_dir(work_dir)
        self._work_dir_configured = True
        apply_work_dir(work_dir)  # initialise les chemins dérivés avant save_config
        db_save_config(config)
        if getattr(self, "_startup_host_win", None) is not None:
            self._startup_host_win.destroy()
            self._startup_host_win = None
        self._on_work_dir_confirmed(work_dir)

    def _on_work_dir_confirmed(self, work_dir: str):
        apply_work_dir(work_dir)
        self.config = load_config()
        save_config(self.config)
        from ..live_restore import restaurer   # système live : jeton git, config et daemon.json de Docker remis en place depuis le dossier de travail
        restaurer(self.config)
        if self.config.get("bluetooth_couper_demarrage", True):   # à CHAQUE démarrage (live ou machine installée) : le Bluetooth actif est coupé en tâche de fond (sécurité) ; réglage = false pour le laisser tel quel
            from ..bluetooth_garde import demarrer
            demarrer()
        # Recharge la langue enregistrée par l'utilisateur (i18n_defaults/
        # ne dépend pas du dossier de travail, rien à reconnecter ici),
        # AVANT de construire la moindre fenêtre : tous les t("clé")
        # appelés ensuite (fenêtre principale incluse) doivent déjà lire
        # le bon catalogue.
        i18n.load_language(self.config.get("language", i18n.AUTO_LANGUAGE))
        i18n.set_show_keys(self.config.get("i18n_show_keys", False))
        # Conditions d'utilisation déjà acceptées en tout premier dans _on_activate — rien à refaire ici.
        self._build_main_window(self)

    def _build_header_panel(self, header):
        """Bouton-panneau à côté du logo : ouvre la liste de toutes les actions de l'en-tête (libellés i18n)."""
        from ..ui_icons import resolve
        pop = Gtk.Popover(); col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        for icon, key, cb, css in (
            (None, "app/core.py:mon_profil", self._open_profil, None),
            ("folder-open-symbolic", "app.py:166:37", self._open_project_dialog, "suggested-action"),
            ("document-new-symbolic", "app/core.py:423:42", self._open_new_project_dialog, None),
            ("folder-new-symbolic", "app/core.py:creer_dossier", self._open_new_folder_project_dialog, None),
            ("application-x-addon-symbolic", "app/core.py:creer_extension", self._open_new_extension_dialog, None),
            ("applications-engineering-symbolic", "app/core.py:creer_plugin", self._open_new_plugin_dialog, None),
            ("application-x-addon-symbolic", "app/core.py:creer_extension_serena", self._open_new_serena_extension_dialog, None),
            ("phone-symbolic", "app/core.py:creer_app_mobile", self._open_new_mobile_dialog, None),
            ("folder-download-symbolic", "app/core.py:installer_extension_serena", self._open_install_serena_extension_dialog, None),
            (None, "app/core.py:gerer_extensions_serena", self._open_manage_serena_extensions_dialog, None),
            (None, "app/core.py:preparer_deploy_hub", self._preparer_deploy_hub, None),
            ("software-update-available-symbolic", "app/core.py:maj_plugins_extensions", self._open_addon_update_dialog, None),
            ("edit-copy-symbolic", "app.py:172:36", self._open_clone_dialog, None),
            ("folder-open-symbolic", "app.py:107:47", self._open_gyboard_dialog, None),
            ("document-save-symbolic", "app.py:113:47", self._save_to_gyboard, None),
            ("package-x-generic-symbolic", "app.py:119:49", self._export_project_as_gyboard, None),
            ("system-software-install-symbolic", "app/core.py:ouvrir_rpm", self._open_rpm_dialog, None),
            ("applications-engineering-symbolic", "app/core.py:maintenance_rpm", self._open_rpm_maintenance, None),
            ("video-display-symbolic", "app/core.py:projet_gtk", self._open_projet_gtk_config, None),
            ("folder-download-symbolic", "app/core.py:serena_hub", self._open_serena_hub, None),
            ("software-update-available-symbolic", "app/core.py:maj_serena", self._open_serena_update, None)):   # mise à jour de Serena : visible pour tous (live compris), un clic
            txt = t(key); row = Gtk.Button(css_classes=["flat"] + ([css] if css else []))
            rb = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            if icon: rb.append(Gtk.Image.new_from_icon_name(icon))   # pas d'icône : du texte seul
            rb.append(Gtk.Label(label=txt, xalign=0, hexpand=True, ellipsize=3, max_width_chars=34))
            row.set_child(rb); row.set_tooltip_text(txt)
            row.connect("clicked", lambda b, c=cb: (pop.popdown(), c(b))); col.append(row)
        col.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))
        tools = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)  # compteur de tokens + taille du texte
        tools.append(self.token_counter); tools.append(zoom_control()); col.append(tools)
        sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sc.set_propagate_natural_width(True); sc.set_propagate_natural_height(True)
        sc.set_min_content_width(240); sc.set_min_content_height(60); sc.set_max_content_height(480); sc.set_child(col)
        pop.set_child(sc)
        # Navigateur intégré : reste à côté du logo (navigation interface principale <-> navigateur), jamais dans le panneau.
        btn_web = Gtk.Button(icon_name="applications-internet-symbolic", css_classes=["flat"])
        btn_web.set_tooltip_text(t("app/core.py:400:42")); btn_web.connect("clicked", self._open_embedded_browser)
        header.pack_start(btn_web)
        # Interface GTK du projet (projet_gtk.py) : visible seulement si le projet en a une ; même bascule que le navigateur.
        self._btn_projet_gtk = Gtk.Button(icon_name="video-display-symbolic", css_classes=["flat"], visible=False)
        self._btn_projet_gtk.set_tooltip_text(t("app/core.py:projet_gtk_btn")); self._btn_projet_gtk.connect("clicked", self._projet_gtk_bouton)
        header.pack_start(self._btn_projet_gtk)
        # Même interface lancée À PART (programme normal, processus séparé) : le bouton précédent l'intègre à la fenêtre.
        self._btn_projet_gtk_sep = Gtk.Button(icon_name="window-new-symbolic", css_classes=["flat"], visible=False)
        self._btn_projet_gtk_sep.set_tooltip_text(t("app/core.py:projet_gtk_sep_btn")); self._btn_projet_gtk_sep.connect("clicked", self._projet_gtk_lancer_separe)
        header.pack_start(self._btn_projet_gtk_sep)
        icon, tip = resolve("hdr_panel")
        mb = Gtk.MenuButton(popover=pop, icon_name=icon, css_classes=["flat"]); mb.set_tooltip_text(tip)
        header.pack_start(mb)

    def _build_main_window(self, app):
        # 2. Fenêtre principale
        self.win = Adw.ApplicationWindow(application=app)
        self.win._gy_stack_exempt = True
        self.win.set_title(t("app.py:67:28"))
        self.win.set_default_size(1440, 860)

        # 3. Structure
        self.toast_overlay = Adw.ToastOverlay()
        main_box = ResponsiveRoot(orientation=Gtk.Orientation.VERTICAL)

        # 4. Header Bar
        header = Adw.HeaderBar()
        logo_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        # Le logo EST le bouton Accueil : réduit le dialogue affiché et revient à l'interface principale.
        btn_home = Gtk.Button(css_classes=["flat"])
        btn_home.set_tooltip_text(t("app/core.py:333:35"))
        btn_home.connect("clicked", self._go_home)

        if LOGO_PATH.exists():
            try:
                from PIL import Image as PilImage
                pil_logo = PilImage.open(str(LOGO_PATH)).convert("RGBA")
                # 32×32 px : taille standard pour une headerbar Adwaita (≈46 px de haut)
                pil_logo = pil_logo.resize((32, 32), PilImage.LANCZOS)
                tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                tmp_name = tmp.name
                tmp.close()
                pil_logo.save(tmp_name, format="PNG")
                logo_picture = Gtk.Picture.new_for_filename(tmp_name)
                logo_picture.set_size_request(-1, -1)
                logo_picture.set_hexpand(False)
                logo_picture.set_vexpand(False)
                logo_picture.set_content_fit(Gtk.ContentFit.CONTAIN)
                btn_home.set_child(logo_picture)
            except Exception:
                btn_home.set_child(Gtk.Image.new_from_icon_name("go-home-symbolic"))
        else:
            btn_home.set_child(Gtk.Image.new_from_icon_name("go-home-symbolic"))
        # Photo de profil à l'extrême gauche, avant le logo : ouvre « Mon profil ».
        self._avatar = Adw.Avatar(size=28, show_initials=True)
        btn_profil = Gtk.Button(child=self._avatar, css_classes=["flat", "circular"], tooltip_text=t("app/core.py:mon_profil"))
        btn_profil.connect("clicked", self._open_profil)
        header.pack_start(btn_profil)
        self._maj_avatar()
        header.pack_start(btn_home)  # coin : photo, logo, puis bouton-panneau
        from .. import blackops   # serveur Black Ops : un bouton juste après le logo (Lancer, Configurer, Redémarrer, Arrêter), démarrage auto avec Serena
        from ..widgets.blackops_menu import BlackOpsMenu
        self._blackops = BlackOpsMenu(lambda: self.win, lambda: self.config, self._show_toast)
        header.pack_start(self._blackops.button)
        GLib.timeout_add(3000, lambda: (self._blackops.demarrage_auto(), False)[1])   # après l'affichage de la fenêtre : jamais de ralentissement au démarrage
        self.connect("shutdown", lambda *_: blackops.arreter(2.0))
        blackops.suivre_source(self.config)

        # Voyant mainteneur/production = BORDURE du bouton logo (styles.py : .gy-logo-*). Rouge = système
        # persistant du mainteneur (aucune restriction) ; vert = live (utilisateur final).
        from ..gy_machine import is_live_system
        _live = is_live_system()
        btn_home.add_css_class("gy-logo-production" if _live else "gy-logo-maintainer")
        btn_home.set_tooltip_text(
            btn_home.get_tooltip_text() + "\n" + (t("app/core.py:g:404:12") if _live else t("app/core.py:g:404:76")))

        header.set_title_widget(Gtk.Box())  # titre vide : rien d'autre dans l'en-tête


        # Panel toggle buttons
        # Boutons Explorateur/Panneau de contrôle/Terminal/Paramètres retirés
        # d'ici : ils faisaient doublon avec les boutons équivalents de la
        # barre d'activité (widgets/activity_bar.py, ajoutée depuis), qui
        # reste visible en permanence sur le bord gauche. Un seul jeu de
        # boutons pour ces actions, plus de doublon entre headerbar et
        # barre d'activité.
        self.btn_toggle_left = None


        self.btn_toggle_terminal = None

        # §correctif « interface toujours maximisée » : le bouton
        # bascule plein écran est retiré — le patch global (config.
        # install_global_maximize_patch) place déjà la fenêtre à l'état
        # maximisé (jamais en plein écran natif) à la construction/au
        # realize, et plus aucun chemin de l'app ne doit permettre d'en
        # sortir (voir _setup_keyboard_shortcuts et
        # plugin_api_server.py::/ui/fullscreen).

        self.btn_toggle_right = None

        # Compteur de tokens IA — consommation persistante (survit à la
        # fermeture de l'app), réinitialisation configurable (heure/jour/
        # semaine/mois/jamais) via son propre popover.
        self.token_counter = TokenCounterWidget(get_config=lambda: self.config, get_control_panel=lambda: getattr(self, "control_panel", None))
        self._build_header_panel(header)  # tous les anciens boutons de l'en-tête : un seul panneau

        # Bouton ⚙ Paramètres retiré d'ici : doublon avec le bouton ⚙ de la
        # barre d'activité (on_settings=self._open_settings, tout en bas).

        # Corrige le survol figé sur plusieurs boutons de la barre d'en-tête
        # à la fois (Ouvrir/Cloner/IP-QR/WiFi...) — voir config.fix_stuck_hover.
        from ..config import fix_stuck_hover
        fix_stuck_hover(header)

        self._main_header = header
        main_box.append(MinZero(header))  # minimum de largeur nul : jamais plus large que l'écran (portrait)

        # Bandeau non-bloquant : reste affiché tant que l'utilisateur n'a
        # jamais explicitement choisi de dossier de travail depuis les
        # Paramètres (self._work_dir_configured, posé dans _on_activate).
        # Remplace l'ancien dialogue modal de premier lancement — l'appli
        # démarre sur GS_ROOT_DIR par défaut sans jamais bloquer l'affichage
        # de la fenêtre principale.
        self.workdir_banner = Adw.Banner(
            title=t("app.py:workdir_banner:title"),
            button_label=t("app.py:workdir_banner:button"),
        )
        self.workdir_banner.connect("button-clicked", self._open_settings)
        self.workdir_banner.set_revealed(not getattr(self, "_work_dir_configured", True))
        main_box.append(self.workdir_banner)

        # 5. Main panels
        # § correctif proportions terminal (demandé) : l'explorateur de
        # fichiers (self.file_panel) doit occuper toute la hauteur de la
        # fenêtre et rester STRICTEMENT non-influençable par le terminal —
        # ni sa largeur, ni sa hauteur ne doivent bouger quand le terminal
        # s'ouvre/se ferme ou se redimensionne. self.main_paned sépare donc
        # désormais l'explorateur (start_child, pleine hauteur) du RESTE de
        # l'espace de travail (end_child = self.outer_paned, construit plus
        # bas), au lieu de séparer l'explorateur du seul éditeur : c'est
        # self.outer_paned (vertical, éditeur/console au-dessus, terminal en
        # dessous) qui vit maintenant À L'INTÉRIEUR de main_paned, à droite
        # de l'explorateur — pas l'inverse comme avant. Ainsi le terminal
        # peut aller jusqu'au bord droit de l'écran (sous l'éditeur, le
        # panneau de contrôle/IA et la PluginActivityBar), mais sa limite à
        # gauche est strictement celle de l'éditeur de blocs : il ne peut
        # jamais déborder sur l'explorateur de fichiers, qui reste toujours
        # pleine hauteur.
        self.main_paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self.main_paned.set_vexpand(True)
        self.main_paned.set_hexpand(True)
        free_paned(self.main_paned)
        self.main_paned.set_resize_start_child(False)  # l'explorateur garde sa propre largeur (270) au pivotement ; l'éditeur prend le reste

        self.file_panel = FilePanel(self._on_file_selected, self._open_recent_entry, self._on_file_created, self._on_file_imported,
                                     event_cb=self.event_bus.emit, on_forget_project=self._forget_project,
                                     on_update_project=self._open_project_update_dialog,
                                     on_file_deleted=self._go_home,
                                     on_open_workdir_project=self._open_workdir_project_dialog,
                                     on_open_in_editor=self._open_in_ide)   # livre des docstrings / fiche : ouverture À LA LIGNE, bloc précis sélectionné (goto_line)
        self.main_paned.set_start_child(RigidPane(self.file_panel))
        self.main_paned.set_position(270)

        self.content_paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        free_paned(self.content_paned)

        # Logger
        register_logger(lambda msg: self.terminal_panel._log(msg))

        self.ai_engine = BlockAIEngine(
            config_getter=lambda: self.config,
            log_callback=lambda msg: self.terminal_panel._log(msg)
        )

        self.editor_view = BlockEditorView(
            self._show_toast,
            self._run_python_file,
            get_config_cb=lambda: self.config,
            ai_engine=self.ai_engine,
            status_update_cb=self._update_status_bar,
            refresh_explorer_cb=lambda: self.file_panel._refresh_tree_idle(),
            get_project_root_cb=lambda: self.project_root,
            event_cb=self.event_bus.emit
        )
        self.content_paned.set_start_child(RigidPane(self.editor_view))
        self.editor_view.set_hexpand(True)   # l'éditeur prend tout l'espace à droite
        self.editor_view.deplacer_barre_vers(self.file_panel)   # boutons en haut de la sidebar
        self.content_paned.set_position(680)

        self.terminal_panel = TerminalPanel(
            get_project_root=lambda: self.project_root,
            get_config=lambda: self.config,
            show_toast=self._show_toast,
            on_open_console=self._open_console_dialog
        )

        self.control_panel = ControlPanel(
            get_project_root=lambda: self.project_root,
            get_config=lambda: self.config,
            show_toast=self._show_toast,
            terminal_panel=self.terminal_panel,
            on_export_gyboard=self._export_project_as_gyboard,
            on_open_gyboard=self._open_gyboard_dialog,
            on_save_gyboard=self._save_to_gyboard,
            on_recent_changed=lambda: self.file_panel._load_recent_projects(self.config),
            on_open_in_editor=self._open_in_ide,
            on_load_project=self._load_project,
            ai_engine=self.ai_engine,
            on_show_ip_qr=self._show_ip_qr_dialog,
            on_open_wifi=self._open_wifi_dialog,
            on_open_dashboard=self._open_project_dashboard,
            on_open_update=self._open_update_dialog,
            on_open_crypto=self._open_crypto_dialog,
            on_open_console=self._open_console_dialog,
            on_open_wallpaper=self._open_wallpaper_slideshow,
            on_reveal_terminal=self._reveal_terminal_from_panel,
        )
        self.control_panel.app_principale = self   # mise à jour par zip depuis le serveur de fichiers

        self.ctrl_scroll = Gtk.ScrolledWindow()
        # Scroll horizontal désactivé (le contenu doit toujours occuper toute la
        # largeur du viewport, jamais déborder latéralement) ; scroll vertical
        # automatique.
        self.ctrl_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.ctrl_scroll.set_hexpand(True)
        self.ctrl_scroll.set_vexpand(True)
        self.ctrl_scroll.set_child(self.control_panel)

        # Barre de recherche de bouton : placée AU-DESSUS du ScrolledWindow
        # (donc en dehors de la zone qui défile) pour rester accessible en
        # permanence, même après avoir fait défiler tout en bas de la longue
        # liste de boutons du panneau de contrôle.
        # ctrl_container est sorti du content_paned — il sera placé directement
        # dans editor_row (voir plus bas) pour que sa zone soit strictement
        # séparée de l'éditeur et de la PluginActivityBar : chacun sa colonne,
        # aucun débordement possible entre voisins.
        self.ctrl_container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.ctrl_container.append(self.control_panel.build_search_bar())
        self.ctrl_container.append(self.control_panel.get_search_revealer())
        self.ctrl_container.append(self.ctrl_scroll)
        # Page pleine largeur du canal stack (comme le navigateur intégré),
        # plus une colonne étroite en permanence à côté de l'éditeur — voir
        # _main_stack.add_named(..., "controlpanel") plus bas et
        # app/shell.py::_toggle_right_panel.
        self.ctrl_container.set_hexpand(True)
        self.ctrl_container.set_overflow(Gtk.Overflow.HIDDEN)
        self.ctrl_container.set_vexpand(True)
        # Réduire du panneau de contrôle : même barre que les dialogues (config.build_window_bar) ;
        # Réduire = barre des réduits + retour à l'IDE (page conservée). Plus de bouton Fermer.
        _cp_bar = build_window_bar()
        install_minimize_button(self.ctrl_container, _cp_bar, t("app/core.py:g:634:62"))
        self.ctrl_container._gy_stack_slot = self.ctrl_container
        self.ctrl_container._gy_close = lambda *_: None
        self.ctrl_container.prepend(_cp_bar)

        # Barre d'activité (façon VS Code) : colonne d'icônes fixe sur le
        # bord gauche, donnant un accès direct aux constructeurs no-code
        # jusqu'ici enfouis dans le control panel — voir widgets/activity_bar.py.
        self.activity_bar = ActivityBar(
            self.control_panel,
            on_toggle_explorer=self._toggle_left_panel,
            on_toggle_panel=self._toggle_right_panel,
            on_toggle_terminal=self._terminal_shortcut,
            on_settings=self._open_settings,
            on_notebook=self._open_native_notebook,
            on_presentations=self._open_presentations,
            on_autonomy=self._open_autonomy,
            on_manuel=self._open_manuel,
        )

        # ── editor_row : éditeur de blocs + panneau de contrôle/IA +
        # PluginActivityBar, CÔTE À CÔTE — mais SANS l'explorateur de
        # fichiers (self.file_panel), qui vit désormais en dehors, dans
        # self.main_paned (voir plus bas). C'est cette rangée, et elle
        # seule, qu'englobe self.outer_paned au-dessus du terminal : le
        # terminal reçoit ainsi toute sa largeur (éditeur + panneau de
        # contrôle/IA + PluginActivityBar, jusqu'au bord droit de la
        # fenêtre) mais jamais celle de l'explorateur, qui reste à
        # l'extérieur de ce Paned vertical, donc totalement non-influencé
        # par l'ouverture/fermeture ou le redimensionnement du terminal.
        editor_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        editor_row.set_hexpand(True)
        editor_row.set_vexpand(True)
        # Filet de sécurité : aucun panneau (éditeur, panneau de contrôle,
        # PluginActivityBar) ne doit jamais déborder de la fenêtre, même
        # transitoirement pendant un redimensionnement.
        editor_row.set_overflow(Gtk.Overflow.HIDDEN)
        editor_row.append(self.content_paned)
        self.content_paned.set_hexpand(True)

        # ── Control Panel ────────────────────────────────────────────
        # Ne vit plus dans editor_row : trop à l'étroit dans une colonne
        # fixe à côté de l'éditeur pour le nombre de cartes qu'il contient
        # (§20/09/2026 — cartes en matrice). Bascule désormais en page
        # pleine largeur du canal stack, comme le navigateur intégré — voir
        # self._main_stack.add_named(self.ctrl_container, "controlpanel")
        # plus bas et app/shell.py::_toggle_right_panel.

        # ── PluginActivityBar — extrême droite ────────────────────────
        self.activity_bar_right = PluginActivityBar(
            self.control_panel,
            on_toggle_api_enabled=self._toggle_plugin_api_enabled,
            on_open_api_config=self._open_plugin_api_config_dialog,
            on_toggle_update_enabled=self._toggle_project_update_enabled,
            on_open_update_config=self._open_project_update_config_dialog)
        self.activity_bar_right.set_hexpand(False)
        self.control_panel.register_plugin_bar(self.activity_bar_right)
        editor_row.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
        editor_row.append(self.activity_bar_right)

        # ── outer_paned : editor_row (éditeur, panneau de contrôle/IA,
        # PluginActivityBar — PAS l'explorateur) au-dessus, terminal en
        # dessous. Le terminal reçoit ainsi toujours toute la largeur
        # d'editor_row, bord à bord jusqu'à droite, quel que soit l'état
        # d'affichage du panneau de contrôle/IA ou de la PluginActivityBar,
        # mais sa limite à gauche s'arrête strictement à editor_row (donc à
        # l'éditeur de blocs) sans jamais mordre sur l'explorateur.
        self.outer_paned = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL)
        self.outer_paned.set_vexpand(True)
        self.outer_paned.set_hexpand(True)
        # Poignée large (facile à attraper à la souris) : le terminal reste
        # redimensionnable à la souris une fois ouvert, en plus de la
        # hauteur d'ouverture calculée automatiquement (voir
        # app/shell.py::_toggle_terminal_panel) — rien ici n'empêche ni ne
        # remplace le glisser-déposer natif du diviseur.
        self.outer_paned.set_wide_handle(True)
        free_paned(self.outer_paned)
        self.outer_paned.set_start_child(RigidPane(editor_row))
        # Construction paresseuse : le terminal n'est pas ajouté au paned
        # au démarrage (un Gtk.Paned alloue l'espace de ses deux enfants
        # même si l'un est set_visible(False), causant des redessins
        # parasites au redimensionnement). Il sera inséré au premier toggle.
        # Le placeholder à hauteur 0 garantit qu'au démarrage rien ne
        # trahit visuellement la présence du terminal (pas de poignée
        # visible, pas d'espace réservé) tant qu'on n'a pas cliqué sur le
        # bouton/F12.
        _term_placeholder = Gtk.Box()
        _term_placeholder.set_size_request(-1, 0)
        self.outer_paned.set_end_child(_term_placeholder)
        self.outer_paned.set_position(10000)
        self._terminal_inserted = False

        # Aucun plafond : le diviseur va de 0 à 100 % (restructuration libre).

        # ── main_paned : explorateur (start_child, pleine hauteur, non
        # influençable par le terminal) + outer_paned (end_child = éditeur/
        # console au-dessus, terminal en dessous). Ouvrir/fermer ou
        # redimensionner le terminal ne change donc que la répartition
        # verticale À L'INTÉRIEUR d'outer_paned ; la largeur ET la hauteur
        # de l'explorateur, elles, ne bougent jamais.
        self.main_paned.set_end_child(RigidPane(self.outer_paned))
        self.main_paned.set_hexpand(True)

        # ── root_row : self.activity_bar (72px, pleine hauteur) + le reste
        # (main_paned = explorateur | outer_paned) — même disposition que la
        # colonne d'icônes de VS Code, qui reste visible à gauche du panneau
        # Terminal plutôt que d'être recouverte par lui.
        root_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        root_row.set_hexpand(True)
        root_row.set_vexpand(True)
        root_row.set_overflow(Gtk.Overflow.HIDDEN)
        root_row.append(self.activity_bar)
        root_row.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
        root_row.append(self.main_paned)
        # ── Gtk.Stack : vue IDE ↔ navigateur intégré ─────────────────
        self._main_stack = Gtk.Stack()
        self._main_stack.set_hexpand(True)
        self._main_stack.set_vexpand(True)
        self._main_stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self._main_stack.set_transition_duration(120)
        self._main_stack.add_named(root_row, "ide")

        self.embedded_browser = EmbeddedBrowser(
            get_config=lambda: self.config,
            get_active_urls=lambda: (
                self.control_panel._detect_active_urls()
                if hasattr(self, "control_panel") else []
            ),
            on_fullscreen=self._on_browser_fullscreen,
            get_project_root=lambda: self.project_root,
        )
        self._main_stack.add_named(self.embedded_browser, "browser")
        self._settings_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True, vexpand=True)
        self._main_stack.add_named(self._settings_box, "settings")
        self._main_stack.add_named(self.ctrl_container, "controlpanel")
        # Largeur non homogène : seule la page affichée compte (le navigateur, les réglages ou le panneau de
        # contrôle, cachés, n'imposaient leur largeur minimale qu'à cause de l'homogénéité).
        self._main_stack.set_hhomogeneous(False)
        _stack_wrap = MinZero(self._main_stack)
        _stack_wrap.set_hexpand(True); _stack_wrap.set_vexpand(True)
        # Bouton flottant plein écran de l'interface GTK du projet : collé au bord gauche, déplaçable de haut en bas seulement (coin_discret).
        _stack_overlay = Gtk.Overlay(hexpand=True, vexpand=True); _stack_overlay.set_child(_stack_wrap)
        self._btn_gtk_fs = Gtk.Button(icon_name="view-fullscreen-symbolic", css_classes=["osd", "circular"], halign=Gtk.Align.START,
                                      valign=Gtk.Align.START, margin_top=0, margin_bottom=0, margin_start=0, margin_end=0, visible=False)
        self._btn_gtk_fs.connect("clicked", self._projet_gtk_bascule_fs)
        _stack_overlay.add_overlay(self._btn_gtk_fs)
        from ..coin_discret import rendre_discret
        rendre_discret(self._btn_gtk_fs)
        self._main_stack.connect("notify::visible-child-name", self._projet_gtk_sync)
        main_box.append(_stack_overlay)
        GLib.idle_add(self._init_stack_host)

        # 6. Status Bar
        self.status_bar = self._build_status_bar()
        self._status_sep = Gtk.Separator()
        main_box.append(self._status_sep)
        main_box.append(MinZero(self.status_bar))

        self.toast_overlay.set_child(main_box)
        from ..splash_logo import envelopper   # animation de démarrage (logo qui zoome puis disparaît) : calque non bloquant, une fois par lancement
        self.win.set_content(envelopper(self.toast_overlay, LOGO_PATH))
        self._apply_theme()

        # Panel states
        # Par défaut : seuls l'explorateur de fichiers et l'éditeur de blocs sont visibles.
        # Le terminal et la console (panneau de contrôle) sont repliés au démarrage ;
        # l'utilisateur les rouvre via ☰/⚙/🖥 ou F8/F9/F12.
        # right_visible : reflète maintenant si la page "controlpanel" du
        # canal stack est affichée (plus une colonne repliable) — False par
        # défaut, comme "browser"/"settings", puisque "ide" est déjà la page
        # affichée au démarrage (voir _main_stack.add_named plus haut).
        self.left_visible, self.right_visible, self.terminal_visible = True, False, False
        self._left_pos, self._right_pos = 320, 800
        # Hauteur (px) du panneau terminal — voir _toggle_terminal_panel
        # (app/shell.py) : appliquée dynamiquement depuis la hauteur réelle
        # du Paned à chaque ouverture, jamais comme position absolue fixe
        # (qui se faisait plafonner à 0 par GTK sur les fenêtres pas assez
        # hautes — bug signalé le 22/09/2026).
        # None tant que l'utilisateur n'a jamais fermé le terminal lui-même
        # (donc jamais redimensionné) : la toute première ouverture prend
        # 70% de la hauteur disponible plutôt qu'une valeur fixe en pixels
        # (70px de haut ne laissait quasiment rien voir — signalé 25/09/2026) ;
        # dès la première fermeture, la hauteur réellement utilisée est
        # mémorisée ici et reprise telle quelle aux ouvertures suivantes.
        self._terminal_height = None
        self._responsive_bucket = None
        self._left_hidden_by_responsive = False
        self._reflow = Reflow(self._reflow_targets)  # réorganisation automatique en portrait (widgets/responsive.py)
        self._main_stack.connect("notify::visible-child", lambda *_: self._reflow.kick())
        main_box.on_resize = self._on_window_resize

        # Suivi du livrable .gyboard courant (si le projet ouvert vient d'un .gyboard)
        self._gyboard_source_path = None   # le fichier .gyboard d'origine
        self._gyboard_workdir = None       # le dossier d'extraction en mémoire (RAM si possible)
        self._gyboard_password = ""        # mot de passe du .gyboard ouvert (jamais persisté), réutilisé pour que save/autosave conservent le chiffrement
        self._gyboard_autosave_busy = False

        # Sauvegarde automatique du .gyboard ouvert, toutes les 60 secondes
        GLib.timeout_add_seconds(60, self._autosave_gyboard_tick)

        # (panneau de contrôle déjà replié par défaut — page "controlpanel"
        # du canal stack non affichée tant qu'on ne bascule pas dessus)

        # 7. Keyboard shortcuts
        self._setup_keyboard_shortcuts()

        # 8. Show window first
        self.win.present()
        # §correctif « interface toujours maximisée » : géré globalement
        # par install_global_maximize_patch() — guard notify::maximized
        # sur TOUTES les Gtk.Window. Guard ponctuel ci-dessous supprimé.
        # 9. Load startup project + last file in background
        def _load_startup_project():
            # RÈGLE : au démarrage, le tout dernier projet travaillé doit se recharger
            # automatiquement, SANS que l'utilisateur ait besoin d'aller le rechercher
            # dans "Récents" — peu importe que ce soit un dossier, un .gyboard, ou
            # n'importe quel autre type ouvert via _open_recent_entry. On ne se fie
            # plus seulement à last_project/last_gyboard_path (qui peuvent être vides
            # ou périmés, ex. config restaurée d'une ancienne install) : ces deux clés
            # ne sont qu'un raccourci pour le cas normal, avec la liste "Récents" (déjà
            # triée du plus récent au plus ancien, et déjà filtrée sur ce qui existe
            # encore sur le disque) comme filet de sécurité qui garantit qu'il y a
            # toujours quelque chose à rouvrir tant que la liste n'est pas vide.
            last_gyboard = self.config.get("last_gyboard_path", "")
            last = self.config.get("last_project", "")
            opened = False
            # état lu AVANT toute ouverture (qui l'écrase) ; une mise à jour ou installation plus récente désigne le projet à rouvrir
            last_gyboard, last = self._preparer_reprise(last_gyboard, last)
            if last_gyboard and Path(last_gyboard).is_file():
                self._open_gyboard_file(Path(last_gyboard), silent=True)
                opened = True
            elif last and Path(last).is_dir():
                self._open_project_path(Path(last), silent=True)
                opened = True

            if not opened:
                for proj_path in get_recent_projects(self.config):
                    self._open_recent_entry(Path(proj_path), silent=True)
                    opened = True
                    break

            if not opened and len(sys.argv) > 1 and Path(sys.argv[1]).exists():
                self._open_project_path(Path(sys.argv[1]), silent=True)

            self._terminer_reprise()   # dernier fichier + rappel de la dernière mise à jour / installation

            self._projet_gtk_retenu = None if self.control_panel._depot_eteint() else self.project_root   # web éteint : pas d'attente ; son interface GTK automatique attend la première connexion web (QR d'abord)
            self._projet_gtk_verifier_demarrage()   # projet GTK à lancement automatique : vérifié aussi au démarrage

            GLib.idle_add(self.file_panel._load_recent_projects, self.config)
            # page Serena (QR codes) affichée au démarrage, une fois le projet rouvert
            GLib.idle_add(lambda: self.control_panel._open_file_server_window() and False)

        GLib.idle_add(_load_startup_project)
        threading.Thread(target=self._autoconnect_wifi_startup, daemon=True).start()
        from .. import wifi_surveillance   # ensuite : surveille en continu l'arrivée d'un réseau Wi-Fi mémorisé
        wifi_surveillance.demarrer(self)
        from .. import serena_veille   # surveille le dépôt GitHub de Serena et signale toute mise à jour disponible (réglages serena_veille_*)
        self._veille_serena = serena_veille.demarrer(self, self._veille_serena_signal, self._veille_serena_forcee, self._veille_serena_occupe)
        from .. import automation   # automatisation de démarrage (éditeur no-code) : script généré, lancé une fois la fenêtre prête
        GLib.timeout_add_seconds(3, lambda: automation.startup(self) or False)
        GLib.timeout_add_seconds(4, self.control_panel._depot_reprendre)   # serveur de fichiers actif avant le redémarrage : repris

        # ── API backend pour plugins avancés ──────────────────────────
        # Activation persistée séparément du mode d'exposition : le toggle
        # de la PluginActivityBar (bord droit) commande uniquement
        # "plugin_api_enabled" — le serveur ne démarre pas du tout si False,
        # quel que soit "plugin_api_mode" déjà enregistré. Le mode se
        # choisit dans la modale « Configurer l'API plugins » (bouton ⚙️ de
        # la même barre), voir _open_plugin_api_config_dialog ci-dessous.
        acces_interne(self)   # pont « import serena » : ouvert dès le démarrage, aussi pour les scripts lancés à la main
        self.plugin_api_server = PluginAPIServer(
            self, token=self.config.get("plugin_api_token", ""))
        if self.config.get("plugin_api_enabled", False):
            self.plugin_api_server.start(mode=self.config.get("plugin_api_mode", "local"))

        # ── Extensions (voir extensions.py) : s'intègrent dans l'interface, démarrage différé pour ne jamais retarder l'affichage ──
        from ..extensions import ExtensionHost
        self.extensions = ExtensionHost(self)
        GLib.idle_add(lambda: self.extensions.start() and False)
        app.connect("shutdown", lambda *_: self.extensions.stop())

        # ── Canal de mise à jour de projet (voir project_update_server.py) ──
        # Serveur INDÉPENDANT du précédent : son propre port, son propre
        # jeton, son propre mode d'exposition, activé/désactivé par son
        # propre toggle (PluginActivityBar, bord droit). Désactivé par
        # défaut (fonctionnalité nouvelle).
        self.project_update_server = ProjectUpdateServer(
            self, token=self.config.get("project_update_token", ""))
        if self.config.get("project_update_enabled", False):
            self.project_update_server.start(mode=self.config.get("project_update_mode", "local"))
