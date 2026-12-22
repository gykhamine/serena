"""Sources du Serena Hub (GitHub, GitLab, Gitea, Git simple) et profil d'auteur.

    python3 -m unittest tests.test_hub_sources        (depuis le dossier PARENT du paquet)

Sans GTK. Les API des forges sont simulées ; le Git simple utilise un vrai dépôt local."""
import importlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
hub = importlib.import_module(PKG.name + ".serena_hub")
authors = importlib.import_module(PKG.name + ".authors")
dh = importlib.import_module(PKG.name + ".deploy_hub")
gs = importlib.import_module(PKG.name + ".github_source")
hi = importlib.import_module(PKG.name + ".hub_installes")


class Sources(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.d = Path(self._tmp.name)
        self.addCleanup(setattr, hub, "_telecharger", hub._telecharger)
        self.addCleanup(hub.oublier_clones)
        self.vues = []

    def _simuler(self, reponses):
        def f(url, via_tor):
            self.vues.append(url)
            for motif, corps in reponses:
                if motif in url:
                    return json.dumps(corps).encode()
            raise RuntimeError("404")
        hub._telecharger = f

    def test_gitea_liste_et_adresse(self):
        s = hub.source("gitea", "https://codeberg.org/", "alice")
        self._simuler([("page=1", [{"name": "outil"}, {"name": "../mal"}]), ("page=2", [])])
        self.assertEqual(hub.depots(False, s), ["outil"])
        self.assertIn("/api/v1/users/alice/repos", self.vues[0])
        self.assertEqual(hub.adresse("outil", s), "https://codeberg.org/alice/outil.git")
        self.assertEqual(gs.parse(hub.adresse("outil", s)).owner, "alice")

    def test_gitlab_groupe(self):
        s = hub.source("gitlab", "", "equipe/web")
        self._simuler([("/groups/equipe%2Fweb/projects?visibility=public&per_page=100&page=1", [{"path": "site"}]), ("/groups/", [])])
        self.assertEqual(hub.depots(False, s), ["site"])

    def test_type_serena_reserve_au_compte_officiel(self):
        self._simuler([("hub.json", {"type": "serena"})])
        self.assertEqual(hub.fiche("x", False, hub.source("gitea", "", "alice"))["type"], "projet")
        self.assertEqual(hub.fiche("x")["type"], "serena")

    def test_saisies_refusees(self):
        for g, h, c in (("github", "", "../x"), ("github", "a b", "alice"), ("git", "", "  "), ("gitlab", "", "")):
            with self.assertRaises(ValueError):
                hub.source(g, h, c)

    def test_sources_enregistrees(self):
        f = self.d / "s.json"
        s = hub.source("gitlab", "", "alice")
        hub.sources_enregistrer(f, [hub.OFFICIELLE, s], 1)
        self.assertEqual(hub.sources_charger(f), ([hub.OFFICIELLE, s], 1))
        self.assertEqual(hub.sources_charger(self.d / "absent"), ([hub.OFFICIELLE], 0))

    def test_meme_nom_autre_fournisseur(self):
        self.assertFalse(hi.meme_depot("https://codeberg.org/alice/outil.git", "alice/outil"))
        self.assertNotEqual(hub.cle("outil", hub.source("gitea", "", "alice")), "outil")

    def test_git_simple(self):
        depot = self.d / "outil"
        (depot / "deploy").mkdir(parents=True)
        (depot / "deploy" / "hub.json").write_text('{"nom": "Mon outil"}')
        (depot / "deploy" / "logo.png").symlink_to("/etc/hostname")
        (depot / "README.md").write_text("bonjour")
        for c in (["init", "-q"], ["add", "-A"], ["-c", "user.name=a", "-c", "user.email=a@b", "commit", "-qm", "x"]):
            subprocess.run(["git", *c], cwd=depot, check=True)
        nu = self.d / "outil.git"
        subprocess.run(["git", "clone", "-q", "--bare", str(depot), str(nu)], check=True)
        s = hub.source("git", "", nu.as_uri())
        self.assertEqual(hub.depots(False, s), ["outil"])
        self.assertEqual(hub.fiche("outil", False, s)["nom"], "Mon outil")
        self.assertIsNone(hub.fiche("outil", False, s)["logo"])   # un lien ne sort pas du dépôt
        self.assertEqual(hub.readme("outil", False, s), "bonjour")


class Auteurs(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.d = Path(self._tmp.name)
        (self.d / "projet").mkdir()
        (self.d / "moi.png").write_bytes(b"png")

    def test_profil_puis_projet(self):
        conf = self.d / "conf"
        self.assertTrue(authors.vide(authors.charger(conf)))
        self.assertIsNone(authors.ajouter_au_projet(self.d / "projet", authors.charger(conf)))
        authors.enregistrer({"prenom": "Awa", "nom": "N", "biographie": "bio", "photo": str(self.d / "moi.png"), "publier": True, "ia": True}, conf)
        p = authors.charger(conf)
        dest = authors.ajouter_au_projet(self.d / "projet", p)
        self.assertEqual(dest.parent.name, "Authors")
        self.assertEqual((dest / "photo.png").read_bytes(), b"png")
        self.assertIn("Awa N", (dest / "README.md").read_text())
        self.assertIsNone(authors.ajouter_au_projet(self.d / "projet", p))   # jamais écrasé
        self.assertIn("Awa N", authors.contexte_ia(p))
        self.assertEqual(authors.contexte_ia(p | {"ia": False}), "")
        self.assertIsNone(authors.ajouter_au_projet(self.d, p | {"publier": False}))

    def test_photo_refusee(self):
        (self.d / "x.svg").write_text("<svg/>")
        with self.assertRaises(ValueError):
            authors.enregistrer({"photo": str(self.d / "x.svg")}, self.d / "conf")

    def test_compte_depuis_origin(self):
        (self.d / "projet" / ".git").mkdir()
        (self.d / "projet" / ".git" / "config").write_text('[remote "origin"]\n\turl = https://gitlab.com/awa/projet.git\n')
        dh.creer(self.d / "projet", "Awa N")
        meta = json.loads((self.d / "projet" / "deploy" / "hub.json").read_text())
        self.assertEqual((meta["compte"], meta["developpeur"]), ("awa", "Awa N"))


if __name__ == "__main__":
    unittest.main()
