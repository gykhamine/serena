"""Assistant de déploiement du navigateur intégré : à côté de la page web (Gtk.Paned), et son propre espace divisé en deux onglets,
« Informations » (plateforme et champs) et « Étapes » (cartes dans l'ordre, commandes à copier d'un clic, remplies avec les informations
saisies). Données : deploy_guide_data.py (sans GTK) ; textes : catalogues de langue (clés « widgets/deploy_guide.py:<id>_t / _d »),
jamais écrits ici."""
from __future__ import annotations
from ..i18n import t, tf

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Pango

from ..config import set_margins
from ..ui_icons import tab_label_box
from ..deploy_guide_data import CHAMPS, DEFAUTS, PLATEFORMES, champs_utilises, detecter_projet, etapes, fill

_K = "widgets/deploy_guide.py:"


class DeployGuide(Gtk.Box):
    """Panneau guide : choix de la plateforme, champs d'information, puis une carte par étape (cases à cocher, liens, commandes à copier)."""

    def __init__(self, navigate, get_project_root, on_close, on_flip=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(self, 6)
        self._nav, self._get_root = navigate, get_project_root
        self._vals = {c: "" for c in CHAMPS}
        self._entries, self._rows, self._refresh, self._done = {}, {}, [], {}
        self._plat = next(iter(PLATEFORMES))
        head = Gtk.Box(spacing=4)
        head.append(Gtk.Label(label=t(_K + "title"), xalign=0, hexpand=True, css_classes=["heading"]))
        if on_flip is not None:
            flip = Gtk.Button(icon_name="view-dual-symbolic", css_classes=["flat"], tooltip_text=t(_K + "flip"))
            flip.connect("clicked", lambda *_: on_flip())
            head.append(flip)
        close = Gtk.Button(icon_name="window-close-symbolic", css_classes=["flat"], tooltip_text=t(_K + "close"))
        close.connect("clicked", lambda *_: on_close())
        head.append(close)
        self.append(head)
        self._bar = Gtk.ProgressBar(show_text=True)  # au-dessus des onglets : l'avancement reste visible dans les deux
        self.append(self._bar)
        # L'espace de l'assistant est divisé en deux onglets pleine taille : chacun dispose de toute la place.
        self._tabs = Gtk.Notebook(hexpand=True, vexpand=True, show_border=False)
        self.append(self._tabs)
        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(info, 6)
        self._drop = Gtk.DropDown(model=Gtk.StringList.new(list(PLATEFORMES)), tooltip_text=t(_K + "platform"))
        self._drop.connect("notify::selected", self._on_platform)
        info.append(self._drop)
        info.append(Gtk.Label(label=t(_K + "fields"), xalign=0, wrap=True, css_classes=["heading"]))
        self._grid = Gtk.Grid(column_spacing=6, row_spacing=4)
        info.append(self._grid)
        for i, c in enumerate(CHAMPS):
            lab = Gtk.Label(label=t(_K + "f_" + c), xalign=0, wrap=True, hexpand=True)
            ent = Gtk.Entry(placeholder_text=DEFAUTS[c], width_chars=18)
            ent.connect("changed", self._on_field, c)
            self._grid.attach(lab, 0, i, 1, 1)
            self._grid.attach(ent, 1, i, 1, 1)
            self._entries[c], self._rows[c] = ent, (lab, ent)
        self._tabs.append_page(Gtk.ScrolledWindow(child=info, vexpand=True, hexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER),
                               tab_label_box("dialog-information-symbolic", t(_K + "tab_info")))
        self._list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(self._list, 6)
        self._tabs.append_page(Gtk.ScrolledWindow(child=self._list, vexpand=True, hexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER),
                               tab_label_box("view-list-symbolic", t(_K + "tab_steps")))
        self.prefill()
        self._build()

    def prefill(self):
        """Valeurs de départ lues dans le projet ouvert (dépôt Git, nom du projet) — sans écraser ce que la personne a déjà tapé."""
        try:
            info = detecter_projet(self._get_root())
        except Exception:
            info = {}
        for c, v in info.items():
            if not self._entries[c].get_text().strip():
                self._entries[c].set_text(v)

    def _on_field(self, ent, c):
        self._vals[c] = ent.get_text()
        for fn in self._refresh:
            fn()

    def _on_platform(self, *_):
        self._plat = list(PLATEFORMES)[self._drop.get_selected()]
        self._build()

    def _build(self):
        """Reconstruit la liste d'étapes de la plateforme choisie (préparation commune + étapes propres)."""
        self._refresh = []
        child = self._list.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self._list.remove(child)
            child = nxt
        used = champs_utilises(self._plat)
        for c, (lab, ent) in self._rows.items():
            lab.set_visible(c in used)
            ent.set_visible(c in used)
        comm = len(etapes(self._plat)) - len(PLATEFORMES[self._plat])
        self._done.setdefault(self._plat, set())
        for n, (ident, url, cmds) in enumerate(etapes(self._plat)):
            if n == 0:
                self._list.append(Gtk.Label(label=t(_K + "sec_prep"), xalign=0, css_classes=["dim-label"]))
            if n == comm:
                self._list.append(Gtk.Label(label=tf(_K + "sec_plat", self._plat), xalign=0, css_classes=["dim-label"]))
            self._list.append(self._card(n + 1, ident, url, cmds))
        self._progress()

    def _card(self, num, ident, url, cmds):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, css_classes=["card"])
        set_margins(card, 8)
        top = Gtk.Box(spacing=6)
        chk = Gtk.CheckButton(active=ident in self._done[self._plat], tooltip_text=t(_K + "done"))
        chk.connect("toggled", self._on_done, ident)
        top.append(chk)
        top.append(Gtk.Label(label=f"{num}. " + t(_K + ident + "_t"), xalign=0, wrap=True, hexpand=True, css_classes=["heading"]))
        if url:
            btn = Gtk.Button(icon_name="web-browser-symbolic", css_classes=["flat"], tooltip_text=t(_K + "open"))
            btn.connect("clicked", lambda *_: self._nav(fill(url, self._vals)))
            top.append(btn)
        card.append(top)
        card.append(Gtk.Label(label=t(_K + ident + "_d"), xalign=0, wrap=True, selectable=True))
        for raw in cmds:
            card.append(self._command(raw))
        return card

    def _command(self, raw):
        """Une commande : cadre à fond propre (classe deploy-cmd) contenant le texte, bouton Copier à droite. Pas de défilement interne :
        un texte à retour à la ligne dans un ScrolledWindow imbriqué s'effondrait à zéro (commande invisible)."""
        row = Gtk.Box(spacing=4)
        lab = Gtk.Label(xalign=0, hexpand=True, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, selectable=True, css_classes=["monospace"])
        frame = Gtk.Box(hexpand=True, css_classes=["deploy-cmd"])
        frame.append(lab)
        cp = Gtk.Button(icon_name="edit-copy-symbolic", css_classes=["flat"], valign=Gtk.Align.START, tooltip_text=t(_K + "copy"))

        def show():
            lab.set_text(fill(raw, self._vals))
        show()
        self._refresh.append(show)
        cp.connect("clicked", lambda *_: self._copy(fill(raw, self._vals)))
        row.append(frame)
        row.append(cp)
        return row

    def _copy(self, text):
        Gdk.Display.get_default().get_clipboard().set(text)
        from ..notifications import notifier
        notifier(t(_K + "copied"))

    def _on_done(self, chk, ident):
        (self._done[self._plat].add if chk.get_active() else self._done[self._plat].discard)(ident)
        self._progress()

    def _progress(self):
        total, ok = len(etapes(self._plat)), len(self._done[self._plat])
        self._bar.set_fraction(ok / total if total else 0)
        self._bar.set_text(tf(_K + "progress", ok, total))


