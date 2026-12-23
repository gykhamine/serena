"""embedded_browser_permissions — API matérielles et permissions du navigateur de test (2026-09-23).

WebKitGTK sert lui-même caméra, micro et partage d'écran (getUserMedia/getDisplayMedia via GStreamer/PipeWire) :
aucun flux ne peut lui être injecté depuis Python sans chantier lourd. Python sert ici à ce qu'il fait bien :
  - permissions : acceptation directe conservée (choix de l'utilisateur), mais par site et par API — une
    notification « site utilise : caméra — Bloquer » à la première utilisation par un site externe, blocage
    mémorisé (config "browser_permissions"), liste des sites bloqués dans les outils de test (« Débloquer ») ;
  - géolocalisation : position du système (GeoClue) ou position simulée saisie dans les outils de test,
    fournie à la page par le GeolocationManager de la session (config "browser_geo") ;
  - diagnostic des périphériques : caméras détectées avec cv2 (OpenCV), micros avec pyaudio s'il est présent,
    dans un fil séparé (jamais de gel de l'interface).
Réutilisé par django_webview_dialog.py (perm_kind / perm_allowed) : une seule décision pour les deux navigateurs."""
from ..erreurs import journaliser_erreur, signaler_erreur
import subprocess
import threading
import urllib.parse
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gio
from ..i18n import t, tf
from ..config import global_log, _STACK_HOST, as_session_user
from ..database import save_config

K = "widgets/embedded_browser_permissions.py:"
_LOCAL = ("127.0.0.1", "localhost", "::1")
_SENSITIVE = ("camera", "micro", "camera_micro", "ecran", "position", "notifications")


class _wire_geolocation_state:  # drapeau d'avertissement unique (un seul message par session)
    warned = False


def _webkit():
    from .embedded_browser import _WEBKIT
    return _WEBKIT


def _geolocation_manager(wv):
    """GeolocationManager de WebKitGTK : sur le contexte web de la vue (ou le contexte par défaut) ; selon la version, sur la session réseau."""
    for get in (lambda: wv.get_context(), lambda: wv.get_network_session(),
                lambda: _webkit().WebContext.get_default()):
        try:
            obj = get()
            if obj is not None and hasattr(obj, "get_geolocation_manager"):
                return obj.get_geolocation_manager()
        except Exception:
            continue
    return None


def _gsettings(*args):
    """gsettings dans la session de l'utilisateur graphique (même si l'appli tourne en root). -> sortie ou None."""
    try:
        r = subprocess.run(as_session_user(["gsettings", *args]), capture_output=True, text=True, timeout=5)
        return r.stdout.strip() if r.returncode == 0 else None
    except Exception:
        return None


def system_location_enabled():
    """True/False = réglage « Localisation » du système ; None = introuvable sur ce poste."""
    v = _gsettings("get", "org.gnome.system.location", "enabled")
    return None if v is None else v == "true"


def set_system_location(on) -> bool:
    ok = _gsettings("set", "org.gnome.system.location", "enabled", "true" if on else "false") is not None
    global_log(t("widgets/embedded_browser_permissions.py:log:" + ("loc_on" if on else "loc_off")) if ok
               else t("widgets/embedded_browser_permissions.py:log:loc_echec"))
    return ok


def perm_kind(req, webkit) -> str:
    """Type d'API demandé par une WebKit.PermissionRequest (clé stable, stockée en config)."""
    name = type(req).__name__
    if name == "UserMediaPermissionRequest":
        try:
            if webkit.user_media_permission_is_for_display_device(req):
                return "ecran"
        except Exception:
            signaler_erreur()
        audio, video = req.get_property("is-for-audio-device"), req.get_property("is-for-video-device")
        return "camera_micro" if audio and video else "camera" if video else "micro"
    return {"GeolocationPermissionRequest": "position", "NotificationPermissionRequest": "notifications",
            "ClipboardPermissionRequest": "presse_papiers", "DeviceInfoPermissionRequest": "peripheriques",
            "PointerLockPermissionRequest": "souris", "MediaKeySystemPermissionRequest": "drm",
            "WebsiteDataAccessPermissionRequest": "donnees"}.get(name, "autre")


