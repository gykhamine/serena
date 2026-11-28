"""Tests purs de ip_auto.py : python -m unittest tests_ip_auto (depuis le dossier parent du paquet, ou en exécutant ce fichier)."""
import importlib.util, os, unittest

_spec = importlib.util.spec_from_file_location("ip_auto", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ip_auto.py"))
ia = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(ia)


class IpAutoTests(unittest.TestCase):
    def test_est_auto(self):
        for v in ("", "auto", " AUTO ", None):
            self.assertTrue(ia.est_auto(v))
        for v in ("127.0.0.1", "0.0.0.0", "192.168.1.5"):
            self.assertFalse(ia.est_auto(v))

    def test_resoudre_manuel_prime(self):
        self.assertEqual(ia.resoudre("192.168.1.5", ip="10.0.0.9"), "192.168.1.5")
        self.assertEqual(ia.resoudre("", ip="10.0.0.9"), "10.0.0.9")
        self.assertEqual(ia.resoudre("auto", ip="10.0.0.9"), "10.0.0.9")

    def test_reseau_24(self):
        self.assertEqual(ia.reseau_24("192.168.1.37"), "192.168.1.0/24")
        self.assertEqual(ia.reseau_24("127.0.0.1"), "127.0.0.1")

    def test_ip_disponible_est_une_ipv4(self):
        self.assertEqual(ia.ip_disponible().count("."), 3)


if __name__ == "__main__":
    unittest.main()
