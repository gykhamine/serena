# 09 — Les collections (tableaux, listes, dictionnaires)

## L'idée
Une **collection** regroupe plusieurs valeurs dans une seule variable. On y accède par une **position** (indice, qui commence à **0**) ou par une **clé**.

Trois familles :
- **Tableau / liste** : suite ordonnée (`[10, 20, 30]`).
- **Dictionnaire / objet / map** : paires clé → valeur (`{"nom": "Awa"}`).
- **Ensemble** : valeurs uniques, sans ordre.

## Points clés
- Indices : le premier élément est à l'indice 0, le dernier à `taille - 1`.
- Sortir des limites provoque une erreur (ou un comportement indéfini en C !).
- Les boucles sont les meilleures amies des collections.

## JavaScript
```js
const nombres = [10, 20, 30];
nombres.push(40);                // ajoute à la fin
console.log(nombres[0], nombres.length);
const doubles = nombres.map(n => n * 2);
const grands = nombres.filter(n => n > 15);

const personne = { nom: "Awa", age: 30 };   // objet = dictionnaire
personne.ville = "Dakar";
console.log(personne["nom"]);

const unique = new Set([1, 2, 2, 3]);       // {1, 2, 3}
```

## Python
```python
nombres = [10, 20, 30]           # liste
nombres.append(40)
print(nombres[0], len(nombres), nombres[-1])   # -1 = dernier
doubles = [n * 2 for n in nombres]             # compréhension de liste

personne = {"nom": "Awa", "age": 30}           # dictionnaire
personne["ville"] = "Dakar"
for cle, valeur in personne.items():
    print(cle, valeur)

point = (3, 4)                   # tuple : non modifiable
unique = {1, 2, 2, 3}            # ensemble
print(nombres[1:3])              # découpage : [20, 30]
```

## C
```c
#include <stdio.h>
int main(void) {
    int nombres[3] = {10, 20, 30};          // taille fixe
    for (int i = 0; i < 3; i++) {
        printf("%d\n", nombres[i]);
    }
    char nom[] = "Awa";                      // chaîne = tableau de char
    printf("%s, longueur : %zu\n", nom, sizeof(nom) - 1);
    return 0;
}
```
Le tableau a une **taille fixe** décidée à la déclaration ; aucune vérification des limites n'est faite.

## C++
```cpp
#include <vector>
#include <map>
#include <set>
vector<int> nombres = {10, 20, 30};
nombres.push_back(40);
for (int n : nombres) cout << n << " ";

map<string, int> ages = {{"Awa", 30}, {"Moussa", 25}};
ages["Fatou"] = 28;
for (const auto& [nom, age] : ages) cout << nom << " " << age << "\n";

set<int> unique = {1, 2, 2, 3};
```
`vector` est un tableau dynamique : il grandit tout seul.

## HTML
HTML organise des collections d'éléments avec les listes et les tableaux :
```html
<ul><li>Pomme</li><li>Poire</li></ul>
<ol><li>Premier</li><li>Second</li></ol>
<table><tr><th>Nom</th><th>Âge</th></tr><tr><td>Awa</td><td>30</td></tr></table>
```

## CSS
CSS organise des collections d'éléments en **grilles** ou en **lignes** :
```css
ul { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
li:nth-child(odd) { background: #eee; }   /* 1er, 3e, 5e... */
```

## Bash (optionnel)
```bash
fruits=("pomme" "poire" "banane")
fruits+=("kiwi")
echo "${fruits[0]}"            # premier
echo "${#fruits[@]}"           # nombre d'éléments
for f in "${fruits[@]}"; do echo "$f"; done

declare -A ages=([Awa]=30 [Moussa]=25)   # tableau associatif
echo "${ages[Awa]}"
```

## À retenir
Indice ou clé → valeur. Liste pour l'ordre, dictionnaire pour associer, ensemble pour l'unicité.

## Exercices
1. Calcule la moyenne d'une liste de notes.
2. Trouve le plus grand élément sans utiliser de fonction toute faite.
3. Compte combien de fois chaque mot apparaît dans une phrase (dictionnaire).
