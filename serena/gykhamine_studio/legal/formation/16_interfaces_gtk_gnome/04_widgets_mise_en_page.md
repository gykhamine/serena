# 04 — Widgets et mise en page

## L'arbre de widgets
Une interface est un **arbre** : la fenêtre contient un enfant, qui contient d'autres widgets… C'est la **composition** du cours de POO. Un widget n'a qu'un seul parent ; l'ajouter ailleurs impose de le retirer d'abord.

```
ApplicationWindow
└── Box (vertical)
    ├── Label
    ├── Entry
    └── Box (horizontal)
        ├── Button
        └── Button
```

## Les conteneurs essentiels

| Widget | Rôle |
|---|---|
| `Gtk.Box` | alignement horizontal ou vertical (`append`, `prepend`, `remove`) |
| `Gtk.Grid` | grille : `attach(enfant, colonne, ligne, largeur, hauteur)` |
| `Gtk.ScrolledWindow` | ajoute des barres de défilement à son enfant |
| `Gtk.Stack` | une seule « page » visible à la fois |
| `Gtk.Paned` | deux zones redimensionnables |
| `Gtk.Overlay` | superpose des widgets |
| `Gtk.Revealer` | affiche/masque avec animation |
| `Gtk.Frame` | cadre autour d'un enfant |

## Les widgets courants

| Widget | Usage | Signal / propriété utile |
|---|---|---|
| `Gtk.Label` | texte | `label`, `xalign`, `wrap`, `selectable` |
| `Gtk.Button` | bouton | `clicked` |
| `Gtk.Entry` | saisie d'une ligne | `changed`, `activate`, `text` |
| `Gtk.SearchEntry` | champ de recherche | `search-changed` |
| `Gtk.CheckButton` | case à cocher / radio (`group`) | `toggled`, `active` |
| `Gtk.Switch` | interrupteur | `notify::active` |
| `Gtk.Scale`, `Gtk.SpinButton` | valeur numérique | `value-changed` |
| `Gtk.DropDown` | liste déroulante | `notify::selected` |
| `Gtk.TextView` | texte multiligne | via son `get_buffer()` |
| `Gtk.Image`, `Gtk.Picture` | icône / image | `icon_name`, `file` |
| `Gtk.ProgressBar` | progression | `fraction`, `pulse()` |

## Propriétés de disposition (communes à tous les widgets)
```python
widget.set_halign(Gtk.Align.CENTER)    # alignement horizontal : START, END, CENTER, FILL
widget.set_valign(Gtk.Align.START)
widget.set_hexpand(True)               # occupe l'espace horizontal libre
widget.set_vexpand(True)
widget.set_margin_top(12)              # aussi margin_bottom, margin_start, margin_end
widget.set_tooltip_text("Aide")
widget.set_sensitive(False)            # grisé
widget.set_visible(False)
widget.add_css_class("title-2")        # voir README 09
```
GTK ne fait **pas** de positionnement absolu : on décrit des **contraintes** (alignement, expansion, marges) et GTK calcule. C'est ce qui permet de s'adapter aux langues, aux tailles de police et d'écran.

## Exemple : un formulaire
```python
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

class Formulaire(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12,
                         margin_top=24, margin_bottom=24,
                         margin_start=24, margin_end=24)

        grille = Gtk.Grid(row_spacing=8, column_spacing=12)
        self.nom = Gtk.Entry(placeholder_text="Nom", hexpand=True)
        self.courriel = Gtk.Entry(placeholder_text="Courriel", hexpand=True)

        grille.attach(Gtk.Label(label="Nom", xalign=1), 0, 0, 1, 1)
        grille.attach(self.nom, 1, 0, 1, 1)
        grille.attach(Gtk.Label(label="Courriel", xalign=1), 0, 1, 1, 1)
        grille.attach(self.courriel, 1, 1, 1, 1)
        self.append(grille)

        self.envoyer = Gtk.Button(label="Envoyer", halign=Gtk.Align.END)
        self.envoyer.add_css_class("suggested-action")
        self.envoyer.connect("clicked", self.on_envoyer)
        self.append(self.envoyer)

    def on_envoyer(self, bouton):
        print(self.nom.get_text(), self.courriel.get_text())
```
`Formulaire` est une **classe réutilisable** : un widget composé. On la place dans une fenêtre avec `fenetre.set_child(Formulaire())`.

## Widget personnalisé : hériter et composer
```python
class CarteContact(Gtk.Box):
    __gtype_name__ = "CarteContact"

    def __init__(self, nom, courriel):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.append(Gtk.Label(label=nom, xalign=0, css_classes=["heading"]))
        self.append(Gtk.Label(label=courriel, xalign=0, css_classes=["dim-label"]))
```
(`heading` et `dim-label` sont des classes de style fournies par libadwaita/Adwaita.) On compose rarement en dessinant soi-même : on assemble des widgets existants.

## `Gtk.Stack` : plusieurs pages
```python
pile = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
pile.add_titled(Gtk.Label(label="Accueil"), "accueil", "Accueil")
pile.add_titled(Gtk.Label(label="Réglages"), "reglages", "Réglages")
pile.set_visible_child_name("reglages")
```
Avec libadwaita : `Adw.ViewStack` + `Adw.ViewSwitcher` (README 07).

## `Gtk.DropDown`
```python
liste = Gtk.DropDown.new_from_strings(["Rouge", "Vert", "Bleu"])
liste.connect("notify::selected", lambda dd, _: print(dd.get_selected()))
```

## Pièges fréquents
- Appeler `append` sur une fenêtre : utilise `set_child`.
- Oublier `hexpand/vexpand` : le widget ne grandit pas.
- Utiliser `set_size_request` partout : préfère laisser GTK calculer.
- Mettre du travail long dans un gestionnaire : l'interface gèle (README 10).

## À retenir
Arbre de widgets = composition. Conteneurs : `Box`, `Grid`, `Stack`, `ScrolledWindow`. Alignement + expansion + marges plutôt que des coordonnées. Un widget composé = une sous-classe de `Gtk.Box`.

## Exercices
1. Construis un formulaire d'inscription avec `Gtk.Grid` (nom, âge via `SpinButton`, newsletter via `Switch`).
2. Crée `CarteContact` et affiche trois cartes dans un `Gtk.Box` à l'intérieur d'une `ScrolledWindow`.
3. Fais afficher/masquer une zone avec `Gtk.Revealer` au clic sur un bouton.
