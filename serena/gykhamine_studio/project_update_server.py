"""Canal de mise à jour de projet — serveur HTTP INDÉPENDANT de l'API
plugins (plugin_api_server.py) : port, jeton (X-GY-Update-Token) et 3
niveaux d'exposition (local/réseau local/.onion) propres à lui, activable/
désactivable indépendamment (toggle dédié de la PluginActivityBar, bord
droit). Ne partage aucun secret ni aucune route avec l'API plugins — les
deux serveurs tournent en parallèle, chacun avec son propre bouton toggle
et sa propre modale de configuration.

Objectif : permettre à un autre poste de travailler sur le projet
actuellement ouvert dans cette instance, sans passer par l'interface
graphique de ce poste :

http://127.0.0.1:47422/update/v1

━━ Infrastructure ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  GET  /ping
  GET  /project                       — projet actuellement ouvert (chemin, nom)

━━ 1. Publier / récupérer le projet (ouverture depuis un autre poste) ━━━━━
  GET  /project/download              — archive ZIP du projet ouvert (binaire)
  POST /project/apply                 — corps = ZIP brut ; applique une mise à
                                         jour au projet ouvert avec le moteur de
                                         la mise à jour de Serena (serena_update.py :
                                         fichiers nouveaux/modifiés seulement, .py
                                         cassé refusé, tout ou rien, .gyboard_delete.txt)
                                         — le reste (rafraîchissement de
                                         l'arborescence, etc.) suit le
                                         fonctionnement déjà existant. Commit
                                         automatique si le projet est un dépôt
                                         git (voir en-têtes X-GY-Update-Author /
                                         X-GY-Update-Message ou ?author=&message=).
                                         Avec ?stage=1 le ZIP n'est PAS appliqué :
                                         il est gardé en `.update` (validé ZIP) et
                                         le bouton « Mise à jour » de Deeper
                                         l'applique ensuite (GET /project →
                                         pending_update). Un ZIP = le projet complet ;
                                         un fichier seul passe par find_project_files /
                                         stage_file_update (Deeper), sous le nom du
                                         fichier du projet.

━━ 2. Partage temps réel du système de fichiers ━━━━━━━━━━━━━━━━━━━━━━━━━━
  GET  /fs/tree                       — arborescence complète (chemin, taille,
                                         date de modification) du projet ouvert
  GET  /fs/poll   ?since=<id>&timeout=<s>
                                       — long-polling (réutilise event_bus.py,
                                         le même bus que /events/poll de l'API
                                         plugins) filtré sur les évènements
                                         file.*/project.*

━━ 3. Partage temps réel du contenu d'un fichier en édition ━━━━━━━━━━━━━━
  GET  /file      ?path=<relatif au projet>
                                       — contenu ACTUEL du fichier : si ce
                                         fichier est celui ouvert dans
                                         l'éditeur de ce poste, son contenu
                                         EN COURS D'ÉDITION (pas encore
                                         enregistré) est renvoyé ; sinon
                                         son contenu sur disque.
  POST /file/edit {path, content, author?, commit_message?}
                                       — valide la correction reçue :
                                         écrit directement le fichier sur
                                         disque (sans passer par l'interface
                                         graphique), recharge l'onglet
                                         éditeur s'il est ouvert pour ce
                                         fichier, puis commit automatique
                                         (voir 4.) attribué au demandeur.

━━ 4. Mise à jour automatique avec commit ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Toute écriture via /project/apply ou /file/edit déclenche un
  `git add -A && git commit` best-effort SI le projet ouvert est un dépôt
  git (présence de .git/) — jamais bloquant sinon (retourne simplement
  committed: false). Le commit est attribué à `author` si fourni
  (--author "<author> <...@update-api.local>"), sinon au commit anonyme
  standard git de ce poste.

NOTE (async_utils) : ce fichier n'a PAS été converti à run_async — sens
inverse du problème que run_async résout. Tous les appels bloquants
(_zip_project, _apply_zip_update, _fs_tree, _commit_projet via subprocess
git, event_bus.poll en long-polling...) s'exécutent DÉJÀ hors du thread
GTK principal : ThreadingHTTPServer démarre un thread dédié par requête
(voir ProjectUpdateServer.start(), lui-même lancé une fois sur son propre
thread daemon), donc _UpdateHandler._route() tourne toujours sur un thread
serveur, jamais sur celui de l'interface. Le seul passage GTK se fait dans
l'AUTRE sens (thread serveur → thread GTK, pour lire/rafraîchir un onglet
ouvert) et utilise déjà GLib.idle_add via les helpers _glib_call/_glib_fire
ci-dessous — exactement l'équivalent du rappel on_done de run_async, mais
dans le sens opposé (ici c'est le retour vers GTK qui est encapsulé, pas
le lancement du travail de fond, qui existe déjà nativement via
ThreadingHTTPServer). ProjectUpdateServer.start()/stop() elles-mêmes ne
font qu'ouvrir un socket et démarrer un thread — rapide, pas de blocage.
"""

