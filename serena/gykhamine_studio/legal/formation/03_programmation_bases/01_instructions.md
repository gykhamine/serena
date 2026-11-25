# 01 — Les instructions

## L'idée
Une **instruction** est un ordre donné à l'ordinateur. Un programme est une **suite d'instructions** exécutées **dans l'ordre**, de haut en bas (c'est la *séquence*). L'ordinateur fait exactement ce qu'on écrit, ni plus ni moins.

Une instruction peut : afficher quelque chose, calculer, stocker une valeur, appeler une fonction...
Les **commentaires** ne sont pas des instructions : ils sont ignorés et servent à expliquer le code.

## Points clés
- L'ordre compte : changer l'ordre change le résultat.
- Une erreur de syntaxe (faute d'écriture) empêche l'exécution.
- Un bon programme est lisible : un commentaire utile explique le *pourquoi*, pas le *quoi*.

## JavaScript
```js
// Commentaire sur une ligne
/* Commentaire
   sur plusieurs lignes */
console.log("Bonjour");   // chaque instruction finit par ; (recommandé)
console.log("Monde");
```
Exécution : `node fichier.js` ou console du navigateur.

## Python
```python
# Commentaire sur une ligne
print("Bonjour")   # pas de point-virgule
print("Monde")
```
Python utilise l'**indentation** (4 espaces) pour structurer le code. Exécution : `python3 fichier.py`.

## C
```c
#include <stdio.h>          // inclut la bibliothèque d'entrées/sorties

int main(void) {            // point d'entrée du programme
    printf("Bonjour\n");    // \n = retour à la ligne
    printf("Monde\n");
    return 0;               // 0 = tout s'est bien passé
}
```
Compilation : `gcc fichier.c -o programme` puis `./programme`. Le ; est **obligatoire**.

## C++
```cpp
#include <iostream>
using namespace std;

int main() {
    cout << "Bonjour" << endl;
    cout << "Monde" << endl;
    return 0;
}
```
Compilation : `g++ fichier.cpp -o programme`.

## HTML
HTML n'est pas un langage de programmation : il **décrit** une page. Chaque élément est lu de haut en bas, mais il n'y a pas d'exécution d'ordres.
```html
<!DOCTYPE html>
<html lang="fr">
  <head><meta charset="UTF-8"><title>Ma page</title></head>
  <body>
    <!-- Commentaire HTML -->
    <h1>Bonjour</h1>
    <p>Monde</p>
  </body>
</html>
```

## CSS
CSS décrit l'**apparence**. Chaque règle est une déclaration `propriété: valeur;`.
```css
/* Commentaire CSS */
h1 {
  color: navy;
  font-size: 2rem;
}
```

## Bash (optionnel)
```bash
#!/bin/bash
# Commentaire
echo "Bonjour"
echo "Monde"
```
Exécution : `chmod +x script.sh` puis `./script.sh`.

## À retenir
Séquence + commentaires. Tout le reste (variables, conditions, boucles...) s'ajoute à cette base.

## Exercices
1. Affiche ton prénom puis ton âge sur deux lignes.
2. Intervertis l'ordre de deux instructions et observe le résultat.
3. Provoque volontairement une erreur de syntaxe et lis le message.
