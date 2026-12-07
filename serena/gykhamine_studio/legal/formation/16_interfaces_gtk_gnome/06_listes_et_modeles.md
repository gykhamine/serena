# 06 — Listes et modèles (`Gio.ListModel`, `ListView`)

## Le principe : séparer données et affichage
GTK 4 sépare le **modèle** (les données) de la **vue** (les widgets). C'est le patron *Modèle–Vue* : la vue **observe** le modèle et se met à jour quand il change (signal `items-changed`). Le matériel ancien (`Gtk.TreeView`, `Gtk.ListStore`) est déprécié.

## Les briques

| Brique | Rôle |
|---|---|
| `Gio.ListModel` | **interface** : une liste d'objets (`get_n_items`, `get_item`) |
| `Gio.ListStore` | modèle modifiable (`append`, `remove`, `splice`) |
| `Gtk.StringList` | modèle de chaînes tout fait |
| `Gtk.FilterListModel` / `Gtk.SortListModel` | filtrer / trier, sans copier les données |
| `Gtk.SingleSelection`, `Gtk.MultiSelection`, `Gtk.NoSelection` | gèrent la sélection |
| `Gtk.ListView`, `Gtk.GridView`, `Gtk.ColumnView` | vues (liste, grille, colonnes) |
| `Gtk.SignalListItemFactory` | fabrique les lignes de la vue |

## Un modèle d'objets
Les éléments d'un `ListStore` sont des `GObject.Object`.
```python
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GObject, Gtk

class Personne(GObject.Object):
    __gtype_name__ = "Personne"
    nom = GObject.Property(type=str, default="")
    age = GObject.Property(type=int, default=0)

    def __init__(self, nom, age):
        super().__init__(nom=nom, age=age)

magasin = Gio.ListStore(item_type=Personne)
for nom, age in [("Awa", 30), ("Moussa", 25), ("Léa", 41)]:
    magasin.append(Personne(nom, age))
```

## Afficher : `ListView` + fabrique
```python
usine = Gtk.SignalListItemFactory()

def setup(usine, ligne):                    # crée le widget (une fois par ligne visible)
    ligne.set_child(Gtk.Label(xalign=0, margin_start=12, margin_end=12,
                              margin_top=6, margin_bottom=6))

def bind(usine, ligne):                     # associe un objet au widget
    personne = ligne.get_item()
    ligne.get_child().set_label(f"{personne.nom} ({personne.age})")

usine.connect("setup", setup)
usine.connect("bind", bind)

selection = Gtk.SingleSelection(model=magasin)
vue = Gtk.ListView(model=selection, factory=usine)

defilement = Gtk.ScrolledWindow(child=vue, vexpand=True)    # toujours dans un ScrolledWindow
```

### Le cycle de la fabrique
`setup` → `bind` → `unbind` → `teardown`. **Les widgets sont recyclés** : quand on fait défiler, une même ligne reçoit un autre objet. Conséquences :
- ne **stocke pas d'état** dans le widget (il appartient à l'objet du modèle) ;
- ce que tu relies dans `bind` (signaux, `bind_property`), tu le **délies dans `unbind`**.

### Une ligne qui suit l'objet (liaison de propriétés)
```python
class LignePersonne(Gtk.Box):
    def __init__(self):
        super().__init__(spacing=12, margin_top=6, margin_bottom=6, margin_start=12, margin_end=12)
        self.nom = Gtk.Label(xalign=0, hexpand=True)
        self.age = Gtk.Label()
        self.append(self.nom); self.append(self.age)
        self._liaisons = []

    def lier(self, personne):
        f = GObject.BindingFlags.SYNC_CREATE
        self._liaisons = [
            personne.bind_property("nom", self.nom, "label", f),
            personne.bind_property("age", self.age, "label", f),   # int → texte automatique
        ]

    def delier(self):
        for liaison in self._liaisons:
            liaison.unbind()
        self._liaisons = []

usine.connect("setup",  lambda u, l: l.set_child(LignePersonne()))
usine.connect("bind",   lambda u, l: l.get_child().lier(l.get_item()))
usine.connect("unbind", lambda u, l: l.get_child().delier())
```
Quand `personne.nom` change, la ligne se met à jour **sans code** : c'est l'intérêt des propriétés GObject.

## Filtrer et trier (sans toucher aux données)
```python
expression = Gtk.PropertyExpression.new(Personne, None, "nom")

filtre = Gtk.StringFilter(expression=expression)          # insensible à la casse par défaut
filtres = Gtk.FilterListModel(model=magasin, filter=filtre)

tri = Gtk.StringSorter(expression=expression)
tries = Gtk.SortListModel(model=filtres, sorter=tri)

selection = Gtk.SingleSelection(model=tries)

recherche = Gtk.SearchEntry()
recherche.connect("search-changed", lambda e: filtre.set_search(e.get_text()))
```
Les modèles s'**empilent** : `magasin → filtre → tri → sélection → vue`. Pour un critère libre : `Gtk.CustomFilter.new(fonction)` et `Gtk.CustomSorter.new(fonction)`.

## Réagir aux changements du modèle
```python
magasin.connect("items-changed", lambda m, position, retires, ajoutes: print(position, retires, ajoutes))
```
Modifier le modèle (`append`, `remove(i)`) met la vue à jour toute seule.

## Cas simple : `Gtk.ListBox`
Pour **peu** de lignes (réglages, listes courtes) : `Gtk.ListBox` accepte des widgets directement, et `bind_model(modele, fonction_de_creation)` si on veut un modèle.
```python
liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
```
Avec libadwaita, les lignes sont des `Adw.ActionRow` (README 07). Pour de **grandes** listes : `ListView` (il ne crée que les lignes visibles).

## Colonnes : `Gtk.ColumnView`
Même principe qu'une `ListView`, avec plusieurs `Gtk.ColumnViewColumn`, chacune avec sa fabrique ; permet l'en-tête cliquable pour trier. À utiliser pour des tableaux.

## À retenir
Modèle (`Gio.ListStore` d'objets GObject) → filtre/tri → sélection → vue (`ListView`) avec fabrique. Widgets recyclés : lier dans `bind`, délier dans `unbind`. `ListBox` pour les petites listes.

## Exercices
1. Affiche une liste de `Personne` avec `ListView` ; ajoute un bouton « Ajouter » qui appelle `magasin.append`.
2. Ajoute une `SearchEntry` pour filtrer par nom.
3. Trie par âge avec un `Gtk.CustomSorter`.
