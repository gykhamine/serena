"""Création et bascule de branches, avec envoi vers un dépôt distant local.

    python3 -m unittest tests.test_branches        (depuis le dossier PARENT du paquet)"""
import importlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
gs = importlib.import_module(PKG.name + ".git_support")


def git(d, *a):
    return subprocess.run(["git", *a], cwd=d, check=True, capture_output=True, text=True).stdout.strip()


class Branches(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        h = Path(tmp.name)
        env = mock.patch.dict(os.environ, {"HOME": str(h), "GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@b",
                                           "GIT_COMMITTER_NAME": "a", "GIT_COMMITTER_EMAIL": "a@b"})
        env.start()
        self.addCleanup(env.stop)
        self.p, self.d = h / "p", h / "d.git"
        self.p.mkdir()
        git(h, "init", "-q", "--bare", "-b", "main", "d.git")
        git(self.p, "init", "-q", "-b", "main")
        (self.p / "a").write_text("v1")
        git(self.p, "add", "a")
        git(self.p, "commit", "-qm", "1")
        git(self.p, "remote", "add", "origin", str(self.d))

    def test_creer_publie_puis_deux_versions(self):
        code, _cle, sortie = gs.basculer("git", str(self.p), "v2", creer=True)
        self.assertEqual(code, 0, sortie)
        self.assertIn("v2", git(self.d, "branch", "--format=%(refname:short)").split())
        (self.p / "a").write_text("v2")
        self.assertEqual(gs.basculer("git", str(self.p), "main")[1], "git_modifie")
        git(self.p, "commit", "-qam", "2")
        self.assertEqual(gs.basculer("git", str(self.p), "main")[0], 0)
        self.assertEqual((self.p / "a").read_text(), "v1")
        self.assertEqual(gs.basculer("git", str(self.p), "v2")[0], 0)
        self.assertEqual((self.p / "a").read_text(), "v2")

    def test_noms_refuses(self):
        for nom, creer in (("-f", False), ("absente", False), ("a b", True), ("", True)):
            self.assertEqual(gs.basculer("git", str(self.p), nom, creer)[1], "git_branche_invalide", nom)


if __name__ == "__main__":
    unittest.main()
