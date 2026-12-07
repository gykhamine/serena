"""Chaque module se charge seul (sans avoir importé config avant) : un cycle d'import ne doit pas dépendre de l'ordre."""
import subprocess, sys, unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


class ImportsIsoles(unittest.TestCase):
    def test_modules_a_cycle_potentiel(self):
        for m in ("i18n", "async_utils", "block_devices", "config", "erreurs"):
            r = subprocess.run([sys.executable, "-c", f"import {RACINE.name}.{m}"], cwd=RACINE.parent, capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, f"{m} : {r.stderr[-400:]}")


if __name__ == "__main__":
    unittest.main()
