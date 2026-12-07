"""Moteur de conteneur — listes de boutons rendues par WebKit (dépendance partagée).

Problème : le défilement GTK d'une liste (Gtk.ScrolledWindow) rebondit aux bords et
dessine deux bandes (overshoot/undershoot). Solution SANS toucher au code des
interfaces : au chargement de l'app, `install_container_engine()` patche
Gtk.ScrolledWindow.set_child (même principe que le patch de __init__ dans app.py).
Quand l'enfant est un Gtk.Box vertical qui ne contient QUE des boutons (plus
séparateurs / libellés), le moteur affiche ces mêmes boutons dans une page HTML
(WebView : `overscroll-behavior:none`, pas de barre) et relaie chaque clic au vrai
Gtk.Button (`emit("clicked")`) : les boutons restent LA définition (libellé, icône,
info-bulle, sensibilité, visibilité, actif) — le moteur ne fait que l'affichage et se
resynchronise tout seul quand la liste ou un bouton change.

Repli automatique sur le défilement GTK d'origine (rien ne change) si : la liste
contient autre chose que des boutons (champ, MenuButton, sous-boîte...), WebKitGTK est
absent, la page n'a pas fini de charger, le ScrolledWindow propage la hauteur
naturelle de son contenu, ou il est dans un popover. Sauté aussi : tout
ScrolledWindow marqué `sw._gs_native = True` avant `set_child`. Le Control Panel
n'est plus exclu (levée explicite de la règle de verrouillage, 2026-09-20).
Désactivation globale : variable d'environnement GS_WEB_CONTAINER=0.
Toute nouvelle interface s'y branche seule : une Box verticale de Gtk.Button dans un
ScrolledWindow suffit.
"""
from __future__ import annotations

from ..erreurs import signaler_erreur
import base64
import html
import os
import weakref

import gi
from ..i18n import tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib

from ..config import global_log
from .embedded_browser import _WEBKIT

_OK = (Gtk.Button, Gtk.ToggleButton, Gtk.Separator, Gtk.Label)   # types affichables (exacts : pas de sous-classes)
_PROPS = ("sensitive", "visible", "label", "icon-name", "tooltip-text", "active")
_CLS = ("suggested-action", "destructive-action", "activity-bar-btn", "flat")
_ICONS: dict[str, str] = {}
_SESSION = None

_CLICK_JS = (
    "(()=>{const H=window.webkit&&webkit.messageHandlers&&webkit.messageHandlers.gsweb;if(!H)return;"
    "document.addEventListener('click',e=>{const b=e.target.closest('button[data-i]');"
    "if(b&&!b.disabled)H.postMessage(b.dataset.i)})})()")

_CSS = (
    "html,body{margin:0;background:#1a1c1f;overscroll-behavior:none}"
    "body{display:flex;flex-direction:column;overflow-x:hidden;overflow-y:auto;color:#cfcfcf;"
    "font:13px sans-serif;-webkit-user-select:none;cursor:default}"
    "::-webkit-scrollbar{width:8px;height:8px}::-webkit-scrollbar-track{background:#1b1e22}"
    "::-webkit-scrollbar-thumb{background:#5c6670}::-webkit-scrollbar-thumb:hover{background:#7a8590}"
    "button{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;min-height:34px;flex:none;"
    "border:0;border-radius:6px;background:#ffffff0d;color:inherit;font:inherit;cursor:pointer;outline:none}"
    "button.flat{background:transparent}button:hover{background:#ffffff1f}button:active{background:#ffffff33}"
    "button.on{background:#ffffff2e}button:disabled{opacity:.4;cursor:default}"
    "button.suggested-action{background:#2f6fed;color:#fff}button.destructive-action{background:#c0392b;color:#fff}"
    "button.activity-bar-btn{border-radius:0;min-height:44px}"
    "button.activity-bar-btn:hover{background:#2f6fed33;color:#fff}button.activity-bar-btn:active{background:#2f6fed55}"
    "i{width:18px;height:18px;flex:none;background:currentColor;-webkit-mask:center/contain no-repeat}"
    "hr{align-self:stretch;border:0;border-top:1px solid #ffffff1f;margin:2px 8px}p{margin:2px 8px;opacity:.7}")


