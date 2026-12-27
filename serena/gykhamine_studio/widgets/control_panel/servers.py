"""servers — serveurs de developpement, Gunicorn, Tor, ports, URLs, SSL.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...erreurs import signaler_erreur
from ...i18n import t, tf
import re, sys, subprocess, threading, shutil, time, json
from pathlib import Path
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gdk, Gio
from ...config import set_margins, enable_window_controls, work_subdir
from ..responsive import buttons_as_list
from ...database import save_config, is_port_in_use, find_free_port, kill_process_on_port
from ... import ports_reserves
from ... import certificat_ssl
from ..tor_hidden_service_dialog import (
    expose_service_on_tor, read_onion_address_sync, _slugify, get_onion_port_for_service,
    remove_hidden_service,
)
from ..tor_relay_dialog import start_default_relay, stop_default_relay, relay_status
from . import nginx_shared
from ...net_dualstack import any_host, hostport, http_url, to_dual_stack_bind, probe_scheme


class ServersMixin:
    """Méthodes de ControlPanel : serveurs de developpement, Gunicorn, Tor, ports, URLs, SSL."""

    # Contexte serveur — vérité minimale (chemin racine → port) pour se
    # retrouver quand plusieurs serveurs Django tournent en même temps.
    # Aucune interface : simple fichier d'état à côté des autres fichiers
    # JSON déjà utilisés par l'app (voir config.startup_paths_file).
    @property
    def _SERVER_CONTEXT_FILE(self):   # <dossier de travail>/servers/serveurs_actifs.json (suit le dossier de travail)
        return work_subdir("servers") / "serveurs_actifs.json"
    # Ports web usuels balayés en dernier recours (serveur déjà actif lancé hors de gscode).
    _WEB_SCAN_PORTS = (8000, 8001, 8002, 8003, 8004, 8005, 8006, 8007, 8008, 8009, 8010, 8443, 8444)

    def _record_active_server(self, root: Path, port: int, kind: str = "Dev Server", url: str = None):
        """Trace un serveur actif (clé = dossier projet + type, pour ne pas
        écraser le Dev Server par Gunicorn quand les deux tournent sur le
        même projet) — relu par _show_servers_manager_dialog, y compris
        depuis une autre fenêtre/session de gscode."""
        f = self._SERVER_CONTEXT_FILE
        try:
            data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        except Exception:
            data = {}
        def _still_up(info):
            try: return is_port_in_use(info.get("port"))
            except Exception: return False
        data = {k: info for k, info in data.items() if isinstance(info, dict) and _still_up(info)}
        data[f"{root.resolve()}::{kind}"] = {
            "root": str(root.resolve()), "port": port, "kind": kind,
            "url": url or f"http://127.0.0.1:{port}",
            "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            signaler_erreur()

    def _sync_session_to_project(self, *_):
        """Le projet ouvert change (nouveau dossier ou Récents) : la session — ports, étiquettes, cible du navigateur
        de test — suit CE projet. Les serveurs des autres projets restent allumés ; ceux déjà lancés pour celui-ci
        (même avant un redémarrage de gscode) sont retrouvés dans serveurs_actifs.json."""
        s = self._get_or_create_session()
        if not s: self.current_session = None; return
        attrs = {"Dev Server": "dev_port", "Gunicorn": "gunicorn_port", "Uvicorn": "uvicorn_port"}
        for _k, info in self._list_tracked_servers():
            a = attrs.get(info.get("kind"))
            if a and info.get("root") == str(s.project_root.resolve()): setattr(s, a, info.get("port"))
        for a, lbl, key, dflt in (("dev_port", self.dev_port_label, "widgets/control_panel.py:1541:69", "widgets/control_panel.py:322:47"),
                                  ("gunicorn_port", self.gunicorn_port_label, "widgets/control_panel.py:1560:48", "widgets/control_panel.py:325:52"),
                                  ("uvicorn_port", self.uvicorn_port_label, "widgets/control_panel/servers.py:uvicorn:port_label", "widgets/control_panel/panel.py:uvicorn:port_label_default")):
            port = getattr(s, a, None)
            if lbl: lbl.set_text(tf(key, port) if port and is_port_in_use(port) else t(dflt))

    def _record_server_onion(self, root: Path, kind: str, onion_url: str):
        """Complète l'entrée déjà tracée par _record_active_server avec son
        adresse .onion, une fois l'exposition Tor effective."""
        f = self._SERVER_CONTEXT_FILE
        try:
            data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        except Exception:
            return
        key = f"{root.resolve()}::{kind}"
        if isinstance(data.get(key), dict):
            data[key]["onion_url"] = onion_url
            try:
                f.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            except Exception:
                signaler_erreur()

    def _list_tracked_servers(self):
        """Relit serveurs_actifs.json, écarte les entrées dont le port n'est
        plus occupé (serveur arrêté depuis, y compris par une autre
        session), et réécrit le fichier nettoyé."""
        f = self._SERVER_CONTEXT_FILE
        try:
            data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        except Exception:
            data = {}
        def _still_up(info):
            try: return is_port_in_use(info.get("port"))
            except Exception: return False
        clean = {k: info for k, info in data.items() if isinstance(info, dict) and _still_up(info)}
        if clean != data:
            try:
                f.write_text(json.dumps(clean, indent=2, ensure_ascii=False), encoding="utf-8")
            except Exception:
                signaler_erreur()
        return sorted(clean.items(), key=lambda kv: kv[1].get("started_at", ""))

    def _forget_tracked_server(self, key: str):
        f = self._SERVER_CONTEXT_FILE
        try:
            data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        except Exception:
            return
        data.pop(key, None)
        try:
            f.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            signaler_erreur()

    def _open_url_in_browser(self, url: str):
        """Ouvre `url` directement dans le navigateur PAR DÉFAUT du système
        (contrairement à _open_embedded_webview, qui reste dans gscode) —
        utile pour accéder à un serveur précis (Dev Server, Gunicorn, .onion)
        quand plusieurs tournent en même temps."""
        try:
            Gio.AppInfo.launch_default_for_uri(url, None)
            self.terminal._log(tf("widgets/control_panel/servers.py:r:130:31", url))
        except Exception as e:
            self.terminal._log(tf("widgets/control_panel/servers.py:r:132:31", e))
            self.show_toast(t("widgets/control_panel/servers.py:browser:open_fail"))

    def _open_project_folder(self, path_str: str):
        """Ouvre le dossier racine d'un projet (gestionnaire de fichiers par
        défaut du système), pour repartir éditer le serveur concerné."""
        try:
            Gio.AppInfo.launch_default_for_uri(Gio.File.new_for_path(path_str).get_uri(), None)
            self.terminal._log(tf("widgets/control_panel/servers.py:r:140:31", path_str))
        except Exception as e:
            self.terminal._log(tf("widgets/control_panel/servers.py:r:142:31", e))
            self.show_toast(t("widgets/control_panel/servers.py:folder:open_fail"))

    def _port_reserve(self, port) -> bool:
        """Vrai (et dit pourquoi) si ce port est celui d'Agent GY, de Black Ops ou d'un serveur Django : lancement refusé."""
        nom = ports_reserves.proprietaire(self.get_config(), port)
        if nom:
            self.terminal._log(tf("ports.reserve", port, nom))
            self.show_toast(tf("ports.reserve", port, nom))
        return bool(nom)

    def _get_free_port(self, preferred_port=None):
        cfg = self.get_config()
        libre = lambda p: not ports_reserves.proprietaire(cfg, p) and not is_port_in_use(p)
        if preferred_port and ports_reserves.proprietaire(cfg, preferred_port):
            self.terminal._log(tf("ports.reserve", preferred_port, ports_reserves.proprietaire(cfg, preferred_port)))
        if cfg.get("auto_find_free_port", True):
            try:
                pr_start = int(cfg.get("default_port_range_start") or 8000)
            except (TypeError, ValueError):
                pr_start = 8000
            try:
                pr_end = int(cfg.get("default_port_range_end") or 8010)
            except (TypeError, ValueError):
                pr_end = 8010
            port = next((p for p in range(pr_start, pr_end + 1) if libre(p)), None)
            if port: return port
        if preferred_port and libre(preferred_port):
            return preferred_port
        return next((p for p in range(8000, 8101) if libre(p)), None) if ports_reserves.proprietaire(cfg, preferred_port) else None

    def _start_devserver(self, *_):
        session = self._get_or_create_session()
        if not session: return
        mp = self._manage_path()
        if not mp: return
        _run = self.processes.get(f"runserver_{session.dev_port}") if session.dev_port else None
        if _run is not None and _run.poll() is None: return self.terminal._log(tf("widgets/control_panel/servers.py:r:166:79", session.dev_port))
        free_port = self._get_free_port(session.dev_port or 8000) or next((p for p in range(8000, 8101) if not ports_reserves.proprietaire(self.get_config(), p) and not is_port_in_use(p)), None)  # un autre projet peut déjà tenir 8000
        if not free_port: return self.terminal._log(t("ui.058"))
        session.dev_port = free_port; self.dev_port_label.set_text(tf("widgets/control_panel.py:1541:69", free_port))
        self._record_active_server(session.project_root, free_port, kind="Dev Server",
                                    url=f"http://127.0.0.1:{free_port}")
        self.terminal._log(tf("ui.057", free_port, http_url('127.0.0.1', free_port, '/')))
        self._run_cmd([self._py_projet(), str(mp), "runserver", hostport(any_host(), free_port)], cwd=str(mp.parent), name=f"runserver_{free_port}")  # un process par port : deux projets peuvent tourner ensemble (le voyant lit toujours « runserver »)

    def _resolve_ssl_paths(self, cfg):
        """Chemins de certificat déjà générés par _generate_ssl / réactivés
        par _reenable_ssl — source UNIQUE réutilisée par Gunicorn ET
        Uvicorn (jamais un second jeu de chemins pour le même serveur).
        Renvoie (cert, key) si SSL activé ET fichiers présents, sinon
        (None, None)."""
        if not cfg.get("gunicorn_ssl_enabled", False):
            return None, None
        cert_path, key_path = cfg.get("gunicorn_ssl_cert_path", ""), cfg.get("gunicorn_ssl_key_path", "")
        if cert_path and key_path and Path(cert_path).exists() and Path(key_path).exists():
            return cert_path, key_path
        return None, None

    def _local_backend_ports(self, cfg, fallback_port=None):
        """Ports LOCAUX (127.0.0.1/localhost) du pool nginx_upstream_servers
        quand Nginx est en mode Load Balancer (widgets/control_panel/
        nginx_ssh.py) — même source que la config Nginx réellement écrite
        (nginx_shared.get_upstream_servers), pour qu'un vrai backend écoute
        derrière chaque port annoncé au lieu que la répartition tombe dans
        le vide. Entrées distantes (autre machine) ignorées : pas à nous
        de les démarrer. Liste vide en mode Reverse Proxy (comportement à
        un seul port, inchangé)."""
        if cfg.get("nginx_mode") != "load_balancer":
            return []
        ports = []
        for srv in nginx_shared.get_upstream_servers(cfg, fallback_port=fallback_port):
            host, _, port = srv.rpartition(":")
            if host in ("127.0.0.1", "localhost", "[::1]", "::1") and port.isdigit():
                ports.append(int(port))
        return ports

    def _resolve_asgi_module(self, mp):
        """Équivalent ASGI de la résolution `wsgi` ci-dessous — nécessaire
        à Uvicorn, qui ne sait pas parler WSGI."""
        f = next(mp.parent.rglob("asgi.py"), None)
        return ".".join(f.relative_to(mp.parent).parts[:-1]) + ".asgi:application" if f else None

    def _start_gunicorn(self, *_):
        session = self._get_or_create_session()
        if not session: return
        mp = self._manage_path()
        if not mp: return

        cfg = self.get_config()
        wsgi = ".".join(f.relative_to(mp.parent).parts[:-1]) + ".wsgi" if (f := next(mp.parent.rglob("wsgi.py"), None)) else "wsgi"

        cert_path, key_path = self._resolve_ssl_paths(cfg)
        if cfg.get("gunicorn_ssl_enabled", False) and not cert_path:
            self.terminal._log(t("widgets/control_panel/servers.py:r:223:31"))
            self.show_toast(t("widgets/control_panel/servers.py:84:33"))
            return
        ssl_args = ["--certfile", cert_path, "--keyfile", key_path] if cert_path else []
        if cert_path:
            self.terminal._log(tf("widgets/control_panel/servers.py:r:228:31", cert_path, key_path))
        scheme = "https" if cert_path else "http"

        # Mode Load Balancer : un backend Gunicorn par port du pool
        # nginx_upstream_servers au lieu d'un seul process (voir
        # _local_backend_ports) — sinon Nginx répartit vers des ports où
        # rien n'écoute.
        lb_ports = self._local_backend_ports(cfg)
        if lb_ports:
            self.terminal._log(tf("widgets/control_panel/servers.py:240:25", len(lb_ports), lb_ports))
            for port in lb_ports:
                if self._port_reserve(port):
                    continue
                self._record_active_server(session.project_root, port, kind="Gunicorn",
                                            url=f"{scheme}://127.0.0.1:{port}")
                self._run_cmd([*self._outil_projet("gunicorn"), "--bind", hostport(any_host(), port), "--workers", "2", wsgi] + ssl_args,
                              cwd=str(mp.parent), name=f"gunicorn_{port}")
            self.gunicorn_port_label.set_text(tf("widgets/control_panel.py:1560:48", ", ".join(str(p) for p in lb_ports)))
            return

        bind_addr = cfg.get("gunicorn_bind", "")
        if not bind_addr or bind_addr == "0.0.0.0:8000":
            preferred = 8443 if cert_path else 8001
            free_port = self._get_free_port(session.gunicorn_port or preferred)
            if not free_port: return self.terminal._log(t("ui.062"))
            bind_addr = hostport(any_host(), free_port)  # [::]:port = IPv4 + IPv6
            session.gunicorn_port = free_port
            self.gunicorn_port_label.set_text(tf("widgets/control_panel.py:1560:48", free_port))
        else:
            self.gunicorn_port_label.set_text(tf("widgets/control_panel.py:1562:48", bind_addr))

        bind_addr = to_dual_stack_bind(bind_addr)  # "0.0.0.0:p" (réglage historique) → "[::]:p"
        if self._port_reserve(bind_addr.rsplit(":", 1)[-1]):
            return

        if ":80" in bind_addr or ":443" in bind_addr:
            self.terminal._log(t("ui.059"))

        cmd = [*self._outil_projet("gunicorn"), "--bind", bind_addr, "--workers", "2", wsgi] + ssl_args

        try:
            _gport = int(bind_addr.rsplit(":", 1)[-1])
            self._record_active_server(session.project_root, _gport, kind="Gunicorn",
                                        url=f"{scheme}://127.0.0.1:{_gport}")
        except Exception:
            signaler_erreur()
        self.terminal._log(f"▶ Gunicorn → {bind_addr} ({wsgi})")
        self._run_cmd(cmd, cwd=str(mp.parent), name="gunicorn")

    def _start_uvicorn(self, *_):
        """Équivalent Uvicorn (ASGI) de _start_gunicorn ci-dessus : même
        résolution de port libre ou de distribution Load Balancer
        (_local_backend_ports, même pool nginx_upstream_servers que
        Nginx), même certificat SSL déjà généré (_resolve_ssl_paths,
        jamais un second jeu de chemins). Processus et suivi
        (serveurs_actifs.json, « Gérer les serveurs ») séparés de Gunicorn
        (name="uvicorn", kind="Uvicorn") : les deux peuvent tourner en
        parallèle sur des ports différents sans se marcher dessus."""
        session = self._get_or_create_session()
        if not session: return
        mp = self._manage_path()
        if not mp: return
        if not self._outil_dispo("uvicorn"):
            self.terminal._log(t("widgets/control_panel/servers.py:r:287:31"))
            self.show_toast(t("widgets/control_panel/servers.py:uvicorn:missing"))
            return
        asgi = self._resolve_asgi_module(mp)
        if not asgi:
            self.terminal._log(t("widgets/control_panel/servers.py:r:292:31"))
            self.show_toast(t("widgets/control_panel/servers.py:uvicorn:no_asgi"))
            return

        cfg = self.get_config()
        cert_path, key_path = self._resolve_ssl_paths(cfg)
        if cfg.get("gunicorn_ssl_enabled", False) and not cert_path:
            self.terminal._log(t("widgets/control_panel/servers.py:r:299:31"))
            self.show_toast(t("widgets/control_panel/servers.py:uvicorn:ssl_missing"))
            return
        ssl_args = ["--ssl-certfile", cert_path, "--ssl-keyfile", key_path] if cert_path else []
        scheme = "https" if cert_path else "http"

        lb_ports = self._local_backend_ports(cfg)
        if lb_ports:
            self.terminal._log(tf("widgets/control_panel/servers.py:310:25", len(lb_ports), lb_ports))
            for port in lb_ports:
                if self._port_reserve(port):
                    continue
                self._record_active_server(session.project_root, port, kind="Uvicorn",
                                            url=f"{scheme}://127.0.0.1:{port}")
                self._run_cmd([*self._outil_projet("uvicorn"), asgi, "--host", any_host(), "--port", str(port)] + ssl_args,
                              cwd=str(mp.parent), name=f"uvicorn_{port}")
            self.uvicorn_port_label.set_text(tf("widgets/control_panel/servers.py:uvicorn:port_label", ", ".join(str(p) for p in lb_ports)))
            return

        preferred = 8444 if cert_path else 8002
        free_port = self._get_free_port(getattr(session, "uvicorn_port", None) or preferred)
        if not free_port: return self.terminal._log(t("ui.060"))
        session.uvicorn_port = free_port
        self.uvicorn_port_label.set_text(tf("widgets/control_panel/servers.py:uvicorn:port_label", free_port))
        if free_port in (80, 443):
            self.terminal._log(t("ui.061"))

        self._record_active_server(session.project_root, free_port, kind="Uvicorn",
                                    url=f"{scheme}://127.0.0.1:{free_port}")
        self.terminal._log(f"▶ Uvicorn → {hostport(any_host(), free_port)} ({asgi})" + (" 🔒" if cert_path else ""))
        self._run_cmd([*self._outil_projet("uvicorn"), asgi, "--host", any_host(), "--port", str(free_port)] + ssl_args,
                      cwd=str(mp.parent), name="uvicorn")

    def _start_gunicorn_and_expose_tor(self, *_):
        """Bouton tout-en-un : démarre Gunicorn s'il ne tourne pas déjà, puis
        expose automatiquement le port obtenu comme service caché Tor
        (.onion) — aucune configuration à saisir, le nom du service est
        dérivé du projet et le port .onion public est 80."""
        session = self._get_or_create_session()
        if not session:
            self.show_toast(t("widgets/control_panel/servers.py:98:29"))
            return

        if not shutil.which("tor"):
            self.show_toast(t("widgets/control_panel/servers.py:102:29"))
            return

        already_running = bool(self.processes.get("gunicorn"))
        if not already_running:
            self._start_gunicorn()
        else:
            self.terminal._log(t("widgets/control_panel/servers.py:r:348:31"))

        slug_source = getattr(session, "project_root", None)
        service_name = slug_source.name if slug_source else "gunicorn"

        def wait_and_expose():
            # Laisse le temps à _start_gunicorn de fixer session.gunicorn_port
            # et au process de démarrer réellement avant d'exposer.
            for _ in range(20):
                if getattr(session, "gunicorn_port", None):
                    break
                time.sleep(0.25)
            port = getattr(session, "gunicorn_port", None)
            if not port:
                GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/servers.py:123:55")))
                return
            time.sleep(1.5)  # laisse gunicorn finir son bind avant d'exposer

            ssl_on = self.get_config().get("gunicorn_ssl_enabled", False)
            onion_port = 443 if ssl_on else 80
            scheme = "https" if ssl_on else "http"
            self.terminal._log(tf("widgets/control_panel/servers.py:log:369:31", port, scheme.upper(), onion_port))
            ok, slug, hs_dir = expose_service_on_tor(
                service_name, port, onion_port, self.terminal._log,
                extra_lines=[
                    "HiddenServiceEnableIntroDoSDefense 1",
                    "HiddenServiceEnableIntroDoSRatePerSec 25",
                    "HiddenServiceEnableIntroDoSBurstPerSec 200",
                ],
            )
            if not ok:
                GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/servers.py:140:55")))
                return
            GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/servers.py:142:51")))
            GLib.idle_add(self._refresh_hidden_service_dot)
            addr = read_onion_address_sync(hs_dir, self.terminal._log)
            if addr:
                self.terminal._log(tf("widgets/control_panel/servers.py:log:385:35", scheme, addr))
                self._onion_address, self._onion_service_name, self._onion_scheme = addr, service_name, scheme
                self._record_server_onion(session.project_root, "Gunicorn", f"{scheme}://{addr}")
                GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/servers.py:149:56", scheme, addr)))
            else:
                self.terminal._log(t("widgets/control_panel/servers.py:r:390:35"))
                GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/servers.py:152:55")))

        threading.Thread(target=wait_and_expose, daemon=True).start()

    def _start_uvicorn_and_expose_tor(self, *_):
        """Équivalent Uvicorn de _start_gunicorn_and_expose_tor ci-dessus.
        Service .onion nommé « {projet}_uvicorn » (slug distinct de celui
        de Gunicorn, qui reste le nom nu du projet) : les deux peuvent être
        exposés en même temps sans jamais se marcher dessus (torrc,
        self._record_server_onion — clé root::kind déjà séparée). N'utilise
        PAS le cache self._onion_address/_onion_service_name (réservé à
        Gunicorn par system_tor.py._refresh_hidden_service_dot/
        _stop_hidden_service) : dot dédié "hidden_service_uvicorn"."""
        session = self._get_or_create_session()
        if not session:
            self.show_toast(t("widgets/control_panel/servers.py:98:29"))
            return
        if not shutil.which("tor"):
            self.show_toast(t("widgets/control_panel/servers.py:102:29"))
            return

        already_running = bool(self.processes.get("uvicorn"))
        if not already_running:
            self._start_uvicorn()
        else:
            self.terminal._log(t("widgets/control_panel/servers.py:r:417:31"))

        slug_source = getattr(session, "project_root", None)
        service_name = f"{slug_source.name}_uvicorn" if slug_source else "uvicorn"

        def wait_and_expose():
            for _ in range(20):
                if getattr(session, "uvicorn_port", None):
                    break
                time.sleep(0.25)
            port = getattr(session, "uvicorn_port", None)
            if not port:
                GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/servers.py:123:55")))
                return
            time.sleep(1.5)

            ssl_on = bool(self._resolve_ssl_paths(self.get_config())[0])
            onion_port = 443 if ssl_on else 80
            scheme = "https" if ssl_on else "http"
            self.terminal._log(tf("widgets/control_panel/servers.py:log:435:31", port, scheme.upper(), onion_port))
            ok, slug, hs_dir = expose_service_on_tor(
                service_name, port, onion_port, self.terminal._log,
                extra_lines=[
                    "HiddenServiceEnableIntroDoSDefense 1",
                    "HiddenServiceEnableIntroDoSRatePerSec 25",
                    "HiddenServiceEnableIntroDoSBurstPerSec 200",
                ],
            )
            if not ok:
                GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/servers.py:140:55")))
                return
            GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/servers.py:142:51")))
            GLib.idle_add(lambda: self._set_dot("hidden_service_uvicorn", True))
            addr = read_onion_address_sync(hs_dir, self.terminal._log)
            if addr:
                self.terminal._log(tf("widgets/control_panel/servers.py:log:451:35", scheme, addr))
                self._record_server_onion(session.project_root, "Uvicorn", f"{scheme}://{addr}")
                GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/servers.py:149:56", scheme, addr)))
            else:
                self.terminal._log(t("widgets/control_panel/servers.py:r:456:35"))
                GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/servers.py:152:55")))

        threading.Thread(target=wait_and_expose, daemon=True).start()

    def _stop_hidden_service_uvicorn(self, *_):
        """Retire UNIQUEMENT l'exposition Tor d'Uvicorn (service «
        {projet}_uvicorn », voir _start_uvicorn_and_expose_tor) — n'arrête
        ni Uvicorn lui-même ni le service caché de Gunicorn (torrc
        distinct, dot distinct)."""
        session = self._get_or_create_session()
        if not session:
            self.show_toast(t("widgets/control_panel.py:tor:hs_no_project"))
            return
        project_root = getattr(session, "project_root", None)
        service_name = f"{project_root.name}_uvicorn" if project_root else "uvicorn"
        self.terminal._log(tf("widgets/control_panel.py:tor:hs_stopping", service_name))

        def thread():
            ok = remove_hidden_service(service_name, self.terminal._log)
            GLib.idle_add(lambda: self._set_dot("hidden_service_uvicorn", False))
            GLib.idle_add(lambda: self.show_toast(
                t("widgets/control_panel.py:tor:hs_stopped") if ok else t("widgets/control_panel.py:tor:hs_stop_failed")
            ))
        threading.Thread(target=thread, daemon=True).start()

    def _start_tor_relay_default(self, *_):
        """Bouton tout-en-un, juste sous celui de Gunicorn/Tor : démarre un
        relais Tor (contribution au réseau) avec des réglages sûrs par
        défaut (non-sortie), sans passer par le dialogue de configuration.
        Réutilise le relais déjà configuré s'il existe déjà."""
        if not shutil.which("tor"):
            self.show_toast(t("widgets/control_panel.py:django:tor_not_installed"))
            return

        self.terminal._log(t("widgets/control_panel.py:django:relay_starting_log"))

        def thread():
            ok, msg = start_default_relay(self.terminal._log)
            GLib.idle_add(lambda: self.show_toast(f"{'✅' if ok else '❌'} {msg}"))
            GLib.idle_add(self._refresh_tor_relay_dot)

        threading.Thread(target=thread, daemon=True).start()

    def _stop_tor_relay_default(self, *_):
        """Arrête directement le relais Tor démarré via _start_tor_relay_default
        (retire le bloc torrc, garde le démon Tor lui-même actif)."""
        if not shutil.which("tor"):
            self.show_toast(t("widgets/control_panel.py:django:tor_not_installed"))
            return

        self.terminal._log(t("widgets/control_panel.py:django:relay_stopping_log"))

        def thread():
            ok, msg = stop_default_relay(self.terminal._log)
            GLib.idle_add(lambda: self.show_toast(f"{'✅' if ok else '❌'} {msg}"))
            GLib.idle_add(self._refresh_tor_relay_dot)

        threading.Thread(target=thread, daemon=True).start()

    def _refresh_tor_relay_dot(self, *_):
        """Vérifie en tâche de fond si le relais Tor par défaut est
        configuré ET Tor actif, puis met à jour le ⬤ (voir _register_dot,
        clé "tor_relay")."""
        def thread():
            running = relay_status()
            GLib.idle_add(lambda: self._set_dot("tor_relay", running))
        threading.Thread(target=thread, daemon=True).start()
        return False

    def _stop_service_factory(self, name):
        def _stop(*_): self._stop_process_group(name)
        return _stop

    def _stop_all_services(self, *_):
        self._run_file_server_stop()
        bases = ({re.sub(r"_\d+$", "", k) for k in list(self.processes)} - set(self._AI_SERVICES)) | set(self._SERVICE_PATTERNS)
        bases = {b for b in bases if b in self._SERVICE_PATTERNS or self._service_procs(b)}  # ignore gy_*, etc.
        for base in sorted(bases):
            try: self._stop_process_group(base)
            except Exception as exc: self.terminal._log(tf("widgets/control_panel/servers.py:r:536:56", base, type(exc).__name__, exc))
        for _n in self._AI_SERVICES:
            try: self._stop_ai_service(_n)
            except Exception as exc: self.terminal._log(tf("widgets/control_panel/servers.py:r:539:56", _n, type(exc).__name__, exc))
        # Services système : seulement ceux réellement actifs (pas de fenêtre d'authentification inutile)
        for _n, _fn in (("postgresql", self._run_pg_stopdb), ("redis", self._run_redis_stop), ("nginx", self._run_nginx_stop),
                        ("coturn", self._run_coturn_stop), ("cluster_dns", self._run_cluster_dns_stop), ("nfs_server", self._run_nfs_server_stop)):
            try:
                if self._service_alive(_n): _fn()
            except Exception as exc: self.terminal._log(tf("widgets/control_panel/servers.py:r:545:56", _n, type(exc).__name__, exc))

    def _check_ports(self, *_):
        cfg = self.get_config()
        try:
            start = int(cfg.get("default_port_range_start") or 8000)
        except (TypeError, ValueError):
            start = 8000
        try:
            end = int(cfg.get("default_port_range_end") or 8010)
        except (TypeError, ValueError):
            end = 8010
        free, busy = [p for p in range(start, end + 1) if not is_port_in_use(p)], [p for p in range(start, end + 1) if is_port_in_use(p)]
        self.terminal._log(tf("widgets/control_panel/servers.py:559:25", start, end, free[:5], '...' if len(free)>5 else '', busy))
        if busy: self.show_toast(tf("widgets/control_panel/servers.py:229:35", len(busy)))

    def _kill_port_dialog(self, *_):
        dialog = Gtk.Dialog(title=t("widgets/control_panel.py:1618:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_resizable(False)
        self._arm_dialog(dialog)
        dialog.set_default_size(-1, -1)
        enable_window_controls(dialog, "Kill a process")
        content = dialog.get_content_area(); set_margins(content, 12); content.append(Gtk.Label(label=t("widgets/control_panel.py:1620:103"), margin_bottom=6))
        entry = Gtk.Entry(); entry.set_placeholder_text(t("widgets/control_panel.py:1621:57")); content.append(entry)
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_kill = Gtk.Button(icon_name="process-stop-symbolic", tooltip_text=t("widgets/control_panel.py:1623:78")); btn_kill.add_css_class("destructive-action")
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1623:39"))
        btn_box.append(btn_cancel); btn_box.append(btn_kill); content.append(btn_box)
        def on_kill(*_):
            try:
                port_num = int(entry.get_text())
                if kill_process_on_port(port_num):
                    self.terminal._log(t("ui.063"))
                    self.show_toast(t("widgets/control_panel/servers.py:245:37"))
                    # Mettre à jour les dots si le process tué correspond à un service connu
                    for name, proc in list(self.processes.items()):
                        if proc and proc.poll() is not None:
                            self.processes.pop(name, None)
                            self._set_dot(name, False)
                else:
                    self.terminal._log(t("ui.064"))
            except ValueError: self.terminal._log(t("ui.065"))
            dialog.destroy()
        btn_kill.connect("clicked", on_kill); btn_cancel.connect("clicked", lambda *_: dialog.destroy())
        buttons_as_list(content); dialog.present()

    def _ufw_allow_dialog(self, *_):
        dialog = Gtk.Dialog(title=t("widgets/control_panel.py:1643:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_resizable(False)
        self._arm_dialog(dialog)
        dialog.set_default_size(-1, -1)
        enable_window_controls(dialog, t("widgets/control_panel/servers.py:r:592:39"))
        content = dialog.get_content_area(); set_margins(content, 12)
        content.append(Gtk.Label(label=t("widgets/control_panel.py:1646:40"), xalign=0, margin_bottom=6))
        entry = Gtk.Entry(); entry.set_placeholder_text(t("widgets/control_panel.py:1647:57")); content.append(entry)
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_open = Gtk.Button(icon_name="folder-open-symbolic", tooltip_text=t("widgets/control_panel.py:1649:79")); btn_open.add_css_class("suggested-action")
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1649:39"))
        btn_box.append(btn_cancel); btn_box.append(btn_open); content.append(btn_box)
        def on_open(*_):
            try:
                port = int(entry.get_text().strip())
                self.terminal._log(tf("widgets/control_panel/servers.py:log:603:35", port))
                proc = self._sudo_run(["sudo", "firewall-cmd", "--permanent", f"--add-port={port}/tcp"], capture_output=True, text=True)
                if proc.returncode == 0:
                    self._sudo_run(["sudo", "firewall-cmd", "--reload"], capture_output=True, text=True)
                    self.terminal._log(tf("widgets/control_panel/servers.py:r:609:39", port)); self.show_toast(tf("widgets/control_panel/servers.py:277:100", port))
                else: self.terminal._log(tf("widgets/control_panel/servers.py:r:610:41", proc.stderr.strip() or proc.stdout.strip() or 'Erreur inconnue')); self.show_toast(t("widgets/control_panel/servers.py:277:152"))
            except ValueError: self.terminal._log(t("widgets/control_panel/servers.py:r:611:50"))
            dialog.destroy()
        btn_open.connect("clicked", on_open); btn_cancel.connect("clicked", lambda *_: dialog.destroy())
        buttons_as_list(content); dialog.present()

    def _detect_active_urls(self):
        """Détecte tous les URL réellement exposés en ce moment (serveurs
        actifs) — source unique réutilisée par le dialogue de copie ET celui
        de lancement du navigateur, pour ne plus jamais demander une URL à
        la main."""
        urls = []
        session = self.current_session
        project_root = getattr(session, "project_root", None) if session else None
        service_name = project_root.name if project_root else None
        cfg = self.get_config()

        # ── Serveurs web (ordre = priorité : le premier est la cible du navigateur de test) ──
        # Un port n'est retenu que s'il ÉCOUTE réellement (session.dev_port & co restent renseignés
        # après l'arrêt du serveur) et son schéma est SONDÉ (http/https réellement servi, pas deviné
        # depuis la config). Les serveurs déjà actifs (autre fenêtre, autre projet, lancés à la main)
        # sont repris via serveurs_actifs.json puis, en dernier recours, par un balayage des ports usuels.
        web, seen = [], set()

        def _add_web(kind, port, declared="http", suffix=""):
            try:
                port = int(port)
            except (TypeError, ValueError):
                return
            if port in seen or not is_port_in_use(port):
                return
            seen.add(port)
            scheme = probe_scheme(port, default=declared)
            web.append((("🔒 " if scheme == "https" else "") + kind + suffix, f"{scheme}://127.0.0.1:{port}"))

        ssl_declared = "https" if cfg.get("gunicorn_ssl_enabled", False) else "http"
        if session:
            _add_web("Django Dev Server", getattr(session, "dev_port", None))
            _add_web("Gunicorn", getattr(session, "gunicorn_port", None), ssl_declared)
            _add_web("Uvicorn", getattr(session, "uvicorn_port", None), ssl_declared)
        try:
            tracked = self._list_tracked_servers()
        except Exception:
            tracked = []
        try:
            here = str(project_root.resolve()) if project_root else None
        except Exception:
            here = None
        # D'abord les serveurs tracés du projet courant, puis ceux des autres projets.
        for same_project in (True, False):
            for _key, info in tracked:
                if (info.get("root") == here) != same_project:
                    continue
                declared = "https" if str(info.get("url", "")).startswith("https://") else "http"
                suffix = "" if same_project else f" ({Path(info.get('root', '')).name})"
                _add_web(info.get("kind") or t("widgets/control_panel/servers.py:kind_default"), info.get("port"), declared, suffix)
        if not web:
            for port in self._WEB_SCAN_PORTS:
                _add_web(t("widgets/control_panel/servers.py:r:668:25"), port)
        urls.extend(web)

        # ── Services annexes (jamais la cible par défaut du navigateur de test) ──
        if self._onion_address and self._onion_service_name and self._onion_service_name == service_name:
            # Relit le port .onion réel depuis torrc à chaque fois (au lieu de
            # se fier au cache self._onion_scheme, qui peut être en retard si
            # le service a été (ré)exposé via le dialogue manuel ou avant que
            # le rafraîchissement asynchrone n'ait eu le temps de tourner).
            onion_port = get_onion_port_for_service(service_name)
            self._onion_scheme = "https" if onion_port == "443" else "http"
            onion_label = "🧅🔒 Tor (.onion, HTTPS)" if self._onion_scheme == "https" else "🧅 Tor (.onion)"
            urls.append((onion_label, f"{self._onion_scheme}://{self._onion_address}"))
        urls.extend(self._ai_active_urls())   # un lien par serveur Llama / Whisper actif (plusieurs en parallèle, un par port)
        return urls

    def _show_open_browser_dialog(self, *_):
        urls = self._detect_active_urls()
        if not urls:
            self.show_toast(t("widgets/control_panel.py:urls:none_active"))
            return
            
        dialog = Gtk.Dialog(title=t("widgets/control_panel.py:1688:35"), transient_for=self.get_root())
        self._arm_dialog(dialog)
        enable_window_controls(dialog, t("widgets/control_panel.py:1688:35"))
        dialog.add_css_class("rounded-dialog")
        dialog.set_resizable(False)
        # Taille naturelle — avec garde-fou à 70 % de l'écran
        display = Gdk.Display.get_default()
        if display:
            mon = display.get_monitors()[0]
            if mon:
                geo = mon.get_geometry()
                dialog.set_default_size(-1, -1)
                dialog.set_size_request(-1, -1)
                _max_w = int(geo.width * 0.70)
                _max_h = int(geo.height * 0.70)
                dialog.connect("realize", lambda d: (
                    d.set_default_size(min(d.get_width() or _max_w, _max_w),
                                       min(d.get_height() or _max_h, _max_h))
                ))
        content = dialog.get_content_area()
        content.set_spacing(12)
        set_margins(content, 16)
        content.append(Gtk.Label(label=t("widgets/control_panel.py:1695:40"), xalign=0, css_classes=["heading"], margin_bottom=8))
        
        for name, url in urls:
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_bottom=4)
            lbl = Gtk.Label(label=f"{name} : {url}", xalign=0, hexpand=True)
            lbl.add_css_class("monospace")
            box.append(lbl)
            btn_browser = Gtk.Button(icon_name="web-browser-symbolic")
            btn_browser.set_tooltip_text(t("widgets/control_panel/servers.py:urls:open_browser_tip"))
            btn_browser.connect("clicked", lambda _, u=url: self._open_url_in_browser(u))
            box.append(btn_browser)
            btn_embed = Gtk.Button(icon_name="view-fullscreen-symbolic")
            btn_embed.set_tooltip_text(t("widgets/control_panel/servers.py:349:40"))
            btn_embed.connect("clicked", lambda _, n=name, u=url: self._open_embedded_webview(u, n))
            box.append(btn_embed)
            btn_copy = Gtk.Button(icon_name="edit-copy-symbolic")
            btn_copy.set_tooltip_text(t("widgets/control_panel.py:1702:36"))
            btn_copy.add_css_class("suggested-action")
            btn_copy.connect("clicked", lambda _, u=url: self._copy_to_clipboard(u))
            box.append(btn_copy)
            btn_export = Gtk.Button(icon_name="document-send-symbolic")
            btn_export.set_tooltip_text(t("widgets/control_panel.py:urls:export_one_tip"))
            btn_export.connect("clicked", lambda _, n=name, u=url: self._export_urls_to_txt([(n, u)], n))
            box.append(btn_export)
            content.append(box)

        btn_footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_top=8)
        btn_copy_all = Gtk.Button(icon_name="edit-copy-symbolic")
        btn_copy_all.set_tooltip_text(t("widgets/control_panel.py:urls:copy_all_tip"))
        btn_copy_all.connect("clicked", lambda *_, u=urls: self._copy_urls_to_clipboard(u))
        btn_export_txt = Gtk.Button(icon_name="document-send-symbolic")
        btn_export_txt.set_tooltip_text(t("widgets/control_panel.py:urls:export_txt_tip"))
        btn_export_txt.connect("clicked", lambda *_, u=urls: self._export_urls_to_txt(u))
        btn_footer.append(btn_copy_all); btn_footer.append(btn_export_txt)
        content.append(btn_footer)
            
        buttons_as_list(content)
        dialog.present()

    def _copy_urls_to_clipboard(self, urls):
        text = t("widgets/control_panel/servers.py:377:16").join(f"{name} : {url}" for name, url in urls)
        Gdk.Display.get_default().get_clipboard().set(text)
        self.show_toast(t("widgets/control_panel.py:urls:copied_all"))

    def _export_urls_to_txt(self, urls, suggested_name=None):
        d = Gtk.FileDialog(title=t("widgets/control_panel.py:urls:export_title"))
        d.set_initial_name(f"{_slugify(suggested_name)}.txt" if suggested_name else "urls_accessibles.txt")
        from ...config import start_in_work_dir; start_in_work_dir(d, "exports", "urls")
        def _cb(dialog, result):
            try:
                gfile = dialog.save_finish(result)
                if not gfile:
                    return
                out_path = gfile.get_path()
                text = t("widgets/control_panel/servers.py:390:24").join(f"{name} : {url}" for name, url in urls) + "\n"
                try:
                    Path(out_path).write_text(text, encoding="utf-8")
                    self.terminal._log(tf("widgets/control_panel.py:urls:exported_log", out_path))
                    self.show_toast(tf("widgets/control_panel.py:urls:exported_toast", out_path))
                except Exception as e:
                    self.terminal._log(tf("widgets/control_panel.py:urls:export_write_fail_log", e))
                    self.show_toast(t("widgets/control_panel.py:urls:export_write_fail_toast"))
            except Exception as ex:
                self.terminal._log(tf("widgets/control_panel.py:urls:export_error_log", type(ex).__name__, ex))
        d.save(self.get_root(), None, self._retracting(_cb))

    def _copy_to_clipboard(self, text):
        Gdk.Display.get_default().get_clipboard().set(text)
        self.show_toast(t("widgets/control_panel.py:urls:copied_one"))

    def _open_embedded_webview(self, url: str, title: str = None):
        """Ouvre `url` dans un DjangoWebViewDialog (widgets/django_webview_dialog.py) :
        un dialogue WebKitGTK aux mêmes dimensions que la fenêtre principale,
        pour consulter/utiliser un projet Django (Dev Server, Gunicorn,
        Tor...) directement depuis gscode, sans lancer de navigateur
        externe ni quitter l'interface."""
        try:
            from ..django_webview_dialog import DjangoWebViewDialog
        except Exception as e:
            self.show_toast(tf("widgets/control_panel/servers.py:416:30", e))
            return
        dlg = DjangoWebViewDialog(self.get_root(), url, title=title)
        dlg.present()

    def _show_servers_manager_dialog(self, *_):
        """Gestion des serveurs actifs, TOUS projets confondus (relit
        serveurs_actifs.json — voir _record_active_server) : contrairement à
        « URLs Accessibles » (limité à la session/projet ouvert ici), permet
        de retrouver un serveur (Dev Server, Gunicorn, exposé sur Tor ou non)
        lancé depuis une autre session, avec son dossier projet, son port,
        sa date de lancement, et les actions associées."""
        dialog = Gtk.Dialog(title=t("widgets/control_panel/servers.py:manager:title"), transient_for=self.get_root())
        self._arm_dialog(dialog)
        enable_window_controls(dialog, t("widgets/control_panel/servers.py:r:805:39"))
        dialog.add_css_class("rounded-dialog")
        dialog.set_default_size(560, -1)
        content = dialog.get_content_area()
        content.set_spacing(10)
        set_margins(content, 16)

        def _rebuild():
            child = content.get_first_child()
            while child:
                nxt = child.get_next_sibling()
                content.remove(child)
                child = nxt
            content.append(Gtk.Label(label=t("widgets/control_panel/servers.py:manager:heading"),
                                      xalign=0, css_classes=["heading"]))
            servers = self._list_tracked_servers()
            if not servers:
                content.append(Gtk.Label(label=t("widgets/control_panel/servers.py:manager:none"), xalign=0))
            for key, info in servers:
                row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, margin_bottom=8)
                root = info.get("root", "?")
                lbl = Gtk.Label(
                    label=f"{Path(root).name} · {info.get('kind', '?')} · :{info.get('port', '?')} · {info.get('started_at', '')}",
                    xalign=0, wrap=True)
                lbl.add_css_class("monospace")
                row.append(lbl)
                btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                row.append(btn_row)
                url = info.get("url")
                if url:
                    b = Gtk.Button(icon_name="web-browser-symbolic")
                    b.set_tooltip_text(t("widgets/control_panel/servers.py:manager:open_local_tip"))
                    b.connect("clicked", lambda _, u=url: self._open_url_in_browser(u))
                    btn_row.append(b)
                onion_url = info.get("onion_url")
                if onion_url:
                    b = Gtk.Button(icon_name="network-vpn-symbolic")
                    b.set_tooltip_text(t("widgets/control_panel/servers.py:manager:open_onion_tip"))
                    b.connect("clicked", lambda _, u=onion_url: self._open_url_in_browser(u))
                    btn_row.append(b)
                b_copy = Gtk.Button(icon_name="edit-copy-symbolic")
                b_copy.set_tooltip_text(t("widgets/control_panel.py:1702:36"))
                b_copy.connect("clicked", lambda _, u=(onion_url or url or ""): self._copy_to_clipboard(u))
                btn_row.append(b_copy)
                b_folder = Gtk.Button(icon_name="folder-open-symbolic")
                b_folder.set_tooltip_text(t("widgets/control_panel/servers.py:manager:open_folder_tip"))
                b_folder.connect("clicked", lambda _, p=root: self._open_project_folder(p))
                btn_row.append(b_folder)
                b_stop = Gtk.Button(icon_name="process-stop-symbolic")
                b_stop.add_css_class("destructive-action")
                b_stop.set_tooltip_text(t("widgets/control_panel/servers.py:manager:stop_tip"))
                def _on_stop(_, k=key, port=info.get("port")):
                    if port and kill_process_on_port(port):
                        self.terminal._log(tf("widgets/control_panel/servers.py:r:860:43", port))
                    self._forget_tracked_server(k)
                    _rebuild()
                b_stop.connect("clicked", _on_stop)
                btn_row.append(b_stop)
                content.append(row)
            b_refresh = Gtk.Button(icon_name="view-refresh-symbolic")
            b_refresh.set_tooltip_text(t("widgets/control_panel/servers.py:manager:refresh_tip"))
            b_refresh.connect("clicked", lambda *_a: _rebuild())
            content.append(b_refresh)
            buttons_as_list(content)

        _rebuild()
        dialog.present()

    # ═══════════════════════════════════════════════════════════════════════
    #  NOUVEAU : GÉNÉRATION SSL AUTOMATIQUE
    # ═══════════════════════════════════════════════════════════════════════
    def _generate_ssl(self, *_):
        cfg = self.get_config()
        
        # On force les chemins vers le dossier système Nginx comme demandé
        cert_path = "/etc/pki/nginx/server.crt"
        key_path = "/etc/pki/nginx/private/server.key"
        
        # Mise à jour de la config pour que Gunicorn utilise aussi ces fichiers s'il est lancé ensuite
        cfg["gunicorn_ssl_cert_path"] = cert_path
        cfg["gunicorn_ssl_key_path"] = key_path
        save_config(cfg)

        self.terminal._log(t("widgets/control_panel/servers.py:r:890:27"))
        
        def _thread():
            try:
                # Original dans <dossier de travail>/ssl (conservé s'il est encore valide), copie dans /etc/pki/nginx
                certificat_ssl.assurer(lancer=lambda argv: self._sudo_run(["sudo", *argv], capture_output=True, text=True))
                GLib.idle_add(self.terminal._log, f"💾 {certificat_ssl.originaux()[0]}")
                # Activation automatique du SSL dans la config
                cfg["gunicorn_ssl_enabled"] = True
                cfg["nginx_ssl_cert"] = cert_path
                cfg["nginx_ssl_key"] = key_path
                save_config(cfg)
                
                GLib.idle_add(self.show_toast, t("widgets/control_panel/servers.py:r:913:51"))
                GLib.idle_add(self.terminal._log, t("widgets/control_panel/servers.py:r:914:54"))
                    
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
                GLib.idle_add(self.show_toast, t("widgets/control_panel/servers.py:r:921:47"))
        
        threading.Thread(target=_thread, daemon=True).start()

    # ═══════════════════════════════════════════════════════════════════════

    def _disable_ssl(self, *_):
        """Désactive le SSL pour Gunicorn (repasse en HTTP simple). Ne
        supprime pas le certificat déjà généré (chemins inchangés dans la
        config), juste le flag gunicorn_ssl_enabled — pratique pour
        réactiver le SSL ensuite sans tout regénérer."""
        cfg = self.get_config()
        cfg["gunicorn_ssl_enabled"] = False
        save_config(cfg)
        self.terminal._log(t("widgets/control_panel/servers.py:r:937:27"))
        self.show_toast(t("widgets/control_panel/servers.py:483:25"))
        if self.processes.get("gunicorn"):
            self.terminal._log(t("widgets/control_panel/servers.py:r:940:31"))

    def _reenable_ssl(self, *_):
        """Réactive le SSL pour Gunicorn en réutilisant le certificat déjà
        généré (chemins gunicorn_ssl_cert_path/key_path), sans repasser par
        openssl/sudo. Si les fichiers ne sont plus là, prévient qu'il faut
        utiliser « Générer SSL » à la place."""
        cfg = self.get_config()
        cert_path = cfg.get("gunicorn_ssl_cert_path", "")
        key_path = cfg.get("gunicorn_ssl_key_path", "")
        if not cert_path or not key_path or not Path(cert_path).exists() or not Path(key_path).exists():
            self.terminal._log(t("widgets/control_panel/servers.py:r:951:31"))
            self.show_toast(t("widgets/control_panel/servers.py:497:29"))
            return
        cfg["gunicorn_ssl_enabled"] = True
        save_config(cfg)
        self.terminal._log(tf("widgets/control_panel/servers.py:r:956:27", cert_path, key_path))
        self.show_toast(t("widgets/control_panel/servers.py:502:25"))
        if self.processes.get("gunicorn"):
            self.terminal._log(t("widgets/control_panel/servers.py:r:959:31"))
