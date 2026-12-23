"""Fork du dépôt d'origine, contre une fausse API et des dépôts locaux.

    python3 -m unittest tests.test_fork        (depuis le dossier PARENT du paquet)"""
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


class Fork(unittest.TestCase):
    def test_adresses(self):
        for url in ("https://github.com/a/b.git", "git@github.com:a/b.git", "ssh://git@github.com/a/b", "https://u@github.com/a/b/"):
            self.assertEqual(gs.depot_distant(url), ("github.com", "a/b"), url)
        self.assertIsNone(gs.depot_distant("/tmp/depot.git"))

    def test_noms_choisis_ou_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            git(tmp, "init", "-q")
            git(tmp, "remote", "add", "origin", "https://github.com/autre/projet.git")
            with mock.patch.object(gs, "creer_fork", return_value=(None, "network")) as cree:
                self.assertEqual(gs.forker("git", tmp, nom="mon-fork", origine="source")[0], "err_network")
                self.assertEqual(cree.call_args.kwargs["nom"], "mon-fork")
                for nom, origine in (("a b", "upstream"), ("ok", "origin"), ("ok", "-x")):
                    self.assertEqual(gs.forker("git", tmp, nom=nom, origine=origine)[0], "nom")
                self.assertEqual(cree.call_count, 1)

    def test_origin_devient_upstream_et_le_push_va_au_fork(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Path(tmp)
            (h / "p").mkdir()
            git(h, "init", "-q", "--bare", "fork.git")
            p = h / "p"
            git(p, "init", "-q", "-b", "main")
            git(p, "-c", "user.name=a", "-c", "user.email=a@b", "commit", "-q", "--allow-empty", "-m", "1")
            git(p, "remote", "add", "origin", "https://github.com/autre/projet.git")
            fork = {"url": str(h / "fork.git"), "ssh": "", "web": "https://exemple/fork"}
            with mock.patch.object(gs, "creer_fork", return_value=(fork, "")) as cree:
                self.assertEqual(gs.forker("git", str(p)), ("ok", "https://exemple/fork"))
                self.assertEqual(gs.forker("git", str(p))[0], "deja")
            self.assertEqual(cree.call_count, 1)
            self.assertEqual(git(p, "remote", "get-url", "upstream"), "https://github.com/autre/projet.git")
            self.assertEqual(git(h / "fork.git", "rev-parse", "main"), git(p, "rev-parse", "HEAD"))
            self.assertIn("pushDefault = origin", (p / ".git" / "config").read_text())


if __name__ == "__main__":
    unittest.main()
