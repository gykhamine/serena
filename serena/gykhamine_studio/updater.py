"""Moteur de mise à jour .gyboard — Serena
=====================================================
Deux sources supportées :
  • Fichier local .gyboard  (update_from_gyboard)
  • Dépôt GitHub            (update_from_github)

Algorithme commun :
  1. Construire l'arbre (tree) de la version source (nouveau)
  2. Comparer avec l'arbre de l'installation cible (actuel)
  3. Appliquer :
       - fichier nouveau ou différent (sha256)  → remplacer / ajouter
       - fichier absent de la source            → conserver (sauf .gyboard_delete.txt)
       - fichiers listés dans .gyboard_delete.txt → supprimer
       - éléments omis (maj_choix.py)           → ignorés dans les deux sens
  4. Retourner un UpdateReport détaillant chaque décision

Éléments absents de la source (report.entrees) : un dossier absent de la source est UNE entrée (dossier entier) ;
l'utilisateur coche « Supprimer » (corbeille .gyboard_corbeille/<date>/ d'abord) ou « Omettre » (oublié volontairement).

UpdateReport est une dataclass simple utilisée par update_dialog.py pour
afficher l'aperçu avant application et le résumé après.
"""
from __future__ import annotations
import hashlib, json, os, shutil, subprocess, tempfile, threading, zipfile
from datetime import datetime
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import gyboard
from .async_utils import run_async, run_async_with_progress
from .i18n import t, tf
from .maj_choix import couvert, regrouper, supprimable

DELETE_LIST_FILE = ".gyboard_delete.txt"


# ── Types ─────────────────────────────────────────────────────────────────────

@dataclass
class FileAction:
    rel: str                    # chemin relatif au dossier projet
    action: str                 # "add" | "update" | "delete" | "keep"
    reason: str = ""


@dataclass
class UpdateReport:
    actions:  list[FileAction] = field(default_factory=list)
    error:    str = ""
    version_src: str = ""       # version du .gyboard / du dépôt
    version_dst: str = ""       # version actuellement installée
    entrees: list = field(default_factory=list)   # éléments de la cible absents de la source (maj_choix.Entree), à trier par l'utilisateur

    @property
    def adds(self)   -> list[FileAction]: return [a for a in self.actions if a.action == "add"]
    @property
    def updates(self)-> list[FileAction]: return [a for a in self.actions if a.action == "update"]
    @property
    def deletes(self)-> list[FileAction]: return [a for a in self.actions if a.action == "delete"]
    @property
    def keeps(self)  -> list[FileAction]: return [a for a in self.actions if a.action == "keep"]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _tree(root: Path) -> dict[str, str]:
    """Retourne {rel_path_str: sha256} pour tous les fichiers non ignorés."""
    result = {}
    for p in root.rglob("*"):
        if p.is_dir():
            continue
        rel = p.relative_to(root)
        if gyboard._is_ignored(rel):
            continue
        rel_str = rel.as_posix()
        if rel_str in (gyboard.GYBOARD_META_FILE, ".gyboard_install.json"):
            continue
        result[rel_str] = _sha256(p)
    return result


def _read_delete_list(root: Path) -> set[str]:
    """Lit le fichier .gyboard_delete.txt de la source (liste de chemins, 1 par ligne)."""
    dl = root / DELETE_LIST_FILE
    if not dl.exists():
        return set()
    lines = dl.read_text(encoding="utf-8").splitlines()
    return {l.strip() for l in lines if l.strip() and not l.startswith("#")}


