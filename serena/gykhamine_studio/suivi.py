"""suivi — ce qu'une compétence occupe (processus, ports, CPU, mémoire), lu dans /proc ; et les signaux pour l'arrêter.

Un processus appartient à l'exécution s'il a hérité de son SERENA_CANAL (même détaché du script) ou s'il est dans sa session.
Non suivis : les services lancés par systemd et les processus d'un autre utilisateur (déclarer leur port avec etape()).
Tests : tests/test_suivi.py"""
from __future__ import annotations

import os
import signal
import time
from pathlib import Path

_AVANT: dict[str, tuple[float, int]] = {}      # ident -> (instant, tics CPU) du relevé précédent


def _lire(chemin) -> str:
    try:
        return Path(chemin).read_bytes().decode(errors="replace")
    except OSError:
        return ""


def processus(executions: dict[str, tuple[str, int | None]]) -> dict[str, list[dict]]:
    """{ident: (dossier SERENA_CANAL, pid du script ou None)} -> {ident: processus vivants}."""
    trouves = {i: [] for i in executions}
    for d in Path("/proc").iterdir():
        if not d.name.isdigit() or int(d.name) == os.getpid():
            continue
        stat = _lire(d / "stat").rpartition(")")[2].split()
        if not stat or stat[0] in "ZX":
            continue
        env = set(_lire(d / "environ").split("\0"))
        for ident, (canal, pid) in executions.items():
            if f"SERENA_CANAL={canal}" in env or (pid and int(stat[3]) == pid):
                pages = (_lire(d / "statm").split() or [0, 0])[1]
                trouves[ident].append({"pid": int(d.name), "nom": _lire(d / "comm").strip(), "pause": stat[0] in "Tt",
                                       "tics": int(stat[11]) + int(stat[12]), "memoire": int(pages) * os.sysconf("SC_PAGE_SIZE")})
                break
    return trouves


def ports_ecoutes() -> dict[str, int]:
    """{inode de la socket: port} pour tous les ports TCP en écoute."""
    ecoutes = {}
    for f in ("/proc/net/tcp", "/proc/net/tcp6"):
        for ligne in _lire(f).splitlines()[1:]:
            c = ligne.split()
            if c[3] == "0A":
                ecoutes[c[9]] = int(c[1].rsplit(":", 1)[1], 16)
    return ecoutes


def ressources(ident: str, procs: list[dict], ecoutes: dict[str, int]) -> dict:
    ports = set()
    for p in procs:
        try:
            for fd in os.scandir(f"/proc/{p['pid']}/fd"):
                lien = os.readlink(fd.path)
                if lien.startswith("socket:[") and lien[8:-1] in ecoutes:
                    ports.add(ecoutes[lien[8:-1]])
        except OSError:
            pass
    instant, tics = time.monotonic(), sum(p["tics"] for p in procs)
    avant = _AVANT.get(ident)
    _AVANT[ident] = (instant, tics)
    cpu = max(0, tics - avant[1]) / os.sysconf("SC_CLK_TCK") / (instant - avant[0]) * 100 if avant and instant > avant[0] else 0
    return {"cpu": round(cpu), "memoire": sum(p["memoire"] for p in procs), "ports": sorted(ports),
            "processus": [[p["pid"], p["nom"]] for p in procs]}


def signaler(procs: list[dict], sig: signal.Signals):
    for p in procs:
        try:
            os.kill(p["pid"], sig)
            if sig == signal.SIGTERM:
                os.kill(p["pid"], signal.SIGCONT)      # un processus en pause doit pouvoir se terminer
        except (ProcessLookupError, PermissionError):
            pass
