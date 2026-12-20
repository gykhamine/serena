"""webkit_dashboard — tableau de bord HUD (page HTML dynamique) du panneau de controle.

Module additif (n'existait pas) : affiche control_panel/assets/dashboard_hud.html dans une
WebView embarquee comme une carte de section a part entiere (self._cards/_cards_flow, meme
tuile/ouverture en place que toutes les autres cartes — voir panel.py:_group_into_cards et
dashboard.py), pas de fenetre separee. Memes conventions WebKit que widgets/embedded_browser.py :
UserContentManager +
register_script_message_handler("gy_bridge", ...) + evaluate_javascript), branche les vrais
boutons de la page sur les methodes deja existantes du panneau (Postgres/Redis/Nginx/NFS/Dev
server/Gunicorn/Tor via postgres.py, redis_service.py, nginx_ssh.py, nfs_server.py, servers.py)
et lui pousse les vraies metriques : etat des services (via les ⬤ deja peuples par
_add_service_row/_add_custom_service_row dans panel.py, self._status_dots), charge CPU/RAM/
disque (os.getloadavg(), /proc/meminfo, os.statvfs — stdlib uniquement), tables Django reelles
et leur nombre de lignes (manage.py shell),
et le journal applicatif reel (config.get_console_buffer()).

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes
maximum par fichier) — nouveau fichier, aucun autre module de control_panel/ n'est reecrit."""
from ...erreurs import journaliser_erreur, signaler_erreur
from ...i18n import t
import json, os, sys, threading, subprocess
from pathlib import Path
import gi
from ...i18n import tf, t_const
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from ...config import global_log, get_console_buffer


def _try_import_webkit():
    for version in ("6.0",):
        try:
            gi.require_version("WebKit", version)
            from gi.repository import WebKit  # noqa
            return WebKit
        except Exception:
            journaliser_erreur()
    return None


_WEBKIT = _try_import_webkit()
_ASSET_HTML = Path(__file__).parent / "assets" / "dashboard_hud.html"


