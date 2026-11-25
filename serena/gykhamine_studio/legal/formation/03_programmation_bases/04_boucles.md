# 04 — Les boucles

## L'idée
Une **boucle** répète un bloc d'instructions. Deux grandes familles :
- **Tant que** (`while`) : on répète tant qu'une condition est vraie.
- **Pour** (`for`) : on répète un nombre connu de fois ou pour chaque élément d'une collection.

## Points clés
- Toujours s'assurer que la condition finit par devenir fausse, sinon c'est une **boucle infinie**.
- `break` sort de la boucle ; `continue` passe à l'itération suivante.
- Un **compteur** est une variable qui évolue à chaque tour.

## JavaScript
```js
for (let i = 0; i < 5; i++) { console.log(i); }       // 0 à 4

let n = 3;
while (n > 0) { console.log(n); n--; }

do { console.log("au moins une fois"); } while (false);

for (const fruit of ["pomme", "poire"]) { console.log(fruit); }   // éléments
for (const cle in { a: 1, b: 2 }) { console.log(cle); }           // clés
```

## Python
```python
for i in range(5):            # 0 à 4
    print(i)

n = 3
while n > 0:
    print(n)
    n -= 1

for fruit in ["pomme", "poire"]:
    print(fruit)

for i in range(1, 10, 2):     # début, fin exclue, pas
    if i == 7:
        break
    print(i)
```
Pas de `do ... while` en Python.

## C
```c
for (int i = 0; i < 5; i++) { printf("%d\n", i); }

int n = 3;
while (n > 0) { printf("%d\n", n); n--; }

do { printf("au moins une fois\n"); } while (0);
```

## C++
```cpp
for (int i = 0; i < 5; i++) { cout << i << "\n"; }

vector<string> fruits = {"pomme", "poire"};   // #include <vector>
for (const string& f : fruits) { cout << f << "\n"; }   // pour chaque élément

int n = 3;
while (n > 0) { cout << n-- << "\n"; }
```

## HTML
Pas de boucle. Pour répéter, on écrit plusieurs éléments, ou on les génère avec JavaScript :
```html
<ul id="liste"></ul>
<script>
  for (let i = 1; i <= 3; i++) {
    document.getElementById("liste").innerHTML += `<li>Élément ${i}</li>`;
  }
</script>
```

## CSS
Pas de boucle à proprement parler. Quelques mécanismes de répétition :
```css
.grille { display: grid; grid-template-columns: repeat(3, 1fr); }  /* répète 3 colonnes */
.anim { animation: pulse 1s infinite; }                            /* animation répétée */
```

## Bash (optionnel)
```bash
for i in 1 2 3; do echo "$i"; done
for f in *.txt; do echo "Fichier : $f"; done
n=3
while [ "$n" -gt 0 ]; do echo "$n"; n=$((n - 1)); done
```

## À retenir
Boucle = répétition contrôlée par un compteur, une condition ou une collection.

## Exercices
1. Affiche la table de multiplication de 7.
2. Calcule la somme des nombres de 1 à 100.
3. Affiche les nombres pairs de 0 à 20 avec `continue`.
