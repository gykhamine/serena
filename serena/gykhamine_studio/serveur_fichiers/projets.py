"""Export ZIP, installation, comparaison."""
from __future__ import annotations
try:
    from ..i18n import tf
except ImportError:
    from i18n import tf

from ..recherche_fichiers import CONTENT_MAX, IGNORED_DIRS, normaliser, rang, scan_contents
import hashlib
import io
import os
import shutil
import stat
import subprocess
import tempfile
import threading
import zipfile
import zlib
from pathlib import Path
from .reglages import (BLOC, FICHIER_EXCLUSIONS, MARGE_DISQUE)
from .fichiers import (nom_sur, preparer_partage, rendre_au_proprietaire)


def _origine_zip(chemin: Path) -> str:
    """Dossier du projet dont ce ZIP est l'export (inscrit en commentaire), sinon chaîne vide."""
    try:        # la fin du fichier suffit : ZipFile lirait tout l'index, des secondes pour un gros projet
        with open(chemin, "rb") as f:
            f.seek(max(0, f.seek(0, os.SEEK_END) - 65557))
            fin = f.read()
    except OSError:
        return ""
    i = fin.rfind(b"PK\x05\x06")
    if i < 0 or len(fin) < i + 22:
        return ""
    return fin[i + 22:i + 22 + int.from_bytes(fin[i + 20:i + 22], "little")].decode("utf-8", errors="surrogateescape")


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


# Bruit conventionnel, sans rôle dans le fonctionnement : jamais mis dans le ZIP téléchargé.
BRUIT_DOSSIERS = {".git", ".hg", ".svn", ".github", ".gitlab", ".circleci", ".devcontainer", ".idea",
                  "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".tox", ".nox", ".cache",
                  ".ipynb_checkpoints", "htmlcov", "__MACOSX", ".gyboard_corbeille"}
BRUIT_FICHIERS = {".git", ".DS_Store", "Thumbs.db", "desktop.ini", ".coverage"}     # « .git » : fichier des sous-modules et worktrees
BRUIT_SUFFIXES = ("~", ".swp", ".swo", ".bak", ".orig", ".rej", ".tmp", ".log")


def _est_bruit(chemin: Path, dossier: bool) -> bool:
    """`dossier` : vrai dossier (un lien symbolique est jugé comme un fichier)."""
    nom = chemin.name
    if not dossier:
        return nom in BRUIT_FICHIERS or nom.endswith(BRUIT_SUFFIXES)
    if nom == "node_modules":       # écarté seulement si package.json permet de le réinstaller
        return (chemin.parent / "package.json").is_file()
    return nom in BRUIT_DOSSIERS or (chemin / "pyvenv.cfg").is_file()      # venv : lourd, et inutilisable ailleurs


