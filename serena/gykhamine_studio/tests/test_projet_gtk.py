"""Tests de projet_gtk.py (réglage permanent, détection des fenêtres GTK, chemins sûrs, arguments, oubli des modules).
python -m unittest gscode_v34.tests.test_projet_gtk — aucun GTK : la détection lit le code avec `ast`, sans l'exécuter."""
import importlib, sys, tempfile, unittest
from pathlib import Path

_RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_RACINE.parent))
pg = importlib.import_module(_RACINE.name + ".projet_gtk")

FENETRE = "import gi\nfrom gi.repository import Gtk\nclass Tableau(Gtk.Window):\n    def __init__(self, parent=None): super().__init__()\n"


class TestProjetGtk(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory(); self.r = Path(self._t.name)
        (self.r / "interface").mkdir()
        (self.r / "interface" / "main.py").write_text(FENETRE)
        (self.r / "outils.py").write_text("def f():\n    return 1\n")

    def tearDown(self):
        self._t.cleanup()

    def test_defaut_et_fichier_casse(self):
        self.assertEqual(pg.lire(self.r), {"entree": "", "auto": False, "plein_ecran": True})
        (self.r / pg.FICHIER).write_text("{pas du json")
        self.assertEqual(pg.lire(self.r)["entree"], "")  # un réglage cassé n'empêche jamais d'ouvrir le projet

    def test_ecrire_lire(self):
        self.assertIsNone(pg.ecrire(self.r, "interface/main.py", True, False))
        self.assertEqual(pg.lire(self.r), {"entree": "interface/main.py", "auto": True, "plein_ecran": False})
        self.assertFalse((self.r / (pg.FICHIER + ".tmp")).exists())

    def test_auto_sans_entree_refuse(self):
        pg.ecrire(self.r, "", True, True)
        self.assertFalse(pg.lire(self.r)["auto"])  # rien à lancer automatiquement

    def test_entree_hors_projet_ou_absente(self):
        for rel in ("../x.py", "/etc/passwd", "absent.py", "interface", "interface/main.txt", ""):
            self.assertIsNone(pg.entree_valide(self.r, rel), rel)
        self.assertEqual(pg.ecrire(self.r, "../x.py"), "entree_invalide")
        self.assertEqual(pg.ecrire(self.r, "absent.py"), "entree_invalide")
        self.assertFalse((self.r / pg.FICHIER).exists())
        autre = self.r.parent / (self.r.name + "_dehors.py"); autre.write_text(FENETRE)
        (self.r / "lien.py").symlink_to(autre)
        self.assertIsNone(pg.entree_valide(self.r, "lien.py"))  # lien symbolique vers l'extérieur
        autre.unlink()

    def test_detection(self):
        (self.r / "venv").mkdir(); (self.r / "venv" / "w.py").write_text(FENETRE)
        (self.r / "a").mkdir(); (self.r / "a" / "b").mkdir(); (self.r / "a" / "b" / "c").mkdir(); (self.r / "a" / "b" / "c" / "e").mkdir()
        (self.r / "a" / "b" / "c" / "ok.py").write_text(FENETRE); (self.r / "a" / "b" / "c" / "e" / "d.py").write_text(FENETRE)  # 3 niveaux : trouvé ; 4 : non
        (self.r / "plug.py").write_text("PLUGIN_DIALOG = object\n")
        (self.r / "_prive.py").write_text(FENETRE)
        (self.r / "casse.py").write_text("def (:\n")
        (self.r / "app.py").write_text("class A(Gtk.ApplicationWindow):\n    pass\nclass B(Adw.ApplicationWindow):\n    pass\n")
        self.assertEqual(pg.detecter(self.r), ["a/b/c/ok.py", "app.py", "interface/main.py", "plug.py"])

    def test_arguments_selon_le_constructeur(self):
        class Sans:
            def __init__(self): pass
        class Plugin:
            def __init__(self, parent=None, log_callback=None, on_open_in_editor=None): pass
        class App:
            def __init__(self, application=None): pass
        class Libre:
            def __init__(self, **kw): pass
        a = dict(parent="P", journal="J", ouvrir_editeur="E", application="A")
        self.assertEqual(pg.arguments(Sans, **a), {})
        self.assertEqual(pg.arguments(Plugin, **a), {"parent": "P", "log_callback": "J", "on_open_in_editor": "E"})
        self.assertEqual(pg.arguments(App, **a), {"application": "A"})
        self.assertEqual(set(pg.arguments(Libre, **a)), {"parent", "log_callback", "on_open_in_editor", "application"})

    def test_oublier_retire_chemin_et_modules(self):
        (self.r / "monmod_gtk_test.py").write_text("X = 1\n")
        sys.path.insert(0, str(self.r.resolve()))
        import monmod_gtk_test  # noqa: F401
        self.assertIn("monmod_gtk_test", sys.modules)
        pg.oublier(self.r)
        self.assertNotIn("monmod_gtk_test", sys.modules)
        self.assertNotIn(str(self.r.resolve()), sys.path)

    def test_charger_refuse_entree_invalide_sans_gtk(self):
        self.assertEqual(pg.charger(self.r, "../x.py"), (None, None, "entree_invalide"))


if __name__ == "__main__":
    unittest.main()
