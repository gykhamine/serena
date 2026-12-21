"""gy_machine.py — Détection du système live (live-boot Fedora / respin Gykhamine) vs installation persistante."""
from __future__ import annotations
from .erreurs import journaliser_erreur, signaler_erreur
from pathlib import Path



def _read(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8").strip()
    except Exception:
        return ""


def _live_cmdline_params() -> tuple[str, str]:
    """(rd.live.dir, rd.live.squashimg) lus sur /proc/cmdline, avec les
    valeurs par défaut de dracut-live si absents (LiveOS / squashfs.img)."""
    cmdline = _read("/proc/cmdline")
    live_dir, squashimg = "LiveOS", "squashfs.img"
    for tok in cmdline.split():
        if tok.startswith("rd.live.dir="):
            live_dir = tok.split("=", 1)[1] or live_dir
        elif tok.startswith("rd.live.squashimg="):
            squashimg = tok.split("=", 1)[1] or squashimg
    return live_dir, squashimg


_SQUASHFS_MAGIC = b"hsqs"  # little-endian magic squashfs, 4 premiers octets


def _is_squashfs_file(path: Path) -> bool:
    """Vérifie la signature magique squashfs en tête de fichier, pour ne
    jamais accepter par erreur un fichier annexe (résidu d'un ancien build,
    fichier de log, image de secours…) qui aurait la bonne taille ou le bon
    nom sans être un vrai squashfs. Sans ce contrôle, le dernier repli
    ci-dessous (premier fichier > 1 Mo) pouvait hasher n'importe quoi."""
    try:
        with open(path, "rb") as f:
            return f.read(4) == _SQUASHFS_MAGIC
    except Exception:
        return False


def _find_squashfs_in_live_media() -> str:
    """Chemin du squashfs directement sur le média live monté.

    Le média live (ISO/clé USB) reste monté sur /run/initramfs/live
    pendant toute la session — c'est le seul emplacement garanti stable
    après le pivot_root, contrairement au montage squashfs intermédiaire
    (souvent /run/rootfsbase) qui peut avoir été démonté.

    Chemin GRAVÉ EN DUR en priorité : /run/initramfs/live/live/Gykhamine
    (respin Gykhamine officiel, rd.live.dir=live rd.live.squashimg=Gykhamine).
    Testé avant tout calcul dynamique pour ne dépendre d'aucun parsing de
    /proc/cmdline — celui-ci n'intervient qu'en repli si ce chemin fixe
    est absent (autre respin, nom personnalisé, etc.).

    Chaque candidat est validé par sa signature magique squashfs avant
    d'être retenu (cf. _is_squashfs_file) : un nom ou une taille plausible
    ne suffit plus, il faut que le fichier soit réellement un squashfs.
    """
    base = Path("/run/initramfs/live")
    if not base.is_dir():
        return ""

    # Chemin fixe, gravé en dur : le respin Gykhamine officiel expose
    # toujours son squashfs à cet emplacement exact.
    hardcoded = base / "live" / "Gykhamine"
    if hardcoded.is_file() and _is_squashfs_file(hardcoded):
        return str(hardcoded)

    live_dir, squashimg = _live_cmdline_params()
    candidates = [
        base / live_dir / squashimg,
        base / live_dir / f"{squashimg}.img",
    ]
    for c in candidates:
        if c.is_file() and _is_squashfs_file(c):
            return str(c)
    # Dernier repli : parmi les fichiers du dossier live_dir plus grands que
    # 1 Mo, ne retenir que ceux dont la signature magique confirme un vrai
    # squashfs — triés par nom pour un ordre déterministe (iterdir() ne
    # garantit aucun ordre), et par taille décroissante en cas d'ambiguïté
    # pour privilégier l'image principale plutôt qu'un fragment annexe.
    d = base / live_dir
    if d.is_dir():
        found = [
            entry for entry in sorted(d.iterdir())
            if entry.is_file()
            and entry.stat().st_size > 1024 * 1024
            and _is_squashfs_file(entry)
        ]
        if found:
            found.sort(key=lambda p: p.stat().st_size, reverse=True)
            return str(found[0])
    return ""


def _find_squashfs_mount() -> tuple[str, str]:
    """(device, mountpoint) du premier montage squashfs trouvé, où qu'il soit.

    Ne PAS se limiter au montage sur '/' : sur un live-boot Debian/Ubuntu
    classique (casper, live-boot), le squashfs est monté ailleurs — ex.
    /run/live/rootfs/filesystem.squashfs — puis un overlayfs est monté sur
    '/' par-dessus. Chercher uniquement '/' de type squashfs rate donc TOUS
    ces systèmes live, qui sont pourtant le cas d'usage principal ici.
    """
    for line in _read("/proc/mounts").splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[2] == "squashfs":
            return parts[0], parts[1]
    return "", ""


def is_live_system() -> bool:
    """Détecte un système live, Fedora en premier (méthode officielle).

    Fedora (dracut-live, module 90dmsquash-live) ajoute systématiquement
    le paramètre noyau `rd.live.image` à la ligne de commande sur tout
    live-boot officiel (Workstation, spins, etc.) — c'est exactement le
    test utilisé par le propre script d'init de Fedora, livesys :
        strstr "`cat /proc/cmdline`" rd.live.image
    Contrairement à un montage squashfs, /proc/cmdline reste inchangé et
    lisible pendant toute la session (pas de risque de démontage après
    le pivot_root), donc plus fiable que d'aller chercher un point de
    montage squashfs qui peut avoir disparu.

    GARDE-FOU : /etc/gykhamine/persistent, posé une fois pour toutes par
    le programme d'installation sur une machine installée, court-circuite
    TOUJOURS les heuristiques ci-dessous et retourne False. Sans ça, un
    résidu squashfs/overlay mal nettoyé après installation peut faire
    remonter un faux positif "live" sur une machine installée, réarmant
    les comportements propres au live à chaque boot — cause vécue d'une
    boucle de reboot sur système persistant.
    """
    if Path("/etc/gykhamine/persistent").exists():
        return False

    cmdline = _read("/proc/cmdline")
    if cmdline and (
        "rd.live.image" in cmdline
        or "boot=live" in cmdline
        or "root=live:" in cmdline
        # Signaux additionnels observés sur le respin Gykhamine (dracut-live
        # avec nom de dossier/squashfs personnalisé, ex. rd.live.dir=live
        # rd.live.squashimg=Gykhamine) : présents uniquement sur un vrai
        # boot live, jamais sur une installation classique.
        or "rd.live.dir=" in cmdline
        or "rd.live.squashimg=" in cmdline
    ):
        return True

    # Repli filesystem : le média live (ISO/clé USB) reste monté en
    # permanence sur /run/initramfs/live pendant toute la session — sa
    # seule présence, avec le fichier squashfs dedans, suffit à conclure
    # qu'on est en live même si /proc/cmdline a été filtré/modifié.
    if _find_squashfs_in_live_media():
        return True

    device, _ = _find_squashfs_mount()
    if device:
        return True
    # Repli : overlay racine dont les options référencent encore un
    # squashfs (ex. lowerdir=.../filesystem.squashfs) — au cas où le point
    # de montage squashfs intermédiaire aurait déjà été démonté après pivot.
    for line in _read("/proc/mounts").splitlines():
        parts = line.split(None, 3)
        if len(parts) >= 4 and parts[1] == "/" and parts[2] == "overlay":
            if "squashfs" in parts[3]:
                return True
    return False


# Fichiers de log que des services système veulent ouvrir et qui n'existent pas sur le live (le message
# « Could not open file [...] No such file or directory » tombe alors dans le terminal). Tout est volatile en live :
# les créer vides au démarrage suffit, rien ne subsiste au redémarrage. (chemin, propriétaire/groupe système ou None)
_LIVE_LOG_FILES = (
    ("/var/log/sssd/sssd_kcm.log", "sssd"),
)


def ensure_live_log_files() -> None:
    """En système live uniquement : crée (dossier + fichier vide) les logs système manquants de _LIVE_LOG_FILES.
    Best-effort : sans droits suffisants ou hors live, ne fait rien et ne lève jamais."""
    try:
        if not is_live_system():
            return
        import os, shutil
        for path, owner in _LIVE_LOG_FILES:
            try:
                d = os.path.dirname(path)
                os.makedirs(d, mode=0o750, exist_ok=True)
                if not os.path.exists(path):
                    with open(path, "a", encoding="utf-8"):
                        pass
                    os.chmod(path, 0o600)
                if owner:
                    try:
                        shutil.chown(d, user=owner, group=owner); shutil.chown(path, user=owner, group=owner)
                    except (LookupError, PermissionError, OSError):
                        signaler_erreur()   # utilisateur de service absent ou pas root : le fichier existe quand même
            except OSError:
                signaler_erreur()
    except Exception:
        journaliser_erreur()


def dossier_travail_defaut() -> Path:
    """Dossier de travail PAR DÉFAUT : ~/Gykhamine, dans le dossier personnel de l'utilisateur de la session graphique.
    Toujours inscriptible par lui, en live comme en persistant (les emplacements du logiciel et le média live sont en lecture
    seule ou réservés à root : ils rendaient le navigateur et le reste fragiles). Sous sudo/pkexec, on reste sur le dossier
    de l'utilisateur d'origine, pas sur /root. L'utilisateur peut toujours choisir un autre dossier (Paramètres, GSC_WORK_DIR)."""
    import os
    try:
        import pwd
        u = os.environ.get("SUDO_USER") or os.environ.get("PKEXEC_UID")
        if u and os.geteuid() == 0:
            pw = pwd.getpwuid(int(u)) if u.isdigit() else pwd.getpwnam(u)
            return Path(pw.pw_dir) / "Gykhamine"
    except Exception:
        journaliser_erreur()
    return Path.home() / "Gykhamine"


_FS_FAT = {"vfat", "msdos", "exfat", "ntfs", "ntfs3"}   # sans droits Unix : tout y appartient à root, même après remontage (uid=/gid= ignorés)
_FS_RW = _FS_FAT | {"ext2", "ext3", "ext4", "btrfs", "xfs", "f2fs", "fuseblk"}   # iso9660/squashfs/udf : lecture seule par nature
_FS_ERR = {"vfat", "msdos", "exfat", "ntfs3", "ext2", "ext3", "ext4"}   # types qui acceptent errors=continue (btrfs/xfs/fuseblk le refuseraient)


def _montage_de(p: Path):
    """(point de montage, type, options) du montage qui contient p, d'après /proc/mounts (le plus profond, le dernier empilé l'emporte) ; None si introuvable."""
    p = p.resolve()
    found = None
    for line in _read("/proc/mounts").splitlines():
        f = line.split()
        if len(f) < 4:
            continue
        mp = f[1].replace("\\040", " ")
        if (p == Path(mp) or Path(mp) in p.parents) and (found is None or len(mp) >= len(found[0])):
            found = (mp, f[2], f[3].split(","))
    return found


def _peut_ecrire(d) -> bool:
    """Vrai test : l'utilisateur courant crée puis supprime un fichier dans d (os.access mentirait sur FAT)."""
    import os
    t = Path(d) / f".gy_ecriture_{os.getpid()}"
    try:
        t.touch()
        t.unlink()
        return True
    except OSError:
        return False


def lever_verrou(path) -> tuple[bool, tuple[str, str] | None]:
    """Appelé quand un dossier de travail est CHOISI (et au démarrage pour le dernier choix) : lève le verrou lecture seule du disque
    qui le porte, pour que l'utilisateur n'ait plus jamais à le faire à la main. Déjà inscriptible : rien n'est touché.
    1. mount -o remount,rw[,errors=continue] (root direct, sinon sudo -n, sinon pkexec) ; 2. mkdir -p ; 3. FAT/NTFS (tout à root) :
    montage « bind » du dossier avec remappage d'identifiants (X-mount.idmap), les deux sens essayés, chacun vérifié par une vraie écriture.
    Retourne (ok, (clé i18n du journal, argument) ou None). Ne lève jamais."""
    import os, subprocess
    try:
        p = Path(path)
        if p.is_dir() and _peut_ecrire(p):
            return True, None
        base = p
        while not base.exists() and base != base.parent:
            base = base.parent
        if not (m := _montage_de(base)):
            return False, ("gy_machine.py:log:unlock_fail", "mount not found")
        mp, fs, opts = m
        if fs not in _FS_RW:
            return False, ("gy_machine.py:log:unlock_fs", fs)
        pre = [] if os.geteuid() == 0 else (["sudo", "-n"] if subprocess.run(["sudo", "-n", "true"], capture_output=True, timeout=5).returncode == 0 else ["pkexec"])
        def sh(*cmd):
            r = subprocess.run(pre + list(cmd), capture_output=True, text=True, timeout=120)
            return r.returncode == 0, (r.stderr or r.stdout).strip() or f"code {r.returncode}"
        err = fs in _FS_ERR   # errors=continue : sans lui le noyau remet le disque en lecture seule à la première erreur du système de fichiers
        if ("ro" in opts or (err and "errors=continue" not in opts)) and not (res := sh("mount", "-o", "remount,rw" + (",errors=continue" if err else ""), mp))[0]:
            return False, ("gy_machine.py:log:unlock_fail", res[1])
        sh("mkdir", "-p", str(p))
        if _peut_ecrire(p):
            return True, ("gy_machine.py:log:unlock_ok", mp)
        if fs in _FS_FAT and os.geteuid() != 0:
            u, g = os.getuid(), os.getgid()
            for mpm in (f"u:{u}:0:1 g:{g}:0:1", f"u:0:{u}:1 g:0:{g}:1"):   # sens du remappage selon la version de util-linux : on vérifie, on ne devine pas
                sh("mount", "--bind", "-o", f"X-mount.idmap={mpm}", str(p), str(p))
                if _peut_ecrire(p):
                    return True, ("gy_machine.py:log:unlock_ok", mp)
                sh("umount", str(p))
        return False, ("gy_machine.py:log:unlock_fail", "not writable by user")
    except Exception as e:
        return False, ("gy_machine.py:log:unlock_fail", str(e))


def assurer_ecriture(chemin) -> tuple[bool, str]:
    """Avant d'ENREGISTRER un fichier (éditeur, enregistrer sous, notebook, fichier texte) : si le dossier qui le porte est en lecture
    seule (média live /run/initramfs/live, clé remise en lecture seule...), le remonte en lecture-écriture automatiquement
    (lever_verrou : root direct, sinon sudo -n, sinon pkexec) — comme la mise à jour et l'éditeur du .env. Vérifié à CHAQUE enregistrement :
    un disque repassé en lecture seule entre-temps est remonté de nouveau. Dossier déjà inscriptible : un simple test, rien n'est touché.
    Retourne (ok, message lisible si échec). Ne lève jamais."""
    try:
        d = Path(chemin).expanduser().parent
        if d.is_dir() and _peut_ecrire(d):
            return True, ""
        ok, info = lever_verrou(d)
        if ok:
            return True, ""
        from .i18n import tf
        return False, tf(info[0], info[1]) if info else "read-only"
    except Exception as e:
        journaliser_erreur()
        return False, str(e)
