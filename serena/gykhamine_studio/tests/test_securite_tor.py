"""Tor : blocage séparé et temporaire, faux Host, Git et torrc.

    python3 -m unittest tests.test_securite_tor        (depuis le dossier PARENT du paquet)"""
import importlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")
acces = importlib.import_module(PKG.name + ".serveur_fichiers.requete_acces")
remote_fetch = importlib.import_module(PKG.name + ".remote_fetch")


class Blocage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.depot = sf.ServeurDepot(Path(tmp.name), 0, public=True)
        self.depot.demarrer()
        self.addCleanup(self.depot.arreter)
        self.depot.onion = "http://abc.onion"

    def statut(self, code, hote="abc.onion", **entetes):
        req = urllib.request.Request(f"http://127.0.0.1:{self.depot.port}/liste", data=b"",
                                     headers={"Host": hote, "X-Code": code, **entetes})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    def test_tor_ne_bloque_pas_le_local_et_expire(self):
        with mock.patch.object(acces, "_uids_serveur", return_value=set()):     # visiteur : autre compte (Tor)
            for _ in range(12):
                self.statut("faux", "localhost")
            self.assertNotEqual(self.statut(self.depot.code), 200)
        self.assertEqual(self.statut(self.depot.code, "127.0.0.1"), 200)        # le propriétaire passe
        self.depot.essais_relais[:] = [h - 3600 for h in self.depot.essais_relais]
        with mock.patch.object(acces, "_uids_serveur", return_value=set()):
            self.assertEqual(self.statut(self.depot.code), 200)

    def test_faux_host_onion(self):
        def restreint(hote, **e):
            h = mock.Mock(client_address=("127.0.0.1", 1), headers={"Host": hote, **e})
            h.server.depot = self.depot
            h._boucle = lambda: True
            return not acces._Acces._par_tor(h)
        self.assertFalse(restreint("abc.onion"))
        self.assertTrue(restreint("faux.onion"))
        self.assertTrue(restreint("abc.onion", **{"X-Forwarded-For": "203.0.113.5"}))


@unittest.skipUnless(shutil.which("git"), "git absent")
class Git(unittest.TestCase):
    def test_rien_hors_tor(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(remote_fetch, "system_tor_socks_available", return_value=True):
            env = {**os.environ, "HOME": tmp, "XDG_CONFIG_HOME": tmp, "GIT_CONFIG_NOSYSTEM": "1"}
            for url in ("git@exemple.org:a/b.git", "ssh://exemple.org/b", "git://exemple.org/b"):
                with self.assertRaises(RuntimeError):
                    remote_fetch.git_tor("git", url, env)
            # url.insteadOf qui réécrit https en ssh : refusé par git lui-même
            Path(tmp, ".gitconfig").write_text('[url "ssh://git@exemple.org/"]\n insteadOf = https://exemple.org/\n')
            args, e = remote_fetch.git_tor("git", "https://exemple.org/b.git", env)
            r = subprocess.run(["git", *args, "clone", "https://exemple.org/b.git", tmp + "/c"], env=e, capture_output=True, text=True)
            self.assertIn("transport 'ssh' not allowed", r.stderr)
            Path(tmp, ".gitconfig").write_text('[http "https://exemple.org"]\n proxy = http://autre:1\n')
            with self.assertRaises(RuntimeError):
                remote_fetch.git_tor("git", "https://exemple.org/b.git", env)


if __name__ == "__main__":
    unittest.main()
