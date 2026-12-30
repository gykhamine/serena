"""Langue de Serena choisie depuis la page, sans toucher à celle du système.

    python3 -m unittest tests.test_langue_page        (depuis le dossier du paquet)"""
import importlib, sys, tempfile, threading, unittest, urllib.error, urllib.request
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")
i18n = importlib.import_module(PKG.name + ".i18n")


class Langue(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.addCleanup(i18n.load_language, "auto")
        self.choix = "auto"
        i18n.load_language("fr")

        def changer(code):
            self.choix = code
            i18n.load_language(code)
        textes = lambda: {k: i18n.t("serveur_fichiers:page_" + k) for k in sf.TEXTES}
        self.depot = sf.ServeurDepot(Path(t.name), 0, textes(), profil=lambda *a: {},
                                     langue=(lambda: (self.choix, i18n.available_languages()), changer, textes))
        threading.Thread(target=self.depot._http.serve_forever, daemon=True).start()
        self.addCleanup(self.depot._http.server_close); self.addCleanup(self.depot._http.shutdown)

    def appel(self, valeur, code=None):
        r = urllib.request.Request(f"http://127.0.0.1:{self.depot.port}/langue?code={valeur}", b"", {"X-Code": code or self.depot.code})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=20) as x:
                return x.status
        except urllib.error.HTTPError as e:
            return e.code

    def test_changer(self):
        self.assertIn('id="lgs"', self.depot.page(False))
        self.assertEqual(self.appel("en"), 200)
        self.assertEqual(self.choix, "en")
        self.assertIn("Serena language", self.depot.page(False))
        self.assertIn("Serena language", self.depot.page(False))

    def test_pas_de_boucle(self):
        # la page restaurée ne doit jamais rejouer le choix de langue (sinon elle se recharge sans fin)
        self.assertIn('!["c","gb","lgs"].includes(x.id)', self.depot.page(False))

    def test_refus(self):
        self.assertEqual(self.appel("xx"), 409)
        self.assertEqual(self.appel("en", code="00000000x"), 403)
        self.depot.public = True
        self.assertEqual(self.appel("en"), 409)
        self.assertEqual(self.choix, "auto")


if __name__ == "__main__":
    unittest.main()
