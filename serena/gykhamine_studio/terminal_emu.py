"""Émulation de terminal (VT100/xterm) pour NativeTtyTerminal — pur Python, aucune dépendance.

Principe : la sortie du pty est lue telle quelle (octets) et interprétée ici ; l'écran est une grille
lignes x colonnes (curseur, couleurs, écran alternatif, région de défilement...). Vim, nano, htop, less,
top, mc, tmux... s'affichent donc comme dans un vrai terminal Linux. Ce module ne dépend pas de GTK
(testable seul) ; l'affichage dans le Gtk.TextView est fait par TermBufferView (fin de fichier).
Les réponses que le programme attend du terminal (position du curseur, identité) sortent par `write`.
"""
import codecs, os, threading, unicodedata

DEF = (-1, -1, 0)                 # style par défaut : (avant-plan, fond, drapeaux)
BOLD, DIM, ITALIC, UNDER, BLINK, REVERSE, INVIS, STRIKE = 1, 2, 4, 8, 16, 32, 64, 128
BLANK = (" ", DEF)
RGB = 0x1000000                   # couleur vraie : RGB | 0xRRGGBB ; sinon 0-255 = palette, -1 = défaut
_ANSI16 = ["#000000", "#cd3131", "#0dbc79", "#e5e510", "#2472c8", "#bc3fbc", "#11a8cd", "#e5e5e5",
           "#666666", "#f14c4c", "#23d18b", "#f5f543", "#3b8eea", "#d670d6", "#29b8db", "#ffffff"]
# Jeu graphique DEC (ESC ( 0) : cadres dessinés par ncurses/mc/dialog en mode non-UTF-8
_DEC_GFX = dict(zip("`abcdefghijklmnopqrstuvwxyz{|}~", "◆▒␉␌␍␊°±␤␋┘┐┌└┼⎺⎻─⎼⎽├┤┴┬│≤≥π≠£·"))


