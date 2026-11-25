# 01 — Le web, HTML : vue d'ensemble et structure d'un document

Ce cours couvre la **programmation web complète** : HTML, CSS, JavaScript, puis **Django** (framework Python). Il comprend **20 README** : 10 généraux, 5 avancés, 5 spécialisés Django.

## Plan du cours

| Partie | README | Contenu |
|---|---|---|
| **Général (10)** | 01 | le web, HTTP, structure HTML |
| | 02 | HTML : texte, liens, images, listes, tableaux, médias |
| | 03 | HTML sémantique et accessibilité |
| | 04 | formulaires HTML |
| | 05 | CSS : sélecteurs, cascade, unités, couleurs |
| | 06 | CSS : modèle de boîte, texte, positionnement |
| | 07 | CSS : Flexbox, Grid, responsive |
| | 08 | JavaScript : bases (variables, types, conditions, boucles) |
| | 09 | JavaScript : fonctions, objets, tableaux, classes |
| | 10 | JavaScript : DOM et événements |
| **Avancé (5)** | 11 | JavaScript asynchrone, fetch, JSON, API |
| | 12 | JavaScript avancé : portée, closures, `this`, modules, outils ES6+ |
| | 13 | CSS avancé : variables, transitions, animations, architecture |
| | 14 | sécurité, performance et accessibilité avancée |
| | 15 | outillage : DevTools, Git, npm, Vite, tests, déploiement |
| **Django (5)** | 16 | Django : projet, apps, URLs, vues, templates |
| | 17 | Django : modèles, ORM, migrations, admin |
| | 18 | Django : templates avancés, statiques, formulaires, vues par classes |
| | 19 | Django : authentification, permissions, sessions, sécurité |
| | 20 | Django : API JSON, tests, déploiement, projet final |

## Comment fonctionne le web
1. Tu tapes une adresse (**URL**) dans le navigateur (le **client**).
2. Le navigateur envoie une **requête HTTP** au **serveur**.
3. Le serveur répond avec une **réponse HTTP** : un code d'état + des en-têtes + un corps (HTML, JSON, image…).
4. Le navigateur lit le HTML, télécharge le CSS, le JavaScript et les images, puis **affiche** la page.

```
Client (navigateur)  ──requête GET /index.html──►  Serveur
                     ◄──réponse 200 + HTML──────
```

### Anatomie d'une URL
```
https://www.exemple.com:443/blog/article?id=7&lang=fr#commentaires
└─┬──┘   └──────┬──────┘└┬─┘└────┬─────┘└─────┬─────┘└────┬─────┘
protocole      domaine  port   chemin      paramètres   ancre
```

### Méthodes et codes HTTP essentiels
| Méthode | Usage |
|---|---|
| `GET` | lire une ressource |
| `POST` | envoyer des données (créer) |
| `PUT` / `PATCH` | remplacer / modifier |
| `DELETE` | supprimer |

| Code | Sens |
|---|---|
| 200 | OK |
| 201 | créé |
| 301 / 302 | redirection permanente / temporaire |
| 400 | requête invalide |
| 401 / 403 | non authentifié / interdit |
| 404 | introuvable |
| 500 | erreur du serveur |

## Les trois langages du front-end
- **HTML** : la **structure** et le contenu (le squelette).
- **CSS** : la **présentation** (couleurs, mise en page).
- **JavaScript** : le **comportement** (interactions, données).

Le **back-end** (Django, ici) tourne sur le serveur : il lit la base de données, applique la logique, et produit du HTML ou du JSON.

## Premier document HTML
```html
<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Ma première page</title>
  <link rel="stylesheet" href="style.css">
  <script src="script.js" defer></script>
</head>
<body>
  <h1>Bonjour le monde</h1>
  <p>Ceci est ma première page web.</p>
</body>
</html>
```
Points essentiels :
- `<!DOCTYPE html>` : active le mode standard du navigateur.
- `lang="fr"` : langue de la page (lecteurs d'écran, traduction, correcteur).
- `<meta charset="UTF-8">` : accents et caractères spéciaux corrects.
- `<meta name="viewport">` : indispensable pour le mobile.
- `<head>` : informations **non affichées** ; `<body>` : le contenu visible.
- `defer` : le script s'exécute après l'analyse du HTML.

## Syntaxe d'un élément
```html
<a href="https://exemple.com" target="_blank" rel="noopener">Lien</a>
 │  └────────── attributs ──────────────────────────────────┘ │  │
 balise ouvrante                                          contenu  balise fermante
```
- Éléments **vides** (sans fermeture) : `<br>`, `<hr>`, `<img>`, `<input>`, `<meta>`, `<link>`.
- Les éléments s'**imbriquent** proprement : `<p><strong>texte</strong></p>`.
- Commentaire : `<!-- ceci n'est pas affiché -->`.

## Bonnes pratiques
- Un seul `<h1>` par page ; titres hiérarchisés (`h1` → `h2` → `h3`).
- Indenter, mettre les balises et attributs en minuscules, guillemets autour des valeurs.
- Valider avec le **W3C Validator**.
- Nommer les fichiers en minuscules sans espaces : `page-contact.html`.

## Exercices
1. Crée `index.html` avec un titre, deux paragraphes et un commentaire.
2. Ouvre-le dans le navigateur, puis clique-droit → « Inspecter » pour voir le DOM.
3. Retire `lang` et `charset` ; observe ce qui change avec des accents.
