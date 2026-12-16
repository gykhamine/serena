"""wifi_surveillance — en arrière-plan : dès qu'un réseau Wi-Fi mémorisé devient visible et que la carte est déconnectée, on s'y connecte
(même logique qu'au démarrage : app/network.py::_autoconnect_wifi_startup). Ne touche jamais à une connexion en cours ou établie,
ni à un Wi-Fi désactivé."""
import os, subprocess, threading, time
from .erreurs import signaler_erreur

PERIODE, ATTENTE_MAX = 20, 300   # secondes entre deux regards ; espacement maximal après des échecs répétés


def _carte_libre() -> bool:
    """Vrai seulement si la carte Wi-Fi est allumée et « disconnected » (ni connectée, ni en cours de connexion, ni désactivée)."""
    out = subprocess.run(["nmcli", "-t", "-f", "TYPE,STATE", "dev"], capture_output=True, text=True, timeout=5,
                         env={**os.environ, "LC_ALL": "C"}).stdout
    return "wifi:disconnected" in out.splitlines()


def _boucle(app):
    from .database import get_wifi_networks
    from .widgets.wifi_connect_dialog import scan_networks, get_active_ssid
    avant, attente, prochain = set(), PERIODE, 0.0
    while True:
        time.sleep(PERIODE)
        try:
            if not _carte_libre():
                attente, prochain = PERIODE, 0.0
                continue
            saved = get_wifi_networks(app.config)
            vus = {r["ssid"] for r in scan_networks()} & {n["ssid"] for n in saved}
            if vus - avant:   # un réseau connu vient d'apparaître : essai immédiat
                attente, prochain = PERIODE, 0.0
            avant = vus
            if (vus or any(n["hidden"] for n in saved)) and time.time() >= prochain:
                app._autoconnect_wifi_startup()
                if not get_active_ssid():   # échec : on espace les essais
                    prochain, attente = time.time() + attente, min(attente * 2, ATTENTE_MAX)
        except Exception:
            signaler_erreur()


def demarrer(app):
    threading.Thread(target=_boucle, args=(app,), daemon=True).start()
