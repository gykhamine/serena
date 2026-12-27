"""Mise à jour forcée : drapeau .use/maj_auto, échéance, refus sans autorisation ou avec du travail local.

    python3 -m unittest tests.test_maj_auto        (depuis le dossier PARENT du paquet)"""
import importlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
auto = importlib.import_module(PKG.name + ".maj_auto")
veille = importlib.import_module(PKG.name + ".serena_veille")


def git(d, *a):
    subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)


def serena(d: Path, version: str):
    (d / "app").mkdir(parents=True, exist_ok=True)
    for f in ("app/core.py", "config.py", "serena_update.py", "__init__.py"):
        (d / f).write_text(f"V = {version!r}\n")


class MajAuto(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.depot, self.cible = Path(tmp.name) / "depot", Path(tmp.name) / "installe"
        serena(self.depot, "2")
        serena(self.cible, "1")
        git(self.depot, "init", "-q")
        # github_source n'accepte qu'une adresse distante : le dépôt local la remplace
        maj = veille.maj
        for objet, nom, faux in ((veille, "tete_distante", self.tete), (maj, "_cloner", lambda u, b, d: shutil.copytree(self.depot, d))):
            self.addCleanup(setattr, objet, nom, getattr(objet, nom))
            setattr(objet, nom, faux)

    def tete(self, *_):
        return subprocess.check_output(["git", "-C", str(self.depot), "rev-parse", "HEAD"], text=True).strip()

    def publier(self, oui):
        auto.regler(self.depot, oui)
        git(self.depot, "add", "-A")
        git(self.depot, "commit", "-qm", "v", "--allow-empty")

    def lancer(self):
        cfg = {"serena_update_source": "git", "serena_update_repo": "gykhamine/serena", "serena_update_cible": str(self.cible)}
        app = type("A", (), {"config": cfg})()
        self.forces, self.vus = [], []
        v = veille.Veille(app, self.vus.append, self.forces.append)
        v._retenir = lambda ecrits: None
        v.delai = 0
        v._tour()
        v._tour()
        return v

    def test_drapeau_cree_a_false(self):
        self.assertEqual(auto.preparer(self.depot), self.depot)
        self.assertEqual((self.depot / auto.DRAPEAU).read_text(), "false\n")
        self.assertIsNone(auto.preparer(self.cible / "app"))

    def test_true_installe(self):
        self.publier(True)
        self.lancer()
        self.assertEqual(self.forces, [self.cible])
        self.assertIn("2", (self.cible / "config.py").read_text())

    def test_false_propose_seulement(self):
        self.publier(False)
        self.lancer()
        self.assertEqual(len(self.vus), 1)
        self.assertFalse(self.forces)
        self.assertIn("1", (self.cible / "config.py").read_text())

    def test_travail_local_preserve(self):
        self.publier(True)
        git(self.cible, "init", "-q")
        git(self.cible, "add", "-A")
        git(self.cible, "commit", "-qm", "base")
        (self.cible / "config.py").write_text("mon travail\n")
        self.lancer()
        self.assertFalse(self.forces)
        self.assertEqual((self.cible / "config.py").read_text(), "mon travail\n")


if __name__ == "__main__":
    unittest.main()
