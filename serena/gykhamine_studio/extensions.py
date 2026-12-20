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
    api.on_window(motif, cb, on_close)       atteint les FENÊTRES des plugins et des interfaces GTK de projet : cb(win, info) pour celles déjà ouvertes
                                             et pour chacune dès son ouverture (api.wrap(win, "methode", f) change alors son comportement) ;
                                             api.windows() / api.window_of(nom) les listent ; événements « window.opened » / « window.closed »

Priorité : le PLUS RÉCENT L'EMPORTE, partout (méthode, raccourci, bouton). Les extensions sont chargées DANS L'ORDRE (order.json, rang 1 d'abord ; une
extension nouvelle prend le dernier rang) : le dernier rang est donc le plus prioritaire, le rang 1 le moins. Le rang n n'est lancé
que lorsque tous les rangs inférieurs sont résolus : active, désactivée par l'utilisateur, ou ÉCARTÉE après MAX_ATTEMPTS échecs de chargement (on passe
alors à la suivante). Gestion à chaud : set_enabled, load (recharge aussi les sous-modules), reload_all, uninstall, move, refresh, status.

Conflits (host.conflicts(), status()[i]["conflicts"], api.conflicts(), événement « extension.conflict », journal + notification, page de gestion) —
signalés AU MOMENT où ils naissent, jamais bloquants, jamais destructeurs :
  • méthode : deux extensions actives changent le comportement de la MÊME méthode du même objet (api.wrap / before / after). Une chaîne par
    (objet, méthode), UNE couche indépendante par extension : retirer, désactiver, recharger ou désinstaller n'importe laquelle (première, milieu,
    dernière) ne touche pas aux autres ; la méthode d'origine n'est rétablie que lorsque la dernière couche part ;
  • bouton / widget : même nom (libellé, sinon info-bulle, sinon icône) dans la même zone : les deux restent affichés, le plus récent garde son aspect,
    l'ancien reçoit le nom de son extension ; si le plus récent part, l'ancien retrouve exactement son aspect d'origine ;
  • raccourci : le plus récent l'obtient (l'application, elle, garde ses propres raccourcis) ; s'il part, le précédent le retrouve ;
  • commande : nom d'action GIO toujours unique ; un ajout refusé (zone absente, widget déjà placé, méthode inexistante) est journalisé sans rien casser.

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
import shutil
import sys
import time
import weakref
from pathlib import Path

from .erreurs import journaliser_erreur
from .i18n import t, tf

API_VERSION = 1
MAX_ERRORS = 5
MAX_ATTEMPTS = 3    # échecs de chargement avant d'écarter l'extension et de passer à la suivante (ordre de priorité)
SLOW_MS = 150
CANCEL = object()   # retourné par un callback de api.before : l'appel d'origine est annulé (il renvoie None)
_HOTE = None        # hôte vivant : l'application annonce ses fenêtres sans connaître l'hôte (annoncer_fenetre)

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


def annoncer_fenetre(win, kind: str, name: str):
    """« Cette fenêtre (kind : "plugin" ou "projet_gtk") vient de s'ouvrir » : appelé par l'application. Sans hôte : sans effet ; ne lève jamais."""
    if _HOTE is not None:
        try:
            _HOTE.window_opened(win, kind, name)
        except Exception:
            journaliser_erreur()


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


def _ref(obj):
    """Référence faible vers obj (ou, pour un objet qui n'en accepte pas, une référence directe)."""
    try:
        return weakref.ref(obj)
    except TypeError:
        return lambda: obj


def _distinct(exts: list) -> list:
    """Extensions sans doublon, dans l'ordre d'arrivée."""
    out = []
    for e in exts:
        if not any(e is o for o in out):
            out.append(e)
    return out


def _ui_key(widget) -> str:
    """Nom d'un élément d'interface pour détecter les doublons : libellé, sinon info-bulle, sinon icône (insensible à la casse). Vide = sans nom."""
    for m in ("get_label", "get_tooltip_text", "get_icon_name"):
        f = getattr(widget, m, None)
        try:
            v = f() if f else None
        except Exception:
            v = None
        if isinstance(v, str) and v.strip():
            return v.strip().casefold()
    return ""


def _safe_get(widget, m):
    try:
        f = getattr(widget, m, None)
        return f() if f else None
    except Exception:
        return None


