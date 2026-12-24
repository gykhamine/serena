"""Connexion à la page et clonage.

    python3 -m unittest tests.test_connexion        (depuis le dossier du paquet)"""
import http.cookiejar, importlib, subprocess, sys, tempfile, threading, unittest, urllib.error, urllib.request
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")
git = importlib.import_module(PKG.name + ".git_support")


class Connexion(unittest.TestCase):
    def test_porte(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        d = sf.ServeurDepot(t.name, 0, session_unique=True)
        threading.Thread(target=d._http.serve_forever, daemon=True).start()
        self.addCleanup(d._http.server_close); self.addCleanup(d._http.shutdown)
        nav = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        url = f"http://127.0.0.1:{d.port}"
        lire = lambda: nav.open(url + "/", timeout=10).read().decode()
        self.assertNotIn("data-onglet", lire())
        with self.assertRaises(urllib.error.HTTPError):
            nav.open(urllib.request.Request(url + "/connexion", b"", {"X-Code": "faux"}), timeout=10)
        nav.open(urllib.request.Request(url + "/connexion", b"", {"X-Code": d.code}), timeout=10)
        page = lire()
        self.assertIn("data-onglet", page)
        self.assertIn(f'value="{d.code}"', page)
        d.code = "12345678"                      # code réinitialisé : à reconnecter
        self.assertNotIn("data-onglet", lire())

    def test_clonage_refus(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(git.cloner_depuis_url("git", "file:///etc", t)[0], "invalide")
            self.assertEqual(git.cloner_depuis_url("git", "ext::sh -c id", t)[0], "invalide")
            (Path(t) / "x").mkdir()
            self.assertEqual(git.cloner_depuis_url("git", "https://exemple.org/a/x.git", t)[0], "existe")


if __name__ == "__main__":
    unittest.main()
