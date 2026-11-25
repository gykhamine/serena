# 03 — Les conditions

## L'idée
Une **condition** permet au programme de **choisir** : si une expression est vraie, on exécute un bloc, sinon un autre. On parle d'embranchement : `si ... sinon si ... sinon`.

## Points clés
- La condition est une expression qui vaut **vrai** ou **faux**.
- On combine avec `et`, `ou`, `non`.
- Les blocs sont délimités par `{ }` (JS, C, C++, Bash utilise `then ... fi`) ou par l'**indentation** (Python).
- Piège classique : `=` affecte, `==` compare.
- L'**opérateur ternaire** est un `si` compact pour choisir une valeur.

## JavaScript
```js
let note = 14;
if (note >= 16) {
  console.log("Très bien");
} else if (note >= 10) {
  console.log("Reçu");
} else {
  console.log("Refusé");
}
const statut = note >= 10 ? "reçu" : "refusé";   // ternaire
```
Valeurs « fausses » : `false, 0, "", null, undefined, NaN`.

## Python
```python
note = 14
if note >= 16:
    print("Très bien")
elif note >= 10:
    print("Reçu")
else:
    print("Refusé")
statut = "reçu" if note >= 10 else "refusé"   # expression conditionnelle
if 10 <= note <= 20:                           # comparaison chaînée
    print("note valide")
```

## C
```c
int note = 14;
if (note >= 16) {
    printf("Très bien\n");
} else if (note >= 10) {
    printf("Reçu\n");
} else {
    printf("Refusé\n");
}
int ok = (note >= 10) ? 1 : 0;   // ternaire
```
En C, `0` est faux, toute autre valeur est vraie.

## C++
```cpp
int note = 14;
if (note >= 16) {
    cout << "Très bien\n";
} else if (note >= 10) {
    cout << "Reçu\n";
} else {
    cout << "Refusé\n";
}
if (int reste = note % 2; reste == 0) { cout << "pair\n"; }   // C++17
```

## HTML
HTML n'a pas de condition. L'affichage conditionnel se fait avec JavaScript ou CSS. Quelques attributs agissent comme des interrupteurs : `hidden`, `disabled`, `checked`.
```html
<button disabled>Indisponible</button>
```

## CSS
Les **requêtes média** sont des conditions sur l'environnement :
```css
.menu { display: flex; }
@media (max-width: 600px) {     /* SI l'écran fait 600px ou moins */
  .menu { display: none; }
}
@media (prefers-color-scheme: dark) { body { background: #111; } }
```
Les pseudo-classes (`:hover`, `:checked`) appliquent un style selon l'état.

## Bash (optionnel)
```bash
note=14
if [ "$note" -ge 16 ]; then
  echo "Très bien"
elif [ "$note" -ge 10 ]; then
  echo "Reçu"
else
  echo "Refusé"
fi
```
Comparaisons de nombres : `-eq -ne -lt -le -gt -ge`. De texte : `==`, `!=`. Test de fichier : `[ -f fichier ]`.

## À retenir
Une condition = une question vrai/faux qui oriente le programme.

## Exercices
1. Affiche « majeur » ou « mineur » selon l'âge.
2. Classe une température : froid, tiède, chaud.
3. Vérifie qu'un nombre est positif, nul ou négatif.
