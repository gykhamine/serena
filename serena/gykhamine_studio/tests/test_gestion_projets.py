"""Changer et supprimer un projet depuis la page : garde-fous."""
import importlib, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sf = importlib.import_module(Path(__file__).resolve().parents[1].name + ".serveur_fichiers")


class Garde(unittest.TestCase):
    def test_suppression(self):
        home = Path(tempfile.gettempdir()).resolve() / "personne"
        travail = home / "serena"
        permis = lambda c: sf.suppression_permise(c, home, [travail, travail / "projects"])
        for c in (travail / "projects" / "site", home / "mon_projet", home / "Documents" / "site"):
            self.assertTrue(permis(c), c)
        for c in ("/", "/etc", home, home.parent, travail, travail / "projects", home / "Documents", home / ".ssh"):
            self.assertFalse(permis(c), c)


if __name__ == "__main__":
    unittest.main()
