# 06 — L'asynchrone : boucle d'événements, Promesses, `async`/`await`

C'est **le** chapitre commun aux deux mondes. Une page web et GNOME Shell reposent sur la même idée : **un seul fil d'exécution**, qui **ne doit jamais bloquer**.

## 1. Un seul fil, une boucle
JavaScript exécute **une instruction à la fois**, dans **un seul fil**. Pour rester réactif pendant qu'il attend (réseau, disque, minuterie, clic), il utilise une **boucle d'événements** :
```
        ┌─────────────── pile d'appels (code en cours) ───────────────┐
        │                                                             │
  file des MICROTÂCHES  (Promesses : .then, await)   ← vidée EN PREMIER, entièrement
  file des TÂCHES       (minuteurs, clics, réseau…)  ← UNE tâche, puis on revient aux microtâches
```
Ordre d'une « tour » de boucle : **code courant** → **toutes les microtâches** → (affichage) → **une** tâche suivante.

| Monde | La boucle est… | Les « tâches » sont… |
|---|---|---|
| Navigateur | celle du navigateur | clics, `setTimeout`, réponses réseau |
| GJS / Shell | la **boucle principale GLib** (`GLib.MainLoop`) | sources GLib : minuteurs, E/S, signaux GObject |

**Conséquence capitale** : une boucle `while(true)` ou un calcul de 3 secondes **gèle** la page, et dans GNOME Shell **gèle tout le bureau** (souris, fenêtres, clavier). Jamais de code bloquant.

## 2. Les rappels (*callbacks*)
La forme la plus ancienne : on donne une fonction à appeler **plus tard**.
```js
setTimeout(() => console.log("2 secondes plus tard"), 2000);
console.log("affiché en premier");

const id = setInterval(() => console.log("toutes les secondes"), 1000);
clearInterval(id);          // arrêter ; clearTimeout(id) pour un setTimeout
```
Limite : plusieurs étapes enchaînées donnent la « pyramide du destin » (*callback hell*) :
```js
lire("a", (a) => { lire("b", (b) => { lire("c", (c) => { /* … */ }); }); });
```

## 3. Les Promesses
Une `Promise` représente **une valeur qui arrivera**. Trois états : **en attente** → **tenue** (*fulfilled*) ou **rompue** (*rejected*), définitif.
```js
const attendre = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const p = new Promise((resolve, reject) => {
    // travail asynchrone…
    if (tout_va_bien) resolve("résultat");
    else reject(new Error("échec"));
});

p.then((valeur) => console.log(valeur))      // appelé si tenue
 .catch((erreur) => console.error(erreur))   // appelé si rompue (n'importe où avant)
 .finally(() => console.log("dans tous les cas"));
```
`.then()` **renvoie une nouvelle Promesse** : on peut chaîner à plat.
```js
attendre(100)
    .then(() => 1)
    .then((n) => n + 1)          // reçoit 1
    .then((n) => console.log(n)); // 2
```

### Combiner plusieurs Promesses
| Fonction | Résultat | Si l'une échoue |
|---|---|---|
| `Promise.all([…])` | tableau de **tous** les résultats | **échoue** aussitôt |
| `Promise.allSettled([…])` | tableau `{status, value/reason}` | attend tout, n'échoue jamais |
| `Promise.race([…])` | le **premier** terminé | idem (tenue ou rompue) |
| `Promise.any([…])` | la **première tenue** | échoue si **toutes** échouent |

```js
const [a, b] = await Promise.all([charger("a"), charger("b")]);   // en parallèle
```

## 4. `async` / `await`
Du code asynchrone qui **se lit comme du synchrone**.
```js
async function afficherDeuxChoses() {
    try {
        const a = await charger("a");       // « attend » SANS bloquer la boucle
        const b = await charger("b");
        return a + b;                        // une async renvoie TOUJOURS une Promesse
    } catch (e) {
        console.error("échec :", e);
    } finally {
        console.log("fini");
    }
}
afficherDeuxChoses().then(console.log);
```
Règles :
- `await` n'est permis que **dans une `async function`** ou au **niveau supérieur d'un module** ;
- `await` suspend **cette fonction seulement** ; le reste du programme continue ;
- **en série** (`await` l'un après l'autre) = lent ; **en parallèle** = `Promise.all` ;
- une `async` appelée **sans** `await` ni `.catch` : son erreur est **perdue** (« rejection non gérée »).

```js
// en série : 2 s au total            // en parallèle : 1 s au total
await attendre(1000);                  await Promise.all([attendre(1000), attendre(1000)]);
await attendre(1000);
```

