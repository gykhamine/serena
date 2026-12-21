import importlib.util, pathlib, subprocess, sys, tempfile, unittest

_spec = importlib.util.spec_from_file_location("ps", pathlib.Path(__file__).parents[1] / "parametres_script.py")
ps = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(ps)


def _ecrire(code):
    f = pathlib.Path(tempfile.mkdtemp()) / "s.py"
    f.write_text(code)
    return f


class Parametres(unittest.TestCase):
    def test_argparse_bout_en_bout(self):
        f = _ecrire("import argparse\np=argparse.ArgumentParser()\np.add_argument('source')\n"
                    "p.add_argument('-n','--nombre',type=int,default=3)\np.add_argument('-v',action='store_true')\n"
                    "p.add_argument('--tag',action='append')\nprint(vars(p.parse_args()))\n")
        i = ps.analyser(f)
        args = ps.construire(i["champs"], ["mon fichier.txt", "-5", True, "a b"])
        r = subprocess.run([sys.executable, str(f), *args], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("'nombre': -5", r.stdout)
        self.assertIn("'tag': ['a', 'b']", r.stdout)

    def test_sous_commandes(self):
        f = _ecrire("import argparse\np=argparse.ArgumentParser()\ns=p.add_subparsers()\n"
                    "a=s.add_parser('ajouter')\na.add_argument('nom')\nb=s.add_parser('lister')\nb.add_argument('--tout',action='store_true')\n")
        i = ps.analyser(f)
        self.assertEqual(ps.construire(i["champs"], ["x", True], "lister"), ["lister", "--tout"])

    def test_sys_argv(self):
        i = ps.analyser(_ecrire("import sys\nnom = sys.argv[1]\nn = int(sys.argv[2])\n"))
        self.assertEqual([c["nom"] for c in i["champs"]], ["nom", "n"])
        with self.assertRaises(ValueError):
            ps.construire(i["champs"], ["", "2"])

    def test_sans_parametre(self):
        self.assertIsNone(ps.analyser(_ecrire("print(input())\n")))


if __name__ == "__main__":
    unittest.main()
