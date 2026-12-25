"""Du code reçu en .txt prend son extension finale, octet pour octet."""
import importlib, sys, tempfile, unittest, urllib.request
from pathlib import Path
from urllib.parse import urlencode

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")
canal = importlib.import_module(PKG.name + ".canal")
CODE = b"def f():\r\n\tif True:\n        pass   \n"


class ExtensionFinale(unittest.TestCase):
    def test_envois(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        h = Path(tmp.name).resolve()
        for d in ("recu", "site"):
            (h / d).mkdir()
        sf.exporter_projet(h / "site", h / "projets")
        k = canal.Canal(h / "canal")
        depot = sf.ServeurDepot(h / "recu", 0, partages={"projets": h / "projets"}, canal=k)
        depot.demarrer()
        self.addCleanup(depot.arreter)

        def appel(route, **q):
            r = urllib.request.Request(f"http://127.0.0.1:{depot.port}/{route}?{urlencode(q)}", data=CODE, headers={"X-Code": depot.code})
            urllib.request.urlopen(r, timeout=10).close()

        appel("envoi", nom="main.py.txt", ext="py")
        appel("ecrire", projet="site", chemin="page.txt", mode="importer", ext="html")
        appel("competences", action="ajouter", nom="boite/outil.txt", ext="py")
        for f in (h / "recu" / "main.py", h / "site" / "page.html", k.bac / "boite" / "outil.py"):
            self.assertEqual(f.read_bytes(), CODE, f)
        self.assertEqual([sf.avec_extension(*x) for x in (("Dockerfile.txt", "-"), ("a.txt", ""), ("a.png", "py"))],
                         ["Dockerfile", "a.txt", "a.png"])
        with self.assertRaises(ValueError):
            sf.avec_extension("a.txt", "../x")


if __name__ == "__main__":
    unittest.main()
