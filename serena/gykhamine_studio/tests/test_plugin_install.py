"""Plugins en dossiers (widgets/plugin_install.py) : fichier seul, dossier, zip, anciens plugins, suppression."""
import json, sys, tempfile, unittest, zipfile
from pathlib import Path

import types
from importlib import import_module
ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT.name
sys.path.insert(0, str(ROOT.parent))
for _n, _p in ((PKG, ROOT), (PKG + ".widgets", ROOT / "widgets")):   # paquets factices : widgets/__init__.py exige GTK, ce module est pur
    _m = types.ModuleType(_n); _m.__path__ = [str(_p)]; sys.modules[_n] = _m
pi = import_module(f"{PKG}.widgets.plugin_install")

CODE = "class P:\n    pass\n"


class PluginInstallTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()); self.dest = self.tmp / "plugins"; self.dest.mkdir()
        self.src = self.tmp / "src"; self.src.mkdir()

    def test_fichier_seul_cree_son_dossier(self):
        f = self.src / "outil.py"; f.write_text(CODE)
        self.assertEqual(pi.install_sources(self.dest, [f]), ["outil"])
        self.assertTrue((self.dest / "outil" / "outil.py").is_file())
        self.assertEqual(json.loads((self.dest / "outil" / pi.MARKER).read_text())["main"], "outil.py")
        e = pi.list_entries(self.dest); self.assertEqual([pi.plugin_id(p) for p in e], ["outil"])
        self.assertEqual(pi.install_sources(self.dest, [f]), ["outil_2"])   # jamais d'écrasement

    def test_dossier_copie_tel_quel_avec_modules(self):
        d = self.src / "complexe"; (d / "lib").mkdir(parents=True)
        (d / "plugin.py").write_text(CODE); (d / "lib" / "aide.py").write_text("X = 1\n"); (d / "lib" / "__init__.py").write_text("")
        self.assertEqual(pi.install_sources(self.dest, [d]), ["complexe"])
        self.assertTrue((self.dest / "complexe" / "lib" / "aide.py").is_file())
        self.assertTrue((self.dest / "complexe" / pi.MARKER).is_file())   # marqueur créé car absent

    def test_zip_avec_dossier_racine_ou_sans(self):
        for nom, prefixe in (("a.zip", "a/"), ("b.zip", "")):
            with zipfile.ZipFile(self.tmp / nom, "w") as z:
                z.writestr(prefixe + "plugin.py", CODE); z.writestr(prefixe + "plugin.json", json.dumps({"name": "Zip"}))
        self.assertEqual(pi.install_sources(self.dest, [self.tmp / "a.zip"]), ["a"])
        self.assertEqual(pi.install_sources(self.dest, [self.tmp / "b.zip"]), ["b"])
        self.assertEqual(sorted(p.name for p in self.dest.iterdir()), ["a", "b"])   # aucun résidu d'extraction

    def test_dossier_sans_point_d_entree_evident_donne_un_plugin_par_fichier(self):
        (self.src / "x.py").write_text(CODE); (self.src / "y.py").write_text(CODE)
        self.assertEqual(sorted(pi.install_sources(self.dest, [self.src])), ["x", "y"])

    def test_rien_de_valide(self):
        (self.src / "note.txt").write_text("a")
        self.assertEqual(pi.install_sources(self.dest, [self.src / "note.txt", self.src]), [])

    def test_ancien_plugin_fichier_et_suppression(self):
        (self.dest / "vieux.py").write_text(CODE); (self.dest / "_prive.py").write_text(CODE)
        f = self.src / "neuf.py"; f.write_text(CODE); pi.install_sources(self.dest, [f])
        e = pi.list_entries(self.dest); self.assertEqual([pi.plugin_id(p) for p in e], ["neuf", "vieux"])
        for p in e: pi.remove_plugin(p)
        self.assertEqual(sorted(p.name for p in self.dest.iterdir()), ["_prive.py"])

    def test_main_hors_du_dossier_refuse(self):
        d = self.dest / "mal"; d.mkdir(); (self.dest / "dehors.py").write_text(CODE)
        (d / pi.MARKER).write_text(json.dumps({"main": "../dehors.py"}))
        self.assertIsNone(pi.entry_of(d))


if __name__ == "__main__":
    unittest.main()
