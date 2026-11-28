"""Détection des périphériques bloc (/sys/block) — utilitaire CORE, partagé
par les widgets natifs (ex: PartitionPickerRow) et par l'extension dd_dialog
(extensions_disponibles/), qui importe désormais ces fonctions d'ici plutôt
que de les dupliquer.

NOTE (async_utils) : module de logique pure, sans widget GTK.
_list_block_devices() énumère /sys/block ET lit plusieurs petits fichiers
par disque/partition (size, model, removable, /proc/mounts...) — sur une
machine à nombreux disques/partitions, ce cumul de lectures disque peut
être sensible. Elle est appelée depuis
widgets/partition_picker_row.py:_DiskScanDialog._populate() (grep
confirmé), sur un clic GTK ("💽 Scanner" / "🔄 Rescanner"), directement sur
le thread principal. _list_block_devices_async() ci-dessous offre
l'équivalent non bloquant via async_utils.run_async, à utiliser par ce
widget (hors périmètre de ce fichier) au lieu de l'appel synchrone actuel ;
_list_block_devices() elle-même reste inchangée (signature et
comportement) pour ne rien casser côté appelant existant."""
from __future__ import annotations
from .erreurs import journaliser_erreur, signaler_erreur
import json
import os
import re
from pathlib import Path

from .async_utils import run_async


def _human_size(n: int) -> str:
    if n <= 0:
        return "0 o"
    units = ["o", "Ko", "Mo", "Go", "To", "Po"]
    f = float(n)
    for u in units:
        if f < 1024 or u == units[-1]:
            return f"{f:.1f} {u}" if u != "o" else f"{int(f)} {u}"
        f /= 1024
    return f"{f:.1f} Po"


def _read_mounts() -> str:
    try:
        return Path("/proc/mounts").read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


def _is_mounted(devpath: str) -> bool:
    return any(line.split(" ", 1)[0] == devpath for line in _read_mounts().splitlines())


def _is_any_partition_mounted(diskname: str) -> bool:
    mounts = _read_mounts()
    return bool(re.search(rf"^/dev/{re.escape(diskname)}(p?\d+)?\s", mounts, re.MULTILINE))


def _mountpoint(devpath: str) -> str:
    for line in _read_mounts().splitlines():
        p = line.split(" ")
        if len(p) > 1 and p[0] == devpath:
            return p[1].replace("\\040", " ")
    return ""


def _labels() -> dict:
    """{'/dev/sdb1': 'DONNEES'} : nom du système de fichiers (by-label), sinon nom GPT (by-partlabel) — liens udev, aucun outil externe."""
    out = {}
    for sub in ("by-partlabel", "by-label"):   # by-label, lu en dernier, l'emporte
        try:
            for ln in (Path("/dev/disk") / sub).iterdir():
                brut = re.sub(rb"\\x([0-9a-fA-F]{2})", lambda m: bytes([int(m[1], 16)]), os.fsencode(ln.name))   # udev échappe en \xNN
                out["/dev/" + ln.resolve().name] = brut.decode("utf-8", "replace")
        except Exception:
            continue
    return out


def _list_block_devices() -> list[dict]:
    devices = []
    labels = _labels()
    sys_block = Path("/sys/block")
    if not sys_block.exists():
        return devices
    for entry in sorted(sys_block.iterdir()):
        name = entry.name
        if name.startswith(("loop", "ram", "zram", "dm-", "md")):
            continue
        try:
            sectors = int((entry / "size").read_text(encoding="utf-8").strip())
        except Exception:
            sectors = 0
        size_bytes = sectors * 512
        if size_bytes <= 0:
            continue
        model = ""
        for mp in (entry / "device" / "model", entry / "device" / "name"):
            try:
                model = mp.read_text(encoding="utf-8").strip()
                if model:
                    break
            except Exception:
                continue
        removable = False
        try:
            removable = (entry / "removable").read_text(encoding="utf-8").strip() == "1"
        except Exception:
            signaler_erreur()
        mounted = _is_any_partition_mounted(name)
        devices.append({
            "path": f"/dev/{name}", "display_name": name, "size_bytes": size_bytes,
            "model": model, "removable": removable, "mounted": mounted, "is_partition": False,
            "label": labels.get(f"/dev/{name}", ""), "mountpoint": _mountpoint(f"/dev/{name}"),
        })
        for part in sorted(entry.glob(f"{name}*")):
            if part.is_dir() and (part / "size").exists() and part.name != name:
                try:
                    psectors = int((part / "size").read_text(encoding="utf-8").strip())
                except Exception:
                    psectors = 0
                if psectors <= 0:
                    continue
                devices.append({
                    "path": f"/dev/{part.name}", "display_name": f"  └─ {part.name}",
                    "size_bytes": psectors * 512, "model": "", "removable": removable,
                    "mounted": _is_mounted(f"/dev/{part.name}"), "is_partition": True,
                    "label": labels.get(f"/dev/{part.name}", ""), "mountpoint": _mountpoint(f"/dev/{part.name}"),
                })
    return devices


