"""Exécuter un script d'un projet et récupérer ses fichiers par le canal.

    python3 -m unittest tests.test_canal        (depuis le dossier PARENT du paquet)"""
import importlib
import json
import os
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlencode

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")
canal = importlib.import_module(PKG.name + ".canal")


class CanalRetour(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        h = Path(tmp.name).resolve()
        p = h / "site"
        (p / "auto").mkdir(parents=True)
        (p / "auto" / "outil.py").write_text("TITRE = 'ok'\n")
        (p / "auto" / "tache.py").write_text(canal.FONCTION + "\nimport sys\nfrom outil import TITRE\n"
                                             "open('res.txt','w').write(TITRE + sys.argv[1])\nenvoyer_au_canal('res.txt')\n"
                                             "envoyer_au_canal('auto')\nprint('fait')\n")
        (p / "lent.py").write_text("import time\ntime.sleep(60)\n")
        sf.exporter_projet(p, h / "projets")
        self.depot = sf.ServeurDepot(h, 0, partages={"projets": h / "projets"}, canal=canal.Canal(h / "canal"))
        self.depot.demarrer()
        self.addCleanup(self.depot.arreter)

    def appel(self, route, data=b"", code=None, **params):
        req = urllib.request.Request(f"http://127.0.0.1:{self.depot.port}/{route}?{urlencode(params)}",
                                     data=data, headers={"X-Code": code or self.depot.code})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def attendre(self, etat):
        for _ in range(100):
            e = json.loads(self.appel("canal")[1])["executions"][0]
            if e["etat"] == etat:
                return e
            time.sleep(0.1)
        self.fail(e)

    def test_executer_et_telecharger(self):
        self.assertEqual(self.appel("executer", b"-a", projet="site", chemin="auto/tache.py")[0], 200)
        e = self.attendre("reussi")
        self.assertIn("fait", e["journal"])
        fichiers = {n: url for n, _t, url in e["fichiers"]}
        self.assertEqual(sorted(fichiers), ["auto.zip", "res.txt"])
        with urllib.request.urlopen(f"http://127.0.0.1:{self.depot.port}{fichiers['res.txt']}", timeout=10) as r:
            self.assertEqual(r.read(), b"ok-a")
        with self.assertRaises(urllib.error.HTTPError):
            urllib.request.urlopen(f"http://127.0.0.1:{self.depot.port}/c?id={e['id']}&nom=res.txt&j=faux", timeout=10)
        self.appel("canal", action="supprimer", id=e["id"])
        self.assertEqual(json.loads(self.appel("canal")[1])["executions"], [])

    def test_page_a_l_adresse_de_serena(self):
        (Path(self.depot.cibles()["site"]) / "page.py").write_text(canal.FONCTION + "\nenvoyer_page('<h1>bonjour</h1>', 'Accueil')\n")
        self.appel("executer", projet="site", chemin="page.py")
        url = self.attendre("reussi")["fichiers"][0][2]
        base = f"http://127.0.0.1:{self.depot.port}"
        navigateur = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
        navigateur.open(urllib.request.Request(base + "/connexion", b"", {"X-Code": self.depot.code}), timeout=10).close()
        for adresse in (base + url + "&page=1", base + "/"):      # ouverture, puis rechargement
            with navigateur.open(adresse, timeout=10) as r:
                self.assertEqual(r.url, base + "/")
                self.assertIn(b"bonjour", r.read())

    def test_formulaire(self):
        racine = self.depot.cibles()["site"]
        (racine / "p.py").write_text("import argparse\np=argparse.ArgumentParser()\np.add_argument('nom')\n"
                                     "p.add_argument('--fort', action='store_true')\nprint(p.parse_args())\n")
        champs = json.loads(self.appel("executer", projet="site", chemin="p.py", formulaire="champs")[1])["formulaire"]["champs"]
        self.assertEqual([c["nom"] for c in champs], ["nom", "fort"])
        envoi = lambda v: self.appel("executer", json.dumps({"valeurs": v}).encode(), projet="site", chemin="p.py", formulaire="valeurs")
        self.assertEqual(envoi(["", False])[0], 422)
        self.assertEqual(envoi(["a b", True])[0], 200)
        self.assertIn("nom='a b', fort=True", self.attendre("reussi")["journal"])

    def test_hors_ligne(self):
        self.depot.git = lambda *a: (sf.HORS_LIGNE, "commit fait")
        self.assertEqual(self.appel("git", action="push", projet="site")[0], 202)
        d = self.depot.dossier / "copie"
        os.system(f"git init -q {d} && git -C {d} remote add origin http://hote.invalid/x.git")
        (d / ".git" / "serena_source").write_text("http://hote.invalid/x.git\n", encoding="utf-8")
        with self.assertRaises(RuntimeError) as e:
            sf.synchroniser_git("http://hote.invalid/x.git", "", d)
        self.assertTrue(sf.hors_ligne(e.exception), e.exception)
        self.assertTrue((d / ".git").is_dir())

    def test_arreter(self):
        self.appel("executer", projet="site", chemin="lent.py")
        self.appel("canal", action="arreter", id=self.attendre("cours")["id"])
        self.attendre("arrete")

    def test_refus(self):
        self.assertEqual(self.appel("executer", code="0" * len(self.depot.code), projet="site", chemin="lent.py")[0], 403)
        self.assertEqual(self.appel("executer", projet="site", chemin="../x.py")[0], 409)
        self.assertEqual(self.appel("canal", action="supprimer", id="..")[0], 409)
        self.depot.public = True
        self.assertEqual(self.appel("executer", projet="site", chemin="lent.py")[0], 409)


if __name__ == "__main__":
    unittest.main()
