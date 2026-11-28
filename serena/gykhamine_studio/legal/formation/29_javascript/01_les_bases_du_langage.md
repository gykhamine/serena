# 01 — Les bases du langage

Ce chapitre vaut pour le navigateur **et** pour GJS. Tous les exemples utilisent `console.log`, disponible partout.

## 1. Un programme, des instructions
```js
const nom = "Awa";          // une instruction se termine par ;
console.log("Bonjour " + nom);
// commentaire sur une ligne
/* commentaire
   sur plusieurs lignes */
```
JavaScript **insère** parfois le `;` lui-même (ASI) : c'est source d'erreurs rares. **Écrire toujours le `;`**.

## 2. Variables : `const`, `let`, et jamais `var`
| Mot | Réaffectable | Portée | Usage |
|---|---|---|---|
| `const` | **non** (la liaison) | bloc `{ }` | **par défaut** |
| `let` | oui | bloc `{ }` | quand la valeur change |
| `var` | oui | **fonction** (piégeux) | à éviter, code ancien |

```js
const pi = 3.14159;
let compteur = 0;
compteur = compteur + 1;     // OK
pi = 3;                      // TypeError : Assignment to constant variable
```
`const` n'empêche **pas** de modifier le **contenu** d'un objet ou d'un tableau (chapitre 03) : il interdit seulement de **remplacer** la variable.

Noms : lettres, chiffres, `_`, `$` ; ne commence pas par un chiffre ; sensible à la casse (`age` ≠ `Age`). Convention : **camelCase** (`nombreDeLignes`), **MAJUSCULES** pour les vraies constantes (`MAX_ESSAIS`), **PascalCase** pour les classes.

## 3. Les types primitifs
| Type | Exemple | Remarque |
|---|---|---|
| `number` | `42`, `3.14`, `-7`, `NaN`, `Infinity` | un seul type pour entiers et décimaux |
| `bigint` | `12345678901234567890n` | entiers arbitrairement grands |
| `string` | `"a"`, `'a'`, `` `a` `` | immuable |
| `boolean` | `true`, `false` | |
| `undefined` | `let x;` | « pas de valeur donnée » |
| `null` | `null` | « absence voulue » |
| `symbol` | `Symbol("id")` | identifiant unique (avancé) |

Tout le reste est un **objet** (tableaux, fonctions, dates, expressions régulières…).

```js
typeof 42;          // "number"
typeof "x";         // "string"
typeof undefined;   // "undefined"
typeof null;        // "object"   ← bogue historique, à connaître
typeof [];          // "object"   → utiliser Array.isArray([])
typeof function(){};// "function"
```

### Les nombres : le piège des décimaux
```js
0.1 + 0.2;                  // 0.30000000000000004  (norme IEEE 754, normal)
(0.1 + 0.2).toFixed(2);     // "0.30" (chaîne)
Math.round(2.5); Math.floor(2.9); Math.ceil(2.1); Math.max(1, 5, 3);
Number("42");               // 42
Number("abc");              // NaN  (Not a Number)
Number.isNaN(NaN);          // true   (NaN !== NaN, donc jamais « x === NaN »)
parseInt("12px", 10);       // 12
```
Pour l'argent : travailler en **entiers** (centimes) ou avec `Intl.NumberFormat` pour l'affichage.

### Les chaînes
```js
const prenom = "Ngo";
`Salut ${prenom}, 2 + 2 = ${2 + 2}`;     // gabarit : interpolation, multi-lignes
prenom.length;                            // 3
"Brazzaville".toUpperCase();
"a,b,c".split(",");                       // ["a","b","c"]
"  texte ".trim();
"bonjour".includes("jour");               // true
"bonjour".slice(0, 3);                    // "bon"
"ab".repeat(3);                           // "ababab"
"x".padStart(3, "0");                     // "00x"
```

