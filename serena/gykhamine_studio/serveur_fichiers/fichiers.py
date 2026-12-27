"""Dossiers, noms sûrs, codes, état, bac."""
from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import tempfile
import unicodedata
from pathlib import Path
from .reglages import (LONGUEUR_CODE, MARGE_DISQUE)


def dossier_personnel(utilisateur: str | None = None) -> Path:
    """Dossier personnel (~) de l'UTILISATEUR, jamais /root quand l'application tourne en root. `utilisateur` : celui de la session
    graphique ; inconnu, on prend le premier compte ordinaire connecté (/run/user/<uid>)."""
    if os.geteuid() != 0:
        return Path.home()
    import pwd
    try:
        if utilisateur:
            return Path(pwd.getpwnam(utilisateur).pw_dir)
        for uid in sorted(int(p.name) for p in Path("/run/user").iterdir() if p.name.isdigit()):
            if uid >= 1000:
                return Path(pwd.getpwuid(uid).pw_dir)
    except (KeyError, OSError):
        pass
    return Path.home()


def rendre_au_proprietaire(chemin, dossier) -> None:
    """Créé par root : `chemin` est donné au propriétaire de `dossier`, qui peut alors l'ouvrir, le modifier et le supprimer."""
    if os.geteuid() != 0:
        return
    try:
        s = os.stat(dossier)
        os.chown(chemin, s.st_uid, s.st_gid, follow_symlinks=False)
    except OSError:
        pass   # clé FAT, partage sans droits Unix


def telechargements(personnel: Path) -> Path:
    """Dossier des téléchargements de CET utilisateur (son user-dirs.dirs : « Téléchargements » en français), créé au besoin."""
    try:
        conf = (personnel / ".config" / "user-dirs.dirs").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        conf = ""
    m = re.search(r'^XDG_DOWNLOAD_DIR="(.+)"', conf, re.M)
    d = Path(m.group(1).replace("$HOME", str(personnel))) if m else None
    if d is None or not d.is_absolute() or d == personnel:
        d = next((p for n in ("Téléchargements", "Downloads") if (p := personnel / n).is_dir()), personnel / "Downloads")
    if not d.is_dir():
        d.mkdir(parents=True, exist_ok=True)
        rendre_au_proprietaire(d, d.parent)
    return d


def nom_sur(nom: str) -> str:
    """Nom de fichier sans chemin, sans caractère de contrôle, jamais caché (« .bashrc » devient « bashrc »)."""
    nom = unicodedata.normalize("NFC", nom or "").replace("\\", "/").rsplit("/", 1)[-1]
    nom = "".join(c for c in nom if c.isprintable()).strip().lstrip(". ")
    if not nom:
        return "fichier"
    base, ext = os.path.splitext(nom)
    ext = ext.encode()[:20].decode(errors="ignore")
    return base.encode()[:200].decode(errors="ignore") + ext


def avec_extension(nom: str, ext: str) -> str:
    """Code reçu en .txt : lui donne son extension finale (« - » : aucune). Le contenu n'est pas touché."""
    if not ext or not nom.lower().endswith(".txt"):
        return nom
    base = nom[:-4]
    if ext == "-":
        return base
    ext = ext.lstrip(".")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,19}", ext):
        raise ValueError(ext)
    return base if base.lower().endswith("." + ext.lower()) else f"{base}.{ext}"      # main.py.txt


def _reserver(dossier: Path, nom: str) -> Path:
    base, ext = os.path.splitext(nom)
    n = 1
    while True:
        cible = dossier / (nom if n == 1 else f"{base} ({n}){ext}")
        try:
            os.close(os.open(cible, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644))
            return cible
        except FileExistsError:
            n += 1


def nouveau_code() -> str:
    return f"{secrets.randbelow(10**LONGUEUR_CODE):0{LONGUEUR_CODE}d}"


def code_valide(code: str) -> bool:
    """Code de connexion accepté : 8 à 64 caractères ASCII visibles, sans espace (il voyage dans un en-tête HTTP)."""
    return 8 <= len(code) <= 64 and all("!" <= c <= "~" for c in code)


