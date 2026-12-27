"""Listes en cache des modules, paquets RPM et commandes."""
import importlib, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
inv = importlib.import_module(PKG.name + ".inventaire")

DNF = "Installed packages\nbash.x86_64 5.2-1.fc43 anaconda\npython3-requests.noarch\n    2.32-1.fc43 updates\n"


class Inventaire(unittest.TestCase):
    def test_generer_et_chercher(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        vrai = inv._lancer
        with mock.patch.object(inv, "_lancer", lambda c: DNF if c[0] == "dnf" else vrai(c)):
            self.assertEqual(inv.generer(tmp.name, sys.executable), {})
        r = inv.chercher(tmp.name, "os.path")
        self.assertTrue(r["modules"]["present"])
        self.assertTrue(inv.chercher(tmp.name, "serena.inventaire")["modules"]["present"])
        self.assertTrue(inv.chercher(tmp.name, "bash")["paquets"]["present"])
        self.assertTrue(inv.chercher(tmp.name, "sh")["commandes"]["present"])
        self.assertEqual(list(inv.chercher(tmp.name, "bash", "paquets")), ["paquets"])
        self.assertFalse(inv.chercher(tmp.name, "requests")["paquets"]["present"])     # proche, pas exact
        with mock.patch.object(inv, "_lancer", side_effect=OSError("pas de dnf")):
            self.assertIn("paquets", inv.generer(tmp.name, sys.executable))
        self.assertIsNone(inv.chercher(tmp.name, "bash")["paquets"])


if __name__ == "__main__":
    unittest.main()
