"""L'éditeur no code de la page reproduit le code ligne à ligne.

    python3 -m unittest tests.test_nocode_fidele        (depuis le dossier PARENT du paquet)"""
import importlib
import unittest
from types import SimpleNamespace
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
nc = importlib.import_module(PKG.name + ".serveur_fichiers.nocode")

FONCTION = SimpleNamespace(split_kind="py_function")   # le registre réel demande GTK


def traiter(code, op=None):
    return nc._traiter_py(FONCTION, code, op)


CODE = '''def f(a):
    """Doc
sans retrait."""
    # Couche 1 → é
    params = {
        'W1': [2.0,  -1.0],   # depuis x1

        'b1': 0,
    }

    if a:  # test
        a = 1
        # dernier
    elif a is None:
        a = 2
    else:
        a = 3
    for i in range(3): a += i
    try:
        a += 1
    except ValueError:
        pass
    finally:
        a = 0
    return params
'''


def agir(code, **op):
    return traiter(code, {"liste": [], **op})["code"]


class Fidele(unittest.TestCase):
    def test_arbre(self):
        r = traiter(CODE)
        self.assertEqual(r["code"], CODE)
        v = [x["valeur"] for x in r["arbre"]]
        self.assertEqual(v[0], '"""Doc\nsans retrait."""')
        self.assertEqual(v[1], "# Couche 1 → é")
        self.assertEqual(v[2], "params = {\n    'W1': [2.0,  -1.0],   # depuis x1\n\n    'b1': 0,\n}")

    def test_reecrire_a_l_identique_ne_change_rien(self):
        def parcourir(noeuds, liste):
            for i, n in enumerate(noeuds):
                if n["genre"] != "try":
                    self.assertEqual(agir(CODE, action="modifier", liste=liste, i=i, valeur=n["valeur"]), CODE, n)
                for l in n["listes"]:
                    parcourir(l["noeuds"], liste + [[i, l["cle"]]])
        parcourir(traiter(CODE)["arbre"], [])

    def test_seules_les_lignes_visees_changent(self):
        self.assertEqual(agir(CODE, action="modifier", i=3, valeur="a > 0"), CODE.replace("if a:  #", "if a > 0:  #"))
        self.assertEqual(agir(CODE, action="supprimer", i=1), CODE.replace("    # Couche 1 → é\n", ""))
        aller = agir(CODE, action="deplacer", i=1, sens=1)
        self.assertEqual(agir(aller, action="deplacer", i=2, sens=-1), CODE)
        ajout = agir(CODE, action="inserer", i=6, genre="leaf", valeur="print(a)")
        self.assertEqual(ajout, CODE.replace("    return params", "    print(a)\n    return params"))


if __name__ == "__main__":
    unittest.main()


class Formulaires(unittest.TestCase):
    def test_un_champ_ne_change_que_sa_portion(self):
        arbre = traiter(CODE)["arbre"]
        self.assertEqual([c["nom"] for c in arbre[2]["champs"]], ["target", "value"])
        neuf = agir(CODE, action="champ", i=2, champ="target", valeur="poids")
        self.assertEqual(neuf, CODE.replace("    params = {", "    poids = {"))
        self.assertIn("return 1", agir(CODE, action="champ", i=6, champ="value", valeur="1"))
