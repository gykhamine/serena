"""Onglet Serena Hub : route, cartes, README, installation, accès public.

    python3 -m unittest tests.test_page_hub        (depuis le dossier du paquet)"""
import importlib, json, sys, tempfile, threading, unittest, urllib.error, urllib.request
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")
ph = importlib.import_module(PKG.name + ".page_hub")
ph.cache.ARRIERE_PLAN = False


class Onglet(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        app = SimpleNamespace(config={"work_dir": str(self.d)}, extensions=None)
        self.page = ph.PageHub(app, self.d / "sources.json")
        fiche = lambda n, tor, src: {"source": src, "depot": n, "nom": n, "type": "serena" if n == "serena" else "projet", "version": "1", "date": "",
                                     "developpeur": "", "compte": "", "description": "<b>x</b>", "logo": b"\x89PNGx", "captures": []}

        def fetch(adr, parent, **_):
            s = Path(tempfile.mkdtemp(dir=parent)) / "r"
            s.mkdir(); (s / "a.py").write_text("x = 1\n")
            return SimpleNamespace(path=s, cleanup=lambda: None)
        for cible, nom, valeur in ((ph.hub, "depots", lambda *a: ["outil", "serena"]), (ph.hub, "fiche", fiche), (ph.hub, "readme", lambda *a: "# Titre"),
                                   (ph.hub, "captures", lambda *a: []), (ph.github_source, "fetch", fetch), (ph.hi, "chemin_cache", lambda: self.d / "c.json"),
                                   (ph.hi, "empreintes_depot", lambda *a: {}), (ph.PageHub, "_projets", lambda s: self.d / "projects")):
            p = mock.patch.object(cible, nom, valeur); p.start(); self.addCleanup(p.stop)
        self.depot = sf.ServeurDepot(self.d, 0, hub=self.page)
        threading.Thread(target=self.depot._http.serve_forever, daemon=True).start()
        self.addCleanup(self.depot._http.server_close); self.addCleanup(self.depot._http.shutdown)

    def appel(self, action, code=None, **d):
        r = urllib.request.Request(f"http://127.0.0.1:{self.depot.port}/hub?action={action}", json.dumps(d).encode(), {"X-Code": code or self.depot.code})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=20) as x:
                return x.status, json.load(x)
        except urllib.error.HTTPError as e:
            brut = e.read()
            return e.code, json.loads(brut) if brut.startswith(b"{") else {}

    def test_parcours(self):
        self.assertIn('data-onglet="Serena Hub"', self.depot.page(False))
        self.assertEqual(self.appel("installer", depot="outil")[0], 400)      # pas encore listé
        cartes = self.appel("cartes")[1]["cartes"]
        self.assertEqual([c["installe"] for c in cartes], [False, False])
        self.assertEqual(self.appel("lire", depot="outil")[1]["texte"], "# Titre")
        self.assertTrue(self.appel("installer", depot="outil")[1]["installe"])
        self.assertTrue((self.d / "projects" / "outil" / "a.py").is_file())
        self.assertEqual(self.appel("installer", depot="serena")[0], 400)

    def test_tiers_et_refus(self):
        i = self.appel("ajouter", genre="github", compte="autre")[1]["choisie"]
        self.appel("cartes", s=i)
        self.assertEqual(self.appel("installer", s=i, depot="outil")[1]["confirmer"], "tiers")
        self.assertEqual(self.appel("sources", code="00000000x")[0], 403)
        self.depot.public = True
        self.assertEqual(self.appel("sources")[0], 409)
        self.assertNotIn('id="hb"', self.depot.page(True))


if __name__ == "__main__":
    unittest.main()
