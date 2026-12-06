"""Tests du cœur (sans GTK) : python3 -m unittest discover tests   (depuis la racine du plugin)."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from @PKG@ import content, i18n  # noqa: E402
from @PKG@.api import AddonAPI  # noqa: E402
from @PKG@.autopilot import Autopilot  # noqa: E402
from @PKG@.physics import Vehicle, VehicleSpec  # noqa: E402
from @PKG@.simulation import Controls, Simulation  # noqa: E402
from @PKG@.telemetry import Recorder, format_time  # noqa: E402
from @PKG@.track import Track  # noqa: E402


class TestPhysique(unittest.TestCase):
    def test_accelere_puis_freine(self):
        v = Vehicle(VehicleSpec(id="t"))
        for _ in range(300):
            v.step(1 / 60, 1.0, 0.0, 0.0)
        self.assertGreater(v.kmh, 80)
        for _ in range(900):
            v.step(1 / 60, 0.0, 1.0, 0.0)
        self.assertLess(v.speed, 0.5)   # arrêté, puis marche arrière douce tant que le frein reste appuyé

    def test_virage_a_droite(self):
        v = Vehicle(VehicleSpec(id="t"))
        v.speed = 12.0
        for _ in range(60):
            v.step(1 / 60, 0.3, 0.0, 1.0)
        self.assertGreater(v.heading, 0.1)   # cap croissant = vers la droite


class TestContenu(unittest.TestCase):
    def test_vehicules_et_circuits(self):
        self.assertGreaterEqual(len(content.load_vehicles()), 3)
        for spec in content.load_tracks():
            tr = Track(spec)
            self.assertGreater(tr.length, 200)
            i, d, lat = tr.nearest(*tr.center[10])
            self.assertEqual(i, 10)
            self.assertAlmostEqual(d, 0.0, places=6)


class TestSimulation(unittest.TestCase):
    def test_pilote_automatique_boucle_un_tour(self):
        for tspec in content.load_tracks():
            sim = Simulation(content.load_vehicles()[1], tspec, laps=1)
            pilote = Autopilot(sim)
            for _ in range(60 * 240):
                sim.step(1 / 60, pilote.controls())
                if sim.finished:
                    break
            self.assertTrue(sim.finished, f"{tspec.id}: tour non terminé")
            self.assertEqual(len(sim.lap_times), 1)

    def test_evenements(self):
        sim = Simulation(content.load_vehicles()[0], content.load_tracks()[0], laps=1)
        vus = []
        sim.hooks.on("lap", lambda s, n, t, r: vus.append(("lap", n, r)))
        sim.hooks.on("finish", lambda s, total: vus.append(("finish",)))
        pilote = Autopilot(sim)
        for _ in range(60 * 400):
            sim.step(1 / 60, pilote.controls())
            if sim.finished:
                break
        self.assertEqual([v[0] for v in vus], ["lap", "finish"])


class TestExtension(unittest.TestCase):
    def test_addons_charges(self):
        api = AddonAPI()
        self.assertIn("exemple_chrono", api.load_addons())
        self.assertEqual(api.errors, [])
        self.assertTrue(api.hud_items and api.key_bindings and api.overlays)

    def test_abonne_fautif_isole(self):
        api = AddonAPI()
        api.on("lap", lambda *a: 1 / 0)
        api.hooks.emit("lap", None, 1, 1.0, True)
        self.assertEqual(len(api.hooks.erreurs), 1)

    def test_telemetrie_csv(self):
        sim = Simulation(content.load_vehicles()[0], content.load_tracks()[0])
        rec = Recorder()
        for _ in range(120):
            sim.step(1 / 60, Controls(throttle=1.0))
            rec.sample(sim)
        with tempfile.TemporaryDirectory() as d:
            p = rec.export_csv(Path(d) / "t.csv")
            self.assertGreater(len(p.read_text().splitlines()), 5)
        self.assertEqual(format_time(65.4321), "01:05.432")


class TestI18n(unittest.TestCase):
    def test_catalogues_alignes_et_cles_presentes(self):
        cats = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (RACINE / "i18n").glob("*.json")}
        for lang, cat in cats.items():
            self.assertEqual(set(cat), set(cats["fr"]), f"{lang}.json et fr.json n'ont pas les mêmes clés")
        utilisees = set()
        for f in list((RACINE / "@PKG@").rglob("*.py")) + [RACINE / "plugin.py"]:
            utilisees |= set(re.findall(r"""["']((?:[a-z_]+\.)?[a-z_]+\.[a-z_]+|plugin_name|window_title)["']""", f.read_text(encoding="utf-8")))
        utilisees = {k for k in utilisees if k.split(".")[0] in {c.split(".")[0] for c in cats["fr"]}}
        self.assertFalse(utilisees - set(cats["fr"]), f"clés absentes : {utilisees - set(cats['fr'])}")

    def test_langue_forcee(self):
        i18n.force_language("en")
        self.assertEqual(i18n.t("hud.kmh"), "km/h")
        self.assertEqual(i18n.t("hud.lap", 1, 3), "Lap 1/3")
        i18n.force_language("fr")
        self.assertEqual(i18n.t("hud.lap", 1, 3), "Tour 1/3")
        i18n.force_language(None)


if __name__ == "__main__":
    unittest.main()