## 4. Opérateurs
| Famille | Opérateurs |
|---|---|
| Arithmétique | `+ - * / % **` (`%` reste, `**` puissance) |
| Affectation | `= += -= *= /= ++ --` |
| Comparaison | `< > <= >=` ; **égalité stricte `===` / `!==`** |
| Logique | `&&` (et), `\|\|` (ou), `!` (non) |
| Valeur par défaut | `??` (si `null` ou `undefined`) |
| Accès sûr | `?.` (arrête si `null` ou `undefined`) |

### `===` et non `==`
```js
1 == "1";      // true   (conversion silencieuse : à fuir)
1 === "1";     // false  (types différents)
null == undefined;   // true
null === undefined;  // false
```
**Règle** : toujours `===` et `!==`.

### Valeurs « fausses » (falsy)
Sont considérées comme **fausses** dans une condition : `false`, `0`, `""`, `null`, `undefined`, `NaN`, `0n`. **Tout le reste est vrai**, y compris `"0"`, `[]` et `{}`.

```js
const nom = "";
const affiche = nom || "anonyme";     // "anonyme" (|| remplace toute valeur fausse)
const n = 0;
n || 10;       // 10  ← piège : 0 est « faux »
n ?? 10;       // 0   ← ?? ne remplace que null et undefined
const user = null;
user?.nom;     // undefined (pas d'erreur)
user?.nom ?? "inconnu";   // "inconnu"
```

## 5. Conditions
```js
if (note >= 16) {
    console.log("très bien");
} else if (note >= 10) {
    console.log("admis");
} else {
    console.log("refusé");
}

const mention = note >= 10 ? "admis" : "refusé";   // ternaire

switch (jour) {
    case "sam":
    case "dim":
        console.log("week-end");
        break;                    // sans break : on tombe dans le cas suivant
    default:
        console.log("semaine");
}
```

## 6. Boucles
```js
for (let i = 0; i < 5; i++) { console.log(i); }          // 0 1 2 3 4

let n = 3;
while (n > 0) { console.log(n--); }                      // 3 2 1

do { /* au moins une fois */ } while (false);

for (const lettre of "abc") console.log(lettre);         // for…of : valeurs
for (const [i, x] of ["a", "b"].entries()) console.log(i, x);
for (const cle in { a: 1, b: 2 }) console.log(cle);      // for…in : CLÉS d'objet (jamais sur un tableau)

for (let i = 0; i < 10; i++) {
    if (i === 3) continue;        // saute ce tour
    if (i === 6) break;           // sort de la boucle
}
```

## 7. Mode strict
Les **modules** (`type="module"`, `gjs -m`, extensions GNOME) sont en **mode strict** automatiquement : variable non déclarée = erreur, `this` non défini dans une fonction simple, etc. Dans un vieux script, mettre `"use strict";` en première ligne.

## 8. Lire une erreur
```
Uncaught ReferenceError: compteur is not defined
    at script.js:7:1
```
| Erreur | Cause habituelle |
|---|---|
| `ReferenceError` | variable inconnue ou utilisée avant sa déclaration |
| `TypeError` | opération sur le mauvais type (`undefined.x`, appeler un non-fonction) |
| `SyntaxError` | parenthèse, accolade ou virgule manquante |
| `RangeError` | valeur hors limites (récursion infinie : « Maximum call stack size exceeded ») |

Le nom, le message, **le fichier:ligne:colonne** : lire dans cet ordre.

## À retenir
- `const` par défaut, `let` si nécessaire, pas de `var`.
- `===` toujours ; connaître les valeurs falsy ; `??` et `?.` évitent bien des `if`.
- `typeof null` vaut `"object"` ; `0.1 + 0.2` n'est pas `0.3`.
- Le même code fonctionne dans le navigateur et dans GJS.

## Exercices
1. Écris un programme qui affiche la table de multiplication de 7 avec une boucle.
2. Écris `estPair(n)` sans `if` (utilise `%`).
3. Explique la différence de résultat entre `0 || 5` et `0 ?? 5`.
4. Parcours la chaîne `"Brazzaville"` et compte les voyelles.
