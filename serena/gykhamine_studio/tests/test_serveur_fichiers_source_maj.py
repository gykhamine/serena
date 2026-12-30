"""Mise à jour de Serena : source choisie sur la page (git, zip, dossier).

    python3 -m unittest tests.test_serveur_fichiers_source_maj     (depuis le dossier PARENT du paquet)"""
import importlib
import json
import os
import re
import sys
import tempfile
import unittest
import urllib.error
from urllib.parse import urlencode
import urllib.request
from collections import Counter
from pathlib import Path
from unittest import mock

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")


class Source(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.recus = []

        def serena(action, source="", valeur="", branche=""):
            contenu = Path(valeur).read_bytes() if source == "zip" else valeur
            self.recus.append((action, source, contenu, branche, valeur))
            return {"texte": "ok"}
        self.depot = sf.ServeurDepot(Path(tmp.name), 0, serena=serena, code_admin="admin-123")
        self.depot.demarrer()
        self.addCleanup(self.depot.arreter)
        # requêtes comme venant d'un téléphone : pas « la machine elle-même »
        p = mock.patch(PKG.name + ".serveur_fichiers.requete_acces._uids_serveur", return_value=set())
        p.start()
        self.addCleanup(p.stop)

    def post(self, source, corps, admin="admin-123", action="maj"):
        req = urllib.request.Request(f"http://127.0.0.1:{self.depot.port}/serena?action={action}&source={source}",
                                     data=corps, headers={"X-Code": self.depot.code, "X-Admin": admin})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    def test_trois_sources(self):
        octets = b"PK" + os.urandom(300_000)
        self.assertEqual(self.post("zip", octets), 200)
        self.assertEqual(self.recus[-1][:3], ("maj", "zip", octets))
        self.assertFalse(Path(self.recus[-1][4]).exists())      # zip effacé après usage
        git = json.dumps({"valeur": "https://github.com/a/b", "branche": "main"}).encode()
        self.assertEqual(self.post("git", git, action="verifier"), 200)
        self.assertEqual(self.recus[-1][:4], ("verifier", "git", "https://github.com/a/b", "main"))
        self.assertEqual(self.post("dossier", b'{"valeur": "/tmp/serena"}'), 200)

    def test_refus(self):
        self.assertEqual(self.post("zip", b"x" * 100_000, admin="faux", action="verifier"), 401)
        self.assertEqual(self.post("git", b'{"valeur": "ext::sh -c id"}'), 422)
        self.assertEqual(self.post("dossier", b'{"valeur": "relatif"}'), 422)
        self.depot.code_admin = ""
        self.assertEqual(self.post("zip", b"x"), 401)           # sans code administrateur : pas depuis le téléphone
        self.assertEqual(self.recus, [])

    def test_projet(self):
        h = Path(self.depot.dossier)
        for f in ("app/core.py", "config.py", "__init__.py"):
            p = h / "ma_serena" / "paquet" / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("")
        (h / "site").mkdir()
        (h / "site" / "a.txt").write_text("x")
        self.depot.partages["projets"] = h / "exports"
        for n in ("ma_serena", "site"):
            sf.exporter_projet(h / n, h / "exports")
        self.assertEqual(list(self.depot.versions_serena()), ["ma_serena"])
        self.assertEqual(self.post("projet", b'{"valeur": "ma_serena"}'), 200)
        self.assertEqual(self.recus[-1][1:3], ("dossier", str(h / "ma_serena")))
        self.assertEqual(self.post("projet", b'{"valeur": "site"}'), 422)

    def test_page(self):
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{self.depot.port}/",
                                    headers={"Cookie": f"serena_auth_{self.depot.port}={self.depot.jeton('connexion', self.depot.code)}"}), timeout=10) as r:
            page = r.read().decode()
        for i in ('id="ss"', 'id="su"', 'id="sz"', 'id="smd"', 'id="fq"', '<option value="@serena">', '<option value="@modeles">'):
            self.assertIn(i, page)
        onglet_fichiers = page[page.index('id="fp"'):page.index('<aside id="sb"')]
        for i in ('id="so"', 'id="smo"'):
            self.assertIn(i, onglet_fichiers)
        ids = re.findall(r'<[a-z]+[^<>]*? id="([\w-]+)"', re.sub(r"<script.*?</script>", "", page, flags=re.S))
        self.assertEqual([i for i, n in Counter(ids).items() if n > 1], [])

    def fichier(self, route, q, corps=b"", admin="admin-123"):
        req = urllib.request.Request(f"http://127.0.0.1:{self.depot.port}/{route}?{urlencode({'projet': '@serena', **q})}",
                                     data=corps, headers={"X-Code": self.depot.code, "X-Admin": admin})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, {}

    def test_serena_installee(self):
        racine = Path(self.depot.dossier) / "installee"
        (racine / "widgets").mkdir(parents=True)
        (racine / "widgets" / "a.py").write_text("A = 1\n")
        self.depot.serena_racine = racine
        self.assertEqual(self.fichier("fichiers", {}, admin="faux")[0], 401)
        self.assertEqual(self.fichier("fichiers", {})[1]["dossiers"], ["widgets"])
        ecrire = lambda corps=b"", **q: self.fichier("ecrire", q, corps)[0]
        self.assertEqual(ecrire(b"x", chemin="notes.txt", mode="importer"), 200)
        self.assertEqual(ecrire(b"y", chemin="notes.txt", mode="importer"), 200)
        self.assertEqual((racine / "notes (2).txt").read_bytes(), b"y")
        self.assertEqual(ecrire(b"B = (", chemin="widgets/a.py", mode="remplacer"), 422)
        self.assertEqual(ecrire(b"B = 2\n", chemin="widgets/a.py", mode="remplacer"), 200)
        self.assertEqual(ecrire(chemin="widgets", mode="renommer", nom="outils"), 200)
        self.assertEqual((racine / "outils" / "a.py").read_text(), "B = 2\n")
        self.assertFalse((racine / "widgets").exists())
        self.assertEqual(ecrire(chemin="outils/a.py", mode="supprimer"), 200)
        self.assertFalse((racine / "outils" / "a.py").exists())
        self.assertTrue(list((racine / ".gyboard_corbeille").rglob("a.py")))


if __name__ == "__main__":
    unittest.main()
