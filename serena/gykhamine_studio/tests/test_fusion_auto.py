"""Fusion automatique en cas de conflit, et couleurs des types sur la page du serveur de fichiers.

    python3 -m unittest tests.test_fusion_auto"""
import importlib
import re
import tempfile
import unittest
from pathlib import Path

from tests.test_push_auto import PKG, git, gs

sf = importlib.import_module(PKG.name + ".serveur_fichiers")
types = importlib.import_module(PKG.name + ".types_projets")


class FusionAuto(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        h = Path(tmp.name)
        git(h, "init", "-q", "--bare", "-b", "main", "distant.git")
        git(h, "clone", "-q", "distant.git", "ici")
        self.ici, self.autre = h / "ici", h / "autre"
        git(self.ici, "checkout", "-q", "-b", "main")
        self.commit(self.ici, {"a.txt": "1\n2\n3\n4\n5\n6\n7\n", "b.txt": "b\n", "m.py": "x = 1\n"})
        git(self.ici, "push", "-q", "-u", "origin", "main")
        git(h, "clone", "-q", "distant.git", "autre")

    def commit(self, depot, fichiers):
        for nom, texte in fichiers.items():
            if texte is None:
                (depot / nom).unlink()
            else:
                (depot / nom).write_text(texte)
        git(depot, "add", "-A")
        git(depot, "commit", "-q", "-m", "c")

    def test_conflit_resolu_puis_pousse(self):
        self.commit(self.autre, {"a.txt": "distant\n2\n3\n4\n5\n6\nfin distante\n", "b.txt": "modifié\n"})
        git(self.autre, "push", "-q")
        self.commit(self.ici, {"a.txt": "ici\n2\n3\n4\n5\n6\n7\n", "b.txt": None})     # conflit de texte et suppression/modification
        code, sortie = gs.pousser_auto(self.ici)
        self.assertEqual(code, 0, sortie)
        self.assertEqual((self.ici / "a.txt").read_text(), "ici\n2\n3\n4\n5\n6\nfin distante\n")
        self.assertFalse((self.ici / "b.txt").exists())
        self.assertEqual(git(self.ici, "status", "--porcelain"), "")
        self.assertEqual(git(self.ici, "rev-parse", "HEAD"), git(self.ici, "rev-parse", "origin/main"))

    def test_melange_python_invalide(self):
        self.commit(self.ici, {"m.py": "def f():\n    a = 1\n\n\n\n\n\n\n    return a\n"})
        git(self.ici, "push", "-q")
        git(self.autre, "pull", "-q")
        self.commit(self.autre, {"m.py": "def f():\n    a = 2\n\n\n\n\n\n\n  return a\n", "b.txt": "autre\n"})
        git(self.autre, "push", "-q")
        ici = "def f():\n    a = 3\n\n\n\n\n\n\n    return a\n"
        self.commit(self.ici, {"m.py": ici})
        code, sortie = gs.fetch_merge(self.ici)
        self.assertEqual(code, 0, sortie)
        self.assertEqual((self.ici / "m.py").read_text(), ici)
        self.assertEqual((self.ici / "b.txt").read_text(), "autre\n")


class Couleurs(unittest.TestCase):
    def test_type_et_page(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "manage.py").touch()
            self.assertEqual(types.type_carte(p), "django")
            (p / "deploy").mkdir()
            (p / "deploy" / "hub.json").write_text('{"type": "api"}')
            self.assertEqual(types.type_carte(p), "api")
        css = sf._css_types()
        styles = (PKG / "styles.py").read_text()
        for t, c in types.COULEURS.items():
            self.assertIn(f".t-{t}{{", css)
            self.assertRegex(styles, rf"\.hub-type-{t} [^\n]*{re.escape(c)}")


if __name__ == "__main__":
    unittest.main()
