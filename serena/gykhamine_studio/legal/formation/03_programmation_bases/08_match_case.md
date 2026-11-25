# 08 — Match / case (sélection multiple)

## L'idée
Quand on compare **une même valeur** à plusieurs cas possibles, un enchaînement de `if / else if` devient lourd. Le **match/case** (ou `switch`) est plus clair : on liste les cas et leur action.

## Points clés
- Chaque `case` correspond à une valeur ; `default` (ou `_` en Python) couvre tous les autres cas.
- En JS, C et C++ : **ne pas oublier `break`**, sinon l'exécution « tombe » dans le cas suivant (*fall-through*).
- Python (3.10+) offre le **filtrage par motifs** (*pattern matching*), bien plus puissant.
- En C/C++, `switch` ne fonctionne qu'avec des entiers et caractères (pas des chaînes).

## JavaScript
```js
const jour = 3;
switch (jour) {
  case 1:
    console.log("Lundi");
    break;
  case 2:
  case 3:                      // plusieurs cas, même action
    console.log("Milieu de semaine");
    break;
  default:
    console.log("Autre");
}
```

## Python (3.10+)
```python
commande = "stop"
match commande:
    case "start":
        print("Démarrage")
    case "stop" | "arret":         # plusieurs valeurs
        print("Arrêt")
    case _:                         # défaut
        print("Inconnu")

point = (0, 5)
match point:
    case (0, y):                    # motif : destructure le tuple
        print(f"Sur l'axe Y à {y}")
    case (x, 0):
        print(f"Sur l'axe X à {x}")
    case (x, y) if x == y:          # avec condition (garde)
        print("Diagonale")
```
Pas de `break` : seul le premier cas qui correspond est exécuté.

## C
```c
int jour = 3;
switch (jour) {
    case 1:
        printf("Lundi\n");
        break;
    case 2:
    case 3:
        printf("Milieu de semaine\n");
        break;
    default:
        printf("Autre\n");
}
```

## C++
```cpp
char choix = 'b';
switch (choix) {
    case 'a': cout << "Option A\n"; break;
    case 'b': cout << "Option B\n"; break;
    default:  cout << "Inconnu\n";
}
```
`C++17` : `[[fallthrough]];` indique que le passage au cas suivant est voulu.

## HTML
Pas de sélection multiple. L'élément `<select>` propose un choix parmi plusieurs options (c'est un contrôle de formulaire, pas du code) :
```html
<select name="jour"><option value="1">Lundi</option><option value="2">Mardi</option></select>
```

## CSS
Les **sélecteurs d'attribut** appliquent un style différent selon la valeur :
```css
[data-statut="ok"]     { color: green; }
[data-statut="erreur"] { color: red; }
[data-statut="attente"]{ color: orange; }
```

## Bash (optionnel)
```bash
commande="stop"
case "$commande" in
  start)        echo "Démarrage" ;;
  stop|arret)   echo "Arrêt" ;;
  *.txt)        echo "Fichier texte" ;;     # motifs possibles
  *)            echo "Inconnu" ;;
esac
```
Chaque cas se termine par `;;`, la fin du bloc par `esac`.

## À retenir
Une valeur, plusieurs cas, un cas par défaut. Attention au `break` hors Python.

## Exercices
1. Convertis un numéro de mois (1 à 12) en nom de mois.
2. Fais un mini menu : 1 = ajouter, 2 = supprimer, 3 = quitter.
3. En Python, écris un `match` qui reconnaît une liste vide, d'un élément, de plusieurs éléments.
