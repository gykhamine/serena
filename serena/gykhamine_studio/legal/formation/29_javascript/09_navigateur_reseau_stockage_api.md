# 09 — Côté navigateur : réseau, stockage et API web

Une page ne vit pas seule : elle **parle à des serveurs**, **mémorise** des choses, et utilise les capacités de l'appareil.

## 1. `fetch` : parler à un serveur
```js
async function charger(url) {
    const reponse = await fetch(url);                    // ne lève PAS d'erreur pour 404/500 !
    if (!reponse.ok) {                                   // ok = statut 200 à 299
        throw new Error(`HTTP ${reponse.status} ${reponse.statusText}`);
    }
    return reponse.json();                               // .text(), .blob(), .arrayBuffer(), .formData()
}

try {
    const utilisateurs = await charger("/api/utilisateurs");
} catch (e) {
    console.error("échec", e);                           // réseau coupé, JSON invalide, statut ≥ 400
}
```
**Piège n°1** : `fetch` ne rejette que sur une panne **réseau** ; un statut 404 ou 500 est une réponse « normale » : tester `reponse.ok`.

### Envoyer des données
```js
await fetch("/api/taches", {
    method: "POST",
    headers: { "Content-Type": "application/json", "Authorization": `Bearer ${jeton}` },
    body: JSON.stringify({ texte: "Acheter du pain" }),
});

await fetch("/upload", { method: "POST", body: new FormData(formulaire) });    // fichiers : pas d'en-tête Content-Type à la main
```
Méthodes HTTP : `GET` (lire), `POST` (créer), `PUT`/`PATCH` (modifier), `DELETE` (supprimer).

### Délai maximum et annulation
```js
const reponse = await fetch(url, { signal: AbortSignal.timeout(5000) });   // erreur TimeoutError après 5 s
```
Construire des adresses sans erreur :
```js
const u = new URL("/api/recherche", location.origin);
u.searchParams.set("q", "café & thé");         // encode correctement
fetch(u);
```

## 2. Codes de statut à connaître
| Code | Sens |
|---|---|
| 200 / 201 / 204 | OK / créé / OK sans contenu |
| 301 / 302 / 304 | redirection / redirection temporaire / non modifié (cache) |
| 400 | requête invalide |
| 401 / 403 | non authentifié / interdit |
| 404 | introuvable |
| 429 | trop de requêtes |
| 500 / 503 | erreur serveur / indisponible |

