"""Certificat persistant : original dans le dossier de travail, copie restaurée.

    python3 -m unittest tests.test_certificat_ssl        (depuis le dossier PARENT du paquet)"""
import importlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
ssl_ = importlib.import_module(PKG.name + ".certificat_ssl")


def lancer(argv):
    if argv[0] == "systemctl":
        return subprocess.CompletedProcess(argv, 3, "", "")
    return subprocess.run(argv, capture_output=True, text=True)


class Certificat(unittest.TestCase):
    def test_survit_a_l_effacement_de_etc(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            orig = (t / "travail" / "server.crt", t / "travail" / "private" / "server.key")
            etc = (t / "etc" / "server.crt", t / "etc" / "private" / "server.key")
            with mock.patch.object(ssl_, "originaux", lambda: orig), mock.patch.object(ssl_, "CERT", str(etc[0])), \
                    mock.patch.object(ssl_, "CLE", str(etc[1])), mock.patch.object(ssl_, "root_silencieux", lancer):
                self.assertTrue(ssl_.assurer(lancer=lancer))
                avant = [p.read_bytes() for p in etc]
                for p in etc:
                    p.unlink()                                   # redémarrage du système live
                self.assertTrue(ssl_.installer(lancer))
                self.assertEqual([p.read_bytes() for p in etc], avant)
                self.assertFalse(ssl_.assurer(lancer=lancer))    # jamais régénéré tant qu'il est valide
                for p in orig:
                    p.unlink()
                ssl_.restaurer()                                 # ancien certificat seulement dans /etc : repris
                self.assertEqual([p.read_bytes() for p in orig], avant)

    def test_autorite_locale_stable_et_nouvelle_adresse(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            orig = (t / "travail" / "server.crt", t / "travail" / "private" / "server.key")
            etc = (t / "etc" / "server.crt", t / "etc" / "private" / "server.key")
            with mock.patch.object(ssl_, "originaux", lambda: orig), mock.patch.object(ssl_, "CERT", str(etc[0])), \
                    mock.patch.object(ssl_, "CLE", str(etc[1])), \
                    mock.patch.object(ssl_, "adresses_locales", lambda: ["192.168.1.114"]):
                self.assertTrue(ssl_.assurer(lancer=lancer))
                ac = ssl_.autorite()[0].read_bytes()
                self.assertEqual(ssl_.certificat_autorite(str(etc[0])), ac)
                verifier = ["openssl", "verify", "-x509_strict", "-purpose", "sslserver", "-CAfile", str(ssl_.autorite()[0])]
                for ip in ("192.168.1.114", "127.0.0.1"):
                    self.assertEqual(lancer([*verifier, "-verify_ip", ip, str(etc[0])]).returncode, 0)
                with mock.patch.object(ssl_, "adresses_locales", lambda: ["10.0.0.7"]):
                    self.assertTrue(ssl_.assurer(lancer=lancer))
                    self.assertFalse(ssl_.assurer(lancer=lancer))
                self.assertEqual(ssl_.autorite()[0].read_bytes(), ac)      # le téléphone n'a rien à réinstaller
                self.assertEqual(lancer([*verifier, "-verify_ip", "10.0.0.7", str(etc[0])]).returncode, 0)


if __name__ == "__main__":
    unittest.main()
