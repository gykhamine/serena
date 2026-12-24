import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
canal = __import__(Path(__file__).resolve().parents[1].name + ".canal", fromlist=["x"])


class Bac(unittest.TestCase):
    def test_dossiers_et_deplacements(self):
        k = canal.Canal(Path(tempfile.mkdtemp()) / "canal")
        k.creer_dossier("web/django")
        with self.assertRaises(ValueError):
            k.ranger("a.py", b"1")      # jamais à la racine
        k.ranger("web/a.py", b"1")
        k.deplacer("web/a.py", "web/django/b.py")
        self.assertEqual(k.competences(), ["web/django/b.py"])
        k.deplacer("web/django", "django")
        self.assertEqual(k.dossiers_bac(), ["django", "web"])
        (k.bac / "b.py").write_bytes(b"2")      # ancien fichier resté à la racine
        for source, cible in (("b.py", "django/b.py"), ("django", "django/x"), ("django/b.py", "b2.py"), ("b.py", "../b.py"), ("b.py", "b.txt")):
            with self.assertRaises(ValueError):
                k.deplacer(source, cible)
        with self.assertRaises(ValueError):
            k.retirer("django")          # non vide
        k.retirer("web")
        self.assertEqual(k.competences(), ["b.py", "django/b.py"])

    def test_une_seule_boite_chargee(self):
        k = canal.Canal(Path(tempfile.mkdtemp()) / "canal")
        (k.bac).mkdir(parents=True)
        (k.bac / "libre.py").write_bytes(b"1")
        for nom in ("web/a.py", "web/sous/b.py", "data/c.py"):
            k.ranger(nom, b"1")
        self.assertEqual((k.boites(), k.chargees()), (["data", "web"], ["libre.py"]))
        k.choisir_boite("web")
        self.assertEqual(k.chargees(), ["web/a.py", "web/sous/b.py"])
        self.assertEqual(k.comptes(), {"data": 1, "web": 2})
        with self.assertRaises(ValueError):
            k.choisir_boite("web/sous")
        k.deplacer("web", "autre")
        self.assertEqual((k.boite(), k.chargees()), ("", ["libre.py"]))


if __name__ == "__main__":
    unittest.main()
