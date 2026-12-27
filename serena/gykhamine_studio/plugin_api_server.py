"""Serveur API backend — couverture complète de Serena.

http://127.0.0.1:47421/api/v1

━━ Infrastructure ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  GET  /ping
  GET  /config
  POST /config/set              {key, value}
  POST /log                     {msg}

━━ Projet / FilePanel ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  GET  /project
  POST /project/open            {path}
  GET  /project/recent
  GET  /files/list              ?path=<dir>
  POST /files/read              {path}
  POST /files/write             {path, content}
  POST /files/create            {path}
  POST /files/delete            {path}
  POST /files/rename            {path, new_name}
  POST /files/refresh
  POST /files/toggle_hidden

━━ Éditeur (BlockEditorView) ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  GET  /editor/current                   → {path, content, viewer} ; viewer = "media" | "pdf" | null (content=null si viewer)
  POST /editor/open             {path}
  POST /editor/insert           {text}
  POST /editor/replace          {content}
  POST /editor/save
  GET  /editor/tabs
  POST /editor/close_tab
  POST /editor/add_block        {name?, type?}
  POST /editor/undo
  POST /editor/redo
  POST /editor/expand_all
  POST /editor/collapse_all
  POST /editor/search           {query, case_sensitive?, regex?}
  POST /editor/run_file
  GET  /editor/full_text                 → {text, viewer} ; text=null si un viewer média/PDF est affiché

━━ Terminal ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  POST /terminal/run            {cmd}
  POST /terminal/log            {msg}
  POST /terminal/clear

━━ IA / BlockAIEngine ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  POST /ai/prompt               {prompt}
  GET  /ai/tokens
  POST /ai/speak                {text}

━━ Panneau de contrôle (ControlPanel) ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  POST /control/action          {name, args?, kwargs?} — méthode ou label bouton ; erreur si introuvable
  GET  /control/actions                  — actions appelables (sans argument / avec arguments)
  GET  /control/services                 — {service: actif}
  GET  /routes                           — cette liste
  POST /control/open_models_builder
  POST /control/open_forms_builder
  POST /control/open_views_builder
  POST /control/open_urls_editor
  POST /control/open_admin_builder
  POST /control/open_signals_builder
  POST /control/open_templatetags_builder
  POST /control/open_migrations
  POST /control/open_settings_editor
  POST /control/open_middleware_celery
  POST /control/open_native_builder
  POST /control/open_js_builder
  POST /control/open_css_builder
  POST /control/open_templates_builder
  POST /control/open_logic_builder
  POST /control/open_db_manager
  POST /control/open_cache_manager
  POST /control/open_prompt_manager
  POST /control/open_tor_hidden_service
  POST /control/open_tor_relay
  POST /control/open_tor_dir_auth
  POST /control/venv_create
  POST /control/venv_activate
  POST /control/venv_delete
  POST /control/install_plugin   {path}   — fichier .py OU dossier (tous ses .py)
  GET  /control/plugins                   — liste réelle (fichier, valide?, ouvert?)
  POST /control/plugins/refresh
  POST /control/plugins/open     {name}   — ouvre le dialogue du plugin (par nom de fichier)
  POST /control/plugins/call     {name, method, args?, kwargs?} — appelle une
                                   méthode du plugin ACTUELLEMENT OUVERT (sucre
                                   au-dessus de /windows/call, voir plus bas)
  GET  /control/extensions                — extensions Serena (rang, état, erreurs, modifiée sur disque, conflits) + conflits en cours + fenêtres ouvertes
  POST /control/extensions/<action> {id, delta?} — enable | disable | reload | uninstall | move (delta -1 = rang plus bas, donc moins prioritaire : le dernier rang l'emporte) ;
                                   reload_all et refresh sans id
  POST /control/run_gy           {rel_path, sudo?}
  POST /control/compress_project
  POST /control/decompress_archive

━━ Database ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  GET  /db/recent_projects
  GET  /db/token_usage
  POST /db/token_reset
  GET  /db/prompts
  GET  /db/prompt               {name}
  POST /db/prompt/save          {name, content, category?}
  POST /db/prompt/delete        {name}
  GET  /db/cache/stats
  GET  /db/cache/entries        {table, limit?}
  POST /db/cache/clear          {table}
  POST /db/cache/clear_all
  POST /db/cache/delete_entry   {table, intent_hash}
  POST /db/log                  {message}

━━ Gyboard ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  POST /gyboard/open            {path}
  POST /gyboard/save
  POST /gyboard/export

━━ UI / Fenêtre ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  POST /ui/toast                {msg}
  POST /ui/fullscreen           {enable}
  POST /ui/open_projet_gtk       (interface GTK du projet : lancée ou ramenée devant)
  POST /ui/projet_gtk_config     (réglage : point d'entrée, automatique, plein écran)
  POST /ui/toggle_left
  POST /ui/toggle_right
  POST /ui/toggle_terminal
  POST /ui/open_settings
  POST /ui/open_dashboard
  POST /ui/open_prompt_manager
  POST /ui/open_crypto
  POST /ui/open_console
  POST /ui/open_wifi
  POST /ui/open_update
  POST /ui/open_wallpaper
  POST /ui/open_ip_qr
  POST /ui/open_new_project
  POST /ui/open_new_extension
  POST /ui/open_install_serena_extension
  POST /ui/open_update_addons
  POST /ui/open_new_serena_extension
  POST /ui/open_clone
  POST /ui/focus                {panel: editor|file|control|terminal}
  GET  /ui/status

━━ Réseau ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  GET  /network/ips
  GET  /network/wifi

━━ Événements (push en option — voir event_bus.py) ━━━━━━━━━━━━━━━━━
  GET  /events/types
  GET  /events/poll             ?since=<id>&timeout=<s>   (long-polling)
  POST /events/subscribe        {url, events?}            (webhook — vrai push)
  POST /events/unsubscribe      {url}
  GET  /events/subscriptions
  L'app n'envoie rien par défaut : ces routes sont strictement à l'initiative
  du plugin qui veut être notifié au lieu de simplement poller.

━━ Générique (catch-all) ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  POST /call   {component, method, args?, kwargs?}
               — appel dynamique sur un composant FIXE de l'app (_COMPONENTS)

━━ Fenêtres / Dialogues — couverture étendue (plugins + tout dialogue) ━━━━━
  Tout ce qui s'ouvre avec .present() pendant que l'app tourne est capturé
  automatiquement, plugin du dossier plugins/ ou dialogue natif intégré
  (constructeurs Django, Crypto, Wifi, Db/Cache/Prompt Manager, etc.) —
  aucune liste à maintenir, aucun fichier autre que celui-ci à modifier.
  GET  /windows                 — id, classe, module, titre, méthodes PROPRES
                                   à chaque fenêtre (donc ses vraies
                                   fonctionnalités, pas le bruit Gtk.Window),
                                   + plugin_name/plugin_path si issue d'un plugin
  POST /windows/call            {id, method, args?, kwargs?}
                                  — appelle n'importe quelle méthode propre
                                  de N'IMPORTE QUELLE fenêtre ouverte
  POST /windows/present          {id}   — remet une fenêtre au premier plan
  POST /windows/close            {id}   — ferme une fenêtre
"""

from .erreurs import journaliser_erreur
import inspect
import json
import os
import secrets
import ssl
import threading
import time
import traceback
import itertools
import weakref
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import TYPE_CHECKING

from . import i18n
from .event_bus import KNOWN_EVENTS
from .net_dualstack import any_host, format_host, make_http_server
from .i18n import t, tf

def _within_project(path: str, project_root) -> bool:
    """Vérifie que `path` est bien sous project_root (évite le path traversal
    sur les endpoints /files/*). Retourne False si project_root est None."""
    if not project_root:
        return False
    try:
        return Path(path).resolve().is_relative_to(Path(project_root).resolve())
    except (ValueError, OSError):
        return False


