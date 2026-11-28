"""Raccourcis clavier par contexte (terminal / navigateur / interface principale) : logique de app/shell.py, hors GTK."""
import ast
import textwrap
import unittest
from pathlib import Path

_SRC = Path(__file__).resolve().parent.parent / "app" / "shell.py"


def _methodes():
    arbre = ast.parse(_SRC.read_text(encoding="utf-8"))
    texte = _SRC.read_text(encoding="utf-8").splitlines()
    ns = {}
    for n in ast.walk(arbre):
        if isinstance(n, ast.FunctionDef) and n.name in ("_contexte_clavier", "_raccourci"):
            code = textwrap.dedent("\n".join(texte[n.lineno - 1:n.end_lineno]))
            exec(code, ns)
    return ns


class _W:
    def __init__(self, parent=None): self.parent = parent
    def get_parent(self): return self.parent


class _Fen:
    def __init__(self, focus): self.focus = focus
    def get_focus(self): return self.focus


class _Pile:
    def __init__(self, nom): self.nom = nom
    def get_visible_child_name(self): return self.nom


class _Shell:
    def __init__(self, focus, pile="ide"):
        ns = _methodes()
        self.terminal_panel, self.embedded_browser = _W(), _W()
        self.win, self._main_stack = _Fen(focus(self) if callable(focus) else focus), _Pile(pile)
        self._contexte_clavier = ns["_contexte_clavier"].__get__(self)
        self._raccourci = ns["_raccourci"].__get__(self)


class TestContexte(unittest.TestCase):
    def test_contextes(self):
        self.assertEqual(_Shell(None)._contexte_clavier(), "ide")
        self.assertEqual(_Shell(None, "browser")._contexte_clavier(), "browser")
        self.assertEqual(_Shell(lambda s: _W(_W(s.terminal_panel)))._contexte_clavier(), "terminal")
        self.assertEqual(_Shell(lambda s: _W(s.embedded_browser))._contexte_clavier(), "browser")

    def test_ctrl_w_selon_le_contexte(self):
        appels = []
        def cb(sh): return sh._raccourci(lambda: appels.append("fichier") or True, lambda: appels.append("onglet") or True)()
        self.assertTrue(cb(_Shell(None)))
        self.assertTrue(cb(_Shell(lambda s: _W(s.embedded_browser), "browser")))
        self.assertFalse(cb(_Shell(lambda s: _W(s.terminal_panel))))      # terminal : la touche reste au terminal
        self.assertEqual(appels, ["fichier", "onglet"])

    def test_navigateur_sans_equivalent_ne_prend_pas_la_touche(self):
        appels = []
        self.assertFalse(_Shell(None, "browser")._raccourci(lambda: appels.append(1))())
        self.assertEqual(appels, [])


if __name__ == "__main__":
    unittest.main()
