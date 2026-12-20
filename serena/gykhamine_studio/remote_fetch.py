"""Sources alternatives pour récupérer des fichiers distants — utilisé à la
fois par le bouton « Cloner » (un projet) et par l'installation de plugins
(un ou plusieurs fichiers .py). À défaut de git/GitHub, on peut aussi
télécharger un fichier isolé ou une archive ZIP, et le tout peut passer par
le réseau Tor si la source l'exige (adresse .onion) ou si l'utilisateur le
demande explicitement.

Façons de récupérer les octets, du plus simple au plus contraint :

  1. Fichier/archive en clair → wget (si présent sur le système), sinon
                                  urllib.request en pur Python (aucune
                                  dépendance externe).
  2. Fichier/archive via Tor  → torpy, un client Tor 100% Python : AUCUN
                                  démon `tor` système requis. C'est le seul
                                  chemin qui fonctionne pour un .onion si la
                                  machine n'a pas Tor installé. Marche aussi
                                  bien pour un simple fichier .py isolé que
                                  pour une archive ZIP.
  3. Dépôt git via Tor         → le protocole git n'est pas du simple HTTP
                                  qu'on peut router à travers la session
                                  "requests" de torpy ; il lui faut un vrai
                                  proxy SOCKS. On s'appuie donc sur le SOCKS
                                  local du démon `tor` système (127.0.0.1:9050
                                  par défaut — le même que celui déjà utilisé
                                  ailleurs dans l'app pour les services cachés).
                                  Si `tor` n'est pas installé/démarré, c'est
                                  signalé clairement plutôt que de bricoler un
                                  proxy maison fragile pour un protocole binaire.
"""

import shutil
import socket
import subprocess
import urllib.request
import zipfile
from pathlib import Path
from .i18n import t, tf

def _safe_extractall(zf: "zipfile.ZipFile", dest: "Path") -> None:
    """Extraction sécurisée contre le Zip-Slip : rejette tout membre dont le
    chemin résolu sortirait de `dest` (chemin absolu ou séquence '../')."""
    dest_resolved = dest.resolve()
    for member in zf.infolist():
        member_path = (dest / member.filename).resolve()
        if not str(member_path).startswith(str(dest_resolved) + "/") and member_path != dest_resolved:
            raise ValueError(tf("remote_fetch.py:r:45:29", member.filename))
        zf.extract(member, dest)


DEFAULT_TOR_SOCKS = ("127.0.0.1", 9050)

# Dossiers à ignorer lors d'une recherche récursive de fichiers .py (archive
# ZIP téléchargée, dossier local choisi par l'utilisateur…).
_SKIP_DIR_NAMES = {"__pycache__", ".git", "venv", ".venv", "env", "node_modules"}


def is_onion_url(url: str) -> bool:
    """True si l'hôte de `url` se termine par .onion."""
    try:
        host = url.split("://", 1)[-1].split("/", 1)[0].split("@")[-1].split(":")[0]
        return host.lower().endswith(".onion")
    except Exception:
        return False


def system_tor_socks_available(host: str = DEFAULT_TOR_SOCKS[0],
                                port: int = DEFAULT_TOR_SOCKS[1],
                                timeout: float = 1.5) -> bool:
    """True si un proxy SOCKS Tor (démon système) répond déjà sur host:port."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


# ── Téléchargement générique (fichier isolé OU archive) ───────────────────

def download_file_plain(url: str, dest_path: Path, timeout: int = 180) -> None:
    """Télécharge `url` (clearnet, HTTP/HTTPS classique) vers dest_path.
    Utilise wget s'il est présent (barre de progression native, reprise
    gérée), sinon urllib.request en repli — toujours en pur Python, donc
    ça fonctionne même sur un système minimal sans wget. Convient aussi
    bien à un fichier .py isolé (raw GitHub…) qu'à une archive ZIP."""
    Path(dest_path).parent.mkdir(parents=True, exist_ok=True)   # dossier de destination manquant : créé automatiquement
    wget = shutil.which("wget")
    if wget:
        result = subprocess.run(
            [wget, "--quiet", "--timeout", str(timeout), "-O", str(dest_path), url],
            capture_output=True, text=True, timeout=timeout + 10,
        )
        if result.returncode != 0 or not dest_path.exists() or dest_path.stat().st_size == 0:
            raise RuntimeError((result.stderr or "wget a échoué").strip() or t("remote_fetch.py:r:91:79"))
        return
    req = urllib.request.Request(url, headers={"User-Agent": "gykhamine-studio"})
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(dest_path, "wb") as f:
        shutil.copyfileobj(resp, f)


