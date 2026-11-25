# 02 — Les nombres décimaux (flottants)

## Définition
Nombres avec partie fractionnaire : `3.14`, `-0.5`, `2.0`. Stockés selon la norme **IEEE 754** (virgule flottante, en binaire), donc **approximatifs**.

## Python (référence) — `float`
```python
x = 3.14
y = 2.5e3                    # 2500.0 (notation scientifique)
print(0.1 + 0.2)             # 0.30000000000000004
print(0.1 + 0.2 == 0.3)      # False !
import math
print(math.isclose(0.1 + 0.2, 0.3))   # True
print(round(2.675, 2))       # 2.67 (surprise liée à la représentation)
print(float("inf"), float("nan"))     # infini, « pas un nombre »
```
Pour un calcul **exact** (argent) :
```python
from decimal import Decimal
print(Decimal("0.1") + Decimal("0.2"))   # 0.3
from fractions import Fraction
print(Fraction(1, 3) + Fraction(1, 3))   # 2/3
```
Le `float` Python est un `double` 64 bits.

## JavaScript
```js
console.log(0.1 + 0.2);              // 0.30000000000000004
console.log(Math.abs(0.1 + 0.2 - 0.3) < Number.EPSILON);   // true
console.log((0.1 + 0.2).toFixed(2)); // "0.30" (texte !)
console.log(1 / 0, -1 / 0, 0 / 0);   // Infinity -Infinity NaN
console.log(Number.isNaN(NaN));      // true (NaN !== NaN)
```
Un seul type `Number` pour entiers et décimaux (double 64 bits).

## C++
```cpp
float f = 3.14f;         // ~7 chiffres significatifs, 32 bits
double d = 3.14;         // ~15 chiffres, 64 bits (usage courant)
long double ld = 3.14L;  // précision étendue
cout << setprecision(17) << 0.1;   // <iomanip> : 0.10000000000000001
#include <cmath>
bool egal = fabs(0.1 + 0.2 - 0.3) < 1e-9;   // comparer avec une tolérance
```
`float` : économique ; `double` : par défaut ; `long double` : dépend de la plateforme.

## CSS
```css
.boite {
  opacity: 0.5;                 /* <number> */
  line-height: 1.6;
  flex-grow: 1.5;
  width: calc(100% / 3);        /* calcul décimal */
  transform: scale(1.25);
}
```
Valeurs avec unités (`1.5rem`, `50%`, `2.5s`) : voir « dimensions » ci-dessous.
```css
.a { width: 12.5px; height: 40%; margin: 1.5em; animation-duration: 0.3s; }
```
Types voisins : `<length>` (px, em, rem), `<percentage>`, `<angle>` (deg), `<time>` (s, ms).

## Pièges à retenir
- Ne jamais comparer deux flottants avec `==` : utiliser une tolérance.
- Pour l'argent : `Decimal` (Python), entiers en centimes, ou bibliothèque dédiée.

## Exercices
1. Explique pourquoi `0.1 + 0.2 != 0.3`.
2. Calcule un total TTC avec `Decimal`, puis avec `float`, et compare.
3. Écris un test d'égalité approchée en C++.
