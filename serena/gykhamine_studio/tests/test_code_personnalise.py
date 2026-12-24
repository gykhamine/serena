"""Code de connexion choisi par l'utilisateur."""
import importlib, sys, tempfile, unittest, urllib.error, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sf = importlib.import_module(Path(__file__).resolve().parents[1].name + ".serveur_fichiers")

CODE = 'Mon"Code#%<42>'


class CodePersonnalise(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.s = sf.ServeurDepot(d.name, 0, code=CODE)
        self.s.demarrer()
        self.addCleanup(self.s.arreter)

    def appel(self, chemin, data=b"", **entetes):
        r = urllib.request.Request(f"http://127.0.0.1:{self.s.port}{chemin}", data=data, headers=entetes)
        try:
            with urllib.request.urlopen(r, timeout=10) as x:
                return x.status, x.read().decode(), x.headers
        except urllib.error.HTTPError as e:
            return e.code, "", e.headers

    def test_connexion(self):
        self.assertEqual(self.s.code, CODE)
        self.assertEqual(self.appel("/connexion", **{"X-Code": "faux-code"})[0], 403)
        statut, _, entetes = self.appel("/connexion", **{"X-Code": CODE})
        self.assertEqual(statut, 200)
        page = self.appel("/", None, Cookie=entetes["Set-Cookie"].split(";")[0])[1]
        self.assertIn('value="Mon&quot;Code#%&lt;42&gt;"', page)

    def test_regle(self):
        for bon in ("12345678", CODE, "a" * 64):
            self.assertTrue(sf.code_valide(bon))
        for mauvais in ("court", "a" * 65, "avec espace", "accentué1"):
            self.assertFalse(sf.code_valide(mauvais))


if __name__ == "__main__":
    unittest.main()
