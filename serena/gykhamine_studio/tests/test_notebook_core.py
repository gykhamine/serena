"""Cœur du notebook natif SANS GTK : aller-retour .ipynb, aplatissement des sorties, exports PDF/DOCX. python -m unittest tests.test_notebook_core"""
import base64, importlib, io, sys, tempfile, types, unittest
from pathlib import Path

_R = Path(__file__).resolve().parents[1]


def _core():
    """Charge notebook_core avec un md_to_html de secours : widgets/markdown_preview importe GTK."""
    import markdown
    pkg = types.ModuleType("gs_nb"); pkg.__path__ = [str(_R)]; sys.modules["gs_nb"] = pkg
    w = types.ModuleType("gs_nb.widgets"); w.__path__ = []; sys.modules["gs_nb.widgets"] = w
    m = types.ModuleType("gs_nb.widgets.markdown_preview"); m.md_to_html = lambda x: markdown.markdown(x, extensions=["tables", "fenced_code"]); sys.modules[m.__name__] = m
    return importlib.import_module("gs_nb.notebook_core")


class NotebookCore(unittest.TestCase):
    def test_aller_retour_et_exports(self):
        nc = _core(); nb = nc.new_notebook()
        nb["cells"] = [nc.new_cell("markdown", "# Titre\n\nun **gras**"), nc.new_cell("code", "print(1)")]
        nb["cells"][1]["outputs"] = [{"output_type": "stream", "name": "stdout", "text": "1\n"},
                                     {"output_type": "error", "ename": "E", "evalue": "x", "traceback": ["\x1b[31mE\x1b[0m: x"]}]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.ipynb"; nc.save_notebook(nb, p)
            back = nc.load_notebook(p); self.assertEqual(back["cells"][1]["source"], "print(1)")
            self.assertEqual([b[0] for b in nc.notebook_blocks(back)], ["h", "p", "code", "out", "err"])
            self.assertEqual(nc.notebook_blocks(back)[-1][1], "E: x")  # ANSI retiré pour PDF/DOCX
            self.assertEqual(nc.export_script(back).split("\n")[1:6], ["", "# %% [markdown]", "# # Titre", "#", "# un **gras**"])
            nc.export_pdf(back, Path(d) / "a.pdf", "a"); nc.export_docx(back, Path(d) / "a.docx", "a")
            self.assertTrue((Path(d) / "a.pdf").read_bytes().startswith(b"%PDF")); self.assertGreater((Path(d) / "a.docx").stat().st_size, 1000)

    def test_page_de_garde_modele_et_exports(self):
        nc = _core(); nb = nc.template_notebook()
        self.assertEqual([b[0] for b in nc.report_blocks(nb)].count("h"), 11)  # 11 titres exportés ; les 12 cellules de consignes (remove_cell) non
        cv = nc.get_cover(nb); cv.update(title="Étude", authors=[{"first": "Ada", "last": "Lovelace", "id": ""}], institution="Univ", academic_year="2026-2027")
        nc.set_cover(nb, cv)
        code = next(c for c in nb["cells"] if c["cell_type"] == "code"); code["outputs"] = [{"output_type": "stream", "name": "stdout", "text": "1\n"}]; code["metadata"]["gs_caption"] = "Essai"
        kinds = [b[0] for b in nc.report_blocks(nb)]
        self.assertEqual(kinds[:2], ["cover", "pagebreak"]); self.assertIn("toc", kinds); self.assertIn("cap", kinds)
        self.assertTrue(any(l[0] == "name" and "LOVELACE" in l[1] for l in nc.report_blocks(nb)[0][1]))
        with tempfile.TemporaryDirectory() as d:
            nc.save_notebook(nb, Path(d) / "a.ipynb"); self.assertEqual(nc.get_cover(nc.load_notebook(Path(d) / "a.ipynb"))["title"], "Étude")
            nc.export_pdf(nb, Path(d) / "a.pdf", "a"); nc.export_docx(nb, Path(d) / "a.docx", "a")
            self.assertTrue((Path(d) / "a.pdf").read_bytes().startswith(b"%PDF")); self.assertGreater((Path(d) / "a.docx").stat().st_size, 1000)

    def test_code_ignore_dans_le_rapport_et_aspect(self):
        nc = _core(); nb = nc.new_notebook()
        nb["cells"] = [nc.new_cell("markdown", "# T"), nc.new_cell("code", "secret = 1")]
        nb["cells"][1]["outputs"] = [{"output_type": "stream", "name": "stdout", "text": "ok\n"}]
        kinds = lambda: [b[0] for b in nc.report_blocks(nb) if b[0] not in ("toc", "pagebreak")]  # sans le sommaire automatique
        self.assertEqual(kinds(), ["h", "out"])  # le code reste dans l'interface, le rapport garde les résultats
        self.assertEqual([b[0] for b in nc.notebook_blocks(nb)], ["h", "code", "out"])  # l'aplatissement brut garde tout
        st = nc.get_style(nb); st["include_code"] = True; nc.set_style(nb, st)
        self.assertEqual(kinds(), ["h", "code", "out"])
        st = nc.apply_preset(nc.get_style(nb), "academic"); self.assertTrue(st["justify"]); self.assertTrue(st["include_code"])  # le choix « inclure le code » survit au préréglage
        self.assertIn(st["body_font"], ("", *nc.system_fonts()))  # seules les polices installées sont retenues
        self.assertEqual(nc.norm_color("navy"), "#000080"); self.assertEqual(nc.norm_color("#abc"), "#aabbcc"); self.assertEqual(nc.norm_color("rgb(1,2,3)"), "#010203"); self.assertEqual(nc.norm_color("zzz"), "")

    def test_markdown_html_comme_jupyter(self):
        nc = _core()
        b = nc.md_blocks('<center>au centre</center>\n\nA <span style="color:#c00;font-size:14px;font-family:\'DejaVu Serif\', serif">rouge</span> <mark>m</mark> H<sub>2</sub>O <a href="https://x.org">l</a> <a href="javascript:x">j</a>\n\n<div style="text-align:right"><b>droite</b></div>')
        self.assertEqual(nc.block_align(b[0][1]), "center"); self.assertEqual(nc.block_align(b[2][1]), "right")
        r = {t: nc.run_style(fl) for t, fl in b[1][1]}
        self.assertEqual((r["rouge"]["color"], r["rouge"]["size"], r["rouge"]["font"]), ("#cc0000", "10.5", "DejaVu Serif")); self.assertEqual(r["m"]["bg"], "#ffff00")
        self.assertIn("sub", r["2"]); self.assertEqual(r["l"]["href"], "https://x.org"); self.assertNotIn("href", r["j"])  # lien dangereux refusé
        u = nc.md_blocks('<p style="color:red">un\n<p>deux')  # <p> jamais fermé : la couleur ne déborde pas sur le paragraphe suivant
        self.assertEqual([("color" in nc.run_style(fl)) for p in u for _t, fl in p[1]], [True, False])
        png = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
        self.assertEqual([x[0] for x in nc.md_blocks(f"avant <img src=\"data:image/png;base64,{png}\"> après")], ["p", "image", "p"])
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "f.png").write_bytes(__import__("base64").b64decode(png))
            self.assertEqual(nc.md_blocks("![x](f.png)", d)[0][0], "image")  # image relative au notebook
            self.assertEqual(nc.md_blocks("![x](../f.png)", Path(d) / "sub")[0][0], "p")  # jamais en dehors du dossier du notebook
            nb = nc.new_notebook(); nb["cells"] = [nc.new_cell("markdown", '<font color="navy" face="DejaVu Serif">x</font> <mark>y</mark> <a href="https://x.org">l</a>')]
            nc.set_style(nb, nc.apply_preset(nc.new_style(), "modern"))
            nc.export_pdf(nb, Path(d) / "a.pdf", "a"); nc.export_docx(nb, Path(d) / "a.docx", "a")
            self.assertTrue((Path(d) / "a.pdf").read_bytes().startswith(b"%PDF")); self.assertGreater((Path(d) / "a.docx").stat().st_size, 1000)


if __name__ == "__main__":
    unittest.main()
