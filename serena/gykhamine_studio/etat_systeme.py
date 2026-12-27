"""etat_systeme — batterie, durée de fonctionnement, processeur, mémoire, volumes et débits réseau de la machine. Sans GTK : affiché par la page
du serveur de fichiers. Lecture seule de /proc et /sys. Tests : tests/test_etat_systeme.py"""
from __future__ import annotations

import os
import re
import socket
import time
from pathlib import Path

PROC, SYS = Path("/proc"), Path("/sys")
_RESEAU = ("nfs", "nfs4", "cifs", "smb3", "fuseblk", "fuse.sshfs")
_VIRTUELS = ("/dev/loop", "/dev/ram", "/dev/zram")
CLES_SYSTEME = ("sys_titre", "sys_batterie", "sys_sans_batterie", "sys_charge", "sys_decharge", "sys_pleine", "sys_uptime",
                "sys_depuis", "sys_volumes", "sys_libres", "sys_non_monte", "sys_reseau", "sys_coupee",
                "sys_systeme", "sys_support", "sys_disque", "sys_wifi", "sys_cable",
                "sys_cpu", "sys_cpu_usage", "sys_cpu_modele", "sys_cpu_coeurs", "sys_cpu_physiques", "sys_cpu_logiques",
                "sys_cpu_arch", "sys_cpu_frequence", "sys_cpu_max", "sys_cpu_temperature", "sys_cpu_charge",
                "sys_temperatures", "sys_ports", "sys_port_fermer", "sys_port_confirmer", "sys_port_inaccessible", "sys_proto_inconnu",
                "sys_sessions", "sys_sessions_actives", "sys_sessions_fermer", "sys_sessions_confirmer", "sys_admin", "sys_refus",
                "sys_ram", "sys_ram_utilisee", "sys_ram_disponible", "sys_ram_cache", "sys_ram_swap", "sys_ram_sans_swap")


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


def alimentation() -> dict:
    """{"secteur": bool, "pourcent": % ou None, "etat": "charge" | "pleine" | ""} de la machine. Sans batterie : sur secteur."""
    bat = batteries()
    prises = [_lire(d / "online") for d in (SYS / "class/power_supply").glob("*")
              if (_lire(d / "type") == "Mains" or _lire(d / "type").startswith("USB")) and _lire(d / "scope") != "Device"]
    etats = [etat for _nom, _p, etat in bat]
    # une prise branchée ; à défaut d'information sur les prises, aucune batterie ne se décharge
    secteur = not bat or "1" in prises or (not prises and "Discharging" not in etats)
    etat = "charge" if "Charging" in etats else "pleine" if etats and set(etats) == {"Full"} else ""
    return {"secteur": secteur, "pourcent": round(sum(p for _n, p, _e in bat) / len(bat)) if bat else None, "etat": etat if secteur else ""}


def texte_alimentation() -> str:
    """« Sur secteur » ou « Sur batterie uniquement » (et charge en cours), affiché dans la carte Batterie de l'état du serveur."""
    try:
        from .i18n import t
    except ImportError:      # importé hors du paquet (tests)
        from i18n import t
    a = alimentation()
    texte = t("alimentation.secteur" if a["secteur"] else "alimentation.batterie")
    return texte + " — " + t("alimentation." + a["etat"]) if a["etat"] else texte


def uptime() -> float:
    mots = _lire(PROC / "uptime").split()
    return float(mots[0]) if mots else 0.0


def temps_cpu() -> tuple[int, int]:
    """(temps inactif, temps total) de tous les processeurs depuis le démarrage."""
    for ligne in _lire(PROC / "stat").splitlines():
        champs = ligne.split()
        if champs[:1] == ["cpu"] and len(champs) >= 5:
            v = [int(x) for x in champs[1:9]]          # au-delà, les invités sont déjà comptés dans user et nice
            return v[3] + (v[4] if len(v) > 4 else 0), sum(v)
    return 0, 0


