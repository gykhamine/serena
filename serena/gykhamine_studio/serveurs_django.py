"""serveurs_django — plusieurs serveurs Django à la fois, un par (projet source, port), gérés depuis la page (onglet « Serveurs Django »).

Même fonctionnement qu'Agent GY (agentgy.py), sans GTK. Réglage `serveurs_django` : [{place, dossier, port, ouvert}].
La « place » (0 à PLACES-1) identifie le serveur : journal <travail>/logs/django-<place>.log et port du relais.
Chaque serveur porte la variable SERENA_SERVEUR=<place> : il est retrouvé après un redémarrage de Serena, et jamais confondu
avec Agent GY ou Black Ops quand ils partagent le même projet. Tests : tests/test_serveurs_django.py
"""
from __future__ import annotations

import os
import subprocess
import threading
from pathlib import Path

from . import journal_fichier, serveurs_projet, venv_projet
from .config import work_subdir
from .database import is_port_in_use, save_config
from .net_dualstack import hostport
from .process_registry import REGISTRY

CLE = "serveurs_django"
PLACES = 8
MARQUE = "SERENA_SERVEUR"
P = "serveurs_django."      # préfixe des clés i18n
_verrou = threading.RLock()      # la page répond à plusieurs requêtes à la fois


def _port_valide(numero) -> int:
    """Port 1 à 65535 ; 0 sinon."""
    try:
        p = int(str(numero).strip())
    except (TypeError, ValueError):
        return 0
    return p if 1 <= p <= 65535 else 0


def liste(cfg) -> list[dict]:
    """Serveurs enregistrés et valides, dans l'ordre des places."""
    res = {}
    brut = cfg.get(CLE)
    for e in brut if isinstance(brut, list) else []:
        if not isinstance(e, dict):
            continue
        place, port, dossier = e.get("place"), _port_valide(e.get("port")), e.get("dossier")
        if isinstance(place, int) and 0 <= place < PLACES and port and isinstance(dossier, str) and dossier:
            res.setdefault(place, {"place": place, "dossier": dossier, "port": port, "ouvert": bool(e.get("ouvert"))})
    return [res[p] for p in sorted(res)]


def entree(cfg, place: int) -> dict | None:
    return next((e for e in liste(cfg) if e["place"] == place), None)


def _port_pris(cfg, port: int, sauf: int = -1) -> bool:
    """Port déjà réservé par un autre serveur de la liste, par Agent GY ou par Black Ops."""
    autres = {_port_valide(cfg.get(c)) for c in ("agentgy_port", "blackops_port")}
    return port in autres or any(e["port"] == port and e["place"] != sauf for e in liste(cfg))


def port_libre(cfg, depart: int = 8001) -> int:
    return next((p for p in range(depart, 65536) if not _port_pris(cfg, p) and not is_port_in_use(p, "127.0.0.1")), depart)


def marque(pid: int) -> bytes:
    """Place du serveur de ce processus, ou b"" s'il n'a pas été lancé d'ici."""
    try:
        with open(f"/proc/{pid}/environ", "rb") as f:
            environ = f.read()
    except OSError:
        return b""
    prefixe = f"{MARQUE}=".encode()
    return next((v[len(prefixe):] for v in environ.split(b"\0") if v.startswith(prefixe)), b"")


def processus(place: int) -> list[int]:
    voulu, trouves = str(place).encode(), []
    for pid in (int(n) for n in os.listdir("/proc") if n.isdigit()):
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                args = f.read().split(b"\0")
        except OSError:
            continue
        if b"runserver" in args and marque(pid) == voulu:
            trouves.append(pid)
    return trouves


