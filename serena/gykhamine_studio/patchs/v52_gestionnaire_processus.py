#!/usr/bin/env python3
"""v52 — gestionnaire de processus du terminal : liste des processus lancés (terminal + scripts Python),
en cours ou terminés, arrêt en un clic.

Nouveaux fichiers (déjà dans le projet) : process_registry.py (registre partagé + arrêt SIGTERM puis SIGKILL sur le groupe),
widgets/process_manager_button.py (bouton + popover). Ce script branche l'existant : bouton dans l'en-tête du terminal,
enregistrement des commandes du terminal et des scripts lancés depuis l'éditeur (app/workspace.py : groupe de
processus dédié pour pouvoir tout arrêter), bouton « Interrompre » du terminal sur le même arrêt, icônes et textes fr/en.

Idempotent : un remplacement déjà fait est ignoré ; un ancien texte introuvable arrête le script.
Lancer depuis la racine du projet : python3 patchs/v52_gestionnaire_processus.py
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


T = "widgets/terminal_panel.py"
sub(T, "from ..url_links import tag_urls, connect_url_clicks\n",
    "from ..url_links import tag_urls, connect_url_clicks\n"
    "from ..process_registry import REGISTRY\n"
    "from .process_manager_button import ProcessManagerButton\n")
sub(T, "        self._procs = []  # processus en cours (bouton ⏹ Interrompre)\n",
    "        # Processus lancés : registre partagé process_registry.REGISTRY (bouton ⏹ Interrompre + gestionnaire de processus)\n")
sub(T, "            header.append(btn_console)\n",
    "            header.append(btn_console)\n"
    "        header.append(ProcessManagerButton(css_classes=[\"ctrl-btn-small\"]))  # gestionnaire de processus : liste + arrêt en un clic\n")
sub(T, "                self._procs.append(proc)\n",
    "                REGISTRY.add(proc, cmd_text, \"terminal\")\n")
sub(T, "                if proc in self._procs: self._procs.remove(proc)\n",
    "                REGISTRY.finish(proc)\n")
sub(T, '''        # SIGKILL sur tout le groupe de processus (shell + enfants) : une boucle infinie reste arretable.
        for p in list(self._procs):
            try: os.killpg(p.pid, signal.SIGKILL)
            except Exception: p.kill()
        self._log("⏹ Interrompu" if self._procs else t("widgets/terminal_panel.py:r:268:55"), "error")''',
    '''        # Même arrêt que le gestionnaire de processus : SIGTERM puis SIGKILL sur tout le groupe (shell + enfants).
        n = len(REGISTRY.running())
        REGISTRY.kill_all()
        self._log("⏹ Interrompu" if n else t("widgets/terminal_panel.py:r:268:55"), "error")''')

W = "app/workspace.py"
sub(W, "from ..async_utils import run_async\n", "from ..async_utils import run_async\nfrom ..process_registry import REGISTRY\n")
sub(W, "text=True, bufsize=0)\n                def _read(stream):",
    "text=True, bufsize=0, start_new_session=True)  # groupe dédié : le gestionnaire de processus peut tout arrêter\n"
    "                REGISTRY.add(proc, f\"python {path.name}\", \"script\")\n"
    "                def _read(stream):")
sub(W, "t1.start(); t2.start(); t1.join(); t2.join(); proc.wait()\n                GLib.idle_add(self.terminal_panel._log, tf(\"app/workspace.py:r:78:56\"",
    "t1.start(); t2.start(); t1.join(); t2.join(); proc.wait(); REGISTRY.finish(proc)\n                GLib.idle_add(self.terminal_panel._log, tf(\"app/workspace.py:r:78:56\"")

I = "ui_icons.py"
sub(I, '''    "open_console":        ("document-properties-symbolic", "Console applicative : ce que le système dit de l'application (stdout/stderr du processus)"),
''', '''    "open_console":        ("document-properties-symbolic", "Console applicative : ce que le système dit de l'application (stdout/stderr du processus)"),
    "process_manager":     ("view-list-symbolic", "ui_icons.py:process_manager"),
    "process_stop":        ("media-playback-stop-symbolic", "ui_icons.py:process_stop"),
    "process_stop_all":    ("process-stop-symbolic", "ui_icons.py:process_stop_all"),
    "process_clear":       ("edit-clear-all-symbolic", "ui_icons.py:process_clear"),
''')

P = "widgets/process_manager_button.py:"
NEW = {
    "ui_icons.py:process_manager": ("Processus lancés depuis le terminal et les scripts (arrêt en un clic)", "Processes launched from the terminal and scripts (stop with one click)"),
    "ui_icons.py:process_stop": ("Arrêter ce processus", "Stop this process"),
    "ui_icons.py:process_stop_all": ("Arrêter tous les processus en cours", "Stop all running processes"),
    "ui_icons.py:process_clear": ("Effacer les processus terminés de la liste", "Clear finished processes from the list"),
    P + "title": ("Processus lancés", "Launched processes"),
    P + "empty": ("Aucun processus lancé pour l'instant.", "No process launched yet."),
    P + "running": ("En cours — PID {0}", "Running — PID {0}"),
    P + "done": ("Terminé (code {0})", "Finished (code {0})"),
    P + "stopped": ("Arrêté (signal {0})", "Stopped (signal {0})"),
}
for code, idx in (("fr", 0), ("en", 1)):
    p = ROOT / "i18n_defaults" / f"{code}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    for k, v in NEW.items():
        d[k] = v[idx]
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
print("OK v52")