def _apply_report(report: UpdateReport, src_root: Path, dst_root: Path,
                  progress_cb: Callable[[str], None] | None = None) -> None:
    """Applique physiquement le UpdateReport (add/update/delete). Un fichier supprimé est d'abord copié dans
    .gyboard_corbeille/<date>/ ; un dossier dont tout le contenu a été supprimé disparaît aussi."""
    corbeille = dst_root / ".gyboard_corbeille" / datetime.now().strftime("%Y-%m-%d_%H%M%S")
    supprimes = []
    for action in report.actions:
        if action.action in ("add", "update"):
            src = src_root / action.rel
            dst = dst_root / action.rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            if progress_cb:
                progress_cb(tf("updater.py:r:102:28", 'Ajouté' if action.action == 'add' else 'Mis à jour', action.rel))
        elif action.action == "delete":
            dst = dst_root / action.rel
            if dst.exists():
                sauvegarde = corbeille / action.rel
                sauvegarde.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(dst, sauvegarde)
                dst.unlink()
                supprimes.append(dst)
                if progress_cb:
                    progress_cb(tf("updater.py:r:108:32", action.rel))
    racine = dst_root.resolve()
    for dst in supprimes:
        d = dst.parent.resolve()
        while d != racine and racine in d.parents:
            try:
                d.rmdir()
            except OSError:
                break
            d = d.parent


# ── Comparaison ───────────────────────────────────────────────────────────────

def _compare(src_tree: dict[str, str], dst_tree: dict[str, str],
             delete_list: set[str], omis=frozenset(), supprimer=()) -> list[FileAction]:
    """`omis` : clés (fichier ou « dossier/ ») ignorées dans les deux sens. `supprimer` : fichiers de la cible absents de la source
    que l'utilisateur a cochés « Supprimer »."""
    actions = []
    omis = set(omis or ())
    for rel, sha in src_tree.items():
        if rel == DELETE_LIST_FILE or couvert(rel, omis):
            continue
        if rel not in dst_tree:
            actions.append(FileAction(rel, "add", t("updater.py:v:121:50")))
        elif dst_tree[rel] != sha:
            actions.append(FileAction(rel, "update", t("updater.py:v:123:53")))
        else:
            actions.append(FileAction(rel, "keep", "identique"))

    # Fichiers à supprimer explicitement
    for rel in delete_list:
        if rel in dst_tree and not couvert(rel, omis):
            actions.append(FileAction(rel, "delete", t("updater.py:v:130:53")))

    deja = {a.rel for a in actions if a.action == "delete"}
    for rel in supprimer or ():
        if rel in dst_tree and rel not in src_tree and rel not in deja and not couvert(rel, omis) and supprimable(rel):
            actions.append(FileAction(rel, "delete", t("updater.py:choisi")))

    return actions


def _entrees(src_tree: dict[str, str], dst_tree: dict[str, str], delete_list: set[str], omis=frozenset()) -> list:
    """Éléments de la cible absents de la source, à trier par l'utilisateur : un dossier absent de la source = une seule entrée.
    Exclus : code (.py/.html), données et secrets, fichiers déjà marqués « à supprimer », éléments omis."""
    omis = set(omis or ())
    orphelins = [rel for rel in dst_tree
                 if rel not in src_tree and rel not in delete_list and rel != DELETE_LIST_FILE
                 and supprimable(rel) and not couvert(rel, omis)]
    return regrouper(orphelins, [rel for rel in src_tree if not couvert(rel, omis)])


# ── Source 1 : fichier .gyboard ───────────────────────────────────────────────

def diff_gyboard(gyboard_path: Path, install_dir: Path,
                 password: str = "", *, omis=()) -> UpdateReport:
    """Calcule le UpdateReport entre un .gyboard (source) et un dossier installé (cible).
    Ne modifie rien — pur calcul de diff."""
    report = UpdateReport()
    tmp_dir = None
    try:
        meta_src = gyboard.read_meta(gyboard_path, password)
        report.version_src = meta_src.get("version", "?")

        info = gyboard.get_install_info(install_dir)
        report.version_dst = info.get("version", "?")

        tmp_dir = gyboard.unpack_to_memory(gyboard_path, password)
        src_tree    = _tree(tmp_dir)
        dst_tree    = _tree(Path(install_dir))
        delete_list = _read_delete_list(tmp_dir)
        report.actions = _compare(src_tree, dst_tree, delete_list, omis)
        report.entrees = _entrees(src_tree, dst_tree, delete_list, omis)
    except Exception as e:
        report.error = str(e)
    finally:
        if tmp_dir:
            gyboard.cleanup_workdir(tmp_dir)
    return report


