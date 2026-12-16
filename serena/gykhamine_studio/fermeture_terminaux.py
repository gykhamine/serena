"""Fermeture propre des terminaux (onglets et fenêtres tty) avant le redémarrage de Serena.

SIGHUP (fermeture de terminal) puis SIGTERM, attente, et SIGKILL pour ce qui résiste. Toute la session du shell est visée
(les tâches de fond ont leur propre groupe). Avec /proc : session + descendants ; sans /proc : groupe du shell.
Les processus détachés (setsid) ne sont pas touchés. Bloquant : hors thread GTK.

Les SERVEURS restent allumés : un terminal qui héberge un serveur (port TCP en écoute, ou commande serveur connue) et
les services du panneau de contrôle ne sont pas arrêtés. Un petit processus « garde » détaché reprend leur pty / leurs
tubes et copie la sortie dans un journal, sinon ils seraient raccrochés ou bloqués au redémarrage.
"""
import fcntl
import json
import os
import re
import signal
import struct
import subprocess
import sys
import threading
import time

from .erreurs import signaler_erreur
from .process_registry import REGISTRY

_TYPES = ("terminal", "tty")
_SERVICES = ("service", "command")
_ENV = "SERENA_SERVEURS_GARDES"
_SERVEURS = {"runserver", "gunicorn", "uvicorn", "daphne", "http.server", "celery", "nginx", "redis-server"}
_TIOCGPTN = 0x80045430  # numéro du /dev/pts associé à un maître pty (Linux)

_GARDE = """
import os, select, sys
journal, fds = sys.argv[1], [int(a) for a in sys.argv[2:]]
f = open(journal, "ab", buffering=0)
while fds:
    for fd in select.select(fds, [], [])[0]:
        try:
            data = os.read(fd, 65536)
        except OSError:
            data = b""
        if not data:
            fds.remove(fd)
            continue
        try:
            if f.tell() > 5000000:
                f.truncate(0)
            f.write(data)
        except OSError:
            pass  # disque plein : on continue de vider pour ne pas bloquer le serveur
"""


def _table():
    """{pid: (ppid, session, état)} ; None si /proc n'est pas disponible."""
    try:
        noms = [n for n in os.listdir("/proc") if n.isdigit()]
    except OSError:
        return None
    table = {}
    for n in noms:
        try:
            with open(f"/proc/{n}/stat", "rb") as f:
                champs = f.read().rsplit(b")", 1)[1].split()
            table[int(n)] = (int(champs[1]), int(champs[3]), champs[0])
        except (OSError, IndexError, ValueError):
            continue  # processus disparu pendant la lecture
    return table or None


def _viser(racines, suivis):
    """Ajoute à `suivis` les processus vivants des terminaux et renvoie ceux encore en vie."""
    table = _table()
    if table is None:
        return None
    suivis.update(p for p, (_, sid, _e) in table.items() if sid in racines or p in racines)
    while True:
        enfants = {p for p, (ppid, _s, _e) in table.items() if ppid in suivis and p not in suivis}
        if not enfants:
            break
        suivis.update(enfants)
    suivis.discard(os.getpid())
    return {p for p in suivis if p in table and table[p][2] != b"Z"}


def _signaler(fonction, cible, sig):
    try:
        fonction(cible, sig)
    except ProcessLookupError:
        pass  # déjà terminé
    except OSError:
        signaler_erreur()  # ex. processus root lancé par sudo : le raccrochage du pty le préviendra


def _recolter(items):
    """Récupère le code de sortie des shells terminés (évite les zombies, qu'execv conserverait)."""
    restants = []
    for i in items:
        proc = i["proc"]
        if hasattr(proc, "wait"):  # subprocess.Popen
            if proc.poll() is None:
                restants.append(i)
                continue
        else:  # PtyProcess (pty.fork)
            try:
                pid, etat = os.waitpid(proc.pid, os.WNOHANG)
                if not pid:
                    restants.append(i)
                    continue
                proc.returncode = os.waitstatus_to_exitcode(etat)
            except ChildProcessError:
                if proc.returncode is None:
                    proc.returncode = -signal.SIGHUP  # déjà récupéré ailleurs
        REGISTRY.finish(proc)
    return restants


def _commande(pid):
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            return f.read().decode("utf-8", "replace").split("\0")
    except OSError:
        return []


def _inodes_en_ecoute():
    inodes = set()
    for chemin in ("/proc/net/tcp", "/proc/net/tcp6"):
        try:
            with open(chemin) as f:
                inodes.update(c[9] for c in map(str.split, f) if len(c) > 9 and c[3] == "0A")
        except OSError:
            continue
    return inodes


def _est_serveur(pid, ecoute):
    args = _commande(pid)
    if any(os.path.basename(m) in _SERVEURS for a in args for m in re.split(r"\s+", a)[:1]):
        return True
    try:
        for fd in os.listdir(f"/proc/{pid}/fd"):
            try:
                lien = os.readlink(f"/proc/{pid}/fd/{fd}")
            except OSError:
                continue
            if lien.startswith("socket:[") and lien[8:-1] in ecoute:
                return True
    except OSError:
        return False  # processus d'un autre utilisateur : seule la commande permet de le reconnaître
    return False


def _maitres():
    """{numéro de pts: descripteur maître} des pty ouverts par Serena."""
    try:
        fds = [int(n) for n in os.listdir("/proc/self/fd")]
    except OSError:
        fds = range(3, 1024)
    maitres = {}
    for fd in fds:
        try:
            if os.isatty(fd):
                maitres[struct.unpack("I", fcntl.ioctl(fd, _TIOCGPTN, b"\0" * 4))[0]] = fd
        except OSError:
            continue  # pas un maître pty
    return maitres


