"""Relais vers Agent GY (Black Ops n'a pas d'interface : API seulement) : l'application écoute sur 127.0.0.1, le téléphone passe par un port voisin de Serena
(8902), avec la même connexion que la page. Si la case est cochée,
Agent GY s'ouvre aussi aux autres appareils du réseau (ses propres comptes les identifient). Jamais en accès public. Tests : tests/test_relais.py"""
from __future__ import annotations
try:
    from ..i18n import tf
except ImportError:
    from i18n import tf

import ipaddress
import secrets
import select
import socket
import socketserver
import threading
import time
from urllib.parse import urlsplit

from .reglages import (CONNEXIONS_MAX)
from .session import (_uid_client, _uids_serveur)

# port du relais = port de Serena + décalage ; django0… : les serveurs de l'onglet « Serveurs Django » (serveurs_django.PLACES)
DECALAGE = {"agentgy": 2, **{f"django{i}": 20 + i for i in range(8)}}
DECALAGE_TOR = {"blackops": 11, "agentgy": 12}      # entrées des adresses .onion : boucle locale seulement
_ENTETE_MAX = 65536


def autorise(depot, cookies: dict, client: tuple, serveur: tuple, ouvert: bool = False) -> bool:
    """Adresse privée ; puis, sauf application ouverte aux autres, les mêmes preuves que la page de Serena."""
    if depot.public:
        return False
    ip = ipaddress.ip_address(client[0].split("%")[0])
    if not (ip.is_private or ip.is_loopback or ip.is_link_local):
        return False
    if ouvert:
        return True
    attendu = depot.jeton("connexion", depot.code).encode()
    if not secrets.compare_digest(cookies.get(f"serena_auth_{depot.port}", "").encode(), attendu):
        return False
    session = cookies.get(f"serena_{depot.port}", "")
    if session in depot.fermees:
        return False
    facteur = depot.facteur
    if facteur is not None and facteur.actif() and not facteur.reconnu([cookies.get(f"serena2f_{depot.port}", "")]):
        return False
    if not depot.session_limitee or _uid_client(client[:2], serveur[:2]) in _uids_serveur():
        return True
    return session in depot.sessions


def _lire_entete(prise) -> tuple[list[str], bytes]:
    """(lignes de l'en-tête HTTP, début du corps déjà reçu)."""
    recu = b""
    while b"\r\n\r\n" not in recu:
        bloc = prise.recv(8192)
        if not bloc or len(recu) > _ENTETE_MAX:
            raise OSError(tf("serveur_fichiers:page_srv_entete"))
        recu += bloc
    tete, _, reste = recu.partition(b"\r\n\r\n")
    return tete.decode("latin-1").split("\r\n"), reste


def _cookies(lignes) -> dict:
    res = {}
    for ligne in lignes:
        nom, _, valeur = ligne.partition(":")
        if nom.lower() == "cookie":
            for c in valeur.split(";"):
                cle, _, v = c.strip().partition("=")
                res[cle] = v
    return res


def requete_vers_app(lignes: list[str], port_app: int, ip: str = "") -> tuple[list[str], str]:
    """En-tête envoyé à l'application (et hôte vu par le navigateur) : Host local, cookies de Serena retirés."""
    interne = f"127.0.0.1:{port_app}"
    hote = next((l.partition(":")[2].strip() for l in lignes[1:] if l.lower().startswith("host:")), "")
    upgrade = any(l.lower().startswith("upgrade:") for l in lignes[1:])
    sortie = [lignes[0], f"Host: {interne}"]
    for ligne in lignes[1:]:
        nom, _, valeur = ligne.partition(":")
        nom_min, valeur = nom.lower(), valeur.strip()
        # l'adresse annoncée par l'appareil n'est pas crue : seule celle de la connexion est transmise
        if nom_min in ("host", "x-forwarded-for", "x-real-ip", "forwarded") or (nom_min == "connection" and not upgrade):
            continue
        if nom_min == "cookie":
            valeur = "; ".join(c.strip() for c in valeur.split(";") if not c.strip().startswith(("serena_", "serena2f_")))
            if not valeur:
                continue
        # Django compare Origin à Host : réécrit seulement s'il désigne ce relais (une origine étrangère reste refusée)
        elif nom_min in ("origin", "referer") and hote and urlsplit(valeur).netloc == hote:
            u = urlsplit(valeur)
            valeur = f"http://{interne}" + (u.path if nom_min == "referer" else "") + (f"?{u.query}" if u.query else "")
        sortie.append(f"{nom}: {valeur}")
    if ip:
        sortie.append(f"X-Forwarded-For: {ip}")
    if not upgrade:
        sortie.append("Connection: close")      # une requête par connexion : chacune est vérifiée
    return sortie, hote


