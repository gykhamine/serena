"""Registre partagé des processus lancés depuis l'application (commandes du terminal, scripts Python) :
liste (en cours + terminés, gardés en mémoire pour la session) et arrêt en un clic.

Une seule implémentation de l'arrêt pour le bouton « Interrompre » du terminal et pour le gestionnaire de processus.
Arrêt : SIGTERM sur tout le groupe de processus (shell + enfants), puis SIGKILL après un court délai si besoin —
jamais de killpg sur le groupe de l'application elle-même (processus lancés sans groupe dédié : signal sur le seul processus).
"""
from .erreurs import signaler_erreur
import os
import signal
import threading
import time

from gi.repository import GLib

HISTORIQUE_MAX = 50      # entrées gardées : les plus anciennes entrées terminées sont oubliées au-delà
DELAI_SIGKILL_MS = 2000  # délai entre l'arrêt propre (SIGTERM) et l'arrêt forcé (SIGKILL)


class ProcessRegistry:
    def __init__(self):
        self._items, self._listeners, self._lock = [], [], threading.Lock()

    # ── Abonnements (appelés dans la boucle GTK, quel que soit le thread émetteur) ──
    def connect(self, callback):
        self._listeners.append(callback)

    def _notify(self):
        for cb in list(self._listeners):
            GLib.idle_add(lambda cb=cb: (cb(), False)[1])

    # ── Enregistrement ──────────────────────────────────────────────────────────────
    def add(self, proc, label, kind="terminal", killer=None):
        item = {"proc": proc, "label": label, "kind": kind, "killer": killer, "start": time.time(), "end": None, "code": None}
        with self._lock:
            self._items.append(item)
            finis = [i for i in self._items if i["end"] is not None]
            for ancien in finis[:max(0, len(self._items) - HISTORIQUE_MAX)]:
                self._items.remove(ancien)
        self._notify()
        return item

    def finish(self, proc):
        with self._lock:
            for i in self._items:
                if i["proc"] is proc and i["end"] is None:
                    i["end"], i["code"] = time.time(), proc.returncode
        self._notify()

    def items(self):
        with self._lock:
            return list(self._items)

    def running(self):
        return [i for i in self.items() if i["end"] is None]

    def clear_finished(self):
        with self._lock:
            self._items = [i for i in self._items if i["end"] is None]
        self._notify()

    # ── Arrêt ───────────────────────────────────────────────────────────────────────
    @staticmethod
    def _group(proc):
        try:
            pg = os.getpgid(proc.pid)
        except OSError:
            return None
        return pg if pg != os.getpgrp() else None

    @staticmethod
    def _send(proc, pg, sig):
        try:
            if pg:
                os.killpg(pg, sig)
            else:
                proc.send_signal(sig)
        except OSError:
            signaler_erreur()  # déjà terminé, ou droits insuffisants : rien d'autre à tenter

    def kill(self, proc):
        killer = next((i["killer"] for i in self.items() if i["proc"] is proc and i["killer"]), None)
        if killer:  # arrêt propre au type de processus (ex. panneau de contrôle : repli root, bloquant -> hors thread GTK)
            threading.Thread(target=killer, args=(proc,), daemon=True).start()
            return
        pg = self._group(proc)
        self._send(proc, pg, signal.SIGTERM)
        GLib.timeout_add(DELAI_SIGKILL_MS, self._hard_kill, proc, pg)

    def _hard_kill(self, proc, pg):
        if pg or proc.poll() is None:  # groupe : les enfants qui ignorent SIGTERM sont aussi achevés
            self._send(proc, pg, signal.SIGKILL)
        return False

    def kill_all(self):
        for i in self.running():
            self.kill(i["proc"])


class PtyProcess:
    """Adaptateur minimal (pid, returncode, poll, send_signal) pour inscrire au registre le shell d'un terminal tty natif
    (pty.fork : le shell est chef de sa session, donc de son propre groupe). returncode est posé par la fenêtre à la fermeture."""

    def __init__(self, pid):
        self.pid, self.returncode = pid, None

    def poll(self):
        return self.returncode

    def send_signal(self, sig):
        os.kill(self.pid, sig)


class PtyProcess:
    """Adaptateur minimal (pid, returncode, poll, send_signal) pour inscrire au registre le shell d'un terminal tty natif
    (pty.fork : le shell est chef de sa session, donc de son propre groupe). returncode est posé par la fenêtre à la fermeture."""

    def __init__(self, pid):
        self.pid, self.returncode = pid, None

    def poll(self):
        return self.returncode

    def send_signal(self, sig):
        os.kill(self.pid, sig)


REGISTRY = ProcessRegistry()
