# 02 — Fonctions, portée et closures

Les fonctions sont des **valeurs** : on peut les stocker, les passer en argument, les renvoyer. C'est ce qui rend possibles les **rappels** (*callbacks*) du navigateur comme de GNOME Shell.

## 1. Trois façons d'écrire une fonction
```js
// 1. Déclaration (remontée en haut de son bloc : utilisable avant sa ligne)
function addition(a, b) {
    return a + b;
}

// 2. Expression (une valeur dans une variable)
const soustraction = function (a, b) {
    return a - b;
};

// 3. Fonction flèche (courte, très utilisée)
const produit = (a, b) => a * b;
const double = x => x * 2;                 // un seul paramètre : parenthèses facultatives
const salue = () => console.log("salut");  // aucun paramètre : () obligatoires
const fabrique = (nom) => ({ nom });       // renvoyer un objet : l'entourer de ( )
```
Sans `return`, une fonction renvoie `undefined`. Une flèche à corps `{ }` a besoin de `return` ; une flèche à expression seule renvoie sa valeur.

## 2. Paramètres
```js
function accueil(nom = "visiteur", salutation = "Bonjour") {   // valeurs par défaut
    return `${salutation} ${nom}`;
}
accueil();                  // "Bonjour visiteur"
accueil("Awa");             // "Bonjour Awa"
accueil(undefined, "Salut");// "Salut visiteur"

function somme(...nombres) {                // rest : regroupe le reste dans un tableau
    return nombres.reduce((t, n) => t + n, 0);
}
somme(1, 2, 3);             // 6

const valeurs = [4, 5, 6];
somme(...valeurs);          // spread : étale le tableau en arguments
Math.max(...valeurs);       // 6
```
**Paramètres nommés** : passer **un objet** et le décomposer.
```js
function creerUtilisateur({ nom, age = 18, actif = true } = {}) {
    return { nom, age, actif };
}
creerUtilisateur({ nom: "Awa", actif: false });
```
Plus lisible qu'une liste de 6 paramètres positionnels.

## 3. La portée (*scope*)
Une variable n'est visible que dans le **bloc** (`{ }`) où elle est déclarée (et ses blocs internes).
```js
const global = "visible partout dans ce module";

function f() {
    const locale = "visible seulement dans f";
    if (true) {
        let dansBloc = "visible seulement dans ce if";
    }
    console.log(locale);       // OK
    console.log(dansBloc);     // ReferenceError
}
```
Recherche d'un nom : on regarde **le bloc courant, puis le bloc parent, puis…** jusqu'au module (la **chaîne de portées**). Un nom local **masque** (*shadowing*) un nom plus externe.

### La « zone morte temporelle »
```js
console.log(x);   // ReferenceError (pas undefined) : let/const existent mais pas encore initialisés
let x = 5;
```
Déclarer **avant** d'utiliser.

## 4. Les closures (fermetures)
Une fonction **garde l'accès** aux variables du contexte où elle a été **créée**, même après la fin de ce contexte.
```js
function compteur() {
    let n = 0;                       // privée : inaccessible de l'extérieur
    return () => ++n;
}
const a = compteur();
const b = compteur();
a(); a(); a();      // 3
b();                // 1  (chaque appel de compteur() a SA variable n)
```
C'est le mécanisme derrière :
- les **gestionnaires d'événements** (`bouton.addEventListener("click", () => n++)`) ;
- les rappels `connect()` de GNOME (`bouton.connect("clicked", () => this._n++)`) ;
- les données **privées** sans classe.

### Le piège classique de la boucle
```js
const fonctions = [];
for (var i = 0; i < 3; i++) fonctions.push(() => i);
fonctions.map(f => f());     // [3, 3, 3]  ← var : UNE seule variable partagée

const bonnes = [];
for (let j = 0; j < 3; j++) bonnes.push(() => j);
bonnes.map(f => f());        // [0, 1, 2]  ← let : une variable PAR tour
```

## 5. Fonctions d'ordre supérieur
Une fonction qui **prend** ou **renvoie** une fonction.
```js
const nombres = [1, 2, 3, 4, 5];
nombres.map(n => n * n);              // [1, 4, 9, 16, 25]
nombres.filter(n => n % 2 === 0);     // [2, 4]
nombres.reduce((t, n) => t + n, 0);   // 15
nombres.forEach(n => console.log(n)); // pas de valeur renvoyée
nombres.find(n => n > 3);             // 4
nombres.some(n => n > 4);             // true
nombres.every(n => n > 0);            // true

function multiplicateur(facteur) {    // renvoie une fonction (closure)
    return x => x * facteur;
}
const triple = multiplicateur(3);
triple(7);     // 21
```
**Composition** :
```js
const pipe = (...fs) => x => fs.reduce((v, f) => f(v), x);
const traiter = pipe(s => s.trim(), s => s.toLowerCase(), s => s.replaceAll(" ", "-"));
traiter("  Mon Titre ");     // "mon-titre"
```

## 6. `this` : introduction
`this` désigne « l'objet sur lequel la fonction est appelée ». Détails au chapitre 04. À retenir ici :
| Forme | `this` |
|---|---|
| `objet.methode()` | `objet` |
| `fonction()` seule (module, strict) | `undefined` |
| **Fonction flèche** | celui du contexte **où elle est écrite** (pas de `this` propre) |
| `f.call(x)`, `f.apply(x)`, `f.bind(x)` | `x`, imposé |

Conséquence pratique : **dans un rappel qui doit accéder à `this`, écrire une flèche**.
```js
class Minuteur {
    constructor() { this.secondes = 0; }
    demarrer() {
        setInterval(() => { this.secondes++; }, 1000);   // flèche : this = le Minuteur
    }
}
```

## 7. Récursivité
```js
const factorielle = n => (n <= 1 ? 1 : n * factorielle(n - 1));
factorielle(5);    // 120
```
Toujours un **cas d'arrêt** ; sinon `RangeError: Maximum call stack size exceeded`. Pour de très grandes profondeurs, préférer une boucle.

## 8. Mémoïsation (exemple de closure utile)
```js
function memoiser(f) {
    const cache = new Map();
    return (x) => {
        if (!cache.has(x)) cache.set(x, f(x));
        return cache.get(x);
    };
}
const lent = n => { /* calcul coûteux */ return n * n; };
const rapide = memoiser(lent);
```

## 9. Bonnes pratiques
- Une fonction = **une** tâche ; un nom qui est un **verbe** (`calculerTotal`).
- Éviter de modifier ses arguments ; **renvoyer** un nouveau résultat.
- Pas plus de 3 paramètres positionnels : passer un objet.
- Les **fonctions pures** (même entrée → même sortie, aucun effet de bord) sont les plus faciles à tester.

## À retenir
- Les fonctions sont des **valeurs** ; les flèches sont idéales pour les rappels.
- Les **closures** gardent leur contexte ; c'est ce qui fait fonctionner les gestionnaires d'événements.
- `let`/`const` : portée de **bloc** ; `var` : portée de fonction (à éviter).
- Dans un rappel qui utilise `this` : **flèche**.

## Exercices
1. Écris `compteurAvecPas(pas)` qui renvoie une fonction incrémentant de `pas`.
2. Avec `reduce`, écris une fonction qui compte les occurrences de chaque mot d'un tableau.
3. Explique pourquoi `[3, 3, 3]` apparaît avec `var` et pas avec `let`.
4. Écris `limiter(f, n)` : une fonction qui n'appelle `f` que les `n` premières fois.
