# 04 — Les structures de contrôle

## L'idée
Tout algorithme se construit avec trois briques : la **séquence**, la **condition** et la **répétition**.

## Séquence
Les instructions s'exécutent dans l'ordre, l'une après l'autre.
```python
a = 5
b = a * 2
print(b)   # 10
```

## Condition
```python
note = 12
if note >= 16:
    mention = "très bien"
elif note >= 10:
    mention = "passable"
else:
    mention = "échec"
```
Conseil : écrire d'abord les cas dans l'ordre du plus précis au plus général.

## Répétition
```python
# Pour : nombre de tours connu
total = 0
for i in range(1, 6):
    total += i          # 1+2+3+4+5 = 15

# Tant que : on s'arrête quand la condition devient fausse
n = 27
etapes = 0
while n != 1:
    n = n // 2 if n % 2 == 0 else 3 * n + 1
    etapes += 1
```

## Schémas classiques
- **Accumulateur** : `total += x` (somme, produit, compteur).
- **Extremum** : garder le meilleur vu jusqu'ici.
- **Drapeau** : une variable booléenne qui retient « trouvé ».
- **Parcours avec condition** : filtrer les éléments.
```python
pairs = [x for x in range(10) if x % 2 == 0]
```

## L'invariant de boucle
Une propriété vraie **avant** et **après** chaque tour. Pour la somme : « `total` vaut la somme des éléments déjà vus ». Si l'invariant tient et que la boucle finit, le résultat est correct.

## Erreurs fréquentes
- Boucle infinie : la variable testée n'évolue pas.
- Décalage d'un cran (*off-by-one*) : `range(n)` va de 0 à n-1.
- Modifier une liste pendant qu'on la parcourt.
