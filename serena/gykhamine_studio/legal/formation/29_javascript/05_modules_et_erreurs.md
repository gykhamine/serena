# 05 — Modules et gestion des erreurs

Deux sujets indispensables avant l'asynchrone : **découper** le code en fichiers, et **réagir** quand quelque chose tourne mal.

## 1. Les modules ES
Un fichier = un module. Il **exporte** ce qu'il offre, un autre l'**importe**.
```js
// maths.js
export const PI2 = Math.PI * 2;
export function carre(x) { return x * x; }
export default class Calculatrice { /* … */ }      // UN seul export par défaut possible

// principal.js
import Calculatrice, { carre, PI2 } from './maths.js';     // défaut + nommés
import { carre as sq } from './maths.js';                  // renommer
import * as maths from './maths.js';                       // tout dans un espace de noms
maths.carre(4);
```
Propriétés des modules :
- chaque module a sa **propre portée** (pas de variables globales par accident) ;
- exécuté **une seule fois**, même importé dix fois ;
- toujours en **mode strict** ;
- chemins **relatifs** avec extension : `'./maths.js'` (jamais `'maths'`) ;
- `await` possible au **niveau supérieur**.

### Dans le navigateur
```html
<script type="module" src="principal.js"></script>
```
Les modules se chargent par **HTTP** : ouvrir le fichier en `file://` échoue à cause de CORS ; lancer un petit serveur (`python3 -m http.server`).

### Dans GJS
```js
// lancement : gjs -m principal.js
import GLib from 'gi://GLib';                    // bibliothèque système via GObject Introspection
import Gtk from 'gi://Gtk?version=4.0';           // version précisée
import { carre } from './maths.js';               // un fichier voisin
import System from 'system';                      // module intégré à GJS
```
| Forme d'import | Provenance |
|---|---|
| `'gi://Nom'` | bibliothèque C exposée par GObject Introspection |
| `'./fichier.js'` | fichier de **votre** projet |
| `'system'`, `'cairo'`, `'gettext'` | modules intégrés à GJS |
| `'resource:///org/gnome/shell/…'` | code **du Shell lui-même** (extensions uniquement) |

### Dans une extension GNOME Shell (45 et suivants)
```js
import Gio from 'gi://Gio';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import { Extension } from 'resource:///org/gnome/shell/extensions/extension.js';
import { helper } from './lib/helper.js';           // fichier de l'extension
```
**Ancienne syntaxe** (GNOME ≤ 44, à reconnaître dans les vieux tutoriels, **à ne pas écrire** pour les versions récentes) :
```js
const { Gio, St } = imports.gi;            // ancien
const Main = imports.ui.main;              // ancien
const Me = imports.misc.extensionUtils.getCurrentExtension();   // ancien
```

### Import dynamique
```js
const { default: Rapport } = await import('./rapport.js');   // chargé à la demande
```
Utile pour ne charger un module lourd que lorsqu'il sert.

### Dépendances circulaires
`a.js` importe `b.js` qui importe `a.js` : à éviter. Solution : extraire le code commun dans un troisième module.

## 2. Les erreurs : `throw` et `try/catch`
```js
function diviser(a, b) {
    if (b === 0) throw new RangeError("division par zéro");
    return a / b;
}

try {
    diviser(1, 0);
} catch (e) {                          // e : l'objet lancé
    console.error(`${e.name} : ${e.message}`);
    console.error(e.stack);            // pile d'appels : fichier, ligne, colonne
} finally {
    console.log("toujours exécuté");   // nettoyage : fermer un fichier, retirer un verrou
}
```
Types d'erreurs standard : `Error`, `TypeError`, `RangeError`, `ReferenceError`, `SyntaxError`, `URIError`.