if TYPE_CHECKING:
    from .app import GykhamineStudioApp

DEFAULT_PORT = 47421
API_PREFIX   = "/api/v1"
TOKEN_HEADER = "X-GY-Plugin-Token"

# ── Exposition réseau (voir PluginAPIServer.start ci-dessous) ──────────────
# "local"   : 127.0.0.1 uniquement, HTTP — comportement historique, inchangé.
# "network" : en plus, écoute 0.0.0.0 en HTTPS (réutilise le certificat déjà
#             généré pour Gunicorn, gunicorn_ssl_cert_path/key_path).
# "onion"   : reste sur 127.0.0.1 (HTTP, inchangé pour les plugins locaux) +
#             service caché Tor indépendant pointant vers ce port — voir
#             widgets/tor_hidden_service_dialog.expose_service_on_tor,
#             réutilisé tel quel (même mécanisme que Gunicorn/Django).
API_MODES = ("local", "network", "onion")
TOR_SERVICE_SLUG = "plugin_api"

# ── Moniteur des connexions ──────────────────────────────────────────────
# Registre en mémoire (partagé par toutes les instances de _Handler, un
# thread par requête) : ip -> {first_seen, last_seen, count, last_route}.
# _SESSION_BANNED est le bannissement "léger" (RAM uniquement, remis à
# zéro à chaque redémarrage) ; le bannissement définitif, lui, est persisté
# dans self._app.config["plugin_api_blocked_ips"] (voir PluginAPIServer).
_CONNECTIONS: dict[str, dict] = {}
_SESSION_BANNED: set[str] = set()

# Composants accessibles via /call
_COMPONENTS = (
    "ai_engine", "editor_view", "file_panel", "control_panel",
    "terminal_panel", "activity_bar", "activity_bar_right",
    "token_counter", "win", "toast_overlay",
)


# ── Helpers ────────────────────────────────────────────────────────────────

def _json(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, default=str).encode()

def _err(msg: str, code: int = 400) -> tuple[int, bytes]:
    return code, _json({"ok": False, "error": msg})

def _ok(data=None) -> tuple[int, bytes]:
    return 200, _json({"ok": True, **({"data": data} if data is not None else {})})

def _glib_run(fn):
    """Exécute fn() dans la main loop GTK et retourne son résultat."""
    result: dict = {}
    ev = threading.Event()
    try:
        from gi.repository import GLib
    except ImportError:
        return _err("GLib non disponible", 500)
    def _w():
        try:
            result["v"] = fn()
        except Exception as exc:
            result["e"] = str(exc)
        finally:
            ev.set()
        return False
    GLib.idle_add(_w)
    ev.wait(timeout=10)
    if "e" in result:
        return _err(result["e"], 500)
    return _ok(result.get("v"))

def _glib_fire(fn):
    """Envoie fn() dans la main loop GTK sans attendre."""
    try:
        from gi.repository import GLib
        GLib.idle_add(fn)
        return _ok()
    except Exception as exc:
        return _err(str(exc), 500)

def _call_method(obj, method: str, args: list, kwargs: dict):
    """Appelle obj.method(*args, **kwargs) et sérialise le résultat."""
    if not hasattr(obj, method):
        raise AttributeError(f"'{type(obj).__name__}' n'a pas de méthode '{method}'")
    fn = getattr(obj, method)
    result = fn(*args, **kwargs)
    # Tentative de sérialisation — si l'objet est un widget GTK, on retourne son type
    try:
        json.dumps(result, default=str)
        return result
    except Exception:
        return f"<{type(result).__name__}>"


# ── Registre des fenêtres/dialogues vivants (plugins ET dialogues natifs) ──
# Couverture étendue au-delà de _COMPONENTS (fixe) : n'importe quel dialogue
# instancié pendant que l'app tourne — un plugin du dossier plugins/ tout
# comme un dialogue natif (constructeurs Django, Crypto, Wifi, Db Manager…)
# — est capturé automatiquement dès son ouverture (voir _install_window_tracking
# ci-dessous, qui intercepte Gtk.Window.present / Adw.Dialog.present, LE point
# de passage commun à tous ces fichiers, sans modifier aucun d'eux). Résultat :
# tout ce qui est « branché à l'application » (plugin ou dialogue intégré)
# devient listable/appelable via /windows, avec les méthodes propres à sa
# classe (donc ses vraies fonctionnalités, pas le bruit hérité de Gtk.Window).

_window_registry: dict[int, "weakref.ReferenceType"] = {}
_window_meta: dict[int, dict] = {}
_window_id_seq = itertools.count(1)
_window_tracking_installed = False


def _own_methods(obj) -> list[str]:
    """Méthodes publiques (non `_`) définies par les classes de l'app dans
    le MRO de `obj`, en s'arrêtant dès qu'on atteint une classe GTK/GObject
    (gi.repository) — c'est exactement « ce que fait le plugin/dialogue »,
    par opposition aux centaines de méthodes héritées de Gtk.Window."""
    names: set[str] = set()
    for klass in type(obj).__mro__:
        mod = getattr(klass, "__module__", "") or ""
        if mod.startswith("gi.repository") or mod in ("builtins",):
            break
        for name, val in vars(klass).items():
            if not name.startswith("_") and callable(val):
                names.add(name)
    return sorted(names)


def _register_window(win, **extra_meta) -> int:
    wid = next(_window_id_seq)
    try:
        ref = weakref.ref(win)
    except TypeError:
        return wid
    _window_registry[wid] = ref
    _window_meta[wid] = {
        "id": wid, "class": type(win).__name__, "module": type(win).__module__,
        **extra_meta,
    }

    def _on_closed(*_a):
        _window_registry.pop(wid, None)
        _window_meta.pop(wid, None)
        return False
    for sig in ("close-request", "closed", "destroy"):
        try:
            win.connect(sig, _on_closed)
            break
        except Exception:
            continue
    return wid


def _live_window(wid: int):
    """Résout un id vers l'instance vivante, ou None si fermée/inconnue —
    purge aussi le registre au passage (fenêtre garbage-collectée sans que
    le signal de fermeture ait pu être capté, cas rare mais possible)."""
    ref = _window_registry.get(wid)
    if ref is None:
        return None
    win = ref()
    if win is None:
        _window_registry.pop(wid, None)
        _window_meta.pop(wid, None)
    return win


def _install_window_tracking():
    """Intercepte Gtk.Window.present / Adw.Dialog.present une seule fois
    pour tout le process. Idempotent — sûr à appeler à chaque requête."""
    global _window_tracking_installed
    if _window_tracking_installed:
        return
    try:
        import gi
        gi.require_version("Gtk", "4.0")
        from gi.repository import Gtk
    except Exception:
        return

    _orig_present = Gtk.Window.present
    _tracked_ids: "weakref.WeakSet" = weakref.WeakSet()

    def _patched_present(self, *a, **kw):
        if self not in _tracked_ids:
            _tracked_ids.add(self)
            _register_window(self)
        return _orig_present(self, *a, **kw)

    Gtk.Window.present = _patched_present

    try:
        from gi.repository import Adw
        if hasattr(Adw, "Dialog"):
            _orig_present_adw = Adw.Dialog.present
            def _patched_present_adw(self, *a, **kw):
                if self not in _tracked_ids:
                    _tracked_ids.add(self)
                    _register_window(self)
                return _orig_present_adw(self, *a, **kw)
            Adw.Dialog.present = _patched_present_adw
    except Exception:
        journaliser_erreur()

    _window_tracking_installed = True


