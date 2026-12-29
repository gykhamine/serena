"""mini_services — PostgreSQL, Redis et NFS depuis la page web /services (sans GTK).

Démarrer / arrêter appelle la MÊME méthode que le bouton du Control Panel : mêmes commandes, réglages et effets.
Ce module n'ajoute que l'état affiché par la page et le retour du journal."""
import os
import shutil
import socket
import subprocess
import threading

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


BOUTONS = {"postgresql": {"start": "_run_pg_rundb", "stop": "_run_pg_stopdb"},
           "redis": {"start": "_run_redis_start", "stop": "_run_redis_stop"},
           "nfs": {"start": "_run_nfs_server_start", "stop": "_run_nfs_server_stop"}}

_VERROU = threading.Lock()      # une action web à la fois : le journal capté reste celui de cette action


def _cliquer(panneau, methode, sur_principal, delai, journal):
    """Exécute le bouton du panneau et attend la fin. Renvoie "" si le panneau annonce la réussite (« === … »), sinon la fin du journal."""
    terminal, debut = panneau.terminal, len(journal)
    propre = "_log" in vars(terminal)
    origine = terminal._log

    def espion(message, *reste):
        journal.append(str(message))
        return origine(message, *reste)

    sur_principal(lambda: setattr(terminal, "_log", espion))
    try:
        fil = sur_principal(getattr(panneau, methode))
        if fil is not None:
            fil.join(delai)
        sur_principal(lambda: None)      # laisse passer les lignes encore en file
    finally:
        sur_principal(lambda: setattr(terminal, "_log", origine) if propre else delattr(terminal, "_log"))
    lignes = journal[debut:]      # celles de CE bouton seulement
    if any(ligne.startswith("=== ") for ligne in lignes):
        return ""
    return "\n".join(lignes[-4:]) or methode


def agir(nom, action, panneau, sur_principal, delai=120) -> dict:
    if nom not in BOUTONS or action not in ("start", "stop", "restart"):
        return {"erreur": "action"}
    erreur, journal = "", []
    with _VERROU:
        for pas in (("stop", "start") if action == "restart" else (action,)):
            erreur = _cliquer(panneau, BOUTONS[nom][pas], sur_principal, delai, journal)
            if erreur:
                break
    return {"erreur": erreur, "journal": "\n".join(journal[-200:]), "services": etats(panneau.get_config())}
