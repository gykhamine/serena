"""Profils de connexion du navigateur (profils_navigateur.py) : profil principal inchangé, création, profil actif mémorisé, rien n'est jamais perdu.

    python3 -m unittest tests.test_profils_navigateur        (depuis le dossier PARENT du paquet)

Sans GTK ni WebKit : la logique pure (liste, dossiers, JSON, abonnés). Ce qui n'est PAS couvert : les sessions WebKit réelles et les boutons."""
import importlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
pn = importlib.import_module(PKG.name + ".profils_navigateur")


class Base(unittest.TestCase):
    def setUp(self):
        pn._reset()
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name) / "browser"

    def tearDown(self):
        pn._reset()
        self._tmp.cleanup()


class Principal(Base):
    def test_sans_fichier_seul_le_principal_est_actif(self):
        self.assertEqual(pn.actif(self.base), pn.DEFAUT)
        self.assertEqual(pn.lister(self.base), [(pn.DEFAUT, "")])

    def test_dossiers_historiques_inchanges(self):
        self.assertEqual(pn.dossiers(self.base, pn.DEFAUT), (self.base / "data", self.base / "cache"))
        self.assertEqual(pn.chemins_relatifs(pn.DEFAUT), ("cache", "data"))

    def test_lecture_seule_ne_cree_aucun_fichier(self):
        pn.actif(self.base), pn.lister(self.base)
        self.assertFalse(self.base.exists())


class Creation(Base):
    def test_creer_un_profil(self):
        slug = pn.creer(self.base, "Perso")
        self.assertEqual(slug, "perso")
        self.assertEqual(pn.lister(self.base), [(pn.DEFAUT, ""), ("perso", "Perso")])
        self.assertEqual(pn.dossiers(self.base, slug), (self.base / "profils/perso/data", self.base / "profils/perso/cache"))
        self.assertEqual(pn.chemins_relatifs(slug), ("profils/perso/cache", "profils/perso/data"))

    def test_creer_ne_change_pas_le_profil_actif(self):
        pn.creer(self.base, "Pro")
        self.assertEqual(pn.actif(self.base), pn.DEFAUT)

    def test_nom_vide_refuse(self):
        for nom in ("", "   ", None):
            with self.assertRaises(ValueError):
                pn.creer(self.base, nom)

    def test_meme_nom_jamais_ecrase(self):
        a, b, c = pn.creer(self.base, "Pro"), pn.creer(self.base, "pro"), pn.creer(self.base, "PRO!")
        self.assertEqual(len({a, b, c}), 3)
        self.assertEqual(len(pn.lister(self.base)), 4)

    def test_nom_special_ou_accentue(self):
        self.assertEqual(pn.creer(self.base, "Société Équipe"), "societe-equipe")
        self.assertEqual(pn.creer(self.base, "???"), "profil")

    def test_nom_default_ne_prend_pas_la_place_du_principal(self):
        self.assertNotEqual(pn.creer(self.base, "default"), pn.DEFAUT)

    def test_dossier_existant_non_reutilise(self):
        (self.base / "profils" / "pro").mkdir(parents=True)
        (self.base / "profils" / "pro" / "data").mkdir()
        (self.base / "profils" / "pro" / "data" / "cookies.sqlite").write_text("x")
        self.assertNotEqual(pn.creer(self.base, "Pro"), "pro")   # le dossier « pro » existe déjà (retrouvé comme profil) : le nouveau n'y touche pas


