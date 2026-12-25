"""Widget racine qui détecte les changements de taille/orientation de la fenêtre.

GTK4 ne propose pas de media-queries en CSS comme le web. Ce composant joue donc
ce rôle côté Python : il surveille la taille réellement allouée à l'interface et,
à chaque changement significatif, prévient l'application (via `on_resize`) pour
qu'elle ajoute/retire des classes CSS (ex: 'compact-mode', 'portrait-mode') et
réorganise ses panneaux (empiler au lieu de juxtaposer, replier l'explorateur...).
"""
from ..erreurs import journaliser_erreur, signaler_erreur
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Pango
from .flowbox_borne import borner_flowbox

# Widgets-feuilles ou composites internes que Reflow ne descend/modifie jamais (leur largeur est gérée à part)
_REFLOW_SKIP = (Gtk.Button, Gtk.MenuButton, Gtk.Popover, Gtk.TextView, Gtk.DropDown, Gtk.Switch, Gtk.Scale,
                Gtk.SpinButton, Gtk.Picture, Gtk.Image, Gtk.ProgressBar, Gtk.Spinner, Gtk.Separator,
                Gtk.CheckButton, Gtk.FlowBox, Gtk.Calendar)
try:
    gi.require_version("Adw", "1")
    from gi.repository import Adw
    _REFLOW_SKIP = _REFLOW_SKIP + (Adw.HeaderBar,)
except Exception:
    journaliser_erreur()

# Seuils de largeur (en pixels logiques) séparant les gabarits d'interface
MOBILE_MAX_WIDTH = 640     # écran de type téléphone
TABLET_MAX_WIDTH = 960     # écran de type tablette / petit PC


def classify_width(width: int) -> str:
    """Retourne 'mobile', 'tablet' ou 'desktop' selon la largeur disponible."""
    if width <= MOBILE_MAX_WIDTH:
        return "mobile"
    if width <= TABLET_MAX_WIDTH:
        return "tablet"
    return "desktop"


