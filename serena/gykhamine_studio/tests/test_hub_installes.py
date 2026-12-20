"""Serena Hub : correspondance dépôt / installation existante et cache (hub_installes.py).

    python3 -m unittest tests.test_hub_installes        (depuis le dossier PARENT du paquet)

Sans GTK ni réseau : le dépôt est simulé par un dossier (serena_hub._brut lit ce dossier). Ce qui n'est PAS couvert : la fenêtre, les cartes et le dialogue
« même installation ? » (GTK)."""
import importlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
hi = importlib.import_module(PKG.name + ".hub_installes")
hub = importlib.import_module(PKG.name + ".serena_hub")


def ecrire(base: Path, fichiers: dict) -> Path:
    for rel, txt in fichiers.items():
        f = base / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(txt, encoding="utf-8")
    return base


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.cache = self.tmp / "hub" / hi.NOM_CACHE
        self.depot = ecrire(self.tmp / "depot", {"README.md": "# Outil\n", "plugin.json": '{"id":"outil"}\n', "outil/core.py": "x = 1\n"})
        self._brut = hub._brut
        hub._brut = lambda depot, chemin, tor: (self.depot / chemin).read_bytes() if (self.depot / chemin).is_file() else None

    def tearDown(self):
        hub._brut = self._brut
        self._tmp.cleanup()


class Noms(Base):
    def test_meme_depot_exact(self):
        self.assertTrue(hi.meme_depot("gykhamine/foo", "gykhamine/foo"))
        self.assertTrue(hi.meme_depot("https://github.com/Gykhamine/Foo.git", "gykhamine/foo"))

    def test_foo_n_est_pas_foo_bar(self):
        self.assertFalse(hi.meme_depot("gykhamine/foo-bar", "gykhamine/foo"))
        self.assertFalse(hi.meme_depot("gykhamine/foo", "gykhamine/foo-bar"))
        self.assertFalse(hi.meme_depot("autre/foo", "gykhamine/foo"))

    def test_projet_par_nom_refuse_dossier_vide(self):
        racine = self.tmp / "projets"
        (racine / "vide").mkdir(parents=True)
        self.assertIsNone(hi.projet_par_nom(racine, "vide"))
        self.assertIsNone(hi.projet_par_nom(racine, "absent"))
        ecrire(racine / "plein", {"a.txt": "1"})
        self.assertEqual(hi.projet_par_nom(racine, "plein"), racine / "plein")


class Cache(Base):
    def test_aller_retour_et_persistance(self):
        inst = ecrire(self.tmp / "projets" / "mon-outil", {"a.txt": "1"})
        self.assertIsNone(hi.memorise("outil", self.cache))
        hi.associer("outil", "projet", inst, self.cache)
        self.assertEqual(hi.memorise("outil", self.cache), inst.resolve())   # relu depuis le fichier : « la prochaine fois »

    def test_dossier_disparu_oublie(self):
        inst = ecrire(self.tmp / "p" / "x", {"a": "1"})
        hi.associer("outil", "projet", inst, self.cache)
        import shutil
        shutil.rmtree(inst)
        self.assertIsNone(hi.memorise("outil", self.cache))
        self.assertNotIn("outil", hi._lire(self.cache)["installes"])

    def test_fichier_corrompu_ne_plante_pas(self):
        self.cache.parent.mkdir(parents=True)
        self.cache.write_text("{pas du json", encoding="utf-8")
        self.assertIsNone(hi.memorise("outil", self.cache))
        hi.associer("outil", "projet", self.tmp, self.cache)   # et il se répare
        self.assertEqual(hi.memorise("outil", self.cache), self.tmp.resolve())

    def test_refus_memorise_puis_oui_l_annule(self):
        d = ecrire(self.tmp / "p" / "x", {"a": "1"})
        hi.refuser("outil", d, self.cache)
        hi.refuser("outil", d, self.cache)
        self.assertEqual(hi.refuses("outil", self.cache), {str(d.resolve())})
        hi.associer("outil", "projet", d, self.cache)
        self.assertEqual(hi.refuses("outil", self.cache), set())


class Ressemblance(Base):
    def test_empreintes_du_depot(self):
        ref = hi.empreintes_depot("outil")
        self.assertEqual(set(ref), {"README.md", "plugin.json"})   # seuls les fichiers de référence que le dépôt possède

    def test_copie_renommee_reconnue(self):
        ref = hi.empreintes_depot("outil")
        copie = ecrire(self.tmp / "projets" / "autre-nom", {"README.md": "# Outil\n", "plugin.json": '{"id":"outil"}\n', "perso.txt": "moi"})
        autre = ecrire(self.tmp / "projets" / "sans-rapport", {"README.md": "# Autre chose\n"})
        r = hi.plus_ressemblant(ref, hi.sous_dossiers(self.tmp / "projets"))
        self.assertEqual(r, (copie, 2))
        self.assertEqual(hi.ressemble(ref, autre), 0)

    def test_un_seul_fichier_identique_ne_suffit_pas(self):
        ref = hi.empreintes_depot("outil")
        d = ecrire(self.tmp / "projets" / "demi", {"README.md": "# Outil\n", "plugin.json": "modifié"})
        self.assertEqual(hi.ressemble(ref, d), 0)

    def test_depot_a_un_seul_fichier_de_reference(self):
        (self.depot / "plugin.json").unlink()
        ref = hi.empreintes_depot("outil")
        d = ecrire(self.tmp / "projets" / "copie", {"README.md": "# Outil\n"})
        self.assertEqual(hi.ressemble(ref, d), 1)

    def test_dossier_refuse_est_ecarte(self):
        ref = hi.empreintes_depot("outil")
        copie = ecrire(self.tmp / "projets" / "copie", {"README.md": "# Outil\n", "plugin.json": '{"id":"outil"}\n'})
        self.assertIsNone(hi.plus_ressemblant(ref, [copie], {str(copie.resolve())}))

    def test_depot_sans_fichier_de_reference(self):
        self.assertEqual(hi.ressemble({}, self.tmp), 0)


if __name__ == "__main__":
    unittest.main()
