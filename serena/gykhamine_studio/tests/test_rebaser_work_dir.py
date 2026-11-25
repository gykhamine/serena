"""Dossier de travail du .env rapporté à la partition réellement montée (config.rebaser_work_dir) : logique pure, GTK non requis."""
import os
import re
import unittest
from pathlib import Path

_SRC = (Path(__file__).resolve().parent.parent / "config.py").read_text(encoding="utf-8")


def _fonction(montes):
    m = re.search(r"def rebaser_work_dir.*?\n    return overrides\n\n\n", _SRC, re.S)
    ns = {"os": os, "GY_VOLUME_MOUNT_POINT": "/run/media/gy/GY", "journaliser_erreur": lambda: None, "_mounted_path": lambda dev: montes.get(dev, "")}
    exec(m.group(0), ns)
    return ns["rebaser_work_dir"]


class RebaserWorkDir(unittest.TestCase):
    def setUp(self):
        self.f = _fonction({"UUID=A": "/run/media/gy/AUTRE"})
        self.v = ["UUID=A"]

    def wd(self, chemin, vols=None):
        return self.f({"volume_mounts": self.v if vols is None else vols, "work_dir": chemin})["work_dir"]

    def test_prefixe_attendu_remplace_par_le_chemin_reel(self):
        self.assertEqual(self.wd("/run/media/gy/GY/GSCODE"), "/run/media/gy/AUTRE/GSCODE")
        self.assertEqual(self.wd("/run/media/gy/GY"), "/run/media/gy/AUTRE")

    def test_chemin_relatif_part_de_la_partition(self):
        self.assertEqual(self.wd("GSCODE/x"), "/run/media/gy/AUTRE/GSCODE/x")
        self.assertEqual(self.wd("./GSCODE"), "/run/media/gy/AUTRE/GSCODE")

    def test_sans_volume_ou_autre_chemin_inchange(self):
        self.assertEqual(self.wd("GSCODE", []), "GSCODE")
        self.assertEqual(self.wd("/home/u/GSCODE"), "/home/u/GSCODE")
        self.assertEqual(self.wd("/run/media/gy/GYX/y"), "/run/media/gy/GYX/y")
        self.assertEqual(self.f({"work_dir": "/run/media/gy/GY/GSCODE"})["work_dir"], "/run/media/gy/GY/GSCODE")

    def test_disque_pas_monte(self):
        self.assertEqual(self.wd("/run/media/gy/GY/GSCODE", ["UUID=B"]), "/run/media/gy/GY/GSCODE")
        self.assertEqual(self.wd("GSCODE", ["UUID=B"]), "/run/media/gy/GY/GSCODE")

    def test_point_personnalise(self):
        self.assertEqual(self.wd("/mnt/x/D", [{"id": "UUID=A", "point": "/mnt/x"}]), "/run/media/gy/AUTRE/D")


if __name__ == "__main__":
    unittest.main()
