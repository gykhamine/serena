# 15 — Outillage : DevTools, Git, npm, Vite, tests et déploiement

## Outils de développement du navigateur (DevTools, F12)
| Onglet | Usage |
|---|---|
| **Éléments** | inspecter/modifier le DOM et le CSS en direct, modèle de boîte |
| **Console** | messages, erreurs, exécuter du JS |
| **Sources** (Débogueur) | points d'arrêt, exécution pas à pas, variables |
| **Réseau** | requêtes HTTP : statut, en-têtes, corps, durée ; simuler un réseau lent |
| **Application** | `localStorage`, cookies, Service Workers, cache |
| **Performance / Lighthouse** | mesures, audits |
| **Mode appareil** | tester le responsive |

Débogage JS efficace :
```js
console.log("valeur :", x);
console.table(tableauDObjets);
console.group("Étape 1"); console.log(a); console.groupEnd();
console.time("calcul"); calculer(); console.timeEnd("calcul");
console.assert(x > 0, "x doit être positif");
debugger;               // met le script en pause si les DevTools sont ouverts
```
Démarche : **reproduire** → **isoler** → **comprendre** (lire le message d'erreur en entier, vérifier la pile d'appels) → **corriger** → **vérifier**.

## Éditeur et qualité du code
- **VS Code** + extensions : ESLint, Prettier, Live Server, Python/Django.
- **Prettier** : formatage automatique ; **ESLint** : détecte les erreurs et mauvaises pratiques ; **EditorConfig** : mêmes réglages pour toute l'équipe.

## Git : versionner son code
```bash
git init                         # nouveau dépôt
git status
git add .                        # prépare les modifications
git commit -m "Ajoute le formulaire de contact"
git log --oneline --graph

git branch fonction-recherche    # nouvelle branche
git switch fonction-recherche
git switch main
git merge fonction-recherche

git remote add origin https://github.com/utilisateur/projet.git
git push -u origin main
git pull
git clone https://github.com/utilisateur/projet.git
git restore fichier.js           # annule les modifications non validées
```
`.gitignore` (à ne **jamais** versionner : secrets, dépendances, fichiers générés) :
```
node_modules/
__pycache__/
*.pyc
.env
db.sqlite3
.venv/
dist/
staticfiles/
```
Bonnes pratiques : petits commits au message clair (« Corrige le calcul du total »), une branche par fonctionnalité, **pull request** + relecture, ne jamais committer de mot de passe ou de clé d'API (si cela arrive : **changer le secret**, l'effacer de l'historique ne suffit pas).

## Node.js et npm
```bash
node --version
npm init -y                       # crée package.json
npm install lodash                # dépendance (ajoutée à package.json)
npm install --save-dev vite       # dépendance de développement
npm install                       # réinstalle tout depuis package.json
npm run dev                       # exécute un script défini dans package.json
npx prettier --write .            # exécute un outil sans l'installer globalement
npm audit                         # vulnérabilités connues
```
`package.json` (extrait) :
```json
{
  "name": "mon-projet",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "test": "vitest"
  },
  "devDependencies": { "vite": "^7.0.0", "vitest": "^3.0.0" }
}
```
- **`package-lock.json`** : versions exactes installées ; le versionner.
- `^1.2.3` accepte les mises à jour compatibles (1.x) ; `~1.2.3` seulement les correctifs (1.2.x).
- Les numéros de version ci-dessus sont des exemples : consulter les versions actuelles.

## Outils de build : Vite
Serveur de développement rapide (rechargement à chaud) + **build de production** (regroupement, minification, découpage, noms de fichiers avec empreinte).
```bash
npm create vite@latest mon-app        # assistant de création
cd mon-app && npm install && npm run dev
npm run build                         # produit le dossier dist/
```
Structure type :
```
mon-app/
├─ index.html
├─ src/
│  ├─ main.js
│  ├─ api.js
│  └─ style.css
├─ public/            # fichiers copiés tels quels
└─ package.json
```
```js
// src/main.js
import "./style.css";
import { chargerArticles } from "./api.js";
```
Alternatives/complément : esbuild, Rollup, Webpack (anciens projets), Parcel.

