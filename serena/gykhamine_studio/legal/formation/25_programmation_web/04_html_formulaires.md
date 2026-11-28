# 04 — Les formulaires HTML

Un formulaire envoie des données au serveur (ou à du JavaScript).

## Structure de base
```html
<form action="/inscription/" method="post">
  <label for="nom">Nom complet</label>
  <input type="text" id="nom" name="nom" required autocomplete="name">

  <label for="email">Courriel</label>
  <input type="email" id="email" name="email" required autocomplete="email">

  <button type="submit">S'inscrire</button>
</form>
```
- `action` : URL qui reçoit les données ; `method` : `get` (données dans l'URL, pour recherche/filtres) ou `post` (corps de la requête, pour créer/modifier).
- `name` : **indispensable** : c'est la clé de la donnée envoyée ; sans `name`, le champ n'est pas transmis.
- `<label for="id">` relie le libellé au champ (clic sur le libellé = focus ; lecteurs d'écran). Alternative : entourer le champ avec `<label>`.

## Types de champs `<input>`
| `type` | Usage |
|---|---|
| `text`, `search` | texte simple, recherche |
| `email`, `url`, `tel` | adresse, lien, téléphone (clavier adapté sur mobile) |
| `password` | masqué |
| `number`, `range` | nombre (`min`, `max`, `step`), curseur |
| `date`, `time`, `datetime-local`, `month` | sélecteurs de date et d'heure |
| `color` | sélecteur de couleur |
| `checkbox` | case à cocher (0..n) |
| `radio` | choix unique parmi plusieurs (même `name`) |
| `file` | envoi de fichier (`accept`, `multiple`) |
| `hidden` | donnée cachée (ex. jeton CSRF) |
| `submit`, `reset`, `button` | boutons |

```html
<fieldset>
  <legend>Niveau d'étude</legend>
  <label><input type="radio" name="niveau" value="l1" checked> Licence 1</label>
  <label><input type="radio" name="niveau" value="l2"> Licence 2</label>
</fieldset>

<label><input type="checkbox" name="newsletter" value="oui"> Recevoir la lettre d'information</label>

<label for="ville">Ville</label>
<select id="ville" name="ville">
  <option value="">— Choisir —</option>
  <optgroup label="Congo">
    <option value="bzv">Brazzaville</option>
    <option value="pnr">Pointe-Noire</option>
  </optgroup>
</select>

<label for="msg">Message</label>
<textarea id="msg" name="message" rows="5" maxlength="500"></textarea>

<label for="cv">CV (PDF)</label>
<input type="file" id="cv" name="cv" accept=".pdf">
```
Pour un formulaire avec fichier : `method="post"` et `enctype="multipart/form-data"`.

### Liste de suggestions
```html
<input list="langages" name="langage">
<datalist id="langages"><option value="Python"><option value="JavaScript"></datalist>
```

## Validation native (côté navigateur)
```html
<input type="text"   name="code"  required minlength="3" maxlength="10" pattern="[A-Z]{3}[0-9]+" title="3 lettres majuscules puis des chiffres">
<input type="number" name="age"   min="18" max="99" step="1">
<input type="email"  name="mail"  required>
```
Attributs : `required`, `min`, `max`, `minlength`, `maxlength`, `pattern`, `step`, `readonly`, `disabled`, `autofocus`, `placeholder`, `autocomplete`.

CSS associé :
```css
input:invalid { border-color: crimson; }
input:valid   { border-color: seagreen; }
input:user-invalid { outline: 2px solid crimson; }   /* après interaction de l'utilisateur */
```
> **Règle de sécurité** : la validation côté navigateur améliore le confort, mais elle est **contournable**. Le serveur (Django) doit **toujours revalider**.

## Désactiver la validation
`<form novalidate>` ou `<button formnovalidate>` (utile pour un bouton « Enregistrer le brouillon »).

## Boutons
```html
<button type="submit">Envoyer</button>     <!-- défaut dans un formulaire ! -->
<button type="button">Ne soumet pas</button>
<button type="reset">Réinitialiser</button>
```
Toujours préciser `type` : un `<button>` sans type **soumet** le formulaire.

## Autres éléments
```html
<output name="total">0</output>
<progress value="40" max="100">40 %</progress>
<meter value="0.7">70 %</meter>
```

## Ce que reçoit le serveur
Un `POST` encodé en `application/x-www-form-urlencoded` :
```
nom=Aline+Mavoungou&email=aline%40exemple.com&niveau=l2&newsletter=oui
```
Une case non cochée **n'est pas envoyée du tout**.

## Accessibilité des formulaires
- Un `<label>` par champ ; `fieldset` + `legend` pour les groupes radio/checkbox.
- Messages d'erreur clairs, reliés au champ :
```html
<input id="email" name="email" aria-describedby="email-aide email-erreur" aria-invalid="true">
<p id="email-aide">Exemple : nom@exemple.com</p>
<p id="email-erreur" role="alert">Adresse invalide.</p>
```
- `autocomplete` correct (`name`, `email`, `tel`, `current-password`, `new-password`…).

## Erreurs fréquentes
| Erreur | Conséquence | Correction |
|---|---|---|
| Pas de `name` | champ non envoyé | ajouter `name` |
| `placeholder` à la place du label | inaccessible | `<label>` visible |
| `<button>` sans `type` | soumission involontaire | `type="button"` |
| Radios avec des `name` différents | plusieurs choix possibles | même `name` |
| `id` dupliqués | `label for` ambigu | `id` uniques |
| Se fier à la validation HTML seule | failles | revalider sur le serveur |

## Exercices
1. Formulaire d'inscription : nom, courriel, mot de passe, date de naissance, niveau (radio), centres d'intérêt (checkbox), ville (select).
2. Ajoute des contraintes (`required`, `pattern`, `min`/`max`) et stylise `:invalid`.
3. Ajoute un champ fichier, vérifie l'`enctype`, et inspecte la requête dans l'onglet Réseau.
