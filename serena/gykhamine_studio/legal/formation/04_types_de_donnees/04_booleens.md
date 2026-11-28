# 04 — Les booléens

## Définition
Deux valeurs seulement : **vrai** et **faux**. Résultat d'une comparaison, base de toute condition.

## Python (référence) — `bool`
```python
actif = True
fini = False
print(5 > 3, 5 == 3)               # True False
print(True and False, True or False, not True)
print(True + True)                  # 2 : bool est un sous-type de int
print(isinstance(True, int))        # True
```
Valeurs considérées **fausses** (*falsy*) : `False`, `None`, `0`, `0.0`, `""`, `[]`, `()`, `{}`, `set()`. Tout le reste est *truthy*.
```python
if []:
    print("jamais")
print(bool("texte"), bool(""))      # True False
print([] or "défaut")               # "défaut" : `or` renvoie la première valeur vraie
```
Évaluation **paresseuse** : dans `a and b`, `b` n'est évalué que si `a` est vrai.

## JavaScript
```js
let actif = true, fini = false;
console.log(5 > 3, 5 === 3);
console.log(true && false, true || false, !true);
// Valeurs falsy : false, 0, -0, 0n, "", null, undefined, NaN
console.log(Boolean("0"), Boolean([]), Boolean({}));   // true true true (!)
let saisie = null;
const nom = saisie ?? "inconnu";    // ?? : remplace seulement null/undefined
```
Attention : en JS, `[]` et `{}` sont **vrais**, contrairement à Python. Préférer `===` à `==`.

## C++
```cpp
bool actif = true;
bool fini = false;
cout << boolalpha << (5 > 3) << endl;   // affiche true au lieu de 1
int n = 5;
if (n) { /* vrai si n != 0 */ }
cout << (true + true);                  // 2 : conversion en int
```
Sans `boolalpha`, l'affichage donne `1` ou `0`. `&&`, `||`, `!` sont paresseux.

## CSS
Pas de type booléen. On s'en approche avec :
- les **conditions** `@media (...)`, `@supports (...)`, `:has()`, `:is()` ;
- les mots-clés d'état : `visibility: hidden | visible`, `display: none` ;
- les pseudo-classes `:checked`, `:disabled`.
```css
@media (min-width: 600px) and (orientation: landscape) { .menu { display: flex; } }
```
Les opérateurs `and`, `or`, `not` existent dans les requêtes média.

## Pièges à retenir
- Les règles « vrai/faux » des valeurs **diffèrent** d'un langage à l'autre (tableau vide).
- Ne jamais écrire `== True` : tester directement `if x:`.

## Exercices
1. Prédis `bool("False")` en Python, puis vérifie.
2. Écris la même condition `x` est un nombre pair et positif dans les trois langages.
3. Que renvoie `0 or "a" or "b"` en Python ? En JS ?
