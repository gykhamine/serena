"""Logo et texte d'une compétence, dans le bac comme dans un projet « skill »."""
import importlib, sys, tempfile, unittest
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
canal = importlib.import_module(PKG.name + ".canal")


class Fiches(unittest.TestCase):
    def test_fiches(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        projet = base / "p"
        (projet / "skill").mkdir(parents=True)
        (projet / "go.py").write_text("# go.py — COMPÉTENCE\n", encoding="utf-8")
        k = canal.Canal(base / "canal")
        k.projets = lambda: {"p": projet}
        k.ranger("d/a.py", b"")
        png = b"\x89PNG..."
        for nom in ("d/a.py", "@p/go.py"):
            k.definir_fiche(nom, "logo", png)
            k.definir_fiche(nom, "info", "Sauvegarde".encode())
            self.assertEqual((k.fiche(nom)["logo"].read_bytes(), k.fiche(nom)["info"]), (png, "Sauvegarde"))
        self.assertTrue((projet / "skill" / "go.png").is_file())
        with self.assertRaises(ValueError):
            k.definir_fiche("d/a.py", "logo", b"<svg>")
        k.deplacer("d/a.py", "d/b.py")
        self.assertEqual(k.fiche("d/b.py")["info"], "Sauvegarde")
        k.retirer("d/b.py")
        self.assertEqual(list((k.bac / "d").iterdir()), [])
        k.definir_fiche("@p/go.py", "logo", b"")
        self.assertIsNone(k.fiche("@p/go.py")["logo"])


if __name__ == "__main__":
    unittest.main()