def _icon(name: str) -> str:
    """Icône symbolique GTK → SVG en base64 (servi en masque CSS, donc recolorable)."""
    if name not in _ICONS:
        try:
            p = Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).lookup_icon(
                name, None, 16, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_SYMBOLIC)
            _ICONS[name] = base64.b64encode(p.get_file().load_bytes(None)[0].get_data()).decode()
        except Exception:
            _ICONS[name] = ""
    return _ICONS[name]


def _session():
    """Session réseau éphémère unique (rien n'est écrit sur disque par ces pages locales)."""
    global _SESSION
    if _SESSION is None:
        try:
            _SESSION = _WEBKIT.NetworkSession.new_ephemeral()
        except Exception:
            _SESSION = False
    return _SESSION or None


def _kids(box):
    out, c = [], box.get_first_child()
    while c:
        out.append(c)
        c = c.get_next_sibling()
    return out


def _spec(k):
    """Définition affichable d'un enfant de la liste (lue sur le vrai widget)."""
    if isinstance(k, Gtk.Separator):
        return {"k": "sep"}
    if isinstance(k, Gtk.Label):
        return {"k": "lbl", "tx": k.get_text()}
    ic, tx, todo = k.get_icon_name(), k.get_label(), [k.get_child()]
    while todo:  # bouton à contenu personnalisé : première icône / premier texte trouvés
        w = todo.pop(0)
        if w is None:
            continue
        ic = ic or (w.get_icon_name() if isinstance(w, Gtk.Image) else None)
        tx = tx or (w.get_text() if isinstance(w, Gtk.Label) else None)
        todo += _kids(w)
    cls = [c for c in k.get_css_classes() if c in _CLS] + (["on"] if getattr(k, "get_active", lambda: False)() else [])
    return {"k": "btn", "ic": ic or "", "tx": tx or "", "tip": k.get_tooltip_text() or "",
            "on": k.get_sensitive(), "cls": " ".join(cls)}


def _page(items, box) -> str:
    rows, n = [], 0
    for it in items:
        if it["k"] == "sep":
            rows.append("<hr>")
        elif it["k"] == "lbl":
            rows.append(f"<p>{html.escape(it['tx'])}</p>")
        else:
            svg = _icon(it["ic"]) if it["ic"] else ""
            rows.append(f'<button data-i="{n}" title="{html.escape(it["tip"], True)}" class="{it["cls"]}"'
                        f'{"" if it["on"] else " disabled"}>'
                        + (f'<i style="-webkit-mask-image:url(data:image/svg+xml;base64,{svg})"></i>' if svg else "")
                        + (f"<span>{html.escape(it['tx'])}</span>" if it["tx"] else "") + "</button>")
            n += 1
    pad = f"{box.get_margin_top()}px {box.get_margin_end()}px {box.get_margin_bottom()}px {box.get_margin_start()}px"
    return (f"<!doctype html><meta charset=utf-8><style>{_CSS}body{{gap:{box.get_spacing()}px;padding:{pad}}}</style>"
            + "".join(rows))


def _weak(obj, name):
    """Rappel sans référence forte vers `obj` : un signal GObject ne doit pas garder le miroir
    (donc le ScrolledWindow / le WebView) en vie une fois l'interface fermée."""
    ref = weakref.ref(obj)

    def cb(*a):
        o = ref()
        return getattr(o, name)(*a) if o is not None else None
    return cb


