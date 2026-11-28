"""gy_terms_screen.py — Conditions d'utilisation affichées au tout premier démarrage.

Accepter = poursuivre le démarrage ; fermer la fenêtre = quitter l'application.
Mise en page : image à gauche | un onglet par langue à droite (legal/terms_screen.<langue>.md) ;
en portrait, les conditions seules occupent tout l'écran.
"""
from __future__ import annotations
import importlib
import importlib.util
import logging
import sys
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gdk

from .i18n import t, tf
from .config import LOGO_PATH
from .ui_icons import tab_label_box, icon_button
from .legal import DOC_LANGUAGES, lang_label, load_md
from .text_zoom import zoom_control

logger = logging.getLogger("gy_terms_screen")
K = "gy_terms_screen.py:log:"

_BRAND_IMAGE = Path(__file__).resolve().parent / "legal" / "terms_panel.png"
_CSS = ".gy-brand-panel { background-color: #0d1117; }"
_css_installed = False
_md_view_cls = None
_md_view_tried = False


def _install_css() -> None:
    """Installe (une seule fois) la feuille de style de l'écran (fond du volet image) + le thème de sélection unifié."""
    global _css_installed
    if _css_installed:
        return
    provider = Gtk.CssProvider()
    provider.load_from_data(_CSS.encode())
    display = Gdk.Display.get_default()
    if display is not None:
        Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        _css_installed = True
    from .styles_unifie import installer as _installer_theme_unifie
    _installer_theme_unifie()


def _accept_label(code: str) -> str:
    """Libellé (i18n) du bouton d'acceptation dans la langue du document."""
    from .i18n import t_lang, available_languages
    if code in available_languages():
        return t_lang("gy_terms_screen.py:accept", code)
    return t("gy_terms_screen.py:accept_" + code)


