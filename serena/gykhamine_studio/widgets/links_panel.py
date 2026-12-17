"""Panneau de liens du navigateur intégré : un bouton ouvre un sous-panneau (page du panneau latéral, jamais un popover) ; une rangée de boutons par catégorie (matrice catégorie × lien).
Un clic charge le lien dans la session persistante du navigateur (cookies, connexions et stockage web conservés d'une visite à l'autre)."""
from __future__ import annotations
from ..i18n import t
from ..popover_borne import borner_popover

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Pango

from ..config import set_margins
from .flowbox_borne import borner_flowbox

_K = "widgets/links_panel.py:"
LINKS = {  # catégorie (clé i18n) -> [(libellé, URL)]
    "data": [("Kaggle", "https://www.kaggle.com"), ("Hugging Face", "https://huggingface.co"), ("Google Dataset Search", "https://datasetsearch.research.google.com"),
             ("Data.gov", "https://data.gov"), ("UCI ML Repository", "https://archive.ics.uci.edu"), ("Zenodo", "https://zenodo.org")],
    "communication": [("WhatsApp", "https://web.whatsapp.com"), ("Facebook", "https://www.facebook.com"), ("LinkedIn", "https://www.linkedin.com"),
                      ("TikTok", "https://www.tiktok.com"), ("YouTube", "https://www.youtube.com")],
    "market": [("Alibaba", "https://www.alibaba.com"), ("Amazon", "https://www.amazon.com"), ("eBay", "https://www.ebay.com"),
               ("AliExpress", "https://www.aliexpress.com"), ("Etsy", "https://www.etsy.com")],
    "google": [("Google Workspace", "https://workspace.google.com"), ("Search Console (SEO)", "https://search.google.com/search-console")],
    "seo": [("Bing Webmaster (SEO)", "https://www.bing.com/webmasters"), ("DuckDuckGo (SEO)", "https://duckduckgo.com/duckduckgo-help-pages/results/")],
    "forums": [("Stack Overflow", "https://stackoverflow.com"), ("Reddit r/programming", "https://www.reddit.com/r/programming"), ("Hacker News", "https://news.ycombinator.com"),
               ("Dev.to", "https://dev.to"), ("GitHub Discussions", "https://github.com/orgs/community/discussions"), ("Stack Exchange", "https://stackexchange.com"),
               ("CodeProject", "https://www.codeproject.com"), ("Hashnode", "https://hashnode.com"), ("Lobsters", "https://lobste.rs"), ("SitePoint", "https://www.sitepoint.com/community")],
    "servers": [("PythonAnywhere", "https://www.pythonanywhere.com"), ("Render", "https://render.com"), ("Hostinger", "https://www.hostinger.com"),
                ("Railway", "https://railway.com"), ("Fly.io", "https://fly.io"), ("DigitalOcean", "https://www.digitalocean.com"), ("Heroku", "https://www.heroku.com")],
}


class SousPanneau:
    """Contenu d'un sous-panneau du navigateur. Ce n'est PAS un widget GTK et encore moins un Gtk.Popover : juste un conteneur Python qui garde
    le widget de contenu, les fonctions à appeler à chaque ouverture, et les deux commandes (ouvrir / fermer) que le panneau latéral branche."""

    def __init__(self):
        self.contenu = None          # widget affiché dans le panneau latéral (posé par le constructeur du sous-panneau)
        self._ouvertures = []        # fonctions appelées à CHAQUE ouverture (relire l'historique, les favoris, etc.)
        self._ouvrir = lambda: None  # branchés par build_tools_sidebar
        self._fermer = lambda: None
        self._est_ouvert = lambda: False

    def definir_contenu(self, widget) -> None:
        self.contenu = widget

    def a_louverture(self, fn) -> None:
        self._ouvertures.append(fn)

    def ouvrir(self) -> None:
        self._ouvrir()

    def fermer(self) -> None:
        self._fermer()

    def est_ouvert(self) -> bool:
        return self._est_ouvert()


class BoutonSousPanneau(Gtk.Button):
    """Bouton plat ordinaire qui ouvre son SousPanneau dans le panneau latéral des outils (à la place de Gtk.MenuButton + Gtk.Popover).
    Aucun popover, aucune surface flottante : le contenu vit dans la pile du panneau."""

    def __init__(self, icon_name=None, label=None, tooltip_text=None):
        super().__init__(css_classes=["flat"])
        if icon_name:
            self.set_icon_name(icon_name)
        elif label:
            self.set_label(label)
        if tooltip_text:
            self.set_tooltip_text(tooltip_text)
        self.panneau = SousPanneau()
        self.connect("clicked", lambda *_: self.panneau.ouvrir())

    def fermer(self) -> None:
        self.panneau.fermer()


