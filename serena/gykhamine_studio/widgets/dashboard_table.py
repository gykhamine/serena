"""Tableau du tableau de bord : section repliable, une ligne par élément, une colonne par information, filtre et tri."""
from __future__ import annotations
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, GObject, Pango

from ..i18n import t

_K = "widgets/dashboard_table.py:"


class _Ligne(GObject.Object):
    def __init__(self, cellules):
        super().__init__()
        self.cellules = cellules


def _cle(v):
    return (0, v, "") if isinstance(v, (int, float)) else (1, 0, str(v).lower())


def _colonne(titre: str, i: int) -> Gtk.ColumnViewColumn:
    usine = Gtk.SignalListItemFactory()
    usine.connect("setup", lambda _f, item: item.set_child(
        Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END, margin_start=8, margin_end=8, margin_top=4, margin_bottom=4)))

    def lier(_f, item):
        texte = str(item.get_item().cellules[i])
        item.get_child().set_label(texte)
        item.get_child().set_tooltip_text(texte or None)

    usine.connect("bind", lier)
    col = Gtk.ColumnViewColumn(title=titre, factory=usine, resizable=True, expand=True)

    def comparer(a, b, *_):
        x, y = _cle(a.cellules[i]), _cle(b.cellules[i])
        return (x > y) - (x < y)

    col.set_sorter(Gtk.CustomSorter.new(comparer))
    return col


def table_section(titre: str, colonnes: list, lignes: list) -> Gtk.Expander:
    """colonnes = clés courtes (traduites) ; lignes = tuples de même longueur."""
    section = Gtk.Expander(label=f"{titre} ({len(lignes)})", margin_top=4)
    if not lignes:
        section.set_child(Gtk.Label(label=t(_K + "empty"), xalign=0, css_classes=["dim-label"], margin_start=12))
        return section
    magasin = Gio.ListStore(item_type=_Ligne)
    for ligne in lignes:
        magasin.append(_Ligne(ligne))
    # Le champ de filtre doit exister AVANT le filtre : le FilterListModel évalue le filtre dès sa création, et un filtre qui lit
    # `saisie` avant son affectation levait une erreur -> toutes les lignes étaient écartées, le tableau restait vide jusqu'à ce
    # qu'on touche à la barre de recherche (ce qui relançait le filtre).
    saisie = Gtk.SearchEntry(placeholder_text=t(_K + "filter"))
    filtre = Gtk.CustomFilter.new(lambda item, *_: saisie.get_text().lower() in " ".join(map(str, item.cellules)).lower())
    vue = Gtk.ColumnView(show_row_separators=True, show_column_separators=True)
    for i, cle in enumerate(colonnes):
        vue.append_column(_colonne(t(_K + cle), i))
    tri = Gtk.SortListModel(model=Gtk.FilterListModel(model=magasin, filter=filtre), sorter=vue.get_sorter())
    vue.set_model(Gtk.NoSelection(model=tri))
    boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_top=6)
    saisie.connect("search-changed", lambda *_: filtre.changed(Gtk.FilterChange.DIFFERENT))
    if len(lignes) > 8:
        boite.append(saisie)
    defil = Gtk.ScrolledWindow(child=vue, propagate_natural_height=True, min_content_height=min(360, 30 * len(lignes) + 36),
                               max_content_height=420)
    boite.append(defil)
    section.set_child(boite)
    return section
