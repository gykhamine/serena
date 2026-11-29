"""embedded_browser_test — outils de test avant la production du navigateur principal.

Un seul bouton « Outils de test » dans la barre (popover) : rechargement automatique à chaque
enregistrement du projet (réutilise watcher.FileWatcher), largeur téléphone/tablette/bureau,
session vierge (cookies + cache du site testé effacés, rechargement sans cache), erreurs de la page
(JS, promesses, console.error, ressources introuvables) comptées sur le bouton et listées au clic."""
from ..erreurs import signaler_erreur
import json
import urllib.parse
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from ..i18n import t, tf
from ..config import set_margins, _STACK_HOST
from ..watcher import FileWatcher

K = "widgets/embedded_browser_test.py:"
# Injecté AU DÉBUT de chaque page/frame : écoute posée avant les scripts du site.
_ERR_JS = (
    "(()=>{const H=window.webkit&&webkit.messageHandlers&&webkit.messageHandlers.gserr;if(!H)return;"
    "const str=x=>{try{return String(x)}catch(e){return '?'}};"  # Symbol, objet sans toString… : String() peut lever
    "const s=(m,f,l,r)=>{try{H.postMessage(JSON.stringify({m:str(m).slice(0,400),f:f||location.pathname,l:l||0,r:r?1:0}))}catch(e){}};"
    "addEventListener('error',e=>{try{const x=e.target;x&&x!==window&&(x.src||x.href)?s(x.src||x.href,'','',1):s(e.message,e.filename,e.lineno)}catch(_){}},true);"
    "addEventListener('unhandledrejection',e=>{try{s('Promise : '+str(e.reason&&e.reason.message||e.reason))}catch(_){}});"
    # Ne doit JAMAIS lever dans le code de la page (React/WhatsApp… appellent console.error en plein rendu) : l'original est toujours appelé.
    "const c=console.error;console.error=function(...a){try{s(a.map(str).join(' '))}catch(_){}return c.apply(console,a)}})()")
_DEVICES = (("phone-symbolic", 390, 844), ("input-tablet-symbolic", 820, 1180), ("computer-symbolic", 0, 0))  # (icône, largeur, hauteur) ; 0 = pleine