def build_tools_sidebar(groups, close_on=()):
    """Panneau latéral des outils du navigateur (aucune fenêtre flottante, comme l'assistant de déploiement).
    Retourne (bouton à bascule pour la barre, panneau à poser à côté de la page).
    `groups` : [(clé i18n, [widgets])]. Les widgets ordinaires sont déplacés tels quels dans le panneau. Un BoutonSousPanneau ouvre son
    contenu DANS le panneau (page de la pile, bouton ◀ pour revenir) ; ses fonctions « à l'ouverture » sont rappelées à chaque ouverture.
    `close_on` : les boutons qui referment le panneau après leur action."""
    toggle = Gtk.MenuButton(icon_name="view-more-symbolic", css_classes=["flat"], tooltip_text=t(_K + "tools_tip"))  # même mécanisme que le bouton d'outils de la barre d'état (app/shell.py)
    pop = Gtk.Popover(autohide=True)
    borner_popover(pop)   # ne dépasse jamais la fenêtre
    panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
    panel.set_size_request(340, 420)  # taille fixe : un popover ne doit pas changer de taille pendant son affichage (Wayland)
    pop.set_child(panel)
    toggle.set_popover(pop)

    head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
    set_margins(head, 6)
    back = Gtk.Button(icon_name="go-previous-symbolic", css_classes=["flat"], visible=False)
    title = Gtk.Label(label=t(_K + "tools_tip"), xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
    shut = Gtk.Button(icon_name="window-close-symbolic", css_classes=["flat"])
    for w in (back, title, shut):
        head.append(w)
    panel.append(head)
    panel.append(Gtk.Separator())
    stack = Gtk.Stack(vexpand=True, hexpand=True, hhomogeneous=False, vhomogeneous=False,
                      transition_type=Gtk.StackTransitionType.CROSSFADE)
    panel.append(stack)
    root_title = t(_K + "tools_tip")
    pages = {}                 # BoutonSousPanneau -> nom de la page dans la pile
    state = {"courant": None}  # nom de la page affichée ("root" ou "subN")

    def to_root(*_):
        state["courant"] = "root"
        stack.set_visible_child_name("root")
        back.set_visible(False)
        title.set_label(root_title)

    def close(*_):
        pop.popdown()

    pop.connect("show", lambda *_: to_root())
    pop.connect("closed", lambda *_: state.__setitem__("courant", None))
    back.connect("clicked", to_root)
    shut.connect("clicked", close)

    def _page(btn):
        """Crée (une seule fois) la page de pile du sous-panneau ; None si le sous-panneau n'a pas de contenu."""
        name = pages.get(btn)
        if name is not None:
            return name
        child = btn.panneau.contenu
        if child is None:
            return None
        if child.get_parent() is not None:   # sécurité : un widget ne peut avoir qu'un seul parent
            child.unparent()
        if isinstance(child, Gtk.ScrolledWindow):
            sc = child
            sc.set_min_content_width(-1); sc.set_max_content_width(-1); sc.set_max_content_height(-1)
            sc.set_propagate_natural_width(False); sc.set_propagate_natural_height(False)
            sc.set_vexpand(True); sc.set_hexpand(True)
        else:
            sc = Gtk.ScrolledWindow(child=child, hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True, hexpand=True)
        name = "sub%d" % len(pages)
        pages[btn] = name
        stack.add_named(sc, name)
        return name

    def open_sub(btn):
        name = _page(btn)
        if name is None:
            return
        for fn in list(btn.panneau._ouvertures):   # ce que faisait le signal « show » d'un popover : relire le contenu
            try:
                fn()
            except Exception:
                from ..erreurs import signaler_erreur
                signaler_erreur()
        stack.set_visible_child_name(name)
        state["courant"] = name
        title.set_label(btn.get_tooltip_text() or root_title)
        back.set_visible(True)

    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    set_margins(box, 8)
    for cat, widgets in groups:
        box.append(Gtk.Label(label=t(_K + cat), xalign=0, css_classes=["dim-label"]))
        fb = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=8, column_spacing=4, row_spacing=4)
        for w in widgets:
            if isinstance(w, BoutonSousPanneau):
                sp = w.panneau
                sp._ouvrir = lambda b=w: open_sub(b)
                sp._fermer = close
                sp._est_ouvert = lambda b=w: pop.get_visible() and state["courant"] == pages.get(b)
            elif w in close_on:
                w.connect("clicked", close)
            fb.append(w)
        borner_flowbox(fb, 8)
        box.append(fb)
    root = Gtk.ScrolledWindow(child=box, hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True, hexpand=True)
    stack.add_named(root, "root")
    stack.set_visible_child_name("root")
    state["courant"] = None
    return toggle, panel


def build_links_button(navigate, open_guide=None) -> BoutonSousPanneau:
    """Bouton de barre → sous-panneau de liens ; `navigate(url)` ouvre le lien dans le navigateur ; `open_guide()` (facultatif) ouvre l'assistant
    de déploiement, proposé sous la catégorie « serveurs »."""
    bouton = BoutonSousPanneau(icon_name="applications-internet-symbolic", tooltip_text=t(_K + "tip"))
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    set_margins(box, 8)
    for cat, rows in LINKS.items():
        box.append(Gtk.Label(label=t(_K + cat), xalign=0, css_classes=["dim-label"]))
        fb = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=5, column_spacing=4, row_spacing=4)
        for name, url in rows:
            b = Gtk.Button(label=name, tooltip_text=url)
            b.connect("clicked", lambda _b, u=url: (bouton.fermer(), navigate(u)))
            fb.append(b)
        borner_flowbox(fb, 5)
        box.append(fb)
        if cat == "servers" and open_guide:
            g = Gtk.Button(label=t(_K + "guide"), icon_name="help-browser-symbolic", halign=Gtk.Align.START, tooltip_text=t(_K + "guide_tip"))
            g.connect("clicked", lambda *_: (bouton.fermer(), open_guide()))
            box.append(g)
    bouton.panneau.definir_contenu(Gtk.ScrolledWindow(child=box, hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True, hexpand=True))
    return bouton
