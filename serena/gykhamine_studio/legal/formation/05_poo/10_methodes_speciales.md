# 10 — Les méthodes spéciales (« dunder »)

## L'idée
Les méthodes dont le nom est entouré de doubles underscores (`__nom__`) permettent à un objet de s'intégrer au langage : opérateurs, `len()`, `for`, `with`, `print()`... On ne les appelle presque jamais directement : Python le fait pour nous.

## Python (principal)

### Représentation et conversion
```python
class Point:
    def __init__(self, x, y): self.x, self.y = x, y
    def __repr__(self): return f"Point({self.x}, {self.y})"   # non ambigu, pour développeurs
    def __str__(self):  return f"({self.x}, {self.y})"          # lisible, pour print()
    def __format__(self, spec): return f"{self.x:{spec}};{self.y:{spec}}"
    def __bool__(self): return bool(self.x or self.y)          # vrai sauf l'origine
```
Si `__str__` manque, `print` utilise `__repr__`. Toujours écrire `__repr__`.

### Égalité, hachage, comparaison
```python
from functools import total_ordering

@total_ordering                          # complète <=, >, >= à partir de __eq__ et __lt__
class Version:
    def __init__(self, *parts): self.parts = parts
    def __eq__(self, autre):
        if not isinstance(autre, Version): return NotImplemented
        return self.parts == autre.parts
    def __lt__(self, autre):
        if not isinstance(autre, Version): return NotImplemented
        return self.parts < autre.parts
    def __hash__(self): return hash(self.parts)   # nécessaire si __eq__ est défini et qu'on veut set/dict
print(Version(1, 2) < Version(1, 10), sorted([Version(2), Version(1)]))
```
Règle : si deux objets sont égaux, leurs hachages doivent l'être. Définir `__eq__` sans `__hash__` rend la classe **non hashable**.

### Opérateurs arithmétiques
```python
class Vecteur:
    def __init__(self, x, y): self.x, self.y = x, y
    def __add__(self, o): return Vecteur(self.x + o.x, self.y + o.y)       # v + w
    def __sub__(self, o): return Vecteur(self.x - o.x, self.y - o.y)
    def __mul__(self, k): return Vecteur(self.x * k, self.y * k)           # v * 2
    def __rmul__(self, k): return self * k                                  # 2 * v
    def __neg__(self): return Vecteur(-self.x, -self.y)                     # -v
    def __abs__(self): return (self.x ** 2 + self.y ** 2) ** 0.5            # abs(v)
    def __iadd__(self, o): self.x += o.x; self.y += o.y; return self        # v += w (en place)
    def __repr__(self): return f"Vecteur({self.x}, {self.y})"
print(Vecteur(1, 2) + Vecteur(3, 4), 2 * Vecteur(1, 1))
```
Autres : `__truediv__`, `__floordiv__`, `__mod__`, `__pow__`, `__matmul__` (`@`), `__and__`, `__or__`, `__xor__`, `__lshift__`, `__rshift__`, `__invert__`.
Retourner `NotImplemented` (et non lever une erreur) quand le type n'est pas géré.

### Conteneurs
```python
class Playlist:
    def __init__(self): self._titres = []
    def __len__(self): return len(self._titres)                 # len(p)
    def __getitem__(self, i): return self._titres[i]            # p[0], p[1:3], et itération
    def __setitem__(self, i, v): self._titres[i] = v            # p[0] = "x"
    def __delitem__(self, i): del self._titres[i]
    def __contains__(self, t): return t in self._titres         # "x" in p
    def __iter__(self): return iter(self._titres)               # for t in p
    def __reversed__(self): return reversed(self._titres)
```

### Itérateurs et générateurs
```python
class Compte:
    def __init__(self, n): self.n = n
    def __iter__(self):
        self.i = 0
        return self
    def __next__(self):
        if self.i >= self.n: raise StopIteration
        self.i += 1
        return self.i
print(list(Compte(3)))                 # [1, 2, 3]

class Compte2:                         # version simple avec générateur
    def __init__(self, n): self.n = n
    def __iter__(self):
        for i in range(1, self.n + 1): yield i
```

### Objets appelables et gestionnaires de contexte
```python
class Multiplicateur:
    def __init__(self, k): self.k = k
    def __call__(self, x): return x * self.k          # objet utilisable comme une fonction
double = Multiplicateur(2); print(double(5))

class Chrono:
    def __enter__(self):
        import time; self.t = time.perf_counter(); return self
    def __exit__(self, type_exc, exc, tb):
        import time; print(f"durée : {time.perf_counter() - self.t:.3f}s")
        return False                                   # True : avale l'exception
with Chrono(): sum(range(10**6))
```

### Accès dynamique aux attributs
`__getattr__` (attribut introuvable), `__getattribute__` (tout accès), `__setattr__`, `__delattr__`, `__dir__` : voir README 12.

### Autres
`__len__`, `__hash__`, `__index__`, `__int__`, `__float__`, `__round__`, `__enter__`/`__exit__`, `__aenter__`/`__aexit__`, `__await__` (asynchrone), `__class_getitem__` (`MaClasse[int]`), `__init_subclass__`, `__set_name__`.

## JavaScript
Équivalents par **méthodes et symboles** :
```js
class Vecteur {
  constructor(x, y) { this.x = x; this.y = y; }
  add(o) { return new Vecteur(this.x + o.x, this.y + o.y); }   // pas de surcharge d'opérateurs
  toString() { return `(${this.x}, ${this.y})`; }               // `${v}`
  valueOf() { return Math.hypot(this.x, this.y); }              // v > w
  [Symbol.toPrimitive](hint) { return hint === "string" ? this.toString() : this.valueOf(); }
  toJSON() { return { x: this.x, y: this.y }; }                 // JSON.stringify
}
class Playlist {
  #titres = ["a", "b"];
  *[Symbol.iterator]() { yield* this.#titres; }                 // for...of, spread
  get length() { return this.#titres.length; }
}
console.log([...new Playlist()]);
```
Pas de surcharge d'opérateurs en JavaScript : on écrit des méthodes (`add`, `equals`, `compareTo`).

## C
Aucune syntaxe spéciale : on écrit des fonctions nommées (`vecteur_add`, `vecteur_egal`, `playlist_taille`) et, pour l'itération, une paire `debut/suivant` ou un itérateur à base de structure.

## À retenir
Les méthodes spéciales font de vos classes des citoyens de première classe du langage. Priorité : `__repr__`, `__eq__` + `__hash__`, `__len__`, `__iter__`, `__enter__`/`__exit__`.

## Exercices
1. Écris `Fraction` avec `+`, `*`, `==`, `<`, `__repr__`.
2. Fais une classe `Matrice` avec `__getitem__` pour `m[i][j]`.
3. Fabrique un gestionnaire de contexte qui mesure un temps d'exécution.
