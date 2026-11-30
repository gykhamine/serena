"""livre_dialog — « Livre de docstrings » : les docstrings du projet en forme de livre, rangées fichier par fichier.

L'analyse (livre_docstrings.scanner) tourne sur un thread d'arrière-plan ; ce module ne fait qu'afficher. Une seule PAGE est construite à la
fois (un fichier, au plus quelques entrées) : jamais tout le projet d'un coup. Le sommaire liste les fichiers par lots. Un clic sur une entrée
ouvre son fichier dans l'éditeur de blocs, à la ligne de la définition. Tout texte passe par t()/tf() (clés « widgets/file_panel/livre_dialog.py:… »)."""
from __future__ import annotations
import inspect
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Pango

from ...i18n import t, tf
from ...config import set_margins, enable_window_controls
from ...erreurs import signaler_erreur
from ...async_utils import run_async_with_progress
from ...livre_docstrings import scanner, paginer, sommaire

K = "widgets/file_panel/livre_dialog.py:"
_APERCU = 700    # caractères d'une docstring montrés avant « tout afficher »
_LOT_SOMMAIRE = 100


def _accepte_ligne(f) -> bool:
    """Le rappel d'ouverture sait-il recevoir une ligne (2e paramètre) ? Décidé sur sa signature : une TypeError levée DANS l'éditeur ne
    doit pas être prise pour un rappel sans ligne (le fichier serait ouvert deux fois)."""
    try:
        ps = list(inspect.signature(f).parameters.values())
    except (TypeError, ValueError):
        return False
    return any(p.kind is p.VAR_POSITIONAL for p in ps) or sum(p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD) for p in ps) >= 2


