"""Tout texte présenté vient d'un catalogue fr et en : page web de Serena et gabarit mobile."""
import importlib
import json
import re
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
paquet = types.ModuleType(PKG.name + ".widgets")      # sans GTK
paquet.__path__ = [str(PKG / "widgets")]
sys.modules[PKG.name + ".widgets"] = paquet


class Textes(unittest.TestCase):
    def test_catalogues_de_la_page(self):
        textes = importlib.import_module(PKG.name + ".serveur_fichiers.reglages").TEXTES
        for langue in ("fr", "en"):
            cat = json.loads((PKG / "i18n_defaults" / f"{langue}.json").read_text(encoding="utf-8"))
            self.assertEqual([c for c in textes if not cat.get("serveur_fichiers:page_" + c)], [], langue)
        page = importlib.import_module(PKG.name + ".serveur_fichiers.page_modele")._PAGE
        self.assertEqual(sorted({c for c in re.findall(r"\bT\.(fp_(?:aj|bo|nc)_\w+)", page) if c not in textes}), [])

    def test_gabarit_mobile(self):
        creer = importlib.import_module(PKG.name + ".widgets.mobile_creator").creer
        fr, en = (json.loads((PKG / "mobile_template" / "i18n" / f"{c}.json").read_text(encoding="utf-8")) for c in ("fr", "en"))
        self.assertEqual(set(fr), set(en))
        self.assertTrue(all(fr.values()) and all(en.values()))
        with tempfile.TemporaryDirectory() as t:
            app = creer(t, "Essai")
            for code in ("fr", "en"):
                script = ("import sys,types; m=types.ModuleType('serena'); m.i18n=types.SimpleNamespace(current_language=lambda:%r); sys.modules['serena']=m\n"
                          "from textes import traduire; print(traduire(open('pages/accueil.html',encoding='utf-8').read()))" % code)
                r = subprocess.run([sys.executable, "-c", script], cwd=app, capture_output=True, text=True, check=True)
                self.assertNotIn("{{", r.stdout)
                self.assertIn(">Say hello<" if code == "en" else ">Dire bonjour<", r.stdout)


if __name__ == "__main__":
    unittest.main()
