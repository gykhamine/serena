"""Reprise de session web (reprise_session.py) : dernière page par site, pages à ne jamais retenir, adresses précises respectées."""
import sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import importlib.util
_spec = importlib.util.spec_from_file_location("reprise_session", Path(__file__).resolve().parent.parent / "reprise_session.py")
R = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(R)


class RepriseSessionTests(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory(); self.f = Path(self._t.name) / "b" / "p.json"

    def tearDown(self): self._t.cleanup()

    def test_retient_et_reprend_le_site_nu(self):
        self.assertTrue(R.retenir_page("https://github.com/u/r/issues/3", "navigateur", self.f))
        self.assertEqual(R.reprise_site("https://github.com/", self.f), "https://github.com/u/r/issues/3")
        self.assertEqual(R.derniere_page("navigateur", self.f), "https://github.com/u/r/issues/3")

    def test_adresse_precise_respectee(self):
        R.retenir_page("https://github.com/u/r", None, self.f)
        self.assertEqual(R.reprise_site("https://github.com/autre", self.f), "https://github.com/autre")
        self.assertEqual(R.reprise_site("https://inconnu.org/", self.f), "https://inconnu.org/")

    def test_pages_ignorees(self):
        for u in ("https://github.com/login", "https://x.org/a?token=1", "https://accounts.google.com/v3/signin", "http://127.0.0.1:8000/a",
                  "about:blank", "file:///a.html", None):
            self.assertFalse(R.retenir_page(u, "k", self.f), u)
        self.assertFalse(self.f.exists())

    def test_idempotent_et_fichier_corrompu(self):
        self.assertTrue(R.retenir_page("https://a.org/x", None, self.f))
        self.assertFalse(R.retenir_page("https://a.org/x", None, self.f))
        self.f.write_text("{pas du json"); self.assertEqual(R.reprise_site("https://a.org/", self.f), "https://a.org/")
        self.assertTrue(R.retenir_page("https://a.org/y", None, self.f))


if __name__ == "__main__":
    unittest.main()
