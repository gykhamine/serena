"""La page web /services exécute les boutons du Control Panel et rapporte leur résultat."""
import importlib.util
import threading
import unittest
from pathlib import Path
from unittest import mock

_spec = importlib.util.spec_from_file_location("mini_services", Path(__file__).resolve().parents[1] / "widgets" / "mini_services.py")
ms = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ms)


class Terminal:
    def __init__(self):
        self.lignes = []

    def _log(self, message):
        self.lignes.append(message)


class Panneau:
    def __init__(self, echec=()):
        self.terminal, self.appels, self.echec = Terminal(), [], echec

    def get_config(self):
        return {}

    def __getattr__(self, nom):
        if not nom.startswith("_run_"):
            raise AttributeError(nom)

        def bouton():
            self.appels.append(nom)
            fil = threading.Thread(target=lambda: self.terminal._log("refus" if nom in self.echec else "=== OK ==="))
            fil.start()
            return fil
        return bouton


class ServicesWebTest(unittest.TestCase):
    def _agir(self, nom, action, panneau):
        with mock.patch.object(ms, "etats", lambda cfg: []):
            return ms.agir(nom, action, panneau, lambda f: f())

    def test_chaque_service_appelle_le_bouton_du_panneau(self):
        for nom, boutons in ms.BOUTONS.items():
            for action, methode in boutons.items():
                panneau = Panneau()
                self.assertEqual(self._agir(nom, action, panneau)["erreur"], "")
                self.assertEqual(panneau.appels, [methode])
                self.assertNotIn("_log", vars(panneau.terminal))
                self.assertEqual(panneau.terminal.lignes, ["=== OK ==="])

    def test_redemarrer_arrete_puis_demarre(self):
        panneau = Panneau()
        self._agir("redis", "restart", panneau)
        self.assertEqual(panneau.appels, ["_run_redis_stop", "_run_redis_start"])

    def test_echec_rapporte_a_la_page(self):
        resultat = self._agir("postgresql", "start", Panneau(echec=("_run_pg_rundb",)))
        self.assertEqual(resultat["erreur"], "refus")


if __name__ == "__main__":
    unittest.main()
