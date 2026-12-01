"""net_dualstack — écoute IPv4 + IPv6 pour TOUS les serveurs de Serena.

Principe : la configuration garde ses valeurs historiques ("0.0.0.0" = toutes les
interfaces, "127.0.0.1" = local uniquement) — rien à migrer dans config/settings.
Ce module traduit ces valeurs, au moment de lancer un serveur, en une écoute
double pile :

  • « toutes les interfaces » → "::" avec IPV6_V6ONLY=0 : UN seul socket accepte
    à la fois les clients IPv4 (vus comme ::ffff:a.b.c.d) et IPv6.
  • « local uniquement »     → 127.0.0.1 ET ::1 (deux sockets : une adresse de
    bouclage ne peut pas être double pile).

Si IPv6 est absent/désactivé sur la machine, tout retombe automatiquement sur
l'IPv4 historique : aucun serveur ne doit échouer à démarrer à cause d'IPv6.
"""
from __future__ import annotations

from .erreurs import signaler_erreur
import errno
import ipaddress
import re
import select
import socket
import threading
from http.server import ThreadingHTTPServer
from .i18n import tf

_ALL_V4 = ("0.0.0.0", "", "*")
_ALL_V6 = ("::", "[::]")
_LOOP_V4 = ("127.0.0.1", "localhost")
_LOOP_V6 = ("::1", "[::1]")

_cache: dict = {}
# Erreurs de bind qui valent aussi pour l'IPv4 : inutile de retenter (port occupé, droits).
_FATAL_BIND_ERRNOS = (errno.EADDRINUSE, errno.EACCES, errno.EPERM)


# ─────────────────────────── détection ───────────────────────────
def ipv6_available() -> bool:
    """IPv6 utilisable (on peut lier ::1) ? Résultat mis en cache."""
    if "v6" not in _cache:
        ok = False
        if socket.has_ipv6:
            try:
                with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as s:
                    s.bind(("::1", 0))
                ok = True
            except OSError:
                ok = False
        _cache["v6"] = ok
    return _cache["v6"]


def dual_stack_available() -> bool:
    """Un socket "::" peut-il accepter aussi l'IPv4 (IPV6_V6ONLY=0) ?"""
    if "dual" not in _cache:
        ok = False
        if ipv6_available() and hasattr(socket, "IPPROTO_IPV6") and hasattr(socket, "IPV6_V6ONLY"):
            try:
                with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as s:
                    s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
                    s.bind(("::", 0))
                ok = True
            except OSError:
                ok = False
        _cache["dual"] = ok
    return _cache["dual"]


# ─────────────────────────── adresses ───────────────────────────
def any_host() -> str:
    """Adresse « toutes les interfaces » : "::" (v4+v6) si possible, sinon "0.0.0.0"."""
    return "::" if dual_stack_available() else "0.0.0.0"


def format_host(host: str) -> str:
    """Hôte prêt pour une URL / host:port (crochets autour d'une adresse IPv6)."""
    host = str(host)
    if ":" in host and not host.startswith("["):
        return f"[{host}]"
    return host


def hostport(host: str, port) -> str:
    return f"{format_host(host)}:{port}"


def url_host(host) -> str:
    """Hôte à mettre dans une URL qu'on va CLIQUER : jamais vide ni « toutes les interfaces »
    (0.0.0.0, ::, [::], *, vide → bouclage joignable), IPv6 entre crochets (zone « %eth0 » → « %25eth0 »)."""
    h = str(host if host is not None else "").strip()
    if h in _ALL_V4 or h in _ALL_V6:
        return "[::1]" if (h in _ALL_V6 and not dual_stack_available()) else "127.0.0.1"
    h = h.strip("[]")
    if ":" in h:
        h = h.replace("%25", "%").replace("%", "%25")
        return f"[{h}]"
    return h or "127.0.0.1"


