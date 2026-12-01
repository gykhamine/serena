"""Liens cliquables d'un texte de terminal (Gtk.TextView) : les URL http(s) sont repérées (soulignées) et s'ouvrent
dans le navigateur intégré d'un clic. Une seule implémentation, partagée par TerminalPanel et NativeTtyTerminal."""
from __future__ import annotations
from .erreurs import signaler_erreur
import re

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, Gio, Pango

from .config import _STACK_HOST
from .net_dualstack import reachable_url, clean_url

_TAG = "gs-url"
_URL_RE = re.compile(r"https?://[^\s<>\"'`]+")


def open_url(url: str):
    """Ouvre `url` dans le navigateur intégré (nouvel onglet) ; sans application hôte : navigateur du système.
    Une adresse « toutes interfaces » lue dans la sortie d'un serveur (http://[::]:8000/) devient joignable."""
    url = reachable_url(clean_url(url))
    app = _STACK_HOST.get("app")
    if app is not None and getattr(app, "open_url_in_browser", None):
        app.open_url_in_browser(url)
        return
    try:
        Gio.AppInfo.launch_default_for_uri(url, None)
    except Exception:
        signaler_erreur()


def _tag(buf):
    tag = buf.get_tag_table().lookup(_TAG)
    return tag or buf.create_tag(_TAG, foreground="#6bcfff", underline=Pango.Underline.SINGLE)


def tag_urls(buf, start_offset: int = 0):
    """Marque les URL du texte inséré depuis `start_offset` (la ligne entière : une URL peut arriver en deux morceaux)."""
    tag = _tag(buf)
    it = buf.get_iter_at_offset(start_offset)
    it.set_line_offset(0)
    end = buf.get_end_iter()
    buf.remove_tag(tag, it, end)
    base = it.get_offset()
    for m in _URL_RE.finditer(buf.get_text(it, end, False)):
        url = clean_url(m.group(0))
        if len(url) > 8:
            buf.apply_tag(tag, buf.get_iter_at_offset(base + m.start()), buf.get_iter_at_offset(base + m.start() + len(url)))


def _url_at(view, x, y):
    bx, by = view.window_to_buffer_coords(Gtk.TextWindowType.WIDGET, int(x), int(y))
    ok, it = view.get_iter_at_location(bx, by)
    buf = view.get_buffer()
    tag = buf.get_tag_table().lookup(_TAG)
    if not ok or tag is None or not it.has_tag(tag):
        return None
    a, b = it.copy(), it.copy()
    if not a.starts_tag(tag):
        a.backward_to_tag_toggle(tag)
    b.forward_to_tag_toggle(tag)
    return buf.get_text(a, b, False)


def connect_url_clicks(view):
    """Clic sur une URL repérée = ouverture ; la main remplace le curseur texte au survol. Sélectionner du texte n'ouvre rien."""
    _tag(view.get_buffer())
    click = Gtk.GestureClick(button=1)

    def _released(_g, _n, x, y):
        if view.get_buffer().get_has_selection():
            return
        url = _url_at(view, x, y)
        if url:
            open_url(url)

    click.connect("released", _released)
    view.add_controller(click)
    motion = Gtk.EventControllerMotion()
    motion.connect("motion", lambda _c, x, y: view.set_cursor_from_name("pointer" if _url_at(view, x, y) else "text"))
    view.add_controller(motion)
