"""Signaleur de longueur (point rouge) : seuils 200 lignes/bloc, 1000 lignes/fichier ; signal seulement. Hors GTK."""
import importlib.util
import sys
import types
import unittest
from pathlib import Path

_SRC = Path(__file__).resolve().parent.parent / "widgets" / "nocode" / "signaleur_longueur.py"


class _W:
    def __init__(self, visible=True, **_k):
        self.v, self.tip, self.cls = visible, None, set()

    def set_visible(self, v): self.v = v
    def set_tooltip_text(self, t): self.tip = t
    def add_css_class(self, c): self.cls.add(c)


def _charger():
    gi = types.ModuleType("gi"); rep = types.ModuleType("gi.repository")
    rep.Gtk = types.SimpleNamespace(Box=_W, Align=types.SimpleNamespace(CENTER=0))
    i18n = types.ModuleType("gscode_t.i18n"); i18n.tf = lambda k, *a: f"{k}{a}"
    pk = types.ModuleType("gscode_t"); pk.__path__ = []
    sys.modules.update({"gi": gi, "gi.repository": rep, "gscode_t": pk, "gscode_t.i18n": i18n})
    for n in ("gscode_t.widgets", "gscode_t.widgets.nocode"):
        m = types.ModuleType(n); m.__path__ = []; sys.modules[n] = m
    spec = importlib.util.spec_from_file_location("gscode_t.widgets.nocode.signaleur_longueur", _SRC)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


class TestSignaleur(unittest.TestCase):
    def setUp(self):
        self.m = _charger()

    def test_seuils_bloc(self):
        p = self.m.pastille()
        self.assertFalse(p.v)
        self.assertFalse(self.m.signaler(p, 200, "bloc")); self.assertFalse(p.v)
        self.assertTrue(self.m.signaler(p, 201, "bloc")); self.assertTrue(p.v); self.assertIn("201", p.tip)

    def test_seuils_fichier_et_retour_a_la_norme(self):
        p = self.m.pastille()
        self.assertTrue(self.m.signaler(p, 1001, "fichier")); self.assertTrue(p.v)
        self.assertFalse(self.m.signaler(p, 1000, "fichier")); self.assertFalse(p.v); self.assertIsNone(p.tip)

    def test_un_bloc_de_300_lignes_n_est_pas_un_fichier_trop_long(self):
        p = self.m.pastille()
        self.assertTrue(self.m.signaler(p, 300, "bloc"))
        self.assertFalse(self.m.signaler(p, 300, "fichier"))

    def test_nb_lignes_et_css(self):
        self.assertEqual(self.m.nb_lignes("a\nb\n"), 2); self.assertEqual(self.m.nb_lignes(None), 0)
        self.assertIn("gy-alerte-longueur", self.m.css())


if __name__ == "__main__":
    unittest.main()
