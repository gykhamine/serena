"""Source de l'IA dans la page web : mêmes fournisseurs que le bureau, jeton jamais renvoyé ni transmis à un autre serveur."""
import re
import unittest
from pathlib import Path
from unittest import mock

from .. import database, page_modeles as pm


class SourceIA(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(database, "save_config")
        p.start()
        self.addCleanup(p.stop)

    def test_memes_fournisseurs_que_le_bureau(self):
        source = (Path(pm.__file__).parent / "widgets" / "settings_dialog.py").read_text(encoding="utf-8")
        bureau = {n: (u, m) for n, u, m in re.findall(r'"([^"]+)":\s+\("([^"]*)", "([^"]*)"\),', source)}
        self.assertEqual(bureau, pm.PRESETS_IA)

    def test_jeton(self):
        cfg = {}
        pm._configuration(cfg, {"llama_url_externe": "https://a.example/v1", "llama_cle_api": "secret"})
        pm._configuration(cfg, {"llama_url_externe": "https://a.example/v1"})
        self.assertEqual(cfg["llama_cle_api"], "secret")
        etat = pm._etat_configuration(cfg)
        self.assertTrue(etat["jeton_defini"])
        self.assertNotIn("secret", str(etat))
        pm._configuration(cfg, {"llama_url_externe": "https://b.example/v1"})
        self.assertEqual(cfg["llama_cle_api"], "")

    def test_refus_sans_rien_ecrire(self):
        for d in ({"llama_url_externe": "file:///etc"}, {"llama_url_externe": "https://u:p@a.example"},
                  {"llama_port": "0"}, {"llama_host": "-x"}, {"llama_cle_api": "a\nb"}):
            cfg = {}
            with self.subTest(d=d), self.assertRaises(ValueError):
                pm._configuration(cfg, d)
            self.assertEqual(cfg, {})


class AttenteEtat(unittest.TestCase):
    """Un seul toucher : la réponse ne part qu'une fois le serveur réellement arrêté ou démarré."""

    def attendre(self, releves, fait):
        with mock.patch.object(pm, "_releve", side_effect=releves) as r, mock.patch.object(pm.time, "sleep"):
            pm._attendre(None, "llama", fait)
        return r.call_count

    def test_arret(self):
        self.assertEqual(self.attendre([({"8080": {}}, set()), ({"8080": {}}, set()), ({}, set())], lambda p: not p), 3)

    def test_demarrage_differe(self):
        self.assertEqual(self.attendre([({}, set()), ({}, {"8083"})], lambda p: bool(p)), 2)

    def test_delai_depasse(self):
        with mock.patch.object(pm, "ATTENTE_ETAT", 0):
            self.assertEqual(self.attendre([({}, set())], lambda p: bool(p)), 1)
