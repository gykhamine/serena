"""Un projet avec un dossier « skill » devient une boîte de compétences."""
import importlib, sys, tempfile, time, unittest
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
canal = importlib.import_module(PKG.name + ".canal")


class BoiteProjet(unittest.TestCase):
    def test_boite(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        outils, cible = base / "outils", base / "site"
        for d in (outils / "skill", outils / "lib", outils / "venv", cible):
            d.mkdir(parents=True)
        (outils / "lib" / "aide.py").write_text("X = 'ok'\n")
        (outils / "venv" / "v.py").write_text("")
        (outils / "go.py").write_text("from lib.aide import X\nimport os\nprint(X, os.getcwd())\n")
        k = canal.Canal(base / "canal")
        k.projets = lambda: {"outils": outils, "site": cible}
        self.assertEqual(k.boites(), ["@outils"])
        k.choisir_boite("@outils")
        self.assertEqual(k.chargees(), ["@outils/go.py", "@outils/lib/aide.py"])
        (outils / "skill" / "skill.json").write_text('{"scripts": ["go.py"]}')
        self.assertEqual(k.chargees(), ["@outils/go.py"])
        for interdit in ("@outils/lib/aide.py", "@outils/../x.py", "@absent/go.py"):
            with self.assertRaises(ValueError):
                k.competence(interdit)
        with self.assertRaises(ValueError):
            k.retirer("@outils/go.py")
        k.lancer("site", cible, k.competence("@outils/go.py"))
        for _ in range(100):
            e = k.liste()[0]
            if e["etat"] != "cours":
                break
            time.sleep(.1)
        self.assertEqual((e["etat"], e["skill"], e["script"]), ("reussi", True, "🧰 @outils/go.py"), e["journal"])
        self.assertIn(f"ok {cible}", e["journal"])
        (outils / "skill" / "skill.json").write_text("{cassé")
        self.assertEqual(k.chargees(), [])


if __name__ == "__main__":
    unittest.main()
