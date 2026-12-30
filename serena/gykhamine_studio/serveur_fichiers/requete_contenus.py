"""Requêtes HTTP : méthodes _telecharger à _profil."""
from __future__ import annotations

import subprocess
import tempfile
import time
import threading
import shutil
import base64
import html
import json
import os
import secrets
import sys
from pathlib import Path
from urllib.parse import parse_qs
from urllib.parse import unquote
from urllib.parse import urlsplit
from urllib.parse import urlencode
try:
    from .. import inventaire
except ImportError:
    import inventaire
from .rendu import (_IMAGES)
from .projets import (_origine_zip, dans_projet, preparer_zip)
from .fichiers import (lister)
from .page_pont import script_pont

from .installee import CLE, MODELES, racine_modeles
from .edition import _serena
from .transcription import synthetiser


class _Contenus:
    def _telecharger(self):
        """GET /f/<zone>/<nom>?j=<jeton> : le jeton n'est donné qu'à qui a fourni le bon code (/liste)."""
        depot, url = self.server.depot, urlsplit(self.path)
        zone, _, nom = url.path[len("/f/"):].partition("/")
        nom = unquote(nom)
        jeton = parse_qs(url.query).get("j", [""])[0]
        if not secrets.compare_digest(jeton.encode(), depot.jeton(zone, nom).encode()):
            return self._repondre(403)
        dossier = depot.partages.get(zone)
        if dossier is None or nom not in {n for n, _taille in lister(dossier)}:
            return self._repondre(404)
        origine = _origine_zip(Path(dossier) / nom) if zone == "projets" and nom.endswith(".zip") else ""
        if os.path.isabs(origine) and "canal" in parse_qs(url.query):    # le ZIP part dans le canal, sans téléchargement ici
            if self._restreint() or not depot.canal:
                return self._repondre(403)
            return self._repondre(202, self._zip_vers_canal(origine, dossier, nom).encode())
        if os.path.isabs(origine):   # export d'un projet : ZIP construit à la demande
            try:
                frais = preparer_zip(origine, dossier, depot.prets)
            except OSError as exc:
                depot.sur_erreur(exc)
                return self._repondre(500, str(exc).encode("utf-8", errors="replace"))
            return self._envoyer_fichier(frais, nom)
        self._envoyer_fichier(Path(dossier) / nom, nom)

    def _zip_vers_canal(self, origine: str, dossier, nom: str, ident: str = "") -> str:
        """Zippe le projet dans un processus à part (« Arrêter » du canal le tue) et pose le ZIP dans le canal."""
        depot = self.server.depot
        canal, ident = depot.canal, ident or str(time.time_ns())
        sortie = canal.dossier / ident
        (sortie / "fichiers").mkdir(parents=True, exist_ok=True)
        etat = {"id": ident, "projet": nom[:-4], "script": nom, "etat": "cours", "code": None,
                "debut": time.strftime("%Y-%m-%d %H:%M:%S")}
        travail = Path(tempfile.mkdtemp(prefix="serena-export-", dir=depot.prets)).resolve()
        partiel = sortie / "fichiers" / ("." + nom + ".part")
        code = ("import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); "
                f"from {__package__}.projets import _copier_projet, _zipper; "
                "racine, copie, dossier, partiel = map(Path, sys.argv[2:6]); "
                "_copier_projet(racine, copie, {copie.parent, dossier}); _zipper(copie, str(partiel), sys.argv[6])")
        processus = subprocess.Popen(
            [sys.executable, "-c", code, str(Path(__file__).resolve().parents[len(__package__.split("."))]),
             str(Path(origine).resolve()), str(travail / (Path(origine).name or "projet")),
             str(Path(dossier).resolve()), str(partiel.resolve()), origine],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, start_new_session=True)

        def attendre():
            erreur = processus.communicate()[1].decode(errors="replace")[-2000:]
            fin, numero = "arrete" if processus.returncode < 0 else "echec", processus.returncode
            try:
                if numero == 0:
                    os.replace(partiel, sortie / "fichiers" / nom)
                    fin = "reussi"
                else:
                    partiel.unlink(missing_ok=True)
                canal.fermer_execution(sortie, {**etat, "etat": fin, "code": numero}, erreur)
            except OSError as exc:
                depot.sur_erreur(exc)
            finally:
                shutil.rmtree(travail, ignore_errors=True)

        canal.ouvrir_execution(sortie, etat, origine, processus.pid,
                               lambda: self._zip_vers_canal(origine, dossier, nom, ident))
        threading.Thread(target=attendre, daemon=True).start()
        return ident

    def _telecharger_projet(self):
        """GET /p?projet=&chemin=&j=<jeton> : n'importe quel fichier visible d'un projet exposé. Jamais en accès public."""
        depot = self.server.depot
        q = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
        projet, chemin = q.get("projet", ""), q.get("chemin", "")
        if self._restreint() or not secrets.compare_digest(q.get("j", "").encode(), depot.jeton("p:" + projet, chemin).encode()):
            return self._repondre(403)
        # Serena installée : le jeton n'a été donné qu'au propriétaire, par la liste des fichiers
        racine = depot.serena_racine if projet == CLE and depot.serena is not None else racine_modeles() if projet == MODELES and depot.serena is not None else depot.cibles().get(projet)
        try:
            cible = dans_projet(racine, chemin, caches=True) if racine else None
        except (OSError, ValueError):
            cible = None
        if cible is None or not cible.is_file():
            return self._repondre(404)
        self._envoyer_fichier(cible, cible.name)

    def _telecharger_canal(self):
        """GET /c?id=&nom=&j=<jeton> : un fichier rendu par un script. Jamais en accès public."""
        depot = self.server.depot
        q = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
        ident, nom = q.get("id", ""), q.get("nom", "")
        if self._restreint() or not depot.canal or not secrets.compare_digest(q.get("j", "").encode(), depot.jeton("c:" + ident, nom).encode()):
            return self._repondre(403)
        try:
            cible = depot.canal.fichier(ident, nom)
        except (OSError, ValueError):
            return self._repondre(404)
        if nom.endswith(".voix.txt"):      # parler() : la page reçoit la voix, jamais un fichier à télécharger
            try:
                cfg = (depot.ia.app.config if depot.ia else None) or _serena("database").load_config()
                son = synthetiser(cfg, cible.read_text(encoding="utf-8"))
            except (OSError, ValueError, KeyError) as exc:
                return self._repondre(422, str(exc).encode(errors="replace"))
            return self._repondre(200, son, "audio/wav")
        if "page" in q and nom.lower().endswith((".html", ".htm")):
            if "onglet" in q:      # nouvel onglet : servie ici, sans cookie, l'onglet de Serena ne change pas
                return self._page_script(cible, nom)
            return self._ouvrir_page(cible, {"id": ident, "nom": nom, "j": q["j"]})
        self._envoyer_fichier(cible, nom, "voir" in q)

    def _ouvrir_page(self, cible: Path, q: dict):
        """Retient la page à montrer et revient à « / » : la page s'affiche à l'adresse de Serena, sans nouvelle URL."""
        try:
            if cible.stat().st_size > 5_000_000:
                return self._repondre(413)
        except OSError:
            return self._repondre(404)
        depot = self.server.depot
        self.send_response(303)
        self.send_header("Location", "/")
        self.send_header("Set-Cookie", f"serena_page_{depot.port}={urlencode(q)}; Path=/; SameSite=Lax"
                                       + ("; Secure" if depot.https else ""))
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()

    def _page_ouverte(self):
        """(fichier, nom) de la page de script retenue par cet appareil, ou None (aucune, supprimée, jeton périmé)."""
        depot = self.server.depot
        prefixe = f"serena_page_{depot.port}="
        for c in self.headers.get("Cookie", "").split(";"):
            if not c.strip().startswith(prefixe) or self._restreint() or not depot.canal:
                continue
            q = {k: v[0] for k, v in parse_qs(c.strip()[len(prefixe):]).items()}
            ident, nom = q.get("id", ""), q.get("nom", "")
            if not nom.endswith(".page.html") or not secrets.compare_digest(q.get("j", "").encode(), depot.jeton("c:" + ident, nom).encode()):
                continue
            try:
                return depot.canal.fichier(ident, nom), nom
            except (OSError, ValueError):
                continue
        return None

    def _page_script(self, cible: Path, nom: str):
        """La page d'un script, sous une barre « Retour à Serena ». Son contenu est isolé (iframe sandbox) : il ne peut lire
        ni le code d'accès ni la page de Serena. La barre reste à Serena, donc le retour garde la session."""
        try:
            if cible.stat().st_size > 5_000_000:
                return self._repondre(413)
            contenu = cible.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return self._repondre(404)
        depot = self.server.depot      # cible : <exécution>/fichiers/<nom>
        droits = depot.canal.boutons(cible.parent.parent.name)
        pont = script_pont(depot.code, *droits, depot.textes["fermer"], depot.textes) if droits else ""
        photo = ""
        try:
            chemin = str((depot.utilisateur() or {}).get("photo") or "")
            if Path(chemin).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") and Path(chemin).is_file():
                depot.photo = chemin
                photo = f'<img class="p" alt="" src="/photo?j={depot.jeton("photo", chemin)}">'
        except Exception as exc:
            depot.sur_erreur(exc)
        corps = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                 f'<title>{html.escape(nom.removesuffix(".page.html"))}</title><style>:root{{color-scheme:light dark}}'
                 'html,body{margin:0;height:100%}body{display:flex;flex-direction:column;font-family:system-ui,sans-serif}'
                 'header{display:flex;align-items:center;gap:.6em;padding:.4em .8em;border-bottom:1px solid #8886}'
                 'header img{width:2.4em;height:2.4em;object-fit:contain}header b{margin-right:auto;font-size:1.15em}header .p{border-radius:50%;object-fit:cover}'
                 # logo et nom de Serena : halo bleu doux, toujours visible
                 'header img.serena{filter:drop-shadow(0 0 3px rgba(88,128,184,.85)) drop-shadow(0 0 8px rgba(88,128,184,.5))}'
                 'header b.serena{text-shadow:0 0 5px rgba(88,128,184,.85),0 0 12px rgba(88,128,184,.55)}'
                 'header a{padding:.45em .8em;border:1px solid #8886;border-radius:.6em;color:inherit;text-decoration:none;font-weight:bold}'
                 # fichiers rendus : un cadre à la largeur de la page, l'image tient dedans en entier
                 '#rendus{box-sizing:border-box;width:calc(100% - 1.6em);max-width:30em;margin:.5em auto;padding:.5em;max-height:45vh;overflow:auto;flex:none;border:1px solid #8886;border-radius:.6em}'
                 '#rendus:empty{display:none}'
                 # bouton « Fermer » et liens de téléchargement : même dessin que les boutons des pages (style.css)
                 '#rendus button,#rendus a{box-sizing:border-box;display:block;width:fit-content;max-width:100%;margin:.4em auto;padding:.3em .7em;font:inherit;font-size:.82em;'
                 'color:inherit;text-decoration:none;text-align:center;overflow-wrap:anywhere;cursor:pointer;border:1.5px solid rgba(88,128,184,.75);border-radius:.5em;'
                 'background:linear-gradient(135deg,rgba(88,128,184,.30),rgba(88,128,184,.12));box-shadow:0 2px 8px rgba(88,128,184,.22)}'
                 '#rendus button:active,#rendus a:active{background:rgba(88,128,184,.45)}'
                 # « Fermer » reste en haut à droite du cadre pendant qu'on le fait défiler
                 '#rendus button{position:sticky;top:0;z-index:1;margin:0 0 0 auto;background:linear-gradient(135deg,rgba(88,128,184,.30),rgba(88,128,184,.12)),Canvas}'
                 '#rendus img,#rendus video,#rendus audio{display:block;max-width:100%;margin:.4em auto}#rendus img,#rendus video{max-height:30vh;object-fit:contain}#rendus audio{width:100%}'
                 'iframe{flex:1;border:0;width:100%;background:#fff}</style></head><body>'
                 f'<header><img class="serena" src="/logo.png" alt=""><b class="serena">Serena</b><a href="/" onclick="document.cookie=\'serena_page_{self.server.depot.port}=; Path=/; Max-Age=0\'">&#8592; {html.escape(self.server.depot.textes["page_retour"])}</a>{photo}</header>'
                 f'<iframe sandbox="allow-scripts allow-forms allow-popups allow-modals allow-downloads" srcdoc="{html.escape(contenu)}"></iframe><div id="rendus"></div>{pont}</body></html>')
        if "data-serena-entete" in contenu:      # la page a son propre en-tête : pas de seconde barre
            debut = corps.index('<header>'); fin = corps.index('</header>') + len('</header>')
            # à la place de la barre, avant l'iframe : son écouteur doit exister quand la page demande son en-tête
            corps = corps[:debut] + self._entete_page() + corps[fin:]
        self._repondre(200, corps.encode(errors="replace"), "text/html; charset=utf-8")

    def _entete_page(self) -> str:
        """Répond à l'en-tête d'une page isolée : photo (intégrée, l'iframe n'a pas la session), prénom, et retour."""
        depot = self.server.depot
        infos = {"serena": "entete", "prenom": "", "profession": "", "photo": "", "retour": depot.textes["page_retour"]}
        try:
            u = depot.utilisateur() or {}
            infos["prenom"] = str(u.get("prenom") or u.get("nom") or u.get("compte") or "")
            infos["profession"] = str(u.get("profession") or "")
            chemin = Path(str(u.get("photo") or ""))
            genre = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".webp": "webp"}.get(chemin.suffix.lower())
            if genre and chemin.is_file():
                infos["photo"] = f"data:image/{genre};base64," + base64.b64encode(chemin.read_bytes()).decode()
        except Exception as exc:
            depot.sur_erreur(exc)
        return ('<script>addEventListener("message",e=>{const f=document.querySelector("iframe");'
                'if(e.source!==f.contentWindow)return;const s=(e.data||{}).serena;'
                f'if(s==="entete")f.contentWindow.postMessage({json.dumps(infos).replace("<", chr(92) + "u003c")},"*");'
                f'if(s==="retour"){{document.cookie="serena_page_{depot.port}=; Path=/; Max-Age=0";location.href="/"}}}})</script>')

    def _push(self, taille: int, action: str):
        """Abonnement d'un navigateur aux notifications de fin de script. Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or not depot.push or taille > 10_000:
            self._vider(taille)
            return self._repondre(409, depot.textes["fp_refuse"].encode())
        try:
            corps = self.rfile.read(taille)
            if action == "abonner":
                depot.push.abonner(json.loads(corps), depot.code)
            elif action == "retirer":
                depot.push.retirer(json.loads(corps)["endpoint"])
            donnees = {"cle": depot.push.cle_publique()}
        except (OSError, ValueError, KeyError, TypeError) as exc:
            return self._repondre(422, str(exc).encode())
        self._repondre(200, json.dumps(donnees).encode(), "application/json")

    def _inventaire(self, q: dict):
        """Listes des modules, paquets et commandes. Comme le canal : jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or not depot.canal:
            return self._repondre(409, depot.textes["fp_refuse"].encode())
        dossier, action = depot.dossier_inventaire, q.get("action", "")
        donnees = {}
        if action == "chercher":
            donnees["resultats"] = inventaire.chercher(dossier, q.get("q", "")[:100], q.get("liste") or None)
        else:
            if action == "generer":      # l'interpréteur est celui du projet choisi, comme pour ses scripts
                racine = depot.cibles().get(q.get("projet", ""))
                donnees["erreurs"] = inventaire.generer(dossier, depot.canal.python(racine) if racine else sys.executable)
            donnees["listes"] = {cle: {**l, "url": f"/i?liste={cle}&j={depot.jeton('i', cle)}",
                                       "taille": (dossier / inventaire.FICHIERS[cle]).stat().st_size}
                                 for cle, l in inventaire.etat(dossier).items()}
        self._repondre(200, json.dumps(donnees).encode(), "application/json")

    def _logo(self):
        depot, q = self.server.depot, {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
        nom = q.get("nom", "")
        if self._restreint() or not depot.canal or not secrets.compare_digest(q.get("j", "").encode(), depot.jeton("l", nom).encode()):
            return self._repondre(403)
        try:
            logo = depot.canal.fiche(nom)["logo"]
            if logo is None:
                return self._repondre(404)
            self._repondre(200, logo.read_bytes(), _IMAGES[logo.suffix])
        except (OSError, ValueError, KeyError):
            self._repondre(404)

    def _telecharger_inventaire(self):
        depot, q = self.server.depot, {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
        cle = q.get("liste", "")
        if (self._restreint() or not depot.canal or cle not in inventaire.FICHIERS
                or not secrets.compare_digest(q.get("j", "").encode(), depot.jeton("i", cle).encode())):
            return self._repondre(403)
        chemin = depot.dossier_inventaire / inventaire.FICHIERS[cle]
        if not chemin.is_file():
            return self._repondre(404)
        self._envoyer_fichier(chemin, chemin.name)

    def _langue(self, taille: int, code: str):
        """Change la langue de Serena depuis « Mon profil », sans toucher à celle du système. Jamais en accès public."""
        depot = self.server.depot
        self._vider(taille)
        if self._restreint() or not depot.langue or code not in ("auto", *depot.langue[0]()[1]):
            return self._repondre(409, depot.textes["profil_refus"].encode())
        depot.langue[1](code)
        depot.rafraichir_textes()
        return self._repondre(200, b"{}", "application/json")

    def _profil(self, taille: int, action: str):
        """Lit ou modifie « Mon profil ». Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or not depot.profil or taille > (5 * 1024 * 1024 if action == "photo" else 100_000):
            self._vider(taille)
            return self._repondre(409, depot.textes["profil_refus"].encode())
        try:
            p = depot.profil(action, self.rfile.read(taille))
        except (ValueError, OSError):
            return self._repondre(422, depot.textes["profil_refus"].encode())
        chemin = p.pop("photo", "")
        if chemin and os.path.isfile(chemin):
            depot.photo = chemin
            p["photo"] = f"/photo?j={depot.jeton('photo', chemin)}&t={os.stat(chemin).st_mtime_ns}"
        return self._repondre(200, json.dumps(p).encode(), "application/json")