def http_url(host, port=None, path: str = "", scheme: str = "http") -> str:
    """URL fidèle et cliquable : schéma://hôte[:port]/chemin (crochets IPv6, hôte joignable)."""
    p = f":{port}" if str(port or "").strip() else ""
    path = str(path or "")
    if path and not path.startswith("/"):
        path = "/" + path
    return f"{scheme}://{url_host(host)}{p}{path}"


_FIN_URL = ".,;:!?)]}>"  # ponctuation de fin de phrase : jamais dans l'adresse
_URL_TXT = re.compile(r"https?://[^\s<>\"'`]+")


def clean_url(raw: str) -> str:
    """Adresse exacte d'un morceau de texte : retire la ponctuation de fin de phrase, mais garde « ] » ou « ) »
    qui ferment un « [ » / « ( » de l'adresse (http://[::1] , http://[fe80::1]:8000/ , …/page_(2))."""
    url = raw
    while url and url[-1] in _FIN_URL:
        c = url[-1]
        if c in ")]}" and url.count({")": "(", "]": "[", "}": "{"}[c]) >= url.count(c):
            break
        url = url[:-1]
    return url


def reachable_text(line: str) -> str:
    """Ligne de sortie d'un serveur (Django « Starting development server at http://[::]:8000/ », gunicorn,
    uvicorn…) dont chaque adresse « toutes interfaces » est remplacée par une adresse réellement joignable :
    ce qui s'affiche dans le terminal est exactement ce que le clic ouvre."""
    def _fix(m):
        raw = m.group(0)
        url = clean_url(raw)
        return reachable_url(url) + raw[len(url):]
    return _URL_TXT.sub(_fix, str(line))


def reachable_url(url: str) -> str:
    """Réécrit une URL lue dans la sortie d'un serveur (« http://[::]:8000/ », « http://0.0.0.0:8000 »)
    en une URL que le navigateur peut réellement atteindre ; toute autre URL est rendue telle quelle."""
    m = re.match(r"^(?P<scheme>https?)://(?P<auth>[^/?#]*)(?P<rest>.*)$", str(url), re.S | re.I)
    if not m:
        return url
    auth = m.group("auth")
    userinfo, at, hostport_ = auth.rpartition("@")
    if hostport_.startswith("["):
        end = hostport_.find("]")
        if end < 0:
            return url
        host, port = hostport_[: end + 1], hostport_[end + 1:]
    else:
        host, sep, prt = hostport_.partition(":")
        port = sep + prt
    if host.strip("[]") not in tuple(x.strip("[]") for x in _ALL_V4 + _ALL_V6):
        return url
    return f"{m.group('scheme')}://{userinfo}{at}{url_host(host)}{port}{m.group('rest')}"


def to_dual_stack_host(host: str) -> str:
    """Traduit un hôte de configuration (« 0.0.0.0 ») vers l'équivalent double pile.
    Toute autre valeur (adresse précise choisie par l'utilisateur) est conservée."""
    h = str(host or "").strip()
    if h in _ALL_V4 and dual_stack_available():
        return "::"
    return h or "0.0.0.0"


def to_dual_stack_bind(bind: str) -> str:
    """"0.0.0.0:8000" → "[::]:8000" (format gunicorn/Django). Autres valeurs inchangées."""
    b = str(bind or "").strip()
    if b.startswith("0.0.0.0:") and dual_stack_available():
        return "[::]:" + b.split(":", 1)[1]
    return b


def is_all_interfaces(host: str) -> bool:
    return str(host).strip() in _ALL_V4 + _ALL_V6


def normalize_ip(ip: str) -> str:
    """"::ffff:1.2.3.4" (client IPv4 vu par un socket double pile) → "1.2.3.4"."""
    try:
        a = ipaddress.ip_address(str(ip).split("%", 1)[0])
    except ValueError:
        return str(ip)
    mapped = getattr(a, "ipv4_mapped", None)
    return str(mapped if mapped is not None else a)