def _ensure_plugin_tagging(app):
    """Enrichit chaque fenêtre ouverte via ControlPanel._open_plugin_dialog
    avec plugin_path/plugin_name, pour retrouver un plugin par son nom
    métier (pas seulement le nom de sa classe Python). Monkeypatch posé sur
    l'INSTANCE de control_panel (pas sur le fichier control_panel.py) —
    idempotent, sans toucher à un second fichier."""
    cp = getattr(app, "control_panel", None)
    if cp is None or getattr(cp, "_gyapi_plugin_tagging", False):
        return
    orig = getattr(cp, "_open_plugin_dialog", None)
    if orig is None:
        return

    def _tagged_open(path, *a, **kw):
        before = set(_window_registry.keys())
        result = orig(path, *a, **kw)
        for wid in set(_window_registry.keys()) - before:
            _window_meta[wid]["plugin_path"] = str(path)
            from .widgets.plugin_install import plugin_id
            _window_meta[wid]["plugin_name"] = plugin_id(Path(path))
        return result

    cp._open_plugin_dialog = _tagged_open
    cp._gyapi_plugin_tagging = True


# ── Accès interne (scripts du Canal) ───────────────────────────────────────
_interne: tuple[str, str] | None = None
_interne_verrou = threading.Lock()


def acces_interne(app) -> tuple[str, str]:
    """(url, jeton) d'une API privée : mêmes routes, 127.0.0.1 sur un port libre, jeton propre à ce processus.
    Indépendante de PluginAPIServer : répond qu'il soit allumé, éteint, en réseau ou en onion."""
    global _interne
    with _interne_verrou:
        if _interne is None:
            jeton = secrets.token_urlsafe(32)
            classe = type("_Interne", (_Handler,), {"app": app, "token": jeton, "interne": True})
            serveur = ThreadingHTTPServer(("127.0.0.1", 0), classe)
            serveur.daemon_threads = True
            threading.Thread(target=serveur.serve_forever, name="APIInterne", daemon=True).start()
            _interne = (f"http://127.0.0.1:{serveur.server_address[1]}{API_PREFIX}", jeton)
            _publier_acces(*_interne)
        return _interne