class BrowserTestMixin:
    """Méthodes d'EmbeddedBrowser dédiées au test du projet (voir docstring du module)."""

    def _build_test_tools(self):
        self._page_errors, self._test_watcher, self._device_w, self._device_h, self._wk = [], None, 0, 0, None
        self._nb = getattr(self, "_nb", None)  # pas encore créé à cet instant (voir __init__)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 8)
        self._autoreload = Gtk.CheckButton(label=t(K + "auto"))
        self._autoreload.connect("toggled", self._on_autoreload_toggled)
        devs, first = Gtk.Box(spacing=0, css_classes=["linked"], halign=Gtk.Align.CENTER), None
        for icon, w, h in _DEVICES:
            b = Gtk.ToggleButton(icon_name=icon, tooltip_text=tf(K + "largeur", w) if w else t(K + "bureau"))
            b.set_group(first)
            first = first or b
            b.connect("toggled", lambda b, w=w, h=h: b.get_active() and self._set_device_size(w, h))
            devs.append(b)
        b.set_active(True)  # bureau par défaut
        # Taille libre : largeur et hauteur arbitraires en pixels (0 = tout l'espace disponible), les icônes ci-dessus les préremplissent.
        size_row, self._dev_sync = Gtk.Box(spacing=6, halign=Gtk.Align.CENTER), False
        self._dev_spins = []
        for key in ("larg_libre", "haut_libre"):
            sp = Gtk.SpinButton.new_with_range(0, 7680, 10)
            sp.set_tooltip_text(t(K + "zero_auto"))
            sp.connect("value-changed", lambda *_: self._on_device_spin())
            size_row.append(Gtk.Label(label=t(K + key)))
            size_row.append(sp)
            self._dev_spins.append(sp)
        fresh = Gtk.Button(label=t(K + "vierge"))
        fresh.connect("clicked", self._fresh_session)
        self._err_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        for w in (self._autoreload, devs, size_row, fresh, Gtk.Separator(),
                  Gtk.Label(label=t(K + "erreurs"), css_classes=["heading"]), self._err_box):
            box.append(w)
        self._build_perm_section(box)  # appareils, géolocalisation, sites bloqués (embedded_browser_permissions)
        sw = Gtk.ScrolledWindow(child=box, propagate_natural_width=True, propagate_natural_height=True,
                                min_content_width=280, min_content_height=60, max_content_height=480)
        pop = Gtk.Popover(child=sw)
        pop.connect("show", lambda *_: self._refresh_errors())
        self._test_btn = Gtk.MenuButton(icon_name="applications-engineering-symbolic", css_classes=["flat"],
                                        popover=pop, tooltip_text=t(K + "bouton"))
        return self._test_btn

    def _wire_test_tools(self, ucm, webkit):
        self._wk = webkit
        ucm.add_script(webkit.UserScript.new(_ERR_JS, webkit.UserContentInjectedFrames.ALL_FRAMES,
                                             webkit.UserScriptInjectionTime.START, None, None))
        ucm.register_script_message_handler("gserr", None)
        ucm.connect("script-message-received::gserr", self._on_page_error)

    # ── Erreurs de la page ────────────────────────────────────────────
    def _on_page_error(self, _ucm, value):
        try:
            self._page_errors.append(json.loads(value.to_string()))
        except Exception:
            return
        del self._page_errors[:-100]
        self._update_err_badge()

    def _update_err_badge(self):
        n = len(self._page_errors)
        (self._test_btn.add_css_class if n else self._test_btn.remove_css_class)("error")
        self._test_btn.set_tooltip_text(tf(K + "n", n) if n else t(K + "bouton"))
        if self._test_btn.get_popover().get_visible():
            self._refresh_errors()

    def _refresh_errors(self):
        while (c := self._err_box.get_first_child()) is not None:
            self._err_box.remove(c)
        if not self._page_errors:
            self._err_box.append(Gtk.Label(label=t(K + "aucune"), css_classes=["dim-label"]))
        for d in self._page_errors[-30:]:
            txt = (t(K + "ressource") + d.get("m", "")) if d.get("r") else f"{d.get('m', '')}\n{d.get('f', '')}:{d.get('l', 0)}"
            self._err_box.append(Gtk.Label(label=txt, xalign=0, wrap=True, selectable=True, max_width_chars=60))

    # ── Largeur d'écran (responsive) ──────────────────────────────────
    def _set_device_size(self, w, h):
        """Préréglage (téléphone/tablette/bureau) : fixe la taille et la reporte dans les champs de taille libre."""
        self._dev_sync = True
        for sp, v in zip(getattr(self, "_dev_spins", ()), (w, h)):
            sp.set_value(v)
        self._dev_sync = False
        self._device_w, self._device_h = w, h
        self._apply_device_all()

    def _on_device_spin(self):
        """Taille libre saisie dans les champs largeur / hauteur."""
        if self._dev_sync:
            return
        self._device_w, self._device_h = (int(sp.get_value()) for sp in self._dev_spins)
        self._apply_device_all()

    def _apply_device_all(self):
        if self._nb is None:  # bouton "bureau" activé pendant __init__, avant la création du Notebook
            return
        for i in range(self._nb.get_n_pages()):
            self._apply_device(self._nb.get_nth_page(i))

    def _apply_device(self, wv):
        """Taille de la page = taille de l'écran simulé : la WebView ne s'étire plus (hexpand/vexpand coupés) sur l'axe fixé,
        sinon le Notebook lui rend tout l'espace et la largeur demandée n'avait aucun effet."""
        if hasattr(wv, "get_uri"):  # onglet IA (DeeperTab) : non concerné
            w, h = getattr(self, "_device_w", 0), getattr(self, "_device_h", 0)
            wv.set_size_request(w or -1, h or -1)
            wv.set_hexpand(not w)
            wv.set_vexpand(not h)
            wv.set_halign(Gtk.Align.CENTER if w else Gtk.Align.FILL)
            wv.set_valign(Gtk.Align.CENTER if h else Gtk.Align.FILL)

    # ── Rechargement automatique ──────────────────────────────────────
    def _on_autoreload_toggled(self, btn):
        if self._test_watcher is not None:
            self._test_watcher.stop()
            self._test_watcher = None
        app = _STACK_HOST.get("app")
        root = getattr(app, "project_root", None)
        if btn.get_active() and root:
            self._test_watcher = FileWatcher(root, self._reload_test_page)
            self._test_watcher.start()
        elif btn.get_active():
            btn.set_active(False)
            if app is not None:
                app._show_toast(t(K + "sans_projet"))

    def _reload_test_page(self):
        app = _STACK_HOST.get("app")
        if self._test_watcher is not None and str(getattr(app, "project_root", "")) != str(self._test_watcher.root_path):
            self._on_autoreload_toggled(self._autoreload)  # projet changé : on surveille le nouveau
            return False
        wv = self._webview
        host = urllib.parse.urlparse((wv.get_uri() or "") if hasattr(wv, "get_uri") else "").hostname or ""
        if host in ("127.0.0.1", "localhost", "::1") or host.endswith(".onion"):
            GLib.timeout_add(1200, lambda: wv.reload() and False)  # laisse le serveur Django redémarrer
        return False

    # ── Session vierge ────────────────────────────────────────────────
    def _fresh_session(self, *_):
        wv, wk = self._webview, self._wk
        if wk is None or not hasattr(wv, "get_network_session"):
            return
        host = urllib.parse.urlparse(wv.get_uri() or "").hostname or ""
        dm, types = wv.get_network_session().get_website_data_manager(), wk.WebsiteDataTypes.ALL

        def _done(m, res):
            try:
                m.remove_finish(res)
            except Exception:
                signaler_erreur()
            wv.reload_bypass_cache()
            app = _STACK_HOST.get("app")
            if app is not None:
                app._show_toast(t(K + "vierge_ok"))

        def _fetched(m, res):
            try:
                items = [d for d in m.fetch_finish(res) if host and host in (d.get_name() or "")]
            except Exception:
                items = []
            m.remove(types, items, None, _done)
        dm.fetch(types, None, _fetched)
