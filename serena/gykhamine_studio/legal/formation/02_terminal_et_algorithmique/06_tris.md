# 06 — Les algorithmes de tri

## L'idée
Ranger les éléments dans l'ordre. Trier d'abord rend ensuite la recherche rapide (dichotomie).

## Tri par sélection
On cherche le plus petit du reste et on le place en tête.
```python
def tri_selection(L):
    for i in range(len(L)):
        m = min(range(i, len(L)), key=lambda j: L[j])
        L[i], L[m] = L[m], L[i]
    return L
```

## Tri par insertion
On insère chaque élément à sa place dans la partie déjà triée (comme des cartes en main).
```python
def tri_insertion(L):
    for i in range(1, len(L)):
        x, j = L[i], i - 1
        while j >= 0 and L[j] > x:
            L[j + 1] = L[j]
            j -= 1
        L[j + 1] = x
    return L
```

## Tri fusion
On coupe en deux, on trie chaque moitié, on **fusionne**.
```python
def tri_fusion(L):
    if len(L) <= 1:
        return L
    m = len(L) // 2
    g, d = tri_fusion(L[:m]), tri_fusion(L[m:])
    res = []
    while g and d:
        res.append(g.pop(0) if g[0] <= d[0] else d.pop(0))
    return res + g + d
```

## Tri rapide
On choisit un **pivot**, on sépare plus petits / plus grands, on recommence.
```python
def tri_rapide(L):
    if len(L) <= 1:
        return L
    p = L[0]
    return (tri_rapide([x for x in L[1:] if x < p]) + [p]
            + tri_rapide([x for x in L[1:] if x >= p]))
```

## Comparaison
| Tri | Moyen | Pire cas | Remarque |
|---|---|---|---|
| Sélection | n² | n² | simple |
| Insertion | n² | n² | très bon si presque trié |
| Fusion | n log n | n log n | stable, régulier |
| Rapide | n log n | n² | rapide en pratique |

## En pratique
```python
sorted(L)                      # nouvelle liste
L.sort(key=len, reverse=True)  # sur place, avec clé
```
Le tri de Python (Timsort) est stable : à clé égale, l'ordre d'origine est conservé.
