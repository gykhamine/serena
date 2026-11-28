# 08 — Les tuples

## Définition
Suite **ordonnée** et **non modifiable** (immuable) de valeurs. Sert à grouper quelques valeurs liées (un point, une date, un résultat multiple).

## Python (référence) — `tuple`
```python
point = (3, 4)
un_seul = (5,)                  # la virgule fait le tuple
vide = ()
print(point[0], len(point))
x, y = point                    # dépaquetage
a, b = 1, 2                     # affectation multiple (tuple implicite)
a, b = b, a                     # échange
# point[0] = 9                  # TypeError : immuable
def min_max(l):
    return min(l), max(l)       # retourne un tuple
lo, hi = min_max([3, 1, 4])
cle = {(0, 0): "origine"}       # un tuple (hashable) peut être clé de dictionnaire
```
Variante : `namedtuple` donne des noms aux champs.
```python
from collections import namedtuple
Point = namedtuple("Point", ["x", "y"])
p = Point(3, 4); print(p.x, p.y)
```

## JavaScript
Pas de tuple natif. On utilise un tableau, éventuellement **figé** :
```js
const point = Object.freeze([3, 4]);
point[0] = 9;                    // ignoré (ou erreur en mode strict)
const [x, y] = point;            // déstructuration
function minMax(l) { return [Math.min(...l), Math.max(...l)]; }
const [lo, hi] = minMax([3, 1, 4]);
```
`Object.freeze` est superficiel (ne fige pas les objets imbriqués).

## C++
```cpp
#include <tuple>
#include <utility>
pair<int, int> p = {3, 4};                   // paire
cout << p.first << " " << p.second << endl;
tuple<string, int, double> t = {"Awa", 30, 1.7};
cout << get<0>(t) << endl;                   // accès par position
auto [nom, age, taille] = t;                 // liaison structurée (C++17)
tuple<int, int> minmax() { return {1, 9}; }
```
Un `tuple` C++ peut mélanger les types, avec taille et types fixés à la compilation.

## CSS
Pas de tuple. Les fonctions `rgb(10 20 30)`, `translate(10px, 20px)` ou `margin: 1px 2px` regroupent des valeurs ordonnées, par analogie.

## Pourquoi un tuple plutôt qu'une liste ?
- Il exprime « ces valeurs forment un tout figé ».
- Il est hashable (utilisable comme clé) en Python.
- Il protège contre les modifications accidentelles.

## Exercices
1. Écris une fonction qui retourne le quotient et le reste d'une division.
2. Échange deux variables sans variable temporaire.
3. Utilise un tuple comme clé pour stocker des cases d'une grille.
