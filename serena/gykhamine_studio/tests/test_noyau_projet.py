"""Cellules : venv du projet importable, modules modifiés rechargés, fichiers lus depuis la racine (noyau sans IPython)."""
import importlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
carnet = importlib.import_module(PKG.name + ".serveur_fichiers.carnet")
carnet_projet = importlib.import_module(PKG.name + ".serveur_fichiers.carnet_projet")
Canal = importlib.import_module(PKG.name + ".canal").Canal


class Noyau(unittest.TestCase):
    def test_trois_pieges(self):
        with tempfile.TemporaryDirectory() as t:
            projet = Path(t) / "projet"
            projet.mkdir()
            subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(projet / "venv")], check=True)
            site = next((projet / "venv").glob("[Ll]ib*/**/site-packages"))
            (site / "paquet_du_venv.py").write_text("V = 'venv'\n")
            (projet / "outil.py").write_text("def f():\n    return 1\nX = 1\n")
            (projet / "relais.py").write_text("from outil import X\n")
            (projet / "donnees.txt").write_text("racine")
            canal = Canal(Path(t) / "canal", python=lambda r: str(projet / "venv" / "bin" / "python"))
            noyau = carnet._Simple(str(projet))
            self.addCleanup(noyau.arreter)

            def cellule(code):
                sorties = []
                avant = carnet_projet.preparer(canal, "p", str(projet), "n.ipynb")[1]
                for c in (avant, carnet_projet.copies_natives(code), code, carnet_projet.APRES_CELLULE):
                    noyau.execute(c, lambda g, v: sorties.append(v))
                return "".join(v.get("text") or "\n".join(v.get("traceback", [])) for v in sorties).strip()

            self.assertEqual(cellule("import paquet_du_venv; print(paquet_du_venv.V)"), "venv")
            self.assertEqual(cellule("import outil, relais\nfrom outil import f\nprint(f(), relais.X)"), "1 1")
            (projet / "outil.py").write_text("def f():\n    return 2\nX = 2\n")
            self.assertEqual(cellule("print(f(), outil.f(), relais.X)"), "2 2 2")
            self.assertEqual(cellule("print(open('donnees.txt').read())"), "racine")
            self.assertEqual(cellule("import pathlib; print(pathlib.Path('donnees.txt').read_text())"), "racine")
            cellule("open('sortie.txt', 'w').write('x')")
            self.assertTrue((projet / "notebook_script" / "sortie.txt").is_file())
            self.assertFalse((projet / "sortie.txt").exists())

            (projet / "data").mkdir()
            (projet / "data" / "a.csv").write_text("a")
            import sqlite3
            base = sqlite3.connect(projet / "base.db")
            base.executescript("create table t(x); insert into t values (7);")
            base.close()
            self.assertEqual(cellule("import os, glob, shutil; print(os.path.exists('donnees.txt'), os.listdir('data'))"), "True ['a.csv']")
            self.assertEqual(cellule("print('donnees.txt' in os.listdir(), glob.glob('data/*.csv'), [f for _, _, f in os.walk('data')])"),
                             "True ['data/a.csv'] [['a.csv']]")
            self.assertEqual(cellule("import sqlite3; print(sqlite3.connect('base.db').execute('select x from t').fetchone()[0])"), "7")
            cellule("os.makedirs('data/sous', exist_ok=True); open('data/r.txt', 'w').write('r'); shutil.copy('donnees.txt', 'copie.txt')")
            cellule("shutil.rmtree('data')")
            travail = projet / "notebook_script"
            self.assertTrue((travail / "copie.txt").is_file())
            self.assertFalse((travail / "data").exists())
            self.assertEqual((projet / "data" / "a.csv").read_text(), "a")      # la racine n'est jamais supprimée
            self.assertFalse((projet / "data" / "r.txt").exists())

            # un programme externe lit comme une bibliothèque native : la redirection Python ne l'atteint pas
            (projet / "data" / "n.bin").write_text("natif")
            lire = "import subprocess; print(subprocess.run(['cat', 'data/n.bin'], capture_output=True, text=True).stdout)"
            self.assertEqual(cellule(lire), "natif")
            self.assertFalse((travail / "data").exists())
            cellule("import subprocess; subprocess.run('echo plus >> data/n.bin', shell=True) if 'data/n.bin' else 0")
            self.assertEqual((projet / "data" / "n.bin").read_text(), "natif")          # original intact
            self.assertEqual((travail / "data" / "n.bin").read_text(), "natifplus\n")   # copie modifiée gardée


if __name__ == "__main__":
    unittest.main()
