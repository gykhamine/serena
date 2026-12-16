"""autosize_text — zones de texte multi-lignes dont la HAUTEUR SUIT LE CONTENU (une seule implémentation partagée).

Problème corrigé : une zone de texte posée dans un Gtk.ScrolledWindow à hauteur bornée (min 70 / max 220 px, ou fixe) au
milieu d'un formulaire lui-même défilant (ex. éditeur no-code de settings.py : MIDDLEWARE, INSTALLED_APPS…) donnait une
fenêtre minuscule : une seule ligne visible, des barres de défilement qui mangeaient la place, et un double défilement.

Ici la zone prend exactement la hauteur du texte affiché (retours automatiques compris, mesure Pango avec la police et la
largeur réelles), grandit et rétrécit avec le texte, sans plafond par défaut : c'est le défilement de la page qui défile.
Les barres internes sont en surimpression (aucune place perdue). `max_lines` n'est à donner que si un plafond est voulu.
Même technique que multiline_input.MultilineInput._refit. Aucune dépendance au reste du projet.
"""
from __future__ import annotations
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Pango


def bind_autosize(scroller: Gtk.ScrolledWindow, view: Gtk.TextView, min_lines: int = 3, max_lines: int | None = None) -> None:
    """Règle `scroller` (qui contient `view`, Gtk.TextView ou GtkSource.View) pour que sa hauteur suive le contenu."""
    wrap = view.get_wrap_mode() != Gtk.WrapMode.NONE
    scroller.set_hexpand(True)
    scroller.set_vexpand(False)
    scroller.set_overlay_scrolling(True)                       # barres en surimpression : elles ne prennent aucune place
    scroller.set_propagate_natural_height(False)               # hauteur = min_content_height, posé par _refit (déterministe)
    scroller.set_max_content_height(-1)
    # Sans plafond, la zone ne défile jamais d'elle-même (EXTERNAL = pas de barre, la page défile) ; avec plafond, barre auto.
    scroller.set_policy(Gtk.PolicyType.NEVER if wrap else Gtk.PolicyType.AUTOMATIC,
                        Gtk.PolicyType.AUTOMATIC if max_lines else Gtk.PolicyType.EXTERNAL)
    state = {"h": -1, "w": -1, "text": None}

    def _refit(*_a):
        buf = view.get_buffer()
        text = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False) or " "
        lay = view.create_pango_layout(text)
        w = view.get_visible_rect().width or view.get_width()   # zone de texte réelle (sans les numéros de ligne)
        if wrap:
            if w <= 0:
                return False                                   # largeur pas encore connue : on réessaiera à l'allocation
            lay.set_wrap(Pango.WrapMode.WORD_CHAR)
            lay.set_width(max(w - view.get_left_margin() - view.get_right_margin(), 20) * Pango.SCALE)
        lh = max(view.create_pango_layout("M").get_pixel_size()[1], 12)
        content = lay.get_pixel_size()[1] + view.get_top_margin() + view.get_bottom_margin()
        h = max(content + lh // 2, min_lines * lh)             # + demi-ligne : jamais de dernière ligne rognée
        if max_lines:
            h = min(h, max_lines * lh)
        # ANTI-BOUCLE : une barre de défilement qui apparaît / disparaît change la largeur de quelques pixels, donc la
        # hauteur, donc à nouveau la barre. À texte égal et largeur presque égale, la zone peut grandir, jamais rétrécir.
        if text == state["text"] and abs(w - state["w"]) <= 24 and h < state["h"]:
            return False
        state["text"], state["w"] = text, w
        if h != state["h"]:
            state["h"] = h
            scroller.set_min_content_height(h)
        return False

    view.get_buffer().connect("changed", lambda *_a: _refit())
    scroller.get_hadjustment().connect("notify::page-size", _refit)   # largeur changée -> les retours automatiques changent
    scroller.connect("map", lambda *_a: GLib.idle_add(_refit))
    GLib.idle_add(_refit)


def autosize_textview(view: Gtk.TextView, min_lines: int = 3, max_lines: int | None = None) -> Gtk.ScrolledWindow:
    """Enveloppe `view` dans un ScrolledWindow qui s'adapte au contenu ; renvoie ce conteneur (à ajouter au formulaire)."""
    sc = Gtk.ScrolledWindow()
    sc.set_child(view)
    bind_autosize(sc, view, min_lines, max_lines)
    return sc
