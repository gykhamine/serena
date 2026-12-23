"""Navigateur intégré dans la fenêtre principale (EmbeddedBrowser).

Widget Gtk.Box utilisé comme vue alternative à l'espace de travail :
- Prend 100 % de l'espace disponible, WebKit occupe tout sauf la barre.
- Barre de navigation horizontale rétractable (bouton coin bas-droite).
- Session WebKit persistante : cookies, localStorage et cache stockés dans
  GS_ROOT_DIR/browser/data/ — les connexions (WhatsApp Web, etc.) survivent
  à la fermeture de l'app.
- Menu favoris : serveurs locaux détectés + favoris persistés en base.
- Navigateur de TEST avant la production (pas un navigateur classique) : aucun moteur de recherche ;
  la barre d'adresse vise le serveur du projet (test_url : « /admin/ », « 8000 », « localhost:8000 »).
- Confort navigateur : indicateur/barre de progression de chargement,
  bouton Stop pendant le chargement, indicateur de sécurité (HTTPS/HTTP),
  bannière d'erreur avec « Réessayer » si une page ne charge pas,
  recherche dans la page (Ctrl+F), zoom (Ctrl+/Ctrl-/Ctrl+0), historique
  de navigation et gestionnaire de téléchargements — tous deux persistés
  en base comme les favoris.
- Comptes e-mail : l'adresse d'un formulaire soumis (hors recherche) est mémorisée par site ;
  menu « comptes » pour la remplir d'un clic dans la page et gérer/supprimer.
- Tor inactif au départ (bascule par le bouton) ; serveurs locaux (127.0.0.1) hors proxy ;
  nouvel onglet = serveur actif du projet.
- Onglets (Gtk.Notebook) : tous partagent la même NetworkSession ; cookies
  persistés en SQLite → une seule connexion Google, même après redémarrage.
"""
from __future__ import annotations
from ..erreurs import journaliser_erreur, signaler_erreur
from ..i18n import t, tf

import json
import os
import re
import threading
import time
import urllib.parse
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gdk, Gio, Pango, GObject

from ..config import set_margins, GS_ROOT_DIR, global_log, _STACK_HOST, DEFAULT_CONFIG
from .links_panel import BoutonSousPanneau, build_links_button, build_tools_sidebar
from .deploy_guide import BrowserGuideMixin  # assistant de déploiement (à côté de la page, deux onglets internes)
from .embedded_browser_cache import build_clear_cache_button  # effacer le cache, sessions au choix
from ..navigation_identity import apply_firefox_identity
from ..reprise_session import derniere_page, reprise_site
from .. import profils_navigateur as _profils  # profils de connexion (plusieurs comptes Google…), un par session
from .profils_navigateur_ui import build_profiles_button
from ..remote_fetch import is_onion_url, system_tor_socks_available
from ..net_dualstack import probe_scheme
from ..ui_icons import tab_label_box, icon_button
from .responsive import WrapLayout, free_paned, adaptive_paned
from ..database import (
    get_browser_bookmarks, save_browser_bookmark, delete_browser_bookmark,
    add_browser_history_entry, get_browser_history, clear_browser_history,
    add_browser_download, update_browser_download_status, get_browser_downloads,
    save_config, encrypt_browser_secret, decrypt_browser_secret,
)


def _try_import_webkit():
    for version in ("6.0",):
        try:
            gi.require_version("WebKit", version)
            from gi.repository import WebKit  # noqa
            return WebKit
        except Exception:
            journaliser_erreur()
    return None


_WEBKIT = _try_import_webkit()
from .embedded_browser_test import BrowserTestMixin  # outils de test avant la production
from .embedded_browser_home import BrowserHomeMixin  # page par défaut des nouveaux onglets (réglage utilisateur)
from . import gnome_extensions
from .embedded_browser_downloads import BrowserDownloadsMixin, _get_downloads_dir, _media_locale  # gestionnaire de téléchargements
from .embedded_browser_permissions import BrowserPermissionsMixin, system_location_enabled, set_system_location  # caméra, micro, position, permissions par site

