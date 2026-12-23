"""Mise à jour depuis la page : l'analyse n'écrit rien, l'application vient ensuite.

    python3 -m unittest tests.test_maj_examen        (depuis le dossier PARENT du paquet)"""
import importlib
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.request
import zipfile
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")
pus = importlib.import_module(PKG.name + ".project_update_server")


class Examen(unittest.TestCase):
    def test_analyse_puis_application(self):
        with tempfile.TemporaryDirectory() as tmp:
            projet = Path(tmp) / "site"
            projet.mkdir()
            (projet / "a.txt").write_text("v1")
            tampon = io.BytesIO()
            with zipfile.ZipFile(tampon, "w") as z:
                z.writestr("site/a.txt", "v2")
                z.writestr("site/b.txt", "neuf")

            def examiner(racine, data):
                plan = {}
                pus._apply_zip_update(racine, data, (), plan)
                return plan

            zips = Path(tmp) / "projets"
            sf.exporter_projet(projet, zips)
            depot = sf.ServeurDepot(tmp, 0, partages={"projets": zips}, examiner=examiner,
                                    appliquer=lambda r, d: {"ecrits": pus._apply_zip_update(r, d)[0]})
            depot.demarrer()
            self.addCleanup(depot.arreter)

            def envoi(suite):
                req = urllib.request.Request(f"http://127.0.0.1:{depot.port}/maj?projet=site{suite}",
                                             data=tampon.getvalue(), headers={"X-Code": depot.code})
                with urllib.request.urlopen(req, timeout=30) as r:
                    return json.load(r)

            plan = envoi("&examen=1")
            self.assertEqual((plan["nouveaux"], plan["modifies"]), (["b.txt"], ["a.txt"]))
            self.assertEqual((projet / "a.txt").read_text(), "v1")
            self.assertFalse((projet / "b.txt").exists())
            envoi("")
            self.assertEqual((projet / "a.txt").read_text(), "v2")


if __name__ == "__main__":
    unittest.main()
