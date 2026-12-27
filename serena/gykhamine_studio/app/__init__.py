"""Module généré automatiquement depuis gy.py"""
import os, sys, subprocess, threading, socket, tempfile, re, shutil
from pathlib import Path
from datetime import datetime

# Root dès le démarrage (plus de « Permission denied ») : voir droits.py
from ..droits import prendre_les_droits
prendre_les_droits()

# Doit tourner AVANT tout import gi/GTK/GIO : voir config.ensure_root_session_env
# et config.disable_recent_files_tracking
from ..config import ensure_root_session_env, disable_recent_files_tracking, force_software_renderer_workaround, force_no_vulkan, force_wayland_backend, force_in_process_dialogs, force_webkit_sans_gel
from .. import i18n
from .. import journal_fichier
from ..i18n import t, tf
force_software_renderer_workaround()
force_no_vulkan()   # Vulkan interdit partout (voir config.force_no_vulkan)
force_wayland_backend()
force_webkit_sans_gel()   # X11 gardé, mais plus de gel de l'interface au défilement d'une page WebKit (voir config.force_webkit_sans_gel)
force_in_process_dialogs()
ensure_root_session_env()
disable_recent_files_tracking()

# Diagnostic de fermeture brutale : lancée sans terminal (icône, menu), l'appli perd les messages de GTK/Wayland (« Protocol error »,
# Gtk-CRITICAL…) qui disent pourquoi elle s'est fermée. Ils sont donc gardés dans <dossier de travail>/logs/crash_stderr.log (avant toute init GTK).
try:
    if not sys.stderr.isatty():
        import faulthandler
        from ..config import DEFAULT_CONFIG
        # Dans le DOSSIER DE TRAVAIL (à côté de studio.log, même dossier logs/), jamais dans le dossier personnel en dur. Création non
        # récursive : si le dossier de travail n'existe pas (disque non monté, 1er lancement), pas de journal — et surtout pas de
        # dossier ~/Gykhamine fabriqué à sa place.
        _crash_log = Path(DEFAULT_CONFIG["log_file_path"]).parent / "crash_stderr.log"
        _crash_log.parent.mkdir(exist_ok=True)
        _f = journal_fichier.ouvrir(_crash_log, buffering=1)
        _f.write("\n===== lancement %s =====\n" % datetime.now().isoformat(timespec="seconds"))
        os.dup2(_f.fileno(), 2)
        faulthandler.enable(file=_f, all_threads=True)
    else:
        # Lancée depuis un terminal : un plantage natif (segfault WebKit/GTK) affiche maintenant la pile Python au lieu de « Segmentation fault » seul.
        import faulthandler
        faulthandler.enable(all_threads=True)
except Exception:
    pass

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Gio, Gdk, Pango
Adw.init()

# Plein écran natif par défaut, pour TOUTES les fenêtres/dialogues de
# l'app, sans exception — voir config.install_global_maximize_patch()
# pour le détail. Doit tourner ici, avant toute création de fenêtre par ce
# process (ce module construit la fenêtre principale et tous les dialogues
# qu'il importe plus bas).
from ..ui_icons import set_icon_label
from ..config import install_global_maximize_patch, install_global_keyboard_nav, install_global_containment, install_menu_list_style, install_work_dir_dialogs
from ..config import install_global_popover_fit, install_global_window_reflow, install_global_tooltips
install_global_maximize_patch()
install_global_keyboard_nav()  # navigation clavier générique (voir config.py)
install_global_containment()  # widgets confinés à leur conteneur, partout (voir config.py)
install_menu_list_style()  # popovers des boutons menu en liste (voir config.py, styles.py)
install_global_popover_fit()  # aucun popover ne déborde de la fenêtre (voir config.py)
install_global_tooltips()  # infobulles de l'appli sur TOUTE l'interface ; l'infobulle native GTK est coupée dès le survol ; elle ne reprend que si la nôtre échoue (voir config.py)
install_global_window_reflow()  # tout dialogue se réorganise en portrait / écran étroit (voir config.py)
install_work_dir_dialogs()  # sélecteurs de fichiers : dossier de départ = dossier de travail (voir config.py)
from ..text_zoom import install as _install_text_zoom
_install_text_zoom()  # taille du texte réglable partout, AVANT le chargement du thème (voir text_zoom.py)

