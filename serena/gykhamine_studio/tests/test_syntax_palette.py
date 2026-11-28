"""Tests hors GTK de syntax_palette : chaque élément (module, point, méthode, attribut, variable, donnée...) a son genre."""
import importlib.util, re, unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("syntax_palette", RACINE / "widgets" / "nocode" / "syntax_palette.py")
sp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sp)


def genres(code, lang):
    return [(g, t) for g, t in sp.tokenize(code, lang) if g != "plain"]


class TestPalette(unittest.TestCase):
    def test_module_point_methode_variable_python(self):
        g = genres("os.path.join(self.root, x)", "python")
        self.assertEqual([k for k, _ in g[:5]], ["module", "dot", "module", "dot", "method"])
        self.assertIn(("attribute", "root"), g)
        self.assertIn(("variable", "x"), g)

    def test_donnees_et_types(self):
        g = dict((t, k) for k, t in genres("def f(a: int = 3) -> None: return MAX", "python"))
        self.assertEqual((g["f"], g["int"], g["3"], g["None"], g["MAX"]), ("function", "type", "number", "constant", "constant"))

    def test_import_python(self):
        g = genres("from gi.repository import Gtk as G", "python")
        self.assertEqual([k for k, _ in g], ["keyword", "module", "dot", "module", "keyword", "attribute", "keyword", "variable"])

    def test_js_et_c(self):
        self.assertEqual(genres("Math.max(b.c)", "js")[0][0], "module")
        self.assertIn(("dot", "->"), genres("p->x", "c"))
        self.assertIn(("dot", "::"), genres("std::cout", "c"))
        self.assertNotIn("dot", [k for k, _ in genres("def f() -> int: pass", "python")])

    def test_couverture_exacte_et_balisage(self):
        for code, lang in (("a = 'x < y' & z # c", "python"), ("`a${b}` // c\n/* d */", "js"), ("#include <a.h>\nint x;", "c")):
            self.assertEqual("".join(t for _, t in sp.tokenize(code, lang)), code)
        self.assertIn("&lt;", sp.markup("a < b", "python"))
        self.assertNotIn("< b", sp.markup("a < b", "python"))

    def test_langage_sans_analyseur(self):
        self.assertIsNone(sp.tokenize("a { b: c }", "css"))
        self.assertIsNone(sp.markup("<p>x</p>", "html"))

    def test_schema_et_css_alignes_sur_la_palette(self):
        xml = (RACINE / "legal" / "gtksource_schemes" / "gy-dark.xml").read_text(encoding="utf-8")
        for genre in ("keyword", "function", "string", "type", "comment"):
            self.assertIn(sp.PALETTE[genre], xml)
        css = sp.css()
        for genre in sp.PALETTE:
            self.assertIn(f".gy-el-{genre}", css)
        self.assertEqual(len({sp.PALETTE[k] for k in ("module", "dot", "method", "attribute", "variable", "constant")}), 6)


if __name__ == "__main__":
    unittest.main()