def perm_allowed(cfg: dict, host: str, kind: str) -> bool:
    """False seulement si ce site a été bloqué pour cette API (ou pour caméra/micro séparément)."""
    blocked = cfg.get("browser_permissions", {}).get(host, [])
    parts = ("camera", "micro") if kind == "camera_micro" else (kind,)
    return not any(k in blocked for k in parts + (kind,))


# Réglages « enable-* » volontairement laissés tels quels : faux périphériques, changements d'ergonomie,
# pistage (hyperlink auditing) et sortie console brute (déjà relayée vers global_log).
_NON_ACTIVES = {"enable-mock-capture-devices", "enable-spatial-navigation", "enable-caret-browsing",
                "enable-hyperlink-auditing", "enable-write-console-messages-to-stdout", "enable-developer-extras",
                "enable-smooth-scrolling"}   # défilement animé : coupé sans GPU (config.appliquer_rendu_webkit_sans_gel), ne pas le rallumer ici
# Réglages hors préfixe « enable- » : (nom, valeur) — presse-papiers, fenêtres, lecture média sans geste.
_AUTRES = (("javascript-can-access-clipboard", True), ("javascript-can-open-windows-automatically", True),
           ("allow-modal-dialogs", True), ("media-playback-allows-inline", True),
           ("media-playback-requires-user-gesture", False), ("allow-top-navigation-to-data-urls", False))


def enable_all_web_apis(wv):
    """Active TOUTES les API web que cette version de WebKitGTK expose : tout réglage booléen « enable-* » présent
    (WebGL, WebAudio, WebRTC, MediaStream, MediaSource, EME, MediaCapabilities, Gamepad, synthèse vocale, stockage
    local/IndexedDB/bases, WebAssembly, Web Locks, etc.), trouvés à l'exécution — donc adapté à la version installée,
    sans liste figée. Les demandes de permission (caméra, micro, écran, position, notifications, presse-papiers,
    périphériques, souris, DRM, cookies tiers) sont, elles, décidées par _decide_permission / perm_allowed.
    Ce que WebKitGTK n'implémente pas (Web Bluetooth/USB/Serial/HID, Web NFC, Contact Picker…) ne peut pas être activé ici."""
    try:
        st = wv.get_settings()
    except Exception:
        return
    from ..config import appliquer_rendu_webkit_sans_gel, brancher_recuperation_webkit
    brancher_recuperation_webkit(wv)   # page rechargée seule si son processus web s'arrête
    appliquer_rendu_webkit_sans_gel(wv)   # rendu sans gel au défilement (X11 + Cairo), même si le constructeur n'a pas été branché
    actives, absentes = [], []
    for prop in st.list_properties():
        if prop.name.startswith("enable-") and prop.value_type.name == "gboolean" and prop.name not in _NON_ACTIVES:
            try:
                st.set_property(prop.name, True)
                actives.append(prop.name[7:])
            except Exception:
                signaler_erreur()
    for name, val in _AUTRES:
        try:
            st.set_property(name, val)
        except Exception:
            absentes.append(name)
    global_log(tf("widgets/embedded_browser_permissions.py:log:129:15", len(actives), ', '.join(sorted(actives))))


def connect_web_notifications(wv):
    """API Notification des pages (new Notification(...), ServiceWorker showNotification) -> vraies notifications
    du système. La permission est déjà gérée par permission-request ; sans ce signal WebKitGTK accepte la demande
    mais n'affiche RIEN. Branché par les deux navigateurs (embedded_browser, django_webview_dialog)."""
    try:
        wv.connect("show-notification", _on_show_notification)
    except Exception as e:
        global_log(tf("widgets/embedded_browser_permissions.py:log:139:19", type(e).__name__, e))