# ── Scrollbars : aucun espace réservé, aucun clic intercepté ────────────
# Mode non-overlay (gtk-overlay-scrolling=False, voir _on_activate) : chaque
# scrollbar est un widget de mise en page à part entière. Le CSS (styles.py)
# fixe déjà min-width/min-height/opacity à 0 pour l'apparence, MAIS GTK
# alloue la gouttière de la scrollbar AVANT l'application du CSS, ce qui
# laissait un espace mort visible (48 px côté barre d'activité et panneau de
# contrôle) même avec des règles CSS !important.
#
# Correction définitive : set_visible(False) retire la scrollbar du layout
# (aucune surface allouée, gouttière = 0 px), sans toucher au mécanisme de
# défilement lui-même — la molette, le trackpad, le clavier et l'API
# kinetic_scrolling du ScrolledWindow continuent de fonctionner normalement,
# car ils sont gérés par le ScrolledWindow, pas par le widget Gtk.Scrollbar.
# notify::visible re-masque la scrollbar si GTK essaie de la ré-afficher
# (transition contenu-qui-dépasse), via GLib.idle_add pour éviter toute
# récursion synchrone dans le signal.
#
# Patché au niveau de la CLASSE Gtk.ScrolledWindow pour couvrir les 160+
# ScrolledWindow de l'app sans modifier chaque fichier individuellement.

def _hide_scrollbar(sb):
    """Cache complètement un Gtk.Scrollbar et le maintient caché."""
    sb.set_can_target(False)
    sb.set_visible(False)

    def _on_notify_visible(widget, _pspec):
        if widget.get_visible():
            # idle_add : on ne rappelle pas set_visible(False) en plein
            # signal pour ne pas perturber le cycle de layout en cours.
            def _rehide():
                widget.set_visible(False)
                return False
            GLib.idle_add(_rehide)

    sb.connect("notify::visible", _on_notify_visible)


def _harden_scrolled_window_scrollbars(sw):
    def _walk(widget):
        if isinstance(widget, Gtk.Scrollbar):
            _hide_scrollbar(widget)
        child = widget.get_first_child()
        while child is not None:
            _walk(child)
            child = child.get_next_sibling()
    _walk(sw)


_orig_scrolled_window_init = Gtk.ScrolledWindow.__init__


def _hardened_scrolled_window_init(self, *args, **kwargs):
    _orig_scrolled_window_init(self, *args, **kwargs)
    _harden_scrolled_window_scrollbars(self)
    # Filet de sécurité : juste après la construction, les scrollbars
    # internes ne sont parfois pas encore matérialisées avant un passage
    # dans la boucle GTK — on réapplique une fois de plus (idempotent,
    # sans effet si déjà fait au-dessus, et le notify::visible n'est
    # connecté qu'une seule fois même si _hide_scrollbar est rappelé).
    def _reapply():
        _harden_scrolled_window_scrollbars(self)
        return False
    GLib.idle_add(_reapply)


# Patch désactivé (2026-11-07) : les scrollbars restent visibles partout (voir styles.py). Fonctions conservées, plus branchées :
# Gtk.ScrolledWindow.__init__ = _hardened_scrolled_window_init

from ..config import APP_ID, VERSION, LOGO_PATH, GS_ROOT_DIR, register_logger, set_margins, global_log, enable_window_controls, apply_work_dir, get_projects_root
from ..database import load_config, save_config, add_recent_project, get_recent_projects, get_autoconnect_wifi_network, touch_wifi_network_connected, get_last_work_dir, save_last_work_dir
from ..ai_engine import BlockAIEngine
from ..widgets import FilePanel, TerminalPanel, ControlPanel, BlockEditorView, SettingsDialog, ProjectDashboardDialog, ConsoleLogDialog, TokenCounterWidget, ActivityBar, PluginActivityBar, EmbeddedBrowser
from ..widgets.container_engine import install_container_engine
install_container_engine()  # listes de boutons rendues par WebKit, sans rebond GTK (voir widgets/container_engine.py)
from ..dialog_manager import MinimizedDialogsBar
from ..widgets.wallpaper_dialog import WallpaperSlideshowDialog
from ..widgets.prompt_manager_dialog import PromptManagerDialog
from ..widgets.crypto_dialog import CryptoDialog
from ..widgets.update_dialog import UpdateDialog
from ..widgets.wifi_connect_dialog import WifiConnectDialog, connect_to_network
from ..widgets.plugin_connections_dialog import PluginConnectionsMonitorDialog
from ..widgets.tor_hidden_service_dialog import list_configured_onion_services
from ..widgets.responsive import ResponsiveRoot, RigidPane, free_paned
from ..widgets.django_project_utils import is_django_project
from ..widgets.live_web_editor import LiveWebEditorDialog
from ..widgets.django_project_generator import copy_base_project_async, project_already_exists
from .. import gyboard
from ..styles import CSS
from ..plugin_api_server import PluginAPIServer, TOKEN_HEADER, API_PREFIX, TOR_SERVICE_SLUG, API_MODES
from ..project_update_server import ProjectUpdateServer, TOKEN_HEADER as UPDATE_TOKEN_HEADER, \
    API_PREFIX as UPDATE_API_PREFIX, TOR_SERVICE_SLUG as UPDATE_TOR_SERVICE_SLUG
from ..event_bus import EventBus
from .. import remote_fetch
from ..async_utils import run_async, StaleGuard

# Classe principale (definie dans core.py, assemblee avec ses mixins) :
from .core import GykhamineStudioApp
