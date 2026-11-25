# 00 — Vue d'ensemble des types de données

Référence : **Python**. Équivalents donnés en **JavaScript**, **C++** et **CSS**.

## Pourquoi des types ?
Un **type** dit quelles valeurs une variable peut contenir et quelles opérations sont permises (`2 + 3` a un sens, `"a" * "b"` non). Il fixe aussi la manière dont la valeur est stockée en mémoire.

## Tableau comparatif

| Type | Python | JavaScript | C++ | CSS |
|---|---|---|---|---|
| Entier | `int` | `Number` / `BigInt` | `int`, `long long`... | `<integer>` |
| Décimal | `float`, `Decimal` | `Number` | `float`, `double` | `<number>` |
| Complexe | `complex` | — | `std::complex` | — |
| Booléen | `bool` | `Boolean` | `bool` | — (pas de type) |
| Texte | `str` | `String` | `std::string`, `char` | `<string>`, `<ident>` |
| Absence | `None` | `null`, `undefined` | `nullptr`, `std::optional` | `none`, `initial` |
| Liste | `list` | `Array` | `std::vector`, `std::array` | liste de valeurs |
| Tuple | `tuple` | — (tableau figé) | `std::tuple`, `std::pair` | — |
| Dictionnaire | `dict` | `Object`, `Map` | `std::map`, `std::unordered_map` | — |
| Ensemble | `set` | `Set` | `std::set` | — |

## Deux grandes familles de typage
- **Dynamique** (Python, JavaScript) : le type est attaché à la **valeur**. Une même variable peut changer de type.
- **Statique** (C++) : le type est attaché à la **variable** et fixé à la compilation.
- **CSS** : les valeurs ont des types, mais on ne déclare pas de variables typées (sauf avec `@property`).

## Types simples et types composés
- **Simples (scalaires)** : entier, décimal, booléen, texte, absence.
- **Composés (collections)** : liste, tuple, dictionnaire, ensemble.

## Mutable ou immuable
Voir README 12 : c'est une propriété essentielle pour comprendre les copies et les erreurs classiques.

## Outils de base pour examiner un type
```python
x = 42
print(type(x))                # <class 'int'>
print(isinstance(x, int))     # True
```
```js
console.log(typeof 42);       // "number"
```
```cpp
#include <typeinfo>
cout << typeid(42).name();    // nom dépendant du compilateur
```

## Plan des README
01 entiers · 02 décimaux · 03 complexes · 04 booléens · 05 chaînes · 06 absence de valeur · 07 listes · 08 tuples · 09 dictionnaires · 10 ensembles · 11 conversion de types · 12 mutable / immuable
