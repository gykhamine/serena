"""Push automatique après la mise à jour depuis le serveur de fichiers.

    python3 -m unittest tests.test_push_auto        (depuis le dossier PARENT du paquet)"""
import importlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
gs = importlib.import_module(PKG.name + ".git_support")


def git(dossier, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          cwd=dossier, check=True, capture_output=True, text=True).stdout.strip()


class PushAuto(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.h = Path(tmp.name)
        self.p = self.h / "projet"
        self.p.mkdir()
        git(self.p, "init", "-q")
        git(self.p, "commit", "-q", "--allow-empty", "-m", "a")

    def test_sans_distant(self):
        self.assertEqual(gs.pousser_auto(self.p), (0, ""))

    def test_premier_push_puis_suivant(self):
        git(self.h, "init", "-q", "--bare", "distant.git")
        git(self.p, "remote", "add", "origin", str(self.h / "distant.git"))
        for message in ("b", "c"):
            git(self.p, "commit", "-q", "--allow-empty", "-m", message)
            code, sortie = gs.pousser_auto(self.p)
            self.assertEqual(code, 0, sortie)
            branche = git(self.p, "branch", "--show-current")
            self.assertEqual(git(self.h / "distant.git", "rev-parse", branche), git(self.p, "rev-parse", "HEAD"))

    def test_distant_injoignable(self):
        git(self.p, "remote", "add", "origin", str(self.h / "absent.git"))
        self.assertNotEqual(gs.pousser_auto(self.p)[0], 0)


if __name__ == "__main__":
    unittest.main()
