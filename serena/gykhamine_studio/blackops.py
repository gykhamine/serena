"""blackops.py — serveur Django « Black Ops » (l'API du modèle de l'utilisateur), géré indépendamment du projet ouvert.

Un seul serveur à la fois, lancé par Serena à partir de <dossier de travail>/blackops (emplacement imposé). Le dossier contient le projet
Django (manage.py à la racine ou dans un sous-dossier direct) : il s'y installe ou s'y met à jour par les mêmes sources que tout projet (.gyboard,
.zip, GitHub : voir widgets/update_dialog.py). Python = le venv du projet s'il existe (venv_projet), sinon celui de Serena.
Module sans GTK, sauf les rappels de changement d'état (GLib.idle_add). La sortie du serveur va dans <dossier de travail>/logs/blackops.log.
Les fonctions renvoient (ok, clé i18n, arguments) : l'interface traduit.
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
from . import blackops_source, venv_projet, journal_fichier
from . import serveurs_django
from .config import work_subdir
from .database import is_port_in_use
from .net_dualstack import hostport
from .process_registry import REGISTRY

CLE_DOSSIER, CLE_PORT, CLE_AUTO = "blackops_dossier", "blackops_port", "blackops_demarrage_auto"
CLE_IA = "blackops_ia_serena"   # vrai : l'IA de Serena (URL externe) suit le port de Black Ops, réglé une seule fois ici
PORT_DEFAUT = 8800
P = "blackops."   # préfixe des clés i18n

_proc = None
_verrou = threading.Lock()
_ecouteurs: list = []


def dossier(cfg=None) -> Path:
    """Dossier du projet Django : toujours <dossier de travail>/blackops (non réglable). Le réglage `blackops_dossier` des versions
    précédentes est ignoré : l'installation reste dans le dossier de travail."""
    return work_subdir("blackops")


def port(cfg) -> int:
    try:
        p = int((cfg or {}).get(CLE_PORT) or PORT_DEFAUT)
    except (TypeError, ValueError):
        return PORT_DEFAUT
    return p if 1 <= p <= 65535 else PORT_DEFAUT


def trouver_manage(d: Path):
    """manage.py à la racine du dossier, sinon dans un sous-dossier direct (archive qui contient un dossier unique)."""
    try:
        if (d / "manage.py").is_file():
            return d / "manage.py"
        for sous in sorted(p for p in d.iterdir() if p.is_dir() and not p.name.startswith(".")):
            if (sous / "manage.py").is_file():
                return sous / "manage.py"
    except OSError:
        pass
    return None


def url_api(p: int) -> str:
    """URL de l'API du modèle (format OpenAI) telle que Serena doit l'appeler."""
    return f"http://127.0.0.1:{p}/v1"


def orphelins() -> list[int]:
    """Serveurs Black Ops lancés par une instance précédente de Serena (redémarrage) : mêmes manage.py et « runserver »."""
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


def suivre_source(cfg) -> None:
    """Le code installé depuis un projet le suit ; le serveur en marche redémarre après chaque mise à jour."""
    blackops_source.surveiller(dossier, trouver_manage, lambda: en_marche() and redemarrer(cfg),
                               lambda e: print(f"[blackops] source : {e}", flush=True))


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
            journal = journal_fichier.ouvrir(work_subdir("logs") / "blackops.log", "ab")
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


def regler(cfg, numero, auto: bool, ia: bool):
    """Port, démarrage automatique et « l'IA de Serena suit Black Ops » : mêmes règles que la fenêtre Configurer. L'appelant enregistre."""
    try:
        p = int(str(numero).strip())
        if not 1 <= p <= 65535:
            raise ValueError
    except ValueError:
        return False, P + "port_invalide", ()
    autre = ports_reserves.proprietaire(cfg, p, CLE_PORT)
    if autre:
        return False, "ports.reserve", (p, autre)
    ancienne = url_api(port(cfg))
    cfg[CLE_PORT], cfg[CLE_AUTO], cfg[CLE_IA] = p, auto, ia
    if ia:
        cfg["llama_url_externe"] = url_api(p)
    elif (cfg.get("llama_url_externe") or "").rstrip("/") == ancienne:   # désactivé : seulement l'URL posée par Black Ops
        cfg["llama_url_externe"] = ""
    return True, P + "enregistre", ()


def demarrage_auto(cfg):
    """Au démarrage de Serena : lance le serveur si le réglage est actif et si un projet est présent (sinon silencieux)."""
    if (cfg or {}).get(CLE_AUTO, True) and trouver_manage(dossier(cfg)) is not None:
        return lancer(cfg)
    return None
