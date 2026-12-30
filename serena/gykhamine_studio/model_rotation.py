"""model_rotation — changer de modèle IA local SANS éteindre ni rallumer le serveur.

Un module, zéro GTK (utilisable aussi par l'agent d'autonomie sans interface), trois serveurs :

  • llama   : llama-server en « mode routeur » (--models-dir, sans -m) ; POST /models/load {"model": id}
              charge le nouveau modèle, le routeur décharge l'ancien (--models-max 1).
  • whisper : whisper-server, POST /load (multipart « model=<chemin> ») recharge le modèle en place.
  • crispasr: crispasr --server, POST /load (multipart « model=<chemin> », « backend ») idem.

Quand la bascule à chaud n'est pas possible (binaire trop ancien pour le mode routeur, /load refusé,
serveur en pool de workers…), `swap` le dit (`Swap.fallback=True`) : l'appelant relance alors le serveur
tout seul avec le nouveau modèle, sans dialogue — c'est le seul cas où le processus est recréé.

Réglages (tous facultatifs) : llama_rotation (True), llama_models_max (1), rotation_timeout (300 s).
"""
from __future__ import annotations

import os
import socket
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .i18n import tf
from .net_dualstack import http_url

KINDS = ("llama", "whisper", "crispasr")

# kind -> (clé binaire, clé modèle, clé hôte, clé port, port par défaut)
_CLES = {
    "llama": ("llama_server_path", "llama_model_path", "llama_host", "llama_port", "8080"),
    "whisper": ("whisper_server_path", "whisper_model_path", "whisper_host", "whisper_port", "8081"),
    "crispasr": ("crispasr_server_path", "crispasr_model_path", "crispasr_host", "crispasr_port", "8082"),
}

_CHARGES: dict = {}          # (kind, hôte, port) -> chemin du modèle réellement chargé par CE serveur
_ROUTEUR_OK: dict = {}       # (binaire, mtime) -> bool : le binaire llama-server sait-il le mode routeur ?
_ROUTEUR_IDS: dict = {}     # port -> identifiant du modèle actif du routeur Llama SUR CE PORT (plusieurs serveurs Llama en parallèle)
_ROUTEUR_ID = {"id": ""}    # identifiant du modèle actif côté routeur Llama (vu aussi des appelants qui n'ont pas la configuration vivante)
_LOCK = threading.Lock()
# Aiguillage À CHAUD des requêtes d'inférence de Serena (en mémoire seulement : ni la configuration ni sa page ne sont touchées,
# le réglage disparaît à la fermeture de l'application). host/port : même serveur Llama, autre hôte ou autre port ; url : adresse complète.
_ENDPOINT = {"host": "", "port": "", "url": ""}


@dataclass
class Swap:
    """Résultat d'une bascule. ok=True : le nouveau modèle est chargé, serveur jamais coupé.
    ok=False et fallback=True : bascule à chaud impossible ici, relancer le serveur avec ce modèle.
    ok=False et fallback=False : échec définitif (fichier absent, serveur arrêté…)."""
    ok: bool
    fallback: bool = False
    message: str = ""
    model_id: str = ""


# ───────────────────────────── réglages / URL ─────────────────────────────
def _hote_port(kind: str, cfg: dict) -> tuple[str, str]:
    _b, _m, ch, cp, p0 = _CLES[kind]
    return (str(cfg.get(ch) or "127.0.0.1"), str(cfg.get(cp) or p0))


def base_url(kind: str, cfg: dict) -> str:
    h, p = _hote_port(kind, cfg)
    return http_url(h, p)


def _timeout(cfg: dict) -> float:
    try:
        return max(5.0, float(cfg.get("rotation_timeout") or 300))
    except (TypeError, ValueError):
        return 300.0


def loaded_model(kind: str, cfg: dict) -> str:
    """Modèle que le serveur de ce type a réellement chargé (suivi par cette appli) ; vide si inconnu."""
    return _CHARGES.get((kind, *_hote_port(kind, cfg)), "")


