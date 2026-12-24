import ast, unittest
from pathlib import Path


class Actions(unittest.TestCase):
    def test_syntaxe(self):
        scripts = list((Path(__file__).resolve().parents[1] / "actions").glob("*.py"))
        self.assertTrue(scripts)
        for s in scripts:
            ast.parse(s.read_text(encoding="utf-8"), str(s))


if __name__ == "__main__":
    unittest.main()