## 3. CORS : la règle qui bloque tout débutant
Une page ne peut lire la réponse d'un **autre domaine** que si ce serveur l'**autorise** par l'en-tête `Access-Control-Allow-Origin`. Message typique :
```
Access to fetch at 'https://api.autre.com' from origin 'https://monsite.cg' has been blocked by CORS policy
```
- C'est une protection du **navigateur**, **pas** une erreur de votre code JavaScript.
- Le correctif est **côté serveur** (autoriser l'origine) ou via un **proxy** de votre serveur.
- Les requêtes « non simples » déclenchent d'abord une requête de **pré-vérification** `OPTIONS`.

## 4. Stockage côté navigateur
| Technique | Capacité | Durée | Envoyé au serveur | Usage |
|---|---|---|---|---|
| **`localStorage`** | ≈ 5 Mo | permanent | non | préférences simples |
| **`sessionStorage`** | ≈ 5 Mo | onglet | non | état temporaire |
| **Cookies** | ≈ 4 Ko | configurable | **oui, à chaque requête** | session, authentification |
| **IndexedDB** | gros (centaines de Mo) | permanent | non | données structurées, hors-ligne |
| **Cache API / Service Worker** | gros | permanent | non | application hors-ligne (PWA) |

```js
localStorage.setItem("theme", "sombre");
localStorage.getItem("theme");              // "sombre" ou null
localStorage.removeItem("theme");

// Seules les CHAÎNES sont stockées : sérialiser
localStorage.setItem("taches", JSON.stringify(taches));
const taches = JSON.parse(localStorage.getItem("taches") ?? "[]");

addEventListener("storage", (e) => console.log("modifié par un autre onglet :", e.key));
```
**N'y mettez jamais de secret** (mot de passe, jeton de longue durée) : tout script de la page peut le lire (voir XSS, chapitre 10).

Cookies : les attributs qui comptent sont `HttpOnly` (invisible de JavaScript), `Secure` (HTTPS seulement), `SameSite=Lax|Strict` (protection CSRF). Ils se posent **côté serveur**.

## 5. Quelques API web utiles
| Besoin | API |
|---|---|
| Presse-papiers | `navigator.clipboard.writeText("…")` (contexte HTTPS) |
| Position | `navigator.geolocation.getCurrentPosition(…)` (permission) |
| Notifications | `Notification.requestPermission()` |
| Fichiers choisis par l'utilisateur | `<input type="file">` + `FileReader` / `file.text()` |
| Télécharger un fichier généré | `URL.createObjectURL(new Blob([texte]))` + `<a download>` |
| Dessin 2D | `<canvas>` + `getContext("2d")` |
| Son / micro / caméra | `Audio`, `getUserMedia` |
| Temps réel | `WebSocket`, `EventSource` (flux du serveur) |
| Tâche lourde en arrière-plan | **`Worker`** |
| Hors-ligne, notifications push | **Service Worker** |
| Lecture/écriture de fichiers locaux | File System Access API (selon navigateur) |

Exemples :
```js
// Télécharger un CSV généré
function telecharger(nom, texte) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([texte], { type: "text/csv" }));
    a.download = nom;
    a.click();
    URL.revokeObjectURL(a.href);
}

// WebSocket : temps réel
const ws = new WebSocket("wss://exemple.cg/temps-reel");
ws.addEventListener("message", (e) => console.log(JSON.parse(e.data)));
ws.addEventListener("open", () => ws.send(JSON.stringify({ salut: true })));
```

### Web Worker : ne pas geler la page
```js
// principal.js
const w = new Worker("calcul.js", { type: "module" });
w.postMessage({ n: 40 });
w.onmessage = (e) => console.log("résultat", e.data);

// calcul.js — ne voit pas le DOM !
self.onmessage = (e) => {
    const fib = (n) => (n < 2 ? n : fib(n - 1) + fib(n - 2));
    self.postMessage(fib(e.data.n));
};
```
Les données sont **copiées** (clonage structuré), pas partagées. Équivalent côté GNOME : un **sous-processus** (chapitre 13).

## 6. Routage et historique
```js
history.pushState({ page: 2 }, "", "/page/2");           // change l'adresse sans recharger
addEventListener("popstate", (e) => afficherPage(e.state));
new URLSearchParams(location.search).get("q");
```
Base des « applications monopage » (SPA).

## 7. Dates et internationalisation
`Intl.DateTimeFormat`, `Intl.NumberFormat`, `Intl.RelativeTimeFormat` formatent selon la langue de l'utilisateur (`navigator.language`) : ne pas fabriquer ses propres formats.

## 8. Modèle d'application type
```js
const api = {
    async lister()      { return charger("/api/taches"); },
    async ajouter(t)    { return envoyer("POST", "/api/taches", t); },
};
async function demarrer() {
    afficherChargement(true);
    try { etat.taches = await api.lister(); afficher(); }
    catch (e) { afficherErreur("Impossible de charger les tâches"); console.error(e); }
    finally { afficherChargement(false); }
}
```
Trois états à prévoir pour toute donnée réseau : **chargement**, **succès**, **erreur**.

## À retenir
- `fetch` + `await` ; **tester `reponse.ok`** ; JSON avec `JSON.stringify`/`.json()`.
- CORS se règle **côté serveur**, pas dans votre JavaScript.
- `localStorage` : chaînes seulement, **jamais de secrets** ; IndexedDB pour les gros volumes.
- Les calculs lourds vont dans un **Worker**.
- Toujours prévoir chargement / succès / erreur.

## Exercices
1. Affiche une liste d'éléments récupérés par `fetch` (API publique de ton choix) avec gestion des 3 états.
2. Mémorise le thème choisi dans `localStorage` et restaure-le au chargement.
3. Génère un fichier CSV téléchargeable à partir d'un tableau d'objets.
4. Déplace un calcul coûteux dans un `Worker` et mesure la fluidité de la page avant/après.