def remember_loaded(kind: str, cfg: dict, path: str) -> None:
    _CHARGES[(kind, *_hote_port(kind, cfg))] = str(path)


# ───────────────────────────── liste des modèles ─────────────────────────────
def racine_modeles(chemin) -> Path:
    """Dossier « models » d'après un chemin de modèle, rangé dans un sous-dossier par serveur ou encore à plat."""
    d = Path(str(chemin or "")).expanduser().parent
    return d.parent if d.name in KINDS else d


def models_dir(kind: str, cfg: dict) -> Path:
    """Sous-dossier des modèles de CE serveur : models/llama, models/whisper ou models/crispasr (jamais mélangés)."""
    return racine_modeles(cfg.get(_CLES[kind][1])) / kind


def resoudre(kind: str, chemin: str) -> str:
    """Ancien réglage (modèle à la racine de « models », puis rangé) : le fichier du même nom dans le sous-dossier du serveur.
    Sinon le chemin est rendu tel quel : jamais un autre modèle à la place de celui demandé."""
    if not chemin:
        return chemin
    rangé = racine_modeles(chemin) / kind / Path(str(chemin)).name
    return str(rangé) if rangé.is_file() else str(chemin)


def list_models(kind: str, cfg: dict) -> list[str]:
    """Chemins absolus des modèles utilisables, triés par nom. Llama/CrispASR : *.gguf ; Whisper : *.bin
    (les projecteurs mmproj, modèles VAD/silero et le codec compagnon de CrispASR sont écartés)."""
    d = models_dir(kind, cfg)
    if not d.is_dir():
        return []
    ext = ".bin" if kind == "whisper" else ".gguf"
    codec = str(cfg.get("crispasr_codec_model_path") or "") if kind == "crispasr" else ""
    out = []
    for f in sorted(d.iterdir(), key=lambda x: x.name.lower()):
        n = f.name.lower()
        if not f.is_file() or not n.endswith(ext) or "mmproj" in n:
            continue
        if kind == "whisper" and ("silero" in n or "vad" in n):
            continue
        if codec and str(f) == codec:
            continue
        out.append(str(f))
    cur = str(cfg.get(_CLES[kind][1]) or "")
    if cur and Path(cur).is_file() and cur not in out and racine_modeles(cfg.get(_CLES[kind][1])) not in Path(cur).expanduser().parents:
        out.append(cur)          # le modèle configuré hors dossier reste sélectionnable
    return out


# ───────────────────────────── HTTP ─────────────────────────────
def _req():
    import requests
    return requests


def _joignable(kind: str, cfg: dict, delai: float = 2.0) -> bool:
    """Le serveur répond-il ? Toute réponse HTTP (même 404 : vieux whisper sans /health) = oui."""
    try:
        _req().get(base_url(kind, cfg) + "/health", timeout=delai)
        return True
    except Exception:
        h, p = _hote_port(kind, cfg)
        try:
            with socket.create_connection((h if h not in ("", "0.0.0.0", "::") else "127.0.0.1", int(p)), timeout=delai):
                return True
        except Exception:
            return False


def _attendre_pret(kind: str, cfg: dict, fin: float) -> bool:
    """Attend /health = 200 (503 = modèle encore en chargement). 404 : serveur sans /health, considéré prêt."""
    while time.time() < fin:
        try:
            r = _req().get(base_url(kind, cfg) + "/health", timeout=3)
            if r.status_code in (200, 404):
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