def download_file_via_torpy(url: str, dest_path: Path, timeout: int = 180) -> None:
    """Télécharge `url` (clearnet ou .onion) à travers un circuit Tor géré
    en pur Python par torpy — aucun démon `tor` système requis. C'est le
    chemin à privilégier pour une source .onion sur une machine qui n'a
    pas Tor installé. Convient aussi bien à un fichier .py isolé qu'à une
    archive ZIP."""
    try:
        from torpy.http.requests import tor_requests_session
    except ImportError as exc:
        raise RuntimeError(
            t("remote_fetch.py:r:108:12")
        ) from exc

    Path(dest_path).parent.mkdir(parents=True, exist_ok=True)   # dossier de destination manquant : créé automatiquement
    with tor_requests_session() as session:
        resp = session.get(url, timeout=timeout, stream=True)
        resp.raise_for_status()
        with open(dest_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=65536):
                if chunk:
                    f.write(chunk)


# Alias historiques (utilisés par le dialogue « Cloner un projet ») — mêmes
# fonctions, noms conservés pour ne rien casser côté appelants existants.
download_zip_plain = download_file_plain
download_zip_via_torpy = download_file_via_torpy


def extract_zip_as_project(zip_path: Path, dest_parent: Path, fallback_name: str) -> Path:
    """Extrait zip_path sous dest_parent et renvoie le dossier projet final.
    Si l'archive ne contient qu'un seul dossier racine (cas GitHub/GitLab
    « Download ZIP », qui préfixe tout par <repo>-<branche>/), son contenu
    est remonté directement dans dest_parent/fallback_name plutôt que de
    laisser un double niveau de dossier inutile."""
    tmp_extract = dest_parent / f".__extract_{fallback_name}"
    if tmp_extract.exists():
        shutil.rmtree(tmp_extract, ignore_errors=True)
    tmp_extract.mkdir(parents=True)
    with zipfile.ZipFile(zip_path) as zf:
        _safe_extractall(zf, tmp_extract)

    entries = list(tmp_extract.iterdir())
    final_dir = dest_parent / fallback_name
    if final_dir.exists():
        shutil.rmtree(final_dir, ignore_errors=True)
    if len(entries) == 1 and entries[0].is_dir():
        shutil.move(str(entries[0]), str(final_dir))
        shutil.rmtree(tmp_extract, ignore_errors=True)
    else:
        shutil.move(str(tmp_extract), str(final_dir))
    return final_dir


def extract_zip_to_temp(zip_path: Path, dest_parent: Path, label: str) -> Path:
    """Extrait zip_path dans un dossier temporaire sous dest_parent (nom
    dérivé de `label`) et renvoie ce dossier — pour l'installation de
    plugins, où on veut ensuite n'en récupérer que les fichiers .py utiles
    (find_py_files) plutôt que tout le dossier extrait."""
    tmp_extract = dest_parent / f".__extract_{label}"
    if tmp_extract.exists():
        shutil.rmtree(tmp_extract, ignore_errors=True)
    tmp_extract.mkdir(parents=True)
    with zipfile.ZipFile(zip_path) as zf:
        _safe_extractall(zf, tmp_extract)
    return tmp_extract


def find_py_files(root: Path) -> list:
    """Cherche les fichiers .py utilisables comme plugin sous `root`
    (un fichier isolé, ou récursivement un dossier — archive extraite,
    dossier choisi par l'utilisateur…). Ignore les fichiers privés
    (préfixés par _, comme __init__.py) ainsi que les dossiers techniques
    usuels (__pycache__, .git, environnements virtuels…) — même convention
    que list_plugin_files() dans plugin_loader.py."""
    root = Path(root)
    if root.is_file():
        return [root] if root.suffix == ".py" and not root.name.startswith("_") else []
    if not root.is_dir():
        return []
    found = []
    for p in sorted(root.rglob("*.py")):
        if p.name.startswith("_"):
            continue
        if any(part in _SKIP_DIR_NAMES for part in p.parts):
            continue
        found.append(p)
    return found


