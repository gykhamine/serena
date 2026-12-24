"""Copier des skills d'un projet vers le conteneur, avec leurs dépendances.

    python3 -m unittest tests.test_prendre        (depuis le dossier du paquet)"""
import importlib, sys, tempfile, time, unittest
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
canal = importlib.import_module(PKG.name + ".canal")


class Prendre(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        p = self.p = self.base / "outils"
        for d in ("skill/web", "web", "lib", "data"):
            (p / d).mkdir(parents=True)
        (p / "web" / "go.py").write_text("from lib.aide import X\nimport voisin\nprint(X, voisin.Y)\n")
        (p / "web" / "voisin.py").write_text("Y = 2\n")
        (p / "lib" / "__init__.py").write_text("")
        (p / "lib" / "aide.py").write_text("from .fond import X\n")
        (p / "lib" / "fond.py").write_text("X = 1\n")
        (p / "data" / "a.json").write_text("{}")
        (p / "data" / "b.py").write_text("")
        (p / "skill" / "web" / "go.txt").write_text("info")
        self.k = canal.Canal(self.base / "canal")

    def test_dependances_et_execution(self):
        r = self.k.prendre(self.p, ["web/go.py", "data"], "a/outil")
        self.assertEqual(r["skills"], ["a/outil/web/go.py"])
        self.assertEqual(self.k.competences(), ["a/outil/web/go.py"])      # l'accompagnement n'est pas présenté
        self.assertEqual(self.k.fiche("a/outil/web/go.py")["info"], "info")
        self.assertTrue((self.k.bac / "a/outil/data/a.json").is_file())
        cible = self.base / "site"
        cible.mkdir()
        self.k.lancer("site", cible, self.k.competence("a/outil/web/go.py"))
        for _ in range(100):
            e = self.k.liste()[0]
            if e["etat"] != "cours":
                break
            time.sleep(.1)
        self.assertEqual(e["etat"], "reussi", e["journal"])
        self.assertIn("1 2", e["journal"])
        with self.assertRaises(ValueError):
            self.k.retirer("a/outil")                    # il reste un skill
        self.k.retirer("a/outil/web/go.py")
        self.k.retirer("a/outil")
        self.assertFalse((self.k.bac / "a/outil").exists())

    def test_plusieurs_et_dossier_de_skills(self):
        r = self.k.prendre(self.p, ["web/voisin.py", "data"], "x", deps=False, garder=False, skills_dossiers=["data"])
        self.assertEqual(r["skills"], ["x/data/b.py", "x/voisin.py"])

    def test_remplacement_et_refus(self):
        with self.assertRaises(ValueError):
            self.k.prendre(self.p, ["web/voisin.py"], "", "v", garder=False)      # jamais à la racine
        self.assertEqual(self.k.prendre(self.p, ["web/voisin.py"], "d", "v")["skills"], ["d/v.py"])
        self.k.prendre(self.p, ["web/voisin.py"], "d", "v")      # identique : rien à confirmer
        (self.p / "web" / "voisin.py").write_text("Y = 3\n")
        with self.assertRaises(FileExistsError):
            self.k.prendre(self.p, ["web/voisin.py"], "d", "v")
        self.assertEqual((self.k.bac / "d/v.py").read_text(), "Y = 2\n")
        self.k.prendre(self.p, ["web/voisin.py"], "d", "v", remplacer=True)
        for chemins, dossier in ((["../x"], ""), (["web"], ".."), (["web"], "@outils"), ([], ""), (["absent.py"], "")):
            with self.assertRaises(ValueError):
                self.k.prendre(self.p, chemins, dossier)


if __name__ == "__main__":
    unittest.main()
