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

    def test_commande_separee(self):
        argv, dossier = pg.commande_separee(self.r, "interface/main.py")
        self.assertEqual((argv[0], argv[1], dossier), (sys.executable, str((self.r / "interface" / "main.py").resolve()), str(self.r.resolve())))
        py = self.r / ".venv" / "bin" / "python"; py.parent.mkdir(parents=True); py.write_text("")  # Python du projet prioritaire
        self.assertEqual(pg.commande_separee(self.r, "interface/main.py")[0][0], str(py.resolve().parent / "python"))
        self.assertIsNone(pg.commande_separee(self.r, "../x.py"))      # hors du projet
        self.assertIsNone(pg.commande_separee(self.r, "absent.py"))
        self.assertIsNone(pg.commande_separee(self.r, ""))

    def test_gscode_lui_meme_jamais_integre_ni_vide(self):
        self.assertTrue(pg.contient_gscode(_RACINE) and pg.contient_gscode(_RACINE.parent))
        self.assertFalse(pg.contient_gscode(self.r))
        self.assertEqual(pg.charger(_RACINE, "app/__main__.py")[2], "gscode_lui_meme")
        avant = {n for n, m in sys.modules.items() if getattr(m, "__file__", None) and str(Path(m.__file__).resolve()).startswith(str(_RACINE) + "/")}
        pg.oublier(_RACINE.parent)   # le dossier qui contient gscode : ses modules en cours d'exécution restent chargés
        self.assertTrue(avant <= set(sys.modules))
        self.assertIn(str(_RACINE.parent), sys.path)

    def test_copie_de_gscode_reconnue_et_oublier_epargne_les_dependances(self):
        copie = self.r / "gscode_autre_version"; (copie / "app").mkdir(parents=True)
        (copie / "projet_gtk.py").write_text(""); (copie / "app" / "core.py").write_text("")
        self.assertTrue(pg.contient_gscode(copie))        # la copie elle-même
        self.assertTrue(pg.contient_gscode(self.r))       # le dossier qui contient la copie
        self.assertEqual(pg.charger(copie, "projet_gtk.py")[2], "gscode_lui_meme")
        (self.r / "dep_gtk_test_x.py").write_text("X = 1\n")
        sys.path.insert(0, str(self.r.resolve())); import dep_gtk_test_x  # noqa: F401  (dépendance sous le dossier du projet)
        try:
            pg.oublier(self.r)                             # projet = dossier contenant une copie de gscode : rien n'est oublié
            self.assertIn("dep_gtk_test_x", sys.modules)
        finally:
            sys.modules.pop("dep_gtk_test_x", None); sys.path.remove(str(self.r.resolve()))


if __name__ == "__main__":
    unittest.main()
