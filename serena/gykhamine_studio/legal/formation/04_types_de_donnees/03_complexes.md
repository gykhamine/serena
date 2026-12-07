# 03 — Les nombres complexes

## Définition
Nombre `a + bi` avec une partie **réelle** `a` et une partie **imaginaire** `b` (où `i² = -1`). Utile en traitement du signal, électricité, mathématiques.

## Python (référence) — `complex`
```python
z = 3 + 4j                  # j (et non i) pour l'imaginaire
print(z.real, z.imag)       # 3.0 4.0
print(abs(z))               # 5.0 (module)
print(z.conjugate())        # (3-4j)
print(z * (1 + 2j))         # (-5+10j)
print(type(z))             # <class 'complex'>
import cmath
print(cmath.sqrt(-1))       # 1j
print(cmath.phase(z))       # argument (angle)
```
Type natif de Python, avec parties réelle et imaginaire en `float`.

## JavaScript
Pas de type complexe natif. Représentation courante par un objet :
```js
const z = { re: 3, im: 4 };
const mul = (a, b) => ({ re: a.re * b.re - a.im * b.im, im: a.re * b.im + a.im * b.re });
console.log(mul(z, { re: 1, im: 2 }));   // { re: -5, im: 10 }
console.log(Math.hypot(z.re, z.im));     // 5
```
(Des bibliothèques comme `complex.js` ou `mathjs` existent.)

## C++
```cpp
#include <complex>
using namespace std;
complex<double> z(3, 4);
cout << z.real() << " " << z.imag() << "\n";   // 3 4
cout << abs(z) << "\n";                          // 5
cout << z * complex<double>(1, 2) << "\n";       // (-5,10)
using namespace std::complex_literals;
auto w = 2.0 + 1i;                               // littéral imaginaire
```

## CSS
Pas de nombres complexes.

## À retenir
Python est le seul des quatre à le proposer comme type de base. En C++ : `std::complex`. En JS : à construire ou à importer.

## Exercices
1. Calcule le module de `6 + 8j`.
2. Multiplie `(2 + 3j)` par son conjugué : que remarques-tu ?
3. Reproduis le calcul en C++.
