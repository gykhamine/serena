"""Logique d'édition des présentations (sans GTK) et aller-retour PowerPoint des nouveaux objets. python -m unittest tests.test_presentation_edit"""
import sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import presentation_edit as pe
import presentation_core as pc


def _els(n=3):
    return [dict(pc.new_element("shape"), x=10 * i + i * i, y=10 * i, w=8, h=8) for i in range(n)]


class Edition(unittest.TestCase):
    def test_historique(self):
        d = {"v": 0}; h = pe.History(d)
        for v in (1, 2, 3):
            d["v"] = v; h.record(d, "saisie")
        d["v"] = 4; h.record(d)
        self.assertEqual((h.undo()["v"], h.undo()["v"], h.undo(), h.redo()["v"]), (3, 0, None, 3))

    def test_groupe_ordre_collage(self):
        els = _els(); a, b, c = els
        self.assertEqual(pe.group(els, [0, 2]), [1, 2]); self.assertEqual(els[0], b); self.assertEqual(pe.expand(els, [1]), [1, 2])
        self.assertEqual(pe.reorder(els, [1, 2], -2), [0, 1]); self.assertIs(els[2], b)
        self.assertEqual(pe.reorder(els, [0, 1], 1), [1, 2])
        new = pe.paste(els, pe.copy_elements(els, [1])); self.assertEqual(len(new), 2)
        self.assertEqual(els[new[0]]["group"], els[new[1]]["group"]); self.assertNotEqual(els[new[0]]["group"], a["group"])

    def test_geometrie(self):
        els = _els(); pe.align(els, [0, 1, 2], "left"); self.assertEqual({e["x"] for e in els}, {0})
        pe.align(els, [0], "hcenter"); self.assertEqual(els[0]["x"], 46)
        els = _els(); pe.align(els, [0, 1, 2], "dist_h"); self.assertAlmostEqual(els[1]["x"] - 8, els[2]["x"] - els[1]["x"] - 8, 2)
        self.assertEqual(pe.resize((10, 10, 20, 10), "nw", -5, -5), (5, 5, 25, 15))
        self.assertEqual(pe.resize((10, 10, 20, 10), "se", 20, 0, True), (10, 10, 40, 20))
        dx, dy, g = pe.snap((45.5, 20, 10, 10), []); self.assertEqual((dx, dy, g), (-0.5, 0, [(0, 50)]))
        self.assertEqual(pe.fit(200, 100, 100, 100), (50, 0, 100, 100))

    def test_texte_et_grille(self):
        s = pe.set_style("abc def", [], 4, 7, "b", True); self.assertEqual(s, [[4, 7, {"b": True}]])
        t, s = pe.toggle_list("un\ndeux", [[3, 7, {"b": True}]], 0, 7, "number")
        self.assertEqual(t, "1. un\n2. deux"); self.assertEqual(s, [[9, 13, {"b": True}]])
        self.assertEqual(pe.toggle_list(t, s, 0, len(t), "number"), ("un\ndeux", [[3, 7, {"b": True}]]))
        self.assertEqual(pe.chart_data([["", "S"], ["a", "1 200,5"]]), (["a"], [("S", [1200.5])]))
        r = [["a"]]; pe.grid_resize(r, 1, 1); pe.grid_resize(r, -1, 0); self.assertEqual(r, [["a", ""]])

    def test_rotation_et_groupes_imbriques(self):
        els = _els(); pe.group(els, [0, 1]); pe.group(els, [0, 1, 2])
        self.assertEqual([e["group"].count("/") for e in els], [1, 1, 0])
        pe.ungroup(els, [0]); self.assertEqual(pe.expand(els, [0]), [0, 1]); self.assertEqual(els[2]["group"], "")
        e = [dict(pc.new_element("shape"), x=40, y=45, w=20, h=10)]
        pe.rotate(e, [0], 90); self.assertEqual((e[0]["rot"], pe.hit(e, 50, 58), pe.hit(e, 58, 50)), (90, 0, None))
        x, y, w, h = pe.resize_rotated((40, 45, 20, 10), "e", 0, 10, 90)
        self.assertEqual((round(w), round(h), round(x + w / 2), round(y + h / 2)), (30, 10, 50, 55))

    def test_aller_retour_sans_limites(self):
        d = pc.new_deck(); sl = d["slides"][0]; sl["notes"] = "À dire\nensuite"; els = sl["elements"]
        els += [dict(pc.new_element("shape"), x=5 + 20 * i, anim="none") for i in range(3)]; els[0]["rot"] = 30
        pe.group(els, [0, 1]); pe.group(els, [0, 1, 2])
        els += [dict(pc.new_element("shape"), y=50, anim="fade", delay=0.0), dict(pc.new_element("shape"), x=60, y=50, anim="zoom", delay=1.0)]
        pe.group(els, [3, 4]); table = pc.new_element("table"); els.append(table)
        pe.style_cells(table, 1, 1, "row", "fill", "#ff0000"); pe.style_cells(table, 2, 2, "cell", "align", "right"); pe.style_cells(table, 0, 0, "cell", "b", False)
        pc.render_frame(d, 0, 1e9, 0.2)
        with tempfile.TemporaryDirectory() as tmp:
            pc.export_pptx(d, Path(tmp) / "a.pptx"); r, lost = pc.import_pptx(Path(tmp) / "a.pptx", Path(tmp) / "m")
        got = r["slides"][0]; g = got["elements"]
        self.assertEqual((lost, got["notes"], g[0]["rot"]), (0, sl["notes"], 30))
        self.assertEqual([x["group"].count("/") for x in g[:3]], [1, 1, 0]); self.assertEqual(len({pe.outer_group(x) for x in g[:3]}), 1)
        self.assertEqual([(x["anim"], x["delay"]) for x in g[3:5]], [("fade", 0.0), ("zoom", 1.0)]); self.assertEqual(g[3]["group"], g[4]["group"])
        self.assertTrue(g[3]["group"]); self.assertEqual(g[5]["cells"], table["cells"])


