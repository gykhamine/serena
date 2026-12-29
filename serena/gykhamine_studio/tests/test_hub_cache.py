"""Cache du Serena Hub : lecture sans réseau, écriture seulement s'il y a une différence, coupures sans perte.

    python3 -m unittest tests.test_hub_cache        (depuis le dossier du paquet)"""
import importlib, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
c = importlib.import_module(PKG.name + ".hub_cache")
SRC = c.hub.OFFICIELLE


class Cache(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.desc, self.appels = "un", 0

        def fiche(n, tor, src):
            self.appels += 1
            return {"source": src, "depot": n, "nom": n, "type": "projet", "description": self.desc, "logo": b"x", "captures": []}
        for cible, nom, valeur in ((c, "ARRIERE_PLAN", False), (c.hi, "chemin_cache", lambda: Path(t.name) / "c.json"),
                                   (c.hub, "depots", lambda *a: ["a"]), (c.hub, "fiche", fiche)):
            p = mock.patch.object(cible, nom, valeur); p.start(); self.addCleanup(p.stop)
        c.depots(False, SRC)
        c.fiche("a", False, SRC)

    def test_cache_apres_redemarrage(self):
        c._memoire.clear()
        self.assertEqual(c.fiche("a", False, SRC)["logo"], b"x")
        self.assertEqual(self.appels, 1)

    def test_rien_ne_change_sans_difference(self):
        c.verifier(SRC, False)
        v, f = c.version(SRC), c._fichier(SRC, "a")
        avant = f.stat().st_mtime_ns
        c.verifier(SRC, False)
        self.assertEqual((c.version(SRC), f.stat().st_mtime_ns), (v, avant))
        self.desc = "deux"
        c.verifier(SRC, False)
        self.assertEqual(c.fiche_en_cache(SRC, "a")["description"], "deux")
        self.assertEqual(c.version(SRC), v + 1)

    def test_perte_confirmee_seulement(self):
        self.desc = ""
        for _ in range(c.CONFIRMATIONS - 1):
            c.verifier(SRC, False)
            self.assertEqual(c.fiche_en_cache(SRC, "a")["description"], "un")
        c.verifier(SRC, False)
        self.assertEqual(c.fiche_en_cache(SRC, "a")["description"], "")

    def test_source_injoignable(self):
        with mock.patch.object(c.hub, "depots", mock.Mock(side_effect=RuntimeError("coupé"))):
            with self.assertRaises(RuntimeError):
                c.verifier(SRC, False)
            self.assertEqual(c.depots(False, SRC), ["a"])


if __name__ == "__main__":
    unittest.main()