# ───────────────────────────── Llama (mode routeur) ─────────────────────────────
def llama_router_supported(server_path: str) -> bool:
    """Le binaire sait-il le mode routeur (option --models-dir dans son --help) ? Mis en cache par binaire."""
    try:
        cle = (server_path, os.path.getmtime(server_path))
    except OSError:
        return False
    with _LOCK:
        if cle in _ROUTEUR_OK:
            return _ROUTEUR_OK[cle]
    ok = False
    try:
        r = subprocess.run([server_path, "--help"], capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL)
        ok = "--models-dir" in ((r.stdout or "") + (r.stderr or ""))
    except Exception:
        ok = False
    with _LOCK:
        _ROUTEUR_OK[cle] = ok
    return ok


def llama_router_args(cfg: dict, model_path: str) -> list[str]:
    """Arguments du mode routeur : dossier des modèles + un seul modèle chargé à la fois (RAM/VRAM d'un PC local)."""
    try:
        n = max(1, int(cfg.get("llama_models_max") or 1))
    except (TypeError, ValueError):
        n = 1
    return ["--models-dir", str(Path(model_path).expanduser().parent), "--models-max", str(n)]


def _entrees_llama(cfg: dict) -> list[dict]:
    """GET /models du routeur, en acceptant une liste nue ou {"data": [...]} / {"models": [...]} (format encore mouvant)."""
    r = _req().get(base_url("llama", cfg) + "/models", timeout=10)
    r.raise_for_status()
    j = r.json()
    if isinstance(j, dict):
        j = j.get("data") or j.get("models") or []
    return [e for e in j if isinstance(e, dict)] if isinstance(j, list) else []


def _id_entree(e: dict) -> str:
    return str(e.get("id") or e.get("name") or e.get("model") or "")


def _statut(e: dict) -> str:
    s = e.get("status")
    s = s.get("value") if isinstance(s, dict) else s
    return str(s or "").lower()


def _trouver_id(entrees: list[dict], path: str) -> str:
    """Identifiant du routeur pour ce fichier : nom du fichier, avec ou sans .gguf, ou chemin annoncé."""
    p = Path(path)
    voulus = {p.name.lower(), p.stem.lower(), str(p).lower()}
    for e in entrees:
        eid = _id_entree(e)
        ep = str(e.get("path") or "")
        if eid.lower() in voulus or (ep and Path(ep).name.lower() == p.name.lower()):
            return eid
    return ""


def llama_request_model(cfg: dict, port=None) -> str:
    """Valeur du champ « model » des requêtes chat/completions : l'identifiant du routeur, vide en mode classique.
    `port` : serveur Llama visé quand ce n'est pas le principal (plusieurs serveurs en parallèle, chacun avec son modèle)."""
    if port:
        return _ROUTEUR_IDS.get(str(port), "")
    return str(cfg.get("llama_router_model_id") or _ROUTEUR_ID["id"] or "")


def reset_router_id(cfg: dict, port=None, primary: bool = True) -> None:
    """Nouveau lancement de llama-server : l'ancien identifiant ne vaut plus rien (le routeur le redonnera au préchargement).
    primary=False : serveur supplémentaire, l'identifiant du serveur principal n'est pas touché."""
    if port:
        _ROUTEUR_IDS.pop(str(port), None)
    if primary:
        cfg["llama_router_model_id"] = ""
        _ROUTEUR_ID["id"] = ""


def _swap_llama(cfg: dict, path: str) -> Swap:
    fin = time.time() + _timeout(cfg)
    try:
        entrees = _entrees_llama(cfg)
    except Exception as exc:
        return Swap(False, True, tf("model_rotation.llama.no_router", type(exc).__name__, exc))
    mid = _trouver_id(entrees, path) or Path(path).name
    try:
        r = _req().post(base_url("llama", cfg) + "/models/load", json={"model": mid}, timeout=_timeout(cfg))
    except Exception as exc:
        return Swap(False, True, tf("model_rotation.llama.load_error", type(exc).__name__, exc))
    if r.status_code >= 400:
        return Swap(False, True, tf("model_rotation.llama.load_refused", r.status_code, (r.text or "")[:200]))
    while time.time() < fin:                       # le chargement est asynchrone : on attend « loaded »
        try:
            st = {_id_entree(e): _statut(e) for e in _entrees_llama(cfg)}.get(mid, "")
        except Exception:
            st = ""
        if "loaded" in st and "unloaded" not in st:
            return Swap(True, False, "", mid)
        if "fail" in st or "error" in st:
            return Swap(False, True, tf("model_rotation.llama.load_failed", mid, st))
        time.sleep(0.7)
    return Swap(False, False, tf("model_rotation.timeout", mid))


