# 14 — Sécurité, performance et accessibilité avancée

## Partie A — Sécurité web

### Principe fondamental
**Ne jamais faire confiance aux données venant du client** (formulaires, URL, cookies, en-têtes, JSON). Tout doit être **validé côté serveur** ; le JavaScript du navigateur est modifiable par l'utilisateur.

### XSS (Cross-Site Scripting)
Un attaquant injecte du JavaScript dans une page vue par d'autres utilisateurs (commentaire, profil…).
```js
// DANGEREUX : la donnée est interprétée comme HTML
div.innerHTML = commentaire;          // si commentaire = '<img src=x onerror="vol()">'

// SÛR
div.textContent = commentaire;
```
Défenses :
- **échapper** à l'affichage (Django le fait automatiquement dans les templates, README 16) ;
- éviter `innerHTML`, `document.write`, `eval`, `outerHTML` avec des données externes ; si du HTML riche est nécessaire, **assainir** avec une bibliothèque dédiée (DOMPurify) ;
- **CSP** (Content Security Policy) : en-tête qui limite les sources de scripts autorisées ;
- cookies de session `HttpOnly` (inaccessibles au JS).

### CSRF (Cross-Site Request Forgery)
Un site malveillant déclenche, depuis le navigateur connecté d'un utilisateur, une requête vers ton site (virement, changement d'e-mail).
Défenses : **jeton CSRF** dans chaque formulaire `POST`/requête qui modifie des données, cookies `SameSite=Lax/Strict`, ne jamais modifier des données avec un `GET`. Django fournit tout cela (README 18–19).

### Injection SQL
```python
# DANGEREUX
cursor.execute(f"SELECT * FROM users WHERE name = '{nom}'")
# SÛR : requêtes paramétrées / ORM
cursor.execute("SELECT * FROM users WHERE name = %s", [nom])
```
L'ORM de Django utilise des requêtes paramétrées.

