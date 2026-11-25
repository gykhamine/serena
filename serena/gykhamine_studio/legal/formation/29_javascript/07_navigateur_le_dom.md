# 07 — Côté navigateur : le DOM

À partir d'ici, le cours se sépare : chapitres **07 à 10** pour le **navigateur**, **11 à 13** pour **GNOME**. Les chapitres 01 à 06 sont acquis.

## 1. Où mettre le JavaScript
```html
<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <title>Ma page</title>
  <script type="module" src="app.js"></script>   <!-- module : différé automatiquement, mode strict -->
</head>
<body>
  <h1 id="titre">Bonjour</h1>
  <ul id="liste"></ul>
  <button id="ajout">Ajouter</button>
</body>
</html>
```
| Façon | Comportement |
|---|---|
| `<script type="module" src="…">` | **recommandée** : chargé sans bloquer la page, exécuté après l'analyse du HTML |
| `<script defer src="…">` | idem, sans les modules |
| `<script src="…">` (sans rien) | **bloque** l'analyse de la page : à éviter dans `<head>` |
| `onclick="…"` dans le HTML | à éviter (mélange, sécurité) |

## 2. Le DOM : la page vue comme un arbre
Le navigateur transforme le HTML en un **arbre d'objets** : le **DOM** (*Document Object Model*). JavaScript lit et modifie cet arbre ; le navigateur **redessine**.
```
document
 └─ html
     ├─ head ─ title
     └─ body
         ├─ h1#titre
         ├─ ul#liste
         └─ button#ajout
```
| Objet global | Rôle |
|---|---|
| `window` | la fenêtre ; porte aussi les globales (`window.location`) |
| `document` | la page (racine du DOM) |
| `document.body`, `document.head` | accès rapides |
| `location` | l'adresse (`location.href`, `location.search`) |
| `navigator` | infos navigateur (`navigator.language`, `navigator.clipboard`) |
| `history` | historique de navigation |

Types de nœuds : **éléments** (`<p>`), **texte**, **commentaires**, **attributs**.

## 3. Sélectionner des éléments
```js
document.getElementById("titre");               // un élément par id
document.querySelector(".carte");               // le PREMIER qui correspond au sélecteur CSS
document.querySelectorAll("ul li");             // TOUS (NodeList) — convertir : [...nodeList]
element.querySelector("a");                     // recherche dans un sous-arbre
element.closest(".carte");                      // l'ancêtre le plus proche qui correspond
element.matches(".actif");                      // true/false
```
`querySelector` renvoie `null` si rien n'est trouvé : **tester** avant d'utiliser.
```js
const liste = document.querySelector("#liste");
if (!liste) throw new Error("#liste introuvable");
```

## 4. Lire et modifier le contenu
```js
const titre = document.querySelector("#titre");
titre.textContent = "Nouveau titre";        // TEXTE brut : sûr
titre.innerHTML = "<em>Titre</em>";          // HTML interprété : DANGEREUX avec des données externes (chap. 10)
titre.value;                                  // champs de formulaire (input, textarea, select)
titre.dataset.id;                             // attribut data-id="…"
titre.getAttribute("href");  titre.setAttribute("href", "/x");  titre.removeAttribute("hidden");
titre.hidden = true;                          // propriété booléenne
```

### Les classes et styles
```js
element.classList.add("actif");
element.classList.remove("actif");
element.classList.toggle("ouvert");          // ajoute/retire
element.classList.contains("actif");
element.style.color = "red";                 // style en ligne ; préférer les classes CSS
element.style.setProperty("--theme", "dark");// variable CSS
getComputedStyle(element).fontSize;          // valeur calculée
```
**Règle** : JavaScript **bascule des classes**, la présentation reste dans le **CSS**.

