# 07 — Les listes (tableaux)

## Définition
Suite **ordonnée** et **modifiable** de valeurs, accessibles par indice (à partir de 0).

## Python (référence) — `list`
```python
l = [10, 20, 30]
l.append(40)                     # ajoute à la fin
l.insert(1, 15)                  # insère à l'indice 1
l.remove(20)                     # supprime la première valeur 20
dernier = l.pop()                # retire et renvoie le dernier
print(l[0], l[-1], l[1:3], len(l))
l.sort(); l.reverse()
mixte = [1, "a", True, [2, 3]]   # types variés, listes imbriquées
carres = [n * n for n in range(5)]        # compréhension : [0, 1, 4, 9, 16]
pairs = [n for n in range(10) if n % 2 == 0]
copie = l.copy()                 # ou l[:] ou list(l)
```
Piège de la copie : `b = a` ne copie pas, les deux noms désignent la **même** liste (voir README 12).

## JavaScript — `Array`
```js
const l = [10, 20, 30];
l.push(40); l.unshift(5);        // fin / début
l.splice(1, 1);                  // supprime 1 élément à l'indice 1
console.log(l.length, l[0], l.at(-1), l.slice(1, 3));
const carres = [1, 2, 3].map(n => n * n);
const pairs = [1, 2, 3, 4].filter(n => n % 2 === 0);
const somme = [1, 2, 3].reduce((acc, n) => acc + n, 0);
const copie = [...l];            // copie superficielle
for (const x of l) console.log(x);
```
Un tableau est un objet : `typeof [] === "object"` ; tester avec `Array.isArray(l)`.

## C++
```cpp
#include <vector>
#include <array>
vector<int> l = {10, 20, 30};    // taille dynamique
l.push_back(40);
l.insert(l.begin() + 1, 15);
l.erase(l.begin());
cout << l[0] << " " << l.size() << " " << l.back() << endl;
array<int, 3> fixe = {1, 2, 3};  // taille fixe, connue à la compilation
int ancien[3] = {1, 2, 3};       // tableau de style C
for (int x : l) cout << x << " ";
sort(l.begin(), l.end());        // <algorithm>
```
`vector<T>` contient **un seul type** `T`. `l.at(i)` vérifie les limites, `l[i]` non.

## CSS
Pas de type liste, mais des **listes de valeurs** séparées par des espaces ou des virgules :
```css
.a { margin: 10px 20px 10px 20px; }                  /* liste séparée par espaces */
.b { font-family: "Open Sans", Arial, sans-serif; }  /* liste séparée par virgules */
.c { transition: opacity 0.3s, transform 0.5s; }
.d { grid-template-columns: 1fr 2fr 1fr; }
```
Variantes : `repeat(3, 1fr)`, `nth-child(2)` pour viser l'élément n°2 d'une série.

## Pièges à retenir
- Indice hors limites : exception en Python (`IndexError`), `undefined` en JS, comportement indéfini avec `[]` en C++.
- Ne pas modifier une liste pendant qu'on la parcourt.

## Exercices
1. Supprime les doublons d'une liste en conservant l'ordre.
2. Inverse une liste sans utiliser `reverse`.
3. Écris l'équivalent de `[n*n for n in range(5)]` en JS et C++.