from .erreurs import journaliser_erreur, signaler_erreur
import io
import json
import os
import pwd as _pwd
import re
import secrets
import ssl
import subprocess
import tempfile
import threading
import traceback
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import parse_qs

from .config import GS_ROOT_DIR, get_graphical_session_user
from .plugin_api_server import API_MODES
from .net_dualstack import any_host, format_host, make_http_server
from .i18n import t, tf

# ── Droits utilisateur réels (l'app tourne en root) ─────────────────────────

def _real_uid_gid() -> tuple[int | None, int | None]:
    uid, _ = get_graphical_session_user()
    if uid is None:
        return None, None
    try:
        pw = _pwd.getpwuid(uid)
        return pw.pw_uid, pw.pw_gid
    except Exception:
        return uid, None

def _as_user(fn):
    """Exécute fn() avec les droits de l'utilisateur réel, puis restaure root.
    À appeler depuis un thread hors GTK uniquement."""
    uid, gid = _real_uid_gid()
    if uid is None:
        return fn()
    try:
        if gid is not None:
            os.setegid(gid)
        os.seteuid(uid)
        return fn()
    finally:
        os.seteuid(0)
        if gid is not None:
            os.setegid(0)

if TYPE_CHECKING:
    from .app import GykhamineStudioApp

DEFAULT_PORT = 47422
API_PREFIX   = "/update/v1"
TOKEN_HEADER = "X-GY-Update-Token"
TOR_SERVICE_SLUG = "project_update"

_EXCLUDED_PARTS = ("__pycache__", ".git", "venv", "node_modules")


# ── Helpers JSON / erreurs ───────────────────────────────────────────────

def _json(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, default=str).encode()

def _err(msg: str, code: int = 400) -> tuple[int, bytes]:
    return code, _json({"ok": False, "error": msg})

def _ok(data=None) -> tuple[int, bytes]:
    return 200, _json({"ok": True, **({"data": data} if data is not None else {})})

def _parse_query(path: str) -> dict:
    if "?" not in path:
        return {}
    qs = parse_qs(path.split("?", 1)[1])
    return {k: v[0] for k, v in qs.items()}


# ── Helpers GLib (exécution sur la boucle principale GTK) ───────────────

def _glib_call(fn, timeout: float = 10):
    """Exécute fn() dans la main loop GTK et retourne sa valeur (ou relève
    l'exception levée par fn), en attendant au plus `timeout` secondes."""
    from gi.repository import GLib
    result: dict = {}
    ev = threading.Event()
    def _w():
        try:
            result["v"] = fn()
        except Exception as exc:
            result["e"] = exc
        finally:
            ev.set()
        return False
    GLib.idle_add(_w)
    ev.wait(timeout=timeout)
    if "e" in result:
        raise result["e"]
    return result.get("v")

def _glib_fire(fn):
    """Envoie fn() dans la main loop GTK sans attendre le résultat."""
    try:
        from gi.repository import GLib
        GLib.idle_add(fn)
    except Exception:
        journaliser_erreur()


# ── Helpers projet / fichiers ────────────────────────────────────────────

