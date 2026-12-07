# 10 — Les entrées / sorties (afficher, lire, fichiers)

## L'idée
Un programme communique avec l'extérieur :
- **Sortie** : afficher un résultat, écrire dans un fichier.
- **Entrée** : lire ce que l'utilisateur tape, lire un fichier, recevoir des arguments.

Sans entrées/sorties, un programme serait inutile : on ne verrait jamais son résultat.

## Points clés
- Une entrée clavier est toujours reçue comme du **texte** : il faut la **convertir** en nombre si besoin.
- Toujours **fermer** un fichier après usage (ou utiliser une structure qui le fait seule).
- Valider les entrées : ne jamais faire confiance à ce que tape l'utilisateur (voir README 06 sur les exceptions).

## JavaScript (Node.js)
```js
console.log("Bonjour");                       // sortie

const readline = require("readline").createInterface({
  input: process.stdin, output: process.stdout
});
readline.question("Ton nom ? ", (nom) => {    // entrée
  console.log(`Salut ${nom}`);
  readline.close();
});

const fs = require("fs");
fs.writeFileSync("notes.txt", "Ligne 1\n");
const texte = fs.readFileSync("notes.txt", "utf8");
```
Dans un navigateur : `prompt("Nom ?")` et `alert()`, ou lecture d'un `<input>`.

## Python
```python
nom = input("Ton nom ? ")                # toujours du texte
age = int(input("Ton âge ? "))           # conversion en entier
print(f"Salut {nom}, {age} ans")

with open("notes.txt", "w", encoding="utf-8") as f:   # écriture
    f.write("Ligne 1\n")
with open("notes.txt", "r", encoding="utf-8") as f:   # lecture
    for ligne in f:
        print(ligne.strip())
```
`with` ferme automatiquement le fichier.

## C
```c
#include <stdio.h>
int main(void) {
    char nom[50];
    int age;
    printf("Ton nom et ton âge ? ");
    scanf("%49s %d", nom, &age);          // & : adresse de la variable
    printf("Salut %s, %d ans\n", nom, age);

    FILE *f = fopen("notes.txt", "w");
    if (f != NULL) {
        fprintf(f, "Ligne 1\n");
        fclose(f);
    }
    return 0;
}
```
Toujours limiter la taille lue (`%49s`) pour éviter de dépasser le tableau.

## C++
```cpp
#include <iostream>
#include <fstream>
#include <string>
using namespace std;
int main() {
    string nom; int age;
    cout << "Ton nom et ton âge ? ";
    cin >> nom >> age;
    cout << "Salut " << nom << ", " << age << " ans" << endl;

    ofstream out("notes.txt");            // écriture
    out << "Ligne 1\n";
    out.close();

    ifstream in("notes.txt");             // lecture
    string ligne;
    while (getline(in, ligne)) cout << ligne << "\n";
}
```

## HTML
HTML gère les **entrées utilisateur** via les formulaires :
```html
<form action="/envoyer" method="post">
  <label>Nom <input type="text" name="nom" required></label>
  <label>Âge <input type="number" name="age" min="0"></label>
  <button type="submit">Envoyer</button>
</form>
```
La sortie, c'est la page elle-même affichée par le navigateur.

## CSS
CSS contrôle la **présentation de la sortie** (couleurs, tailles, impression) et l'apparence des champs :
```css
input:invalid { border: 2px solid red; }
@media print { nav { display: none; } }   /* sortie imprimée */
```

## Bash (optionnel)
```bash
read -p "Ton nom ? " nom           # entrée
echo "Salut $nom"                  # sortie
echo "Ligne 1" > notes.txt         # écrit (écrase)
echo "Ligne 2" >> notes.txt        # ajoute
cat notes.txt
echo "Premier argument : $1"       # argument de la ligne de commande
ls | grep ".txt"                   # le tube (|) relie la sortie d'une commande à l'entrée d'une autre
```

## À retenir
Afficher, lire, convertir, valider, fermer. Tout programme utile échange des données avec le monde extérieur.

## Exercices
1. Demande deux nombres et affiche leur somme.
2. Écris une liste de prénoms dans un fichier puis relis-la.
3. Crée un formulaire HTML d'inscription (nom, email, âge).
