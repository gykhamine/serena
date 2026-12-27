"""Ajouts aux cellules d'un notebook, chargés DANS le noyau (bibliothèque standard seule).

venv(python)   : les bibliothèques du venv du projet sont importables (et ses commandes passent devant avec « ! »).
recharger()    : les modules du projet modifiés sur le disque sont rechargés avant la cellule.
noter()        : après la cellule, retient la version chargée de chaque module du projet.
ouvrir(espace) : un chemin relatif absent de « notebook_script » est lu depuis la racine du projet (open, os, os.path, pathlib, glob,
                 sqlite3) ; les nouveaux fichiers restent dans « notebook_script ».
"""
import ast
import builtins
import glob
import importlib
import importlib.util
import io
import json
import os
import re
import shutil
import site
import sys
import types
from stat import S_ISDIR

_vus: dict = {}          # {nom de module: (date, taille) du source chargé}
_ajoutes: list = []      # entrées de sys.path venues du venv


def venv(python: str):
    racine = os.path.dirname(os.path.dirname(os.path.abspath(python))) if python else ""
    sites = []
    if racine and os.path.isfile(os.path.join(racine, "pyvenv.cfg")):
        # même version de Python que le noyau seulement : sinon les paquets compilés ne se chargeraient pas
        sites = [d for d in (os.path.join(racine, "lib", "python%d.%d" % sys.version_info[:2], "site-packages"),
                             os.path.join(racine, "Lib", "site-packages")) if os.path.isdir(d)]
    if _ajoutes and not set(sites) <= set(_ajoutes):      # venv changé ou supprimé
        sys.path[:] = [p for p in sys.path if p not in _ajoutes]
        _ajoutes.clear()
    if not sites:
        return
    if not _ajoutes:
        avant = list(sys.path)
        for d in sites:
            site.addsitedir(d)          # lit aussi les .pth (installations « pip install -e »)
        _ajoutes.extend(p for p in sys.path if p not in avant or p in sites)
    projet = [p for p in chemins if p in sys.path]        # le code du projet reste prioritaire
    reste = [p for p in sys.path if p not in projet and p not in _ajoutes]
    sys.path[:] = projet + _ajoutes + reste
    binaires = os.path.dirname(os.path.abspath(python))
    os.environ["VIRTUAL_ENV"] = racine
    os.environ["PATH"] = os.pathsep.join([binaires] + [p for p in os.environ.get("PATH", "").split(os.pathsep) if p != binaires])
    importlib.invalidate_caches()


chemins: list = []       # dossiers du projet placés en tête de sys.path (donnés par le serveur)


def _modules():
    """{nom: (module, source)} des modules du projet déjà importés, hors venv et bibliothèques."""
    base = os.path.realpath(os.environ.get("SERENA_PROJET") or "")
    trouves = {}
    for nom, module in list(sys.modules.items()):
        source = getattr(module, "__file__", None)
        if nom == "__main__" or not isinstance(source, str) or not source.endswith(".py"):
            continue
        reel = os.path.realpath(source)
        if not reel.startswith(base + os.sep) or "site-packages" in reel:
            continue
        trouves[nom] = (module, reel)
    return trouves


def _etat(source):
    s = os.stat(source)
    return s.st_mtime_ns, s.st_size


def noter():
    for nom, (_m, source) in _modules().items():
        try:
            _vus.setdefault(nom, _etat(source))
        except OSError:
            pass


def _importes(module, source):
    """Noms des modules qu'un source importe."""
    try:
        with io.open(source, "rb") as f:
            arbre = ast.parse(f.read())
    except (OSError, SyntaxError, ValueError):
        return set()
    noms = set()
    paquet = getattr(module, "__package__", "") or ""
    for n in ast.walk(arbre):
        if isinstance(n, ast.Import):
            noms.update(a.name for a in n.names)
        elif isinstance(n, ast.ImportFrom):
            try:
                base = importlib.util.resolve_name("." * n.level + (n.module or ""), paquet) if n.level else n.module
            except (ImportError, ValueError):
                continue
            noms.add(base)
            noms.update(base + "." + a.name for a in n.names)
    return noms


