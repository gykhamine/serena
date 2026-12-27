"""Boutons « fichier entier » du gestionnaire de blocs (actions_fichier.py) : famille no-code, Python -> notebook (un bloc = une cellule).

    python3 -m unittest tests.test_actions_fichier        (depuis le dossier PARENT du paquet)

Sans GTK : vrai parseur de blocs (parser.parse_blocks), vrai .ipynb relu par notebook_core. Ce qui n'est PAS couvert : les boutons, la fenêtre no-code
et la fenêtre Notebook (GTK)."""
import importlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

try:   # parser.py importe GTK pour la coloration seulement : sans GTK (ici), un faux module suffit, le découpage en blocs est du texte pur
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("GtkSource", "5")
except (ImportError, ValueError):
    from unittest import mock
    for m in ("gi", "gi.repository"):
        sys.modules[m] = mock.MagicMock()

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
af = importlib.import_module(PKG.name + ".actions_fichier")
nbc = importlib.import_module(PKG.name + ".notebook_core")
parser = importlib.import_module(PKG.name + ".parser")

SOURCE = '''import os
import sys

X = 3


def a(n):
    """Double."""
    return n * 2


class B:
    def m(self):
        return a(X)


if __name__ == "__main__":
    print(B().m())
'''


class Famille(unittest.TestCase):
    def test_familles(self):
        for ext, fam in (("py", "code"), (".js", "code"), ("sh", "code"), ("hpp", "code"), ("html", "modele"), ("css", "modele"),
                         ("md", "md"), ("txt", None), ("json", None), ("", None)):
            self.assertEqual(af.famille_nocode(ext), fam, ext)

    def test_chemin_et_extension(self):
        self.assertEqual(af.famille_nocode(Path("/p/app.PY")), "code")
        self.assertTrue(af.est_python("py") and af.est_python(Path("x/y.pyw")))
        self.assertFalse(af.est_python("js") or af.est_python(Path("x/y.pyi")) or af.est_python(None))


class Notebook(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.py = self.dir / "outil.py"
        self.py.write_text(SOURCE, encoding="utf-8")
        self.blocs = parser.parse_blocks(SOURCE, str(self.py))

    def tearDown(self):
        self._tmp.cleanup()

    def test_un_bloc_une_cellule_sans_rien_perdre(self):
        cells = af.cellules(self.blocs)
        self.assertEqual(len(cells), len([b for b in self.blocs if (b.get("code") or "").strip()]))
        self.assertGreaterEqual(len(cells), 3)
        self.assertEqual("".join("".join(cells).split()), "".join(SOURCE.split()))   # tout le code, dans l'ordre, rien d'ajouté
        self.assertTrue(any(c.startswith("def a(") for c in cells))
        self.assertTrue(any(c.startswith("class B:") and "return a(X)" in c for c in cells))   # la classe reste UNE cellule, méthodes comprises

    def test_ipynb_valide_relu_par_le_notebook_natif(self):
        cible, n = af.ecrire_notebook(self.blocs, self.py)
        self.assertEqual(cible, self.dir / "outil.ipynb")
        brut = json.loads(cible.read_text(encoding="utf-8"))
        self.assertEqual((brut["nbformat"], len(brut["cells"])), (4, n))
        nb = nbc.load_notebook(cible)
        codes = [c for c in nb["cells"] if c["cell_type"] == "code"]
        self.assertTrue(all(c["outputs"] == [] for c in codes))
        # les seules autres cellules sont les Markdown tirés des docstrings
        self.assertTrue(all("serena_docstring" in c["metadata"] for c in nb["cells"] if c not in codes))
        self.assertTrue(codes[0]["source"].startswith("import os"))   # le parseur groupe les imports en un seul bloc : une seule cellule
        self.assertEqual(self.py.read_text(encoding="utf-8"), SOURCE)   # le .py n'est pas touché

    def test_jamais_d_ecrasement(self):
        (self.dir / "outil.ipynb").write_text("existant", encoding="utf-8")
        c1, _ = af.ecrire_notebook(self.blocs, self.py)
        c2, _ = af.ecrire_notebook(self.blocs, self.py)
        self.assertEqual((c1.name, c2.name), ("outil-2.ipynb", "outil-3.ipynb"))
        self.assertEqual((self.dir / "outil.ipynb").read_text(encoding="utf-8"), "existant")

    def test_fichier_vide_refuse(self):
        with self.assertRaises(ValueError):
            af.ecrire_notebook(parser.parse_blocks("\n\n", str(self.py)), self.py)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["outil.py"])


if __name__ == "__main__":
    unittest.main()