def _list_block_devices_async(on_done=None, on_error=None) -> None:
    """Version non bloquante de _list_block_devices() : `on_done(devices)`
    est rappelé sur le thread GTK principal (voir async_utils.run_async)."""
    run_async(_list_block_devices, on_done=on_done, on_error=on_error)


def toggle_mount(dev: dict) -> tuple[bool, str]:
    """Monte (ou démonte si déjà monté) `dev` (entrée de _list_block_devices). Retourne (succès, point de montage ou erreur).
    Toujours avec les droits de l'utilisateur, via udisksctl (montage sous /run/media/<utilisateur>) : jamais de root
    (pas de pkexec/sudo). Sans udisksctl : erreur lisible, rien n'est monté."""
    import shutil, subprocess
    from .i18n import t
    path, monte = dev["path"], dev.get("mounted")
    nom = re.sub(r"[^\w.-]", "_", dev.get("label") or path.rsplit("/", 1)[-1])
    if not shutil.which("udisksctl"):
        return False, t("block_devices.py:no_udisks")
    from .config import as_session_user   # app relancée en root (live) : le montage reste celui de l'utilisateur réel (/run/media/<utilisateur>, visible dans Nautilus)
    cmd = as_session_user(["udisksctl", "unmount" if monte else "mount", "-b", path, "--no-user-interaction"])
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except Exception as e:  # noqa: BLE001 — jamais d'exception vers un callback GTK
        return False, f"{type(e).__name__}: {e}"
    if r.returncode != 0:
        return False, (r.stderr or r.stdout or "?").strip()
    try:
        from .config import DEFAULT_CONFIG
        memoriser_disque(DEFAULT_CONFIG["work_dir"], path, not monte)   # cache dans le dossier de travail : remonté seul au prochain démarrage
    except Exception:
        journaliser_erreur()
    return True, "" if monte else (_mountpoint(path) or nom)


# ── Cache des disques montés : rangé dans le dossier de travail, relu au démarrage AVANT l'interface ─────────────────
def cache_disques(wd) -> Path:
    """<dossier de travail>/conf/disques_montes.json : liste des identifiants stables (UUID=…, PARTUUID=…) à remonter au démarrage."""
    return Path(wd) / "conf" / "disques_montes.json"


def _id_stable(devpath: str) -> str:
    """Identifiant qui survit aux changements de /dev/sdX : UUID, sinon PARTUUID, sinon le chemin lui-même."""
    reel = os.path.realpath(devpath)
    for kind, d in (("UUID", "by-uuid"), ("PARTUUID", "by-partuuid")):
        try:
            for p in Path("/dev/disk", d).iterdir():
                if os.path.realpath(p) == reel:
                    return f"{kind}={p.name}"
        except OSError:
            signaler_erreur()
    return devpath


def _lire_cache(wd) -> list:
    try:
        v = json.loads(cache_disques(wd).read_text(encoding="utf-8"))
        return [x for x in v if isinstance(x, str)] if isinstance(v, list) else []
    except Exception:
        return []


def memoriser_disque(wd, devpath: str, monte: bool) -> None:
    """Ajoute (monté) ou retire (démonté) le disque du cache du dossier de travail. Jamais d'exception."""
    try:
        ident, ids = _id_stable(devpath), _lire_cache(wd)
        ids = [i for i in ids if i != ident] + ([ident] if monte else [])
        f = cache_disques(wd)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(ids, indent=1), encoding="utf-8")
    except Exception:
        signaler_erreur()


def remonter_disques_memorises(wd) -> list:
    """Au démarrage, avant toute interface : remonte (udisksctl, droits utilisateur) les disques du cache du dossier de travail ;
    un disque déjà monté ou absent est ignoré. Renvoie les identifiants en échec. Jamais d'exception."""
    import shutil, subprocess
    bad = []
    try:
        if not shutil.which("udisksctl"):
            return bad
        for ident in _lire_cache(wd):
            kind, _, val = ident.partition("=")
            dev = {"UUID": f"/dev/disk/by-uuid/{val}", "PARTUUID": f"/dev/disk/by-partuuid/{val}"}.get(kind, ident)
            if not os.path.exists(dev) or _is_mounted(os.path.realpath(dev)):
                continue
            from .config import as_session_user   # voir toggle_mount : jamais de montage au nom de root
            r = subprocess.run(as_session_user(["udisksctl", "mount", "-b", dev, "--no-user-interaction"]), capture_output=True, text=True, timeout=60)
            if r.returncode != 0:
                bad.append(ident)
    except Exception:
        journaliser_erreur()
    return bad
