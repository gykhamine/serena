import os, sys, tempfile, time, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
canal = __import__(Path(__file__).resolve().parents[1].name + ".canal", fromlist=["x"])

SCRIPT = canal.FONCTION + '''
import subprocess, sys
p = subprocess.Popen([sys.executable, "-c", "import socket,time;s=socket.socket();s.bind(('127.0.0.1',0));s.listen();time.sleep(60)"], start_new_session=True)
etape("serveur", "fait")
'''


class Suivi(unittest.TestCase):
    def test_serveur_detache_suivi_puis_tue(self):
        base = Path(tempfile.mkdtemp())
        k = canal.Canal(base / "canal")
        k.ranger("d/s.py", SCRIPT.encode())
        ident = k.lancer("p", base, k.competence("d/s.py"))

        def attendre(condition):
            for _ in range(100):
                e = k.liste()[0]
                if condition(e):
                    return e
                time.sleep(.1)
            self.fail(str(e))

        e = attendre(lambda e: e["etat"] == "reussi" and e["ressources"] and e["ressources"]["ports"])
        self.assertEqual(e["etapes"][0]["nom"], "serveur")
        k.pause(ident)
        attendre(lambda e: e["pause"])
        k.reprendre(ident)
        attendre(lambda e: not e["pause"])
        k.arreter(ident)
        attendre(lambda e: e["ressources"] is None)


if __name__ == "__main__":
    unittest.main()