def ban_key(ip: str) -> str:
    """Clé de bannissement anti brute-force : l'IPv4 telle quelle ; pour l'IPv6, le préfixe /64
    (un attaquant IPv6 contrôle en général tout un /64 : bannir une seule adresse ne servirait à rien)."""
    n = normalize_ip(ip)
    try:
        a = ipaddress.ip_address(n)
    except ValueError:
        return n
    if a.version == 6:
        return str(ipaddress.ip_network(f"{n}/64", strict=False))
    return n


class NetworkSet:
    """Ensemble de réseaux (IPv4 et/ou IPv6) autorisés. Gère les clients IPv4
    arrivant en ::ffff:a.b.c.d sur un socket double pile."""

    def __init__(self, nets):
        self.nets = list(nets)

    def __contains__(self, addr) -> bool:
        if isinstance(addr, str):
            try:
                addr = ipaddress.ip_address(addr.split("%", 1)[0])
            except ValueError:
                return False
        mapped = getattr(addr, "ipv4_mapped", None)
        if mapped is not None:
            addr = mapped
        return any(n.version == addr.version and addr in n for n in self.nets)

    def __str__(self) -> str:
        return ", ".join(str(n) for n in self.nets)

    __repr__ = __str__


def parse_networks(text: str):
    """"192.168.1.0/24, fd00::/8" → NetworkSet. Lève ValueError si un élément est invalide."""
    nets = [ipaddress.ip_network(p.strip(), strict=False)
            for p in str(text or "").replace(";", ",").split(",") if p.strip()]
    if not nets:
        raise ValueError("aucun réseau")
    return NetworkSet(nets)


def local_ipv6_addresses() -> list[str]:
    """Adresses IPv6 globales de la machine (hors lien-local/loopback), best effort."""
    out: list[str] = []
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET6):
            ip = info[4][0].split("%", 1)[0]
            a = ipaddress.ip_address(ip)
            if not (a.is_loopback or a.is_link_local) and ip not in out:
                out.append(ip)
    except OSError:
        signaler_erreur()
    return out


