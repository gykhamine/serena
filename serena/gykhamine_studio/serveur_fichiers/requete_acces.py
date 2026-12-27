"""Requêtes HTTP : méthodes log_message à _second_code."""
from __future__ import annotations

import gzip
import ipaddress
import secrets
import time
from urllib.parse import urlsplit
from .reglages import (SESSIONS_MAX, SESSION_INACTIVE)
from .rendu import (_AJUSTE_TEXTE)
from .session import (_uid_client, _uids_serveur)


class _Acces:
    def log_message(self, *_):
        pass

    def _repondre(self, statut: int, corps: bytes = b"", type_="text/plain; charset=utf-8", cache="no-store"):
        avant, fin, apres = corps.rpartition(b"</body>")
        if fin and type_.startswith("text/html"):
            corps = avant + _AJUSTE_TEXTE + fin + apres
        # page, listes et état compressés : par Tor, chaque kilo-octet se paie en secondes
        compresse = (len(corps) > 1024 and type_.startswith(("text/", "application/json"))
                     and "gzip" in self.headers.get("Accept-Encoding", ""))
        if compresse:
            corps = gzip.compress(corps, 6)
        self.send_response(statut)
        self.send_header("Content-Type", type_)
        if compresse:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", cache)
        self.send_header("Connection", "close")
        if self.nouveau_cookie:
            self.send_header("Set-Cookie", self.nouveau_cookie)
        if self.cookie_connexion:
            self.send_header("Set-Cookie", self.cookie_connexion)
        self.end_headers()
        self.wfile.write(corps)

    def _local(self) -> bool:
        if self.server.depot.public:
            return True
        ip = ipaddress.ip_address(self.client_address[0].split("%")[0])
        return ip.is_private or ip.is_loopback or ip.is_link_local

    nouveau_cookie = cookie_connexion = ""

    def _expirer(self):
        """Libère les sessions restées SESSION_INACTIVE sans geste de l'utilisateur ; leur code sera redemandé."""
        depot, maintenant = self.server.depot, time.time()
        with depot.verrou_session:
            vieilles = {j for j in depot.sessions
                        if maintenant - depot.appareils.get(j, {}).get("actif", maintenant) > SESSION_INACTIVE}
            depot.sessions -= vieilles
            depot.rendues |= vieilles
            depot.fermees |= vieilles

    def _activite(self, geste: bool):
        """Appel de la page : note un geste de l'utilisateur ; 401 si sa session a été libérée."""
        self._expirer()
        depot, jetons = self.server.depot, self._jetons_session()
        if depot.fermees.intersection(jetons):
            return self._repondre(401)
        if geste:
            with depot.verrou_session:
                for jeton in depot.sessions.intersection(jetons):
                    depot.appareils.setdefault(jeton, {"debut": time.time()})["actif"] = time.time()
        return self._repondre(200)

    def _connecte(self) -> bool:
        """Cet appareil s'est déjà connecté (cookie lié au code et à ce démarrage du serveur) et garde la session."""
        self._expirer()
        depot = self.server.depot
        nom = f"serena_auth_{depot.port}="
        recus = [c.strip()[len(nom):] for c in self.headers.get("Cookie", "").split(";") if c.strip().startswith(nom)]
        attendu = depot.jeton("connexion", depot.code).encode()
        if depot.fermees.intersection(self._jetons_session()):      # session fermée à distance : le code est redemandé
            return False
        return any(secrets.compare_digest(v.encode(), attendu) for v in recus) and not self._occupe() and self._verifie()

    def _du_serveur(self) -> bool:
        """La requête vient de cette machine, d'un compte de Serena (pas de Tor ni d'un autre service) :
        la limite d'appareils, réservée aux externes, ne la concerne pas."""
        if self._hote_onion():
            return False
        return _uid_client(self.client_address[:2], self.connection.getsockname()[:2]) in _uids_serveur()

    def _jetons_session(self) -> list[str]:
        nom = f"serena_{self.server.depot.port}="
        return [c.strip()[len(nom):] for c in self.headers.get("Cookie", "").split(";") if c.strip().startswith(nom)]

    def _a_une_place(self) -> bool:
        """La requête vient d'un appareil qui détient déjà l'une des sessions."""
        sessions = list(self.server.depot.sessions)
        return any(secrets.compare_digest(v.encode(), s.encode()) for v in self._jetons_session() for s in sessions)

    def _occupe(self) -> bool:
        """Vrai si toutes les places sont prises et que la requête ne vient pas d'un appareil déjà admis."""
        self._expirer()
        depot = self.server.depot
        if len(depot.sessions) < SESSIONS_MAX or self._du_serveur():
            return False
        return not self._a_une_place()

    def _prendre_session(self) -> bool:
        """Après un code juste : chaque appareil externe reçoit son cookie de session, jusqu'à SESSIONS_MAX appareils."""
        depot = self.server.depot
        if not depot.session_limitee or self._du_serveur():   # le serveur passe sans prendre de place
            return True
        with depot.verrou_session:
            if self._a_une_place():
                for jeton in depot.sessions.intersection(self._jetons_session()):
                    self._noter_appareil(jeton)
                return True
            if urlsplit(self.path).path != "/connexion":
                jetons = self._jetons_session()
                # place rendue : les envois en retard de l'ancienne page ne la reprennent pas
                if depot.rendues.intersection(jetons) or (depot.rendues and not jetons and urlsplit(self.path).path != "/liste"):
                    return False
            if len(depot.sessions) >= SESSIONS_MAX:
                return False
            jeton = secrets.token_hex(32)
            depot.sessions.add(jeton)
            self._noter_appareil(jeton)
            self.nouveau_cookie = (f"serena_{depot.port}={jeton}; Path=/; Max-Age=2592000; HttpOnly; SameSite=Strict"
                                   + ("; Secure" if depot.https else ""))
            return True

    def _noter_appareil(self, jeton: str):
        """Ce que la liste des sessions montre d'un appareil, rafraîchi à chacune de ses requêtes."""
        ip, maintenant = self.client_address[0].split("%")[0].removeprefix("::ffff:"), time.time()
        relais = self._boucle()      # Tor ou proxy local : l'adresse de la connexion n'est pas celle de l'appareil
        info = self.server.depot.appareils.setdefault(jeton, {"debut": maintenant})
        info.setdefault("actif", maintenant)      # ensuite, seuls les gestes de l'utilisateur la repoussent
        if urlsplit(self.path).path == "/connexion":
            info["actif"] = maintenant
        info.update(ip=ip, vu=maintenant, navigateur=self.headers.get("User-Agent", "")[:300], tor=self._par_tor(),
                    # annoncée par le proxy : indicative, jamais utilisée pour donner un droit
                    relayee=self.headers.get("X-Forwarded-For", "").split(",")[0].strip()[:45] if relais else "")

    def _hote_onion(self) -> bool:
        """En-tête Host en .onion depuis cette machine. Falsifiable : sert à retirer des privilèges, jamais à en donner."""
        hote = self.headers.get("Host", "").strip().lower().split(":")[0]
        return hote.endswith(".onion") and self._boucle()

    def _boucle(self) -> bool:
        return ipaddress.ip_address(self.client_address[0].split("%")[0]).is_loopback

    def _par_tor(self) -> bool:
        """Requête relayée par NOTRE service .onion : adresse exacte du serveur, sans trace d'un proxy (Nginx...)."""
        attendu = urlsplit(self.server.depot.onion).hostname
        hote = self.headers.get("Host", "").strip().lower().split(":")[0]
        if not attendu or hote != attendu or not self._boucle():
            return False
        return not any(self.headers.get(n) for n in ("X-Forwarded-For", "X-Forwarded-Host", "X-Real-IP", "Forwarded"))

    def _autres_adresses(self) -> str:
        """Après une connexion réussie : les autres points d'accès (réseau local, .onion). Accès public restreint : aucun."""
        depot, hote = self.server.depot, self.headers.get("Host", "").strip().lower()
        if self._restreint():      # par Tor les droits sont ceux du réseau local : l'adresse n'est pas donnée au public
            return ""
        autres = [u for u in (depot.url, depot.onion) if u and "//127." not in u and urlsplit(u).hostname != urlsplit("//" + hote).hostname]
        return "\n".join([depot.textes["autres_adresses"], *autres]) if autres else ""

    def _liberer(self):
        """Rend la place de cet appareil et le déconnecte ; les autres appareils restent connectés."""
        depot = self.server.depot
        if not self._du_serveur():      # la machine elle-même n'occupe aucune place
            with depot.verrou_session:
                for jeton in self._jetons_session():
                    if jeton in depot.sessions:
                        depot.sessions.discard(jeton)
                        depot.rendues.add(jeton)
        fin = "=; Path=/; Max-Age=0; HttpOnly" + ("; Secure" if depot.https else "")
        self.nouveau_cookie, self.cookie_connexion = f"serena_{depot.port}{fin}", f"serena_auth_{depot.port}{fin}"
        return self._repondre(200)

    def _restreint(self) -> bool:
        """Limites de l'accès public. Par Tor : mêmes droits que sur le réseau local."""
        return self.server.depot.public and not self._par_tor()

    def _code_bon(self) -> bool:
        """Vérifie le code de la requête ; un échec est compté pour l'appareil."""
        depot, ip = self.server.depot, self.client_address[0]
        bon = secrets.compare_digest(self.headers.get("X-Code", "").encode(), depot.code.encode())
        # Boucle locale mais pas un compte de Serena : Tor ou un proxy. Compteur à part, qui expire.
        if self._boucle() and _uid_client(self.client_address[:2], self.connection.getsockname()[:2]) not in _uids_serveur():
            if depot.relais_bloque() and not self._a_une_place():   # un appareil déjà admis n'est pas puni pour les autres
                return False
            if not bon:
                depot.essais_relais.append(time.monotonic())
            return bon
        if depot.bloque(ip, self._restreint()) or not bon:
            depot.essais[ip] = depot.essais.get(ip, 0) + 1
            return False
        return True

    def _verifie(self) -> bool:
        """Vrai sans double facteur, ou si cet appareil a saisi le code reçu."""
        facteur = self.server.depot.facteur
        if facteur is None or not facteur.actif():
            return True
        nom = f"serena2f_{self.server.depot.port}="
        return facteur.reconnu(c.strip()[len(nom):] for c in self.headers.get("Cookie", "").split(";")
                               if c.strip().startswith(nom))

    def _second_code(self, taille: int):
        depot = self.server.depot
        saisi = self.rfile.read(min(taille, 64)).decode(errors="replace")
        jeton = depot.facteur.verifier(saisi) if depot.facteur else ""
        if not jeton:
            return self._repondre(401)
        self.nouveau_cookie = (f"serena2f_{depot.port}={jeton}; Path=/; Max-Age=2592000; HttpOnly; SameSite=Strict"
                               + ("; Secure" if depot.https else ""))
        self._repondre(200)
