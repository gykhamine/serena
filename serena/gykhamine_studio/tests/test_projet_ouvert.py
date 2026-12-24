"""Un skill cible le dossier de travail ouvert dans Serena, par la vraie API interne."""
import importlib, os, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
canal = importlib.import_module(PKG.name + ".canal")
api_serveur = importlib.import_module(PKG.name + ".plugin_api_server")


class ProjetOuvert(unittest.TestCase):
    def test_cible_le_dossier_ouvert(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        racine = Path(tmp.name).resolve()
        app = SimpleNamespace(project_root=racine, config={}, event_bus=SimpleNamespace(emit=lambda *a: None))
        url, jeton = api_serveur.acces_interne(app)
        skill = {}
        with mock.patch.dict(os.environ, SERENA_API_URL=url, SERENA_API_TOKEN=jeton):
            exec(canal.FONCTION, skill)
            projet = skill["projet_ouvert"]()
            self.assertEqual((projet.racine, projet.nom), (racine, racine.name))
            projet.ecrire("a/b.txt", "été")
            self.assertEqual(projet.lire("a/b.txt"), "été")
            with self.assertRaises(ValueError):
                projet.chemin("../x")
            app.project_root = racine / "a" / "autre"        # l'utilisateur change de projet : plus d'écriture
            with self.assertRaises(RuntimeError):
                projet.ecrire("a/b.txt", "non")
            app.project_root = None
            with self.assertRaises(RuntimeError):
                skill["projet_ouvert"]()


if __name__ == "__main__":
    unittest.main()