# ───────────────────────────── Whisper / CrispASR (/load) ─────────────────────────────
def _swap_load(kind: str, cfg: dict, path: str) -> Swap:
    """POST /load (multipart) : recharge le modèle EN PLACE dans le serveur déjà lancé."""
    champs = {"model": (None, path)}
    if kind == "crispasr" and cfg.get("crispasr_backend"):
        champs["backend"] = (None, str(cfg["crispasr_backend"]))
    try:
        r = _req().post(base_url(kind, cfg) + "/load", files=champs, timeout=_timeout(cfg))
    except Exception as exc:
        return Swap(False, True, tf("model_rotation.load.error", kind, type(exc).__name__, exc))
    if r.status_code >= 400:
        return Swap(False, True, tf("model_rotation.load.refused", kind, r.status_code, (r.text or "")[:200]))
    if not _attendre_pret(kind, cfg, time.time() + _timeout(cfg)):
        return Swap(False, True, tf("model_rotation.load.not_ready", kind))
    return Swap(True, False, "", Path(path).name)


# ───────────────────────────── point d'entrée ─────────────────────────────
def swap(kind: str, cfg: dict, path: str, primary: bool = True) -> Swap:
    """Charge `path` dans le serveur `kind` déjà lancé (celui de cfg : hôte + port), sans le couper. Appelé HORS thread GTK (réseau, peut durer).
    primary=False : serveur supplémentaire, l'identifiant de routeur « principal » (celui des requêtes par défaut) reste celui du serveur principal."""
    if kind not in KINDS:
        return Swap(False, False, kind)
    path = resoudre(kind, path)
    if not Path(path).is_file():
        return Swap(False, False, tf("model_rotation.missing", path))
    if not _joignable(kind, cfg):
        return Swap(False, False, tf("model_rotation.down", kind))
    res = _swap_llama(cfg, path) if kind == "llama" else _swap_load(kind, cfg, path)
    if res.ok:
        remember_loaded(kind, cfg, path)
        if kind == "llama":
            _ROUTEUR_IDS[_hote_port(kind, cfg)[1]] = res.model_id
            if primary:
                cfg["llama_router_model_id"] = _ROUTEUR_ID["id"] = res.model_id
    return res


def preload_llama(cfg: dict, path: str, attente: float = 90.0, primary: bool = True) -> Swap:
    """Juste après le lancement du routeur : attend qu'il réponde puis charge le modèle choisi (1re requête rapide).
    Sans routeur (mode classique -m) : ne fait rien et laisse llama_router_model_id vide."""
    fin = time.time() + attente
    while time.time() < fin and not _joignable("llama", cfg):
        time.sleep(1)
    reset_router_id(cfg, port=_hote_port("llama", cfg)[1], primary=primary)
    return swap("llama", cfg, path, primary=primary)


# ───────────────────────────── aiguillage à chaud de l'inférence (port / adresse) ─────────────────────────────
def _url_chat(base: str) -> str:
    """Adresse complète de chat/completions à partir d'une adresse saisie (avec ou sans /v1, avec ou sans le chemin final)."""
    b = base.strip().rstrip("/")
    if b.endswith("/chat/completions"):
        return b
    return b + ("/chat/completions" if b.endswith("/v1") else "/v1/chat/completions")


