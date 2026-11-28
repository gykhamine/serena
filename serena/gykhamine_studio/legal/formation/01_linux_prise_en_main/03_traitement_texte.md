# 03 — Lire, chercher et transformer du texte

## Pourquoi ?
Sous Linux, configuration, journaux et données sont du **texte**. Savoir le filtrer et le transformer est la compétence centrale du quotidien.

## Lire (Bash)
```bash
cat fichier.txt             # tout afficher
less fichier.txt            # défiler (q quitter, /mot chercher)
head -n 5 fichier.txt       # 5 premières lignes
tail -n 20 fichier.txt      # 20 dernières lignes
tail -f /var/log/messages   # suivre un journal en direct (Ctrl+C pour arrêter)
wc -l fichier.txt           # nombre de lignes (-w mots, -c octets)
```

## Chercher : `grep`
```bash
grep "erreur" app.log               # lignes contenant « erreur »
grep -i "erreur" app.log            # insensible à la casse
grep -n "erreur" app.log            # avec numéros de ligne
grep -v "debug" app.log             # lignes SANS « debug »
grep -c "erreur" app.log            # compter
grep -r "TODO" src/                 # récursif dans un dossier
grep -E "^(GET|POST) " acces.log    # expression régulière étendue
```
Quelques éléments d'expression régulière : `^` début, `$` fin, `.` n'importe quel caractère, `*` répétition, `[0-9]` chiffre, `|` ou.

## Transformer
```bash
sort noms.txt                       # trier
sort -n nombres.txt                 # tri numérique
sort noms.txt | uniq                # supprimer les doublons consécutifs
sort noms.txt | uniq -c | sort -rn  # compter les occurrences, les plus fréquentes en premier
cut -d: -f1 /etc/passwd             # colonne 1 d'un fichier séparé par « : »
sed 's/ancien/nouveau/g' f.txt      # remplacer (sans modifier le fichier)
sed -i 's/ancien/nouveau/g' f.txt   # remplacer DANS le fichier
awk '{print $1, $NF}' f.txt         # 1er et dernier champ de chaque ligne
awk -F, '$3 > 100 {s += $3} END {print s}' ventes.csv   # somme conditionnelle
tr 'a-z' 'A-Z' < f.txt              # majuscules
```
`sed -i` modifie le fichier : sauvegarder d'abord (`sed -i.bak ...`).

## Python
```python
import re, collections

with open("app.log", encoding="utf-8") as f:
    lignes = f.read().splitlines()

erreurs = [l for l in lignes if "erreur" in l.lower()]           # grep -i
print(len(erreurs), erreurs[:3])

motif = re.compile(r"^(GET|POST) ")
print([l for l in lignes if motif.match(l)][:3])                 # grep -E

compte = collections.Counter(l.split()[0] for l in lignes if l)  # sort | uniq -c
print(compte.most_common(5))
texte = "ancien ancien".replace("ancien", "nouveau")             # sed
```

## JavaScript (Node)
```js
const fs = require("fs");
const lignes = fs.readFileSync("app.log", "utf8").split("\n");
const erreurs = lignes.filter(l => /erreur/i.test(l));
console.log(erreurs.length);
const compte = {};
for (const l of lignes) { const k = l.split(" ")[0]; compte[k] = (compte[k] || 0) + 1; }
console.log(Object.entries(compte).sort((a, b) => b[1] - a[1]).slice(0, 5));
```

## C++
```cpp
#include <fstream>
#include <regex>
ifstream f("app.log");
string ligne; regex motif("erreur", regex::icase);
int n = 0;
while (getline(f, ligne)) if (regex_search(ligne, motif)) { cout << ligne << endl; ++n; }
cout << n << " erreurs" << endl;
```

## Un exemple complet : analyser un journal d'accès
```bash
# Les 5 adresses les plus actives (première colonne = adresse)
awk '{print $1}' acces.log | sort | uniq -c | sort -rn | head -5
```

## Pièges à retenir
- `uniq` ne supprime que les doublons **adjacents** : toujours `sort` avant.
- Les expressions régulières de `grep` simple, `grep -E` et de Python diffèrent légèrement.
- Les fins de ligne : Linux utilise `\n` ; un fichier venant de Windows contient `\r\n` (`dos2unix` ou `tr -d '\r'`).
- Lire un énorme fichier ligne par ligne (`for l in f`) plutôt que d'un bloc.

## Exercices
1. Compte combien de lignes de `/etc/passwd` finissent par `/bin/bash`.
2. Affiche les 10 mots les plus fréquents d'un texte (Bash, puis Python).
3. Remplace `http://` par `https://` dans un fichier, en gardant une sauvegarde.