### Créer ses propres erreurs
```js
class ErreurReseau extends Error {
    constructor(message, { statut, cause } = {}) {
        super(message, { cause });          // cause : l'erreur d'origine (ES2022)
        this.name = "ErreurReseau";
        this.statut = statut;
    }
}
try { throw new ErreurReseau("serveur injoignable", { statut: 503 }); }
catch (e) { if (e instanceof ErreurReseau) console.log(e.statut); else throw e; }
```
**Relancer** (`throw e`) ce qu'on ne sait pas traiter : on n'attrape que ce qu'on peut **réparer**.

### Ce qu'il ne faut pas faire
```js
try { operation(); } catch (e) { }          // avaler l'erreur en silence : le pire des choix
throw "texte";                              // lancer autre chose qu'un Error : perd la pile
```

## 3. Programmer défensivement
```js
function lireAge(valeur) {
    const n = Number(valeur);
    if (!Number.isInteger(n) || n < 0 || n > 150) {
        throw new RangeError(`âge invalide : ${valeur}`);
    }
    return n;
}
```
Principe : **valider aux frontières** (saisie, fichier, réseau, D-Bus, JSON) ; à l'intérieur, faire confiance.

| Source de données | Ce qui peut mal tourner |
|---|---|
| Saisie utilisateur | vide, texte au lieu de nombre, caractères spéciaux |
| `JSON.parse` | syntaxe invalide, champ manquant |
| Réseau | pas de connexion, délai dépassé, code 404 / 500 |
| Fichier (GJS) | absent, droits insuffisants, encodage |
| D-Bus (GJS) | service absent, refus d'accès |

## 4. Erreurs et GNOME
Dans GJS les erreurs **du système** sont des `GLib.Error` :
```js
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';

try {
    const fichier = Gio.File.new_for_path('/inexistant');
    fichier.load_contents(null);
} catch (e) {
    if (e instanceof GLib.Error && e.matches(Gio.IOErrorEnum, Gio.IOErrorEnum.NOT_FOUND))
        console.log("fichier introuvable");
    else
        throw e;
}
```
Annulation volontaire : `e.matches(Gio.IOErrorEnum, Gio.IOErrorEnum.CANCELLED)` (chapitre 11, section asynchrone).

Dans une extension du Shell, une exception **non attrapée** dans un rappel ne plante pas le Shell, mais elle s'écrit dans le **journal** et la fonctionnalité s'arrête :
```
journalctl -f -o cat /usr/bin/gnome-shell
```
`console.error(e)` et `logError(e, 'contexte')` (propre à GJS) affichent la pile.

## 5. Erreurs asynchrones : aperçu
Une exception dans une **Promesse** ne passe **pas** par un `try/catch` extérieur classique ; elle se traite avec `.catch()` ou `try/catch` **autour d'un `await`** (chapitre 06).

## 6. Déboguer sans paniquer
| Outil | Navigateur | GJS / Shell |
|---|---|---|
| Afficher | `console.log/warn/error/table` | `console.log`, `print`, `log` |
| Pile d'appels | `console.trace()`, onglet Sources | `console.trace()`, `new Error().stack` |
| Pause | `debugger;` + outils développeur | Looking Glass, `journalctl` |
| Mesure | `console.time("x")` / `console.timeEnd("x")` | idem |

Méthode : **reproduire**, **réduire** (le plus petit code qui échoue), **supposer** une cause, **vérifier** avec un affichage, corriger, retester.

## À retenir
- Un module a sa portée ; **import/export** ; chemin relatif avec `.js` ; en GNOME : `gi://` et `resource:///`.
- `throw new Error(...)` (jamais une chaîne), `try/catch/finally`, relancer ce qu'on ne traite pas.
- Ne **jamais** avaler une erreur en silence ; valider aux **frontières**.
- Une exception dans un rappel GNOME : lire le **journal**.

## Exercices
1. Découpe un petit programme en trois modules (`maths.js`, `affichage.js`, `principal.js`).
2. Écris `ErreurValidation` avec un champ `champ`, et un formulaire qui la lance.
3. Écris `lireJsonSur(texte, defaut)` qui ne lance jamais d'exception.
4. Cherche dans un vieux tutoriel GNOME une ligne `imports.gi` et réécris-la pour GNOME 45+.