class WebkitDashboardMixin:
    """Methodes de ControlPanel : tableau de bord HUD en page HTML (assets/dashboard_hud.html)."""

    def _gy_service_actions(self):
        """Cle (celle deja utilisee par _add_service_row/_add_custom_service_row, donc par
        self._status_dots) -> (callback demarrage, callback arret) deja existants dans le panneau."""
        return {
            "postgresql": (self._run_pg_rundb, self._run_pg_stopdb),
            "redis": (self._run_redis_start, self._run_redis_stop),
            "nginx": (self._run_nginx_start, self._run_nginx_stop),
            "nfs_server": (self._run_nfs_server_start, self._run_nfs_server_stop),
            "runserver": (self._start_devserver, self._stop_service_factory("runserver")),
            "gunicorn": (self._start_gunicorn, self._stop_service_factory("gunicorn")),
            "tor_relay": (self._start_tor_relay_default, self._stop_tor_relay_default),
            "uvicorn": (self._start_uvicorn, self._stop_service_factory("uvicorn")),
            "coturn": (self._run_coturn_start, self._run_coturn_stop),
            "cluster_dns": (self._run_cluster_dns_start, self._run_cluster_dns_stop),
            "nfs_client": (self._run_nfs_client_mount, self._run_nfs_client_umount),
        }

    _GY_LABELS = {"postgresql": "PostgreSQL", "redis": "Redis", "nginx": "Nginx", "nfs_server": "Serveur NFS", "nfs_client": "Client NFS",
                  "runserver": "Dev Server Django", "gunicorn": "Gunicorn", "uvicorn": "Uvicorn", "coturn": "Coturn", "cluster_dns": "DNS / DHCP", "tor_relay": "Relais Tor"}

    def _build_webkit_dashboard_card(self):
        """Carte HUD embarquee (WebView inline) — meme mecanisme que les autres cartes
        de self._cards/_cards_flow (voir panel.py:_group_into_cards) : une tuile est
        creee automatiquement pour elle par dashboard.py, l'ouverture se fait en place
        via _open_section, sans fenetre separee."""
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        card.add_css_class("ctrl-card")
        # t() et non un texte en dur : ce titre alimente aussi la tuile du
        # tableau de bord (dashboard.py), qui doit respecter l'i18n comme
        # toutes les autres cartes.
        card._card_title = t("widgets/control_panel/webkit_dashboard.py:card_title")
        card._card_icon = "video-display-symbolic"  # icône explicite (voir dashboard.py:_icon_for_card)
        card.set_valign(Gtk.Align.FILL)
        card.set_vexpand(True)
        card._gy_fill = True  # dashboard._open_section : le conteneur de cartes lui donne toute la hauteur (sinon la WebView s'écrase en bande)
        # hexpand=True (et non False comme les cartes compactes classiques) :
        # cette carte est la carte HUD principale, censee occuper toute la
        # largeur de la ligne dans self._cards_flow (Gtk.FlowBox). Avec
        # hexpand=False, le FlowBox ne lui donnait que sa taille naturelle
        # (~320px, la valeur de set_size_request) et la centrait au lieu de
        # l'etirer — cause du rendu "colonne etroite" observe a l'ecran.
        card.set_hexpand(True)
        card.set_halign(Gtk.Align.FILL)
        if _WEBKIT is None:
            card.append(Gtk.Label(label=t("widgets/control_panel/webkit_dashboard.py:71:41"), wrap=True))
        else:
            ucm = _WEBKIT.UserContentManager()
            ucm.register_script_message_handler("gy_bridge", None)
            ucm.connect("script-message-received::gy_bridge", self._on_gy_bridge_message)
            webview = _WEBKIT.WebView(user_content_manager=ucm)
            from ...config import webkit_vue_sans_gel; webkit_vue_sans_gel(webview, _WEBKIT)   # pas de gel au défilement
            webview.set_hexpand(True); webview.set_vexpand(True); webview.set_size_request(-1, 480)  # plancher : jamais une bande écrasée
            self._gy_webview = webview
            webview.load_uri(f"file://{_ASSET_HTML}")
            card.append(webview)
        self._cards.append(card)
        self._cards_flow.append(card)

    def _on_gy_bridge_message(self, _ucm, value):
        """Recoit un message JSON {"action", "payload"} envoye par la page HTML (gyCall)."""
        try:
            msg = json.loads(value.to_string())
        except Exception as e:
            global_log(tf("widgets/control_panel/webkit_dashboard.py:log:100:23", e)); return
        action, payload = msg.get("action"), msg.get("payload") or {}
        if action in ("service_start", "service_stop", "stop_all"):
            self._arm_terminal_reveal()  # clic dans la WebView : invisible pour le contrôleur GTK, le retour au terminal n'était jamais armé
        try:
            if action == "service_start":
                cb = self._gy_service_actions().get(payload.get("name"))
                if cb: cb[0](None)
            elif action == "service_stop":
                cb = self._gy_service_actions().get(payload.get("name"))
                if cb: cb[1](None)
            elif action == "stop_all":
                self._stop_all_services(None)
            elif action == "check_ports":
                self._check_ports(None)
            elif action == "refresh_metrics":
                self._gy_push_metrics()
            elif action == "refresh_db_stats":
                self._gy_refresh_db_stats()
        except Exception as e:
            global_log(tf("widgets/control_panel/webkit_dashboard.py:log:120:23", action, e))

    def _gy_eval_js(self, code):
        wv = getattr(self, "_gy_webview", None)
        if wv is not None:
            GLib.idle_add(lambda: wv.evaluate_javascript(code, -1, None, None, None, None))

    def _gy_collect_service_states(self):
        """Lecture seule des ⬤ deja tenus a jour par _set_dot (panel.py) — thread principal."""
        states = {}
        for name in self._gy_service_actions():
            dots = getattr(self, "_status_dots", {}).get(name) or []
            states[name] = bool(dots and dots[0].has_css_class("status-dot-on"))
        return states

    def _gy_push_metrics(self):
        """Rafraichit les jauges (CPU/RAM/disque/ports/services/journal) — pousse vers la page."""
        services = self._gy_collect_service_states()  # widgets GTK : lu sur le thread principal
        defs = [{"key": k, "label": t_const(self._GY_LABELS.get(k, k), "widgets/control_panel/webkit_dashboard.py")} for k in self._gy_service_actions()]  # liste des services = celle du panneau (source unique)

        def _thread():
            loadavg = (0.0, 0.0, 0.0)
            cpu = 0.0
            try:
                loadavg = os.getloadavg()
                cpu = min(100.0, loadavg[0] / max(1, os.cpu_count()) * 100.0)
            except Exception:
                signaler_erreur()
            mem_pct = 0.0
            try:
                info = {}
                with open("/proc/meminfo", encoding="utf-8") as f:
                    for line in f:
                        k, _, v = line.partition(":")
                        info[k.strip()] = int(v.strip().split()[0])
                total, avail = info.get("MemTotal", 1), info.get("MemAvailable", 0)
                mem_pct = max(0.0, min(100.0, (1 - avail / max(1, total)) * 100.0))
            except Exception:
                signaler_erreur()
            disk_pct = 0.0
            try:
                root = self.get_project_root() or "/"
                usage = os.statvfs(str(root))
                disk_pct = max(0.0, min(100.0, (1 - usage.f_bavail / max(1, usage.f_blocks)) * 100.0))
            except Exception:
                signaler_erreur()
            open_ports = 0
            try:
                out = subprocess.run(["ss", "-ltn"], capture_output=True, text=True, timeout=3)
                open_ports = max(0, len(out.stdout.strip().splitlines()) - 1)
            except Exception:
                signaler_erreur()
            log_lines = get_console_buffer().splitlines()[-24:]
            payload = {
                "services": services, "service_defs": defs, "cpu": cpu, "loadavg": [round(x, 2) for x in loadavg],
                "mem_pct": mem_pct, "disk_pct": disk_pct, "open_ports": open_ports,
                "db_qps_push": sum(1 for l in log_lines if "requete" in l.lower() or "orm" in l.lower()) * 5,
                "net_push": open_ports * 7, "log_lines": log_lines,
            }
            self._gy_eval_js(f"window.gyReceive({json.dumps(json.dumps(payload))})")

        threading.Thread(target=_thread, daemon=True).start()

    def _gy_refresh_db_stats(self):
        """Lecture légère (nom de table + total_rows
        uniquement) — pousse la liste reelle des tables Django vers le tableau de bord."""
        mp = self._manage_path()
        if not mp or getattr(self, "_gy_db_busy", False):  # une seule lecture à la fois (le bouton ne lance pas un 2e Django en parallèle)
            return
        self._gy_db_busy = True
        script = (
            "import json\n"
            "from django.apps import apps\n"
            "from django.db import connection\n"
            "est = {}\n"
            "if connection.vendor == 'postgresql':\n"
            "    with connection.cursor() as c:\n"
            "        c.execute(\"SELECT relname, reltuples::bigint FROM pg_class WHERE relkind = 'r'\")\n"
            "        est = {r[0]: max(0, r[1]) for r in c.fetchall()}\n"
            "result = [{'table': m._meta.db_table, 'rows': est[m._meta.db_table] if m._meta.db_table in est else m.objects.count()} for m in apps.get_models()]\n"
            "print(json.dumps(result))\n"
        )

        def _thread():
            try:
                env = os.environ.copy(); env["PYTHONUNBUFFERED"] = "1"
                try:
                    proc = subprocess.run([self._py_projet(), str(mp), "shell", "-c", script],
                                           cwd=str(mp.parent), capture_output=True, text=True, env=env, timeout=90)
                except subprocess.TimeoutExpired:
                    global_log(t("widgets/control_panel/webkit_dashboard.py:log:209:31"))
                    return
                tables = []
                for line in reversed(proc.stdout.strip().splitlines()):
                    line = line.strip()
                    if line.startswith("["):
                        try:
                            tables = json.loads(line); break
                        except json.JSONDecodeError:
                            continue
                pkg_count = 0
                try:
                    pip_cmd = self._get_pip_cmd_prefix()
                    out = subprocess.run(pip_cmd + ["list"], capture_output=True, text=True, timeout=15)
                    pkg_count = max(0, len(out.stdout.strip().splitlines()) - 2)
                except Exception:
                    signaler_erreur()
                payload = {"db_tables": tables, "pkg_count": pkg_count}
                self._gy_eval_js(f"window.gyReceive({json.dumps(json.dumps(payload))})")
            except Exception as e:
                global_log(tf("widgets/control_panel/webkit_dashboard.py:log:229:27", e))
            finally:
                self._gy_db_busy = False

        threading.Thread(target=_thread, daemon=True).start()
