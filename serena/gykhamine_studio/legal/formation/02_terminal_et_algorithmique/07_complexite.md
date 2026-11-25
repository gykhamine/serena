# 07 — La complexité

## L'idée
Mesurer **comment le coût croît avec la taille `n` des données**, pas en secondes (qui dépendent de la machine). On compte les opérations, et on ne garde que le terme dominant : **notation O**.

## Les classes courantes
| Notation | Nom | Exemple | n = 1 000 000 |
|---|---|---|---|
| O(1) | constant | lire `L[i]`, `d[cle]` | 1 |
| O(log n) | logarithmique | dichotomie | ~20 |
| O(n) | linéaire | parcourir une liste | 10⁶ |
| O(n log n) | quasi-linéaire | tri fusion | ~2·10⁷ |
| O(n²) | quadratique | deux boucles imbriquées | 10¹² |
| O(2ⁿ) | exponentiel | tous les sous-ensembles | inutilisable |

## Lire la complexité dans le code
```python
for x in L:            # n tours
    ...                # → O(n)

for x in L:            # n tours
    for y in L:        # n tours chacun
        ...            # → O(n²)

while n > 1:           # n est divisé par 2 à chaque tour
    n //= 2            # → O(log n)
```
Boucles successives : on **additionne** (le plus grand gagne). Boucles imbriquées : on **multiplie**.

## Temps et mémoire
Un algorithme peut gagner du temps en dépensant de la mémoire (ex. un `set` pour tester l'appartenance en O(1)).
```python
# O(n²) : pour chaque x, on parcourt la liste
doublons = [x for x in L if L.count(x) > 1]

# O(n) : un ensemble des valeurs déjà vues
vus, doublons = set(), set()
for x in L:
    (doublons if x in vus else vus).add(x)
```

## Mesurer
```python
import time
t = time.perf_counter()
fonction(donnees)
print(time.perf_counter() - t)
```
Mesurer pour de vrai avant d'optimiser : on n'optimise que ce qui est lent.

## Erreurs fréquentes
- Confondre « rapide sur mon petit test » et « bon algorithme ».
- Cacher un O(n) dans une boucle (`x in liste`, `L.pop(0)`, `L.insert(0, x)`).
