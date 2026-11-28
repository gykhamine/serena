# 03 — HTML sémantique et accessibilité

## Pourquoi la sémantique
Une balise **sémantique** décrit le *rôle* du contenu, pas son apparence. Avantages :
- **accessibilité** : les lecteurs d'écran naviguent par repères (menu, contenu principal, pied de page) ;
- **référencement (SEO)** : les moteurs comprennent la structure ;
- **maintenance** : un code lisible (`<nav>` plutôt que `<div class="nav">`).

## Structure d'une page
```html
<body>
  <a class="lien-evitement" href="#contenu">Aller au contenu</a>

  <header>
    <h1>Mon site</h1>
    <nav aria-label="Navigation principale">
      <ul>
        <li><a href="/" aria-current="page">Accueil</a></li>
        <li><a href="/blog/">Blog</a></li>
        <li><a href="/contact/">Contact</a></li>
      </ul>
    </nav>
  </header>

  <main id="contenu">
    <article>
      <header>
        <h2>Titre de l'article</h2>
        <p>Publié le <time datetime="2026-11-17">17 novembre 2026</time></p>
      </header>
      <section>
        <h3>Introduction</h3>
        <p>…</p>
      </section>
      <footer><p>Auteur : Aline</p></footer>
    </article>

    <aside>
      <h2>À lire aussi</h2>
    </aside>
  </main>

  <footer><p>&copy; 2026 Mon site</p></footer>
</body>
```

| Balise | Rôle |
|---|---|
| `<header>` | en-tête d'une page ou d'une section |
| `<nav>` | bloc de navigation principal |
| `<main>` | contenu principal, **un seul** par page |
| `<article>` | contenu autonome (article, commentaire, fiche produit) |
| `<section>` | regroupement thématique, avec un titre |
| `<aside>` | contenu secondaire lié (encadré, publicité) |
| `<footer>` | pied de page ou de section |
| `<figure>` / `<figcaption>` | illustration légendée |
| `<time datetime>` | date ou heure lisible par une machine |
| `<address>` | contact de l'auteur ou du site |
| `<details>` / `<summary>` | bloc dépliable sans JavaScript |
| `<dialog>` | boîte de dialogue native |

```html
<details>
  <summary>Voir plus</summary>
  <p>Contenu qui se déplie.</p>
</details>
```

## Hiérarchie des titres
- Un `<h1>` décrit la page ; ne pas sauter de niveau (`h2` puis `h4`).
- Les titres servent à la **structure**, pas à agrandir le texte (utiliser CSS pour la taille).

## Accessibilité (a11y) : les fondamentaux
Objectif : un site utilisable par tous (vue, audition, motricité, cognition), au clavier comme au lecteur d'écran. Référence : **WCAG** (niveaux A, AA, AAA ; viser **AA**).

### Règles de base
1. **`alt`** sur les images informatives.
2. **Contraste** suffisant : texte normal ratio **≥ 4,5:1** (3:1 pour grand texte).
3. **Clavier** : tout doit être atteignable avec `Tab`, activable avec `Entrée`/`Espace`, avec un **focus visible**.
4. **Langue** : `lang` sur `<html>` (et sur les passages en langue étrangère).
5. **Libellés** pour tous les champs de formulaire (`<label>`).
6. Ne pas transmettre une information **uniquement par la couleur**.
7. Textes de liens explicites : « Lire l'article sur le CSS », pas « Cliquez ici ».

### Utiliser le bon élément
```html
<!-- Mauvais : div cliquable, inaccessible au clavier -->
<div onclick="valider()">Valider</div>

<!-- Bon : bouton natif (focus, clavier, rôle gratuits) -->
<button type="button" onclick="valider()">Valider</button>
```
Règle d'or : **HTML natif d'abord**, ARIA seulement si aucun élément natif ne convient.

### ARIA en bref
```html
<button aria-expanded="false" aria-controls="menu">Menu</button>
<ul id="menu" hidden>…</ul>

<div role="alert">Votre message a bien été envoyé.</div>
<span aria-hidden="true">★</span>          <!-- ignoré par les lecteurs d'écran -->
<button aria-label="Fermer la fenêtre">×</button>
<nav aria-label="Fil d'Ariane">…</nav>
```
- `role` : rôle de l'élément ; `aria-label` / `aria-labelledby` : nom accessible ; `aria-expanded`, `aria-current`, `aria-live` : états.
- **Pas d'ARIA vaut mieux qu'un mauvais ARIA.**

### Lien d'évitement et focus
```css
.lien-evitement { position: absolute; left: -999px; }
.lien-evitement:focus { left: 1rem; top: 1rem; background: #fff; padding: .5rem; }

:focus-visible { outline: 3px solid #1a73e8; outline-offset: 2px; }  /* ne jamais supprimer l'outline sans remplacement */
```

## Métadonnées utiles dans le `<head>`
```html
<title>Article sur le CSS — Mon site</title>
<meta name="description" content="Résumé de 150 caractères environ pour les moteurs de recherche.">
<link rel="icon" href="/favicon.ico">
<meta property="og:title" content="Article sur le CSS">      <!-- partage réseaux sociaux -->
<meta property="og:image" content="https://exemple.com/img/couverture.jpg">
<link rel="canonical" href="https://exemple.com/blog/css">
```

## Outils de vérification
- **W3C Validator** (HTML valide), **Lighthouse** (DevTools) pour accessibilité/SEO, extension **axe**.
- Test manuel : naviguer toute la page **sans souris** ; zoomer à 200 % ; essayer un lecteur d'écran (NVDA, VoiceOver).

## Erreurs fréquentes
| Erreur | Correction |
|---|---|
| `<div>` partout | balises sémantiques adaptées |
| Plusieurs `<main>` | un seul par page |
| `outline: none` sans remplacement | style `:focus-visible` |
| Placeholder à la place du label | vrai `<label>` |
| Lien « cliquez ici » | texte explicite |
| `tabindex` positif (`tabindex="3"`) | utiliser l'ordre naturel du DOM |

## Exercices
1. Transforme une page faite de `<div>` en structure sémantique (`header`, `nav`, `main`, `footer`).
2. Navigue au clavier seulement ; corrige tout ce qui bloque.
3. Lance Lighthouse (onglet Accessibilité) et corrige les alertes.
