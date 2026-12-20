"""Test avec le VRAI chargeur d'extensions de Serena (extensions.py + event_bus.py) : ignoré si le paquet n'est pas indiqué.

    SERENA_PKG_DIR=/chemin/vers/gscode_v167_manuel_systeme python3 -m unittest discover tests

Le chargeur est piloté en synchrone (post/spawn injectables, prévus pour les tests) avec une fausse application : on vérifie que Serena
découvre, charge, active, alimente en événements et désactive CETTE extension, sans lancer l'interface.
"""
import importlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import helpers

PKG = os.environ.get("SERENA_PKG_DIR")
EXT = helpers.RACINE.name   # l'hôte prend l'identifiant dans le nom du dossier


@unittest.skipUnless(PKG and (Path(PKG) / "extensions.py").is_file(), "SERENA_PKG_DIR non défini (paquet Serena avec extensions.py)")
class TestVraiHote(unittest.TestCase):
    def setUp(self):
        p = Path(PKG).resolve()
        sys.path.insert(0, str(p.parent))
        self.addCleanup(sys.path.remove, str(p.parent))
        self.ext = importlib.import_module(p.name + ".extensions")
        bus = importlib.import_module(p.name + ".event_bus")
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        shutil.copytree(helpers.RACINE, self.tmp / "extensions" / EXT,
                        ignore=shutil.ignore_patterns("__pycache__", "tests", "*.zip", "state.json"))
        toasts = self.toasts = []
        self.app = type("App", (), {"config": {"plugins_dir": str(self.tmp), "language": "fr"}, "event_bus": bus.EventBus(),
                                    "project_root": None, "_show_toast": lambda s, m: toasts.append(m)})()

        def spawn(work, on_done=None, on_error=None):
            try:
                r = work()
            except Exception as e:
                return on_error(e) if on_error else None
            return on_done(r) if on_done else None
        self.host = self.ext.ExtensionHost(self.app, post=lambda fn: fn(), spawn=spawn)

    def test_decouverte_activation_evenements_desactivation(self):
        self.host.start()
        self.assertEqual([(e["id"], e["state"]) for e in self.host.status()], [(EXT, "active")])
        self.assertIn(EXT + ".summary", self.host.commands)
        self.app.event_bus.emit("file.saved", {"path": "/p/a.py"})
        self.app.event_bus.emit("file.saved", {"path": "/p/a.py"})
        self.host.run_command(EXT + ".summary")
        self.assertIn("2 enregistrement", self.toasts[-1])
        self.host.deactivate(EXT)
        self.assertEqual(self.host.commands, {})   # tout ce qui avait été enregistré est retiré
        state = json.loads((self.tmp / "extensions" / EXT / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(state["journal"]["current"]["counts"], {"saved": 2})
        self.app.event_bus.emit("file.saved", {"path": "/p/b.py"})   # plus personne n'écoute
        self.assertEqual(state["journal"]["current"]["counts"], {"saved": 2})

    def test_rechargement_a_chaud(self):
        self.host.start()
        self.host.load(EXT)
        self.assertEqual([e["state"] for e in self.host.status()], ["active"])
        self.assertEqual(len([c for c in self.host.commands if c.startswith(EXT + ".")]), 3)   # pas de doublons après rechargement

    def test_desactivee_par_extension_json(self):
        mf = self.tmp / "extensions" / EXT / "extension.json"
        m = json.loads(mf.read_text(encoding="utf-8"))
        m["enabled"] = False
        mf.write_text(json.dumps(m), encoding="utf-8")
        self.host.start()
        self.assertEqual([e["state"] for e in self.host.status()], ["disabled"])


if __name__ == "__main__":
    unittest.main()
