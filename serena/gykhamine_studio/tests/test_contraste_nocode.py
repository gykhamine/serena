"""Lisibilité des couleurs du no-code : tout texte à 7:1 au moins sur son fond, dans les deux thèmes.

    python3 -m unittest tests.test_contraste_nocode        (depuis le dossier PARENT du paquet)"""
import importlib.util
import os
import re
import unittest
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
spec = importlib.util.spec_from_file_location("palette", PKG / "widgets" / "nocode" / "syntax_palette.py")   # sans GTK
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class Contraste(unittest.TestCase):
    def test_toutes_les_couleurs(self):
        for clair in (True, False):
            for genre, c in p.PALETTE.items():
                self.assertGreaterEqual(p.contraste(p.lisible(c, clair), p.FOND[clair]), 7.0, (genre, clair))

    def test_pastilles(self):
        for clair in (True, False):
            vues = 0
            for regle in p.css(clair).splitlines():
                m = re.search(r"background-color: (#\w{6}); color: (#\w{6})", regle)
                if m:
                    vues += 1
                    self.assertGreaterEqual(p.contraste(m[1], m[2]), 7.0, regle)
            self.assertGreaterEqual(vues, 6)




class Bascule(unittest.TestCase):
    def test_texte_deja_affiche_recolore(self):
        class Etiquette:
            def set_markup(self, m):
                self.m = m

        vue, theme = Etiquette(), ["clair"]
        p.poser_markup(vue, lambda: theme[0])
        theme[0] = "sombre"
        p.appliquer_theme()
        self.assertEqual(vue.m, "sombre")
        vue._gy_markup = None   # l'étiquette est repassée en texte simple : on n'y touche plus
        theme[0] = "clair"
        p.appliquer_theme()
        self.assertEqual(vue.m, "sombre")


if __name__ == "__main__":
    unittest.main()
