"""Popovers qui ne dépassent JAMAIS la fenêtre
==========================================
Un Gtk.Popover prend la taille naturelle de son contenu : fenêtre posée sur la moitié de l'écran, un grand
popup (constructeur d'expression, menus d'ajout, catalogues…) débordait. `borner_popover(popover)` calcule la
place réellement disponible AU MOMENT de l'affichage (d'après la fenêtre de l'ancre, avant la première
mise en page : aucune écoute du redimensionnement, donc aucun redimensionnement en cascade) et :

  - contenu qui tient déjà -> ne touche à rien (même rendu qu'avant, aucun défilement ajouté) ;
  - contenu trop grand -> il défile DANS le popover (largeur et hauteur plafonnées à la fenêtre).

Si le contenu est déjà un Gtk.ScrolledWindow, seuls ses plafonds sont recalculés (jamais relevés au-dessus de ceux
déjà posés par l'appelant). Chaque ouverture recalcule : fenêtre agrandie ou réduite entre deux ouvertures = bon plafond.
"""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

_MARGE = 16            # px gardés libres de chaque côté de la fenêtre
_REPLI = (600, 500)    # fenêtre non mesurable (pas encore dessinée, pas d'écran) : valeurs prudentes


def bornes_popover(popover) -> tuple[int, int]:
    """(largeur_max, hauteur_max) utilisables par ce popover : la taille de la fenêtre moins les marges."""
    larg, haut = 0, 0
    try:
        ancre = popover.get_parent()
        racine = (ancre.get_root() if ancre is not None else None) or popover.get_root()
        if racine is not None:
            larg, haut = racine.get_width(), racine.get_height()
            if larg <= 0 or haut <= 0:   # fenêtre pas encore dimensionnée : on prend le moniteur où elle se trouve
                geo = racine.get_display().get_monitor_at_surface(racine.get_surface()).get_geometry()
                larg, haut = geo.width, geo.height
    except Exception:  # noqa: BLE001 — mesure impossible : repli prudent, jamais d'erreur à l'ouverture d'un menu
        larg, haut = 0, 0
    if larg <= 0 or haut <= 0:
        larg, haut = _REPLI
    return max(220, larg - 2 * _MARGE), max(160, haut - 2 * _MARGE)


def _appliquer(popover) -> None:
    child = popover.get_child()
    if child is None:
        return
    lw, lh = bornes_popover(popover)
    if isinstance(child, Gtk.ScrolledWindow):
        sw = child
    else:
        try:   # taille naturelle : largeur, puis hauteur à cette largeur
            nw = child.measure(Gtk.Orientation.HORIZONTAL, -1)[1]
            nh = child.measure(Gtk.Orientation.VERTICAL, min(nw, lw))[1]
        except Exception:  # noqa: BLE001
            return
        if nw <= lw and nh <= lh:
            return   # tient déjà : rien à changer
        popover.set_child(None)
        sw = Gtk.ScrolledWindow()
        sw.set_propagate_natural_width(True)
        sw.set_propagate_natural_height(True)
        sw.set_child(child)
        popover.set_child(sw)
    sw.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
    orig_h = getattr(sw, "_gy_hmax", None)   # plafond de hauteur posé par l'appelant (mémorisé : -1 = aucun)
    if orig_h is None:
        orig_h = sw._gy_hmax = sw.get_max_content_height()
    sw.set_max_content_width(lw)
    sw.set_max_content_height(lh if orig_h <= 0 else min(orig_h, lh))
    if sw.get_min_content_width() > lw:
        sw.set_min_content_width(lw)
    if sw.get_min_content_height() > lh:
        sw.set_min_content_height(lh)


def borner_popover(popover) -> None:
    """À appeler une fois à la création du popover. Le plafond est posé à chaque affichage, après que l'appelant a
    éventuellement (re)construit le contenu (signal « map », connecté ensuite donc exécuté ensuite)."""
    popover.connect("map", _appliquer)
