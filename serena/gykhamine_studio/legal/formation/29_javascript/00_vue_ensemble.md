# 00 — JavaScript : vue d'ensemble

Ce cours enseigne **un seul langage** dans **deux mondes** : le **navigateur** (le web) et **GNOME Shell** (le bureau Linux, via GJS). Il va du premier `let` jusqu'aux extensions complètes, et sert de **référence** : chaque chapitre peut être relu seul.

## Un langage, plusieurs moteurs
JavaScript (norme **ECMAScript**, « ES ») est défini par une spécification ; chaque environnement embarque un **moteur** qui l'exécute.

| Environnement | Moteur | Ce qu'il ajoute au langage |
|---|---|---|
| Navigateurs Chrome, Edge | **V8** | `window`, `document`, `fetch`, `localStorage`… (API web) |
| Firefox | **SpiderMonkey** | idem |
| Safari | **JavaScriptCore** | idem |
| **GJS** (applications GNOME en JS) | **SpiderMonkey** (« mozjs ») | `imports`, `gi://` (GLib, Gio, GObject, Gtk), `print`, `console` |
| **GNOME Shell** | **SpiderMonkey** (via GJS) | `global`, `Main`, `St`, `Clutter`, `Meta`, `Shell` |

**Idée-clé** : le **langage** (variables, fonctions, classes, Promesses, modules) est **identique** ; ce qui change, ce sont les **bibliothèques** disponibles autour. Apprendre la première moitié du cours, c'est savoir écrire dans les deux mondes.

## Ce qui existe d'un côté, pas de l'autre
| Élément | Navigateur | GJS / GNOME Shell |
|---|---|---|
| `document`, `window`, DOM, `alert` | oui | **non** |
| `fetch`, `XMLHttpRequest`, `WebSocket` | oui | **non** (utiliser **libsoup**, README 11) |
| `localStorage`, cookies | oui | **non** (utiliser **GSettings**, **Gio.File**) |
| `setTimeout`, `setInterval`, `Promise`, `async/await` | oui | oui (récents) — mais en extension on préfère `GLib.timeout_add` |
| `console.log` | oui | oui (journal système) |
| `import … from './x.js'` (modules ES) | oui | oui (GJS 1.72+, extensions GNOME 45+) |
| `require()` (Node) | non | **non** : ni navigateur ni GJS ne connaissent Node |
| Fichiers du disque | non (sandbox) | oui, **Gio.File** |
| Lancer un programme | non | oui, **Gio.Subprocess** |
| Dessiner des boutons | HTML + CSS | **St** (Shell) ou **Gtk/Adw** (applications) |

Attention au piège n°1 du débutant : un tutoriel qui montre `require('fs')` ou `process.argv` parle de **Node.js**, un troisième environnement qui n'est **pas** couvert ici.

## Les versions du langage (à connaître)
| Année | Version | Nouveautés marquantes |
|---|---|---|
| 2015 | **ES6 / ES2015** | `let`/`const`, flèches, classes, modules, Promesses, gabarits `` ` `` |
| 2017 | ES2017 | `async` / `await` |
| 2018–2019 | ES2018–19 | `...` sur objets, `flat()` |
| 2020 | ES2020 | `?.` (optional chaining), `??`, `BigInt`, `import()` |
| 2022 | ES2022 | champs de classe, **`#privé`**, `await` au niveau module |
| 2023+ | ES2023+ | `toSorted()`, `findLast()`, `Object.groupBy` (selon moteur) |

Règle pratique : tout ce qui est ES2020 est utilisable partout aujourd'hui. Pour une nouveauté plus récente, **vérifier** la table de compatibilité (MDN) pour les navigateurs, et tester avec `gjs` pour GNOME (la version de SpiderMonkey dépend de la distribution).

## Les outils pour s'exercer
| Besoin | Navigateur | GJS |
|---|---|---|
| Essayer une ligne | **Console** des outils développeur (`F12`) | `gjs` (le REPL interactif n'existe pas toujours : écrire un fichier) |
| Lancer un fichier | page HTML avec `<script>` | `gjs -m fichier.js` (**`-m`** = mode module) |
| Voir une erreur | console + onglet Sources | terminal, ou `journalctl` pour le Shell |
| Déboguer le Shell | — | **Looking Glass** (`Alt+F2`, puis `lg`), `journalctl` (README 13) |

Premier programme, dans les deux mondes :
```js
// navigateur : à placer dans <script> ou dans la console
console.log("Bonjour depuis le navigateur");
```
```js
// bonjour.js — à lancer avec : gjs -m bonjour.js
console.log("Bonjour depuis GJS");
print("Bonjour (print)");          // print() est propre à GJS
```

## Plan du cours (15 chapitres)
| Partie | Chapitres |
|---|---|
| **Le langage** (commun) | 01 bases · 02 fonctions et portée · 03 objets, tableaux, collections · 04 classes et `this` · 05 modules et erreurs · 06 asynchrone |
| **Côté navigateur** | 07 le DOM · 08 événements et formulaires · 09 réseau, stockage, API · 10 navigateur avancé : sécurité, performance, composants |
| **Côté GNOME** | 11 GJS : GLib, Gio, GObject · 12 extension GNOME Shell · 13 Shell avancé : réglages, fenêtres, processus, débogage |
| **Synthèse** | 14 comparaison, pièges, projet final |

## Conseil de lecture
- Débutant complet : **01 → 06** dans l'ordre, puis **07 → 10** *ou* **11 → 13** selon l'objectif ; ne sauter aucun exercice.
- Développeur web qui vient à GNOME : lire 06 (boucle d'événements), puis **11 → 13**, puis 14.
- Développeur GNOME qui vient au web : lire 06, puis **07 → 10**, puis 14.

## À retenir
- Un langage, **ECMAScript** ; plusieurs environnements avec chacun ses **API**.
- Navigateur : API **web**. GNOME : API **GObject** (via `gi://`).
- `fetch`, `document`, `localStorage` n'existent **pas** dans GJS ; `Gio`, `GLib`, `St` n'existent **pas** dans le navigateur.
- Les modules ES (`import`/`export`) sont la manière commune de découper le code.

## Exercices
1. Exécute la ligne `console.log(typeof window)` dans la console du navigateur, puis dans un fichier `gjs -m`. Explique la différence.
2. Cherche dans MDN la compatibilité de `Array.prototype.toSorted` ; teste-la ensuite dans GJS.
3. Cite trois API web qui n'ont pas d'équivalent direct dans GJS, et leur remplaçant GNOME.
