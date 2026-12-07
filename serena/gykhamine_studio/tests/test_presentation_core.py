"""Logique pure des présentations SANS GTK : modèle .gspres, rendu, exports PNG/PPTX/MP4 (FFmpeg). python -m unittest tests.test_presentation_core"""
import importlib.util, shutil, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
_s = importlib.util.spec_from_file_location("presentation_core", Path(__file__).resolve().parents[1] / "presentation_core.py")
pc = importlib.util.module_from_spec(_s); sys.modules["presentation_core"] = pc; _s.loader.exec_module(pc)


def _deck(fmt="mobile"):
    d = pc.new_deck(fmt); d["fps"] = 10; s = d["slides"][0]; s["duration"] = 1
    for a in ("fade", "slide_left", "zoom"):
        e = pc.new_element("text", "Titre"); e["anim"] = a; s["elements"].append(e)
    s2 = pc.new_slide(); s2["duration"] = 1; s2["transition"] = "push"; s2["elements"].append(pc.new_element("shape")); d["slides"].append(s2)
    return d


@unittest.skipIf(pc.missing(pptx=True), "pillow, numpy ou python-pptx absent")
class PresentationCore(unittest.TestCase):
    def test_roundtrip_et_formats(self):
        with tempfile.TemporaryDirectory() as tmp:
            pc.save(_deck(), Path(tmp) / "a.gspres"); d = pc.load(Path(tmp) / "a.gspres")
            self.assertEqual(pc.size(d), (1080, 1920)); self.assertEqual(pc.size({**d, "format": "desktop"}), (1920, 1080)); self.assertEqual(pc.duration(d), 2)

    def test_rendu_animation_et_transition(self):
        d = _deck(); a, b = pc.render_frame(d, 0, 0.0, 0.2), pc.render_frame(d, 0, 1e9, 0.2)
        self.assertEqual(a.size, (216, 384)); self.assertNotEqual(a.tobytes(), b.tobytes())  # le texte apparaît
        self.assertEqual(pc.frame_at(d, 1.25, 0.2).size, (216, 384))  # au milieu de la poussée

    def test_exports_images_et_pptx(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = _deck(); self.assertEqual(len(pc.export_images(d, Path(tmp) / "i", 0.1)), 2)
            pc.export_pptx(d, Path(tmp) / "a.pptx")
            from pptx import Presentation
            p = Presentation(str(Path(tmp) / "a.pptx")); self.assertEqual((len(p.slides), p.slide_width, p.slide_height), (2, 6858000, 12192000))
            self.assertIn("presetClass=\"entr\"", p.slides[0]._element.xml)

    def test_import_pptx_aller_retour(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = _deck(); d["slides"][0]["elements"][0].update(text="Bonjour", size=8, align="center", bold=True, color="#ff0000", y=30)
            pc.export_pptx(d, Path(tmp) / "a.pptx"); r, lost = pc.import_pptx(Path(tmp) / "a.pptx", Path(tmp) / "m")
            self.assertEqual((lost, r["format"], len(r["slides"])), (0, "mobile", 2))
            e = r["slides"][0]["elements"][0]; self.assertEqual((e["text"], e["align"], e["bold"], e["color"], e["anim"]), ("Bonjour", "center", True, "#ff0000", "fade"))
            self.assertAlmostEqual(e["size"], 8, delta=0.1); self.assertEqual([x["anim"] for x in r["slides"][0]["elements"]], ["fade", "slide_left", "zoom"])
            self.assertEqual((r["slides"][1]["transition"], r["slides"][0]["duration"]), ("push", 1.0))

    def test_groupe_animations_differentes_et_tableau_ou_graphique_tourne(self):
        from pptx import Presentation
        with tempfile.TemporaryDirectory() as tmp:
            d = pc.new_deck("desktop"); els = d["slides"][0]["elements"]
            for i, a in enumerate(("fade", "fade", "zoom")):
                e = pc.new_element("shape"); e.update(x=5 + 20 * i, anim=a, group="g1"); els.append(e)
            t = pc.new_element("table"); t["rot"] = 30; t["anim"] = "none"; els.append(t)
            c = pc.new_element("chart"); c["rot"] = 45; c["anim"] = "none"; els.append(c)
            pc.export_pptx(d, Path(tmp) / "a.pptx")
            top = list(Presentation(str(Path(tmp) / "a.pptx")).slides[0].shapes)
            self.assertEqual(sum(1 for s in top if s.shape_type == 6), 1)  # les deux fondus restent un groupe natif ; le zoom est seul
            r, lost = pc.import_pptx(Path(tmp) / "a.pptx", Path(tmp) / "m"); got = r["slides"][0]["elements"]
            self.assertEqual(lost, 0); self.assertEqual([e["kind"] for e in got], ["shape", "shape", "shape", "table", "chart"])
            self.assertEqual([e["group"] for e in got[:3]], ["g1"] * 3); self.assertEqual([e["anim"] for e in got[:3]], ["fade", "fade", "zoom"])
            self.assertEqual((got[3]["rot"], got[4]["rot"], got[3]["rows"], got[4]["chart"]), (30, 45, t["rows"], "bar"))

    def test_import_pptx_externe_tableau(self):
        from pptx import Presentation
        from pptx.util import Inches
        with tempfile.TemporaryDirectory() as tmp:
            p = Presentation(); s = p.slides.add_slide(p.slide_layouts[5]); s.shapes.title.text = "Titre"
            s.shapes.add_table(2, 2, Inches(1), Inches(2), Inches(4), Inches(1)); p.save(str(Path(tmp) / "x.pptx"))
            r, lost = pc.import_pptx(Path(tmp) / "x.pptx", Path(tmp) / "m"); self.assertEqual(lost, 0); self.assertEqual(r["format"], "desktop"); self.assertEqual(r["slides"][0]["elements"][1]["kind"], "table")
            self.assertEqual(r["slides"][0]["elements"][0]["text"], "Titre")

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg absent")
    def test_mp4(self):
        with tempfile.TemporaryDirectory() as tmp:
            n = []; pc.export_mp4(_deck(), Path(tmp) / "a.mp4", lambda a, b: n.append(a)); self.assertGreater((Path(tmp) / "a.mp4").stat().st_size, 1000); self.assertEqual(n[-1], 20)
            with self.assertRaises(pc.Cancelled): pc.export_mp4(_deck(), Path(tmp) / "b.mp4", None, lambda: True)


if __name__ == "__main__":
    unittest.main()