def _load_markdown_view_class():
    """MarkdownPreviewView (moteur de rendu MD de l'application) ou None s'il est inchargeable.
    Chargé depuis son fichier seul si le paquet widgets n'est pas déjà importé (trop lourd à ce stade du démarrage)."""
    global _md_view_cls, _md_view_tried
    if _md_view_tried:
        return _md_view_cls
    _md_view_tried = True
    try:
        pkg = __package__ or ""
        mod_name = f"{pkg}.widgets.markdown_preview"
        if f"{pkg}.widgets" in sys.modules:
            module = importlib.import_module(mod_name)
        else:
            path = Path(__file__).resolve().parent / "widgets" / "markdown_preview.py"
            spec = importlib.util.spec_from_file_location(mod_name, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        _md_view_cls = module.MarkdownPreviewView
    except Exception:
        logger.exception(t(K + "md_engine"))
        _md_view_cls = None
    return _md_view_cls


def _make_terms_view(md_text: str) -> Gtk.Widget:
    """Rendu Markdown ; à défaut (moteur inchargeable), texte brut lisible plutôt qu'un écran vide."""
    view_cls = _load_markdown_view_class()
    if view_cls is not None:
        try:
            view = view_cls()
            view.set_markdown(md_text)
            return view
        except Exception:
            logger.exception(t(K + "md_terms"))
    tv = Gtk.TextView(editable=False, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR,
                      left_margin=16, right_margin=16, top_margin=12, bottom_margin=12)
    tv.get_buffer().set_text(md_text)
    scroll = Gtk.ScrolledWindow()
    scroll.set_child(tv)
    scroll.set_vexpand(True)
    return scroll


def _default_lang() -> str:
    """Langue de l'onglet affiché en premier : celle de l'application si elle a un document, sinon l'anglais."""
    try:
        from . import i18n
        code = i18n.current_language()
    except Exception:
        code = "en"
    return code if code in DOC_LANGUAGES else "en"


def _build_brand_panel() -> Gtk.Widget:
    """Image du volet gauche, affichée en entier (fond sombre autour) ; repli : logo de l'application."""
    try:
        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import GdkPixbuf
        pixbuf = GdkPixbuf.Pixbuf.new_from_file(str(_BRAND_IMAGE))
        iw, ih = pixbuf.get_width(), pixbuf.get_height()

        def _draw(_area, cr, w, h):
            cr.scale(w / iw, h / ih)
            Gdk.cairo_set_source_pixbuf(cr, pixbuf, 0, 0)
            cr.paint()

        area = Gtk.DrawingArea(hexpand=True, vexpand=True, can_target=False)
        area.add_css_class("gy-brand-panel")
        area.set_draw_func(_draw)
        return area
    except Exception:
        logger.exception(tf(K + "left_img", _BRAND_IMAGE))
    panel = Gtk.Box(hexpand=True, vexpand=True)
    panel.add_css_class("gy-brand-panel")
    try:
        if LOGO_PATH.exists():
            pic = Gtk.Picture.new_for_filename(str(LOGO_PATH))
            pic.set_content_fit(Gtk.ContentFit.CONTAIN)
            pic.set_hexpand(True); pic.set_vexpand(True); pic.set_can_target(False)
            panel.append(pic)
    except Exception:
        logger.exception(tf(K + "logo", LOGO_PATH))
    return panel


def _build_terms_page(on_accept) -> Gtk.Widget:
    """Un onglet par langue, rendu à la première ouverture ; bouton d'acceptation sous le document (langue de l'onglet)."""
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12,
                   margin_top=24, margin_bottom=24, margin_start=28, margin_end=28)
    notebook = Gtk.Notebook(vexpand=True, hexpand=True)
    holders = {}
    for code in DOC_LANGUAGES:
        holder = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, vexpand=True, hexpand=True)
        holders[code] = holder
        notebook.append_page(holder, tab_label_box("preferences-desktop-locale-symbolic", lang_label(code)))
    page.append(notebook)

    accept_btn = icon_button("terms_accept", suggested=True)  # icône seule ; texte = infobulle
    accept_btn.set_halign(Gtk.Align.CENTER)
    accept_btn.set_sensitive(False)

    def _clicked(btn):
        btn.set_sensitive(False)  # une seule acceptation, même en cas de double clic
        on_accept()

    accept_btn.connect("clicked", _clicked)
    page.append(accept_btn)

    rendered = {}

    def _show_lang(code: str):
        if code not in rendered:
            text = load_md("terms_screen", code)
            if text.strip():
                holders[code].append(_make_terms_view(text))
                rendered[code] = True
            else:
                logger.critical(tf(K + "terms_missing", code))
                missing = Gtk.Label(label=t("gy_terms_screen.py:missing"))
                missing.add_css_class("error")
                holders[code].append(missing)
                rendered[code] = False
        accept_btn.set_tooltip_text(_accept_label(code))
        accept_btn.set_sensitive(bool(rendered[code]))

    notebook.connect("switch-page", lambda _nb, _p, n: _show_lang(DOC_LANGUAGES[n]) if 0 <= n < len(DOC_LANGUAGES) else None)
    start = _default_lang()
    notebook.set_current_page(DOC_LANGUAGES.index(start))
    _show_lang(start)  # idempotent : couvre le cas où « switch-page » n'est pas émis
    return page


class TermsScreen(Adw.ApplicationWindow):
    """Conditions d'utilisation : accepter = poursuivre, fermer = quitter."""

    def __init__(self, app, on_accept):
        super().__init__(application=app)
        _install_css()
        self.set_default_size(900, 700)
        self.maximize()
        state = {"done": False}

        def _ok():
            state["done"] = True
            self.close()
            on_accept()

        def _on_close(*_):
            if not state["done"]:
                app.quit()
            return False

        self.connect("close-request", _on_close)
        from .widgets.responsive import ResponsiveRoot
        root = ResponsiveRoot(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        root.set_homogeneous(True)
        brand = _build_brand_panel()
        terms = _build_terms_page(_ok)
        terms.set_hexpand(True); terms.set_vexpand(True)
        root.append(brand)
        root.append(terms)

        def _apply(portrait):
            root.set_homogeneous(not portrait)
            brand.set_visible(not portrait)
        root.on_resize = lambda w, h, dc, portrait: _apply(portrait)

        ov = Gtk.Overlay(); ov.set_child(root)  # réglage de la taille du texte, en haut à droite
        zc = zoom_control(); zc.set_halign(Gtk.Align.END); zc.set_valign(Gtk.Align.START)
        zc.set_margin_top(6); zc.set_margin_end(6); ov.add_overlay(zc)
        self.set_content(ov)


def integrate_terms_screen(app: Adw.Application, on_accept) -> None:
    """Affiche les conditions comme fenêtre de `app` (déjà en cours) ; `on_accept()` une fois acceptées."""
    app.hold()

    def _go():
        app.release()
        on_accept()

    TermsScreen(app, _go).present()
