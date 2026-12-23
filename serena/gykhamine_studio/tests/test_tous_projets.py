"""Tous les projets du dossier des projets sont exposés sans export manuel.

    python3 -m unittest tests.test_tous_projets        (depuis le dossier PARENT du paquet)"""
import importlib
import json
import os
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")


class TousProjets(unittest.TestCase):
    def test_presents_et_ajoutes_ensuite(self):
        with tempfile.TemporaryDirectory() as tmp:
            projets = Path(tmp) / "projects"
            for nom in ("un", "deux", ".cache"):
                (projets / nom).mkdir(parents=True)
                (projets / nom / "a.txt").write_text("x")
            depot = sf.ServeurDepot(tmp, 0, projets=projets, partages={"projets": Path(tmp) / "zips"}, tous_projets=True)
            depot.demarrer()
            self.addCleanup(depot.arreter)

            def noms():
                req = urllib.request.Request(f"http://127.0.0.1:{depot.port}/liste", data=b"",
                                             headers={"X-Code": depot.code})
                with urllib.request.urlopen(req, timeout=30) as r:
                    return sorted(f["nom"] for f in json.load(r)["projets"])

            self.assertEqual(noms(), ["deux.zip", "un.zip"])
            (projets / "trois").mkdir()
            (projets / "trois" / "a.txt").write_text("y")
            self.assertEqual(noms(), ["deux.zip", "trois.zip", "un.zip"])
            self.assertEqual(sorted(depot.cibles()), ["deux", "trois", "un"])


if __name__ == "__main__":
    unittest.main()
