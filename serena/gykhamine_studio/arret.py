"""arret — arrêter depuis la page une opération lancée en arrière-plan. Bibliothèque standard uniquement.

Seules les commandes Git qui ne touchent pas à l'arbre de travail (clone, fetch, push, ls-remote) sont tuées : jamais une fusion,
un commit ni la copie des fichiers d'une mise à jour. Après un arrêt, l'opération s'interrompt à l'étape suivante."""
from __future__ import annotations

import os
import signal
import subprocess
import threading

ARRETABLES = {"clone", "fetch", "push", "ls-remote"}
_courant = threading.local()


class Arretee(BaseException):      # BaseException : aucun « except Exception » ne doit la prendre pour un échec à réparer
    pass


class Jeton:
    def __init__(self):
        self.verrou, self.processus, self.demande = threading.Lock(), set(), False

    def annuler(self) -> bool:
        """Faux si rien d'arrêtable ne tourne en ce moment."""
        with self.verrou:
            if not self.processus:
                return False
            self.demande = True
            for p in self.processus:
                _signaler(p, signal.SIGTERM)      # SIGTERM : git retire ses fichiers de verrou
                minuteur = threading.Timer(3, lambda p=p: p.poll() is None and _signaler(p, signal.SIGKILL))
                minuteur.daemon = True
                minuteur.start()
            return True


def _signaler(p, sig):
    try:
        os.killpg(p.pid, sig)      # git et ses sous-processus (ssh, git-remote-https)
    except (ProcessLookupError, PermissionError):
        pass


def lier(jeton: Jeton | None):
    _courant.jeton = jeton


def verifier():
    jeton = getattr(_courant, "jeton", None)
    if jeton and jeton.demande:
        raise Arretee()


def _sous_commande(cmd) -> str:
    args = iter(cmd[1:])
    for a in args:
        if a in ("-C", "-c"):
            next(args, None)
        elif not str(a).startswith("-"):
            return str(a)
    return ""


def run(cmd, *, capture_output=False, timeout=None, **kw):
    """Comme subprocess.run ; la commande est arrêtable si elle tourne pour une tâche de la page."""
    jeton = getattr(_courant, "jeton", None)
    verifier()
    if jeton is None or _sous_commande(cmd) not in ARRETABLES:
        return subprocess.run(cmd, capture_output=capture_output, timeout=timeout, **kw)
    if capture_output:
        kw.update(stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    with jeton.verrou:
        p = subprocess.Popen(cmd, start_new_session=True, **kw)
        jeton.processus.add(p)
    try:
        try:
            sortie, erreur = p.communicate(timeout=timeout)
        except BaseException:
            _signaler(p, signal.SIGKILL)
            p.communicate()
            raise
    finally:
        with jeton.verrou:
            jeton.processus.discard(p)
    verifier()
    return subprocess.CompletedProcess(cmd, p.returncode, sortie, erreur)
