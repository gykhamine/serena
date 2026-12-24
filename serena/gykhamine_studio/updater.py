"""Moteur de mise à jour .gyboard — Serena
=====================================================
Deux sources supportées :
  • Fichier local .gyboard / .zip, ou dossier  (update_from_gyboard)
  • Dépôt GitHub                               (update_from_github)

Le calcul et l'application sont ceux de la mise à jour de Serena (serena_update.py + maj_appliquer.py), pour un projet
(`analyser(..., projet=True)`) : un seul moteur, plus de copie.
  1. Comparer la source à la cible (sha256) : fichier nouveau ou différent → ajouté / remplacé, identique → ignoré
  2. fichier absent de la source            → conservé (sauf .gyboard_delete.txt)
  3. éléments absents de la source (report.entrees) : un dossier absent = UNE entrée ; « Supprimer » (copie d'abord dans
     .gyboard_corbeille/<date>/) ou « Omettre » (oublié volontairement, voir maj_choix.py) ; par défaut rien n'est touché
  4. un .py de la source qui ne compile pas → mise à jour refusée avant toute écriture
  5. application tout ou rien (écriture atomique, retour arrière en cas d'échec), source revérifiée juste avant d'écrire,
     élévation (sudo/pkexec) et remontage en lecture-écriture si le dossier est protégé

UpdateReport est une dataclass simple utilisée par update_dialog.py pour
afficher l'aperçu avant application et le résumé après.
"""
from __future__ import annotations
import json, shutil, subprocess, threading
from datetime import datetime
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import gyboard, serena_update
from .async_utils import run_async, run_async_with_progress
from .i18n import t, tf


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
    decalage: tuple = ()        # dossiers entre la cible choisie et la racine réellement appariée

    @property
    def adds(self)   -> list[FileAction]: return [a for a in self.actions if a.action == "add"]
    @property
    def updates(self)-> list[FileAction]: return [a for a in self.actions if a.action == "update"]
    @property
    def deletes(self)-> list[FileAction]: return [a for a in self.actions if a.action == "delete"]
    @property
    def keeps(self)  -> list[FileAction]: return [a for a in self.actions if a.action == "keep"]


# ── Moteur commun (celui de Serena) ───────────────────────────────────────────