## 5. Créer, insérer, supprimer
```js
const li = document.createElement("li");
li.textContent = "Nouvel élément";
li.classList.add("item");
document.querySelector("#liste").append(li);          // à la fin
liste.prepend(li);                                     // au début
element.before(autre); element.after(autre);
element.replaceWith(nouveau);
li.remove();                                           // supprimer

liste.replaceChildren();                               // vider
liste.replaceChildren(...donnees.map(creerLigne));     // vider puis remplir en une opération

const modele = document.querySelector("#carte-modele");      // <template id="carte-modele">…</template>
const copie = modele.content.cloneNode(true);                // cloner un gabarit HTML
```
### Fabriquer proprement des éléments
```js
function el(balise, attrs = {}, ...enfants) {
    const e = document.createElement(balise);
    for (const [k, v] of Object.entries(attrs)) {
        if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
        else if (k === "class") e.className = v;
        else e.setAttribute(k, v);
    }
    e.append(...enfants);                   // chaînes → nœuds texte (sûr)
    return e;
}
liste.append(el("li", { class: "item" }, "Texte ", el("strong", {}, "important")));
```

## 6. Naviguer dans l'arbre
```js
el.parentElement;  el.children;  el.firstElementChild;  el.lastElementChild;
el.nextElementSibling;  el.previousElementSibling;
```
Préférer les versions **`…Element…`** (elles ignorent les nœuds de texte entre les balises).

## 7. Performance : modifier le DOM sans ralentir
Chaque modification peut déclencher un **recalcul** de la mise en page.
- **Grouper** : construire dans un `DocumentFragment` ou avec `replaceChildren(...)`, puis insérer **une fois**.
- **Ne pas alterner lectures et écritures** de dimensions (`offsetHeight`) dans une boucle.
- Animer avec **CSS** ou `requestAnimationFrame`, pas avec `setInterval`.
```js
const frag = document.createDocumentFragment();
for (const t of textes) frag.append(el("li", {}, t));
liste.append(frag);                          // un seul « reflow »

function animer(t) { /* mettre à jour la position */ requestAnimationFrame(animer); }
requestAnimationFrame(animer);               // synchronisé avec l'écran (≈ 60 fois/s)
```

## 8. Observateurs (réagir aux changements du DOM)
| Observateur | Détecte |
|---|---|
| `MutationObserver` | ajouts/retraits/attributs dans l'arbre |
| `IntersectionObserver` | un élément entre/sort de l'écran (chargement paresseux, défilement infini) |
| `ResizeObserver` | changement de taille d'un élément |

```js
const obs = new IntersectionObserver((entrees) => {
    for (const e of entrees) if (e.isIntersecting) { e.target.classList.add("visible"); obs.unobserve(e.target); }
});
document.querySelectorAll(".apparait").forEach((e) => obs.observe(e));
```

## 9. Exemple complet : liste de tâches
```js
const champ = document.querySelector("#nouvelle");
const liste = document.querySelector("#liste");
const taches = [];

function afficher() {
    liste.replaceChildren(...taches.map((t, i) =>
        el("li", { class: t.fait ? "fait" : "" },
            el("span", {}, t.texte),
            el("button", { onclick: () => { taches.splice(i, 1); afficher(); } }, "×"))));
}
document.querySelector("#ajout").addEventListener("click", () => {
    const texte = champ.value.trim();
    if (!texte) return;
    taches.push({ texte, fait: false });
    champ.value = "";
    afficher();
});
```
Principe d'architecture : **un tableau d'état** (`taches`), **une fonction `afficher()`** qui reconstruit la vue à partir de l'état. Les frameworks (React, Vue, Svelte) automatisent exactement ce schéma.

## À retenir
- Le DOM est un **arbre** ; `querySelector` pour trouver, `textContent`/`classList`/`dataset` pour modifier.
- `textContent` (sûr) plutôt que `innerHTML` (risqué).
- Créer avec `createElement`, insérer avec `append`, grouper les modifications.
- Architecture saine : **état** → **fonction d'affichage**.

## Exercices
1. Génère un tableau HTML à partir d'un tableau d'objets JavaScript.
2. Écris une fonction `basculerTheme()` qui bascule une classe `sombre` sur `<body>`.
3. Charge des images paresseusement avec `IntersectionObserver`.
4. Ajoute à la liste de tâches un compteur « restantes » mis à jour dans `afficher()`.
