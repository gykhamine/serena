"""Hôte d'extensions (extensions.py) : chaîne de priorité, écart après échecs, rechargement à chaud, désinstallation, fenêtres de plugins.

    python3 -m unittest tests.test_extensions_hote        (depuis le dossier PARENT du paquet, ou avec SERENA_PKG_DIR)

Sans interface : le chargeur est piloté pas à pas par une file de tâches (spawn injectable), avec une fausse application."""
import importlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()

OK = "LOG = []\ndef activate(api):\n    LOG.append('on')\n    api.add_command('hi', 'Hi', lambda *_: LOG.append('hi'))\n"
CASSEE = "raise RuntimeError('cassée')\n"


class Fenetre:
    """Fenêtre factice : visible tant qu'elle n'est pas fermée ; une méthode propre, que l'extension va changer."""
    def __init__(self):
        self.vue = True

    def get_visible(self):
        return self.vue

    def valeur(self):
        return 1


class Base(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(PKG.parent))
        self.addCleanup(sys.path.remove, str(PKG.parent))
        self.mod = importlib.import_module(PKG.name + ".extensions")
        bus = importlib.import_module(PKG.name + ".event_bus").EventBus()
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.toasts, self.file, self.events = [], [], []
        bus.add_listener(lambda e: self.events.append(e["type"]))
        self.app = type("App", (), {"config": {"plugins_dir": str(self.tmp)}, "event_bus": bus,
                                    "_show_toast": lambda s, m: self.toasts.append(m)})()
        self.host = self.mod.ExtensionHost(self.app, post=lambda fn: fn(), spawn=lambda w, d=None, e=None: self.file.append((w, d, e)))
        self.addCleanup(setattr, self.mod, "_HOTE", None)

    def ext(self, ident, code=OK, **fichiers):
        d = self.tmp / "extensions" / ident
        d.mkdir(parents=True, exist_ok=True)
        (d / "extension.py").write_text(code, encoding="utf-8")
        for nom, txt in fichiers.items():
            (d / nom).write_text(txt, encoding="utf-8")
        return d

    def pas(self):
        """Exécute UNE tâche de fond en attente (import) puis son rappel, comme le ferait run_async."""
        work, done, err = self.file.pop(0)
        try:
            r = work()
        except Exception as e:
            return err(e)
        return done(r)

    def etats(self):
        return {e["id"]: e["state"] for e in self.host.status()}


class TestPriorite(Base):
    def test_une_seule_a_la_fois_dans_l_ordre(self):
        for i in "abc":
            self.ext(i)
        self.host.start()
        self.assertEqual(len(self.file), 1)                                  # seule la n°1 est lancée
        self.assertEqual(self.etats(), {"a": "loading", "b": "found", "c": "found"})
        self.pas()
        self.assertEqual(self.etats(), {"a": "active", "b": "loading", "c": "found"})   # la n°2 n'est partie qu'après la n°1
        self.pas(); self.pas()
        self.assertEqual(set(self.etats().values()), {"active"})

    def test_echecs_repetes_ecartent_puis_passent_a_la_suivante(self):
        self.ext("a", CASSEE); self.ext("b")
        self.host.start()
        for n in range(self.mod.MAX_ATTEMPTS):
            self.assertEqual(self.etats()["b"], "found")                     # b attend tant que a n'est pas résolue
            self.pas()
        self.assertEqual(self.etats()["a"], "failed")
        self.assertIn("cassée", self.host.status()[0]["reason"])
        self.assertEqual(self.etats()["b"], "loading")                       # a écartée : on passe à b
        self.pas()
        self.assertEqual(self.etats()["b"], "active")
        self.assertTrue(any("a" in m for m in self.toasts))

    def test_un_echec_isole_puis_reussite(self):
        self.ext("a", "import os\nif not os.environ.get('GS_OK'):\n    raise RuntimeError('x')\n" + OK)
        self.host.start()
        self.pas()                                                           # 1re tentative : échec, la 2e est déjà lancée
        os.environ["GS_OK"] = "1"
        self.addCleanup(os.environ.pop, "GS_OK", None)
        self.pas()
        self.assertEqual(self.etats(), {"a": "active"})

    def test_nouvelle_extension_dernier_rang_et_ordre_memorise(self):
        self.ext("b"); self.ext("c")
        self.host.start(); self.pas(); self.pas()
        self.ext("a")                                                        # installée après coup : alphabétiquement première, mais NOUVELLE
        self.host.refresh()
        self.assertEqual([e["id"] for e in self.host.status()], ["b", "c", "a"])
        self.assertEqual(self.etats()["a"], "idle")                          # jamais lancée sans demande
        self.assertEqual(self.file, [])
        self.host.move("a", -2)
        self.assertEqual(json.loads((self.tmp / "extensions" / "order.json").read_text()), ["a", "b", "c"])

    def test_desactiver_libere_la_chaine(self):
        self.ext("a"); self.ext("b")
        self.host.start()
        self.host.set_enabled("a", False)                                    # a était en cours de chargement : b ne l'attend plus
        self.pas()                                                           # fin de l'import de a : ignoré
        self.assertEqual(self.etats()["a"], "disabled")
        self.pas()
        self.assertEqual(self.etats(), {"a": "disabled", "b": "active"})


