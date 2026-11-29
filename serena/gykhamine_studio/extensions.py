"""extensions — « tunnel » d'extensions : un plugin installé s'intègre à l'intérieur de l'interface (comme une extension VS Code).

Ajout PUR : aucun comportement existant n'est modifié. Sans dossier `extensions/`, ce module ne fait rien.

Où : <dossier plugins>/extensions/<id>/extension.py (+ extension.json facultatif) ou <dossier plugins>/extensions/<id>.py.
Les plugins-fenêtres historiques (<dossier plugins>/*.py) ne sont pas concernés : aucun conflit.

Contrat d'une extension (extension.py) :
    def activate(api): ...      # obligatoire — reçoit l'API ci-dessous
    def deactivate(): ...       # facultatif — tout ce qui a été enregistré via `api` est de toute façon retiré
extension.json (facultatif) : {"name": "...", "version": "1.0", "api": 1, "enabled": true}

Ce que l'API permet (tout renvoie un « disposer » : l'appeler retire l'ajout ; tout est retiré à la désactivation) :
    api.on("file.saved", cb)                 événements de l'application (« * » et « file.* » acceptés) ; cb(evt) tourne sur le thread GTK
    api.add_command(id, titre, cb, accel)    commande (action GIO « app.ext-… », raccourci facultatif) ; api.run_command(id)
    api.add_widget(zone, widget)             ajoute un widget dans l'interface : "editor.toolbar", "editor.tabs", "control_panel", "file_panel"
    api.add_button(zone, label|icon, cb)     raccourci de add_widget
    api.wrap(obj, "methode", f)              CHANGE un comportement : f(orig, *a, **k) remplace l'appel ; api.before / api.after l'observent
    api.add_css(texte)  api.timeout(ms, cb)  api.run_async(travail, on_done)  api.toast(texte)  api.log(texte)
    api.storage                              petit stockage JSON persistant de l'extension ; api.path = son dossier
    api.window / .editor / .files / .control_panel / .app    objets réels de l'interface, pour aller plus loin

Garanties pour que l'interface ne soit JAMAIS bloquée ni cassée par une extension :
  • chargement du fichier sur un thread d'arrière-plan, activate() ensuite sur le thread GTK en tâche différée (idle) ;
  • les événements sont remis au thread GTK en idle : l'émetteur n'attend jamais le code d'une extension ;
  • chaque appel d'extension est protégé : une exception est journalisée, jamais propagée dans l'application ;
  • un wrap qui échoue retombe sur le comportement d'origine (sans jamais rappeler deux fois l'original) ;
  • une extension qui accumule MAX_ERRORS erreurs est désactivée seule, tout est restauré ;
  • un appel plus long que SLOW_MS sur le thread GTK est signalé dans le journal (Python ne peut pas l'interrompre).
Une extension tourne DANS le processus, avec les droits de l'application : n'installer que des extensions de confiance."""
from __future__ import annotations
import fnmatch
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

from .erreurs import journaliser_erreur
from .i18n import t, tf

API_VERSION = 1
MAX_ERRORS = 5
SLOW_MS = 150
CANCEL = object()   # retourné par un callback de api.before : l'appel d'origine est annulé (il renvoie None)

_PKG = "gscode_ext_"
_DEFAULT_AREAS = {   # zone -> conteneur Gtk.Box (ou équivalent avec .append) ; introuvable = ajout refusé, journalisé
    "editor.toolbar": lambda a: a.editor_view.btn_mono.get_parent(),
    "editor.tabs": lambda a: a.editor_view.tab_bar,
    "control_panel": lambda a: a.control_panel,
    "file_panel": lambda a: a.file_panel,
}


def _log(msg: str):
    try:
        from .config import global_log
        global_log(msg)
    except Exception:
        print(msg, flush=True)


