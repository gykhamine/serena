"""Panneau de contrôle : plusieurs serveurs Llama / Whisper / CrispASR en parallèle (ai_services.py + model_rotation_ui.py).

    python3 -m unittest tests.test_ai_services_multi        (depuis le dossier PARENT du paquet)

Sans GTK : `gi`, la config, la BD et les dialogues sont remplacés par des substituts ; la logique réelle du panneau (lancement par port, liste,
arrêt ciblé, relance, port occupé) tourne contre de faux serveurs (process dont la ligne de commande contient <binaire> … --port N).
Ce qui n'est PAS couvert : le rendu GTK des lignes de la liste et les vrais binaires."""
import importlib
import os
import socket
import subprocess
import sys
import time
import types
import unittest
from pathlib import Path
from unittest import mock

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
P = PKG.name


def _stubs():
    def mod(nom, **attrs):
        m = types.ModuleType(nom)
        m.__dict__.update(attrs)
        sys.modules[nom] = m
        return m
    glib = types.SimpleNamespace(idle_add=lambda f, *a: f(*a), timeout_add_seconds=lambda *a: 0)
    mod("gi"); mod("gi.repository", GLib=glib, Gtk=mock.MagicMock(), Pango=mock.MagicMock())
    sys.modules["gi"].repository = sys.modules["gi.repository"]
    mod(P + ".erreurs", signaler_erreur=lambda *a, **k: None, journaliser_erreur=lambda *a, **k: None)
    mod(P + ".config", global_log=lambda *a, **k: None)

    def run_async(fn, on_done=None, on_error=None):               # synchrone : le test attend la fin
        try:
            r = fn()
        except Exception as exc:
            if on_error:
                on_error(exc)
            return
        if on_done:
            on_done(r)
    mod(P + ".async_utils", run_async=run_async, StaleGuard=object)
    from importlib import import_module
    nd = import_module(P + ".net_dualstack")
    mod(P + ".database", is_port_in_use=nd.port_in_use,
        find_free_port=lambda a, b, host="0.0.0.0": next((p for p in range(a, b + 1) if not nd.port_in_use(p, host)), None))
    mod(P + ".ai_engine", LlamaSetupDialog=object, WhisperSetupDialog=object, CrispTTSSetupDialog=object)
    mod(P + ".automation")
    for nom in ("widgets", "widgets.control_panel"):
        m = types.ModuleType(f"{P}.{nom}")
        m.__path__ = [str(PKG / nom.replace(".", "/"))]
        sys.modules[f"{P}.{nom}"] = m
    mod(P + ".widgets.control_panel.nginx_shared", run_privileged=lambda *a, **k: None)


try:
    _stubs()
    _ai = importlib.import_module(P + ".widgets.control_panel.ai_services")
    _rot = importlib.import_module(P + ".widgets.control_panel.model_rotation_ui")
    _ss = importlib.import_module(P + ".widgets.control_panel.service_state")
    IMPORT_ERR = ""
except Exception as exc:                                          # pragma: no cover
    IMPORT_ERR = f"{type(exc).__name__}: {exc}"


class Texte:
    def __init__(self):
        self.t = ""

    def set_text(self, v):
        self.t = v


class Panneau(_ai.AiServicesMixin, _rot.ModelRotationMixin, _ss.ServiceStateMixin):
    def __init__(self, cfg):
        self.cfg, self.logs, self.toasts, self.processes, self.rotations, self.etats = cfg, [], [], {}, [], []
        self.terminal = types.SimpleNamespace(_log=self.logs.append)
        self.llama_status_text, self.whisper_status_text, self.crispasr_status_text = Texte(), Texte(), Texte()

    def get_config(self): return self.cfg
    def show_toast(self, m): self.toasts.append(m)
    def _retour_terminal(self): pass
    def _set_dot(self, *a): pass
    def _update_llama_status(self, v): self.etats.append(("llama", v))
    def _update_whisper_status(self, v): self.etats.append(("whisper", v))
    def _update_crispasr_status(self, v): self.etats.append(("crispasr", v))

    def _run_cmd(self, cmd, cwd=None, name=None, **k):
        """Faux lancement : un process vivant dont la ligne de commande est celle du serveur (sans sudo)."""
        self.processes[name] = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", *cmd[1:]],
                                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def _rotate_model(self, kind, path, port=None):
        self.rotations.append((kind, path, port))


