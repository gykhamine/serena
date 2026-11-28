# 11 — JavaScript asynchrone, fetch, JSON et API

## Pourquoi l'asynchrone
JavaScript s'exécute sur **un seul fil** : une opération longue (réseau, fichier, minuterie) ne doit pas bloquer la page. On lance l'opération et on traite le résultat **quand il arrive**.

## La boucle d'événements (idée générale)
1. Le code synchrone s'exécute (pile d'appels).
2. Les opérations asynchrones (réseau, `setTimeout`) sont confiées au navigateur.
3. Quand elles se terminent, leur callback est mis en file d'attente, puis exécuté **quand la pile est vide**. Les **microtâches** (promesses) passent avant les **macrotâches** (`setTimeout`).

```js
console.log("1");
setTimeout(() => console.log("2 (macrotâche)"), 0);
Promise.resolve().then(() => console.log("3 (microtâche)"));
console.log("4");
// 1, 4, 3, 2
```

## Callbacks (ancienne méthode)
```js
setTimeout(() => console.log("après 1 s"), 1000);
```
Imbriqués, les callbacks donnent le « callback hell » : on préfère les promesses.

## Promesses
Une `Promise` représente une valeur **future** : `pending` → `fulfilled` (succès) ou `rejected` (échec).
```js
const attendre = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

attendre(1000)
  .then(() => console.log("1 s écoulée"))
  .catch(err => console.error(err))
  .finally(() => console.log("terminé"));

// combiner plusieurs promesses
await Promise.all([p1, p2, p3]);          // toutes réussies, sinon rejet dès la première erreur
await Promise.allSettled([p1, p2]);       // résultat de chacune, succès ou échec
await Promise.race([p1, p2]);             // la première terminée
await Promise.any([p1, p2]);              // la première réussie
```

## async / await
```js
async function charger() {
  try {
    await attendre(500);
    return "données prêtes";
  } catch (e) {
    console.error(e);
  }
}
const resultat = await charger();   // await au niveau supérieur : possible dans un module
```
- `async` fait retourner une promesse à la fonction ; `await` attend une promesse (sans bloquer le reste de la page).
- **Séquentiel ou parallèle** :
```js
const a = await chargerA();            // séquentiel : A puis B
const b = await chargerB();

const [x, y] = await Promise.all([chargerA(), chargerB()]);   // parallèle : plus rapide
```
- Dans une boucle, `forEach` n'attend pas les `await` : utiliser `for...of` (ou `Promise.all` avec `map`).

## JSON
Format texte d'échange de données.
```js
const texte = JSON.stringify({ nom: "Aline", age: 24, langages: ["JS", "Python"] });
// '{"nom":"Aline","age":24,"langages":["JS","Python"]}'
const objet = JSON.parse(texte);
JSON.stringify(objet, null, 2);        // joli affichage (indentation 2)
```
Règles : clés **entre guillemets doubles**, pas de commentaires, pas de virgule finale, pas de `undefined`/fonctions ; les dates deviennent des chaînes.

## fetch : requêtes HTTP
```js
async function lireUtilisateurs() {
  const reponse = await fetch("https://jsonplaceholder.typicode.com/users");
  if (!reponse.ok) {                               // fetch ne rejette PAS pour un 404 ou un 500 !
    throw new Error(`Erreur HTTP ${reponse.status}`);
  }
  return await reponse.json();
}
```
**À retenir** : `fetch` ne rejette la promesse qu'en cas d'erreur **réseau** ; il faut tester `reponse.ok` (ou `reponse.status`).

### Envoyer des données
```js
async function creerArticle(article) {
  const reponse = await fetch("/api/articles/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": lireCookie("csrftoken"),       // avec Django, voir README 20
    },
    body: JSON.stringify(article),
    credentials: "same-origin",                      // envoie les cookies de session du même site
  });
  if (!reponse.ok) throw new Error(await reponse.text());
  return reponse.json();
}
```
Autres corps : `FormData` (formulaires, fichiers — ne pas fixer `Content-Type` à la main), `URLSearchParams`.

### Paramètres d'URL, annulation, délai
```js
const url = new URL("https://api.exemple.com/recherche");
url.searchParams.set("q", "javascript");
url.searchParams.set("page", 2);                    // https://…/recherche?q=javascript&page=2

const ctrl = new AbortController();
setTimeout(() => ctrl.abort(), 5000);               // annule après 5 s
await fetch(url, { signal: ctrl.signal });
// ou plus court : fetch(url, { signal: AbortSignal.timeout(5000) })
```

## Exemple complet : afficher des données d'une API
```html
<button id="charger">Charger</button>
<p id="etat" role="status"></p>
<ul id="resultats"></ul>
```
```js
const etat = document.querySelector("#etat");
const liste = document.querySelector("#resultats");

document.querySelector("#charger").addEventListener("click", async () => {
  etat.textContent = "Chargement…";
  try {
    const users = await lireUtilisateurs();
    liste.replaceChildren(...users.map(u => {
      const li = document.createElement("li");
      li.textContent = `${u.name} — ${u.email}`;        // textContent : sûr
      return li;
    }));
    etat.textContent = `${users.length} utilisateurs`;
  } catch (e) {
    etat.textContent = "Impossible de charger les données.";
    console.error(e);
  }
});
```
Penser aux trois états de l'interface : **chargement**, **succès**, **erreur** (et « liste vide »).

## Concepts d'API REST
| Action | Méthode + URL | Réponse typique |
|---|---|---|
| Lister | `GET /api/articles/` | 200 + tableau JSON |
| Lire | `GET /api/articles/7/` | 200 ou 404 |
| Créer | `POST /api/articles/` | 201 + objet créé |
| Remplacer | `PUT /api/articles/7/` | 200 |
| Modifier | `PATCH /api/articles/7/` | 200 |
| Supprimer | `DELETE /api/articles/7/` | 204 |
- URL = **ressource** (nom au pluriel), méthode = **action**.
- Réponses en JSON ; codes HTTP cohérents ; erreurs avec message explicite.

## CORS en bref
Par défaut, un script d'un site A ne peut pas lire une réponse d'un site B (**same-origin policy**). Le serveur B autorise explicitement via des en-têtes `Access-Control-Allow-Origin`. Une erreur « CORS » se corrige **côté serveur**, pas dans le JS.

## Erreurs fréquentes
| Erreur | Correction |
|---|---|
| Ne pas tester `reponse.ok` | vérifier le statut |
| Oublier `await reponse.json()` | `.json()` retourne une promesse |
| `await` dans `forEach` | `for...of` ou `Promise.all` |
| Pas de `catch` | toujours gérer l'erreur + message à l'utilisateur |
| Requêtes en série inutiles | `Promise.all` |
| Appels à chaque frappe | **debounce** (attendre 300 ms d'inactivité) |

```js
function debounce(fn, delai = 300) {
  let t;
  return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), delai); };
}
champ.addEventListener("input", debounce(rechercher));
```

## Exercices
1. Recherche en direct : saisie → `fetch` avec debounce → liste de résultats, avec état de chargement et d'erreur.
2. Charge deux ressources en parallèle (`Promise.all`) et affiche-les ensemble.
3. Formulaire d'ajout qui envoie un `POST` JSON et met à jour la liste sans recharger la page.
