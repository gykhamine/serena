"""Identifiants changés depuis la page."""
import importlib, json, sys, tempfile, unittest, urllib.error, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sf = importlib.import_module(Path(__file__).resolve().parents[1].name + ".serveur_fichiers")


class ComptesWeb(unittest.TestCase):
    def test_droits_et_code(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        faits = []
        s = sf.ServeurDepot(d.name, 0, code="12345678", code_admin="87654321", comptes=lambda a, x: faits.append(a) or {})
        s.demarrer()
        self.addCleanup(s.arreter)

        def appel(action, donnees, code="12345678", admin="87654321"):
            r = urllib.request.Request(f"http://127.0.0.1:{s.port}/comptes?action={action}", json.dumps(donnees).encode(),
                                       {"X-Code": code, "X-Admin": admin})
            try:
                with urllib.request.urlopen(r, timeout=10) as x:
                    return x.status
            except urllib.error.HTTPError as e:
                return e.code

        self.assertEqual(appel("git", {}, code="00000000"), 403)
        self.assertEqual(appel("git", {}, admin="faux"), 403)
        self.assertEqual(appel("code", {"valeur": "court"}), 422)
        self.assertEqual(faits, [])
        self.assertEqual(appel("code", {"valeur": "nouveau-code-1"}), 200)
        self.assertEqual((s.code, faits), ("nouveau-code-1", ["code"]))


if __name__ == "__main__":
    unittest.main()
