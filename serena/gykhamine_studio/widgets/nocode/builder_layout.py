"""Présentation commune des constructeurs no-code — design du Constructeur de formulaires
=====================================================================================
Reprend, sans rien modifier dans django_forms_dialog.py (référence graphique), les
éléments visuels de sa colonne de gauche pour que les autres constructeurs (vues, logique,
JS, C/C++, admin, signaux, templatetags, CSS) s'y alignent : panneau de 340 px, blocs
encadrés (Gtk.Frame) par fichier/groupe avec un en-tête « dim-label » + boutons ➕, et
boutons d'éléments pleine largeur en style « ctrl-btn ». Purement visuel : aucun callback,
aucune donnée, aucune structure de dialogue n'est touchée.
"""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Pango

LEFT_WIDTH = 340


def bound_width(widget: Gtk.Widget) -> Gtk.Widget:
    """Aucun libellé ne doit imposer sa largeur : un Gtk.Label sans retour à la ligne ni
    ellipse annonce la largeur de tout son texte comme MINIMUM, et pousse le panneau (donc
    les boutons) toujours plus large. Libellé de bouton -> ellipse ; autre libellé -> retour à
    la ligne. Ne descend ni dans les menus/listes déroulantes ni dans les onglets."""
    if isinstance(widget, Gtk.Label):
        if not widget.get_wrap() and widget.get_ellipsize() == Pango.EllipsizeMode.NONE:
            if isinstance(widget.get_parent(), Gtk.Button):
                widget.set_ellipsize(Pango.EllipsizeMode.END)
            else:
                widget.set_wrap(True)
                widget.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        return widget
    if isinstance(widget, (Gtk.DropDown, Gtk.MenuButton, Gtk.Notebook, Gtk.Popover)):
        return widget
    child = widget.get_first_child()
    while child:
        bound_width(child)
        child = child.get_next_sibling()
    return widget


def group_block(container: Gtk.Box, title: str | None = None) -> Gtk.Box:
    """Bloc encadré (comme DjangoFormsDialog._build_file_block) ; retourne la boîte
    interne où ajouter les boutons d'éléments. `title` : en-tête « dim-label » optionnel."""
    frame = Gtk.Frame()
    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    for m in ("top", "bottom", "start", "end"):
        getattr(outer, f"set_margin_{m}")(6)
    frame.set_child(outer)
    container.append(frame)
    if title:
        head = Gtk.Box(spacing=6)  # icône symbolique, jamais d'emoji dans le libellé
        head.append(Gtk.Image.new_from_icon_name("text-x-generic-symbolic"))
        head.append(bound_width(Gtk.Label(label=title.strip(), xalign=0, hexpand=True, css_classes=["dim-label"])))
        outer.append(head)
    return outer


def wrap_file_row(container: Gtk.Box, file_row: Gtk.Widget) -> Gtk.Box:
    """Place une rangée d'en-tête existante (libellé + boutons ➕) dans un bloc encadré."""
    outer = group_block(container)
    outer.append(bound_width(file_row))
    return outer


def style_item_button(btn: Gtk.Button) -> Gtk.Button:
    """Bouton d'élément pleine largeur, style « ctrl-btn » (comme les formulaires)."""
    btn.set_has_frame(True)
    btn.remove_css_class("flat")
    btn.add_css_class("ctrl-btn")
    btn.set_hexpand(True)
    btn.set_halign(Gtk.Align.FILL)
    label = btn.get_label()
    if label:
        btn.set_label(label.strip())
    bound_width(btn)
    return btn
