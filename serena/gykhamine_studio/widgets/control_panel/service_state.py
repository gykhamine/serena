"""service_state — etat REEL des serveurs du Control Panel : voyants, arret fiable, sync periodique.

Avant : voyant et bouton Arreter ne dependaient que du Popen lance par le panneau (serveur lance
ailleurs, via sudo, apres redemarrage, en mode Load Balancer `gunicorn_8001`... = voyant faux, Arreter inerte)
et `terminate()` ne tuait que le parent (runserver/gunicorn/sudo laissaient leurs enfants tenir le port)."""
from ...erreurs import journaliser_erreur, signaler_erreur
import os, re, signal, subprocess, threading, time
from gi.repository import GLib
from ...async_utils import run_async
from ...config import global_log
from .nginx_shared import run_privileged
from ... import automation
from ...i18n import tf
from ...i18n import t


class ServiceStateMixin:
    """Méthodes de ControlPanel : sonde d'etat, arret par groupe de processus, synchronisation des voyants."""

    # nom du voyant -> motif de recherche systeme (pkill/pgrep -f) pour un serveur lance hors du panneau
    _SERVICE_PATTERNS = {"runserver": "manage.py runserver", "gunicorn": "gunicorn", "uvicorn": "uvicorn"}
    # nom du voyant -> (option pgrep, motif) pour les services demarres par commande systeme
    _SERVICE_PROBES = {"postgresql": ("-x", "postgres"), "redis": ("-x", "redis-server"),
                       "nginx": ("-x", "nginx"), "coturn": ("-x", "turnserver"),
                       "cluster_dns": ("-f", "gykhamine-cluster-dns.conf")}

    def _priv(self, argv, timeout=60, input_text=None):
        """Commande root jamais bloquante : `sudo -n`, puis pkexec (fenêtre Polkit) si sudo veut un mot de passe.
        A appeler hors thread GTK. Avant, `sudo -n` échouait en silence quand aucune règle NOPASSWD n'existait :
        les boutons Arrêter « ne faisaient rien »."""
        return run_privileged(argv, input_text=input_text, timeout=timeout,
                              log_cb=lambda m: GLib.idle_add(self.terminal._log, m))

    _PW_MARKERS = ("password", "terminal", "mot de passe", "askpass")

    @classmethod
    def _sudo_wants_password(cls, stderr):
        """Vrai si sudo lui-même (lignes « sudo: ... ») réclame un mot de passe / un terminal — et pas le programme lancé."""
        return any(l.lower().startswith("sudo:") and any(m in l.lower() for m in cls._PW_MARKERS) for l in (stderr or "").splitlines())

    def _sudo_run(self, argv, check=False, input=None, text=None, capture_output=False, timeout=None, **_ignored):
        """Remplaçant direct de `subprocess.run(["sudo", ...])` pour une appli graphique : `sudo -n` (jamais d'invite
        sur un tty absent), puis pkexec (fenêtre Polkit) si sudo veut un mot de passe. Garde la sémantique de
        subprocess.run (check, input, capture_output, text) ; `-u user` est converti en `pkexec --user`.
        A appeler hors thread GTK. Une sortie non demandée (capture_output=False) n'est journalisée qu'en cas d'échec."""
        args = list(argv)
        if args and args[0] == "sudo": args = args[1:]
        user = None
        while args and args[0].startswith("-"):
            if args[0] == "-n": args = args[1:]
            elif args[0] == "-u" and len(args) > 1: user, args = args[1], args[2:]
            else: break
        def _go(prefix):
            return subprocess.run(prefix + args, input=input, capture_output=True, text=True, timeout=timeout or 1800)
        r = _go(["sudo", "-n"] + (["-u", user] if user else []))
        if r.returncode != 0 and self._sudo_wants_password(r.stderr) and not automation.sans_fenetre():   # automatisation : jamais de fenêtre Polkit
            GLib.idle_add(self.terminal._log, t("widgets/control_panel/service_state.py:r:53:46"))
            r = _go(["pkexec"] + (["--user", user] if user else []))
        out, err = r.stdout or "", r.stderr or ""
        if r.returncode != 0 and not capture_output and err.strip():
            GLib.idle_add(self.terminal._log, f"❌ {' '.join(map(str, args[:3]))} : {err.strip()[-300:]}")
        if text is not True: out, err = out.encode(), err.encode()
        cp = subprocess.CompletedProcess(argv, r.returncode, out, err)
        if check and r.returncode != 0:
            raise subprocess.CalledProcessError(r.returncode, argv, out, err)
        return cp

    def _shell_run(self, script, timeout=1800):
        """`subprocess.run(script, shell=True, capture_output=True, text=True)` ; si le script contient `sudo`,
        ces `sudo` sont retirés et le script entier tourne en root via _priv (sudo -n puis pkexec : une seule authentification)."""
        if re.search(r"(?<![\w/.-])sudo\s", script):
            return self._priv(["bash", "-c", re.sub(r"(?<![\w/.-])sudo\s+(?:-n\s+)?", "", script)], timeout=timeout)
        return subprocess.run(script, shell=True, capture_output=True, text=True, timeout=timeout)

    @staticmethod
    def _pgrep_alive(*args):
        """True si `pgrep <args>` trouve au moins un processus."""
        try:
            return subprocess.run(["pgrep", *args], capture_output=True, timeout=3).returncode == 0
        except Exception:
            return False

    def _pkill_escalade(self, pattern, alive):
        """Arrêt par motif : SIGTERM utilisateur, SIGTERM root, puis SIGKILL root. `alive()` -> bool, vérifié entre chaque étape."""
        for root, sig in ((False, "-15"), (True, "-15"), (True, "-9")):
            if not alive(): break
            argv = ["pkill", sig, "-f", self._pat(pattern)]
            try:
                if root: self._priv(argv)
                else: subprocess.run(argv, capture_output=True, timeout=10)
            except Exception as exc:
                global_log(tf("widgets/control_panel/service_state.py:log:89:27", pattern, type(exc).__name__, exc))
            time.sleep(1)
        return alive()

    @staticmethod
    def _pat(pattern):
        """`pkill/pgrep -f` : « [g]unicorn » ne correspond plus à la ligne de commande de `sudo -n pkill -f gunicorn`
        (le wrapper sudo se tuait lui-même et/ou comptait comme « serveur encore actif »)."""
        return f"[{pattern[0]}]{pattern[1:]}" if pattern and pattern[0].isalnum() else pattern

    def _survivors(self, pattern, exact=False):
        """Lignes `pid commande` des processus qui font encore croire que le service tourne (diagnostic de l'arrêt)."""
        try:
            out = subprocess.run(["pgrep", "-a", "-x" if exact else "-f", pattern if exact else self._pat(pattern)],
                                 capture_output=True, text=True, timeout=3).stdout.strip().splitlines()
        except Exception:
            return ""
        return " | ".join(l[:90] for l in out[:4])

    def _service_procs(self, base):
        """Processus suivis du service `base` (`gunicorn` ET `gunicorn_8001`, ... en mode Load Balancer)."""
        return [(k, p) for k, p in list(self.processes.items())
                if p is not None and (k == base or re.fullmatch(re.escape(base) + r"_\d+", k))]

    def _service_alive(self, base):
        if any(p.poll() is None for _k, p in self._service_procs(base)):
            return True
        if base == "nfs_server":
            return getattr(self, "_nfsd_stop_event", None) is not None
        probe = self._SERVICE_PROBES.get(base) or (("-f", self._SERVICE_PATTERNS[base]) if base in self._SERVICE_PATTERNS else None)
        if not probe:
            return False
        try:
            return subprocess.run(["pgrep", probe[0], self._pat(probe[1]) if probe[0] == "-f" else probe[1]], capture_output=True, timeout=3).returncode == 0
        except Exception:
            return False

    def _kill_proc_tree(self, proc, wait=3):
        """SIGTERM sur tout le groupe du process (parent + enfants), SIGKILL s'il resiste ; repli `sudo -n kill`
        si le groupe appartient a root. Jamais le groupe de l'appli elle-meme. A appeler hors thread GTK."""
        try:
            pgid = os.getpgid(proc.pid)
        except Exception:
            pgid = None
        if pgid is not None and pgid == os.getpgrp():
            pgid = None
        def _sig(sig):
            try:
                if pgid: os.killpg(pgid, sig)
                else: proc.send_signal(sig)
            except ProcessLookupError:
                journaliser_erreur()
            except PermissionError:
                self._priv(["kill", f"-{int(sig)}", "--", f"-{pgid}" if pgid else str(proc.pid)])
            except Exception as exc:
                global_log(tf("widgets/control_panel/service_state.py:log:144:27", proc.pid, type(exc).__name__, exc))
        _sig(signal.SIGTERM)
        try:
            proc.wait(timeout=wait)
        except Exception:
            _sig(signal.SIGKILL)
            try: proc.wait(timeout=2)
            except Exception: signaler_erreur()

    def _stop_process_group(self, base):
        """Arret unique de tout serveur du panneau (Dev Server, Gunicorn, Uvicorn...) : processus suivis
        (groupe entier), puis recherche systeme si le serveur a ete lance hors du panneau ; resultat verifie."""
        procs = self._service_procs(base)
        pat = self._SERVICE_PATTERNS.get(base)
        if not procs and not pat:
            self.terminal._log(tf("widgets/control_panel/service_state.py:r:157:31", base))
            return
        self.terminal._log(tf("widgets/control_panel/service_state.py:r:159:27", base))  # retour immédiat du clic (même depuis le HUD)
        def _work():
            for _k, p in procs:
                if p.poll() is None: self._kill_proc_tree(p)
            if pat: self._pkill_escalade(pat, lambda: self._service_alive(base))
            return self._service_alive(base)
        def _done(still):
            for k, _p in procs: self.processes.pop(k, None)
            self._set_dot(base, still)
            self.terminal._log(tf("widgets/control_panel/service_state.py:r:168:31", base, self._survivors(pat) if pat else '') if still else tf("widgets/control_panel/service_state.py:r:168:137", base))
        def _err(exc):
            self.terminal._log(tf("widgets/control_panel/service_state.py:r:170:31", base, type(exc).__name__, exc))
        run_async(_work, on_done=_done, on_error=_err)

    def _start_service_state_sync(self):
        """Voyants recales toutes les 3 s sur l'etat reel (scan hors thread GTK)."""
        def _apply(states):
            for n, alive in states.items():
                try: self._set_dot(n, alive)
                except Exception as exc: global_log(tf("widgets/control_panel/service_state.py:log:180:52", n, type(exc).__name__, exc))
            return False
        def _scan():
            names = [n for n in list(self._status_dots) if n in self._SERVICE_PATTERNS or n in self._SERVICE_PROBES or n == "nfs_server"]
            GLib.idle_add(_apply, {n: self._service_alive(n) for n in names})
        def _tick():
            threading.Thread(target=_scan, daemon=True).start()
            return True
        GLib.timeout_add_seconds(3, _tick); _tick()