### Boucle asynchrone
```js
for (const url of urls) {             // for…of + await : séquentiel, ordre garanti
    await traiter(url);
}
await Promise.all(urls.map(traiter)); // parallèle (attention au nombre !)
// forEach + async : NE PAS FAIRE, forEach n'attend pas
```

## 5. Ordre d'exécution : exercice classique
```js
console.log("1");
setTimeout(() => console.log("2 tâche"), 0);
Promise.resolve().then(() => console.log("3 microtâche"));
console.log("4");
// Sortie : 1, 4, 3 microtâche, 2 tâche
```
Les microtâches passent **avant** les tâches, même avec un délai de 0.

## 6. Annulation : `AbortController` (navigateur)
```js
const ctrl = new AbortController();
fetch(url, { signal: ctrl.signal }).catch((e) => { if (e.name === "AbortError") console.log("annulé"); });
ctrl.abort();
```
Équivalent GNOME : **`Gio.Cancellable`** (chapitre 11).

## 7. Générateurs et itérateurs asynchrones
```js
function* compter(max) { for (let i = 1; i <= max; i++) yield i; }   // pause à chaque yield
[...compter(3)];                                                      // [1, 2, 3]

async function* pages() { for (let n = 1; n <= 3; n++) { await attendre(100); yield n; } }
for await (const n of pages()) console.log(n);                        // consommation asynchrone
```

## 8. Dans GJS et GNOME Shell
`Promise`, `async`/`await` et `setTimeout` fonctionnent, mais les API GNOME sont d'abord conçues avec des **rappels** et la **boucle GLib**. Deux outils les relient :
```js
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

// 1. Transformer une fonction GNOME *_async / *_finish en Promesse :
Gio._promisify(Gio.File.prototype, 'load_contents_async', 'load_contents_finish');
const [octets] = await Gio.File.new_for_path('/etc/hostname').load_contents_async(null);
console.log(new TextDecoder().decode(octets));

// 2. Une minuterie GLib (retirable proprement) :
const id = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 5, () => {
    console.log("toutes les 5 s");
    return GLib.SOURCE_CONTINUE;        // CONTINUE = rejouer ; REMOVE = s'arrêter
});
GLib.Source.remove(id);                  // à faire à disable() dans une extension
```
Dans un **script GJS autonome**, il faut **maintenir la boucle** vivante :
```js
const boucle = new GLib.MainLoop(null, false);
tache().finally(() => boucle.quit());    // quitter quand c'est fini
boucle.run();                            // bloque ICI jusqu'à quit()
```
Dans **GNOME Shell**, la boucle tourne déjà : **ne jamais** appeler `run()`.

Pourquoi `GLib.timeout_add` plutôt que `setTimeout` dans une extension ? Parce qu'on garde l'**identifiant de la source** et qu'on est **obligé** de la retirer à `disable()` ; la revue des extensions l'exige (chapitre 13). Avec `setTimeout` la même règle s'applique : `clearTimeout` à `disable()`.

## 9. Pièges
| Piège | Remède |
|---|---|
| Oublier `await` : on manipule une Promesse, pas la valeur | relire : « est-ce `async` ? » |
| Promesse rompue non gérée | `try/catch` autour de `await`, ou `.catch` |
| `await` dans `forEach` | `for…of` ou `Promise.all(map)` |
| Tâche qui revient **après** que l'objet a été détruit (fenêtre fermée, extension désactivée) | `Cancellable` / drapeau `this._detruit` / `AbortController` |
| Calcul long dans le fil principal | découper, `Worker` (navigateur), sous-processus (GNOME) |
| Minuteur jamais retiré | garder l'`id`, retirer à la fermeture |

## À retenir
- **Un fil, une boucle, jamais de blocage.**
- Promesse = valeur future ; `async`/`await` = son écriture lisible ; `Promise.all` pour le parallèle.
- Microtâches **avant** tâches.
- GNOME : `Gio._promisify`, `GLib.timeout_add`, `Gio.Cancellable` ; **ne jamais** appeler `MainLoop.run()` dans le Shell.

## Exercices
1. Prédis puis vérifie la sortie de l'exemple « 1, 4, 3, 2 » en y ajoutant un second `setTimeout`.
2. Écris `avecDelai(promesse, ms)` qui rejette si la promesse dépasse `ms` (indice : `Promise.race`).
3. Transforme trois `.then` imbriqués en `async`/`await`.
4. Écris un petit script GJS qui lit `/etc/os-release` avec `load_contents_async` et affiche la première ligne.
