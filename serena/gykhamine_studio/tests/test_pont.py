"""Pont « import serena » : appel, lecture, références, module, erreurs.

    python3 -m unittest tests.test_pont        (depuis le dossier du paquet)"""
import importlib, json, os, subprocess, sys, threading, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
ps = importlib.import_module(PKG.name + ".pont_serveur")

SCRIPT = """
import serena
assert serena.panneau.ajouter(2, b=3) == 5
assert serena.app.nom.lire() == "essai"
o = serena.panneau.objet()
assert serena.panneau.nom_de(o) == "Chose"
assert "ajouter" in serena.panneau.liste()
assert serena.types_projets.TYPES.lire()
assert isinstance(serena.Pont("module:etat_session", ("lire",))(), dict)
serena.app.nom = "autre"
assert serena.app.nom.lire() == "autre"
assert serena.app.__class__ is serena.Pont
assert serena.attr(serena.app, "__class__").__name__.lire() == "SimpleNamespace"
assert serena.panneau.appliquer(lambda x: x * serena.panneau.ajouter(1, 1), (3,)) == 6
assert serena.module("os.path").basename("/a/b") == "b"
recus = []
serena.panneau.abonner(lambda v: (recus.append(v), serena.arreter()))
serena.panneau.emettre((1, b"x"))
serena.attendre(10)
assert recus == [(1, b"x")], recus
try:
    serena.panneau.sortir()
except RuntimeError as e:
    print("OK", e)
"""


class Chose:
    pass


class Pont(unittest.TestCase):
    def test_script(self):
        abonnes = []
        panneau = SimpleNamespace(ajouter=lambda a, b: a + b, objet=Chose, nom_de=lambda o: type(o).__name__, sortir=lambda: sys.exit("non"),
                                  appliquer=lambda f, v: f(*v), abonner=lambda f: abonnes.append(f),
                                  emettre=lambda v: threading.Timer(0.3, abonnes[0], [v]).start())
        app = SimpleNamespace(nom="essai", control_panel=panneau)

        class H(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_POST(self):
                d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                try:
                    code, r = 200, ps.sur_boucle(app, d, lambda f: threading.Thread(target=f).start())
                except RuntimeError as e:
                    code, r = 500, {"error": str(e)}
                self.send_response(code); self.end_headers(); self.wfile.write(json.dumps(r).encode())
        s = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close); self.addCleanup(s.shutdown)
        env = dict(os.environ, PYTHONPATH=str(PKG / "pont"), SERENA_API_URL=f"http://127.0.0.1:{s.server_address[1]}", SERENA_API_TOKEN="x")
        r = subprocess.run([sys.executable, "-c", SCRIPT], env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("OK", r.stdout)


if __name__ == "__main__":
    unittest.main()
