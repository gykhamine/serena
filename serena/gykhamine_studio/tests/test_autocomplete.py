"""Tests de la logique pure de autocomplete.py. python -m unittest tests.test_autocomplete
Aucun GTK : seuls propose() (Python/C) et indent_apres() sont exercés."""
import importlib, sys, tempfile, unittest
from pathlib import Path

_RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_RACINE.parent))
ac = importlib.import_module(_RACINE.name + ".autocomplete")


def _noms(lg, avant, texte=""):
    pre, items = ac.propose(lg, avant, texte, "")
    return pre, [i[0] for i in items if i[0].lower().startswith(pre.lower())]


class IndentApres(unittest.TestCase):
    def test_python_declarations(self):
        for l in ("def f(x):", "    if a == 1:", "for i in x:", "else:", "class A(B):"):
            self.assertTrue(ac.indent_apres("python", l, ""), l)

    def test_python_non_declaration(self):
        for l in ("x = {'a':", "print(1)", "return x"):
            self.assertFalse(ac.indent_apres("python", l, ""), l)

    def test_accolades(self):
        self.assertTrue(ac.indent_apres("javascript", "function f() {", ""))
        self.assertFalse(ac.indent_apres("javascript", "function f() {", "}"))   # paire : autoclose s'en charge


class ProposePython(unittest.TestCase):
    def test_from_import_noms_simples(self):
        pre, items = ac.propose("python", "from pathlib import Pa", "", "")
        self.assertEqual(pre, "Pa")
        self.assertIn("Path", [i[1] for i in items])        # nom seul, jamais « Path() »

    def test_import_module(self):
        self.assertIn("json", _noms("python", "import js")[1])

    def test_membre_et_insertion_parametres(self):
        pre, items = ac.propose("python", "json.du", "import json\njson.du", "")
        ins = {i[0]: i for i in items}["dumps"]
        self.assertTrue(ins[1].startswith("dumps(obj"))
        self.assertEqual((ins[2], ins[3]), (len("dumps("), len(ins[1]) - len("dumps(") - 1))

    def test_parametres_nommes(self):
        self.assertIn("obj=", _noms("python", "json.dumps(ob", "import json\njson.dumps(ob")[1])


class ProposeC(unittest.TestCase):
    def test_include_systeme(self):
        self.assertIn("stdio.h", _noms("c", "#include <std")[1])


class Structures(unittest.TestCase):
    def test_python_debut_de_ligne(self):
        pre, noms = _noms("python", "    ma")
        self.assertIn("match", noms)
        self.assertEqual(_noms("python", "x = ma")[1].count("match"), 0)   # pas en milieu d'expression

    def test_expansion_indentation_et_selection(self):
        texte, cur, sel = ac._expand("def ‹nom›(args):\n\tpass", "    ", "    ")
        self.assertEqual(texte, "def nom(args):\n        pass")
        self.assertEqual((cur, sel), (4, 3))

    def test_curseur_seul(self):
        self.assertEqual(ac._expand("import ‹›", "", "    "), ("import ", 7, 0))

    def test_c_directive_et_boucle(self):
        _p, noms = _noms("c", "#inc")
        self.assertIn("#include", noms)
        self.assertIn("for", _noms("c", "  fo")[1])

    def test_c_sans_exceptions_cpp_avec(self):
        def tpl(lg, mot):
            _p, items = ac.propose(lg, "  " + mot, "", "")
            return next(i[1] for i in items if i[0] == mot)
        self.assertIn("perror", tpl("c", "try"))             # C : test du code retour, jamais « catch (…) »
        self.assertNotIn("catch", tpl("c", "try"))
        self.assertIn("catch (const std::exception", tpl("cpp", "try"))
        self.assertNotIn("namespace", _noms("c", "  names")[1])
        self.assertIn("namespace", _noms("cpp", "  names")[1])

    def test_langage_c_ou_cpp(self):
        self.assertEqual((ac._lang("c", "h"), ac._lang("cpp", "hpp"), ac._lang("cpp", None)), ("c", "cpp", "cpp"))

    def test_include_cpp_bibliotheque_standard(self):
        self.assertIn("iostream", _noms("cpp", "#include <io")[1])

    def test_js_css_html(self):
        self.assertIn("switch", _noms("javascript", "sw")[1])
        self.assertIn("@media", _noms("css", "@me")[1])


