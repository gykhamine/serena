# 11 — Dataclasses, énumérations, namedtuple et typage

## Pourquoi ?
Beaucoup de classes ne servent qu'à **transporter des données**. Python fournit des outils qui écrivent `__init__`, `__repr__` et `__eq__` à votre place.

## Python (principal)

### `@dataclass`
```python
from dataclasses import dataclass, field, asdict, replace

@dataclass
class Produit:
    nom: str
    prix: float
    tags: list[str] = field(default_factory=list)   # défaut mutable : toujours default_factory
    stock: int = 0

p = Produit("Stylo", 1.5)
print(p)                          # Produit(nom='Stylo', prix=1.5, tags=[], stock=0)
print(p == Produit("Stylo", 1.5)) # True : __eq__ généré
print(asdict(p))
p2 = replace(p, prix=2.0)         # copie avec modification
```
Options importantes :
```python
@dataclass(frozen=True)            # immuable (et hashable)
class Point:
    x: float
    y: float

@dataclass(order=True)             # génère <, <=, >, >=
class Version:
    majeur: int
    mineur: int = 0

@dataclass(slots=True)             # Python 3.10+ : économise la mémoire
class Leger:
    a: int

@dataclass
class Rectangle:
    l: float
    h: float
    aire: float = field(init=False)           # non fourni à la création
    def __post_init__(self):                  # validation / calculs après __init__
        if self.l <= 0 or self.h <= 0:
            raise ValueError("dimensions positives requises")
        self.aire = self.l * self.h
```
Héritage possible : les champs de la fille s'ajoutent à ceux du parent (attention aux défauts : un champ sans défaut ne peut pas suivre un champ avec défaut, sauf `kw_only=True`).

### `NamedTuple` et `namedtuple`
```python
from typing import NamedTuple
class Couleur(NamedTuple):
    r: int
    g: int
    b: int = 0
c = Couleur(255, 128)
print(c.r, c[1], c._replace(b=9))     # tuple immuable avec noms
```

### Énumérations
```python
from enum import Enum, IntEnum, Flag, auto

class Statut(Enum):
    ATTENTE = "attente"
    ACTIF = "actif"
    FERME = "ferme"

s = Statut("actif")                    # recherche par valeur
print(s, s.name, s.value, Statut["FERME"])
for x in Statut: print(x)
print(s is Statut.ACTIF)               # comparer avec is ou ==

class Priorite(IntEnum):               # comparable comme des entiers
    BASSE = 1
    HAUTE = 2
print(Priorite.HAUTE > Priorite.BASSE)

class Droit(Flag):                     # combinaisons de bits
    LIRE = auto(); ECRIRE = auto(); EXEC = auto()
d = Droit.LIRE | Droit.ECRIRE
print(Droit.LIRE in d)
```
Les membres d'une `Enum` sont des **singletons** immuables ; plus sûrs que des chaînes ou des entiers « magiques ».

### Annotations de type (typing)
```python
from typing import Optional, Self, ClassVar, Generic, TypeVar, Iterable

class Noeud:
    nb: ClassVar[int] = 0                      # attribut de classe
    def __init__(self, valeur: int, suivant: Optional["Noeud"] = None) -> None:
        self.valeur = valeur
        self.suivant = suivant
    def avec(self, v: int) -> Self:            # Python 3.11+
        self.valeur = v
        return self

T = TypeVar("T")
class Boite(Generic[T]):                       # classe générique
    def __init__(self, contenu: T) -> None: self.contenu = contenu
    def get(self) -> T: return self.contenu
b = Boite[int](3)
```
Les annotations ne sont **pas vérifiées à l'exécution** ; elles servent aux éditeurs et à des outils comme `mypy`.

## JavaScript
```js
// « Data class » : objet figé + fonction de fabrique
const point = Object.freeze({ x: 1, y: 2 });
const copie = { ...point, y: 5 };               // équivalent de replace()

// Énumération
const Statut = Object.freeze({ ATTENTE: "attente", ACTIF: "actif", FERME: "ferme" });
// ou avec des symboles uniques
const Couleur = Object.freeze({ ROUGE: Symbol("rouge"), VERT: Symbol("vert") });

class Rectangle {
  constructor(l, h) { Object.assign(this, { l, h }); Object.freeze(this); }
  get aire() { return this.l * this.h; }
}
console.log(JSON.stringify(new Rectangle(2, 3)));   // {"l":2,"h":3}
```
Les `record` et `tuple` natifs ne sont pas disponibles de façon générale : à vérifier avant usage. TypeScript apporte les types statiques, `enum` et `readonly`.

## C
```c
typedef enum { ATTENTE, ACTIF, FERME } Statut;       // entiers nommés
typedef struct { double x, y; } Point;               // « dataclass » minimale
typedef union { int entier; float reel; } Valeur;    // même mémoire, interprétations différentes
const Point origine = {0, 0};                         // const : lecture seule
```
Les `enum` C sont des entiers : aucune vérification de type.

## À retenir
`@dataclass` pour les données, `Enum` pour les choix fermés, `NamedTuple` pour les petits enregistrements immuables, annotations pour documenter et vérifier avec des outils.

## Exercices
1. Convertis une classe « fiche étudiant » en `@dataclass` avec validation dans `__post_init__`.
2. Crée une `Enum` `Jour` et une fonction qui indique si c'est le week-end.
3. Crée un `Point` immuable utilisé comme clé de dictionnaire.
