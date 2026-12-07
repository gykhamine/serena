# 10 — Les ensembles

## Définition
Collection de valeurs **uniques**, sans ordre significatif. Idéale pour supprimer les doublons, tester l'appartenance rapidement, et faire des opérations mathématiques (union, intersection, différence).

## Python (référence) — `set`
```python
s = {1, 2, 3, 3, 2}            # {1, 2, 3} : les doublons disparaissent
vide = set()                   # attention : {} crée un dictionnaire vide
s.add(4); s.discard(1)         # discard : sans erreur si absent
print(2 in s, len(s))          # test d'appartenance très rapide
a, b = {1, 2, 3}, {3, 4}
print(a | b)                   # union          {1, 2, 3, 4}
print(a & b)                   # intersection   {3}
print(a - b)                   # différence     {1, 2}
print(a ^ b)                   # symétrique     {1, 2, 4}
print(a <= {1, 2, 3, 9})       # sous-ensemble  True
sans_doublons = list(set([3, 1, 3, 2]))   # l'ordre n'est pas garanti
fige = frozenset([1, 2])       # ensemble immuable, utilisable comme clé
```
Les éléments doivent être **hashables** (pas de `list`).

## JavaScript — `Set`
```js
const s = new Set([1, 2, 3, 3, 2]);     // Set {1, 2, 3}
s.add(4); s.delete(1);
console.log(s.has(2), s.size);
const a = new Set([1, 2, 3]), b = new Set([3, 4]);
const union = new Set([...a, ...b]);
const inter = new Set([...a].filter(x => b.has(x)));
const sansDoublons = [...new Set([3, 1, 3, 2])];   // [3, 1, 2] : ordre d'insertion
```
Les méthodes `union`, `intersection`… existent dans les moteurs récents mais le support varie : vérifier avant usage.

## C++
```cpp
#include <set>
#include <unordered_set>
set<int> s = {1, 2, 3, 3, 2};        // trié, sans doublons
s.insert(4); s.erase(1);
cout << s.count(2) << " " << s.size() << endl;
set<int> a = {1, 2, 3}, b = {3, 4};
set<int> inter;
set_intersection(a.begin(), a.end(), b.begin(), b.end(),
                 inserter(inter, inter.begin()));   // <algorithm>
unordered_set<int> rapide = {5, 6};  // hachage : sans ordre, accès moyen en O(1)
```
`std::set` est un arbre équilibré, donc trié automatiquement.

## CSS
Pas de type ensemble. Analogie : une **liste de classes** sur un élément, qui se comporte comme un ensemble de noms (`class="a b b"` équivaut à `a b`).

## Quand utiliser un ensemble ?
- Supprimer les doublons.
- Savoir si une valeur a déjà été vue (`if x in vus`).
- Comparer deux groupes (communs, différents).

## Exercices
1. Donne les éléments communs à deux listes.
2. Détecte si une liste contient des doublons avec un ensemble.
3. Compte les lettres distinctes d'un mot.