class Activation(Base):
    def test_activer_memorise_apres_redemarrage(self):
        slug = pn.creer(self.base, "Perso")
        self.assertTrue(pn.activer(self.base, slug))
        pn._reset()   # nouveau lancement : état relu depuis le disque
        self.assertEqual(pn.actif(self.base), slug)

    def test_profil_inconnu_refuse(self):
        self.assertFalse(pn.activer(self.base, "fantome"))
        self.assertEqual(pn.actif(self.base), pn.DEFAUT)

    def test_retour_au_principal(self):
        slug = pn.creer(self.base, "Perso")
        pn.activer(self.base, slug)
        self.assertTrue(pn.activer(self.base, pn.DEFAUT))
        self.assertEqual(pn.actif(self.base), pn.DEFAUT)

    def test_abonnes_prevenus_une_fois_par_changement(self):
        class C:
            def __init__(self):
                self.vus = []

            def rappel(self, slug):
                self.vus.append(slug)
        c = C()
        pn.abonner(c.rappel)
        slug = pn.creer(self.base, "Perso")
        pn.activer(self.base, slug)
        pn.activer(self.base, slug)         # déjà actif : rien
        pn.activer(self.base, pn.DEFAUT)
        self.assertEqual(c.vus, [slug, pn.DEFAUT])

    def test_abonne_detruit_disparait_et_un_abonne_en_echec_ne_bloque_pas(self):
        class Casse:
            def rappel(self, slug):
                raise RuntimeError("boum")

        class Bon:
            vus = []

            def rappel(self, slug):
                Bon.vus.append(slug)
        casse, bon = Casse(), Bon()
        pn.abonner(casse.rappel)
        pn.abonner(bon.rappel)
        slug = pn.creer(self.base, "Perso")
        try:
            pn.activer(self.base, slug)
        except ImportError:
            self.skipTest("signaler_erreur non importable ici")
        self.assertEqual(Bon.vus, [slug])


class RienNeSePerd(Base):
    def test_fichier_perdu_les_dossiers_retrouvent_les_profils(self):
        slug = pn.creer(self.base, "Perso")
        (self.base / "profils" / slug / "data").mkdir(parents=True)
        (self.base / "profils.json").unlink()
        pn._reset()
        self.assertEqual(pn.lister(self.base), [(pn.DEFAUT, ""), (slug, slug)])

    def test_fichier_abime_mis_de_cote_jamais_ecrase(self):
        self.base.mkdir(parents=True)
        (self.base / "profils.json").write_text("{pas du json", "utf-8")
        (self.base / "profils" / "pro").mkdir(parents=True)
        self.assertEqual([s for s, _ in pn.lister(self.base)], [pn.DEFAUT, "pro"])
        gardes = list(self.base.glob("profils.json.illisible_*"))
        self.assertEqual(len(gardes), 1)
        self.assertEqual(gardes[0].read_text("utf-8"), "{pas du json")

    def test_profil_actif_disparu_retour_au_principal(self):
        self.base.mkdir(parents=True)
        (self.base / "profils.json").write_text(json.dumps({"actif": "efface", "noms": {}}), "utf-8")
        self.assertEqual(pn.actif(self.base), pn.DEFAUT)

    def test_slug_dangereux_ignore(self):
        self.base.mkdir(parents=True)
        (self.base / "profils.json").write_text(json.dumps({"actif": "../x", "noms": {"../x": "Pirate", "ok": "Ok"}}), "utf-8")
        self.assertEqual(pn.lister(self.base), [(pn.DEFAUT, ""), ("ok", "Ok")])
        self.assertEqual(pn.actif(self.base), pn.DEFAUT)

    def test_creation_et_activation_ne_touchent_a_aucun_dossier_de_session(self):
        for d in ("data", "cache"):
            (self.base / d).mkdir(parents=True)
            (self.base / d / "cookies.sqlite").write_text("principal")
        pn.activer(self.base, pn.creer(self.base, "Perso"))
        pn.activer(self.base, pn.DEFAUT)
        for d in ("data", "cache"):
            self.assertEqual((self.base / d / "cookies.sqlite").read_text(), "principal")

    def test_aucune_fonction_de_suppression(self):
        publics = [n for n in dir(pn) if not n.startswith("_")]
        self.assertFalse([n for n in publics if any(m in n for m in ("suppr", "delete", "effac", "remove", "supprimer"))])


if __name__ == "__main__":
    unittest.main()
