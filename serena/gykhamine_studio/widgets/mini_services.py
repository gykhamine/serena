"""mini_services — état, démarrage, arrêt et redémarrage de PostgreSQL, Redis et NFS (sans GTK ; page web, route /services).

Avec systemd : l'unité présente. Sans unité, ou quand Serena a son propre dossier de données PostgreSQL : pg_ctl / redis-server."""
import os
import shutil
import socket
import subprocess
from pathlib import Path

UNITES = {"postgresql": ("postgresql", "postgresql-17", "postgresql-16", "postgresql-15"),
          "redis": ("redis", "redis-server", "valkey"), "nfs": ("nfs-server", "nfs-kernel-server")}
NOMS = {"postgresql": "PostgreSQL", "redis": "Redis", "nfs": "NFS"}


def _lancer(argv, root=False, delai=60):
    if root and os.geteuid() != 0:
        argv = ["sudo", "-n", *argv]      # depuis le web : jamais de fenêtre ni d'invite de mot de passe
    try:
        return subprocess.run(argv, capture_output=True, text=True, errors="replace", timeout=delai, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(argv, 1, "", str(e))


def _ecoute(port) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", int(port)), timeout=1):
            return True
    except (OSError, ValueError):
        return False


def _unite(nom):
    if not shutil.which("systemctl"):
        return None
    return next((u for u in UNITES[nom] if _lancer(["systemctl", "cat", u + ".service"]).returncode == 0), None)


def _pgdata(cfg):
    d = Path(cfg.get("pg_mount_point") or "/var/lib/pgsql/data")
    r = _lancer(["test", "-f", str(d / "PG_VERSION")], root=True)
    return str(d) if r.returncode == 0 and shutil.which("pg_ctl") and shutil.which("runuser") else None


def _port(nom, cfg):
    return {"postgresql": 5432, "redis": cfg.get("redis_port") or 6379, "nfs": 2049}[nom]


def etat(nom, cfg) -> dict:
    unite = _unite(nom)
    outil = {"postgresql": "pg_ctl", "redis": "redis-server", "nfs": "exportfs"}[nom]
    actif = _ecoute(_port(nom, cfg)) or bool(unite) and _lancer(["systemctl", "is-active", "--quiet", unite]).returncode == 0
    return {"cle": nom, "nom": NOMS[nom], "actif": actif, "installe": bool(unite or shutil.which(outil)), "unite": unite or "",
            "port": int(_port(nom, cfg))}


def etats(cfg) -> list:
    return [etat(n, cfg) for n in UNITES]


def _commande(nom, action, cfg):
    """(argv, root) pour l'action « start » ou « stop » ; None si rien n'est installé."""
    unite = _unite(nom)
    if nom == "postgresql" and (data := _pgdata(cfg)):
        return ["runuser", "-u", "postgres", "--", "pg_ctl", "-D", data, "-w", "-l", str(Path(data) / "serena.log"),
                *(["-m", "fast"] if action == "stop" else []), action], True
    if nom == "redis":
        port = str(_port(nom, cfg))
        if action == "stop" and shutil.which("redis-cli") and not (unite and _lancer(["systemctl", "is-active", "--quiet", unite]).returncode == 0):
            return ["redis-cli", "-p", port, "shutdown"], False      # lancé à la main (ou par Serena), hors systemd
        if action == "start" and not unite and shutil.which("redis-server"):
            return ["redis-server", "--bind", "127.0.0.1", "--port", port, "--daemonize", "yes"], False
    return (["systemctl", action, unite + ".service"], True) if unite else None


def agir(nom, action, cfg) -> dict:
    if nom not in UNITES or action not in ("start", "stop", "restart"):
        return {"erreur": "action"}
    erreur = ""
    for pas in (("stop", "start") if action == "restart" else (action,)):
        if pas == "stop" and not etat(nom, cfg)["actif"]:
            continue
        if pas == "start" and etat(nom, cfg)["actif"]:
            continue
        cmd = _commande(nom, pas, cfg)
        if cmd is None:
            return {"erreur": "absent"}
        r = _lancer(cmd[0], root=cmd[1])
        if r.returncode:
            lignes = (r.stderr or r.stdout).strip().splitlines()
            erreur = "\n".join(lignes[-4:]) or f"code {r.returncode}"
            break
    return {"erreur": erreur, "services": etats(cfg)}
