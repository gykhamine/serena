"""Requêtes HTTP : méthodes _telecharger à _profil."""
from __future__ import annotations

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
from .projets import (_origine_zip, _zip_en_cache, dans_projet)
from .fichiers import (lister)
from .page_pont import script_pont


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
        if os.path.isabs(origine):   # export d'un projet : ZIP construit maintenant (ou repris du cache)
            try:
                frais = _zip_en_cache(origine, dossier)
            except OSError as exc:
                depot.sur_erreur(exc)
                return self._repondre(500, str(exc).encode("utf-8", errors="replace"))
            return self._envoyer_fichier(frais, nom)
        self._envoyer_fichier(Path(dossier) / nom, nom)

    def _telecharger_projet(self):
        """GET /p?projet=&chemin=&j=<jeton> : n'importe quel fichier visible d'un projet exposé. Jamais en accès public."""
        depot = self.server.depot
        q = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
        projet, chemin = q.get("projet", ""), q.get("chemin", "")
        if self._restreint() or not secrets.compare_digest(q.get("j", "").encode(), depot.jeton("p:" + projet, chemin).encode()):
            return self._repondre(403)
        racine = depot.cibles().get(projet)
        try:
            cible = dans_projet(racine, chemin) if racine else None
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
        if "page" in q and nom.endswith(".page.html"):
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
        pont = script_pont(depot.code, *droits) if droits else ""
        corps = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                 f'<title>{html.escape(nom.removesuffix(".page.html"))}</title><style>:root{{color-scheme:light dark}}'
                 'html,body{margin:0;height:100%}body{display:flex;flex-direction:column;font-family:system-ui,sans-serif}'
                 'a{padding:.8em 1em;border-bottom:1px solid #8886;color:inherit;text-decoration:none;font-weight:bold}'
                 '#rendus a{display:block}'
                 'iframe{flex:1;border:0;width:100%;background:#fff}</style></head><body>'
                 f'<a href="/" onclick="document.cookie=\'serena_page_{self.server.depot.port}=; Path=/; Max-Age=0\'">&#8592; {html.escape(self.server.depot.textes["page_retour"])}</a>'
                 f'<iframe sandbox="allow-scripts allow-forms allow-popups allow-modals" srcdoc="{html.escape(contenu)}"></iframe><div id="rendus"></div>{pont}</body></html>')
        self._repondre(200, corps.encode(errors="replace"), "text/html; charset=utf-8")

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
