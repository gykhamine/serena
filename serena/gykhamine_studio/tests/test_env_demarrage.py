"""Édition du .env de démarrage (env_file.set_lines, config.env_startup_save) : logique pure, GTK non requis."""
import json
import re
import tempfile
import unittest
from pathlib import Path

_D = Path(__file__).resolve().parent.parent
_ENV = (_D / "env_file.py").read_text(encoding="utf-8")
_CFG = (_D / "config.py").read_text(encoding="utf-8")


def _set_lines():
    ns = {"re": re, "_LINE": re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")}
    exec(re.search(r"def set_lines.*", _ENV, re.S).group(0), ns)
    return ns["set_lines"]


class SetLines(unittest.TestCase):
    def test_active_remplacee_commentee_activee_absente_ajoutee(self):
        f = _set_lines()
        out = f("A=1\n# GSC_WORK_DIR=/x\nGSC_B=2\n", {"GSC_WORK_DIR": "GSCODE", "GSC_B": "3", "GSC_C": "[1]"})
        self.assertEqual(out, "A=1\nGSC_WORK_DIR=GSCODE\nGSC_B=3\nGSC_C=[1]\n")

    def test_none_desactive_la_ligne_active_et_ignore_l_absente(self):
        f = _set_lines()
        self.assertEqual(f("GSC_B=2\n", {"GSC_B": None, "GSC_Z": None}), "# GSC_B=2\n")


class Enregistrer(unittest.TestCase):
    def _save(self, verrou, tmp, texte=None, work="GSCODE", dev="UUID=A", vols=None):
        env = Path(tmp) / "env" / ".env"
        if texte is not None:
            env.parent.mkdir(); env.write_text(texte, encoding="utf-8")
        ns = {"ENV_PATH": env, "ENV_HEADER": "# h", "GS_ROOT_DIR": Path("/zz"), "json": json, "OSError": OSError,
              "journaliser_erreur": lambda: None, "lever_verrou": verrou, "ENV_PATH_DIR": env.parent}
        class EF:
            set_lines = staticmethod(_set_lines())
            env_name = staticmethod(lambda k: "GSC_" + k.upper())
            format_value = staticmethod(lambda d, v, r: v)
            write_text = staticmethod(lambda p, t: (p.parent.mkdir(parents=True, exist_ok=True), p.write_text(t, encoding="utf-8")))
        ns["env_file"] = EF
        exec(re.search(r"def env_startup_save.*?\n\n\n", _CFG, re.S).group(0), ns)
        return ns["env_startup_save"](work, dev, vols), env

    def test_remontage_refuse_rien_n_est_ecrit(self):
        with tempfile.TemporaryDirectory() as tmp:
            res, env = self._save(lambda p: (False, ("k", "iso9660")), tmp, "# GSC_WORK_DIR=\n")
            self.assertEqual(res, (False, ("k", "iso9660")))
            self.assertEqual(env.read_text(), "# GSC_WORK_DIR=\n")

    def test_ecrit_apres_remontage_et_garde_les_autres_disques(self):
        with tempfile.TemporaryDirectory() as tmp:
            res, env = self._save(lambda p: (True, ("ok", "/run/initramfs/live")), tmp, "# GSC_WORK_DIR=\n# GSC_VOLUME_MOUNTS=[]\n", vols=["UUID=OLD", "LABEL=B"])
            self.assertEqual(res, (True, ("ok", "/run/initramfs/live")))
            self.assertEqual(env.read_text(), 'GSC_WORK_DIR=GSCODE\nGSC_VOLUME_MOUNTS=["UUID=A", "LABEL=B"]\n')

    def test_fichier_absent_cree_et_champs_vides_desactives(self):
        with tempfile.TemporaryDirectory() as tmp:
            res, env = self._save(lambda p: (True, None), tmp, None, work="", dev="")
            self.assertTrue(res[0])
            self.assertEqual(env.read_text(), "# h\n")


if __name__ == "__main__":
    unittest.main()
