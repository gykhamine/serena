"""Requêtes HTTP : méthodes _envoyer_fichier à do_POST."""
from __future__ import annotations
try:
    from ..i18n import tf
except ImportError:
    from i18n import tf

import html
import json
import os
import re
import secrets
import shutil
import tempfile
import time
from pathlib import Path
from urllib.parse import parse_qs
from urllib.parse import quote
from urllib.parse import unquote
from urllib.parse import urlsplit
try:
    from .. import certificat_ssl
except ImportError:
    import certificat_ssl
from .reglages import (BLOC, ICONE, LOGO, MARGE_DISQUE, SERVICE_NOTIF)
from .rendu import (_IMAGES, _type_lecture)
from .fichiers import (_reserver, avec_extension, nom_sur, rendre_au_proprietaire)
from .requete_taches import FOND


class _Routes:
    def _suivre(self, texte: str):
        """Une ligne par étape d'un téléchargement (/f/) : terminal et journal. Jamais le jeton du lien."""
        url = urlsplit(self.path)
        if not url.path.startswith("/f/"):
            return
        try:
            self.server.depot.sur_journal(
                tf("serveur_fichiers:page_srv_dl", unquote(url.path[3:]), self.client_address[0], texte, self.headers.get("User-Agent", "?")[-90:]))
        except Exception as exc:
            self.server.depot.sur_erreur(exc)

    def send_response(self, code, message=None):
        super().send_response(code, message)
        self._suivre(tf("serveur_fichiers:page_srv_dl_reponse", code, self.headers.get("Range", "-")))

    def _envoyer_fichier(self, chemin: Path, nom: str, voir: bool = False):
        try:
            fichier = os.fdopen(os.open(chemin, os.O_RDONLY | os.O_NOFOLLOW), "rb")
        except OSError:
            return self._repondre(404)
        with fichier:
            infos = os.fstat(fichier.fileno())
            total = infos.st_size
            marque = f'"{total:x}-{infos.st_mtime_ns:x}"'   # le même fichier : une reprise recolle les bons morceaux
            type_, premier, dernier, statut = "application/octet-stream", 0, total - 1, 200
            if voir:
                type_ = _type_lecture(nom, fichier.read(4096))
            # par morceaux : lecteurs audio et vidéo, et reprise d'un téléchargement suspendu ou coupé
            if self.headers.get("If-Range", marque) == marque:
                plage = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
                if plage and any(plage.groups()):
                    a, b = plage.groups()
                    premier = int(a) if a else max(0, total - int(b))
                    dernier = min(int(b), total - 1) if a and b else total - 1
                    if premier > dernier:
                        return self._repondre(416)
                    statut = 206
            self.send_response(statut)
            self.send_header("Content-Type", type_)
            self.send_header("Content-Length", str(dernier - premier + 1))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("ETag", marque)
            if statut == 206:
                self.send_header("Content-Range", f"bytes {premier}-{dernier}/{total}")
            if voir:
                if type_ == "image/svg+xml":        # un SVG peut porter du script : isolé de la page
                    self.send_header("Content-Security-Policy", "sandbox")
            self.send_header("Content-Disposition", ("inline" if voir and type_ != "application/octet-stream" else "attachment")
                             + "; filename*=UTF-8''" + quote(nom, safe=""))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            fichier.seek(premier)
            reste = dernier - premier + 1
            a_envoyer, debut = reste, time.monotonic()
            try:
                while reste > 0:
                    bloc = fichier.read(min(BLOC, reste))
                    if not bloc:
                        break
                    self.wfile.write(bloc)
                    reste -= len(bloc)
                self.wfile.flush()
            except OSError as exc:
                self._suivre(tf("serveur_fichiers:page_srv_dl_coupe", a_envoyer - reste, a_envoyer, f"{time.monotonic() - debut:.1f}", f"{type(exc).__name__} {exc}"))
                self.close_connection = True
                return
            self._suivre(tf("serveur_fichiers:page_srv_dl_fini" if not reste else "serveur_fichiers:page_srv_dl_incomplet",
                            a_envoyer - reste, a_envoyer, f"{time.monotonic() - debut:.1f}"))

    def do_GET(self):
        if not self._local():
            return self._repondre(403)
        if self._est_llama():
            return self._vers_llama()
        if urlsplit(self.path).path not in ("/", "/logo.png", "/icone.png", "/favicon.ico", "/sw.js", "/ac.crt") and self._occupe():   # lien recopié sur un autre appareil
            return self._repondre(423)
        if (urlsplit(self.path).path.startswith("/f/") or urlsplit(self.path).path in ("/p", "/c")) and not self._verifie():
            return self._repondre(403)
        if urlsplit(self.path).path.startswith("/f/"):
            return self._telecharger()
        if urlsplit(self.path).path == "/p":
            return self._telecharger_projet()
        if urlsplit(self.path).path == "/c":
            return self._telecharger_canal()
        if urlsplit(self.path).path == "/l":
            return self._logo()
        if urlsplit(self.path).path == "/i":
            return self._telecharger_inventaire()
        if urlsplit(self.path).path in ("/logo.png", "/icone.png", "/favicon.ico"):
            # la version 192 px (48 Ko au lieu de 1,2 Mo), gardée un jour par le navigateur
            image = ICONE if ICONE.is_file() else LOGO
            if image.is_file():
                return self._repondre(200, image.read_bytes(), "image/png", cache="max-age=86400")
        if urlsplit(self.path).path == "/sw.js":      # service worker des notifications du log
            return self._repondre(200, SERVICE_NOTIF, "text/javascript; charset=utf-8")
        if urlsplit(self.path).path == "/ac.crt":     # autorité à installer sur le téléphone (certificat public, sans clé)
            ac = certificat_ssl.certificat_autorite(certificat_ssl.CERT)
            return self._repondre(200, ac, "application/x-x509-ca-cert") if ac else self._repondre(404)
        if urlsplit(self.path).path == "/photo":
            depot, jeton = self.server.depot, parse_qs(urlsplit(self.path).query).get("j", [""])[0]
            chemin = depot.photo
            if self._restreint() or not chemin or not secrets.compare_digest(jeton.encode(), depot.jeton("photo", chemin).encode()):
                return self._repondre(403)
            try:
                return self._repondre(200, Path(chemin).read_bytes(), _IMAGES[Path(chemin).suffix.lower()])
            except OSError:
                return self._repondre(404)
        if urlsplit(self.path).path == "/appli":
            return self._ouvrir_appli()
        if urlsplit(self.path).path != "/":
            return self._repondre(404)
        depot = self.server.depot
        if not self._connecte():      # rien du serveur avant la connexion : ni noms de projets, ni onglets
            return self._repondre(200, depot.page_connexion().encode(), "text/html; charset=utf-8")
        if appli := self._appli_ouverte():      # Agent GY en plein écran
            return self._page_appli(appli)
        if ouverte := self._page_ouverte():      # redirection interne : même adresse, contenu de la page du script
            return self._page_script(*ouverte)
        page = depot.page(self._restreint()).replace('id="c" ', f'id="c" value="{html.escape(depot.code)}" ', 1)
        self._repondre(200, page.encode(), "text/html; charset=utf-8")

    def do_POST(self):
        self._post()

    def _post(self):
        depot = self.server.depot
        url = urlsplit(self.path)
        if not self._local():
            return self._repondre(403)
        if self._est_llama():
            return self._vers_llama()
        if url.path == "/actif":
            return self._activite(url.query == "geste=1")
        if url.path == "/connexion":
            if self._occupe():
                return self._repondre(423, depot.textes["occupe"].encode())
            if not self._code_bon():
                return self._repondre(403, depot.textes["refus"].encode())
            if not self._verifie():
                try:
                    depot.facteur.demander()
                except Exception as exc:
                    depot.sur_erreur(exc)
                    return self._repondre(503, depot.textes["otp_envoi"].encode())
                return self._repondre(428)
            if not self._prendre_session():
                return self._repondre(423, depot.textes["occupe"].encode())
            self.cookie_connexion = (f"serena_auth_{depot.port}={depot.jeton('connexion', depot.code)}; Path=/; Max-Age=2592000; HttpOnly; SameSite=Lax"
                                     + ("; Secure" if depot.https else ""))
            depot.sur_connexion()
            return self._repondre(200, self._autres_adresses().encode())
        if url.path == "/liste":
            if self._occupe():
                return self._repondre(423, depot.textes["occupe"].encode())
            if not self._code_bon():
                return self._repondre(403)
            if not self._verifie():
                try:
                    depot.facteur.demander()
                except Exception as exc:
                    depot.sur_erreur(exc)
                    return self._repondre(503, depot.textes["otp_envoi"].encode())
                return self._repondre(428)
            if not self._prendre_session():
                return self._repondre(423, depot.textes["occupe"].encode())
            depot.sur_connexion()
            depot.exposer_projets(attente=5)      # projet ajouté depuis le démarrage
            contenu = depot.contenu()
            if not self._restreint():
                try:
                    u = depot.utilisateur()
                    if u:
                        u = dict(u)
                        chemin = str(u.pop("photo", "") or "")
                        if Path(chemin).suffix.lower() in _IMAGES and os.path.isfile(chemin):
                            depot.photo = chemin
                            u["photo"] = f"/photo?j={depot.jeton('photo', chemin)}"
                    contenu["utilisateur"] = u
                except Exception as exc:
                    depot.sur_erreur(exc)
            return self._repondre(200, json.dumps(contenu).encode(), "application/json")
        if url.path not in ("/push", "/inventaire", "/envoi", "/maj", "/comparer", "/git", "/serena", "/hub", "/ia", "/installer", "/creer", "/cloner", "/colorer", "/completer", "/fichiers", "/lire", "/ecrire", "/nocode", "/nb", "/memoire", "/otp", "/executer", "/canal", "/competences", "/langue", "/profil", "/systeme", "/comptes", "/gestion", "/superadmin", "/services", "/ops", "/liberer", "/blackops", "/agentgy", "/serveurs", "/tache", "/transcrire", "/modele"):
            return self._repondre(404)
        try:
            taille = int(self.headers.get("Content-Length", ""))
            if taille < 0:
                raise ValueError
        except ValueError:
            return self._repondre(411)
        if self._occupe():      # avant le code : un autre appareil n'apprend même pas s'il est juste
            self._vider(taille)
            return self._repondre(423, depot.textes["occupe"].encode())
        if not self._code_bon():
            self._vider(taille)
            return self._repondre(403)
        if url.path == "/otp":      # avant la session : le code seul ne doit pas la réserver
            return self._second_code(taille)
        if not self._verifie():
            self._vider(taille)
            return self._repondre(428)
        if url.path == "/liberer":      # ici l'appareil détient la session (ou personne ne la détient)
            self._vider(taille)
            return self._liberer()
        if not self._prendre_session():
            self._vider(taille)
            return self._repondre(423, depot.textes["occupe"].encode())
        if url.path == "/tache":
            self._vider(taille)
            q = parse_qs(url.query)
            return (self._annuler if q.get("annuler") else self._resultat)(q.get("id", [""])[0])
        if url.path in FOND and self.headers.get("X-Fond"):
            self._en_fond(taille)
        if url.path == "/systeme":
            self._vider(taille)
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            if q.get("action", "").startswith("fermer_") or q.get("action") == "veille":
                return self._agir_systeme(q)
            return self._systeme(q.get("action") == "batterie")
        if url.path == "/langue":
            return self._langue(taille, parse_qs(url.query).get("code", [""])[0])
        if url.path == "/profil":
            return self._profil(taille, parse_qs(url.query).get("action", [""])[0])
        if url.path == "/memoire":
            return self._memoriser(taille)
        if url.path == "/push":
            return self._push(taille, parse_qs(url.query).get("action", [""])[0])
        if url.path == "/inventaire":
            self._vider(taille)
            return self._inventaire({k: v[0] for k, v in parse_qs(url.query).items()})
        if url.path == "/gestion":
            return self._gestion(taille, parse_qs(url.query).get("action", [""])[0])
        if url.path == "/ops":
            return self._ops(taille)
        if url.path == "/services":
            return self._services(taille)
        if url.path == "/superadmin":
            return self._superadmin(taille)
        if url.path == "/comptes":
            return self._comptes(taille, parse_qs(url.query).get("action", [""])[0])
        if url.path in ("/executer", "/canal", "/competences"):
            return self._canal(url.path, taille, {k: v[0] for k, v in parse_qs(url.query).items()})
        if url.path == "/nb":
            return self._carnet(taille, {k: v[0] for k, v in parse_qs(url.query).items()})
        if url.path == "/nocode":
            return self._nocode(taille, {k: v[0] for k, v in parse_qs(url.query).items()})
        if url.path in ("/fichiers", "/lire", "/ecrire"):
            return self._fichier_projet(url.path, taille, {k: v[0] for k, v in parse_qs(url.query).items()})
        if url.path == "/git":
            q = parse_qs(url.query)
            return self._git(taille, q.get("action", [""])[0], q.get("projet", [""])[0])
        if url.path == "/cloner":
            return self._cloner(taille)
        if url.path == "/serena":
            q = parse_qs(url.query)
            return self._serena(q.get("action", [""])[0], q.get("source", [""])[0], taille)
        if url.path == "/hub":
            return self._hub(taille, parse_qs(url.query).get("action", [""])[0])
        if url.path == "/blackops":
            return self._blackops(taille)
        if url.path == "/agentgy":
            return self._blackops(taille, "agentgy")
        if url.path == "/serveurs":
            return self._blackops(taille, "serveurs")
        if url.path == "/ia":
            return self._ia(taille)
        if url.path == "/modele":
            q = parse_qs(url.query)
            return self._modele(taille, q.get("nom", [""])[0], q.get("dossier", [""])[0], {k: v[0] for k, v in q.items()})
        if url.path == "/transcrire":
            return self._transcrire(taille)
        if url.path == "/completer":
            return self._completer(taille, {k: v[0] for k, v in parse_qs(url.query).items()})
        if url.path == "/colorer":
            return self._apercu(taille, parse_qs(url.query).get("nom", [""])[0])
        if url.path == "/creer":
            self._vider(taille)
            return self._creer({k: v[0].strip() for k, v in parse_qs(url.query).items()})
        if url.path == "/installer":
            q = parse_qs(url.query)
            return self._installer(taille, q.get("nom", [""])[0], q.get("impose", [""])[0] == "1",
                                   q.get("projet", [""])[0], q.get("dans", [""])[0])
        if url.path == "/comparer":
            return self._comparer(taille, parse_qs(url.query).get("projet", [""])[0])
        if url.path == "/maj":
            q = parse_qs(url.query)
            return self._mettre_a_jour(taille, q.get("projet", [""])[0], q.get("jeton", [""])[0], q.get("examen", [""])[0] == "1",
                                        q.get("beta", [""])[0])
        temp = None
        try:
            if shutil.disk_usage(depot.dossier).free < taille + MARGE_DISQUE:
                self._vider(taille)
                return self._repondre(507)
            fd, temp = tempfile.mkstemp(prefix=".envoi-", suffix=".part", dir=depot.dossier)
            with os.fdopen(fd, "wb") as sortie:
                reste = taille
                while reste:
                    bloc = self.rfile.read(min(BLOC, reste))
                    if not bloc:
                        raise ConnectionError(tf("serveur_fichiers:page_srv_envoi_coupe"))
                    sortie.write(bloc)
                    reste -= len(bloc)
            q = parse_qs(url.query)
            cible = _reserver(depot.dossier, nom_sur(avec_extension(q.get("nom", [""])[0], q.get("ext", [""])[0])))
            os.chmod(temp, 0o644)
            rendre_au_proprietaire(temp, depot.dossier)
            os.replace(temp, cible)
            temp = None
            depot.sur_recu(cible)
            self._repondre(200)
        except Exception as exc:
            depot.sur_erreur(exc)
            try:
                self._repondre(500)
            except OSError:
                pass  # l'appareil a déjà coupé la connexion
        finally:
            if temp and os.path.exists(temp):
                os.unlink(temp)