def _resolve_in_project(root: "Path | None", p: str) -> "Path | None":
    """Résout `p` (relatif au projet, ou absolu) en chemin réel, en
    refusant tout ce qui sortirait du projet ouvert (protection contre les
    chemins malveillants du type '../../etc/passwd')."""
    if root is None or not p:
        return None
    pp = Path(p)
    fp = pp if pp.is_absolute() else (root / pp)
    try:
        fp = fp.resolve()
        fp.relative_to(root.resolve())
    except (ValueError, OSError):
        return None
    return fp

def _zip_project(root: Path) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for fp in root.rglob("*"):
            if fp.is_file() and not any(x in fp.parts for x in _EXCLUDED_PARTS):
                zf.write(fp, fp.relative_to(root.parent))
    return buf.getvalue()

def _apply_zip_update(root: Path, data: bytes, omis=(), examen: "dict | None" = None) -> tuple[list[str], list[str]]:
    """Applique `data` (ZIP brut, produit par /project/download — préfixé par le nom du projet — ou à plat) à `root` avec le MÊME
    moteur que la mise à jour de Serena (serena_update.py + maj_appliquer.py) : seuls les fichiers nouveaux ou modifiés (sha256) sont
    écrits, un .py qui ne compile pas refuse toute la mise à jour, copie tout ou rien (écriture atomique), fichiers listés dans
    .gyboard_delete.txt supprimés (copie d'abord dans .gyboard_corbeille/<date>/). Les éléments absents de l'archive ne sont jamais
    touchés (aucun choix possible ici) ; `omis` = éléments oubliés volontairement pour ce projet (maj_choix.py).
    Tout s'exécute sous les droits de l'utilisateur réel (pas root). Retourne (fichiers écrits, fichiers supprimés)."""
    from . import serena_update as maj

    def _faire():
        with tempfile.NamedTemporaryFile(suffix=".zip") as f:
            f.write(data)
            f.flush()
            plan = maj.analyser("zip", f.name, cible=root, omis=omis, projet=True)   # extrait l'archive : le zip temporaire peut disparaître ensuite
        try:
            if examen is not None:      # analyse seule : rien n'est écrit
                examen.update(nouveaux=list(plan.nouveaux), modifies=list(plan.modifies), supprimes=list(plan.supprimes))
            elif not plan.vide:
                maj.appliquer(plan)
            return [*plan.nouveaux, *plan.modifies], list(plan.supprimes)
        finally:
            plan.nettoyer()
    # _faire tourne sous l'utilisateur réel : tant que Serena est encore root, lui donner le dossier temporaire
    uid, gid = _real_uid_gid()
    if uid is not None and os.geteuid() == 0:
        try:
            os.chown(tempfile.gettempdir(), uid, -1 if gid is None else gid)
        except OSError:
            pass   # disque sans droits Unix : l'écriture dira l'erreur
    return _as_user(_faire)

def _fs_tree(root: Path, max_entries: int = 5000) -> list[dict]:
    out = []
    for fp in root.rglob("*"):
        if any(x in fp.parts for x in _EXCLUDED_PARTS):
            continue
        try:
            st = fp.stat()
        except OSError:
            continue
        out.append({
            "path": str(fp.relative_to(root)),
            "is_dir": fp.is_dir(),
            "size": st.st_size if fp.is_file() else 0,
            "mtime": st.st_mtime,
        })
        if len(out) >= max_entries:
            break
    return out

def _read_live_or_disk(a, fp: Path) -> "str | None":
    """Contenu d'un fichier : celui EN COURS D'ÉDITION dans l'éditeur de ce
    poste s'il s'agit de l'onglet actuellement ouvert pour ce fichier
    (pas encore enregistré sur disque), sinon son contenu sur disque."""
    def _get():
        ev = getattr(a, "editor_view", None)
        if ev is not None:
            cur = getattr(ev, "current_file", None)
            if cur is not None:
                try:
                    # Viewer média/PDF : pas de texte « en cours d'édition », on lit le disque
                    if Path(cur).resolve() == fp and not (hasattr(ev, "_media_is_open") and ev._media_is_open()):
                        if hasattr(ev, "_get_current_full_text"):
                            return ev._get_current_full_text()
                except Exception:
                    signaler_erreur()
        return None
    try:
        live = _glib_call(_get)
    except Exception:
        live = None
    if live is not None:
        return live
    try:
        return fp.read_text(encoding="utf-8", errors="replace") if fp.is_file() else None
    except Exception:
        return None

