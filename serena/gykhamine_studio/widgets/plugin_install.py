"""plugin_install — un plugin = UN DOSSIER (module pur, sans GTK ; testé dans tests/test_plugin_install.py).

Dans <dossier plugins>/ chaque plugin vit dans son propre dossier, ce qui permet des plugins complexes en plusieurs modules :

    plugins/mon_outil/plugin.json    <- élément à la racine qui SIGNALE un plugin : {"name": "Mon outil", "main": "plugin.py"}
    plugins/mon_outil/plugin.py      <- point d'entrée (même contrat que widgets/plugin_loader.py) ; "main" facultatif si plugin.py / main.py
    plugins/mon_outil/...            <- modules, données, sous-paquets du plugin (import absolu : `import mes_modules`)

Installer :
  • un fichier .py seul -> son dossier est créé automatiquement (<nom>/<fichier>.py + plugin.json écrit) ;
  • un dossier         -> copié tel quel (plugin.json créé s'il manque et que le point d'entrée est évident) ;
  • un .zip            -> décompressé (dossier racine unique ou non), puis traité comme un dossier.
Jamais d'écrasement : un nom pris devient <nom>_2, <nom>_3… Les anciens plugins (fichiers .py posés à la racine du dossier plugins)
continuent de fonctionner et de s'afficher."""
from __future__ import annotations
import json
import shutil
from pathlib import Path

MARKER = "plugin.json"
_ENTRY_NAMES = ("plugin.py", "main.py")
_IGNORE = shutil.ignore_patterns("__pycache__", ".git", ".venv", "venv", "node_modules")


