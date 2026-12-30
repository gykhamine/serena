"""L'onglet Discussion IA : llama-server servi par Serena sous /llama/, seulement après connexion, public compris."""
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from unittest import mock

from ..serveur_fichiers import TEXTES, ServeurDepot
from ..serveur_fichiers.page_llama import PageLlama


class _Faux(BaseHTTPRequestHandler):
    def _repondre(self):
        corps = f"{self.command} {self.path} ".encode() + self.rfile.read(int(self.headers.get("Content-Length") or 0))
        corps += (self.headers.get("Cookie") or "").encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    do_GET = do_POST = _repondre

    def log_message(self, *a):
        pass


class TestPageLlama(unittest.TestCase):
    def _essai(self, public):
        llama = ThreadingHTTPServer(("127.0.0.1", 0), _Faux)
        threading.Thread(target=llama.serve_forever, daemon=True).start()
        depot = ServeurDepot(tempfile.mkdtemp(), 0, {k: k for k in TEXTES}, public=public, code="12345678",
                             llama=PageLlama(SimpleNamespace(config={"llama_port": llama.server_port})))
        depot.demarrer()
        try:
            base = f"http://127.0.0.1:{depot.port}"
            with self.assertRaises(urllib.error.HTTPError) as refus:
                urllib.request.urlopen(base + "/llama/props", timeout=5)
            self.assertEqual(refus.exception.code, 403)
            connexion = urllib.request.urlopen(urllib.request.Request(base + "/connexion", b"", {"X-Code": depot.code}), timeout=5)
            cookies = "; ".join(c.split(";")[0] for c in connexion.headers.get_all("Set-Cookie"))

            def lire(chemin, corps=None, entetes=None):
                requete = urllib.request.Request(base + chemin, corps, {"Cookie": cookies, **(entetes or {})})
                return urllib.request.urlopen(requete, timeout=5).read().decode()
            self.assertEqual(lire("/llama/props?a=1").strip(), "GET /props?a=1")
            self.assertEqual(lire("/llama/v1/chat/completions", b'{"x":1}').strip(), 'POST /v1/chat/completions {"x":1}')
            with self.assertRaises(urllib.error.HTTPError) as etrangere:
                lire("/llama/models/load", b"{}", {"Origin": "http://ailleurs.example"})
            self.assertEqual(etrangere.exception.code, 403)
            self.assertIn('href="/discussion-ia"', depot.page(public))
            cadre = lire("/discussion-ia")
            self.assertIn('data-src="/llama/"', cadre)
            self.assertIn('id="retour"', cadre)
            self.assertIn('location.href="/"', cadre)
        finally:
            depot.arreter()
            llama.shutdown()
            llama.server_close()

    def test_suit_le_serveur_lance(self):
        app = SimpleNamespace(config={"llama_port": "8080"})
        for trouves, attendu in (({}, 8080), ({"8083": {}}, 8083), ({"8080": {}, "8083": {}}, 8080)):
            with mock.patch("%s.discover" % PageLlama.port_local.__globals__["ai_instances"].__name__, return_value=trouves):
                self.assertEqual(PageLlama(app).port_local(), attendu)

    def setUp(self):      # pas le llama-server éventuellement lancé sur la machine qui teste
        module = PageLlama.port_local.__globals__["ai_instances"]
        patch = mock.patch.object(module, "discover", return_value={})
        patch.start()
        self.addCleanup(patch.stop)

    def test_local(self):
        self._essai(False)

    def test_public(self):
        self._essai(True)