def update_from_gyboard(gyboard_path: Path, install_dir: Path,
                        password: str = "",
                        progress_cb: Callable[[str], None] | None = None, *, omis=(), supprimer=()) -> UpdateReport:
    """Applique la mise à jour depuis un fichier .gyboard vers install_dir."""
    report  = UpdateReport()
    tmp_dir = None
    try:
        meta_src = gyboard.read_meta(gyboard_path, password)
        report.version_src = meta_src.get("version", "?")
        info = gyboard.get_install_info(install_dir)
        report.version_dst = info.get("version", "?")

        tmp_dir = gyboard.unpack_to_memory(gyboard_path, password)
        src_tree    = _tree(tmp_dir)
        dst_tree    = _tree(Path(install_dir))
        delete_list = _read_delete_list(tmp_dir)
        report.actions = _compare(src_tree, dst_tree, delete_list, omis, supprimer)

        _apply_report(report, tmp_dir, Path(install_dir), progress_cb)

        # Mettre à jour le marqueur d'installation
        marker_path = Path(install_dir) / ".gyboard_install.json"
        if marker_path.exists():
            marker = json.loads(marker_path.read_text(encoding="utf-8"))
        else:
            marker = {}
        marker["version"]    = report.version_src
        marker["updated_at"] = __import__("datetime").datetime.now().isoformat()
        marker_path.write_text(json.dumps(marker, indent=2, ensure_ascii=False), encoding="utf-8")

    except Exception as e:
        report.error = str(e)
    finally:
        if tmp_dir:
            gyboard.cleanup_workdir(tmp_dir)
    return report


# ── Source 2 : dépôt GitHub ───────────────────────────────────────────────────

def _github_api_latest(owner: str, repo: str) -> dict:
    """Retourne les infos de la dernière release GitHub (via API REST, sans auth)."""
    import urllib.request, json as _json
    url = f"https://api.github.com/repos/{owner}/{repo}/releases/latest"
    req = urllib.request.Request(url, headers={"User-Agent": "gykhamine-studio-updater"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return _json.loads(r.read())


def _git(git: str, args: list, cwd: str | None = None) -> None:
    """git avec l'environnement de l'appli (fenêtre d'identifiants si le dépôt est privé, pas d'invite sur un terminal absent) ;
    l'échec porte le message de git, pas seulement un code de sortie."""
    from . import git_support
    r = subprocess.run([git] + args, cwd=cwd, capture_output=True, text=True, timeout=600, env=git_support.clone_env(git))
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout or f"git {args[0]} : code {r.returncode}").strip()[-400:])


def _clone_or_pull(repo_url: str, branch: str, dest: Path,
                   progress_cb: Callable[[str], None] | None = None) -> None:
    """Clone ou pull un dépôt git dans dest."""
    git = shutil.which("git")
    if not git:
        raise RuntimeError(t("updater.py:r:216:27"))
    if (dest / ".git").exists():
        if progress_cb:
            progress_cb("git pull…")
        _git(git, ["pull", "origin", branch], cwd=str(dest))
    else:
        if progress_cb:
            progress_cb(f"git clone {repo_url} (branche {branch})…")
        dest.mkdir(parents=True, exist_ok=True)
        _git(git, ["clone", "--branch", branch, "--depth", "1", repo_url, str(dest)])


