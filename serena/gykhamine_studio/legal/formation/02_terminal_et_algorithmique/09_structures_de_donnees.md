# 09 — Les structures de données

## L'idée
Le choix de la structure décide de la vitesse de l'algorithme. Chacune a ses opérations rapides et ses opérations lentes.

## Liste (tableau dynamique)
Accès par position O(1), ajout à la fin O(1), insertion au début O(n).
```python
L = [4, 8, 15]
L.append(16)
L[0]
```

## Pile (LIFO : dernier entré, premier sorti)
Comme une pile d'assiettes. Usages : annuler/refaire, parenthèses équilibrées, récursion.
```python
pile = []
pile.append("a")
pile.append("b")
pile.pop()     # "b"

def equilibre(s):
    pile = []
    for c in s:
        if c in "([{":
            pile.append(c)
        elif c in ")]}":
            if not pile or "([{".index(pile.pop()) != ")]}".index(c):
                return False
    return not pile
```

## File (FIFO : premier entré, premier sorti)
Comme une file d'attente. Usages : tâches à traiter dans l'ordre, parcours en largeur.
```python
from collections import deque
file = deque()
file.append("a")
file.append("b")
file.popleft()    # "a" — O(1) (pas list.pop(0), qui est O(n))
```

## Dictionnaire et ensemble (table de hachage)
Recherche, ajout, suppression en O(1) en moyenne. Les clés doivent être hachables (`str`, `int`, `tuple`).
```python
age = {"Ana": 31, "Paul": 27}
age["Ana"]
"Paul" in age

mots = {"chat", "chien"}
"chat" in mots
```
Compter des occurrences :
```python
from collections import Counter
Counter("banane")   # {'a': 3, 'n': 2, 'b': 1, 'e': 1}
```

## Arbre
Des **nœuds** reliés en hiérarchie (racine, enfants, feuilles). Exemples : dossiers, HTML.
```python
class Noeud:
    def __init__(self, valeur):
        self.valeur = valeur
        self.enfants = []

def taille(n):
    return 1 + sum(taille(e) for e in n.enfants)
```

## Graphe
Des **sommets** reliés par des **arêtes** : réseau routier, amis, pages web.
```python
graphe = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}
```

## Choisir
| Besoin | Structure |
|---|---|
| Accès par position | liste |
| Dernier ajouté d'abord | pile |
| Premier arrivé d'abord | file |
| Retrouver par clé, tester l'appartenance | dictionnaire, ensemble |
| Hiérarchie | arbre |
| Relations quelconques | graphe |