class TestChaud(Base):
    def charge(self):
        self.host.start()
        while self.file:
            self.pas()

    def test_rechargement_voit_les_sous_modules(self):
        self.ext("a", "from . import cfg\ndef activate(api):\n    api.add_command('v', str(cfg.V), lambda *_: None)\n", **{"cfg.py": "V = 1\n"})
        self.charge()
        self.assertEqual(self.host.commands["a.v"]["title"], "1")
        (self.tmp / "extensions" / "a" / "cfg.py").write_text("V = 22\n", encoding="utf-8")
        self.assertTrue(self.host.status()[0]["modifiee"])                   # signalée comme modifiée sur le disque
        self.host.load("a")
        while self.file:
            self.pas()
        self.assertEqual(self.host.commands["a.v"]["title"], "22")            # sous-module relu, pas de doublon
        self.assertFalse(self.host.status()[0]["modifiee"])

    def test_desinstaller(self):
        self.ext("a"); self.ext("b")
        self.charge()
        self.assertTrue(self.host.uninstall("a"))
        self.assertFalse((self.tmp / "extensions" / "a").exists())
        self.assertNotIn("a.hi", self.host.commands)
        self.assertEqual([e["id"] for e in self.host.status()], ["b"])
        self.assertEqual(json.loads((self.tmp / "extensions" / "order.json").read_text()), ["b"])

    def test_tout_recharger(self):
        self.ext("a"); self.ext("b")
        self.charge()
        self.host.reload_all()
        while self.file:
            self.pas()
        self.assertEqual(self.etats(), {"a": "active", "b": "active"})
        self.assertEqual(sorted(self.host.commands), ["a.hi", "b.hi"])

    def test_erreurs_d_execution_ecartent(self):
        self.ext("a", "def activate(api):\n    api.add_command('x', 'X', lambda *_: 1 / 0)\n")
        self.charge()
        for _ in range(self.mod.MAX_ERRORS):
            self.host.run_command("a.x")
        self.assertEqual(self.etats()["a"], "failed")
        self.assertEqual(self.host.commands, {})


