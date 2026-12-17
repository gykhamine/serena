"""Format de distribution .gyboard : un livrable auto-contenu pour les ERP Django Gykhamine.

Inspiré des .pbix de Power BI, qui sont en réalité des archives ZIP (format Open
Packaging Conventions) renommées et contenant le modèle de données, la mise en page,
etc. Un fichier .gyboard suit le même principe : c'est un ZIP standard qui contient
l'intégralité d'un projet (code Django + base SQLite + médias + statiques).

Cycle de vie :
  1. pack_project()       : compresse un dossier de projet en un seul fichier .gyboard
  2. unpack_to_memory()   : décompresse dans un dossier de travail temporaire — en RAM
                            via /dev/shm sous Linux quand c'est possible — pour une
                            exécution et une édition RÉELLES (le serveur Django tourne
                            sur ce dossier, la base SQLite y est modifiée pour de vrai)
  3. repack_from_memory() : recompresse ce dossier de travail (code + données modifiés)
                            dans le même fichier .gyboard, qui reste l'unique livrable

Chiffrement (optionnel) :
  Un .gyboard peut être chiffré avec AES-256-CBC (via openssl enc + PBKDF2).
  Le flag "encrypted": true dans les métadonnées signale un livrable chiffré.
  Le mot de passe est demandé à l'ouverture ; il n'est jamais stocké.

Plus besoin de distribuer un dossier entier : un seul fichier .gyboard voyage, se lance,
se modifie, et se sauvegarde — exactement comme on ouvre/modifie/enregistre un .pbix.
"""
from .erreurs import signaler_erreur
import zipfile, tempfile, shutil, uuid, json, subprocess, os
from pathlib import Path


def _tmp_zip() -> Path:
    """Fichier temporaire réservé atomiquement (tempfile.mktemp laisse une fenêtre où un autre processus peut le créer avant nous)."""
    fd, nom = tempfile.mkstemp(suffix=".zip")
    os.close(fd)
    return Path(nom)
from pathlib import Path
from datetime import datetime

from .async_utils import run_async
from .i18n import t, tf

GYBOARD_EXT       = ".gyboard"
GYBOARD_META_FILE = ".gyboard_meta.json"
DELETE_LIST_FILE  = ".gyboard_delete.txt"   # fichier optionnel listant les chemins à supprimer lors d'une MAJ

# Dossiers/fichiers qu'on ne distribue jamais dans le livrable (cache, VCS, venv...)
IGNORED_FOR_GYBOARD = {"__pycache__", ".git", "venv", "env", ".venv",
                        "node_modules", ".idea", ".vscode", ".gyboard_corbeille"}


def _is_ignored(rel_path: Path) -> bool:
    return any(part in IGNORED_FOR_GYBOARD or part.endswith(".egg-info")
               for part in rel_path.parts)


def get_memory_workdir_root() -> Path:
    """Retourne un dossier racine en mémoire (tmpfs) si disponible et inscriptible,
    sinon le dossier temporaire système classique."""
    shm = Path("/dev/shm")
    if shm.exists() and shm.is_dir():
        try:
            probe = shm / f".gyboard_write_test_{uuid.uuid4().hex}"
            probe.touch(); probe.unlink()
            return shm
        except Exception:
            signaler_erreur()
    return Path(tempfile.gettempdir())


# ── Chiffrement AES-256 via openssl ──────────────────────────────────────────

def _openssl_available() -> bool:
    return shutil.which("openssl") is not None


def encrypt_file(src: Path, dst: Path, password: str) -> None:
    """Chiffre src → dst avec AES-256-CBC + PBKDF2 (openssl enc).
    Lève RuntimeError si openssl est absent ou si le chiffrement échoue."""
    if not _openssl_available():
        raise RuntimeError(t("gyboard.py:r:69:27"))
    result = subprocess.run(
        ["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "100000",
         "-pass", f"pass:{password}", "-in", str(src), "-out", str(dst)],
        capture_output=True
    )
    if result.returncode != 0:
        raise RuntimeError(tf("gyboard.py:r:76:27", result.stderr.decode(errors='replace')))


def decrypt_file(src: Path, dst: Path, password: str) -> None:
    """Déchiffre src → dst (inverse d'encrypt_file).
    Lève RuntimeError si le mot de passe est incorrect ou si openssl est absent."""
    if not _openssl_available():
        raise RuntimeError(t("gyboard.py:r:83:27"))
    result = subprocess.run(
        ["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-iter", "100000",
         "-pass", f"pass:{password}", "-in", str(src), "-out", str(dst)],
        capture_output=True
    )
    if result.returncode != 0:
        raise RuntimeError(t("gyboard.py:r:90:27"))


def is_encrypted(gyboard_path: Path) -> bool:
    """Retourne True si le .gyboard est chiffré (non-ZIP = chiffré)."""
    return not zipfile.is_zipfile(gyboard_path)


