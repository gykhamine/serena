"""embedded_browser_cache.py — Bouton « Effacer le cache » du navigateur intégré : sessions au choix (normale, Tor).

Session déjà ouverte : WebKit efface lui-même (WebsiteDataManager.clear). Session jamais ouverte dans cette exécution
(ex. Tor, dont les dossiers datent d'un lancement précédent) : aucun fichier n'est utilisé, on vide son dossier."""
from __future__ import annotations
import shutil

import gi
from ..i18n import tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib

from ..i18n import t
from ..config import set_margins, global_log

K = "widgets/embedded_browser.py:"
# clé -> (libellé i18n, variable de la session vivante dans embedded_browser, dossier du cache, dossier des données)
_SESSIONS = {"normal": ("cache_normal", "_persistent_session", "cache", "data"),
             "tor": ("cache_tor", "_tor_session", "tor_cache", "tor_data")}
_CACHE = ("MEMORY_CACHE", "DISK_CACHE", "OFFLINE_APPLICATION_CACHE")
_DATA = ("COOKIES", "LOCAL_STORAGE", "SESSION_STORAGE", "INDEXEDDB_DATABASES")


def _wipe(folder) -> None:
    if folder.is_dir():
        for p in folder.iterdir():
            shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)


def clear_session(key: str, with_data: bool, done) -> None:
    """Vide le cache de la session `key` (+ cookies et données de sites si `with_data`) ; done(ok) est rappelé ensuite."""
    from . import embedded_browser as eb
    _, attr, cache_dir, data_dir = _SESSIONS[key]
    session, flags = getattr(eb, attr), getattr(eb._WEBKIT, "WebsiteDataTypes", None)
    if session is not None:
        try:
            types = 0
            for n in _CACHE + (_DATA if with_data else ()):
                types |= getattr(flags, n, 0)
            dm = session.get_website_data_manager()

            def _end(_dm, res):
                try:
                    dm.clear_finish(res)
                    done(True)
                except Exception as e:
                    global_log(tf("widgets/embedded_browser_cache.py:log:46:31", key, e))
                    done(False)
            dm.clear(types, 0, None, _end)
        except Exception as e:
            global_log(tf("widgets/embedded_browser_cache.py:log:50:23", key, e))
            done(False)
        return
    try:
        for d in (cache_dir,) + ((data_dir,) if with_data else ()):
            _wipe(eb._work_browser(d))
        done(True)
    except OSError as e:
        global_log(tf("widgets/embedded_browser_cache.py:log:58:19", key, e))
        done(False)


def build_clear_cache_button(toast) -> Gtk.MenuButton:
    """Bouton → popover : cases des sessions à vider, option cookies/connexions, bouton Effacer. `toast(clé_i18n)` affiche le résultat."""
    pop, box = Gtk.Popover(), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    set_margins(box, 10)
    box.append(Gtk.Label(label=t(K + "cache_title"), xalign=0, css_classes=["heading"]))
    checks = {k: Gtk.CheckButton(label=t(K + v[0]), active=(k == "normal")) for k, v in _SESSIONS.items()}
    for c in checks.values():
        box.append(c)
    data = Gtk.CheckButton(label=t(K + "cache_cookies"))
    go = Gtk.Button(label=t(K + "cache_clear"), css_classes=["destructive-action"])
    box.append(data)
    box.append(go)

    def _go(_b):
        chosen = [k for k, c in checks.items() if c.get_active()]
        if not chosen:
            return
        pop.popdown()
        st = {"left": len(chosen), "bad": 0}

        def _one(ok):
            st["left"] -= 1
            st["bad"] += 0 if ok else 1
            if st["left"] == 0:
                toast(K + ("cache_fail" if st["bad"] else "cache_done"))
            return False
        for k in chosen:
            clear_session(k, data.get_active(), lambda ok: GLib.idle_add(_one, ok))
    go.connect("clicked", _go)
    pop.set_child(Gtk.ScrolledWindow(child=box, hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_width=True,
                                     propagate_natural_height=True, max_content_height=480))   # règle « POPOVERS GTK » : jamais de carré vide
    return Gtk.MenuButton(icon_name="user-trash-symbolic", popover=pop, css_classes=["flat"], tooltip_text=t(K + "cache_tip"))
