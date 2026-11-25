"""Tests hors GTK du thème clair (styles_unifie.vers_clair) : le sombre reste la référence, le blanc en est dérivé."""
import importlib.util, unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
su = importlib.import_module(RACINE.name + ".styles_unifie")   # via le paquet : le module importe `.erreurs` (chargement par chemin seul impossible)


def _lum(h):
    f = lambda c: c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return .2126 * f(r) + .7152 * f(g) + .0722 * f(b)


class TestThemeClair(unittest.TestCase):
    def test_fond_blanc_et_texte_lisible(self):
        self.assertEqual(su.vers_clair("a{background-color:#1a1c1f;}"), "a{background-color:#ffffff;}")
        texte = su._clair("#5b9dd9")   # texte bleu par défaut : >= 4,5:1 sur blanc
        self.assertGreaterEqual(1.05 / (_lum(texte) + .05), 4.5)

    def test_alpha_conserve_et_selection_inversee(self):
        self.assertTrue(su.vers_clair("a{background-color:#2f6fed33;}").endswith("33;}"))
        self.assertIn("#1a1c1f;\n color: #a8d4ff", su.vers_clair("a{background-color: #ffffff;\n color: #5b9dd9;}"))

    def test_sombre_inchange(self):
        css = su.css_unifie(False)
        self.assertIn("#ffffff", css)
        self.assertNotEqual(css, su.css_unifie(True))
        self.assertEqual(su.css_unifie(True).count("{"), css.count("{"))


if __name__ == "__main__":
    unittest.main()
