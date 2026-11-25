# 11 — Conversion et vérification de types

## Définition
Convertir (*cast*, transtypage) = transformer une valeur d'un type en un autre. Elle peut être **explicite** (on la demande) ou **implicite** (le langage la fait seul).

## Python (référence)
```python
print(int("42"), float("3.5"), str(12), bool(0), list("abc"))
print(int(3.9), round(3.9))          # 3 (troncature) / 4
print(int("12", 2) if False else int("1010", 2))   # 10 : base 2
print(tuple([1, 2]), set([1, 1]), dict([("a", 1)]))
print(1 + 2.5)                       # 3.5 : int → float automatiquement
# print("1" + 1)                     # TypeError : pas de conversion implicite texte/nombre
try:
    int("abc")
except ValueError:
    print("conversion impossible")
print(type(5), isinstance(5, (int, float)))
```
Python est **fortement typé** : il refuse les mélanges ambigus.

## JavaScript
```js
console.log(Number("42"), Number("abc"), parseInt("42px"), parseFloat("3.5"));
console.log(String(12), (12).toString(), Boolean(0));
console.log(Number.isNaN(Number("abc")));    // true
// Conversions implicites (pièges)
console.log("1" + 1);    // "11"  (concaténation)
console.log("5" - 2);    // 3
console.log([] + {});    // "[object Object]"
console.log(1 == "1", 1 === "1");   // true false
console.log(typeof 5, Array.isArray([]));
```
JS est **faiblement typé** : beaucoup de conversions implicites ; utiliser `===` et convertir explicitement.

## C++
```cpp
int a = static_cast<int>(3.9);        // 3 : troncature
double d = 5 / 2;                     // 2.0 : division entière AVANT conversion
double e = 5 / 2.0;                   // 2.5
string s = to_string(42);             // <string>
int n = stoi("42");                   // lève invalid_argument si impossible
double x = stod("3.5");
auto c = 'A' + 1;                     // int : 66
char l = static_cast<char>(c);        // 'B'
```
Éviter le cast de style C `(int)x` : préférer `static_cast`. Une conversion qui perd de l'information (`double` → `int`, `int` grand → `char`) peut être silencieuse : activer les avertissements du compilateur (`-Wall -Wconversion`).

## CSS
Le navigateur interprète les valeurs selon la propriété. Conversions utiles dans `calc()` :
```css
.a { width: calc(100% - 2rem); }        /* mélange % et rem */
.b { width: calc(10px * 2.5); }         /* nombre × longueur → longueur */
@property --angle { syntax: "<angle>"; inherits: false; initial-value: 0deg; }
```
`@property` permet de **typer** une variable CSS (`<length>`, `<color>`, `<number>`...) et ainsi de l'animer correctement. Une valeur du mauvais type est ignorée.

## Résumé des comportements
| Opération | Python | JavaScript | C++ |
|---|---|---|---|
| `"1" + 1` | Erreur | `"11"` | Ne se compile pas comme attendu |
| Texte invalide → nombre | Exception | `NaN` | Exception (`stoi`) |
| Typage | Fort, dynamique | Faible, dynamique | Fort, statique |

## Exercices
1. Convertis la saisie `"3.14"` en nombre et calcule l'aire d'un cercle.
2. Prédis le résultat de `"3" * "4"` en JS et en Python.
3. Explique pourquoi `double d = 5 / 2;` donne `2.0` en C++.
