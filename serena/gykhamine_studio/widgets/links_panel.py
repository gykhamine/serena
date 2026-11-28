"""Panneau de liens du navigateur intégré : un bouton ouvre un popover ; une rangée de boutons par catégorie (matrice catégorie × lien).
Un clic charge le lien dans la session persistante du navigateur (cookies, connexions et stockage web conservés d'une visite à l'autre)."""
from __future__ import annotations
from ..i18n import t

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from ..config import set_margins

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


def build_tools_button(groups, close_on=()) -> Gtk.MenuButton:
    """Bouton de barre → popover qui regroupe les boutons de la barre du navigateur, une rangée par catégorie (même présentation que le
    panneau de liens). `groups` : [(clé i18n, [widgets])] ; les widgets sont déplacés tels quels (leurs signaux et leurs popovers restent).
    Le popover se referme après un clic sur ceux de `close_on` (actions ponctuelles) et reste ouvert pour les autres (zoom, bascules) ;
    il se referme aussi dès qu'un sous-panneau (MenuButton) se ferme : le parent resté ouvert ne répondait plus au clic extérieur (seul Échap le fermait)."""
    pop, box = Gtk.Popover(), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    set_margins(box, 8)
    for cat, widgets in groups:
        box.append(Gtk.Label(label=t(_K + cat), xalign=0, css_classes=["dim-label"]))
        fb = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=8, column_spacing=4, row_spacing=4)
        for w in widgets:
            fb.append(w)
            if w in close_on: w.connect("clicked", lambda *_: pop.popdown())
            elif isinstance(w, Gtk.MenuButton):  # sous-panneau (liens, favoris, historique, comptes) : une fois refermé, le panneau parent part aussi
                w.connect("notify::active", lambda b, _p: None if b.get_active() else pop.popdown())
        box.append(fb)
    sc = Gtk.ScrolledWindow(child=box, hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_width=True, propagate_natural_height=True,
                            max_content_height=480)  # règle « POPOVERS GTK » : jamais de carré vide
    pop.set_child(sc)
    return Gtk.MenuButton(icon_name="view-more-symbolic", popover=pop, css_classes=["flat"], tooltip_text=t(_K + "tools_tip"))


def build_links_button(navigate, open_guide=None) -> Gtk.MenuButton:
    """Bouton de barre → popover de liens ; `navigate(url)` ouvre le lien dans le navigateur ; `open_guide()` (facultatif) ouvre l'assistant
    de déploiement, proposé sous la catégorie « serveurs »."""
    pop, box = Gtk.Popover(), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    set_margins(box, 8)
    for cat, rows in LINKS.items():
        box.append(Gtk.Label(label=t(_K + cat), xalign=0, css_classes=["dim-label"]))
        fb = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=5, column_spacing=4, row_spacing=4)
        for name, url in rows:
            b = Gtk.Button(label=name, tooltip_text=url)
            b.connect("clicked", lambda _b, u=url: (pop.popdown(), navigate(u)))
            fb.append(b)
        box.append(fb)
        if cat == "servers" and open_guide:
            g = Gtk.Button(label=t(_K + "guide"), icon_name="help-browser-symbolic", halign=Gtk.Align.START, tooltip_text=t(_K + "guide_tip"))
            g.connect("clicked", lambda *_: (pop.popdown(), open_guide()))
            box.append(g)
    sc = Gtk.ScrolledWindow(child=box, hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_width=True, propagate_natural_height=True,
                            min_content_width=460, max_content_height=480)  # règle « POPOVERS GTK » : jamais de carré vide
    pop.set_child(sc)
    return Gtk.MenuButton(icon_name="applications-internet-symbolic", popover=pop, css_classes=["flat"], tooltip_text=t(_K + "tip"))
