"""Dialogue plein cadre (mêmes dimensions que la fenêtre principale, PAS
plein écran) qui embarque un WebKitGTK — un espace vide dans lequel on
associe WebKitGTK, pour consulter/utiliser directement un projet Django
(gyplatform ou tout autre projet exposé par le Panneau de contrôle : Dev
Server, Gunicorn, tunnel Tor...) sans quitter l'interface de gscode ni
ouvrir un navigateur externe.

Même stratégie d'import optionnel de WebKit (namespace GTK4, WebKitGTK
6.0) que widgets/markdown_preview.py — _try_import_webkit() ci-dessous
est une duplication volontaire (même raison que VOID_ELEMENTS déjà
dupliqué ailleurs dans le projet) plutôt qu'une dépendance croisée entre
deux widgets qui n'ont sinon rien en commun. Si WebKitGTK n'est pas
installé sur la machine, le dialogue s'ouvre quand même mais affiche un
message expliquant comment activer le rendu complet, au lieu d'échouer.
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
from ..ui_icons import icon_toggle_button

from ..config import set_margins, enable_window_controls
from ..navigation_identity import apply_firefox_identity
from ..remote_fetch import is_onion_url, system_tor_socks_available


def _try_import_webkit():
    """Tente d'importer WebKitGTK (namespace GTK4). Retourne le module
    WebKit ou None si indisponible sur la machine."""
    for version in ("6.0",):
        try:
            gi.require_version("WebKit", version)
            from gi.repository import WebKit  # noqa
            return WebKit
        except Exception:
            continue
    return None


# Session Tor UNIQUE, partagée avec le navigateur principal (embedded_browser._get_tor_session) :
# démon Tor système sur 127.0.0.1:9050, serveurs locaux hors proxy, cookies conservés d'une bascule à l'autre.
def _get_shared_tor_session(webkit_module):
    """Retourne la WebKit.NetworkSession Tor partagée par toutes les
    fenêtres (la construit au premier appel). Persistante (pas éphémère)
    pour se comporter comme la session par défaut, avec son propre
    dossier de données/cache — jamais mélangée avec la session par
    défaut, seulement partagée entre elle-même d'une fenêtre à l'autre.
    Retourne None si l'API NetworkSession/proxy n'existe pas dans cette
    version de WebKitGTK — repli silencieux, jamais de crash."""
    # Source unique : la session Tor du navigateur principal (serveurs locaux hors proxy — Tor refuse
    # 127.0.0.1, l'ancienne session sans liste d'exclusion cassait le test local avec Tor actif).
    from .embedded_browser import _get_tor_session
    return _get_tor_session()


class DjangoWebViewDialog(Gtk.Window):
    """Fenêtre non modale dimensionnée comme la fenêtre principale au
    moment de son ouverture (jamais plein écran), avec une mini barre de
    navigation (précédent/suivant/recharger/URL/Tor) au-dessus d'un
    WebKit.WebView qui occupe tout le reste de l'espace.

    `url` est l'adresse initialement chargée (typiquement une des URL
    déjà détectées par ControlPanel._detect_active_urls : Dev Server,
    Gunicorn, tunnel Tor...) ; l'utilisateur peut ensuite naviguer
    librement (changer d'URL, suivre des liens du projet Django, activer
    Tor) sans jamais quitter gscode.
    """

    def __init__(self, parent_window, url: str, title: str = None):
        super().__init__()
        if parent_window is not None:
            self.set_transient_for(parent_window)
        self.set_destroy_with_parent(True)
        self.set_modal(False)

        # Mêmes dimensions que la fenêtre principale, jamais plein écran.
        # get_width()/get_height() renvoient 0 tant que la fenêtre hôte
        # n'a jamais été affichée/redimensionnée -> repli sur son
        # get_default_size() dans ce cas.
        w = h = 0
        if parent_window is not None:
            try:
                w, h = parent_window.get_width(), parent_window.get_height()
            except Exception:
                w = h = 0
            if not w or not h:
                try:
                    w, h = parent_window.get_default_size()
                except Exception:
                    signaler_erreur()
        self.set_default_size(w or 1440, h or 860)

        self._webkit = _try_import_webkit()
        self._webview = None

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        root.set_hexpand(True)
        root.set_vexpand(True)

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        set_margins(toolbar, 8)
        btn_back = Gtk.Button(icon_name="go-previous-symbolic")
        btn_back.set_tooltip_text(t("widgets/django_webview_dialog.py:129:35"))
        btn_forward = Gtk.Button(icon_name="go-next-symbolic")
        btn_forward.set_tooltip_text(t("widgets/django_webview_dialog.py:131:38"))
        self._btn_reload = btn_reload = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_reload.set_tooltip_text(t("widgets/django_webview_dialog.py:133:37"))
        self._security_icon = Gtk.Image.new_from_icon_name("channel-insecure-symbolic")
        self._security_icon.set_visible(False)
        btn_tor = icon_toggle_button("tor_toggle", tooltip_override=t("widgets/django_webview_dialog.py:g:112:68"))
        self._url_entry = Gtk.Entry()
        self._url_entry.set_hexpand(True)
        self._url_entry.set_text(url or "")
        self._url_entry.set_placeholder_text(t("widgets/django_webview_dialog.py:143:46"))
        btn_go = Gtk.Button(icon_name="media-playback-start-symbolic")
        btn_go.set_tooltip_text(t("widgets/django_webview_dialog.py:145:33"))
        toolbar.append(btn_back)
        toolbar.append(btn_forward)
        toolbar.append(btn_reload)
        toolbar.append(btn_tor)
        from ..notifications import _LOGO
        self._logo_url = Gtk.Image.new_from_file(str(_LOGO))
        self._logo_url.set_pixel_size(24)
        self._logo_url.set_tooltip_text("Serena")
        toolbar.append(self._logo_url)
        toolbar.append(self._security_icon)
        toolbar.append(self._url_entry)
        toolbar.append(btn_go)
        root.append(toolbar)

        # Barre de progression de chargement (comme un vrai navigateur)
        self._progress = Gtk.ProgressBar()
        self._progress.set_visible(False)
        self._progress.set_size_request(-1, 3)
        root.append(self._progress)

        root.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))

        # Emplacement du WebView, dans un Box dédié : permet de le
        # remplacer proprement (append/remove) quand on bascule Tor
        # on/off, sans reconstruire toute la fenêtre.
        self._view_slot = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._view_slot.set_hexpand(True)
        self._view_slot.set_vexpand(True)
        self._is_loading = False

        # Bannière d'erreur superposée si une page ne charge pas
        self._view_overlay = Gtk.Overlay()
        self._view_overlay.set_hexpand(True)
        self._view_overlay.set_vexpand(True)
        self._view_overlay.set_child(self._view_slot)
        self._error_revealer = Gtk.Revealer()
        self._error_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        self._error_revealer.set_valign(Gtk.Align.START)
        err_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        err_box.add_css_class("error")
        set_margins(err_box, 8)
        err_icon = Gtk.Image.new_from_icon_name("dialog-warning-symbolic")
        self._error_label = Gtk.Label(label="", xalign=0, wrap=True)
        self._error_label.set_hexpand(True)
        btn_retry = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=t("widgets/django_webview_dialog.py:186:80"))
        btn_retry.add_css_class("suggested-action")
        btn_err_close = Gtk.Button(icon_name="window-close-symbolic")
        btn_err_close.set_tooltip_text(t("widgets/django_webview_dialog.py:tip_err_close"))
        btn_err_close.add_css_class("flat")
        for w in (err_icon, self._error_label, btn_retry, btn_err_close):
            err_box.append(w)
        self._error_revealer.set_child(err_box)
        self._view_overlay.add_overlay(self._error_revealer)
        btn_retry.connect("clicked", lambda *_: (self._error_revealer.set_reveal_child(False),
                                                   self._webview.reload() if self._webview else None))
        btn_err_close.connect("clicked", lambda *_: self._error_revealer.set_reveal_child(False))

        if self._webkit is not None:
            self._webview = self._create_webview()
            self._view_slot.append(self._webview)
            root.append(self._view_overlay)

            def _navigate(*_a):
                target = self._url_entry.get_text().strip()
                if not target:
                    return
                from urllib.parse import urlsplit
                from .embedded_browser import test_url
                cur = urlsplit(self._webview.get_uri() or url or "")  # serveur testé dans ce dialogue
                base = f"{cur.scheme}://{cur.netloc}" if cur.scheme.startswith("http") else "http://127.0.0.1:8000"
                target = test_url(target, base)
                if is_onion_url(target) and not btn_tor.get_active():
                    btn_tor.set_active(True)  # .onion : Tor activé automatiquement
                self._webview.load_uri(target)

            btn_back.connect("clicked", lambda *_: self._webview.go_back())
            btn_forward.connect("clicked", lambda *_: self._webview.go_forward())
            btn_reload.connect("clicked", self._on_reload_stop_clicked)
            btn_go.connect("clicked", _navigate)
            self._url_entry.connect("activate", _navigate)
            btn_tor.connect("toggled", self._on_tor_toggled)
            if url and is_onion_url(url):
                btn_tor.set_active(True)  # adresse .onion ouverte depuis le Control Panel : Tor d'office

            if url and not btn_tor.get_active():  # sinon déjà chargée par la bascule Tor
                self._webview.load_uri(url)
        else:
            btn_tor.set_sensitive(False)
            for b in (btn_back, btn_forward, btn_reload, btn_go):
                b.set_sensitive(False)
            self._url_entry.set_sensitive(False)
            banner = Gtk.Label(
                label=(t("widgets/django_webview_dialog.py:239:23")))
            banner.set_wrap(True)
            banner.add_css_class("dim-label")
            banner.set_valign(Gtk.Align.CENTER)
            banner.set_vexpand(True)
            banner.set_margin_start(24)
            banner.set_margin_end(24)
            root.append(banner)

        self.set_child(root)
        enable_window_controls(self, title or t("widgets/django_webview_dialog.py:r:215:46"))

    def _create_webview(self, network_session=None):
        """Instancie un WebKit.WebView, éventuellement lié à une
        NetworkSession donnée (ex. session Tor). Rebranche
        systématiquement notify::uri sur la barre d'adresse."""
        webview = None
        if network_session is None:   # sans Tor : la session PERSISTANTE commune (connexions du projet gardées d'un lancement à l'autre)
            from .embedded_browser import _get_persistent_session
            network_session = _get_persistent_session()
        if network_session is not None:
            try:
                webview = self._webkit.WebView(network_session=network_session)
            except Exception:
                webview = None
        if webview is None:
            webview = self._webkit.WebView()
        webview.set_hexpand(True)
        webview.set_vexpand(True)
        apply_firefox_identity(webview, self._webkit)
        from .embedded_browser import accepter_tls_local
        accepter_tls_local(webview)

        def _sync_entry_from_webview(wv, *_a):
            try:
                current = wv.get_uri()
            except Exception:
                current = None
            if current:
                self._url_entry.set_text(current)
            self._update_security_icon(current)

        webview.connect("notify::uri", _sync_entry_from_webview)
        try:
            webview.connect("notify::estimated-load-progress", self._on_progress_changed)
        except Exception:
            signaler_erreur()
        try:
            webview.connect("load-changed", self._on_load_changed)
        except Exception:
            signaler_erreur()
        try:
            webview.connect("load-failed", self._on_load_failed)
        except Exception:
            signaler_erreur()
        self._enable_media_permissions(webview)
        return webview

    def _update_security_icon(self, uri):
        if not uri:
            self._security_icon.set_visible(False)
            return
        self._security_icon.set_visible(True)
        if uri.startswith("https://"):
            self._security_icon.set_from_icon_name("channel-secure-symbolic")
            self._security_icon.set_tooltip_text(t("widgets/django_webview_dialog.py:301:50"))
        elif uri.startswith("http://"):
            self._security_icon.set_from_icon_name("channel-insecure-symbolic")
            self._security_icon.set_tooltip_text(t("widgets/django_webview_dialog.py:304:50"))
        else:
            self._security_icon.set_visible(False)

    def _on_progress_changed(self, wv, *_a):
        try:
            frac = wv.get_estimated_load_progress()
        except Exception:
            return
        self._progress.set_fraction(frac)

    def _on_load_changed(self, wv, load_event):
        try:
            started = load_event == self._webkit.LoadEvent.STARTED
            finished = load_event == self._webkit.LoadEvent.FINISHED
        except Exception:
            started = finished = False
        if started:
            self._is_loading = True
            self._progress.set_fraction(0.02)
            self._progress.set_visible(True)
            self._btn_reload.set_icon_name("process-stop-symbolic")
            self._btn_reload.set_tooltip_text(t("widgets/django_webview_dialog.py:326:47"))
            self._error_revealer.set_reveal_child(False)
        elif finished:
            self._is_loading = False
            self._progress.set_fraction(1.0)
            from gi.repository import GLib
            GLib.timeout_add(250, self._hide_progress_bar)
            self._btn_reload.set_icon_name("view-refresh-symbolic")
            self._btn_reload.set_tooltip_text(t("widgets/django_webview_dialog.py:334:47"))

    def _hide_progress_bar(self):
        if not self._is_loading:
            self._progress.set_visible(False)
            self._progress.set_fraction(0.0)
        return False

    def _on_load_failed(self, wv, load_event, failing_uri, error):
        self._is_loading = False
        self._progress.set_visible(False)
        self._btn_reload.set_icon_name("view-refresh-symbolic")
        self._btn_reload.set_tooltip_text(t("widgets/django_webview_dialog.py:346:43"))
        try:
            msg = error.message if hasattr(error, "message") else str(error)
        except Exception:
            msg = t("widgets/django_webview_dialog.py:r:314:18")
        self._error_label.set_text(tf("widgets/django_webview_dialog.py:352:37", failing_uri, msg))
        self._error_revealer.set_reveal_child(True)
        return True

    def _on_reload_stop_clicked(self, *_a):
        if not self._webview:
            return
        if self._is_loading:
            try:
                self._webview.stop_loading()
            except Exception:
                signaler_erreur()
        else:
            self._webview.reload()

    def _enable_media_permissions(self, webview):
        """Autorise micro/caméra/partage d'écran pour les pages chargées
        dans ce WebView (API JS getUserMedia/getDisplayMedia), comme un
        navigateur normal : active les réglages WebKit correspondants
        puis accepte automatiquement toute demande de permission
        (signal permission-request — sans quoi WebKitGTK la refuse par
        défaut). Aucune boîte de confirmation affichée à l'utilisateur :
        acceptation directe, à la demande explicite de l'utilisateur.
        Chaque étape est protégée par try/except : un réglage ou un
        signal absent dans cette version de WebKitGTK ne doit jamais
        empêcher l'ouverture de la page."""
        from .embedded_browser_permissions import enable_all_web_apis
        enable_all_web_apis(webview)  # tous les réglages enable-* connus de cette version de WebKitGTK

        def _on_permission_request(_webview, request):
            # Acceptation directe conservée, sauf site bloqué dans le navigateur principal (même décision partagée).
            try:
                import urllib.parse
                from ..config import _STACK_HOST
                from .embedded_browser_permissions import perm_kind, perm_allowed
                cfg = getattr(_STACK_HOST.get("app"), "config", None) or {}
                host = urllib.parse.urlparse(_webview.get_uri() or "").hostname or ""
                ok = perm_allowed(cfg, host, perm_kind(request, self._webkit))
                request.allow() if ok else request.deny()
            except Exception:
                request.allow()
            return True

        try:
            webview.connect("permission-request", _on_permission_request)
        except Exception:
            signaler_erreur()
        from .embedded_browser_permissions import connect_web_notifications
        connect_web_notifications(webview)  # new Notification() des pages -> notifications du système

    def _swap_webview(self, network_session=None):
        """Remplace le WebView actuel par un nouveau, lié à
        `network_session` (None = session par défaut, pas de proxy), et
        recharge l'adresse en cours dessus. Utilisé pour basculer
        Tor on/off — la session réseau d'un WebView ne se change pas une
        fois celui-ci créé, donc on en recrée un plutôt que de modifier
        l'existant."""
        target_url = None
        if self._webview is not None:
            try:
                target_url = self._webview.get_uri()
            except Exception:
                target_url = None
        if not target_url:
            target_url = self._url_entry.get_text().strip() or None

        old = self._webview
        new = self._create_webview(network_session)
        self._view_slot.append(new)
        if old is not None:
            self._view_slot.remove(old)
        self._webview = new
        if target_url:
            new.load_uri(target_url)

    def _on_tor_toggled(self, btn):
        if self._webkit is None:
            return
        if btn.get_active():
            session = _get_shared_tor_session(self._webkit)
            if session is None or not system_tor_socks_available(timeout=0.5):
                btn.set_active(False)
                self._error_label.set_text(t("widgets/django_webview_dialog.py:433:20") if session is None
                                           else t("widgets/embedded_browser.py:tor:off"))
                self._error_revealer.set_reveal_child(True)
                return
            self._swap_webview(network_session=session)
        else:
            self._swap_webview(network_session=None)
