"""Tests de l'extension câblée (activate / événements / commandes / deactivate) avec une FAUSSE api : sans GTK, sans Serena."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import helpers


def lancer(**kw):
    mod = helpers.charger()
    api = helpers.FausseAPI(**kw)
    mod.activate(api)
    return mod, api


class TestManifeste(unittest.TestCase):
    def test_extension_json(self):
        m = json.loads((helpers.RACINE / "extension.json").read_text(encoding="utf-8"))
        self.assertLessEqual(int(m["api"]), 1)             # extensions.py refuse une api plus récente que la sienne
        self.assertRegex(m["id"], r"[a-z][a-z0-9_-]{1,39}")   # identifiant = nom du dossier une fois installé
        self.assertIs(m["enabled"], True)
        self.assertTrue(set(m["languages"]) <= {p.stem for p in (helpers.RACINE / "i18n").glob("*.json")})


class TestActivation(unittest.TestCase):
    def test_enregistre_commandes_abonnements_minuterie(self):
        _, api = lancer()
        self.assertEqual(set(api.commandes), {"summary", "export", "reset"})
        self.assertEqual(api.commandes["summary"][2], "<Ctrl><Alt>j")
        self.assertEqual({m for m, _ in api.handlers}, {"file.*", "editor.tab_*", "project.*"})
        self.assertEqual([ms for ms, _ in api.timers], [1000])
        self.assertTrue(any("bouton non branché" in l for l in api.logs))   # sans GTK : continue sans bouton

    def test_evenements_comptes_puis_resume(self):
        _, api = lancer()
        api.emettre("project.opened", {"path": "/p/demo", "name": "demo"})
        api.emettre("file.saved", {"path": "/p/demo/a.py"}, ts=10.0)
        api.emettre("file.saved", {"path": "/p/demo/a.py"}, ts=11.0)
        api.emettre("file.created", {"path": "/p/demo/b.py"})
        api.emettre("file.changed", {"path": "/p/demo/a.py"})        # non suivi
        api.emettre("project.updated", {"path": "/p/demo"})          # sans effet
        api.emettre("evenement.futur", {})                           # ignoré sans erreur
        api.run_command("summary")
        self.assertIn("3 événement", api.toasts[-1])
        self.assertIn("2 enregistrement", api.toasts[-1])

    def test_reset_sauvegarde_et_previent(self):
        _, api = lancer()
        api.emettre("file.saved", {"path": "/p/a"})
        api.run_command("reset")
        self.assertIn("Nouvelle session", api.toasts[-1])
        j = api.storage.get("journal")
        self.assertEqual(j["current"]["counts"], {})
        self.assertEqual(j["history"][0]["total"], 1)

    def test_export_markdown_dans_le_projet(self):
        with tempfile.TemporaryDirectory() as d:
            app = type("App", (), {"project_root": Path(d)})()
            _, api = lancer(app=app)
            api.emettre("file.saved", {"path": f"{d}/a.py"})
            api.run_command("export")
            fichiers = list((Path(d) / "exports").glob("journal-*.md"))
            self.assertEqual(len(fichiers), 1)
            self.assertIn("a.py", fichiers[0].read_text(encoding="utf-8"))
            self.assertIn("exporté", api.toasts[-1])

    def test_export_impossible_previent_sans_lever(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "exports").write_text("je suis un fichier, pas un dossier")
            app = type("App", (), {"project_root": Path(d)})()
            _, api = lancer(app=app)
            api.run_command("export")
            self.assertIn("impossible", api.toasts[-1])

    def test_projet_deja_ouvert_a_l_activation(self):
        app = type("App", (), {"project_root": "/home/u/mon_projet"})()
        _, api = lancer(app=app)
        api.run_command("summary")
        self.assertIn("mon_projet", api.toasts[-1])

    def test_reglages_surcharges_par_state_json(self):
        from_state = helpers.FauxStockage({"settings": {"accel_summary": "", "demo_wrap": True}})
        app = type("App", (), {"project_root": None, "_show_toast": lambda self, m: None})()
        _, api = lancer(stockage=from_state, app=app)
        self.assertIsNone(api.commandes["summary"][2])
        self.assertEqual(len(api.apres), 1)                           # démonstration api.after branchée
        _, nom, cb = api.apres[0]
        self.assertEqual(nom, "_show_toast")
        api.emettre("file.saved", {"path": "/p/a"})
        cb(None, "Bonjour")
        api.run_command("summary")
        self.assertIn("2 événement", api.toasts[-1])                  # 1 enregistrement + 1 notification

    def test_demo_sans_methode_ne_casse_rien(self):
        _, api = lancer(stockage=helpers.FauxStockage({"settings": {"demo_wrap": True}}))
        self.assertEqual(api.apres, [])
        self.assertTrue(any("_show_toast" in l for l in api.logs))


class TestCycleDeVie(unittest.TestCase):
    def test_minuterie_sauvegarde_periodiquement(self):
        _, api = lancer(stockage=helpers.FauxStockage({"settings": {"autosave_s": 3}}))
        api.emettre("file.saved", {"path": "/p/a"})
        _, tick = api.timers[0]
        for _ in range(2):
            tick()
        self.assertIsNone(api.storage.get("journal"))
        tick()
        self.assertEqual(api.storage.get("journal")["current"]["counts"], {"saved": 1})

    def test_deactivate_sauvegarde_et_vide_les_sous_modules(self):
        import sys
        mod, api = lancer()
        api.emettre("file.saved", {"path": "/p/a"})
        self.assertTrue(any(n.startswith(helpers.NOM + ".core") for n in sys.modules))
        mod.deactivate()
        self.assertEqual(api.storage.get("journal")["current"]["counts"], {"saved": 1})
        self.assertFalse(any(n.startswith(helpers.NOM + ".") for n in sys.modules))   # prochain chargement = code frais
        mod.deactivate()   # deux fois de suite : sans effet, sans erreur

    def test_reactivation_reprend_l_historique(self):
        st = helpers.FauxStockage()
        mod, api = lancer(stockage=st)
        api.emettre("file.saved", {"path": "/p/a"})
        mod.deactivate()
        _, api2 = lancer(stockage=st)
        api2.run_command("summary")
        self.assertIn("rien", api2.toasts[-1])                        # nouvelle session vide…
        api2.run_command("reset")
        self.assertEqual(st.get("journal")["history"][0]["total"], 1)  # …mais la précédente est dans l'historique


class TestPaquet(unittest.TestCase):
    def test_pack_zip(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("pack_ext", helpers.RACINE / "pack.py")
        pack = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pack)
        with tempfile.TemporaryDirectory() as d:
            (helpers.RACINE / "state.json").write_text("{}")
            try:
                z = pack.main(d)
            finally:
                (helpers.RACINE / "state.json").unlink()
            noms = zipfile.ZipFile(z).namelist()
        racine = helpers.RACINE.name
        self.assertIn(f"{racine}/extension.py", noms)
        self.assertIn(f"{racine}/extension.json", noms)
        self.assertIn(f"{racine}/core/model.py", noms)
        self.assertFalse([n for n in noms if "__pycache__" in n or n.endswith((".pyc", "state.json", ".zip"))])

    def test_install_et_desinstall(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("install_ext", helpers.RACINE / "install.py")
        inst = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(inst)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(inst.main(["--plugins-dir", d]), 0)
            ident = json.loads((helpers.RACINE / "extension.json").read_text(encoding="utf-8"))["id"]
            dest = Path(d) / "extensions" / ident
            self.assertTrue((dest / "extension.py").is_file())
            self.assertFalse((dest / "install.py").exists())
            (dest / "state.json").write_text('{"journal": 1}')              # les données de l'utilisateur…
            self.assertEqual(inst.main(["--plugins-dir", d]), 0)             # …survivent à une mise à jour
            self.assertEqual((dest / "state.json").read_text(), '{"journal": 1}')
            self.assertEqual(inst.main(["--plugins-dir", d, "--uninstall"]), 0)
            self.assertFalse(dest.exists())


if __name__ == "__main__":
    unittest.main()
