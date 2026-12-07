"""Tests hors GTK de TermBufferView (terminal_emu.py) : faux Gtk.TextBuffer / TextView / Pango (aucune dépendance)."""
import sys, types, unittest
from unittest import mock

SCALE = 1024


class FakeIter:
    def __init__(self, buf, off): self.buf, self.off = buf, max(0, min(off, len(buf.text)))
    def copy(self): return FakeIter(self.buf, self.off)
    def get_offset(self): return self.off
    def ends_line(self): return self.off == len(self.buf.text) or self.buf.text[self.off] == "\n"
    def forward_to_line_end(self):
        while not self.ends_line(): self.off += 1
        return True


class FakeTable:
    def __init__(self): self.t = {}
    def lookup(self, n): return self.t.get(n)


class FakeBuffer:
    def __init__(self): self.text, self.tags, self.table = "", [], FakeTable()
    selected = False
    def get_has_selection(self): return self.selected
    def get_tag_table(self): return self.table
    def create_tag(self, name, **kw): self.table.t[name] = kw; return kw
    def get_line_count(self): return self.text.count("\n") + 1
    def get_start_iter(self): return FakeIter(self, 0)
    def get_end_iter(self): return FakeIter(self, len(self.text))
    def get_iter_at_offset(self, o): return FakeIter(self, o)
    def get_iter_at_line(self, n):
        off = 0
        for _ in range(n):
            k = self.text.find("\n", off)
            if k < 0: return self.get_end_iter()
            off = k + 1
        return FakeIter(self, off)
    def delete(self, a, b):
        n = b.off - a.off; self.text = self.text[:a.off] + self.text[b.off:]
        f = lambda o: o if o <= a.off else (a.off if o <= b.off else o - n)         # nouvelle position d'un décalage
        self.tags = [(nm, f(s), f(e)) for nm, s, e in self.tags if f(e) > f(s)]
    def insert(self, it, text):
        self.text = self.text[:it.off] + text + self.text[it.off:]
        self.tags = [(n, s + len(text) if s >= it.off else s, e + len(text) if e > it.off else e) for n, s, e in self.tags]
    def apply_tag_by_name(self, name, a, b): self.tags.append((name, a.off, b.off))
    def tags_at(self, off): return sorted(n for n, s, e in self.tags if s <= off < e)


class FakeLayout:
    def __init__(self, text): self.text = text
    def get_size(self):
        w = sum((1000 if ord(c) >= 0x3000 else 600) for c in self.text)      # « M » = 600, japonais/emoji = 1000 (police de secours)
        return (w * SCALE // 100, 16 * SCALE)


class FakeView:
    mapped = True; root = object()
    def create_pango_layout(self, text): return FakeLayout(text)
    def get_mapped(self): return self.mapped
    def get_root(self): return self.root


def _fake_modules():
    pango = types.SimpleNamespace(SCALE=SCALE, Style=types.SimpleNamespace(ITALIC=2), Underline=types.SimpleNamespace(SINGLE=1))
    repo = types.ModuleType("gi.repository"); repo.Pango = pango
    repo.GLib = types.SimpleNamespace(timeout_add=lambda ms, fn: 7, source_remove=lambda i: None)
    gi = types.ModuleType("gi"); gi.repository = repo
    url = types.ModuleType("gscode_v34.url_links"); url.tag_urls = lambda buf, off=0: None
    return {"gi": gi, "gi.repository": repo, "gscode_v34.url_links": url}


class TermViewTest(unittest.TestCase):
    def setUp(self):
        p = mock.patch.dict(sys.modules, _fake_modules()); p.start(); self.addCleanup(p.stop)
        from gscode_v34.terminal_emu import TermEmulator, TermBufferView
        self.emu = TermEmulator(3, 12); self.buf = FakeBuffer(); self.view = FakeView()
        self.tbv = TermBufferView(self.buf, self.emu, view=self.view)

    def lines(self): return self.buf.text.split("\n")

    def test_largeur_exacte_des_caracteres_larges(self):
        self.emu.feed("ab日本é😀c".encode()); self.tbv.update()
        self.assertEqual(self.lines()[0].rstrip(), "ab日本é😀c")
        # 2 colonnes = 2 x 600 = 1200 ; police de secours 1000 -> +200 (unités /SCALE*100 : delta cohérent), é déjà à 1 colonne : aucun tag
        tags = sorted((s, e, n) for n, s, e in self.buf.tags if n.startswith("tls"))
        self.assertEqual([(s, e) for s, e, _n in tags], [(2, 4), (5, 6)])                           # « 日本 » fusionnés (une plage), é intact, puis « 😀 »
        self.assertGreater(self.buf.table.t[tags[0][2]]["letter_spacing"], 0); self.assertEqual(self.buf.tags_at(4), [])   # é (offset 4) sans tag

    def test_curseur_clignote_et_reste_allume_a_la_frappe(self):
        self.emu.feed(b"ab"); self.tbv.update()
        cursor_tags = lambda: [n for n in self.buf.tags_at(2)]
        self.assertTrue(self.tbv.blink_on); self.assertTrue(cursor_tags())                          # allumé : cellule en vidéo inverse (curseur à la colonne 3)
        self.assertTrue(self.tbv._tick()); self.assertFalse(self.tbv.blink_on); self.assertEqual(cursor_tags(), [])   # éteint
        self.assertTrue(self.tbv._tick()); self.assertTrue(self.tbv.blink_on); self.assertTrue(cursor_tags())         # rallumé
        self.tbv._tick(); self.emu.feed(b"c"); self.tbv.update(); self.assertTrue(self.tbv.blink_on)                  # déplacé : allumé

    def test_curseur_fixe_si_le_programme_le_demande(self):
        self.emu.feed(b"\x1b[2 qab"); self.tbv.update(); self.assertTrue(self.tbv._tick()); self.assertTrue(self.buf.tags_at(2))   # steady : jamais éteint
        self.emu.feed(b"\x1b[?25l"); self.tbv.update(); self.assertTrue(self.tbv._tick())                                        # masqué : rien à clignoter

    def test_texte_sgr5_clignote(self):
        self.emu.feed(b"\x1b[5mHI\x1b[0m"); self.tbv.update(); self.tbv.blink_on = True
        self.emu.feed(b"\x1b[3;1H\x1b[?25l"); self.tbv.update()                                    # curseur masqué ailleurs
        self.tbv._tick(); self.assertFalse(self.tbv.blink_on)
        self.assertTrue(any(n.startswith("tf") or n.startswith("tb") for n in self.buf.tags_at(0)))   # phase éteinte : avant-plan = fond

    def test_selection_jamais_annulee_par_le_clignotement(self):
        self.emu.feed(b"ab"); self.tbv.update(); before = (self.buf.text, list(self.buf.tags)); self.buf.selected = True
        self.assertTrue(self.tbv._tick()); self.assertEqual((self.buf.text, self.buf.tags), before); self.assertTrue(self.tbv.blink_on)   # rien réécrit
        self.buf.selected = False; self.tbv._tick(); self.assertFalse(self.tbv.blink_on)                                              # reprend après

    def test_minuterie_arret_si_vue_detruite(self):
        self.view.root = None; self.assertFalse(self.tbv._tick()); self.view.root = object()
        self.view.mapped = False; self.assertTrue(self.tbv._tick())                                 # invisible : on attend sans réécrire


if __name__ == "__main__":
    unittest.main()