def _reload_editor_if_open(a, fp: Path):
    """Après une écriture directe sur disque (/file/edit) : si ce fichier
    est ouvert dans l'éditeur de ce poste, recharge son onglet pour
    refléter immédiatement la modification — sans aucune action de
    l'utilisateur local, tout passe par ce canal comme demandé."""
    def _do():
        ev = getattr(a, "editor_view", None)
        if ev is None:
            return
        cur = getattr(ev, "current_file", None)
        try:
            if cur is not None and Path(cur).resolve() == fp and hasattr(ev, "load_file"):
                ev.load_file(fp)
        except Exception:
            signaler_erreur()
    _glib_fire(_do)

def _commit_projet(root: "Path | None", message: str, author: str = "") -> "tuple[bool, str]":
    """Commit comme le bouton « Commit all » du panneau de contrôle — seulement si `root` est un dépôt git ;
    jamais fatal. Retourne (réussi, sortie réelle de git). Attribué à `author` s'il est fourni."""
    if root is None or not (root / ".git").exists():
        return False, ""
    from . import git_support
    extra = []
    if author:
        safe = "".join(c for c in author if c.isalnum() or c in "._-") or "update-api"
        extra = ["--author", f"{author} <{safe}@update-api.local>"]
    try:
        if not git_support.en_ligne(root):      # hors ligne : fichiers écrits seulement, commit et envoi depuis l'onglet Git
            from .i18n import t
            return False, t("git_support.py:hors_ligne_sans_commit")
        code, sortie = git_support.commande(root, "commit_all", message or "Mise à jour via canal projet", extra)
        return code == 0, sortie
    except Exception as exc:
        return False, str(exc)


# ── Mise à jour en attente (`.update`) ───────────────────────────────────

def pending_update_path(root: Path) -> Path:
    """ZIP reçu et gardé en attente pour `root` : `<dossier de travail>/updates/<projet>.update`
    (hors du projet : jamais zippé ni commité). Sa présence = bouton « Mise à jour » de Deeper."""
    from .config import work_subdir
    return work_subdir("updates") / f"{root.name}.update"   # dans le dossier de travail, jamais dans ~/Gykhamine

def stage_update(root: Path, data: bytes) -> Path:
    """Stocke le ZIP de mise à jour en attente. Écrit sous droits utilisateur réel (pas root)."""
    if not zipfile.is_zipfile(io.BytesIO(data)):
        raise ValueError(t("ui2.015"))
    p = pending_update_path(root)
    def _write():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    _as_user(_write)
    return p

def find_project_files(root: Path, name: str) -> list[Path]:
    """Fichiers du projet portant ce nom, sans le « (1) » que le navigateur ajoute à un téléchargement
    déjà présent ; les plus proches de la racine d'abord."""
    base = re.sub(r"\s?\(\d+\)(?=(?:\.[^.]*)?$)", "", name)
    hits = []
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in _EXCLUDED_PARTS]
        if base in files:
            hits.append(Path(d) / base)
    return sorted(hits, key=lambda h: len(h.parts))

def stage_file_update(root: Path, rel: Path, data: bytes) -> Path:
    """Fichier unique → `.update` : chemin (donc nom) du fichier DU PROJET, pas celui du téléchargement.
    Ajouté au `.update` déjà en attente s'il y en a un (jamais perdu) ; toutes les entrées portent le
    préfixe du projet, comme un ZIP de /project/download."""
    pref, entries, p = f"{root.name}/", {}, pending_update_path(root)
    if p.exists():
        with zipfile.ZipFile(p) as zf:
            names = [n for n in zf.namelist() if not n.endswith("/")]
            flat = not all(n.startswith(pref) for n in names)
            entries = {(pref + n if flat else n): zf.read(n) for n in names}
    entries[pref + rel.as_posix()] = data
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for n, b in entries.items():
            zf.writestr(n, b)
    return stage_update(root, buf.getvalue())

