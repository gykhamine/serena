# 08 — JavaScript : les bases

JavaScript (JS) est le langage de programmation du navigateur (et, avec Node.js, du serveur). Il rend les pages **interactives**.

## Brancher le JS
```html
<script src="script.js" defer></script>      <!-- recommandé : fichier externe + defer -->
<script type="module" src="main.js"></script> <!-- modules (README 12) -->
<script> console.log("bonjour"); </script>    <!-- en ligne -->
```
Console : `console.log()`, `console.table()`, `console.error()`, ouverte avec **F12**.

## Variables
```js
const PI = 3.14159;      // ne peut pas être réaffectée (à préférer)
let compteur = 0;        // peut changer
compteur += 1;
// var : ancienne syntaxe, portée de fonction, à éviter
```
- Noms en `camelCase` ; constantes « magiques » en `MAJUSCULES`.
- `const` n'empêche pas de modifier le **contenu** d'un objet ou tableau, seulement de réaffecter la variable.

## Types de données
| Type | Exemple |
|---|---|
| `number` | `42`, `3.14`, `NaN`, `Infinity` |
| `bigint` | `12345678901234567890n` |
| `string` | `"texte"`, `'texte'`, `` `modèle ${x}` `` |
| `boolean` | `true`, `false` |
| `null` | absence volontaire de valeur |
| `undefined` | valeur non définie |
| `symbol` | identifiant unique |
| `object` | `{}`, `[]`, fonctions, dates… |

```js
typeof 42;          // "number"
typeof "a";         // "string"
typeof null;        // "object"  (bug historique)
typeof [];          // "object"  → utiliser Array.isArray([])
```

### Chaînes
```js
const nom = "Aline";
console.log(`Bonjour ${nom}, 2 + 3 = ${2 + 3}`);   // gabarit (template literal)
"abc".length;             // 3
"Bonjour".toUpperCase();
"  a ".trim();
"a,b,c".split(",");       // ["a","b","c"]
"Bonjour".includes("jou");
"Bonjour".slice(0, 3);    // "Bon"
"abc".replaceAll("b", "X");
"5".padStart(3, "0");     // "005"
```

### Nombres
```js
0.1 + 0.2;                       // 0.30000000000000004 (flottants)
Number("42"); parseInt("42px");  // 42 42
(3.14159).toFixed(2);            // "3.14"
Math.round(2.5); Math.floor(2.9); Math.max(1, 5, 3); Math.random();
Number.isNaN(x);                 // tester NaN
```

## Opérateurs
```js
+  -  *  /  %  **          // arithmétique (** puissance)
=  +=  -=  *=  ++  --      // affectation
==  !=                     // égalité avec conversion (à éviter)
===  !==                   // égalité stricte (à utiliser)
<  >  <=  >=
&&  ||  !                  // ET, OU, NON
??                         // valeur par défaut si null/undefined
?.                         // accès optionnel
```
```js
"5" == 5;    // true  (conversion)
"5" === 5;   // false
const age = utilisateur?.profil?.age ?? 18;   // pas d'erreur si profil absent
```

### Valeurs « falsy »
`false`, `0`, `""`, `null`, `undefined`, `NaN` sont considérées comme faux dans une condition ; tout le reste est « truthy » (y compris `"0"`, `[]` et `{}`).
```js
const nomAffiche = saisie || "Anonyme";   // || : remplace toute valeur falsy
const nombre = valeur ?? 0;               // ?? : remplace seulement null/undefined
```

## Conditions
```js
if (note >= 16) {
  console.log("Très bien");
} else if (note >= 10) {
  console.log("Admis");
} else {
  console.log("Refusé");
}

const mention = note >= 10 ? "admis" : "refusé";     // opérateur ternaire

switch (jour) {
  case "samedi":
  case "dimanche":
    console.log("week-end");
    break;
  default:
    console.log("semaine");
}
```

## Boucles
```js
for (let i = 0; i < 5; i++) { console.log(i); }

let n = 3;
while (n > 0) { console.log(n--); }

do { /* au moins une fois */ } while (false);

const fruits = ["mangue", "ananas", "papaye"];
for (const f of fruits) console.log(f);          // valeurs d'un itérable
for (const i in fruits) console.log(i);          // indices/clés (surtout pour les objets)
for (const [i, f] of fruits.entries()) console.log(i, f);

for (const i of [1, 2, 3, 4]) {
  if (i === 2) continue;   // passe au suivant
  if (i === 4) break;      // sort de la boucle
}
```

## Saisie et affichage rapides
```js
alert("Message");                  // boîte d'alerte
const reponse = prompt("Nom ?");   // saisie texte
const ok = confirm("Sûr ?");       // true / false
```
Réservés aux tests ; en vrai, on utilise des éléments HTML (README 10).

## Exemple complet : FizzBuzz
```js
for (let i = 1; i <= 15; i++) {
  if (i % 15 === 0) console.log("FizzBuzz");
  else if (i % 3 === 0) console.log("Fizz");
  else if (i % 5 === 0) console.log("Buzz");
  else console.log(i);
}
```

## Erreurs fréquentes
| Erreur | Correction |
|---|---|
| `==` au lieu de `===` | égalité stricte |
| `typeof null` | tester `x === null` |
| `0.1 + 0.2 !== 0.3` | arrondir (`toFixed`) ou travailler en entiers |
| Variable non déclarée | toujours `const`/`let` ; `"use strict"` |
| `"5" + 3` donne `"53"` | convertir : `Number("5") + 3` |
| `||` qui écrase `0` ou `""` | utiliser `??` |

## Exercices
1. Programme qui affiche la table de multiplication d'un nombre.
2. Détermine si une année est bissextile (divisible par 4 et non par 100, sauf par 400).
3. Compte les voyelles d'une chaîne.