def infos_cpu() -> dict:
    """{modele, logiques, physiques, mhz, mhz_max} ; une valeur inconnue est vide ou nulle."""
    modele, logiques, coeurs, mhz = "", 0, set(), []
    for bloc in _lire(PROC / "cpuinfo").split("\n\n"):
        champs = {c.strip(): v.strip() for c, sep, v in (l.partition(":") for l in bloc.splitlines()) if sep}
        modele = modele or champs.get("model name") or champs.get("Model") or champs.get("Hardware") or ""
        if "processor" in champs:
            logiques += 1
            if "core id" in champs:
                coeurs.add((champs.get("physical id"), champs["core id"]))
            try:
                mhz.append(float(champs["cpu MHz"]))
            except (KeyError, ValueError):
                pass
    maxis = [int(x) for x in (_lire(f) for f in (SYS / "devices/system/cpu").glob("cpu[0-9]*/cpufreq/cpuinfo_max_freq")) if x.isdigit()]
    return {"modele": modele, "logiques": logiques, "physiques": len(coeurs),
            "mhz": sum(mhz) / len(mhz) if mhz else 0, "mhz_max": max(maxis) / 1000 if maxis else 0}


def temperature_cpu() -> float | None:
    """Degrés du processeur (le capteur le plus chaud), ou None sans capteur reconnu."""
    mesures = [_lire(f) for d in (SYS / "class/hwmon").glob("*") if _lire(d / "name") in ("coretemp", "k10temp", "zenpower", "cpu_thermal")
               for f in d.glob("temp*_input")]
    mesures = mesures or [_lire(d / "temp") for d in (SYS / "class/thermal").glob("thermal_zone*")
                          if _lire(d / "type") in ("x86_pkg_temp", "cpu-thermal", "cpu_thermal")]
    degres = [int(x) / 1000 for x in mesures if x.isdigit()]
    return max(degres) if degres else None


def temperatures() -> list[tuple[str, float]]:
    """[(capteur, degrés)] de tous les capteurs lisibles de la machine."""
    trouvees = []
    for d in sorted((SYS / "class/hwmon").glob("*")):
        for f in sorted(d.glob("temp*_input")):
            trouvees.append((f"{_lire(d / 'name')} {_lire(d / f.name.replace('_input', '_label'))}".strip(), _lire(f)))
    if not trouvees:
        trouvees = [(_lire(d / "type"), _lire(d / "temp")) for d in sorted((SYS / "class/thermal").glob("thermal_zone*"))]
    return [(nom, int(v) / 1000) for nom, v in trouvees if v.lstrip("-").isdigit()]


def ports_ouverts() -> list[dict]:
    """[{port, proto, service, processus: [(pid, nom)]}] : TCP en écoute et UDP liés, lus dans /proc."""
    prises = {}
    for table, proto, etat in (("tcp", "tcp", "0A"), ("tcp6", "tcp", "0A"), ("udp", "udp", "07"), ("udp6", "udp", "07")):
        for ligne in _lire(PROC / "net" / table).splitlines()[1:]:
            c = ligne.split()
            if len(c) > 9 and c[3] == etat:
                prises[c[9]] = (int(c[1].rsplit(":", 1)[1], 16), proto)
    ports = {cle: {} for cle in prises.values()}
    for d in PROC.glob("[0-9]*"):
        try:
            for fd in os.scandir(d / "fd"):
                lien = os.readlink(fd.path)
                if lien.startswith("socket:[") and lien[8:-1] in prises:
                    ports[prises[lien[8:-1]]][int(d.name)] = _lire(d / "comm")
        except OSError:      # processus d'un autre utilisateur
            pass
    resultat = []
    for (port, proto), procs in sorted(ports.items()):
        try:
            service = socket.getservbyport(port, proto)
        except OSError:
            service = ""
        resultat.append({"port": port, "proto": proto, "service": service, "processus": sorted(procs.items())})
    return resultat