class Instance:
    """Un serveur, avec la même interface que les modules agentgy et blackops (voir page_blackops.PageBlackOps)."""
    P = P
    CLE_AUTO, CLE_IA = "serveurs_django_auto", "serveurs_django_ia"      # sans objet ici

    def __init__(self, place: int, cfg):
        self.place, self.cfg = place, cfg

    def dossier(self, cfg=None) -> Path:
        e = entree(cfg if cfg is not None else self.cfg, self.place)
        return Path(e["dossier"]) if e else Path("/nonexistent")

    def port(self, cfg=None) -> int:
        e = entree(cfg if cfg is not None else self.cfg, self.place)
        return e["port"] if e else 0

    def url_api(self, p: int) -> str:
        return f"http://127.0.0.1:{p}/"

    def trouver_manage(self, dossier):
        return serveurs_projet.manage_py(dossier)

    def en_marche(self) -> bool:
        return bool(processus(self.place))

    def lancer(self, cfg):
        with _verrou:
            if self.en_marche():
                return False, P + "deja", ()
            if entree(cfg, self.place) is None:
                return False, P + "inconnu", ()
            d, p = self.dossier(cfg), self.port(cfg)
            manage = self.trouver_manage(d)
            if manage is None:
                return False, P + "manage_introuvable", (str(d),)
            if is_port_in_use(p, "127.0.0.1"):
                return False, P + "port_occupe", (p,)
            cmd = [venv_projet.python_projet(manage.parent, cfg), str(manage), "runserver", "--noreload", hostport("127.0.0.1", p)]
            env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1", "DJANGO_COLORS": "nocolor", MARQUE: str(self.place)}
            env.pop("DJANGO_SETTINGS_MODULE", None)      # chaque projet garde les réglages de son manage.py
            try:
                journal = journal_fichier.ouvrir(work_subdir("logs") / f"django-{self.place}.log", "ab")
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
        REGISTRY.add(proc, " ".join(cmd), "service", killer=lambda _p: self.arreter())
        threading.Thread(target=lambda: (proc.wait(), REGISTRY.finish(proc)), daemon=True).start()
        return True, P + "lance", (p,)

    def arreter(self):
        with _verrou:
            pids = processus(self.place)
            if not pids:
                return False, P + "pas_lance", ()
            for pid in pids:
                try:
                    serveurs_projet.arreter(pid)
                except OSError:
                    pass      # fini entre-temps
            return (False, P + "arret_echec", ()) if processus(self.place) else (True, P + "arrete", ())

    def redemarrer(self, cfg):
        if self.en_marche():
            res = self.arreter()
            if not res[0]:
                return res
        return self.lancer(cfg)

    def regler(self, cfg, numero, auto: bool = False, ia: bool = False, ouvert: bool | None = None):
        """Port et partage ; le port ne change que serveur arrêté. Enregistré par l'appelant."""
        with _verrou:
            serveurs = liste(cfg)
            e = next((x for x in serveurs if x["place"] == self.place), None)
            p = _port_valide(numero)
            if e is None:
                return False, P + "inconnu", ()
            if not p:
                return False, P + "port_invalide", ()
            if p != e["port"]:
                if self.en_marche():
                    return False, P + "arreter_avant", ()
                if _port_pris(cfg, p, self.place):
                    return False, P + "port_pris", (p,)
            e["port"] = p
            if ouvert is not None:
                e["ouvert"] = bool(ouvert)
            cfg[CLE] = serveurs
            return True, P + "enregistre", ()


def ajouter(cfg, dossier, numero=None):
    """Nouveau serveur sur un projet source (le même projet peut servir sur plusieurs ports). Renvoie (ok, clé, args)."""
    with _verrou:
        if serveurs_projet.manage_py(dossier) is None:
            return False, P + "manage_introuvable", (str(dossier),)
        serveurs = liste(cfg)
        libres = set(range(PLACES)) - {e["place"] for e in serveurs}
        if not libres:
            return False, P + "plein", (PLACES,)
        p = port_libre(cfg) if numero in (None, "") else _port_valide(numero)
        if not p:
            return False, P + "port_invalide", ()
        if _port_pris(cfg, p):
            return False, P + "port_pris", (p,)
        place = min(libres)
        (work_subdir("logs") / f"django-{place}.log").unlink(missing_ok=True)      # journal d'un ancien serveur
        cfg[CLE] = serveurs + [{"place": place, "dossier": str(dossier), "port": p, "ouvert": False}]
        save_config(cfg)
        return True, P + "ajoute", (p,)


def retirer(cfg, place: int):
    """Arrête puis oublie le serveur. Le projet n'est pas touché."""
    with _verrou:
        if entree(cfg, place) is None:
            return False, P + "inconnu", ()
        s = Instance(place, cfg)
        if s.en_marche():
            res = s.arreter()
            if not res[0]:
                return res
        cfg[CLE] = [e for e in liste(cfg) if e["place"] != place]
        save_config(cfg)
        return True, P + "retire", ()
