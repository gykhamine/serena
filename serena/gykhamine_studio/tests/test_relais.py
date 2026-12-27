"""Relais vers Agent GY, et sa page plein écran.

    python3 -m unittest tests.test_relais"""
import importlib
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")


class FausseApp(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        corps = "".join(f"{k}: {v}\n" for k, v in self.headers.items()).encode()
        if self.command == "POST":
            corps += b"corps=" + self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(200)
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    do_POST = do_GET


class SansSuivi(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


class Service:
    def __init__(self, port):
        self.port = port

    def port_local(self):
        return self.port


class Relais(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        app = ThreadingHTTPServer(("127.0.0.1", 0), FausseApp)
        threading.Thread(target=app.serve_forever, daemon=True).start()
        self.addCleanup(app.server_close)
        self.addCleanup(app.shutdown)
        self.depot = sf.ServeurDepot(Path(tmp.name), 0, agentgy=Service(app.server_address[1]))
        self.depot.demarrer()
        self.addCleanup(self.depot.arreter)
        jeton = self.depot.jeton("connexion", self.depot.code)
        self.cookie = f"serena_auth_{self.depot.port}={jeton}; csrftoken=abc"

    def appel(self, url, cookie=None, data=None, **entetes):
        req = urllib.request.Request(url, data=data, headers={"Cookie": self.cookie if cookie is None else cookie, **entetes})
        try:
            r = urllib.request.build_opener(SansSuivi).open(req, timeout=10)
        except urllib.error.HTTPError as e:
            r = e
        with r:
            return r.status, r.headers, r.read().decode()

    def serena(self, chemin, **kw):
        return self.appel(f"http://127.0.0.1:{self.depot.port}{chemin}", **kw)

    def relais(self, **kw):
        return self.appel(f"http://127.0.0.1:{self.depot.relayer('agentgy')}/page", **kw)

    def test_refuse_sans_connexion(self):
        self.assertEqual(self.relais(cookie="")[0], 403)
        self.assertEqual(self.serena("/appli?nom=agentgy", cookie="")[0], 403)

    def test_ouvert_aux_autres(self):
        self.depot.agentgy.ouvert = lambda: True
        self.depot._fermer_relais()
        statut, _, corps = self.relais(cookie="", **{"X-Forwarded-For": "1.2.3.4"})
        self.assertEqual(statut, 200)
        self.assertIn("X-Forwarded-For: 127.0.0.1", corps)
        self.assertNotIn("1.2.3.4", corps)
        self.assertEqual(self.serena("/appli?nom=agentgy", cookie="")[0], 403)      # Serena reste fermée
        self.depot.public = True
        self.assertEqual(self.relais(cookie="")[0], 403)

    def test_porte_tor(self):
        self.depot.blackops = self.depot.agentgy
        for nom in ("agentgy", "blackops"):
            port = self.depot.porte_tor(nom)
            _, entetes, corps = self.appel(f"http://127.0.0.1:{port}/", cookie="", Host="abc.onion", Origin="http://abc.onion")
            self.assertNotIn("abc.onion", corps)      # Django ne voit qu'une adresse locale
            self.assertEqual(entetes["X-Frame-Options"], "DENY")
            self.assertEqual(self.depot.relais["tor:" + nom].server_address[0], "127.0.0.1")

    def test_onglet_tor(self):
        self.depot.onions = {"Agent GY": "http://a.onion/", "Black Ops": "http://b.onion/v1"}
        carte = self.depot._carte_tor()
        self.assertIn("http://a.onion/", carte)
        self.assertIn("http://b.onion/v1", carte)

    def test_black_ops_sans_interface(self):
        self.depot.blackops = self.depot.agentgy
        self.assertEqual(self.serena("/appli?nom=blackops")[0], 403)

    def test_refuse_en_acces_public(self):
        self.depot.public = True
        self.assertEqual(self.relais()[0], 403)
        self.assertEqual(self.serena("/appli?nom=agentgy")[0], 403)

    def test_cadre_autorise_et_cookies_de_serena_retires(self):
        statut, entetes, corps = self.relais()
        self.assertEqual(statut, 200)
        self.assertIsNone(entetes["X-Frame-Options"])
        self.assertIn(f"frame-ancestors http://127.0.0.1:{self.depot.port}", entetes["Content-Security-Policy"])
        self.assertIn("Cookie: csrftoken=abc", corps)
        self.assertNotIn("serena_", corps)

    def test_envoi_et_origine(self):
        port = self.depot.relayer("agentgy")
        _, _, corps = self.relais(data=b"a=1" * 40000, Origin=f"http://127.0.0.1:{port}")
        self.assertIn("corps=" + "a=1" * 40000, corps)
        self.assertNotIn(f"Origin: http://127.0.0.1:{port}\n", corps)
        _, _, corps = self.relais(data=b"a=1", Origin="http://ailleurs.example")
        self.assertIn("Origin: http://ailleurs.example", corps)

    def test_page_plein_ecran_puis_retour(self):
        statut, entetes, _ = self.serena("/appli?nom=agentgy")
        self.assertEqual(statut, 303)
        cookie = entetes["Set-Cookie"].split(";")[0]
        statut, _, corps = self.serena("/", cookie=f"{self.cookie}; {cookie}")
        self.assertIn("<iframe", corps)
        self.assertNotIn("<iframe src", self.serena("/")[2])


if __name__ == "__main__":
    unittest.main()
