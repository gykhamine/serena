"""Onglet « Discussion IA » : l'interface web de llama-server, servie PAR Serena sous /llama/ (aucune interface à part).

llama-server n'est joint qu'en boucle locale : aucun port ni règle de pare-feu en plus. On y accède comme à Serena (réseau local,
accès public ou .onion), après connexion. La conversation garde son contexte. Tests : tests/test_page_llama.py"""
from __future__ import annotations

import html
import select
import socket
import time
from urllib.parse import urlsplit

from .. import ai_instances
from . import page_appli
from .relais import _lire_entete, reponse_vers_navigateur, requete_vers_app

PREFIXE = "/llama/"
PLEIN_ECRAN = "/discussion-ia"      # cadre + en-tête « Retour », comme Agent GY
DUREE_VUE = 3.0
CARTE_LLAMA = ('<details class="carte" open id="lla" data-onglet="{titre}"><summary>{titre}</summary>'
               f'<a class="dl" href="{PLEIN_ECRAN}">{{ouvrir}}</a></details>')


def carte(textes: dict) -> str:
    return CARTE_LLAMA.format(titre=html.escape(textes["llama_titre"]), ouvrir=html.escape(textes["llama_ouvrir"]))


class PageLlama:
    def __init__(self, app):
        self.app = app
        self._vu = (-DUREE_VUE, [])      # (instant, ports des llama-server en marche)

    def port_local(self) -> int:
        """Port du serveur Llama réellement lancé (celui de sa ligne de commande) ; le principal s'il tourne, sinon celui
        qui tourne ailleurs (port occupé, lancement sur un autre port). Aucun serveur trouvé : port de la configuration."""
        instant, ports = self._vu
        if time.monotonic() - instant >= DUREE_VUE:      # une page = des dizaines de requêtes : un seul pgrep
            ports = sorted(int(p) for p in ai_instances.discover("llama") if str(p).isdigit())
            self._vu = (time.monotonic(), ports)
        voulu = int((self.app.config or {}).get("llama_port") or 8080)
        return voulu if voulu in ports or not ports else ports[-1]


class _Llama:
    """Mélange du gestionnaire de requêtes de Serena."""

    def _est_llama(self) -> bool:
        chemin = urlsplit(self.path).path
        return bool(getattr(self.server.depot, "llama", None)) and (chemin in (PREFIXE[:-1], PLEIN_ECRAN) or chemin.startswith(PREFIXE))

    def _vers_llama(self):
        depot = self.server.depot
        self.close_connection = True
        if urlsplit(self.path).path == PLEIN_ECRAN:
            if not self._connecte():      # session expirée : retour à la page de connexion
                self.send_response(303)
                self.send_header("Location", "/")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            return self._repondre(200, page_appli.page(depot, PREFIXE, "Serena", retour="/", direct=True).encode(), "text/html; charset=utf-8")
        origine = self.headers.get("Origin")      # une page étrangère ne pilote pas le modèle avec le cookie de l'appareil
        if not self._connecte() or (origine and urlsplit(origine).netloc != self.headers.get("Host", "")):
            return self._repondre(403, depot.textes.get("fp_refuse", "").encode())
        if urlsplit(self.path).path == PREFIXE[:-1]:      # sans la barre finale, les adresses relatives seraient fausses
            self.send_response(303)
            self.send_header("Location", PREFIXE)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        port = depot.llama.port_local()
        lignes = [f"{self.command} {self.path[len(PREFIXE) - 1:]} HTTP/1.1", *(f"{n}: {v}" for n, v in self.headers.items())]
        envoi, _hote = requete_vers_app(lignes, port, self.client_address[0])
        envoi = [l for l in envoi if not l.lower().startswith(("upgrade:", "expect:", "connection:"))] + ["Connection: close"]
        envoye = False
        try:
            with socket.create_connection(("127.0.0.1", port), 5) as llama:
                llama.settimeout(600)      # chargement d'un modèle, longue réponse
                llama.sendall("\r\n".join(envoi).encode("latin-1") + b"\r\n\r\n")
                reste = int(self.headers.get("Content-Length") or 0)
                while reste > 0:
                    bloc = self.rfile.read(min(65536, reste))
                    if not bloc:
                        return
                    llama.sendall(bloc)
                    reste -= len(bloc)
                tete, debut = _lire_entete(llama)
                tete = reponse_vers_navigateur(tete, port, "'self'")      # affichable dans le cadre de Serena, et lui seul
                envoye = True
                self.wfile.write("\r\n".join(tete).encode("latin-1") + b"\r\n\r\n" + debut)
                self.wfile.flush()
                while True:      # réponse au fil de l'eau ; appareil parti : la génération s'arrête
                    prets = select.select([llama, self.connection], [], [], 600)[0]
                    if llama not in prets:
                        return
                    bloc = llama.recv(65536)
                    if not bloc:
                        return
                    self.wfile.write(bloc)
                    self.wfile.flush()
        except (OSError, ValueError):
            if not envoye:
                return self._repondre(502, depot.textes["fp_app_arret"].encode())
