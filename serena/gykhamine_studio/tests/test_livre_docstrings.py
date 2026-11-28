"""Livre de docstrings (livre_docstrings.py) : extraction ast + repli, dossiers ignorés, pagination, filtre, sommaire."""
import importlib.util, sys, tempfile, types, unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
# le module importe fiche_fichier en relatif : on l'expose sous un paquet factice, sans charger gscode (GTK)
pkg = types.ModuleType("gs_fake"); pkg.__path__ = [str(RACINE)]; sys.modules["gs_fake"] = pkg
for nom in ("erreurs", "fiche_fichier", "livre_docstrings"):
    spec = importlib.util.spec_from_file_location(f"gs_fake.{nom}", RACINE / f"{nom}.py")
    m = importlib.util.module_from_spec(spec); sys.modules[f"gs_fake.{nom}"] = m; spec.loader.exec_module(m)
L = sys.modules["gs_fake.livre_docstrings"]

SRC = '''"""Module de test.

Détail du module."""
import os

@deco
class A(Base):
    """Classe A."""
    def m(self, x=1):
        """Méthode m."""
        def interne():
            """Fonction interne."""
    async def am(self):
        """Asynchrone."""
    def sans_doc(self): pass

if True:
    def conditionnelle():
        """Sous un if."""
'''


class LivreTests(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory(); self.r = Path(self._t.name)

    def tearDown(self): self._t.cleanup()

    def ecrire(self, rel, texte):
        p = self.r / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(texte, "utf-8"); return p

    def test_extraction(self):
        e = L.docstrings(self.ecrire("a.py", SRC))
        self.assertEqual([(x["kind"], x["name"]) for x in e],
                         [("module", ""), ("class", "A"), ("method", "A.m"), ("function", "A.m.interne"), ("method", "A.am"), ("function", "conditionnelle")])
        cl = next(x for x in e if x["name"] == "A")
        self.assertEqual((cl["line"], cl["sig"], cl["doc"]), (7, "(Base)", "Classe A."))   # ligne du « class », pas du décorateur
        self.assertEqual(next(x for x in e if x["name"] == "A.m")["sig"], "(self, x=1)")
        self.assertTrue(e[0]["doc"].startswith("Module de test.") and "Détail" in e[0]["doc"])

    def test_repli_fichier_casse(self):
        e = L.docstrings(self.ecrire("b.py", 'def f(:\n    pass\nclass C:\n    """Doc C."""\n    def g(self):\n        """Doc g."""\n'))
        self.assertEqual([(x["kind"], x["name"], x["doc"]) for x in e], [("class", "C", "Doc C."), ("method", "C.g", "Doc g.")])
        self.assertEqual(e[0]["line"], 3)

    def test_repli_module_signature_multiligne_guillemets_simples(self):
        e = L.docstrings(self.ecrire("c.py", '#!/usr/bin/env python\n"""Doc module."""\ndef f(:\nclass K:\n    def long(self,\n             x=(1, 2),\n             y=3) -> dict[str, int]:\n        "Une ligne."\n    def court(self):\n        \'Autre.\'\n'))
        self.assertEqual([(x["kind"], x["name"], x["doc"]) for x in e],
                         [("module", "", "Doc module."), ("method", "long", "Une ligne."), ("method", "court", "Autre.")])   # K sans docstring : parent absent
        self.assertEqual(e[1]["line"], 5)

    def test_dossiers_ignores_et_gros_fichiers(self):
        self.ecrire("pkg/ok.py", '"""ok"""'); self.ecrire("__pycache__/x.py", '"""x"""'); self.ecrire(".git/y.py", '"""y"""')
        self.ecrire("monenv/pyvenv.cfg", ""); self.ecrire("monenv/lib/z.py", '"""z"""'); self.ecrire("env/vrai.py", '"""paquet nommé env"""')
        self.assertEqual(L.fichiers_python(self.r), ["env/vrai.py", "pkg/ok.py"])
        L.MAX_OCTETS, ancien = 10, L.MAX_OCTETS
        try: self.assertEqual(L.docstrings(self.ecrire("gros.py", '"""' + "x" * 50 + '"""')), [])
        finally: L.MAX_OCTETS = ancien
        L.MAX_OCTETS = 10
        try:
            ign = []; res = L.scanner(self.r, ignores=ign)
            self.assertIn("gros.py", ign); self.assertNotIn("gros.py", res)   # non lu : signalé, pas confondu avec « sans docstring »
        finally: L.MAX_OCTETS = ancien

    def test_pagination_filtre_sommaire(self):
        self.ecrire("petit.py", '"""P."""\ndef f():\n    """F."""\n')
        self.ecrire("gros.py", "".join(f'def f{i}():\n    """Doc {i}."""\n' for i in range(25)))
        self.ecrire("vide.py", "x = 1\n")
        res = L.scanner(self.r)
        self.assertEqual(sorted(res), ["gros.py", "petit.py"])   # sans docstring : absent
        pages = L.paginer(res, par_page=10)
        self.assertEqual([(p["fichier"], len(p["entrees"]), p["partie"], p["parties"]) for p in pages],
                         [("gros.py", 10, 1, 3), ("gros.py", 10, 2, 3), ("gros.py", 5, 3, 3), ("petit.py", 2, 1, 1)])
        self.assertEqual(L.sommaire(pages), [("gros.py", 0, 25), ("petit.py", 3, 2)])
        self.assertEqual([p["fichier"] for p in L.paginer(res, filtre="DOC 7")], ["gros.py"])
        self.assertEqual(sum(len(p["entrees"]) for p in L.paginer(res, filtre="gros")), 25)   # nom de fichier : tout le fichier
        self.assertEqual(L.paginer(res, filtre="introuvable"), [])
        lourd = {"a.py": [{"kind": "function", "name": f"f{i}", "line": 1, "sig": "", "doc": "x" * 5000} for i in range(10)]}
        self.assertEqual(len(L.paginer(lourd, max_car=6000)), 4)   # poids borné à 1500 + 80 : 3 par page, pas 1

    def test_annulation_et_progression(self):
        for i in range(60): self.ecrire(f"m{i:02d}.py", '"""d"""')
        vus = []
        res = L.scanner(self.r, progression=lambda a, b: vus.append((a, b)), annule=lambda: len(vus) >= 2)
        self.assertEqual(vus, [(1, 60), (26, 60)]); self.assertEqual(len(res), 26)


if __name__ == "__main__":
    unittest.main()
