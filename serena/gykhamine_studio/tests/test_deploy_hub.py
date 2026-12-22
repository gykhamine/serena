"""Dossier deploy/ du Serena Hub ajouté à un projet (deploy_hub.py).

    python3 -m unittest tests.test_deploy_hub        (depuis le dossier PARENT du paquet)

Sans GTK ni réseau. Non couvert : le bouton de l'explorateur (GTK)."""
import importlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
dh = importlib.import_module(PKG.name + ".deploy_hub")
hub = importlib.import_module(PKG.name + ".serena_hub")


class DeployHub(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.p = Path(self._tmp.name) / "mon_projet"
        self.p.mkdir()

    def test_cree_hub_json_et_description(self):
        r = dh.creer(self.p)
        self.assertEqual(r["crees"], ["hub.json", "description.txt", "LISEZMOI.md"])
        self.assertEqual(r["presents"], [])
        meta = json.loads((self.p / "deploy" / "hub.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["nom"], "mon_projet")
        self.assertEqual(meta["type"], "projet")
        self.assertEqual(meta["logo"], "logo.png")
        self.assertEqual(meta["captures"], [])
        self.assertTrue((self.p / "deploy" / "description.txt").read_text(encoding="utf-8").strip())

    def test_lisible_par_le_hub(self):
        """Ce qui est écrit doit être exactement ce que serena_hub.fiche() sait relire (via un dépôt simulé par ce dossier)."""
        dh.creer(self.p)
        self.addCleanup(setattr, hub, "_brut", hub._brut)
        hub._brut = lambda depot, chemin, via_tor, src=None: (self.p / chemin).read_bytes() if (self.p / chemin).is_file() else None
        f = hub.fiche("mon_projet")
        self.assertEqual(f["nom"], "mon_projet")
        self.assertEqual(f["type"], "projet")
        self.assertTrue(f["description"])

    def test_n_ecrase_jamais(self):
        (self.p / "deploy").mkdir()
        (self.p / "deploy" / "hub.json").write_text('{"nom": "Mon nom"}', encoding="utf-8")
        r = dh.creer(self.p)
        self.assertEqual(r["crees"], ["description.txt", "LISEZMOI.md"])
        self.assertEqual(r["presents"], ["hub.json"])
        self.assertEqual((self.p / "deploy" / "hub.json").read_text(encoding="utf-8"), '{"nom": "Mon nom"}')

    def test_second_appel_ne_change_rien(self):
        dh.creer(self.p)
        avant = (self.p / "deploy" / "hub.json").read_text(encoding="utf-8")
        r = dh.creer(self.p)
        self.assertEqual(r["crees"], [])
        self.assertEqual((self.p / "deploy" / "hub.json").read_text(encoding="utf-8"), avant)

    def test_type_devine(self):
        for fichier, attendu in (("plugin.json", "plugin"), ("extension.json", "extension"), ("manage.py", "django"), (".gscode_gtk.json", "gtk")):
            d = Path(self._tmp.name) / fichier.replace(".", "_")
            d.mkdir()
            (d / fichier).write_text("{}", encoding="utf-8")
            self.assertEqual(dh.type_projet(d), attendu, fichier)
            self.assertIn(attendu, hub.TYPES)

    def test_gitignore_signale(self):
        (self.p / ".gitignore").write_text("*.pyc\n/deploy/\n", encoding="utf-8")
        self.assertTrue(dh.creer(self.p)["ignore"])

    def test_gitignore_sans_deploy(self):
        (self.p / ".gitignore").write_text("*.pyc\nbuild/\n", encoding="utf-8")
        self.assertFalse(dh.creer(self.p)["ignore"])

    def test_fichier_nomme_deploy(self):
        (self.p / "deploy").write_text("x", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            dh.creer(self.p)

    def test_racine_invalide(self):
        with self.assertRaises(NotADirectoryError):
            dh.creer(self.p / "absent")


if __name__ == "__main__":
    unittest.main()
