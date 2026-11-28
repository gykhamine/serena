# 12 — JavaScript avancé : portée, closures, `this`, prototypes, modules

## Portée (scope) et hoisting
- **Portée de bloc** : `let` et `const` n'existent que dans leur `{ }`. `var` a une portée de **fonction** (à éviter).
```js
if (true) { let a = 1; var b = 2; }
// a → ReferenceError ; b → 2
```
- **Hoisting** : les déclarations de fonctions sont remontées ; `let`/`const` existent mais sont inaccessibles avant leur ligne (« temporal dead zone »).

## Closures (fermetures)
Une fonction **se souvient des variables** de l'endroit où elle a été créée.
```js
function creerCompteur() {
  let n = 0;                     // variable privée, inaccessible de l'extérieur
  return {
    incrementer: () => ++n,
    valeur: () => n,
  };
}
const c = creerCompteur();
c.incrementer(); c.incrementer();
console.log(c.valeur());         // 2
```
Usages : données privées, fonctions « usine », `debounce`, mémoïsation, écouteurs d'événements qui capturent un contexte.
```js
function memoiser(fn) {
  const cache = new Map();
  return (x) => cache.has(x) ? cache.get(x) : (cache.set(x, fn(x)), cache.get(x));
}
```

## `this`
La valeur de `this` dépend de **comment** la fonction est appelée :
| Appel | `this` |
|---|---|
| `obj.methode()` | `obj` |
| `fonction()` seule (mode strict / module) | `undefined` |
| `new Classe()` | la nouvelle instance |
| Gestionnaire d'événement (`function`) | l'élément |
| Fonction **fléchée** | `this` du contexte englobant (pas de `this` propre) |
```js
class Minuteur {
  constructor() { this.secondes = 0; }
  demarrer() {
    setInterval(() => { this.secondes++; }, 1000);    // flèche : this reste le Minuteur
  }
}

const f = obj.methode;
f();                          // this perdu !
const g = obj.methode.bind(obj);                // fixe this
obj.methode.call(autre, arg1, arg2);            // appelle avec un this donné
obj.methode.apply(autre, [arg1, arg2]);
```
Dans un `addEventListener`, une fonction fléchée n'a pas `this` = élément : utiliser `e.currentTarget`.

## Prototypes
Chaque objet possède un lien vers un **prototype** ; une propriété introuvable est cherchée le long de la **chaîne de prototypes**.
```js
const animal = { parler() { return "..."; } };
const chien = Object.create(animal);      // chien hérite de animal
chien.parler();                           // "..."
Object.getPrototypeOf(chien) === animal;  // true

function Personne(nom) { this.nom = nom; }          // fonction constructeur (ancienne syntaxe)
Personne.prototype.saluer = function () { return `Salut ${this.nom}`; };
```
`class` n'est qu'une **syntaxe plus claire** pour ce mécanisme.

## Modules ES (ESM)
`mathematiques.js`
```js
export const PI = 3.14159;
export function aire(r) { return PI * r ** 2; }
export default class Calculatrice { /* … */ }
```
`main.js`
```js
import Calculatrice, { PI, aire as aireCercle } from "./mathematiques.js";
import * as maths from "./mathematiques.js";

const module = await import("./lourd.js");     // import dynamique : chargé à la demande
```
```html
<script type="module" src="main.js"></script>
```
- Les modules sont en mode strict, ont leur **propre portée**, et sont `defer` par défaut.
- Il faut les servir via **HTTP** (serveur local), pas en ouvrant le fichier directement.
- Un seul `export default` par fichier ; exports nommés à volonté.

## Syntaxes modernes utiles
```js
const { a, ...reste } = objet;                      // reste d'un objet
const fusion = { ...defauts, ...options };          // fusion
texte?.length; fn?.(); tableau?.[0];                // accès optionnel
x ??= 10;  y ||= "défaut";  z &&= z + 1;            // affectations logiques
Object.groupBy(items, i => i.categorie);            // regroupement (moteurs récents)
const [premier] = [1, 2, 3];
label: for (…) { … }                                // rare
```
Vérifier la compatibilité d'une fonctionnalité récente sur **MDN** ou **caniuse.com**.

## Itérateurs et générateurs
```js
function* compter(max) {
  for (let i = 1; i <= max; i++) yield i;
}
for (const n of compter(3)) console.log(n);      // 1 2 3
[...compter(5)];                                 // [1,2,3,4,5]

class Pile {
  #elements = [];
  push(x) { this.#elements.push(x); }
  *[Symbol.iterator]() { yield* this.#elements; }
}
```

## Immutabilité et programmation fonctionnelle
- Éviter de modifier les données reçues : retourner de **nouveaux** objets/tableaux (`map`, `filter`, `{...o}`).
- **Fonctions pures** : même entrée → même sortie, sans effet de bord ; plus faciles à tester.
- **Composition** : `const pipe = (...fns) => x => fns.reduce((v, f) => f(v), x);`

## Gestion d'erreurs avancée
```js
class ErreurValidation extends Error {
  constructor(champ, message) {
    super(message);
    this.name = "ErreurValidation";
    this.champ = champ;
  }
}
try { throw new ErreurValidation("email", "Adresse invalide"); }
catch (e) {
  if (e instanceof ErreurValidation) console.log(e.champ, e.message);
  else throw e;                                       // ne pas avaler les erreurs inconnues
}

window.addEventListener("unhandledrejection", e => console.error("Promesse rejetée :", e.reason));
```

## Web Components (aperçu)
```js
class CarteProduit extends HTMLElement {
  connectedCallback() {
    const nom = this.getAttribute("nom") ?? "";
    this.attachShadow({ mode: "open" }).innerHTML = `<style>p{font-weight:bold}</style><p></p>`;
    this.shadowRoot.querySelector("p").textContent = nom;
  }
}
customElements.define("carte-produit", CarteProduit);   // <carte-produit nom="Stylo">
```

## Erreurs fréquentes
| Erreur | Correction |
|---|---|
| Boucle avec `var` + callbacks → même valeur | `let` dans la boucle |
| `this` perdu dans un callback | flèche, `bind` |
| `import` qui échoue en ouvrant le fichier directement | serveur local, `type="module"` |
| Variables globales partout | modules, closures |
| Avaler les erreurs avec un `catch` vide | journaliser ou relancer |
| Mutations accidentelles d'état partagé | copies, immutabilité |

## Exercices
1. Écris `once(fn)` (n'exécute `fn` qu'une fois) et `debounce(fn, ms)` avec des closures.
2. Découpe un petit projet en modules : `api.js`, `ui.js`, `main.js`.
3. Crée un générateur de suite de Fibonacci paresseuse et affiche les 10 premiers termes.
