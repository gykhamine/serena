# 09 — JavaScript : fonctions, objets, tableaux et classes

## Fonctions
```js
function addition(a, b) { return a + b; }           // déclaration (« hoistée »)
const soustraction = function (a, b) { return a - b; };   // expression
const multiplier = (a, b) => a * b;                 // fonction fléchée
const carre = x => x ** 2;                          // un paramètre : parenthèses facultatives
const creer = () => ({ nom: "Aline" });             // retourner un objet : parenthèses obligatoires
```
Paramètres :
```js
function saluer(nom = "ami", ...autres) {           // valeur par défaut, paramètre du reste
  return `Salut ${nom} (+${autres.length})`;
}
saluer();                       // "Salut ami (+0)"
saluer("Aline", 1, 2, 3);       // "Salut Aline (+3)"

const nombres = [4, 8, 1];
Math.max(...nombres);           // spread : déplie le tableau en arguments
```
- Une fonction sans `return` retourne `undefined`.
- Les fonctions sont des **valeurs** : on peut les stocker, les passer en argument (**callback**), les retourner.

```js
function repeter(n, action) { for (let i = 0; i < n; i++) action(i); }
repeter(3, i => console.log("tour", i));
```

## Objets
```js
const personne = {
  nom: "Aline",
  age: 24,
  adresse: { ville: "Brazzaville", pays: "Congo" },
  saluer() { return `Je suis ${this.nom}`; },
};

personne.nom;                  // notation point
personne["age"];               // notation crochets (clé dynamique)
personne.age = 25;
personne.email = "a@exemple.com";   // ajout
delete personne.email;
"nom" in personne;             // true
personne.adresse?.ville;

Object.keys(personne);         // ["nom","age","adresse","saluer"]
Object.values(personne);
Object.entries(personne);      // [["nom","Aline"], …]
const copie = { ...personne, age: 30 };      // copie superficielle + modification
Object.freeze(personne);       // rend l'objet immuable (superficiellement)
```
### Déstructuration
```js
const { nom, age, adresse: { ville } } = personne;
const [premier, deuxieme, ...reste] = [10, 20, 30, 40];
function afficher({ nom, age = 18 }) { console.log(nom, age); }
[a, b] = [b, a];               // échange de valeurs
```
### Copie : attention aux références
Objets et tableaux sont copiés **par référence**.
```js
const a = { x: 1 };
const b = a;           // même objet
b.x = 99;              // a.x vaut aussi 99
const c = structuredClone(a);   // copie profonde
```

## Tableaux
```js
const notes = [12, 15, 9, 18];
notes.length; notes[0]; notes.at(-1);          // dernier élément
notes.push(14);  notes.pop();                  // fin
notes.unshift(10); notes.shift();              // début
notes.splice(1, 2);                            // retire 2 éléments à partir de l'indice 1
notes.indexOf(15); notes.includes(9);
notes.slice(1, 3);                             // sous-tableau sans modifier l'original
[...notes, 20];                                // concaténation
Array.isArray(notes);
Array.from({ length: 5 }, (_, i) => i * 2);   // [0, 2, 4, 6, 8]
```
### Méthodes fonctionnelles (les plus importantes)
```js
const prix = [100, 250, 80, 400];

prix.map(p => p * 1.18);                      // transforme chaque élément → nouveau tableau
prix.filter(p => p > 90);                     // garde ceux qui passent le test
prix.find(p => p > 200);                      // premier trouvé (ou undefined)
prix.findIndex(p => p > 200);
prix.some(p => p > 300);                      // au moins un ? → true
prix.every(p => p > 50);                      // tous ? → true
prix.reduce((total, p) => total + p, 0);      // 830
prix.forEach(p => console.log(p));            // parcours (ne retourne rien)
[...prix].sort((a, b) => a - b);              // tri numérique (sort modifie le tableau !)
prix.toSorted((a, b) => b - a);               // version non mutante (moteurs récents)
[[1, 2], [3]].flat();                         // [1, 2, 3]
["a", "b"].join("-");                         // "a-b"
```
Exemple en chaîne :
```js
const produits = [
  { nom: "Stylo", prix: 500, stock: 20 },
  { nom: "Cahier", prix: 1200, stock: 0 },
  { nom: "Sac", prix: 15000, stock: 4 },
];
const disponibles = produits
  .filter(p => p.stock > 0)
  .map(p => `${p.nom} : ${p.prix} FCFA`);
const valeurStock = produits.reduce((s, p) => s + p.prix * p.stock, 0);
```

### Set et Map
```js
const uniques = new Set([1, 2, 2, 3]);      // {1,2,3}
uniques.add(4); uniques.has(2); uniques.size;
const dico = new Map([["a", 1], ["b", 2]]);
dico.set("c", 3); dico.get("a"); dico.has("b");
for (const [cle, val] of dico) console.log(cle, val);
```

## Dates
```js
const maintenant = new Date();
maintenant.getFullYear(); maintenant.getMonth();   // mois de 0 à 11 !
new Date("2026-11-17T10:30:00");
maintenant.toLocaleDateString("fr-FR", { dateStyle: "full" });
new Intl.NumberFormat("fr-FR", { style: "currency", currency: "XAF" }).format(15000);
```

## Classes
```js
class CompteBancaire {
  #solde = 0;                       // champ réellement privé
  static nombre = 0;                // propriété statique

  constructor(titulaire, soldeInitial = 0) {
    this.titulaire = titulaire;
    this.#solde = soldeInitial;
    CompteBancaire.nombre++;
  }

  get solde() { return this.#solde; }

  deposer(montant) {
    if (montant <= 0) throw new Error("Montant invalide");
    this.#solde += montant;
    return this;                    // permet le chaînage
  }

  retirer(montant) {
    if (montant > this.#solde) throw new Error("Solde insuffisant");
    this.#solde -= montant;
    return this;
  }

  toString() { return `${this.titulaire} : ${this.#solde}`; }
}

class CompteEpargne extends CompteBancaire {
  constructor(titulaire, taux) {
    super(titulaire);               // obligatoire avant this
    this.taux = taux;
  }
  ajouterInterets() { this.deposer(this.solde * this.taux); }
}

const c = new CompteEpargne("Aline", 0.03);
c.deposer(1000).ajouterInterets();
console.log(String(c), c instanceof CompteBancaire);
```

## Gestion d'erreurs
```js
try {
  const donnees = JSON.parse(texte);
} catch (e) {
  console.error("JSON invalide :", e.message);
} finally {
  console.log("toujours exécuté");
}
throw new TypeError("Type inattendu");
```

## Erreurs fréquentes
| Erreur | Correction |
|---|---|
| Croire que `const` rend l'objet immuable | `Object.freeze` / copie |
| Modifier avec `sort`/`reverse`/`splice` sans le savoir | copier d'abord (`[...t]`) |
| `this` qui devient `undefined` dans un callback | fonction fléchée ou `bind` (README 12) |
| `for...in` sur un tableau | `for...of` |
| Mois de `Date` à 0–11 | `getMonth() + 1` pour l'affichage |
| `arr.length = 0` pour vider sans comprendre | `arr = []` si non partagé |

## Exercices
1. À partir d'un tableau de produits, calcule le total du panier avec `reduce`, filtre et trie.
2. Écris une classe `Panier` avec `ajouter`, `retirer`, `total` et un champ privé.
3. Utilise la déstructuration pour extraire les propriétés d'un utilisateur imbriqué.
