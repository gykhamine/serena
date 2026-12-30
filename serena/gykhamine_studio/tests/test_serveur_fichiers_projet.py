"""Importer, remplacer et éditer un fichier d'un projet exposé depuis la page.

    python3 -m unittest tests.test_serveur_fichiers_projet        (depuis le dossier PARENT du paquet)"""
import importlib
import json
import os
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlencode

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")


class FichiersProjet(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        h = Path(tmp.name).resolve()
        self.p = h / "site"
        (self.p / "app").mkdir(parents=True)
        (self.p / "app" / "v.py").write_bytes(b"x = 1\r\n")
        (self.p / ".env").write_text("S=1")
        (self.p / "secret.txt").write_text("S")
        (self.p / "serena_excludes.txt").write_text("secret.txt\n")
        (h / "dehors").write_text("D")
        (self.p / "lien").symlink_to(h / "dehors")
        sf.exporter_projet(self.p, h / "projets")
        self.signales = []
        self.depot = sf.ServeurDepot(h, 0, partages={"projets": h / "projets"},
                                     sur_modifie=lambda r, f: self.signales.append(f))
        self.depot.demarrer()
        self.addCleanup(self.depot.arreter)

    def appel(self, route, data=b"", code=None, projet="site", **params):
        req = urllib.request.Request(f"http://127.0.0.1:{self.depot.port}/{route}?{urlencode({'projet': projet, **params})}",
                                     data=data, headers={"X-Code": code or self.depot.code})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_liste_sans_prives(self):
        statut, c = self.appel("fichiers", chemin="")
        self.assertEqual((statut, c["dossiers"], c["fichiers"]), (200, ["app"], []))

    def test_chemins_refuses(self):
        for chemin in (".env", "secret.txt", "lien", "../dehors", "app/../../dehors"):
            self.assertEqual(self.appel("lire", chemin=chemin)[0], 409, chemin)
            self.assertEqual(self.appel("ecrire", b"z", chemin=chemin, mode="remplacer")[0], 409, chemin)
        self.assertEqual((self.p / "secret.txt").read_text(), "S")

    def test_editer(self):
        c = self.appel("lire", chemin="app/v.py")[1]
        args = dict(chemin="app/v.py", mode="editer", empreinte=c["empreinte"])
        self.assertEqual(self.appel("ecrire", b"x = (\n", **args)[0], 422)
        statut, neuf = self.appel("ecrire", b"x = 2\n", **args)
        self.assertEqual(statut, 200)
        self.assertEqual((self.p / "app" / "v.py").read_bytes(), b"x = 2\r\n")
        self.assertEqual(self.appel("ecrire", b"x = 3\n", **args)[0], 409)      # empreinte périmée
        self.assertEqual(self.appel("ecrire", b"x = 3\n", **{**args, "empreinte": neuf["empreinte"]})[0], 200)
        self.assertEqual(self.signales, ["app/v.py", "app/v.py"])
        self.assertEqual(sorted(os.listdir(self.p / "app")), ["v.py"])

    def test_importer_et_remplacer(self):
        for attendu in ("a.bin", "a (2).bin"):
            self.assertEqual(self.appel("ecrire", b"\0\1", chemin="app/a.bin", mode="importer")[1]["nom"], attendu)
        self.assertEqual(self.appel("ecrire", b"neuf", chemin="app/a.bin", mode="remplacer")[0], 200)
        self.assertEqual((self.p / "app" / "a.bin").read_bytes(), b"neuf")
        self.assertEqual(self.appel("ecrire", b"z", chemin="app/absent", mode="remplacer")[0], 409)

    def test_dossier_et_deplacement(self):
        self.assertEqual(self.appel("ecrire", chemin="doc", mode="dossier")[0], 200)
        self.assertEqual(self.appel("ecrire", chemin="doc", mode="dossier")[0], 409)
        self.assertEqual(self.appel("ecrire", chemin="app/v.py", mode="deplacer", vers="doc")[0], 200)
        self.assertTrue((self.p / "doc" / "v.py").is_file())
        self.assertEqual(self.appel("ecrire", chemin="doc", mode="deplacer", vers="app")[0], 200)
        self.assertTrue((self.p / "app" / "doc" / "v.py").is_file())
        for chemin, vers in (("app", "app/doc"), ("app/doc/v.py", ".."), ("app/doc/v.py", "absent"), ("secret.txt", "app")):
            self.assertEqual(self.appel("ecrire", chemin=chemin, mode="deplacer", vers=vers)[0], 409, (chemin, vers))
        self.assertEqual(self.appel("ecrire", chemin="app/doc/v.py", mode="deplacer", vers="")[0], 200)
        self.assertTrue((self.p / "v.py").is_file())

    def test_nouveau_fichier_vide(self):
        for attendu in ("neuf.py", "neuf (2).py"):
            self.assertEqual(self.appel("ecrire", b"", chemin="app/neuf.py", mode="importer")[1]["nom"], attendu)
        self.assertEqual((self.p / "app" / "neuf.py").read_bytes(), b"")

    def test_fichiers_caches_a_la_demande(self):
        noms = [f[0] for f in self.appel("fichiers", chemin="", caches="1")[1]["fichiers"]]
        self.assertEqual(noms, [".env"])      # secret.txt reste exclu, le lien reste ignoré
        self.assertEqual(self.appel("lire", chemin=".env", caches="1")[1]["texte"], "S=1")
        self.assertEqual(self.appel("ecrire", b"", chemin="app/.flaskenv", mode="importer", caches="1")[1]["nom"], ".flaskenv")
        (self.p / ".git").mkdir()
        (self.p / ".git" / "config").write_text("c")
        for chemin in (".git/config", "secret.txt", "../dehors"):
            self.assertEqual(self.appel("lire", chemin=chemin, caches="1")[0], 409, chemin)
        self.assertEqual(self.appel("ecrire", b"", chemin="app/.git", mode="importer", caches="1")[0], 409)

    def test_remplacer_garde_le_nom(self):
        self.assertEqual(self.appel("ecrire", b"y = 9\n", chemin="app/v.py", mode="remplacer", nom="autre.txt")[1]["nom"], "v.py")
        self.assertEqual(sorted(x.name for x in (self.p / "app").iterdir()), ["v.py"])

    def test_renommer(self):
        (self.p / "app" / "autre.py").write_bytes(b"a")
        args = dict(chemin="app/v.py", mode="renommer")
        for nom in ("autre.py", "../w.py", ".cache", "sous/w.py", ""):
            self.assertIn(self.appel("ecrire", nom=nom, **args)[0], (400, 409), nom)
        self.assertEqual((self.p / "app" / "v.py").read_bytes(), b"x = 1\r\n")
        self.assertEqual(self.appel("ecrire", nom="w.py", **args), (200, {"nom": "w.py"}))
        self.assertEqual(((self.p / "app" / "w.py").read_bytes(), (self.p / "app" / "v.py").exists()), (b"x = 1\r\n", False))
        self.assertEqual((self.p / "app" / "autre.py").read_bytes(), b"a")

    def test_dossier_renommer_et_supprimer(self):
        (self.p / "app" / ".gitkeep").write_text("")
        self.assertEqual(self.appel("ecrire", chemin="app", mode="renommer", nom="coeur"), (200, {"nom": "coeur"}))
        self.assertEqual((self.p / "coeur" / "v.py").read_bytes(), b"x = 1\r\n")
        self.assertEqual(self.appel("ecrire", chemin="coeur", mode="supprimer")[0], 200)
        self.assertFalse((self.p / "coeur").exists())

    def test_dossier_protege_et_racine(self):
        (self.p / "app" / ".env").write_text("S")
        self.assertEqual(self.appel("ecrire", chemin="app", mode="supprimer")[0], 409)
        (self.p / "serena_excludes.txt").write_text("secret.txt\napp/v.py\n")
        self.assertEqual(self.appel("ecrire", chemin="app", mode="renommer", nom="x")[0], 409)
        for chemin in ("", ".", "..", "secret.txt", "lien"):
            self.assertEqual(self.appel("ecrire", chemin=chemin, mode="supprimer")[0], 409, chemin)
        self.assertTrue((self.p / "app" / "v.py").is_file() and (self.p / "secret.txt").is_file())

    def test_supprimer_fichier(self):
        self.assertEqual(self.appel("ecrire", chemin="app/v.py", mode="supprimer")[0], 200)
        self.assertFalse((self.p / "app" / "v.py").exists())

    def test_acces(self):
        self.assertEqual(self.appel("fichiers", code="00000000x", chemin="")[0], 403)
        self.assertEqual(self.appel("fichiers", projet="autre", chemin="")[0], 409)
        self.depot.public = True
        self.assertEqual(self.appel("lire", chemin="app/v.py")[0], 409)
        self.assertNotIn('id="fp"', self.depot.page())


if __name__ == "__main__":
    unittest.main()
