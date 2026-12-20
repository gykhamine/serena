"""Mise à jour d'un projet (serena_update._racine, projet=…) : la source emballée dans un dossier unique REMPLACE les fichiers du projet,
quel que soit le nom de ce dossier — jamais de nouveau dossier `<projet>/<enveloppe>/…`.

    python3 -m unittest tests.test_maj_racine        (depuis le dossier PARENT du paquet)
"""
import importlib
import tempfile
import unittest
from pathlib import Path

maj = importlib.import_module(__package__.rsplit(".", 1)[0] + ".serena_update") if __package__ and "." in __package__ else None


def _mk(base: Path, fichiers):
    for f in fichiers:
        p = base / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x = 1\n")


class RacineProjet(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp())
        self.projet = self.t / "blackops"
        _mk(self.projet, ["manage.py", "api/views.py"])

    def test_enveloppe_de_nom_different(self):
        s = self.t / "s"; _mk(s, ["blackops-main/manage.py", "blackops-main/api/views.py"])
        self.assertEqual(maj._racine(s, self.projet), s / "blackops-main")

    def test_enveloppe_de_meme_nom(self):
        s = self.t / "s"; _mk(s, ["blackops/manage.py"])
        self.assertEqual(maj._racine(s, self.projet), s / "blackops")

    def test_source_a_plat(self):
        s = self.t / "s"; _mk(s, ["manage.py", "api/views.py"])
        self.assertEqual(maj._racine(s, self.projet), s)

    def test_vrai_sous_dossier_du_projet_conserve(self):
        p = self.t / "p2"; _mk(p, ["api/views.py", "README.md"])
        s = self.t / "s2"; _mk(s, ["api/views.py"])
        self.assertEqual(maj._racine(s, p), s)

    def test_plan_sans_nouveau_dossier(self):
        s = self.t / "s"; _mk(s, ["v2/manage.py", "v2/api/views.py"])
        plan = maj.analyser("dossier", str(s), "", self.projet, projet=True)
        try:
            self.assertEqual(sorted(plan.nouveaux), [])
            self.assertEqual(plan.identiques, 2)
        finally:
            plan.nettoyer()


class AlignementParContenu(unittest.TestCase):
    """Source et cible peuvent être enveloppées différemment : la correspondance vient des noms et des sha256, et la mise à jour REMPLACE."""

    def setUp(self):
        self.t = Path(tempfile.mkdtemp())

    def _ecrire(self, base, fichiers):
        for f, texte in fichiers.items():
            p = base / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(texte)

    BASE = {"manage.py": "import sys\n", "api/views.py": "def v(): pass\n", "api/models.py": "class M: pass\n", "README.md": "hello\n"}

    def _plan(self, src, dst):
        plan = maj.analyser("dossier", str(src), "", dst, projet=True)
        self.addCleanup(plan.nettoyer)
        return plan

    def test_source_enveloppee_cible_a_plat(self):
        dst = self.t / "cible"; self._ecrire(dst, self.BASE)
        src = self.t / "s"; self._ecrire(src, {"truc-v9/" + k: (v + "# v2\n" if k == "api/views.py" else v) for k, v in self.BASE.items()})
        plan = self._plan(src, dst)
        self.assertEqual(sorted(plan.nouveaux), [])
        self.assertEqual(sorted(plan.modifies), ["api/views.py"])
        self.assertEqual(plan.cible, dst)

    def test_source_a_plat_cible_enveloppee(self):
        dst = self.t / "cible"; self._ecrire(dst, {"ancien-nom/" + k: v for k, v in self.BASE.items()})
        src = self.t / "s"; self._ecrire(src, {**self.BASE, "api/models.py": "class M: x = 1\n"})
        plan = self._plan(src, dst)
        self.assertEqual(sorted(plan.nouveaux), [])
        self.assertEqual(sorted(plan.modifies), ["api/models.py"])
        self.assertEqual(plan.cible, dst / "ancien-nom")

    def test_deux_enveloppes_de_noms_sans_rapport(self):
        dst = self.t / "cible"; self._ecrire(dst, {"a/b/" + k: v for k, v in self.BASE.items()})
        src = self.t / "s"; self._ecrire(src, {"zzz/" + k: v for k, v in self.BASE.items()})
        plan = self._plan(src, dst)
        self.assertEqual((sorted(plan.nouveaux), sorted(plan.modifies), plan.identiques), ([], [], 4))
        self.assertEqual(plan.cible, dst / "a" / "b")

    def test_cible_vide_installation_a_la_racine(self):
        dst = self.t / "cible"; dst.mkdir()
        src = self.t / "s"; self._ecrire(src, {"enveloppe/" + k: v for k, v in self.BASE.items()})
        plan = self._plan(src, dst)
        self.assertEqual(sorted(plan.nouveaux), sorted(self.BASE))   # enveloppe retirée, jamais de dossier en plus

    def test_application_remplace_sur_place(self):
        dst = self.t / "cible"; self._ecrire(dst, {"ancien-nom/" + k: v for k, v in self.BASE.items()})
        src = self.t / "s"; self._ecrire(src, {"x/" + k: (v + "# v2\n" if k == "manage.py" else v) for k, v in self.BASE.items()})
        plan = self._plan(src, dst)
        maj.appliquer(plan, dst)
        self.assertTrue((dst / "ancien-nom" / "manage.py").read_text().endswith("# v2\n"))
        self.assertEqual([p.name for p in dst.iterdir()], ["ancien-nom"])


if __name__ == "__main__":
    unittest.main()
