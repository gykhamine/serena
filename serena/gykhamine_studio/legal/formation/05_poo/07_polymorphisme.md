# 07 — Le polymorphisme

## Définition
Des objets de types différents répondent à **la même méthode** chacun à sa façon. Le code appelant n'a pas besoin de connaître le type exact.

## Python (principal)
### 1. Polymorphisme par héritage (redéfinition)
```python
class Forme:
    def aire(self): raise NotImplementedError
class Carre(Forme):
    def __init__(self, c): self.c = c
    def aire(self): return self.c ** 2
class Cercle(Forme):
    def __init__(self, r): self.r = r
    def aire(self): return 3.14159 * self.r ** 2

formes = [Carre(2), Cercle(1)]
print(sum(f.aire() for f in formes))     # aucun test de type !
```

### 2. Duck typing (« si ça cancane comme un canard... »)
Python ne demande pas d'héritage commun : il suffit d'avoir la bonne méthode.
```python
class Robot:
    def aire(self): return 0
print(Robot().aire())          # utilisable partout où .aire() est attendu
```
Exemple intégré : `len()` fonctionne sur tout objet qui possède `__len__`.

### 3. Polymorphisme d'opérateurs
```python
print(1 + 2, "a" + "b", [1] + [2])       # + a plusieurs sens
```
Voir README 10 pour définir ses propres opérateurs.

### 4. « Surcharge » de méthodes (il n'y en a pas en Python)
Une seconde définition **remplace** la première. On utilise plutôt :
```python
def additionner(a, b=0, *autres): return a + b + sum(autres)    # valeurs par défaut, *args

from functools import singledispatch
@singledispatch
def decrire(x): return "objet"
@decrire.register
def _(x: int): return "entier"
@decrire.register
def _(x: str): return "texte"
print(decrire(3), decrire("a"), decrire(2.5))     # entier texte objet
```
`singledispatchmethod` existe pour les méthodes de classe.

### 5. Éviter les tests de type
Mauvais : `if isinstance(f, Carre): ... elif isinstance(f, Cercle): ...`
Bon : appeler `f.aire()` et laisser l'objet décider.

## JavaScript
```js
class Forme { aire() { throw new Error("à implémenter"); } }
class Carre extends Forme { constructor(c) { super(); this.c = c; } aire() { return this.c ** 2; } }
class Cercle extends Forme { constructor(r) { super(); this.r = r; } aire() { return Math.PI * this.r ** 2; } }
console.log([new Carre(2), new Cercle(1)].map(f => f.aire()));

const robot = { aire: () => 0 };          // duck typing : un simple objet suffit
console.log([robot].map(f => f.aire()));
```
Pas de surcharge : on teste `typeof` / `arguments.length` ou on utilise des paramètres par défaut.

## C : pointeurs de fonctions (vtable)
```c
#include <stdio.h>
typedef struct Forme Forme;
struct Forme {
    double (*aire)(const Forme *);
    const char *nom;
};
typedef struct { Forme base; double c; } Carre;
typedef struct { Forme base; double r; } Cercle;

static double aire_carre(const Forme *f)  { return ((const Carre *)f)->c * ((const Carre *)f)->c; }
static double aire_cercle(const Forme *f) { return 3.14159265 * ((const Cercle *)f)->r * ((const Cercle *)f)->r; }

int main(void) {
    Carre  a = {{aire_carre,  "carre"},  2};
    Cercle b = {{aire_cercle, "cercle"}, 1};
    Forme *formes[] = { &a.base, &b.base };
    for (int i = 0; i < 2; i++)
        printf("%s : %.2f\n", formes[i]->nom, formes[i]->aire(formes[i]));
    return 0;
}
```
C'est exactement ce que fait un compilateur C++ avec les méthodes `virtual`.

## À retenir
Polymorphisme = même appel, comportements différents. Python/JS : héritage **ou** duck typing. C : pointeurs de fonctions.

## Exercices
1. Crée `Paiement` → `Carte`, `Especes`, `Mobile`, avec `payer(montant)`.
2. Écris une fonction qui accepte n'importe quel objet ayant `.payer()`.
3. Utilise `singledispatch` pour formater différents types.