def _on_show_notification(wv, notif):
    host = _host(wv)
    title, body = (notif.get_title() or host or "Serena"), (notif.get_body() or "")
    global_log(tf("widgets/embedded_browser_permissions.py:log:145:15", host or '?', title))
    import shutil, subprocess
    from ..notifications import notifier, _LOGO
    from ..config import as_session_user
    exe, cfg = shutil.which("notify-send"), getattr(_STACK_HOST.get("app"), "config", None)
    if not exe or (isinstance(cfg, dict) and cfg.get("system_notifications") is False):
        notifier(f"{title}\n{body}" if body else title)
        return True

    def _work():
        base = [exe, "--app-name=Serena", f"--icon={_LOGO if _LOGO.is_file() else 'web-browser-symbolic'}", "--expire-time=8000"]
        detail = "\n".join(x for x in (title if title != "Serena" else "", body, host) if x)
        txt = [GLib.markup_escape_text("Serena")] + ([GLib.markup_escape_text(detail)] if detail else [])
        clicked = False
        try:  # avec action « Ouvrir » (libnotify >= 0.8) : le clic revient à la page ; sinon notification simple
            r = subprocess.run(as_session_user(base + ["--action=default=" + t(K + "ouvrir"), "--wait", "--"] + txt),
                               capture_output=True, text=True, timeout=60)
            clicked = r.returncode == 0 and r.stdout.strip() == "default"
            if r.returncode != 0:
                subprocess.run(as_session_user(base + ["--"] + txt), capture_output=True, timeout=5)
        except Exception as e:
            global_log(tf("widgets/embedded_browser_permissions.py:log:165:23", type(e).__name__, e))
            GLib.idle_add(notifier, f"{title}\n{body}" if body else title)

        def _back():
            try:
                if clicked:
                    notif.clicked()
                    win = wv.get_root()
                    if win is not None:
                        win.present()
                notif.close()
            except Exception:
                signaler_erreur()
            return False
        GLib.idle_add(_back)
    threading.Thread(target=_work, daemon=True).start()
    return True


def _host(wv) -> str:
    return urllib.parse.urlparse((wv.get_uri() or "") if wv is not None else "").hostname or ""


