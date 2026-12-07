"""Assistance Django (widgets/django_assistance.py) sur un faux projet : app complète, projet complet, idempotence, code existant intact."""
import sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "widgets"))
import django_assistance as DA

MANAGE = ("import os, sys\nfrom pathlib import Path\nos.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cfg.settings')\n"
          "d = Path(sys.argv[2]); (d / 'migrations').mkdir(parents=True); (d / 'migrations' / '__init__.py').write_text('')\n"
          "for n, c in {'__init__.py': '', 'admin.py': 'from django.contrib import admin\\n', 'models.py': 'from django.db import models\\n', "
          "'tests.py': 'from django.test import TestCase\\n\\n# Create your tests here.\\n', 'views.py': 'from django.shortcuts import render\\n', "
          "'apps.py': 'from django.apps import AppConfig\\n\\n\\nclass ShopConfig(AppConfig):\\n    name = \"shop\"\\n'}.items(): (d / n).write_text(c)\n")


class AssistanceDjangoTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(); r = Path(self._tmp.name)
        (r / "cfg").mkdir(); (r / "cfg" / "__init__.py").write_text("")
        (r / "manage.py").write_text(MANAGE)
        (r / "cfg" / "settings.py").write_text('BASE_DIR = "x"\nDEBUG = True\nINSTALLED_APPS = []\nMIDDLEWARE = []\nROOT_URLCONF = "cfg.urls"\nTEMPLATES = [{"DIRS": []}]\nDATABASES = {}\n')
        (r / "cfg" / "urls.py").write_text("urlpatterns = []\n")
        self.m, self.log, self.r = r / "manage.py", (lambda *_: None), r

    def tearDown(self): self._tmp.cleanup()

    def test_app_complete_idempotente(self):
        self.assertTrue(DA.creer_app_complete(self.m, "shop", self.log))
        self.assertTrue((self.r / "shop" / "forms.py").exists())  # app neuve, sans modèle
        (self.r / "shop" / "models.py").write_text("from django.db import models\n\nclass Item(models.Model):\n    pass\n")
        DA.completer_app(self.m, self.r / "shop", self.log)
        avant = {p: p.read_text() for p in self.r.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
        DA.completer_app(self.m, self.r / "shop", self.log)  # 2e passage : rien ne change
        self.assertEqual(avant, {p: p.read_text() for p in self.r.rglob("*") if p.is_file() and "__pycache__" not in p.parts})
        for rel in ("urls.py", "forms.py", "signals.py", "tests/test_views.py", "templates/shop/index.html"): self.assertTrue((self.r / "shop" / rel).exists(), rel)
        self.assertFalse((self.r / "shop" / "tests.py").exists())
        self.assertIn("class ItemForm", (self.r / "shop" / "forms.py").read_text())
        self.assertIn('"shop.apps.ShopConfig"', (self.r / "cfg" / "settings.py").read_text())
        self.assertIn('include("shop.urls")', (self.r / "cfg" / "urls.py").read_text())

    def test_projet_complet_garde_le_code_existant(self):
        origine = (self.r / "cfg" / "settings.py").read_text()
        DA.completer_projet(self.m, self.log)
        self.assertTrue((self.r / "templates" / "base.html").exists() and (self.r / ".gitignore").exists())
        self.assertTrue((self.r / "cfg" / "settings.py").read_text().startswith(origine))  # ajout en fin de fichier seulement


if __name__ == "__main__":
    unittest.main()
