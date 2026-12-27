"""Indicateur secteur / batterie des statuts (faux /sys).

    python3 -m unittest tests.test_alimentation        (depuis le dossier PARENT du paquet)"""
import importlib
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
es = importlib.import_module(PKG.name + ".etat_systeme")


class Alimentation(unittest.TestCase):
    def lire(self, **supplies):
        with tempfile.TemporaryDirectory() as t:
            for nom, champs in supplies.items():
                d = Path(t) / "class/power_supply" / nom
                d.mkdir(parents=True)
                for k, v in champs.items():
                    (d / k).write_text(v + "\n")
            with mock.patch.object(es, "SYS", Path(t)):
                return es.alimentation()

    def test_cas(self):
        bat = lambda etat: {"type": "Battery", "capacity": "60", "status": etat}
        prise = lambda v: {"type": "Mains", "online": v}
        self.assertEqual(self.lire(), {"secteur": True, "pourcent": None, "etat": ""})      # ordinateur de bureau
        self.assertEqual(self.lire(BAT0=bat("Charging"), AC=prise("1")), {"secteur": True, "pourcent": 60, "etat": "charge"})
        self.assertEqual(self.lire(BAT0=bat("Not charging"), AC=prise("1")), {"secteur": True, "pourcent": 60, "etat": ""})
        self.assertEqual(self.lire(BAT0=bat("Discharging"), AC=prise("0")), {"secteur": False, "pourcent": 60, "etat": ""})
        self.assertFalse(self.lire(BAT0=bat("Discharging"))["secteur"])

    def test_dans_etat_du_serveur(self):
        textes = {c: c for c in es.CLES_SYSTEME}
        with mock.patch.object(es, "texte_alimentation", return_value="SUR BATTERIE"):
            cartes = es.rapport(textes, 0.01)["cartes"]
        self.assertEqual(cartes[0]["lignes"][0]["nom"], "SUR BATTERIE")


if __name__ == "__main__":
    unittest.main()
