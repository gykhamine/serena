"""Cartographie des modules de la fiche fichier (fiche_fichier._modules), SANS GTK : projet synthétique de 3 dossiers (cycle, lien interne, fichier isolé).
python -m unittest tests.test_fiche_modules"""
import sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from gscode_v34 import fiche_fichier as ff


def _projet(racine: Path):
    for rel, txt in {"a/__init__.py": "", "a/x.py": "from b import y\nfrom . import z\n", "a/z.py": "",
                     "b/__init__.py": "", "b/y.py": "import c.w\n", "c/__init__.py": "", "c/w.py": "import a.x\n",
                     "docs/note.md": "texte seul\n"}.items():
        p = racine / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(txt, encoding="utf-8")


class FicheModules(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        _projet(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def mod(self, rel):
        return ff.fiche(self.tmp.name, rel, refresh=True)["modules"]

    def test_liens_entre_modules_et_cycle(self):
        m = self.mod("a/x.py")
        self.assertEqual(m["self"]["mod"], "a")
        self.assertEqual([i["mod"] for i in m["uses"]], ["b"])
        self.assertEqual([i["mod"] for i in m["used_by"]], ["c"])
        self.assertEqual(m["cycles"], ["b", "c"])           # a -> b -> c -> a
        self.assertEqual([i["mod"] for i in m["file_uses"]], ["b"])
        self.assertEqual(m["file_uses"][0]["files"][0]["rel"], "b/y.py")

    def test_lien_interne_et_cohesion(self):
        s = self.mod("a/z.py")["self"]
        self.assertEqual(s["internal"], 1)                    # a/x.py -> a/z.py reste dans le module
        self.assertEqual(s["external"], 2)                    # a -> b et c -> a
        self.assertEqual(s["cohesion"], 33)

    def test_fichier_sans_lien_et_module_isole(self):
        m = self.mod("docs/note.md")
        self.assertEqual((m["uses"], m["used_by"], m["cycles"], m["needs"], m["impact"]), ([], [], [], [], []))
        self.assertEqual(m["self"]["cohesion"], 0)
        self.assertEqual({x["mod"] for x in m["all"]}, {"a", "b", "c", "docs"})

    def test_niveaux_transitifs(self):
        m = self.mod("b/y.py")
        self.assertEqual(m["needs"][0], ["c"])
        self.assertEqual(m["impact"][0], ["a"])


if __name__ == "__main__":
    unittest.main()
