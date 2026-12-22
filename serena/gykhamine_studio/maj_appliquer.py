"""maj_appliquer.py — Copie les fichiers d'une mise à jour, tout ou rien. Bibliothèque standard uniquement : ce fichier est aussi
exécuté tel quel en root (`python3 -I -c <source>`, demande JSON sur l'entrée) quand le dossier du logiciel est protégé."""
import errno, hashlib, json, os, subprocess, sys
from pathlib import Path

_MESSAGES = {"ui2.011": "path refused: {0}", "ui2.012": "cannot remount as writable ({0}): {1}",
             "ui2.013": "the source changed since the analysis: {0}"}
try:
    from .i18n import tf
except ImportError:
    def tf(cle, *args):
        return _MESSAGES[cle].format(*args)


def _sous(racine: Path, rel: str) -> Path:
    p = (racine / rel).resolve()
    if racine.resolve() not in p.parents:
        raise ValueError(tf("ui2.011", rel))
    return p


def _ecrire(dst: Path, data: bytes, mode: int, proprio=None) -> None:
    """Écriture atomique : fichier temporaire voisin puis remplacement."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(f".{dst.name}.maj{os.getpid()}")
    for essai in (1, 2):
        try:
            with open(tmp, "wb") as f:
                f.write(data); f.flush(); os.fsync(f.fileno())   # vidé sur la clé AVANT de passer au fichier suivant : pas d'écriture en masse
            try:
                os.chmod(tmp, mode)
                if proprio and os.geteuid() == 0:
                    os.chown(tmp, *proprio)
            except OSError:
                pass   # FAT/exFAT/NTFS (média live /run/initramfs/live sur clé) : pas de droits Unix, le refus est normal et sans conséquence
            os.replace(tmp, dst)
            return
        except OSError as e:
            if essai == 2 or e.errno != errno.EROFS or os.geteuid() != 0:
                raise
            _remonter(dst.parent)   # repassée en lecture seule entre-temps : remontée, puis ce fichier est réécrit
        finally:
            tmp.unlink(missing_ok=True)


def appliquer(source: str, cible: str, copier: dict, supprimer: list, corbeille: str = "") -> None:
    """copier = {chemin relatif: sha256 attendu}. corbeille = dossier (relatif à la cible) où copier chaque fichier avant de le supprimer ;
    vide = suppression sans copie. En cas d'échec, les fichiers déjà touchés sont remis comme avant."""
    src, dst = Path(source), Path(cible)
    contenus = {}
    for rel, sha in copier.items():          # tout est lu et vérifié AVANT la première écriture
        data = _sous(src, rel).read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError(tf("ui2.013", rel))
        contenus[rel] = data
    avant = []                               # (chemin, ancien contenu ou None, mode, propriétaire)
    try:
        for rel in [*contenus, *supprimer]:
            d = _sous(dst, rel)
            if os.geteuid() == 0:            # la partition a pu repasser en lecture seule depuis le fichier précédent : vérifiée à chaque fichier
                _lever_ro(dst, [rel, *([f"{corbeille}/{rel}"] if corbeille and rel not in contenus else [])])
            st = d.stat() if d.exists() else None
            parent = (st or dst.stat())
            proprio = (parent.st_uid, parent.st_gid)
            mode = st.st_mode & 0o7777 if st else (0o755 if rel.endswith(".sh") else 0o644)
            avant.append((d, d.read_bytes() if st else None, mode, proprio))
            if rel in contenus:
                _ecrire(d, contenus[rel], mode, proprio)
            else:
                if corbeille and st and avant[-1][1] is not None:   # copie de sécurité avant de supprimer
                    _ecrire(_sous(dst, f"{corbeille}/{rel}"), avant[-1][1], mode, proprio)
                d.unlink(missing_ok=True)
            if d.suffix == ".py":            # cache compilé périmé
                for pyc in d.parent.glob(f"__pycache__/{d.stem}.*.pyc"):
                    pyc.unlink(missing_ok=True)
    except BaseException:
        for d, data, mode, proprio in reversed(avant):
            if data is None:
                d.unlink(missing_ok=True)
            else:
                _ecrire(d, data, mode, proprio)
        raise
    finally:
        os.sync()   # UN seul vidage de tous les disques : chaque fichier est déjà sur le support (fsync dans _ecrire)
    racine = dst.resolve()
    for rel in supprimer:                    # un dossier dont tout le contenu a été supprimé disparaît aussi (jamais un dossier non vide)
        d = _sous(dst, rel).parent
        while d != racine and racine in d.parents:
            try:
                d.rmdir()
            except OSError:
                break
            d = d.parent


