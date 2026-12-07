"""Tunnel d'extensions (extensions.py) : cycle de vie, événements, wrap, disjoncteur — sans GTK (post/spawn injectés)."""
import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

_RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_RACINE.parent))
_ext = importlib.import_module(_RACINE.name + ".extensions")
ExtensionHost, MAX_ERRORS = _ext.ExtensionHost, _ext.MAX_ERRORS
EventBus = importlib.import_module(_RACINE.name + ".event_bus").EventBus

SRC = '''
def activate(api):
    api.log("go")
    api.on("file.*", lambda e: api.app.seen.append(e["type"]))
    api.add_command("hi", "Hi", lambda x=1: api.app.seen.append("cmd%s" % x))
    api.wrap(api.app.target, "work", lambda orig, v: orig(v) * 10)
    api.before(api.app.target, "save", lambda *a: api.CANCEL if a == ("no",) else None)
    api.storage.set("k", 1)
def deactivate():
    pass
'''


class Target:
    def work(self, v): return v + 1
    def save(self, v): self.saved = v


class FakeApp:
    def __init__(self, root):
        self.config, self.seen, self.target, self.event_bus, self.toasts = {"plugins_dir": str(root)}, [], Target(), EventBus(), []
    def _show_toast(self, m): self.toasts.append(m)


def host_for(app):
    return ExtensionHost(app, post=lambda f: f(), spawn=lambda w, d=None, e=None: (d(w()) if d else w()))


class ExtensionsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "extensions" / "demo").mkdir(parents=True)
        (self.root / "extensions" / "demo" / "extension.py").write_text(SRC)
        self.app = FakeApp(self.root)
        self.h = host_for(self.app)

    def tearDown(self):
        self.tmp.cleanup()

    def test_cycle_complet(self):
        self.h.start()
        self.assertEqual(self.h.status()[0]["state"], "active")
        self.app.event_bus.emit("file.saved", {})
        self.app.event_bus.emit("project.opened", {})   # ne correspond pas à « file.* »
        self.h.run_command("demo.hi", 7)
        self.assertEqual(self.app.seen, ["file.saved", "cmd7"])
        self.assertEqual(self.app.target.work(1), 20)    # comportement modifié
        self.app.target.save("no"); self.assertFalse(hasattr(self.app.target, "saved"))   # annulé
        self.app.target.save("ok"); self.assertEqual(self.app.target.saved, "ok")
        self.assertEqual(json.loads((self.root / "extensions" / "demo" / "state.json").read_text()), {"k": 1})
        self.h.deactivate("demo")                         # tout est restauré
        self.assertEqual(self.app.target.work(1), 2)
        self.assertNotIn("work", self.app.target.__dict__)
        self.app.event_bus.emit("file.saved", {}); self.assertEqual(self.app.seen, ["file.saved", "cmd7"])
        self.assertNotIn("demo.hi", self.h.commands)

    def test_wrap_en_echec_retombe_sur_original_une_seule_fois(self):
        (self.root / "extensions" / "demo" / "extension.py").write_text(
            "def activate(api):\n    def bad(orig, v):\n        orig(v)\n        raise RuntimeError('x')\n    api.wrap(api.app.target, 'save', bad)\n")
        n = []
        self.app.target.save = lambda v: n.append(v)
        self.h.start()
        self.app.target.save(3)
        self.assertEqual(n, [3])                          # appelé une seule fois malgré l'erreur de l'extension

    def test_erreur_originale_passe_telle_quelle(self):
        (self.root / "extensions" / "demo" / "extension.py").write_text(
            "def activate(api):\n    api.wrap(api.app.target, 'work', lambda orig, v: orig(v))\n")
        self.app.target.work = lambda v: 1 / 0
        self.h.start()
        with self.assertRaises(ZeroDivisionError):
            self.app.target.work(1)
        self.assertEqual(self.h.exts["demo"].errors, 0)

    def test_disjoncteur(self):
        (self.root / "extensions" / "demo" / "extension.py").write_text(
            "def activate(api):\n    api.on('*', lambda e: 1/0)\n")
        self.h.start()
        for _ in range(MAX_ERRORS + 2):
            self.app.event_bus.emit("x", {})
        self.assertEqual(self.h.exts["demo"].state, "disabled")
        self.assertTrue(self.app.toasts)

    def test_activate_qui_plante_ne_laisse_rien(self):
        (self.root / "extensions" / "demo" / "extension.py").write_text(
            "def activate(api):\n    api.on('*', print)\n    raise ValueError('boom')\n")
        self.h.start()
        self.assertEqual(self.h.exts["demo"].state, "failed")
        self.assertEqual(self.h._subs, [])

    def test_desactive_par_fichier_et_manifeste(self):
        self.h.set_enabled("demo", False)
        h2 = host_for(self.app); h2.start()
        self.assertEqual(h2.exts["demo"].state, "disabled")
        self.h.set_enabled("demo", True)
        self.assertEqual(self.h.exts["demo"].state, "active")

    def test_api_trop_recente_ignoree(self):
        (self.root / "extensions" / "demo" / "extension.json").write_text('{"api": 99}')
        self.h.start()
        self.assertEqual(self.h.exts["demo"].state, "failed")

    def test_sans_dossier_rien_ne_se_passe(self):
        h = host_for(FakeApp(self.root / "inexistant")); h.start()
        self.assertEqual(h.status(), [])


if __name__ == "__main__":
    unittest.main()
