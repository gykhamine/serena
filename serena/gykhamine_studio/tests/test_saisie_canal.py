"""Questions posées par un script en cours d'exécution."""
import importlib, json, sys, tempfile, time, unittest, urllib.request
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
paquet = Path(__file__).resolve().parents[1].name
sf = importlib.import_module(paquet + ".serveur_fichiers")
canal = importlib.import_module(paquet + ".canal")

SCRIPT = '''import getpass
a = input("Continuer ? (o/n) ")
b = input("Chemin du fichier : ")
c = getpass.getpass("Mot de passe : ")
print("FIN", a, open(b).read(), len(c))
'''


class Saisie(unittest.TestCase):
    def test_enchainement(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        h = Path(t.name)
        projet = h / "projets" / "site"
        projet.mkdir(parents=True)
        (projet / "q.py").write_text(SCRIPT)
        k = canal.Canal(h / "canal")
        s = sf.ServeurDepot(h, 0, projets=h / "projets", canal=k)
        s.cibles = lambda: {"site": projet}
        s.demarrer()
        self.addCleanup(s.arreter)

        def appel(data=b"", **q):
            r = urllib.request.Request(f"http://127.0.0.1:{s.port}/canal?{urlencode(q)}", data=data, headers={"X-Code": s.code})
            with urllib.request.urlopen(r, timeout=10) as x:
                return json.load(x)

        ident = k.lancer("site", projet, projet / "q.py")

        def question():
            for _ in range(100):
                e = k.liste()[0]
                if "demande" in e:
                    return e["demande"]
                time.sleep(0.05)
            self.fail(k.liste()[0]["journal"])

        q = question()
        self.assertEqual((q["genre"], q["oui"]), ("oui_non", "o"))
        appel(b"o", action="repondre", id=ident, n=q["n"])
        q = question()
        self.assertEqual(q["genre"], "chemin")
        self.assertIn("q.py", appel(action="arbre", projet="site")["fichiers"])
        chemin = appel(b"contenu", action="envoyer", projet="site", nom="../x.txt")["chemin"]
        appel(chemin.encode(), action="repondre", id=ident, n=q["n"])
        q = question()
        self.assertTrue(q["secret"])
        appel(b"abc", action="repondre", id=ident, n=q["n"])
        for _ in range(100):
            e = k.liste()[0]
            if e["etat"] != "cours":
                break
            time.sleep(0.05)
        self.assertIn("FIN o contenu 3", e["journal"])
        self.assertNotIn("abc", e["journal"])


if __name__ == "__main__":
    unittest.main()
