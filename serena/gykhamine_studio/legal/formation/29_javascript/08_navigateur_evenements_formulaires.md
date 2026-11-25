# 08 — Côté navigateur : événements et formulaires

Un navigateur **attend** : l'utilisateur clique, tape, fait défiler. Chaque action produit un **événement** auquel on **abonne** une fonction. C'est le même modèle que les signaux de GNOME (chapitres 11 et 12).

## 1. S'abonner à un événement
```js
const bouton = document.querySelector("#ajout");

function auClic(evenement) {
    console.log("cliqué", evenement.type, evenement.target);
}
bouton.addEventListener("click", auClic);
bouton.removeEventListener("click", auClic);      // possible car on a gardé la référence

bouton.addEventListener("click", () => {}, { once: true });      // une seule fois
bouton.addEventListener("scroll", () => {}, { passive: true });  // promet de ne pas bloquer le défilement
```
Pour retirer **plusieurs** écouteurs d'un coup :
```js
const ctrl = new AbortController();
bouton.addEventListener("click", f1, { signal: ctrl.signal });
fenetre.addEventListener("resize", f2, { signal: ctrl.signal });
ctrl.abort();                                     // retire TOUS les écouteurs liés à ce signal
```
À préférer à `onclick = …` qui n'accepte qu'**un** gestionnaire.

## 2. L'objet événement
| Propriété | Sens |
|---|---|
| `type` | `"click"`, `"keydown"`… |
| `target` | l'élément **d'origine** (le plus profond cliqué) |
| `currentTarget` | l'élément **auquel l'écouteur est attaché** |
| `preventDefault()` | annule le comportement par défaut (suivre un lien, envoyer un formulaire) |
| `stopPropagation()` | empêche la remontée aux parents |
| `clientX`, `clientY` | position de la souris |
| `key`, `code`, `ctrlKey`, `shiftKey` | clavier |
| `isTrusted` | `true` si produit par l'utilisateur réel |

## 3. Les familles d'événements
| Famille | Événements courants |
|---|---|
| Souris | `click`, `dblclick`, `contextmenu`, `mousedown`, `mouseup`, `mousemove`, `mouseenter`, `mouseleave` |
| Pointeur (souris + tactile + stylet) | `pointerdown`, `pointermove`, `pointerup` — **à préférer** |
| Clavier | `keydown`, `keyup` (éviter `keypress`) |
| Formulaire | `input`, `change`, `submit`, `reset`, `focus`, `blur` |
| Page | `DOMContentLoaded`, `load`, `beforeunload`, `visibilitychange`, `online`, `offline` |
| Défilement / taille | `scroll`, `resize` |
| Glisser-déposer | `dragstart`, `dragover`, `drop` |
| Média | `play`, `pause`, `ended`, `timeupdate` |

## 4. Propagation : capture, cible, bulle
Un clic sur `<button>` dans `<div>` dans `<body>` parcourt l'arbre en **trois phases** :
```
1. CAPTURE : window → document → body → div          (descend)
2. CIBLE   : button
3. BULLE   : button → div → body → document → window (remonte)
```
Par défaut, `addEventListener` écoute la **bulle**. Pour la capture : `{ capture: true }`.

## 5. La délégation d'événements
Au lieu de 1000 écouteurs (un par ligne), **un seul sur le parent**, qui regarde `event.target`.
```js
document.querySelector("#liste").addEventListener("click", (e) => {
    const bouton = e.target.closest("button[data-action]");
    if (!bouton || !e.currentTarget.contains(bouton)) return;
    const ligne = bouton.closest("li");
    if (bouton.dataset.action === "supprimer") ligne.remove();
    if (bouton.dataset.action === "terminer") ligne.classList.toggle("fait");
});
```
Avantages : fonctionne pour les éléments **ajoutés plus tard**, moins de mémoire, un seul endroit à nettoyer.

## 6. Le clavier
```js
document.addEventListener("keydown", (e) => {
    if (e.ctrlKey && e.key === "s") {
        e.preventDefault();                 // empêche « Enregistrer la page »
        sauvegarder();
    }
    if (e.key === "Escape") fermerMenu();
});
```
`e.key` = le caractère (`"a"`, `"Enter"`) ; `e.code` = la touche **physique** (`"KeyA"`), indépendante de la disposition AZERTY/QWERTY : utiliser `code` pour les jeux, `key` pour les raccourcis.