def parse_endpoint(texte: str) -> dict:
    """Adresse saisie -> {"host","port","url"}. « http(s)://… » = adresse complète ; « hôte », « hôte:port », « [::1]:8081 » ou « :8081 » = hôte/port.
    Lève ValueError si le texte est inutilisable."""
    t = (texte or "").strip()
    if not t:
        raise ValueError("empty")
    if "://" in t:
        if not t.lower().startswith(("http://", "https://")) or len(t.split("://", 1)[1].strip("/")) == 0:
            raise ValueError(t)
        return {"host": "", "port": "", "url": _url_chat(t)}
    host, port = t, ""
    if t.startswith("["):                                   # IPv6 entre crochets
        fin = t.find("]")
        if fin < 0:
            raise ValueError(t)
        host, reste = t[1:fin], t[fin + 1:]
        if reste:
            if not reste.startswith(":"):
                raise ValueError(t)
            port = reste[1:]
    elif t.count(":") == 1:
        host, port = t.split(":", 1)
    if port and not (port.isdigit() and 1 <= int(port) <= 65535):
        raise ValueError(t)
    if any(c in host for c in " /\\"):
        raise ValueError(t)
    return {"host": host, "port": port, "url": ""}


def valid_port(texte: str) -> str:
    """Port saisi -> chaîne normalisée ; ValueError si hors 1-65535."""
    t = str(texte or "").strip()
    if not (t.isdigit() and 1 <= int(t) <= 65535):
        raise ValueError(t)
    return str(int(t))


def set_endpoint(host: str = "", port: str = "", url: str = "") -> None:
    """Pose l'aiguillage : les prochaines requêtes d'inférence partent d'ici (le reste de la configuration est inchangé)."""
    with _LOCK:
        _ENDPOINT.update(host=str(host or ""), port=str(port or ""), url=str(url or ""))


def clear_endpoint() -> None:
    set_endpoint()


def endpoint_override() -> dict:
    with _LOCK:
        return dict(_ENDPOINT)


def endpoint_active() -> bool:
    return any(endpoint_override().values())


def inference_target(cfg: dict) -> tuple[str, str]:
    """(adresse chat/completions, mode) ; ("", "") sans aiguillage. Mode : « local » = le llama-server de l'appli (champ « model » du routeur pertinent),
    « externe » = le moteur externe de la configuration, seul son port change (clé d'API et modèle externes conservés),
    « libre » = adresse saisie à chaud (ni clé ni modèle de la configuration envoyés à une adresse choisie à la volée)."""
    o = endpoint_override()
    if o["url"]:
        return o["url"], "libre"
    if not (o["host"] or o["port"]):
        return "", ""
    externe = str(cfg.get("llama_url_externe") or "").strip()
    if o["port"] and not o["host"] and externe:
        from urllib.parse import urlsplit, urlunsplit
        u = urlsplit(externe if "://" in externe else "http://" + externe)
        nom = u.netloc.rsplit("@", 1)
        hote = nom[-1]
        hote = hote[: hote.rfind("]") + 1] if hote.startswith("[") else hote.split(":")[0]
        netloc = (nom[0] + "@" if len(nom) > 1 else "") + f"{hote}:{o['port']}"
        return _url_chat(urlunsplit((u.scheme, netloc, u.path, "", ""))), "externe"
    h = o["host"] or str(cfg.get("llama_host") or "127.0.0.1")
    p = o["port"] or str(cfg.get("llama_port") or "8080")
    return http_url(h, p, "/v1/chat/completions"), ("libre" if o["host"] else "local")


def describe_target(cfg: dict) -> str:
    """Adresse effectivement interrogée, pour l'affichage (base sans /v1/chat/completions)."""
    url, _ = inference_target(cfg)
    if url:
        return url.removesuffix("/chat/completions").removesuffix("/v1")
    ext = str(cfg.get("llama_url_externe") or "").strip()
    return ext or http_url(cfg.get("llama_host") or "127.0.0.1", cfg.get("llama_port") or "8080")