def read_meta(gyboard_path: Path, password: str = "") -> dict:
    """Lit les métadonnées d'un .gyboard sans tout extraire.
    Déchiffre temporairement si nécessaire. Retourne {} si les métadonnées sont absentes."""
    if is_encrypted(gyboard_path):
        if not password:
            return {}
        tmp_zip = _tmp_zip()
        try:
            decrypt_file(gyboard_path, tmp_zip, password)
            return _read_meta_from_zip(tmp_zip)
        finally:
            tmp_zip.unlink(missing_ok=True)
    else:
        return _read_meta_from_zip(gyboard_path)


def _read_meta_from_zip(zip_path: Path) -> dict:
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            if GYBOARD_META_FILE in zf.namelist():
                return json.loads(zf.read(GYBOARD_META_FILE))
    except Exception:
        signaler_erreur()
    return {}


# ── Pack / Unpack ─────────────────────────────────────────────────────────────

def pack_project(source_dir: Path, gyboard_path: Path,
                 password: str = "", version: str = "") -> None:
    """Compresse un dossier de projet en un fichier .gyboard.
    Si password est fourni, le ZIP est chiffré avec AES-256-CBC.
    Si version est fourni, elle est incluse dans les métadonnées."""
    source_dir   = Path(source_dir)
    gyboard_path = Path(gyboard_path)
    meta = {
        "format":       "gyboard",
        "version":      version or "1.0.0",
        "project_name": source_dir.name,
        "packed_at":    datetime.now().isoformat(),
        "encrypted":    bool(password),
    }
    # Fichier temporaire pour construire le ZIP
    tmp_zip = gyboard_path.with_suffix(gyboard_path.suffix + ".tmp.zip")
    try:
        with zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(GYBOARD_META_FILE, json.dumps(meta, indent=2, ensure_ascii=False))
            for file_path in source_dir.rglob("*"):
                if file_path.is_dir():
                    continue
                rel = file_path.relative_to(source_dir)
                if _is_ignored(rel):
                    continue
                zf.write(file_path, str(rel))

        if password:
            tmp_enc = gyboard_path.with_suffix(gyboard_path.suffix + ".tmp.enc")
            try:
                encrypt_file(tmp_zip, tmp_enc, password)
                tmp_enc.replace(gyboard_path)   # remplacement atomique
            finally:
                tmp_zip.unlink(missing_ok=True)
        else:
            tmp_zip.replace(gyboard_path)       # remplacement atomique
    except Exception:
        tmp_zip.unlink(missing_ok=True)
        raise


def unpack_to_memory(gyboard_path: Path, password: str = "") -> Path:
    """Décompresse un .gyboard dans un dossier de travail temporaire (RAM si possible).
    Si le fichier est chiffré, password est requis.
    Retourne le chemin du dossier extrait."""
    gyboard_path = Path(gyboard_path)

    if is_encrypted(gyboard_path):
        if not password:
            raise ValueError(t("gyboard.py:r:175:29"))
        tmp_zip = _tmp_zip()
        try:
            decrypt_file(gyboard_path, tmp_zip, password)
            return _extract_zip(tmp_zip, gyboard_path.stem)
        finally:
            tmp_zip.unlink(missing_ok=True)
    else:
        if not zipfile.is_zipfile(gyboard_path):
            raise ValueError(tf("gyboard.py:r:184:29", gyboard_path.name))
        return _extract_zip(gyboard_path, gyboard_path.stem)


def _extract_zip(zip_path: Path, stem: str) -> Path:
    root    = get_memory_workdir_root()
    workdir = root / f"gyboard_{stem}_{uuid.uuid4().hex[:8]}"
    workdir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(workdir)
    meta_file = workdir / GYBOARD_META_FILE
    if meta_file.exists():
        meta_file.unlink()
    return workdir


def repack_from_memory(workdir: Path, gyboard_path: Path,
                       password: str = "", version: str = "") -> None:
    """Recompresse le dossier de travail dans le même fichier .gyboard."""
    pack_project(Path(workdir), Path(gyboard_path),
                 password=password, version=version)


def cleanup_workdir(workdir: Path) -> None:
    """Supprime le dossier de travail temporaire."""
    try:
        shutil.rmtree(Path(workdir), ignore_errors=True)
    except Exception:
        signaler_erreur()


# ── Installation persistante ──────────────────────────────────────────────────

