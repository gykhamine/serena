"""Tests hors GTK de l'émulateur de terminal (terminal_emu.py)."""
import unittest
from gscode_v34.terminal_emu import TermEmulator, key_bytes, mouse_bytes


def _screen(e):
    return [e.render_row(r)[0] for r in e.grid]


class TermEmuTest(unittest.TestCase):
    def test_curseur_et_effacement(self):
        e = TermEmulator(5, 20); e.feed(b"abc\x1b[2;3Hxy\x1b[1;1H\x1b[K")
        self.assertEqual(_screen(e)[:2], ["", "  xy"]); self.assertEqual((e.cx, e.cy), (0, 0))

    def test_couleurs_et_ecran_alternatif(self):
        e = TermEmulator(5, 20); e.feed(b"\x1b[31mR\x1b[0m\x1b[?1049hALT"); self.assertTrue(e.alt)
        self.assertEqual(_screen(e)[0], "ALT"); e.feed(b"\x1b[?1049l"); self.assertEqual(_screen(e)[0], "R")
        self.assertEqual(e.render_row(e.grid[0])[1][0][2][0], "#cd3131")

    def test_historique_et_region(self):
        e = TermEmulator(3, 10); e.feed(b"1\r\n2\r\n3\r\n4\r\n")
        self.assertEqual([r[0][0] for r in e.take_scrollback()], ["1", "2"])
        e.feed(b"\x1b[2;3r\x1b[3;1H\r\nz"); self.assertEqual(len(e.take_scrollback()), 0)

    def test_reponse_position_et_clavier(self):
        out = []; e = TermEmulator(5, 20, write=out.append); e.feed(b"ab\x1b[6n"); self.assertEqual(out, [b"\x1b[1;3R"])
        self.assertEqual(key_bytes("Up", "", 0, 0, 0, True), b"\x1bOA"); self.assertEqual(key_bytes("c", "c", 0, 1, 0), b"\x03")
        self.assertEqual(key_bytes("x", "x", 0, 0, 1), b"\x1bx")

    def test_souris(self):
        e = TermEmulator(5, 20); e.feed(b"\x1b[?1000h"); self.assertEqual(e.mouse, 1000)
        self.assertEqual(mouse_bytes(e, 0, 4, 2), b"\x1b[M " + bytes([37, 35])); e.feed(b"\x1b[?1006h")
        self.assertEqual(mouse_bytes(e, 0, 4, 2), b"\x1b[<0;5;3M"); self.assertEqual(mouse_bytes(e, 0, 4, 2, press=False), b"\x1b[<0;5;3m")
        self.assertEqual(mouse_bytes(e, 64, 0, 0), b"\x1b[<64;1;1M")

    def test_caracteres_larges_deux_colonnes(self):
        e = TermEmulator(3, 10); e.feed("日本a😀b".encode())
        self.assertEqual((e.cx, e.cy), (8, 0))                         # 2 + 2 + 1 + 2 + 1 colonnes
        txt, runs, spans = e.render_row(e.grid[0])
        self.assertEqual(txt, "日本a😀b"); self.assertEqual([(c, n) for _a, _b, c, n in spans], [("日", 2), ("本", 2), ("😀", 2)])
        e.feed("\x1b[1;3H".encode()); self.assertEqual(e.grid[0][2], ("本", (-1, -1, 0)))   # colonne 3 = début de « 本 »

    def test_caractere_large_en_fin_de_ligne(self):
        e = TermEmulator(3, 5); e.feed("abcd日".encode())                # « 日 » ne tient pas en colonne 5 : passe à la ligne
        self.assertEqual([e.render_row(r)[0] for r in e.grid][:2], ["abcd", "日"]); self.assertEqual((e.cx, e.cy), (2, 1))

    def test_demi_caractere_jamais_orphelin(self):
        e = TermEmulator(2, 10); e.feed("日本".encode() + b"\x1b[1;2Hx")  # x écrase la 2e moitié de « 日 »
        self.assertEqual(e.render_row(e.grid[0])[0], " x本")
        e = TermEmulator(2, 10); e.feed("日本".encode() + b"\x1b[1;1Hy")  # y écrase la 1re moitié : l'autre moitié devient vide
        self.assertEqual(e.render_row(e.grid[0])[0], "y 本")
        e = TermEmulator(2, 10); e.feed("日本".encode() + b"\x1b[1;2H\x1b[P")  # suppression d'1 cellule : plus de moitié orpheline
        self.assertNotIn("日", e.render_row(e.grid[0])[0])

    def test_accents_et_emoji_composes(self):
        e = TermEmulator(2, 10); e.feed("e\u0301x❤\ufe0f".encode())
        self.assertEqual(e.render_row(e.grid[0])[0], "e\u0301x❤\ufe0f"); self.assertEqual(e.cx, 3)

    def test_curseur_clignotant_et_forme(self):
        e = TermEmulator(2, 10); self.assertTrue(e.cur_blink); self.assertEqual(e.cur_shape, "block")
        e.feed(b"\x1b[2 q"); self.assertFalse(e.cur_blink); e.feed(b"\x1b[3 q"); self.assertTrue(e.cur_blink); self.assertEqual(e.cur_shape, "under")
        e.feed(b"\x1b[?12l"); self.assertFalse(e.cur_blink); e.feed(b"\x1b[0 q"); self.assertTrue(e.cur_blink)
        e.feed(b"ab"); on = e.render_row(e.grid[0], 1)[1]; self.assertTrue(on)                     # curseur bloc = vidéo inverse
        e.feed(b"\x1b[4 q"); self.assertEqual(e.render_row(e.grid[0], 1)[1][0][2][2] & 8, 8)       # curseur souligné

    def test_texte_clignotant_sgr5(self):
        e = TermEmulator(2, 10); e.feed(b"\x1b[5mHI\x1b[0m"); self.assertTrue(e.blink_used)
        shown = e.render_row(e.grid[0], None, "#cccccc", "#000000", True)[1]; hidden = e.render_row(e.grid[0], None, "#cccccc", "#000000", False)[1]
        self.assertEqual(shown, []); self.assertEqual(hidden[0][2][0], "#000000")                 # phase éteinte : avant-plan = fond


if __name__ == "__main__":
    unittest.main()
