"""Envoi de l'adresse : lancement, changement, échec retenté, désactivé.

    python3 -m unittest tests.test_annonce        (depuis le dossier du paquet)"""
import importlib, sys, unittest
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
annonce = importlib.import_module(PKG.name + ".annonce")


def jouer(urls, actif=True, pannes=0):
    partis, tour, reste = [], [0], [pannes]

    def envoi(_cfg, texte, _code):
        if reste[0]:
            reste[0] -= 1
            raise RuntimeError("réseau")
        partis.append(texte)
    annonce.suivre(lambda: {"actif": actif}, lambda: (urls[tour[0]], ""), lambda: tour[0] < len(urls),
                   envoi=envoi, pause=lambda _s: tour.__setitem__(0, tour[0] + 1))
    return partis


class Annonce(unittest.TestCase):
    def test_lancement_puis_changement(self):
        a, b = "http://192.168.1.2:8000/", "http://192.168.1.9:8000/"
        self.assertEqual(jouer(["http://127.0.0.1:8000/", a, a, b]), ["Serena\n" + a, "Serena\n" + b])

    def test_echec_retente_et_desactive(self):
        self.assertEqual(len(jouer(["http://10.0.0.2:1/"] * 4, pannes=2)), 1)
        self.assertEqual(jouer(["http://10.0.0.2:1/"], actif=False), [])


if __name__ == "__main__":
    unittest.main()
