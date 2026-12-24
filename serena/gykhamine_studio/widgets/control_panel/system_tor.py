"""system_tor — gestion systeme : Tor.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...i18n import t
import sys, subprocess, threading
from pathlib import Path
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from ...config import global_log, set_margins
from ...async_utils import run_async
from ..tor_hidden_service_dialog import (
    read_onion_address_sync, hidden_service_status, remove_hidden_service, hs_dir_for, _slugify,
    get_onion_port_for_service, suivre_changement_adresse,
)
from ...erreurs import signaler_erreur


class SystemTorMixin:
    """Méthodes de ControlPanel : gestion systeme : Tor."""

    # ─── 3. SUPPORT TOR CORRIGÉ ────────────────────────────────────────────────
    def _build_tor_page(self):
        # NB : cette page pilote le DÉMON Tor de la machine (le "réseau
        # d'accès"), pas un service de projet comme Dev Server/Gunicorn.
        # Son look (violet 🧅, lampe carrée dédiée, libellés explicites)
        # est délibérément différent de _add_service_row (⬤ vert/rouge)
        # pour qu'on ne confonde jamais les deux au premier coup d'œil.
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(box, 16)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.tor_dot = Gtk.Label(label="⬛"); self.tor_dot.add_css_class("status-dot-tor-off")
        header.append(self.tor_dot)
        self.lbl_tor_status = Gtk.Label(label=t("widgets/control_panel.py:2865:47"), css_classes=["heading"])
        self.lbl_tor_ip = Gtk.Label(label=t("widgets/control_panel.py:2866:43"), css_classes=["dim-label"])
        header.append(self.lbl_tor_status); header.append(Gtk.Box(hexpand=True)); header.append(self.lbl_tor_ip)
        box.append(header)
        box.append(Gtk.Label(
            label=t("widgets/control_panel.py:2939:1"),
            wrap=True, xalign=0, css_classes=["dim-label"]))

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        btn_install = Gtk.Button(icon_name="system-software-install-symbolic"); btn_install.connect("clicked", lambda *_: self._install_tor())
        btn_install.set_tooltip_text(t("widgets/control_panel.py:2871:40"))
        btn_fix_perms = Gtk.Button(icon_name="emblem-system-symbolic")
        btn_fix_perms.set_tooltip_text(t("widgets/control_panel.py:2872:42"))
        btn_fix_perms.connect("clicked", lambda *_: self._fix_tor_permissions())
        btn_start = Gtk.Button( css_classes=["ctrl-btn-tor-start"], icon_name="media-playback-start-symbolic")
        btn_start.set_tooltip_text(t("widgets/control_panel.py:2947:1"))
        btn_start.connect("clicked", lambda *_: self._control_tor("start"))
        btn_stop = Gtk.Button( css_classes=["ctrl-btn-tor-stop"], icon_name="media-playback-stop-symbolic")
        btn_stop.set_tooltip_text(t("widgets/control_panel.py:2950:1"))
        btn_stop.connect("clicked", lambda *_: self._control_tor("stop"))
        btn_check = Gtk.Button(icon_name="edit-find-symbolic"); btn_check.connect("clicked", lambda *_: self._check_tor_ip())
        btn_check.set_tooltip_text(t("widgets/control_panel.py:2876:38"))
        btn_hidden_service = Gtk.Button( css_classes=["ctrl-btn-tor-start"], icon_name="network-server-symbolic")
        btn_hidden_service.set_tooltip_text(t("widgets/control_panel.py:2954:1"))
        btn_hidden_service.connect("clicked", self._open_tor_hidden_service)

        # ── Ligne démarrer/arrêter/statut du service caché de la session
        # en cours (⬤ rond, même style que Dev Server/Gunicorn — voir
        # _add_service_row) — juste au-dessus du bouton Relais pour ne
        # pas la confondre avec la lampe carrée violette du démon Tor
        # lui-même (self.tor_dot, ci-dessus).
        row_hs = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.hs_dot = Gtk.Label(label="⬤"); self.hs_dot.add_css_class("status-dot-off")
        self._register_dot("hidden_service", self.hs_dot)
        btn_hs_start = Gtk.Button( css_classes=["ctrl-btn-start"], icon_name="media-playback-start-symbolic")
        btn_hs_start.set_hexpand(True)
        btn_hs_start.set_tooltip_text(t("widgets/control_panel.py:tor:hs_start_tip"))
        btn_hs_start.connect("clicked", self._start_gunicorn_and_expose_tor)
        btn_hs_stop = Gtk.Button(icon_name="media-playback-stop-symbolic", css_classes=["ctrl-btn-stop"])
        btn_hs_stop.set_tooltip_text(t("widgets/control_panel.py:tor:hs_stop_tip"))
        btn_hs_stop.connect("clicked", self._stop_hidden_service)
        row_hs.append(self.hs_dot); row_hs.append(btn_hs_start); row_hs.append(btn_hs_stop)
        box.append(row_hs)

        btn_relay = Gtk.Button( css_classes=["ctrl-btn-tor-start"], icon_name="network-transmit-receive-symbolic")
        btn_relay.set_tooltip_text(t("widgets/control_panel.py:2957:1"))
        btn_relay.connect("clicked", self._open_tor_relay)

        btn_da = Gtk.Button( css_classes=["ctrl-btn-tor-start"], icon_name="network-workgroup-symbolic")
        btn_da.set_tooltip_text(t("widgets/control_panel.py:tor:da_btn_tip"))
        btn_da.connect("clicked", self._open_tor_dir_auth)

        btn_box.append(btn_install); btn_box.append(btn_fix_perms); btn_box.append(btn_start); btn_box.append(btn_stop); btn_box.append(btn_check); btn_box.append(btn_hidden_service); btn_box.append(btn_relay); btn_box.append(btn_da)
        box.append(btn_box)
        
        GLib.idle_add(self._update_tor_status)
        GLib.idle_add(self._refresh_hidden_service_dot)
        suivre_changement_adresse("panneau", self._adresse_onion_changee)
        return box

    def _adresse_onion_changee(self, slug: str, ancienne: str, nouvelle: str):
        """Une adresse .onion vient d'être remplacée : oublie l'ancienne partout où le panneau la garde."""
        if slug == _slugify("serveur_fichiers") and self._depot_onion:
            schema = self._depot_onion.partition("://")[0]
            self._depot_onion = f"{schema}://{nouvelle}" if nouvelle else ""
            if self._depot:
                self._depot.onion = self._depot_onion      # annonce.py envoie la nouvelle adresse
            self._set_dot("serveur_fichiers_tor", bool(nouvelle))
            self._depot_afficher()
        if self._onion_service_name and _slugify(self._onion_service_name) == slug:
            self._onion_address = nouvelle or None
        if ancienne:      # serveurs_actifs.json (liste des serveurs : ouvrir / copier)
            try:
                f = self._SERVER_CONTEXT_FILE
                texte = f.read_text(encoding="utf-8")
                if ancienne in texte:
                    f.write_text(texte.replace(ancienne, nouvelle), encoding="utf-8")
            except FileNotFoundError:
                pass
            except OSError:
                signaler_erreur()

    def _refresh_hidden_service_dot(self, *_):
        """Vérifie en tâche de fond si le service caché de la session en
        cours est configuré ET Tor actif, puis met à jour le ⬤. En profite
        pour (re)mettre en cache l'adresse .onion (voir _detect_active_urls)
        — utile après un redémarrage de l'appli, quand le service caché
        était déjà exposé avant même de rouvrir le panneau."""
        session = getattr(self, "current_session", None)
        project_root = getattr(session, "project_root", None) if session else None
        service_name = project_root.name if project_root else None

        def thread():
            running = hidden_service_status(service_name) if service_name else False
            GLib.idle_add(lambda: self._set_dot("hidden_service", running))
            if running:
                addr = read_onion_address_sync(hs_dir_for(_slugify(service_name)), retries=1, delay=0)
                if addr:
                    onion_port = get_onion_port_for_service(service_name)
                    self._onion_scheme = "https" if onion_port == "443" else "http"
                    self._onion_address, self._onion_service_name = addr, service_name
            elif self._onion_service_name == service_name:
                self._onion_address, self._onion_service_name = None, None
        threading.Thread(target=thread, daemon=True).start()
        return False

    def _stop_hidden_service(self, *_):
        """Retire le bloc torrc du service caché de la session en cours
        (garde les clés .onion — voir remove_hidden_service) et redémarre
        Tor. N'arrête pas Gunicorn/Dev Server lui-même, seulement son
        exposition sur Tor."""
        session = self._get_or_create_session()
        if not session:
            self.show_toast(t("widgets/control_panel.py:tor:hs_no_project"))
            return
        project_root = getattr(session, "project_root", None)
        service_name = project_root.name if project_root else "gunicorn"

        self.terminal._log(tf("widgets/control_panel.py:tor:hs_stopping", service_name))

        def thread():
            ok = remove_hidden_service(service_name, self.terminal._log)
            if ok and self._onion_service_name == service_name:
                self._onion_address, self._onion_service_name = None, None
            GLib.idle_add(lambda: self.show_toast(
                t("widgets/control_panel.py:tor:hs_stopped") if ok else t("widgets/control_panel.py:tor:hs_stop_failed")
            ))
            GLib.idle_add(self._refresh_hidden_service_dot)
        threading.Thread(target=thread, daemon=True).start()

    def _fix_tor_permissions(self):
        self.terminal._log(t("widgets/control_panel/system_tor.py:r:143:27"))
        script = """
