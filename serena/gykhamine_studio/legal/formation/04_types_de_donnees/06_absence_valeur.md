# 06 — L'absence de valeur

## Définition
Valeur spéciale qui signifie « rien », « pas de résultat », « non renseigné ». Ce n'est ni `0` ni la chaîne vide.

## Python (référence) — `None`
```python
resultat = None
print(resultat is None)        # True : utiliser `is`, pas ==
print(type(None))              # <class 'NoneType'>
def sans_retour():
    pass
print(sans_retour())           # None : valeur retournée par défaut
def chercher(liste, x):
    return liste.index(x) if x in liste else None
```
`None` est unique (singleton) et *falsy*. Ne pas confondre avec `0`, `""` ou `[]`.
```python
def f(a, b=None):             # valeur par défaut « non fournie »
    if b is None:
        b = []
```

## JavaScript — `null` et `undefined`
```js
let a;                         // undefined : jamais affecté
let b = null;                  // null : vide volontaire
console.log(typeof a, typeof b);        // "undefined" "object" (bug historique)
console.log(a == b, a === b);           // true false
const nom = utilisateur?.profil?.nom;   // chaînage optionnel : pas d'erreur si absent
const x = b ?? "défaut";                // valeur par défaut
```
`undefined` : variable non initialisée, propriété absente, fonction sans `return`. `null` : absence voulue par le programmeur.

## C++
```cpp
int* p = nullptr;              // pointeur nul (remplace NULL)
if (p == nullptr) { /* pas d'objet pointé */ }
#include <optional>
optional<int> chercher(const vector<int>& v, int x) {
    for (size_t i = 0; i < v.size(); i++)
        if (v[i] == x) return i;
    return nullopt;            // « pas de valeur »
}
auto r = chercher({1, 2, 3}, 5);
if (!r) cout << "absent";
else cout << *r;
```
**Déréférencer** un pointeur nul est une erreur grave (plantage). Une référence, elle, ne peut pas être nulle. `void` indique qu'une fonction ne retourne rien (ce n'est pas une valeur).

## CSS
Il n'y a pas de `null`, mais des mots-clés :
```css
.a { display: none; }         /* aucun affichage */
.b { border: none; }          /* aucune bordure */
.c { color: initial; }        /* valeur initiale de la propriété */
.d { color: inherit; }        /* hérite du parent */
.e { color: unset; }          /* inherit ou initial selon la propriété */
.f { color: revert; }         /* retour au style du navigateur */
```
Une valeur invalide est **ignorée**.

## À retenir
Python : une seule valeur (`None`). JS : deux (`null`, `undefined`). C++ : `nullptr` pour les pointeurs, `std::optional` pour les valeurs facultatives.

## Exercices
1. Écris une fonction qui renvoie `None` si un élément n'existe pas.
2. En JS, explique la différence entre `undefined` et `null` avec un exemple.
3. En C++, écris une fonction `racine(x)` qui renvoie `nullopt` si `x < 0`.