def reponse_vers_navigateur(lignes: list[str], port_app: int, origine_serena: str) -> list[str]:
    """Autorise l'affichage dans le cadre de la page de Serena, et elle seule ; sans origine (accès .onion), protections intactes."""
    interne = f"http://127.0.0.1:{port_app}"
    sortie = [lignes[0]]
    for ligne in lignes[1:]:
        nom, _, valeur = ligne.partition(":")
        nom_min, valeur = nom.lower(), valeur.strip()
        if nom_min == "x-frame-options" and origine_serena:
            continue
        if nom_min == "content-security-policy" and origine_serena:
            valeur = "; ".join(d.strip() for d in valeur.split(";") if d.strip() and not d.strip().startswith("frame-ancestors"))
            if not valeur:
                continue
        if nom_min == "location" and valeur.startswith(interne):
            valeur = valeur[len(interne):] or "/"
        sortie.append(f"{nom}: {valeur}")
    if origine_serena:
        sortie.append(f"Content-Security-Policy: frame-ancestors {origine_serena}")
    return sortie


def _transferer(navigateur, app):
    while True:
        attente = [navigateur] if getattr(navigateur, "pending", lambda: 0)() else []
        prets = attente or select.select([navigateur, app], [], [], 600)[0]
        if not prets:
            return
        for source in prets:
            bloc = source.recv(65536)
            if not bloc:
                return
            (app if source is navigateur else navigateur).sendall(bloc)


class _Gestionnaire(socketserver.BaseRequestHandler):
    def handle(self):
        relais, prise = self.server, self.request
        try:
            prise.settimeout(30)
            if relais.depot._http.tls is not None and not relais.tor:      # Tor chiffre déjà de bout en bout
                prise = relais.depot._http.tls.wrap_socket(prise, server_side=True)
            lignes, reste = _lire_entete(prise)
            cookies = _cookies(lignes[1:])
            if not relais.tor and not autorise(relais.depot, cookies, self.client_address, self.request.getsockname() if prise is self.request else prise.getsockname(), relais.ouvert()):
                return self._refuser(prise, "403 Forbidden", "serveur_fichiers:page_fp_refuse")
            port_app = relais.port_app()
            envoi, hote = requete_vers_app(lignes, port_app, self.client_address[0])
            # un geste (page ouverte, formulaire envoyé) garde la session ; les relectures automatiques non
            jeton = cookies.get(f"serena_{relais.depot.port}", "")
            if jeton in relais.depot.sessions and (not lignes[0].startswith("GET ") or any("sec-fetch-dest: iframe" == l.lower() for l in lignes)):
                relais.depot.appareils.setdefault(jeton, {"debut": time.time()})["actif"] = time.time()
            try:
                app = socket.create_connection(("127.0.0.1", port_app), 5)
            except OSError:
                return self._refuser(prise, "502 Bad Gateway", "serveur_fichiers:page_fp_app_arret")
            with app:
                app.settimeout(600)
                app.sendall("\r\n".join(envoi).encode("latin-1") + b"\r\n\r\n" + reste)
                if not lignes[0].startswith(("GET ", "HEAD ")):
                    self._corps(prise, app, lignes, len(reste))
                retour, debut = _lire_entete(app)
                nom_hote = urlsplit("//" + hote).hostname or "127.0.0.1"
                nom_hote = f"[{nom_hote}]" if ":" in nom_hote else nom_hote
                origine = f"{'https' if relais.depot.https else 'http'}://{nom_hote}:{relais.depot.port}"
                retour = reponse_vers_navigateur(retour, port_app, "" if relais.tor else origine)
                prise.settimeout(600)
                prise.sendall("\r\n".join(retour).encode("latin-1") + b"\r\n\r\n" + debut)
                _transferer(prise, app)
        except (OSError, ValueError):
            pass      # connexion coupée ou certificat refusé
        finally:
            if prise is not self.request:
                prise.close()

    def _corps(self, prise, app, lignes, deja: int):
        """Envoie tout le corps avant d'attendre la réponse."""
        taille = next((l.partition(":")[2].strip() for l in lignes[1:] if l.lower().startswith("content-length:")), "0")
        reste = int(taille) - deja
        while reste > 0:
            bloc = prise.recv(min(65536, reste))
            if not bloc:
                raise OSError(tf("serveur_fichiers:page_srv_corps"))
            app.sendall(bloc)
            reste -= len(bloc)

    def _refuser(self, prise, statut: str, cle: str):
        corps = self.server.depot.textes.get(cle.split("page_", 1)[1], statut).encode()
        prise.sendall(f"HTTP/1.1 {statut}\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Length: {len(corps)}\r\n"
                      "Connection: close\r\n\r\n".encode() + corps)


class Relais(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, depot, port: int, port_app, ouvert=lambda: False, tor: bool = False):
        """port_app() : port local actuel de l'application ; ouvert() : accessible sans le code de Serena. Les deux se règlent depuis la page."""
        self.depot, self.port_app, self.ouvert, self.tor = depot, port_app, ouvert, tor
        self._places = threading.BoundedSemaphore(CONNEXIONS_MAX)
        super().__init__(("127.0.0.1" if tor else "0.0.0.0", port), _Gestionnaire)
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def process_request(self, request, client_address):
        if not self._places.acquire(blocking=False):
            return self.shutdown_request(request)
        super().process_request(request, client_address)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._places.release()

    def fermer(self):
        self.shutdown()
        self.server_close()
