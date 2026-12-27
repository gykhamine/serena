"""Aller-retour script <-> notebook : docstrings en Markdown puis remises à leur place."""
import ast
import importlib
import sys
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE.parent))
ds = importlib.import_module(RACINE.name + ".docstrings_cellules")
nbc = importlib.import_module(RACINE.name + ".notebook_core")

SOURCE = '''#!/usr/bin/env python3
"""Module."""

import os


class A:
    """Classe A."""

    @property
    def x(self):
        """Lecture."""
        return 1

    @x.setter
    def x(self, v):
        """Écriture."""

    def y(self):
        def z():
            \'\'\'Imbriquée.

              retrait gardé
            \'\'\'
        return z


"""Note au milieu."""

sql = """pas une docstring"""
'''


def cellules(code):
    return [(g, t, ({} if g == "code" else {ds.CLE: e})) for g, t, e in ds.extraire(code)]


class Test(unittest.TestCase):
    def test_aller_retour(self):
        c = cellules(SOURCE)
        self.assertEqual([t for g, t, _ in c if g == "markdown"],
                         ["Module.", "Classe A.", "Lecture.", "Écriture.", "Imbriquée.\n\nretrait gardé", "Note au milieu."])
        for g, t, _ in c:
            if g == "code":
                ast.parse(t)
                self.assertNotIn('"""Classe A."""', t)
        sortie = ds.script([(g, t, m) for g, t, m in c])
        self.assertEqual(ast.dump(ast.parse(sortie)), ast.dump(ast.parse(SOURCE)))

    def test_modifie_et_orphelin(self):
        nb = nbc.new_notebook()
        nb["cells"] = [nbc.new_cell("code", 'def f():\n    """Ancien."""\n    return 1')]
        ds.decouper_notebook(nb)
        nb["cells"][0]["source"] = "Nouveau\nsur deux lignes"
        nb["cells"].append(nbc.new_cell("markdown", "Sans origine"))
        arbre = ast.parse(nbc.export_script(nb, True))
        self.assertEqual(ast.get_docstring(arbre.body[0]), "Nouveau\nsur deux lignes")
        self.assertEqual(arbre.body[1].value.value.strip(), "Sans origine")
        nb["cells"][1]["source"] = "def g():\n    return 2"      # la fonction d'origine a disparu
        arbre = ast.parse(nbc.export_script(nb, True))
        self.assertIsNone(ast.get_docstring(arbre.body[1]))
        self.assertIn("Nouveau", ast.get_docstring(arbre))


if __name__ == "__main__":
    unittest.main()
