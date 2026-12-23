"""Session unique du serveur de fichiers.

    python3 -m unittest tests.test_session_unique        (depuis le dossier PARENT du paquet)"""
import importlib
import os
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")


class SessionUnique(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.depot = sf.ServeurDepot(tmp.name, 0, session_unique=True)
        self.depot.demarrer()
        self.addCleanup(self.depot.arreter)

    def liste(self, cookie="", code=None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.depot.port}/liste", data=b"",
                                     headers={"X-Code": code or self.depot.code, "Cookie": cookie})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, (r.headers.get("Set-Cookie") or "").split(";")[0]
        except urllib.error.HTTPError as e:
            return e.code, ""

    def test_premier_appareil_seul(self):
        faux = "000000000000"[:len(self.depot.code)]
        faux = faux if faux != self.depot.code else "1" * len(faux)
        self.assertEqual(self.liste(code=faux)[0], 403)      # un code faux ne prend pas la session
        statut, cookie = self.liste()
        self.assertEqual(statut, 200)
        self.assertTrue(cookie)
        self.assertEqual(self.liste(cookie)[0], 200)
        self.assertEqual(self.liste()[0], 423)
        self.assertEqual(self.liste("serena_1=x")[0], 423)
        self.depot.session = ""                              # ce que fait « Réinitialiser le code »
        self.assertEqual(self.liste()[0], 200)
        self.assertEqual(self.liste(cookie)[0], 423)


if __name__ == "__main__":
    unittest.main()
