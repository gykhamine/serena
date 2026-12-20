"""Tests du cœur (sans GTK ni Serena) : python3 -m unittest discover tests   (depuis la racine de l'extension)."""
import importlib
import json
import re
import tempfile
import unittest
from pathlib import Path

import helpers

helpers.charger()
model = importlib.import_module(helpers.NOM + ".core.model")
persist = importlib.import_module(helpers.NOM + ".core.persist")
summary = importlib.import_module(helpers.NOM + ".core.summary")
i18n = importlib.import_module(helpers.NOM + ".core.i18n")
commands = importlib.import_module(helpers.NOM + ".features.commands")
Journal, Session, merge_settings = model.Journal, model.Session, model.merge_settings


class Horloge:
    def __init__(self, t0=1_000_000.0):
        self.t = t0

    def __call__(self):
        return self.t


class TestReglages(unittest.TestCase):
    def test_defauts_et_surcharge(self):
        s = merge_settings({"autosave_s": 5}, {"accel_summary": ""})
        self.assertEqual(s["autosave_s"], 5)
        self.assertEqual(s["accel_summary"], "")
        self.assertEqual(s["max_entries"], 500)

    def test_mauvais_types_ignores(self):
        s = merge_settings({"autosave_s": "vite", "demo_wrap": 1, "track": "saved", "max_entries": 0, "inconnu": 3})
        self.assertEqual(s, merge_settings())
        self.assertNotIn("inconnu", s)

    def test_defauts_non_partages(self):
        merge_settings()["track"].append("changed")
        self.assertNotIn("changed", merge_settings()["track"])


class TestJournal(unittest.TestCase):
    def setUp(self):
        self.h = Horloge()
        self.j = Journal(clock=self.h)

    def test_compte_et_filtre(self):
        self.assertTrue(self.j.record("saved", "/p/a.py"))
        self.assertFalse(self.j.record("changed", "/p/a.py"))          # genre non suivi par défaut
        self.assertFalse(self.j.record("saved", "/p/.git/index"))       # chemin ignoré
        self.assertFalse(self.j.record("saved", "/p/x.pyc"))
        self.assertEqual(self.j.current.counts, {"saved": 1})

    def test_top_fichiers(self):
        for p in ("/p/b.py", "/p/a.py", "/p/a.py", "/p/c.py", "/p/a.py", "/p/b.py"):
            self.j.record("saved", p)
        self.assertEqual(self.j.current.top_files(2), [("/p/a.py", 3), ("/p/b.py", 2)])

    def test_plafond_chronologie_et_fichiers(self):
        j = Journal({"max_entries": 3, "max_files": 2}, clock=self.h)
        for i in range(10):
            j.record("saved", f"/p/{i}.py")
        self.assertEqual(len(j.current.entries), 3)
        self.assertEqual(j.current.entries[-1]["path"], "/p/9.py")
        self.assertLessEqual(len(j.current.per_file), 2)
        self.assertEqual(j.current.total, 10)   # les compteurs, eux, ne sont jamais tronqués

    def test_projets_et_historique(self):
        self.j.open_project("/home/u/alpha")
        self.assertEqual(self.j.current.name, "alpha")
        self.j.record("saved", "/home/u/alpha/a.py", ts=self.h.t + 30)
        self.j.open_project("/home/u/beta", "Beta")
        self.assertEqual(len(self.j.history), 1)
        self.assertEqual(self.j.history[0]["name"], "alpha")
        self.assertEqual(self.j.history[0]["ended"], self.h.t + 30)   # fin = dernière activité
        self.j.open_project("/home/u/gamma")                          # beta est vide : rien à archiver
        self.assertEqual(len(self.j.history), 1)

    def test_historique_plafonne(self):
        j = Journal({"max_history": 2}, clock=self.h)
        for i in range(5):
            j.open_project(f"/p/{i}")
            j.record("created", f"/p/{i}/f")
        j.close_project()
        self.assertEqual([x["name"] for x in j.history], ["3", "4"])

    def test_reset_garde_le_projet_et_l_ancien(self):
        self.j.open_project("/p/x")
        self.j.record("saved", "/p/x/a")
        self.j.reset()
        self.assertEqual((self.j.current.name, self.j.current.total), ("x", 0))
        self.assertEqual(self.j.history[0]["total"], 1)

    def test_aller_retour_json(self):
        self.j.open_project("/p/x")
        for p in ("/p/x/a", "/p/x/b", "/p/x/a"):
            self.j.record("saved", p)
        self.j.reset()
        self.j.record("created", "/p/x/n")
        copie = Journal.from_dict(json.loads(json.dumps(self.j.to_dict())), clock=self.h)
        self.assertEqual(copie.to_dict(), self.j.to_dict())


