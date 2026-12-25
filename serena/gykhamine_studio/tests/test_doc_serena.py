"""Documentation du module serena : référence complète et exemples du guide vérifiés contre le pont."""
import importlib, json, sys, types, unittest
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PKG.parent), str(PKG / "pont")]
doc = importlib.import_module(PKG.name + ".doc_serena")
serveur = importlib.import_module(PKG.name + ".pont_serveur")
import serena


class DocSerena(unittest.TestCase):
    def test_reference(self):
        texte = doc.complet("fr")
        for m in doc.modules():
            self.assertIn(f"## serena.{m}\n", texte + "\n")
        self.assertIn("serena.canal.scripts_projet(racine", doc.fiche("canal"))
        with self.assertRaises(ValueError):
            doc.fiche("../x")

    def test_guide(self):
        app = types.SimpleNamespace(project_root=PKG, config={"a": 1})
        ancien = serena._envoyer
        self.addCleanup(setattr, serena, "_envoyer", ancien)
        serena._envoyer = lambda d: serena._decoder(serveur.executer(app, json.loads(json.dumps(d, default=serena._encoder))))
        racine = serena.app.project_root.lire()
        self.assertEqual((racine.as_posix(), racine.name.lire()), (PKG.as_posix(), PKG.name))
        self.assertTrue(racine.joinpath("pont").joinpath("serena.py").is_file())
        self.assertEqual(serena.app.config.lire(), {"a": 1})
        serena.app.config.update({"b": 2})
        self.assertEqual(app.config["b"], 2)
        with self.assertRaises(TypeError):
            serena.app.config.update(serena.app.config)


if __name__ == "__main__":
    unittest.main()