class BrowserPermissionsMixin:
    """Méthodes d'EmbeddedBrowser : permissions, géolocalisation, périphériques."""

    def _on_permission_request(self, wv, req):
        try:
            return self._decide_permission(wv, req)
        except Exception as e:  # une exception ici laisserait la demande sans réponse = refus silencieux de WebKit
            global_log(tf("widgets/embedded_browser_permissions.py:log:195:23", type(e).__name__, e))
            req.allow()
            return True

    def _decide_permission(self, wv, req):
        from .embedded_browser import _WEBKIT
        kind, host, cfg = perm_kind(req, _WEBKIT), _host(wv), self._get_config()
        global_log(tf("widgets/embedded_browser_permissions.py:log:202:19", host or '?', kind))
        if not hasattr(self, "_perm_seen"):
            self._perm_seen = set()  # posé aussi par _build_perm_section (panneau d'outils, créé plus tard)
        if not perm_allowed(cfg, host, kind):
            req.deny()
            global_log(tf("widgets/embedded_browser_permissions.py:log:207:23", host, kind))
            return True
        req.allow()
        if kind in _SENSITIVE and host not in _LOCAL and (host, kind) not in self._perm_seen:
            self._perm_seen.add((host, kind))  # une seule notification par site et par API et par session
            from ..notifications import notifier
            notifier(tf(K + "utilise", host, t(K + "k_" + kind)), None, t(K + "bloquer"),
                     lambda: self._block_permission(host, kind, wv))
        return True

    def _block_permission(self, host, kind, wv=None):
        cfg = self._get_config()
        lst = cfg.setdefault("browser_permissions", {}).setdefault(host, [])
        for k in (("camera", "micro") if kind == "camera_micro" else (kind,)):
            if k not in lst:
                lst.append(k)
        save_config(cfg)
        if wv is not None and _host(wv) == host:
            wv.reload()  # coupe le flux déjà ouvert
        self._refresh_perm_section()

    def _unblock_site(self, host):
        cfg = self._get_config()
        cfg.get("browser_permissions", {}).pop(host, None)
        save_config(cfg)
        self._refresh_perm_section()

    # ── Géolocalisation ───────────────────────────────────────────────
    def _wire_geolocation(self, wv):
        """Une fois par gestionnaire de géolocalisation : position simulée fournie à la page si activée, sinon le système."""
        mgr = _geolocation_manager(wv)
        if mgr is None:
            if not getattr(_wire_geolocation_state, "warned", False):
                _wire_geolocation_state.warned = True
                global_log(t("widgets/embedded_browser_permissions.py:log:241:27"))
            return
        if getattr(mgr, "_gs_geo_wired", False):
            return
        try:
            mgr.connect("start", self._on_geo_start)
            mgr._gs_geo_wired = True
        except Exception as e:
            global_log(tf("widgets/embedded_browser_permissions.py:log:249:23", type(e).__name__, e))

    def _on_geo_start(self, mgr):
        geo = self._get_config().get("browser_geo", {})
        if not geo.get("simulee"):
            return False  # fournisseur du système
        from .embedded_browser import _WEBKIT

        def _send():
            try:
                mgr.update_position(_WEBKIT.GeolocationPosition.new(float(geo.get("lat", 0)), float(geo.get("lon", 0)), 10.0))
            except Exception as e:
                mgr.failed(str(e))
            return False
        GLib.idle_add(_send)
        return True

    # ── Section « Appareils et permissions » des outils de test ──────
    def _build_perm_section(self, box):
        self._perm_seen = set()
        geo = self._get_config().get("browser_geo", {})
        box.append(Gtk.Separator())
        box.append(Gtk.Label(label=t(K + "titre"), css_classes=["heading"]))
        self._dev_label = Gtk.Label(label=t(K + "dev_inconnu"), xalign=0, wrap=True, css_classes=["dim-label"])
        det = Gtk.Button(label=t(K + "detecter"))
        det.connect("clicked", lambda *_: self._detect_devices())
        diag = Gtk.Button(label=t(K + "diag_btn"))
        diag.connect("clicked", lambda *_: self._diagnose_media())
        self._geo_chk = Gtk.CheckButton(label=t(K + "geo"), active=bool(geo.get("simulee")))
        grid = Gtk.Box(spacing=4)
        self._geo_lat = Gtk.SpinButton.new_with_range(-90, 90, 0.0001)
        self._geo_lon = Gtk.SpinButton.new_with_range(-180, 180, 0.0001)
        for sp, key, lab in ((self._geo_lat, "lat", "latitude"), (self._geo_lon, "lon", "longitude")):
            sp.set_digits(4)
            sp.set_value(float(geo.get(key, 0.0)))
            sp.set_tooltip_text(t(K + lab))
            sp.set_hexpand(True)
            sp.connect("value-changed", lambda *_: self._save_geo())
            grid.append(sp)
        self._geo_chk.connect("toggled", lambda *_: self._save_geo())
        self._perm_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for w in (self._dev_label, det, diag, self._geo_chk, grid, self._perm_box):
            box.append(w)
        self._refresh_perm_section()

    def _save_geo(self):
        cfg = self._get_config()
        cfg["browser_geo"] = {"simulee": self._geo_chk.get_active(), "lat": self._geo_lat.get_value(),
                              "lon": self._geo_lon.get_value()}
        save_config(cfg)

    def _refresh_perm_section(self):
        box = getattr(self, "_perm_box", None)
        if box is None:
            return
        while (c := box.get_first_child()) is not None:
            box.remove(c)
        blocked = self._get_config().get("browser_permissions", {})
        if not blocked:
            box.append(Gtk.Label(label=t(K + "aucun_blocage"), xalign=0, css_classes=["dim-label"]))
        for host, kinds in sorted(blocked.items()):
            row = Gtk.Box(spacing=4)
            row.append(Gtk.Label(label=f"{host} : " + ", ".join(t(K + "k_" + k) for k in kinds), xalign=0, wrap=True, hexpand=True))
            b = Gtk.Button(label=t(K + "debloquer"), css_classes=["flat"])
            b.connect("clicked", lambda *_, h=host: self._unblock_site(h))
            row.append(b)
            box.append(row)

    def _detect_devices(self):
        """Caméras (cv2) et micros (pyaudio) dans un fil : le résultat revient sur le fil GTK."""
        self._dev_label.set_text(t(K + "dev_recherche"))

        def _work():
            cams = mics = None
            try:
                import cv2
                cams = 0
                for i in range(4):
                    cap = cv2.VideoCapture(i)
                    if cap.isOpened():
                        cams += 1
                    cap.release()
            except Exception:
                journaliser_erreur()
            try:
                import pyaudio
                pa = pyaudio.PyAudio()
                mics = sum(1 for i in range(pa.get_device_count()) if pa.get_device_info_by_index(i).get("maxInputChannels", 0) > 0)
                pa.terminate()
            except Exception:
                journaliser_erreur()
            txt = tf(K + "dev_resultat", "?" if cams is None else cams, "?" if mics is None else mics)
            GLib.idle_add(lambda: (self._dev_label.set_text(txt), False)[1])
        threading.Thread(target=_work, daemon=True).start()

    _DIAG_JS = """(async()=>{const r=['secure='+isSecureContext,'mediaDevices='+!!navigator.mediaDevices,'geolocation='+!!navigator.geolocation];
try{const f=await navigator.mediaDevices.getUserMedia({audio:true,video:true});f.getTracks().forEach(k=>k.stop());r.push('camera+micro=OK')}catch(e){r.push('camera+micro='+e.name+':'+e.message)}
await new Promise(ok=>navigator.geolocation?navigator.geolocation.getCurrentPosition(()=>{r.push('position=OK');ok()},e=>{r.push('position=erreur '+e.code+':'+e.message);ok()},{timeout:8000}):ok());
console.log('DIAG '+r.join(' | '))})()"""

    def _diagnose_media(self):
        """Dit POURQUOI caméra/micro/position échouent : WebKit (version, réglages lus après coup), plugins GStreamer,
        service GeoClue, puis essai réel dans la page ouverte (résultat « DIAG » dans le journal, via console-message)."""
        from .embedded_browser import _WEBKIT
        wv, out = getattr(self, "_webview", None), []
        try:
            out.append("WebKit %d.%d.%d" % (_WEBKIT.get_major_version(), _WEBKIT.get_minor_version(), _WEBKIT.get_micro_version()))
            st = wv.get_settings()
            out += [f"{p}={st.get_property(p)}" for p in ("enable-media-stream", "enable-webrtc", "enable-mediasource")]
        except Exception as e:
            out.append(tf("widgets/embedded_browser_permissions.py:v:315:23", e))
        try:
            gi.require_version("Gst", "1.0")
            from gi.repository import Gst
            Gst.init(None)
            reg = Gst.Registry.get()
            out += [f"gst:{n}={t('widgets/embedded_browser_permissions.py:log:gst_oui') if reg.find_plugin(n) else t('widgets/embedded_browser_permissions.py:log:gst_absent')}"
                    for n in ("video4linux2", "pulseaudio", "pipewire", "webrtc")]
        except Exception as e:
            out.append(tf("widgets/embedded_browser_permissions.py:log:gst_illisible", e))
        try:
            from gi.repository import Gio
            bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            noms = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "ListActivatableNames",
                                 None, GLib.VariantType("(as)"), Gio.DBusCallFlags.NONE, 2000, None).unpack()[0]
            out.append("geoclue=" + (t("widgets/embedded_browser_permissions.py:log:geoclue_dispo") if "org.freedesktop.GeoClue2" in noms else t("widgets/embedded_browser_permissions.py:v:329:93")))
        except Exception as e:
            out.append(tf("widgets/embedded_browser_permissions.py:log:geoclue_illisible", e))
        out.append(f"page={_host(wv) or t("widgets/embedded_browser_permissions.py:v:332:40")}")
        global_log(t("widgets/embedded_browser_permissions.py:log:diag_titre") + " | ".join(out))
        self._dev_label.set_text(t(K + "diag_resultat") + "\n" + "\n".join(out))
        if wv is not None:
            wv.evaluate_javascript(self._DIAG_JS, -1, None, None, None, None)
