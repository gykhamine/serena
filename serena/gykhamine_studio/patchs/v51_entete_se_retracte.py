#!/usr/bin/env python3
"""v51 — boutons de l'en-tête : tout dialogue/popover se rétracte dès la validation (comme « Nouveau projet Django »).

Cloner : le dialogue se ferme au clic sur valider, le clonage continue en arrière-plan (notification de début,
de succès ou d'échec) ; plus de barre de progression gardée ouverte. Compteur de tokens : le popover se referme
après un changement de fréquence ou une remise à zéro. Ouvrir (sélecteur système) et Agent Gy (aucun dialogue)
se comportaient déjà ainsi.

Idempotent : un remplacement déjà fait est ignoré ; un ancien texte introuvable arrête le script.
Lancer depuis la racine du projet : python3 patchs/v51_entete_se_retracte.py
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
        return  # déjà fait (texte neuf présent, ou suppression déjà effectuée)
    if n != count:
        sys.exit(f"ECHEC {fichier} : {n} occurrence(s) au lieu de {count} pour : {ancien[:70]!r}")
    p.write_text(s.replace(ancien, nouveau), encoding="utf-8")


F = "app/projects.py"
sub(F, '''        # Barre de progression + log
        progress = Gtk.ProgressBar(); progress.set_visible(False)
        box.append(progress)
        status_lbl''', '''        # Message de validation seulement (URL vide) : après validation le dialogue se rétracte, plus de progression ici
        status_lbl''')
sub(F, '''        def _pulse():
            if progress.get_visible():
                progress.pulse()
                return True
            return False

        def _do_clone(*_):''', '''        def _do_clone(*_):''')  # ancre sur _do_clone : le même bloc existe, inutilisé, dans « Nouveau projet »
sub(F, '''            btn_ok.set_sensitive(False)
            btn_cancel.set_sensitive(False)
            progress.set_visible(True)
            GLib.timeout_add(120, _pulse)

            import shutil, subprocess, threading
''', '''            import shutil, subprocess, threading
''')
sub(F, '''            clone_dir = Path(dst) / repo_name

            def _on_success(path):
                progress.set_visible(False)
                dlg.close()
                if self._load_project(path):''', '''            clone_dir = Path(dst) / repo_name

            dlg.close()  # se rétracte dès la validation (comme « Nouveau projet Django ») ; le clonage continue en arrière-plan
            self._show_toast(tf("app/projects.py:clone:started", repo_name))

            def _on_success(path):
                if self._load_project(path):''')
sub(F, '''            def _on_error(msg):
                progress.set_visible(False)
                status_lbl.set_text(f"❌ {msg}")
                btn_ok.set_sensitive(True); btn_cancel.set_sensitive(True)
''', '''            def _on_error(msg):
                global_log(f"Clone échoué ({repo_name}) : {msg}")  # la notification disparaît vite : le détail reste au journal
                self._show_toast(tf("app/projects.py:clone:failed", msg))  # dialogue déjà rétracté : l'erreur se dit par notification
''')

F = "widgets/token_counter.py"
sub(F, '''        cfg["token_reset_period"] = key

        def _work():''', '''        cfg["token_reset_period"] = key
        if not getattr(self, "_applying", False):
            self.popdown()  # changement fait par la personne : le popover se rétracte (pas lors d'un set programmatique)

        def _work():''')
sub(F, '''        if cfg is None:
            return
        run_async(lambda: reset_token_usage(cfg), on_done=self._apply)''', '''        if cfg is None:
            return
        self.popdown()  # se rétracte dès la validation
        run_async(lambda: reset_token_usage(cfg), on_done=self._apply)''')
sub(F, '''        if self.combo_period.get_active_id() != key:
            self.combo_period.set_active_id(key)
''', '''        if self.combo_period.get_active_id() != key:
            self._applying = True  # set programmatique : ne doit pas refermer le popover
            try:
                self.combo_period.set_active_id(key)
            finally:
                self._applying = False
''')

NEW = {
    "app/projects.py:clone:started": ("Clonage de « {0} » en cours…", "Cloning “{0}”…"),
    "app/projects.py:clone:failed": ("Échec du clonage : {0}", "Clone failed: {0}"),
}
for code, idx in (("fr", 0), ("en", 1)):
    p = ROOT / "i18n_defaults" / f"{code}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    for k, v in NEW.items():
        d[k] = v[idx]
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
print("OK v51")
