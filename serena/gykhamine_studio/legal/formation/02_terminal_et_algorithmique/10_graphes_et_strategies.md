# 10 — Parcours de graphes et grandes stratégies

## Parcours en largeur (BFS)
On visite d'abord les voisins proches, avec une **file**. Il donne le **plus court chemin** en nombre d'arêtes.
```python
from collections import deque

def plus_court(graphe, depart, arrivee):
    file = deque([[depart]])
    vus = {depart}
    while file:
        chemin = file.popleft()
        s = chemin[-1]
        if s == arrivee:
            return chemin
        for v in graphe[s]:
            if v not in vus:
                vus.add(v)
                file.append(chemin + [v])
    return None

g = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}
print(plus_court(g, "A", "D"))   # ['A', 'B', 'D']
```

## Parcours en profondeur (DFS)
On va au bout d'une branche avant de revenir, avec la **récursivité** (ou une pile).
```python
def dfs(graphe, s, vus=None):
    vus = vus if vus is not None else set()
    vus.add(s)
    for v in graphe[s]:
        if v not in vus:
            dfs(graphe, v, vus)
    return vus
```
Usages : détecter un cycle, trouver les composantes connexes, explorer un labyrinthe.

## Stratégie : glouton
À chaque étape, on prend le meilleur choix immédiat. Rapide, mais pas toujours optimal.
```python
def rendu(montant, pieces=(500, 200, 100, 50, 10)):
    res = []
    for p in pieces:
        while montant >= p:
            montant -= p
            res.append(p)
    return res
```
Correct pour certains systèmes de pièces, faux pour d'autres : toujours le démontrer.

## Stratégie : diviser pour régner
Couper en sous-problèmes indépendants, résoudre, recombiner : tri fusion, tri rapide, dichotomie.

## Stratégie : programmation dynamique
Quand les sous-problèmes **se répètent**, on stocke leurs réponses.
```python
def chemins(lignes, colonnes):          # chemins dans une grille (droite / bas)
    t = [[1] * colonnes for _ in range(lignes)]
    for i in range(1, lignes):
        for j in range(1, colonnes):
            t[i][j] = t[i - 1][j] + t[i][j - 1]
    return t[-1][-1]
```

## Stratégie : force brute
Tout essayer. Simple et sûre, mais souvent trop lente : à réserver aux petits cas ou comme **référence** pour vérifier un algorithme plus malin.

## Choisir
| Situation | Piste |
|---|---|
| Plus court chemin sans poids | BFS |
| Explorer, détecter des cycles | DFS |
| Choix local évident | glouton (à prouver) |
| Sous-problèmes indépendants | diviser pour régner |
| Sous-problèmes répétés | programmation dynamique ou mémoïsation |