def _montage(p: Path):
    trouve = None
    for ligne in Path("/proc/mounts").read_text().splitlines():
        f = ligne.split()
        mp = f[1].replace("\\040", " ")
        if (p == Path(mp) or Path(mp) in p.parents) and (trouve is None or len(mp) >= len(trouve[0])):
            trouve = (mp, f[3].split(","), f[2])
    return trouve


_NATURELLE = ("iso9660", "squashfs", "udf")                                   # lecture seule par nature : aucun remontage possible
_ERR_CONTINUE = ("vfat", "msdos", "exfat", "ntfs3", "ext2", "ext3", "ext4")   # acceptent errors=continue (sinon le noyau remet le disque en lecture seule à la première erreur)


def _a_lever(dst: Path, rels) -> dict:
    """Pour CHAQUE fichier à écrire ou supprimer : la partition qui le porte (un sous-dossier peut être un autre montage que la racine
    du logiciel, ex. /run/initramfs/live). Retourne {point de montage: (options, type)} des seules partitions en lecture seule."""
    ro = {}
    for rel in rels:
        base = _sous(dst, rel).parent
        while not base.exists() and base != base.parent:
            base = base.parent
        m = _montage(base.resolve())
        if m and "ro" in m[1]:
            ro[m[0]] = (m[1], m[2])
    return ro


def _lever_mont(mp: str, opts, fs: str) -> None:
    if fs in _NATURELLE:   # le remontage échouerait ; message clair pour l'interface
        sys.exit(f"LECTURE_SEULE_NATURELLE:{mp} ({fs})")
    mode = "remount,rw" + (",errors=continue" if fs in _ERR_CONTINUE and "errors=continue" not in opts else "")
    r = subprocess.run(["mount", "-o", mode, mp], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(tf("ui2.012", mp, r.stderr.strip()))


def _lever_ro(dst: Path, rels) -> None:
    """Pour chaque fichier de `rels` : si sa partition est en lecture seule, la remonte en lecture-écriture (root seulement) avant d'y écrire."""
    for mp, (opts, fs) in _a_lever(dst, rels).items():
        _lever_mont(mp, opts, fs)


def _remonter(p: Path) -> None:
    """Remonte la partition qui porte `p` si elle est repassée en lecture seule."""
    while not p.exists() and p != p.parent:
        p = p.parent
    m = _montage(p.resolve())
    if m and "ro" in m[1]:
        _lever_mont(m[0], m[1], m[2])


def _principal() -> None:
    """Mode root : lève la lecture seule des partitions touchées (comme l'éditeur du .env : la partition RESTE ensuite en
    lecture-écriture, le logiciel doit pouvoir s'y mettre à jour et écrire ses réglages), puis applique (chaque fichier est revérifié)."""
    demande = json.load(sys.stdin)
    _MESSAGES.update(demande.pop("messages", {}))
    dst = Path(demande["cible"])
    corbeille = demande.get("corbeille") or ""
    _lever_ro(dst, [*demande["copier"], *demande["supprimer"], *([corbeille + "/x"] if corbeille else [])])
    try:
        appliquer(**demande)
    except Exception as e:
        sys.exit(f"{type(e).__name__}: {e}")
    os.sync()


if __name__ == "__main__":
    _principal()
