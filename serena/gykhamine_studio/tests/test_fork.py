"""Forker un dépôt depuis son URL : clone, dépôt sur mon compte, envoi.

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
URL = "https://exemple.test/autre/projet.git"


def git(d, *a):
    return subprocess.run(["git", *a], cwd=d, check=True, capture_output=True, text=True).stdout.strip()


class Fork(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        h = self.h = Path(tmp.name)
        git(h, "init", "-q", "--bare", "-b", "main", "source.git")
        git(h, "init", "-q", "--bare", "-b", "main", "moi.git")
        git(h, "init", "-q", "-b", "main", "w")
        git(h / "w", "-c", "user.name=a", "-c", "user.email=a@b", "commit", "-q", "--allow-empty", "-m", "1")
        git(h / "w", "branch", "dev")
        git(h / "w", "tag", "v1")
        git(h / "w", "push", "-q", str(h / "source.git"), "main", "dev", "v1")
        # l'URL publique est remplacée par le dépôt local au moment du clone
        vrai = gs.run

        def local(git_, cwd, args, *a, **k):
            if args[0] == "clone":
                args = [str(h / "source.git") if x == URL else x for x in args]
            return vrai(git_, cwd, args, *a, **k)
        remplace = mock.patch.object(gs, "run", local)
        remplace.start()
        self.addCleanup(remplace.stop)
        self.mien = ({"url": str(h / "moi.git"), "ssh": "", "web": "W"}, "")

    def test_autre_hebergeur_tout_est_envoye(self):
        with mock.patch.object(gs, "create_repo", return_value=self.mien):
            cle, cible, _web = gs.forker_depuis_url("git", URL, self.h / "projects", "github.com", "mien")
        self.assertEqual(cle, "ok")
        self.assertEqual(Path(cible).name, "mien")
        self.assertEqual(set(git(self.h / "moi.git", "branch", "--format=%(refname:short)").split()), {"main", "dev"})
        self.assertEqual(git(self.h / "moi.git", "tag"), "v1")

    def test_meme_hebergeur_vrai_fork_et_echec_sans_reste(self):
        with mock.patch.object(gs, "creer_fork", return_value=(None, "auth")):
            self.assertEqual(gs.forker_depuis_url("git", URL, self.h / "projects", "exemple.test")[0], "err_auth")
        self.assertFalse((self.h / "projects" / "projet").exists())
        with mock.patch.object(gs, "creer_fork", return_value=self.mien) as fork:
            self.assertEqual(gs.forker_depuis_url("git", URL, self.h / "projects", "exemple.test")[0], "ok")
        self.assertEqual(fork.call_args.args, ("exemple.test", "autre/projet"))
        self.assertEqual(gs.forker_depuis_url("git", URL, self.h / "projects", "exemple.test")[0], "existe")

    def test_url_refusees(self):
        for url in ("/tmp/x/y.git", "file:///tmp/a/b", "ext::sh -c id/x", "--upload-pack=x:a/b", ""):
            self.assertEqual(gs.forker_depuis_url("git", url, self.h / "projects", "github.com")[0], "url", url)


if __name__ == "__main__":
    unittest.main()
