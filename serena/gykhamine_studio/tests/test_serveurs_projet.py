"""Serveurs d'un projet : détection par dossier, processus de tête seul, arrêt.

    python3 -m unittest tests.test_serveurs_projet        (depuis le dossier PARENT du paquet)"""
import importlib
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sp = importlib.import_module(PKG.name + ".serveurs_projet")


class Serveurs(unittest.TestCase):
    def test_detecte_et_arrete_seulement_ce_projet(self):
        lancements = []
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            try:
                for d in (a, b):
                    (Path(d) / "manage.py").write_text("import os, time\nif os.fork() == 0: time.sleep(60)\ntime.sleep(60)\n")
                    lancements.append(subprocess.Popen([sys.executable, "manage.py", "runserver", "8000"], cwd=d))
                time.sleep(1)
                trouves = sp.detecter(a)
                self.assertEqual([(s["pid"], s["genre"]) for s in trouves], [(lancements[0].pid, "runserver")])
                sp.arreter(trouves[0]["pid"])
                self.assertEqual(sp.detecter(a), [])
                self.assertEqual(len(sp.detecter(b)), 1)
            finally:
                for d in (a, b):
                    for s in sp.detecter(d):
                        sp.arreter(s["pid"])
                for p in lancements:
                    p.wait()


if __name__ == "__main__":
    unittest.main()
