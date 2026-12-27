"""agentgy.py — serveur Django « Agent GY », géré depuis la page comme Agent GY (copie de blackops.py).

Dossier : le projet choisi sur la page (réglage `agentgy_dossier`), sinon base_projects/agentgy livré avec Serena.
La sortie du serveur va dans <dossier de travail>/logs/agentgy.log. Les fonctions renvoient (ok, clé i18n, arguments).
"""
from __future__ import annotations

import os
import signal
import subprocess
import threading
import time
from pathlib import Path

from gi.repository import GLib

from . import ports_reserves
from . import venv_projet, journal_fichier, serveurs_django
from .config import work_subdir
from .blackops import trouver_manage
from .database import is_port_in_use
from .net_dualstack import hostport
from .process_registry import REGISTRY

CLE_DOSSIER, CLE_PORT, CLE_AUTO = "agentgy_dossier", "agentgy_port", "agentgy_demarrage_auto"
CLE_IA = "agentgy_ia"   # sans objet pour Agent GY
PORT_DEFAUT = 8000
P = "agentgy."   # préfixe des clés i18n

_proc = None
_verrou = threading.Lock()
_ecouteurs: list = []


_choisi = ""   # dernier dossier connu, pour les appels sans configuration (orphelins)


def dossier(cfg=None) -> Path:
    global _choisi
    if cfg is not None:
        _choisi = str(cfg.get(CLE_DOSSIER) or "")
    return Path(_choisi) if _choisi else Path(__file__).resolve().parent / "base_projects" / "agentgy"


def port(cfg) -> int:
    try:
        p = int((cfg or {}).get(CLE_PORT) or PORT_DEFAUT)
    except (TypeError, ValueError):
        return PORT_DEFAUT
    return p if 1 <= p <= 65535 else PORT_DEFAUT


def url_api(p: int) -> str:
    return f"http://127.0.0.1:{p}/"


def orphelins() -> list[int]:
    """Serveurs Agent GY lancés par une instance précédente de Serena (redémarrage) : mêmes manage.py et « runserver »."""
    manage = trouver_manage(dossier())
    trouves = []
    if manage is None:
        return trouves
    try:
        pids = [int(n) for n in os.listdir("/proc") if n.isdigit()]
    except OSError:
        return trouves
    for pid in pids:
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                args = f.read().split(b"\0")
        except OSError:
            continue
        if os.fsencode(str(manage)) in args and b"runserver" in args and not serveurs_django.marque(pid):
            trouves.append(pid)
    return trouves


def en_marche() -> bool:
    return (_proc is not None and _proc.poll() is None) or bool(orphelins())


def _arreter_orphelins(delai: float) -> bool:
    for sig, attente in ((signal.SIGTERM, delai), (signal.SIGKILL, 2.0)):
        for pid in orphelins():
            try:
                os.kill(pid, sig)
            except OSError:
                pass
        fin = time.monotonic() + attente
        while orphelins() and time.monotonic() < fin:
            time.sleep(0.1)
        if not orphelins():
            return True
    return False


def connecter(rappel) -> None:
    """rappel(en_marche: bool, code: int | None) : appelé sur le thread GTK à chaque changement d'état."""
    _ecouteurs.append(rappel)


def _notifier(code=None) -> None:
    etat = en_marche()
    for cb in list(_ecouteurs):
        GLib.idle_add(lambda cb=cb: (cb(etat, code), False)[1])


def _surveiller(proc) -> None:
    code = proc.wait()
    global _proc
    with _verrou:
        if _proc is proc:
            _proc = None
    REGISTRY.finish(proc)
    _notifier(code)


def lancer(cfg):
    """Démarre le serveur. Renvoie (ok, clé, args)."""
    global _proc
    with _verrou:
        if en_marche():
            return False, P + "deja", ()
        d = dossier(cfg)
        manage = trouver_manage(d)
        if manage is None:
            return False, P + "manage_introuvable", (str(d),)
        p = port(cfg)
        if is_port_in_use(p, "127.0.0.1"):
            return False, P + "port_occupe", (p,)
        py = venv_projet.python_projet(manage.parent, cfg)
        cmd = [py, str(manage), "runserver", "--noreload", hostport("127.0.0.1", p)]
        env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1", "DJANGO_COLORS": "nocolor"}
        try:
            journal = journal_fichier.ouvrir(work_subdir("logs") / "agentgy.log", "ab")
        except OSError:
            journal = subprocess.DEVNULL
        try:
            proc = subprocess.Popen(cmd, cwd=str(manage.parent), stdin=subprocess.DEVNULL, stdout=journal, stderr=subprocess.STDOUT,
                                    env=env, start_new_session=True)
        except OSError as e:
            return False, P + "echec_lancement", (str(e),)
        finally:
            if journal is not subprocess.DEVNULL:
                journal.close()
        _proc = proc
    REGISTRY.add(proc, " ".join(cmd), "service", killer=lambda _p: arreter())
    threading.Thread(target=_surveiller, args=(proc,), daemon=True).start()
    _notifier()
    return True, P + "lance", (p,)


def arreter(delai: float = 5.0):
    """Arrête le serveur (groupe entier : SIGTERM, puis SIGKILL après `delai`). Renvoie (ok, clé, args)."""
    proc = _proc
    if proc is None or proc.poll() is not None:
        if not orphelins():
            return False, P + "pas_lance", ()
        ok = _arreter_orphelins(delai)
        _notifier()
        return ok, P + ("arrete" if ok else "arret_echec"), ()
    try:
        pg = os.getpgid(proc.pid)
    except OSError:
        pg = None
    def _envoyer(sig):
        try:
            os.killpg(pg, sig) if pg and pg != os.getpgrp() else proc.send_signal(sig)
        except OSError:
            pass
    _envoyer(signal.SIGTERM)
    try:
        proc.wait(timeout=delai)
    except subprocess.TimeoutExpired:
        _envoyer(signal.SIGKILL)
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            return False, P + "arret_echec", ()
    return True, P + "arrete", ()


def redemarrer(cfg):
    if en_marche():
        ok, cle, args = arreter()
        if not ok:
            return ok, cle, args
    return lancer(cfg)


def regler(cfg, numero, auto: bool = False, ia: bool = False):
    """Port local. L'appelant enregistre."""
    try:
        p = int(str(numero).strip())
        if not 1 <= p <= 65535:
            raise ValueError
    except ValueError:
        return False, P + "port_invalide", ()
    autre = ports_reserves.proprietaire(cfg, p, CLE_PORT)
    if autre:
        return False, "ports.reserve", (p, autre)
    cfg[CLE_PORT] = p
    return True, P + "enregistre", ()