class LivreDialog(Gtk.Window):
    def __init__(self, parent, root, open_file=None):
        super().__init__()
        if parent:
            self.set_transient_for(parent)
        self.set_default_size(900, 740)
        enable_window_controls(self, t(K + "window_title"))
        self.root, self.open_file = Path(root), open_file
        self._avec_ligne = bool(open_file) and _accepte_ligne(open_file)
        self._res: dict = {}
        self._pages: list = []
        self._i = 0
        self._token = 0
        self._deb = 0
        self._nb_toc = 0
        self._echec = False    # l'analyse a échoué : le message d'erreur reste affiché
        self._scan = False     # analyse en cours : pas de message « rien trouvé » tant qu'elle n'est pas finie
        self._ign: list = []   # fichiers non lus (trop gros ou illisibles), remplie par le thread d'analyse

        box =Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 10)
        self.set_child(box)

        top = Gtk.Box(spacing=6)
        self.btn_toc = Gtk.ToggleButton(icon_name="view-list-symbolic", tooltip_text=t(K + "btn_toc"), css_classes=["flat"])
        self.btn_toc.connect("toggled", lambda b: self._montrer("toc" if b.get_active() else "page"))
        self.btn_prev = self._btn("go-previous-symbolic", "btn_prev", lambda *_: self._aller(self._i - 1))
        self.btn_next = self._btn("go-next-symbolic", "btn_next", lambda *_: self._aller(self._i + 1))
        self.lbl_page = Gtk.Label(css_classes=["dim-label"], width_chars=14)
        self.search = Gtk.SearchEntry(hexpand=True, placeholder_text=t(K + "search_ph"))
        self.search.connect("search-changed", self._on_search)
        btn_refresh = self._btn("view-refresh-symbolic", "btn_refresh", lambda *_: self._charger())
        for w in (self.btn_toc, self.btn_prev, self.lbl_page, self.btn_next, self.search, btn_refresh):
            top.append(w)
        box.append(top)
        self.status = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        box.append(self.status)

        self.stack = Gtk.Stack(vexpand=True, hexpand=True, transition_type=Gtk.StackTransitionType.NONE)
        self.page_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.page_scroll = Gtk.ScrolledWindow(child=self.page_box, hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.toc_list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        self.toc_list.connect("row-activated", lambda _l, row: self._aller(row._page))
        self.toc_more = Gtk.Button(label=t(K + "toc_more"), halign=Gtk.Align.CENTER, visible=False)
        self.toc_more.connect("clicked", lambda *_: self._remplir_sommaire())
        toc_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        toc_box.append(self.toc_list)
        toc_box.append(self.toc_more)
        self.stack.add_named(self.page_scroll, "page")
        self.stack.add_named(Gtk.ScrolledWindow(child=toc_box, hscrollbar_policy=Gtk.PolicyType.NEVER), "toc")
        box.append(self.stack)
        self.connect("close-request", self._on_close)
        self._charger()

    # ── helpers ───────────────────────────────────────────────────────
    @staticmethod
    def _btn(icon, key, cb):
        b = Gtk.Button(icon_name=icon, tooltip_text=t(K + key), css_classes=["flat"])
        b.connect("clicked", cb)
        return b

    @staticmethod
    def _vider(box):
        while (c := box.get_first_child()) is not None:
            box.remove(c)

    def _montrer(self, nom):
        self.stack.set_visible_child_name(nom)
        if self.btn_toc.get_active() != (nom == "toc"):
            self.btn_toc.set_active(nom == "toc")

    def _on_close(self, *_):
        """Fermeture : l'analyse en cours s'arrête et la recherche différée n'agira pas sur une fenêtre fermée."""
        self._token += 1
        if self._deb:
            GLib.source_remove(self._deb)
            self._deb = 0
        return False

    # ── chargement (thread d'arrière-plan) ────────────────────────────
    def _charger(self):
        self._token += 1
        token = self._token
        self._scan, self._echec, self._ign = True, False, []
        ign = self._ign
        self.status.set_text(t(K + "scanning"))
        self._res, self._pages, self._i, self._nb_toc = {}, [], 0, 0
        self._vider(self.toc_list)          # ni l'ancien sommaire ni son bouton « plus » pendant la nouvelle analyse
        self.toc_more.set_visible(False)
        self._afficher()

        def _prog(fait, total):
            if token == self._token:
                self.status.set_text(tf(K + "scanning_n", fait, total))

        def _done(res):
            if token == self._token:
                self._scan, self._res = False, res
                self._repaginer()

        def _err(exc):
            if token == self._token:
                self._scan, self._echec = False, True
                self.status.set_text(tf(K + "error", exc))
                self._afficher()

        run_async_with_progress(lambda report: scanner(self.root, report, lambda: token != self._token, ign),
                                on_progress=_prog, on_done=_done, on_error=_err)

    def _on_search(self, entry):
        if self._deb:
            GLib.source_remove(self._deb)
        self._deb = GLib.timeout_add(250, self._filtrer)

    def _filtrer(self):
        self._deb = 0
        self._repaginer()
        return False

    def _repaginer(self):
        self._pages = paginer(self._res, filtre=self.search.get_text())
        self._i = 0
        self._nb_toc = 0
        self._vider(self.toc_list)
        self._remplir_sommaire()
        if not self._scan:   # le compteur suit le filtre : ce qui est listé, pas tout le projet
            som = sommaire(self._pages)
            txt = tf(K + "summary", sum(r[2] for r in som), len(som))
            self.status.set_text(txt + ("  ·  " + tf(K + "skipped", len(self._ign)) if self._ign else ""))
        self._afficher()

    # ── sommaire ──────────────────────────────────────────────────────
    def _remplir_sommaire(self):
        """Fichiers du livre par lots de _LOT_SOMMAIRE : un projet de plusieurs centaines de fichiers ne construit pas tout d'un coup."""
        if not self._res and not self._pages:
            return
        som = sommaire(self._pages)
        for rel, page, n in som[self._nb_toc:self._nb_toc + _LOT_SOMMAIRE]:
            row = Gtk.ListBoxRow()
            row._page = page
            line = Gtk.Box(spacing=8)
            set_margins(line, 6)
            line.append(Gtk.Label(label=rel, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.START))
            line.append(Gtk.Label(label=tf(K + "toc_count", n), css_classes=["dim-label"]))
            line.append(Gtk.Label(label=tf(K + "toc_page", page + 1), css_classes=["dim-label"], width_chars=9))
            row.set_child(line)
            self.toc_list.append(row)
        self._nb_toc = min(len(som), self._nb_toc + _LOT_SOMMAIRE)
        self.toc_more.set_visible(self._nb_toc < len(som))

    # ── pages ─────────────────────────────────────────────────────────
    def _aller(self, i):
        if 0 <= i < len(self._pages):
            self._i = i
            self._montrer("page")
            self._afficher()

    def _afficher(self):
        n = len(self._pages)
        self.lbl_page.set_text(tf(K + "page_fmt", self._i + 1, n) if n else "")
        self.btn_prev.set_sensitive(self._i > 0)
        self.btn_next.set_sensitive(self._i < n - 1)
        self._vider(self.page_box)
        if not n:
            if not self._scan and not self._echec:   # analyse finie : rien à montrer
                self.page_box.append(Gtk.Label(label=t(K + ("no_match" if self.search.get_text() else "empty")), css_classes=["dim-label"], margin_top=40))
            return
        pg = self._pages[self._i]
        titre = Gtk.Label(label=pg["fichier"], xalign=0, wrap=True, wrap_mode=Pango.WrapMode.CHAR, selectable=True, css_classes=["title-3"])
        self.page_box.append(titre)
        if pg["parties"] > 1:
            self.page_box.append(Gtk.Label(label=tf(K + "part_fmt", pg["partie"], pg["parties"]), xalign=0, css_classes=["dim-label"]))
        for e in pg["entrees"]:
            self.page_box.append(self._carte(pg["fichier"], e))
        GLib.idle_add(lambda: self.page_scroll.get_vadjustment().set_value(0) or False)

    def _carte(self, rel, e):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, css_classes=["card"])
        set_margins(card, 8)
        nom = e["name"] or Path(rel).name
        tete = Gtk.Box(spacing=8)
        tete.append(Gtk.Label(label=t(K + "kind_" + e["kind"]), css_classes=["dim-label"]))
        tete.append(Gtk.Label(label=f"<b>{GLib.markup_escape_text(nom)}</b>{GLib.markup_escape_text(e['sig'])}", use_markup=True, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END))
        tete.append(Gtk.Label(label=tf(K + "line_fmt", e["line"]), css_classes=["dim-label"]))
        lien = Gtk.Button(css_classes=["flat"], tooltip_text=t(K + "btn_open"), child=tete)   # toute la ligne d'en-tête est cliquable
        lien.connect("clicked", lambda *_: self._ouvrir(rel, e["line"]))
        bloc = Gtk.Button(icon_name="view-grid-symbolic", css_classes=["flat"], valign=Gtk.Align.CENTER, tooltip_text=t(K + "btn_open_block"))
        bloc.connect("clicked", lambda *_: self._ouvrir(rel, e["line"]))   # le bloc qui contient la ligne est sélectionné par BlockEditorView.goto_line
        lien.set_hexpand(True)
        ligne = Gtk.Box(spacing=4)
        ligne.append(lien)
        ligne.append(bloc)
        card.append(ligne)
        doc = e["doc"]
        lbl = Gtk.Label(label=doc if len(doc) <= _APERCU else doc[:_APERCU].rstrip() + "…", xalign=0, wrap=True, selectable=True)
        card.append(lbl)
        if len(doc) > _APERCU:
            plus = Gtk.ToggleButton(label=t(K + "more"), halign=Gtk.Align.START, css_classes=["flat"])

            def _bascule(b):
                lbl.set_text(doc if b.get_active() else doc[:_APERCU].rstrip() + "…")
                b.set_label(t(K + ("less" if b.get_active() else "more")))
            plus.connect("toggled", _bascule)
            card.append(plus)
        return card

    def _ouvrir(self, rel, ligne):
        if not self.open_file:
            return
        chemin = self.root / rel
        try:
            if self._avec_ligne:
                self.open_file(chemin, ligne)   # éditeur de blocs : fichier ouvert à la ligne de la définition
            else:
                self.open_file(chemin)          # rappel sans notion de ligne
        except Exception:
            signaler_erreur()


def show_livre_dialog(parent, root, open_file=None):
    """Ouvre le livre des docstrings du projet `root`. `open_file(Path, ligne)` : ouverture dans l'éditeur de blocs."""
    from .retract import retracter_a_la_fermeture
    retracter_a_la_fermeture(LivreDialog(parent, root, open_file)).present()  # fermé = explorateur replié
