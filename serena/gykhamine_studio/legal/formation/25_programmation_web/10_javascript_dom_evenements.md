# 10 — JavaScript : le DOM et les événements

Le **DOM** (Document Object Model) est la représentation de la page en arbre d'objets : JavaScript le lit et le modifie pour changer ce que voit l'utilisateur.

```
document
 └─ html
     ├─ head
     └─ body
         ├─ h1  "Titre"
         └─ ul
             ├─ li "A"
             └─ li "B"
```

## Sélectionner des éléments
```js
const titre = document.querySelector("h1");              // premier correspondant (sélecteur CSS)
const items = document.querySelectorAll(".item");        // NodeList de tous
const bouton = document.getElementById("valider");
const lignes = document.querySelectorAll("tbody tr");
items.forEach(el => console.log(el.textContent));
const tableau = [...items];                              // NodeList → tableau
titre.closest("section");                                // plus proche ancêtre
titre.parentElement; titre.children; titre.nextElementSibling;
```

## Lire et modifier le contenu
```js
titre.textContent = "Nouveau titre";          // texte brut : SÛR
titre.innerHTML = "<em>Titre</em>";           // interprète le HTML : DANGER si la donnée vient d'un utilisateur (XSS)
input.value;                                  // valeur d'un champ
img.src = "photo.jpg";
lien.setAttribute("href", "/accueil");
lien.getAttribute("href");
bouton.disabled = true;
bouton.dataset.produit;                       // lit data-produit="…"
```
> Pour insérer du texte venant de l'utilisateur ou d'une API, utiliser **`textContent`**, jamais `innerHTML` (README 14).

## Classes et styles
```js
carte.classList.add("active");
carte.classList.remove("cachee");
carte.classList.toggle("ouverte");            // ajoute si absent, retire si présent
carte.classList.contains("active");
carte.style.backgroundColor = "gold";         // style en ligne (préférer les classes)
carte.style.setProperty("--couleur", "tomato"); // variable CSS
```

## Créer, ajouter, supprimer
```js
const li = document.createElement("li");
li.textContent = "Nouvelle tâche";
li.classList.add("tache");
document.querySelector("ul").append(li);       // à la fin (aussi prepend, before, after)
li.remove();

// plusieurs éléments à la fois
const fragment = document.createDocumentFragment();
["a", "b", "c"].forEach(t => {
  const el = document.createElement("li");
  el.textContent = t;
  fragment.append(el);
});
liste.append(fragment);

// à partir d'un gabarit HTML
const modele = document.querySelector("#modele-carte");
const clone = modele.content.cloneNode(true);   // <template id="modele-carte">…</template>
```

## Événements
```js
bouton.addEventListener("click", (evenement) => {
  console.log("Cliqué", evenement.target);
});
```
Événements courants : `click`, `dblclick`, `input` (à chaque frappe), `change`, `submit`, `keydown` / `keyup`, `focus` / `blur`, `mouseover`, `scroll`, `resize`, `DOMContentLoaded`, `load`.

```js
document.addEventListener("DOMContentLoaded", () => { /* DOM prêt */ });
// avec <script defer>, c'est déjà le cas : pas besoin de cet écouteur

champ.addEventListener("input", e => compteur.textContent = e.target.value.length);
document.addEventListener("keydown", e => { if (e.key === "Escape") fermerModale(); });
```

### Formulaire
```js
const form = document.querySelector("#inscription");
form.addEventListener("submit", (e) => {
  e.preventDefault();                       // empêche l'envoi/rechargement par défaut
  const donnees = new FormData(form);
  const objet = Object.fromEntries(donnees);   // { nom: "…", email: "…" }
  console.log(objet);
});
```

### Propagation et délégation
Un événement **remonte** (bubbling) des éléments enfants aux parents. On en profite pour écouter **sur le parent** (délégation) : un seul écouteur pour toute une liste, y compris pour les éléments ajoutés plus tard.
```js
document.querySelector("#liste").addEventListener("click", (e) => {
  const bouton = e.target.closest("button.supprimer");
  if (!bouton) return;
  bouton.closest("li").remove();
});
```
`e.stopPropagation()` arrête la remontée ; `e.preventDefault()` annule l'action par défaut.

## Minuteries
```js
const id = setTimeout(() => console.log("dans 2 s"), 2000);
clearTimeout(id);
const horloge = setInterval(() => { heure.textContent = new Date().toLocaleTimeString("fr-FR"); }, 1000);
clearInterval(horloge);
requestAnimationFrame(animer);              // animations fluides, synchronisées avec l'écran
```

## Stockage dans le navigateur
```js
localStorage.setItem("theme", "sombre");     // persiste après fermeture
localStorage.getItem("theme");               // "sombre" (ou null)
localStorage.removeItem("theme");
sessionStorage.setItem("etape", "2");        // jusqu'à la fermeture de l'onglet

// objets : sérialiser en JSON
localStorage.setItem("taches", JSON.stringify([{ id: 1, titre: "Réviser" }]));
const taches = JSON.parse(localStorage.getItem("taches") ?? "[]");
```
Limite d'environ 5 Mo ; ne **jamais** y stocker de mot de passe ni de donnée sensible.

## Exemple complet : liste de tâches
```html
<form id="form-tache">
  <label for="titre">Nouvelle tâche</label>
  <input id="titre" required>
  <button>Ajouter</button>
</form>
<ul id="liste"></ul>
```
```js
const form = document.querySelector("#form-tache");
const liste = document.querySelector("#liste");
let taches = JSON.parse(localStorage.getItem("taches") ?? "[]");

function afficher() {
  liste.replaceChildren();                       // vide la liste
  taches.forEach((t, i) => {
    const li = document.createElement("li");
    li.textContent = t + " ";
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = "Supprimer";
    b.dataset.index = i;
    li.append(b);
    liste.append(li);
  });
  localStorage.setItem("taches", JSON.stringify(taches));
}

form.addEventListener("submit", (e) => {
  e.preventDefault();
  const titre = form.titre.value.trim();
  if (!titre) return;
  taches.push(titre);
  form.reset();
  afficher();
});

liste.addEventListener("click", (e) => {
  if (e.target.matches("button[data-index]")) {
    taches.splice(Number(e.target.dataset.index), 1);
    afficher();
  }
});

afficher();
```

## Erreurs fréquentes
| Erreur | Correction |
|---|---|
| `Cannot read properties of null` | le script s'exécute avant le HTML : `defer` ; sélecteur faux |
| `innerHTML` avec une donnée utilisateur | `textContent` ou échapper (XSS) |
| Oublier `preventDefault()` sur `submit` | la page se recharge |
| Un écouteur par élément dans une grosse liste | délégation d'événements |
| Écouter `click` sur un `div` | utiliser `<button>` (clavier, accessibilité) |
| `onclick="f()"` partout dans le HTML | `addEventListener` dans le JS |

## Exercices
1. Bouton de bascule clair/sombre avec `classList.toggle` et mémorisation dans `localStorage`.
2. Compteur de caractères sous un `<textarea>`.
3. Ajoute à la liste de tâches : cocher une tâche, filtrer (toutes / faites / à faire).
