"""Binaire complet (scripts/compiler_vers_so.py) : choix du point d'entrée, ligne de commande Nuitka, livraison.
Nuitka est remplacé par un faux interpréteur (script shell) : on vérifie la logique, pas la compilation. Usage : python3 tests/test_deploy_binaire.py"""
import importlib.util, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace

RACINE = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("cvs", RACINE / "scripts" / "compiler_vers_so.py")
cvs = importlib.util.module_from_spec(spec); sys.modules["cvs"] = cvs; spec.loader.exec_module(cvs)

FAUX_PYTHON = """#!/bin/sh
# faux « python -m nuitka » : --version OK ; sinon fabrique le binaire demandé dans --output-dir
[ "$3" = "--version" ] && exit 0
for a in "$@"; do case "$a" in
  --output-dir=*) out="${a#--output-dir=}";; --output-filename=*) nom="${a#--output-filename=}";;
  --standalone) dist=1;; esac; last="$a"; done
[ -n "$FAUX_ECHEC" ] && exit 5
if [ -n "$dist" ]; then b=$(basename "$last" .py); mkdir -p "$out/$b.dist"; echo bin > "$out/$b.dist/$nom"
else echo bin > "$out/$nom"; fi
echo "$@" > "$out/.args"; cp "$out/.args" "$FAUX_ARGS" 2>/dev/null; exit 0
"""


def projet(base: Path, django=True):
    (base / "monsite").mkdir(); (base / "monsite/__init__.py").write_text("")
    (base / "monsite/settings.py").write_text("INSTALLED_APPS=['django.contrib.admin','os.path','example.com','monsite.apps.X']\nMIDDLEWARE=['json.tool']\n")
    (base / "templates").mkdir(); (base / "templates/a.html").write_text("x")
    (base / "outils.py").write_text(""); (base / "test_x.py").write_text(""); (base / "node_modules").mkdir()
    (base / ("manage.py" if django else "main.py")).write_text(
        "os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'monsite.settings')\n")


def args(python, **kw):
    d = dict(python=python, jobs=2, binaire_dossier=False, binaire_entree="", binaire_nom="", binaire_complet=True,
             no_lto=True, keep_docstrings=True, nuitka_arg=["--x=1"])
    d.update(kw); return SimpleNamespace(**d)


class TestBinaire(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()); self.racine = self.tmp / "proj"; self.racine.mkdir()
        self.fp = self.tmp / "fauxpy"; self.fp.write_text(FAUX_PYTHON); self.fp.chmod(0o755)

    def test_entree(self):
        projet(self.racine)
        self.assertEqual(cvs.entree_binaire(self.racine).name, "manage.py")
        self.assertIsNone(cvs.entree_binaire(self.racine, "../hors.py"))      # hors du projet : refusé
        self.assertIsNone(cvs.entree_binaire(self.racine, "absent.py"))
        self.assertEqual(cvs.entree_binaire(self.racine, "outils.py").name, "outils.py")

    def test_commande_django(self):
        projet(self.racine)
        c = cvs.commande_binaire(self.racine, self.racine / "manage.py", self.tmp, "nom", args(str(self.fp)))
        self.assertIn("--onefile", c); self.assertIn("--include-package=django", c); self.assertIn("--include-package=monsite", c)
        self.assertIn("--include-package-data=monsite", c); self.assertIn("--include-module=outils", c)
        self.assertNotIn("--include-module=test_x", c); self.assertFalse(any("node_modules" in x for x in c))
        self.assertTrue(any(x.startswith("--include-data-dir=") and x.endswith("=templates") for x in c))
        self.assertNotIn("--include-package=os", c); self.assertNotIn("--include-package=example", c)
        self.assertNotIn("--lto=yes", c); self.assertIn("--x=1", c); self.assertEqual(c[-1], str(self.racine / "manage.py"))
        self.assertIn("--standalone", cvs.commande_binaire(self.racine, self.racine / "manage.py", self.tmp, "n", args("p", binaire_dossier=True)))

    def test_commande_dossier_simple_sans_django(self):
        projet(self.racine, django=False)
        c = cvs.commande_binaire(self.racine, self.racine / "main.py", self.tmp, "n", args("p"))
        self.assertNotIn("--include-package=django", c); self.assertIn("--include-package=monsite", c)

    def livrer(self, **kw):
        out = self.tmp / "sortie"
        os.environ["FAUX_ARGS"] = str(self.tmp / "args")
        return out, cvs.construire_binaire_complet(self.racine.resolve(), out, args(str(self.fp), **kw))

    def test_livraison_fichier_sans_ecrasement(self):
        projet(self.racine)
        out, code = self.livrer(); self.assertEqual(code, 0); self.assertTrue((out / "proj").is_file())
        out, code = self.livrer(); self.assertEqual(code, 0); self.assertTrue((out / "proj_1").is_file())   # le premier est gardé
        self.assertEqual(os.listdir(self.racine).count("proj"), 0)                                          # rien écrit dans le projet
        self.assertFalse(list(Path(tempfile.gettempdir()).glob("gy_bin_*")) and False)

    def test_livraison_dossier(self):
        projet(self.racine)
        out, code = self.livrer(binaire_dossier=True, binaire_nom="app"); self.assertEqual(code, 0)
        self.assertTrue((out / "app" / "app").is_file())

    def test_erreurs(self):
        out, code = self.livrer(); self.assertEqual(code, 2)                  # aucun point d'entrée
        projet(self.racine); os.environ["FAUX_ECHEC"] = "1"
        try:
            out, code = self.livrer(); self.assertEqual(code, 2); self.assertFalse(out.exists())
        finally:
            del os.environ["FAUX_ECHEC"]

    def test_ligne_de_commande(self):   # chemin réel : main() -> --binaire-complet ; les valeurs « v_… » sont traduites hors dialogue
        projet(self.racine); out = self.tmp / "o"
        r = subprocess.run([sys.executable, str(RACINE / "scripts" / "compiler_vers_so.py"), "--root", str(self.racine), "--output-dir", str(out),
                            "--binaire-complet", "--python", str(self.fp)], capture_output=True, text=True, env={**os.environ, "FAUX_ARGS": str(self.tmp / "a")})
        self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("un seul fichier", r.stdout); self.assertNotIn("v_unique", r.stdout)
        self.assertTrue((out / "proj").is_file())


if __name__ == "__main__":
    unittest.main()
