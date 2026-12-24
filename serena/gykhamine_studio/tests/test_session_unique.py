"""Sessions du serveur de fichiers : 10 appareils au plus.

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
        self.assertEqual(self.depot.sessions, set())
        self.depot.sessions.add("externe")                    # un appareil externe est connecté
        self.assertEqual(self.liste(), (200, ""))
        self.assertEqual(self.depot.sessions, {"externe"})

    def test_compte_reconnu_par_la_connexion(self):
        import socket
        with socket.create_server(("127.0.0.1", 0)) as ecoute, socket.create_connection(ecoute.getsockname()) as c:
            self.assertEqual(sf._uid_client(c.getsockname(), c.getpeername()), os.getuid())
        self.assertIsNone(sf._uid_client(("192.0.2.1", 5000), ("127.0.0.1", self.depot.port)))

    def test_dix_appareils_au_plus(self):
        externe = mock.patch.object(sf._Requete, "_du_serveur", return_value=False)
        externe.start()
        self.addCleanup(externe.stop)
        faux = "0" * len(self.depot.code)
        faux = faux if faux != self.depot.code else "1" * len(faux)
        self.assertEqual(self.liste(code=faux)[0], 403)      # un code faux ne prend pas de place
        cookies = []
        for _ in range(10):
            statut, cookie = self.liste()
            self.assertEqual(statut, 200)
            cookies.append(cookie)
        self.assertEqual(len(set(cookies)), 10)
        self.assertEqual(self.liste()[0], 423)               # le onzième est refusé
        for cookie in cookies:
            self.assertEqual(self.liste(cookie)[0], 200)
        req = urllib.request.Request(f"http://127.0.0.1:{self.depot.port}/liberer", data=b"",
                                     headers={"X-Code": self.depot.code, "Cookie": cookies[0]})
        urllib.request.urlopen(req, timeout=10).close()
        self.assertEqual(self.liste(cookies[0])[0], 423)     # envoi en retard : la place n'est pas reprise
        self.assertEqual(self.liste(cookies[1])[0], 200)     # les autres restent connectés
        self.assertEqual(self.liste()[0], 200)               # la place libre sert à un autre
        self.depot.sessions.clear()                          # ce que fait « Réinitialiser le code »
        self.assertEqual(len(self.depot.sessions), 0)

if __name__ == "__main__":
    unittest.main()
