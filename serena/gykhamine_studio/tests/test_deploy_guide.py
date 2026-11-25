"""Tests hors GTK de l'assistant de déploiement (deploy_guide_data.py) : textes présents en fr et en, emplacements connus, commandes remplies."""
import json
import re
import tempfile
import unittest
from pathlib import Path

from gscode_v34 import deploy_guide_data as d

RACINE = Path(__file__).resolve().parent.parent
FR = json.loads((RACINE / "i18n_defaults" / "fr.json").read_text(encoding="utf-8"))
EN = json.loads((RACINE / "i18n_defaults" / "en.json").read_text(encoding="utf-8"))
K = "widgets/deploy_guide.py:"


class Textes(unittest.TestCase):
    def test_etapes_dans_les_deux_langues(self):
        for cle in d.cles_textes():
            self.assertTrue(FR.get(cle, "").strip(), cle)
            self.assertTrue(EN.get(cle, "").strip(), cle)
            self.assertNotEqual(FR[cle], EN[cle], cle)

    def test_interface_dans_les_deux_langues(self):
        ui = ["title", "tip", "flip", "tab_info", "tab_steps", "close", "platform", "fields", "done", "open", "copy", "copied", "sec_prep", "sec_plat", "progress"]
        for cle in [K + k for k in ui + ["f_" + c for c in d.CHAMPS]] + ["widgets/links_panel.py:guide", "widgets/links_panel.py:guide_tip"]:
            self.assertTrue(FR.get(cle) and EN.get(cle), cle)
        for cle in ("progress", "sec_plat"):
            self.assertIn("{0}", FR[K + cle])
            self.assertIn("{0}", EN[K + cle])

    def test_aucun_emplacement_inconnu_dans_un_texte(self):
        """Un texte d'étape ne peut contenir que des emplacements de champs : tout autre {mot} resterait affiché tel quel."""
        for cle in d.cles_textes():
            for cat in (FR, EN):
                for m in re.findall(r"\{(\w+)\}", cat[cle]):
                    self.assertIn(m, d.CHAMPS, cle)


class Donnees(unittest.TestCase):
    def test_plateformes_de_la_liste_du_navigateur(self):
        """Les plateformes de l'assistant sont exactement celles de la catégorie « serveurs » du panneau de liens, dans le même ordre."""
        src = (RACINE / "widgets" / "links_panel.py").read_text(encoding="utf-8")
        bloc = src[src.index('"servers"'):src.index("}\n\n\ndef build_tools_button")]
        self.assertEqual(re.findall(r'\("([^"]+)", "https://', bloc), list(d.PLATEFORMES))

    def test_identifiants_uniques(self):
        ids = [i for i, _u, _c in d.COMMUN] + [i for p in d.PLATEFORMES.values() for i, _u, _c in p]
        self.assertEqual(len(ids), len(set(ids)))

    def test_emplacements_des_commandes_connus(self):
        """Dans les commandes et liens, seuls les emplacements connus sont remplacés : après fill, aucun {champ} ne reste."""
        for plat in d.PLATEFORMES:
            for _i, url, cmds in d.etapes(plat):
                for s in ([url] if url else []) + cmds:
                    out = d.fill(s, {})
                    self.assertFalse(re.search(r"\{(" + "|".join(d.CHAMPS) + r")\}", out), (plat, s))

    def test_accolades_etrangeres_conservees(self):
        self.assertIn("${{Postgres.DATABASE_URL}}", d.fill(dict((i, c) for i, _u, c in d.PLATEFORMES["Railway"])["rw_vars"][0], {}))
        self.assertIn("server {", d.fill(d.PLATEFORMES["Hostinger"][8][2][0], {}))

    def test_remplissage_et_valeur_vide(self):
        self.assertEqual(d.fill("ssh root@{host}", {"host": " 1.2.3.4 "}), "ssh root@1.2.3.4")
        self.assertEqual(d.fill("ssh root@{host}", {"host": ""}), "ssh root@example.com")

    def test_champs_utilises(self):
        self.assertEqual(d.champs_utilises("PythonAnywhere"), ["user", "repo", "proj", "app", "pyv"])
        self.assertIn("host", d.champs_utilises("Hostinger"))
        self.assertNotIn("user", d.champs_utilises("Heroku"))
        self.assertIn("repo", d.champs_utilises("Render"))

    def test_bloc_de_reglages_est_du_python_valide(self):
        import ast
        bloc = d._SETTINGS.split("<<'EOF'\n", 1)[1].rsplit("\nEOF", 1)[0]
        ast.parse(bloc)

    def test_detecter_projet(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "Mon Site"
            (p / "monsite").mkdir(parents=True)
            (p / "monsite" / "wsgi.py").write_text("")
            info = d.detecter_projet(p)
            self.assertEqual(info["proj"], "monsite")
            self.assertEqual(info["app"], "monsite")
            self.assertNotIn("repo", info)
        self.assertEqual(d.detecter_projet(None), {})

    def test_url_git_sans_identifiants(self):
        self.assertEqual(d.nettoyer_url_git("https://user:secret@github.com/a/b.git"), "https://github.com/a/b.git")
        self.assertEqual(d.nettoyer_url_git("git@github.com:a/b.git"), "https://github.com/a/b.git")


if __name__ == "__main__":
    unittest.main()