class TestFenetres(Base):
    def charge(self, code):
        self.ext("a", code)
        self.host.start()
        while self.file:
            self.pas()

    def test_atteindre_un_plugin_ouvert_avant_et_apres(self):
        deja = Fenetre()
        self.mod.annoncer_fenetre(deja, "plugin", "outil")                   # ouvert AVANT l'activation de l'extension
        self.charge("VUES = []\nFERMEES = []\n"
                    "def activate(api):\n"
                    "    def vue(win, info):\n"
                    "        VUES.append(info['name'])\n"
                    "        api.wrap(win, 'valeur', lambda orig, *a, **k: orig() + 10)\n"
                    "    api.on_window('out*', vue, on_close=lambda i: FERMEES.append(i['name']))\n")
        mod = sys.modules[self.mod._PKG + "a"]
        self.assertEqual(mod.VUES, ["outil"])
        self.assertEqual(deja.valeur(), 11)                                  # comportement du plugin changé par l'extension
        autre, projet = Fenetre(), Fenetre()
        self.mod.annoncer_fenetre(autre, "plugin", "autre")                  # ne correspond pas au motif
        self.mod.annoncer_fenetre(projet, "projet_gtk", "outillage")         # interface GTK de projet : même mécanisme
        self.assertEqual(mod.VUES, ["outil", "outillage"])
        self.assertEqual([w["name"] for w in self.host.windows("*", "plugin")], ["outil", "autre"])
        self.assertIn("window.opened", self.events)
        deja.vue = False                                                     # fermée
        self.host._sonde()
        self.assertEqual(mod.FERMEES, ["outil"])
        self.assertIn("window.closed", self.events)
        self.assertEqual([w["name"] for w in self.host.windows()], ["autre", "outillage"])

    def test_desactivation_retire_tout(self):
        self.charge("def activate(api):\n    api.on_window('*', lambda w, i: api.wrap(w, 'valeur', lambda o, *a, **k: 99))\n")
        w = Fenetre()
        self.mod.annoncer_fenetre(w, "plugin", "p")
        self.assertEqual(w.valeur(), 99)
        self.host.deactivate("a")
        self.assertEqual(w.valeur(), 1)                                      # comportement d'origine rétabli
        self.mod.annoncer_fenetre(Fenetre(), "plugin", "q")                  # plus d'abonné : rien ne se passe, aucune erreur
        self.assertEqual(self.host._wsubs, [])


class FauxBouton:
    """Élément d'interface factice : libellé, info-bulle, classes CSS, parent."""
    def __init__(self, label):
        self.l, self.tip, self.parent, self.css = label, None, None, set()

    def get_label(self): return self.l
    def set_label(self, v): self.l = v
    def get_tooltip_text(self): return self.tip
    def set_tooltip_text(self, v): self.tip = v
    def get_parent(self): return self.parent
    def add_css_class(self, c): self.css.add(c)
    def remove_css_class(self, c): self.css.discard(c)


class FausseBoite:
    def __init__(self):
        self.enfants = []

    def append(self, w):
        self.enfants.append(w)
        w.parent = self

    def remove(self, w):
        self.enfants.remove(w)
        w.parent = None


WRAP = "def activate(api):\n    api.on_window('*', lambda w, i: api.wrap(w, 'valeur', lambda orig, *a, **k: orig() %s))\n"


