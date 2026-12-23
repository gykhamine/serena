"""Veilleuse de mise à jour de la page mobile et code administrateur."""
import json, sys, tempfile, unittest, urllib.error, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import importlib
paquet = Path(__file__).resolve().parents[1].name
sf = importlib.import_module(paquet + ".serveur_fichiers")


class Veilleuse(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.faits = []
        self.s = sf.ServeurDepot(self.d.name, 0, code="12345678", code_admin="87654321",
                                 serena=lambda a: self.faits.append(a) or {"texte": a},
                                 serena_git=lambda: True, serena_etat=lambda: "nouveau")
        self.s.demarrer()

    def tearDown(self):
        self.s.arreter()
        self.d.cleanup()

    def appel(self, action, **entetes):
        r = urllib.request.Request(f"http://127.0.0.1:{self.s.port}/serena?action={action}", data=b"",
                                   headers={"X-Code": "12345678", **entetes})
        try:
            with urllib.request.urlopen(r, timeout=10) as x:
                return x.status, json.loads(x.read())
        except urllib.error.HTTPError as e:
            return e.code, None

    def test_utilisateur_informe_sans_installer(self):
        self.assertEqual(self.appel("etat"), (200, {"maj": "nouveau"}))
        self.assertEqual(self.appel("verifier")[0], 200)
        self.assertEqual(self.appel("maj")[0], 401)
        self.assertEqual(self.faits, ["verifier"])

    def test_administrateur_installe(self):
        self.assertEqual(self.appel("maj", **{"X-Admin": "87654321"})[0], 200)
        self.assertEqual(self.faits, ["maj"])

    def test_code_admin_bloque(self):
        for _ in range(sf.ESSAIS_MAX):
            self.appel("maj", **{"X-Admin": "0"})
        self.assertEqual(self.appel("maj", **{"X-Admin": "87654321"})[0], 401)

    def test_page(self):
        page = self.s.page(False)
        self.assertIn('id="sl"', page)
        self.assertNotIn("87654321", page)
        self.assertNotIn('id="sl"', self.s.page(True))


if __name__ == "__main__":
    unittest.main()