## 7. Les formulaires
```html
<form id="inscription" novalidate>
  <label>Nom <input name="nom" required minlength="2"></label>
  <label>Courriel <input name="courriel" type="email" required></label>
  <label>Pays <select name="pays"><option>Congo</option><option>France</option></select></label>
  <label><input type="checkbox" name="cgu" required> J'accepte</label>
  <button>Envoyer</button>
</form>
<p id="erreur" role="alert"></p>
```
```js
const form = document.querySelector("#inscription");

form.addEventListener("submit", (e) => {
    e.preventDefault();                                   // on gère nous-mêmes
    const donnees = new FormData(form);
    const objet = Object.fromEntries(donnees);            // { nom: "…", courriel: "…" }

    if (!form.checkValidity()) {                          // règles HTML (required, type…)
        document.querySelector("#erreur").textContent = "Formulaire incomplet";
        form.reportValidity();                            // bulles natives du navigateur
        return;
    }
    envoyer(objet);
});

form.elements.nom.addEventListener("input", (e) => {      // à chaque frappe
    e.target.setCustomValidity(e.target.value.length < 2 ? "Trop court" : "");
});
```
| Événement | Quand |
|---|---|
| `input` | à **chaque** modification (frappe, coller) |
| `change` | quand la valeur est **validée** (perte de focus, choix) |
| `submit` | envoi du formulaire (Entrée ou bouton) |

**Validation** : celle du navigateur est un **confort** ; **le serveur doit revalider** (chapitre 10).

## 8. Anti-rebond et limitation
Un événement comme `input`, `scroll` ou `resize` peut arriver **des dizaines de fois par seconde**.
```js
function debounce(f, ms) {                    // attend que l'activité s'arrête
    let id;
    return (...args) => { clearTimeout(id); id = setTimeout(() => f(...args), ms); };
}
function throttle(f, ms) {                    // au plus une fois par ms
    let dernier = 0;
    return (...args) => { const t = Date.now(); if (t - dernier >= ms) { dernier = t; f(...args); } };
}
recherche.addEventListener("input", debounce((e) => chercher(e.target.value), 300));
window.addEventListener("scroll", throttle(majBarre, 100), { passive: true });
```

## 9. Événements personnalisés
```js
const evt = new CustomEvent("tache:ajoutee", { detail: { id: 7 }, bubbles: true });
liste.dispatchEvent(evt);
document.addEventListener("tache:ajoutee", (e) => console.log(e.detail.id));
```
Permet de **découpler** les composants : l'un « annonce », les autres « écoutent ». C'est le modèle des signaux GObject.

Pour son propre objet (sans DOM) : `class Radio extends EventTarget { … this.dispatchEvent(new Event("x")) }`.

## 10. Glisser-déposer minimal
```js
zone.addEventListener("dragover", (e) => e.preventDefault());      // autorise le dépôt
zone.addEventListener("drop", (e) => {
    e.preventDefault();
    for (const fichier of e.dataTransfer.files) console.log(fichier.name, fichier.size);
});
```

## 11. Pièges
| Piège | Remède |
|---|---|
| Écouteur ajouté plusieurs fois (à chaque rendu) | ajouter **une seule fois**, ou déléguer |
| `removeEventListener` sans la **même** fonction | garder la référence, ou `AbortController` |
| `this` perdu dans un gestionnaire de méthode | flèche ou `bind` (chapitre 04) |
| Gestionnaire lourd sur `scroll`/`mousemove` | `throttle`, `passive`, `requestAnimationFrame` |
| Oublier `preventDefault()` sur `submit` | la page se recharge |
| Fuite mémoire : écouteurs sur des éléments supprimés | retirer ou déléguer |

## À retenir
- `addEventListener` + objet événement ; **capture → cible → bulle**.
- **Délégation** : un écouteur sur le parent, `closest()` sur la cible.
- Formulaires : `submit` + `preventDefault` + `FormData` ; **le serveur revalide toujours**.
- `debounce` et `throttle` pour les événements fréquents ; `CustomEvent` pour découpler.

## Exercices
1. Écris un menu déroulant fermé par `Échap` et par un clic à l'extérieur.
2. Rends une liste triable par glisser-déposer.
3. Fais une recherche en direct avec `debounce` de 300 ms.
4. Écris un formulaire d'inscription avec messages d'erreur par champ, sans alerte.
