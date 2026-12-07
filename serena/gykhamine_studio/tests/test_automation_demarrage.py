"""Tests du catalogue de démarrage de automation.py (migrations, services, attentes). python -m unittest tests.test_automation_demarrage
Aucun GTK : le panneau est remplacé par un faux manage.py."""
import importlib, os, sys, tempfile, types, unittest
from pathlib import Path
from unittest import mock

os.environ["XDG_RUNTIME_DIR"] = tempfile.mkdtemp()
_RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_RACINE.parent))
auto = importlib.import_module(_RACINE.name + ".automation")


def _manage(code=0):
    d = Path(tempfile.mkdtemp())
    (d / "manage.py").write_text(f"import sys; print('ARGS', *sys.argv[1:]); sys.exit({code})")
    return d / "manage.py"


class CatalogueTests(unittest.TestCase):
    def test_uniquement_des_actions_de_demarrage(self):
        noms = {e["name"] for e in auto.catalogue()}
        self.assertTrue({"appliquer_migrations", "creer_migrations", "demarrer_postgresql", "connecter_wifi"} <= noms)
        self.assertTrue(all(e["mod"] == "automation" and e["groupe"] for e in auto.catalogue()))
        self.assertFalse(any("Dialog" in (e["cls"] or "") for e in auto.catalogue()))

    def test_textes_affiches_dans_le_catalogue_de_langue(self):
        """Titre, description et paramètres d'une action de démarrage viennent de i18n_defaults (fr et en), jamais de la docstring française."""
        import json
        noms = [e["name"] for e in auto.catalogue()] 
        params = {p["name"] for e in auto.catalogue() for p in e["params"]}
        for langue in ("fr", "en"):
            cat = json.loads((_RACINE / "i18n_defaults" / f"{langue}.json").read_text(encoding="utf-8"))
            cles = [f"automation.py:{t}:{n}" for n in noms for t in ("titre", "doc")] + [f"automation.py:param:{p}" for p in params]
            self.assertEqual([k for k in cles if not cat.get(k)], [], langue)

    def test_delai_max_suit_le_defaut_de_attente(self):
        e = next(x for x in auto.catalogue() if x["name"] == "appliquer_migrations")
        script = auto.generate([{"mod": "automation", "cls": None, "name": e["name"], "args": {}, "params": e["params"]}])
        self.assertIn(", 3, 5, 630)", script)           # 600 s d'attente + 30 : jamais abandonnée à 120 s


class DjangoTests(unittest.TestCase):
    def _avec(self, mp):
        return mock.patch.object(auto, "call_method", lambda *a, **k: mp)

    def test_migrate_une_commande_par_application(self):
        with self._avec(_manage()), mock.patch.object(auto, "_log") as lg:
            self.assertIn("shop", auto.appliquer_migrations("blog shop"))
        self.assertEqual([c.args[0].strip() for c in lg.call_args_list], ["ARGS migrate --noinput blog", "ARGS migrate --noinput shop"])

    def test_migration_demande_une_seule_application(self):
        with self._avec(_manage()), self.assertRaises(RuntimeError):
            auto.appliquer_migrations("a b", "0001")

    def test_echec_leve_une_erreur(self):
        with self._avec(_manage(3)), self.assertRaises(RuntimeError):
            auto.creer_migrations()

    def test_aucun_projet(self):
        with self._avec(None), self.assertRaises(RuntimeError):
            auto.verifier_projet()


class ServicesTests(unittest.TestCase):
    def test_deja_actif_ne_relance_pas(self):
        svc = mock.Mock(); svc._service_alive.return_value = True
        with mock.patch.object(auto, "_instance", lambda *a: svc), mock.patch.object(auto, "call_method") as cm:
            self.assertFalse(auto.demarrer_redis())
        cm.assert_not_called()

    def test_lance_puis_attend(self):
        svc = mock.Mock(); svc._service_alive.side_effect = [False, False, True]
        with mock.patch.object(auto, "_instance", lambda *a: svc), mock.patch.object(auto, "call_method") as cm, mock.patch.object(auto.time, "sleep"):
            self.assertTrue(auto.demarrer_postgresql())
        self.assertEqual(cm.call_args.args[3], "_run_pg_rundb")

    def test_service_qui_ne_demarre_pas(self):
        svc = mock.Mock(); svc._service_alive.return_value = False
        with mock.patch.object(auto, "_instance", lambda *a: svc), mock.patch.object(auto, "call_method"), mock.patch.object(auto.time, "sleep"), \
                self.assertRaises(RuntimeError):
            auto.demarrer_redis(attente=0)


class SansFenetreTests(unittest.TestCase):
    def test_actif_pendant_une_etape_seulement(self):
        """Pendant une étape, le panneau n'ouvre aucune fenêtre d'authentification ni ne change de vue ; hors étape, comportement normal."""
        vu = []
        auto.step(lambda m: None, [], "x", lambda: vu.append(auto.sans_fenetre()), (), 1, 0, 5)
        self.assertEqual(vu, [True])
        self.assertFalse(auto.sans_fenetre())

    def test_etape_abandonnee_au_delai_rend_les_fenetres(self):
        """Une étape qui reste au premier plan (serveur) est abandonnée au délai : le mode « sans fenêtre » ne doit pas rester actif pour toujours."""
        import threading
        stop = threading.Event()
        try:
            auto.step(lambda m: None, [], "serveur", stop.wait, (), 1, 0, 1)
            self.assertFalse(auto.sans_fenetre())
        finally:
            stop.set()
        import time; time.sleep(0.1)
        self.assertFalse(auto.sans_fenetre())   # la fin tardive de l'étape ne décompte pas une seconde fois


if __name__ == "__main__":
    unittest.main()