mkdir -p /run/tor
chown toranon:toranon /run/tor 2>/dev/null || chown $(whoami):$(whoami) /run/tor
chmod 700 /run/tor
"""
        self._run_system_script(script, "Fix Permissions Tor")

    def _prepare_tor_env(self):
        """Lance scripts/prepare_tor_env.py (root) : installe tor si besoin,
        crée/corrige /var/log/tor, /run/tor, /var/lib/tor et les
        HiddenServiceDir existants avec le bon owner/mode, vérifie la config
        et redémarre tor.service. Corrige notamment l'échec systemd
        "Failed to set up mount namespacing: /var/log/tor: No such file or
        directory" (code 226/NAMESPACE) rencontré au premier lancement."""
        script_path = Path(__file__).resolve().parent.parent.parent / "scripts" / "prepare_tor_env.py"
        if not script_path.exists():
            self.terminal._log(tf("widgets/control_panel/system_tor.py:r:160:31", script_path))
            self.show_toast(t("widgets/control_panel/system_tor.py:159:29"))
            return
        self.terminal._log(t("widgets/control_panel/system_tor.py:r:163:27"))
        self._run_system_script(f"sudo {sys.executable} {script_path}", t("widgets/control_panel/system_tor.py:r:164:72"))
        GLib.timeout_add_seconds(3, self._update_tor_status)

    def _install_tor(self): 
        self._run_system_script("sudo dnf install -y tor", "Installation Tor")

    def _control_tor(self, action):
        # root via sudo -n puis pkexec (jamais de `sudo` interactif : il bloquait/échouait sans message)
        self.terminal._log(f"▶ Tor {action}...")
        def _work():
            try:
                proc = self._priv(["systemctl", action, "tor"])
                if proc.stdout or proc.stderr: GLib.idle_add(self.terminal._log, (proc.stdout + proc.stderr).strip())
                GLib.idle_add(self.show_toast, f"{'✅' if proc.returncode == 0 else '❌'} Tor {action}")
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Tor {action} : {type(e).__name__}: {e}")
            GLib.idle_add(self._update_tor_status)
        threading.Thread(target=_work, daemon=True).start()

    def _update_tor_status(self):
        def _work():
            return subprocess.run(["systemctl", "is-active", "tor"], capture_output=True, text=True, timeout=5).stdout.strip()  # hors thread GTK
        def _ui(status):
            running = (status == "active")
            if running:
                self.lbl_tor_status.set_text(t("widgets/control_panel.py:2905:46")); self.lbl_tor_status.remove_css_class("dim-label")
            else:
                self.lbl_tor_status.set_text(t("widgets/control_panel.py:2907:46")); self.lbl_tor_status.add_css_class("dim-label")
            # Lampe carrée violette dédiée au démon Tor — distincte des ronds ⬤ verts/rouges des services de projet (_add_service_row).
            if hasattr(self, "tor_dot"):
                self.tor_dot.remove_css_class("status-dot-tor-on" if not running else "status-dot-tor-off")
                self.tor_dot.add_css_class("status-dot-tor-off" if not running else "status-dot-tor-on")
        run_async(_work, on_done=_ui, on_error=lambda e: global_log(tf("widgets/control_panel/system_tor.py:log:196:68", type(e).__name__, e)))
        return False


    def _check_tor_ip(self):
        self.lbl_tor_ip.set_text(t("widgets/control_panel.py:2913:34"))
        def thread():
            try:
                # Utilisation de curl via le proxy SOCKS5 de Tor
                proc = subprocess.run(["curl", "-s", "--socks5-hostname", "127.0.0.1:9050", "https://api.ipify.org"], capture_output=True, text=True, timeout=15)
                if proc.returncode == 0 and proc.stdout:
                    GLib.idle_add(lambda: self.lbl_tor_ip.set_text(tf("widgets/control_panel.py:2920:69", proc.stdout.strip())))
                    GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/system_tor.py:198:59")))
                else:
                    GLib.idle_add(lambda: self.lbl_tor_ip.set_text(t("widgets/control_panel.py:2922:68")))
            except Exception as e: 
                GLib.idle_add(lambda: self.lbl_tor_ip.set_text(tf("widgets/control_panel.py:2925:65", e)))
        threading.Thread(target=thread, daemon=True).start()
