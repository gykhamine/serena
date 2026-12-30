"""Onglet GTK de la page : carte complète et traductions présentes."""
import importlib, json, sys, unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE.parent))
page = importlib.import_module(RACINE.name + ".serveur_fichiers.page_gtk")
reglages = importlib.import_module(RACINE.name + ".serveur_fichiers.reglages")


class Onglet(unittest.TestCase):
    def test_carte(self):
        h = page.onglet(reglages.TEXTES)
        self.assertIn('data-onglet="GTK"', h)
        self.assertNotIn("{{", h)

    def test_traductions(self):
        cles = [c for c in reglages.TEXTES if c.startswith("gtk_")]
        for langue in ("fr", "en"):
            textes = json.loads((RACINE / "i18n_defaults" / f"{langue}.json").read_text(encoding="utf-8"))
            for c in cles:
                self.assertIn("serveur_fichiers:page_" + c, textes)


if __name__ == "__main__":
    unittest.main()
