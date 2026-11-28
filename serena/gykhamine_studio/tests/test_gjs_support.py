"""Tests de gjs_support, de l'autocomplétion GJS et du squelette d'extension. python -m unittest tests.test_gjs_support
Aucun GTK : les bibliothèques GObject sont simulées par le cache de gjs_support."""
import importlib, json, sys, tempfile, unittest
from pathlib import Path

_RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_RACINE.parent))
ac = importlib.import_module(_RACINE.name + ".autocomplete")
gs = importlib.import_module(_RACINE.name + ".gjs_support")


def _faux():
    gs._CACHE.clear()
    gs._CACHE["bib"] = {"Gio": ("2.0", False), "GObject": ("2.0", False), "St": ("14", True), "Zed": ("1.0", False)}
    gs._CACHE["Gio"] = {"File": {"new_for_path": "new_for_path(path:str) -> Gio.File",
                                 "load_contents": "load_contents(self, cancellable:Gio.Cancellable=None) -> bool, contents:list"},
                        "Settings": {"get_string": "get_string(self, key:str) -> str"}, "bus_get": "bus_get(bus_type:int, cancellable:Gio.Cancellable=None) -> Gio.DBusConnection", "BUS": 0}


class Gjs(unittest.TestCase):
    def setUp(self):
        _faux()

    def tearDown(self):
        gs._CACHE.clear()

    def test_noms_gobject_en_premier(self):
        self.assertEqual(gs.noms()[:3], ["GObject", "Gio", "St"])
        self.assertTrue(gs.est_prive("St"))
        self.assertFalse(gs.est_prive("Gio"))

    def test_import_gi(self):
        pre, items = ac.propose("javascript", "import GO", "", "")
        self.assertEqual(pre, "GO")
        self.assertEqual(items[0][0], "GObject")                       # GObject proposé en premier
        self.assertEqual(items[0][1], "GObject from 'gi://GObject';")

    def test_chaine_gi_et_imports_gi(self):
        for avant in ("import Gi from 'gi://G", "const {Gio} = imports.gi.G"):
            pre, items = ac.propose("javascript", avant, "", "")
            self.assertEqual(pre, "G")
            self.assertIn("Gio", [i[0] for i in items])

    def test_modules_shell(self):
        pre, items = ac.propose("javascript", "import * as M from 'resource:///org/gnome/shell/ui/ma", "", "")
        self.assertIn("ui/main.js", [i[0] for i in items])

    def test_membres_et_methodes(self):
        texte = "import Gio from 'gi://Gio';\nGio."
        pre, items = ac.propose("javascript", "Gio.", texte, "")
        noms = [i[0] for i in items]
        self.assertTrue({"File", "bus_get", "BUS"} <= set(noms))
        self.assertIn("bus_get(bus_type)", [i[1] for i in items])       # fonction : paramètres obligatoires lus, facultatifs omis
        self.assertIn("File", [i[1] for i in items])                    # classe : nom seul
        _p, meth = ac.propose("javascript", "Gio.File.new", texte + "File.new", "")
        self.assertIn("new_for_path(path)", [i[1] for i in meth])

    def test_alias_destructure(self):
        al = ac._alias_gi("const {Gio, St} = imports.gi;\nconst GLib = imports.gi.GLib;\nimport GObject from 'gi://GObject';")
        self.assertEqual(al, {"Gio": "Gio", "St": "St", "GLib": "GLib", "GObject": "GObject"})

    def test_parametres(self):
        p, r = gs.parametres("load_contents(self, cancellable:Gio.Cancellable=None, n:list[int]) -> bool, contents:list")
        self.assertEqual(p, [("cancellable", "Gio.Cancellable", "None"), ("n", "list[int]", None)])
        self.assertEqual(r, "bool, contents:list")
        self.assertEqual(gs.parametres("sans signature"), ([], ""))
        self.assertEqual(gs.parametres("f() -> None"), ([], "None"))

    def test_uuid_projet(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(gs.uuid_projet(d), "")
            Path(d, "metadata.json").write_text(json.dumps({"uuid": "a@b.c"}))
            self.assertEqual(gs.uuid_projet(d), "a@b.c")


class Squelette(unittest.TestCase):
    def test_creer(self):
        import types
        w = types.ModuleType(_RACINE.name + ".widgets"); w.__path__ = [str(_RACINE / "widgets")]   # sans widgets/__init__ (GTK)
        sys.modules.setdefault(_RACINE.name + ".widgets", w)
        gec = importlib.import_module(_RACINE.name + ".widgets.gnome_extension_creator")
        self.assertTrue(gec.uuid_valide("mon-ext@exemple.org"))
        self.assertFalse(gec.uuid_valide("sans arobase"))
        with tempfile.TemporaryDirectory() as d:
            p = gec.creer(d, "mon-ext@exemple.org", "Mon \"ext\"", "")
            self.assertEqual(sorted(x.name for x in p.iterdir()), ["extension.js", "metadata.json", "prefs.js", "stylesheet.css"])
            meta = json.loads((p / "metadata.json").read_text())
            self.assertEqual(meta["uuid"], "mon-ext@exemple.org")
            self.assertIn("export default class MonExtExtension extends Extension", (p / "extension.js").read_text())
            self.assertIn('"Mon \\"ext\\""', (p / "extension.js").read_text())   # nom échappé en JS
            with self.assertRaises(FileExistsError):
                gec.creer(d, "mon-ext@exemple.org", "Mon", "")


class ImportsJs(unittest.TestCase):
    """Noms de modules dans import … from '|' : scripts du projet ; gi:// et modules du Shell seulement si le projet est une extension."""
    def _labels(self, d, avant):
        pre, items = ac.propose("javascript", avant, "", d)
        return [i[0] for i in items if i[0].lower().startswith(pre.lower())]

    def test_projet_simple_scripts_seulement(self):
        _faux()
        with tempfile.TemporaryDirectory() as d:
            Path(d, "utils.js").write_text("x")
            Path(d, "notes.txt").write_text("x")
            self.assertEqual(self._labels(d, "import X from '"), ["utils.js"])
            self.assertEqual(self._labels(d, "import X from 'ut"), ["utils.js"])
            self.assertEqual(self._labels(d, "let s = 'bonjour"), [])

    def test_extension_ajoute_gi_et_shell(self):
        _faux()
        with tempfile.TemporaryDirectory() as d:
            Path(d, "utils.js").write_text("x")
            Path(d, "metadata.json").write_text(json.dumps({"uuid": "a@b"}))
            r = self._labels(d, "import X from '")
            self.assertIn("utils.js", r)
            self.assertIn("gi://Gio", r)
            self.assertIn("resource:///org/gnome/shell/extensions/extension.js", r)


if __name__ == "__main__":
    unittest.main()
