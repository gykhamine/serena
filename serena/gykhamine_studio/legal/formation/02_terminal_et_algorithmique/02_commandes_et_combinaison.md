# 02 — Les commandes et leur combinaison

## L'idée
Chaque commande Linux fait **une seule chose, bien**. La puissance vient de leur **combinaison** : la sortie de l'une devient l'entrée de la suivante.

## Commandes de traitement de texte
```bash
grep "erreur" journal.log        # lignes contenant « erreur »
grep -i -n "erreur" journal.log  # sans casse, avec numéros de ligne
sort noms.txt                    # trie
sort -n nombres.txt              # tri numérique
uniq -c                          # compte les lignes identiques consécutives
wc -l fichier.txt                # nombre de lignes
cut -d',' -f2 donnees.csv        # 2e colonne d'un CSV
tr 'a-z' 'A-Z'                   # minuscules → majuscules
find . -name "*.py"              # cherche des fichiers
```

## Les trois flux
Chaque programme a une **entrée** (stdin, 0), une **sortie** (stdout, 1) et une sortie d'**erreurs** (stderr, 2).

## Les redirections
```bash
ls > liste.txt          # écrase le fichier avec la sortie
ls >> liste.txt         # ajoute à la fin
sort < noms.txt         # lit l'entrée depuis un fichier
commande 2> erreurs.txt # redirige seulement les erreurs
commande > tout.txt 2>&1   # sortie et erreurs dans le même fichier
commande > /dev/null    # jette la sortie
```

## Le tube `|`
```bash
cat journal.log | grep "erreur" | sort | uniq -c | sort -nr | head -3
```
Lecture de gauche à droite : lire → garder les erreurs → trier → compter → trier par nombre décroissant → garder les 3 premières.

## Enchaîner selon le résultat
Chaque commande renvoie un **code de sortie** (`0` = réussi), lisible avec `$?`.
```bash
mkdir rapport && cd rapport     # la 2e s'exécute seulement si la 1re réussit
cd absent || echo "introuvable" # la 2e s'exécute seulement si la 1re échoue
date ; whoami                   # les deux, quoi qu'il arrive
```

## Substitution et boucles
```bash
echo "Nous sommes le $(date +%d/%m/%Y)"     # $( ) insère le résultat
for f in *.txt; do wc -l "$f"; done          # répète pour chaque fichier
find . -name "*.log" | xargs grep -l "erreur"   # transforme une liste en arguments
```

## Écrire une combinaison pas à pas
1. Lancer la première commande seule et regarder la sortie.
2. Ajouter un tube, relancer, vérifier.
3. Répéter jusqu'au résultat voulu.
4. Seulement ensuite, l'enregistrer dans un script ou un alias.