_TOR_SOCKS_PROXY_URI = "socks5://127.0.0.1:9050"
# Hors Tor : le serveur du projet (boucle locale ET réseau privé) — Tor refuse ces adresses ; seuls les .onion et le web passent par lui.
_TOR_NO_PROXY = ["localhost", "127.0.0.1", "::1", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"]

# Injecté dans toutes les pages/frames : e-mail d'un formulaire soumis (Entrée ou submit), hors formulaires de recherche.
_EMAIL_JS = (
    "(()=>{const H=window.webkit&&webkit.messageHandlers&&webkit.messageHandlers.gsemail;if(!H)return;"
    "const S='input[type=email],input[autocomplete=email],input[autocomplete=username],input[name*=mail i]';"
    "const send=i=>{const f=i.form,v=i.value.trim();if(f&&(f.matches('[role=search]')||f.querySelector('input[type=search]')))return;"
    "if(/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(v))H.postMessage(JSON.stringify({e:v,d:location.hostname}))};"
    "document.addEventListener('submit',e=>{const i=e.target.querySelector&&e.target.querySelector(S);i&&send(i)},true);"
    "document.addEventListener('keydown',e=>{e.key==='Enter'&&e.target.matches&&e.target.matches(S)&&send(e.target)},true)})()")
# Barre de défilement toujours visible (WebKitGTK n'affiche par défaut qu'une barre fine qui s'efface) ;
# niveau AUTHOR : une page qui style sa propre barre garde son rendu (test fidèle à la production).
_SCROLLBAR_CSS = ("::-webkit-scrollbar{width:12px;height:12px}"
                  "::-webkit-scrollbar-track{background:#1a1c1f}"
                  "::-webkit-scrollbar-thumb{background:#5b5f66;border:2px solid #1a1c1f;border-radius:6px}"
                  "::-webkit-scrollbar-thumb:hover{background:#7a7f87}"
                  "::-webkit-scrollbar-corner{background:#1a1c1f}")
# Remplit le champ actif (ou le 1er champ e-mail) en déclenchant input/change (compatible React).
_FILL_JS = ("(v=>{const a=document.activeElement,i=a&&a.matches&&a.matches('input')?a:document.querySelector('input[type=email],input[autocomplete=email],input[autocomplete=username]');"
            "if(!i)return;Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(i,v);"
            "['input','change'].forEach(t=>i.dispatchEvent(new Event(t,{bubbles:true})))})(%s)")

from ..legal import gci_site_index

# Site GCI embarque (legal/GCI/site/<langue>/) : accueil dans la langue de l'appli, sinon en francais (fr/).
_HOME_URL = "about:gci-home"  # repere : remplace par l'URL reelle a l'ouverture de l'onglet (langue courante)


def _gci_home_url() -> str:
    p = gci_site_index()
    return p.as_uri() if p.exists() else "about:blank"


# Navigateur de test avant la production (pas un navigateur classique) : aucun moteur de recherche.
_TEST_FALLBACK = "http://127.0.0.1:8000"  # serveur de dev Django par défaut quand aucun serveur n'est détecté

def test_url(text: str, base: str = _TEST_FALLBACK) -> str:
    """Saisie de la barre d'adresse → URL à tester (source unique, aussi pour django_webview_dialog).
    « /admin/ » → chemin sur `base` ; « 8000[/x] » → port local ; « nom » → https://nom.com ; hôte → HTTPS (HTTP pour .onion, .local, IP) ; schéma saisi → tel quel (retirer le « s » pour HTTP)."""
    host = text.split("/")[0]
    if text.startswith("//") and len(text) > 2 and text[2] != "/":
        return "https:" + text  # « //kaggle.com » : le début « https: » seul manque
    if "://" in text or re.match(r"[a-z][a-z0-9+.-]*:(?!\d)", text, re.I):  # déjà complète : schéma (https://, about:, mailto:, data:, file:…) → tel quel, jamais de « .com » ajouté
        return text
    if host.isdigit():
        return f"{probe_scheme(int(host))}://127.0.0.1:" + text  # http OU https selon ce que le serveur sert vraiment
    name, _, port = host.rpartition(":")
    if name in ("localhost", "127.0.0.1", "[::1]") and port.isdigit():
        return f"{probe_scheme(int(port))}://" + text
    if re.fullmatch(r"[\w-]+", host) and host != "localhost" and text[:1] != "/":
        return "https://" + host + ".com" + text[len(host):]  # nom seul (« kaggle », « kaggle/datasets ») → https://nom.com ; « /admin/ » reste le serveur du projet
    if "." in host or ":" in host or host == "localhost":
        http = host.rsplit(":", 1)[0].endswith((".onion", ".local")) or re.fullmatch(r"[\d.]+(:\d+)?", host) or host == "localhost"
        return ("http://" if http else "https://") + text  # HTTPS par défaut ; pour HTTP, retirer le « s » de la barre puis valider (.onion, IP et .local restent en HTTP)
    return base.rstrip("/") + "/" + text.lstrip("/")


# Session persistante partagée (une seule pour tout le process)
_persistent_session = None
_tor_session = None
_profile_sessions = {}   # slug -> NetworkSession des profils autres que le principal (le principal reste _persistent_session)


def _keep_session_cookies(cm):
    """Cookies de session (sans date d'expiration) : WebKit les jette à la fermeture, d'où les reconnexions. Ils reçoivent un an : la
    connexion est gardée tant que le site l'accepte (sinon il la refuse et on se reconnecte). Les cookies datés ne sont jamais retouchés.
    ANTI-TEMPÊTE : chaque add_cookie() déclenche à son tour « changed ». Avant, chaque « changed » relançait aussitôt get_all_cookies() puis
    un add_cookie() par cookie : cascade de rappels réentrants dans le processus d'interface de WebKit à chaque navigation. Maintenant un
    seul passage, différé de 1,5 s, quel que soit le nombre de « changed » reçus entre-temps (le passage suivant ne trouve plus rien à faire)."""
    attente = [0]

    def _fini(src, res):
        try:
            src.add_cookie_finish(res)   # termine proprement l'opération asynchrone
        except Exception:
            pass

    def _done(src, res):
        try:
            for c in src.get_all_cookies_finish(res):
                if c.get_expires() is None:
                    c.set_max_age(31536000)
                    src.add_cookie(c, None, _fini)
        except Exception as e:
            global_log(tf("widgets/embedded_browser.py:log:keep_cookies", e))

    def _plus_tard():
        attente[0] = 0
        try:
            cm.get_all_cookies(None, _done)
        except Exception as e:
            global_log(tf("widgets/embedded_browser.py:log:keep_cookies", e))
        return False

    cm.connect("changed", lambda m: attente[0] or attente.__setitem__(0, GLib.timeout_add(1500, _plus_tard)))


def _filet_cookies(cm, fichier: Path):
    """FILET DE SÉCURITÉ des connexions : copie JSON de tous les cookies dans le dossier de travail, rejouée au lancement suivant.
    Le SQLite de WebKit peut ne rien garder (disque FAT/NTFS/NFS du système live, fichier -wal ou verrou refusé, arrêt brutal avant
    l'écriture) sans aucune erreur visible ; cette copie, atomique et indépendante de SQLite, garantit le retour des connexions."""
    now = time.time()
    try:
        from gi.repository import Soup
        for n, v, d, p, exp, sec, ho in json.loads(fichier.read_text("utf-8")):
            if exp > now:
                c = Soup.Cookie.new(n, v, d, p, int(exp - now))
                c.set_secure(bool(sec)); c.set_http_only(bool(ho))
                cm.add_cookie(c, None, lambda *_: None)
    except FileNotFoundError:
        pass
    except Exception as e:
        global_log(tf("widgets/embedded_browser.py:log:filet_lecture", e))
    attente = [0]

    def _ecrit(src, res):
        try:
            t0, rows = time.time(), []
            for c in src.get_all_cookies_finish(res):
                e = c.get_expires()
                exp = e.to_unix() if e else t0 + 31536000   # cookie de session : un an, comme _keep_session_cookies
                if exp > t0:
                    rows.append([c.get_name(), c.get_value(), c.get_domain(), c.get_path(), exp, c.get_secure(), c.get_http_only()])
            tmp = fichier.with_name(fichier.name + ".tmp")
            tmp.write_text(json.dumps(rows), "utf-8")
            os.chmod(tmp, 0o600)   # ces valeurs OUVRENT les comptes : lisibles par l'utilisateur seul
            os.replace(tmp, fichier)
        except Exception as e:
            global_log(tf("widgets/embedded_browser.py:log:filet_ecriture", e))

    def _plus_tard():
        attente[0] = 0
        cm.get_all_cookies(None, _ecrit)
        return False
    cm.connect("changed", lambda m: attente[0] or attente.__setitem__(0, GLib.timeout_add(1500, _plus_tard)))


def _etat_session(data_dir: Path) -> str:
    """Une ligne qui dit POURQUOI une connexion n'a pas survécu : état du dossier de session AU LANCEMENT (avant que WebKit y touche)."""
    import sqlite3
    try:
        fs = max((l.split() for l in Path("/proc/mounts").read_text().splitlines() if str(data_dir).startswith(l.split()[1])),
                 key=lambda m: len(m[1]), default=["?", "?", "?"])[2]
        sq = data_dir / "cookies.sqlite"
        try:
            n = sqlite3.connect(f"file:{sq}?mode=ro&immutable=1", uri=True).execute("select count(*) from moz_cookies").fetchone()[0] if sq.exists() else "absent"
        except Exception as e:
            n = f"illisible ({type(e).__name__})"
        try:
            m = len(json.loads((data_dir / "cookies_filet.json").read_text("utf-8")))
        except Exception:
            m = "absente"
        return tf("widgets/embedded_browser.py:log:etat_session", str(data_dir), fs, data_dir.stat().st_uid, os.geteuid(), n, m,
                  len(list(data_dir.parent.glob(data_dir.name + ".refuse_*"))))
    except Exception as e:
        return tf("ui3.162", e)


def _persist_cookies(session, data_dir: Path, keep_session=False):
    """Cookies en SQLite : sinon perdus à la fermeture (reconnexion Google). keep_session : cookies de session conservés aussi."""
    global_log(_etat_session(data_dir))
    try:
        # WebKitGTK 6 : le CookieManager est sur la NetworkSession (repli : WebsiteDataManager)
        getter = getattr(session, "get_cookie_manager", None) or session.get_website_data_manager().get_cookie_manager
        cm = getter()
        cm.set_persistent_storage(str(data_dir / "cookies.sqlite"), _WEBKIT.CookiePersistentStorage.SQLITE)
        if os.environ.get("GSC_COOKIES_SIMPLES") == "1":
            global_log("GSC_COOKIES_SIMPLES=1 : cookies de session prolongés et copie JSON désactivés (SQLite WebKit seul).")
        else:
            if keep_session:
                _keep_session_cookies(cm)
            _filet_cookies(cm, data_dir / "cookies_filet.json")
        try:
            session.set_itp_enabled(False)   # la prévention de traçage de WebKit purge cookies/stockage de sites : Firefox ne le fait pas ainsi
        except Exception:
            signaler_erreur()
    except Exception as e:
        global_log(tf("widgets/embedded_browser.py:log:137:19", e))


def _work_browser(*parts) -> Path:
    """Données du navigateur dans le DOSSIER DE TRAVAIL (work_dir/browser/…), à côté des projets et des clés."""
    return Path(DEFAULT_CONFIG.get("work_dir") or GS_ROOT_DIR).joinpath("browser", *parts)


def _dossier_session(d: Path) -> Path:
    """Dossier des données d'une session (cookies, stockage des sites), garanti inscriptible par l'utilisateur courant.
    Un dossier créé un jour par root (lancement en sudo/pkexec) laisse WebKit incapable d'écrire `cookies.sqlite` : aucune erreur
    visible, mais toutes les connexions sont perdues à chaque redémarrage. Dans ce cas, l'ancien dossier est mis de côté (renommé,
    jamais supprimé) et un dossier neuf, à l'utilisateur, prend sa place."""
    d.mkdir(parents=True, exist_ok=True)
    try:
        ok = os.access(d, os.W_OK | os.X_OK) and all(os.access(f, os.W_OK) for f in d.glob("cookies.sqlite*"))
        if ok:
            t = d / ".ecriture_test"
            t.write_text("1", encoding="utf-8")
            t.unlink()
            return d
    except OSError:
        signaler_erreur()
    ecarte = d.with_name(f"{d.name}.refuse_{int(time.time())}")
    try:
        d.rename(ecarte)
        d.mkdir(parents=True, exist_ok=True)
        global_log(tf("widgets/embedded_browser.py:log:dossier_ecarte", str(d), str(ecarte)))
    except OSError as e:
        global_log(tf("widgets/embedded_browser.py:log:dossier_illisible", str(d), e))
    return d


def _get_profile_session(slug):
    """Session WebKit du profil `slug` (autre que le principal) : ses propres cookies/stockage, gardés comme ceux du profil principal."""
    if slug in _profile_sessions or _WEBKIT is None:
        return _profile_sessions.get(slug)
    try:
        d_data, d_cache = _profils.dossiers(_work_browser(), slug)
        data, cache = _dossier_session(d_data), _dossier_session(d_cache)
        session = _WEBKIT.NetworkSession.new(str(data), str(cache))
        _persist_cookies(session, data, keep_session=True)
        try:
            session.set_persistent_credential_storage_enabled(True)
        except Exception:
            signaler_erreur()
        _profile_sessions[slug] = session
    except Exception as e:
        global_log(tf("profils.log.session", slug, e))
    return _profile_sessions.get(slug)


def _get_persistent_session():
    actif = _profils.actif(_work_browser())
    if actif != _profils.DEFAUT:   # profil choisi par l'utilisateur : sa propre session (jamais repli sur le principal : les comptes ne se mélangent pas)
        return _get_profile_session(actif)
    return _get_default_session()  # profil principal : exactement comme avant


def _get_default_session():
    global _persistent_session
    if _persistent_session is not None or _WEBKIT is None:
        return _persistent_session
    try:
        data, cache = _dossier_session(_work_browser("data")), _dossier_session(_work_browser("cache"))
        _persistent_session = _WEBKIT.NetworkSession.new(str(data), str(cache))
        _persist_cookies(_persistent_session, data, keep_session=True)
        try:
            _persistent_session.set_persistent_credential_storage_enabled(True)   # identifiants HTTP (authentification de site) gardés
        except Exception:
            signaler_erreur()
    except Exception as e:
        global_log(tf("widgets/embedded_browser.py:log:152:19", e))
    return _persistent_session


def _get_tor_session():
    global _tor_session
    if _tor_session is not None or _WEBKIT is None:
        return _tor_session
    try:
        tor_data, tor_cache = _dossier_session(_work_browser("tor_data")), _dossier_session(_work_browser("tor_cache"))
        session = _WEBKIT.NetworkSession.new(str(tor_data), str(tor_cache))
        _persist_cookies(session, tor_data, keep_session=True)   # mêmes connexions gardées qu'en session normale
        proxy = _WEBKIT.NetworkProxySettings.new(_TOR_SOCKS_PROXY_URI, _TOR_NO_PROXY)
        session.set_proxy_settings(_WEBKIT.NetworkProxyMode.CUSTOM, proxy)
        _tor_session = session
    except Exception as e:
        global_log(tf("widgets/embedded_browser.py:log:171:19", e))
    return _tor_session


def _hote_de_confiance(host: str) -> bool:
    """Hôte du projet : boucle locale, réseau privé, .onion, nom sans point. Seuls ceux-là peuvent avoir un certificat auto-signé."""
    import ipaddress
    h = (host or "").strip("[]").lower()
    try:
        a = ipaddress.ip_address(h)
        return a.is_loopback or a.is_private or a.is_link_local
    except ValueError:
        return bool(h) and (h.endswith((".onion", ".local")) or "." not in h)


def accepter_tls_local(wv):
    """WebKit refuse tout certificat non signé par une autorité (celui du Panneau est auto-signé, un .onion n'en a jamais, une IP
    ne correspond jamais au nom) : la page échouait. Pour les hôtes du projet seulement, on accepte le certificat puis on recharge."""
    import time
    vus = {}

    def _tls(wv, uri, cert, errors):
        try:
            host = GLib.Uri.parse(uri, GLib.UriFlags.NONE).get_host()
        except Exception:
            return False
        if not _hote_de_confiance(host) or time.monotonic() - vus.get(uri, -9) < 3:
            return False  # hôte public, ou déjà réessayé à l'instant : erreur normale
        vus[uri] = time.monotonic()
        try:
            s = wv.get_network_session()
            if hasattr(s, "allow_tls_certificate_for_host"):
                s.allow_tls_certificate_for_host(cert, host)
            else:
                s.set_tls_errors_policy(_WEBKIT.TLSErrorsPolicy.IGNORE)
        except Exception:
            return False
        GLib.idle_add(wv.load_uri, uri)
        return True
    try:
        wv.connect("load-failed-with-tls-errors", _tls)
    except Exception:
        signaler_erreur()


def tor_ready() -> bool:
    """Session Tor créable ET démon Tor à l'écoute sur 9050 (sinon toute page hors local échouerait en silence)."""
    return _get_tor_session() is not None and system_tor_socks_available(timeout=0.5)


def make_tor_toggle_widgets(swap_cb, error_cb=None):
    """Crée un ToggleButton Tor + un badge « TOR » réutilisables par n'importe quel navigateur.

    swap_cb(tor: bool) — appelé quand l'utilisateur bascule.
    error_cb(msg: str) — si Tor indisponible ; si None, le tooltip reçoit le message.
    Retourne (btn_tor, tor_badge, update_visual).
    update_visual(active: bool) — synchronise l'aspect sans déclencher toggled.
    """
    btn = Gtk.ToggleButton()
    btn.set_icon_name("network-vpn-symbolic")
    btn.set_tooltip_text(t("widgets/embedded_browser.py:156:26"))
    btn.add_css_class("flat")

    badge = Gtk.Label(label=t("widgets/embedded_browser.py:159:29"))
    badge.add_css_class("tor-badge")
    badge.set_tooltip_text(t("widgets/embedded_browser.py:161:28"))
    badge.set_visible(False)

    def _update_visual(active):
        if active:
            btn.add_css_class("suggested-action")
            btn.remove_css_class("flat")
        else:
            btn.remove_css_class("suggested-action")
            btn.add_css_class("flat")
        badge.set_visible(active)

    def _on_toggled(b):
        if b.get_active():
            if not tor_ready():
                b.set_active(False)
                _update_visual(False)
                msg = t("widgets/embedded_browser.py:tor:off")
                if error_cb:
                    error_cb(msg)
                else:
                    b.set_tooltip_text(msg)
                return
            swap_cb(True)
            _update_visual(True)
        else:
            swap_cb(False)
            _update_visual(False)

    btn.connect("toggled", _on_toggled)
    return btn, badge, _update_visual


class _ZoneSansHauteur(Gtk.Box):
    """Conteneur de la zone web (onglets + WebView) qui ne réclame AUCUNE hauteur à son parent.

    Une WebView (et la page qu'elle affiche) annonce une hauteur préférée ; sans ce garde-fou elle remonte par le navigateur puis par le
    Gtk.Stack principal (homogène : il prend la hauteur du plus grand de ses écrans) jusqu'à la fenêtre, qui grandit ou ne peut plus
    rétrécir. Ici la hauteur est reçue de l'extérieur, jamais imposée : seule la largeur est transmise normalement."""

    def do_measure(self, orientation, for_size):
        mini, nat, mini_base, nat_base = Gtk.Box.do_measure(self, orientation, for_size)
        if orientation == Gtk.Orientation.VERTICAL:
            return 0, 0, -1, -1
        return mini, nat, mini_base, nat_base


class EmbeddedBrowser(BrowserHomeMixin, BrowserTestMixin, BrowserDownloadsMixin, BrowserPermissionsMixin, BrowserGuideMixin, Gtk.Box):
    """Vue navigateur plein-espace pour Gtk.Stack de l'app principale."""

    def do_measure(self, orientation, for_size):
        """Hauteur préférée = hauteur minimale : le navigateur occupe la place que la fenêtre lui donne et ne la dicte jamais
        (la hauteur de la fenêtre ne dépend plus de celle du navigateur ; barres et bandeaux gardent leur minimum)."""
        mini, nat, mini_base, nat_base = Gtk.Box.do_measure(self, orientation, for_size)
        if orientation == Gtk.Orientation.VERTICAL:
            return mini, mini, mini_base, mini_base
        return mini, nat, mini_base, nat_base

    def __init__(self, get_config, get_active_urls=None, on_fullscreen=None, get_project_root=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._get_project_root_cb = get_project_root or (lambda: None)  # dossier du projet ouvert (valeurs de départ de l'assistant)
        self.set_hexpand(True)
        self.set_vexpand(True)
        self.set_overflow(Gtk.Overflow.HIDDEN)
        self._get_config = get_config          # callable → dict config
        self._get_active_urls = get_active_urls  # callable → [(name, url)] ou None
        self._tor_active = False
        self._is_loading = False
        self._active_downloads = 0
        # Plein écran de la page (PAS de la fenêtre) : la WebView prend 100 % de la place.
        # on_fullscreen(bool) permet à l'app de masquer/rétablir ses propres éléments
        # (en-tête, bandeau, barre de statut) sans que ce widget les connaisse.
        self._on_fullscreen = on_fullscreen
        self._page_fs = False
        self._navbar_was_visible = True

        # ── Barre de navigation ──────────────────────────────────────
        self._navbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        set_margins(self._navbar, 4)
        self._navbar.set_hexpand(True)

        btn_back = Gtk.Button(icon_name="go-previous-symbolic")
        btn_back.set_tooltip_text(t("widgets/embedded_browser.py:221:35"))
        btn_back.add_css_class("flat")
        btn_forward = Gtk.Button(icon_name="go-next-symbolic")
        btn_forward.set_tooltip_text(t("widgets/embedded_browser.py:224:38"))
        btn_forward.add_css_class("flat")
        self._btn_back, self._btn_forward = btn_back, btn_forward  # grisés selon l'historique réel de l'onglet (_sync_nav_buttons)
        btn_back.set_sensitive(False)
        btn_forward.set_sensitive(False)

        # Recharger / Stop — un seul bouton dont l'icône et l'action
        # basculent selon l'état de chargement (comme un vrai navigateur).
        self._btn_reload = Gtk.Button(icon_name="view-refresh-symbolic")
        self._btn_reload.set_tooltip_text(t("widgets/embedded_browser.py:230:43"))
        self._btn_reload.add_css_class("flat")

        # Indicateur de sécurité (🔒 HTTPS / ⚠️ HTTP / vide si pas d'URL)
        self._security_icon = Gtk.Image.new_from_icon_name("channel-insecure-symbolic")
        self._security_icon.set_margin_start(2)
        self._security_icon.set_visible(False)

        # Barre d'adresse
        self._url_entry = Gtk.Entry()
        self._url_entry.set_hexpand(True)
        self._url_entry.set_placeholder_text(t("widgets/embedded_browser.py:246:46"))

        btn_go = Gtk.Button(icon_name="media-playback-start-symbolic")
        btn_go.set_tooltip_text(t("widgets/embedded_browser.py:249:33"))
        btn_go.add_css_class("suggested-action")

        # Favoris / serveurs
        self._bookmarks_btn = BoutonSousPanneau(icon_name="user-bookmarks-symbolic", tooltip_text=t("widgets/embedded_browser.py:255:46"))
        self._build_bookmarks_menu()

        # Enregistrer favori
        btn_add_bm = Gtk.Button(icon_name="bookmark-new-symbolic")
        btn_add_bm.set_tooltip_text(t("widgets/embedded_browser.py:261:37"))
        btn_add_bm.add_css_class("flat")

        # Historique
        self._history_btn = BoutonSousPanneau(icon_name="document-open-recent-symbolic", tooltip_text=t("widgets/embedded_browser.py:267:44"))
        self._build_history_menu()

        # Deeper : ouverture directe depuis le navigateur (session IA unique, sans passer par un contexte)
        self._links_btn = build_links_button(self.navigate_to, lambda: self._guide_open())  # panneau de liens (données, communication, marché, Google, SEO, forums, serveurs)
        btn_deeper = icon_button("deeper", css_classes=["flat"])
        btn_deeper.connect("clicked", self._open_deeper_here)
        btn_mail = icon_button("deeper_mail", css_classes=["flat"])   # Deeper Mail : une boîte mail au choix, session gardée
        btn_mail.connect("clicked", self._open_deeper_mail_here)

        # Comptes e-mail (remplir / gérer)
        self._em_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        set_margins(self._em_box, 6)
        # Sous-panneau à contenu variable : ScrolledWindow qui prend toute la place du panneau latéral
        em_scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True, hexpand=True)
        em_scroll.set_child(self._em_box)
        self._emails_btn = BoutonSousPanneau(icon_name="avatar-default-symbolic", tooltip_text=t("widgets/embedded_browser.py:277:56"))
        self._emails_btn.panneau.definir_contenu(em_scroll)
        self._emails_btn.panneau.a_louverture(lambda: self._refresh_emails_menu())

        # Profils de connexion (plusieurs comptes Google, etc.) : chaque profil a sa propre session ; le choix est partagé avec Deeper
        self._profiles_btn = build_profiles_button()
        _profils.abonner(self._on_profil_change)

        # Recherche dans la page
        btn_find = Gtk.Button(icon_name="system-search-symbolic")
        btn_find.set_tooltip_text(t("widgets/embedded_browser.py:281:35"))
        btn_find.add_css_class("flat")

        # Téléchargements
        self._downloads_btn = BoutonSousPanneau(icon_name="folder-download-symbolic", tooltip_text=t("widgets/embedded_browser.py:287:46"))
        self._build_downloads_menu()

        # Zoom
        btn_zoom_out = Gtk.Button(icon_name="zoom-out-symbolic")
        btn_zoom_out.set_tooltip_text(t("widgets/embedded_browser.py:293:39"))
        btn_zoom_out.add_css_class("flat")
        self._zoom_label = Gtk.Label(label="100 %")
        self._zoom_label.add_css_class("dim-label")
        self._zoom_label.set_width_chars(5)
        btn_zoom_in = Gtk.Button(icon_name="zoom-in-symbolic")
        btn_zoom_in.set_tooltip_text(t("widgets/embedded_browser.py:299:38"))
        btn_zoom_in.add_css_class("flat")

        # Tor — bouton + badge via le helper partagé
        def _swap_tor(tor):
            self._swap_webview(_get_tor_session() if tor else _get_persistent_session())
        self._btn_tor, self._tor_badge, self._update_tor_visual = make_tor_toggle_widgets(
            swap_cb=_swap_tor,
            error_cb=lambda msg: (
                self._error_label.set_text(msg),
                self._error_revealer.set_reveal_child(True),
            ),
        )

        # Localisation du système : bascule l'interrupteur de Paramètres > Confidentialité > Localisation
        self._btn_loc = Gtk.ToggleButton(icon_name="find-location-symbolic", tooltip_text=t("widgets/embedded_browser.py:geo_sys_btn"), css_classes=["flat"], sensitive=False)
        self._loc_busy = True
        def _loc_init():
            on = system_location_enabled()
            def _apply():
                self._loc_busy = True; self._btn_loc.set_active(bool(on)); self._loc_busy = False
                self._btn_loc.set_sensitive(on is not None)
                return False
            GLib.idle_add(_apply)
        threading.Thread(target=_loc_init, daemon=True).start()
        def _loc_toggled(b):
            if self._loc_busy: return
            on = b.get_active()
            def _work():
                ok = set_system_location(on)
                from ..notifications import notifier   # notification système (comme les autres retours), à l'activation comme à la désactivation
                if ok: GLib.idle_add(lambda: (notifier(t("widgets/embedded_browser.py:geo_sys_on" if on else "widgets/embedded_browser.py:geo_sys_off")), False)[-1])
                else: GLib.idle_add(lambda: (setattr(self, "_loc_busy", True), b.set_active(not on), setattr(self, "_loc_busy", False), notifier(t("widgets/embedded_browser.py:geo_sys_fail")), False)[-1])
            threading.Thread(target=_work, daemon=True).start()
        self._btn_loc.connect("toggled", _loc_toggled)

        btn_new_tab = Gtk.Button(icon_name="tab-new-symbolic", tooltip_text=t("widgets/embedded_browser.py:313:77"), css_classes=["flat"])

        btn_open_file = Gtk.Button(icon_name="document-open-symbolic", tooltip_text=t("widgets/embedded_browser.py:open_file"), css_classes=["flat"])
        btn_open_file.connect("clicked", self._open_file_dialog)
        btn_home = self._build_home_button()   # page par défaut des nouveaux onglets : champ (chemin actuel) ou sélection du fichier

        # Bouton masquer barre (coin)
        btn_hide = Gtk.Button(icon_name="pan-up-symbolic")
        btn_hide.set_tooltip_text(t("widgets/embedded_browser.py:317:35"))
        btn_hide.add_css_class("flat")

        btn_fs = Gtk.Button(icon_name="view-fullscreen-symbolic")
        btn_fs.set_tooltip_text(t("widgets/embedded_browser.py:321:33"))
        btn_fs.add_css_class("flat")

        btn_guide = Gtk.Button(icon_name="help-browser-symbolic", tooltip_text=t("widgets/deploy_guide.py:tip"), css_classes=["flat"])
        btn_guide.connect("clicked", self._guide_open)  # assistant de déploiement : s'ouvre à côté de la page
        self._build_test_tools()
        self._clear_cache_btn = build_clear_cache_button(self._bm_toast)
        # Sur la barre : 4 boutons pour naviguer (précédent, suivant, recharger, aller) + l'adresse ; tout le reste est regroupé dans un seul menu.
        self._tools_btn, self._tools_panel = build_tools_sidebar([
            ("grp_page", [btn_new_tab, btn_open_file, btn_home, btn_find, btn_zoom_out, self._zoom_label, btn_zoom_in, btn_fs, btn_hide]),
            ("grp_saved", [self._bookmarks_btn, btn_add_bm, self._history_btn, self._downloads_btn]),
            ("grp_tools", [self._links_btn, btn_guide, btn_deeper, btn_mail, self._emails_btn, self._profiles_btn, self._test_btn]),
            ("grp_privacy", [self._btn_tor, self._btn_loc, self._clear_cache_btn]),
        ], close_on=(btn_new_tab, btn_open_file, btn_find, btn_fs, btn_hide, btn_deeper, btn_mail, btn_add_bm, btn_guide),
            )   # chaque BoutonSousPanneau relit son contenu à l'ouverture (panneau.a_louverture), plus de popover
        from ..notifications import _LOGO
        self._logo_url = Gtk.Image.new_from_file(str(_LOGO))
        self._logo_url.set_pixel_size(24)
        self._logo_url.set_tooltip_text("Serena")
        for w in (btn_back, btn_forward, self._btn_reload,
                  self._logo_url, self._security_icon, self._tor_badge, self._url_entry, btn_go, self._tools_btn):
            self._navbar.append(w)

        self._navbar.set_layout_manager(WrapLayout(4))  # à la ligne au lieu d'écraser la barre d'adresse (portrait)
        self.append(self._navbar)

        # ── Barre de progression de chargement ─────────────────────────
        self._progress = Gtk.ProgressBar()
        self._progress.set_visible(False)
        self._progress.add_css_class("osd")
        self._progress.set_size_request(-1, 3)
        self.append(self._progress)

        self._navbar_separator = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        self.append(self._navbar_separator)

        # ── Barre de recherche dans la page (repliable) ────────────────
        self._find_revealer = Gtk.Revealer()
        self._find_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        find_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        set_margins(find_box, 6)
        self._find_entry = Gtk.Entry()
        self._find_entry.set_hexpand(True)
        self._find_entry.set_placeholder_text(t("widgets/embedded_browser.py:350:47"))
        self._find_count_label = Gtk.Label(label="")
        self._find_count_label.add_css_class("dim-label")
        btn_find_prev = Gtk.Button(icon_name="go-up-symbolic")
        btn_find_prev.set_tooltip_text(t("widgets/embedded_browser.py:354:40"))
        btn_find_prev.add_css_class("flat")
        btn_find_next = Gtk.Button(icon_name="go-down-symbolic")
        btn_find_next.set_tooltip_text(t("widgets/embedded_browser.py:357:40"))
        btn_find_next.add_css_class("flat")
        btn_find_close = Gtk.Button(icon_name="window-close-symbolic")
        btn_find_close.set_tooltip_text(t("widgets/embedded_browser.py:360:41"))
        btn_find_close.add_css_class("flat")
        for w in (self._find_entry, self._find_count_label, btn_find_prev,
                  btn_find_next, btn_find_close):
            find_box.append(w)
        self._find_revealer.set_child(find_box)
        self.append(self._find_revealer)

        # ── Bouton réafficher barre (flottant bas-droite) ─────────────
        self._show_bar_overlay = Gtk.Overlay()
        self._show_bar_overlay.set_hexpand(True)
        self._show_bar_overlay.set_vexpand(True)

        self._btn_show_bar = Gtk.Button(icon_name="pan-down-symbolic")
        self._btn_show_bar.set_tooltip_text(t("widgets/embedded_browser.py:374:45"))
        self._btn_show_bar.add_css_class("flat")
        self._btn_show_bar.set_halign(Gtk.Align.END)
        self._btn_show_bar.set_valign(Gtk.Align.END)
        self._btn_show_bar.set_margin_end(8)
        self._btn_show_bar.set_margin_bottom(8)
        self._btn_show_bar.set_visible(False)
        self._show_bar_overlay.add_overlay(self._btn_show_bar)

        # Bouton flottant « quitter le plein écran » : toujours visible en plein écran, collé au bord gauche et déplaçable de haut en bas
        # seulement (coin_discret.rendre_discret) ; même comportement que celui de l'interface GTK du projet, app/core.py::_btn_gtk_fs
        self._btn_exit_fs = Gtk.Button(icon_name="view-restore-symbolic")
        self._btn_exit_fs.set_tooltip_text(t("widgets/embedded_browser.py:385:44"))
        self._btn_exit_fs.add_css_class("suggested-action")
        self._btn_exit_fs.set_halign(Gtk.Align.START)
        self._btn_exit_fs.set_valign(Gtk.Align.START)
        self._btn_exit_fs.set_visible(False)
        self._show_bar_overlay.add_overlay(self._btn_exit_fs)
        from ..coin_discret import rendre_discret
        rendre_discret(self._btn_exit_fs)

        self._split = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL, hexpand=True, vexpand=True)  # page web | assistant de déploiement (deploy_guide.BrowserGuideMixin)
        free_paned(self._split)
        adaptive_paned(self._split)  # empilé en portrait / petit écran
        self._split.set_start_child(self._show_bar_overlay)  # page web ; l'assistant (second enfant) vient à la demande
        self.append(self._split)  # le panneau des outils est la bulle du bouton (MenuButton) : plus de Paned qui bouge

        # ── Slot WebView ──────────────────────────────────────────────
        self._view_slot = _ZoneSansHauteur(orientation=Gtk.Orientation.VERTICAL)
        self._view_slot.set_hexpand(True)
        self._view_slot.set_vexpand(True)
        self._view_slot.set_overflow(Gtk.Overflow.HIDDEN)
        self._show_bar_overlay.set_child(self._view_slot)

        # ── Onglets (barre visible dès 2 onglets) ─────────────────────
        self._nb = Gtk.Notebook(scrollable=True, vexpand=True, show_tabs=False)
        self._nb.connect("notify::page", self._on_tab_switched)

        # ── Bannière d'erreur (si une page ne charge pas) ───────────────
        self._error_revealer = Gtk.Revealer()
        self._error_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        self._error_revealer.set_valign(Gtk.Align.START)
        err_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        err_box.add_css_class("error")
        set_margins(err_box, 8)
        err_icon = Gtk.Image.new_from_icon_name("dialog-warning-symbolic")
        self._error_label = Gtk.Label(label="", xalign=0, wrap=True)
        self._error_label.set_hexpand(True)
        btn_retry = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=t("widgets/embedded_browser.py:416:80"))
        btn_retry.add_css_class("suggested-action")
        btn_err_close = Gtk.Button(icon_name="window-close-symbolic")
        btn_err_close.set_tooltip_text(t("widgets/embedded_browser.py:tip_err_close"))
        btn_err_close.add_css_class("flat")
        for w in (err_icon, self._error_label, btn_retry, btn_err_close):
            err_box.append(w)
        self._error_revealer.set_child(err_box)
        self._show_bar_overlay.add_overlay(self._error_revealer)
        btn_retry.connect("clicked", lambda *_: (self._error_revealer.set_reveal_child(False),
                                                   self._webview.reload() if self._webview else None))
        btn_err_close.connect("clicked", lambda *_: self._error_revealer.set_reveal_child(False))

        # ── « Ramener » global : actif sur TOUT onglet du navigateur (pas
        # seulement un onglet IA Deeper déjà lié à un bloc/fichier précis).
        # Une copie faite n'importe où sur le web propose de choisir un
        # fichier du projet et l'ouvre dans l'éditeur ; le texte reste sur le
        # presse-papiers, il suffit de cliquer le bloc visé et de coller —
        # pas besoin d'un sélecteur de bloc en plus (voir _on_clip_global).
        self._bring_pending = ""
        self._own_clip = False
        self._bring_revealer = Gtk.Revealer()
        self._bring_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_UP)
        self._bring_revealer.set_valign(Gtk.Align.END)
        bring_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        bring_box.add_css_class("osd")
        set_margins(bring_box, 8)
        self._bring_label = Gtk.Label(label="", xalign=0, wrap=True, hexpand=True,
                                       ellipsize=Pango.EllipsizeMode.END)
        btn_bring_yes = Gtk.Button(icon_name="emblem-ok-symbolic", css_classes=["suggested-action"],
                                    tooltip_text=t("widgets/embedded_browser.py:461:50"))
        btn_bring_no = Gtk.Button(icon_name="window-close-symbolic")
        btn_bring_no.set_tooltip_text(t("widgets/embedded_browser.py:tip_bring_no"))
        btn_bring_yes.connect("clicked", self._on_bring_confirm)
        btn_bring_no.connect("clicked", lambda *_: self._bring_revealer.set_reveal_child(False))
        for w in (self._bring_label, btn_bring_yes, btn_bring_no):
            bring_box.append(w)
        self._bring_revealer.set_child(bring_box)
        self._show_bar_overlay.add_overlay(self._bring_revealer)

        # Presse-papiers système (partagé par toute l'app) : écouté ici, au
        # niveau du navigateur lui-même, donc actif quel que soit l'onglet
        # affiché — pas seulement quand un DeeperTab est monté et visible.
        Gdk.Display.get_default().get_clipboard().connect("changed", self._on_clip_global)

        if _WEBKIT is not None:
            self._ucm = _WEBKIT.UserContentManager()  # partagé par tous les onglets
            self._ucm.add_script(_WEBKIT.UserScript.new(_EMAIL_JS, _WEBKIT.UserContentInjectedFrames.ALL_FRAMES,
                                                        _WEBKIT.UserScriptInjectionTime.END, None, None))
            self._ucm.add_script(_WEBKIT.UserScript.new(gnome_extensions.install_js(), _WEBKIT.UserContentInjectedFrames.TOP_FRAME,
                                                        _WEBKIT.UserScriptInjectionTime.END, ["https://extensions.gnome.org/*"], None))
            self._ucm.register_script_message_handler("gsemail", None)
            self._ucm.connect("script-message-received::gsemail", self._on_email_message)
            self._wire_test_tools(self._ucm, _WEBKIT)
            self._wire_console_bridge(self._ucm, _WEBKIT)  # WebKitGTK 6 : plus de signal « console-message »
            self._ucm.add_style_sheet(_WEBKIT.UserStyleSheet.new(_SCROLLBAR_CSS, _WEBKIT.UserContentInjectedFrames.ALL_FRAMES,
                                                                 _WEBKIT.UserStyleLevel.AUTHOR, None, None))
            self._view_slot.append(self._nb)
            self._update_tor_visual(False)  # session normale au départ ; Tor = bascule volontaire (bouton), jamais par défaut
            self._new_tab(url=None)  # vierge : l'ouverture du navigateur charge le serveur actif (shell._open_embedded_browser)

            def _navigate(*_):
                self._load_query(self._url_entry.get_text().strip())

            btn_back.connect("clicked", lambda *_: self._webview.go_back())
            btn_forward.connect("clicked", lambda *_: self._webview.go_forward())
            self._btn_reload.connect("clicked", self._on_reload_stop_clicked)
            btn_go.connect("clicked", _navigate)
            btn_new_tab.connect("clicked", self._new_tab)
            self._url_entry.connect("activate", _navigate)
            self._url_entry.connect("changed", self._on_url_changed)
            _fc = Gtk.EventControllerFocus()
            _fc.connect("leave", self._on_url_focus_leave)
            self._url_entry.add_controller(_fc)

            btn_add_bm.connect("clicked", self._on_add_bookmark)
            btn_zoom_in.connect("clicked", lambda *_: self._zoom_step(0.1))
            btn_zoom_out.connect("clicked", lambda *_: self._zoom_step(-0.1))
            btn_find.connect("clicked", lambda *_: self._toggle_find_bar())
            self._find_entry.connect("activate", lambda *_: self._find_next())
            self._find_entry.connect("changed", self._on_find_changed)
            btn_find_next.connect("clicked", lambda *_: self._find_next())
            btn_find_prev.connect("clicked", lambda *_: self._find_prev())
            btn_find_close.connect("clicked", lambda *_: self._toggle_find_bar(False))
        else:
            for w in (btn_back, btn_forward, self._btn_reload, btn_go,
                      btn_add_bm, self._btn_tor, btn_find, self._test_btn,
                      btn_zoom_in, btn_zoom_out, btn_new_tab, self._emails_btn):
                w.set_sensitive(False)
            self._url_entry.set_sensitive(False)
            lbl = Gtk.Label(
                label=t("widgets/embedded_browser.py:466:23"))
            lbl.set_vexpand(True); lbl.set_valign(Gtk.Align.CENTER)
            self._view_slot.append(lbl)

        btn_hide.connect("clicked", self._hide_navbar)
        btn_fs.connect("clicked", lambda *_a: self.set_page_fullscreen(True))
        self._btn_exit_fs.connect("clicked", lambda *_a: self.set_page_fullscreen(False))
        self._btn_show_bar.connect("clicked", self._show_navbar)

        # ── Raccourcis clavier (Ctrl+F, Échap, Ctrl+L, Ctrl+/-/0) ──────
        # Échap = quitter le plein écran : phase CAPTURE, sinon la WebView consomme la touche
        fs_key_ctrl = Gtk.EventControllerKey()
        fs_key_ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        fs_key_ctrl.connect("key-pressed", self._on_key_pressed_fs)
        self.add_controller(fs_key_ctrl)
        nav_ctrl = Gtk.EventControllerKey()  # navigation façon Firefox : CAPTURE, la WebView ne doit pas avaler ces touches
        nav_ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        nav_ctrl.connect("key-pressed", self._on_nav_keys)
        self.add_controller(nav_ctrl)
        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.connect("key-pressed", self._on_key_pressed)
        self.add_controller(key_ctrl)

    @property
    def _webview(self):
        pg = self._nb.get_nth_page(self._nb.get_current_page())  # onglet actif (onglet IA : sa WebView)
        return getattr(pg, "_wv", pg)

    def _only_current(self, fn):
        """Signal d'un onglet : ne pilote la barre que si c'est l'onglet actif."""
        return lambda wv, *a: fn(wv, *a) if wv is self._webview else None

    def _on_clip_global(self, clip):
        """Copie détectée n'importe où dans le navigateur. Un onglet IA (DeeperTab)
        déjà mappé gère sa propre demande « ramener » avec son contexte lié — on ne
        double pas ici. Sinon (onglet web normal, ou aucun contexte précis établi) :
        c'est le cas visé par la demande utilisateur, toujours actif."""
        pg = self._nb.get_nth_page(self._nb.get_current_page()) if self._nb.get_n_pages() else None
        if self._own_clip or hasattr(pg, "_wv"):  # onglet IA : déjà couvert par DeeperTab._on_clip
            return
        w = self.get_root()
        if w is None or not w.is_active() or self._main_stack_name() != "browser":
            return

        def _done(c, res):
            try:
                text = (c.read_text_finish(res) or "").strip()
            except Exception:
                text = ""
            if text:
                self._bring_pending = text
                self._bring_label.set_text(t("widgets/embedded_browser.py:560:44") + " ".join(text.split())[:80])
                self._bring_revealer.set_reveal_child(True)
        clip.read_text_async(None, _done)

    def _main_stack_name(self):
        app = _STACK_HOST.get("app")
        return app._main_stack.get_visible_child_name() if app is not None else "browser"

    def _on_bring_confirm(self, *_):
        """Pas de contexte précis (fichier/bloc) établi ici : on laisse choisir le
        fichier destination, puis on ouvre ce fichier dans l'éditeur de blocs — le
        texte copié reste sur le presse-papiers, il suffit de cliquer le bloc visé
        et de coller (Ctrl+V). Plus simple qu'un sélecteur de bloc automatique."""
        self._bring_revealer.set_reveal_child(False)
        app = _STACK_HOST.get("app")
        text, self._bring_pending = self._bring_pending, ""
        if app is None or not text:
            return
        start_dir = Gio.File.new_for_path(str(app.project_root)) if getattr(app, "project_root", None) else None
        dialog = Gtk.FileDialog(title=t("widgets/embedded_browser.py:579:39"))
        if start_dir is not None:
            dialog.set_initial_folder(start_dir)

        def _on_chosen(dlg, result):
            try:
                f = dlg.open_finish(result)
            except Exception:
                return
            path = f.get_path() if f else None
            if path:
                app._open_in_ide(Path(path))
        dialog.open(self.get_root(), None, _on_chosen)

    # ── Navigation ────────────────────────────────────────────────────

    def _load_query(self, text: str, new_tab: bool = False):
        if not text:
            return
        url = test_url(text, self._test_base())
        if not re.match(r"[a-z][a-z0-9+.-]*://", text, re.I):
            url = reprise_site(url)  # site nu TAPÉ sans schéma (« github.com ») : on y reprend là où on s'était arrêté ; une adresse complète (saisie, corrigée, cliquée dans le terminal) n'est JAMAIS remplacée par une page mémorisée
        self._url_user_edit = False
        local = _media_locale(url)
        if local:
            return self._open_media_tab(local)  # image/son/vidéo du disque : MediaViewer natif, nouvel onglet (la page en cours reste)
        if is_onion_url(url) and not self._btn_tor.get_active():
            self._btn_tor.set_active(True)  # .onion : Tor activé automatiquement (message clair si le démon est arrêté)
            if not self._btn_tor.get_active():
                return
        pg = self._nb.get_nth_page(self._nb.get_current_page())
        if new_tab or getattr(pg, "_gs_pdf", False) or getattr(pg, "_gs_media", False):
            self._new_tab(url=url)  # nouvel onglet demandé, ou onglet PDF/média : l'adresse s'ouvre dans un nouvel onglet web, le PDF reste lisible
            return
        if self._webview:
            self._error_revealer.set_reveal_child(False)
            self._webview.load_uri(url)

    def open_in_new_tab(self, url: str):
        """POINT UNIQUE d'ouverture d'un lien dans un NOUVEL onglet : target=_blank, window.open, Ctrl/clic milieu,
        « Ouvrir le lien dans une nouvelle fenêtre », lien du terminal, d'un onglet IA ou d'une autre vue (shell.open_url_in_browser)."""
        if not url or self._webview is None:
            return
        if self._page_fs:
            self.set_page_fullscreen(False)  # le nouvel onglet doit montrer sa barre d'adresse
        self._load_query(url, new_tab=True)

    def _on_wv_create(self, wv, navigation_action):
        """Signal « create » d'une page : un lien qui veut une nouvelle fenêtre s'ouvre dans un onglet (jamais perdu en silence)."""
        try:
            uri = navigation_action.get_request().get_uri()
        except Exception:
            uri = None
        if uri and uri != "about:blank":
            GLib.idle_add(lambda: self.open_in_new_tab(uri) or False)
        return None

    def _project_url(self):
        """URL du premier serveur WEB actif (Dev Server, Gunicorn, Uvicorn, serveur déjà lancé…), sinon None.
        Ignore .onion, Llama.cpp et Whisper.cpp : ce ne sont pas le site à tester."""
        for name, url in (self._get_active_urls() if self._get_active_urls else None) or []:
            if is_onion_url(url) or "Llama" in name or "Whisper" in name:
                continue
            return url
        return None

    def _test_base(self) -> str:
        """URL du serveur du projet en cours de test (premier serveur web actif détecté), sinon le dev server par défaut."""
        return (self._project_url() or _TEST_FALLBACK).rstrip("/")

    def _open_file_dialog(self, *_):
        """Ouvre un fichier du disque (page HTML, PDF, image…) dans le navigateur, via son URI file://."""
        dlg = Gtk.FileDialog(title=t("widgets/embedded_browser.py:open_file"))
        wd = (self._get_config() or {}).get("work_dir")
        if wd and Path(wd).is_dir():
            dlg.set_initial_folder(Gio.File.new_for_path(wd))
        def _done(d, res):
            try:
                f = d.open_finish(res)
            except GLib.Error:
                return  # annulé
            if f and f.get_path():
                self.navigate_to(Path(f.get_path()).as_uri())
        dlg.open(self.get_root(), None, _done)

    def navigate_to(self, url: str):
        """Appelé depuis l'extérieur pour charger une URL."""
        self._url_user_edit = False
        self._set_url_text(url)
        self._load_query(url)

    # ── WebView ───────────────────────────────────────────────────────

    def _create_webview(self, session=None):
        if session is None:
            session = _get_persistent_session()
        wv = None
        if session is not None:
            try:
                wv = _WEBKIT.WebView(network_session=session, user_content_manager=self._ucm)
            except Exception:
                wv = None
        if wv is None:
            wv = _WEBKIT.WebView(user_content_manager=self._ucm)
        wv.set_hexpand(True)
        wv.set_vexpand(True)
        apply_firefox_identity(wv, _WEBKIT, "navigateur")
        accepter_tls_local(wv)
        wv.connect("create", self._on_wv_create)
        wv.connect("notify::uri", self._only_current(self._sync_url_entry))
        try:
            wv.connect("notify::estimated-load-progress", self._only_current(self._on_progress_changed))
        except Exception:
            signaler_erreur()
        try:
            wv.connect("load-changed", self._only_current(self._on_load_changed))
        except Exception:
            signaler_erreur()
        try:
            wv.connect("load-failed", self._only_current(self._on_load_failed))
        except Exception:
            signaler_erreur()
        try:
            wv.connect("notify::title", self._on_title_changed)
        except Exception:
            signaler_erreur()
        try:
            wv.connect("notify::favicon", self._on_favicon_changed)
        except Exception:
            signaler_erreur()
        self._enable_media_permissions(wv)
        self._enable_devtools(wv)
        self._wire_downloads(wv, session)
        self._wire_geolocation(wv)
        return wv

    def _set_url_text(self, text):
        """Écriture PROGRAMMATIQUE de la barre d'adresse (n'est pas une saisie de l'utilisateur)."""
        self._url_programmatic = True
        try:
            self._url_entry.set_text(text or "")
        finally:
            self._url_programmatic = False

    def _on_url_changed(self, *_):
        if not getattr(self, "_url_programmatic", False):
            self._url_user_edit = True   # l'utilisateur tape / corrige : la page ne doit plus réécrire la barre

    def _on_url_focus_leave(self, *_):
        """Focus perdu sans valider : la correction est abandonnée, la barre redit l'adresse réelle de la page."""
        if getattr(self, "_url_user_edit", False):
            self._url_user_edit = False
            try:
                uri = self._webview.get_uri() if self._webview else None
            except Exception:
                uri = None
            if uri:
                self._set_url_text(uri)

    def _sync_url_entry(self, wv, *_):
        try:
            uri = wv.get_uri()
        except Exception:
            uri = None
        if uri and not getattr(self, "_url_user_edit", False):
            self._set_url_text(uri)
        self._update_security_icon(uri)
        GLib.idle_add(self._sync_nav_buttons_idle)  # SPA (pushState) : l'URI change sans load-changed ; différé, hors du rappel WebKit

    def _update_security_icon(self, uri):
        if not uri:
            self._security_icon.set_visible(False)
            return
        self._security_icon.set_visible(True)
        if uri.startswith("https://"):
            self._security_icon.set_from_icon_name("channel-secure-symbolic")
            self._security_icon.set_tooltip_text(t("widgets/embedded_browser.py:574:50"))
        elif uri.startswith("http://"):
            self._security_icon.set_from_icon_name("channel-insecure-symbolic")
            self._security_icon.set_tooltip_text(t("widgets/embedded_browser.py:577:50"))
        else:
            self._security_icon.set_visible(False)

    def _on_favicon_changed(self, wv, *_):
        """Icône de l'onglet = favicon du site ; sans favicon, retour à l'icône contextuelle.
        La lecture se fait HORS de l'émission du signal (idle) : on ne rappelle pas WebKit depuis son propre rappel de navigation."""
        GLib.idle_add(self._maj_favicon, wv)

    def _maj_favicon(self, wv):
        try:
            img = getattr(wv, "_gs_icon", None)
            if img is None:
                return False
            tex = wv.get_favicon()
            if tex is not None:
                img.set_from_paintable(tex)
            else:
                img.set_from_icon_name("web-browser-symbolic")
        except Exception:
            signaler_erreur()
        return False

    def _on_title_changed(self, wv, *_):
        try:
            title = wv.get_title()
            uri = wv.get_uri()
        except Exception:
            title = uri = None
        if title and getattr(wv, "_gs_label", None):
            wv._gs_label.set_text(title)
        if title:
            self._url_entry.set_tooltip_text(tf("widgets/embedded_browser.py:602:47", title, uri or ''))
        if uri:
            cfg = self._get_config()
            add_browser_history_entry(cfg, title or uri, uri)
            GLib.idle_add(self._refresh_history_menu)

    def _on_progress_changed(self, wv, *_):
        try:
            frac = wv.get_estimated_load_progress()
        except Exception:
            return
        self._progress.set_fraction(frac)

    def _sync_nav_buttons_idle(self):
        self._sync_nav_buttons()
        return False

    def _sync_nav_buttons(self, *_):
        """Précédent / Suivant actifs seulement s'il existe une page avant / après dans l'historique de l'onglet affiché."""
        try:
            wv = self._webview
            self._btn_back.set_sensitive(bool(wv.can_go_back()))
            self._btn_forward.set_sensitive(bool(wv.can_go_forward()))
        except Exception:
            self._btn_back.set_sensitive(False)
            self._btn_forward.set_sensitive(False)

    def _on_load_changed(self, wv, load_event):
        self._sync_nav_buttons()
        try:
            started = load_event == _WEBKIT.LoadEvent.STARTED
            finished = load_event == _WEBKIT.LoadEvent.FINISHED
        except Exception:
            started = finished = False
        if started:
            self._is_loading = True
            self._progress.set_fraction(0.02)
            self._progress.set_visible(not self._page_fs)
            self._btn_reload.set_icon_name("process-stop-symbolic")
            self._btn_reload.set_tooltip_text(t("widgets/embedded_browser.py:625:47"))
            self._error_revealer.set_reveal_child(False)
            self._page_errors.clear()  # erreurs comptées page par page
            self._update_err_badge()
        elif finished:
            self._is_loading = False
            self._progress.set_fraction(1.0)
            GLib.timeout_add(250, self._hide_progress_bar)
            self._btn_reload.set_icon_name("view-refresh-symbolic")
            self._btn_reload.set_tooltip_text(t("widgets/embedded_browser.py:632:47"))

    def _hide_progress_bar(self):
        if not self._is_loading:
            self._progress.set_visible(False)
            self._progress.set_fraction(0.0)
        return False

    def _on_load_failed(self, wv, load_event, failing_uri, error):
        if getattr(error, "code", None) == 102 and "policy" in str(getattr(error, "domain", "")).lower():
            # « Frame load interrupted » (WebKitPolicyError 102) : la page est devenue un téléchargement, ce n'est pas une erreur
            self._is_loading = False
            self._progress.set_visible(False)
            self._btn_reload.set_icon_name("view-refresh-symbolic")
            self._error_revealer.set_reveal_child(False)
            return True
        if is_onion_url(failing_uri or "") and not self._btn_tor.get_active():
            self._btn_tor.set_active(True)  # lien .onion suivi depuis un onglet hors Tor : bascule sur Tor puis recharge
            if self._btn_tor.get_active():
                GLib.idle_add(self.navigate_to, failing_uri)
                return True
        self._is_loading = False
        self._progress.set_visible(False)
        self._btn_reload.set_icon_name("view-refresh-symbolic")
        self._btn_reload.set_tooltip_text(t("widgets/embedded_browser.py:644:43"))
        try:
            msg = error.message if hasattr(error, "message") else str(error)
        except Exception:
            msg = t("widgets/embedded_browser.py:r:839:18")
        tor_down = self._btn_tor.get_active() and not system_tor_socks_available(timeout=0.5)
        self._error_label.set_text(t("widgets/embedded_browser.py:tor:off") if tor_down  # Tor arrêté en cours de route
                                   else tf("widgets/embedded_browser.py:650:37", failing_uri, msg))
        self._error_revealer.set_reveal_child(True)
        return True  # empêche WebKit d'afficher sa propre page d'erreur

    def _on_reload_stop_clicked(self, *_):
        if not self._webview:
            return
        if self._is_loading:
            try:
                self._webview.stop_loading()
            except Exception:
                signaler_erreur()
        else:
            self._webview.reload()

    def _enable_devtools(self, wv):
        """Active l'inspecteur WebKit (clic droit → Inspecter l'élément) —
        sans navigateur externe disponible (tout tourne en GTK), c'est le
        seul moyen d'ouvrir une vraie console JS sur les pages chargées."""
        try:
            s = wv.get_settings()
            for p in ("enable-developer-extras", "enable-write-console-messages-to-stdout"):
                try:
                    s.set_property(p, True)
                except Exception:
                    signaler_erreur()
        except Exception:
            signaler_erreur()

    _CONSOLE_JS = """(function(){if(window.__gsConsole)return;window.__gsConsole=1;
var h=window.webkit&&window.webkit.messageHandlers&&window.webkit.messageHandlers.gsconsole;if(!h)return;
function f(a){try{if(a instanceof Error)return a.stack||a.message;if(typeof a==='object')return JSON.stringify(a);return String(a)}catch(e){return String(a)}}
['log','info','warn','error','debug'].forEach(function(n){var o=console[n];
console[n]=function(){try{h.postMessage(JSON.stringify({l:n,t:Array.prototype.map.call(arguments,f).join(' '),u:location.href}))}catch(e){}
return o.apply(console,arguments)}});
window.addEventListener('error',function(e){try{h.postMessage(JSON.stringify({l:'error',t:e.message,u:(e.filename||'')+':'+(e.lineno||0)}))}catch(x){}});
})();"""

    def _wire_console_bridge(self, ucm, webkit):
        """Remplace l'ancien signal WebView « console-message » (supprimé de WebKitGTK 6 : TypeError « unknown signal name »)
        par un script injecté qui relaie console.* et window.onerror vers Python via le gestionnaire « gsconsole »."""
        try:
            ucm.add_script(webkit.UserScript.new(self._CONSOLE_JS, webkit.UserContentInjectedFrames.ALL_FRAMES,
                                                 webkit.UserScriptInjectionTime.START, None, None))
            ucm.register_script_message_handler("gsconsole", None)
            ucm.connect("script-message-received::gsconsole", self._on_console_message)
        except Exception:
            signaler_erreur()

    def _on_console_message(self, _ucm, value):
        """Relaie chaque console.log/warn/error JS vers global_log (donc visible dans le Terminal Log ET dans la
        Console applicative, widgets/console_log_dialog.py) — pas besoin d'ouvrir l'inspecteur."""
        try:
            d = json.loads(value.to_string())
            nom_niveau = d.get("l", "log")
            texte = str(d.get("t", ""))[:2000]
            source = d.get("u", "")
        except Exception:
            return
        icone = "❌" if nom_niveau == "error" else ("⚠️" if nom_niveau == "warn" else "🛈")
        global_log(tf("widgets/embedded_browser.py:log:974:19", icone, source, 0, texte))

    def _enable_media_permissions(self, wv):
        from .embedded_browser_permissions import enable_all_web_apis
        enable_all_web_apis(wv)  # tous les réglages enable-* connus de cette version de WebKitGTK
        try:
            wv.connect("permission-request", self._on_permission_request)  # par site et par API (embedded_browser_permissions)
        except Exception:
            signaler_erreur()
        from .embedded_browser_permissions import connect_web_notifications
        connect_web_notifications(wv)  # new Notification() des pages -> notifications du système
        for _sig, _on in (("enter-fullscreen", True), ("leave-fullscreen", False)):
            try:   # plein écran demandé PAR LA PAGE (element.requestFullscreen) : même masquage que le bouton, jamais la fenêtre en fullscreen()
                wv.connect(_sig, lambda _w, on=_on: self.set_page_fullscreen(on) or True)
            except Exception:
                signaler_erreur()

    def _on_profil_change(self, _slug):
        """Profil de connexion changé (ici ou dans Deeper) : chaque onglet est recréé dans la session du nouveau profil (URL, ordre et onglet actif gardés).
        En mode Tor on ne touche à rien : le nouveau profil sert dès le retour en session normale (_swap_tor(False) relit le profil actif)."""
        if getattr(self, "_nb", None) is not None and not self._btn_tor.get_active():
            self._swap_webview(_get_persistent_session())

    def _swap_webview(self, session=None):
        """Recrée chaque onglet dans la session donnée (bascule Tor) : URL, ordre, onglet actif gardés."""
        cur = self._nb.get_current_page()
        for old in [p for p in map(self._nb.get_nth_page, range(self._nb.get_n_pages())) if hasattr(p, "get_uri")]:
            self._new_tab(url=old.get_uri(), session=session)
            self._nb.remove_page(self._nb.page_num(old))
        self._nb.set_current_page(cur)

    # ── Onglets ───────────────────────────────────────────────────────

    def _new_tab(self, *_, url=_HOME_URL, session=None, page=None):
        """Nouvel onglet dans la même NetworkSession que les autres (cookies partagés) ; `page` = onglet IA déjà construit."""
        wv = page or self._create_webview(session or (_get_tor_session() if self._btn_tor.get_active() else None))
        head = tab_label_box(getattr(page, "_gs_icon_name", "applications-science-symbolic") if page else "web-browser-symbolic", getattr(page, "title", t("widgets/embedded_browser.py:g:900:153")))  # icône = favicon du site dès qu'il est connu
        wv._gs_icon, wv._gs_label = head.get_first_child(), head.get_last_child()
        wv._gs_icon.set_pixel_size(16)
        wv._gs_label.set_max_width_chars(18)
        wv._gs_label.set_ellipsize(Pango.EllipsizeMode.END)
        btn_x = Gtk.Button(icon_name="window-close-symbolic", css_classes=["flat"])
        btn_x.set_tooltip_text(t("widgets/embedded_browser.py:tip_tab_close"))
        btn_x.connect("clicked", lambda *_: self._close_tab(wv))
        head.append(btn_x)
        self._apply_device(wv)  # largeur d'écran choisie dans les outils de test
        self._nb.set_current_page(self._nb.append_page(wv, head))
        if url is _HOME_URL:
            perso = self.home_url_perso() if page is None else ""   # page choisie par l'utilisateur (bouton « maison » du menu) : prioritaire
            url = perso or (self._test_base() if page is None and self._project_url() else (page is None and derniere_page("navigateur")) or _gci_home_url())  # sinon serveur du projet, sinon DERNIÈRE PAGE VUE, sinon accueil GCI
        if url:
            wv.load_uri(url)

    def ai_tab(self, key):
        """L'onglet IA (DeeperTab) du sujet `key`, s'il existe."""
        return next((p for p in map(self._nb.get_nth_page, range(self._nb.get_n_pages())) if getattr(p, "_key", None) == key), None)

    def show_ai_tab(self, tab):
        """Héberge l'onglet IA (barre de contexte en tête, un onglet par sujet) puis le sélectionne : page en plein écran."""
        if self._nb.page_num(tab) < 0:
            tab.prepend(tab._bar)
            self._new_tab(url=None, page=tab)
        self._nb.set_current_page(self._nb.page_num(tab))
        self.set_page_fullscreen(True)

    def _close_tab(self, wv):
        if self._nb.get_n_pages() > 1 and self._nb.page_num(wv) >= 0:
            self._nb.remove_page(self._nb.page_num(wv))
            if hasattr(wv, "_key"):
                wv.close()  # onglet IA (DeeperTab)
            elif getattr(wv, "_gs_media", False):
                wv.close()  # onglet MediaViewer : son coupé, clip FFmpeg et flux audio libérés
            self._nb.set_show_tabs(self._nb.get_n_pages() > 1)

    # ── Raccourcis appelés par l'interface principale quand le navigateur est le contexte actif (app/shell.py) ──
    def raccourci_fermer_onglet(self) -> bool:
        """Ctrl+W : ferme l'onglet du navigateur affiché (jamais le dernier, jamais un fichier de l'éditeur)."""
        pg = self._nb.get_nth_page(self._nb.get_current_page())
        if pg is not None:
            self._close_tab(pg)
        return True

    def raccourci_onglet(self, direction: int) -> bool:
        """Ctrl+Tab / Ctrl+Maj+Tab : onglet suivant (+1) / précédent (-1) du navigateur."""
        n = self._nb.get_n_pages()
        if n > 1:
            self._nb.set_current_page((self._nb.get_current_page() + direction) % n)
        return True

    def raccourci_recharger(self) -> bool:
        """F5 : recharge la page du navigateur (et non le lancement du fichier de l'éditeur)."""
        self._on_reload_stop_clicked()
        return True

    def _on_tab_switched(self, *_):
        """Resynchronise la barre (URL, sécurité, chargement, zoom) sur l'onglet actif."""
        wv = self._webview
        if wv is None:
            return
        self._nb.set_show_tabs(self._nb.get_n_pages() > 1)
        pg = self._nb.get_nth_page(self._nb.get_current_page())
        # Un onglet média qu'on quitte continue de jouer en arrière-plan (ordinateur, pas téléphone) : seule la pause ou la fermeture l'arrête.
        uri = getattr(pg, "_gs_uri", None) or wv.get_uri()  # onglet PDF : adresse du fichier local
        self._url_user_edit = False
        self._set_url_text(uri or "")
        self._update_security_icon(uri)
        self._is_loading = wv.is_loading()
        self._zoom_label.set_text(f"{int(wv.get_zoom_level() * 100)} %")
        self._sync_nav_buttons()

    # ── Tor ───────────────────────────────────────────────────────────



    # ── Zoom ──────────────────────────────────────────────────────────

    def _zoom_step(self, delta):
        if not self._webview:
            return
        try:
            level = self._webview.get_zoom_level()
        except Exception:
            level = 1.0
        level = max(0.3, min(3.0, round(level + delta, 2)))
        try:
            self._webview.set_zoom_level(level)
        except Exception:
            signaler_erreur()
        self._zoom_label.set_text(f"{int(level * 100)} %")

    def _zoom_reset(self):
        if not self._webview:
            return
        try:
            self._webview.set_zoom_level(1.0)
        except Exception:
            signaler_erreur()
        self._zoom_label.set_text("100 %")

    # ── Recherche dans la page ──────────────────────────────────────────

    def _toggle_find_bar(self, show=None):
        visible = self._find_revealer.get_reveal_child()
        new_state = (not visible) if show is None else show
        self._find_revealer.set_reveal_child(new_state)
        if new_state:
            self._find_entry.grab_focus()
        else:
            self._find_count_label.set_text("")
            if self._webview:
                try:
                    self._webview.get_find_controller().search_finish()
                except Exception:
                    signaler_erreur()

    def _find_controller(self):
        if not self._webview:
            return None
        try:
            return self._webview.get_find_controller()
        except Exception:
            return None

    def _on_find_changed(self, *_):
        self._find_next(new_search=True)

    def _find_next(self, new_search=False):
        fc = self._find_controller()
        text = self._find_entry.get_text()
        if not fc or not text:
            self._find_count_label.set_text("")
            return
        try:
            options = _WEBKIT.FindOptions.CASE_INSENSITIVE | _WEBKIT.FindOptions.WRAP_AROUND
            fc.search(text, options, 1000)
        except Exception:
            signaler_erreur()

    def _find_prev(self):
        fc = self._find_controller()
        text = self._find_entry.get_text()
        if not fc or not text:
            return
        try:
            options = (_WEBKIT.FindOptions.CASE_INSENSITIVE | _WEBKIT.FindOptions.WRAP_AROUND
                       | _WEBKIT.FindOptions.BACKWARDS)
            fc.search(text, options, 1000)
        except Exception:
            signaler_erreur()

    # ── Raccourcis clavier ───────────────────────────────────────────────

    def _on_key_pressed(self, _ctrl, keyval, _keycode, state):
        ctrl = bool(state & Gdk.ModifierType.CONTROL_MASK)
        name = Gdk.keyval_name(keyval) or ""
        if ctrl and name.lower() == "f":
            self._toggle_find_bar(True)
            return True
        if name == "Escape" and self._find_revealer.get_reveal_child():
            self._toggle_find_bar(False)
            return True
        if ctrl and name.lower() == "l":
            self._url_entry.grab_focus()
            self._url_entry.select_region(0, -1)
            return True
        if ctrl and name in ("plus", "equal", "KP_Add"):
            self._zoom_step(0.1)
            return True
        if ctrl and name in ("minus", "KP_Subtract"):
            self._zoom_step(-0.1)
            return True
        if ctrl and name in ("0", "KP_0"):
            self._zoom_reset()
            return True
        if ctrl and name.lower() in ("t", "w") and self._webview:
            self._new_tab() if name.lower() == "t" else self._close_tab(self._nb.get_nth_page(self._nb.get_current_page()))
            return True
        if ctrl and name.lower() == "r":
            self._on_reload_stop_clicked()
            return True
        return False

    def _on_nav_keys(self, _ctrl, keyval, _keycode, state):
        """Raccourcis de navigation comme Firefox : Alt+←/→ (page précédente/suivante), F5 / Ctrl+F5 / Ctrl+Maj+R
        (recharger, sans cache), Échap (arrêter le chargement), F6 / Alt+D (barre d'adresse), Ctrl+Tab / Ctrl+Maj+Tab /
        Ctrl+PgUp / Ctrl+PgDn (onglet suivant/précédent), Ctrl+1…8 / Ctrl+9 (onglet n / dernier), F3 / Maj+F3 / Ctrl+G
        (occurrence suivante/précédente de la recherche). Ctrl+F, L, T, W, R, +, -, 0 restent dans _on_key_pressed."""
        mods = state & Gtk.accelerator_get_default_mod_mask()
        alt, ctrl = mods == Gdk.ModifierType.ALT_MASK, bool(mods & Gdk.ModifierType.CONTROL_MASK)
        shift = bool(mods & Gdk.ModifierType.SHIFT_MASK)
        name, wv = Gdk.keyval_name(keyval) or "", self._webview
        n, cur = self._nb.get_n_pages(), self._nb.get_current_page()
        if wv is None:
            return False
        try:
            if alt and name in ("Left", "KP_Left"):
                wv.go_back()
            elif alt and name in ("Right", "KP_Right"):
                wv.go_forward()
            elif name == "F5" and mods in (0, Gdk.ModifierType.CONTROL_MASK):
                wv.reload_bypass_cache() if ctrl else self._on_reload_stop_clicked()
            elif ctrl and shift and name.lower() == "r":
                wv.reload_bypass_cache()
            elif name == "Escape" and mods == 0 and self._is_loading and not self._find_revealer.get_reveal_child():
                wv.stop_loading()
            elif name == "F6" or (alt and name.lower() == "d"):
                self._url_entry.grab_focus()
                self._url_entry.select_region(0, -1)
            elif ctrl and name in ("Tab", "ISO_Left_Tab", "Page_Up", "Page_Down"):
                back = name in ("ISO_Left_Tab", "Page_Up") or (name == "Tab" and shift)
                self._nb.set_current_page((cur + (-1 if back else 1)) % n)
            elif ctrl and not shift and len(name) == 1 and name in "123456789":
                self._nb.set_current_page(n - 1 if name == "9" else min(int(name) - 1, n - 1))
            elif name == "F3" or (ctrl and name.lower() == "g"):
                fc = wv.get_find_controller()
                fc.search_previous() if shift else fc.search_next()
            else:
                return False
        except Exception as e:
            global_log(tf("widgets/embedded_browser.py:log:1222:23", name, type(e).__name__, e))
            return False
        return True

    # ── Favoris ───────────────────────────────────────────────────────

    def _build_bookmarks_menu(self):
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True, hexpand=True)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        set_margins(box, 6)
        scroll.set_child(box)
        self._bookmarks_btn.panneau.definir_contenu(scroll)
        self._bm_box = box
        self._bookmarks_btn.panneau.a_louverture(lambda: self._refresh_bookmarks_menu())  # serveurs actifs et favoris relus à chaque ouverture

    def _refresh_bookmarks_menu(self):
        box = self._bm_box
        # Vider
        child = box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            box.remove(child)
            child = nxt

        # Serveurs actifs
        active_urls = self._get_active_urls() if self._get_active_urls else []
        if active_urls:
            lbl = Gtk.Label(label=t("widgets/embedded_browser.py:873:35"), xalign=0)
            lbl.add_css_class("dim-label")
            box.append(lbl)
            for name, url in active_urls:
                self._bm_row(box, name, url, bookmark_id=None)
            box.append(Gtk.Separator())

        # Favoris DB
        cfg = self._get_config()
        bookmarks = get_browser_bookmarks(cfg)
        if bookmarks:
            lbl2 = Gtk.Label(label=t("widgets/embedded_browser.py:884:36"), xalign=0)
            lbl2.add_css_class("dim-label")
            box.append(lbl2)
            for bm in bookmarks:
                self._bm_row(box, bm["title"], bm["url"], bookmark_id=bm["id"])

        if not active_urls and not bookmarks:
            box.append(Gtk.Label(label=t("widgets/embedded_browser.py:891:40"), xalign=0, css_classes=["dim-label"]))

    def _bm_row(self, box, title, url, bookmark_id):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        btn = self._menu_entry_button(title, url)
        btn.connect("clicked", lambda *_: (
            self.navigate_to(url),
            self._bookmarks_btn.fermer()
        ))
        row.append(btn)
        if bookmark_id is not None:
            btn_del = Gtk.Button(icon_name="user-trash-symbolic")
            btn_del.add_css_class("flat")
            btn_del.set_tooltip_text(t("widgets/embedded_browser.py:907:38"))
            btn_del.connect("clicked", lambda *_, bid=bookmark_id: self._delete_bookmark(bid))
            row.append(btn_del)
        box.append(row)

    def _bm_toast(self, key, *args):
        app = _STACK_HOST.get("app")
        if app is not None:
            app._show_toast(tf(key, *args) if args else t(key))

    def _on_add_bookmark(self, *_):
        """Favori = page réellement affichée dans l'onglet actif (URL et titre de la WebView), pas le texte saisi dans la barre."""
        wv = self._webview
        url = ((wv.get_uri() if hasattr(wv, "get_uri") else "") or self._url_entry.get_text()).strip()
        if "://" not in url:
            return self._bm_toast(t("widgets/embedded_browser.py:r:1194:34"))
        title = " ".join(((wv.get_title() if hasattr(wv, "get_title") else "") or "").split()) or url.split("://")[-1].split("/")[0]
        if save_browser_bookmark(self._get_config(), title, url):
            self._bm_toast("widgets/embedded_browser.py:bm:ajoute", title)
        else:
            self._bm_toast("widgets/embedded_browser.py:bm:echec")
        self._refresh_bookmarks_menu()

    def _delete_bookmark(self, bid):
        cfg = self._get_config()
        if not delete_browser_bookmark(cfg, bid):
            self._bm_toast("widgets/embedded_browser.py:bm:echec")
        self._refresh_bookmarks_menu()

    @staticmethod
    def _menu_entry_button(text, tooltip, max_chars=44):
        """Bouton plat à libellé borné pour les popovers favoris/historique : une seule ligne,
        coupée par « … » au milieu (titre ou URL très long), largeur plafonnée. Avant : le libellé
        du Gtk.Button n'était ni ellipsé ni borné, donc le popover s'étirait à la largeur du
        titre le plus long et l'affichage débordait."""
        txt = " ".join(str(text or "").split()) or "—"
        lbl = Gtk.Label(label=txt, xalign=0)
        lbl.set_single_line_mode(True)
        lbl.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        lbl.set_max_width_chars(max_chars)
        lbl.set_width_chars(20)
        btn = Gtk.Button()
        btn.set_child(lbl)
        btn.add_css_class("flat")
        btn.set_hexpand(True)
        btn.set_tooltip_text(tooltip)
        return btn

    def _open_deeper_here(self, btn):
        """Bouton Deeper de la barre : ouvre (ou ramène) l'onglet IA unique de la session, contexte vide."""
        from .deeper import open_deeper
        try:
            open_deeper(btn.get_root())
        except Exception as exc:
            global_log(tf("widgets/embedded_browser.py:log:1342:23", type(exc).__name__, exc))

    def _open_deeper_mail_here(self, btn):
        """Bouton Deeper Mail de la barre : ouvre (ou ramène) la fenêtre de la boîte mail (choix dans son menu, session gardée)."""
        from .deeper import open_deeper_mail
        try:
            open_deeper_mail(btn.get_root())
        except Exception as exc:
            global_log(tf("widgets/embedded_browser.py:log:deeper_mail", type(exc).__name__, exc))

    # ── Historique ────────────────────────────────────────────────────

    def _build_history_menu(self):
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.AUTOMATIC, vexpand=True, hexpand=True)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        set_margins(box, 6)
        scroll.set_child(box)
        self._history_btn.panneau.definir_contenu(scroll)
        self._history_btn.panneau.a_louverture(lambda: GLib.idle_add(self._refresh_history_menu))   # relu à chaque ouverture
        self._hist_box = box
        GLib.idle_add(self._refresh_history_menu)

    def _refresh_history_menu(self):
        box = self._hist_box
        child = box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            box.remove(child)
            child = nxt

        cfg = self._get_config()
        entries = get_browser_history(cfg, limit=30)
        if not entries:
            box.append(Gtk.Label(label=t("widgets/embedded_browser.py:952:40"), xalign=0, css_classes=["dim-label"]))
            return

        for entry in entries:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            btn = self._menu_entry_button(entry["title"] or entry["url"], entry["url"], 1000)
            url = entry["url"]
            btn.connect("clicked", lambda *_, u=url: (
                self.navigate_to(u),
                self._history_btn.fermer()
            ))
            row.append(btn)
            box.append(row)

        box.append(Gtk.Separator())
        btn_clear = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=t("widgets/embedded_browser.py:970:78"))
        btn_clear.add_css_class("flat")
        btn_clear.set_halign(Gtk.Align.END)
        btn_clear.connect("clicked", self._on_clear_history)
        box.append(btn_clear)
        return False

    def _on_clear_history(self, *_):
        cfg = self._get_config()
        clear_browser_history(cfg)
        self._refresh_history_menu()

    # ── Téléchargements ──────────────────────────────────────────────────

    # ── Comptes e-mail ────────────────────────────────────────────────

    def _on_email_message(self, _ucm, value):
        """E-mail d'un formulaire soumis → mémorisé pour ce site (config), le plus récent en tête."""
        try:
            d = json.loads(value.to_string())
            cfg = self._get_config()
            lst = cfg.setdefault("browser_emails", {}).setdefault(d["d"], [])
            lst[:] = [d["e"]] + [x for x in lst if x != d["e"]]
            save_config(cfg)
        except Exception as e:
            global_log(tf("widgets/embedded_browser.py:log:1413:23", e))

    def _refresh_emails_menu(self):
        """Carnet de comptes : bouton « + » (ajouter un identifiant à réutiliser), puis les identifiants
        du carnet (identifiant + mot de passe chiffré, sans créer de compte ni se connecter), puis les
        e-mails mémorisés automatiquement. Ceux du site affiché d'abord (★)."""
        box = self._em_box
        while (c := box.get_first_child()):
            box.remove(c)
        cfg = self._get_config()
        dom = urllib.parse.urlparse(self._webview.get_uri() or "").hostname or ""

        btn_add = Gtk.Button(icon_name="list-add-symbolic", css_classes=["flat"], halign=Gtk.Align.START,
                             tooltip_text=t("widgets/embedded_browser.py:g:1293:42"))
        btn_add.connect("clicked", lambda *_: self._show_credential_form(dom))
        box.append(btn_add)

        # Carnet : {site, user, pwd (chiffré), note}
        book = cfg.get("browser_credentials", [])
        rows = sorted(enumerate(book), key=lambda it: it[1].get("site") != dom)
        for idx, it in rows:
            row = Gtk.Box(spacing=4)
            label = it.get("user", "")
            btn = Gtk.Button(label=label, tooltip_text="%s%s" % (it.get("site", ""), (" — " + it["note"]) if it.get("note") else ""),
                             css_classes=["flat"], hexpand=True)
            btn.get_child().set_xalign(0)
            if it.get("site") == dom:
                btn.add_css_class("suggested-action")
            # Copier/coller simple : aucune saisie automatique dans la page.
            btn.set_tooltip_text((btn.get_tooltip_text() or "") + t("widgets/embedded_browser.py:g:1309:66"))
            btn.connect("clicked", lambda *_, v=label: self._copy_to_clipboard(v))
            row.append(btn)
            if it.get("pwd"):
                b_copy = Gtk.Button(icon_name="dialog-password-symbolic", css_classes=["flat"],
                                    tooltip_text=t("widgets/embedded_browser.py:g:1314:49"))
                b_copy.connect("clicked", lambda *_, n=idx: self._copy_credential_password(n))
                row.append(b_copy)
            b_del = Gtk.Button(icon_name="user-trash-symbolic", css_classes=["flat"], tooltip_text=t("widgets/embedded_browser.py:g:1317:99"))
            b_del.connect("clicked", lambda *_, n=idx: self._delete_credential(n))
            row.append(b_del)
            box.append(row)

        # E-mails mémorisés automatiquement à la soumission d'un formulaire (comportement d'origine)
        accounts = cfg.get("browser_emails", {})
        erows = [(d, e) for d in sorted(accounts, key=lambda k: k != dom) for e in accounts[d]]
        if not erows and not book:
            box.append(Gtk.Label(label=t("widgets/embedded_browser.py:1160:36"), xalign=0, css_classes=["dim-label"]))
            return
        for d, e in erows:
            row = Gtk.Box(spacing=4)
            btn = Gtk.Button(label=e, tooltip_text=d, css_classes=["flat"], hexpand=True)
            if d == dom:
                btn.add_css_class("suggested-action")
            btn.connect("clicked", lambda *_, v=e: (self._webview.evaluate_javascript(
                _FILL_JS % json.dumps(v), -1, None, None, None, None), self._emails_btn.fermer()))
            btn_del = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=t("widgets/embedded_browser.py:1148:80"), css_classes=["flat"])
            btn_del.connect("clicked", lambda *_, d=d, e=e: self._delete_email(d, e))
            for w in (btn, btn_del):
                row.append(w)
            box.append(row)

    def _show_credential_form(self, dom=""):
        """Formulaire d'ajout dans le popover : site, identifiant, mot de passe (facultatif), note."""
        box = self._em_box
        while (c := box.get_first_child()):
            box.remove(c)
        e_site = Gtk.Entry(placeholder_text=t("widgets/embedded_browser.py:g:1346:44"), text=dom)
        e_user = Gtk.Entry(placeholder_text=t("widgets/embedded_browser.py:g:1347:44"))
        e_pwd = Gtk.PasswordEntry(placeholder_text=t("widgets/embedded_browser.py:g:1348:51"), show_peek_icon=True)
        e_note = Gtk.Entry(placeholder_text=t("widgets/embedded_browser.py:g:1349:44"))
        for w in (e_site, e_user, e_pwd, e_note):
            box.append(w)
        actions = Gtk.Box(spacing=4, halign=Gtk.Align.END)
        b_cancel = Gtk.Button(icon_name="window-close-symbolic", css_classes=["flat"], tooltip_text=t("widgets/embedded_browser.py:g:1353:100"))
        b_cancel.connect("clicked", lambda *_: self._refresh_emails_menu())
        b_ok = Gtk.Button(icon_name="emblem-ok-symbolic", css_classes=["suggested-action"], tooltip_text=t("widgets/embedded_browser.py:g:1355:105"))

        def _save(*_):
            user = e_user.get_text().strip()
            if not user:
                e_user.add_css_class("error")
                return
            cfg = self._get_config()
            book = cfg.setdefault("browser_credentials", [])
            site = e_site.get_text().strip().lower()
            pwd = e_pwd.get_text()
            book[:] = [x for x in book if not (x.get("site") == site and x.get("user") == user)]
            book.insert(0, {"site": site, "user": user,
                            "pwd": encrypt_browser_secret(cfg, pwd) if pwd else "",
                            "note": e_note.get_text().strip()})
            save_config(cfg)
            self._refresh_emails_menu()
        b_ok.connect("clicked", _save)
        e_note.connect("activate", _save)
        actions.append(b_cancel)
        actions.append(b_ok)
        box.append(actions)
        e_user.grab_focus()

    def _credential_password(self, idx):
        cfg = self._get_config()
        try:
            return decrypt_browser_secret(cfg, cfg.get("browser_credentials", [])[idx].get("pwd", ""))
        except Exception:
            return ""

    def _copy_to_clipboard(self, text):
        if text:
            Gdk.Display.get_default().get_clipboard().set(text)
        self._emails_btn.fermer()

    def _copy_credential_password(self, idx):
        self._copy_to_clipboard(self._credential_password(idx))

    def _delete_credential(self, idx):
        cfg = self._get_config()
        try:
            cfg.get("browser_credentials", []).pop(idx)
            save_config(cfg)
        except Exception as e:
            global_log(tf("widgets/embedded_browser.py:log:1533:23", e))
        self._refresh_emails_menu()

    def _delete_email(self, d, e):
        cfg = self._get_config()
        cfg["browser_emails"][d].remove(e)
        save_config(cfg)
        self._refresh_emails_menu()

    # ── Barre rétractable ─────────────────────────────────────────────

    def _hide_navbar(self, *_):
        self._navbar.set_visible(False)
        self._progress.set_visible(False)
        self._navbar_separator.set_visible(False)
        self._find_revealer.set_reveal_child(False)
        self._btn_show_bar.set_visible(True)

    def _show_navbar(self, *_):
        self._navbar.set_visible(True)
        self._navbar_separator.set_visible(True)
        self._btn_show_bar.set_visible(False)

    # ── Plein écran de la page ────────────────────────────────────────

    def set_page_fullscreen(self, on: bool):
        """La WebView prend 100 % de la place : barre, progression et recherche masquées (via
        on_fullscreen, l'app masque aussi en-tête / bandeau / barre de statut). La fenêtre n'est
        jamais mise en fullscreen()."""
        on = bool(on)
        if on == self._page_fs:
            return
        self._page_fs = on
        self._guide_fullscreen(on)
        if on:
            self._tools_btn.popdown()
        if on:
            self._navbar_was_visible = self._navbar.get_visible()
            self._navbar.set_visible(False)
            self._progress.set_visible(False)
            self._navbar_separator.set_visible(False)
            self._find_revealer.set_reveal_child(False)
            self._btn_show_bar.set_visible(False)
            self._btn_exit_fs.set_visible(True)
        else:
            self._btn_exit_fs.set_visible(False)
            if self._navbar_was_visible:
                self._show_navbar()
            else:
                self._btn_show_bar.set_visible(True)   # la barre était déjà masquée avant le plein écran
        if self._on_fullscreen:
            self._on_fullscreen(on)
        if not on and self._webview is not None:   # sortie par le bouton de l'app : la page quitte aussi son plein écran
            try:
                self._webview.evaluate_javascript(
                    "(document.fullscreenElement||document.webkitFullscreenElement)&&(document.exitFullscreen||document.webkitExitFullscreen).call(document)",
                    -1, None, None, None, None)
            except Exception:
                signaler_erreur()

    def _on_key_pressed_fs(self, _ctrl, keyval, _keycode, _state):
        if self._page_fs and keyval == Gdk.KEY_Escape:
            self.set_page_fullscreen(False)
            return True
        return False
