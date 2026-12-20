"""Autonomie complète : confirmation Oui / Non avant chaque commande, chaque création et chaque modification de fichier (autonomy_agent.py).

    python3 -m unittest tests.test_autonomy_agent        (depuis le dossier PARENT du paquet)

Sans GTK ni IA : on appelle Agent.run_tool comme le fait la boucle, avec de vraies commandes et de vrais fichiers dans un dossier temporaire.
Ce qui n'est PAS couvert : la fenêtre de question (widgets/autonomy_window.py, GTK) et l'appel du modèle."""
import importlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
aa = importlib.import_module(PKG.name + ".autonomy_agent")


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.cfg, self.questions, self.reponse = {}, [], True
        self.agent = aa.Agent(lambda: self.cfg, self.dir, lambda *a: None, self._confirm)

    def tearDown(self):
        self._tmp.cleanup()

    def _confirm(self, action, doit_arreter):
        self.questions.append(action)
        return self.reponse


class Commandes(Base):
    def test_commande_refusee_n_est_pas_lancee(self):
        self.reponse = False
        res = self.agent.run_tool("bash", {"command": "touch cree.txt"})
        self.assertFalse((self.dir / "cree.txt").exists())
        self.assertEqual(res, aa._t("refused"))   # l'IA est informée du refus (texte dans la langue active)
        self.assertEqual(self.questions[0]["kind"], "bash")
        self.assertEqual(self.questions[0]["command"], "touch cree.txt")

    def test_commande_autorisee_est_lancee(self):
        res = self.agent.run_tool("bash", {"command": "echo salut > f.txt && cat f.txt"})
        self.assertIn("salut", res)
        self.assertTrue((self.dir / "f.txt").exists())
        self.assertEqual(len(self.questions), 1)

    def test_le_dossier_demande_est_celui_qui_sera_utilise(self):
        (self.dir / "sous").mkdir()
        self.agent.run_tool("bash", {"command": "pwd", "cwd": "sous"})
        self.assertEqual(self.questions[0]["cwd"], str(self.dir / "sous"))

    def test_lancer_un_script_python_demande_aussi(self):
        (self.dir / "s.py").write_text("open('trace','w').write('x')\n", encoding="utf-8")
        self.reponse = False
        self.agent.run_tool("bash", {"command": "python3 s.py"})
        self.assertFalse((self.dir / "trace").exists())
        self.assertEqual(len(self.questions), 1)

    def test_installation_interdite_ne_pose_meme_pas_la_question(self):
        res = self.agent.run_tool("bash", {"command": "pip install requests"})
        self.assertNotEqual(res, aa._t("refused"))   # refusé par la règle « pas d'installation », pas par une question
        self.assertEqual(self.questions, [])


class Fichiers(Base):
    def test_creation_python_demandee_puis_ecrite(self):
        res = self.agent.run_tool("write_file", {"path": "outil.py", "content": "print(1)\n"})
        q = self.questions[0]
        self.assertEqual((q["kind"], q["python"], q["path"]), ("create", True, str(self.dir / "outil.py")))
        self.assertIn("print(1)", q["preview"])
        self.assertEqual((self.dir / "outil.py").read_text(encoding="utf-8"), "print(1)\n")
        self.assertIn("outil.py", res)

    def test_creation_refusee_ne_cree_rien_pas_meme_le_dossier(self):
        self.reponse = False
        self.agent.run_tool("write_file", {"path": "a/b/c.txt", "content": "x"})
        self.assertFalse((self.dir / "a").exists())

    def test_modification_montre_les_differences(self):
        f = self.dir / "m.txt"
        f.write_text("un\ndeux\ntrois\n", encoding="utf-8")
        self.agent.run_tool("write_file", {"path": "m.txt", "content": "un\nDEUX\ntrois\n"})
        q = self.questions[0]
        self.assertEqual(q["kind"], "modify")
        self.assertIn("-deux", q["preview"])
        self.assertIn("+DEUX", q["preview"])
        self.assertEqual(f.read_text(encoding="utf-8"), "un\nDEUX\ntrois\n")

    def test_modification_refusee_laisse_le_fichier_intact(self):
        f = self.dir / "m.txt"
        f.write_text("original\n", encoding="utf-8")
        self.reponse = False
        self.agent.run_tool("write_file", {"path": "m.txt", "content": "autre\n"})
        self.assertEqual(f.read_text(encoding="utf-8"), "original\n")

    def test_contenu_identique_ne_demande_rien(self):
        (self.dir / "m.txt").write_text("pareil\n", encoding="utf-8")
        self.agent.run_tool("write_file", {"path": "m.txt", "content": "pareil\n"})
        self.assertEqual(self.questions, [])

    def test_apercu_tronque(self):
        _, ap = aa.apercu_ecriture(self.dir / "grand.txt", "\n".join(str(i) for i in range(500)))
        self.assertEqual(len(ap.splitlines()), aa.APERCU_LIGNES + 1)
        self.assertIn("420", ap.splitlines()[-1])

    def test_lire_ne_demande_rien(self):
        (self.dir / "l.txt").write_text("lu", encoding="utf-8")
        self.assertEqual(self.agent.run_tool("read_file", {"path": "l.txt"}), "lu")
        self.assertEqual(self.questions, [])


class Reglage(Base):
    def test_desactive_pas_de_question(self):
        self.cfg["ia_autonomie_demander_confirmation"] = False
        self.agent.run_tool("bash", {"command": "echo ok"})
        self.agent.run_tool("write_file", {"path": "x.txt", "content": "1"})
        self.assertEqual(self.questions, [])
        self.assertTrue((self.dir / "x.txt").exists())

    def test_actif_sans_fenetre_pour_demander_tout_est_refuse(self):
        agent = aa.Agent(lambda: {}, self.dir, lambda *a: None)   # pas de confirm
        agent.run_tool("write_file", {"path": "x.txt", "content": "1"})
        agent.run_tool("bash", {"command": "touch y.txt"})
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), [])

    def test_une_erreur_dans_la_question_vaut_refus(self):
        def casse(action, stop):
            raise RuntimeError("fenêtre fermée")
        agent = aa.Agent(lambda: {}, self.dir, lambda *a: None, casse)
        agent.run_tool("bash", {"command": "touch y.txt"})
        self.assertFalse((self.dir / "y.txt").exists())

    def test_arret_pendant_la_question(self):
        def coupe(action, stop):
            self.agent.stop()
            return False
        self.agent.confirm = coupe
        with self.assertRaises(aa.Stopped):
            self.agent.run_tool("bash", {"command": "touch z.txt"})
        self.assertFalse((self.dir / "z.txt").exists())


if __name__ == "__main__":
    unittest.main()
