"""Serveur de fichiers — Serena.

Un appareil du réseau local (téléphone, autre PC) ouvre la page : il envoie des fichiers (ils arrivent dans le dossier choisi)
et télécharge ce que Serena met à disposition : les fichiers du bac et les projets exportés en ZIP.
Sans GTK ni dépendance : http.server (sockets) de la bibliothèque standard.
Sécurité : réseau local seulement, code à 6 chiffres, jamais d'écrasement, jamais de fichier caché créé.
"""
from __future__ import annotations

import hashlib
import hmac
import html
import ipaddress
import json
import os
import re
import secrets
import shutil
import socket
import ssl
import stat
import sys
import tempfile
import threading
import unicodedata
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

PORT = 8899
ESSAIS_TOTAL = 100         # accès public : au-delà, plus aucun envoi (nouveau code au redémarrage)
CONNEXIONS_MAX = 16
LOGO = Path(__file__).resolve().parent / "icon" / "serena_logo.png"
ESSAIS_MAX = 10            # codes faux avant blocage d'un appareil (jusqu'à l'arrêt du serveur)
BLOC = 256 * 1024
MARGE_DISQUE = 200 * 1024 * 1024

TEXTES = {"titre": "Envoyer des fichiers", "code": "Code affiché sur l'ordinateur", "choisir": "Fichiers",
          "envoyer": "Envoyer", "recu": "Reçu", "refus": "Code refusé", "echec": "Échec", "destination": "Destination",
          "telecharger": "À télécharger", "afficher": "Afficher la liste", "projets": "Projets", "bac": "Fichiers",
          "vide": "Rien à télécharger"}
ZONES = ("projets", "bac")     # ce qui se télécharge : un dossier par zone
# À la racine du projet : un chemin par ligne, relatif au projet, à ne pas exporter (le fichier lui-même ne l'est jamais).
FICHIER_EXCLUSIONS = "serena_excludes.txt"