## Tests
### Pourquoi
Un test automatisé vérifie qu'un comportement fonctionne et **continue de fonctionner** après chaque modification.

### Tests unitaires avec Vitest (ou Jest)
`src/panier.js`
```js
export function total(articles) {
  return articles.reduce((s, a) => s + a.prix * a.quantite, 0);
}
```
`src/panier.test.js`
```js
import { describe, it, expect } from "vitest";
import { total } from "./panier.js";

describe("total", () => {
  it("additionne prix × quantité", () => {
    expect(total([{ prix: 100, quantite: 2 }, { prix: 50, quantite: 1 }])).toBe(250);
  });
  it("retourne 0 pour un panier vide", () => {
    expect(total([])).toBe(0);
  });
});
```
`npm test` lance la suite.

### Types de tests
| Type | Cible | Outils |
|---|---|---|
| Unitaire | une fonction | Vitest, Jest |
| Intégration | plusieurs modules ensemble | Vitest, Testing Library |
| De bout en bout (E2E) | parcours réel dans un navigateur | Playwright, Cypress |
| Accessibilité | règles WCAG automatiques | axe |
Pyramide : beaucoup de tests unitaires, moins d'intégration, peu d'E2E (plus lents, plus fragiles).
Côté Django : `TestCase`, client de test (README 20).

### TypeScript (aperçu)
JavaScript + **types** vérifiés avant l'exécution ; détecte des erreurs tôt.
```ts
function total(articles: { prix: number; quantite: number }[]): number {
  return articles.reduce((s, a) => s + a.prix * a.quantite, 0);
}
```

## Déploiement
### Site statique (HTML/CSS/JS, ou build Vite)
Héberger le dossier `dist/` sur GitHub Pages, Netlify, Cloudflare Pages, Vercel… Chaque `git push` peut déclencher un déploiement automatique (**CI/CD**).

### Application avec serveur (Django)
Voir README 20 : serveur WSGI/ASGI (gunicorn), serveur web (Nginx), base PostgreSQL, fichiers statiques, HTTPS, variables d'environnement.

### Variables d'environnement et configuration
```bash
# .env (non versionné)
SECRET_KEY=…
DEBUG=False
DATABASE_URL=…
```
Séparer **configuration** (change selon l'environnement) et **code**.

### Intégration continue (CI)
À chaque push, un serveur lance : installation → lint → tests → build. Exemple minimal GitHub Actions :
```yaml
name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 22 }
      - run: npm ci
      - run: npm test
      - run: npm run build
```
(Vérifier les versions actuelles des actions et de Node.)

## Organisation d'un projet web complet
```
projet/
├─ frontend/        # HTML/CSS/JS ou app Vite
├─ backend/         # Django
├─ docs/
├─ .gitignore
├─ README.md        # présentation, installation, lancement
└─ .github/workflows/ci.yml
```
Un bon `README.md` indique : **à quoi sert le projet**, **comment l'installer**, **comment le lancer**, **comment lancer les tests**.

## Erreurs fréquentes
| Erreur | Correction |
|---|---|
| Commits énormes sans message utile | petits commits, messages clairs |
| `node_modules` ou `.env` dans Git | `.gitignore` |
| Ne pas lire le message d'erreur | le lire en entier, début **et** fin |
| Modifier le code sans test | écrire un test qui échoue, puis corriger |
| Dépendances jamais mises à jour | `npm audit`, mises à jour régulières |
| Déployer en mode debug | `DEBUG=False`, secrets en variables d'environnement |

## Exercices
1. Crée un dépôt Git, deux branches, provoque puis résous un conflit de fusion.
2. Initialise un projet Vite, sépare le code en modules, produis le build.
3. Écris trois tests unitaires pour une fonction de calcul de remise.