def recharger(espace: dict):
    modules = _modules()
    changes = []
    for nom, (_m, source) in modules.items():
        try:
            if nom in _vus and _vus[nom] != _etat(source):
                changes.append(nom)
        except OSError:
            pass
    if not changes:
        return
    ordre = list(changes)          # puis ceux qui les importent, de proche en proche
    deps = {nom: _importes(m, s) for nom, (m, s) in modules.items()}
    grandit = True
    while grandit:
        grandit = False
        for nom, d in deps.items():
            if nom not in ordre and d & set(ordre):
                ordre.append(nom)
                grandit = True
    importlib.invalidate_caches()
    erreur = None
    for nom in ordre:
        module, source = modules[nom]
        ancien = dict(module.__dict__)
        try:
            try:                    # un .pyc de la même seconde et de même taille masquerait la modification
                os.remove(importlib.util.cache_from_source(source))
            except (OSError, NotImplementedError):
                pass
            etat = _etat(source)
            importlib.reload(module)
            _vus[nom] = etat
        except Exception as exc:    # source en cours d'écriture : on réessaiera à la cellule suivante
            erreur = erreur or exc
            continue
        # « from module import f » déjà fait dans le notebook : f et les classes suivent la nouvelle version
        nouveaux = {id(v): module.__dict__.get(k) for k, v in ancien.items()
                    if isinstance(v, (types.FunctionType, type)) and getattr(v, "__module__", None) == nom}
        for k, v in list(espace.items()):
            if nouveaux.get(id(v)) is not None:
                espace[k] = nouveaux[id(v)]
    if erreur:
        raise erreur


def _relatif(chemin):
    """Chemin texte relatif, seulement quand le dossier courant est « notebook_script » ; sinon None."""
    projet = os.environ.get("SERENA_PROJET") or ""
    if not projet or isinstance(chemin, int):
        return None
    try:
        chemin = os.fspath(chemin)
        if not isinstance(chemin, str) or not chemin or os.path.isabs(chemin):
            return None
        if os.path.realpath(os.getcwd()) != os.path.realpath(os.path.join(projet, "notebook_script")):
            return None
    except (TypeError, ValueError, OSError):
        return None
    return chemin


def ouvrir(espace: dict):
    origine, stat, lstat, access = io.open, os.stat, os.lstat, os.access
    listdir, scandir, mkdir = os.listdir, os.scandir, os.mkdir

    def present(chemin):
        try:
            stat(chemin)
            return True
        except (OSError, ValueError):
            return False

    def dossier(chemin):      # le vrai « stat » : os.path.isdir verrait aussi la racine
        try:
            return S_ISDIR(stat(chemin).st_mode)
        except (OSError, ValueError):
            return False

    def racine(chemin):
        """Le même chemin sous la racine du projet s'il est absent ici et présent là-bas, sinon le chemin tel quel."""
        rel = _relatif(chemin)
        if rel is None or present(rel):
            return chemin
        autre = os.path.join(os.environ["SERENA_PROJET"], rel)
        return autre if present(autre) else chemin

    def creer_parent(chemin):
        """Écriture dans un dossier qui n'existe qu'à la racine : son pendant est créé dans « notebook_script »."""
        rel = _relatif(chemin)
        parent = os.path.dirname(rel) if rel else ""
        if parent and not present(parent) and os.path.isdir(os.path.join(os.environ["SERENA_PROJET"], parent)):
            os.makedirs(parent, exist_ok=True)

    def open_projet(file, mode="r", *args, **kwargs):
        if isinstance(mode, str):
            if set(mode) & set("wax"):
                creer_parent(file)
            else:
                file = racine(file)
        return origine(file, mode, *args, **kwargs)

    def stat_projet(path, *args, **kwargs):
        return stat(path if kwargs.get("dir_fd") is not None else racine(path), *args, **kwargs)

    def lstat_projet(path, *args, **kwargs):
        return lstat(path if kwargs.get("dir_fd") is not None else racine(path), *args, **kwargs)

    def access_projet(path, mode, *args, **kwargs):
        lecture = not mode & os.W_OK and kwargs.get("dir_fd") is None
        return access(racine(path) if lecture else path, mode, *args, **kwargs)

    def dossiers(path):
        """Les dossiers à lire pour un chemin relatif : celui d'ici, puis celui de la racine."""
        rel = _relatif(path)
        if rel is None:
            return [path]
        trouves = [d for d in (rel, os.path.join(os.environ["SERENA_PROJET"], rel)) if dossier(d)]
        return trouves or [path]

    def listdir_projet(path="."):
        noms = {}
        for d in dossiers(path):
            noms.update(dict.fromkeys(listdir(d)))
        return list(noms)

    class Entrees:
        def __init__(self, liste):
            self._it = iter(liste)

        def __iter__(self):
            return self

        def __next__(self):
            return next(self._it)

        def __enter__(self):
            return self

        def __exit__(self, *_):
            self.close()

        def close(self):
            self._it = iter(())

    def scandir_projet(path="."):
        lus = dossiers(path)
        if len(lus) == 1:
            return scandir(lus[0])
        entrees = {}
        for d in lus:
            with scandir(d) as it:
                for e in it:
                    entrees.setdefault(e.name, e)
        return Entrees(entrees.values())

    def mkdir_projet(path, mode=0o777, *args, **kwargs):
        if kwargs.get("dir_fd") is None:
            creer_parent(path)
        return mkdir(path, mode, *args, **kwargs)

    for ancien, nouveau in ((stat, stat_projet), (lstat, lstat_projet), (access, access_projet),
                            (listdir, listdir_projet), (scandir, scandir_projet), (mkdir, mkdir_projet)):
        for ensemble in (os.supports_dir_fd, os.supports_fd, os.supports_follow_symlinks, os.supports_effective_ids):
            if ancien in ensemble:      # shutil et os consultent ces ensembles
                ensemble.add(nouveau)
    os.stat, os.lstat, os.access = stat_projet, lstat_projet, access_projet
    os.listdir, os.scandir, os.mkdir = listdir_projet, scandir_projet, mkdir_projet
    builtins.open = io.open = espace["open"] = open_projet      # « open » de l'espace : IPython a le sien

    try:
        import sqlite3
        import sqlite3.dbapi2
    except ImportError:
        return
    connecter = sqlite3.connect

    def connect_projet(database, *args, **kwargs):
        return connecter(racine(database), *args, **kwargs)

    sqlite3.connect = sqlite3.dbapi2.connect = connect_projet


