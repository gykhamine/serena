"""Arbre de la fiche fichier (fiche_fichier._adjacence, clé "tree"), SANS GTK : chaîne a -> b -> c, cycle c -> a, fichier isolé.
python -m unittest tests.test_fiche_arbre"""
import sys, tempfile, unittest
from importlib import import_module
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
ff = import_module(f"{ROOT.name}.fiche_fichier")


class FicheArbre(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        for rel, txt in {"a.py": "import b\n", "b.py": "import c\n", "c.py": "import a\n", "iso.py": "x = 1\n"}.items():
            (Path(self.tmp.name) / rel).write_text(txt, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_arbre_des_utilisations_et_cycle(self):
        d = ff.fiche(self.tmp.name, "a.py", refresh=True)
        self.assertEqual(d["tree"]["needs"], {"a.py": ["b.py"], "b.py": ["c.py"], "c.py": ["a.py"]})   # le cycle reste dans le graphe
        self.assertEqual(d["tree"]["impact"], {"a.py": ["c.py"], "c.py": ["b.py"], "b.py": ["a.py"]})
        self.assertEqual(d["needs"], [["b.py"], ["c.py"]])   # les niveaux existants sont inchangés

    def test_fichier_isole(self):
        d = ff.fiche(self.tmp.name, "iso.py", refresh=True)
        self.assertEqual(d["tree"], {"needs": {"iso.py": []}, "impact": {"iso.py": []}})


if __name__ == "__main__":
    unittest.main()
