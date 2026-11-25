# 07 — CSS : Flexbox, Grid et design responsive

## Flexbox : mise en page sur **un axe**
```css
.barre {
  display: flex;
  flex-direction: row;          /* row | row-reverse | column | column-reverse */
  justify-content: space-between; /* axe principal : flex-start | center | flex-end | space-around | space-evenly */
  align-items: center;          /* axe secondaire : stretch | flex-start | center | flex-end | baseline */
  flex-wrap: wrap;              /* autorise le retour à la ligne */
  gap: 1rem;                    /* espace entre items */
}
```
Sur les **items** :
```css
.item   { flex: 1; }                     /* partage l'espace disponible */
.fixe   { flex: 0 0 200px; }             /* ne grandit pas, ne rétrécit pas, base 200px */
.droite { margin-left: auto; }           /* pousse l'item à droite */
.centre { align-self: center; }
.ordre  { order: -1; }                   /* change l'ordre visuel (attention à l'accessibilité) */
```
`flex: <grow> <shrink> <basis>`. Cas classiques :

```css
/* centrer parfaitement */
.centre-tout { display: flex; justify-content: center; align-items: center; min-height: 100dvh; }

/* pied de page collé en bas */
body { display: flex; flex-direction: column; min-height: 100dvh; }
main { flex: 1; }

/* menu : logo à gauche, liens à droite */
.nav { display: flex; align-items: center; gap: 1rem; }
.nav .logo { margin-right: auto; }
```

## Grid : mise en page sur **deux axes**
```css
.galerie {
  display: grid;
  grid-template-columns: repeat(3, 1fr);     /* 3 colonnes égales */
  grid-template-rows: auto;
  gap: 1rem;
}

/* colonnes qui s'adaptent automatiquement, sans media query */
.cartes {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 1.5rem;
}
```
Placer les éléments :
```css
.grande { grid-column: span 2; }             /* occupe 2 colonnes */
.titre  { grid-column: 1 / -1; }             /* de la première à la dernière ligne de grille */
```
Zones nommées :
```css
.page {
  display: grid;
  grid-template-columns: 220px 1fr;
  grid-template-areas:
    "entete entete"
    "menu   contenu"
    "pied   pied";
  min-height: 100dvh;
  gap: 1rem;
}
.entete  { grid-area: entete; }
.menu    { grid-area: menu; }
.contenu { grid-area: contenu; }
.pied    { grid-area: pied; }
```
Alignement : `justify-items`, `align-items`, `place-items: center`, `place-content: center`.

### Flexbox ou Grid ?
| Besoin | Outil |
|---|---|
| ligne ou colonne d'éléments (menu, boutons, carte interne) | Flexbox |
| mise en page globale, galerie, tableau de bord | Grid |
| centrer un élément | l'un ou l'autre (`place-items: center` en Grid) |
Les deux se combinent : Grid pour la page, Flexbox dans les composants.

## Responsive design
### Les trois piliers
1. `<meta name="viewport" content="width=device-width, initial-scale=1">`
2. **Mise en page fluide** (`%`, `fr`, `minmax`, `clamp`, `max-width`).
3. **Media queries** pour ajuster aux points de rupture.

### Approche « mobile first »
On écrit d'abord le style mobile, puis on ajoute pour les écrans plus grands (`min-width`).
```css
.cartes { display: grid; grid-template-columns: 1fr; gap: 1rem; }

@media (min-width: 640px)  { .cartes { grid-template-columns: repeat(2, 1fr); } }
@media (min-width: 1024px) { .cartes { grid-template-columns: repeat(4, 1fr); } }
```
Repères usuels : 480 / 640 / 768 / 1024 / 1280 px. Choisir selon le **contenu** (là où la mise en page casse), pas selon les appareils.

### Préférences de l'utilisateur
```css
@media (prefers-color-scheme: dark)   { :root { --fond: #111; --texte: #eee; } }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
@media (hover: none) { .menu li:hover > ul { display: none; } }   /* écrans tactiles */
@media print { nav, footer { display: none; } }
```

### Images et médias adaptatifs
```html
<img src="photo-800.jpg"
     srcset="photo-400.jpg 400w, photo-800.jpg 800w, photo-1600.jpg 1600w"
     sizes="(min-width: 1024px) 33vw, 100vw"
     alt="Paysage" width="800" height="533">
```
```css
img { max-width: 100%; height: auto; }
.video { aspect-ratio: 16 / 9; width: 100%; }
```

### Menu responsive minimal
```html
<nav class="nav">
  <a class="logo" href="/">Mon site</a>
  <ul class="liens">
    <li><a href="/">Accueil</a></li><li><a href="/blog/">Blog</a></li>
  </ul>
</nav>
```
```css
.nav { display: flex; flex-wrap: wrap; align-items: center; gap: 1rem; }
.liens { display: flex; flex-wrap: wrap; gap: 1rem; list-style: none; margin: 0 0 0 auto; padding: 0; }
@media (max-width: 600px) {
  .liens { flex-direction: column; width: 100%; margin: 0; }
}
```

## Requêtes de conteneur
Le composant s'adapte à **la taille de son conteneur**, pas de la fenêtre :
```css
.zone { container-type: inline-size; }
@container (min-width: 500px) {
  .carte { display: flex; gap: 1rem; }
}
```

## Erreurs fréquentes
| Erreur | Correction |
|---|---|
| Oublier la balise `viewport` | l'ajouter dans le `<head>` |
| Largeurs fixes en `px` | `%`, `fr`, `max-width` |
| Flex qui déborde | `flex-wrap`, `min-width: 0` sur l'item |
| `height: 100vh` coupé sur mobile | `100dvh` |
| Tester seulement sur ordinateur | mode appareil des DevTools + vrai téléphone |

## Exercices
1. Galerie `auto-fit` de 12 images qui passe de 1 à 4 colonnes sans media query.
2. Mise en page « en-tête / menu / contenu / pied » avec `grid-template-areas`, menu en haut sur mobile.
3. Barre de navigation Flexbox avec logo à gauche et liens à droite, repliée sur mobile.
