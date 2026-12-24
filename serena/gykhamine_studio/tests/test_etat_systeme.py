"""État de la machine : lecture de /proc et /sys simulés.

    python3 -m unittest tests.test_etat_systeme        (depuis le dossier du paquet)"""
import importlib, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
etat = importlib.import_module(PKG.name + ".etat_systeme")


class Etat(unittest.TestCase):
    def test_lecture(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        h = Path(tmp.name)

        def poser(chemin, texte):
            (h / chemin).parent.mkdir(parents=True, exist_ok=True)
            (h / chemin).write_text(texte)
        for nom, genre, charge in (("AC", "Mains", "0"), ("BAT0", "Battery", "85")):
            poser(f"sys/class/power_supply/{nom}/type", genre)
            poser(f"sys/class/power_supply/{nom}/capacity", charge)
        poser("proc/uptime", "90061.5 1")
        poser("proc/mounts", "/dev/sda2 / ext4 rw 0 0\n/dev/sdb1 /run/media/u/MA\\040CLE vfat rw 0 0\n"
                             "/dev/loop0 /snap squashfs ro 0 0\nproc /proc proc rw 0 0\n/dev/sda2 /home ext4 rw 0 0\n")
        poser("proc/net/dev", "t\nt\n lo: 5 0 0 0 0 0 0 0 5\n eth0: 100 1 0 0 0 0 0 0 200 1\n")
        etat.PROC, etat.SYS = h / "proc", h / "sys"
        self.addCleanup(setattr, etat, "PROC", Path("/proc"))
        self.addCleanup(setattr, etat, "SYS", Path("/sys"))
        self.assertEqual([b[:2] for b in etat.batteries()], [("BAT0", 85)])
        faux = lambda p: SimpleNamespace(f_blocks=10, f_bavail=4, f_frsize=1024)
        self.assertEqual([v[0] for v in etat.volumes(faux)], ["/", "/run/media/u/MA CLE"])
        self.assertEqual(etat.compteurs(), {"eth0": (100, 200)})
        self.assertEqual(etat.duree(etat.uptime()), "1 j 1 h 01 min")
        r = etat.rapport({k: k for k in etat.CLES_SYSTEME}, 0.05)
        self.assertEqual(r["batterie"], 85)
        self.assertIn("sys_cable : ↓ 0 o/s", r["texte"])
        self.assertNotIn("/dev/", r["texte"])


if __name__ == "__main__":
    unittest.main()
