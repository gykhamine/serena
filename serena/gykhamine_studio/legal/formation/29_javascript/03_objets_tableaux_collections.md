# 03 — Objets, tableaux, collections et JSON

Presque tout en JavaScript est un **objet**. Les données de l'application (l'état d'un formulaire, une liste de fenêtres, un réglage) vivent dans des objets et des tableaux.

## 1. Objets littéraux
```js
const personne = {
    nom: "Awa",
    age: 27,
    adresse: { ville: "Brazzaville", pays: "Congo" },
    salue() { return `Bonjour, je suis ${this.nom}`; },   // méthode
};

personne.nom;               // accès par point
personne["age"];            // accès par crochets (clé dynamique)
personne.adresse.ville;
personne.email;             // undefined (la clé n'existe pas)
personne.email = "a@x.cg";  // ajout
delete personne.age;        // suppression
"nom" in personne;          // true
Object.hasOwn(personne, "nom");   // true (propriété propre, pas héritée)
```
Clés calculées et raccourcis :
```js
const cle = "couleur";
const prenom = "Awa";
const o = { [cle]: "bleu", prenom };    // { couleur: "bleu", prenom: "Awa" }
```

## 2. Parcourir un objet
```js
const stock = { pommes: 3, poires: 0, kiwis: 12 };
Object.keys(stock);       // ["pommes","poires","kiwis"]
Object.values(stock);     // [3, 0, 12]
Object.entries(stock);    // [["pommes",3], ["poires",0], ["kiwis",12]]

for (const [fruit, quantite] of Object.entries(stock)) {
    console.log(fruit, quantite);
}
Object.fromEntries(Object.entries(stock).filter(([, q]) => q > 0));   // sans les vides
```

## 3. Destructuration et spread
```js
const { nom, adresse: { ville }, role = "invité" } = personne;   // extraire (valeur par défaut)
const [premier, deuxieme, ...reste] = [10, 20, 30, 40];          // tableaux
[a, b] = [b, a];                                                 // échange

const copie = { ...personne, age: 28 };         // copie + modification
const fusion = { ...parDefaut, ...options };    // le dernier gagne
const tout = [...tab1, ...tab2];
```
**Copie superficielle** : `{ ...o }` copie le premier niveau ; les objets imbriqués restent **partagés**. Pour une copie profonde : `structuredClone(o)` (navigateur et GJS récent).