def diff_github(repo_url: str, branch: str, install_dir: Path,
                progress_cb: Callable[[str], None] | None = None, *, omis=()) -> UpdateReport:
    """Clone/pull le dépôt dans un dossier temporaire et calcule le diff."""
    report  = UpdateReport()
    tmp_dir = None
    try:
        tmp_dir = Path(tempfile.mkdtemp(prefix="gyboard_gh_"))
        _clone_or_pull(repo_url, branch, tmp_dir, progress_cb)

        # Version : lire depuis pyproject.toml ou .gyboard_meta.json ou git tag
        version_file = tmp_dir / "pyproject.toml"
        if version_file.exists():
            for line in version_file.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("version"):
                    report.version_src = line.split("=", 1)[-1].strip().strip('"\'')
                    break
        if not report.version_src:
            try:
                git = shutil.which("git") or "git"
                out = subprocess.check_output(
                    [git, "describe", "--tags", "--abbrev=0"],
                    cwd=str(tmp_dir), stderr=subprocess.DEVNULL, text=True
                )
                report.version_src = out.strip()
            except Exception:
                report.version_src = "?"

        info = gyboard.get_install_info(install_dir)
        report.version_dst = info.get("version", "?")

        src_tree    = _tree(tmp_dir)
        dst_tree    = _tree(Path(install_dir))
        delete_list = _read_delete_list(tmp_dir)
        report.actions = _compare(src_tree, dst_tree, delete_list, omis)
        report.entrees = _entrees(src_tree, dst_tree, delete_list, omis)
    except Exception as e:
        report.error = str(e)
    finally:
        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)
    return report


def update_from_github(repo_url: str, branch: str, install_dir: Path,
                       progress_cb: Callable[[str], None] | None = None, *, omis=(), supprimer=()) -> UpdateReport:
    """Clone/pull le dépôt et applique la mise à jour vers install_dir."""
    report  = UpdateReport()
    tmp_dir = None
    try:
        tmp_dir = Path(tempfile.mkdtemp(prefix="gyboard_gh_"))
        _clone_or_pull(repo_url, branch, tmp_dir, progress_cb)

        # Version
        version_file = tmp_dir / "pyproject.toml"
        if version_file.exists():
            for line in version_file.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("version"):
                    report.version_src = line.split("=", 1)[-1].strip().strip('"\'')
                    break
        if not report.version_src:
            try:
                git = shutil.which("git") or "git"
                out = subprocess.check_output(
                    [git, "describe", "--tags", "--abbrev=0"],
                    cwd=str(tmp_dir), stderr=subprocess.DEVNULL, text=True
                )
                report.version_src = out.strip()
            except Exception:
                report.version_src = "?"

        info = gyboard.get_install_info(install_dir)
        report.version_dst = info.get("version", "?")

        src_tree    = _tree(tmp_dir)
        dst_tree    = _tree(Path(install_dir))
        delete_list = _read_delete_list(tmp_dir)
        report.actions = _compare(src_tree, dst_tree, delete_list, omis, supprimer)

        _apply_report(report, tmp_dir, Path(install_dir), progress_cb)

        # Mettre à jour le marqueur
        marker_path = Path(install_dir) / ".gyboard_install.json"
        if marker_path.exists():
            marker = json.loads(marker_path.read_text(encoding="utf-8"))
        else:
            marker = {}
        marker["version"]    = report.version_src
        marker["github_url"] = repo_url
        marker["branch"]     = branch
        marker["updated_at"] = __import__("datetime").datetime.now().isoformat()
        marker_path.write_text(json.dumps(marker, indent=2, ensure_ascii=False), encoding="utf-8")

    except Exception as e:
        report.error = str(e)
    finally:
        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)
    return report


