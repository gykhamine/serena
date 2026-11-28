# 06 — CSS : modèle de boîte, texte, arrière-plans et positionnement

## Le modèle de boîte
Tout élément est une **boîte** : `content` → `padding` → `border` → `margin`.

```
┌───────────── margin ─────────────┐
│ ┌────────── border ───────────┐  │
│ │ ┌─────── padding ────────┐  │  │
│ │ │        contenu         │  │  │
│ │ └────────────────────────┘  │  │
│ └─────────────────────────────┘  │
└──────────────────────────────────┘
```
```css
*, *::before, *::after { box-sizing: border-box; }   /* width inclut padding + border */

.carte {
  width: 300px;
  padding: 1rem 1.5rem;            /* haut/bas  gauche/droite */
  border: 2px solid #ccc;
  border-radius: 12px;
  margin: 1rem auto;               /* centre horizontalement un bloc de largeur définie */
}
```
Raccourcis : `padding: 10px` (4 côtés) · `10px 20px` (vertical, horizontal) · `10px 20px 30px 40px` (haut, droite, bas, gauche). Propriétés logiques : `margin-inline`, `padding-block`.

- Les **marges verticales** de deux blocs adjacents peuvent **fusionner** (la plus grande l'emporte).
- `box-sizing: border-box` simplifie tous les calculs de largeur.

## Affichage (`display`)
```css
display: block;         /* pleine largeur, saute à la ligne */
display: inline;        /* dans le texte ; width/height ignorés */
display: inline-block;  /* en ligne mais accepte width/height */
display: none;          /* retiré du rendu (et de l'arbre d'accessibilité) */
display: flex;          /* README 07 */
display: grid;          /* README 07 */
visibility: hidden;     /* invisible mais garde la place */
```

## Dimensions
```css
width: 80%;  max-width: 1100px;  min-height: 100dvh;
aspect-ratio: 16 / 9;
object-fit: cover;          /* image qui remplit sa boîte sans déformation */
overflow: auto;             /* barre de défilement si ça déborde (hidden, scroll, clip) */
```

## Bordures, ombres, arrière-plans
```css
.bouton {
  border: 1px solid transparent;
  border-radius: 999px;
  box-shadow: 0 4px 12px rgb(0 0 0 / 15%);
  background: #0b57d0 url("motif.svg") no-repeat right center / 24px;
}
.hero {
  background-image: url("hero.jpg");
  background-size: cover;
  background-position: center;
}
.fond-degrade { background: linear-gradient(to right, #0f2027, #2c5364); }
```
Avec `text-shadow`, `outline`, `filter: blur()/grayscale()`, `backdrop-filter: blur(8px)` (effet verre dépoli).

## Texte et polices
```css
p {
  font-family: Georgia, "Times New Roman", serif;
  font-size: 1.125rem;
  font-weight: 400;          /* 100–900 ; bold = 700 */
  font-style: italic;
  line-height: 1.7;
  letter-spacing: .02em;
  text-align: justify;       /* left, right, center */
  text-transform: uppercase;
  text-decoration: underline;
  text-indent: 1.5em;
  white-space: nowrap;       /* pas de retour à la ligne */
  overflow-wrap: anywhere;   /* coupe les mots très longs */
}
.tronque { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
```

### Polices web
```css
@font-face {
  font-family: "MaPolice";
  src: url("polices/mapolice.woff2") format("woff2");
  font-weight: 400;
  font-display: swap;        /* texte visible pendant le chargement */
}
body { font-family: "MaPolice", system-ui, sans-serif; }
```
Toujours prévoir une **pile de secours** (polices système). Privilégier le format **woff2**.

## Positionnement (`position`)
| Valeur | Comportement |
|---|---|
| `static` | défaut : flux normal |
| `relative` | décalé par rapport à sa place normale, **sert de repère** aux enfants absolus |
| `absolute` | retiré du flux, positionné par rapport au plus proche ancêtre positionné |
| `fixed` | fixé par rapport à la fenêtre (ex. barre de navigation) |
| `sticky` | normal puis « colle » à un seuil de défilement |

```css
.conteneur { position: relative; }
.badge { position: absolute; top: -8px; right: -8px; }

.entete { position: sticky; top: 0; background: #fff; z-index: 10; }

.bouton-haut { position: fixed; right: 1rem; bottom: 1rem; }
.couvre-tout { position: absolute; inset: 0; }      /* top/right/bottom/left à 0 */
```
- `z-index` ne fonctionne que sur un élément positionné (ou un item flex/grid) ; il crée des **contextes d'empilement**.
- `float` (`left`/`right`) sert aujourd'hui à faire **habiller une image par du texte**, plus à la mise en page ; annuler avec `clear` ou `display: flow-root` sur le parent.

## Variables et valeurs de contenu
```css
.titre::before { content: attr(data-icone) " "; }
```

## Erreurs fréquentes
| Erreur | Cause | Correction |
|---|---|---|
| Largeur qui dépasse | `padding` ajouté à `width` | `box-sizing: border-box` |
| `position: absolute` qui s'échappe | parent non positionné | `position: relative` sur le parent |
| `z-index` sans effet | élément non positionné / autre contexte | `position` + vérifier le contexte |
| Marge qui « disparaît » | fusion des marges | `padding`, `gap`, `display: flow-root` |
| Image déformée | width + height fixes | `object-fit`, `aspect-ratio` |
| `height: 100%` sans effet | parent sans hauteur | `min-height: 100dvh` |

## Exercices
1. Carte produit : image, titre, prix, bouton, ombre, badge « Promo » en `absolute`.
2. Barre de navigation `sticky` qui reste en haut pendant le défilement.
3. Hero plein écran avec image de fond, dégradé sombre et texte centré.
