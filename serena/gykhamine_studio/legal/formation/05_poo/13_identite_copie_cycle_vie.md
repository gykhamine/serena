# 13 — Identité, copie et cycle de vie des objets

## Identité, égalité
```python
a = [1, 2]
b = [1, 2]
c = a
print(a == b, a is b, a is c)     # True False True
print(id(a) == id(c))             # True
```
`==` compare les **valeurs** (`__eq__`) ; `is` compare l'**identité** (même objet en mémoire). Utiliser `is` uniquement avec `None`, `True`, `False` ou les singletons.

## Copie d'objets (Python)
```python
import copy
class Equipe:
    def __init__(self, noms): self.noms = noms
e1 = Equipe(["a", "b"])
e2 = e1                      # même objet
e3 = copy.copy(e1)           # copie SUPERFICIELLE : e3.noms est la MÊME liste
e4 = copy.deepcopy(e1)       # copie PROFONDE : tout est dupliqué
e1.noms.append("c")
print(e3.noms, e4.noms)      # ['a', 'b', 'c'] ['a', 'b']
```
Personnaliser :
```python
class Modele:
    def __copy__(self): ...
    def __deepcopy__(self, memo): ...     # memo évite les boucles infinies (cycles)
```

## Cycle de vie (Python)
1. **Création** : `__new__` puis `__init__`.
2. **Vie** : l'objet est référencé par des variables.
3. **Destruction** : quand plus aucune référence n'existe (compteur de références à 0), l'objet est libéré. Un **ramasse-miettes** (`gc`) traite en plus les **cycles de références**.
```python
class Ressource:
    def __init__(self, nom): self.nom = nom; print("créé", nom)
    def __del__(self): print("détruit", self.nom)    # finaliseur : timing NON garanti
r = Ressource("A")
del r                        # détruit immédiatement en CPython (pas garanti ailleurs)
```
**Ne comptez pas sur `__del__`** pour libérer des ressources critiques (fichiers, connexions). Utilisez un **gestionnaire de contexte** :
```python
class Connexion:
    def __enter__(self): print("ouverte"); return self
    def __exit__(self, *exc): print("fermée")
with Connexion() as c:
    pass                     # fermée même en cas d'erreur
```
Ou `contextlib` :
```python
from contextlib import contextmanager
@contextmanager
def ouverte():
    print("ouverte")
    try: yield
    finally: print("fermée")
```

### Références faibles
```python
import weakref, gc
class Noeud: pass
n = Noeud()
ref = weakref.ref(n)         # ne maintient PAS l'objet en vie
print(ref() is n)            # True
del n; gc.collect()
print(ref())                 # None
```
Utile pour les caches et pour éviter les cycles (`parent` ↔ `enfant`).

### Compter les références
```python
import sys
x = []
print(sys.getrefcount(x))    # au moins 2 (un appel temporaire s'ajoute)
```

## JavaScript
```js
const a = { nom: "A", liste: [1, 2] };
const b = a;                              // même objet
const c = { ...a };                       // copie superficielle (liste partagée)
const d = structuredClone(a);             // copie profonde (pas de fonctions ni de classes)
console.log(a === b, a === c);

// Ramasse-miettes automatique : pas de destructeur
const faible = new WeakMap();             // clés collectables
let obj = {};
faible.set(obj, "meta");
obj = null;                               // l'entrée pourra disparaître
const ref = new WeakRef({ x: 1 });
console.log(ref.deref());
```
Pour libérer proprement : méthode `close()`/`dispose()`, `try ... finally`, ou la gestion explicite des ressources (`using`) lorsque disponible : à vérifier selon l'environnement.

## C : gestion manuelle de la mémoire
```c
#include <stdlib.h>
#include <string.h>
typedef struct { char *nom; int *valeurs; size_t n; } Objet;

Objet *objet_creer(const char *nom, size_t n) {
    Objet *o = calloc(1, sizeof *o);
    if (!o) return NULL;
    o->nom = malloc(strlen(nom) + 1);
    o->valeurs = calloc(n, sizeof(int));
    if (!o->nom || !o->valeurs) { free(o->nom); free(o->valeurs); free(o); return NULL; }
    strcpy(o->nom, nom);
    o->n = n;
    return o;
}
Objet *objet_copie_profonde(const Objet *s) {            // copie profonde manuelle
    Objet *c = objet_creer(s->nom, s->n);
    if (c) memcpy(c->valeurs, s->valeurs, s->n * sizeof(int));
    return c;
}
void objet_detruire(Objet *o) {                           // ordre : champs, puis objet
    if (!o) return;
    free(o->nom); free(o->valeurs); free(o);
}
```
Règles : chaque `malloc` a son `free` ; une seule entité est **propriétaire** d'un bloc ; mettre le pointeur à `NULL` après `free` ; contrôler avec `valgrind` ou `-fsanitize=address`. Problèmes classiques : fuite, double `free`, utilisation après `free`.

## À retenir
Python/JS : références + ramasse-miettes ; penser **copie superficielle vs profonde**. C : propriété et libération manuelles. Pour les ressources : `with` (Python), `try/finally` (JS), `free` (C).

## Exercices
1. Montre la différence entre `copy` et `deepcopy` sur une classe contenant une liste.
2. Écris un gestionnaire de contexte qui ouvre et ferme un fichier.
3. En C, écris `objet_detruire` et vérifie l'absence de fuites avec `valgrind`.