def signaler_ecriture(a, root: Path, ecrits: list, supprimes=()):
    """Après des écritures directes dans `root` : événement, onglet ouvert rechargé, arbre des fichiers rafraîchi."""
    a.event_bus.emit("project.updated", {"path": str(root), "files": list(ecrits), "deleted": list(supprimes)})
    for f in ecrits:  # l'onglet ouvert ne doit pas garder l'ancien contenu (un enregistrement écraserait la mise à jour)
        _reload_editor_if_open(a, (root / f).resolve())
    _glib_fire(lambda: a.file_panel._refresh_tree_idle()
               if hasattr(a.file_panel, "_refresh_tree_idle") else None)


def examiner_update(a, root: Path, data: bytes) -> dict:
    """Ce que la mise à jour ferait, sans rien écrire : même analyse que `apply_update`."""
    from . import maj_choix
    examen: dict = {}
    _apply_zip_update(root, data, maj_choix.omis_de(a.config, root), examen)
    return examen


def apply_update(a, root: Path, data: "bytes | None" = None, message: str = "", author: str = "") -> dict:
    """Chemin UNIQUE d'application d'un ZIP au projet (/project/apply et bouton « Mise à jour » de
    Deeper). Sans `data` : applique puis consomme le `.update` en attente. Bloquant (git) → hors thread GTK."""
    from . import maj_choix
    p = pending_update_path(root)
    applied, deleted = _apply_zip_update(root, p.read_bytes() if data is None else data, maj_choix.omis_de(a.config, root))
    if data is None:
        p.unlink(missing_ok=True)
    signaler_ecriture(a, root, applied, deleted)
    committed, git_output = _commit_projet(root, message, author)
    return {"applied_files": applied, "deleted_files": deleted, "committed": committed,
            "commit_message": message if committed else None, "git_output": git_output}


# ── Handler HTTP ──────────────────────────────────────────────────────────

