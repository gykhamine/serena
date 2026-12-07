# 02 — Les variables, les types et les opérateurs

## L'idée
Une **variable** est une boîte nommée qui contient une valeur. On peut la lire et la modifier. Chaque valeur a un **type** : nombre entier, nombre décimal, texte (chaîne), booléen (vrai/faux)...

Un **opérateur** combine des valeurs : `+ - * / %` (modulo = reste de la division), comparaisons `== != < > <= >=`, logiques `et / ou / non`.

## Points clés
- Choisir des noms clairs : `age`, `prix_total` plutôt que `x`.
- Les langages sont **typés dynamiquement** (Python, JS : le type suit la valeur) ou **statiquement** (C, C++ : on déclare le type).
- Attention à la division entière en C/C++ : `7 / 2` donne `3`.
- Une **constante** est une variable qu'on ne doit pas modifier.

## JavaScript
```js
let age = 30;             // modifiable
const nom = "Awa";        // constante
let prix = 12.5, actif = true;
age = age + 1;
console.log(`${nom} a ${age} ans`);   // gabarit de texte
console.log(typeof prix);             // "number"
console.log(7 / 2, 7 % 2, 2 ** 3);    // 3.5  1  8
console.log(1 == "1", 1 === "1");     // true false (préférer ===)
// éviter var (ancien)
```
Opérateurs logiques : `&&` (et), `||` (ou), `!` (non).

## Python
```python
age = 30
nom = "Awa"
prix = 12.5
actif = True
age += 1
print(f"{nom} a {age} ans")
print(type(prix))            # <class 'float'>
print(7 / 2, 7 // 2, 7 % 2, 2 ** 3)   # 3.5  3  1  8
print(age > 18 and actif)    # and, or, not
PI = 3.14159                 # convention : majuscules = constante
```

## C
```c
#include <stdio.h>
int main(void) {
    int age = 30;
    double prix = 12.5;
    char lettre = 'A';          // un seul caractère
    const int MAX = 100;        // constante
    age = age + 1;
    printf("%d ans, prix %.2f, lettre %c\n", age, prix, lettre);
    printf("%d %d\n", 7 / 2, 7 % 2);     // 3 1
    printf("%d\n", age > 18 && age < 65);  // 1 = vrai, 0 = faux
    return 0;
}
```
Types courants : `int`, `float`, `double`, `char`. Les chaînes sont des tableaux de `char`.

## C++
```cpp
#include <iostream>
#include <string>
using namespace std;
int main() {
    int age = 30;
    double prix = 12.5;
    string nom = "Awa";
    bool actif = true;
    const int MAX = 100;
    auto total = prix * 2;          // le type est déduit
    cout << nom << " a " << age << " ans" << endl;
    return 0;
}
```

## HTML
Pas de variable. Les éléments portent des valeurs via leurs **attributs**, par exemple `<input type="number" value="30">`. Les variables s'obtiennent via JavaScript.

## CSS
Les **propriétés personnalisées** jouent le rôle de variables :
```css
:root { --couleur-principale: #0a58ca; --marge: 16px; }
.bouton {
  background: var(--couleur-principale);
  padding: var(--marge);
  width: calc(100% - 2 * var(--marge));   /* opérateurs */
}
```

## Bash (optionnel)
```bash
nom="Awa"            # pas d'espaces autour du =
age=30
age=$((age + 1))     # arithmétique entière
echo "$nom a $age ans"
readonly MAX=100     # constante
```

## À retenir
Nom + valeur + type. Les opérateurs transforment les valeurs. Chaque langage a ses règles de déclaration.

## Exercices
1. Stocke un prix HT et calcule le TTC avec 18 % de taxe.
2. Calcule le reste de la division de 17 par 5.
3. Observe la différence entre `7 / 2` en Python et en C.
