"""Onglet IA : générer, modifier, enregistrer, refus.

    python3 -m unittest tests.test_page_ia        (depuis le dossier du paquet)"""
import importlib, json, sys, tempfile, threading, unittest, urllib.error, urllib.request
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlencode

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")
ia = importlib.import_module(PKG.name + ".page_ia")


class Onglet(unittest.TestCase):
    def test_parcours(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        h = Path(t.name); (h / "site").mkdir(); (h / "site" / "a.py").write_text("x = 1\n")
        sf.exporter_projet(h / "site", h / "projets")
        fin = ["stop"]
        appel = lambda cfg, p: SimpleNamespace(status_code=200, json=lambda: {"choices": [{"finish_reason": fin[0], "message": {"content": "x = 2"}}]})
        page = ia.PageIA(SimpleNamespace(config={"llama_url_externe": "http://ia"}), appel)
        d = sf.ServeurDepot(h, 0, partages={"projets": h / "projets"}, ia=page)
        threading.Thread(target=d._http.serve_forever, daemon=True).start()
        self.addCleanup(d._http.server_close); self.addCleanup(d._http.shutdown)

        def post(chemin, corps):
            r = urllib.request.Request(f"http://127.0.0.1:{d.port}/{chemin}", corps.encode(), {"X-Code": d.code})
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=20) as x:
                    return x.status, x.read().decode()
            except urllib.error.HTTPError as e:
                return e.code, e.read().decode()
        demander = lambda chemin, nouveau: post("ia", json.dumps({"projet": "site", "chemin": chemin, "nouveau": nouveau, "instruction": "deux"}))
        self.assertIn('data-onglet="IA Serena"', d.page(False))
        statut, corps = demander("a.py", False)
        self.assertEqual(statut, 200, corps)
        self.assertEqual((h / "site" / "a.py").read_text(), "x = 1\n")      # rien d'écrit avant l'enregistrement
        q = urlencode({"projet": "site", "chemin": "a.py", "mode": "editer", "empreinte": json.loads(corps)["empreinte"]})
        self.assertEqual(post("ecrire?" + q, json.loads(corps)["texte"])[0], 200)
        self.assertEqual((h / "site" / "a.py").read_text(), "x = 2\n")
        statut, corps = demander("b.py", True)
        self.assertEqual(statut, 200, corps)
        q = urlencode({"projet": "site", "chemin": "b.py", "mode": "importer"})
        self.assertEqual(post("ecrire?" + q, json.loads(corps)["texte"])[0], 200)
        self.assertEqual((h / "site" / "b.py").read_text(), "x = 2\n")
        self.assertEqual(demander("a.py", True)[0], 409)
        self.assertEqual(demander("../dehors.py", True)[0], 409)
        fin[0] = "length"
        self.assertEqual(demander("a.py", False)[0], 400)


class Extraction(unittest.TestCase):
    def test_rien_perdu(self):
        md = "# T\n\n```bash\nrun\n```\n\nfin"
        self.assertEqual(ia.extraire(md, "md", None), md)
        self.assertEqual(ia.extraire("```markdown\n" + md + "\n```", "md", md), md)
        code = "def f():\n    a()\n\n    a()\n\n    a()"
        self.assertEqual(ia.extraire("Voici :\n```python\n" + code + "\n```\nVoilà.", "py", None), code)


if __name__ == "__main__":
    unittest.main()
