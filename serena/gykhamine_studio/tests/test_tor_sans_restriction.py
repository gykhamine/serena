"""Accès public : les limites ne s'appliquent pas à ce qui arrive par le service .onion.

    python3 -m unittest tests.test_tor_sans_restriction        (depuis le dossier PARENT du paquet)"""
import importlib
import os
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")


class Tor(unittest.TestCase):
    def test_memes_droits_qu_en_local(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Path(tmp)
            (h / "site").mkdir()
            (h / "site" / "a.txt").write_text("x")
            sf.exporter_projet(h / "site", h / "projets")
            depot = sf.ServeurDepot(h, 0, public=True, partages={"projets": h / "projets"}, session_unique=True)
            depot.demarrer()
            depot.onion = "http://abc.onion"      # donnée par le panneau quand Tor est prêt
            self.addCleanup(depot.arreter)

            def appel(chemin, hote, **entetes):
                req = urllib.request.Request(f"http://127.0.0.1:{depot.port}/{chemin}",
                                             data=None if chemin == "" else b"", headers={"Host": hote, **entetes})
                try:
                    with urllib.request.urlopen(req, timeout=10) as r:
                        return r.status, r.read().decode(), r.headers.get("Set-Cookie") or ""
                except urllib.error.HTTPError as e:
                    return e.code, "", ""

            self.assertNotIn('id="fp"', appel("", "exemple.org")[1])
            self.assertNotIn('id="fp"', appel("", "abc.onion")[1])     # pas encore connecté
            self.assertEqual(appel("fichiers?projet=site", "abc.onion")[0], 403)       # le code reste exigé
            statut, _t, cookie = appel("liste", "abc.onion", **{"X-Code": depot.code})
            self.assertEqual(statut, 200)
            suite = {"X-Code": depot.code, "Cookie": cookie.split(";")[0]}
            self.assertEqual(appel("fichiers?projet=site", "abc.onion", **suite)[0], 200)
            self.assertEqual(appel("fichiers?projet=site", "exemple.org", **suite)[0], 409)
            auth = appel("connexion", "abc.onion", **suite)[2].split(";")[0]
            self.assertIn('id="fp"', appel("", "abc.onion", Cookie=suite["Cookie"] + "; " + auth)[1])


if __name__ == "__main__":
    unittest.main()
