"""Le ZIP téléchargé ne contient que la partie utile du projet.

    python3 -m unittest tests.test_serveur_fichiers_bruit        (depuis le dossier PARENT du paquet)"""
import importlib
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")


class Bruit(unittest.TestCase):
    def test_zip_sans_bruit(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Path(tmp).resolve()
            p = h / "site"
            garder = ["app/v.py", ".env", ".gitignore", "dist/a.js", "seul/node_modules/m.js", "web/package.json"]
            jeter = [".git/config", "sous/.git", ".github/ci.yml", "__pycache__/v.pyc", ".idea/a.xml",
                     "web/node_modules/m.js", "app/v.py.bak", "serveur.log", ".DS_Store", "env/pyvenv.cfg"]
            for n in garder + jeter:
                (p / n).parent.mkdir(parents=True, exist_ok=True)
                (p / n).write_text("x")
            sf.exporter_projet(p, h / "exports")
            noms = set(zipfile.ZipFile(sf._zip_en_cache(str(p), h / "exports")).namelist())
            for n in garder:
                self.assertIn("site/" + n, noms)
            for n in jeter:
                self.assertNotIn("site/" + n, noms)
            avant = sf._etat_projet(p)
            (p / ".git" / "index").write_text("commit")
            self.assertEqual(sf._etat_projet(p), avant)
            sf._oublier_zip(str(p), sf._cache_zip[str(p)][1])


if __name__ == "__main__":
    unittest.main()