class ResponsiveRoot(Gtk.Box):
    """Box racine de la fenêtre : surveille sa propre taille allouée et notifie
    l'application uniquement quand le "gabarit" (taille/orientation) change réellement,
    pour éviter de réorganiser l'UI à chaque pixel de redimensionnement."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.on_resize = None  # callback(width, height, device_class, is_portrait)
        self._last_bucket = None
        # Racine de toute l'appli : rien de ce qu'elle contient (headerbar,
        # panneaux, barre de statut...) ne doit jamais déborder de la fenêtre.
        self.set_overflow(Gtk.Overflow.HIDDEN)

    def do_size_allocate(self, width, height, baseline):
        Gtk.Box.do_size_allocate(self, width, height, baseline)
        if width <= 0 or height <= 0:
            return
        device_class = classify_width(width)
        is_portrait = height > width
        bucket = (device_class, is_portrait)
        if bucket != self._last_bucket:
            self._last_bucket = bucket
            if self.on_resize:
                self.on_resize(width, height, device_class, is_portrait)


class RigidPane(Gtk.Widget):
    """Cage rigide d'un panneau : minimum 0, jamais de débordement sur les voisins.

    Un enfant de Gtk.Paned dont la taille minimale dépasse l'espace alloué est
    agrandi puis recentré par GTK (il déborde donc vers la gauche, sur la barre
    d'activité voisine). La cage annonce un minimum de 0, ancre le panneau en haut
    à gauche, lui donne au moins sa taille minimale (les widgets suivent) et clippe
    tout ce qui dépasse : seul le redimensionnement du Paned peut la faire varier."""

    def __init__(self, child):
        super().__init__()
        self.set_overflow(Gtk.Overflow.HIDDEN)
        self._child = child
        child.set_parent(self)

    def do_measure(self, orientation, for_size):
        return 0, 0, -1, -1

    def do_size_allocate(self, width, height, baseline):
        w = max(width, self._child.measure(Gtk.Orientation.HORIZONTAL, -1)[0])
        h = max(height, self._child.measure(Gtk.Orientation.VERTICAL, w)[0])
        self._child.allocate(w, h, -1, None)

    def do_dispose(self):
        if self._child is not None:
            self._child.unparent()
            self._child = None
        super().do_dispose()


class MinZero(Gtk.Widget):
    """Enveloppe à largeur MINIMALE nulle (taille naturelle inchangée) : le contenu ne peut plus imposer sa
    largeur à la fenêtre. Ancré en haut à gauche, rogné s'il dépasse. Même principe que RigidPane, mais l'enfant
    suit toute la largeur allouée ; un enfant masqué ne prend aucune place."""

    def __init__(self, child):
        super().__init__()
        self.set_overflow(Gtk.Overflow.HIDDEN)
        self._child = child
        child.set_parent(self)

    def do_measure(self, orientation, for_size):
        c = self._child
        if c is None or not c.get_visible():
            return 0, 0, -1, -1
        if orientation == Gtk.Orientation.HORIZONTAL:
            return 0, c.measure(orientation, for_size)[1], -1, -1
        w = max(for_size, c.measure(Gtk.Orientation.HORIZONTAL, -1)[0]) if for_size >= 0 else -1
        mn, nat, _a, _b = c.measure(orientation, w)
        return mn, nat, -1, -1

    def do_size_allocate(self, width, height, baseline):
        c = self._child
        if c is None or not c.get_visible():
            return
        w = max(width, c.measure(Gtk.Orientation.HORIZONTAL, -1)[0])
        h = max(height, c.measure(Gtk.Orientation.VERTICAL, w)[0])
        c.allocate(w, h, -1, None)

    def do_dispose(self):
        if self._child is not None:
            self._child.unparent()
            self._child = None
        super().do_dispose()


def h_scroll(child):
    """Rangée de boutons qui défile horizontalement (molette ou tactile, sans barre visible) au lieu d'imposer sa
    largeur : minimum nul, prend toute la largeur disponible."""
    sw = Gtk.ScrolledWindow(hexpand=True, hscrollbar_policy=Gtk.PolicyType.EXTERNAL,
                            vscrollbar_policy=Gtk.PolicyType.NEVER, min_content_width=0,
                            propagate_natural_height=True)
    sw.set_child(child)
    return sw


class WrapLayout(Gtk.LayoutManager):
    """Rangée qui passe à la ligne au lieu d'écraser ses éléments : un élément extensible (barre d'adresse, recherche)
    réserve au moins `grow_min` px ; si la ligne ne peut pas les donner, les derniers éléments descendent d'une ligne
    et la barre s'étend sur le reste de la ligne. Minimum de largeur = le plus grand élément (n'impose rien à la fenêtre)."""

    def __init__(self, spacing=4, grow_min=240):
        super().__init__()
        self._sp, self._gm = spacing, grow_min

    def do_get_request_mode(self, widget):
        return Gtk.SizeRequestMode.HEIGHT_FOR_WIDTH

    def _items(self, widget):
        out, c = [], widget.get_first_child()
        while c is not None:
            if c.get_visible() and not isinstance(c, Gtk.Popover):
                mn, nat = c.measure(Gtk.Orientation.HORIZONTAL, -1)[:2]
                g = c.compute_expand(Gtk.Orientation.HORIZONTAL)
                out.append((c, mn, nat, g, max(mn, min(nat, self._gm)) if g else nat))
            c = c.get_next_sibling()
        return out

    def _plan(self, items, width):
        lines, cur, used = [], [], 0
        for it in items:
            w = min(it[4], max(width, it[1]))
            if cur and used + self._sp + w > width:
                lines.append((cur, used))
                cur, used = [], 0
            used += (self._sp if cur else 0) + w
            cur.append((it[0], w, it[3]))
        if cur:
            lines.append((cur, used))
        return lines

    def do_measure(self, widget, orientation, for_size):
        items = self._items(widget)
        if not items:
            return 0, 0, -1, -1
        if orientation == Gtk.Orientation.HORIZONTAL:
            return (max(i[1] for i in items),
                    sum(i[2] for i in items) + self._sp * (len(items) - 1), -1, -1)
        width = for_size if for_size >= 0 else sum(i[2] for i in items) + self._sp * (len(items) - 1)
        mn = nat = 0
        lines = self._plan(items, width)
        for cur, used in lines:
            ex = max(0, width - used) // max(1, sum(1 for c in cur if c[2]))
            hs = [c.measure(Gtk.Orientation.VERTICAL, w + (ex if g else 0))[:2] for c, w, g in cur]
            mn += max(h[0] for h in hs)
            nat += max(h[1] for h in hs)
        gap = self._sp * (len(lines) - 1)
        return mn + gap, nat + gap, -1, -1

    def do_allocate(self, widget, width, height, baseline):
        y = 0
        for cur, used in self._plan(self._items(widget), width):
            ex = max(0, width - used) // max(1, sum(1 for c in cur if c[2]))
            ws = [w + (ex if g else 0) for c, w, g in cur]
            lh = max(c.measure(Gtk.Orientation.VERTICAL, w)[1] for (c, _w, _g), w in zip(cur, ws))
            x = 0
            for (c, _w, _g), w in zip(cur, ws):
                ch = lh if c.get_valign() == Gtk.Align.FILL else min(lh, c.measure(Gtk.Orientation.VERTICAL, w)[1])
                off = {Gtk.Align.END: lh - ch, Gtk.Align.CENTER: (lh - ch) // 2}.get(c.get_valign(), 0)
                r = Gdk.Rectangle()
                r.x, r.y, r.width, r.height = x, y + off, w, ch
                c.size_allocate(r, -1)
                x += w + self._sp
            y += lh + self._sp


def suivre_taille(widget, rappel, periode_ms=200):
    """Appelle `rappel(widget, None)` tant que `widget` est affiché. Remplace un add_tick_callback permanent,
    qui garde l'horloge d'affichage active à chaque image même quand rien ne bouge."""
    source = [0]

    def passe():
        rappel(widget, None)
        return True

    def demarrer(*_):
        if not source[0]:
            source[0] = GLib.timeout_add(periode_ms, passe)

    def arreter(*_):
        if source[0]:
            GLib.source_remove(source[0])
            source[0] = 0

    widget.connect("map", demarrer)
    widget.connect("unmap", arreter)
    if widget.get_mapped():
        demarrer()


class Reflow:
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
                self._wrap(w)
        except Exception:
            try:
                from ..config import _log_swallowed
                _log_swallowed("reflow portrait : passe ignorée")
            except Exception:
                journaliser_erreur()

    def _squeezed(self, w):
        """Rangée horizontale dont une barre extensible (Entry/SearchEntry) est écrasée par ses voisins."""
        n, small, c = 0, False, w.get_first_child()
        while c is not None:
            if c.get_visible():
                n += 1
                if isinstance(c, (Gtk.Entry, Gtk.SearchEntry)) and c.get_hexpand() and 0 < c.get_width() < 160:
                    small = True
            c = c.get_next_sibling()
        return small and n >= 3

    def _wrap(self, w, depth=0):
        """Cause racine commune : toute rangée « barre + boutons » dont la barre rétrécit passe à la ligne."""
        if depth > 40 or not w.get_mapped() or isinstance(w, _REFLOW_SKIP) or type(w).__name__ == "WebView":
            return
        if (isinstance(w, Gtk.Box) and w.get_orientation() == Gtk.Orientation.HORIZONTAL and not w.get_homogeneous()
                and not getattr(w, "_gy_no_reflow", False) and not isinstance(w.get_layout_manager(), WrapLayout)
                and self._squeezed(w)):
            old = w.get_layout_manager()
            w.set_layout_manager(WrapLayout(w.get_spacing()))
            self._undo.append(lambda w=w, o=old: w.set_layout_manager(o))
        c = w.get_first_child()
        while c is not None:
            self._wrap(c, depth + 1)
            c = c.get_next_sibling()

    def _restore(self):
        undo, self._undo = self._undo, []
        for fn in reversed(undo):
            try:
                fn()
            except Exception:
                signaler_erreur()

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


def adaptive_paned(paned, breakpoint=760):
    """Paned liste|détail adaptatif : empilé (vertical) sous `breakpoint` px de large (portrait, petit écran),
    côte à côte au-dessus. Réglages d'origine (position, rétrécissement) restitués au retour en large."""
    paned._gy_adaptive = True  # Reflow ne le réorganise pas une seconde fois
    saved = {"narrow": False, "pos": None, "shrink": paned.get_shrink_start_child()}

    def _stack_pos(essais=20):
        h = paned.get_height()
        if h <= 0:  # pas encore alloué : réessais espacés et comptés (un idle répété monopolise un cœur)
            if essais:
                GLib.timeout_add(50, _stack_pos, essais - 1)
            return False
        paned.set_position(max(120, int(h * 0.4)))
        return False

    def _tick(_w, _clock):
        w = paned.get_width()
        if w <= 0:
            return True
        narrow = w < breakpoint
        if narrow != saved["narrow"]:
            saved["narrow"] = narrow
            if narrow:
                saved["pos"] = paned.get_position()
                paned.set_orientation(Gtk.Orientation.VERTICAL)
                paned.set_shrink_start_child(True)
                paned.set_shrink_end_child(True)
                GLib.idle_add(_stack_pos)
            else:
                paned.set_orientation(Gtk.Orientation.HORIZONTAL)
                paned.set_shrink_start_child(saved["shrink"])
                if saved["pos"]:
                    paned.set_position(saved["pos"])
        return True

    suivre_taille(paned, _tick)  # pas de tick_callback permanent : il réveille l'affichage à chaque image
    return paned


