import os, subprocess, tempfile, unittest
from gscode_v34.shell_state import ShellState

def run(st, cmd, root, mode=False):
    script, wd, start = st.prepare(cmd, root, mode)
    p = subprocess.run(["bash", "-c", script], cwd=start, capture_output=True, text=True)
    new = st.collect(wd); st.cleanup(wd)
    return p, new

class ShellStateTest(unittest.TestCase):
    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp()); os.mkdir(os.path.join(self.root, "sub")); self.st = ShellState()

    def test_cd_pwd(self):
        p, new = run(self.st, "cd sub", self.root); self.assertEqual(new, os.path.join(self.root, "sub"))
        p, new = run(self.st, "pwd", self.root); self.assertEqual(p.stdout.strip(), os.path.join(self.root, "sub")); self.assertIsNone(new)
        run(self.st, "cd ..", self.root); p, _ = run(self.st, "pwd", self.root); self.assertEqual(p.stdout.strip(), self.root)
        run(self.st, "cd sub", self.root); run(self.st, "cd -", self.root); p, _ = run(self.st, "pwd", self.root); self.assertEqual(p.stdout.strip(), self.root)

    def test_vars_functions_aliases(self):
        run(self.st, "export A=1; B=2; f() { echo hi-$1; }; alias ll='echo LL'", self.root)
        p, _ = run(self.st, 'echo "$A $B"; f x; ll', self.root); self.assertEqual(p.stdout.split("\n")[:3], ["1 2", "hi-x", "LL"])
        run(self.st, "unset A B", self.root); p, _ = run(self.st, 'echo "[$A$B]"', self.root); self.assertEqual(p.stdout.strip(), "[]")

    def test_exit_code_and_exit(self):
        p, _ = run(self.st, "cd sub; exit 3", self.root); self.assertEqual(p.returncode, 3)
        p, _ = run(self.st, "pwd", self.root); self.assertTrue(p.stdout.strip().endswith("sub"))

    def test_multiline_and_missing_dir(self):
        p, _ = run(self.st, "X=5\nif [ $X = 5 ]; then\n  echo ok\nfi", self.root); self.assertEqual(p.stdout.strip(), "ok")
        run(self.st, "cd sub", self.root); os.rmdir(os.path.join(self.root, "sub"))
        p, _ = run(self.st, "pwd", self.root); self.assertEqual(p.stdout.strip(), self.root)   # dossier disparu : retour à la racine

    def test_mode_switch_resets_env(self):
        run(self.st, "export Z=1", self.root, False); p, _ = run(self.st, 'echo "[$Z]"', self.root, True); self.assertEqual(p.stdout.strip(), "[]")

if __name__ == "__main__": unittest.main()