class TestConflits(Base):
    def setUp(self):
        super().setUp()
        self.box, self.accels = FausseBoite(), {}
        self.app.faux = FauxBouton
        self.app.set_accels_for_action = lambda nom, l: self.accels.__setitem__(nom, list(l))
        self.host.register_area("zone", lambda app: self.box)

    def charge(self):
        self.host.start()
        while self.file:
            self.pas()

    def test_meme_methode_signalee_et_chaque_retrait_est_isole(self):
        for i, op in (("a", "+ 10"), ("b", "* 2"), ("c", "- 1")):
            self.ext(i, WRAP % op)
        self.charge()
        w = Fenetre()
        self.mod.annoncer_fenetre(w, "plugin", "p")
        self.assertEqual(w.valeur(), (1 + 10) * 2 - 1)                       # chaîne a -> b -> c
        conf = [c for c in self.host.conflicts() if c["kind"] == "method"]
        self.assertEqual([c["exts"] for c in conf], [["a", "b", "c"]])
        self.assertIn("extension.conflict", self.events)
        self.assertTrue(any("valeur" in m for m in self.toasts))
        self.assertEqual(self.host.status()[1]["conflicts"][0]["with"], ["a", "c"])
        self.host.deactivate("b")                                            # celle du MILIEU part : a et c continuent
        self.assertEqual(w.valeur(), 1 + 10 - 1)
        self.host.deactivate("a")                                            # puis la première : c seule
        self.assertEqual(w.valeur(), 0)
        self.assertEqual(self.host.conflicts(), [])
        self.host.deactivate("c")
        self.assertEqual(w.valeur(), 1)                                      # original rétabli seulement quand la dernière est partie
        self.assertNotIn("valeur", w.__dict__)

    def test_retirer_la_premiere_ne_casse_pas_la_suivante_apres_rechargement(self):
        self.ext("a", WRAP % "+ 10"); self.ext("b", WRAP % "* 2")
        self.charge()
        w = Fenetre()
        self.mod.annoncer_fenetre(w, "plugin", "p")
        self.assertTrue(self.host.uninstall("a"))
        self.assertEqual(w.valeur(), 2)
        self.assertEqual(self.host.conflicts(), [])

    def test_methode_inexistante_refusee_sans_casser_l_extension(self):
        self.ext("a", "def activate(api):\n    api.on_window('*', lambda w, i: api.wrap(w, 'nope', lambda o, *a, **k: 1))\n")
        self.charge()
        self.mod.annoncer_fenetre(Fenetre(), "plugin", "p")
        st = self.host.status()[0]
        self.assertEqual((st["state"], st["errors"]), ("active", 0))

    def test_boutons_homonymes_distingues_puis_restaures(self):
        code = "def activate(api):\n    api.add_widget('zone', api.app.faux('Résumé'))\n"
        self.ext("a", code); self.ext("b", code)
        self.charge()
        ancien, recent = self.box.enfants
        self.assertEqual((ancien.l, recent.l), ("Résumé (a)", "Résumé"))      # deux boutons, jamais un seul écrasé ; le plus récent garde son aspect
        self.assertIn("ext-conflict", ancien.css)
        self.assertEqual(ancien.tip, "Résumé — a")
        self.assertEqual([c["kind"] for c in self.host.conflicts()], ["button"])
        self.host.deactivate("b")                                            # le plus récent part : a retrouve son aspect d'origine
        self.assertEqual(self.box.enfants, [ancien])
        self.assertEqual((ancien.l, ancien.tip, ancien.css), ("Résumé", None, set()))
        self.assertEqual(self.host.conflicts(), [])

    def test_ajout_refuse_si_widget_deja_place(self):
        self.ext("a", "def activate(api):\n    b = api.app.faux('X')\n    api.add_widget('zone', b)\n    api.app.second = api.add_widget('zone', None)\n")
        self.box.append = lambda w: (_ for _ in ()).throw(RuntimeError("déjà placé")) if w is None else FausseBoite.append(self.box, w)
        self.charge()
        self.assertIs(self.app.second, False)                                # refusé, journalisé
        self.assertEqual(self.etats()["a"], "active")

    def test_raccourci_un_seul_proprietaire_puis_transmis(self):
        code = "def activate(api):\n    api.add_command('hi', 'Hi', lambda *_: None, '<Ctrl>j')\n"
        self.ext("a", code); self.ext("b", code)
        self.charge()
        self.assertTrue(self.accels["app.ext-b-hi"])                         # le plus récent l'emporte
        self.assertEqual(self.accels["app.ext-a-hi"], [])                    # jamais deux actions sur la même touche
        self.assertEqual([c["kind"] for c in self.host.conflicts()], ["accel"])
        self.host.deactivate("b")
        self.assertTrue(self.accels["app.ext-a-hi"])                         # a retrouve le raccourci quand b part
        self.assertEqual(self.host.conflicts(), [])

    def test_noms_d_action_toujours_uniques(self):
        self.ext("a-b", "def activate(api):\n    api.add_command('c', 'C', lambda *_: None)\n")
        self.ext("a", "def activate(api):\n    api.add_command('b-c', 'BC', lambda *_: None)\n")   # « a-b.c » et « a.b-c » -> même nom normalisé
        self.charge()
        self.assertEqual(len(self.host._actions), 2)
        self.host.deactivate("a")
        self.assertEqual(list(self.host._actions.values()), ["a-b.c"])        # retirer l'une ne retire pas l'autre

    def test_conflit_oublie_quand_il_disparait(self):
        self.ext("a", WRAP % "+ 1"); self.ext("b", WRAP % "+ 2")
        self.charge()
        self.mod.annoncer_fenetre(Fenetre(), "plugin", "p")
        n = self.events.count("extension.conflict")
        self.host.deactivate("b")
        self.assertEqual(self.host._seen, set())
        self.assertEqual(self.events.count("extension.conflict"), n)


if __name__ == "__main__":
    unittest.main()