# ── Variantes asynchrones ────────────────────────────────────────────────────
# Les 4 fonctions ci-dessus font toutes de l'I/O potentiellement longue —
# réseau (`_github_api_latest`/`_clone_or_pull` : appel HTTPS GitHub, clone/
# pull git) et/ou disque (scan sha256 récursif de tout un projet via `_tree`,
# copie de fichiers) — jamais instantanée sur un gros projet ou une
# connexion lente. `widgets/update_dialog.py` (seul appelant actuel) évite
# déjà de geler l'interface en relançant chacune dans un `threading.Thread`
# manuel + `GLib.idle_add` pour ramener le résultat sur le thread GTK — soit
# exactement ce que fait `async_utils.run_async`, en dupliqué à 4 reprises.
# Les variantes `_async` ci-dessous offrent le même contrat que les
# fonctions synchrones (mêmes arguments, `UpdateReport` en résultat) mais
# construites sur `run_async`/`run_async_with_progress`, pour que ce fil
# d'exécution manuel n'ait plus à être réécrit à chaque nouvel appelant —
# les fonctions synchrones restent inchangées (CLI/tests, ou tout appelant
# qui gère déjà lui-même son threading, comme update_dialog.py aujourd'hui).

def diff_gyboard_async(gyboard_path: Path, install_dir: Path, password: str = "",
                       *, on_done=None, on_error=None) -> "threading.Thread":
    """Variante asynchrone de `diff_gyboard` (pur calcul de diff, aucune
    écriture). `on_done(report)` reçoit l'`UpdateReport` résultant."""
    def _work():
        return diff_gyboard(gyboard_path, install_dir, password)
    return run_async(_work, on_done=on_done, on_error=on_error)


def update_from_gyboard_async(gyboard_path: Path, install_dir: Path, password: str = "",
                              *, on_progress=None, on_done=None, on_error=None) -> "threading.Thread":
    """Variante asynchrone de `update_from_gyboard`. Si `on_progress` est
    fourni, il est rappelé sur le thread GTK principal à chaque message que
    `progress_cb` recevrait normalement (voir `run_async_with_progress`) ;
    sinon, se comporte comme un `run_async` simple. `on_done(report)` reçoit
    l'`UpdateReport` final, comme la version synchrone."""
    if on_progress is not None:
        def _work(report):
            return update_from_gyboard(gyboard_path, install_dir, password, progress_cb=report)
        return run_async_with_progress(_work, on_progress=on_progress, on_done=on_done, on_error=on_error)

    def _work_no_progress():
        return update_from_gyboard(gyboard_path, install_dir, password)
    return run_async(_work_no_progress, on_done=on_done, on_error=on_error)


def diff_github_async(repo_url: str, branch: str, install_dir: Path,
                      *, on_progress=None, on_done=None, on_error=None) -> "threading.Thread":
    """Variante asynchrone de `diff_github` (clone/pull réseau + diff).
    `on_progress` optionnel reçoit les mêmes messages que `progress_cb`
    (état du clone/pull) ; `on_done(report)` reçoit l'`UpdateReport` final."""
    if on_progress is not None:
        def _work(report):
            return diff_github(repo_url, branch, install_dir, progress_cb=report)
        return run_async_with_progress(_work, on_progress=on_progress, on_done=on_done, on_error=on_error)

    def _work_no_progress():
        return diff_github(repo_url, branch, install_dir)
    return run_async(_work_no_progress, on_done=on_done, on_error=on_error)


def update_from_github_async(repo_url: str, branch: str, install_dir: Path,
                             *, on_progress=None, on_done=None, on_error=None) -> "threading.Thread":
    """Variante asynchrone de `update_from_github` (clone/pull réseau +
    application). Mêmes paramètres `on_progress`/`on_done`/`on_error` que
    `diff_github_async`."""
    if on_progress is not None:
        def _work(report):
            return update_from_github(repo_url, branch, install_dir, progress_cb=report)
        return run_async_with_progress(_work, on_progress=on_progress, on_done=on_done, on_error=on_error)

    def _work_no_progress():
        return update_from_github(repo_url, branch, install_dir)
    return run_async(_work_no_progress, on_done=on_done, on_error=on_error)