class _Layer:
    """Couche de comportement posée par UNE extension sur UNE méthode (api.wrap / before / after). Indépendante des couches des autres extensions."""
    __slots__ = ("ext", "around", "name", "live", "slot")

    def __init__(self, ext, around, name, slot):
        self.ext, self.around, self.name, self.live = ext, around, name, True
        self.slot = weakref.ref(slot)   # la case vit autant que l'objet : une extension ne le retient pas en mémoire

    def usable(self) -> bool:
        return self.live and self.ext.state == "active"


class _Slot:
    """Chaîne de couches d'un couple (objet, méthode). UN seul répartiteur est posé sur l'objet ; chaque extension y tient une couche.
    Retirer une couche (la première, celle du milieu ou la dernière) ne touche pas aux autres ; l'original n'est rétabli que quand la dernière part."""

    def __init__(self, host: "ExtensionHost", obj, name: str):
        self.host, self.name, self.obj, self.layers = host, name, _ref(obj), []
        d = getattr(obj, "__dict__", {})
        self.raw_had = name in d
        self.raw = d[name] if self.raw_had else None
        self.base = getattr(obj, name)   # AttributeError si la méthode n'existe pas : l'appelant journalise et refuse l'ajout

        def dispatcher(*a, **k):
            return self.run(list(self.layers), len(self.layers) - 1, a, k)   # instantané : un retrait pendant l'appel ne casse pas la chaîne
        dispatcher.__wrapped__ = self.base
        self.dispatcher = dispatcher
        setattr(obj, name, dispatcher)

    def run(self, layers: list, i: int, a: tuple, k: dict):
        """Exécute la couche i (la plus récente d'abord) ; `orig` passe à la couche précédente, puis à la méthode d'origine."""
        while i >= 0 and not layers[i].usable():
            i -= 1   # extension retirée, désactivée ou écartée : couche transparente
        if i < 0:
            return self.base(*a, **k)
        layer, j = layers[i], i
        st = {"called": False, "exc": None, "res": None}

        def nxt(*a2, **k2):
            return self.run(layers, j - 1, a2, k2)

        def orig(*a2, **k2):
            st["called"] = True
            try:
                st["res"] = nxt(*a2, **k2)
                return st["res"]
            except BaseException as e:
                st["exc"] = e
                raise
        t0 = time.perf_counter()
        try:
            return layer.around(orig, *a, **k)
        except Exception as e:
            if e is st["exc"]:
                raise   # l'erreur vient du comportement d'origine (ou d'une autre extension), pas de cette couche : elle passe telle quelle
            self.host._error(layer.ext, f"wrap {self.name}")
            return st["res"] if st["called"] else nxt(*a, **k)   # cette couche échoue : on retombe sur la suivante, un seul appel
        finally:
            self.host._slow(layer.ext, f"wrap {self.name}", t0)

    def remove(self, layer: _Layer):
        layer.live = False
        self.layers[:] = [l for l in self.layers if l is not layer]
        if self.layers:
            return   # d'autres extensions tiennent encore cette méthode : le répartiteur reste
        obj = self.obj()
        if obj is not None and getattr(obj, self.name, None) is self.dispatcher:   # sinon : quelqu'un d'autre a repris la main, on n'y touche pas
            try:
                setattr(obj, self.name, self.raw) if self.raw_had else delattr(obj, self.name)
            except Exception:
                journaliser_erreur()
        self.host._drop_slot(self)

    def label(self) -> str:
        obj = self.obj()
        return f"{getattr(obj, '__name__', None) or type(obj).__name__}.{self.name}"


