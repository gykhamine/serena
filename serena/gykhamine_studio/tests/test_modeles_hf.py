"""Installation de modèles depuis Hugging Face, sans réseau."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from .. import modeles_hf as hf

DONNEES = b"modele" * 1000


class Reponse:
    def __init__(self, code=200, corps=b""):
        self.status_code, self.corps = code, corps

    def iter_content(self, _n):
        yield self.corps

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class ModelesHF(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.racine = Path(t.name)
        hf._taches.clear()
        self.liste = [{"chemin": "a.gguf", "taille": len(DONNEES), "sha256": hashlib.sha256(DONNEES).hexdigest()}]

    def installer(self, reponse, chemin="a.gguf"):
        with mock.patch.object(hf, "fichiers", return_value=self.liste), mock.patch.object(hf, "_get", return_value=reponse):
            noms = hf.installer(self.racine, "auteur/depot", chemin, "llama", lancer=False)
            hf._telecharger(self.racine, "auteur/depot", [(self.liste[0], noms[0])], "")
        return hf.suivi()[0]

    def test_installe_et_n_ecrase_pas(self):
        self.assertEqual(self.installer(Reponse(corps=DONNEES))["etat"], "fini")
        self.assertEqual((self.racine / "llama/a.gguf").read_bytes(), DONNEES)
        with self.assertRaises(ValueError):
            self.installer(Reponse(corps=DONNEES))

    def test_reprend_le_fichier_partiel(self):
        (self.racine / "llama").mkdir()
        (self.racine / "llama/a.gguf.part").write_bytes(DONNEES[:100])
        self.assertEqual(self.installer(Reponse(206, DONNEES[100:]))["etat"], "fini")

    def test_empreinte_fausse(self):
        self.assertEqual(self.installer(Reponse(corps=b"x" * len(DONNEES)))["etat"], "echec")
        self.assertFalse((self.racine / "llama/a.gguf").exists())
        self.assertFalse((self.racine / "llama/a.gguf.part").exists())

    def test_refus(self):
        for depot in ("../x", "a/b/c", "http://ailleurs/a"):
            with self.assertRaises(ValueError):
                hf._depot(depot)
        with mock.patch.object(hf, "fichiers", return_value=self.liste), self.assertRaises(ValueError):
            hf.installer(self.racine, "a/b", "a.gguf", "..", lancer=False)

    def test_modele_decoupe(self):
        liste = [{"chemin": f"q/m-0000{i}-of-00002.gguf"} for i in (2, 1)] + [{"chemin": "autre.gguf"}]
        self.assertEqual(len(hf._avec_morceaux("q/m-00002-of-00002.gguf", liste)), 2)


if __name__ == "__main__":
    unittest.main()