def _pts(pid):
    """Numéro du /dev/pts qui contrôle le processus, ou None."""
    try:
        with open(f"/proc/{pid}/stat", "rb") as f:
            tty = int(f.read().rsplit(b")", 1)[1].split()[4])
    except (OSError, IndexError, ValueError):
        return None
    majeur = os.major(tty)
    return (majeur - 136) * 256 + os.minor(tty) if 136 <= majeur <= 143 else None


def _garder(fds, nom):
    """Lance la garde détachée sur ces descripteurs ; renvoie le chemin du journal."""
    dossier = os.path.join(os.path.expanduser("~"), ".cache", "serena", "serveurs")
    os.makedirs(dossier, mode=0o700, exist_ok=True)
    journal = os.path.join(dossier, f"{nom}.log")
    subprocess.Popen([sys.executable, "-I", "-c", _GARDE, journal, *map(str, fds)], pass_fds=fds,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return journal


def _preserver(items):
    """Met les serveurs à l'abri du redémarrage ; renvoie les entrées (terminaux) qu'il reste à fermer."""
    table, ecoute, maitres = _table(), _inodes_en_ecoute(), _maitres()
    a_fermer, gardes = [], []
    for i in items:
        proc = i["proc"]
        if proc.poll() is not None:
            continue
        if i["kind"] in _SERVICES:  # services du panneau : jamais arrêtés, on reprend leurs tubes
            fds = [f.fileno() for f in (getattr(proc, "stdout", None), getattr(proc, "stderr", None)) if f and not f.closed]
            serveurs = [proc.pid]
        else:
            if table is None:  # sans /proc : serveur indétectable, on garde tout plutôt que d'en éteindre un
                serveurs, fds = [proc.pid], list(maitres.values())
            else:
                membres = [p for p, (_, sid, etat) in table.items() if sid == proc.pid and etat != b"Z"]
                serveurs = [p for p in membres if _est_serveur(p, ecoute)]
                fds = [maitres[n] for n in {_pts(p) for p in membres} if n in maitres]
            if not serveurs:
                a_fermer.append(i)
                continue
        try:
            journal = _garder(fds, proc.pid) if fds else ""
        except OSError:
            signaler_erreur()
            journal = ""
        # on inscrit le serveur le plus haut (ex. le processus maître gunicorn, pas ses ouvriers)
        racine = next((p for p in serveurs if table is None or table.get(p, (0,))[0] not in serveurs), serveurs[0])
        gardes.append({"pid": racine, "label": i["label"], "journal": journal})
    deja = [g for g in json.loads(os.environ.get(_ENV, "[]")) if _vivant(g["pid"])]
    os.environ[_ENV] = json.dumps(deja + gardes)  # transmis au nouveau Serena par execv
    return a_fermer


def _vivant(pid):
    try:
        if os.waitpid(pid, os.WNOHANG)[0]:
            return False
    except ChildProcessError:
        pass  # pas un enfant direct
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True  # existe mais appartient à root
    return True


class _Garde:
    """Serveur conservé, réinscrit au gestionnaire de processus après le redémarrage."""

    def __init__(self, pid):
        self.pid, self.returncode = pid, None

    def poll(self):
        if self.returncode is None and not _vivant(self.pid):
            self.returncode = 0
        return self.returncode

    def send_signal(self, sig):
        os.kill(self.pid, sig)


def _surveiller(proc):
    while proc.poll() is None:
        time.sleep(2)
    REGISTRY.finish(proc)


def reinscrire() -> list:
    """Au démarrage : remet les serveurs conservés dans le gestionnaire de processus. Renvoie les lignes à afficher."""
    try:
        gardes = json.loads(os.environ.get(_ENV, "[]"))
    except ValueError:
        signaler_erreur()
        return []
    connus = {i["proc"].pid for i in REGISTRY.running()}
    lignes, vivants = [], []
    for g in gardes:
        if not _vivant(g["pid"]):
            continue
        vivants.append(g)
        if g["pid"] not in connus:
            proc = _Garde(g["pid"])
            REGISTRY.add(proc, g["label"], "garde")
            threading.Thread(target=_surveiller, args=(proc,), daemon=True).start()
            lignes.append(f"🔁 {g['label']} (PID {g['pid']}) {g['journal']}".rstrip())
    os.environ[_ENV] = json.dumps(vivants)
    return lignes


def fermer_terminaux(delai: float = 3.0) -> bool:
    """Ferme les terminaux sans serveur ; les serveurs restent allumés. Renvoie True si tout ce qui devait l'être est fermé."""
    items = _preserver([i for i in REGISTRY.running() if i["kind"] in _TYPES + _SERVICES])
    racines = {i["proc"].pid for i in items if i["proc"].poll() is None}
    if not racines:
        return True
    suivis = set()

    def envoyer(sig):
        vivants = _viser(racines, suivis)
        if vivants is None:  # sans /proc : groupe de chaque shell
            for pid in {i["proc"].pid for i in items}:
                _signaler(os.killpg, pid, sig)
        else:
            for pid in vivants:
                _signaler(os.kill, pid, sig)

    def attendre(duree):
        nonlocal items
        fin = time.monotonic() + duree
        while True:
            items = _recolter(items)
            if not items and not _viser(racines, suivis):
                return True
            if time.monotonic() >= fin:
                return False
            time.sleep(0.05)

    for sig in (signal.SIGHUP, signal.SIGCONT, signal.SIGTERM):  # SIGCONT : réveille les tâches suspendues
        envoyer(sig)
    if attendre(delai):
        return True
    envoyer(signal.SIGKILL)
    return attendre(1.0)
