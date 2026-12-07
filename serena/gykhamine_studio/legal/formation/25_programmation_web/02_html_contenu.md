# 02 — HTML : texte, liens, images, listes, tableaux et médias

## Texte
```html
<h1>Titre principal</h1>
<h2>Sous-titre</h2>
<p>Un paragraphe avec du <strong>texte important</strong>, du <em>texte accentué</em>,
du <mark>surligné</mark>, <small>petit</small>, <code>code</code>, <abbr title="HyperText Markup Language">HTML</abbr>.</p>
<p>Ligne 1<br>Ligne 2 (saut de ligne)</p>
<hr>
<blockquote cite="https://exemple.com">Une citation longue.</blockquote>
<p>Une <q>citation courte</q>.</p>
<pre>Texte    préformaté
  qui garde les espaces</pre>
```
- `<strong>` = importance (sens) ; `<b>` = simple gras visuel. `<em>` = accent ; `<i>` = style visuel.
- Pour la mise en forme pure, on utilise le **CSS**, pas les balises.
- Entités : `&lt;` `&gt;` `&amp;` `&quot;` `&nbsp;` `&copy;` pour afficher des caractères réservés.

## Liens
```html
<a href="page2.html">Page relative</a>
<a href="/contact/">Chemin depuis la racine du site</a>
<a href="https://exemple.com" target="_blank" rel="noopener noreferrer">Externe</a>
<a href="#section3">Ancre dans la page</a>
<a href="mailto:contact@exemple.com">Écrire un e-mail</a>
<a href="tel:+242060000000">Appeler</a>
<a href="fichier.pdf" download>Télécharger</a>
```
Chemins : `./a.html` (même dossier), `../a.html` (dossier parent), `/a.html` (racine du site).
`target="_blank"` doit s'accompagner de `rel="noopener"` pour la sécurité.

## Images
```html
<img src="images/photo.jpg" alt="Description utile de la photo" width="600" height="400" loading="lazy">

<figure>
  <img src="graphique.png" alt="Évolution des ventes en 2026">
  <figcaption>Figure 1 — Ventes 2026</figcaption>
</figure>

<picture>
  <source srcset="photo.avif" type="image/avif">
  <source srcset="photo.webp" type="image/webp">
  <img src="photo.jpg" alt="Photo">
</picture>
```
- `alt` est **obligatoire** : il décrit l'image (accessibilité, image cassée). Image purement décorative : `alt=""`.
- Indiquer `width` et `height` évite que la page « saute » au chargement.
- `loading="lazy"` : charge l'image seulement quand elle approche de l'écran.

## Listes
```html
<ul>                        <!-- non ordonnée -->
  <li>Pommes</li>
  <li>Mangues
    <ul><li>Manguier local</li></ul>   <!-- liste imbriquée -->
  </li>
</ul>

<ol start="3" reversed>     <!-- ordonnée -->
  <li>Troisième</li>
</ol>

<dl>                        <!-- liste de définitions -->
  <dt>HTML</dt><dd>Langage de structure</dd>
</dl>
```

## Tableaux
```html
<table>
  <caption>Notes du semestre</caption>
  <thead>
    <tr><th scope="col">Élève</th><th scope="col">Maths</th><th scope="col">Physique</th></tr>
  </thead>
  <tbody>
    <tr><th scope="row">Aline</th><td>15</td><td>13</td></tr>
    <tr><th scope="row">Brice</th><td>12</td><td>16</td></tr>
  </tbody>
  <tfoot>
    <tr><td>Moyenne</td><td colspan="2">14</td></tr>
  </tfoot>
</table>
```
- `<th>` = cellule d'en-tête ; `scope` précise qu'elle concerne une colonne ou une ligne.
- `colspan` / `rowspan` fusionnent des cellules.
- Un tableau sert aux **données**, jamais à la mise en page (utiliser Flexbox/Grid).

## Audio, vidéo, iframe
```html
<video controls width="640" poster="apercu.jpg">
  <source src="film.mp4" type="video/mp4">
  <track kind="subtitles" src="sous-titres-fr.vtt" srclang="fr" label="Français">
  Votre navigateur ne gère pas la vidéo.
</video>

<audio controls src="musique.mp3"></audio>

<iframe src="https://exemple.com/widget" title="Widget externe" loading="lazy"></iframe>
```
Toujours fournir `title` à un `<iframe>` et des sous-titres aux vidéos.

## Éléments de regroupement
- `<div>` : bloc générique sans sens ; `<span>` : texte en ligne générique.
- **Bloc** (`div`, `p`, `h1`, `ul`…) : prend toute la largeur, saute à la ligne. **En ligne** (`span`, `a`, `strong`, `img`…) : s'insère dans le texte.

## Attributs globaux utiles
`id` (unique dans la page), `class` (réutilisable), `title`, `hidden`, `lang`, `tabindex`, `data-*` (données personnalisées lisibles en JS), `style` (à éviter), `aria-*`.

```html
<button id="acheter" class="btn btn-primary" data-produit="42">Acheter</button>
```

## Erreurs fréquentes
| Erreur | Conséquence | Correction |
|---|---|---|
| Image sans `alt` | inaccessible | décrire l'image |
| `<br>` pour espacer des blocs | structure fragile | marges CSS |
| Balises mal imbriquées | rendu imprévisible | fermer dans l'ordre inverse |
| `id` répété | JS et ancres incohérents | `id` unique, `class` pour répéter |
| Tableau de mise en page | non responsive | Flexbox / Grid |

## Exercices
1. Page de CV : titres, liste de compétences, tableau des expériences, photo avec `alt`.
2. Menu de liens avec ancres vers trois sections de la même page.
3. Intègre une vidéo avec `controls`, `poster` et une piste de sous-titres.
