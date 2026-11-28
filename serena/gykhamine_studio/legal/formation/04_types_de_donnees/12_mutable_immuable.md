# 12 — Valeurs mutables et immuables

## Définition
- **Immuable** : la valeur ne peut pas être modifiée sur place ; toute « modification » crée une nouvelle valeur.
- **Mutable** : la valeur peut être modifiée sur place.

Comprendre cette différence évite les bugs de **copie** et de **partage** de données.

## Python (référence)
| Immuables | Mutables |
|---|---|
| `int`, `float`, `complex`, `bool`, `str`, `tuple`, `frozenset`, `None` | `list`, `dict`, `set` |

```python
a = [1, 2, 3]
b = a                    # b désigne la MÊME liste
b.append(4)
print(a)                 # [1, 2, 3, 4] : a est aussi modifiée !
c = a.copy()             # copie indépendante (superficielle)
c.append(5)
print(a, c)

s = "abc"
t = s.upper()            # nouvelle chaîne ; s reste "abc"
x = 5
print(id(x)); x += 1; print(id(x))     # un autre objet : int immuable

import copy
imbrique = [[1], [2]]
copie_prof = copy.deepcopy(imbrique)   # copie profonde (listes imbriquées)

def ajouter(l, v=[]):    # PIÈGE : la liste par défaut est partagée entre les appels
    l.append(v); return l
def ajouter_ok(l, v=None):
    if l is None: l = []
    l.append(v); return l
```
`is` compare l'**identité** (même objet), `==` compare les **valeurs**.

## JavaScript
Primitifs (`number`, `string`, `boolean`, `null`, `undefined`, `bigint`, `symbol`) : immuables. Objets, tableaux, fonctions : mutables, passés par **référence**.
```js
const a = [1, 2, 3];
const b = a;
b.push(4);
console.log(a);               // [1, 2, 3, 4]
const c = [...a];             // copie superficielle
const d = structuredClone(a); // copie profonde
const f = Object.freeze({ x: 1 });
f.x = 2;                      // ignoré (erreur en mode strict)
```
`const` interdit de **réaffecter** la variable, pas de **modifier** le contenu d'un objet.

## C++
Le comportement dépend de `const` et du mode de passage :
```cpp
vector<int> a = {1, 2, 3};
vector<int> b = a;            // COPIE complète (sémantique de valeur)
b.push_back(4);               // a est inchangée
vector<int>& r = a;           // référence : même objet
r.push_back(9);               // a modifiée
const vector<int> fige = {1, 2};
// fige.push_back(3);         // erreur de compilation
void lire(const string& s);   // passage en lecture seule, sans copie
```
Par défaut, C++ **copie**. On partage explicitement avec une référence ou un pointeur.

## CSS
Pas de mutation : les règles sont déclaratives. Les variables CSS peuvent être redéfinies selon le contexte (cascade), mais on ne « modifie » pas une valeur en place.

## À retenir
- Python / JS : les noms sont des **références** vers des objets ; les collections s'échangent sans copie.
- C++ : copie par défaut ; `const` et références pour contrôler.
- Chaque fois qu'on copie une collection imbriquée, se demander : copie **superficielle** ou **profonde** ?

## Exercices
1. Explique pourquoi la modification de `b` change `a` dans le premier exemple Python.
2. Corrige la fonction `ajouter` à valeur par défaut mutable.
3. Compare `==` et `is` sur deux listes égales.