def install_gyboard(gyboard_path: Path, install_dir: Path,
                    password: str = "") -> Path:
    """Installe un .gyboard dans install_dir de manière persistante.
    Le .gyboard source reste intact avec sa clé de chiffrement.
    Retourne le dossier d'installation (install_dir / project_name)."""
    gyboard_path = Path(gyboard_path)
    install_dir  = Path(install_dir)

    meta = read_meta(gyboard_path, password)
    project_name = meta.get("project_name") or gyboard_path.stem
    target_dir   = install_dir / project_name
    target_dir.mkdir(parents=True, exist_ok=True)

    if is_encrypted(gyboard_path):
        if not password:
            raise ValueError(t("gyboard.py:r:232:29"))
        tmp_zip = _tmp_zip()
        try:
            decrypt_file(gyboard_path, tmp_zip, password)
            _extract_zip_to(tmp_zip, target_dir)
        finally:
            tmp_zip.unlink(missing_ok=True)
    else:
        _extract_zip_to(gyboard_path, target_dir)

    # Mémoriser la source dans le dossier installé (pour les mises à jour)
    install_marker = target_dir / ".gyboard_install.json"
    install_marker.write_text(json.dumps({
        "source_gyboard": str(gyboard_path),
        "install_dir":    str(target_dir),
        "installed_at":   datetime.now().isoformat(),
        "version":        meta.get("version", ""),
        "encrypted":      bool(password),
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    return target_dir


def _extract_zip_to(zip_path: Path, target_dir: Path) -> None:
    """Extrait un ZIP dans target_dir (écrase les fichiers existants)."""
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            if member.filename == GYBOARD_META_FILE:
                continue
            dest = target_dir / member.filename
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not member.is_dir():
                dest.write_bytes(zf.read(member.filename))


def get_install_info(install_dir: Path) -> dict:
    """Lit les informations d'installation depuis le marqueur .gyboard_install.json.
    Retourne {} si le dossier n'est pas une installation .gyboard."""
    marker = Path(install_dir) / ".gyboard_install.json"
    if marker.exists():
        try:
            return json.loads(marker.read_text(encoding="utf-8"))
        except Exception:
            signaler_erreur()
    return {}


# ---------------------------------------------------------------------------
# Variantes asynchrones (async_utils.run_async) — module de logique pure,
# sans widget GTK. pack_project/unpack_to_memory/repack_from_memory/
# install_gyboard font tous de la (dé)compression ZIP d'un projet entier
# +, si un mot de passe est fourni, un chiffrement/déchiffrement AES-256-CBC
# via un sous-processus openssl — potentiellement plusieurs secondes sur un
# gros projet. Ces quatre fonctions sont appelées depuis app.py et
# widgets/update_dialog.py (grep confirmé, tous deux hors périmètre de ce
# fichier) : à ce jour, TOUS ces appelants les enveloppent déjà eux-mêmes
# dans un `threading.Thread(...).start()` manuel + `GLib.idle_add(...)`
# (même patron que celui qui a inspiré async_utils.py), donc l'UI n'y gèle
# déjà plus concrètement. Les variantes *_async ci-dessous sont ajoutées
# pour offrir l'équivalent direct via le helper standard du projet, sans
# toucher aux signatures existantes ni aux appelants actuels — à utiliser
# par toute future intégration GTK à la place de refaire un thread à la main.
# ---------------------------------------------------------------------------

def pack_project_async(source_dir: Path, gyboard_path: Path,
                        password: str = "", version: str = "",
                        on_done=None, on_error=None) -> None:
    """Version non bloquante de pack_project() : `on_done(None)` (ou
    `on_error(exc)`) est rappelé sur le thread GTK principal — voir
    async_utils.run_async."""
    run_async(
        lambda: pack_project(source_dir, gyboard_path, password=password, version=version),
        on_done=on_done, on_error=on_error,
    )


def unpack_to_memory_async(gyboard_path: Path, password: str = "",
                            on_done=None, on_error=None) -> None:
    """Version non bloquante de unpack_to_memory() : `on_done(workdir: Path)`
    est rappelé sur le thread GTK principal — voir async_utils.run_async."""
    run_async(lambda: unpack_to_memory(gyboard_path, password), on_done=on_done, on_error=on_error)


def repack_from_memory_async(workdir: Path, gyboard_path: Path,
                              password: str = "", version: str = "",
                              on_done=None, on_error=None) -> None:
    """Version non bloquante de repack_from_memory() : `on_done(None)` est
    rappelé sur le thread GTK principal — voir async_utils.run_async."""
    run_async(
        lambda: repack_from_memory(workdir, gyboard_path, password=password, version=version),
        on_done=on_done, on_error=on_error,
    )


def install_gyboard_async(gyboard_path: Path, install_dir: Path,
                           password: str = "", on_done=None, on_error=None) -> None:
    """Version non bloquante de install_gyboard() : `on_done(target_dir: Path)`
    est rappelé sur le thread GTK principal — voir async_utils.run_async."""
    run_async(lambda: install_gyboard(gyboard_path, install_dir, password),
              on_done=on_done, on_error=on_error)