class NomsDuProjet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = Path(tempfile.mkdtemp())
        (d / "app").mkdir()
        (d / "app" / "__init__.py").write_text("")
        (d / "app" / "models.py").write_text("class Client:\n    pass\ndef creer_client(nom, age=3):\n    pass\nTVA = 20\n")
        (d / "img").mkdir()
        (d / "img" / "logo.png").write_text("x")
        (d / "util.h").write_text("#define MAX 10\ntypedef struct { int a; } Point;\nenum Couleur { ROUGE, VERT };\n")
        cls.racine = str(d)

    def _p(self, lg, avant, texte=None):
        pre, items = ac.propose(lg, avant, texte or avant, self.racine)
        return pre, {i[0]: i for i in items if i[0].lower().startswith(pre.lower())}

    def test_definitions_du_fichier_avec_parametres(self):
        t = "def calculer_total(prix, taux=2):\n    resultat_final = 1\n    x = calc"
        _p, r = self._p("python", "    x = calc", t)
        self.assertEqual(r["calculer_total"][1], "calculer_total(prix)")       # le paramètre à défaut est omis
        self.assertIn("resultat_final", self._p("python", "resu", t + "\nresu")[1])      # mot / variable du fichier

    def test_self_et_this(self):
        t = "class P:\n    def ajouter(self, a):\n        self.contenu = []\n        self."
        r = self._p("python", "        self.", t)[1]
        self.assertIn("ajouter", r)
        self.assertIn("contenu", r)
        self.assertIn("vider", self._p("javascript", "this.", "class A {\n  vider() {\n    this.")[1])

    def test_modules_du_projet(self):
        self.assertIn("app", self._p("python", "import ap")[1])
        self.assertEqual(set(self._p("python", "from app.models import ")[1]) & {"Client", "creer_client", "TVA"},
                         {"Client", "creer_client", "TVA"})
        self.assertIn("Client", self._p("python", "c = models.", "from app import models\nc = models.")[1])

    def test_fichiers_dans_les_chaines(self):
        self.assertIn("img/", self._p("python", 'f = open("im')[1])
        self.assertIn("logo.png", self._p("python", 'f = open("img/')[1])
        self.assertIn("logo.png", self._p("html", '<img src="img/')[1])
        self.assertIn("logo.png", self._p("css", "a { background: url(img/")[1])
        self.assertIn("util.h", self._p("c", '#include "ut')[1])

    def test_rien_dans_un_commentaire_ou_un_texte(self):
        self.assertEqual(self._p("python", "x = 1  # un comm")[1], {})
        self.assertEqual(self._p("python", 'x = "bonjour sty')[1], {})
        self.assertEqual(self._p("javascript", "x = 1; // un comm")[1], {})

    def test_en_tete_inclus(self):
        t = '#include "util.h"\n  '
        for nom in ("Point", "ROUGE", "MAX"):
            self.assertIn(nom, self._p("c", "  " + nom[:2], t + nom[:2])[1])

    def test_membre_de_structure(self):
        t = "struct P { int x; } *p;\np->x = 1;\n  p->"
        self.assertIn("x", self._p("c", "  p->", t)[1])


if __name__ == "__main__":
    unittest.main()


def test_arguments_appel_en_cours():
    from gscode_v34 import autocomplete as a
    T = "def calc(a, b, c=1, *, d=2): pass\ncalc("
    _p, it = a.propose("python", "calc(", T, "", T)
    assert [i[0] for i in it[:4]] == ["a=", "b=", "c=", "d="]
    T2 = "def calc(a, b, c=1, *, d=2): pass\ncalc(1, d=5, "
    _p, it = a.propose("python", "calc(1, d=5, ", T2, "", T2)
    assert [i[0] for i in it[:2]] == ["b=", "c="]


def test_arguments_js_c(monkeypatch):
    import re
    from gscode_v34 import autocomplete as a
    base = lambda av, *_: (re.search(r"(\w*)$", av).group(1), [])
    monkeypatch.setattr(a, "_propose_js", base)
    monkeypatch.setattr(a, "_propose_c", base)
    js = "function calc(a, b = 2) {}\ncalc(1, "
    _p, it = a.propose("javascript", "calc(1, ", js, "", js)
    assert it[0][0] == "b" and it[0][4].startswith("→")
    c = "int somme(int a, const char *nom);\nsomme("
    _p, it = a.propose("c", "somme(", c, "", c)
    assert [i[0] for i in it[:2]] == ["a", "nom"]
    d = "int somme(int a, const char *nom);\nint somme("
    assert a.propose("c", "int somme(", d, "", d)[1] == []


def test_zones_et_unite():
    from gscode_v34 import autocomplete as a
    t, stops = a._expand_stops(a._snip([("if", "if ‹condition›:\n\tpass")])[0][1], "    ", "    ")
    assert t == "if condition:\n        pass" and [t[d:d + n] for d, n in stops] == ["condition", "pass"]
    assert a._detecter_unite("def f():\n    return 1\nif x:\n    pass\n") == "    "
    assert a._detecter_unite("if (x) {\n\ty();\n}") == "\t"