@unittest.skipIf(pc.missing(pptx=True), "pillow, numpy ou python-pptx absent")
class AllerRetour(unittest.TestCase):
    def test_texte_riche_tableau_graphiques_groupe(self):
        d = pc.new_deck(); els = d["slides"][0]["elements"]
        text = pc.new_element("text", "• Un mot gras\n1. suite"); text["spans"] = [[5, 8, {"b": True, "c": "#ff0000"}]]
        els += [text, pc.new_element("table"), pc.new_element("shape"), pc.new_element("shape")]
        els += [dict(pc.new_element("chart"), chart=k) for k in pc.CHARTS]
        pe.group(els, [2, 3]); els[2]["radius"] = 25
        pc.render_frame(d, 0, 1e9, 0.3)
        with tempfile.TemporaryDirectory() as tmp:
            pc.export_pptx(d, Path(tmp) / "a.pptx"); r, lost = pc.import_pptx(Path(tmp) / "a.pptx", Path(tmp) / "m")
        got = r["slides"][0]["elements"]; self.assertEqual(lost, 0)
        self.assertEqual([e["kind"] for e in got], [e["kind"] for e in els])
        self.assertEqual((got[0]["text"], got[0]["spans"]), (text["text"], text["spans"]))
        self.assertEqual(got[1]["rows"], els[1]["rows"]); self.assertEqual(got[4]["rows"], els[4]["rows"])
        self.assertEqual([e["chart"] for e in got[4:]], list(pc.CHARTS))
        self.assertTrue(got[2]["group"] and got[2]["group"] == got[3]["group"]); self.assertEqual(got[2]["radius"], 25)
        for k in "xywh":
            self.assertAlmostEqual(got[2][k], els[2][k], 1)


if __name__ == "__main__":
    unittest.main()
