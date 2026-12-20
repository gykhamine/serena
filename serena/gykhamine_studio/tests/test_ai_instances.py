"""Serveurs de modèles en parallèle (ai_instances.py) : analyse des lignes de commande, registre, commandes, arrêt ciblé par port.

    python3 -m unittest tests.test_ai_instances        (depuis le dossier PARENT du paquet)

Sans GTK ni vrais binaires : de faux « serveurs » (un process dont la ligne de commande contient llama-server … --port N)."""
import importlib
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
ai = importlib.import_module(PKG.name + ".ai_instances")


def _faux(binaire, *args):
    """Process dont la ligne de commande ressemble à celle d'un serveur : sudo -n <binaire> … --port N."""
    return subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", "sudo", "-n", f"/opt/x/{binaire}", *args],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class Analyse(unittest.TestCase):
    def test_ligne_llama_classique(self):
        i = ai.parse_cmdline("llama", "123 sudo -n /opt/llama/llama-server -m /m/a.gguf --host :: --port 8080")
        self.assertEqual((i["port"], i["host"], i["model"]), ("8080", "::", "/m/a.gguf"))
        self.assertEqual(i["argv"][:2], ["sudo", "/opt/llama/llama-server"])

    def test_enveloppe_pkexec_et_routeur(self):
        i = ai.parse_cmdline("llama", "9 pkexec --keep-cwd env DISPLAY=:0 /opt/llama-server --models-dir /m --models-max 1 --host 0.0.0.0 --port 8083")
        self.assertEqual((i["port"], i["models_dir"], i["model"]), ("8083", "/m", ""))
        self.assertEqual(i["argv"][1], "/opt/llama-server")

    def test_pas_un_serveur(self):
        self.assertIsNone(ai.parse_cmdline("llama", "5 vim llama-notes.txt"))
        self.assertIsNone(ai.parse_cmdline("whisper", "5 /x/whisper-server -m a.bin"))          # pas de --port
        self.assertIsNone(ai.parse_cmdline("whisper", "5 /x/whisper-server --port abc"))

    def test_modele_nomme_comme_le_service_n_egare_pas(self):
        i = ai.parse_cmdline("crispasr_tts", "7 sudo -n /opt/crispasr --server -m /m/crispasr-kokoro.gguf --port 8082")
        self.assertEqual(i["argv"][1], "/opt/crispasr")


class Registre(unittest.TestCase):
    def test_adoption_vivant_arrete_et_oubli(self):
        r = ai.Registry()
        info = ai.parse_cmdline("llama", "1 sudo -n /opt/llama-server -m /m/a.gguf --host 127.0.0.1 --port 8080")
        r.sync("llama", {"8080": info}, set())
        (inst,) = r.list("llama")
        self.assertTrue(inst.adopted and inst.alive)
        self.assertEqual(inst.model, "/m/a.gguf")
        r.sync("llama", {}, set())                                  # adopté et disparu : oublié
        self.assertEqual(r.list("llama"), [])
        r.put(ai.Instance("whisper", "8081", params={"model_path": "/m/w.bin"}))
        r.sync("whisper", {}, set())                                # lancé ici et arrêté : reste (relançable)
        (w,) = r.list("whisper")
        self.assertFalse(w.alive)
        r.sync("whisper", {}, {"8081"})                             # process suivi vivant sans pgrep
        self.assertTrue(r.get("whisper", 8081).alive)
        self.assertEqual(r.alive_count("whisper"), 1)

    def test_tri_par_port_numerique(self):
        r = ai.Registry()
        for p in ("9000", "8080", "8083"):
            r.put(ai.Instance("llama", p))
        self.assertEqual([i.port for i in r.list("llama")], ["8080", "8083", "9000"])


class Commandes(unittest.TestCase):
    def test_commandes(self):
        p = {"server_path": "/b/s", "model_path": "/m/a.gguf", "host": "127.0.0.1", "port": 8083}
        self.assertEqual(ai.build_cmd("llama", p)[:5], ["sudo", "/b/s", "-m", "/m/a.gguf", "--host"])
        self.assertEqual(ai.build_cmd("llama", p)[-2:], ["--port", "8083"])
        r = ai.build_cmd("llama", {**p, "cfg": {"llama_models_max": 2}}, routeur=True)
        self.assertEqual(r[2:6], ["--models-dir", "/m", "--models-max", "2"])
        c = ai.build_cmd("crispasr_tts", {**p, "backend": "kokoro", "codec_path": "/c", "voice": "ff_siwis"})
        self.assertIn("--server", c); self.assertIn("--codec-model", c); self.assertEqual(c[c.index("--voice") + 1], "ff_siwis")
        self.assertNotIn("--voice-dir", c)

    def test_avec_modele(self):
        i = ai.Instance("whisper", "8081", params={"model_path": "/m/a.bin"}, argv=["sudo", "/b/w", "-m", "/m/a.bin", "--port", "8081"])
        ai.with_model(i, "/m/b.bin")
        self.assertEqual((i.model, i.params["model_path"], i.argv[3]), ("/m/b.bin", "/m/b.bin", "/m/b.bin"))


class ProcessReels(unittest.TestCase):
    def setUp(self):
        self.procs = []

    def tearDown(self):
        for p in self.procs:
            p.kill(); p.wait()

    def _lancer(self, binaire, port):
        p = _faux(binaire, "-m", "/m/x.gguf", "--port", str(port))
        self.procs.append(p)
        return p

    def _attendre(self, nom, ports, delai=5):
        fin = time.time() + delai
        while time.time() < fin:
            if set(ai.discover(nom)) == set(ports):
                return True
            time.sleep(0.1)
        return set(ai.discover(nom)) == set(ports)

    def test_decouverte_de_deux_serveurs_en_parallele(self):
        self._lancer("llama-server", 18080); self._lancer("llama-server", 18083)
        self.assertTrue(self._attendre("llama", {"18080", "18083"}))
        self.assertEqual(ai.discover("whisper"), {})

    def test_arret_cible_par_port_et_pas_le_port_voisin(self):
        a = self._lancer("llama-server", 18080); b = self._lancer("llama-server", 180800)   # 18080 est un préfixe de 180800
        self.assertTrue(self._attendre("llama", {"18080", "180800"}))
        motif = "[" + ai.port_pattern("llama", 18080)[0] + "]" + ai.port_pattern("llama", 18080)[1:]
        subprocess.run(["pkill", "-15", "-f", motif], timeout=10)
        a.wait(timeout=5)
        self.assertIsNotNone(a.poll()); self.assertIsNone(b.poll())
        self.assertTrue(self._attendre("llama", {"180800"}))


if __name__ == "__main__":
    unittest.main()