@unittest.skipIf(IMPORT_ERR, f"panneau non importable ici : {IMPORT_ERR}")
class Multi(unittest.TestCase):
    def setUp(self):
        self.p = Panneau({"llama_port": "18080", "whisper_port": "18081", "crispasr_port": "18082", "llama_rotation": False})

    def tearDown(self):
        for proc in self.p.processes.values():
            proc.kill(); proc.wait()

    def _etat(self, nom, attendu, delai=5):
        fin = time.time() + delai
        while time.time() < fin:
            self.p._ai_scan([nom]); time.sleep(0.25)
            if {i.port: i.alive for i in self.p._ai_reg().list(nom)} == attendu:
                return True
        return {i.port: i.alive for i in self.p._ai_reg().list(nom)} == attendu

    def test_deux_llama_en_parallele_arret_et_relance_cibles(self):
        p = self.p
        p._start_llama_sudo("/opt/x/llama-server", "/m/a.gguf", "18080")
        p._start_llama_sudo("/opt/x/llama-server", "/m/b.gguf", "18083")
        self.assertTrue(self._etat("llama", {"18080": True, "18083": True}))
        self.assertEqual(set(p.processes), {"llama_18080", "llama_18083"})
        self.assertIn("2", p.llama_status_text.t)                                  # « 2 serveurs en cours » (langue du système)
        self.assertEqual(p.cfg["llama_port"], "18080")                       # lancer un second serveur ne touche pas la configuration
        self.assertTrue(p._ai_service_alive("llama") and p._ai_service_alive("llama", 18083) and not p._ai_service_alive("llama", 18099))
        p._stop_ai_service("llama", port=18083)                              # UN serveur
        self.assertTrue(self._etat("llama", {"18080": True, "18083": False}))
        self.assertIsNone(p.processes.get("llama_18080").poll())
        old = p.processes["llama_18080"].pid
        p._ai_restart("llama", "18080")                                      # relance du premier : même port, même modèle
        self.assertTrue(self._etat("llama", {"18080": True, "18083": False}))
        self.assertNotEqual(p.processes["llama_18080"].pid, old)
        self.assertEqual(p._ai_reg().get("llama", 18080).model, "/m/a.gguf")
        p._ai_restart("llama", "18083")                                      # serveur arrêté : ▶
        self.assertTrue(self._etat("llama", {"18080": True, "18083": True}))
        p._stop_ai_service("llama")                                          # TOUS
        self.assertTrue(self._etat("llama", {"18080": False, "18083": False}))
        p._ai_forget("llama", "18083")
        self.assertEqual([i.port for i in p._ai_reg().list("llama")], ["18080"])

    def test_meme_port_change_le_modele_a_chaud(self):
        p = self.p
        p._start_llama_sudo("/opt/x/llama-server", "/m/a.gguf", "18080")
        self.assertTrue(self._etat("llama", {"18080": True}))
        p._start_llama_sudo("/opt/x/llama-server", "/m/c.gguf", "18080")
        self.assertEqual(p.rotations, [("llama", "/m/c.gguf", "18080")])
        self.assertEqual(len(p.processes), 1)                                 # pas de second serveur

    def test_whisper_et_crispasr_aussi(self):
        p = self.p
        p._start_whisper_sudo("/opt/x/whisper-server", "/m/w1.bin", "127.0.0.1", "18081")
        p._start_whisper_sudo("/opt/x/whisper-server", "/m/w2.bin", "127.0.0.1", "18084")
        p._start_crispasr_sudo("/opt/x/crispasr", "/m/t1.gguf", "", "", "kokoro", "", "127.0.0.1", "18082")
        p._start_crispasr_sudo("/opt/x/crispasr", "/m/t2.gguf", "/c.gguf", "", "kokoro", "ff", "127.0.0.1", "18085")
        self.assertTrue(self._etat("whisper", {"18081": True, "18084": True}))
        self.assertTrue(self._etat("crispasr_tts", {"18082": True, "18085": True}))
        p._stop_ai_service("crispasr_tts", port=18085)
        self.assertTrue(self._etat("crispasr_tts", {"18082": True, "18085": False}))
        self.assertTrue(self._etat("whisper", {"18081": True, "18084": True}))   # l'autre type n'est pas touché
        self.assertIn("--codec-model", p._ai_reg().get("crispasr_tts", 18085).argv)

    def test_port_occupe_par_autre_chose_bascule_et_la_config_suit_le_principal(self):
        p = self.p
        s = socket.socket(); s.bind(("0.0.0.0", 18081)); s.listen(1)
        try:
            p._start_whisper_sudo("/opt/x/whisper-server", "/m/w.bin", "0.0.0.0", "18081")
        finally:
            s.close()
        self.assertEqual(p.cfg["whisper_port"], "18082")                      # le principal déplacé : la configuration le suit
        (inst,) = p._ai_reg().list("whisper")
        self.assertEqual(inst.port, "18082")

    def test_serveur_adopte_apparait_et_s_arrete(self):
        p = self.p
        proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", "sudo", "-n", "/opt/x/whisper-server", "-m", "/m/w.bin", "--host", "127.0.0.1", "--port", "18090"])
        try:
            self.assertTrue(self._etat("whisper", {"18090": True}))
            self.assertTrue(p._ai_reg().get("whisper", 18090).adopted)
            p._stop_ai_service("whisper", port=18090)
            proc.wait(timeout=5)
            self.assertTrue(self._etat("whisper", {}))                        # adopté et arrêté : disparaît de la liste
        finally:
            proc.kill(); proc.wait()


if __name__ == "__main__":
    unittest.main()
