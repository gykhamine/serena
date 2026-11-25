#!/usr/bin/env python3
"""v53 — gestionnaire de processus : ajoute à la liste les commandes lancées depuis le panneau de contrôle
(services, manage.py : widgets/control_panel/django_commands.py::_run_cmd) et les fenêtres terminal natives (terminal_tty.py).

- Panneau de contrôle : l'arrêt réutilise ControlPanel._kill_proc_tree (SIGTERM puis SIGKILL sur le groupe, repli root via _priv) —
  le registre accepte un « killer » propre au type de processus (exécuté hors thread GTK) au lieu d'une seconde implémentation.
- Fenêtre tty native : le shell (pty.fork) est inscrit via un adaptateur minimal PtyProcess ; l'arrêter ferme la fenêtre
  (le shell interactif ignore SIGTERM : SIGKILL du groupe après le délai, puis EOF -> fermeture normale).

Idempotent : un remplacement déjà fait est ignoré ; un ancien texte introuvable arrête le script.
Lancer depuis la racine du projet : python3 patchs/v53_processus_panneau_et_tty.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sub(fichier, ancien, nouveau, count=1):
    p = ROOT / fichier
    s = p.read_text(encoding="utf-8")
    n = s.count(ancien)
    if n == 0 and (nouveau in s or not nouveau):
        return  # déjà fait
    if n != count:
        sys.exit(f"ECHEC {fichier} : {n} occurrence(s) au lieu de {count} pour : {ancien[:70]!r}")
    p.write_text(s.replace(ancien, nouveau), encoding="utf-8")


R = "process_registry.py"
sub(R, '''    def add(self, proc, label, kind="terminal"):
        item = {"proc": proc, "label": label, "kind": kind, "start": time.time(), "end": None, "code": None}''',
    '''    def add(self, proc, label, kind="terminal", killer=None):
        item = {"proc": proc, "label": label, "kind": kind, "killer": killer, "start": time.time(), "end": None, "code": None}''')
sub(R, '''    def kill(self, proc):
        pg = self._group(proc)''', '''    def kill(self, proc):
        killer = next((i["killer"] for i in self.items() if i["proc"] is proc and i["killer"]), None)
        if killer:  # arrêt propre au type de processus (ex. panneau de contrôle : repli root, bloquant -> hors thread GTK)
            threading.Thread(target=killer, args=(proc,), daemon=True).start()
            return
        pg = self._group(proc)''')
sub(R, '''REGISTRY = ProcessRegistry()''', '''class PtyProcess:
    """Adaptateur minimal (pid, returncode, poll, send_signal) pour inscrire au registre le shell d'un terminal tty natif
    (pty.fork : le shell est chef de sa session, donc de son propre groupe). returncode est posé par la fenêtre à la fermeture."""

    def __init__(self, pid):
        self.pid, self.returncode = pid, None

    def poll(self):
        return self.returncode

    def send_signal(self, sig):
        os.kill(self.pid, sig)


REGISTRY = ProcessRegistry()''')

C = "widgets/control_panel/django_commands.py"
sub(C, "from ...terminal_tty import NativeTtyTerminal\n",
    "from ...terminal_tty import NativeTtyTerminal\nfrom ...process_registry import REGISTRY\n")
sub(C, "                    if name: self.processes[name] = proc\n",
    "                    if name: self.processes[name] = proc\n"
    "                    REGISTRY.add(proc, str(cmd) if shell else \" \".join(str(c) for c in run_cmd), \"service\" if name else \"command\", killer=self._kill_proc_tree)\n")
sub(C, "t_out.join(); t_err.join(); proc.wait()\n                    if attempt == 0 and is_sudo",
    "t_out.join(); t_err.join(); proc.wait(); REGISTRY.finish(proc)\n                    if attempt == 0 and is_sudo")

Y = "terminal_tty.py"
sub(Y, "from .url_links import tag_urls, connect_url_clicks\n",
    "from .url_links import tag_urls, connect_url_clicks\nfrom .process_registry import REGISTRY, PtyProcess\n")
sub(Y, "            self.is_running = True\n            attrs = termios.tcgetattr(self.master_fd)",
    "            self.is_running = True\n"
    "            self._reg = PtyProcess(self.pid)  # inscrit au gestionnaire de processus (le shell est chef de sa session)\n"
    "            REGISTRY.add(self._reg, f\"{self.get_title()} — {self.command}\" if self.command else str(self.get_title()), \"tty\")\n"
    "            attrs = termios.tcgetattr(self.master_fd)")
sub(Y, "        pid, master_fd = self.pid, self.master_fd\n",
    "        pid, master_fd = self.pid, self.master_fd\n        reg = getattr(self, \"_reg\", None)\n")
sub(Y, "                    os.kill(pid, 9); os.waitpid(pid, 0)\n",
    "                    os.kill(pid, 9); _, st = os.waitpid(pid, 0)\n"
    "                    if reg: reg.returncode = os.waitstatus_to_exitcode(st)\n")
sub(Y, "            if master_fd:\n                try:\n                    os.close(master_fd)",
    "            if reg:\n                if reg.returncode is None: reg.returncode = -9\n                REGISTRY.finish(reg)\n"
    "            if master_fd:\n                try:\n                    os.close(master_fd)")

NEW = {
    "ui_icons.py:process_manager": ("Processus lancés par l'application (terminal, scripts, panneau de contrôle) — arrêt en un clic",
                                    "Processes launched by the application (terminal, scripts, control panel) — stop with one click"),
}
for code, idx in (("fr", 0), ("en", 1)):
    p = ROOT / "i18n_defaults" / f"{code}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    for k, v in NEW.items():
        d[k] = v[idx]
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
print("OK v53")
