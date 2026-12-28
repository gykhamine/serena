"""Type de projet « application mobile »."""
import importlib, sys, tempfile, types, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
P = Path(__file__).resolve().parents[1].name
paquet = types.ModuleType(P + ".widgets")      # sans GTK : les créateurs seulement
paquet.__path__ = [str(Path(__file__).resolve().parents[1] / "widgets")]
sys.modules[P + ".widgets"] = paquet
cp, canal, types_ = (importlib.import_module(f"{P}.{m}") for m in ("creation_projets", "canal", "types_projets"))


class Mobile(unittest.TestCase):
    def test_creation(self):
        with tempfile.TemporaryDirectory() as t:
            d = cp.creer("mobile", Path(t), "Mon appli", description='Un "essai"')
            self.assertEqual(canal.scripts_projet(d), ["actions/bonjour.py", "actions/demo_serena.py", "actions/echange.py", "actions/infos.py", "actions/page.py", "actions/recuperer.py"])
            self.assertEqual(types_.type_carte(d), "mobile")
            for f in d.rglob("*.py"):
                compile(f.read_text(encoding="utf-8"), str(f), "exec")


if __name__ == "__main__":
    unittest.main()
