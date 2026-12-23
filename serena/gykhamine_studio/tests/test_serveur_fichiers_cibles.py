"""Cible de la mise à jour : uniquement les projets exposés.

    python3 -m unittest tests.test_serveur_fichiers_cibles        (depuis le dossier PARENT du paquet)"""
import importlib
import os
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")


class Cibles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        h = Path(tmp.name).resolve()
        self.a, self.b, self.cache = h / "x" / "site", h / "y" / "site", h / "prive"
        for d in (self.a, self.b, self.cache):
            d.mkdir(parents=True)
            (d / "f.txt").write_text("1")
        self.zips = h / "projets"
        sf.exporter_projet(self.a, self.zips)
        sf.exporter_projet(self.b, self.zips)
        self.recus = []
        self.depot = sf.ServeurDepot(h, 0, partages={"projets": self.zips},
                                     appliquer=lambda r, d: self.recus.append(r) or {})
        self.depot.demarrer()
        self.addCleanup(self.depot.arreter)

    def envoyer(self, nom):
        req = urllib.request.Request(f"http://127.0.0.1:{self.depot.port}/maj?projet={quote(nom)}",
                                     data=b"zip", headers={"X-Code": self.depot.code})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    def test_cible_choisie(self):
        self.assertEqual(self.depot.cibles(), {"site": self.a, "site (2)": self.b})
        self.assertIn('<option value="site (2)" data-t="projet">', self.depot.page())
        self.assertEqual(self.envoyer("site (2)"), 200)
        self.assertEqual(self.recus, [self.b])

    def test_non_expose_ou_retire(self):
        self.assertEqual(self.envoyer("prive"), 409)
        (self.zips / "site.zip").unlink()
        self.assertEqual(self.envoyer("site"), 409)
        self.assertEqual(self.recus, [])


if __name__ == "__main__":
    unittest.main()
