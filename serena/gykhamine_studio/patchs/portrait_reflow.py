"""Portrait, moteur de réorganisation générique (idempotent) — TOUTE l'interface.
Reflow : en mode étroit (largeur <= 960 : portrait tactile, petite fenêtre), repère à l'exécution ce qui déborde de sa
zone (mesure GTK réelle) et le réorganise : rangées horizontales -> empilées, Paned côte à côte -> empilés, libellés
-> retour à la ligne, onglets -> défilants, tailles fixes -> bornées à la largeur disponible. Tout est annulé dès le
retour en large (paysage inchangé). Propriétés seulement : aucun widget déplacé ni recréé."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sub(path, old, new, count=1):
    p = ROOT / path
    s = p.read_text(encoding="utf-8")
    if new in s:
        return
    if old not in s:
        sys.exit(f"ancre introuvable dans {path}: {old[:70]!r}")
    p.write_text(s.replace(old, new, count), encoding="utf-8")


REFLOW = '''class Reflow:
    """Réorganisation automatique en mode étroit (voir patchs/portrait_reflow.py). `get_targets()` renvoie les
    widgets racine à examiner (ceux de la page affichée) ; seule la chaîne qui DÉBORDE est descendue et modifiée."""

    def __init__(self, get_targets):
        self._get_targets = get_targets
        self._undo = []
        self._narrow = False
        self._timer = 0

    def set_narrow(self, narrow):
        if narrow == self._narrow:
            return
        self._narrow = narrow
        if narrow:
            self.kick()
            if not self._timer:
                self._timer = GLib.timeout_add(500, self._tick)  # contenu construit après coup (dialogues, listes)
        else:
            self._restore()

    def kick(self):
        if self._narrow:
            GLib.timeout_add(120, self._once)

    def _once(self):
        self.run_once()
        return False

    def _tick(self):
        if not self._narrow:
            self._timer = 0
            return False
        self.run_once()
        return True

    def run_once(self):
        try:
            for w in self._get_targets():
                if w is None or not w.get_mapped():
                    continue
                lim = self._limit_of(w) - 12
                if lim > 80:
                    self._fix(w, lim, 0)
        except Exception:
            try:
                from ..config import _log_swallowed
                _log_swallowed("reflow portrait : passe ignorée")
            except Exception:
                pass

    def _restore(self):
        undo, self._undo = self._undo, []
        for fn in reversed(undo):
            try:
                fn()
            except Exception:
                pass

    @staticmethod
    def _limit_of(w):
        p = w.get_parent()
        while p is not None and isinstance(p, (Gtk.Viewport, Gtk.ScrolledWindow)):
            p = p.get_parent()
        return (p.get_width() if p is not None else 0) or w.get_width()

    def _fix(self, w, lim, depth):
        if depth > 40 or not w.get_visible() or isinstance(w, _REFLOW_SKIP) or type(w).__name__ == "WebView":
            return
        if isinstance(w, (Gtk.Entry, Gtk.PasswordEntry, Gtk.SearchEntry)):
            n = w.get_width_chars() if hasattr(w, "get_width_chars") else -1
            if n > 6 and w.measure(Gtk.Orientation.HORIZONTAL, -1)[0] > lim:
                w.set_width_chars(6)
                self._undo.append(lambda w=w, n=n: w.set_width_chars(n))
            return
        scrolled = isinstance(w, Gtk.ScrolledWindow)
        if scrolled and w.get_policy()[0] != Gtk.PolicyType.NEVER:
            return  # défile déjà horizontalement : rien à réorganiser dedans
        if w.measure(Gtk.Orientation.HORIZONTAL, -1)[0] <= lim:
            return
        req = w.get_size_request()
        if req[0] > lim:  # largeur fixe plus grande que la zone : bornée (restituée au retour en large)
            w.set_size_request(lim, req[1])
            self._undo.append(lambda w=w, r=req: w.set_size_request(r[0], r[1]))
        if isinstance(w, Gtk.Label):
            if not w.get_wrap():
                w.set_wrap(True)
                w.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
                self._undo.append(lambda w=w: w.set_wrap(False))
            return
        if isinstance(w, Gtk.Notebook):
            if not w.get_scrollable():
                w.set_scrollable(True)
                self._undo.append(lambda w=w: w.set_scrollable(False))
            for i in range(w.get_n_pages()):
                self._fix(w.get_nth_page(i), lim, depth + 1)
            return
        if isinstance(w, Gtk.Paned):
            if w.get_orientation() == Gtk.Orientation.HORIZONTAL and not getattr(w, "_gy_adaptive", False):
                o, s1, s2, pos = w.get_orientation(), w.get_shrink_start_child(), w.get_shrink_end_child(), w.get_position()
                w.set_orientation(Gtk.Orientation.VERTICAL)
                w.set_shrink_start_child(True)
                w.set_shrink_end_child(True)
                GLib.idle_add(lambda w=w: (w.set_position(max(120, int(w.get_height() * 0.4))) if w.get_height() > 0 else None) and False)

                def _undo_paned(w=w, o=o, s1=s1, s2=s2, pos=pos):
                    w.set_orientation(o)
                    w.set_shrink_start_child(s1)
                    w.set_shrink_end_child(s2)
                    w.set_position(pos)
                self._undo.append(_undo_paned)
            for c in (w.get_start_child(), w.get_end_child()):
                if c is not None:
                    self._fix(c, lim, depth + 1)
            return
        if scrolled:
            mcw = w.get_min_content_width()
            if mcw > lim:
                w.set_min_content_width(lim)
                self._undo.append(lambda w=w, m=mcw: w.set_min_content_width(m))
            c = w.get_child()
            if isinstance(c, Gtk.Viewport):
                c = c.get_child()
            if c is not None:
                self._fix(c, lim, depth + 1)
            return
        if isinstance(w, Gtk.Box):
            if w.get_orientation() == Gtk.Orientation.HORIZONTAL and not getattr(w, "_gy_no_reflow", False):
                w.set_orientation(Gtk.Orientation.VERTICAL)
                self._undo.append(lambda w=w: w.set_orientation(Gtk.Orientation.HORIZONTAL))
            c = w.get_first_child()
            while c is not None:
                self._fix(c, lim, depth + 1)
                c = c.get_next_sibling()
            return
        if isinstance(w, (Gtk.Grid, Gtk.Stack)):
            c = w.get_first_child()
            while c is not None:
                self._fix(c, lim, depth + 1)
                c = c.get_next_sibling()
            return
        if isinstance(w, Gtk.ListBox):
            r = w.get_first_child()
            while r is not None:
                if isinstance(r, Gtk.ListBoxRow) and r.get_child() is not None:
                    self._fix(r.get_child(), lim, depth + 1)
                r = r.get_next_sibling()
            return
        if hasattr(w, "get_child"):  # Frame, Expander, Revealer, Overlay, ListBoxRow, Clamp...
            c = w.get_child()
            if c is not None:
                self._fix(c, lim, depth + 1)


def adaptive_paned(paned, breakpoint=760):'''

sub("widgets/responsive.py", "def adaptive_paned(paned, breakpoint=760):", REFLOW)
sub("widgets/responsive.py", 'import gi\ngi.require_version("Gtk", "4.0")\nfrom gi.repository import Gtk\n',
    'import gi\ngi.require_version("Gtk", "4.0")\nfrom gi.repository import Gtk, GLib, Pango\n\n'
    '# Widgets-feuilles ou composites internes que Reflow ne descend/modifie jamais (leur largeur est gérée à part)\n'
    '_REFLOW_SKIP = (Gtk.Button, Gtk.MenuButton, Gtk.Popover, Gtk.TextView, Gtk.DropDown, Gtk.Switch, Gtk.Scale,\n'
    '                Gtk.SpinButton, Gtk.Picture, Gtk.Image, Gtk.ProgressBar, Gtk.Spinner, Gtk.Separator,\n'
    '                Gtk.CheckButton, Gtk.FlowBox, Gtk.Calendar)\n'
    'try:\n    gi.require_version("Adw", "1")\n    from gi.repository import Adw\n    _REFLOW_SKIP = _REFLOW_SKIP + (Adw.HeaderBar,)\nexcept Exception:\n    pass\n')
sub("widgets/responsive.py", "    from gi.repository import GLib\n    saved = {\"narrow\"", "    paned._gy_adaptive = True  # Reflow ne le réorganise pas une seconde fois\n    saved = {\"narrow\"")

# branchement
sub("app/core.py", "from ..widgets.responsive import ResponsiveRoot, RigidPane, MinZero, free_paned",
    "from ..widgets.responsive import ResponsiveRoot, RigidPane, MinZero, Reflow, free_paned")
sub("app/core.py", "        main_box.on_resize = self._on_window_resize\n",
    "        self._reflow = Reflow(self._reflow_targets)  # réorganisation automatique en portrait (widgets/responsive.py)\n"
    "        self._main_stack.connect(\"notify::visible-child\", lambda *_: self._reflow.kick())\n"
    "        main_box.on_resize = self._on_window_resize\n")
sub("app/shell.py", "        # Mobile OU portrait de type tablette : replie l'explorateur",
    "        if getattr(self, \"_reflow\", None) is not None:\n            self._reflow.set_narrow(compact)  # réorganise (ou restitue) tout le contenu affiché\n\n"
    "        # Mobile OU portrait de type tablette : replie l'explorateur")
sub("app/shell.py", "    # ── RESPONSIVE LAYOUT ────────────────────────────────────────────\n",
    '''    def _reflow_targets(self):
        """Racines à examiner par Reflow : le contenu de la page affichée du stack principal."""
        st = self._main_stack
        name, pg = st.get_visible_child_name() or "", st.get_visible_child()
        if name == "ide":
            return [getattr(self, "file_panel", None), getattr(self, "editor_view", None),
                    getattr(self, "terminal_panel", None)]
        if name.startswith("_dlg_"):
            return [getattr(pg, "_inner", None)]
        return [pg]

    # ── RESPONSIVE LAYOUT ────────────────────────────────────────────
''')
print("OK")