def free_paned(paned):
    """Paned entièrement libre : chaque côté peut aller de 0 à 100 % (shrink + resize)."""
    paned.set_shrink_start_child(True)
    paned.set_shrink_end_child(True)
    paned.set_resize_start_child(True)
    paned.set_resize_end_child(True)


_BTN = (Gtk.Button, Gtk.MenuButton)


def _kids(w):
    out, c = [], w.get_first_child()
    while c is not None:
        out.append(c)
        c = c.get_next_sibling()
    return out


def _fill(b):
    b.set_hexpand(True)
    b.set_halign(Gtk.Align.FILL)


def _fill_matrix(b):
    """Bouton d'une cellule de matrice : ne s'étire plus en pleine largeur
    (ça donnait visuellement une liste), garde sa taille naturelle mais avec
    un plancher confortable — carré plutôt qu'une barre plate — et reste
    centré dans sa cellule."""
    b.set_hexpand(False)
    b.set_vexpand(False)
    b.set_halign(Gtk.Align.CENTER)
    b.set_valign(Gtk.Align.CENTER)
    w_req, h_req = b.get_size_request()
    if w_req < 120 or h_req < 44:
        b.set_size_request(max(w_req, 120), max(h_req, 44))


def _matrix_flowbox(spacing=6):
    """Un Gtk.FlowBox « matrice » : autant de colonnes que la largeur réelle le
    permet (repli automatique sinon), centrée dans l'espace disponible —
    jamais plus gros que l'espace disponible, jamais moins que nécessaire.
    Pas de plafond de colonnes codé en dur : c'est le FlowBox qui tasse selon
    l'allocation réelle, comme _cards_flow/_dash_flow au premier niveau du
    control panel."""
    return Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True,
                        valign=Gtk.Align.START, halign=Gtk.Align.CENTER, hexpand=True,
                        row_spacing=spacing, column_spacing=spacing,
                        min_children_per_line=1, max_children_per_line=64)