def color_hex(c, default):
    """Style de couleur -> '#rrggbb'."""
    if c < 0: return default
    if c & RGB: return "#%06x" % (c & 0xFFFFFF)
    if c < 16: return _ANSI16[c]
    if c < 232:
        c -= 16; lv = (0, 95, 135, 175, 215, 255)
        return "#%02x%02x%02x" % (lv[c // 36], lv[(c // 6) % 6], lv[c % 6])
    g = 8 + (c - 232) * 10
    return "#%02x%02x%02x" % (g, g, g)


def _width(ch):
    if ord(ch) < 0x300: return 1
    if unicodedata.combining(ch) or unicodedata.category(ch) in ("Mn", "Me", "Cf"): return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def _wide(ch):
    """Cellule de tête d'un caractère large (japonais, chinois, coréen, emoji...) : il occupe 2 colonnes."""
    return bool(ch) and ord(ch[0]) >= 0x1100 and _width(ch[0]) == 2


class TermEmulator:
    def __init__(self, rows=24, cols=80, write=None, scrollback=5000):
        self.rows, self.cols, self.write, self.max_sb = rows, cols, write or (lambda b: None), scrollback
        self.dec = codecs.getincrementaldecoder("utf-8")("replace")
        self.sb_out = []                    # lignes sorties par le haut depuis le dernier affichage
        self.sb_cleared = False             # CSI 3 J : l'historique doit être vidé
        self.alt = False
        self._saved_main = None
        self.title = None
        self.reset()

    # ── état ────────────────────────────────────────────────────────────
    def reset(self):
        self.grid = [self._blank_row() for _ in range(self.rows)]
        self.dirty = set(range(self.rows)); self.scrolled = False
        self.cx = self.cy = 0; self.style = DEF; self.wrap_pending = False
        self.top, self.bot = 0, self.rows - 1
        self.tabs = set(range(8, self.cols, 8))
        self.saved = (0, 0, DEF, 0, 0); self.cur_visible = True
        self.autowrap = True; self.app_cursor = False; self.origin = False; self.insert = False
        self.bracketed = False; self.charsets = ["B", "B"]; self.gl = 0; self.mouse = 0; self.mouse_sgr = False
        self.cur_blink, self.cur_shape, self.blink_used = True, "block", False   # curseur clignotant par défaut (DECSCUSR / mode 12 le changent)
        self.state = "ground"; self.buf = ""; self.osc = ""

    def _blank_row(self, style=DEF):
        return [(" ", style)] * self.cols

    def _erase_style(self):
        return (-1, self.style[1], 0)      # effacement avec la couleur de fond courante (BCE)

    def mark_all(self): self.dirty = set(range(self.rows))

    def resize(self, rows, cols):
        rows, cols = max(rows, 2), max(cols, 10)
        if (rows, cols) == (self.rows, self.cols): return
        if not self.alt:                                    # le bas de l'écran reste visible : le haut part dans l'historique
            while self.cy >= rows:
                self._push_sb(self.grid.pop(0)); self.cy -= 1
        else:
            while self.cy >= rows: self.grid.pop(0); self.cy -= 1
        del self.grid[rows:]                                  # lignes en trop sous le curseur
        self.rows, self.cols = rows, cols
        self.grid = [(r + [BLANK] * cols)[:cols] for r in self.grid]
        while len(self.grid) < rows: self.grid.append(self._blank_row())
        self.top, self.bot = 0, rows - 1; self.cx = min(self.cx, cols - 1); self.wrap_pending = False
        self.tabs = set(range(8, cols, 8)); self.mark_all(); self.scrolled = True

    def _push_sb(self, row):
        self.sb_out.append(row)
        if len(self.sb_out) > self.max_sb: del self.sb_out[:len(self.sb_out) - self.max_sb]

    # ── entrée : octets du pty ──────────────────────────────────────────
    def feed(self, data):
        for ch in self.dec.decode(data):
            self._char(ch)

    def _char(self, ch):
        st, o = self.state, ord(ch)
        if o == 0x18 or o == 0x1a: self.state = "ground"; return       # CAN/SUB : annule la séquence
        if st in ("str", "osc"):                                      # OSC / DCS / APC jusqu'à BEL ou ST
            if o == 7 or o == 0x9c: self._end_osc()
            elif o == 0x1b: self.state = "str_esc"
            else: self.osc += ch if len(self.osc) < 4096 else ""
            return
        if st == "str_esc":
            self._end_osc()
            if ch != "\\": self._esc(ch)
            return
        if o == 0x1b: self.state = "esc"; return
        if o < 0x20 and st != "ground":                               # contrôle au milieu d'une séquence : exécuté quand même
            self._ctl(o); return
        if st == "ground":
            if o < 0x20 or o == 0x7f: self._ctl(o)
            else: self._print(ch)
        elif st == "esc": self._esc(ch)
        elif st == "esc_i":                                           # ESC ( 0, ESC ) B ...
            if self.buf in "()": self.charsets[0 if self.buf == "(" else 1] = ch
            self.state = "ground"
        elif st == "csi":
            if "@" <= ch <= "~": self._csi(ch); self.state = "ground"
            elif len(self.buf) < 64: self.buf += ch

    def _end_osc(self):
        s, self.osc, self.state = self.osc, "", "ground"
        if s[:2] in ("0;", "2;"): self.title = s[2:]

    def _ctl(self, o):
        if o == 8: self.cx = max(0, self.cx - 1); self.wrap_pending = False
        elif o == 9:
            n = self.cx + 1
            while n < self.cols - 1 and n not in self.tabs: n += 1
            self.cx = min(n, self.cols - 1)
        elif o in (10, 11, 12): self._index()
        elif o == 13: self.cx = 0; self.wrap_pending = False
        elif o == 14: self.gl = 1
        elif o == 15: self.gl = 0

    def _esc(self, ch):
        self.state = "ground"
        if ch == "[": self.state, self.buf = "csi", ""
        elif ch in "]PX^_": self.state, self.osc = ("osc" if ch == "]" else "str"), ""
        elif ch in "()": self.state, self.buf = "esc_i", ch
        elif ch in "*+-./#%": self.state, self.buf = "esc_i", "x"       # désignations ignorées (1 octet à consommer)
        elif ch == "7": self.saved = (self.cx, self.cy, self.style, self.gl, int(self.origin))
        elif ch == "8": self._restore_cursor()
        elif ch == "D": self._index()
        elif ch == "E": self.cx = 0; self._index()
        elif ch == "M": self._rindex()
        elif ch == "H": self.tabs.add(self.cx)
        elif ch == "c": self.reset()

    def _restore_cursor(self):
        self.cx, self.cy, self.style, self.gl, o = self.saved
        self.origin = bool(o); self.cx = min(self.cx, self.cols - 1); self.cy = min(self.cy, self.rows - 1); self.wrap_pending = False

    # ── affichage d'un caractère ────────────────────────────────────────
    def _print(self, ch):
        if self.charsets[self.gl] == "0": ch = _DEC_GFX.get(ch, ch)
        w = _width(ch)
        if w == 0:                                                    # accent combinant : collé au caractère précédent
            x = self.cx - 1 if not self.wrap_pending else self.cx
            if 0 <= x < self.cols and self.grid[self.cy][x][0]:
                c, s = self.grid[self.cy][x]; self.grid[self.cy][x] = (c + ch, s); self.dirty.add(self.cy)
            return
        if self.wrap_pending:
            if self.autowrap: self.cx = 0; self._index()
            self.wrap_pending = False
        if self.cx + w > self.cols:
            if self.autowrap: self.cx = 0; self._index()
            else: self.cx = self.cols - w
        row = self.grid[self.cy]; self._unwide(row, self.cx, w)
        if self.insert: row[self.cx:] = ([(ch, self.style)] + [("", self.style)] * (w - 1) + row[self.cx:])[:self.cols - self.cx]
        else:
            row[self.cx] = (ch, self.style)
            if w == 2: row[self.cx + 1] = ("", self.style)            # 2e cellule d'un caractère large
        self.dirty.add(self.cy)
        self.cx += w
        if self.cx >= self.cols: self.cx = self.cols - 1; self.wrap_pending = True

    def _unwide(self, row, x, w):
        """Écrire sur une moitié de caractère large efface l'autre moitié (jamais de demi-caractère orphelin)."""
        if row[x][0] == "" and x > 0: row[x - 1] = (" ", row[x - 1][1])
        e = x + w
        if e < self.cols and row[e][0] == "": row[e] = (" ", row[e][1])

    # ── défilement ──────────────────────────────────────────────────────
    def _index(self):
        if self.cy == self.bot: self._scroll_up(1)
        elif self.cy < self.rows - 1: self.cy += 1

    def _rindex(self):
        if self.cy == self.top: self._scroll_down(1)
        elif self.cy > 0: self.cy -= 1

    def _scroll_up(self, n):
        n = min(n, self.bot - self.top + 1)
        for _ in range(n):
            gone = self.grid.pop(self.top)
            if self.top == 0 and self.bot == self.rows - 1 and not self.alt: self._push_sb(gone); self.scrolled = True
            self.grid.insert(self.bot, self._blank_row(self._erase_style()))
        self.dirty.update(range(self.top, self.bot + 1))

    def _scroll_down(self, n):
        n = min(n, self.bot - self.top + 1)
        for _ in range(n):
            self.grid.pop(self.bot); self.grid.insert(self.top, self._blank_row(self._erase_style()))
        self.dirty.update(range(self.top, self.bot + 1))

    # ── séquences CSI ───────────────────────────────────────────────────
    def _csi(self, f):
        b = self.buf; priv = b[:1] if b[:1] in "?><=!" else ""
        b = b[len(priv):]; inter = ""
        while b and b[-1] in " !\"#$%&'()*+,-./": inter = b[-1] + inter; b = b[:-1]
        a = []
        for p in b.split(";"):
            try: a.append(int(p.split(":")[0]) if p else 0)
            except ValueError: a.append(0)
        if not a: a = [0]
        p1 = a[0] or 1
        if priv == "?" and f in "hl": self._modes(a, f == "h"); return
        if priv and f not in "cnJK": return
        if inter and f not in "pq": return
        if f == "m" and not priv: self._sgr(b.replace(":", ";"))
        elif f == "A": self._move(self.cx, self.cy - p1, True)
        elif f in "Be": self._move(self.cx, self.cy + p1, True)
        elif f in "Ca": self._move(self.cx + p1, self.cy)
        elif f == "D": self._move(self.cx - p1, self.cy)
        elif f == "E": self._move(0, self.cy + p1, True)
        elif f == "F": self._move(0, self.cy - p1, True)
        elif f in "G`": self._move(p1 - 1, self.cy)
        elif f in "Hf":
            r = (a[0] or 1) - 1; c = ((a[1] if len(a) > 1 else 0) or 1) - 1
            if self.origin: r += self.top
            self._move(c, r)
        elif f == "d": self._move(self.cx, p1 - 1 + (self.top if self.origin else 0))
        elif f == "J": self._erase_display(a[0])
        elif f == "K": self._erase_line(a[0])
        elif f == "L": self._ins_lines(p1)
        elif f == "M": self._del_lines(p1)
        elif f == "P": self._del_chars(p1)
        elif f == "@": self._ins_chars(p1)
        elif f == "X": self._fill(self.cy, self.cx, min(self.cx + p1, self.cols))
        elif f == "S": self._scroll_up(p1)
        elif f == "T": self._scroll_down(p1)
        elif f == "r":
            t = (a[0] or 1) - 1; bt = ((a[1] if len(a) > 1 else 0) or self.rows) - 1
            if 0 <= t < bt < self.rows: self.top, self.bot = t, bt
            else: self.top, self.bot = 0, self.rows - 1
            self._move(0, self.top if self.origin else 0)
        elif f == "s": self.saved = (self.cx, self.cy, self.style, self.gl, int(self.origin))
        elif f == "u": self._restore_cursor()
        elif f == "g": self.tabs.clear() if a[0] == 3 else self.tabs.discard(self.cx)
        elif f == "h" and 4 in a: self.insert = True
        elif f == "l" and 4 in a: self.insert = False
        elif f == "n" and not priv:
            if a[0] == 6: self.write(("\x1b[%d;%dR" % (self.cy - (self.top if self.origin else 0) + 1, self.cx + 1)).encode())
            elif a[0] == 5: self.write(b"\x1b[0n")
        elif f == "q" and inter == " ": self.cur_blink, self.cur_shape = a[0] in (0, 1, 3, 5), "under" if a[0] in (3, 4) else "block"
        elif f == "c":
            if priv == ">": self.write(b"\x1b[>0;276;0c")
            elif not priv and a[0] == 0: self.write(b"\x1b[?62;c")

    def _move(self, x, y, vertical=False):
        lo, hi = (self.top, self.bot) if self.origin else (0, self.rows - 1)
        if vertical and not self.origin:                               # le curseur ne traverse pas la région de défilement
            lo, hi = (self.top, self.bot) if self.top <= self.cy <= self.bot else (0, self.rows - 1)
        self.cx = max(0, min(x, self.cols - 1)); self.cy = max(lo, min(y, hi)); self.wrap_pending = False

    def _fill(self, y, x0, x1, style=None):
        st = style or self._erase_style(); row = self.grid[y]
        for x in range(max(x0, 0), min(x1, self.cols)): row[x] = (" ", st)
        self.dirty.add(y)

    def _erase_display(self, m):
        if m == 0:
            self._fill(self.cy, self.cx, self.cols)
            for y in range(self.cy + 1, self.rows): self._fill(y, 0, self.cols)
        elif m == 1:
            for y in range(self.cy): self._fill(y, 0, self.cols)
            self._fill(self.cy, 0, self.cx + 1)
        elif m in (2, 3):
            for y in range(self.rows): self._fill(y, 0, self.cols)
            if m == 3: self.sb_cleared = True; self.sb_out.clear()

    def _erase_line(self, m):
        if m == 0: self._fill(self.cy, self.cx, self.cols)
        elif m == 1: self._fill(self.cy, 0, self.cx + 1)
        else: self._fill(self.cy, 0, self.cols)

    def _ins_lines(self, n):
        if not self.top <= self.cy <= self.bot: return
        for _ in range(min(n, self.bot - self.cy + 1)):
            self.grid.pop(self.bot); self.grid.insert(self.cy, self._blank_row(self._erase_style()))
        self.dirty.update(range(self.cy, self.bot + 1)); self.cx = 0; self.wrap_pending = False

    def _del_lines(self, n):
        if not self.top <= self.cy <= self.bot: return
        for _ in range(min(n, self.bot - self.cy + 1)):
            self.grid.pop(self.cy); self.grid.insert(self.bot, self._blank_row(self._erase_style()))
        self.dirty.update(range(self.cy, self.bot + 1)); self.cx = 0; self.wrap_pending = False

    def _del_chars(self, n):
        row = self.grid[self.cy]; n = min(n, self.cols - self.cx)
        row[self.cx:] = row[self.cx + n:] + [(" ", self._erase_style())] * n; self.dirty.add(self.cy)

    def _ins_chars(self, n):
        row = self.grid[self.cy]; n = min(n, self.cols - self.cx)
        row[self.cx:] = ([(" ", self._erase_style())] * n + row[self.cx:])[:self.cols - self.cx]; self.dirty.add(self.cy)

    # ── modes DEC (CSI ? n h/l) ─────────────────────────────────────────
    def _modes(self, nums, on):
        for n in nums:
            if n == 1: self.app_cursor = on
            elif n == 6: self.origin = on; self._move(0, self.top if on else 0)
            elif n == 7: self.autowrap = on
            elif n == 12: self.cur_blink = on
            elif n == 25: self.cur_visible = on; self.dirty.add(self.cy)
            elif n in (47, 1047, 1049): self._alt_screen(on, n == 1049)
            elif n == 2004: self.bracketed = on
            elif n in (1000, 1002, 1003): self.mouse = n if on else 0
            elif n == 1006: self.mouse_sgr = on

    def _alt_screen(self, on, save_cursor):
        if on == self.alt: return
        if on:
            self._saved_main = (self.grid, self.top, self.bot, (self.cx, self.cy, self.style, self.gl, int(self.origin)))
            self.alt = True; self.grid = [self._blank_row() for _ in range(self.rows)]
            self.top, self.bot = 0, self.rows - 1
            if save_cursor: self.cx = self.cy = 0
        else:
            self.alt = False
            g, self.top, self.bot, cur = self._saved_main; self._saved_main = None
            self.grid = [(r + [BLANK] * self.cols)[:self.cols] for r in g][:self.rows]
            while len(self.grid) < self.rows: self.grid.append(self._blank_row())
            self.top, self.bot = 0, self.rows - 1
            if save_cursor: self.saved = cur; self._restore_cursor()
        self.wrap_pending = False; self.mark_all(); self.scrolled = True

    # ── SGR (couleurs et attributs) ─────────────────────────────────────
    def _sgr(self, params):
        a = [int(p) if p.isdigit() else 0 for p in params.split(";")] if params else [0]
        fg, bg, fl = self.style; i = 0
        while i < len(a):
            n = a[i]
            if n == 0: fg, bg, fl = -1, -1, 0
            elif n in (1, 2, 3, 4, 5, 6, 7, 8, 9):
                fl |= {1: BOLD, 2: DIM, 3: ITALIC, 4: UNDER, 5: BLINK, 6: BLINK, 7: REVERSE, 8: INVIS, 9: STRIKE}[n]
                if n in (5, 6): self.blink_used = True
            elif n in (22, 23, 24, 25, 27, 28, 29): fl &= ~{22: BOLD | DIM, 23: ITALIC, 24: UNDER, 25: BLINK, 27: REVERSE, 28: INVIS, 29: STRIKE}[n]
            elif 30 <= n <= 37: fg = n - 30
            elif 40 <= n <= 47: bg = n - 40
            elif 90 <= n <= 97: fg = n - 90 + 8
            elif 100 <= n <= 107: bg = n - 100 + 8
            elif n == 39: fg = -1
            elif n == 49: bg = -1
            elif n in (38, 48) and i + 1 < len(a):
                if a[i + 1] == 5 and i + 2 < len(a): c = min(a[i + 2], 255); i += 2
                elif a[i + 1] == 2 and i + 4 < len(a):
                    c = RGB | (min(a[i + 2], 255) << 16) | (min(a[i + 3], 255) << 8) | min(a[i + 4], 255); i += 4
                else: c = None
                if c is not None:
                    if n == 38: fg = c
                    else: bg = c
            i += 1
        self.style = (fg, bg, fl)

    # ── lecture de l'écran (affichage) ──────────────────────────────────
    def render_row(self, row, cursor_x=None, default_fg="#cccccc", default_bg="#000000", blink=True):
        """Ligne de cellules -> (texte, [(début, fin, (fg, bg, drapeaux visibles))], [(début, fin, grappe, cellules)]).
        Seuls les styles non défaut sont listés. Les blancs finaux sans fond particulier sont supprimés (sauf jusqu'au curseur).
        3e liste : chaque grappe non ASCII avec le nombre de colonnes qu'elle doit occuper (2 pour un caractère large) : l'affichage
        règle sa largeur pour que toutes les colonnes restent alignées. `blink` faux = texte SGR 5 masqué (phase éteinte)."""
        n, w = len(row), len(row)
        while n > 0 and row[n - 1][0] in (" ", "") and row[n - 1][1][1] == -1 and not row[n - 1][1][2] & (REVERSE | UNDER | STRIKE): n -= 1
        if cursor_x is not None:
            if 0 < cursor_x < w and row[cursor_x][0] == "": cursor_x -= 1      # curseur sur la 2e moitié d'un caractère large
            n = max(n, cursor_x + 1)
        out, runs, spans, pos, cur = [], [], [], 0, None
        for x in range(n):
            ch, (fg, bg, fl) = row[x] if x < w else BLANK
            if ch == "":
                if x > 0 and _wide(row[x - 1][0]): continue            # 2e cellule d'un caractère large
                ch = " "                                               # moitié orpheline (écrasée) : cellule vide
            cells = 1
            if _wide(ch):
                if x + 1 < w and row[x + 1][0] == "": cells = 2
                else: ch = " "
            here = x == cursor_x
            if here and self.cur_shape == "under": fl |= UNDER
            rev = bool(fl & REVERSE) != (here and self.cur_shape != "under")
            f = color_hex(fg, default_fg); g = color_hex(bg, default_bg)
            if rev: f, g = g, f
            if fl & INVIS or (fl & BLINK and not blink): f = g
            key = (f if f != default_fg else None, g if g != default_bg else None, fl & (BOLD | DIM | ITALIC | UNDER | STRIKE))
            if key != cur:
                if cur and cur != (None, None, 0): runs.append((start, pos, cur))
                cur, start = key, pos
            out.append(ch)
            if ord(ch[0]) > 0x7f: spans.append((pos, pos + len(ch), ch, cells))
            pos += len(ch)
        if cur and cur != (None, None, 0): runs.append((start, pos, cur))
        return "".join(out), runs, spans

    def take_scrollback(self):
        rows, self.sb_out = self.sb_out, []
        return rows


# ═══════════════════════════════════════════════════════════════════════
#  Touches -> octets (clavier xterm) : partagé, aucune dépendance GTK
# ═══════════════════════════════════════════════════════════════════════
_KEYS = {"Up": "A", "Down": "B", "Right": "C", "Left": "D", "Home": "H", "End": "F"}
_TILDE = {"Insert": 2, "Delete": 3, "Page_Up": 5, "Page_Down": 6, "F5": 15, "F6": 17, "F7": 18, "F8": 19, "F9": 20, "F10": 21, "F11": 23, "F12": 24}
_SS3 = {"F1": "P", "F2": "Q", "F3": "R", "F4": "S"}


def key_bytes(name, char, shift, ctrl, alt, app_cursor=False):
    """name = nom GDK de la touche (ex. « Up », « F5 », « a »), char = caractère imprimable ou ''. Renvoie les octets à écrire sur le pty."""
    mod = 1 + (1 if shift else 0) + (2 if alt else 0) + (4 if ctrl else 0)
    if name in _KEYS:
        c = _KEYS[name]
        if mod > 1: return ("\x1b[1;%d%s" % (mod, c)).encode()
        return ("\x1bO" + c if app_cursor else "\x1b[" + c).encode()
    if name in _TILDE: return ("\x1b[%d%s~" % (_TILDE[name], ";%d" % mod if mod > 1 else "")).encode()
    if name in _SS3: return ("\x1b[1;%d%s" % (mod, _SS3[name]) if mod > 1 else "\x1bO" + _SS3[name]).encode()
    base = {"Return": "\r", "KP_Enter": "\r", "BackSpace": "\x7f", "Tab": "\t", "ISO_Left_Tab": "\x1b[Z", "Escape": "\x1b"}.get(name)
    if base is None:
        if not char: return b""
        if ctrl and len(char) == 1:
            o = ord(char.lower()) if char.isalpha() else ord(char)
            if 97 <= o <= 122: base = chr(o - 96)
            elif char in "@ 2": base = "\x00"
            elif char in "[{": base = "\x1b"
            elif char in "\\|": base = "\x1c"
            elif char in "]}": base = "\x1d"
            elif char in "^~6": base = "\x1e"
            elif char in "_-/7": base = "\x1f"
            elif char == "?": base = "\x7f"
            else: base = char
        else: base = char
    if name == "BackSpace" and ctrl: base = "\x08"
    if name == "Tab" and shift: base = "\x1b[Z"
    return (("\x1b" if alt and not base.startswith("\x1b") else "") + base).encode()


# ═══════════════════════════════════════════════════════════════════════
#  Affichage dans un Gtk.TextBuffer (aucune autre structure de la fenêtre n'est touchée)
# ═══════════════════════════════════════════════════════════════════════
def _ligne(buf, n: int):
    """Position au début de la ligne n. GTK 4 renvoie (trouvé, position), GTK 3 la position seule."""
    r = buf.get_iter_at_line(n)
    return r[1] if isinstance(r, tuple) else r


class TermBufferView:
    """Reflète un TermEmulator dans un Gtk.TextBuffer : historique (lignes sorties par le haut) puis écran courant.
    Seules les lignes modifiées sont réécrites ; couleurs/attributs via des Gtk.TextTag créés à la demande.
    `view` (le Gtk.TextView) sert à mesurer la police : chaque caractère non ASCII (japonais, emoji, cadres...) est réglé
    pour occuper exactement ses colonnes (letter-spacing), donc rien ne décale les colonnes qui suivent."""
    def __init__(self, buf, emu, fg="#cccccc", bg="#000000", view=None):
        self.buf, self.emu, self.fg, self.bg, self.view = buf, emu, fg, bg, view
        self.sb_n = 0                                     # nombre de lignes d'historique au début du buffer
        self.blink_on, self._blink_id, self._cw, self._wd, self._pos = True, 0, 0, {}, (-1, -1)
        self._metrics(); self._rebuild()

    def _metrics(self):
        """Largeur d'une cellule en unités Pango ; si elle change (police, zoom), les réglages mémorisés sont refaits. Vrai si changée."""
        if self.view is None: return False
        from gi.repository import Pango
        cw = round(measure(self.view)[0] * Pango.SCALE)
        if cw == self._cw: return False
        self._cw, self._wd = cw, {}
        return True

    def _delta(self, cluster, cells):
        """Espacement (unités Pango) à ajouter à une grappe pour qu'elle occupe exactement `cells` colonnes ; 0 sous 0,5 px."""
        k = (cluster, cells); d = self._wd.get(k)
        if d is None:
            from gi.repository import Pango
            d = cells * self._cw - self.view.create_pango_layout(cluster).get_size()[0]
            d = 0 if abs(d) < Pango.SCALE // 2 else d; self._wd[k] = d
        return d

    def _tags(self, key):
        from gi.repository import Pango
        f, g, fl = key; names = []
        table = self.buf.get_tag_table()
        def tag(name, **kw):
            if table.lookup(name) is None: self.buf.create_tag(name, **kw)
            names.append(name)
        if f: tag("tf" + f, foreground=f)
        if g: tag("tb" + g, background=g)
        if fl & BOLD: tag("t-bold", weight=700)
        if fl & ITALIC: tag("t-italic", style=Pango.Style.ITALIC)
        if fl & UNDER: tag("t-under", underline=Pango.Underline.SINGLE)
        if fl & STRIKE: tag("t-strike", strikethrough=True)
        if fl & DIM and not f: tag("t-dim", foreground="#888888")
        return names

    def _spaced(self, base, spans):
        """Applique les espacements des grappes non ASCII (celles déjà à la bonne largeur n'en reçoivent pas), par plages contiguës."""
        table, cur = self.buf.get_tag_table(), None             # cur = [nom de tag, début, fin]
        def flush():
            if cur: self.buf.apply_tag_by_name(cur[0], self.buf.get_iter_at_offset(base + cur[1]), self.buf.get_iter_at_offset(base + cur[2]))
        for a, b, cl, n in spans:
            d = self._delta(cl, n)
            if not d: flush(); cur = None; continue
            name = "tls%d" % d
            if cur and cur[0] == name and cur[2] == a: cur[2] = b; continue
            flush()
            if table.lookup(name) is None: self.buf.create_tag(name, letter_spacing=d)
            cur = [name, a, b]
        flush()

    def _put(self, line, text, runs, spans=()):
        """Remplace le contenu de la ligne `line` (sans toucher au saut de ligne)."""
        buf = self.buf
        start = _ligne(buf, line); end = start.copy()
        if not end.ends_line(): end.forward_to_line_end()
        buf.delete(start, end)
        start = _ligne(buf, line); buf.insert(start, text)
        base = _ligne(buf, line).get_offset()
        for a, b, key in runs:
            for name in self._tags(key):
                buf.apply_tag_by_name(name, buf.get_iter_at_offset(base + a), buf.get_iter_at_offset(base + b))
        if spans and self._cw: self._spaced(base, spans)

    def _cursor_x(self, y):
        e = self.emu
        return min(e.cx, e.cols - 1) if (e.cur_visible and y == e.cy and (self.blink_on or not e.cur_blink)) else None

    def _row(self, r, y=None):
        """(texte, styles, grappes) d'une ligne de la grille, avec le curseur si `y` est sa ligne."""
        return self.emu.render_row(r, None if y is None else self._cursor_x(y), self.fg, self.bg, self.blink_on)

    def _rebuild(self):
        """Réécrit tout l'écran (taille, écran alternatif, défilement) sous l'historique."""
        buf, e = self.buf, self.emu
        start = _ligne(buf, self.sb_n) if self.sb_n < buf.get_line_count() else buf.get_end_iter()
        buf.delete(start, buf.get_end_iter())
        buf.insert(buf.get_end_iter(), "\n" * (e.rows - 1))
        for y in range(e.rows): self._put(self.sb_n + y, *self._row(e.grid[y], y))
        e.dirty.clear(); self._last_cy = e.cy

    def update(self):
        """Applique les changements de l'émulateur au buffer. Renvoie l'offset du début de l'écran (pour tag_urls)."""
        buf, e = self.buf, self.emu
        if self._metrics(): e.mark_all()                   # police changée : tout l'écran est réajusté
        if (e.cx, e.cy) != self._pos: self._pos = (e.cx, e.cy); self.blink_on = True   # curseur déplacé : allumé pendant la frappe
        if e.sb_cleared:
            e.sb_cleared = False
            if self.sb_n: buf.delete(buf.get_start_iter(), _ligne(buf, self.sb_n)); self.sb_n = 0
        old = e.take_scrollback()
        if old:
            for r in old:   # position relue à chaque tour : _put() modifie le buffer et périme les positions précédentes
                buf.insert(_ligne(buf, self.sb_n), "\n"); self.sb_n += 1; self._put(self.sb_n - 1, *self._row(r))
            excess = self.sb_n - e.max_sb
            if excess > 0: buf.delete(buf.get_start_iter(), _ligne(buf, excess)); self.sb_n -= excess
        if e.scrolled or buf.get_line_count() != self.sb_n + e.rows:
            e.scrolled = False; self._rebuild()
        else:
            rows = set(e.dirty) | {self._last_cy, e.cy}; e.dirty.clear()
            for y in sorted(rows):
                if 0 <= y < e.rows: self._put(self.sb_n + y, *self._row(e.grid[y], y))
            self._last_cy = e.cy
        return _ligne(buf, self.sb_n).get_offset()

    def refresh(self, view, force=False):
        """update() + liens cliquables + défilement vers le bas (seulement si on y était, ou `force`) ; `view` = le Gtk.TextView."""
        from .url_links import tag_urls
        if self.view is None: self.view = view
        adj = view.get_vadjustment()
        follow = force or adj.get_value() + adj.get_page_size() >= adj.get_upper() - 4
        tag_urls(self.buf, self.update())
        if follow:
            mk = self.buf.get_mark("term-end")
            if mk is None: mk = self.buf.create_mark("term-end", self.buf.get_end_iter(), False)
            else: self.buf.move_mark(mk, self.buf.get_end_iter())
            view.scroll_to_mark(mk, 0.0, True, 0.0, 1.0)

    # ── clignotement : curseur (si le programme le veut) et texte SGR 5 ─────────
    def start_blink(self, ms=530):
        """Une minuterie allume/éteint le curseur et le texte clignotant ; seules les lignes concernées sont réécrites."""
        from gi.repository import GLib
        if not self._blink_id: self._blink_id = GLib.timeout_add(ms, self._tick)

    def stop_blink(self):
        from gi.repository import GLib
        if self._blink_id: GLib.source_remove(self._blink_id); self._blink_id = 0

    def _tick(self):
        from .url_links import tag_urls
        e, v = self.emu, self.view
        if v is not None and v.get_root() is None: self._blink_id = 0; return False     # affichage détruit : la minuterie s'arrête
        if v is not None and not v.get_mapped(): return True                             # onglet/fenêtre non visible : rien à faire
        if self.buf.get_has_selection(): return True       # texte sélectionné : réécrire la ligne du curseur annulerait la sélection (copie impossible)
        rows = {e.cy} if e.cur_visible and e.cur_blink else set()
        if e.blink_used:
            b = {y for y, r in enumerate(e.grid) if any(c[1][2] & BLINK for c in r)}
            e.blink_used = bool(b); rows |= b
        if not rows: self.blink_on = True; return True
        self.blink_on = not self.blink_on; e.dirty.update(rows)
        tag_urls(self.buf, self.update()); return True


# ═══════════════════════════════════════════════════════════════════════
#  Saisie partagée par TOUS les terminaux (fenêtre tty et terminal principal) : clavier, souris, molette, copier-coller
# ═══════════════════════════════════════════════════════════════════════
def pty_write(fd, data, on_error=None):
    """Écrit sur le pty ; gros volumes (collage) en arrière-plan pour ne jamais geler l'interface."""
    if fd is None or not data: return
    def _w(d=data):
        try:
            while d: d = d[os.write(fd, d):]
        except OSError:
            if on_error: on_error()
    if len(data) > 2048: threading.Thread(target=_w, daemon=True).start()
    else: _w()


def measure(view):
    """(largeur, hauteur) d'une cellule de la police du Gtk.TextView, en pixels."""
    import math
    from gi.repository import Pango
    lay = view.create_pango_layout("M" * 40)
    cw, ch = lay.get_size()[0] / Pango.SCALE / 40, lay.get_size()[1] / Pango.SCALE
    # Le Gtk.TextView arrondit chaque ligne au pixel ENTIER supérieur : avec la hauteur fractionnaire de Pango, N lignes calculées
    # débordent de la zone de N x (arrondi - fraction) px. En petite fenêtre l'écart tient dans le padding ; en plein écran (50+ lignes)
    # il fait défiler le contenu vers le bas et rogne les premières lignes. On prend donc la hauteur réelle d'une ligne du TextView.
    ch = float(math.ceil(ch - 1e-3))
    try:
        b = view.get_buffer()
        if b.get_line_count() >= 2:
            def _it(n):
                r = b.get_iter_at_line(n)
                return r[1] if isinstance(r, tuple) else r
            real = view.get_iter_location(_it(1)).y - view.get_iter_location(_it(0)).y
            if real > 0: ch = max(ch, float(real))
    except Exception:
        pass
    return cw, ch


def event_bytes(keyval, state, app_cursor):
    """Touche GDK -> octets pour le pty ; « copy » / « paste » pour Ctrl+Maj+C/V (Ctrl+Inser, Maj+Inser)."""
    from gi.repository import Gdk
    M = Gdk.ModifierType
    ctrl, shift, alt = bool(state & M.CONTROL_MASK), bool(state & M.SHIFT_MASK), bool(state & M.ALT_MASK)
    name = Gdk.keyval_name(keyval) or ""
    if (ctrl and shift and name in ("C", "c")) or (ctrl and name == "Insert"): return "copy"
    if (ctrl and shift and name in ("V", "v")) or (shift and name == "Insert"): return "paste"
    if name.startswith("KP_") and name[3:] in ("Up", "Down", "Left", "Right", "Home", "End", "Page_Up", "Page_Down", "Insert", "Delete"): name = name[3:]
    u = Gdk.keyval_to_unicode(keyval)
    return key_bytes(name, chr(u) if u >= 32 and u != 127 else "", shift, ctrl, alt, app_cursor)


def mouse_bytes(emu, button, col, row, press=True, motion=False, mods=0):
    """Rapport souris xterm (SGR si demandé par le programme, sinon X10). button : 0 gauche, 1 milieu, 2 droit, 3 aucun, 64/65 molette."""
    code = button + (32 if motion else 0) + (8 if mods & 1 else 0) + (16 if mods & 2 else 0)
    if emu.mouse_sgr: return ("\x1b[<%d;%d;%d%s" % (code, col + 1, row + 1, "M" if press else "m")).encode()
    if col > 221 or row > 221: return b""
    if not press and button < 64: code = 3 + (code & ~3)
    return b"\x1b[M" + bytes([32 + code, 33 + col, 33 + row])


def attach_input(view, get_tbv, send, on_key=None, mouse=True):
    """Branche sur un Gtk.TextView clavier complet, souris (rapports xterm si le programme les demande ; Maj = sélection de texte),
    molette (flèches dans un programme plein écran) et copier-coller. `get_tbv()` -> TermBufferView actif ou None (alors rien n'est intercepté).
    `mouse` faux : clavier et collage seulement (ex. champ de saisie qui relaie ses touches au programme plein écran)."""
    from gi.repository import Gtk, Gdk
    M, st = Gdk.ModifierType, {"cell": None, "down": 3}
    def _mods(state): return (1 if state & M.ALT_MASK else 0) | (2 if state & M.CONTROL_MASK else 0)
    def _copy():
        b = view.get_buffer(); sel = b.get_selection_bounds()
        if sel: view.get_clipboard().set(b.get_text(sel[0], sel[1], False))
    def _paste(tbv):
        def _done(cb, res):
            try: txt = cb.read_text_finish(res)
            except Exception: return
            if not txt: return
            txt = txt.replace("\r\n", "\n").replace("\n", "\r")
            send((("\x1b[200~" + txt + "\x1b[201~") if tbv.emu.bracketed else txt).encode("utf-8"))
        view.get_clipboard().read_text_async(None, _done)
    def _key(ctrl, keyval, keycode, state):
        tbv = get_tbv()
        if tbv is None: return False
        r = event_bytes(keyval, state, tbv.emu.app_cursor)
        if r == "copy": _copy(); return True
        if r == "paste": _paste(tbv); return True
        if r:
            if on_key: on_key()
            send(r); return True
        return False
    def _cell(tbv, x, y):
        bx, by = view.window_to_buffer_coords(Gtk.TextWindowType.WIDGET, int(x), int(y))
        _ok, it = view.get_iter_at_location(bx, by)
        ls = it.copy(); ls.set_line_offset(0)                       # colonne = largeur en cellules (un caractère large en vaut 2)
        return min(sum(_width(c) for c in ls.get_text(it)), tbv.emu.cols - 1), max(0, min(it.get_line() - tbv.sb_n, tbv.emu.rows - 1))
    def _pressed(g, n, x, y):
        view.grab_focus(); tbv = get_tbv(); state = g.get_current_event_state()
        if tbv is None or not tbv.emu.mouse or state & M.SHIFT_MASK: return
        g.set_state(Gtk.EventSequenceState.CLAIMED); b = max(g.get_current_button() - 1, 0); st["down"] = b if b < 3 else 3
        c, r = _cell(tbv, x, y); st["cell"] = (c, r); send(mouse_bytes(tbv.emu, st["down"], c, r, True, False, _mods(state)))
    def _released(g, n, x, y):
        tbv = get_tbv()
        if tbv is None or not tbv.emu.mouse or st["down"] == 3: return
        c, r = _cell(tbv, x, y); send(mouse_bytes(tbv.emu, st["down"], c, r, False, False, _mods(g.get_current_event_state()))); st["down"] = 3
    def _moved(mc, x, y):
        tbv = get_tbv(); st["pos"] = (x, y)
        if tbv is None or tbv.emu.mouse not in (1002, 1003) or (tbv.emu.mouse == 1002 and st["down"] == 3): return
        c, r = _cell(tbv, x, y)
        if (c, r) != st["cell"]: st["cell"] = (c, r); send(mouse_bytes(tbv.emu, st["down"], c, r, True, True, 0))
    def _wheel(sc, dx, dy):
        tbv = get_tbv()
        if tbv is None or not (tbv.emu.alt or tbv.emu.mouse): return False
        if tbv.emu.mouse:
            c, r = _cell(tbv, *st.get("pos", (0, 0))); send(mouse_bytes(tbv.emu, 65 if dy > 0 else 64, c, r) * 3)
        else:
            k = (b"\x1bOB" if tbv.emu.app_cursor else b"\x1b[B") if dy > 0 else (b"\x1bOA" if tbv.emu.app_cursor else b"\x1b[A")
            send(k * 3)
        return True
    kc = Gtk.EventControllerKey(); kc.set_propagation_phase(Gtk.PropagationPhase.CAPTURE); kc.connect("key-pressed", _key); view.add_controller(kc)
    if not mouse: return
    gc = Gtk.GestureClick(button=0); gc.set_propagation_phase(Gtk.PropagationPhase.CAPTURE); gc.connect("pressed", _pressed); gc.connect("released", _released); view.add_controller(gc)
    mc = Gtk.EventControllerMotion(); mc.set_propagation_phase(Gtk.PropagationPhase.CAPTURE); mc.connect("motion", _moved); view.add_controller(mc)
    sc = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.VERTICAL); sc.set_propagation_phase(Gtk.PropagationPhase.CAPTURE); sc.connect("scroll", _wheel); view.add_controller(sc)
    view.set_focusable(True)
