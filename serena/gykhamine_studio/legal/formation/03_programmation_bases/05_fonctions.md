# 05 — Les fonctions

## L'idée
Une **fonction** est un bloc de code nommé, réutilisable. Elle reçoit éventuellement des **paramètres** (entrées) et peut **retourner** une valeur (sortie). On la **définit** une fois, puis on l'**appelle** autant de fois que nécessaire.

## Points clés
- Évite la répétition (principe DRY : *Don't Repeat Yourself*).
- Une fonction fait **une chose** et porte un nom clair (verbe : `calculerTotal`).
- Les **variables locales** n'existent que dans la fonction (portée).
- Paramètre = nom dans la définition ; **argument** = valeur passée à l'appel.

## JavaScript
```js
function additionner(a, b) {
  return a + b;
}
const carre = (x) => x * x;                  // fonction fléchée
function saluer(nom = "ami") { return `Salut ${nom}`; }   // valeur par défaut

console.log(additionner(2, 3));   // 5
console.log(carre(4));            // 16
console.log(saluer());            // Salut ami
```

## Python
```python
def additionner(a, b):
    return a + b

def saluer(nom="ami"):
    return f"Salut {nom}"

carre = lambda x: x * x          # fonction anonyme courte

print(additionner(2, 3))
print(saluer(nom="Awa"))         # argument nommé
```
Une fonction sans `return` renvoie `None`.

## C
```c
#include <stdio.h>

int additionner(int a, int b) {   // type de retour, nom, paramètres typés
    return a + b;
}
void saluer(void) {               // void = ne retourne rien
    printf("Salut\n");
}
int main(void) {
    printf("%d\n", additionner(2, 3));
    saluer();
    return 0;
}
```
Une fonction doit être déclarée avant son utilisation (ou via un prototype : `int additionner(int, int);`). Les paramètres sont passés **par copie** ; pour modifier l'original on passe un **pointeur**.

## C++
```cpp
int additionner(int a, int b) { return a + b; }
void incrementer(int& x) { x++; }              // passage par référence
string saluer(string nom = "ami") { return "Salut " + nom; }
auto carre = [](int x) { return x * x; };       // lambda

int n = 5;
incrementer(n);                                 // n vaut 6
```
Le C++ permet la **surcharge** : plusieurs fonctions de même nom avec des paramètres différents.

## HTML
Pas de fonction. HTML déclenche des fonctions JavaScript via des événements :
```html
<button onclick="saluer()">Cliquer</button>
<script>function saluer() { alert("Salut"); }</script>
```

## CSS
Le CSS fournit des **fonctions intégrées** (on ne définit pas les siennes) :
```css
.boite {
  width: calc(100% - 40px);
  color: rgb(10 88 202);
  padding: clamp(8px, 2vw, 24px);
  background: linear-gradient(white, #eee);
}
```

## Bash (optionnel)
```bash
saluer() {
  local nom="${1:-ami}"      # $1 = premier argument, local = portée limitée
  echo "Salut $nom"
}
saluer Awa
additionner() { echo $(( $1 + $2 )); }
resultat=$(additionner 2 3)  # capture la sortie
```
Le code de retour (`return 0..255`) indique le succès ; les données se renvoient via `echo`.

## À retenir
Définir, appeler, paramétrer, retourner. Une fonction = une tâche réutilisable.

## Exercices
1. Écris `estPair(n)` qui retourne vrai ou faux.
2. Écris `maximum(a, b, c)`.
3. Réécris le calcul TTC du cours 02 sous forme de fonction.