## 4. Références : le piège de `const`
```js
const a = { x: 1 };
const b = a;           // b et a désignent LE MÊME objet
b.x = 99;
a.x;                   // 99

a === { x: 99 };       // false : deux objets distincts ne sont jamais ===
Object.freeze(a);      // empêche les modifications (superficiel)
```
Pour comparer des contenus, comparer champ par champ ou via `JSON.stringify` (si l'ordre des clés est maîtrisé).

## 5. Tableaux
```js
const fruits = ["pomme", "poire", "kiwi"];
fruits.length;              // 3
fruits[0];                  // "pomme"
fruits.at(-1);              // "kiwi"
fruits.push("mangue");      // ajoute à la fin
fruits.pop();               // retire la fin
fruits.unshift("fraise");   // ajoute au début
fruits.shift();             // retire le début
fruits.includes("kiwi");    // true
fruits.indexOf("kiwi");     // 2 (ou -1)
fruits.slice(1, 3);         // copie [1,3[   — ne modifie pas
fruits.splice(1, 1);        // supprime 1 élément en 1 — MODIFIE
fruits.join(", ");
fruits.reverse();           // MODIFIE
```
### Trier : attention, tri **alphabétique** par défaut
```js
[10, 9, 1].sort();                    // [1, 10, 9]   ← comparaison de chaînes !
[10, 9, 1].sort((a, b) => a - b);     // [1, 9, 10]
personnes.sort((a, b) => a.nom.localeCompare(b.nom, "fr"));
```
`sort()` **modifie** le tableau ; `toSorted()` (moteurs récents) en renvoie une copie.

### Méthodes de transformation (rappel du chapitre 02)
`map`, `filter`, `reduce`, `find`, `findIndex`, `some`, `every`, `flat`, `flatMap`.
```js
const commandes = [
    { client: "A", total: 50 },
    { client: "B", total: 20 },
    { client: "A", total: 30 },
];
const parClient = commandes.reduce((acc, c) => {
    acc[c.client] = (acc[c.client] ?? 0) + c.total;
    return acc;
}, {});
// { A: 80, B: 20 }
```
Chaîner : `liste.filter(...).map(...).sort(...)`.

## 6. `Map` et `Set`
| Structure | Usage | Avantage sur un objet / tableau |
|---|---|---|
| `Map` | clé → valeur, clés de **tout type** | garde l'ordre, `size`, rapide |
| `Set` | ensemble de valeurs **uniques** | pas de doublons, `has` rapide |
| `WeakMap` / `WeakSet` | clés = objets, **non retenus** par la mémoire | associer des données à un objet sans fuite |

```js
const ages = new Map();
ages.set("Awa", 27);
ages.set("Paul", 31);
ages.get("Awa");            // 27
ages.has("Zoé");            // false
ages.delete("Paul");
for (const [nom, age] of ages) console.log(nom, age);

const uniques = [...new Set([1, 2, 2, 3, 3, 3])];    // [1, 2, 3]
const a = new Set([1, 2, 3]), b = new Set([2, 3, 4]);
const commun = [...a].filter(x => b.has(x));         // [2, 3]
```
Dans GNOME Shell, une `Map` ou un `Set` de **fenêtres** ou d'**identifiants de signaux** sert à nettoyer à `disable()` (chapitre 12) ; une `WeakMap` évite de retenir une fenêtre fermée.

## 7. JSON
Format texte d'échange, sous-ensemble de la syntaxe JavaScript.
```js
const texte = JSON.stringify({ nom: "Awa", age: 27, langues: ["fr", "ln"] });
// '{"nom":"Awa","age":27,"langues":["fr","ln"]}'
JSON.stringify(objet, null, 2);              // joli, indenté de 2 espaces
const objet = JSON.parse(texte);             // texte → objet (lève SyntaxError si invalide)
```
Règles : clés entre **guillemets doubles**, pas de commentaires, pas de virgule finale, pas de `undefined` ni de fonctions (ignorés), `Date` devient une chaîne.

Lire un JSON **sans le croire** :
```js
function lireConfig(texte) {
    try {
        const c = JSON.parse(texte);
        return { port: Number(c.port) || 8080, nom: String(c.nom ?? "sans nom") };
    } catch {
        return { port: 8080, nom: "sans nom" };      // défaut sûr
    }
}
```

## 8. Dates, texte localisé, expressions régulières
```js
const maintenant = new Date();
maintenant.getFullYear();
maintenant.toISOString();                          // "2026-11-23T10:00:00.000Z"
maintenant.toLocaleDateString("fr-FR", { dateStyle: "full" });
new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR" }).format(1234.5);

/^\d{3}-\d{4}$/.test("123-4567");                  // true
"2026-11-23".match(/(\d+)-(\d+)-(\d+)/);           // groupes
"a1b22".replace(/\d+/g, n => `<${n}>`);            // "a<1>b<22>"
```
`Intl` et les dates fonctionnent aussi dans GJS (utile pour l'horloge d'un panneau).

## 9. Itérer proprement
| Besoin | Outil |
|---|---|
| Valeurs d'un tableau / chaîne / Map / Set | `for (const x of …)` |
| Clés et valeurs d'un objet | `Object.entries` |
| Transformer | `map`, `filter` |
| Effet pour chaque élément | `forEach` ou `for…of` |
| Sortir tôt | `for…of` + `break` (pas `forEach`) |

## À retenir
- Objets et tableaux sont des **références** : `const` fige la variable, pas le contenu.
- Destructuration et `...` rendent le code court ; la copie est **superficielle**.
- `sort()` trie en **texte** par défaut : toujours donner une fonction de comparaison pour des nombres.
- `Map`/`Set` quand la clé n'est pas une simple chaîne ou quand l'unicité compte.
- `JSON.parse` peut échouer : **toujours** dans un `try/catch`.

## Exercices
1. Dans un tableau de commandes, calcule le total par client avec `reduce`.
2. Supprime les doublons d'une liste de mots, sans tenir compte de la casse.
3. Écris `groupePar(tableau, cle)` qui renvoie un objet de tableaux.
4. Écris `lireConfig` robuste : si un champ manque ou est du mauvais type, on retombe sur une valeur par défaut.
