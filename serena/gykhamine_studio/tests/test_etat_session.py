import importlib
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE.parent))
e = importlib.import_module(RACINE.name + ".etat_session")


class EtatSession(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)
        self.f = self.d / "etat.json"

    def test_dernier_fichier_par_projet(self):
        for nom in ("a", "b"):
            (self.d / nom).mkdir()
            (self.d / nom / "m.py").write_text("x")
            e.noter_projet(self.d / nom, fichier=self.f)
            e.noter_fichier(self.d / nom / "m.py", fichier=self.f)
        etat = e.lire(self.f)
        self.assertEqual(e.fichier_du_projet(etat, self.d / "a"), self.d / "a" / "m.py")
        self.assertEqual(etat["projet"]["cle"], str(self.d / "b"))
        (self.d / "a" / "m.py").unlink()
        self.assertIsNone(e.fichier_du_projet(etat, self.d / "a"))

    def test_travail_plus_recent_que_le_projet(self):
        e.noter_projet(self.d, fichier=self.f)
        e.noter_travail("maj", self.d, fichier=self.f)
        self.assertEqual(e.travail_recent(e.lire(self.f))["genre"], "maj")
        e.noter_projet(self.d, fichier=self.f)
        self.assertIsNone(e.travail_recent(e.lire(self.f)))

    def test_fichier_abime(self):
        self.f.write_text("{pas du json")
        self.assertEqual(e.lire(self.f)["projet"], {})


if __name__ == "__main__":
    unittest.main()
