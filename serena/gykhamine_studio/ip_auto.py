"""ip_auto — « tout suit l'adresse IP disponible » : valeur par défaut des serveurs de Studio (Redis, PostgreSQL, NFS, coturn).

Sans GTK ni Django (testable seul). Une valeur VIDE ou « auto » veut dire : prendre l'adresse du PC AU MOMENT du démarrage ; toute
valeur saisie à la main (127.0.0.1, 0.0.0.0, 192.168.1.5, un réseau…) est conservée telle quelle : la configuration manuelle prime.
Aucun paquet n'est émis pour trouver l'adresse (socket UDP « connecté » seulement).
"""
from .erreurs import signaler_erreur
import socket

MOTS_AUTO = ("", "auto")


def est_auto(valeur):
    return str(valeur if valeur is not None else "").strip().lower() in MOTS_AUTO


def ip_disponible():
    """Adresse IPv4 de ce PC sur son réseau ; 127.0.0.1 si aucun réseau."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            ip = s.getsockname()[0]
            if ip and not ip.startswith("0."):
                return ip
    except OSError:
        signaler_erreur()
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        signaler_erreur()
    return "127.0.0.1"


def resoudre(valeur, ip=None):
    """Valeur manuelle inchangée ; vide / « auto » → l'adresse disponible."""
    return (ip or ip_disponible()) if est_auto(valeur) else str(valeur).strip()


def reseau_24(ip=None):
    """Réseau /24 de l'adresse (ex. 192.168.1.37 → 192.168.1.0/24) ; boucle locale pour 127.x."""
    ip = ip or ip_disponible()
    if ip.startswith("127.") or ip.count(".") != 3:
        return "127.0.0.1"
    return ".".join(ip.split(".")[:3]) + ".0/24"
