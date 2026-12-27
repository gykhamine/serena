"""Onglet « Serveurs Django » : plusieurs serveurs, plusieurs sources, plusieurs ports (faux manage.py).

    python3 -m unittest tests.test_serveurs_django        (depuis le dossier PARENT du paquet)"""
import importlib
import os
import socket
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sd = importlib.import_module(PKG.name + ".serveurs_django")

MANAGE = """import sys, http.server
if sys.argv[1] == "runserver":
    hote, port = sys.argv[-1].rsplit(":", 1)
    http.server.ThreadingHTTPServer((hote, int(port)), http.server.SimpleHTTPRequestHandler).serve_forever()
"""


def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def ecoute(p):
    for _ in range(100):
        try:
            socket.create_connection(("127.0.0.1", p), 0.2).close()
            return True
        except OSError:
            time.sleep(0.05)
    return False


class Serveurs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        racine = Path(tmp.name)
        self.projets = []
        for nom in ("boutique", "blog"):
            (racine / nom).mkdir()
            (racine / nom / "manage.py").write_text(MANAGE)
            self.projets.append(racine / nom)
        for cible, valeur in (("work_subdir", lambda *_: racine), ("save_config", lambda c: None)):
            p = mock.patch.object(sd, cible, valeur)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(sd.venv_projet, "python_projet", lambda *_: sys.executable)
        p.start()
        self.addCleanup(p.stop)
        self.cfg = {}
        self.addCleanup(lambda: [sd.Instance(e["place"], self.cfg).arreter() for e in sd.liste(self.cfg)])

    def test_plusieurs_sources_et_ports(self):
        ports = [port(), port(), port()]
        for dossier, p in zip((*self.projets, self.projets[0]), ports):      # « boutique » deux fois
            self.assertTrue(sd.ajouter(self.cfg, dossier, p)[0])
        serveurs = [sd.Instance(i, self.cfg) for i in range(3)]
        for s, p in zip(serveurs, ports):
            self.assertTrue(s.lancer(self.cfg)[0])
            self.assertTrue(ecoute(p))
        self.assertTrue(serveurs[0].arreter()[0])
        self.assertEqual([s.en_marche() for s in serveurs], [False, True, True])
        self.assertTrue(serveurs[1].redemarrer(self.cfg)[0])
        self.assertTrue(ecoute(ports[1]))
        self.assertTrue(sd.retirer(self.cfg, 1)[0])
        self.assertEqual([e["place"] for e in sd.liste(self.cfg)], [0, 2])
        self.assertFalse(sd.Instance(1, self.cfg).en_marche())

    def test_ports(self):
        a, b = port(), port()
        self.assertTrue(sd.ajouter(self.cfg, self.projets[0], a)[0])
        self.assertEqual(sd.ajouter(self.cfg, self.projets[1], a)[1], sd.P + "port_pris")
        self.assertEqual(sd.ajouter(self.cfg, self.projets[1], 70000)[1], sd.P + "port_invalide")
        s = sd.Instance(0, self.cfg)
        self.assertTrue(s.lancer(self.cfg)[0])
        self.assertEqual(s.regler(self.cfg, b)[1], sd.P + "arreter_avant")
        self.assertTrue(s.regler(self.cfg, a, ouvert=True)[0])
        self.assertTrue(sd.entree(self.cfg, 0)["ouvert"])

    def test_pas_un_projet_django_et_limite(self):
        self.assertFalse(sd.ajouter(self.cfg, self.projets[0].parent / "absent")[0])
        for _ in range(sd.PLACES):
            self.assertTrue(sd.ajouter(self.cfg, self.projets[0])[0])
        self.assertEqual(sd.ajouter(self.cfg, self.projets[0])[1], sd.P + "plein")

    def test_relais_un_par_place(self):
        relais = importlib.import_module(PKG.name + ".serveur_fichiers.relais")
        self.assertEqual(sum(n.startswith("django") for n in relais.DECALAGE), sd.PLACES)


if __name__ == "__main__":
    unittest.main()
