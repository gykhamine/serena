"""extension_install — installer des extensions Serena (extensions.py) depuis un fichier, un dossier, un zip ou un dépôt GitHub (module pur, sans GTK).

Une extension = un dossier <plugins>/extensions/<id>/ contenant extension.py (contrat de extensions.ExtensionHost.discover).
Sources acceptées :
  • un .py seul     -> son dossier est créé automatiquement (<id>/extension.py + extension.json) ;
  • un dossier      -> lui-même s'il contient extension.py, sinon toutes les extensions qu'il contient (les plus externes) ;
  • un .zip         -> décompressé (extension à la racine ou dans des dossiers), puis traité comme un dossier ;
  • un dépôt GitHub -> récupéré avec ou sans git (github_source.py), puis traité comme un dossier.
Une version déjà installée sous le même nom est REMPLACÉE, son state.json conservé (extension_creator.installer). Un dossier ou un fichier du même nom
qui n'est pas une extension n'est jamais supprimé : il est signalé dans les conflits. Le dossier des extensions est créé s'il manque.
Rien n'est activé ici : une extension tourne dans le processus avec les droits de l'application, l'activation reste un choix de l'utilisateur."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from .. import remote_fetch
from . import extension_creator as ec

_SKIP = {"__pycache__", ".git", ".venv", "venv", "node_modules", "exports"}


def ident_pour(nom: str) -> str:
    """Identifiant de dossier valide pour un nom quelconque (« Mon-Repo-main » -> mon_repo_main)."""
    return nom if ec.id_valide(nom) else ec.id_depuis_nom(nom)


def find_extensions(root) -> list[Path]:
    """Dossiers-extensions (extension.py) sous root, à n'importe quelle profondeur ; seulement les plus externes."""
    root, out = Path(root), []
    if not root.is_dir():
        return out
    for d, sub, files in os.walk(root):
        sub[:] = sorted(s for s in sub if s not in _SKIP)
        if "extension.py" in files:
            out.append(Path(d))
            sub.clear()
    return out


def _installer_dossier(extensions_dir: Path, d: Path, nom: str, installed: list, conflits: list) -> None:
    """Copie d en <tmp>/<ident> (le nom du dossier EST l'identifiant) puis l'installe en remplaçant la version existante."""
    ident = ident_pour(nom)
    with tempfile.TemporaryDirectory(dir=extensions_dir, prefix=".__stage_") as tmp:
        cible = Path(tmp) / ident
        shutil.copytree(d, cible, ignore=ec._PAS_INSTALLE)
        try:
            installed.append(ec.installer(extensions_dir, cible).name)
        except FileExistsError:
            conflits.append(ident)


def _installer_arbre(extensions_dir: Path, root: Path, nom_racine: str, installed: list, conflits: list) -> None:
    for d in find_extensions(root):
        _installer_dossier(extensions_dir, d, nom_racine if d == root else d.name, installed, conflits)


def _noter(extensions_dir: Path, ids, genre: str, valeur: str, branche: str = "", sous=None) -> None:
    """Mémorise la source des extensions installées (addon_update.py : base de leur mise à jour)."""
    from .addon_update import ecrire_origine
    for i in ids:
        ecrire_origine(Path(extensions_dir) / i, genre, valeur, branche, (sous or {}).get(i, ""))
        from .. import etat_session
        etat_session.noter_travail("installation", Path(extensions_dir) / i)


def _rel(d: Path, racine: Path) -> str:
    r = Path(d).relative_to(racine).as_posix()
    return "" if r == "." else r


noter = _noter   # public : un appelant qui a téléchargé la source (adresse directe) y remplace le chemin temporaire par l'adresse


def install_sources(extensions_dir, sources) -> tuple[list[str], list[str]]:
    """Installe fichiers .py, dossiers et archives .zip locaux. Retourne (identifiants installés, identifiants en conflit) ; ([], []) = rien de valide."""
    extensions_dir = Path(extensions_dir)
    extensions_dir.mkdir(parents=True, exist_ok=True)   # dossier des extensions manquant : créé automatiquement
    installed, conflits = [], []
    for src in map(Path, sources):
        avant = len(installed)
        genre = "zip" if src.suffix.lower() == ".zip" and src.is_file() else ("fichier" if src.is_file() else "dossier")
        if src.is_file() and src.suffix.lower() == ".zip":
            tmp = remote_fetch.extract_zip_to_temp(src, extensions_dir, f"zip_{src.stem}")
            try:
                _installer_arbre(extensions_dir, tmp, src.stem, installed, conflits)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        elif src.is_file() and src.suffix == ".py" and not src.name.startswith("_"):
            with tempfile.TemporaryDirectory(dir=extensions_dir, prefix=".__stage_") as tmp:
                d = Path(tmp) / "src"
                d.mkdir()
                shutil.copy2(src, d / "extension.py")
                (d / "extension.json").write_text(json.dumps({"name": src.stem, "api": 1}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                _installer_dossier(extensions_dir, d, src.stem, installed, conflits)
        elif src.is_dir():
            _installer_arbre(extensions_dir, src, src.name, installed, conflits)
        _noter(extensions_dir, installed[avant:], genre, str(src))
    return installed, conflits


def install_from_github(extensions_dir, text: str, via_tor: bool = False, ask_credentials: bool = True) -> tuple[list[str], list[str]]:
    """Installe la ou les extensions d'un dépôt GitHub (adresse, …/tree/<branche>/<dossier> ou « qui/dépôt »), avec ou sans git. Même retour qu'install_sources."""
    from .. import github_source
    extensions_dir = Path(extensions_dir)
    extensions_dir.mkdir(parents=True, exist_ok=True)
    got = github_source.fetch(text, extensions_dir, via_tor=via_tor, ask_credentials=ask_credentials)
    try:
        if got.path.is_file():
            res = install_sources(extensions_dir, [got.path])
            _noter(extensions_dir, res[0], "git", text, got.spec.ref, {i: got.spec.subdir for i in res[0]})   # la source est le dépôt, pas le fichier temporaire
            return res
        installed, conflits = [], []
        nom = got.path.name if got.spec.subdir else got.spec.repo
        _installer_arbre(extensions_dir, got.path, nom, installed, conflits)
        sous = {}
        for d in find_extensions(got.path):   # chemin de chaque extension dans le dépôt
            sous[ident_pour(nom if d == got.path else d.name)] = "/".join(x for x in (got.spec.subdir, _rel(d, got.path)) if x)
        _noter(extensions_dir, installed, "git", text, got.spec.ref, sous)
        return installed, conflits
    finally:
        got.cleanup()
