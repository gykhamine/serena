"""Types de projets créés depuis la page du serveur de fichiers, et profil affiché.

    python3 -m unittest tests.test_creation_projets        (depuis le dossier PARENT du paquet)"""
import importlib
import json
import os
import sys
import tempfile
import types
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlencode

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
if PKG.name + ".widgets" not in sys.modules:      # le vrai widgets/__init__ charge GTK
    faux = types.ModuleType(PKG.name + ".widgets")
    faux.__path__ = [str(PKG / "widgets")]
    sys.modules[faux.__name__] = faux
sf = importlib.import_module(PKG.name + ".serveur_fichiers")
cp = importlib.import_module(PKG.name + ".creation_projets")


class Creation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.h = Path(tmp.name).resolve()
        self.projets = self.h / "projets"
        self.depot = sf.ServeurDepot(self.h, 0, projets=self.projets, createur=cp.creer, types=cp.types_disponibles(),
                                     utilisateur=lambda: {"nom": "Awa N", "profession": "", "compte": "awa"},
                                     partages={"projets": sf.preparer_partage(self.h / "exports")})
        self.depot.demarrer()
        self.addCleanup(self.depot.arreter)

    def poster(self, route, code=None, **params):
        url = f"http://127.0.0.1:{self.depot.port}{route}?{urlencode(params)}"
        r = urllib.request.Request(url, data=b"", headers={"X-Code": code or self.depot.code})
        try:
            with urllib.request.urlopen(r, timeout=30) as rep:
                return rep.status, rep.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_chaque_gabarit(self):
        for genre, nom, plus, temoin in (("dossier", "site", {}, "site"),
                                         ("plugin", "Mon Plugin", {"desc": "essai"}, "mon_plugin/plugin.json"),
                                         ("extension", "Mon Journal", {}, "mon_journal/extension.py"),
                                         ("gnome", "Horloge", {"uuid": "horloge@serena.org"}, "horloge@serena.org/extension.js")):
            statut, corps = self.poster("/creer", type=genre, nom=nom, **plus)
            self.assertEqual(statut, 200, corps)
            self.assertTrue((self.projets / temoin).exists(), temoin)
            self.assertTrue(json.loads(corps)["expose"])
            self.assertEqual(self.poster("/creer", type=genre, nom=nom, **plus)[0], 409)

    def test_refus_sans_rien_laisser(self):
        for params in ({"type": "gnome", "nom": "x", "uuid": "../y"}, {"type": "django", "nom": "a-b"},
                       {"type": "dossier", "nom": "../dehors"}, {"type": "inconnu", "nom": "x"}):
            self.assertEqual(self.poster("/creer", **params)[0], 400, params)
        self.assertFalse(self.projets.exists() and any(self.projets.iterdir()))

    def test_django_en_echec_ne_laisse_rien(self):
        try:
            import django  # noqa: F401
            self.skipTest("Django installé : l'échec n'est pas provoqué")
        except ImportError:
            pass
        self.assertEqual(self.poster("/creer", type="django", nom="api")[0], 500)
        self.assertFalse((self.projets / "api").exists())

    def test_django_dans_un_dossier_existant(self):
        ouvert = self.h / "depot_vide"
        (ouvert / ".git").mkdir(parents=True)
        self.depot.projet = lambda: ouvert
        self.assertIn('value="depot_vide" selected', self.depot.page())
        self.assertEqual(self.poster("/creer", type="django", nom="api", dans="inconnu")[0], 400)
        (ouvert / "api").mkdir()
        self.assertEqual(self.poster("/creer", type="django", nom="api", dans="depot_vide")[0], 409)
        (ouvert / "api").rmdir()
        statut, corps = self.poster("/creer", type="django", nom="api", dans="depot_vide")
        try:
            import django  # noqa: F401
            self.assertEqual(statut, 200, corps)
            self.assertTrue((ouvert / "manage.py").is_file())
        except ImportError:
            self.assertEqual(statut, 500, corps)
        self.assertTrue((ouvert / ".git").is_dir())

    def test_photo_par_lien_signe(self):
        photo = self.h / "photo.png"
        photo.write_bytes(b"\x89PNG")
        self.depot.utilisateur = lambda: {"nom": "Awa", "compte": "awa", "photo": str(photo)}
        url = json.loads(self.poster("/liste")[1])["utilisateur"]["photo"]
        base = f"http://127.0.0.1:{self.depot.port}"
        with urllib.request.urlopen(base + url) as r:
            self.assertEqual((r.headers["Content-Type"], r.read()), ("image/png", b"\x89PNG"))
        for faux in ("/photo", "/photo?j=abc"):
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen(base + faux)

    def test_profil_seulement_avec_le_code(self):
        self.assertEqual(json.loads(self.poster("/liste")[1])["utilisateur"]["nom"], "Awa N")
        self.assertEqual(self.poster("/liste", code="0" * 8)[0], 403)
        self.assertNotIn("Awa N", self.depot.page())
        self.depot.public = True
        self.assertNotIn("utilisateur", json.loads(self.poster("/liste")[1]))


if __name__ == "__main__":
    unittest.main()