### HTTPS et cookies
- **HTTPS partout** (certificat gratuit via Let's Encrypt) ; en-tête `Strict-Transport-Security` (HSTS).
- Attributs de cookie : `Secure`, `HttpOnly`, `SameSite`.
- Ne jamais mettre de secret (clé d'API, mot de passe) dans le code JS ou HTML : il est **public**.

### Mots de passe
- Stockés **hachés et salés** (Argon2, bcrypt, PBKDF2) — jamais en clair ni chiffrés réversiblement. Django s'en charge.
- Exiger une longueur minimale ; proposer l'authentification à deux facteurs ; limiter les tentatives (rate limiting).

### Autres points
- **CORS** : n'autoriser que les origines nécessaires (pas `*` avec des identifiants).
- **Clickjacking** : en-tête `X-Frame-Options` / `frame-ancestors`.
- **Envoi de fichiers** : vérifier type, taille, extension ; renommer ; ne pas exécuter ; stocker hors du dossier public ou sur un stockage dédié.
- **Dépendances** : mises à jour régulières, audit (`npm audit`, `pip-audit`).
- **Redirections** : ne pas rediriger vers une URL fournie par l'utilisateur sans vérification (*open redirect*).
- **Principe du moindre privilège** : chaque utilisateur et chaque service n'a que les droits nécessaires.
- Référence : **OWASP Top 10**.

## Partie B — Performance

### Ce qui compte (Core Web Vitals)
| Mesure | Signification | Objectif |
|---|---|---|
| **LCP** | temps d'affichage du plus gros élément visible | ≤ 2,5 s |
| **INP** | réactivité aux interactions | ≤ 200 ms |
| **CLS** | décalages de mise en page | ≤ 0,1 |

### Actions concrètes
1. **Images** : bon format (WebP/AVIF), bonnes dimensions (`srcset`), `loading="lazy"` (sauf l'image principale), `width`/`height` (évite le CLS).
2. **JS** : `defer` ou `type="module"`, découpage (import dynamique), supprimer le code inutilisé, ne pas bloquer le rendu.
3. **CSS** : minifier ; CSS critique en ligne pour le haut de page si nécessaire.
4. **Polices** : `woff2`, `font-display: swap`, sous-ensembles, peu de variantes.
5. **Réseau** : compression (gzip/Brotli), **cache** HTTP (`Cache-Control`, noms de fichiers avec empreinte), **CDN**, HTTP/2 ou HTTP/3.
6. **Requêtes** : regrouper, éviter les appels en cascade, `Promise.all`, pagination.
7. **Serveur** : requêtes SQL optimisées (voir `select_related`, README 17), mise en cache (Django cache), pagination.
8. **Rendu** : éviter les lectures/écritures DOM alternées dans une boucle (*layout thrashing*) ; regrouper les modifications ; `requestAnimationFrame` pour les animations.

```html
<link rel="preload" href="polices/mapolice.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preconnect" href="https://api.exemple.com">
<img src="hero.webp" alt="…" width="1200" height="600" fetchpriority="high">
```

### Mesurer
- **Lighthouse** (DevTools), onglets **Performance** et **Réseau** (limiter le débit : « Slow 4G »), **PageSpeed Insights**, `performance.now()` et `performance.mark()` dans le code.
- Principe : **mesurer avant d'optimiser**. Tester sur un téléphone d'entrée de gamme et un réseau lent — c'est la réalité de beaucoup d'utilisateurs.

## Partie C — Accessibilité avancée

### Navigation au clavier
```js
// Piéger le focus dans une fenêtre modale : préférer <dialog> natif
const dialogue = document.querySelector("dialog");
dialogue.showModal();      // gère le focus, Échap, l'arrière-plan inerte
dialogue.close();
```
- Ordre de tabulation = ordre du DOM ; ne pas utiliser de `tabindex` positif.
- Au changement de vue, déplacer le focus (`element.focus()`) vers le nouveau titre.
- Composants personnalisés : suivre les **modèles WAI-ARIA Authoring Practices** (onglets, menus, accordéons).

### Annoncer les changements dynamiques
```html
<div id="statut" role="status" aria-live="polite"></div>   <!-- messages non urgents -->
<div role="alert"></div>                                    <!-- urgent : erreurs -->
```
```js
document.querySelector("#statut").textContent = "3 résultats trouvés";
```

### Couleurs, texte, médias
- Contraste ≥ 4,5:1 ; ne pas s'appuyer sur la couleur seule (ajouter icône ou texte).
- Texte redimensionnable jusqu'à 200 % sans perte de contenu ; unités `rem`.
- Sous-titres et transcriptions pour audio/vidéo ; pas de lecture automatique avec son ; mouvements désactivables.
- Zones cliquables d'au moins **24×24 px** (idéalement 44×44 sur mobile).

### Tests
- Clavier seul ; zoom 200 % ; lecteur d'écran ; mode contraste élevé.
- Outils : Lighthouse, axe DevTools, WAVE. Les outils automatiques ne détectent qu'une partie des problèmes.

## Checklist de mise en production
- [ ] HTTPS actif, redirection HTTP → HTTPS
- [ ] Aucun secret dans le code public
- [ ] Données validées côté serveur, sorties échappées
- [ ] Jetons CSRF, cookies sécurisés
- [ ] Images optimisées, scripts en `defer`
- [ ] Lighthouse ≥ 90 en accessibilité et bonnes pratiques
- [ ] Navigation clavier complète

## Erreurs fréquentes
| Erreur | Correction |
|---|---|
| `innerHTML` avec des données externes | `textContent` / assainir |
| Validation uniquement côté client | revalider côté serveur |
| Secrets dans le dépôt Git | variables d'environnement, `.gitignore` |
| Images énormes | redimensionner, WebP/AVIF |
| Pas de `width`/`height` sur les images | éviter le CLS |
| Message d'erreur invisible aux lecteurs d'écran | `role="alert"` / `aria-live` |

## Exercices
1. Reproduis une faille XSS sur une page de test avec `innerHTML`, puis corrige-la avec `textContent`.
2. Lance Lighthouse sur l'une de tes pages ; applique trois optimisations et mesure le gain.
3. Ajoute une fenêtre modale avec `<dialog>` utilisable entièrement au clavier.
