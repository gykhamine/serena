"""Installation d'un zip comme nouveau projet depuis la page : exposé par défaut.

    python3 -m unittest tests.test_serveur_fichiers_installer        (depuis le dossier PARENT du paquet)"""
import importlib
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")


def zip_de(fichiers):
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        for nom, contenu in fichiers.items():
            z.writestr(nom, contenu)
    return tampon.getvalue()


class Installer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        h = Path(tmp.name).resolve()
        self.h, self.projets = h, h / "projects"
        self.depot = sf.ServeurDepot(h, 0, partages={"projets": h / "exports"}, projets=self.projets)
        self.depot.demarrer()
        self.addCleanup(self.depot.arreter)

    def envoyer(self, data, nom="envoi", code=None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.depot.port}/installer?nom={nom}",
                                     data=data, headers={"X-Code": code or self.depot.code})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, None

    def test_installe_et_expose(self):
        data = zip_de({"site/a.txt": "1", "site/.env": "x", "site/.git/hooks/pre-commit": "x"})
        self.assertEqual(self.envoyer(data), (200, {"nom": "site", "expose": True}))
        self.assertTrue((self.projets / "site" / ".env").is_file())
        self.assertFalse((self.projets / "site" / ".git" / "hooks").exists())
        self.assertEqual(self.depot.cibles(), {"site": self.projets / "site"})
        self.assertEqual(self.envoyer(data)[1]["nom"], "site (2)")

    def test_sans_dossier_enveloppe(self):
        self.assertEqual(self.envoyer(zip_de({"a.txt": "1", "b.txt": "2"}), "outil")[1]["nom"], "outil")

    def test_dans_un_dossier_du_projet(self):
        self.envoyer(zip_de({"site/docs/a.txt": "1"}))
        data = zip_de({"mod/b.txt": "2"})
        self.assertEqual(self.envoyer(data, "mod&projet=site&dans=docs"), (200, {"nom": "mod"}))
        self.assertTrue((self.projets / "site" / "docs" / "mod" / "b.txt").is_file())
        self.assertEqual(self.envoyer(data, "mod&projet=site&dans=docs")[1]["nom"], "mod (2)")
        self.assertEqual(self.envoyer(data, "mod&projet=site&dans=..")[0], 409)
        self.assertEqual(self.envoyer(data, "mod&projet=autre")[0], 409)

    def test_refus(self):
        self.assertEqual(self.envoyer(zip_de({"../fuite": "1"}))[0], 400)
        self.assertEqual(self.envoyer(b"pas un zip")[0], 400)
        self.assertEqual(self.envoyer(zip_de({"a": "1"}), code="0")[0], 403)
        self.depot.public = True
        self.assertEqual(self.envoyer(zip_de({"a": "1"}))[0], 409)
        self.assertFalse((self.h / "fuite").exists())
        self.assertEqual(list(self.projets.glob("*")), [])

    def test_lien_sortant_refuse(self):
        tampon = io.BytesIO()
        with zipfile.ZipFile(tampon, "w") as z:
            info = zipfile.ZipInfo("p/lien")
            info.create_system, info.external_attr = 3, 0o120777 << 16
            z.writestr(info, "/etc")
        self.assertEqual(self.envoyer(tampon.getvalue())[0], 400)


if __name__ == "__main__":
    unittest.main()