class _UpdateHandler(BaseHTTPRequestHandler):

    app:   "GykhamineStudioApp" = None
    token: str = ""

    def _send_json(self, code: int, body: bytes):
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "null")
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, code: int, body: bytes, content_type: str, filename: str = ""):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Access-Control-Allow-Origin", "null")
        self.end_headers()
        self.wfile.write(body)

    def _json_body(self) -> dict:
        n = int(self.headers.get("Content-Length", 0))
        if n > 10 * 1024 * 1024:
            raise ValueError(f"Corps trop volumineux ({n} octets > 10 Mo)")
        raw = self.rfile.read(n) if n else b""
        return json.loads(raw) if raw else {}

    def _raw_body(self) -> bytes:
        n = int(self.headers.get("Content-Length", 0))
        if n > 200 * 1024 * 1024:
            raise ValueError(f"ZIP trop volumineux ({n} octets > 200 Mo)")
        return self.rfile.read(n) if n else b""

    def _auth(self) -> bool:
        import hmac
        given = self.headers.get(TOKEN_HEADER, "")
        return (not self.token) or hmac.compare_digest(given, self.token)

    def log_message(self, fmt, *args):
        try:
            from .config import global_log
            global_log(f"[UpdateAPI] {fmt % args}")
        except Exception:
            journaliser_erreur()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "null")
        self.send_header("Access-Control-Allow-Headers", f"{TOKEN_HEADER}, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):  self._dispatch("GET")
    def do_POST(self): self._dispatch("POST")

    def _dispatch(self, method: str):
        if not self._auth():
            self._send_json(*_err("Token invalide", 403)); return
        path_only = self.path.split("?")[0].rstrip("/")
        if not path_only.startswith(API_PREFIX):
            self._send_json(*_err("Endpoint inconnu", 404)); return
        route = path_only[len(API_PREFIX):]
        query = _parse_query(self.path)
        try:
            result = self._route(method, route, query)
        except Exception as exc:
            try:
                from .config import global_log
                global_log(f"[UpdateAPI] ❌ {exc}\n{traceback.format_exc()}")
            except Exception:
                journaliser_erreur()
            self._send_json(*_err(tf("ui2.020", exc), 500)); return
        if result is None:
            return  # la route a déjà répondu elle-même (ex : /project/download)
        self._send_json(*result)

    def _route(self, method: str, route: str, query: dict):
        a = self.app
        root = a.project_root

        if method == "GET" and route == "/ping":
            return _ok({"version": "1.0", "app": "gykhamine-studio-update", "port": DEFAULT_PORT})

        if method == "GET" and route == "/project":
            return _ok({"path": str(root) if root else None, "name": root.name if root else None,
                        "pending_update": bool(root and pending_update_path(root).exists())})

        # ── 1. Publier / récupérer le projet ─────────────────────────
        if method == "GET" and route == "/project/download":
            if not root:
                return _err("Aucun projet ouvert")
            data = _zip_project(root)
            self._send_bytes(200, data, "application/zip", filename=f"{root.name}.zip")
            return None

        if method == "POST" and route == "/project/apply":
            if not root:
                return _err(t("ui2.016"))
            data = self._raw_body()
            if not data:
                return _err(t("ui2.017"))
            author = self.headers.get("X-GY-Update-Author", "") or query.get("author", "")
            message = self.headers.get("X-GY-Update-Message", "") or query.get("message", "") \
                or "Mise à jour du projet via canal distant"
            try:
                if query.get("stage"):  # ZIP reçu : gardé en `.update`, appliqué plus tard (bouton « Mise à jour »)
                    stage_update(root, data)
                    return _ok({"pending": True})
                return _ok(apply_update(a, root, data, message, author))
            except Exception as exc:
                return _err(f"Archive invalide : {exc}")

        # ── 2. Partage temps réel du système de fichiers ──────────────
        if method == "GET" and route == "/fs/tree":
            if not root:
                return _err("Aucun projet ouvert")
            return _ok({"root": str(root), "files": _fs_tree(root)})

        if method == "GET" and route == "/fs/poll":
            since = int(query.get("since", a.event_bus.latest_id()))
            timeout = float(query.get("timeout", 25))
            events = a.event_bus.poll(since, timeout)
            fs_events = [e for e in events if e["type"].startswith("file.") or e["type"].startswith("project.")]
            return _ok({"events": fs_events})

        # ── 3. Partage temps réel du contenu d'un fichier en édition ──
        if method == "GET" and route == "/file":
            p = query.get("path", "")
            if not p:
                return _err("'path' requis")
            fp = _resolve_in_project(root, p)
            if fp is None:
                return _err(t("ui2.018"), 403)
            content = _read_live_or_disk(a, fp)
            if content is None:
                return _err(f"Introuvable : {p}", 404)
            return _ok({"path": str(fp.relative_to(root)), "content": content})

        if method == "POST" and route == "/file/edit":
            body = self._json_body()
            p = str(body.get("path", "")).strip()
            content = body.get("content", None)
            if not p or content is None:
                return _err("'path' et 'content' requis")
            fp = _resolve_in_project(root, p)
            if fp is None:
                return _err(t("ui2.019"), 403)
            author = body.get("author", "")
            message = body.get("commit_message") or f"Édition distante de {fp.name}"
            _as_user(lambda: (fp.parent.mkdir(parents=True, exist_ok=True), fp.write_text(content, encoding="utf-8")))
            a.event_bus.emit("file.saved", {"path": str(fp)})
            _reload_editor_if_open(a, fp)
            committed, git_output = _commit_projet(root, message, author)
            return _ok({"path": str(fp.relative_to(root)), "committed": committed, "git_output": git_output})

        return _err("Endpoint inconnu", 404)


# ── Serveur ───────────────────────────────────────────────────────────────

class ProjectUpdateServer:
    """Lance un serveur HTTP local en thread daemon pour le canal de mise à
    jour de projet. Même patron que plugin_api_server.PluginAPIServer
    (start(mode=...) couvre les 3 modes d'exposition d'API_MODES, TLS via
    le certificat Gunicorn en mode "network", service caché Tor indépendant
    en mode "onion") — mais port, jeton, thread et service .onion (slug
    TOR_SERVICE_SLUG = "project_update") tous DISTINCTS de PluginAPIServer :
    les deux tournent en parallèle, chacun activable/désactivable seul."""

    def __init__(self, app: "GykhamineStudioApp",
                 port: int = DEFAULT_PORT, token: str = ""):
        self._app, self._port, self._token = app, port, token
        self._server = None
        self._thread: threading.Thread | None = None
        self._mode = "local"

    def _log(self, msg: str):
        try:
            from .config import global_log
            global_log(msg)
        except Exception:
            journaliser_erreur()

    def start(self, mode: str = "local"):
        if self._thread and self._thread.is_alive():
            return
        if mode not in API_MODES:
            mode = "local"
        self._mode = mode

        if mode != "local" and not self._token:
            self._token = secrets.token_urlsafe(24)
            try:
                from .database import save_config
                self._app.config["project_update_token"] = self._token
                save_config(self._app.config)
                self._log(tf("project_update_server.py:log:607:26", mode, TOKEN_HEADER))
            except Exception:
                journaliser_erreur()

        app_ref, token_ref = self._app, self._token

        class _Bound(_UpdateHandler):
            app   = app_ref
            token = token_ref

        bind_addr = any_host() if mode == "network" else "127.0.0.1"
        try:
            self._server = make_http_server(self._port, _Bound, mode == "network", self._log)
        except OSError as exc:
            self._log(tf("ui.002", self._port, exc))
            return

        if mode == "network":
            cert = self._app.config.get("gunicorn_ssl_cert_path", "")
            key  = self._app.config.get("gunicorn_ssl_key_path", "")
            if cert and key and Path(cert).exists() and Path(key).exists():
                try:
                    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                    ctx.load_cert_chain(cert, key)
                    self._server.socket = ctx.wrap_socket(self._server.socket, server_side=True)
                    self._log(t("project_update_server.py:log:633:30"))
                except Exception as exc:
                    self._log(tf("project_update_server.py:log:635:30", exc))
                    self._server.server_close()
                    self._server = None
                    self._mode = mode = "local"
            else:
                self._log(t("project_update_server.py:log:640:26"))
                self._server.server_close()
                self._server = None
                self._mode = mode = "local"

            if self._server is None:
                bind_addr = "127.0.0.1"
                try:
                    self._server = make_http_server(self._port, _Bound, False, self._log)
                except OSError as exc:
                    self._log(tf("ui.003", self._port, exc))
                    return

        self._thread = threading.Thread(
            target=self._server.serve_forever,
            name="ProjectUpdateServer", daemon=True)
        self._thread.start()

        scheme = "https" if mode == "network" else "http"
        self._log(tf("project_update_server.py:log:660:18", mode, scheme, format_host(bind_addr), self._port, API_PREFIX))

        if mode == "onion":
            def _thread_onion():
                from .widgets.tor_hidden_service_dialog import expose_service_on_tor
                ok, slug, _hs_dir = expose_service_on_tor(
                    TOR_SERVICE_SLUG, self._port, onion_port=80, log_cb=self._log)
                if ok:
                    self._log(tf("project_update_server.py:log:669:30", slug))
            threading.Thread(target=_thread_onion, daemon=True, name="ProjectUpdateOnionSetup").start()

    def stop(self):
        if self._server:
            self._server.shutdown()
            self._server = None
        self._thread = None

    def restart(self, mode: "str | None" = None):
        """Arrête puis relance le serveur, éventuellement avec un nouveau
        mode — utilisé par la modale de configuration dédiée."""
        self.stop()
        self.start(mode=mode or self._mode)

    def regenerate_token(self) -> str:
        self._token = secrets.token_urlsafe(24)
        try:
            from .database import save_config
            self._app.config["project_update_token"] = self._token
            save_config(self._app.config)
        except Exception:
            journaliser_erreur()
        if self._thread and self._thread.is_alive():
            self.restart(mode=self._mode)
        return self._token

    @property
    def mode(self) -> str: return self._mode

    @property
    def port(self) -> int: return self._port

    @property
    def token(self) -> str: return self._token

    @property
    def base_url(self) -> str:
        scheme = "https" if self._mode == "network" else "http"
        return f"{scheme}://127.0.0.1:{self._port}{API_PREFIX}"
