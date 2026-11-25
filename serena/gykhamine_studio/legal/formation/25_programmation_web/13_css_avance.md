# 13 — CSS avancé : variables, transitions, animations, architecture

## Variables CSS (propriétés personnalisées)
```css
:root {
  --couleur-principale: #0b57d0;
  --couleur-texte: #1f1f1f;
  --fond: #ffffff;
  --espace: 1rem;
  --rayon: 12px;
}
.bouton {
  background: var(--couleur-principale);
  padding: calc(var(--espace) / 2) var(--espace);
  border-radius: var(--rayon);
  color: var(--texte-bouton, white);          /* valeur de secours */
}
```
- Elles **s'héritent** et peuvent être redéfinies dans un contexte précis (thème, composant) ; elles se modifient en JS : `el.style.setProperty("--couleur-principale", "tomato")`.

### Thème clair / sombre
```css
:root { color-scheme: light dark; --fond: #fff; --texte: #1f1f1f; }
@media (prefers-color-scheme: dark) { :root { --fond: #121212; --texte: #eaeaea; } }
:root[data-theme="dark"]  { --fond: #121212; --texte: #eaeaea; }   /* choix manuel prioritaire */
:root[data-theme="light"] { --fond: #fff;    --texte: #1f1f1f; }
body { background: var(--fond); color: var(--texte); }
```
```js
document.documentElement.dataset.theme = "dark";
```

## Transformations
```css
.carte:hover { transform: translateY(-4px) scale(1.03) rotate(1deg); }
.centre { transform: translate(-50%, -50%); }     /* avec top:50%; left:50% */
transform-origin: top left;
perspective: 800px;  transform: rotateY(25deg);   /* 3D */
```
`transform` et `opacity` sont les propriétés **les plus performantes** à animer (traitées par le GPU, sans recalcul de mise en page).

## Transitions
```css
.bouton {
  background: #0b57d0;
  transition: background-color .25s ease, transform .25s ease;
}
.bouton:hover { background: #0842a0; transform: translateY(-2px); }
```
`transition: <propriété> <durée> <fonction> <délai>`. Fonctions : `ease`, `linear`, `ease-in-out`, `cubic-bezier(…)`.

## Animations
```css
@keyframes apparition {
  from { opacity: 0; transform: translateY(12px); }
  to   { opacity: 1; transform: translateY(0); }
}
.carte { animation: apparition .5s ease-out both; }

@keyframes tourner { to { transform: rotate(360deg); } }
.spinner {
  width: 32px; height: 32px;
  border: 4px solid #ddd; border-top-color: #0b57d0; border-radius: 50%;
  animation: tourner 1s linear infinite;
}
```
Propriétés : `animation-name`, `-duration`, `-timing-function`, `-delay`, `-iteration-count` (`infinite`), `-direction` (`alternate`), `-fill-mode` (`both`), `-play-state`.

**Respecter les préférences** (accessibilité, étourdissements, vestibulaire) :
```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: .01ms !important; animation-iteration-count: 1 !important; transition-duration: .01ms !important; scroll-behavior: auto !important; }
}
```

## Défilement et ancrage
```css
html { scroll-behavior: smooth; }
.section { scroll-margin-top: 4rem; }           /* évite que l'en-tête sticky cache le titre */
.carrousel { display: flex; overflow-x: auto; scroll-snap-type: x mandatory; gap: 1rem; }
.carrousel > * { flex: 0 0 80%; scroll-snap-align: start; }
```

## Mise en page avancée
```css
.centre { margin-inline: auto; width: min(100% - 2rem, 70rem); }    /* conteneur fluide centré */
.titre { font-size: clamp(1.75rem, 1rem + 3vw, 3.5rem); }
.carte-img { aspect-ratio: 4 / 3; object-fit: cover; }
.grille { display: grid; grid-template-columns: subgrid; }          /* aligne sur la grille parente */
.pile > * + * { margin-block-start: 1rem; }                         /* « lobotomized owl » */
```
- **Propriétés logiques** (`margin-inline`, `padding-block`, `inset-inline-start`) : s'adaptent aux langues écrites de droite à gauche.
- **Imbrication native** :
```css
.carte {
  padding: 1rem;
  & h2 { margin: 0; }
  &:hover { box-shadow: 0 6px 20px rgb(0 0 0 / .15); }
  @media (min-width: 700px) { display: flex; }
}
```

## Filtres, masques, formes
```css
img { filter: grayscale(1) contrast(1.1); }
.verre { backdrop-filter: blur(10px); background: rgb(255 255 255 / .4); }
.rond { clip-path: circle(50%); }
.bulle { shape-outside: circle(); float: left; }
mix-blend-mode: multiply;
```

## Architecture et méthodologie
### Nommage BEM (Block__Element--Modifier)
```html
<article class="carte carte--vedette">
  <h2 class="carte__titre">Titre</h2>
  <a class="carte__lien" href="#">Lire</a>
</article>
```
```css
.carte { … }
.carte__titre { … }
.carte--vedette { border: 2px solid gold; }
```
Avantage : **faible spécificité**, pas de collisions, intention claire.

### Organisation d'une feuille de style
1. Variables et réinitialisation (`@layer reset`).
2. Styles de base (éléments : `body`, `a`, `h1`…).
3. Mise en page (conteneurs, grilles).
4. Composants (`.carte`, `.bouton`, `.nav`).
5. Utilitaires (`.cache`, `.centre-texte`).
6. États et variantes responsive.

Pour de gros projets : plusieurs fichiers (un par composant) et un outil de build (README 15), ou un préprocesseur comme **Sass** (variables, imbrication, mixins, `@use`) ; une partie de ces besoins est aujourd'hui couverte par le CSS natif.

### Frameworks CSS
- **Bootstrap** : composants prêts à l'emploi (grille, boutons, modales), personnalisable via variables.
- **Tailwind CSS** : classes utilitaires (`flex gap-4 p-4`) directement dans le HTML.
- Un framework n'enlève pas le besoin de **comprendre le CSS** : les bases (README 05–07) restent indispensables.

## Débogage CSS
- DevTools → onglet **Éléments / Styles** : voir les règles appliquées, barrées, la spécificité, le **modèle de boîte**.
- Bascule des états `:hover`, `:focus` ; inspecteur **Grid/Flex** ; onglet **Animations**.
- Astuce : `* { outline: 1px solid red; }` pour visualiser les boîtes.

## Performance CSS
- Animer `transform`/`opacity` plutôt que `width`, `top`, `margin` (déclenchent la remise en page).
- Éviter les sélecteurs trop complexes ; minifier le CSS en production.
- `content-visibility: auto` pour différer le rendu des sections hors écran.
- Charger les polices avec `font-display: swap` et limiter le nombre de graisses.

## Erreurs fréquentes
| Erreur | Correction |
|---|---|
| Animer `width`/`height`/`top` | `transform` |
| Ignorer `prefers-reduced-motion` | media query dédiée |
| Variables non définies (`var(--x)` sans repli) | valeur de secours |
| Sélecteurs ultra-spécifiques | BEM, `@layer` |
| Couleurs en dur partout | variables |
| Thème sombre avec fonds/ombres codés en dur | tout passer par des variables |

## Exercices
1. Implémente un bouton de bascule de thème (clair/sombre) basé sur des variables CSS et `data-theme`.
2. Une carte qui se soulève au survol (transition) et apparaît en fondu (animation), avec respect de `prefers-reduced-motion`.
3. Un carrousel horizontal avec `scroll-snap`.
