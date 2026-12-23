"""« Créer le dépôt distant » sans interface (bouton Git de la page), contre une fausse API et un dépôt local.

    python3 -m unittest tests.test_publier_depot        (depuis le dossier PARENT du paquet)"""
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


class Publier(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        h = Path(tmp.name)
        self.projet, self.distant = h / "p", h / "d.git"
        self.projet.mkdir()
        (self.projet / "a.py").write_text("x = 1\n")
        subprocess.run(["git", "init", "--bare", "-q", "-b", "main", str(self.distant)], check=True)
        env = mock.patch.dict(os.environ, {"HOME": str(h), "GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@b",
                                           "GIT_COMMITTER_NAME": "a", "GIT_COMMITTER_EMAIL": "a@b"})
        env.start()
        self.addCleanup(env.stop)

    def publier(self, reponse=None):
        reponse = reponse or ({"url": str(self.distant), "web": "https://exemple/p", "ssh": "", "kind": "github"}, "")
        with mock.patch.object(gs, "create_repo", return_value=reponse) as cree:
            return gs.publier("git", str(self.projet), "github.com", "p"), cree.called

    def test_sans_git_contenu_envoye_sans_les_prives(self):
        for nom in (".env", "secret.txt", "cle.pem"):
            (self.projet / nom).write_text("S")
        (self.projet / "serena_excludes.txt").write_text("secret.txt\n")
        self.assertEqual(self.publier()[0][0], "ok_envoye")
        envoyes = subprocess.run(["git", "ls-tree", "-r", "--name-only", "HEAD"], cwd=self.distant,
                                 capture_output=True, text=True, check=True).stdout.split()
        self.assertEqual(envoyes, ["a.py"])
        self.assertEqual((self.projet / ".env").read_text(), "S")

    def test_dossier_vide_seulement_relie(self):
        (self.projet / "a.py").unlink()
        self.assertEqual(self.publier()[0][0], "ok_relie")

    def test_deja_relie_rien_n_est_cree(self):
        self.publier()
        (cle, _web, _d), cree = self.publier()
        self.assertEqual((cle, cree), ("lie", False))

    def test_refus_de_l_hebergeur(self):
        self.assertEqual(self.publier((None, "exists"))[0][0], "err_exists")
        self.assertFalse((self.projet / ".git").exists())


if __name__ == "__main__":
    unittest.main()
