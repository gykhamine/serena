# 03 — Qu'est-ce qu'un algorithme ?

## L'idée
Un **algorithme** est une suite **finie** d'étapes **précises** qui transforme des **données d'entrée** en un **résultat**. Une recette de cuisine en est un : ingrédients (entrées), étapes, plat (sortie).

## Les qualités attendues
- **Finitude** : il se termine toujours.
- **Précision** : chaque étape est sans ambiguïté.
- **Correction** : il donne le bon résultat pour toute entrée valide.
- **Efficacité** : il n'utilise pas plus de temps ni de mémoire que nécessaire.

## Démarche pour en construire un
1. Comprendre le problème : quelles entrées ? quel résultat ?
2. Prendre des exemples à la main, y compris les cas limites (liste vide, un seul élément).
3. Décrire les étapes en **pseudo-code** (langage de tous les jours, structuré).
4. Traduire dans un langage.
5. Tester avec les exemples du point 2.

## Pseudo-code → Python
Problème : trouver le plus grand nombre d'une liste.
```text
ENTRÉE : liste L non vide
max ← premier élément de L
POUR chaque x dans L :
    SI x > max ALORS max ← x
SORTIE : max
```
```python
def plus_grand(L):
    m = L[0]
    for x in L:
        if x > m:
            m = x
    return m

print(plus_grand([4, 9, 2]))   # 9
```

## Vérifier avec une trace
| x | m |
|---|---|
| 4 | 4 |
| 9 | 9 |
| 2 | 9 |

Dérouler à la main sur un petit exemple révèle presque tous les bugs.

## Erreurs fréquentes
- Oublier le cas limite (liste vide : `L[0]` plante).
- Étapes vagues (« trier » sans dire comment).
- Tester un seul exemple.