class BrowserGuideMixin:
    """Assistant à côté de la page : `self._split` (Gtk.Paned, créé par le navigateur) a la page web pour premier enfant et l'assistant pour
    second, ajouté à la demande. Côte à côte par défaut (empilé en portrait via adaptive_paned) ; bouton de bascule dans l'en-tête de
    l'assistant ; replié en plein écran de page."""
    _guide = None
    _guide_was_visible = False

    def _guide_open(self, *_):
        if self._guide is None:
            self._guide = DeployGuide(self.navigate_to, self._get_project_root_cb, self._guide_close, self._guide_flip)
            self._split.set_end_child(self._guide)
        else:
            self._guide.prefill()
        self._guide.set_visible(True)
        self._guide_place()

    def _guide_close(self, *_):
        if self._guide is not None:
            self._guide.set_visible(False)

    def _guide_flip(self):
        """Bascule côte à côte / l'un sous l'autre."""
        horiz = self._split.get_orientation() == Gtk.Orientation.HORIZONTAL
        self._split.set_orientation(Gtk.Orientation.VERTICAL if horiz else Gtk.Orientation.HORIZONTAL)
        self._guide_place()

    def _guide_place(self):
        """Partage la place à parts à peu près égales (la page un peu moins) ; réessaie tant que le Paned n'est pas alloué."""
        def _pos(essais=20):
            horiz = self._split.get_orientation() == Gtk.Orientation.HORIZONTAL
            size = self._split.get_width() if horiz else self._split.get_height()
            if size <= 0:   # réessais espacés et comptés, jamais un idle sans fin
                if essais:
                    GLib.timeout_add(50, _pos, essais - 1)
                return False
            self._split.set_position(int(size * 0.45))
            return False
        GLib.idle_add(_pos)

    def _guide_fullscreen(self, on):
        """Plein écran de la page : l'assistant se replie ; au retour, il revient s'il était ouvert."""
        if self._guide is None:
            return
        if on:
            self._guide_was_visible = self._guide.get_visible()
            self._guide.set_visible(False)
        else:
            self._guide.set_visible(self._guide_was_visible)