def adresse_locale() -> str:
    """Adresse de ce PC sur le réseau local (aucun paquet envoyé)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


# mêmes fichiers que « Générer SSL » (Gunicorn, Uvicorn, Nginx)
CERTIFICAT_SERENA, CLE_SERENA = "/etc/pki/nginx/server.crt", "/etc/pki/nginx/private/server.key"


def chemins_certificat(cfg: dict) -> tuple[str, str] | None:
    """Certificat et clé déjà utilisés par les serveurs Django ; None s'ils n'ont pas été générés."""
    crt = cfg.get("gunicorn_ssl_cert_path") or CERTIFICAT_SERENA
    cle = cfg.get("gunicorn_ssl_key_path") or CLE_SERENA
    for chemin in (crt, cle):
        try:
            os.stat(chemin)
        except PermissionError:
            pass              # dossier réservé à root : le fichier sera lu avec les droits
        except OSError:
            return None
    return crt, cle


def contexte_tls(crt: str, cle: str, lire_protege) -> ssl.SSLContext:
    """Charge la paire telle quelle. Si elle est réservée à root, `lire_protege(chemin) -> bytes` la lit, et la copie
    privée (0600) est effacée dès le chargement : aucune clé n'est créée ni conservée."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    try:
        ctx.load_cert_chain(crt, cle, password=lambda: "")
        return ctx
    except PermissionError:
        pass
    with tempfile.TemporaryDirectory(prefix="serena-tls-") as d:
        copies = []
        for nom, chemin in (("c.crt", crt), ("c.key", cle)):
            copie = os.path.join(d, nom)
            with os.fdopen(os.open(copie, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as f:
                f.write(lire_protege(chemin))
            copies.append(copie)
        ctx.load_cert_chain(*copies, password=lambda: "")
    return ctx


def dossier_personnel(utilisateur: str | None = None) -> Path:
    """Dossier personnel (~) de l'UTILISATEUR, jamais /root quand l'application tourne en root. `utilisateur` : celui de la session
    graphique ; inconnu, on prend le premier compte ordinaire connecté (/run/user/<uid>)."""
    if os.geteuid() != 0:
        return Path.home()
    import pwd
    try:
        if utilisateur:
            return Path(pwd.getpwnam(utilisateur).pw_dir)
        for uid in sorted(int(p.name) for p in Path("/run/user").iterdir() if p.name.isdigit()):
            if uid >= 1000:
                return Path(pwd.getpwuid(uid).pw_dir)
    except (KeyError, OSError):
        pass
    return Path.home()


def rendre_au_proprietaire(chemin, dossier) -> None:
    """Créé par root : `chemin` est donné au propriétaire de `dossier`, qui peut alors l'ouvrir, le modifier et le supprimer."""
    if os.geteuid() != 0:
        return
    try:
        s = os.stat(dossier)
        os.chown(chemin, s.st_uid, s.st_gid, follow_symlinks=False)
    except OSError:
        pass   # clé FAT, partage sans droits Unix


def telechargements(personnel: Path) -> Path:
    """Dossier des téléchargements de CET utilisateur (son user-dirs.dirs : « Téléchargements » en français), créé au besoin."""
    try:
        conf = (personnel / ".config" / "user-dirs.dirs").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        conf = ""
    m = re.search(r'^XDG_DOWNLOAD_DIR="(.+)"', conf, re.M)
    d = Path(m.group(1).replace("$HOME", str(personnel))) if m else None
    if d is None or not d.is_absolute() or d == personnel:
        d = next((p for n in ("Téléchargements", "Downloads") if (p := personnel / n).is_dir()), personnel / "Downloads")
    if not d.is_dir():
        d.mkdir(parents=True, exist_ok=True)
        rendre_au_proprietaire(d, d.parent)
    return d


def nom_sur(nom: str) -> str:
    """Nom de fichier sans chemin, sans caractère de contrôle, jamais caché (« .bashrc » devient « bashrc »)."""
    nom = unicodedata.normalize("NFC", nom or "").replace("\\", "/").rsplit("/", 1)[-1]
    nom = "".join(c for c in nom if c.isprintable()).strip().lstrip(". ")
    if not nom:
        return "fichier"
    base, ext = os.path.splitext(nom)
    ext = ext.encode()[:20].decode(errors="ignore")
    return base.encode()[:200].decode(errors="ignore") + ext


def _reserver(dossier: Path, nom: str) -> Path:
    base, ext = os.path.splitext(nom)
    n = 1
    while True:
        cible = dossier / (nom if n == 1 else f"{base} ({n}){ext}")
        try:
            os.close(os.open(cible, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644))
            return cible
        except FileExistsError:
            n += 1


def lister(dossier) -> list[tuple[str, int]]:
    """(nom, taille) des fichiers téléchargeables d'un dossier : fichiers ordinaires, ni cachés ni liens."""
    trouves = []
    try:
        with os.scandir(dossier) as entrees:
            for e in entrees:
                if not e.name.startswith(".") and e.is_file(follow_symlinks=False):
                    trouves.append((e.name, e.stat(follow_symlinks=False).st_size))
    except OSError:
        return []
    return sorted(trouves, key=lambda x: x[0].lower())


def preparer_partage(dossier) -> Path:
    """Crée le dossier d'une zone ; créé par root, il revient au propriétaire du dossier qui le contient."""
    d = Path(dossier)
    d.mkdir(parents=True, exist_ok=True)
    for chemin in (d.parent, d):
        rendre_au_proprietaire(chemin, chemin.parent)
    return d


def ajouter_au_bac(source, bac) -> Path:
    """Copie un fichier dans le bac (jamais d'écrasement) et renvoie la copie."""
    source, bac = Path(source), preparer_partage(bac)
    if not source.is_file():
        raise FileNotFoundError(str(source))
    if shutil.disk_usage(bac).free < source.stat().st_size + MARGE_DISQUE:
        raise OSError(28, os.strerror(28), str(bac))
    fd, temp = tempfile.mkstemp(prefix=".ajout-", suffix=".part", dir=bac)
    os.close(fd)
    try:
        shutil.copyfile(source, temp)
        cible = _reserver(bac, nom_sur(source.name))
        os.chmod(temp, 0o644)
        rendre_au_proprietaire(temp, bac)
        os.replace(temp, cible)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return cible


def _origine_zip(chemin: Path) -> str:
    """Dossier du projet dont ce ZIP est l'export (inscrit en commentaire), sinon chaîne vide."""
    try:
        with zipfile.ZipFile(chemin) as z:
            return z.comment.decode("utf-8", errors="replace")
    except (OSError, zipfile.BadZipFile):
        return ""


def lire_exclusions(racine) -> set[str]:
    """Chemins à ne pas exporter, relatifs au projet : ceux de serena_excludes.txt, et ce fichier. Lignes vides et « # » ignorées.
    Un fichier présent mais illisible fait échouer l'export : ce qu'il protège ne doit pas partir."""
    exclus = {FICHIER_EXCLUSIONS}
    liste = Path(racine) / FICHIER_EXCLUSIONS
    if not liste.is_file():
        return exclus
    for ligne in liste.read_text(encoding="utf-8-sig", errors="surrogateescape").splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#"):
            continue
        chemin = os.path.normpath(ligne.replace("\\", "/").lstrip("/"))   # « ./a », « /a » et « a/ » désignent a
        if chemin != ".":
            exclus.add(chemin)
    return exclus


def _copier_projet(racine: Path, copie: Path, interdits: set[Path]) -> None:
    """Copie tout le projet dans `copie`, sans les exclusions. Les liens symboliques restent des liens (jamais suivis).
    `interdits` : les dossiers de l'export lui-même, s'ils se trouvent dans le projet."""
    exclus = lire_exclusions(racine)

    def ignorer(courant, noms):
        ecartes = set()
        for n in noms:
            chemin = Path(courant, n)
            mode = chemin.lstat().st_mode
            if (chemin.relative_to(racine).as_posix() in exclus or chemin in interdits
                    or not (stat.S_ISREG(mode) or stat.S_ISDIR(mode) or stat.S_ISLNK(mode))):   # socket, tube : rien à copier
                ecartes.add(n)
        return ecartes

    def copier(source, cible):
        if shutil.disk_usage(copie.parent).free < os.path.getsize(source) + MARGE_DISQUE:
            raise OSError(28, os.strerror(28), str(copie.parent))
        return shutil.copy2(source, cible)

    try:
        shutil.copytree(racine, copie, symlinks=True, ignore=ignorer, copy_function=copier)
    except shutil.Error as exc:      # un projet incomplet n'est pas livré
        source, _cible, motif = exc.args[0][0]
        raise OSError(f"{source} : {motif} ({len(exc.args[0])} fichier(s) non copié(s))") from exc


def _zipper(copie: Path, sortie: str, origine: str) -> None:
    """Zippe tout le contenu de `copie`, dossiers vides et liens symboliques compris, sous le nom du projet."""
    with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
        z.comment = origine.encode("utf-8", errors="replace")
        for courant, sous, fichiers in os.walk(copie):
            sous.sort()
            for n in [*sous, *sorted(fichiers)]:
                chemin = Path(courant, n)
                nom = chemin.relative_to(copie.parent).as_posix()
                if chemin.is_symlink():
                    info = zipfile.ZipInfo(nom)
                    info.create_system = 3      # Unix : « unzip » recrée le lien
                    info.external_attr = (stat.S_IFLNK | 0o777) << 16
                    z.writestr(info, os.readlink(chemin))
                else:
                    z.write(chemin, nom)


def exporter_projet(racine, dossier) -> Path:
    """Copie le projet dans un dossier temporaire sans les exclusions, le zippe dans `dossier` (<nom>.zip), puis efface la copie.
    Réexporter un projet remplace son ancien ZIP ; un autre projet de même nom reçoit « <nom> (2).zip »."""
    racine, dossier = Path(racine).resolve(), preparer_partage(dossier).resolve()
    if not racine.is_dir():
        raise NotADirectoryError(str(racine))
    nom, origine = nom_sur(racine.name), str(racine)
    fd, temp = tempfile.mkstemp(prefix=".export-", suffix=".part", dir=dossier)
    os.close(fd)
    try:
        with tempfile.TemporaryDirectory(prefix="serena-export-") as travail:
            travail = Path(travail).resolve()
            copie = travail / (racine.name or "projet")
            _copier_projet(racine, copie, {travail, dossier})
            _zipper(copie, temp, origine)
        n = 1
        while True:
            cible = dossier / (f"{nom}.zip" if n == 1 else f"{nom} ({n}).zip")
            if not cible.exists() or _origine_zip(cible) == origine:
                break
            n += 1
        os.chmod(temp, 0o644)
        rendre_au_proprietaire(temp, dossier)
        os.replace(temp, cible)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return cible


_PAGE = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>__TITRE__</title><link rel="icon" href="/logo.png"><style>
img{display:block;width:96px;height:96px;object-fit:contain;margin:0 auto}h1{text-align:center}
:root{color-scheme:light dark}body{font:17px system-ui,sans-serif;max-width:30em;margin:0 auto;padding:1em}
label,input,button{display:block;width:100%;box-sizing:border-box;margin:.4em 0}input,button{font:inherit;padding:.7em}
progress{width:100%}li{overflow-wrap:anywhere}</style></head><body>
__LOGO__
<h1>__TITRE__</h1><p>__DESTINATION__ : <b>__DOSSIER__</b></p>
<form id="f"><label for="c">__CODE__</label><input id="c" inputmode="numeric" maxlength="__LONGUEUR__" required>
<label for="x">__CHOISIR__</label><input id="x" type="file" multiple required><button id="b">__ENVOYER__</button></form>
<ul id="l"></ul>
<h2>__TELECHARGER__</h2><button id="v" type="button">__AFFICHER__</button><div id="t"></div><script>
const T=__JS__,$=i=>document.getElementById(i);$("c").value=location.hash.slice(1);
function un(file){return new Promise(fin=>{
 const li=document.createElement("li"),p=document.createElement("progress"),s=document.createElement("span");
 s.textContent=file.name;li.append(s,p);$("l").prepend(li);p.max=1;p.value=0;
 const r=new XMLHttpRequest();r.open("POST","/envoi?nom="+encodeURIComponent(file.name));
 r.setRequestHeader("X-Code",$("c").value.trim());
 r.upload.onprogress=e=>{if(e.lengthComputable)p.value=e.loaded/e.total};
 r.onload=()=>{p.remove();s.textContent=file.name+" : "+(r.status==200?T.recu:r.status==403?T.refus:T.echec);fin(r.status!=403)};
 r.onerror=()=>{p.remove();s.textContent=file.name+" : "+T.echec;fin(true)};
 r.send(file)})}
$("f").onsubmit=async e=>{e.preventDefault();$("b").disabled=true;
 for(const f of [...$("x").files])if(!await un(f))break;$("b").disabled=false};
function dire(texte){const p=document.createElement("p");p.textContent=texte;$("t").replaceChildren(p)}
async function liste(){
 try{const r=await fetch("/liste",{method:"POST",headers:{"X-Code":$("c").value.trim()}});
  if(!r.ok)return dire(r.status==403?T.refus:T.echec);
  const d=await r.json();$("t").replaceChildren();
  for(const z of ["projets","bac"]){if(!d[z].length)continue;
   const h=document.createElement("h3"),u=document.createElement("ul");h.textContent=T[z];
   for(const f of d[z]){const li=document.createElement("li"),a=document.createElement("a");
    a.href=f.url;a.download=f.nom;a.textContent=f.nom;
    li.append(a," ("+(f.taille/1048576).toFixed(1)+" Mo)");u.append(li)}
   $("t").append(h,u)}
  if(!$("t").children.length)dire(T.vide)
 }catch(e){dire(T.echec)}}
$("v").onclick=liste;if($("c").value)liste();
</script></body></html>"""


class _Requete(BaseHTTPRequestHandler):
    server_version = "Serena"
    sys_version = ""
    timeout = 90

    def log_message(self, *_):
        pass

    def _repondre(self, statut: int, corps: bytes = b"", type_="text/plain; charset=utf-8"):
        self.send_response(statut)
        self.send_header("Content-Type", type_)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(corps)

    def _local(self) -> bool:
        if self.server.depot.public:
            return True
        ip = ipaddress.ip_address(self.client_address[0].split("%")[0])
        return ip.is_private or ip.is_loopback or ip.is_link_local

    def _code_bon(self) -> bool:
        """Vérifie le code de la requête ; un échec est compté pour l'appareil."""
        depot, ip = self.server.depot, self.client_address[0]
        code = self.headers.get("X-Code", "")
        if depot.bloque(ip) or not secrets.compare_digest(code.encode(), depot.code.encode()):
            depot.essais[ip] = depot.essais.get(ip, 0) + 1
            return False
        return True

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
        try:
            fichier = os.fdopen(os.open(Path(dossier) / nom, os.O_RDONLY | os.O_NOFOLLOW), "rb")
        except OSError:
            return self._repondre(404)
        with fichier:
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(os.fstat(fichier.fileno()).st_size))
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(nom, safe=""))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            shutil.copyfileobj(fichier, self.wfile, BLOC)

    def do_GET(self):
        if not self._local():
            return self._repondre(403)
        if urlsplit(self.path).path.startswith("/f/"):
            return self._telecharger()
        if urlsplit(self.path).path == "/logo.png" and LOGO.is_file():
            return self._repondre(200, LOGO.read_bytes(), "image/png")
        if urlsplit(self.path).path != "/":
            return self._repondre(404)
        self._repondre(200, self.server.depot.page().encode(), "text/html; charset=utf-8")

    def do_POST(self):
        depot = self.server.depot
        url = urlsplit(self.path)
        if not self._local():
            return self._repondre(403)
        if url.path == "/liste":
            if not self._code_bon():
                return self._repondre(403)
            return self._repondre(200, json.dumps(depot.contenu()).encode(), "application/json")
        if url.path != "/envoi":
            return self._repondre(404)
        try:
            taille = int(self.headers.get("Content-Length", ""))
            if taille < 0:
                raise ValueError
        except ValueError:
            return self._repondre(411)
        if not self._code_bon():
            self._vider(taille)
            return self._repondre(403)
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
                        raise ConnectionError("envoi interrompu")
                    sortie.write(bloc)
                    reste -= len(bloc)
            cible = _reserver(depot.dossier, nom_sur(parse_qs(url.query).get("nom", [""])[0]))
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

    def _vider(self, taille: int):
        """Lit (sans garder) un envoi refusé, pour que le navigateur reçoive la réponse au lieu d'une coupure."""
        reste = min(taille, 32 * 1024 * 1024)
        while reste > 0:
            bloc = self.rfile.read(min(BLOC, reste))
            if not bloc:
                break
            reste -= len(bloc)


