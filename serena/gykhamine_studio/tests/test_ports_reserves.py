"""Port défini pour un serveur : refusé à tout autre.

    python3 -m unittest tests.test_ports_reserves        (depuis le dossier PARENT du paquet)"""
import importlib
import os
import sys
import unittest
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
ports = importlib.import_module(PKG.name + ".ports_reserves")
agentgy = importlib.import_module(PKG.name + ".agentgy")
blackops = importlib.import_module(PKG.name + ".blackops")


class Ports(unittest.TestCase):
    def test_reservation(self):
        cfg = {"blackops_port": 8800, "serveurs_django": [{"place": 0, "dossier": "/p/boutique", "port": 8003}]}
        self.assertEqual(ports.proprietaire(cfg, 8003), "boutique")
        self.assertEqual(ports.proprietaire(cfg, "8800"), "Black Ops")
        self.assertEqual(ports.proprietaire(cfg, 8800, "blackops_port"), "")
        self.assertEqual(ports.proprietaire(cfg, 8000), "")       # Agent GY sans port défini
        self.assertEqual(agentgy.regler(cfg, 8003)[:2], (False, "ports.reserve"))
        self.assertEqual(agentgy.regler(cfg, 8800)[2], (8800, "Black Ops"))
        self.assertTrue(agentgy.regler(cfg, 8001)[0])
        self.assertEqual(blackops.regler(cfg, 8001, False, False)[2], (8001, "Agent GY"))


if __name__ == "__main__":
    unittest.main()