def _copier_projet(racine: Path, copie: Path, interdits: set[Path]) -> None:
    """Copie le projet dans `copie`, sans le bruit (`_est_bruit`) ni les exclusions. Les liens symboliques restent des liens (jamais suivis).
    `interdits` : les dossiers de l'export lui-même, s'ils se trouvent dans le projet."""
    exclus = lire_exclusions(racine)

    def ignorer(courant, noms):
        ecartes = set()
        for n in noms:
            chemin = Path(courant, n)
            mode = chemin.lstat().st_mode
            if (chemin.relative_to(racine).as_posix() in exclus or chemin in interdits
                    or _est_bruit(chemin, stat.S_ISDIR(mode))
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
        from .edition import _serena
        raise OSError(_serena("i18n").tf("serveur_fichiers:page_fp_copie_incomplete", source, motif, len(exc.args[0]))) from exc


def _zipper(copie: Path, sortie: str, origine: str) -> None:
    """Zippe tout le contenu de `copie`, dossiers vides et liens symboliques compris, sous le nom du projet."""
    with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
        z.comment = origine.encode("utf-8", errors="surrogateescape")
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
    """Expose le projet : écrit dans `dossier` un <nom>.zip vide, qui ne porte que l'origine (le contenu est zippé au téléchargement).
    Réexporter un projet remplace son ancien fichier ; un autre projet de même nom reçoit « <nom> (2).zip »."""
    racine, dossier = Path(os.path.abspath(racine)), preparer_partage(dossier).resolve()   # un projet lié garde son nom
    if not racine.is_dir():
        raise NotADirectoryError(str(racine))
    nom, origine = nom_sur(racine.name), str(racine)
    fd, temp = tempfile.mkstemp(prefix=".export-", suffix=".part", dir=dossier)
    os.close(fd)
    try:
        with zipfile.ZipFile(temp, "w") as z:
            z.comment = origine.encode("utf-8", errors="surrogateescape")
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


DUREE_CACHE = 10        # secondes pendant lesquelles un ZIP construit est resservi
_cache_zip: dict[str, tuple] = {}        # origine -> (empreinte, fichier temporaire, minuterie)
_verrou_cache = threading.Lock()


def _etat_projet(racine: Path) -> str:
    """Empreinte des noms, tailles et dates de ce qui est exporté : un commit seul ne fait pas reconstruire le ZIP."""
    h = hashlib.sha256()
    for courant, sous, fichiers in os.walk(racine):
        sous[:] = sorted(d for d in sous if os.path.islink(os.path.join(courant, d)) or not _est_bruit(Path(courant, d), True))
        for n in [*sous, *sorted(f for f in fichiers if not _est_bruit(Path(courant, f), False))]:
            chemin = os.path.join(courant, n)
            try:
                s = os.lstat(chemin)
            except OSError:
                continue
            h.update(f"{chemin}\0{s.st_mode}\0{s.st_size}\0{s.st_mtime_ns}\0".encode("utf-8", errors="surrogateescape"))
    return h.hexdigest()


def _oublier_zip(origine: str, temp: str) -> None:
    with _verrou_cache:
        if origine in _cache_zip and _cache_zip[origine][1] == temp:
            del _cache_zip[origine]
        if os.path.exists(temp):
            os.unlink(temp)


def _zip_en_cache(origine: str, dossier) -> Path:
    """ZIP du projet, construit à la demande dans un fichier temporaire. Périmé : supprimé et reconstruit."""
    racine = Path(origine).resolve()
    if not racine.is_dir():
        raise NotADirectoryError(str(racine))
    with _verrou_cache:
        etat = _etat_projet(racine)
        ancien = _cache_zip.pop(origine, None)
        if ancien:
            ancien[2].cancel()
        if ancien and ancien[0] == etat and os.path.exists(ancien[1]):
            temp = ancien[1]
        else:
            if ancien and os.path.exists(ancien[1]):
                os.unlink(ancien[1])
            fd, temp = tempfile.mkstemp(prefix="serena-zip-", suffix=".zip")
            os.close(fd)
            try:
                with tempfile.TemporaryDirectory(prefix="serena-export-") as travail:
                    travail = Path(travail).resolve()
                    copie = travail / (Path(origine).name or "projet")
                    _copier_projet(racine, copie, {travail, Path(dossier).resolve()})
                    _zipper(copie, temp, origine)
            except BaseException:
                os.unlink(temp)
                raise
        minuterie = threading.Timer(DUREE_CACHE, _oublier_zip, (origine, temp))
        minuterie.daemon = True
        minuterie.start()
        _cache_zip[origine] = (etat, temp, minuterie)
    return Path(temp)


_prets: dict[str, tuple] = {}            # origine -> (empreinte, ZIP prêt) ; tenu à jour en arrière-plan
_verrou_prets = threading.Lock()         # une construction à la fois


def _dossier_prets() -> str:
    return tempfile.mkdtemp(prefix="serena-prets-", dir="/var/tmp" if os.path.isdir("/var/tmp") else None)   # sur disque, pas en mémoire


def preparer_zip(origine: str, dossier, prets: str) -> Path:
    """ZIP à jour du projet dans `prets` : reconstruit seulement si le projet a changé ; l'ancien reste servi pendant ce temps."""
    racine = Path(origine).resolve()
    if not racine.is_dir():
        raise NotADirectoryError(str(racine))
    with _verrou_prets:
        etat, ancien = _etat_projet(racine), _prets.get(origine)
        if ancien and ancien[0] == etat and os.path.exists(ancien[1]):
            return Path(ancien[1])
        fd, temp = tempfile.mkstemp(suffix=".zip", dir=prets)
        os.close(fd)
        try:
            with tempfile.TemporaryDirectory(prefix="serena-export-", dir=prets) as travail:
                travail = Path(travail).resolve()
                copie = travail / (Path(origine).name or "projet")
                _copier_projet(racine, copie, {travail, Path(dossier).resolve()})
                _zipper(copie, temp, origine)
        except BaseException:
            os.unlink(temp)
            raise
        _prets[origine] = (etat, temp)
        if ancien and os.path.exists(ancien[1]):
            os.unlink(ancien[1])          # un téléchargement en cours garde son fichier ouvert
        return Path(temp)


def zip_pret(origine: str) -> Path | None:
    """Le ZIP déjà prêt, sans rien vérifier ni attendre."""
    entree = _prets.get(origine)
    return Path(entree[1]) if entree and os.path.exists(entree[1]) else None


def installer_projet(archive, projets, nom: str = "", secours: str = "projet") -> Path:
    """Extrait un zip en <projets>/<nom> (jamais d'écrasement : « nom (2) »). Le dossier unique qui enveloppe tout est retiré.
    Refuse les chemins et les liens qui sortent du projet ; les hooks Git du zip ne sont pas installés."""
    projets = preparer_partage(projets).resolve()
    with zipfile.ZipFile(archive) as z:
        entrees = []
        for info in z.infolist():
            parties = [p for p in info.filename.split("/") if p not in ("", ".")]
            if info.filename.startswith("/") or ".." in parties or "\0" in info.filename:
                raise ValueError(info.filename)
            if parties and parties[0] != "__MACOSX":
                entrees.append((parties, info))
        racines = {p[0] for p, _i in entrees}
        enveloppe = len(racines) == 1 and all(len(p) > 1 or i.is_dir() for p, i in entrees)
        if enveloppe:
            nom = nom.strip() or next(iter(racines))
            entrees = [(p[1:], i) for p, i in entrees if len(p) > 1]
        if not entrees:
            raise ValueError(tf("serveur_fichiers:page_srv_zip_vide"))
        nom = nom_sur(nom.strip() or secours.strip() or "projet")
        if shutil.disk_usage(projets).free < sum(i.file_size for _p, i in entrees) + MARGE_DISQUE:
            raise OSError(28, os.strerror(28), str(projets))
        with tempfile.TemporaryDirectory(prefix=".installation-", dir=projets) as travail:
            racine = Path(travail).resolve() / "p"
            racine.mkdir()
            liens = []
            for parties, info in entrees:
                if any(parties[i:i + 2] == [".git", "hooks"] for i in range(len(parties))):
                    continue
                chemin, mode = racine.joinpath(*parties), info.external_attr >> 16
                if info.is_dir():
                    chemin.mkdir(parents=True, exist_ok=True)
                    continue
                chemin.parent.mkdir(parents=True, exist_ok=True)
                if stat.S_ISLNK(mode):
                    liens.append((chemin, z.read(info).decode("utf-8", errors="surrogateescape")))
                    continue
                with z.open(info) as source, open(chemin, "xb") as sortie:
                    shutil.copyfileobj(source, sortie, BLOC)
                os.chmod(chemin, 0o755 if mode & 0o111 else 0o644)
            for chemin, vise in liens:      # après les fichiers : rien n'est écrit à travers un lien
                if not chemin.parent.resolve().is_relative_to(racine):
                    raise ValueError(str(chemin.relative_to(racine)))
                os.symlink(vise, chemin)
            for chemin, _vise in liens:     # une fois tous posés : un lien peut passer par un autre
                if not chemin.resolve().is_relative_to(racine):
                    raise ValueError(str(chemin.relative_to(racine)))
            for courant, sous, fichiers in os.walk(racine):
                for n in [".", *sous, *fichiers]:
                    rendre_au_proprietaire(os.path.join(courant, n), projets)
            n = 1
            while os.path.lexists(cible := projets / (nom if n == 1 else f"{nom} ({n})")):
                n += 1
            os.rename(racine, cible)
    return cible


def dans_projet(racine, relatif: str, caches: bool = False) -> Path:
    """Chemin du projet que la page peut voir et écrire. Refuse (ValueError) : caché (dont « .. » et .git), __pycache__,
    exclu de l'export (serena_excludes.txt) et tout ce qui passe par un lien symbolique."""
    parties = [p for p in relatif.split("/") if p not in ("", ".")]
    exclus = lire_exclusions(racine)
    # `caches` : les fichiers cachés sont admis à la demande ; « .. » et .git jamais
    if any(p.startswith(".") and (not caches or p == ".." or p.lower() == ".git") or p == "__pycache__" or "\0" in p or "/".join(parties[:i + 1]) in exclus
           for i, p in enumerate(parties)):
        raise ValueError(relatif)
    chemin = Path(racine).resolve().joinpath(*parties)
    if chemin.resolve() != chemin:
        raise ValueError(relatif)
    return chemin


def contient_protege(racine, dossier: Path, caches: bool) -> bool:
    """Le dossier contient-il ce que la page ne voit pas : un chemin exclu de l'export et, si `caches`, un fichier caché
    (.gitkeep et __pycache__ ne comptent pas) ?"""
    base, exclus = Path(racine).resolve(), lire_exclusions(racine)
    for courant, dossiers, fichiers in os.walk(dossier):
        dossiers[:] = [d for d in dossiers if d != "__pycache__"]
        for n in (*dossiers, *fichiers):
            if (Path(courant) / n).relative_to(base).as_posix() in exclus or (caches and n.startswith(".") and n != ".gitkeep"):
                return True
    return False


def contenu_dossier(racine, relatif: str, caches: bool = False) -> dict:
    """Un niveau du projet : {"dossiers": [nom], "fichiers": [(nom, taille)]}."""
    dossiers, fichiers = [], []
    with os.scandir(dans_projet(racine, relatif, caches)) as entrees:
        for e in entrees:
            try:
                dans_projet(racine, f"{relatif}/{e.name}", caches)
            except ValueError:
                continue
            if e.is_dir(follow_symlinks=False):
                dossiers.append(e.name)
            elif e.is_file(follow_symlinks=False):
                fichiers.append((e.name, e.stat(follow_symlinks=False).st_size))
    return {"dossiers": sorted(dossiers, key=str.lower), "fichiers": sorted(fichiers, key=lambda x: x[0].lower())}


def chercher(racine, requete: str, contenu: bool) -> tuple[list, bool]:
    """[(chemin relatif, n° de ligne ou 0, extrait)], et True s'il y en a davantage. Seuls les fichiers que la page voit."""
    base, q = str(Path(racine).resolve()), normaliser(requete.strip())
    if not q:
        return [], False
    def visible(rel):
        try:
            dans_projet(racine, rel)
            return True
        except ValueError:
            return False
    if contenu:
        maxi, trouves = CONTENT_MAX, [(os.path.relpath(p, base), n, t) for p, n, t in
                                      scan_contents(base, q, False, lambda: False, normaliser, requete.strip())]
    else:
        maxi, trouves = 30, []
        for courant, dossiers, fichiers in os.walk(base):
            dossiers[:] = [d for d in dossiers if d not in IGNORED_DIRS and not d.startswith(".")]
            trouves += [(os.path.relpath(os.path.join(courant, f), base), 0, "") for f in fichiers if q in normaliser(f)]
        trouves.sort(key=lambda r: rang(os.path.basename(r[0]), q, r[0]))
    out = []
    for r in trouves:
        if visible(r[0]):
            out.append(r)
            if len(out) > maxi:
                break
    return out[:maxi], len(out) > maxi


def _etat_git(racine, base: str) -> list[tuple[str, str]]:
    """[(état git, chemin relatif à « base »)] ; liste vide hors dépôt git."""
    def git(*args):
        return subprocess.run(["git", "-C", str(racine), *args], capture_output=True, check=True, timeout=20).stdout.decode(errors="surrogateescape")
    try:
        prefixe = git("rev-parse", "--show-prefix").strip() + base
        champs = iter(git("status", "--porcelain", "-z", "-uall", "--", ".").split("\0"))
    except (OSError, subprocess.SubprocessError):
        return []
    chemins = []
    for champ in champs:
        if champ and champ[3:].startswith(prefixe):
            chemins.append((champ[:2], champ[3 + len(prefixe):]))
        if champ[:1] in ("R", "C"):
            next(champs, None)      # ancien nom d'un renommage
    return chemins


def modifies_git(racine, base: str) -> list[str]:
    """Chemins (relatifs à « base ») modifiés ou nouveaux d'après git."""
    return [chemin for _etat, chemin in _etat_git(racine, base)]


def plan_git(racine) -> dict[str, list[str]]:
    """Ce que le prochain commit enverra, rangé comme le plan de l'onglet « Envoyer »."""
    plan = {"nouveaux": [], "modifies": [], "supprimes": []}
    for etat, chemin in _etat_git(racine, ""):
        plan["supprimes" if "D" in etat else "nouveaux" if etat == "??" or "A" in etat else "modifies"].append(chemin)
    return plan


def empreinte(donnees: bytes) -> str:
    return hashlib.sha256(donnees).hexdigest()


def _crc(chemin: Path) -> int:
    crc = 0
    with open(chemin, "rb") as f:
        while bloc := f.read(BLOC):
            crc = zlib.crc32(bloc, crc)
    return crc


def fichiers_identiques(racine, entrees) -> dict:
    """« entrees » : [[nom dans le zip, crc32, taille]]. Renvoie {nom: fichier du projet au même contenu}.
    Le zip peut être emballé dans des dossiers : on retient le nombre de dossiers à ôter qui retrouve le plus de fichiers."""
    meilleur, crcs = {}, {}
    for k in range(5):
        trouves = {}
        for nom, crc, taille in entrees:
            parties = nom.split("/")[k:]
            if not parties or parties[-1] in ("", ".gyboard_delete.txt") or ".." in nom.split("/"):
                continue
            try:
                f = dans_projet(racine, "/".join(parties))
                if f.is_file() and f.stat().st_size == taille:
                    if f not in crcs:
                        crcs[f] = _crc(f)
                    if crcs[f] == crc:
                        trouves[nom] = (f, crc)
            except (OSError, ValueError):
                continue
        if len(trouves) > len(meilleur):
            meilleur = trouves
    return meilleur


def completer_zip(donnees: bytes, identiques: dict) -> bytes:
    """Remet dans le zip reçu les fichiers non envoyés : le moteur de mise à jour reçoit la même chose qu'avant."""
    tampon = io.BytesIO(donnees)
    with zipfile.ZipFile(tampon, "a", zipfile.ZIP_DEFLATED) as z:
        for nom, (fichier, crc) in identiques.items():
            contenu = fichier.read_bytes()
            if zlib.crc32(contenu) != crc:
                from .edition import _serena
                raise ValueError(_serena("i18n").tf("serveur_fichiers:page_fp_modifie_envoi", nom))
            z.writestr(nom, contenu)
    return tampon.getvalue()