# ── lectures natives (OpenCV, h5py, programmes externes) : elles ignorent la redirection Python ───────────────────────
# Les fichiers de la racine que la cellule NOMME sont copiés dans « notebook_script » le temps de la cellule. Une copie
# intacte est retirée ensuite ; une copie modifiée reste, comme toute sortie. L'original n'est jamais touché.
_LISTE = ".serena_copies.json"      # écrite sur le disque : un noyau tué n'abandonne pas de copies périmées
TAILLE_MAX = 500 * 1024 * 1024


def _travail():
    return os.path.join(os.environ.get("SERENA_PROJET") or "", "notebook_script")


def _chaines(code: str):
    try:
        return [n.value for n in ast.walk(ast.parse(code)) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    except (SyntaxError, ValueError):      # cellule avec « ! » ou « % » : les textes entre guillemets
        return [m[1] for m in re.findall(r"""(["'])([^"'\n]+)\1""", code)]


def poser(code: str):
    retirer()
    projet, travail = os.environ.get("SERENA_PROJET") or "", _travail()
    if not projet or os.path.realpath(os.getcwd()) != os.path.realpath(travail):
        return
    racine, copies = os.path.realpath(projet), {}
    for nom in dict.fromkeys(_chaines(code)):
        if not nom or len(nom) > 1000 or "\0" in nom or "\n" in nom or os.path.isabs(nom):
            continue
        rel = os.path.normpath(nom)
        source, cible = os.path.join(racine, rel), os.path.join(travail, rel)
        try:
            if rel.startswith("..") or not os.path.realpath(source).startswith(racine + os.sep):
                continue
            # listdir et les vrais chemins : « exists » redirigé verrait la racine
            if os.path.basename(cible) in _ici(os.path.dirname(cible)) or not os.path.isfile(source):
                continue
            if os.path.getsize(source) > TAILLE_MAX:
                continue
            with io.open(source, "rb") as f:
                if f.read(15) == b"SQLite format 3":      # la base reste celle de la racine
                    continue
            _creer(os.path.dirname(rel), travail)
            shutil.copyfile(source, cible)
            copies[rel] = list(_etat(cible))
            with io.open(os.path.join(travail, _LISTE), "w", encoding="utf-8") as f:
                json.dump(copies, f)
        except (OSError, ValueError):
            pass


def _ici(dossier):
    """Contenu réel d'un dossier de « notebook_script », sans celui de la racine."""
    try:
        with os.scandir(os.path.abspath(dossier)) as it:      # chemin absolu : jamais redirigé
            return {e.name for e in it}
    except OSError:
        return set()


def _creer(rel, travail):
    chemin = travail
    for partie in rel.split(os.sep) if rel else []:
        chemin = os.path.join(chemin, partie)
        if partie not in _ici(os.path.dirname(chemin)):
            os.mkdir(chemin)


def retirer():
    travail = _travail()
    liste = os.path.join(travail, _LISTE)
    if _LISTE not in _ici(travail):
        return
    try:
        with io.open(liste, encoding="utf-8") as f:
            copies = json.load(f)
    except (OSError, ValueError):
        copies = {}
    for rel, etat in copies.items():
        cible = os.path.join(travail, rel)
        try:
            if list(_etat(cible)) != etat:
                continue
            os.remove(cible)
            dossier = os.path.dirname(cible)      # dossiers créés pour la copie et restés vides
            while dossier != travail and os.path.isdir(os.path.join(os.environ["SERENA_PROJET"], os.path.relpath(dossier, travail))):
                os.rmdir(dossier)
                dossier = os.path.dirname(dossier)
        except OSError:
            pass
    try:
        os.remove(liste)
    except OSError:
        pass
