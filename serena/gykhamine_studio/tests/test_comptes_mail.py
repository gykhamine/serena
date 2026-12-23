"""Comptes mail du profil (comptes_mail.py), sans GTK.

    python3 -m unittest tests.test_comptes_mail"""
import importlib
import tempfile
import unittest

from tests.test_push_auto import PKG

cm = importlib.import_module(PKG.name + ".comptes_mail")


class Comptes(unittest.TestCase):
    def test_plusieurs_comptes(self):
        with tempfile.TemporaryDirectory() as d:
            a = cm.ajouter(d, "google", "a@gmail.com", "s1")
            cm.ajouter(d, "google", "b@gmail.com", "s2")
            cm.ajouter(d, "autre", "c@exemple.org", "s3", "mail.exemple.org")
            self.assertEqual([c["session"] for c in cm.lister(d)], ["s1", "s2", "s3"])
            self.assertEqual(cm.lister(d)[2]["url"], "https://mail.exemple.org")
            for saisie in (("google", "a@gmail.com", "s"), ("google", "pas-une-adresse", "s"), ("autre", "d@e.fr", "s", "http://x.org/mail")):
                with self.assertRaises(ValueError):
                    cm.ajouter(d, *saisie)
            cm.retirer(d, a["id"])
            self.assertEqual(len(cm.lister(d)), 2)


if __name__ == "__main__":
    unittest.main()