def memoire() -> dict[str, int]:
    """Valeurs de /proc/meminfo, en octets."""
    valeurs = {}
    for ligne in _lire(PROC / "meminfo").splitlines():
        nom, sep, reste = ligne.partition(":")
        mots = reste.split()
        if sep and mots and mots[0].isdigit():
            valeurs[nom] = int(mots[0]) * (1024 if mots[1:] == ["kB"] else 1)
    return valeurs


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
    avant, debut, cpu_avant = compteurs(), time.monotonic(), temps_cpu()
    time.sleep(delai)
    apres, ecoule, actif, cpu_apres = compteurs(), time.monotonic() - debut, uptime(), temps_cpu()
    etats = {"Charging": t["sys_charge"], "Discharging": t["sys_decharge"], "Full": t["sys_pleine"]}
    ligne = lambda nom, detail, plein=None: {"nom": nom, "detail": detail, "plein": plein}
    energie = [ligne(f"{p} %", etats.get(etat, ""), p) for _nom, p, etat in bat] or [ligne(t["sys_sans_batterie"], "")]
    energie.insert(0, ligne(texte_alimentation(), ""))
    marche = [ligne(duree(actif), t["sys_depuis"] + " " + time.strftime("%d/%m/%Y %H:%M", time.localtime(time.time() - actif)))]
    info, degres, charges = infos_cpu(), temperature_cpu(), _lire(PROC / "loadavg").split()[:3]
    inactif, total_cpu = cpu_apres[0] - cpu_avant[0], cpu_apres[1] - cpu_avant[1]
    cpu = []
    if total_cpu > 0:
        usage = max(0, min(100, round(100 * (total_cpu - inactif) / total_cpu)))
        cpu.append(ligne(t["sys_cpu_usage"], f"{usage} %", usage))
    if info["modele"]:
        cpu.append(ligne(t["sys_cpu_modele"], info["modele"]))
    if info["logiques"]:
        physiques = f"{info['physiques']} {t['sys_cpu_physiques']}, " if info["physiques"] else ""
        cpu.append(ligne(t["sys_cpu_coeurs"], f"{physiques}{info['logiques']} {t['sys_cpu_logiques']}"))
    cpu.append(ligne(t["sys_cpu_arch"], os.uname().machine))
    frequences = [f"{info['mhz'] / 1000:.2f} GHz"] if info["mhz"] else []
    frequences += [f"{t['sys_cpu_max']} {info['mhz_max'] / 1000:.2f} GHz"] if info["mhz_max"] else []
    if frequences:
        cpu.append(ligne(t["sys_cpu_frequence"], ", ".join(frequences)))
    if degres is not None:
        cpu.append(ligne(t["sys_cpu_temperature"], f"{degres:.0f} °C"))
    if charges:
        cpu.append(ligne(t["sys_cpu_charge"], "  ".join(charges)))
    mem = memoire()
    ram = []
    if mem.get("MemTotal"):
        total_ram, libre_ram = mem["MemTotal"], mem.get("MemAvailable", mem.get("MemFree", 0))
        ram.append(ligne(t["sys_ram_utilisee"], f"{taille(total_ram - libre_ram)} / {taille(total_ram)}",
                         round(100 * (total_ram - libre_ram) / total_ram)))
        ram.append(ligne(t["sys_ram_disponible"], taille(libre_ram)))
        ram.append(ligne(t["sys_ram_cache"], taille(mem.get("Cached", 0) + mem.get("Buffers", 0) + mem.get("SReclaimable", 0))))
        echange, echange_libre = mem.get("SwapTotal", 0), mem.get("SwapFree", 0)
        ram.append(ligne(t["sys_ram_swap"], f"{taille(echange - echange_libre)} / {taille(echange)}",
                         round(100 * (echange - echange_libre) / echange)) if echange else ligne(t["sys_ram_swap"], t["sys_ram_sans_swap"]))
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
        ("⚙️ " + t["sys_cpu"], cpu), ("🧠 " + t["sys_ram"], ram),
        ("🌡 " + t["sys_temperatures"], [ligne(nom, f"{d:.0f} °C") for nom, d in temperatures()]),
        ("💾 " + t["sys_volumes"], disques), ("🌐 " + t["sys_reseau"], reseau)) if lignes]
    texte = "\n\n".join("\n".join([c["titre"]] + [f"{l['nom']} : {l['detail']}" if l["detail"] else l["nom"] for l in c["lignes"]])
                        for c in cartes)
    return {"batterie": pourcent, "cartes": cartes, "texte": texte}
