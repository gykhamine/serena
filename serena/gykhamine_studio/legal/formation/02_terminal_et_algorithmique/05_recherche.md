# 05 — Les algorithmes de recherche

## L'idée
Chercher une valeur dans une collection : renvoyer sa position, ou dire qu'elle est absente.

## Recherche linéaire
On regarde les éléments un par un. Fonctionne sur n'importe quelle liste.
```python
def chercher(L, cible):
    for i, x in enumerate(L):
        if x == cible:
            return i
    return -1

print(chercher([7, 3, 9], 9))   # 2
```
Coût : au pire `n` comparaisons.

## Recherche dichotomique (binaire)
Exige une liste **triée**. On regarde le milieu et on élimine la moitié à chaque fois.
```python
def dichotomie(L, cible):
    bas, haut = 0, len(L) - 1
    while bas <= haut:
        milieu = (bas + haut) // 2
        if L[milieu] == cible:
            return milieu
        if L[milieu] < cible:
            bas = milieu + 1
        else:
            haut = milieu - 1
    return -1

print(dichotomie([1, 3, 5, 8, 12], 8))   # 3
```
Coût : environ `log₂(n)` comparaisons — 1 000 000 d'éléments en 20 étapes.

## Comparaison
| Méthode | Liste triée requise | Coût au pire |
|---|---|---|
| Linéaire | non | n |
| Dichotomique | oui | log n |

## En Python
`x in L` (linéaire), `L.index(x)`, `bisect.bisect_left(L, x)` (dichotomie), `x in ensemble` (table de hachage, quasi instantané).

## Erreurs fréquentes
- Dichotomie sur une liste non triée.
- `bas <= haut` écrit `bas < haut` : on rate le dernier candidat.
- Oublier de traiter l'absence de la valeur.
