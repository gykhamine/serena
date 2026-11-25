"""Tests de la logique pure de git_support.py (état, diff, commit, historique, jeton). python -m unittest tests.test_git_support
Aucun GTK : un vrai dépôt git temporaire est utilisé."""
import importlib, os, subprocess, sys, tempfile, unittest
from pathlib import Path

_RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_RACINE.parent))
gs = importlib.import_module(_RACINE.name + ".git_support")


def _git(cwd, *a):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})


class Depot(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.d = self._t.name
        _git(self.d, "init", "-q", "-b", "main")
        Path(self.d, "a.txt").write_text("un\ndeux\ntrois\n")
        Path(self.d, "b.txt").write_text("bbb\n")
        _git(self.d, "add", "-A")
        _git(self.d, "commit", "-q", "-m", "premier")

    def tearDown(self):
        self._t.cleanup()

    def test_status_et_diff(self):
        Path(self.d, "a.txt").write_text("un\nDEUX\ntrois\nquatre\n")
        Path(self.d, "b.txt").unlink()
        Path(self.d, "c.txt").write_text("neuf\n")
        st = gs.status("git", self.d)
        self.assertEqual(st["branch"], "main")
        k = {f["path"]: f for f in st["files"]}
        self.assertEqual((k["a.txt"]["kind"], k["b.txt"]["kind"], k["c.txt"]["kind"]), ("modified", "deleted", "added"))
        self.assertTrue(k["c.txt"]["untracked"])
        d = gs.diff_file("git", self.d, k["a.txt"])
        sig = [(s, t) for h in d["hunks"] for s, _, _, t in h["lines"]]
        self.assertIn(("-", "deux"), sig)
        self.assertIn(("+", "DEUX"), sig)
        self.assertIn(("+", "quatre"), sig)
        self.assertEqual([(a, b) for s, a, b, t in d["hunks"][0]["lines"] if s == " "][0], (1, 1))   # numéros de ligne ancien / nouveau
        self.assertEqual([s for h in gs.diff_file("git", self.d, k["c.txt"])["hunks"] for s, *_ in h["lines"]], ["+"])
        self.assertEqual([s for h in gs.diff_file("git", self.d, k["b.txt"])["hunks"] for s, *_ in h["lines"]], ["-"])

    def test_commit_des_seuls_fichiers_coches(self):
        Path(self.d, "a.txt").write_text("changé\n")
        Path(self.d, "c.txt").write_text("neuf\n")
        for step in gs.commit_steps(["a.txt"], "mon résumé", "détail"):
            self.assertEqual(gs.run("git", self.d, step)[0], 0, step)
        st = gs.status("git", self.d)
        self.assertEqual([f["path"] for f in st["files"]], ["c.txt"])   # c.txt non coché : reste en attente
        h = gs.history("git", self.d)
        self.assertEqual((h[0]["subject"], len(h)), ("mon résumé", 2))
        self.assertEqual([f["path"] for f in gs.commit_files("git", self.d, h[0]["sha"])], ["a.txt"])
        self.assertTrue(gs.commit_diff("git", self.d, h[0]["sha"], "a.txt")["hunks"])
        with self.assertRaises(ValueError):
            gs.commit_steps([], "x")
        with self.assertRaises(ValueError):
            gs.commit_steps(["a.txt"], "  ")

    def test_annuler_et_renommer(self):
        Path(self.d, "a.txt").write_text("autre\n")
        Path(self.d, "z.txt").write_text("z\n")
        st = {f["path"]: f for f in gs.status("git", self.d)["files"]}
        for e in st.values():
            for step in gs.discard_steps(e):
                self.assertEqual(gs.run("git", self.d, step)[0], 0, step)
        self.assertEqual(gs.status("git", self.d)["files"], [])
        _git(self.d, "mv", "b.txt", "r.txt")
        f = gs.status("git", self.d)["files"][0]
        self.assertEqual((f["kind"], f["path"], f["orig"]), ("renamed", "r.txt", "b.txt"))

    def test_depot_sans_commit_et_branches(self):
        with tempfile.TemporaryDirectory() as v:
            _git(v, "init", "-q", "-b", "main")
            Path(v, "x.txt").write_text("x\n")
            st = gs.status("git", v)
            self.assertTrue(st["unborn"])
            self.assertEqual(st["branch"], "main")
            self.assertTrue(gs.diff_file("git", v, st["files"][0], st["unborn"])["hunks"])
        _git(self.d, "branch", "autre")
        self.assertEqual(gs.branches("git", self.d)[0], ["main", "autre"])
        self.assertEqual(gs.find_repos(Path(self.d).parent, 1).count(Path(self.d)), 1)

    def test_parse_branche_ahead_behind_et_binaire(self):
        st = gs.parse_status("## main...origin/main [ahead 2, behind 3]\0 M f.txt\0")
        self.assertEqual((st["upstream"], st["ahead"], st["behind"]), ("origin/main", 2, 3))
        self.assertEqual(gs.parse_status("## HEAD (no branch)\0")["branch"], "HEAD")
        self.assertTrue(gs.parse_diff("Binary files a/x and b/x differ")["binary"])

    def test_mots_et_amend(self):
        a, b = gs.word_spans("x = compute(a, b)", "x = compute(a, c, d)")
        self.assertTrue(a and b)
        self.assertEqual(gs.word_spans("abc", "xyz"), ([], []))
        self.assertEqual(gs.commit_steps([], "m", "", amend=True)[-1], ["commit", "--amend", "-m", "m"])
        with self.assertRaises(ValueError):
            gs.commit_steps([], "m")
        Path(self.d, "a.txt").write_text("changé\n")
        for st in gs.commit_steps(["a.txt"], "second", "", amend=True):
            self.assertEqual(gs.run("git", self.d, st)[0], 0)
        self.assertEqual(len(gs.history("git", self.d)), 1)


    def _entree(self, chemin):
        return next(f for f in gs.status("git", self.d)["files"] if f["path"] == chemin)

    def _valider_lignes(self, chemin, choisir, message="partiel"):
        """Valide seulement les lignes retenues par `choisir(diff) -> {(bloc, ligne)}`."""
        e = self._entree(chemin)
        d = gs.diff_file("git", self.d, e)
        steps, tmp = gs.partial_steps([(e, d, choisir(d))])
        try:
            for st in gs.commit_steps([], message, "", False, steps):
                code, out = gs.run("git", self.d, st)
                self.assertEqual(code, 0, out)
        finally:
            gs.cleanup(tmp)

    def test_lignes_cochees_une_a_une(self):
        Path(self.d, "g.txt").write_text("".join(f"l{i}\n" for i in range(1, 21)))
        _git(self.d, "add", "-A"); _git(self.d, "commit", "-q", "-m", "g")
        lignes = [f"l{i}\n" for i in range(1, 21)]
        lignes[1], lignes[17] = "DEUX\n", "DIX-HUIT\n"      # deux blocs éloignés
        lignes.insert(10, "milieu\n")
        Path(self.d, "g.txt").write_text("".join(lignes))
        d = gs.diff_file("git", self.d, self._entree("g.txt"))
        self.assertEqual(len(d["hunks"]), 3)
        # seul le premier bloc (l2 -> DEUX) est choisi
        self._valider_lignes("g.txt", lambda d: {k for k in gs.changeable(d) if k[0] == 0})
        valide = gs.run("git", self.d, ["show", "HEAD:g.txt"])[1].splitlines()
        self.assertEqual((valide[1], valide[10], valide[17]), ("DEUX", "l11", "l18"))
        reste = gs.diff_file("git", self.d, self._entree("g.txt"))      # le reste est toujours à valider
        self.assertEqual(sum(1 for h in reste["hunks"] for l in h["lines"] if l[0] in "+-"), 3)
        self.assertEqual(gs.run("git", self.d, ["diff", "--cached", "--stat"])[1].strip(), "")

    def test_ligne_supprimee_decochee_reste_et_ajout_seul(self):
        Path(self.d, "a.txt").write_text("un\nDEUX\ntrois\n")                 # « deux » -> « DEUX »
        self._valider_lignes("a.txt", lambda d: {k for k in gs.changeable(d) if d["hunks"][k[0]]["lines"][k[1]][0] == "+"})
        self.assertEqual(gs.run("git", self.d, ["show", "HEAD:a.txt"])[1], "un\ndeux\nDEUX\ntrois\n")   # « - » décoché : la ligne reste

    def test_nouveau_fichier_lignes_choisies(self):
        Path(self.d, "n.txt").write_text("a\nb\nc\nd\n")
        self._valider_lignes("n.txt", lambda d: {(0, 0), (0, 2)})
        self.assertEqual(gs.run("git", self.d, ["show", "HEAD:n.txt"])[1], "a\nc\n")
        self.assertEqual(Path(self.d, "n.txt").read_text(), "a\nb\nc\nd\n")   # le disque n'est jamais touché

    def test_nouveau_fichier_lignes_choisies_garde_le_bit_executable(self):
        f = Path(self.d, "run.sh"); f.write_text("a\nb\nc\n"); f.chmod(0o755)
        e = self._entree("run.sh"); d = gs.diff_file("git", self.d, e)
        steps, tmp = gs.partial_steps([(e, d, {(0, 0), (0, 2)})], self.d)
        try:
            for st in gs.commit_steps([], "x", "", False, steps):
                self.assertEqual(gs.run("git", self.d, st)[0], 0)
        finally:
            gs.cleanup(tmp)
        self.assertEqual(gs.run("git", self.d, ["show", "HEAD:run.sh"])[1], "a\nc\n")
        self.assertTrue(gs.run("git", self.d, ["ls-tree", "HEAD", "run.sh"])[1].startswith("100755"))
        g = Path(self.d, "plat.txt"); g.write_text("x\ny\n")   # non exécutable : reste 100644
        e = self._entree("plat.txt"); d = gs.diff_file("git", self.d, e)
        steps, tmp = gs.partial_steps([(e, d, {(0, 0)})], self.d)
        self.assertEqual([s[0] for s in steps], ["apply"])
        gs.cleanup(tmp)

    def test_sans_retour_a_la_ligne_final(self):
        Path(self.d, "z.txt").write_bytes(b"x\ny")
        _git(self.d, "add", "-A"); _git(self.d, "commit", "-q", "-m", "z")
        Path(self.d, "z.txt").write_bytes(b"x\ny\nz")
        self._valider_lignes("z.txt", lambda d: gs.changeable(d))
        self.assertEqual(gs.run("git", self.d, ["show", "HEAD:z.txt"])[1], "x\ny\nz")

    def test_stash(self):
        Path(self.d, "a.txt").write_text("autre\n")
        Path(self.d, "nouveau.txt").write_text("n\n")
        for st in gs.stash_steps("push", msg="essai"):
            self.assertEqual(gs.run("git", self.d, st)[0], 0)
        self.assertEqual(gs.status("git", self.d)["files"], [])
        sl = gs.stash_list("git", self.d)
        self.assertEqual(len(sl), 1)
        self.assertIn("essai", sl[0]["subject"])
        for st in gs.stash_steps("pop", sl[0]["ref"]):
            self.assertEqual(gs.run("git", self.d, st)[0], 0)
        self.assertEqual({f["path"] for f in gs.status("git", self.d)["files"]}, {"a.txt", "nouveau.txt"})
        self.assertEqual(gs.stash_list("git", self.d), [])


class Diagnostic(unittest.TestCase):
    def test_remote_inexistant_pas_confondu_avec_ssh(self):
        self.assertEqual(gs.diagnostic("fatal: 'x' does not appear to be a git repository\nfatal: Could not read from remote repository."), "noremote")
        self.assertEqual(gs.diagnostic("git@github.com: Permission denied (publickey).\nfatal: Could not read from remote repository."), "ssh")


class Jeton(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self._old = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = self._t.name
        self._conf = Path(self._t.name) / "travail" / "conf"   # dossier de travail simulé : n'existe pas encore (cas réel)
        self._old_conf = gs._conf_dir
        gs._conf_dir = lambda: (self._conf.mkdir(parents=True, exist_ok=True), self._conf)[1]

    def tearDown(self):
        gs._conf_dir = self._old_conf
        if self._old is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._old
        self._t.cleanup()

    def test_enregistrer_lister_remplacer_retirer(self):
        f = gs.save_token("GitHub.com", "moi@x", "ghp_abc123")
        self.assertEqual(oct(f.stat().st_mode & 0o777), "0o600")
        self.assertEqual(gs.list_logins(), [("github.com", "moi@x")])
        gs.save_token("github.com", "moi@x", "ghp_nouveau")
        gs.save_token("gitlab.com", "u", "t")
        self.assertEqual(sorted(h for h, _ in gs.list_logins()), ["github.com", "gitlab.com"])
        gs.remove_login("github.com")
        self.assertEqual(gs.list_logins(), [("gitlab.com", "u")])
        for bad in (("", "u", "t"), ("github.com", "", "t"), ("github.com", "u", "a b"), ("git hub", "u", "t")):
            with self.assertRaises(ValueError):
                gs.save_token(*bad)

    def test_git_enregistre_le_jeton_dans_un_dossier_absent(self):   # cas réel : dossier conf/ absent, git ne le crée pas -> jeton jamais gardé
        self.assertFalse(self._conf.exists())
        h = gs._persist_helper()
        r = subprocess.run(["git", "-c", "credential.helper=", "-c", "credential.helper=" + h, "credential", "approve"],
                           input="protocol=https\nhost=github.com\nusername=moi\npassword=SECRET\n\n", capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(gs.token_for("github.com"), ("moi", "SECRET"))

    def test_git_relit_le_jeton(self):   # le vrai assistant `store --file` de git retrouve ce que save_token a écrit
        gs.save_token("github.com", "moi", "SECRET")
        r = subprocess.run(["git", "-c", "credential.helper=", "-c", "credential.helper=" + gs._persist_helper(), "credential", "fill"],
                           input="protocol=https\nhost=github.com\n\n", capture_output=True, text=True,
                           env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
        self.assertIn("password=SECRET", r.stdout)
        self.assertIn("username=moi", r.stdout)


class DepotsDuCompte(unittest.TestCase):
    """account_repos : dépôts du compte lus avec le jeton enregistré une fois (faux serveur local, aucun accès réseau réel)."""

    @classmethod
    def setUpClass(cls):
        import http.server, json, threading
        from urllib.parse import urlsplit, parse_qs

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                auth = self.headers.get("Authorization") or self.headers.get("PRIVATE-TOKEN") or ""
                if "refuse" in auth:
                    self.send_response(401); self.end_headers(); return
                u = urlsplit(self.path)
                pg = int(parse_qs(u.query)["page"][0])
                if "/projects" in u.path:
                    body = [{"path": "p", "path_with_namespace": "me/p", "http_url_to_repo": "https://gl/me/p.git", "visibility": "private"}]
                else:
                    body = [{"name": f"r{pg}_{i}", "full_name": f"me/r{pg}_{i}", "clone_url": f"https://gh/me/r{pg}_{i}.git", "private": i % 2 == 0}
                            for i in range(100 if pg == 1 else 3)]
                b = json.dumps(body).encode()
                self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        cls.srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.api = f"http://127.0.0.1:{cls.srv.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self._old = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = self._t.name

    def tearDown(self):
        os.environ.pop("XDG_CONFIG_HOME") if self._old is None else os.environ.update(XDG_CONFIG_HOME=self._old)
        self._t.cleanup()

    def test_sans_jeton(self):
        self.assertEqual(gs.account_repos("github.com", api=self.api), ([], "nologin"))

    def test_github_pages_multiples(self):
        gs.save_token("github.com", "moi", "bon")
        repos, err = gs.account_repos("github.com", api=self.api)
        self.assertEqual((len(repos), err), (103, ""))
        self.assertEqual(repos[0], {"name": "r1_0", "full": "me/r1_0", "url": "https://gh/me/r1_0.git", "private": True})

    def test_gitlab(self):
        gs.save_token("gitlab.exemple.org", "moi", "bon")
        self.assertEqual(gs.account_repos("gitlab.exemple.org", api=self.api),
                         ([{"name": "p", "full": "me/p", "url": "https://gl/me/p.git", "private": True}], ""))

    def test_jeton_refuse_et_reseau(self):
        gs.save_token("github.com", "moi", "refuse")
        self.assertEqual(gs.account_repos("github.com", api=self.api), ([], "auth"))
        self.assertEqual(gs.account_repos("github.com", api="http://127.0.0.1:9", timeout=2)[1], "network")


if __name__ == "__main__":
    unittest.main()
