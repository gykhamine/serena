# 08 — La récursivité

## L'idée
Une fonction **s'appelle elle-même** sur un problème plus petit. Deux ingrédients obligatoires :
1. un **cas de base** (arrêt, sans appel) ;
2. un **appel récursif** qui se rapproche du cas de base.

## Exemple : factorielle
`n! = n × (n-1)!`, et `0! = 1`.
```python
def fact(n):
    if n == 0:              # cas de base
        return 1
    return n * fact(n - 1)  # problème plus petit

print(fact(5))   # 120
```
Déroulé : `fact(3)` → `3 * fact(2)` → `3 * 2 * fact(1)` → `3 * 2 * 1 * fact(0)` → 6.

## Parcourir une structure imbriquée
```python
def aplatir(x):
    if not isinstance(x, list):
        return [x]
    res = []
    for e in x:
        res += aplatir(e)
    return res

print(aplatir([1, [2, [3, 4]], 5]))   # [1, 2, 3, 4, 5]
```

## Les tours de Hanoï
```python
def hanoi(n, a, b, c):          # déplacer n disques de a vers c, via b
    if n == 0:
        return
    hanoi(n - 1, a, c, b)
    print(f"{a} → {c}")
    hanoi(n - 1, b, a, c)
```

## Piège : les appels répétés
```python
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)   # O(2ⁿ) : recalcule sans cesse
```
Solution : la **mémoïsation**, qui retient les résultats.
```python
from functools import lru_cache

@lru_cache(maxsize=None)
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)   # O(n)
```

## Limites
Python limite la profondeur (≈ 1000 appels, `sys.getrecursionlimit()`). Au-delà : `RecursionError` → passer à une boucle avec une pile.

## Erreurs fréquentes
- Cas de base oublié ou jamais atteint (récursion infinie).
- Appel récursif sur un problème qui ne diminue pas.
