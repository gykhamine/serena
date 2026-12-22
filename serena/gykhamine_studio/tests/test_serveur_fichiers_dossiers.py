"""Dossiers de destination du serveur de fichiers : ~ de l'utilisateur et ses téléchargements.

    python3 -m unittest tests.test_serveur_fichiers_dossiers        (depuis le dossier PARENT du paquet)"""
import importlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")


class Dossiers(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.h = Path(self._tmp.name)

    def test_user_dirs_en_francais(self):
        (self.h / ".config").mkdir()
        (self.h / ".config" / "user-dirs.dirs").write_text('XDG_DOWNLOAD_DIR="$HOME/Téléchargements"\n', encoding="utf-8")
        self.assertEqual(sf.telechargements(self.h), self.h / "Téléchargements")
        self.assertTrue((self.h / "Téléchargements").is_dir())

    def test_sans_reglage(self):
        self.assertEqual(sf.telechargements(self.h), self.h / "Downloads")

    @unittest.skipUnless(os.geteuid() == 0, "root seulement")
    def test_root_vise_l_utilisateur_et_lui_rend_le_fichier(self):
        import pwd
        self.assertEqual(sf.dossier_personnel("nobody"), Path(pwd.getpwnam("nobody").pw_dir))
        os.chown(self.h, 65534, 65534)
        f = self.h / "recu"
        f.write_text("x")
        sf.rendre_au_proprietaire(f, self.h)
        self.assertEqual(f.stat().st_uid, 65534)


if __name__ == "__main__":
    unittest.main()
