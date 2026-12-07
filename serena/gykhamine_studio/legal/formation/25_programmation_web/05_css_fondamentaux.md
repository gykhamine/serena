# 05 — CSS : fondamentaux (sélecteurs, cascade, unités, couleurs)

## Brancher le CSS
```html
<link rel="stylesheet" href="style.css">        <!-- recommandé : fichier externe -->
<style> p { color: navy; } </style>             <!-- balise style dans le head -->
<p style="color: navy;">…</p>                   <!-- style en ligne : à éviter -->
```

## Syntaxe
```css
sélecteur {
  propriété: valeur;
  autre-propriete: valeur;
}
/* commentaire */
```

## Sélecteurs
| Sélecteur | Exemple | Cible |
|---|---|---|
| Élément | `p` | tous les `<p>` |
| Classe | `.carte` | `class="carte"` |
| Identifiant | `#entete` | `id="entete"` |
| Universel | `*` | tout |
| Groupe | `h1, h2, h3` | plusieurs sélecteurs |
| Descendant | `nav a` | `a` n'importe où dans `nav` |
| Enfant direct | `ul > li` | `li` enfant direct de `ul` |
| Frère adjacent | `h2 + p` | `p` juste après `h2` |
| Frères suivants | `h2 ~ p` | tous les `p` après `h2` |
| Attribut | `input[type="email"]` | selon un attribut |
| | `a[href^="https"]` / `[href$=".pdf"]` / `[href*="exemple"]` | commence / finit / contient |
| Combiné | `p.intro` | `<p class="intro">` |

### Pseudo-classes (état)
```css
a:hover { text-decoration: underline; }
button:focus-visible { outline: 3px solid royalblue; }
input:checked + label { font-weight: bold; }
li:first-child, li:last-child { margin: 0; }
li:nth-child(odd) { background: #f4f4f4; }
li:nth-child(3n+1) { color: crimson; }
input:disabled { opacity: .5; }
p:not(.note) { color: #222; }
.carte:has(img) { padding: 0; }          /* le parent qui contient une image */
:is(h1, h2, h3):hover { color: teal; }   /* regroupement */
```

### Pseudo-éléments
```css
p::first-line { font-weight: bold; }
p::first-letter { font-size: 2em; }
.citation::before { content: "« "; }
.citation::after  { content: " »"; }
::selection { background: gold; }
::placeholder { color: #888; }
```

## La cascade et la spécificité
Quand plusieurs règles visent le même élément, le navigateur choisit selon :
1. **l'importance** (`!important` — à éviter) ;
2. **la spécificité** du sélecteur ;
3. **l'ordre** : à spécificité égale, la **dernière** règle gagne.

Spécificité (du plus fort au plus faible) : **style en ligne** > **id** (`#x`) > **classe / attribut / pseudo-classe** (`.x`, `[a]`, `:hover`) > **élément** (`p`).
```css
p            { color: black; }   /* (0,0,1) */
.intro       { color: blue; }    /* (0,1,0) */
p.intro      { color: green; }   /* (0,1,1) */
#haut .intro { color: red; }     /* (1,1,0) */  ← gagne
```
`:where()` a une spécificité nulle (pratique pour des styles de base facilement écrasables).

### Couches (`@layer`)
```css
@layer reset, base, composants, utilitaires;   /* ordre = priorité croissante */
@layer base { a { color: royalblue; } }
```
Une couche déclarée plus tard l'emporte sur les précédentes, quelle que soit la spécificité.

## Héritage
Certaines propriétés **se transmettent** aux enfants (`color`, `font-*`, `line-height`, `text-align`, `visibility`), d'autres non (`margin`, `padding`, `border`, `background`).
```css
a { color: inherit; }      /* reprend la valeur du parent */
div { border: initial; }   /* valeur par défaut du CSS */
div { all: unset; }        /* réinitialise tout */
```

## Unités
| Unité | Nature | Usage |
|---|---|---|
| `px` | absolue | bordures fines, ombres |
| `%` | relative au parent | largeurs fluides |
| `em` | relative à la taille de police de l'élément | marges proportionnelles au texte |
| `rem` | relative à la police de `<html>` (16 px par défaut) | **tailles de police, espacements** |
| `vw`, `vh` | 1 % de la largeur / hauteur de la fenêtre | sections plein écran |
| `dvh`, `svh` | hauteur de fenêtre dynamique / petite (mobiles) | plein écran mobile |
| `ch` | largeur du caractère « 0 » | largeur de lecture : `max-width: 65ch` |
| `fr` | fraction d'espace (Grid) | grilles |

```css
html { font-size: 100%; }            /* respecte le réglage de l'utilisateur */
h1   { font-size: 2.5rem; }
.contenu { max-width: 65ch; margin-inline: auto; }
.titre { font-size: clamp(1.5rem, 4vw, 3rem); }   /* min, idéal, max */
.calc { width: calc(100% - 2rem); }
```

## Couleurs
```css
color: red;                       /* nom */
color: #1a73e8;                   /* hexadécimal */
color: #1a73e880;                 /* + transparence */
color: rgb(26 115 232);
color: rgb(26 115 232 / 50%);
color: hsl(217 80% 51%);          /* teinte, saturation, luminosité : pratique pour décliner */
color: oklch(60% 0.15 250);       /* moderne : luminosité perçue uniforme */
background: linear-gradient(135deg, #667eea, #764ba2);
opacity: .8;
```

## Propriétés courantes
```css
body {
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  font-size: 1rem;
  line-height: 1.6;
  color: #222;
  background: #fff;
}
a { color: #0b57d0; text-decoration: none; }
a:hover { text-decoration: underline; }
```

## Organisation du code
- Remise à zéro minimale :
```css
*, *::before, *::after { box-sizing: border-box; }
body { margin: 0; }
img, video { max-width: 100%; height: auto; display: block; }
```
- Nommer par **rôle** (`.carte`, `.bouton-principal`), pas par apparence (`.rouge-gras`).
- Commencer par des règles générales, puis spécifiques ; éviter les sélecteurs très profonds (`.a .b .c .d`).

## Erreurs fréquentes
| Erreur | Correction |
|---|---|
| Surutiliser `!important` | réduire la spécificité, `@layer` |
| Utiliser `id` pour le style | classes |
| Tailles de police en `px` partout | `rem` |
| Oublier l'accolade ou le `;` | validation, éditeur |
| Contraste insuffisant | vérifier les ratios (DevTools) |

## Exercices
1. Stylise une page : police, couleurs, liens, titres, avec des variables de teinte en `hsl`.
2. Résous un conflit : trois règles sur le même élément ; prédis la gagnante puis vérifie dans DevTools.
3. Utilise `:nth-child`, `:not`, `::before` pour décorer une liste.
