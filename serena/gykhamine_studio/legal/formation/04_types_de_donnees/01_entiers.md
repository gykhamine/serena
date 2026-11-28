# 01 — Les entiers

## Définition
Nombres sans partie décimale : `-3`, `0`, `42`.

## Python (référence) — `int`
```python
a = 42
b = -7
grand = 2 ** 200            # précision illimitée : aucun débordement
million = 1_000_000         # séparateur lisible
print(7 // 2, 7 % 2, -7 // 2)     # 3  1  -4  (division entière arrondie vers le bas)
print(divmod(17, 5))              # (3, 2)
print(0b1010, 0o17, 0xFF)         # binaire, octal, hexadécimal : 10 15 255
print(int.bit_length(255))        # 8
```
- Pas de taille maximale (limitée seulement par la mémoire).
- `int` est **immuable**.

## JavaScript
```js
const a = 42;                         // Number : en réalité un flottant 64 bits
console.log(Number.isInteger(a));     // true
console.log(Number.MAX_SAFE_INTEGER); // 9007199254740991 (2^53 - 1)
console.log(9007199254740993);        // 9007199254740992 : perte de précision
const grand = 2n ** 200n;             // BigInt (suffixe n) : précision illimitée
console.log(Math.trunc(7 / 2));       // 3 (pas de division entière native)
```
Pas de mélange direct `Number` + `BigInt` : `1n + 1` provoque une erreur.

## C++
```cpp
#include <cstdint>
int a = 42;                  // généralement 32 bits
long long grand = 1LL << 40; // au moins 64 bits
unsigned int u = 7;          // sans signe : jamais négatif
int32_t x = 10;              // taille exacte garantie
uint8_t octet = 255;
cout << (7 / 2) << " " << (7 % 2);   // 3 1 (division entière)
cout << INT_MAX;                      // <climits>
```
**Débordement** : dépasser la limite d'un entier signé est un comportement **indéfini** ; pour un non signé, la valeur « boucle » (255 + 1 = 0 pour `uint8_t`).

## CSS
```css
.liste { z-index: 10; }                       /* <integer> */
.grille { grid-column: 2 / 4; }
.texte  { font-weight: 700; column-count: 3; }
```
Les entiers servent pour `z-index`, `order`, `column-count`... Il n'y a pas d'opérations entières spécifiques ; `calc()` travaille sur des nombres.

## Pièges à retenir
- Python : `//` arrondit vers le **bas** (`-7 // 2 = -4`).
- C++ : la division de deux entiers est entière.
- JS : pas de vrai type entier sauf `BigInt`.

## Exercices
1. Calcule `2 ** 64` en Python, puis en JS avec `Number` et avec `BigInt`.
2. En C++, que vaut `uint8_t(250) + 10` après conversion en `uint8_t` ?
3. Écris l'entier 255 en binaire et en hexadécimal.