class _Serveur(ThreadingHTTPServer):
    daemon_threads = True
    tls = None

    def __init__(self, *args):
        self._places = threading.BoundedSemaphore(CONNEXIONS_MAX)
        super().__init__(*args)

    def process_request(self, request, client_address):
        if not self._places.acquire(blocking=False):
            return self.shutdown_request(request)
        super().process_request(request, client_address)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._places.release()

    def finish_request(self, request, client_address):
        if self.tls is None:
            return super().finish_request(request, client_address)
        request.settimeout(30)   # poignée de main dans le fil du client : n'arrête jamais les autres
        with self.tls.wrap_socket(request, server_side=True) as chiffre:
            super().finish_request(chiffre, client_address)

    def handle_error(self, request, client_address):
        exc = sys.exc_info()[1]
        if not isinstance(exc, OSError):   # certificat refusé ou connexion coupée : sans intérêt
            self.depot.sur_erreur(exc)


class ServeurDepot:
    def __init__(self, dossier, port: int = PORT, textes: dict | None = None,
                 sur_recu=lambda p: None, sur_erreur=lambda e: None,
                 public: bool = False, partages: dict | None = None):
        self.dossier = Path(dossier).resolve()
        if not self.dossier.is_dir():
            raise NotADirectoryError(str(self.dossier))
        self.textes = {**TEXTES, **(textes or {})}
        self.sur_recu, self.sur_erreur = sur_recu, sur_erreur
        self.public, self.https = public, False
        self.partages = {z: Path(d) for z, d in (partages or {}).items() if z in ZONES}
        self._secret = secrets.token_bytes(32)     # signe les liens de téléchargement, jusqu'à l'arrêt du serveur
        longueur = 8 if public else 6
        self.code = f"{secrets.randbelow(10**longueur):0{longueur}d}"
        self.essais: dict[str, int] = {}
        for p in [*range(port, port + 20), 0]:   # port occupé : le suivant
            try:
                self._http = _Serveur(("0.0.0.0", p), _Requete)
                break
            except OSError:
                if p == 0:
                    raise
        self._http.depot = self
        self.port = self._http.server_address[1]

    @property
    def url(self) -> str:
        return f"{'https' if self.https else 'http'}://{adresse_locale()}:{self.port}/"

    def chiffrer(self, contexte: ssl.SSLContext):
        """Passe en HTTPS (à appeler avant demarrer)."""
        self._http.tls, self.https = contexte, True

    def bloque(self, ip: str) -> bool:
        return self.essais.get(ip, 0) >= ESSAIS_MAX or (self.public and sum(self.essais.values()) >= ESSAIS_TOTAL)

    def jeton(self, zone: str, nom: str) -> str:
        return hmac.new(self._secret, f"{zone}/{nom}".encode("utf-8", errors="surrogateescape"), hashlib.sha256).hexdigest()

    def contenu(self) -> dict:
        """Ce qui est téléchargeable maintenant (relu à chaque demande : le bac se remplit à tout moment)."""
        return {z: [{"nom": n, "taille": taille, "url": f"/f/{z}/{quote(n, safe='')}?j={self.jeton(z, n)}"}
                    for n, taille in (lister(self.partages[z]) if z in self.partages else [])]
                for z in ZONES}

    def page(self) -> str:
        page = _PAGE
        for cle in ("titre", "destination", "code", "choisir", "envoyer", "telecharger", "afficher"):
            page = page.replace(f"__{cle.upper()}__", html.escape(self.textes[cle]))
        js = json.dumps({k: self.textes[k] for k in ("recu", "refus", "echec", "projets", "bac", "vide")}).replace("<", "\\u003c")
        page = page.replace("__LOGO__", '<img src="/logo.png" alt="Serena">' if LOGO.is_file() else "")
        page = page.replace("__LONGUEUR__", str(len(self.code)))
        return page.replace("__JS__", js).replace("__DOSSIER__", html.escape(self.dossier.name))

    def demarrer(self):
        threading.Thread(target=self._http.serve_forever, daemon=True).start()

    def fermer(self):
        self._http.server_close()      # jamais démarré : libère seulement le port

    def arreter(self):
        self._http.shutdown()
        self._http.server_close()