def _manifest(folder: Path) -> dict | None:
    try:
        data = json.loads((folder / MARKER).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return None


def manifest_name(path: Path) -> str | None:
    """Nom lisible déclaré dans plugin.json du plugin dont `path` est le point d'entrée (None sinon)."""
    root = plugin_root(path)
    return (_manifest(root) or {}).get("name") if root != Path(path) else None


def entry_of(folder: Path) -> Path | None:
    """Point d'entrée d'un dossier-plugin (plugin.json présent) ; None si absent ou hors du dossier."""
    m = _manifest(folder)
    if m is None:
        return None
    folder = Path(folder)
    for name in ([m["main"]] if isinstance(m.get("main"), str) else list(_ENTRY_NAMES)):
        p = (folder / name).resolve()
        if p.is_file() and p.suffix == ".py" and p.is_relative_to(folder.resolve()):
            return folder / name
    return None


def list_entries(plugins_dir: Path) -> list[Path]:
    """Points d'entrée de tous les plugins : dossiers marqués plugin.json + anciens fichiers .py à la racine."""
    plugins_dir = Path(plugins_dir)
    if not plugins_dir.is_dir():
        return []
    out = [p for p in plugins_dir.glob("*.py") if p.is_file() and not p.name.startswith("_")]
    for d in plugins_dir.iterdir():
        if d.is_dir() and not d.name.startswith((".", "_")):
            e = entry_of(d)
            if e is not None:
                out.append(e)
    return sorted(out, key=lambda p: plugin_id(p).lower())


def plugin_root(path: Path) -> Path:
    """Dossier du plugin dont `path` est le point d'entrée ; `path` lui-même pour un ancien plugin-fichier."""
    p = Path(path)
    if (p.parent / MARKER).is_file():
        return p.parent
    return next((d for d in p.parent.parents if (d / MARKER).is_file() and entry_of(d) == p), p)   # point d'entrée dans un sous-dossier


def plugin_id(path: Path) -> str:
    """Identifiant d'un plugin : nom de son dossier (ancien plugin-fichier : nom du fichier sans .py)."""
    p = Path(path)
    root = plugin_root(p)
    return root.name if root != p else p.stem


def remove_plugin(path: Path) -> None:
    """Désinstalle : le dossier entier pour un plugin-dossier, le fichier pour un ancien plugin."""
    root = plugin_root(path)
    if root != Path(path):
        shutil.rmtree(root)
    else:
        root.unlink(missing_ok=True)


def _unique(plugins_dir: Path, name: str) -> Path:
    dest, n = plugins_dir / name, 2
    while dest.exists():
        dest, n = plugins_dir / f"{name}_{n}", n + 1
    return dest


def _write_marker(folder: Path, main: str, name: str) -> None:
    (folder / MARKER).write_text(json.dumps({"name": name, "main": main}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _guess_main(folder: Path) -> str | None:
    for n in _ENTRY_NAMES:
        if (folder / n).is_file():
            return n
    py = [p.name for p in folder.glob("*.py") if p.is_file() and not p.name.startswith("_")]
    return py[0] if len(py) == 1 else None


def install_file(plugins_dir: Path, src: Path) -> str:
    """Un .py seul : son dossier est créé automatiquement. Retourne le nom du dossier."""
    src = Path(src)
    dest = _unique(Path(plugins_dir), src.stem)
    dest.mkdir(parents=True)
    shutil.copy2(src, dest / src.name)
    _write_marker(dest, src.name, src.stem)
    return dest.name


def install_folder(plugins_dir: Path, src: Path, name: str | None = None) -> str | None:
    """Un dossier-plugin copié tel quel. None si on ne sait pas quel fichier est le point d'entrée."""
    src = Path(src)
    marked = (src / MARKER).is_file()
    main = entry_of(src).name if marked and entry_of(src) else (None if marked else _guess_main(src))
    if main is None:
        return None
    dest = _unique(Path(plugins_dir), name or src.name)
    shutil.copytree(src, dest, ignore=_IGNORE)
    if not marked:
        _write_marker(dest, main, src.name)
    return dest.name


def _install_tree(plugins_dir: Path, root: Path, name: str) -> list[str]:
    """Dossier (choisi ou extrait d'un zip) : un seul dossier racine sans marqueur est « ouvert » ; sans point d'entrée évident,
    chaque .py trouvé devient son propre plugin (comportement historique « tous les .py »)."""
    items = [p for p in root.iterdir() if not p.name.startswith((".", "__"))]
    if not (root / MARKER).is_file() and len(items) == 1 and items[0].is_dir():
        root, name = items[0], items[0].name
    done = install_folder(plugins_dir, root, name)
    if done:
        return [done]
    from .. import remote_fetch
    return [install_file(plugins_dir, f) for f in remote_fetch.find_py_files(root)]


def _noter(plugins_dir: Path, noms, genre: str, valeur: str, branche: str = "", sous=None) -> None:
    """Mémorise la source des plugins installés (addon_update.py : base de leur mise à jour)."""
    from .addon_update import ecrire_origine
    for n in noms:
        ecrire_origine(Path(plugins_dir) / n, genre, valeur, branche, (sous or {}).get(n, ""))
        from .. import etat_session
        etat_session.noter_travail("installation", Path(plugins_dir) / n)


def _rel(d: Path, racine: Path) -> str:
    r = Path(d).relative_to(racine).as_posix()
    return "" if r == "." else r


noter = _noter   # public : un appelant qui a téléchargé la source (adresse directe) y remplace le chemin temporaire par l'adresse


def install_sources(plugins_dir: Path, sources) -> list[str]:
    """Installe fichiers .py, dossiers et archives .zip locaux. Retourne les noms des dossiers-plugins créés ([] = rien de valide)."""
    from .. import remote_fetch
    plugins_dir, installed = Path(plugins_dir), []
    plugins_dir.mkdir(parents=True, exist_ok=True)   # dossier des plugins manquant : créé automatiquement
    for src in map(Path, sources):
        avant = len(installed)
        if src.is_file() and src.suffix.lower() == ".zip":
            tmp = remote_fetch.extract_zip_to_temp(src, plugins_dir, f"zip_{src.stem}")
            try:
                installed += _install_tree(plugins_dir, tmp, src.stem.lstrip("._") or "plugin")
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            _noter(plugins_dir, installed[avant:], "zip", str(src))
        elif src.is_file() and src.suffix == ".py" and not src.name.startswith("_"):
            installed.append(install_file(plugins_dir, src))
            _noter(plugins_dir, installed[avant:], "fichier", str(src))
        elif src.is_dir():
            installed += _install_tree(plugins_dir, src, src.name)
            _noter(plugins_dir, installed[avant:], "dossier", str(src))
    return installed


def installer_projet(plugins_dir: Path, racine: Path, entree: str) -> str:
    """Installe (ou met à jour) un projet plugin ou GTK ouvert. Ne remplace que ce qui vient de ce projet (FileExistsError sinon)."""
    from .addon_update import lire_origine
    plugins_dir, racine = Path(plugins_dir), Path(racine).resolve()
    cible, tmp = plugins_dir / racine.name, plugins_dir / f".tmp_{racine.name}"
    marque = (racine / MARKER).is_file()
    if cible.exists():
        origine = lire_origine(cible)
        if entry_of(cible) is None or not (origine["valeur"] == str(racine) if origine else marque):
            raise FileExistsError(str(cible))
    plugins_dir.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(tmp, ignore_errors=True)
    try:
        shutil.copytree(racine, tmp, ignore=_IGNORE)
        if not marque:
            _write_marker(tmp, entree, racine.name)
        if entry_of(tmp) is None:
            raise ValueError("gtk_entree")
        if (cible / "data").is_dir() and not (tmp / "data").exists():
            shutil.move(cible / "data", tmp / "data")   # données du plugin conservées à la mise à jour
        shutil.rmtree(cible, ignore_errors=True)
        tmp.rename(cible)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    _noter(plugins_dir, [cible.name], "dossier", str(racine))
    return cible.name


def _marked_folders(root: Path) -> list[Path]:
    """Dossiers-plugins (plugin.json + point d'entrée) d'un dépôt, les plus externes seulement."""
    out = []
    for d, sub, files in __import__("os").walk(root):
        sub[:] = [s for s in sub if s not in (".git", "__pycache__", "node_modules", ".venv", "venv")]
        if MARKER in files and entry_of(Path(d)) is not None:
            out.append(Path(d))
            sub.clear()
    return out


def install_from_github(plugins_dir: Path, text: str, via_tor: bool = False, ask_credentials: bool = True) -> list[str]:
    """Installe le ou les plugins d'un dépôt GitHub (adresse, …/tree/<branche>/<dossier> ou « qui/dépôt »), avec ou sans git (github_source.py).
    Un dépôt qui contient des plugin.json -> un plugin par dossier marqué ; sinon même règle qu'un dossier ou un zip (install_sources).
    Le dossier des plugins est créé s'il manque. Retourne les noms des dossiers-plugins créés ([] = rien de valide)."""
    from .. import github_source
    plugins_dir = Path(plugins_dir)
    plugins_dir.mkdir(parents=True, exist_ok=True)
    got = github_source.fetch(text, plugins_dir, via_tor=via_tor, ask_credentials=ask_credentials)
    try:
        if got.path.is_file():
            noms = install_sources(plugins_dir, [got.path])
            _noter(plugins_dir, noms, "git", text, got.spec.ref, {n: got.spec.subdir for n in noms})   # la source est le dépôt, pas le fichier temporaire
            return noms
        base, noms, sous = got.spec.subdir, [], {}
        marked = _marked_folders(got.path)
        for d in marked:
            n = install_folder(plugins_dir, d, (got.path.name if got.spec.subdir else got.spec.repo) if d == got.path else d.name)
            if n:
                noms.append(n)
                sous[n] = "/".join(x for x in (base, _rel(d, got.path)) if x)   # chemin du plugin dans le dépôt
        if not marked:
            noms = _install_tree(plugins_dir, got.path, got.path.name if got.spec.subdir else got.spec.repo)
            sous = {n: base for n in noms}
        _noter(plugins_dir, noms, "git", text, got.spec.ref, sous)
        return noms
    finally:
        got.cleanup()