def lan_ipv4() -> str:
    """IPv4 de la machine sur le réseau local (celle qu'un autre poste du LAN doit viser), ou \"\" ; aucun paquet envoyé."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            ip = s.getsockname()[0]
        return "" if ip.startswith("127.") else ip
    except OSError:
        return ""


def lan_addresses() -> list[str]:
    """Adresses jointes depuis le réseau : IPv4 du LAN puis IPv6 globales."""
    out = [a for a in [lan_ipv4()] if a]
    out += [a for a in local_ipv6_addresses() if a not in out]
    return out


def lan_urls(line: str) -> list[str]:
    """Pour une ligne de sortie de serveur annonçant une adresse « toutes interfaces » (http://[::]:8000/,
    http://0.0.0.0:8000), les mêmes adresses vues depuis le LAN (IPv4 du LAN, IPv6 entre crochets) ; sinon []."""
    out: list[str] = []
    for m in _URL_TXT.finditer(str(line)):
        url = clean_url(m.group(0))
        fixed = reachable_url(url)
        if fixed == url:
            continue
        sch, rest = url.split("://", 1)
        auth = rest.split("/", 1)[0]
        port = auth[auth.rfind("]") + 1:] if auth.startswith("[") else auth[auth.find(":"):] if ":" in auth else ""
        path = rest[len(auth):]
        for ip in lan_addresses():
            u = f"{sch}://{url_host(ip)}{port}{path}"
            if u not in out:
                out.append(u)
    return out


# ─────────────────────────── serveurs HTTP ───────────────────────────
class DualStackHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer sur "::" acceptant IPv4 et IPv6 sur le même port."""
    address_family = socket.AF_INET6

    def server_bind(self):
        try:
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        except (AttributeError, OSError):
            signaler_erreur()
        super().server_bind()


class _LoopbackV6Server(ThreadingHTTPServer):
    address_family = socket.AF_INET6

    def server_bind(self):
        try:
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
        except (AttributeError, OSError):
            signaler_erreur()
        super().server_bind()


class MultiHTTPServer:
    """Façade d'un serveur principal (127.0.0.1) + serveurs additionnels (::1)
    partageant le même handler. Expose l'API utilisée par les appelants :
    serve_forever / shutdown / server_close / socket / server_address."""

    def __init__(self, primary, extras):
        self.primary = primary
        self.extras = list(extras)
        self._extra_threads: list[threading.Thread] = []

    @property
    def socket(self):
        return self.primary.socket

    @socket.setter
    def socket(self, value):
        self.primary.socket = value

    @property
    def server_address(self):
        return self.primary.server_address

    def serve_forever(self, poll_interval: float = 0.5):
        for srv in self.extras:
            th = threading.Thread(target=srv.serve_forever, args=(poll_interval,),
                                  daemon=True, name="LoopbackV6Server")
            th.start()
            self._extra_threads.append(th)
        self.primary.serve_forever(poll_interval)

    def shutdown(self):
        if self._extra_threads:
            for srv in self.extras:
                try:
                    srv.shutdown()
                except Exception:
                    signaler_erreur()
        self.primary.shutdown()
        self.server_close()

    def server_close(self):
        for srv in self.extras:
            try:
                srv.server_close()
            except Exception:
                signaler_erreur()
        try:
            self.primary.server_close()
        except Exception:
            signaler_erreur()


def make_http_server(port: int, handler, network: bool, log=None):
    """Crée le serveur HTTP en double pile.

    network=True  → "::" double pile (ou 0.0.0.0 si IPv6 indisponible).
    network=False → 127.0.0.1, plus ::1 si possible (MultiHTTPServer).
    Lève OSError si le port est indisponible (comme avant)."""
    if network:
        if dual_stack_available():
            try:
                return DualStackHTTPServer(("::", port), handler)
            except OSError as exc:
                if exc.errno in _FATAL_BIND_ERRNOS:
                    raise
                if log:
                    log(tf("net_dualstack.py:log:266:24", exc))
        return ThreadingHTTPServer(("0.0.0.0", port), handler)
    primary = ThreadingHTTPServer(("127.0.0.1", port), handler)
    if not ipv6_available():
        return primary
    try:
        v6 = _LoopbackV6Server(("::1", port), handler)
    except OSError as exc:
        if log:
            log(f"[IPv6] ::1:{port} indisponible ({exc}) — IPv4 uniquement.")
        return primary
    return MultiHTTPServer(primary, [v6])


# ─────────────────────────── sockets TCP bruts ───────────────────────────
def open_tcp_listeners(host: str, port: int, backlog: int = 5, timeout: float | None = 1.0):
    """Ouvre les sockets d'écoute TCP pour `host` (valeur de config historique).

    • toutes interfaces → un socket "::" double pile (ou 0.0.0.0 en repli)
    • 127.0.0.1/localhost → 127.0.0.1 + ::1 (si dispo)
    • adresse précise → uniquement cette adresse (famille déduite)
    Lève OSError si le socket principal ne peut pas être ouvert."""
    plans: list[tuple[int, str, bool]] = []  # (famille, adresse, requis)
    h = str(host).strip()
    if h in _ALL_V4 or h in _ALL_V6:
        plans.append((socket.AF_INET6, "::", True) if dual_stack_available()
                     else (socket.AF_INET, "0.0.0.0", True))
    elif h in _LOOP_V4 or h in _LOOP_V6:
        plans.append((socket.AF_INET, "127.0.0.1", True))
        if ipv6_available():
            plans.append((socket.AF_INET6, "::1", False))
    else:
        fam = socket.AF_INET6 if ":" in h else socket.AF_INET
        plans.append((fam, h.strip("[]"), True))

    socks: list[socket.socket] = []
    try:
        i = 0
        while i < len(plans):
            fam, addr, required = plans[i]
            i += 1
            s = None
            try:
                s = socket.socket(fam, socket.SOCK_STREAM)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                if fam == socket.AF_INET6 and hasattr(socket, "IPV6_V6ONLY"):
                    v6only = 0 if addr == "::" else 1
                    try:
                        s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, v6only)
                    except OSError:
                        signaler_erreur()
                s.bind((addr, port))
                s.listen(backlog)
                if timeout is not None:
                    s.settimeout(timeout)
                socks.append(s)
            except OSError as exc:
                if s is not None:
                    try:
                        s.close()
                    except Exception:
                        signaler_erreur()
                if (required and fam == socket.AF_INET6 and addr == "::"
                        and exc.errno not in _FATAL_BIND_ERRNOS):
                    # double pile annoncée mais inutilisable : repli IPv4
                    plans.append((socket.AF_INET, "0.0.0.0", True))
                    continue
                if required:
                    raise
    except OSError:
        for s in socks:
            try:
                s.close()
            except Exception:
                signaler_erreur()
        raise
    return socks


def accept_any(listeners, timeout: float = 1.0):
    """Attend une connexion sur l'un des sockets d'écoute.
    Retourne (conn, addr) ou None si timeout. Lève OSError si un socket est fermé."""
    ready, _, _ = select.select(listeners, [], [], timeout)
    for s in ready:
        try:
            return s.accept()
        except socket.timeout:
            continue
    return None


# ─────────────────────────── test de port ───────────────────────────
def port_in_use(port: int, host: str = "0.0.0.0", timeout: float = 1.0) -> bool:
    """Un service répond-il sur ce port, en IPv4 OU en IPv6 ?"""
    h = str(host).strip().strip("[]")
    if h in _ALL_V4:
        hosts = ["127.0.0.1", "::1"]
    elif h in _ALL_V6:
        hosts = ["::1", "127.0.0.1"]
    elif h in _LOOP_V4 or h in _LOOP_V6:
        hosts = ["127.0.0.1", "::1"]
    else:
        hosts = [h]
    for hh in hosts:
        try:
            for fam, _t, _p, _c, addr in socket.getaddrinfo(hh, port, type=socket.SOCK_STREAM):
                try:
                    with socket.socket(fam, socket.SOCK_STREAM) as s:
                        s.settimeout(timeout)
                        if s.connect_ex(addr) == 0:
                            return True
                except OSError:
                    continue
        except (OSError, UnicodeError):
            continue
    return False


# ─────────────────────── schéma réel d'un port (http / https) ───────────────────────
_scheme_cache: dict = {}   # port → (horodatage, schéma) — évite de resonder à chaque saisie dans la barre d'adresse
_SCHEME_TTL = 3.0


def probe_scheme(port: int, host: str = "127.0.0.1", timeout: float = 0.6, default: str = "http") -> str:
    """Schéma RÉELLEMENT servi sur ce port : « https » si une poignée de main TLS aboutit,
    « http » si le serveur répond en clair (erreur TLS), sinon `default` (port muet / injoignable).
    Ne se fie donc ni à la config ni au démarrage précédent : le serveur déjà actif fait foi."""
    import ssl
    import time
    now = time.monotonic()
    hit = _scheme_cache.get(port)
    if hit and now - hit[0] < _SCHEME_TTL:
        return hit[1]
    scheme = default
    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE   # certificat auto-signé local : seul le protocole nous intéresse
        with socket.create_connection((host, int(port)), timeout=timeout) as raw:
            raw.settimeout(timeout)
            try:
                with ctx.wrap_socket(raw, server_hostname=None):
                    scheme = "https"
            except ssl.SSLError:
                scheme = "http"           # le serveur a répondu mais pas en TLS
            except (socket.timeout, OSError):
                scheme = default          # silencieux (attend une requête en clair) : on garde l'indication connue
    except (OSError, ValueError, UnicodeError):
        scheme = default
    _scheme_cache[port] = (now, scheme)
    return scheme
