"""Opérations longues en arrière-plan : la page reçoit aussitôt un numéro de tâche, puis demande le résultat.

La requête portant « X-Fond » est lue en entier, acquittée (202 + X-Tache), puis traitée par les mêmes méthodes
qu'avant ; leur réponse est gardée pour « /tache?id= ». La coupure de l'appareil n'arrête pas l'opération."""
from __future__ import annotations
try:
    from ..i18n import tf
except ImportError:
    from i18n import tf

import secrets
import tempfile
import json
from .reglages import BLOC

try:
    from .. import arret
except ImportError:
    import arret

FOND = ("/serena", "/maj", "/git", "/installer", "/cloner", "/ia")
GARDEES = 50                    # résultats terminés conservés
ENVOI_MAX = 1024 ** 3           # au-delà : traitement direct, comme avant


class _Taches:
    _tache = None

    def do_POST(self):
        self._tache = None
        try:
            super().do_POST()
        except arret.Arretee:
            if self._tache:
                texte = self.server.depot.textes["canal_arrete"]
                json_ = "action=maj_" in self.path      # cette page-là attend du JSON
                self._finir(409, (json.dumps({"texte": texte}) if json_ else texte).encode(),
                            "application/json" if json_ else "text/plain; charset=utf-8")
        finally:
            arret.lier(None)
            self._jetons().pop(getattr(self, "_ident", None), None)
            if self._tache:                 # sortie sans réponse : la page ne doit pas attendre sans fin
                self._finir(500, b"", "text/plain; charset=utf-8")

    def _taches(self) -> dict:
        return self.server.depot.__dict__.setdefault("taches", {})

    def _jetons(self) -> dict:
        return self.server.depot.__dict__.setdefault("jetons_arret", {})

    def _annuler(self, ident: str):
        jeton = self._jetons().get(ident)
        return self._repondre(200 if jeton and jeton.annuler() else 409)

    def _en_fond(self, taille: int) -> None:
        if taille > ENVOI_MAX:
            return
        tampon = tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024)
        reste = taille
        while reste:
            bloc = self.rfile.read(min(BLOC, reste))
            if not bloc:
                raise ConnectionError(tf("serveur_fichiers:page_srv_envoi_coupe"))
            tampon.write(bloc)
            reste -= len(bloc)
        tampon.seek(0)
        # droits calculés tant que l'appareil est connecté : ensuite la connexion ne dit plus qui il est
        du_serveur, par_tor = self._du_serveur(), self._par_tor()
        self._du_serveur, self._par_tor = lambda: du_serveur, lambda: par_tor
        taches, ident = self._taches(), secrets.token_hex(16)
        for vieux in [k for k, v in list(taches.items()) if v is not None][:-GARDEES]:
            taches.pop(vieux, None)
        taches[ident] = None
        self._annoncer(ident)
        self.rfile, self._tache, self._ident = tampon, ident, ident
        self._jetons()[ident] = jeton = arret.Jeton()
        arret.lier(jeton)

    def _annoncer(self, ident: str) -> None:
        try:
            self.send_response(202)
            self.send_header("X-Tache", ident)
            self.send_header("Content-Length", "0")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            for cookie in (self.nouveau_cookie, self.cookie_connexion):
                if cookie:
                    self.send_header("Set-Cookie", cookie)
            self.end_headers()
            self.wfile.flush()
        except OSError:
            pass                            # appareil déjà parti : l'opération a quand même lieu

    def _finir(self, statut: int, corps: bytes, type_: str) -> None:
        self._taches()[self._tache] = (statut, corps, type_)
        self._tache = None

    def _repondre(self, statut: int, corps: bytes = b"", type_="text/plain; charset=utf-8", cache="no-store"):
        if self._tache:
            return self._finir(statut, corps, type_)
        return super()._repondre(statut, corps, type_, cache)

    def _resultat(self, ident: str):
        taches = self._taches()
        if ident not in taches:
            return self._repondre(404)
        if taches[ident] is None:
            return self._annoncer(ident)
        return self._repondre(*taches[ident])
