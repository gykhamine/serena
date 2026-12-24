"""etat_systeme — batterie, durée de fonctionnement, volumes et débits réseau de la machine. Sans GTK : la page du serveur
de fichiers et la barre d'activité affichent les mêmes lignes. Lecture seule de /proc et /sys. Tests : tests/test_etat_systeme.py"""
from __future__ import annotations

import os
import re
import time
from pathlib import Path

PROC, SYS = Path("/proc"), Path("/sys")
_RESEAU = ("nfs", "nfs4", "cifs", "smb3", "fuseblk", "fuse.sshfs")
_VIRTUELS = ("/dev/loop", "/dev/ram", "/dev/zram")
CLES_SYSTEME = ("sys_titre", "sys_batterie", "sys_sans_batterie", "sys_charge", "sys_decharge", "sys_pleine", "sys_uptime",
                "sys_depuis", "sys_volumes", "sys_libres", "sys_non_monte", "sys_reseau", "sys_coupee",
                "sys_systeme", "sys_support", "sys_disque", "sys_wifi", "sys_cable")


def _lire(chemin) -> str:
    try:
        return Path(chemin).read_text(errors="replace").strip()
    except OSError:
        return ""


def batteries() -> list[tuple[str, int, str]]:
    """[(nom, pourcentage, état)] des batteries de la machine (pas celles des souris et autres périphériques)."""
    trouvees = []
    for d in sorted((SYS / "class/power_supply").glob("*")):
        charge = _lire(d / "capacity")
        if _lire(d / "type") == "Battery" and _lire(d / "scope") != "Device" and charge.isdigit():
            trouvees.append((d.name, min(int(charge), 100), _lire(d / "status")))
    return trouvees


def uptime() -> float:
    mots = _lire(PROC / "uptime").split()
    return float(mots[0]) if mots else 0.0


def volumes(statvfs=os.statvfs) -> list[tuple[str, str, int, int]]:
    """[(point de montage, périphérique, octets libres, octets au total)], un par périphérique."""
    vus, trouves = set(), []
    montages = [ligne.split()[:3] for ligne in _lire(PROC / "mounts").splitlines()]
    montages = [[re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), x) for x in m] for m in montages if len(m) == 3]
    for source, point, genre in sorted(montages, key=lambda m: len(m[1])):
        utile = source.startswith("/dev/") and not source.startswith(_VIRTUELS) or genre in _RESEAU or point == "/"
        if not utile or source in vus and point != "/":
            continue
        try:
            s = statvfs(point)
        except OSError:
            continue
        if s.f_blocks:
            vus.add(source)
            trouves.append((point, source, s.f_bavail * s.f_frsize, s.f_blocks * s.f_frsize))
    return trouves


def non_montes() -> list[tuple[str, int]]:
    """[(disque, taille)] des supports amovibles branchés mais non montés (leur espace libre est inconnu)."""
    montes = {os.path.basename(os.path.realpath(ligne.split()[0])) for ligne in _lire(PROC / "mounts").splitlines()
              if ligne.startswith("/dev/")}
    trouves = []
    for d in sorted((SYS / "block").glob("*")):
        secteurs = _lire(d / "size")
        parts = {p.name for p in d.glob(d.name + "*")}
        if _lire(d / "removable") == "1" and secteurs.isdigit() and int(secteurs) and not montes & (parts | {d.name}):
            trouves.append((d.name, int(secteurs) * 512))
    return trouves


def compteurs() -> dict[str, tuple[int, int]]:
    """{carte: (octets reçus, octets envoyés)} depuis le démarrage, boucle locale exclue."""
    cartes = {}
    for ligne in _lire(PROC / "net/dev").splitlines():
        nom, sep, reste = ligne.partition(":")
        champs = reste.split()
        if sep and len(champs) >= 9 and nom.strip() != "lo":
            cartes[nom.strip()] = (int(champs[0]), int(champs[8]))
    return cartes


def taille(octets: float) -> str:
    for unite in ("o", "Ko", "Mo", "Go"):
        if octets < 1024:
            return f"{octets:.0f} {unite}" if unite == "o" else f"{octets:.1f} {unite}"
        octets /= 1024
    return f"{octets:.1f} To"


def duree(secondes: float) -> str:
    minutes = int(secondes // 60)
    jours, minutes = divmod(minutes, 1440)
    heures, minutes = divmod(minutes, 60)
    return (f"{jours} j " if jours else "") + f"{heures} h {minutes:02d} min"


def nom_volume(point: str, t: dict) -> str:
    """Nom lisible d'un volume : jamais de chemin ni de périphérique (la page s'adresse à un utilisateur)."""
    if point == "/":
        return t["sys_systeme"]
    if point == "/run/initramfs/live":
        return t["sys_support"]
    return os.path.basename(point.rstrip("/")) or t["sys_disque"]


def nom_carte(nom: str, t: dict) -> str:
    return t["sys_wifi"] if nom.startswith("wl") else t["sys_cable"] if nom.startswith(("en", "eth")) else nom


def rapport(t: dict, delai: float = 1.0) -> dict:
    """{"batterie": % ou None, "cartes": [{titre, lignes: [{nom, detail, plein}]}], "texte": les mêmes en lignes}.
    `t` : libellés (clés de TEXTES). Les débits sont mesurés pendant `delai` secondes ; 0 : seulement la batterie."""
    bat = batteries()
    pourcent = round(sum(b[1] for b in bat) / len(bat)) if bat else None
    if not delai:
        return {"batterie": pourcent, "cartes": [], "texte": ""}
    avant, debut = compteurs(), time.monotonic()
    time.sleep(delai)
    apres, ecoule, actif = compteurs(), time.monotonic() - debut, uptime()
    etats = {"Charging": t["sys_charge"], "Discharging": t["sys_decharge"], "Full": t["sys_pleine"]}
    ligne = lambda nom, detail, plein=None: {"nom": nom, "detail": detail, "plein": plein}
    energie = [ligne(f"{p} %", etats.get(etat, ""), p) for _nom, p, etat in bat] or [ligne(t["sys_sans_batterie"], "")]
    marche = [ligne(duree(actif), t["sys_depuis"] + " " + time.strftime("%d/%m/%Y %H:%M", time.localtime(time.time() - actif)))]
    disques = [ligne(nom_volume(point, t), f"{taille(libre)} {t['sys_libres']} / {taille(total)}", round(100 * (total - libre) / total))
               for point, _source, libre, total in volumes()]
    disques += [ligne(nom, f"{t['sys_non_monte']}, {taille(total)}") for nom, total in non_montes()]
    reseau = []
    for nom, (recu, envoye) in sorted(apres.items()):
        r0, e0 = avant.get(nom, (recu, envoye))
        coupee = _lire(SYS / "class/net" / nom / "operstate") == "down"
        reseau.append(ligne(nom_carte(nom, t), t["sys_coupee"] if coupee else
                            f"↓ {taille(max(recu - r0, 0) / ecoule)}/s   ↑ {taille(max(envoye - e0, 0) / ecoule)}/s"))
    cartes = [{"titre": titre, "lignes": lignes} for titre, lignes in (
        ("🔋 " + t["sys_batterie"], energie), ("⏱ " + t["sys_uptime"], marche),
        ("💾 " + t["sys_volumes"], disques), ("🌐 " + t["sys_reseau"], reseau))]
    texte = "\n\n".join("\n".join([c["titre"]] + [f"{l['nom']} : {l['detail']}" if l["detail"] else l["nom"] for l in c["lignes"]])
                        for c in cartes)
    return {"batterie": pourcent, "cartes": cartes, "texte": texte}