class _Storage:
    """Dictionnaire JSON persistant (<dossier de l'extension>/state.json), écriture atomique, jamais d'exception."""

    def __init__(self, path: Path):
        self._p, self._d = path, {}
        if path.is_file():   # premier lancement : pas de fichier, ce n'est pas une erreur ; fichier illisible : journalisé, repart vide
            try:
                self._d = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                journaliser_erreur()

    def get(self, key, default=None):
        return self._d.get(key, default)

    def set(self, key, value):
        self._d[key] = value
        try:
            tmp = self._p.with_suffix(".tmp")
            tmp.write_text(json.dumps(self._d, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, self._p)
        except OSError:
            journaliser_erreur()


class Extension:
    """État d'une extension : id, dossier, module, erreurs, ajouts à retirer (dans l'ordre inverse) à la désactivation."""

    def __init__(self, ext_id: str, entry: Path, meta: dict):
        self.id, self.entry, self.dir = ext_id, entry, entry.parent
        self.pkg = entry.name == "extension.py"   # dossier-paquet (sinon : fichier seul, rangé directement dans extensions/)
        self.meta = meta
        self.name = meta.get("name") or ext_id
        self.module = None
        self.state = "found"       # found | active | failed | disabled
        self.errors = 0
        self.disposers: list = []


class ExtensionAPI:
    """Ce que reçoit activate(api). Une instance par extension ; ne garde aucune référence vers les autres extensions."""
    CANCEL = CANCEL
    version = API_VERSION

    def __init__(self, host: "ExtensionHost", ext: Extension):
        self._h, self._x = host, ext
        self.id, self.path = ext.id, ext.dir
        self.storage = _Storage(ext.dir / ("state.json" if ext.pkg else f"{ext.id}.state.json"))

    # objets réels de l'interface (accès direct : c'est ce qui permet de TOUT contrôler)
    app = property(lambda s: s._h.app)
    window = property(lambda s: getattr(s._h.app, "win", None))
    editor = property(lambda s: getattr(s._h.app, "editor_view", None))
    files = property(lambda s: getattr(s._h.app, "file_panel", None))
    control_panel = property(lambda s: getattr(s._h.app, "control_panel", None))
    config = property(lambda s: dict(getattr(s._h.app, "config", {}) or {}))   # copie : lecture seule

    def _track(self, undo):
        """Enregistre le retrait ; renvoie un disposer idempotent."""
        done = []

        def dispose():
            if not done:
                done.append(1)
                try:
                    undo()
                except Exception:
                    journaliser_erreur()
        self._x.disposers.append(dispose)
        return dispose

    # ── événements ────────────────────────────────────────────────────────────
    def on(self, pattern: str, cb):
        entry = (self._x, pattern, cb)
        self._h._subs.append(entry)
        return self._track(lambda: entry in self._h._subs and self._h._subs.remove(entry))

    # ── commandes ─────────────────────────────────────────────────────────────
    def add_command(self, cid: str, title: str, cb, accel: str | None = None):
        full = f"{self.id}.{cid}"
        self._h.commands[full] = {"title": title, "cb": cb, "ext": self._x}
        undo_gio = self._h._gio_action(full, accel, lambda *_: self._h.run_command(full))
        return self._track(lambda: (self._h.commands.pop(full, None), undo_gio()))

    def run_command(self, cid: str, *args):
        return self._h.run_command(cid if "." in cid else f"{self.id}.{cid}", *args)

    def commands(self) -> dict:
        return {k: v["title"] for k, v in self._h.commands.items()}

    # ── interface ─────────────────────────────────────────────────────────────
    def add_widget(self, area: str, widget) -> bool | object:
        box = self._h._area(area)
        if box is None or not hasattr(box, "append"):
            _log(tf("extensions.py:log_no_area", self.id, area))
            return False
        box.append(widget)
        return self._track(lambda: box.remove(widget))

    def add_button(self, area: str, cb, label: str = "", icon: str = "", tooltip: str = ""):
        from gi.repository import Gtk
        b = Gtk.Button(label=label or None, icon_name=icon or None, tooltip_text=tooltip or None, css_classes=["flat", "toolbar-btn"])
        b.connect("clicked", lambda *_: self._h.call(self._x, "button", cb))
        return self.add_widget(area, b)

    def add_css(self, css: str):
        from gi.repository import Gtk, Gdk
        p = Gtk.CssProvider()
        p.load_from_string(css) if hasattr(p, "load_from_string") else p.load_from_data(css.encode())
        disp = Gdk.Display.get_default()
        Gtk.StyleContext.add_provider_for_display(disp, p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
        return self._track(lambda: Gtk.StyleContext.remove_provider_for_display(disp, p))

    def toast(self, text: str):
        f = getattr(self._h.app, "_show_toast", None)
        if f:
            f(text)

    def log(self, text: str):
        _log(f"[{self.id}] {text}")

    # ── comportement : around / before / after ─────────────────────────────────
    def wrap(self, obj, name: str, around):
        """Remplace obj.name par un wrapper : around(orig, *a, **k). `orig(*a, **k)` appelle le comportement d'avant (ou celui d'une autre
        extension). Si around échoue : retombe sur l'original (un seul appel, jamais deux) ; si c'est l'original qui échoue, son erreur passe telle quelle."""
        raw_had = name in getattr(obj, "__dict__", {})
        raw = obj.__dict__[name] if raw_had else None
        orig, ext, live = getattr(obj, name), self._x, [True]

        def wrapper(*a, **k):
            if not live[0] or ext.state != "active":
                return orig(*a, **k)
            st = {"called": False, "exc": None, "res": None}

            def _orig(*a2, **k2):
                st["called"] = True
                try:
                    st["res"] = orig(*a2, **k2)
                    return st["res"]
                except BaseException as e:
                    st["exc"] = e
                    raise
            t0 = time.perf_counter()
            try:
                return around(_orig, *a, **k)
            except Exception as e:
                if e is st["exc"]:
                    raise
                self._h._error(ext, f"wrap {name}")
                return st["res"] if st["called"] else orig(*a, **k)
            finally:
                self._h._slow(ext, f"wrap {name}", t0)
        wrapper.__wrapped__ = orig
        setattr(obj, name, wrapper)

        def undo():
            live[0] = False   # un wrapper posé par-dessus le nôtre devient transparent : on ne casse pas la chaîne
            if getattr(obj, name, None) is wrapper:
                setattr(obj, name, raw) if raw_had else delattr(obj, name)
        return self._track(undo)

    def before(self, obj, name: str, cb):
        """cb(*a, **k) avant l'appel ; retourner api.CANCEL annule l'appel d'origine."""
        def around(orig, *a, **k):
            try:
                if cb(*a, **k) is CANCEL:
                    return None
            except Exception:
                self._h._error(self._x, f"before {name}")
            return orig(*a, **k)
        return self.wrap(obj, name, around)

    def after(self, obj, name: str, cb):
        """cb(résultat, *a, **k) après l'appel d'origine ; ne change pas le résultat (pour le changer : wrap)."""
        def around(orig, *a, **k):
            res = orig(*a, **k)
            try:
                cb(res, *a, **k)
            except Exception:
                self._h._error(self._x, f"after {name}")
            return res
        return self.wrap(obj, name, around)

    # ── temps / fond ───────────────────────────────────────────────────────────
    def timeout(self, ms: int, cb):
        """cb() toutes les `ms` ms sur le thread GTK ; renvoyer False l'arrête."""
        from gi.repository import GLib
        sid = GLib.timeout_add(ms, lambda: self._h.call(self._x, "timeout", cb) is not False)
        return self._track(lambda: GLib.source_remove(sid))

    def run_async(self, work, on_done=None, on_error=None):
        """work() sur un thread d'arrière-plan ; on_done(résultat) sur le thread GTK (protégé). L'extension ne bloque pas l'interface."""
        self._h._spawn(work, (lambda r: self._h.call(self._x, "on_done", on_done, r)) if on_done else None,
                       (lambda e: self._h.call(self._x, "on_error", on_error, e)) if on_error else None)


class ExtensionHost:
    """Découvre, charge, active et désactive les extensions ; relaie les événements ; protège l'application."""

    def __init__(self, app, post=None, spawn=None):
        self.app = app
        self.exts: dict[str, Extension] = {}
        self.commands: dict[str, dict] = {}
        self.areas = dict(_DEFAULT_AREAS)
        self._subs: list = []
        self._unbus = None
        self._post, self._spawn = post or self._glib_idle, spawn or self._run_async

    # ── dispatch vers le thread GTK / le fond (injectables pour les tests) ──────
    @staticmethod
    def _glib_idle(fn):
        from gi.repository import GLib
        GLib.idle_add(lambda: fn() and False)

    @staticmethod
    def _run_async(work, on_done=None, on_error=None):
        from .async_utils import run_async
        run_async(work, on_done=on_done, on_error=on_error)

    def register_area(self, name: str, getter):
        """Permet à l'application (ou à une extension) d'exposer une nouvelle zone : getter(app) -> conteneur."""
        self.areas[name] = getter

    def _area(self, name):
        try:
            return self.areas[name](self.app)
        except Exception:
            return None

    def _gio_action(self, full: str, accel, cb):
        """Action GIO « app.ext-<id>-<cmd> » (menus, raccourcis) ; retire l'action au dispose. Sans Gtk : sans effet."""
        try:
            from gi.repository import Gio
            name = "ext-" + "".join(c if c.isalnum() or c == "-" else "-" for c in full)   # noms d'action GIO : alphanumérique et « - »
            act = Gio.SimpleAction.new(name, None)
            act.connect("activate", cb)
            self.app.add_action(act)
            if accel:
                self.app.set_accels_for_action("app." + name, [accel])

            def undo():
                self.app.remove_action(name)
                self.app.set_accels_for_action("app." + name, [])
            return undo
        except Exception:
            return lambda: None

    # ── protection : aucune exception d'extension ne remonte dans l'application ───────────────────────────────────
    def call(self, ext: Extension, what: str, fn, *a):
        """Appelle fn(*a) en protégeant l'application. Retourne son résultat, ou None en cas d'erreur (compte pour le disjoncteur)."""
        if ext.state != "active" or fn is None:
            return None
        t0 = time.perf_counter()
        try:
            return fn(*a)
        except Exception:
            self._error(ext, what)
            return None
        finally:
            self._slow(ext, what, t0)

    def _slow(self, ext, what, t0):
        ms = (time.perf_counter() - t0) * 1000
        if ms > SLOW_MS:
            _log(tf("extensions.py:log_slow", ext.id, what, int(ms)))

    def _error(self, ext: Extension, what: str):
        journaliser_erreur()
        ext.errors += 1
        _log(tf("extensions.py:log_error", ext.id, what, ext.errors, MAX_ERRORS))
        if ext.errors >= MAX_ERRORS and ext.state == "active":
            self.deactivate(ext.id)
            f = getattr(self.app, "_show_toast", None)
            if f:
                f(tf("extensions.py:toast_disabled", ext.name, MAX_ERRORS))

    def run_command(self, full_id: str, *args):
        c = self.commands.get(full_id)
        return self.call(c["ext"], "command " + full_id, c["cb"], *args) if c else None

    # ── événements : l'émetteur ne fait que remettre au thread GTK ──────────────────────────────────────────────────
    def _on_event(self, evt: dict):
        for ext, pattern, cb in list(self._subs):
            if ext.state == "active" and fnmatch.fnmatchcase(evt.get("type", ""), pattern):
                self._post(lambda e=ext, c=cb: self.call(e, "event " + evt.get("type", ""), c, evt))

    # ── découverte / cycle de vie ───────────────────────────────────────────────────────────────────────────────────────
    def root(self) -> Path:
        cfg = getattr(self.app, "config", {}) or {}
        base = cfg.get("plugins_dir")
        if not base:
            from . import config
            base = config.work_subdir("plugins", create=False)
        return Path(base) / "extensions"

    def _disabled(self) -> set:
        try:
            return set(json.loads((self.root() / "disabled.json").read_text(encoding="utf-8")))
        except (OSError, ValueError):
            return set()

    def set_enabled(self, ext_id: str, enabled: bool):
        """Mémorise (disabled.json) et applique tout de suite : activation ou désactivation à chaud."""
        off = self._disabled()
        (off.discard if enabled else off.add)(ext_id)
        try:
            self.root().mkdir(parents=True, exist_ok=True)
            (self.root() / "disabled.json").write_text(json.dumps(sorted(off)), encoding="utf-8")
        except OSError:
            journaliser_erreur()
        if enabled:
            self.load(ext_id)
        else:
            self.deactivate(ext_id)

    def discover(self) -> list[Extension]:
        found, off = [], self._disabled()
        try:
            entries = sorted(self.root().iterdir())
        except OSError:
            return []
        for p in entries:
            if p.name.startswith(("_", ".")):
                continue
            entry = p / "extension.py" if p.is_dir() else p if p.suffix == ".py" else None
            if entry is None or not entry.is_file():
                continue
            meta = {}
            mf = p / "extension.json" if p.is_dir() else None
            if mf and mf.is_file():
                try:
                    meta = json.loads(mf.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    journaliser_erreur()
            ext = Extension(p.stem if not p.is_dir() else p.name, entry, meta)
            if ext.id in off or meta.get("enabled") is False:
                ext.state = "disabled"
            elif int(meta.get("api", API_VERSION)) > API_VERSION:
                ext.state = "failed"
                _log(tf("extensions.py:log_api", ext.id, meta.get("api")))
            found.append(ext)
        return found

    def start(self):
        """Branche le relais d'événements puis charge chaque extension (fichier en fond, activate() sur le thread GTK en idle)."""
        if getattr(self.app, "config", {}).get("extensions_enabled", True) is False:
            return
        bus = getattr(self.app, "event_bus", None)
        if bus is not None and hasattr(bus, "add_listener") and self._unbus is None:
            self._unbus = bus.add_listener(self._on_event)
        for ext in self.discover():
            self.exts[ext.id] = ext
            if ext.state == "found":
                self._load_async(ext)

    def _load_async(self, ext: Extension):
        self._spawn(lambda: self._import(ext), lambda mod: self._activate(ext, mod),
                    lambda e: self._fail(ext, e))

    def load(self, ext_id: str):
        """(Re)charge une extension depuis le disque — rechargement à chaud pendant le développement."""
        old = self.exts.get(ext_id)
        if old:
            self.deactivate(ext_id)
        for ext in self.discover():
            if ext.id == ext_id and ext.state == "found":
                self.exts[ext_id] = ext
                self._load_async(ext)

    @staticmethod
    def _import(ext: Extension):
        """Import du fichier (peut être lent : jamais sur le thread GTK). Dossier chargé comme paquet : « from . import aide » fonctionne."""
        name = _PKG + ext.id.replace("-", "_").replace(".", "_")
        spec = importlib.util.spec_from_file_location(name, ext.entry, submodule_search_locations=[str(ext.entry.parent)] if ext.pkg else None)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        try:
            spec.loader.exec_module(mod)
        except BaseException:
            sys.modules.pop(name, None)
            raise
        return mod

    def _fail(self, ext, exc):
        ext.state = "failed"
        _log(tf("extensions.py:log_failed", ext.id, f"{type(exc).__name__}: {exc}"))

    def _activate(self, ext: Extension, mod):
        ext.module, ext.state = mod, "active"
        act = getattr(mod, "activate", None)
        if not callable(act):
            return self._fail(ext, TypeError("activate(api) missing"))
        t0 = time.perf_counter()
        try:
            act(ExtensionAPI(self, ext))
        except Exception as e:
            self._dispose(ext)
            return self._fail(ext, e)
        self._slow(ext, "activate", t0)
        _log(tf("extensions.py:log_loaded", ext.name))

    def _dispose(self, ext: Extension):
        while ext.disposers:
            ext.disposers.pop()()
        self._subs[:] = [s for s in self._subs if s[0] is not ext]

    def deactivate(self, ext_id: str):
        ext = self.exts.get(ext_id)
        if not ext or ext.state != "active":
            return
        ext.state = "disabled"   # d'abord : plus aucun callback ne part pendant le démontage
        d = getattr(ext.module, "deactivate", None)
        if callable(d):
            try:
                d()
            except Exception:
                journaliser_erreur()
        self._dispose(ext)
        sys.modules.pop(_PKG + ext.id.replace("-", "_").replace(".", "_"), None)

    def stop(self):
        """Fermeture de l'application : désactive tout (deactivate() de chaque extension) et débranche le relais."""
        for ext_id in list(self.exts):
            self.deactivate(ext_id)
        if self._unbus:
            self._unbus()
            self._unbus = None

    def status(self) -> list[dict]:
        """[{id, name, state, errors}] — pour une page de gestion ou l'API REST."""
        return [{"id": e.id, "name": e.name, "state": e.state, "errors": e.errors} for e in self.exts.values()]