class Extension:
    """État d'une extension : id, dossier, module, erreurs, ajouts à retirer (dans l'ordre inverse) à la désactivation."""

    def __init__(self, ext_id: str, entry: Path, meta: dict):
        self.id, self.entry, self.dir = ext_id, entry, entry.parent
        self.pkg = entry.name == "extension.py"   # dossier-paquet (sinon : fichier seul, rangé directement dans extensions/)
        self.meta = meta
        self.name = meta.get("name") or ext_id
        self.module = None
        self.state = "found"       # found (en attente de son rang) | loading | active | failed (écartée) | disabled | idle (installée, jamais chargée sans demande)
        self.errors = 0            # erreurs d'exécution (disjoncteur MAX_ERRORS)
        self.attempts = 0          # échecs de chargement (MAX_ATTEMPTS)
        self.reason = ""           # dernière cause d'écart, affichée par la gestion
        self.sig = 0               # signature des fichiers au chargement : différente de celle du disque = modifiée depuis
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
        entry = {"title": title, "cb": cb, "ext": self._x}
        self._h.commands[full] = entry
        undo_gio = self._h._gio_action(full, accel, lambda *_: self._h.run_command(full), self._x)

        def undo():
            if self._h.commands.get(full) is entry:   # la même commande ré-enregistrée plus tard n'est pas retirée par le disposer de la première
                self._h.commands.pop(full, None)
            undo_gio()
        return self._track(undo)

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
        entry = {"ext": self._x, "area": area, "widget": widget, "key": _ui_key(widget), "dup": False}
        try:
            box.append(widget)
        except Exception:   # widget déjà placé ailleurs, zone fermée… : refusé, l'extension et l'interface continuent
            journaliser_erreur()
            _log(tf("extensions.py:log_widget_refused", self.id, area))
            return False
        entry["label0"], entry["tip0"] = _safe_get(widget, "get_label"), _safe_get(widget, "get_tooltip_text")
        self._h._ui.append(entry)
        self._h._changed()   # même nom qu'un élément d'une autre extension : signalé, distingué

        def undo():
            self._h._ui[:] = [e for e in self._h._ui if e is not entry]
            try:
                gp = getattr(widget, "get_parent", None)
                if gp is None or gp() is box:   # ne retire que ce qu'on a posé, là où on l'a posé
                    box.remove(widget)
            finally:
                self._h._changed()   # l'autre élément, seul désormais, retrouve son aspect d'origine
        return self._track(undo)

    def conflicts(self) -> list[dict]:
        """Conflits en cours qui concernent cette extension : [{kind: "method" | "button" | "accel", target, exts: [ids]}]."""
        return [c for c in self._h.conflicts() if self.id in c["exts"]]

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
        try:
            slot = self._h._slot(obj, name)
        except Exception:   # méthode inexistante, objet qui refuse la modification… : refusé et journalisé, l'extension et l'interface continuent
            journaliser_erreur()
            _log(tf("extensions.py:log_wrap_refused", self.id, name))
            return lambda: None
        layer = _Layer(self._x, around, name, slot)
        slot.layers.append(layer)   # une couche PROPRE à cette extension : les retraits des autres ne la touchent pas, et inversement
        self._h._changed()          # une autre extension tient déjà cette méthode : conflit signalé

        def undo():
            s = layer.slot()
            try:
                if s is not None:
                    s.remove(layer)
            finally:
                layer.live = False
                self._h._changed()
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

    # ── fenêtres des plugins et des interfaces GTK de projet ───────────────────────
    def on_window(self, pattern: str, cb, on_close=None, kind: str | None = None):
        """cb(win, info) pour chaque fenêtre ouverte dont le nom (plugin, ou projet pour une interface GTK) correspond à `pattern` (fnmatch) :
        celles déjà ouvertes tout de suite, les autres dès leur ouverture. info = {id, kind: "plugin" | "projet_gtk", name} ; `kind` restreint le genre.
        on_close(info) à la fermeture. Avec `win`, api.wrap / api.before / api.after changent son comportement (retirés à la désactivation)."""
        sub = (self._x, pattern, kind, cb, on_close)
        self._h._wsubs.append(sub)
        self._h._replay(sub)
        return self._track(lambda: sub in self._h._wsubs and self._h._wsubs.remove(sub))

    def windows(self, pattern: str = "*", kind: str | None = None) -> list[dict]:
        """Fenêtres ouvertes en ce moment : [{id, kind, name, window}]."""
        return self._h.windows(pattern, kind)

    def window_of(self, name: str, kind: str | None = None):
        """La fenêtre ouverte de ce plugin / projet, ou None (pas ouverte)."""
        return next((w["window"] for w in self._h.windows(name, kind)), None)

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
        self._wins: list[dict] = []    # fenêtres annoncées : {id, kind, name, ref}
        self._wsubs: list = []         # abonnés api.on_window : (ext, motif, genre, cb, on_close)
        self._wseq, self._sonde_on, self._stopped = 0, False, False
        self._unbus = None
        self._slots = weakref.WeakValueDictionary()   # (id(objet), méthode) -> _Slot : meurt avec l'objet, ne le retient pas
        self._ui: list[dict] = []        # éléments d'interface posés par les extensions (add_widget / add_button)
        self._accels: dict[str, list] = {}   # raccourci normalisé -> [(nom d'action, extension)] dans l'ordre d'arrivée : le DERNIER le détient
        self._actions: dict[str, str] = {}   # noms d'action GIO réservés -> id de commande
        self._seen: set = set()          # conflits déjà signalés (oublié quand le conflit disparaît : il sera resignalé s'il revient)
        self._post, self._spawn = post or self._glib_idle, spawn or self._run_async
        global _HOTE
        _HOTE = self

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

    def _gio_action(self, full: str, accel, cb, ext=None):
        """Action GIO « app.ext-<id>-<cmd> » (menus, raccourcis) ; renvoie son retrait. Le nom est TOUJOURS unique (deux ids différents qui donnent le même nom
        après normalisation ne s'écrasent pas) ; un raccourci n'est donné qu'à une seule action : le premier arrivé le garde, le suivant le reçoit si lui part.
        Sans Gtk : seul le registre est tenu (les conflits restent détectés)."""
        base = "ext-" + "".join(c if c.isalnum() or c == "-" else "-" for c in full)   # noms d'action GIO : alphanumérique et « - »
        name, n = base, 2
        while name in self._actions or self._app_has_action(name):
            name, n = f"{base}-{n}", n + 1
        self._actions[name] = full
        key = self._accel_key(accel) if accel else ""
        if key:
            self._accels.setdefault(key, []).append((name, ext))
        act = None
        try:
            from gi.repository import Gio
            act = Gio.SimpleAction.new(name, None)
            act.connect("activate", cb)
            self.app.add_action(act)
        except Exception:
            act = None
        self._apply_accel(key)
        self._changed()

        def undo():
            self._actions.pop(name, None)
            if key:
                self._accels[key] = [c for c in self._accels.get(key, []) if c[0] != name]
                if not self._accels[key]:
                    del self._accels[key]
            self._set_accels(name, [])
            if act is not None:
                try:
                    self.app.remove_action(name)
                except Exception:
                    journaliser_erreur()
            self._apply_accel(key)   # le raccourci passe à l'extension suivante qui le réclamait
            self._changed()
        return undo

    def _app_has_action(self, name: str) -> bool:
        try:
            return self.app.lookup_action(name) is not None
        except Exception:
            return False

    @staticmethod
    def _accel_key(accel: str) -> str:
        """Forme normalisée d'un raccourci (« <Ctrl>K » = « <Control>k »)."""
        try:
            from gi.repository import Gtk
            ok, k, m = Gtk.accelerator_parse(accel)
            if ok:
                return Gtk.accelerator_name(k, m)
        except Exception:
            pass
        return accel.strip().casefold()

    def _set_accels(self, name: str, accels: list):
        try:
            self.app.set_accels_for_action("app." + name, accels)
        except Exception:
            pass

    def _builtin_accel(self, key: str) -> list:
        """Actions de l'APPLICATION (hors extensions) qui utilisent déjà ce raccourci."""
        try:
            return [n for n in self.app.get_actions_for_accel(key) if not str(n).startswith("app.ext-")]
        except Exception:
            return []

    def _apply_accel(self, key: str):
        """Un raccourci = au plus une action : la DERNIÈRE réclamante (l'extension la plus récente l'emporte), sauf si l'application l'utilise déjà."""
        if not key:
            return
        claims = self._accels.get(key, [])
        for n, _ in claims:
            self._set_accels(n, [])
        if claims and not self._builtin_accel(key):
            self._set_accels(claims[-1][0], [key])

    # ── conflits : détectés sur l'état VIVANT (un conflit disparaît tout seul quand l'une des deux extensions part) ──────────
    def _slot(self, obj, name: str) -> _Slot:
        key = (id(obj), name)
        s = self._slots.get(key)
        if s is not None and s.obj() is obj and getattr(obj, name, None) is s.dispatcher:
            return s
        s = _Slot(self, obj, name)   # lève si la méthode n'existe pas ou si l'objet refuse la modification : rien n'a été posé
        self._slots[key] = s
        return s

    def _drop_slot(self, slot: _Slot):
        for k, v in list(self._slots.items()):
            if v is slot:
                self._slots.pop(k, None)

    def conflicts(self) -> list[dict]:
        """Conflits en cours : [{kind: "method" | "button" | "accel", target, exts: [ids dans l'ordre d'arrivée]}] (« app » = l'application elle-même)."""
        out = []
        for slot in list(self._slots.values()):
            exts = _distinct([l.ext for l in slot.layers if l.usable()])
            if len(exts) > 1:
                out.append({"kind": "method", "target": slot.label(), "exts": [e.id for e in exts]})
        groups: dict = {}
        for e in self._ui:
            if e["key"]:
                groups.setdefault((e["area"], e["key"]), []).append(e["ext"])
        for (area, key), es in groups.items():
            exts = _distinct(es)
            if len(exts) > 1:
                out.append({"kind": "button", "target": f"{area} / {key}", "exts": [e.id for e in exts]})
        for accel, claims in self._accels.items():
            exts = _distinct([x for _, x in claims if x is not None])
            builtin = bool(self._builtin_accel(accel))
            if len(exts) > 1 or (exts and builtin):
                out.append({"kind": "accel", "target": accel, "exts": [e.id for e in exts] + (["app"] if builtin else [])})
        return out

    def _changed(self):
        """Après tout ajout ou retrait : redistingue les éléments homonymes, signale les conflits nouveaux. Ne lève jamais."""
        try:
            self._refresh_ui()
            self._report_conflicts()
        except Exception:
            journaliser_erreur()

    def _refresh_ui(self):
        """Le plus récent garde son aspect ; ses homonymes plus anciens, posés par une AUTRE extension, reçoivent le nom de la leur (libellé, info-bulle).
        Idempotent : quand l'autre disparaît, l'élément retrouve exactement son aspect d'origine."""
        premiers: dict = {}
        for e in reversed(self._ui):
            dup = False
            if e["key"]:
                dup = premiers.setdefault((e["area"], e["key"]), e["ext"]) is not e["ext"]
            self._decorate(e, dup)

    @staticmethod
    def _decorate(e: dict, dup: bool):
        if e["dup"] == dup:
            return
        e["dup"] = dup
        w, nom, lab, tip = e["widget"], e["ext"].name, e["label0"], e["tip0"]
        try:
            if dup:
                if lab and hasattr(w, "set_label"):
                    w.set_label(f"{lab} ({nom})")
                if hasattr(w, "set_tooltip_text"):
                    w.set_tooltip_text(f"{tip or lab or e['key']} — {nom}")
                if hasattr(w, "add_css_class"):
                    w.add_css_class("ext-conflict")
            else:
                if lab and hasattr(w, "set_label"):
                    w.set_label(lab)
                if hasattr(w, "set_tooltip_text"):
                    w.set_tooltip_text(tip)
                if hasattr(w, "remove_css_class"):
                    w.remove_css_class("ext-conflict")
        except Exception:
            journaliser_erreur()

    def _report_conflicts(self):
        courants = {(c["kind"], c["target"], tuple(sorted(c["exts"]))): c for c in self.conflicts()}
        for sig, c in courants.items():
            if sig in self._seen:
                continue
            noms = ", ".join(self.exts[i].name if i in self.exts else i for i in c["exts"])
            genre = t("extensions.py:kind_" + c["kind"])
            _log(tf("extensions.py:log_conflict", genre, c["target"], noms))
            f = getattr(self.app, "_show_toast", None)
            if f:
                f(tf("extensions.py:toast_conflict", genre, c["target"], noms))
            bus = getattr(self.app, "event_bus", None)
            if bus is not None:
                bus.emit("extension.conflict", dict(c))
        self._seen = set(courants)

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
            ext.reason = tf("extensions.py:reason_errors", MAX_ERRORS)
            self.deactivate(ext.id, "failed")   # écartée (et non « désactivée » : ce n'est pas un choix de l'utilisateur)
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

    def _write_json(self, name: str, data):
        """disabled.json, order.json : écriture atomique, jamais d'exception."""
        try:
            self.root().mkdir(parents=True, exist_ok=True)
            tmp = self.root() / (name + ".tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, self.root() / name)
        except OSError:
            journaliser_erreur()

    def _ordre(self, ids: list) -> list:
        """Ordre de priorité (order.json), rang 1 d'abord. Une extension nouvelle (juste installée) prend le DERNIER rang ; l'ordre est mémorisé."""
        try:
            saved = [i for i in json.loads((self.root() / "order.json").read_text(encoding="utf-8")) if isinstance(i, str)]
        except (OSError, ValueError):
            saved = []
        order = [i for i in saved if i in ids] + [i for i in ids if i not in saved]
        if order != saved:
            self._write_json("order.json", order)
        return order

    def set_enabled(self, ext_id: str, enabled: bool):
        """Mémorise (disabled.json) et applique tout de suite : activation ou désactivation à chaud. Une activation attend son rang (chaîne de priorité)."""
        off = self._disabled()
        (off.discard if enabled else off.add)(ext_id)
        self._write_json("disabled.json", sorted(off))
        if enabled:
            self.load(ext_id)
        else:
            self.deactivate(ext_id)
            self._pump()   # une extension désactivée ne retient plus les suivantes

    def discover(self) -> list[Extension]:
        """Extensions du disque, DANS L'ORDRE DE PRIORITÉ."""
        found, off = [], self._disabled()
        try:
            self.root().mkdir(parents=True, exist_ok=True)   # dossier des extensions manquant : créé automatiquement
        except OSError:
            journaliser_erreur()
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
                ext.state, ext.attempts = "failed", MAX_ATTEMPTS   # jamais retentée : le code ne changera pas l'API exigée
                ext.reason = tf("extensions.py:reason_api", meta.get("api"))
                _log(tf("extensions.py:log_api", ext.id, meta.get("api")))
            found.append(ext)
        rank = self._ordre([e.id for e in found])
        found.sort(key=lambda e: rank.index(e.id))
        return found

    def start(self):
        """Branche le relais d'événements, découvre les extensions puis les charge dans l'ordre de priorité."""
        if getattr(self.app, "config", {}).get("extensions_enabled", True) is False:
            return
        self._stopped = False
        bus = getattr(self.app, "event_bus", None)
        if bus is not None and hasattr(bus, "add_listener") and self._unbus is None:
            self._unbus = bus.add_listener(self._on_event)
        self.exts = {e.id: e for e in self.discover()}
        self._pump()

    # ── chaîne de priorité : une extension à la fois, chacune après toutes celles de rang inférieur ──────────────────────
    def _pump(self):
        """Lance la première extension en attente, si aucune n'est en cours de chargement. Les rangs inférieurs étant tous résolus
        (active, écartée, désactivée, non chargée), l'attente de l'extension n°1 est exactement ce qui retient la n°2."""
        if self._stopped:
            return
        for ext in self.exts.values():
            if ext.state == "loading":
                return
            if ext.state == "found":
                return self._launch(ext)

    def _launch(self, ext: Extension):
        ext.state, ext.sig = "loading", self._signature(ext)
        ext.attempts += 1
        self._spawn(lambda: self._import(ext), lambda mod: self._activate(ext, mod), lambda e: self._fail(ext, e))

    def load(self, ext_id: str):
        """(Re)charge une extension depuis le disque, à chaud : démonte l'ancienne (sous-modules compris), relit tout, puis la remet dans la chaîne."""
        old = self.exts.get(ext_id)
        if old and old.state == "loading":
            return
        if old:
            self.deactivate(ext_id)
        for ext in self.discover():
            if ext.id == ext_id and ext.state == "found":
                self.exts[ext_id] = ext
        self._pump()

    def reload_all(self):
        """Redémarre toute la chaîne à chaud : retrait dans l'ordre inverse (le dernier arrivé part le premier), rechargement dans l'ordre de priorité."""
        for ext_id in reversed(list(self.exts)):
            self.deactivate(ext_id)
        self.exts = {e.id: e for e in self.discover()}
        self._pump()

    def refresh(self):
        """Prend en compte les installations et suppressions faites à la main depuis le dernier balayage. Une extension nouvelle n'est PAS lancée
        (état « idle ») : l'activation reste un choix de l'utilisateur."""
        vues = {e.id: e for e in self.discover()}
        for i in [i for i in self.exts if i not in vues]:
            self.deactivate(i)
        for i, e in vues.items():
            if i not in self.exts:
                e.state = "idle" if e.state == "found" else e.state
                self.exts[i] = e
        self.exts = {i: self.exts[i] for i in vues}

    def move(self, ext_id: str, delta: int) -> bool:
        """Change le rang (delta -1 = chargée plus tôt, donc MOINS prioritaire : le plus récent l'emporte). Mémorisé ; appliqué au prochain démarrage ou à reload_all()."""
        ids = list(self.exts)
        if ext_id not in ids:
            return False
        i = ids.index(ext_id)
        ids.insert(max(0, min(len(ids) - 1, i + delta)), ids.pop(i))
        self.exts = {k: self.exts[k] for k in ids}
        self._write_json("order.json", ids)
        return True

    def uninstall(self, ext_id: str) -> bool:
        """Désactive puis supprime l'extension (dossier, ou fichier et son état) et l'oublie (ordre, liste des désactivées). Jamais hors du dossier des extensions."""
        ext = self.exts.get(ext_id)
        cible = (ext.dir if ext.pkg else ext.entry) if ext else None
        if cible is None or cible.resolve().parent != self.root().resolve():
            return False
        self.deactivate(ext_id)
        try:
            if ext.pkg:
                shutil.rmtree(cible)
            else:
                cible.unlink()
                (ext.dir / f"{ext_id}.state.json").unlink(missing_ok=True)
        except OSError:
            journaliser_erreur()
            return False
        self.exts.pop(ext_id, None)
        self._write_json("order.json", list(self.exts))
        self._write_json("disabled.json", sorted(self._disabled() - {ext_id}))
        self._pump()
        return True

    @staticmethod
    def _signature(ext: Extension) -> int:
        """Date de modification la plus récente des .py / .json de l'extension (hors state.json, qui change tout seul)."""
        base, best = (ext.dir if ext.pkg else ext.entry), 0
        try:
            for d, sub, files in (os.walk(base) if ext.pkg else [(base.parent, [], [base.name])]):
                sub[:] = [s for s in sub if not s.startswith((".", "__pycache__", "exports"))]
                for f in files:
                    if f.endswith((".py", ".json")) and f != "state.json":
                        best = max(best, os.stat(os.path.join(d, f)).st_mtime_ns)
        except OSError:
            pass
        return best

    @staticmethod
    def _modname(ext: Extension) -> str:
        return _PKG + ext.id.replace("-", "_").replace(".", "_")

    @staticmethod
    def _import(ext: Extension):
        """Import du fichier (peut être lent : jamais sur le thread GTK). Dossier chargé comme paquet : « from . import aide » fonctionne."""
        name = ExtensionHost._modname(ext)
        spec = importlib.util.spec_from_file_location(name, ext.entry, submodule_search_locations=[str(ext.entry.parent)] if ext.pkg else None)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        try:
            spec.loader.exec_module(mod)
        except BaseException:
            sys.modules.pop(name, None)
            raise
        return mod

    def _purge(self, ext: Extension):
        """Oublie le module principal ET ses sous-modules : sans cela, une modification de core/ ne serait pas vue au rechargement."""
        pre = self._modname(ext)
        for n in [n for n in sys.modules if n == pre or n.startswith(pre + ".")]:
            sys.modules.pop(n, None)

    def _fail(self, ext, exc):
        """Échec de chargement : nouvelle tentative (jusqu'à MAX_ATTEMPTS) ; au-delà l'extension est ÉCARTÉE et la chaîne passe à la suivante."""
        ext.reason = f"{type(exc).__name__}: {exc}"
        self._dispose(ext)
        self._purge(ext)
        _log(tf("extensions.py:log_failed", ext.id, ext.reason))
        if self.exts.get(ext.id) is ext and ext.state in ("loading", "active"):
            ext.state = "found" if ext.attempts < MAX_ATTEMPTS else "failed"
            if ext.state == "failed":
                f = getattr(self.app, "_show_toast", None)
                if f:
                    f(tf("extensions.py:toast_skipped", ext.name, MAX_ATTEMPTS))
        self._pump()

    def _activate(self, ext: Extension, mod):
        if self.exts.get(ext.id) is not ext or ext.state != "loading":   # désactivée ou désinstallée pendant l'import
            self._purge(ext)
            return self._pump()
        ext.module, ext.state = mod, "active"
        act = getattr(mod, "activate", None)
        if not callable(act):
            return self._fail(ext, TypeError("activate(api) missing"))
        t0 = time.perf_counter()
        try:
            act(ExtensionAPI(self, ext))
        except Exception as e:
            return self._fail(ext, e)
        self._slow(ext, "activate", t0)
        ext.reason = ""
        _log(tf("extensions.py:log_loaded", ext.name))
        self._pump()

    def _dispose(self, ext: Extension):
        while ext.disposers:
            ext.disposers.pop()()
        self._subs[:] = [s for s in self._subs if s[0] is not ext]
        self._ui[:] = [e for e in self._ui if e["ext"] is not ext]   # filet : rien de cette extension ne reste référencé
        self._changed()

    def deactivate(self, ext_id: str, final: str = "disabled"):
        """Démonte l'extension (deactivate(), puis tout ce qu'elle a ajouté) et la met dans l'état `final` ("failed" = écartée). Une extension qui n'était
        pas active (en attente, en cours de chargement) prend simplement cet état : la chaîne ne l'attendra plus."""
        ext = self.exts.get(ext_id)
        if not ext:
            return
        actif = ext.state == "active"
        ext.state = final   # d'abord : plus aucun callback ne part pendant le démontage
        if not actif:
            return
        d = getattr(ext.module, "deactivate", None)
        if callable(d):
            try:
                d()
            except Exception:
                journaliser_erreur()
        self._dispose(ext)
        self._purge(ext)

    def stop(self):
        """Fermeture de l'application : désactive tout (deactivate() de chaque extension, dernier rang d'abord) et débranche le relais."""
        global _HOTE
        self._stopped = True
        for ext_id in reversed(list(self.exts)):
            self.deactivate(ext_id)
        if self._unbus:
            self._unbus()
            self._unbus = None
        if _HOTE is self:
            _HOTE = None

    def status(self) -> list[dict]:
        """[{id, name, version, rank, state, errors, attempts, reason, modifiee, conflicts}] — pour la page de gestion ou l'API REST. `modifiee` : fichiers changés
        depuis le chargement (recharger pour les prendre en compte)."""
        cs = self.conflicts()
        return [{"id": e.id, "name": e.name, "version": str(e.meta.get("version", "")), "rank": n, "state": e.state, "errors": e.errors,
                 "attempts": e.attempts, "reason": e.reason,
                 "modifiee": e.state in ("active", "failed") and self._signature(e) != e.sig,
                 "conflicts": [{"kind": c["kind"], "target": c["target"], "with": [x for x in c["exts"] if x != e.id]} for c in cs if e.id in c["exts"]]}
                for n, e in enumerate(self.exts.values(), 1)]

    # ── fenêtres des plugins et des interfaces GTK : connues de l'hôte dès leur ouverture ────────────────────────────────
    @staticmethod
    def ouverte(win) -> bool:
        """Vraie tant que la fenêtre existe : page du stack encore en place (fenêtre routée) ou fenêtre visible."""
        try:
            slot = getattr(win, "_gy_stack_slot", None)
            return slot.get_parent() is not None if slot is not None else bool(win.get_visible())
        except Exception:
            return False

    def windows(self, pattern: str = "*", kind: str | None = None) -> list[dict]:
        out = []
        for w in self._wins:
            win = w["ref"]()
            if win is not None and self.ouverte(win) and fnmatch.fnmatchcase(w["name"], pattern) and kind in (None, w["kind"]):
                out.append({"id": w["id"], "kind": w["kind"], "name": w["name"], "window": win})
        return out

    def window_opened(self, win, kind: str, name: str):
        """Appelé par l'application (annoncer_fenetre) : relaie sur le bus (« window.opened ») et remet la fenêtre aux abonnés api.on_window."""
        if any(w["ref"]() is win for w in self._wins):
            return   # déjà connue : simple retour au premier plan
        self._wseq += 1
        info = {"id": self._wseq, "kind": kind, "name": str(name)}
        try:
            ref = weakref.ref(win)
        except TypeError:
            ref = lambda: win   # noqa: E731 — objet sans référence faible : conservé tel quel
        self._wins.append({**info, "ref": ref})
        bus = getattr(self.app, "event_bus", None)
        if bus is not None:
            bus.emit("window.opened", dict(info))
        for sub in list(self._wsubs):
            self._notify(sub, win, info)
        self._sonde_start()

    def _notify(self, sub, win, info):
        ext, pattern, kind, cb, _ = sub
        if fnmatch.fnmatchcase(info["name"], pattern) and kind in (None, info["kind"]):
            self._post(lambda: self.call(ext, "window " + info["name"], cb, win, dict(info)))

    def _replay(self, sub):
        for w in self.windows():
            self._notify(sub, w["window"], {k: w[k] for k in ("id", "kind", "name")})

    def _sonde_start(self):
        """Surveille la fermeture des fenêtres annoncées (toutes les secondes, et seulement tant qu'il y en a)."""
        if self._sonde_on:
            return
        try:
            from gi.repository import GLib
        except ImportError:
            return
        self._sonde_on = True
        GLib.timeout_add(1000, self._sonde)

    def _sonde(self) -> bool:
        vivantes = []
        for w in self._wins:
            win = w["ref"]()
            if win is not None and self.ouverte(win):
                vivantes.append(w)
                continue
            info = {k: w[k] for k in ("id", "kind", "name")}
            bus = getattr(self.app, "event_bus", None)
            if bus is not None:
                bus.emit("window.closed", dict(info))
            for ext, pattern, kind, _cb, on_close in list(self._wsubs):
                if on_close and fnmatch.fnmatchcase(info["name"], pattern) and kind in (None, info["kind"]):
                    self._post(lambda e=ext, c=on_close, i=info: self.call(e, "window closed", c, dict(i)))
        self._wins = vivantes
        self._sonde_on = bool(vivantes)
        return self._sonde_on
