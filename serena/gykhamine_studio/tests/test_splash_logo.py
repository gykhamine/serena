"""Chronologie de l'animation de démarrage (splash_logo.etat) : logique pure, GTK non requis."""
import importlib.util
import unittest
from pathlib import Path


def _charger():
    src = (Path(__file__).resolve().parent.parent / "splash_logo.py").read_text(encoding="utf-8")
    src = src.replace("from .erreurs import journaliser_erreur", "journaliser_erreur = lambda: None")
    ns = {}
    exec(compile(src, "splash_logo", "exec"), ns)
    return ns


class Chronologie(unittest.TestCase):
    def setUp(self):
        self.m = _charger()

    def test_debut_logo_invisible_fond_plein(self):
        e, lo, fo = self.m["etat"](0)
        self.assertAlmostEqual(lo, 0.0); self.assertEqual(fo, 1.0); self.assertLess(e, 1.0)

    def test_logo_pleinement_visible_au_maintien(self):
        e, lo, fo = self.m["etat"](self.m["T_APPARITION"] + 10)
        self.assertEqual((lo, fo), (1.0, 1.0)); self.assertGreaterEqual(e, 1.0)

    def test_zoom_avant_puis_fin(self):
        m = self.m
        debut = m["T_APPARITION"] + m["T_MAINTIEN"]
        echelles = [m["etat"](debut + k * 50)[0] for k in range(0, m["T_ZOOM"] // 50)]
        self.assertEqual(echelles, sorted(echelles))                     # l'échelle ne fait que croître
        self.assertGreater(echelles[-1], 3)
        self.assertIsNone(m["etat"](m["DUREE"]))                         # fini : le calque est retiré
        e, lo, fo = m["etat"](m["DUREE"] - 1)
        self.assertLess(lo, 0.01); self.assertLess(fo, 0.01)            # tout est effacé à la fin

    def test_opacites_toujours_entre_0_et_1(self):
        for ms in range(-50, self.m["DUREE"] + 50, 7):
            r = self.m["etat"](ms)
            if r is not None:
                self.assertTrue(0 <= r[1] <= 1 and 0 <= r[2] <= 1, (ms, r))


if __name__ == "__main__":
    unittest.main()
