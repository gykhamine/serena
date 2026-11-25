"""Tests hors GTK de l'édition de ligne du terminal (terminal_readline.py)."""
import os, tempfile, unittest
from gscode_v34.terminal_readline import edit, complete, isearch, last_arg


def _ap(name, text, pos):
    r = edit(name, text, pos)
    if r is None: return text, pos, None
    a, b, new, cur, kill, _d = r
    return text[:a] + new + text[b:], cur, kill


class ReadlineTest(unittest.TestCase):
    def test_deplacements_et_coupes(self):
        self.assertEqual(_ap("home", "ab\ncd ef", 6)[1], 3); self.assertEqual(_ap("end", "ab\ncd ef", 3)[1], 8)
        self.assertEqual(_ap("kill_bol", "ls -la /tmp", 6), (" /tmp", 0, "ls -la"))
        self.assertEqual(_ap("kill_eol", "ls -la /tmp", 2), ("ls", 2, " -la /tmp"))
        self.assertEqual(_ap("kill_word_back", "cp a/b.txt ", 11), ("cp ", 3, "a/b.txt "))
        self.assertEqual(_ap("kill_word_back_alt", "cp a/b.txt", 10), ("cp a/b.", 7, "txt"))
        self.assertEqual(_ap("kill_word_fwd", "foo bar", 0), (" bar", 0, "foo"))
        self.assertEqual(_ap("word_left", "foo bar", 7)[1], 4); self.assertEqual(_ap("word_right", "foo bar", 0)[1], 3)

    def test_transposition_et_suppression(self):
        self.assertEqual(_ap("transpose", "abc", 3)[:2], ("acb", 3)); self.assertEqual(_ap("transpose", "abc", 1)[:2], ("bac", 2))
        self.assertEqual(_ap("delete_char", "abc", 1)[0], "ac"); self.assertIsNone(edit("delete_char", "abc", 3))

    def test_recherche_et_dernier_argument(self):
        h = ["ls /tmp", "git status", "ls -la", "cd /var"]
        self.assertEqual(isearch(h, "ls", 3, -1), 2); self.assertEqual(isearch(h, "ls", 1, -1), 0)
        self.assertIsNone(isearch(h, "zzz", 3, -1)); self.assertEqual(isearch(h, "git", 0, 1), 1)
        self.assertEqual(last_arg(h, 0), "/var"); self.assertEqual(last_arg(h, 1), "-la"); self.assertIsNone(last_arg(h, 9))

    def test_completion_fichiers(self):
        with tempfile.TemporaryDirectory() as d:
            for n in ("alpha.txt", "alpine", "beta file.txt", ".cache"): open(os.path.join(d, n), "w").close()
            os.mkdir(os.path.join(d, "docs")); env = {"PATH": d, "HOME": d, "MAVAR": "1"}
            self.assertEqual(complete("cat al", 6, d, env)[1:], ("alp", ["alpha.txt", "alpine"]))
            self.assertEqual(complete("cat alph", 8, d, env)[1], "alpha.txt ")
            self.assertEqual(complete("cat do", 6, d, env)[1], "docs/")
            self.assertEqual(complete("cat beta", 8, d, env)[1], "beta\\ file.txt ")
            self.assertEqual(complete('cat "beta', 9, d, env)[1], '"beta file.txt"')
            self.assertEqual(complete("cat .c", 6, d, env)[1], ".cache ")
            self.assertIsNone(complete("cat ", 4, d, env)[1]); self.assertNotIn(".cache", complete("cat ", 4, d, env)[2])
            self.assertEqual(complete("echo $MAV", 9, d, env)[1], "$MAVAR ")
            self.assertEqual(complete("cat docs/zz", 11, d, env)[2], [])

    def test_completion_commandes(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "montool"); open(p, "w").close(); os.chmod(p, 0o755); env = {"PATH": d}
            self.assertEqual(complete("montoo", 6, d, env)[1], "montool ")
            self.assertEqual(complete("ls | montoo", 11, d, env)[1], "montool ")
            self.assertEqual(complete("sudo montoo", 11, d, env)[1], "montool ")
            self.assertEqual(complete("ls montoo", 9, "/", env)[1], None)    # en argument : fichiers, pas commandes
            self.assertEqual(complete("ech", 3, d, env)[1], "echo ")


if __name__ == "__main__":
    unittest.main()
