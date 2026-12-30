"""Modèle envoyé par l'onglet « Envoyer » : rangé au bon endroit, sans écrasement ni fichier tronqué."""
import io
import socket
import threading
import urllib.error
import urllib.request
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from .. import page_ia, serveur_fichiers as sf
from .. import page_modeles as pm


class EnvoiModele(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.racine = Path(t.name)
        (self.racine / "llama").mkdir()

    def test_installe(self):
        fin = pm.destination(self.racine, "llama", "a.gguf")
        pm.recevoir(io.BytesIO(b"abc"), 3, fin)
        self.assertEqual(fin.read_bytes(), b"abc")
        self.assertEqual(list(fin.parent.iterdir()), [fin])
        with self.assertRaises(ValueError):
            pm.destination(self.racine, "llama", "a.gguf")

    def test_coupe(self):
        with self.assertRaises(ConnectionError):
            pm.recevoir(io.BytesIO(b"a"), 3, pm.destination(self.racine, "llama", "a.gguf"))
        self.assertEqual(list((self.racine / "llama").iterdir()), [])

    def test_refus(self):
        for dossier, nom in (("autre", "a.gguf"), ("llama", "../a.gguf"), ("llama", "a.sh"), ("llama", ".a.gguf")):
            with self.subTest(nom=nom, dossier=dossier), self.assertRaises(ValueError):
                pm.destination(self.racine, dossier, nom)


class EnvoiParLaPage(unittest.TestCase):
    def test_parcours(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        h = Path(t.name)
        d = sf.ServeurDepot(h, 0, ia=page_ia.PageIA(SimpleNamespace(config={})))
        threading.Thread(target=d._http.serve_forever, daemon=True).start()
        self.addCleanup(d._http.server_close)
        self.addCleanup(d._http.shutdown)

        def envoyer():
            r = urllib.request.Request(f"http://127.0.0.1:{d.port}/modele?nom=a.gguf&dossier=whisper", b"abc",
                                       {"X-Code": d.code, "X-Admin": d.code_admin or ""})
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=20) as x:
                    return x.status
            except urllib.error.HTTPError as e:
                return e.code

        with mock.patch.object(pm, "dossier_modeles", return_value=h / "models"):
            # un envoi resté au milieu ne bloque pas les autres requêtes
            lent = socket.create_connection(("127.0.0.1", d.port), 5)
            self.addCleanup(lent.close)
            lent.sendall(f"POST /modele?nom=lent.gguf&dossier=llama HTTP/1.1\r\nHost: 127.0.0.1:{d.port}\r\nX-Code: {d.code}\r\n"
                         f"X-Admin: {d.code_admin or ''}\r\nContent-Length: 10\r\n\r\nabc".encode())
            self.assertEqual(envoyer(), 200)
            self.assertEqual(envoyer(), 409)
        self.assertEqual((h / "models" / "whisper" / "a.gguf").read_bytes(), b"abc")