def _replace_in_parent(old, new):
    """Remplace `old` par `new` au même endroit dans son parent (Gtk.Box),
    sans toucher au reste de l'arborescence."""
    parent = old.get_parent()
    if parent is None or not isinstance(parent, Gtk.Box):
        return False
    prev = old.get_prev_sibling()
    parent.remove(old)
    if prev is not None:
        parent.insert_child_after(new, prev)
    else:
        parent.prepend(new)
    return True


def buttons_as_list(root):
    """Tous les groupes de boutons sous `root` deviennent une matrice (Gtk.FlowBox
    responsive) qui prend le maximum de place possible sans jamais déborder de
    l'espace qui lui est offert — plusieurs colonnes côte à côte quand la largeur
    le permet, repli automatique sinon — quelle que soit leur origine (Grid,
    FlowBox déjà existant, rangée horizontale ou colonne verticale de boutons).
    Le nom de la fonction (et son point d'appel dans panel.py) est resté
    inchangé, seul le tassement en liste à 1 colonne a été remplacé par cette
    matrice, à tous les niveaux (matrice de matrices). Aucun conteneur ne change
    de place : sections, sous-titres et séparateurs restent où ils sont ; un
    point d'état ou un champ garde son premier bouton sur sa ligne, les boutons
    suivants rejoignent la matrice juste en dessous."""
    todo = [root]
    while todo:
        w = todo.pop()
        kids = _kids(w)
        todo.extend(k for k in kids if not isinstance(k, _BTN))
        if isinstance(w, Gtk.FlowBox):
            btns = [k.get_child() for k in kids]
            if btns and all(isinstance(b, _BTN) for b in btns):
                # Déjà un FlowBox (ex. _add_config_group) : on ne l'écrase
                # plus en 1 colonne, on le laisse (re)devenir une matrice.
                w.set_min_children_per_line(1)
                w.set_max_children_per_line(64)
                w.set_homogeneous(True)
                w.set_hexpand(True)
                w.set_valign(Gtk.Align.START)
                w.set_halign(Gtk.Align.CENTER)
                for k, b in zip(kids, btns):
                    k.set_hexpand(False)
                    _fill_matrix(b)
                borner_flowbox(w, 64)
            continue
        btns = [k for k in kids if isinstance(k, _BTN)]
        if not btns:
            continue
        pure = len(btns) == len(kids)
        if isinstance(w, Gtk.Grid) and pure:
            pos = {b: w.query_child(b) for b in btns}  # (colonne, ligne, largeur, hauteur)
            flow = _matrix_flowbox(w.get_row_spacing() or 6)
            for b in sorted(btns, key=lambda b: (pos[b][1], pos[b][0])):
                w.remove(b)
                _fill_matrix(b)
                flow.append(b)
            borner_flowbox(flow, 64)
            _replace_in_parent(w, flow)  # parent toujours un Gtk.Box dans ce projet
        elif isinstance(w, Gtk.Box):
            spacing = w.get_spacing() or 6
            if w.get_orientation() == Gtk.Orientation.HORIZONTAL:
                if len(btns) < 2 and not pure:
                    continue  # rangée « champ + un bouton » : inchangée
                if not pure:
                    head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=w.get_spacing())
                    head.set_hexpand(True)
                    for k in kids:
                        if k is btns[0] or k not in btns:
                            w.remove(k)
                            head.append(k)
                    w.prepend(head)
                    remaining = btns[1:]  # btns[0] est déjà dans head, ne plus y toucher
                else:
                    remaining = btns
                w.set_orientation(Gtk.Orientation.VERTICAL)
                if len(remaining) >= 2:
                    flow = _matrix_flowbox(spacing)
                    for b in remaining:
                        w.remove(b)
                        _fill_matrix(b)
                        flow.append(b)
                    borner_flowbox(flow, 64)
                    w.append(flow)
                elif len(remaining) == 1:
                    # Un seul bouton restant (ex. Stop, sous point d'état +
                    # Start sur la même ligne) : centré comme dans la matrice,
                    # sans FlowBox à un seul élément.
                    _fill_matrix(remaining[0])
            elif pure and len(btns) >= 2:
                # Colonne déjà verticale ne contenant QUE des boutons (ex.
                # tools_box) : matrice au lieu d'un empilement 1 par ligne.
                flow = _matrix_flowbox(spacing)
                for b in btns:
                    w.remove(b)
                    _fill_matrix(b)
                    flow.append(b)
                borner_flowbox(flow, 64)
                w.append(flow)
            else:
                for b in btns:
                    _fill(b)
