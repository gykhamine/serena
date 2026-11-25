"""Navigateurs WebKit (principal + fenêtre Django) : accepter le TLS des hôtes du projet (certificat auto-signé du Panneau,
.onion, IP du réseau privé) au lieu d'échouer ; le web public reste strict. Idempotent."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sub(path, old, new):
    p = ROOT / path
    s = p.read_text(encoding="utf-8")
    if new in s:
        return
    if s.count(old) != 1:
        sys.exit(f"ancre introuvable ou multiple : {path}")
    p.write_text(s.replace(old, new, 1), encoding="utf-8")


HELPER = '''def _hote_de_confiance(host: str) -> bool:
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
        pass


def tor_ready() -> bool:'''
sub("widgets/embedded_browser.py", "def tor_ready() -> bool:", HELPER)
sub("widgets/embedded_browser.py",
    "        apply_firefox_identity(wv, _WEBKIT)\n        wv.connect(\"notify::uri\", self._only_current(self._sync_url_entry))",
    "        apply_firefox_identity(wv, _WEBKIT)\n        accepter_tls_local(wv)\n        wv.connect(\"notify::uri\", self._only_current(self._sync_url_entry))")
sub("widgets/django_webview_dialog.py",
    "        apply_firefox_identity(webview, self._webkit)\n\n        def _sync_entry_from_webview",
    "        apply_firefox_identity(webview, self._webkit)\n        from .embedded_browser import accepter_tls_local\n        accepter_tls_local(webview)\n\n        def _sync_entry_from_webview")
