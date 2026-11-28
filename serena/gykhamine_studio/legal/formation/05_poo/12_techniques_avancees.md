# 12 — Techniques avancées : descripteurs, métaclasses, prototypes, proxies

## Python (principal)

### Accès dynamique aux attributs
```python
class Journal:
    def __init__(self): object.__setattr__(self, "_log", [])
    def __getattr__(self, nom):                    # attribut INTROUVABLE
        raise AttributeError(f"pas de {nom}")
    def __getattribute__(self, nom):               # TOUT accès (à utiliser avec prudence)
        return super().__getattribute__(nom)
    def __setattr__(self, nom, val):               # toute affectation
        object.__getattribute__(self, "_log").append(nom)
        super().__setattr__(nom, val)
```
Piège : écrire `self.x = ...` dans `__setattr__` provoque une récursion infinie ; passer par `super().__setattr__`.

### Descripteurs
Un **descripteur** est un objet-attribut de classe qui définit `__get__`, `__set__` ou `__delete__`. C'est le mécanisme derrière `property`, les méthodes liées, `classmethod`.
```python
class Positif:
    def __set_name__(self, owner, nom): self.nom = "_" + nom
    def __get__(self, obj, owner=None):
        if obj is None: return self           # accès via la classe
        return getattr(obj, self.nom)
    def __set__(self, obj, valeur):
        if valeur <= 0: raise ValueError("doit être positif")
        setattr(obj, self.nom, valeur)

class Produit:
    prix = Positif()                           # réutilisable pour plusieurs champs
    quantite = Positif()
    def __init__(self, prix, quantite): self.prix = prix; self.quantite = quantite
```

### Décorateurs de classe
```python
def singleton(cls):
    instances = {}
    def obtenir(*a, **kw):
        if cls not in instances: instances[cls] = cls(*a, **kw)
        return instances[cls]
    return obtenir

@singleton
class Config: pass
assert Config() is Config()

def avec_repr(cls):
    cls.__repr__ = lambda self: f"{cls.__name__}({self.__dict__})"
    return cls
```

### `__init_subclass__` : réagir à la création d'une sous-classe
```python
class Plugin:
    registre = {}
    def __init_subclass__(cls, nom=None, **kw):
        super().__init_subclass__(**kw)
        Plugin.registre[nom or cls.__name__] = cls
class Csv(Plugin, nom="csv"): pass
class Json(Plugin): pass
print(Plugin.registre)         # {'csv': <class Csv>, 'Json': <class Json>}
```
Dans la plupart des cas, c'est **plus simple qu'une métaclasse**.

### Métaclasses
Une classe est une instance de `type`. Une **métaclasse** est la classe d'une classe.
```python
class Meta(type):
    def __new__(mcs, nom, bases, ns):
        ns["cree_par"] = "Meta"                       # modifie la classe à sa création
        for attr in ns:
            if attr.startswith("_x_"): raise TypeError("nom interdit")
        return super().__new__(mcs, nom, bases, ns)
class X(metaclass=Meta): pass
print(X.cree_par, type(X))                             # Meta <class 'Meta'>

# Création dynamique d'une classe
Dyn = type("Dyn", (object,), {"salut": lambda self: "salut"})
print(Dyn().salut())
```
Règle de Tim Peters : « Les métaclasses sont de la magie noire ; si vous vous demandez si vous en avez besoin, c'est non. »

### Autres outils
- `__call__` sur une métaclasse : contrôler l'instanciation (singleton).
- `__new__` : contrôler la création (types immuables, singleton, cache).
- `weakref`, `functools.cached_property`, `typing.overload`, `__class_getitem__`.
```python
from functools import cached_property
class Donnees:
    @cached_property
    def lourd(self):              # calculé une fois, mémorisé dans l'instance
        return sum(range(10**6))
```

## JavaScript

### Prototypes
```js
function Animal(nom) { this.nom = nom; }                 // ancienne syntaxe
Animal.prototype.parler = function () { return `${this.nom} parle`; };
const a = new Animal("Rex");

const base = { salut() { return "salut"; } };
const enfant = Object.create(base);                       // héritage direct objet → objet
console.log(enfant.salut(), Object.getPrototypeOf(enfant) === base);
```
`class` n'est qu'une écriture plus claire de ce mécanisme.

### Getters/setters, `Symbol`, `Proxy`, `Reflect`
```js
const surveille = new Proxy({}, {
  get(cible, prop, recepteur) { console.log("lecture", String(prop)); return Reflect.get(cible, prop, recepteur); },
  set(cible, prop, val) {
    if (prop === "age" && val < 0) throw new RangeError("âge invalide");
    return Reflect.set(cible, prop, val);
  },
});
surveille.age = 30;
```
`Proxy` joue le rôle de `__getattr__`/`__setattr__` de Python.

### `Symbol` : clés uniques et crochets du langage
```js
const id = Symbol("id");
const o = { [id]: 123 };            // clé non énumérable par Object.keys
```

## C
```c
// « Réflexion » minimale : table de champs décrivant une structure
typedef struct { const char *nom; size_t decalage; } Champ;
#include <stddef.h>
typedef struct { int x; int y; } Point;
static const Champ champs_point[] = { {"x", offsetof(Point, x)}, {"y", offsetof(Point, y)} };
```
Le C n'a pas de réflexion : on décrit à la main les métadonnées dont on a besoin.

## À retenir
Descripteurs, `__init_subclass__` et décorateurs de classe résolvent 99 % des besoins avancés ; la métaclasse est le dernier recours. En JS : prototypes et `Proxy`.

## Exercices
1. Écris un descripteur `Borne(min, max)` réutilisable.
2. Crée un registre de plugins avec `__init_subclass__`.
3. Écris un `Proxy` JS qui journalise toutes les lectures d'un objet.