class _Mirror:
    """Lien entre un ScrolledWindow et la Box de boutons qu'il contient."""

    def __init__(self, sw, box, set_child):
        self._sw, self._box, self._set_child = weakref.ref(sw), weakref.ref(box), set_child
        self.stack = self.wv = self.sig = self.pol = None
        self.btns, self.pend, self.web, self.want = [], False, False, False
        self.model = box.observe_children()          # référence gardée : sinon le signal disparaît
        self.model.connect("items-changed", _weak(self, "later"))
        sw.connect("map", _weak(self, "later"))
        sw._gs_mirror = self                         # seule référence forte : le ScrolledWindow → le miroir
        self.later()

    def later(self, *_):
        if not self.pend:
            self.pend = True
            GLib.idle_add(self.sync)

    def _wire(self, k):
        if getattr(k, "_gs_web", False):
            return
        k._gs_web = True
        for p in _PROPS:
            try:
                k.connect(f"notify::{p}", _weak(self, "later"))
            except Exception:
                signaler_erreur()

    def _eligible(self, sw, kids) -> bool:
        return (any(isinstance(k, Gtk.Button) for k in kids) and all(type(k) in _OK for k in kids)
                and not sw.get_propagate_natural_height() and sw.get_root() is not None
                and sw.get_ancestor(Gtk.Popover) is None)

    def sync(self):
        self.pend = False
        sw, box = self._sw(), self._box()
        if sw is None or box is None or box.get_ancestor(Gtk.ScrolledWindow) is not sw:  # widget détruit / changé d'enfant
            return False
        kids = _kids(box)
        for k in kids:
            self._wire(k)
        if self._eligible(sw, kids):
            self._render(sw, box, [k for k in kids if k.get_visible()])
        else:
            self.want = False
            if self.web:
                self._show(False)
        return False

    def _build(self, sw, box):
        ucm = _WEBKIT.UserContentManager()
        ucm.add_script(_WEBKIT.UserScript.new(_CLICK_JS, _WEBKIT.UserContentInjectedFrames.ALL_FRAMES,
                                              _WEBKIT.UserScriptInjectionTime.END, None, None))
        ucm.register_script_message_handler("gsweb", None)
        ucm.connect("script-message-received::gsweb", _weak(self, "_on_click"))
        kw = {"network_session": s} if (s := _session()) else {}
        try:
            self.wv = _WEBKIT.WebView(user_content_manager=ucm, **kw)
        except Exception:
            self.wv = _WEBKIT.WebView(user_content_manager=ucm)
        from ..config import webkit_vue_sans_gel; webkit_vue_sans_gel(self.wv, _WEBKIT)   # pas de gel au défilement
        self.wv.set_hexpand(True)
        self.wv.set_vexpand(True)
        self.wv.connect("load-changed", _weak(self, "_on_loaded"))
        self.wv.connect("context-menu", lambda *_: True)      # pas de menu contextuel WebKit
        self.stack = Gtk.Stack(hhomogeneous=False, vhomogeneous=False)
        self._set_child(sw, None)                             # détache la Box du Viewport
        self.stack.add_named(box, "native")
        self.stack.add_named(self.wv, "web")
        self._set_child(sw, self.stack)

    def _render(self, sw, box, kids):
        specs = [_spec(k) for k in kids]
        sig = repr((specs, box.get_spacing()))
        self.want = True
        if sig == self.sig:
            return
        self.sig, self.btns = sig, [k for k in kids if isinstance(k, Gtk.Button)]
        if self.wv is None:
            self._build(sw, box)
        self.wv.load_html(_page(specs, box), None)

    def _on_loaded(self, _wv, event):
        if event == _WEBKIT.LoadEvent.FINISHED and self.want and not self.web:
            self._show(True)      # bascule seulement une fois la page réellement affichable

    def _show(self, web: bool):
        sw = self._sw()
        if sw is None:
            return
        self.web = web
        self.stack.set_visible_child_name("web" if web else "native")
        if web:
            self.pol = sw.get_policy()
            sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.NEVER)   # WebKit défile seul
            global_log(tf("widgets/container_engine.py:log:239:23", len(self.btns)))
        elif self.pol:
            sw.set_policy(*self.pol)

    def _on_click(self, _ucm, value):
        try:
            self.btns[int(value.to_string())].emit("clicked")
        except Exception as e:
            global_log(tf("widgets/container_engine.py:log:247:23", e))


_installed = False


def install_container_engine():
    """À appeler UNE fois au chargement (app.py), avant la création des interfaces."""
    global _installed
    if _installed or _WEBKIT is None or os.environ.get("GS_WEB_CONTAINER") == "0":
        return
    _installed = True
    orig = Gtk.ScrolledWindow.set_child

    def set_child(self, child):
        orig(self, child)
        if (isinstance(child, Gtk.Box) and child.get_orientation() == Gtk.Orientation.VERTICAL
                and not getattr(self, "_gs_native", False)):
            _Mirror(self, child, orig)

    Gtk.ScrolledWindow.set_child = set_child