def _version_depot(src: Path) -> str:
    """Version du dépôt cloné : pyproject.toml, sinon dernier tag git."""
    f = src / "pyproject.toml"
    if f.exists():
        for ligne in f.read_text(encoding="utf-8").splitlines():
            if ligne.strip().startswith("version"):
                return ligne.split("=", 1)[-1].strip().strip('"\'')
    try:
        return subprocess.check_output([shutil.which("git") or "git", "describe", "--tags", "--abbrev=0"],
                                       cwd=str(src), stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return "?"


def _marquer(dst: Path, **champs) -> None:
    """Marqueur d'installation (.gyboard_install.json) : version et date de la dernière mise à jour."""
    p = Path(dst) / ".gyboard_install.json"
    marker = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    p.write_text(json.dumps({**marker, **champs, "updated_at": datetime.now().isoformat()}, indent=2, ensure_ascii=False), encoding="utf-8")


def _mise_a_jour(genre: str, valeur: str, branche: str, install_dir: Path, report: UpdateReport, omis, supprimer,
                 progress_cb, appliquer: bool) -> None:
    """Analyse la source avec serena_update.analyser (jamais d'écriture), remplit le rapport, puis — si `appliquer` — écrit avec
    serena_update.appliquer. `supprimer` : fichiers absents de la source que l'utilisateur a cochés « Supprimer »."""
    plan = serena_update.analyser(genre, valeur, branche, Path(install_dir), omis=omis, projet=True)
    try:
        if genre == "git":
            report.version_src = _version_depot(plan.source)
        report.entrees = plan.entrees
        report.decalage = plan.decalage
        report.actions = [*(FileAction(r, "add", t("updater.py:v:121:50")) for r in plan.nouveaux),
                          *(FileAction(r, "update", t("updater.py:v:123:53")) for r in plan.modifies),
                          *(FileAction(r, "delete", t("updater.py:v:130:53")) for r in plan.supprimes)]
        if not appliquer:
            return
        plan.a_supprimer = {e.cle for e in plan.entrees if e.fichiers and set(e.fichiers) <= set(supprimer or ())}
        report.actions += [FileAction(r, "delete", t("updater.py:choisi")) for r in plan.a_supprimer_orphelins]
        serena_update.appliquer(plan)
        for a in report.actions:
            if progress_cb:
                progress_cb(tf("updater.py:r:108:32", a.rel) if a.action == "delete"
                            else tf("updater.py:r:102:28", 'Ajouté' if a.action == 'add' else 'Mis à jour', a.rel))
    finally:
        plan.nettoyer()


# ── Source 1 : fichier .gyboard / .zip (ou dossier) ───────────────────────────

def _depuis_gyboard(gyboard_path: Path, install_dir: Path, password: str, omis, supprimer, progress_cb, appliquer: bool) -> UpdateReport:
    report, tmp_dir = UpdateReport(), None
    try:
        src = Path(gyboard_path)
        if src.is_dir():   # dossier : utilisé tel quel, comme source « dossier » de la mise à jour de Serena
            report.version_src = "?"
            dossier = src
        else:
            report.version_src = gyboard.read_meta(src, password).get("version", "?")
            dossier = tmp_dir = gyboard.unpack_to_memory(src, password)
        report.version_dst = gyboard.get_install_info(install_dir).get("version", "?")
        _mise_a_jour("dossier", str(dossier), "", install_dir, report, omis, supprimer, progress_cb, appliquer)
        if appliquer:
            _marquer(install_dir, version=report.version_src)
    except Exception as e:
        report.error = str(e)
    finally:
        if tmp_dir:
            gyboard.cleanup_workdir(tmp_dir)
    return report


def diff_gyboard(gyboard_path: Path, install_dir: Path,
                 password: str = "", *, omis=()) -> UpdateReport:
    """Calcule le UpdateReport entre un .gyboard (source) et un dossier installé (cible).
    Ne modifie rien — pur calcul de diff."""
    return _depuis_gyboard(gyboard_path, install_dir, password, omis, (), None, False)


def update_from_gyboard(gyboard_path: Path, install_dir: Path,
                        password: str = "",
                        progress_cb: Callable[[str], None] | None = None, *, omis=(), supprimer=()) -> UpdateReport:
    """Applique la mise à jour depuis un fichier .gyboard vers install_dir."""
    return _depuis_gyboard(gyboard_path, install_dir, password, omis, supprimer, progress_cb, True)


# ── Source 2 : dépôt GitHub ───────────────────────────────────────────────────

def _github_api_latest(owner: str, repo: str) -> dict:
    """Retourne les infos de la dernière release GitHub (via API REST, sans auth)."""
    import urllib.request, json as _json
    url = f"https://api.github.com/repos/{owner}/{repo}/releases/latest"
    req = urllib.request.Request(url, headers={"User-Agent": "gykhamine-studio-updater"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return _json.loads(r.read())


def _depuis_github(repo_url: str, branch: str, install_dir: Path, progress_cb, omis, supprimer, appliquer: bool) -> UpdateReport:
    report = UpdateReport()
    try:
        if progress_cb:
            progress_cb(f"git clone {repo_url} (branche {branch})…")
        report.version_dst = gyboard.get_install_info(install_dir).get("version", "?")
        _mise_a_jour("git", repo_url, branch, install_dir, report, omis, supprimer, progress_cb, appliquer)
        if appliquer:
            _marquer(install_dir, version=report.version_src, github_url=repo_url, branch=branch)
    except Exception as e:
        report.error = str(e)
    return report


def diff_github(repo_url: str, branch: str, install_dir: Path,
                progress_cb: Callable[[str], None] | None = None, *, omis=()) -> UpdateReport:
    """Clone le dépôt dans un dossier temporaire et calcule le diff."""
    return _depuis_github(repo_url, branch, install_dir, progress_cb, omis, (), False)


def update_from_github(repo_url: str, branch: str, install_dir: Path,
                       progress_cb: Callable[[str], None] | None = None, *, omis=(), supprimer=()) -> UpdateReport:
    """Clone le dépôt et applique la mise à jour vers install_dir."""
    return _depuis_github(repo_url, branch, install_dir, progress_cb, omis, supprimer, True)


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
