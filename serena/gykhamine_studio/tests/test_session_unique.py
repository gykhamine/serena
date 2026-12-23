"""Session unique du serveur de fichiers.

    python3 -m unittest tests.test_session_unique        (depuis le dossier PARENT du paquet)"""
import importlib
import os
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from unittest import mock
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

    def test_le_serveur_ne_prend_ni_ne_subit_la_session(self):
        self.assertEqual(self.liste(), (200, ""))             # depuis le serveur : aucune session prise
        self.assertEqual(self.depot.session, "")
        self.depot.session = "externe"                        # un appareil externe la détient
        self.assertEqual(self.liste(), (200, ""))
        self.assertEqual(self.depot.session, "externe")

    def test_compte_reconnu_par_la_connexion(self):
        import socket
        with socket.create_server(("127.0.0.1", 0)) as ecoute, socket.create_connection(ecoute.getsockname()) as c:
            self.assertEqual(sf._uid_client(c.getsockname(), c.getpeername()), os.getuid())
        self.assertIsNone(sf._uid_client(("192.0.2.1", 5000), ("127.0.0.1", self.depot.port)))

    def test_premier_appareil_seul(self):
        externe = mock.patch.object(sf._Requete, "_du_serveur", return_value=False)
        externe.start()
        self.addCleanup(externe.stop)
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