class TestPersistance(unittest.TestCase):
    def test_sauvegarde_et_relecture(self):
        st = helpers.FauxStockage()
        j = Journal()
        j.record("saved", "/p/a")
        persist.save(st, j)
        self.assertEqual(persist.load(st, merge_settings()).current.counts, {"saved": 1})

    def test_donnees_illisibles_donnent_un_journal_vide(self):
        for raw in (None, "texte", {"schema": 99}, {"schema": 1, "current": {"started": "x", "counts": {"a": "pas un nombre"}}}):
            st = helpers.FauxStockage({"journal": raw})
            self.assertEqual(persist.load(st, merge_settings()).current.total, 0, raw)


class TestRendu(unittest.TestCase):
    def setUp(self):
        i18n.force_language("fr")
        self.addCleanup(i18n.force_language, None)
        self.h = Horloge()
        self.j = Journal(clock=self.h)
        self.j.open_project("/p/demo", "demo")
        self.j.record("saved", "/p/demo/a.py")
        self.j.record("saved", "/p/demo/a.py")
        self.j.record("created", "/p/demo/`b`.py")

    def test_duree(self):
        self.assertEqual(summary.format_duration(3725), "01:02:05")
        self.assertEqual(summary.format_duration(-5), "00:00:00")

    def test_texte_court(self):
        self.h.t += 90
        txt = summary.short_text(self.j, i18n.t)
        self.assertIn("demo", txt)
        self.assertIn("3 événement", txt)
        self.assertIn("00:01:30", txt)
        self.assertIn("2 enregistrement", txt)

    def test_texte_court_vide(self):
        self.assertIn("rien", summary.short_text(Journal(clock=self.h), i18n.t))

    def test_markdown(self):
        self.j.reset()
        self.j.record("saved", "/p/demo/z.py")
        md = summary.render_markdown(self.j, i18n.t)
        self.assertTrue(md.startswith("# Journal de session — demo"))
        for attendu in ("| enregistré | 1 |", "`/p/demo/z.py`", "Sessions précédentes", "| demo |"):
            self.assertIn(attendu, md)
        self.assertNotIn("``", md.replace("```", ""))   # un « ` » dans un chemin ne casse pas le Markdown

    def test_markdown_anglais(self):
        i18n.force_language("en")
        self.assertIn("# Session journal — demo", summary.render_markdown(self.j, i18n.t))


class TestExport(unittest.TestCase):
    def test_dossier_cible(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(commands.target_folder("/ext", d, "exports"), Path(d) / "exports")
            self.assertEqual(commands.target_folder("/ext", d, "../dehors"), Path(d) / "exports")   # ne sort jamais du projet
            self.assertEqual(commands.target_folder("/ext", d, "/etc"), Path(d) / "exports")
            self.assertEqual(commands.target_folder("/ext", None, "exports"), Path("/ext/exports"))
            self.assertEqual(commands.target_folder("/ext", "/n/existe/pas", "exports"), Path("/ext/exports"))

    def test_ecriture_atomique_sans_ecrasement(self):
        with tempfile.TemporaryDirectory() as d:
            a = commands.write_export("un", Path(d) / "sous" / "dossier", 1_700_000_000)
            b = commands.write_export("deux", Path(d) / "sous" / "dossier", 1_700_000_000)   # même seconde
            self.assertNotEqual(a, b)
            self.assertEqual((a.read_text(), b.read_text()), ("un", "deux"))
            self.assertEqual([p.suffix for p in a.parent.iterdir()], [".md", ".md"])   # aucun .tmp qui traîne


class TestI18n(unittest.TestCase):
    def catalogues(self):
        return {c: json.loads((helpers.RACINE / "i18n" / f"{c}.json").read_text(encoding="utf-8")) for c in i18n.available_languages()}

    def test_memes_cles_partout(self):
        cats = self.catalogues()
        base = set(cats["fr"])
        for code, c in cats.items():
            self.assertEqual(set(c), base, code)

    def test_emplacements_identiques(self):
        cats = self.catalogues()
        for cle, fr in cats["fr"].items():
            for code, c in cats.items():
                self.assertEqual(sorted(re.findall(r"\{\d*\}", c[cle])), sorted(re.findall(r"\{\d*\}", fr)), (code, cle))

    def test_toute_cle_utilisee_existe(self):
        cles = set(self.catalogues()["fr"])
        utilisees = set()
        for f in list((helpers.RACINE / "core").glob("*.py")) + list((helpers.RACINE / "features").glob("*.py")) + [helpers.RACINE / "extension.py"]:
            utilisees |= set(re.findall(r"\bt\(\s*[\"']([a-z_]+(?:\.[a-z_]+)+)[\"']", f.read_text(encoding="utf-8")))
        self.assertFalse(utilisees - cles, utilisees - cles)
        for k in model.KINDS:
            self.assertIn("kind." + k, cles)

    def test_cle_inconnue_rend_la_cle(self):
        self.assertEqual(i18n.t("n.existe.pas"), "n.existe.pas")


if __name__ == "__main__":
    unittest.main()