def suppression_permise(chemin, home, proteges=()) -> bool:
    """Garde-fou avant d'effacer un projet du disque : jamais un dossier système, personnel ou de Serena."""
    c, home = Path(chemin).resolve(), Path(home).resolve()
    proteges = [home, Path(__file__).resolve().parent.parent, *(Path(p).resolve() for p in proteges)]
    if any(p == c or p.is_relative_to(c) for p in proteges):
        return False
    if not any(c.is_relative_to(b) for b in (home, *proteges[2:], Path("/media"), Path("/mnt"), Path("/run/media"))):
        return False
    personnels = {"Desktop", "Bureau", "Documents", "Downloads", "Téléchargements", "Pictures", "Images", "Music", "Musique",
                  "Videos", "Vidéos", "Public", "Templates", "Modèles"}
    if c.is_relative_to(home):
        parties = c.relative_to(home).parts
        if parties[0].startswith(".") or len(parties) == 1 and parties[0] in personnels:
            return False
    return True


def lire_etat(fichier) -> dict:
    """État retenu du serveur (actif, code, port, pare-feu) ; {} si absent ou illisible."""
    try:
        etat = json.loads(Path(fichier).read_text(encoding="utf-8"))
        return etat if isinstance(etat, dict) else {}
    except (OSError, ValueError):
        return {}


def ecrire_etat(fichier, **champs) -> None:
    """Fusionne `champs` dans l'état ; écriture atomique, lisible par le seul propriétaire (le code est un jeton d'accès)."""
    fichier = Path(fichier)
    etat = {**lire_etat(fichier), **champs}
    try:
        fd, temp = tempfile.mkstemp(prefix=".etat-", dir=fichier.parent)   # créé en 0600
    except PermissionError as e:
        from ..droits import diagnostic, reprendre
        reprendre(fichier.parent)
        try:
            fd, temp = tempfile.mkstemp(prefix=".etat-", dir=fichier.parent)
        except PermissionError:
            raise PermissionError(e.errno, f"{e.strerror} ({diagnostic(fichier.parent)})", str(fichier.parent)) from e
    with os.fdopen(fd, "w", encoding="utf-8") as sortie:
        json.dump(etat, sortie)
    os.replace(temp, fichier)


def lister(dossier) -> list[tuple[str, int]]:
    """(nom, taille) des fichiers téléchargeables d'un dossier : fichiers ordinaires, ni cachés ni liens."""
    trouves = []
    try:
        with os.scandir(dossier) as entrees:
            for e in entrees:
                if not e.name.startswith(".") and e.is_file(follow_symlinks=False):
                    trouves.append((e.name, e.stat(follow_symlinks=False).st_size))
    except OSError:
        return []
    return sorted(trouves, key=lambda x: x[0].lower())


def preparer_partage(dossier) -> Path:
    """Crée le dossier d'une zone ; créé par root, il revient au propriétaire du dossier qui le contient."""
    d = Path(dossier)
    d.mkdir(parents=True, exist_ok=True)
    for chemin in (d.parent, d):
        rendre_au_proprietaire(chemin, chemin.parent)
    return d


def ajouter_au_bac(source, bac) -> Path:
    """Copie un fichier dans le bac (jamais d'écrasement) et renvoie la copie."""
    source, bac = Path(source), preparer_partage(bac)
    if not source.is_file():
        raise FileNotFoundError(str(source))
    if shutil.disk_usage(bac).free < source.stat().st_size + MARGE_DISQUE:
        raise OSError(28, os.strerror(28), str(bac))
    fd, temp = tempfile.mkstemp(prefix=".ajout-", suffix=".part", dir=bac)
    os.close(fd)
    try:
        shutil.copyfile(source, temp)
        cible = _reserver(bac, nom_sur(source.name))
        os.chmod(temp, 0o644)
        rendre_au_proprietaire(temp, bac)
        os.replace(temp, cible)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return cible
