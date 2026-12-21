"""Popovers qui ne dépassent JAMAIS la fenêtre
==========================================
Un Gtk.Popover prend la taille naturelle de son contenu : fenêtre posée sur la moitié de l'écran, un grand
popup (constructeur d'expression, menus d'ajout, catalogues…) débordait. `borner_popover(popover)` calcule la
place réellement disponible AU MOMENT de l'affichage (d'après la fenêtre de l'ancre, avant la première
mise en page), puis recalcule tant que le popover reste ouvert si la fenêtre change de taille (plein écran, partage
d'écran…). Un clic ailleurs dans la fenêtre referme le popover (sauf autohide=False). Au plafonnement :

  - contenu qui tient déjà -> ne touche à rien (même rendu qu'avant, aucun défilement ajouté) ;
  - contenu trop grand -> il défile DANS le popover (largeur et hauteur plafonnées à la fenêtre).

Si le contenu est déjà un Gtk.ScrolledWindow, seuls ses plafonds sont recalculés (jamais relevés au-dessus de ceux
déjà posés par l'appelant). Chaque ouverture recalcule : fenêtre agrandie ou réduite entre deux ouvertures = bon plafond.
"""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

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
    contenu = sw.get_child()
    mini = contenu.measure(Gtk.Orientation.HORIZONTAL, -1)[0] if contenu is not None else 0
    # jamais de barre horizontale, sauf contenu physiquement incompressible et plus large que la fenêtre
    sw.set_policy(Gtk.PolicyType.AUTOMATIC if mini > lw else Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    orig = getattr(sw, "_gy_orig", None)   # réglages de l'appelant, mémorisés (-1 = aucun)
    if orig is None:
        orig = sw._gy_orig = (sw.get_min_content_width(), sw.get_min_content_height(), sw.get_max_content_height())
    min_l, min_h, max_h = orig
    if getattr(popover, "_gy_suivre", False):   # le popover grandit et rétrécit avec la fenêtre
        fen_l = lw + 2 * _MARGE
        min_l = min(lw, max(360, min(560, int(fen_l * 0.3))))
        sw.set_overlay_scrolling(False)   # la barre verticale a sa propre place, elle ne recouvre rien
        max_l, max_h = min_l, min(lh, _place_autour(popover, lh))
    else:
        max_l, max_h = lw, lh if max_h <= 0 else min(max_h, lh)
    sw.set_min_content_width(-1)      # d'abord libérer les minimums : GTK refuse un maximum inférieur au minimum
    sw.set_min_content_height(-1)
    sw.set_max_content_width(max_l)
    sw.set_max_content_height(max_h)
    sw.set_min_content_width(min(min_l, max_l))
    sw.set_min_content_height(min(min_h, max_h))


def _place_autour(popover, repli: int) -> int:
    """Hauteur libre sous (ou au-dessus de) l'ancre, dans la fenêtre."""
    try:
        ancre = popover.get_parent()
        racine = ancre.get_root()
        ok, r = ancre.compute_bounds(racine)
        if ok and racine.get_height() > 0:
            haut = r.get_y()
            bas = racine.get_height() - haut - r.get_height()
            return max(160, int(max(haut, bas)) - _MARGE - 24)   # 24 : flèche et marges du popover
    except Exception:  # noqa: BLE001
        pass
    return repli


def _clic_fenetre(geste, _n, x, y, popover) -> None:
    """Filet de sécurité : après l'usage d'un menu déroulant interne, GTK4 peut perdre la fermeture automatique
    (seul Échap marchait). Un clic reçu par la surface de la FENÊTRE est forcément hors de tout popover."""
    racine = geste.get_widget()
    evt = geste.get_current_event()
    if evt is None or evt.get_surface() != racine.get_surface():
        return   # clic dans le popover ou dans l'un de ses sous-menus
    ancre = popover.get_parent()
    if isinstance(ancre, (Gtk.Button, Gtk.MenuButton)):
        cible = racine.pick(x, y, Gtk.PickFlags.DEFAULT)
        if cible is not None and (cible == ancre or cible.is_ancestor(ancre)):
            return   # le bouton du popover gère lui-même l'ouverture / fermeture
    popover.popdown()


def _suivre_fenetre(popover) -> None:
    _lacher_fenetre(popover)
    ancre = popover.get_parent()
    racine = ancre.get_root() if ancre is not None else None
    surface = racine.get_surface() if racine is not None else None
    if surface is None:
        return

    def _recalculer():
        popover._gy_attente = 0
        if popover.get_mapped():
            _appliquer(popover)
            popover.present()   # repositionne et redimensionne la surface du popover
        return False

    taille = [(racine.get_width(), racine.get_height())]

    def _redim(*_a):
        actuelle = (racine.get_width(), racine.get_height())
        if actuelle == taille[0]:
            return   # la fenêtre n'a pas changé : le popover ne bouge pas
        taille[0] = actuelle
        if not getattr(popover, "_gy_attente", 0):
            popover._gy_attente = GLib.idle_add(_recalculer)   # après la mise en page de la fenêtre

    geste = None
    if popover.get_autohide():
        geste = Gtk.GestureClick(button=0)
        geste.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        geste.connect("pressed", _clic_fenetre, popover)
        racine.add_controller(geste)
    popover._gy_liens = (racine, geste, surface, surface.connect("layout", _redim))


def _lacher_fenetre(popover) -> None:
    liens = getattr(popover, "_gy_liens", None)
    if liens is None:
        return
    popover._gy_liens = None
    racine, geste, surface, ident = liens
    surface.disconnect(ident)
    if geste is not None:
        racine.remove_controller(geste)


def borner_popover(popover, suivre: bool = False) -> None:
    """À appeler une fois à la création du popover. Le plafond est posé à chaque affichage, après que l'appelant a
    éventuellement (re)construit le contenu (signal « map », connecté ensuite donc exécuté ensuite).
    `suivre=True` : la taille du popover suit celle de la fenêtre (au lieu des plafonds fixes de l'appelant)."""
    popover._gy_suivre = suivre
    popover.connect("map", _appliquer)
    popover.connect("map", _suivre_fenetre)
    popover.connect("unmap", _lacher_fenetre)
