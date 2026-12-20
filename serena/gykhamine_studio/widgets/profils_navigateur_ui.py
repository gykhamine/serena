"""profils_navigateur_ui — choix du profil de connexion (comptes Google, etc.) pour le navigateur intégré et pour Deeper.

La logique (liste, création, profil actif, dossiers) vit dans profils_navigateur.py, sans GTK. Ici : le contenu commun (liste des profils, champ
« nouveau profil ») et ses deux habillages — un sous-panneau d'outils pour le navigateur, un menu (popover) pour la barre de Deeper.
Choisir un profil = choisir quelle session s'affiche : rien n'est supprimé ni modifié dans les autres profils. Tous les textes viennent du catalogue."""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Pango

from ..config import set_margins, global_log
from ..i18n import t, tf
from .. import profils_navigateur as pn
from ..popover_borne import borner_popover
from .links_panel import BoutonSousPanneau


def _base():
    from .embedded_browser import _work_browser   # import tardif : embedded_browser importe ce module
    return _work_browser()


def _vider(box) -> None:
    while (c := box.get_first_child()):
        box.remove(c)


def _libelle(slug: str, nom: str) -> str:
    return nom or t("profils.defaut")


def _maj_tip(bouton) -> None:
    """Info-bulle du bouton : le profil actif y est rappelé."""
    base = _base()
    courant = dict(pn.lister(base)).get(pn.actif(base), "")
    bouton.set_tooltip_text(tf("profils.tip_actif", _libelle(pn.actif(base), courant)))


def construire_contenu(fermer=None, apres=None):
    """Retourne (widget, rafraichir). `fermer()` : referme le panneau ou le menu après un choix ; `apres()` : rappelé après tout changement d'affichage."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    set_margins(box, 8)

    def choisir(slug):
        base = _base()
        if pn.activer(base, slug):
            global_log(tf("profils.log.change", _libelle(slug, dict(pn.lister(base)).get(slug, ""))))
        rafraichir()
        if fermer:
            fermer()

    def creer(entree):
        base = _base()
        try:
            slug = pn.creer(base, entree.get_text())
        except ValueError:
            entree.add_css_class("error")
            return
        choisir(slug)   # le nouveau profil devient actif : c'est là qu'on se connecte avec l'autre adresse

    def rafraichir():
        _vider(box)
        base = _base()
        courant = pn.actif(base)
        box.append(Gtk.Label(label=t("profils.titre"), xalign=0, css_classes=["heading"]))
        for slug, nom in pn.lister(base):
            ligne = Gtk.Box(spacing=6)
            ligne.append(Gtk.Label(label=_libelle(slug, nom), xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END, max_width_chars=28))
            if slug == courant:
                ligne.append(Gtk.Image.new_from_icon_name("object-select-symbolic"))
            b = Gtk.Button(css_classes=["flat"], tooltip_text=t("profils.actif" if slug == courant else "profils.activer"))
            b.set_child(ligne)
            if slug == courant:
                b.add_css_class("suggested-action")
            b.connect("clicked", lambda _b, s=slug: choisir(s))
            box.append(b)
        box.append(Gtk.Separator())
        nouveau = Gtk.Box(spacing=4)
        entree = Gtk.Entry(placeholder_text=t("profils.nouveau"), hexpand=True, width_chars=22)
        entree.connect("changed", lambda e: e.remove_css_class("error"))
        entree.connect("activate", creer)
        ajout = Gtk.Button(icon_name="list-add-symbolic", css_classes=["flat"], tooltip_text=t("profils.creer"))
        ajout.connect("clicked", lambda _b: creer(entree))
        nouveau.append(entree)
        nouveau.append(ajout)
        box.append(nouveau)
        box.append(Gtk.Label(label=t("profils.note"), xalign=0, wrap=True, max_width_chars=34, css_classes=["dim-label"]))
        if apres:
            apres()
    rafraichir()
    return box, rafraichir


def build_profiles_button() -> BoutonSousPanneau:
    """Bouton des outils du navigateur : ouvre la liste des profils dans le panneau latéral (comme les favoris, l'historique, le carnet de comptes)."""
    bouton = BoutonSousPanneau(icon_name="system-users-symbolic", tooltip_text=t("profils.tip"))
    box, rafraichir = construire_contenu(fermer=bouton.fermer, apres=lambda: _maj_tip(bouton))
    bouton.panneau.definir_contenu(Gtk.ScrolledWindow(child=box, hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True, hexpand=True))
    bouton.panneau.a_louverture(rafraichir)
    return bouton


def build_profiles_menu_button() -> Gtk.MenuButton:
    """Menu de la barre de Deeper (même contenu, en popover borné à la fenêtre)."""
    pop = Gtk.Popover()
    borner_popover(pop)
    mb = Gtk.MenuButton(icon_name="system-users-symbolic", tooltip_text=t("profils.tip"), popover=pop, css_classes=["flat", "nav-icon-btn"])
    box, rafraichir = construire_contenu(fermer=pop.popdown, apres=lambda: _maj_tip(mb))
    pop.set_child(box)
    pop.connect("show", lambda *_: rafraichir())
    return mb
