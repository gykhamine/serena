# 09 — Les dictionnaires (associations clé → valeur)

## Définition
Collection de paires **clé → valeur**. On retrouve une valeur par sa clé, pas par sa position. Aussi appelé tableau associatif, table de hachage, map.

## Python (référence) — `dict`
```python
personne = {"nom": "Awa", "age": 30}
personne["ville"] = "Dakar"             # ajout / modification
print(personne["nom"])                   # KeyError si la clé n'existe pas
print(personne.get("email", "inconnu"))  # valeur par défaut sans erreur
del personne["age"]
print("nom" in personne)                 # test sur les CLÉS
for cle, valeur in personne.items():
    print(cle, valeur)
print(list(personne.keys()), list(personne.values()))
carres = {n: n * n for n in range(4)}   # compréhension : {0: 0, 1: 1, 2: 4, 3: 9}
fusion = {**personne, "pays": "Sénégal"}
from collections import Counter
print(Counter("banane"))                 # comptage prêt à l'emploi
```
- Les clés doivent être **hashables** (immuables) : `str`, `int`, `tuple` oui ; `list` non.
- Les clés sont **uniques**. Depuis Python 3.7, l'ordre d'insertion est conservé.

## JavaScript — `Object` et `Map`
```js
const personne = { nom: "Awa", age: 30 };
personne.ville = "Dakar";
console.log(personne["nom"], personne.age);
console.log("nom" in personne, Object.keys(personne));
for (const [cle, valeur] of Object.entries(personne)) console.log(cle, valeur);
delete personne.age;

const m = new Map();                     // clés de n'importe quel type
m.set("a", 1).set(42, "x");
console.log(m.get("a"), m.size, m.has(42));
```
Les clés d'un `Object` sont des chaînes (ou des symboles). `Map` accepte tout type de clé et garde l'ordre d'insertion.
Format d'échange : **JSON** (`JSON.stringify`, `JSON.parse`), équivalent du `json` de Python.

## C++
```cpp
#include <map>
#include <unordered_map>
map<string, int> ages = {{"Awa", 30}, {"Moussa", 25}};   // trié par clé
ages["Fatou"] = 28;
if (ages.count("Awa")) cout << ages.at("Awa");            // at() lève une exception si absent
for (const auto& [nom, age] : ages) cout << nom << " " << age << "\n";
ages.erase("Moussa");
unordered_map<string, int> rapide;       // table de hachage : accès moyen en O(1), sans ordre
```
Piège : `ages["inconnu"]` **crée** l'entrée avec la valeur 0. Types de clé et de valeur fixés à la déclaration.

## CSS
Pas de dictionnaire. Analogies : les **propriétés** d'une règle (`propriété: valeur`) ou les **attributs** HTML (`[data-statut="ok"]`).
```css
.carte { --titre: "Bienvenue"; --accent: #0a58ca; }   /* variables nommées */
```

## Exercices
1. Compte la fréquence de chaque mot d'une phrase.
2. Inverse un dictionnaire (valeurs ↔ clés).
3. Écris un petit annuaire (nom → téléphone) avec recherche.