def _publier_acces(url: str, jeton: str):
    """Pour les scripts lancés hors de Serena (pont/serena.py) : fichier lisible par le seul utilisateur."""
    try:
        fichier = os.path.expanduser("~/.gykhamine_studio_pont.json")
        with os.fdopen(os.open(fichier, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            os.fchmod(f.fileno(), 0o600)
            json.dump({"url": url, "jeton": jeton}, f)
    except OSError:
        journaliser_erreur()


# ── Handler ────────────────────────────────────────────────────────────────

class _Handler(BaseHTTPRequestHandler):

    app:   "GykhamineStudioApp" = None
    token: str = ""
    interne: bool = False      # accès des scripts du Canal (voir acces_interne)

    def _send(self, code: int, body: bytes):
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "null")
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length", 0))
        if n > 10 * 1024 * 1024 and not self.path.split("?")[0].rstrip("/").endswith("/pont"):
            raise ValueError(f"Corps trop volumineux ({n} octets > 10 Mo)")
        return json.loads(self.rfile.read(n)) if n else {}

    def _auth(self) -> bool:
        import hmac
        given = self.headers.get(TOKEN_HEADER, "")
        return (not self.token) or hmac.compare_digest(given, self.token)

    def log_message(self, fmt, *args):
        try:
            from .config import global_log
            global_log(f"[PluginAPI] {fmt % args}")
        except Exception:
            journaliser_erreur()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "null")
        self.send_header("Access-Control-Allow-Headers", f"{TOKEN_HEADER}, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):  self._dispatch("GET")
    def do_POST(self): self._dispatch("POST")

    def _dispatch(self, method: str):
        ip = self.client_address[0] if self.client_address else "?"
        blocked_permanently = ip in (self.app.config.get("plugin_api_blocked_ips", []) if self.app else [])
        if not self.interne:
            if ip in _SESSION_BANNED or blocked_permanently:
                self._send(*_err("Accès refusé — IP bannie", 403)); return
            info = _CONNECTIONS.setdefault(ip, {"first_seen": time.time(), "count": 0})
            info["last_seen"] = time.time(); info["count"] += 1; info["last_route"] = self.path
        if not self._auth():
            self._send(*_err("Token invalide", 403)); return
        route = self.path.split("?")[0].rstrip("/")
        if not route.startswith(API_PREFIX):
            self._send(*_err("Endpoint inconnu", 404)); return
        route = route[len(API_PREFIX):]
        body  = self._body() if method == "POST" else {}
        try:
            code, resp = self._route(method, route, body)
        except Exception as exc:
            try:
                from .config import global_log
                global_log(f"[PluginAPI] ❌ {exc}\n{traceback.format_exc()}")
            except Exception:
                journaliser_erreur()
            code, resp = _err(f"Erreur interne : {exc}", 500)
        self._send(code, resp)

    # ── Routes ────────────────────────────────────────────────────────────

    def _route(self, method: str, route: str, body: dict) -> tuple[int, bytes]:
        a = self.app
        _install_window_tracking()
        _ensure_plugin_tagging(a)

        # ── Pont « import serena » : API interne et réseau, protégées par leur jeton ──
        if method == "POST" and route == "/pont":
            from gi.repository import GLib
            from .pont_serveur import sur_boucle
            try:
                return 200, _json({"ok": True, **sur_boucle(a, body, GLib.idle_add)})
            except RuntimeError as exc:
                return _err(str(exc), 500)

        # ── Infrastructure ─────────────────────────────────────────────
        if method == "GET"  and route == "/ping":
            return _ok({"version": "1.0", "app": "gykhamine-studio", "port": DEFAULT_PORT})

        if method == "GET"  and route == "/config":
            safe = ("theme","language","work_dir","plugins_dir","models_dir",
                    "font_size","auto_save","last_project")
            return _ok({k: a.config.get(k) for k in safe if k in a.config})

        if method == "POST" and route == "/config/set":
            k, v = body.get("key"), body.get("value")
            if not k: return _err("'key' requis")
            a.config[k] = v; return _ok()

        if method == "POST" and route == "/log":
            msg = body.get("msg","").strip()
            if msg:
                try:
                    from .config import global_log; global_log(f"[Plugin] {msg}")
                except Exception: journaliser_erreur()
            return _ok()

        # ── Projet / FilePanel ─────────────────────────────────────────
        if method == "GET"  and route == "/project":
            r = a.project_root
            return _ok({"path": str(r) if r else None, "name": r.name if r else None})

        if method == "POST" and route == "/project/open":
            p = body.get("path","").strip()
            if not p: return _err("'path' requis")
            pp = Path(p)
            if not pp.exists(): return _err(f"Introuvable : {p}")
            return _glib_fire(lambda: a._open_project_path(pp))

        if method == "GET"  and route == "/project/recent":
            try:
                from .database import get_recent_projects
                return _ok({"recent": [str(r) for r in get_recent_projects(a.config)]})
            except Exception as exc: return _err(str(exc), 500)

        if method == "GET"  and route == "/files/list":
            from urllib.parse import urlparse, parse_qs
            _qs = parse_qs(urlparse(self.path).query)
            _raw = (_qs.get("path") or [None])[0]
            if _raw and not _within_project(_raw, a.project_root):
                return _err("Chemin hors projet", 403)
            root = Path(_raw) if _raw else a.project_root
            if not root: return _err("Aucun projet ouvert")
            try:
                entries = [{"name": p.name, "path": str(p),
                            "is_dir": p.is_dir(), "suffix": p.suffix,
                            "size": p.stat().st_size if p.is_file() else 0}
                           for p in sorted(root.iterdir())]
                return _ok({"files": entries, "root": str(root)})
            except Exception as exc: return _err(str(exc), 500)

        if method == "POST" and route == "/files/read":
            p = body.get("path","").strip()
            if not p: return _err("'path' requis")
            if not _within_project(p, a.project_root): return _err("Chemin hors projet", 403)
            try:
                content = Path(p).read_text(encoding="utf-8", errors="replace")
                return _ok({"content": content, "path": p})
            except Exception as exc: return _err(str(exc), 500)

        if method == "POST" and route == "/files/write":
            p, c = body.get("path","").strip(), body.get("content","")
            if not p: return _err("'path' requis")
            if not _within_project(p, a.project_root): return _err("Chemin hors projet", 403)
            try:
                Path(p).write_text(c, encoding="utf-8")
                a.event_bus.emit("file.saved", {"path": p})
                return _ok()
            except Exception as exc: return _err(str(exc), 500)

        if method == "POST" and route == "/files/create":
            p = body.get("path","").strip()
            if not p: return _err("'path' requis")
            if not _within_project(p, a.project_root): return _err("Chemin hors projet", 403)
            try:
                pp = Path(p); pp.parent.mkdir(parents=True, exist_ok=True)
                pp.touch()
                a.event_bus.emit("file.created", {"path": p})
                return _ok()
            except Exception as exc: return _err(str(exc), 500)

        if method == "POST" and route == "/files/delete":
            p = body.get("path","").strip()
            if not p: return _err("'path' requis")
            if not _within_project(p, a.project_root): return _err("Chemin hors projet", 403)
            try:
                import shutil; pp = Path(p)
                shutil.rmtree(pp) if pp.is_dir() else pp.unlink()
                a.event_bus.emit("file.deleted", {"path": p})
                return _ok()
            except Exception as exc: return _err(str(exc), 500)

        if method == "POST" and route == "/files/rename":
            p, n = body.get("path","").strip(), body.get("new_name","").strip()
            if not p or not n: return _err("'path' et 'new_name' requis")
            if not _within_project(p, a.project_root): return _err("Chemin hors projet", 403)
            try:
                pp = Path(p); new_path = pp.parent / n; pp.rename(new_path)
                a.event_bus.emit("file.renamed", {"path": p, "new_path": str(new_path)})
                return _ok()
            except Exception as exc: return _err(str(exc), 500)

        if method == "POST" and route == "/files/refresh":
            return _glib_fire(lambda: a.file_panel._refresh_tree_idle())

        if method == "POST" and route == "/files/toggle_hidden":
            return _glib_fire(lambda: a.file_panel._toggle_hidden_files())

        # ── Éditeur ────────────────────────────────────────────────────
        if method == "GET"  and route == "/editor/current":
            def _get():
                ev = a.editor_view
                path = getattr(ev, "current_file", None)
                viewer = ev._viewer_kind() if hasattr(ev, "_viewer_kind") else None
                # Image/audio/vidéo/PDF affiché dans un viewer : pas de contenu texte (content=null),
                # sinon un plugin pourrait réécrire le média avec le texte d'un autre fichier.
                text = None if viewer else (ev._get_current_full_text() if hasattr(ev, "_get_current_full_text") else None)
                return {"path": str(path) if path else None, "content": text, "viewer": viewer}
            return _glib_run(_get)

        if method == "GET"  and route == "/editor/full_text":
            def _get():
                ev = a.editor_view
                viewer = ev._viewer_kind() if hasattr(ev, "_viewer_kind") else None
                text = None if viewer else (ev._get_current_full_text() if hasattr(ev, "_get_current_full_text") else None)
                return {"text": text, "viewer": viewer}
            return _glib_run(_get)

        if method == "POST" and route == "/editor/open":
            p = body.get("path","").strip()
            if not p: return _err("'path' requis")
            # §sécurité : même confinement au projet que /files/read|write|...
            # — sans ce contrôle, ce endpoint permettait d'ouvrir n'importe
            # quel fichier du système (ex: /etc/passwd) puis de le relire en
            # clair via GET /editor/current ou /editor/full_text, contournant
            # le sandboxing appliqué partout ailleurs sur ce serveur local.
            if not _within_project(p, a.project_root): return _err("Chemin hors projet", 403)
            # Ouverture par l'API plugin : jamais de question à l'écran ni d'éditeur d'aperçu imposé -> éditeur principal
            # (l'utilisateur choisit lui-même « éditeur avec aperçu » quand il ouvre un .html/.css/.js depuis l'explorateur).
            return _glib_fire(lambda: a._open_file_for_edit(Path(p), mode="main"))

        if method == "POST" and route == "/editor/insert":
            text = body.get("text","")
            if not text: return _err("'text' requis")
            def _do():
                ev = a.editor_view
                if hasattr(ev,"insert_at_cursor"): ev.insert_at_cursor(text)
                elif hasattr(ev,"get_active_buffer"):
                    b = ev.get_active_buffer()
                    if b: b.insert_at_cursor(text)
            return _glib_fire(_do)

        if method == "POST" and route == "/editor/replace":
            content = body.get("content","")
            def _do():
                ev = a.editor_view
                if hasattr(ev,"set_content"): ev.set_content(content)
                elif hasattr(ev,"get_active_buffer"):
                    b = ev.get_active_buffer()
                    if b: b.set_text(content)
            return _glib_fire(_do)

        if method == "POST" and route == "/editor/save":
            def _do():
                ev = a.editor_view
                fn = getattr(ev,"save_current", None) or getattr(ev,"_save_file", None)
                if fn: fn()
            return _glib_fire(_do)

        if method == "GET"  and route == "/editor/tabs":
            def _get():
                ev = a.editor_view
                for attr in ("get_open_files","_open_files","_tabs"):
                    v = getattr(ev, attr, None)
                    if v is not None:
                        files = list(v() if callable(v) else v)
                        return {"tabs": [str(f) for f in files]}
                return {"tabs": []}
            return _glib_run(_get)

        if method == "POST" and route == "/editor/close_tab":
            def _do():
                ev = a.editor_view
                fn = getattr(ev,"close_active_tab",None) or getattr(ev,"_close_tab",None)
                if fn: fn()
            return _glib_fire(_do)

        if method == "POST" and route == "/editor/add_block":
            name = body.get("name","")
            btype = body.get("type","code")
            def _do():
                ev = a.editor_view
                if hasattr(ev,"_add_block_dialog"): ev._add_block_dialog()
            return _glib_fire(_do)

        if method == "POST" and route == "/editor/undo":
            return _glib_fire(lambda: a.editor_view._undo() if hasattr(a.editor_view,"_undo") else None)

        if method == "POST" and route == "/editor/redo":
            return _glib_fire(lambda: a.editor_view._redo() if hasattr(a.editor_view,"_redo") else None)

        if method == "POST" and route == "/editor/expand_all":
            return _glib_fire(lambda: a.editor_view._expand_all() if hasattr(a.editor_view,"_expand_all") else None)

        if method == "POST" and route == "/editor/collapse_all":
            return _glib_fire(lambda: a.editor_view._collapse_all() if hasattr(a.editor_view,"_collapse_all") else None)

        if method == "POST" and route == "/editor/search":
            query = body.get("query","").strip()
            if not query: return _err("'query' requis")
            def _do():
                ev = a.editor_view
                if hasattr(ev,"_on_block_search_changed"): ev._on_block_search_changed(type("E",(),{"get_text":lambda s: query})())
            return _glib_fire(_do)

        if method == "POST" and route == "/editor/run_file":
            return _glib_fire(lambda: a.editor_view._run_current_file() if hasattr(a.editor_view,"_run_current_file") else None)

        # ── Terminal ───────────────────────────────────────────────────
        if method == "POST" and route == "/terminal/run":
            cmd = body.get("cmd","").strip()
            if not cmd: return _err("'cmd' requis")
            def _do():
                tp = a.terminal_panel
                fn = getattr(tp,"run_command",None) or getattr(tp,"_run_custom_command_text",None)
                if fn: fn(cmd)
            return _glib_fire(_do)

        if method == "POST" and route == "/terminal/log":
            msg = body.get("msg","")
            return _glib_fire(lambda: a.terminal_panel._log(msg))

        if method == "POST" and route == "/terminal/clear":
            def _do():
                tp = a.terminal_panel
                fn = getattr(tp,"clear",None) or getattr(tp,"_clear",None)
                if fn: fn()
            return _glib_fire(_do)

        # ── IA ─────────────────────────────────────────────────────────
        if method == "POST" and route == "/ai/prompt":
            prompt = body.get("prompt","").strip()
            if not prompt: return _err("'prompt' requis")
            result: dict = {}; ev = threading.Event()
            def _do():
                try:
                    engine = a.ai_engine
                    if hasattr(engine,"run_prompt_sync"):
                        result["r"] = engine.run_prompt_sync(prompt)
                    else:
                        result["e"] = "run_prompt_sync absent"
                except Exception as exc:
                    result["e"] = str(exc)
                finally:
                    ev.set()
            threading.Thread(target=_do, daemon=True).start()
            ev.wait(timeout=60)
            if "e" in result: return _err(result["e"], 500)
            return _ok({"response": result.get("r","")})

        if method == "GET"  and route == "/ai/tokens":
            def _get():
                tc = getattr(a,"token_counter",None)
                if tc and hasattr(tc,"get_total"): return {"total": tc.get_total()}
                try:
                    from .database import get_token_usage
                    return get_token_usage(a.config)
                except Exception:
                    return {"total": None}
            return _glib_run(_get)

        if method == "POST" and route == "/ai/speak":
            text = body.get("text","").strip()
            if not text: return _err("'text' requis")
            def _do():
                try:
                    from .ai_engine import speak_ai_response
                    threading.Thread(target=speak_ai_response, args=(text, a.config), daemon=True).start()
                except Exception: journaliser_erreur()
            return _glib_fire(_do)

        # ── ControlPanel — builders ────────────────────────────────────
        _cp_actions = {
            "/control/open_models_builder":       "open_models_builder",
            "/control/open_forms_builder":        "open_forms_builder",
            "/control/open_views_builder":        "open_views_builder",
            "/control/open_urls_editor":          "open_urls_editor",
            "/control/open_admin_builder":        "open_admin_builder",
            "/control/open_signals_builder":      "open_signals_builder",
            "/control/open_templatetags_builder": "open_templatetags_builder",
            "/control/open_migrations":           "open_migrations",
            "/control/open_settings_editor":      "open_settings_editor",
            "/control/open_middleware_celery":    "open_middleware_celery",
            "/control/open_native_builder":       "open_native_builder",
            "/control/open_js_builder":           "open_js_builder",
            "/control/open_css_builder":          "open_css_builder",
            "/control/open_templates_builder":    "open_templates_builder",
            "/control/open_logic_builder":        "open_logic_builder",
            "/control/open_db_manager":           "_open_db_manager",
            "/control/open_cache_manager":        "_open_cache_manager",
            "/control/open_prompt_manager":       "_open_prompt_manager",
            "/control/open_tor_hidden_service":   "_open_tor_hidden_service",
            "/control/open_tor_relay":            "_open_tor_relay",
            "/control/open_tor_dir_auth":         "_open_tor_dir_auth",
            "/control/venv_create":               "_run_venv_create",
            "/control/venv_activate":             "_run_venv_activate",
            "/control/venv_delete":               "_run_venv_delete",
            "/control/compress_project":          "_compress_project",
            "/control/decompress_archive":        "_decompress_archive",
        }
        if method == "POST" and route in _cp_actions:
            mname = _cp_actions[route]
            def _do(m=mname):
                cp = a.control_panel
                if hasattr(cp, m): getattr(cp, m)()
            return _glib_fire(_do)

        if method == "GET"  and route == "/routes":
            return _ok({"routes": __doc__})

        if method == "GET"  and route == "/control/actions":
            def _get():
                cp = a.control_panel
                simples, avec_arguments = [], {}
                for n in dir(type(cp)):
                    if not n.startswith(("_run_", "_start_", "_stop_")):
                        continue
                    fn = getattr(cp, n, None)
                    if not callable(fn):
                        continue
                    try:
                        signature = inspect.signature(fn)
                    except (TypeError, ValueError):
                        continue
                    try:
                        signature.bind()
                        simples.append(n)
                    except TypeError:
                        avec_arguments[n] = str(signature)
                return {"actions": simples, "avec_arguments": avec_arguments}
            return _glib_run(_get)

        if method == "GET"  and route == "/control/services":
            cp = a.control_panel
            def _voyants():
                return {n: any(d.has_css_class("status-dot-on") for d in dots)
                        for n, dots in list(getattr(cp, "_status_dots", {}).items())}
            code, resp = _glib_run(_voyants)
            if code != 200:
                return code, resp
            etats = json.loads(resp).get("data") or {}
            sondes = {*cp._SERVICE_PATTERNS, *cp._SERVICE_PROBES}
            for n in etats:                  # état réel (processus), sans attendre le prochain recalage des voyants
                if n in sondes:
                    etats[n] = cp._service_alive(n)
            return _ok(etats)

        if method == "POST" and route == "/control/action":
            name = body.get("name","").strip()
            if not name: return _err("'name' requis")
            args, kwargs = body.get("args", []), body.get("kwargs", {})
            def _do():
                cp = a.control_panel
                if callable(getattr(cp, name, None)):
                    return _call_method(cp, name, args, kwargs)
                # Recherche bouton par label/tooltip dans l'arbre GTK
                def _find(widget, label):
                    try:
                        from gi.repository import Gtk
                        if isinstance(widget, Gtk.Button):
                            lbl = (widget.get_label() or "").lower()
                            tip = (widget.get_tooltip_text() or "").lower()
                            if label.lower() in lbl or label.lower() in tip:
                                widget.emit("clicked"); return True
                    except Exception: journaliser_erreur()
                    child = widget.get_first_child()
                    while child:
                        if _find(child, label): return True
                        child = child.get_next_sibling()
                    return False
                if not _find(cp, name):
                    raise LookupError(f"Action introuvable : {name}")
            return _glib_run(_do)

        if method == "POST" and route == "/control/install_plugin":
            p = body.get("path","").strip()
            if not p: return _err("'path' requis")
            pp = Path(p)
            if not pp.exists(): return _err(f"Introuvable : {p}")
            return _glib_fire(lambda: a.control_panel._do_install_plugin(pp))

        if method == "GET"  and route == "/control/plugins":
            def _get():
                from .widgets.plugin_loader import get_plugins_dir, list_plugin_files, load_plugin, plugin_id
                cp = a.control_panel
                plugins_dir = get_plugins_dir(cp.get_config())
                open_names = {
                    m.get("plugin_name") for wid, m in _window_meta.items()
                    if m.get("plugin_name") and _live_window(wid) is not None
                }
                out = []
                for path in list_plugin_files(plugins_dir):
                    _cls, display_name, error = load_plugin(path)
                    out.append({
                        "name": plugin_id(path), "file": path.name,
                        "display_name": display_name or plugin_id(path),
                        "valid": error is None, "error": error,
                        "open": plugin_id(path) in open_names,
                    })
                return {"plugins": out, "plugins_dir": str(plugins_dir)}
            return _glib_run(_get)

        if method == "POST" and route == "/control/plugins/refresh":
            return _glib_fire(lambda: a.control_panel._refresh_plugins())

        if method == "POST" and route == "/control/plugins/open":
            name = body.get("name","").strip()
            if not name: return _err("'name' requis (nom du fichier plugin, sans .py)")
            def _do():
                from .widgets.plugin_loader import get_plugins_dir, list_plugin_files, plugin_id
                cp = a.control_panel
                plugins_dir = get_plugins_dir(cp.get_config())
                match = next((p for p in list_plugin_files(plugins_dir) if plugin_id(p) == name), None)
                if match is None:
                    raise FileNotFoundError(f"Plugin introuvable : {name}")
                before = set(_window_registry.keys())
                cp._open_plugin_dialog(match)  # tagué automatiquement (_ensure_plugin_tagging)
                new_ids = sorted(set(_window_registry.keys()) - before)
                return {"opened": name, "window_id": (new_ids[0] if new_ids else None)}
            return _glib_run(_do)

        if method == "POST" and route == "/control/plugins/call":
            # Sucre pratique au-dessus de /windows/call : cible le plugin par
            # son nom métier plutôt que par l'id numérique de sa fenêtre —
            # « les fonctionnalités du plugin exposées », sans que l'appelant
            # ait besoin d'appeler /windows d'abord pour retrouver l'id.
            name   = body.get("name","").strip()
            meth   = body.get("method","").strip()
            args   = body.get("args", [])
            kwargs = body.get("kwargs", {})
            if not name: return _err("'name' requis (nom du plugin)")
            if not meth: return _err("'method' requis")
            def _do():
                candidates = sorted(
                    (wid for wid, m in _window_meta.items() if m.get("plugin_name") == name),
                    reverse=True,
                )
                win = None
                for wid in candidates:
                    win = _live_window(wid)
                    if win is not None:
                        break
                if win is None:
                    raise LookupError(
                        f"Aucune fenêtre ouverte pour le plugin « {name} » — "
                        f"ouvrez-le d'abord via /control/plugins/open."
                    )
                return _call_method(win, meth, args, kwargs)
            return _glib_run(_do)

        # ── Extensions Serena (extensions.py) : mêmes actions que la page de gestion ──────────────────
        if method == "GET" and route == "/control/extensions":
            return _glib_run(lambda: {"extensions": a.extensions.status(), "conflicts": a.extensions.conflicts(), "windows": [{k: w[k] for k in ("id", "kind", "name")} for w in a.extensions.windows()]})

        if method == "POST" and route.startswith("/control/extensions/"):
            action, ident = route.rsplit("/", 1)[1], (body.get("id") or "").strip()
            if action not in ("enable", "disable", "reload", "uninstall", "move", "reload_all", "refresh"):
                return _err("action inconnue : enable, disable, reload, uninstall, move, reload_all, refresh")
            if not ident and action not in ("reload_all", "refresh"):
                return _err("'id' requis (identifiant de l'extension)")
            def _do():
                h = a.extensions
                if action == "move":
                    return {"ok": h.move(ident, int(body.get("delta", 0)))}   # delta -1 : chargé plus tôt = moins prioritaire
                if action == "uninstall":
                    return {"ok": h.uninstall(ident)}
                if action in ("enable", "disable"):
                    h.set_enabled(ident, action == "enable")
                elif action == "reload":
                    h.load(ident)
                else:
                    getattr(h, action)()   # reload_all, refresh
                return {"ok": True}
            return _glib_run(_do)

        if method == "POST" and route == "/control/run_gy":
            rel = body.get("rel_path","").strip()
            sudo = body.get("sudo", False)
            if not rel: return _err("'rel_path' requis")
            return _glib_fire(lambda: a.control_panel._run_gy(rel, sudo=sudo))

        # ── Database ───────────────────────────────────────────────────
        if method == "GET"  and route == "/db/recent_projects":
            try:
                from .database import get_recent_projects
                return _ok({"recent": [str(r) for r in get_recent_projects(a.config)]})
            except Exception as exc: return _err(str(exc), 500)

        if method == "GET"  and route == "/db/token_usage":
            try:
                from .database import get_token_usage
                return _ok(get_token_usage(a.config))
            except Exception as exc: return _err(str(exc), 500)

        if method == "POST" and route == "/db/token_reset":
            try:
                from .database import reset_token_usage
                return _ok(reset_token_usage(a.config))
            except Exception as exc: return _err(str(exc), 500)

        if method == "GET"  and route == "/db/prompts":
            try:
                from .database import get_all_prompts
                return _ok({"prompts": get_all_prompts()})
            except Exception as exc: return _err(str(exc), 500)

        if method == "GET"  and route == "/db/prompt":
            name = body.get("name","").strip()
            if not name: return _err("'name' requis")
            try:
                from .database import get_prompt
                return _ok(get_prompt(name))
            except Exception as exc: return _err(str(exc), 500)

        if method == "POST" and route == "/db/prompt/save":
            n, c, cat = body.get("name",""), body.get("content",""), body.get("category","custom")
            if not n: return _err("'name' requis")
            try:
                from .database import save_prompt
                ok = save_prompt(n, c, cat)
                return _ok() if ok else _err("Échec sauvegarde", 500)
            except Exception as exc: return _err(str(exc), 500)

        if method == "POST" and route == "/db/prompt/delete":
            n = body.get("name","").strip()
            if not n: return _err("'name' requis")
            try:
                from .database import delete_prompt
                ok = delete_prompt(n)
                return _ok() if ok else _err("Prompt introuvable", 404)
            except Exception as exc: return _err(str(exc), 500)

        if method == "GET"  and route == "/db/cache/stats":
            try:
                from .database import get_cache_stats
                return _ok(get_cache_stats())
            except Exception as exc: return _err(str(exc), 500)

        if method == "GET"  and route == "/db/cache/entries":
            table = body.get("table","commands")
            limit = int(body.get("limit", 100))
            try:
                from .database import get_cache_entries
                return _ok({"entries": get_cache_entries(table, limit)})
            except Exception as exc: return _err(str(exc), 500)

        if method == "POST" and route == "/db/cache/clear":
            table = body.get("table","")
            if not table: return _err("'table' requis")
            try:
                from .database import clear_cache_table
                ok = clear_cache_table(table)
                return _ok() if ok else _err("Table introuvable", 404)
            except Exception as exc: return _err(str(exc), 500)

        if method == "POST" and route == "/db/cache/clear_all":
            try:
                from .database import clear_all_ai_cache
                ok = clear_all_ai_cache()
                return _ok() if ok else _err("Échec", 500)
            except Exception as exc: return _err(str(exc), 500)

        if method == "POST" and route == "/db/cache/delete_entry":
            table, ih = body.get("table",""), body.get("intent_hash","")
            if not table or not ih: return _err("'table' et 'intent_hash' requis")
            try:
                from .database import delete_cache_entry
                ok = delete_cache_entry(table, ih)
                return _ok() if ok else _err("Entrée introuvable", 404)
            except Exception as exc: return _err(str(exc), 500)

        if method == "POST" and route == "/db/log":
            msg = body.get("message","").strip()
            if msg:
                try:
                    from .database import log_to_file
                    log_to_file(a.config, msg)
                except Exception: journaliser_erreur()
            return _ok()

        # ── Gyboard ────────────────────────────────────────────────────
        if method == "POST" and route == "/gyboard/open":
            p = body.get("path","").strip()
            if not p: return _err("'path' requis")
            pp = Path(p)
            if not pp.exists(): return _err(f"Introuvable : {p}")
            return _glib_fire(lambda: a._open_gyboard_file(pp))

        if method == "POST" and route == "/gyboard/save":
            return _glib_fire(lambda: a._save_to_gyboard())

        if method == "POST" and route == "/gyboard/export":
            return _glib_fire(lambda: a._export_project_as_gyboard())

        # ── UI ─────────────────────────────────────────────────────────
        if method == "POST" and route == "/ui/toast":
            msg = body.get("msg","").strip()
            if not msg: return _err("'msg' requis")
            return _glib_fire(lambda: a._show_toast(msg))

        if method == "POST" and route == "/ui/fullscreen":
            # §correctif « interface toujours maximisée » : le paramètre
            # 'enable' est ignoré côté désactivation — aucune API externe
            # ne doit pouvoir faire sortir la fenêtre principale de l'état
            # maximisé (même verrouillage que le bouton/F11 retirés dans
            # app.py — jamais un second chemin de sortie). Route conservée
            # sous le même nom pour compatibilité, mais agit désormais sur
            # maximize() plutôt que sur le plein écran natif, pour rester
            # alignée sur le comportement standard de GNOME.
            def _do():
                a.win.maximize()
                a.is_fullscreen = True
            return _glib_fire(_do)

        _ui_simple = {
            "/ui/toggle_left":          lambda: a._toggle_left_panel(),
            "/ui/toggle_right":         lambda: a._toggle_right_panel(),
            "/ui/toggle_terminal":      lambda: a._toggle_terminal_panel(),
            "/ui/open_settings":        lambda: a._open_settings(),
            "/ui/open_dashboard":       lambda: a._open_project_dashboard(),
            "/ui/open_prompt_manager":  lambda: a._open_prompt_manager(),
            "/ui/open_crypto":          lambda: a._open_crypto_dialog(),
            "/ui/open_console":         lambda: a._open_console_dialog(),
            "/ui/open_wifi":            lambda: a._open_wifi_dialog(),
            "/ui/open_update":          lambda: a._open_update_dialog(),
            "/ui/open_wallpaper":       lambda: a._open_wallpaper_slideshow(),
            "/ui/open_ip_qr":           lambda: a._show_ip_qr_dialog(),
            "/ui/open_new_project":     lambda: a._open_new_project_dialog(),
            "/ui/open_new_extension":   lambda: a._open_new_extension_dialog(),
            "/ui/open_new_plugin":      lambda: a._open_new_plugin_dialog(),
            "/ui/open_new_serena_extension": lambda: a._open_new_serena_extension_dialog(),
            "/ui/open_install_serena_extension": lambda: a._open_install_serena_extension_dialog(),
            "/ui/open_update_addons": lambda: a._open_addon_update_dialog(),
            "/ui/open_clone":           lambda: a._open_clone_dialog(),
            "/ui/open_rpm":             lambda: a._open_rpm_dialog(),
            "/ui/open_rpm_maintenance": lambda: a._open_rpm_maintenance(),
            "/ui/open_projet_gtk":      lambda: a._projet_gtk_lancer(),
            "/ui/projet_gtk_config":    lambda: a._open_projet_gtk_config(),
        }
        if method == "POST" and route in _ui_simple:
            return _glib_fire(_ui_simple[route])

        if method == "POST" and route == "/ui/focus":
            panel = body.get("panel","").strip()
            fns = {"editor": a._focus_editor_panel, "file": a._focus_file_panel,
                   "control": a._focus_control_panel, "terminal": a._focus_terminal_panel}
            fn = fns.get(panel)
            if not fn: return _err(f"Panel inconnu : {panel}. Valeurs : {list(fns)}")
            return _glib_fire(fn)

        if method == "GET"  and route == "/ui/status":
            def _get():
                return {
                    "fullscreen":    a.is_fullscreen,
                    "project":       str(a.project_root) if a.project_root else None,
                    "theme":         a.config.get("theme","dark"),
                    "language":      i18n.current_language(),  # langue réellement active ("auto" résolu)
                }
            return _glib_run(_get)

        # ── Réseau ─────────────────────────────────────────────────────
        if method == "GET"  and route == "/network/ips":
            try: return _ok({"ips": a._get_local_ips()})
            except Exception as exc: return _err(str(exc), 500)

        if method == "GET"  and route == "/network/wifi":
            try: return _ok(a._detect_wifi_info())
            except Exception as exc: return _err(str(exc), 500)

        # ── Événements (push en option) ──────────────────────────────────
        # Rien ici n'est déclenché automatiquement côté app : ces routes ne
        # servent qu'aux plugins qui choisissent explicitement de s'abonner
        # (long-polling ou webhook) plutôt que de poller les autres endpoints.
        if method == "GET"  and route == "/events/types":
            return _ok({"events": KNOWN_EVENTS, "wildcard": "*"})

        if method == "GET"  and route == "/events/poll":
            qs = self.path.split("?", 1)[1] if "?" in self.path else ""
            params = dict(p.split("=", 1) for p in qs.split("&") if "=" in p)
            try:
                since = int(params.get("since", a.event_bus.latest_id()))
            except ValueError:
                return _err("'since' doit être un entier")
            try:
                timeout = min(float(params.get("timeout", 25)), 55)
            except ValueError:
                return _err("'timeout' doit être un nombre")
            events = a.event_bus.poll(since, timeout)
            return _ok({"events": events, "since": since})

        if method == "POST" and route == "/events/subscribe":
            url = body.get("url", "").strip()
            events = body.get("events") or None
            if not url: return _err("'url' requis (webhook du plugin)")
            a.event_bus.subscribe(url, events)
            return _ok({"subscribed": url, "events": events or ["*"]})

        if method == "POST" and route == "/events/unsubscribe":
            url = body.get("url", "").strip()
            if not url: return _err("'url' requis")
            ok = a.event_bus.unsubscribe(url)
            return _ok() if ok else _err("Abonnement introuvable", 404)

        if method == "GET"  and route == "/events/subscriptions":
            return _ok({"subscriptions": a.event_bus.subscriptions()})

        # ── Fenêtres / Dialogues — couverture générique plugins + dialogues ──
        # Tout ce qui a été ouvert avec .present() pendant que l'app tourne —
        # un plugin du dossier plugins/ COMME un dialogue natif intégré
        # (constructeurs Django, Crypto, Wifi, Db Manager, Cache, Prompt…) —
        # apparaît ici automatiquement (voir _install_window_tracking), avec
        # SES méthodes propres (_own_methods : pas le bruit hérité de
        # Gtk.Window). Complète /call (limité à la liste fixe _COMPONENTS)
        # pour couvrir aussi tout ce qui est instancié dynamiquement.
        if method == "GET"  and route == "/windows":
            def _get():
                out = []
                for wid in sorted(_window_meta.keys()):
                    win = _live_window(wid)
                    if win is None:
                        continue
                    meta = dict(_window_meta[wid])
                    try:
                        meta["title"] = win.get_title() or ""
                    except Exception:
                        meta["title"] = ""
                    meta["methods"] = _own_methods(win)
                    out.append(meta)
                return {"windows": out}
            return _glib_run(_get)

        if method == "POST" and route == "/windows/call":
            wid    = body.get("id")
            meth   = body.get("method","").strip()
            args   = body.get("args", [])
            kwargs = body.get("kwargs", {})
            if wid is None: return _err("'id' requis (voir GET /windows)")
            if not meth: return _err("'method' requis")
            def _do():
                win = _live_window(int(wid))
                if win is None:
                    raise LookupError(f"Fenêtre introuvable ou fermée : {wid}")
                return _call_method(win, meth, args, kwargs)
            return _glib_run(_do)

        if method == "POST" and route == "/windows/present":
            wid = body.get("id")
            if wid is None: return _err("'id' requis")
            def _do():
                win = _live_window(int(wid))
                if win is not None:
                    win.present()
            return _glib_fire(_do)

        if method == "POST" and route == "/windows/close":
            wid = body.get("id")
            if wid is None: return _err("'id' requis")
            def _do():
                win = _live_window(int(wid))
                if win is None:
                    return
                for m in ("close", "destroy"):
                    if hasattr(win, m):
                        getattr(win, m)()
                        return
            return _glib_fire(_do)

        # ── /call — générique ──────────────────────────────────────────
        if method == "POST" and route == "/call":
            comp   = body.get("component","").strip()
            meth   = body.get("method","").strip()
            args   = body.get("args", [])
            kwargs = body.get("kwargs", {})

            if not comp: return _err("'component' requis. Valeurs : " + ", ".join(_COMPONENTS))
            if not meth: return _err("'method' requis")
            if comp not in _COMPONENTS:
                return _err(f"Composant inconnu : '{comp}'. Valeurs : {', '.join(_COMPONENTS)}")

            obj = getattr(a, comp, None)
            if obj is None:
                return _err(f"Composant '{comp}' non initialisé")

            result: dict = {}
            ev = threading.Event()

            def _do():
                try:
                    result["v"] = _call_method(obj, meth, args, kwargs)
                except Exception as exc:
                    result["e"] = str(exc)
                finally:
                    ev.set()
                return False

            try:
                from gi.repository import GLib
                GLib.idle_add(_do)
            except ImportError:
                threading.Thread(target=_do, daemon=True).start()

            ev.wait(timeout=15)
            if "e" in result: return _err(result["e"], 500)
            return _ok({"result": result.get("v")})

        return _err("Route inconnue", 404)


# ── Serveur ────────────────────────────────────────────────────────────────

class PluginAPIServer:
    """Lance un serveur HTTP local en thread daemon pour l'API plugin.

    `start(mode=...)` couvre les 3 modes d'exposition définis par API_MODES
    ci-dessus — "local" reproduit exactement l'ancien comportement (seule
    valeur possible avant cet ajout)."""

    def __init__(self, app: "GykhamineStudioApp",
                 port: int = DEFAULT_PORT, token: str = ""):
        self._app, self._port, self._token = app, port, token
        self._server = None
        self._thread: threading.Thread | None = None
        self._mode = "local"

    def _log(self, msg: str):
        try:
            from .config import global_log
            global_log(msg)
        except Exception:
            journaliser_erreur()

    # ── Moniteur des connexions ──────────────────────────────────────────
    @staticmethod
    def connections() -> list[dict]:
        """Liste des identifiants (IP) qui se sont connectés à l'API plugins
        depuis le démarrage du processus, tri du plus récent au plus ancien."""
        return sorted(
            ({"ip": ip, **data} for ip, data in _CONNECTIONS.items()),
            key=lambda c: -c["last_seen"],
        )

    @staticmethod
    def ban_session(ip: str):
        """Bannissement léger : refusé jusqu'au prochain redémarrage de l'app."""
        _SESSION_BANNED.add(ip)

    def block_permanently(self, ip: str):
        """Bannissement définitif : persisté en config, survit aux redémarrages."""
        blocked = self._app.config.setdefault("plugin_api_blocked_ips", [])
        if ip not in blocked:
            blocked.append(ip)
            from .database import save_config
            save_config(self._app.config)

    def start(self, mode: str = "local"):
        if self._thread and self._thread.is_alive():
            return
        if mode not in API_MODES:
            mode = "local"
        self._mode = mode

        # /call permet d'invoquer n'importe quelle méthode de l'app — jamais
        # exposé au-delà de 127.0.0.1 sans jeton. Généré une seule fois,
        # réutilisé ensuite (persisté en config, comme le certificat SSL).
        if mode != "local" and not self._token:
            self._token = secrets.token_urlsafe(24)
            try:
                from .database import save_config
                self._app.config["plugin_api_token"] = self._token
                save_config(self._app.config)
                self._log(tf("plugin_api_server.py:log:1305:26", mode, TOKEN_HEADER))
            except Exception:
                journaliser_erreur()

        app_ref, token_ref = self._app, self._token

        class _Bound(_Handler):
            app   = app_ref
            token = token_ref

        bind_addr = any_host() if mode == "network" else "127.0.0.1"
        try:
            # ThreadingHTTPServer (et non HTTPServer) : nécessaire pour que le
            # long-polling de /events/poll (qui reste bloqué plusieurs secondes)
            # ne gèle pas toutes les autres requêtes plugin pendant ce temps.
            self._server = make_http_server(self._port, _Bound, mode == "network", self._log)
        except OSError as exc:
            self._log(tf("ui.004", self._port, exc))
            return

        if mode == "network":
            cert = self._app.config.get("gunicorn_ssl_cert_path", "")
            key  = self._app.config.get("gunicorn_ssl_key_path", "")
            if cert and key and Path(cert).exists() and Path(key).exists():
                try:
                    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                    ctx.load_cert_chain(cert, key)
                    self._server.socket = ctx.wrap_socket(self._server.socket, server_side=True)
                    self._log(t("plugin_api_server.py:log:1334:30"))
                except Exception as exc:
                    self._log(tf("plugin_api_server.py:log:1336:30", exc))
                    self._server.server_close()
                    self._server = None
                    self._mode = mode = "local"
            else:
                self._log(t("plugin_api_server.py:log:1341:26"))
                self._server.server_close()
                self._server = None
                self._mode = mode = "local"

            if self._server is None:
                bind_addr = "127.0.0.1"
                try:
                    self._server = make_http_server(self._port, _Bound, False, self._log)
                except OSError as exc:
                    self._log(tf("ui.005", self._port, exc))
                    return

        self._thread = threading.Thread(
            target=self._server.serve_forever,
            name="PluginAPIServer", daemon=True)
        self._thread.start()

        scheme = "https" if mode == "network" else "http"
        self._log(f"[PluginAPI] ✅ API plugin ({mode}) → {scheme}://{format_host(bind_addr)}:{self._port}{API_PREFIX}")

        if mode == "onion":
            def _thread_onion():
                from .widgets.tor_hidden_service_dialog import expose_service_on_tor
                ok, slug, _hs_dir = expose_service_on_tor(
                    TOR_SERVICE_SLUG, self._port, onion_port=80, log_cb=self._log)
                if ok:
                    self._log(tf("plugin_api_server.py:log:1369:30", slug))
            threading.Thread(target=_thread_onion, daemon=True, name="PluginAPIOnionSetup").start()

    def stop(self):
        if self._server:
            self._server.shutdown()
            self._server = None
        self._thread = None

    def restart(self, mode: str | None = None):
        """Arrête puis relance le serveur, éventuellement avec un nouveau
        mode — utilisé par le bouton toggle de la PluginActivityBar."""
        self.stop()
        self.start(mode=mode or self._mode)

    def regenerate_token(self) -> str:
        """Génère un nouveau jeton, le persiste en config, et relance le
        serveur pour l'appliquer immédiatement s'il tourne déjà (le jeton
        est capturé par le handler au démarrage — le changer sans relancer
        n'aurait aucun effet sur les requêtes déjà acceptées).
        Utilisable à tout moment, y compris en mode local."""
        self._token = secrets.token_urlsafe(24)
        try:
            from .database import save_config
            self._app.config["plugin_api_token"] = self._token
            save_config(self._app.config)
        except Exception:
            journaliser_erreur()
        if self._thread and self._thread.is_alive():
            self.restart(mode=self._mode)
        return self._token

    @property
    def mode(self) -> str: return self._mode

    @property
    def app(self): return self._app

    @property
    def port(self) -> int: return self._port

    @property
    def token(self) -> str: return self._token

    @property
    def base_url(self) -> str:
        scheme = "https" if self._mode == "network" else "http"
        return f"{scheme}://127.0.0.1:{self._port}{API_PREFIX}"