# ── Dépôts git via Tor ────────────────────────────────────────────────────

def git_tor_proxy_args() -> list:
    """Renvoie les arguments `-c` à passer à `git` pour router le clone via
    le SOCKS Tor système. Lève une RuntimeError explicite si ce SOCKS n'est
    pas joignable (torpy seul ne suffit pas pour le protocole git, qui n'est
    pas du simple HTTP)."""
    if not system_tor_socks_available():
        host, port = DEFAULT_TOR_SOCKS
        raise RuntimeError(
            tf("remote_fetch.py:r:199:12", host, port)
        )
    host, port = DEFAULT_TOR_SOCKS
    return ["-c", f"http.proxy=socks5h://{host}:{port}"]


# ─────────────────────────────────────────────────────────────────────────
# Variantes asynchrones (§4 : construites sur le même helper commun que
# widgets/block_editor_view.py / widgets/file_panel.py — async_utils.run_async)
# ─────────────────────────────────────────────────────────────────────────
#
# remote_fetch.py est un module de logique pure (aucun widget GTK importé
# ici) : toutes les fonctions ci-dessus gardent donc leur signature ET leur
# comportement synchrones inchangés. Chaque appelant actuellement trouvé
# dans le projet (app.py : _open_clone_dialog ; widgets/control_panel.py :
# le dialogue d'installation de plugin par URL) les lance déjà lui-même
# dans un threading.Thread dédié — donc déjà non bloquant, sans besoin de
# modification ici pour ces deux-là.
#
# Exception : widgets/control_panel.py._install_plugin_sources() (hors du
# périmètre de cette passe) appelle find_py_files() DIRECTEMENT depuis le
# thread GTK (callback de sélection de fichier/dossier), sans thread —
# un dossier volumineux sélectionné pour l'installation de plugins peut
# donc geler l'interface le temps du rglob("*.py") récursif. Variante
# async ajoutée ci-dessous pour ce cas (et, par cohérence, pour les autres
# fonctions réseau/disque de ce module) — prête à l'emploi pour ce ou tout
# futur appelant GTK, sans casser aucun appelant existant.

def find_py_files_async(root: Path, on_done=None, on_error=None):
    """Variante asynchrone de find_py_files() ci-dessus."""
    from .async_utils import run_async

    def _work():
        return find_py_files(root)

    return run_async(_work, on_done=on_done, on_error=on_error)


def download_file_plain_async(url: str, dest_path: Path, timeout: int = 180,
                               on_done=None, on_error=None):
    """Variante asynchrone de download_file_plain() ci-dessus."""
    from .async_utils import run_async

    def _work():
        download_file_plain(url, dest_path, timeout)
        return dest_path

    return run_async(_work, on_done=on_done, on_error=on_error)


def download_file_via_torpy_async(url: str, dest_path: Path, timeout: int = 180,
                                   on_done=None, on_error=None):
    """Variante asynchrone de download_file_via_torpy() ci-dessus."""
    from .async_utils import run_async

    def _work():
        download_file_via_torpy(url, dest_path, timeout)
        return dest_path

    return run_async(_work, on_done=on_done, on_error=on_error)


def extract_zip_as_project_async(zip_path: Path, dest_parent: Path, fallback_name: str,
                                  on_done=None, on_error=None):
    """Variante asynchrone de extract_zip_as_project() ci-dessus."""
    from .async_utils import run_async

    def _work():
        return extract_zip_as_project(zip_path, dest_parent, fallback_name)

    return run_async(_work, on_done=on_done, on_error=on_error)


def extract_zip_to_temp_async(zip_path: Path, dest_parent: Path, label: str,
                               on_done=None, on_error=None):
    """Variante asynchrone de extract_zip_to_temp() ci-dessus."""
    from .async_utils import run_async

    def _work():
        return extract_zip_to_temp(zip_path, dest_parent, label)

    return run_async(_work, on_done=on_done, on_error=on_error)
