# 02 — GObject et PyGObject : propriétés et signaux

## Pourquoi GObject ?
GTK est écrit en C, mais conçu **orienté objet** grâce à **GObject** : classes, héritage simple, interfaces, **propriétés** et **signaux**. PyGObject te laisse écrire des sous-classes Python de ces classes. Tout widget est un `GObject.Object`.

```python
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import GObject, Gtk

print(Gtk.Button.__mro__)   # Button → Widget → InitiallyUnowned → Object …
```

## Une classe GObject en Python
```python
from gi.repository import GObject

class Personne(GObject.Object):
    __gtype_name__ = "Personne"            # nom GType unique (recommandé)

    nom = GObject.Property(type=str, default="")
    age = GObject.Property(type=int, default=0, minimum=0, maximum=150)

    def __init__(self, nom, age):
        super().__init__(nom=nom, age=age)  # les propriétés se passent au constructeur

p = Personne("Awa", 30)
p.age += 1                                   # accès comme un attribut
print(p.nom, p.age, p.props.age)
```
Une **propriété GObject** diffère d'un attribut Python : elle a un **type**, des bornes, et surtout elle **émet un signal** quand elle change.

## Propriété avec logique (`@GObject.Property`)
```python
class Compteur(GObject.Object):
    def __init__(self):
        super().__init__()
        self._valeur = 0

    @GObject.Property(type=int, default=0)
    def valeur(self):
        return self._valeur

    @valeur.setter
    def valeur(self, v):
        self._valeur = max(0, v)             # validation (encapsulation)
```
C'est le `@property` de Python (README 04 de POO), enrichi du type GObject.

## Signaux : le patron Observer
Chaque changement de propriété émet `notify::nom`.
```python
def quand_change(objet, pspec):
    print("valeur =", objet.valeur)

c = Compteur()
id_signal = c.connect("notify::valeur", quand_change)
c.valeur = 5
c.disconnect(id_signal)                       # se désabonner
```

### Déclarer ses propres signaux
```python
class Minuteur(GObject.Object):
    __gsignals__ = {
        # nom : (drapeau d'exécution, type de retour, (types des paramètres))
        "tic": (GObject.SignalFlags.RUN_FIRST, None, (int,)),
    }

    def __init__(self):
        super().__init__()
        self.n = 0

    def avancer(self):
        self.n += 1
        self.emit("tic", self.n)

m = Minuteur()
m.connect("tic", lambda obj, n: print("tic", n))
m.avancer()
```
Forme décorateur, équivalente :
```python
class Minuteur2(GObject.Object):
    @GObject.Signal(arg_types=(int,))
    def tic(self, n):
        pass            # gestionnaire par défaut (facultatif)
```
Le premier paramètre d'un gestionnaire est **toujours l'objet émetteur**.

## Lier deux propriétés
```python
saisie = Gtk.Entry()
etiquette = Gtk.Label()
saisie.bind_property("text", etiquette, "label", GObject.BindingFlags.SYNC_CREATE)
```
L'étiquette suit le texte. Drapeaux : `SYNC_CREATE` (copie initiale), `BIDIRECTIONAL` (dans les deux sens), `INVERT_BOOLEAN`. Une transformation est possible avec `transform_to=lambda liaison, valeur: …`.

## Méthodes virtuelles : `do_*`
Pour redéfinir un comportement de la classe parente, on déclare `do_<nom>` :
```python
class MonApp(Gtk.Application):
    def do_startup(self):
        Gtk.Application.do_startup(self)     # appeler le parent !
    def do_activate(self):
        ...
```
(équivalent des méthodes surchargées vues en héritage ; pense à appeler le parent.)

## Cycle de vie
- Les objets GObject sont **comptés en références** côté C ; PyGObject garde le lien avec l'objet Python tant que nécessaire.
- Un widget retiré de sa fenêtre et sans autre référence est libéré.
- Un gestionnaire `connect` avec un `lambda` qui capture `self` peut créer des **cycles** (voir README 13 de POO) : déconnecte les signaux des objets de longue durée.

## Correspondance avec la POO du cours

| Concept POO | GObject |
|---|---|
| Classe / instance | `GType` / `GObject.Object` |
| Attribut contrôlé (`@property`) | `GObject.Property` (+ signal `notify`) |
| Observer | `connect` / `emit` |
| Méthode redéfinie | `do_*` |
| Interface (abstraction) | interfaces GObject, ex. `Gio.ListModel` |
| Composition | un widget contient des widgets (arbre) |

## À retenir
Tout est GObject. Propriétés typées avec `notify`, signaux pour la communication, `do_*` pour surcharger, `__gtype_name__` pour nommer le type.

## Exercices
1. Crée `Compte(GObject.Object)` avec une propriété `solde` ≥ 0 et un signal `decouvert`.
2. Connecte `notify::solde` pour afficher chaque changement.
3. Lie `solde` à la propriété `label` d'un `Gtk.Label` avec `bind_property`.
