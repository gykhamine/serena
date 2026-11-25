# 12 — Lier C et C++ : `extern "C"`, ABI, bibliothèques partagées

Projet de référence : `exemples/cpp12_pont/` (`compteur.hpp`, `api.h`, `api.cpp`, `test_c.c`, `test.py`) — compilé, exécuté depuis **C** et depuis **Python** (`ctypes`).

C'est **le** chapitre-charnière du cours : il explique **pourquoi** C est la langue commune de tous les langages, et comment **un coeur C++** peut être exposé comme une **API C**.

## 1. Le problème : les noms décorés (*name mangling*)
C++ permet la **surcharge** (`carre(int)` et `carre(double)`). Pour que l'éditeur de liens distingue les deux, le compilateur **encode les types dans le nom du symbole** :
```cpp
int    carre(int x)    { return x * x; }
double carre(double x) { return x * x; }
```
```text
$ g++ -c m.cpp -o m.o
$ nm m.o | grep ' T '
0000000000000013 T _Z5carred          ← carre(double)
0000000000000000 T _Z5carrei          ← carre(int)
$ nm -C m.o | grep ' T '              ← -C : « démêler » (demangle)
0000000000000013 T carre(double)
0000000000000000 T carre(int)
```
C n'a **pas** de surcharge : le symbole d'une fonction C `carre` s'appelle simplement `carre`. Donc :
- Du C++ qui déclare `int carre(int)` **cherche** `_Z5carrei`, introuvable dans une bibliothèque **C** (`carre`) → **`undefined reference to carre(int)`**.
- Du C qui appelle une fonction **C++** cherche `carre`, introuvable → **`undefined reference to carre`**.

Ce décor est aussi **spécifique au compilateur** (le schéma d'Itanium est utilisé par GCC et Clang, MSVC en a un autre) : **aucun autre langage ne peut appeler directement du C++**.

## 2. `extern "C"` : désactiver la décoration
```cpp
extern "C" int carre_c(int x);          // une déclaration
extern "C" {                            // ou un bloc
    int  f(int);
    void g(void);
}
```
- `extern "C"` indique au compilateur C++ : « **cette fonction a le nom et la convention d'appel de C** » : pas de décoration, **pas de surcharge**, pas de membres de classe, pas de templates.
- Ne change que **le nom et la convention** ; le **corps** peut être du C++ complet (classes, STL, exceptions…).

### Le motif standard d'un en-tête partageable C **et** C++
```c
/* api.h */
#ifndef API_H
#define API_H
#include <stddef.h>

#ifdef __cplusplus
extern "C" {                             /* visible seulement par un compilateur C++ */
#endif

typedef struct compteur compteur_t;      /* type OPAQUE : C ne voit pas le contenu */

compteur_t *compteur_creer(void);
void        compteur_detruire(compteur_t *c);
int         compteur_ajouter(compteur_t *c, int v);     /* 0 = ok, -1 = erreur */
long        compteur_somme(const compteur_t *c);
size_t      compteur_taille(const compteur_t *c);

#ifdef __cplusplus
}
#endif
#endif
```
`__cplusplus` n'est défini **que** par un compilateur C++ (valeurs : `201703L` = C++17, `202002L` = C++20). **Tous** les en-têtes de la bibliothèque standard C du système (`<stdio.h>`…) suivent ce motif, c'est pourquoi on peut les inclure depuis du C++.

Inclure un en-tête C **tiers** qui **n'a pas** ce motif depuis du C++ :
```cpp
extern "C" {
#include "vieille_lib.h"
}
```

## 3. Le coeur C++ derrière une façade C
### Côté C++ : une vraie classe
```cpp
// compteur.hpp
class Compteur {
    std::vector<int> valeurs_;
public:
    void ajouter(int v) { valeurs_.push_back(v); }
    long somme() const { long s = 0; for (int v : valeurs_) s += v; return s; }
    std::size_t taille() const { return valeurs_.size(); }
    std::string resume() const { return std::to_string(taille()) + " valeurs, somme " + std::to_string(somme()); }
};
```
### La façade : `api.cpp`
```cpp
#include "api.h"
#include "compteur.hpp"
#include <new>

struct compteur { Compteur c; };         // la définition réelle, cachée dans le .cpp

extern "C" {
compteur_t *compteur_creer(void) { return new (std::nothrow) compteur; }
void compteur_detruire(compteur_t *c) { delete c; }
int compteur_ajouter(compteur_t *c, int v) {
    try { c->c.ajouter(v); return 0; }               // aucune exception ne doit traverser vers C
    catch (...) { return -1; }
}
long   compteur_somme(const compteur_t *c)  { return c->c.somme(); }
size_t compteur_taille(const compteur_t *c) { return c->c.taille(); }
}
```
Les **quatre règles** de cette façade :
| Règle | Pourquoi |
|---|---|
| **Type opaque** (`struct compteur;` + pointeur) | l'appelant (C, Python, Rust…) **ne voit pas** les membres C++ → liberté de les changer sans casser le binaire (**ABI stable**) |
| **Fonctions `xxx_creer` / `xxx_detruire`** | propriété explicite (chapitre 04) ; le `new`/`delete` reste **côté C++** |
| **Aucune exception ne franchit la frontière** | traverser du code C avec une exception = **comportement indéfini** (`std::terminate` ou pire) → `try { … } catch (...) { return code; }` |
| **Types simples seulement** (`int`, `long`, `double`, `size_t`, pointeurs, `struct` POD) | pas de `std::string`, `std::vector`, références, classes dans l'interface |

### Compilation
```bash
g++ -std=c++20 -Wall -Wextra -fPIC -shared api.cpp -o libpont.so
nm -D libpont.so | grep ' T '
# 0000000000003ac9 T compteur_ajouter       ← noms C : pas de _Z…
# 0000000000003a59 T compteur_creer
# 0000000000003a93 T compteur_detruire
# 0000000000003b15 T compteur_somme
# 0000000000003b33 T compteur_taille
```
Les cinq fonctions sont **exportées avec des noms C purs** (vérifié).

**Subtilité vérifiée** : `api.cpp` inclut `api.h`, dont les déclarations sont déjà dans `extern "C"`. Une fonction **déclarée** `extern "C"` **reste** `extern "C"` à sa définition : en retirant le bloc `extern "C" { … }` de `api.cpp`, les noms **restent** propres (`compteur_creer`). C'est la raison pour laquelle **un `.cpp` doit inclure son propre en-tête** : l'en-tête **impose** la liaison C. Si l'on retire **aussi** l'`#include "api.h"`, `nm -D` montre alors `_Z14compteur_creerv`, `_Z14compteur_sommePK8compteur`… et le programme C ne lie plus.

### Utilisation depuis **C** (vérifiée)
```c
#include <stdio.h>
#include "api.h"
int main(void) {
    compteur_t *c = compteur_creer();
    if (!c) return 1;
    for (int i = 1; i <= 4; i++) compteur_ajouter(c, i * 10);
    printf("C : %zu valeurs, somme %ld\n", compteur_taille(c), compteur_somme(c));
    compteur_detruire(c);
    return 0;
}
```
```bash
gcc -std=c17 -Wall -Wextra test_c.c -L. -lpont -o test_c
LD_LIBRARY_PATH=. ./test_c
# C : 4 valeurs, somme 100
```
Remarque : le **programme C est lié avec `gcc`**, et malgré tout il fonctionne car **`libpont.so`** porte déjà ses propres dépendances (`libstdc++.so`) : `ldd libpont.so` les montre.

### Utilisation depuis **Python** (aperçu, vérifié)
```python
import ctypes, pathlib
lib = ctypes.CDLL(str(pathlib.Path(__file__).with_name("libpont.so")))
lib.compteur_creer.restype = ctypes.c_void_p
lib.compteur_detruire.argtypes = [ctypes.c_void_p]
lib.compteur_ajouter.argtypes = [ctypes.c_void_p, ctypes.c_int]
lib.compteur_somme.argtypes = [ctypes.c_void_p]
lib.compteur_somme.restype = ctypes.c_long
c = lib.compteur_creer()
for v in (1, 2, 3): lib.compteur_ajouter(c, v)
print("Python : somme =", lib.compteur_somme(c))      # Python : somme = 6
lib.compteur_detruire(c)
```
**Déclarer `restype`/`argtypes`** : sans cela, `ctypes` suppose `int` partout et **tronque les pointeurs 64 bits** (plantage aléatoire). On y reviendra en détail dans la partie « Python » du cours.

## 4. L'ABI : l'interface **binaire**
- **API** : ce qu'on écrit (en-têtes, signatures). **ABI** : ce qui **existe dans le binaire** (noms de symboles, tailles et dispositions des `struct`, convention d'appel, registres).
- Pour du C sur Linux x86-64 : **System V AMD64 ABI** : stable et partagée par tous les langages.
- **L'ABI C++ est fragile** : disposition des classes, vtables, `std::string`, exceptions… changent selon le compilateur **et sa version**.
- **`_GLIBCXX_USE_CXX11_ABI`** : GCC a deux ABI pour `std::string`/`std::list` ; mélanger des bibliothèques compilées avec l'une et l'autre → erreurs de lien **cryptiques** (`undefined reference … __cxx11::basic_string`). Compiler tout le projet avec les **mêmes** options.
- **Ne jamais exposer** `std::string`, `std::vector`, `std::function`, templates, exceptions ou classes dans une **API partagée** entre binaires compilés séparément ; exposer une **API C**.

| À la frontière C ↔ C++ | OK | À éviter |
|---|---|---|
| types | `int`, `double`, `size_t`, `T *`, `const char *`, `struct` POD, `enum` | `bool` en C (utiliser `int` ou `_Bool` avec soin), `std::*`, références |
| chaînes | `const char *` + `\0` ; ou `(const char *, size_t)` | `std::string` |
| tableaux | `(const double *, size_t)` | `std::vector` |
| objets | **handle opaque** + `creer`/`detruire` | classes visibles |
| erreurs | **code de retour** + sorties par pointeur | exceptions |
| rappels | `void (*cb)(int, void *ctx)` | `std::function` |

### Qui possède la mémoire ?
La règle d'or de l'interopérabilité : **celui qui alloue libère**, **avec la même bibliothèque**. Une mémoire allouée par la bibliothèque C++ (via `new`) doit être libérée **par elle** (`compteur_detruire`), **jamais** par `free()` côté appelant (allocateurs et tailles différents, voire autre runtime sous Windows).
Pour **renvoyer une chaîne** :
```c
const char *compteur_resume(const compteur_t *c);     /* pointe vers un tampon interne : valide jusqu'au prochain appel */
/* ou : */
int compteur_resume_ecrire(const compteur_t *c, char *buf, size_t taille);   /* l'appelant fournit le tampon */
```
La seconde est la plus **sûre** (l'appelant maîtrise la durée de vie).

## 5. Lier : qui est le **dernier** éditeur de liens ?
- Si le programme final contient du **C++**, **lier avec `g++`** (ou ajouter `-lstdc++`) : il ajoute `libstdc++`, `libm`, `libgcc_s`.
- Si un **exécutable C** utilise une bibliothèque **partagée** qui dépend de `libstdc++`, la dépendance est **résolue par le `.so`** : `gcc` suffit.
- Pour une bibliothèque **statique** C++ (`libx.a`) utilisée depuis un `main` C : lier avec **`g++`**, ou `gcc … -lstdc++`.
- `ldd` montre les dépendances ; `readelf -d` : `NEEDED libstdc++.so.6`.

## 6. Ordre d'initialisation et destruction (rappel)
- Les objets C++ **globaux** sont construits **avant** `main` (par le chargeur lorsqu'on charge un `.so`) et détruits **après** : ils peuvent s'exécuter **avant** que Python n'ait configuré quoi que ce soit.
- **L'ordre entre unités de compilation différentes n'est pas défini** (*static initialization order fiasco*) : préférer une **fonction** qui retourne une `static` locale (construite au premier appel).
```cpp
Compteur &global() { static Compteur c; return c; }    // initialisation paresseuse, thread-safe en C++11+
```

## 7. Appeler du C depuis du C++ : rien à craindre
```cpp
#include <cmath>
#include <cstdio>
#include "vec.h"          // en-tête C avec garde extern "C", ou l'inclure dans un bloc extern "C"
```
Mêmes règles que ci-dessus : inclure des en-têtes **C++-compatibles**, lier la bibliothèque C avec `-l`. **Attention** : un en-tête C qui utilise un **mot réservé C++** (`class`, `new`, `template`) comme **nom** de champ ne se compile pas en C++.

## 8. Visibilité et taille de l'API
```bash
g++ -std=c++20 -O2 -fPIC -fvisibility=hidden -shared api.cpp -o libpont.so
```
avec `__attribute__((visibility("default")))` (macro `API`) devant chaque fonction publique (chapitre 06). Résultat : une **surface exportée minimale**, des chargements plus rapides, pas de collisions de symboles avec d'autres bibliothèques.

## 9. Pièges de ce chapitre
| Symptôme | Cause |
|---|---|
| `undefined reference to 'f(int)'` depuis du C++ | l'en-tête **C** n'a pas `extern "C"` |
| `undefined reference to 'f'` depuis du C | la fonction C++ n'est **pas** `extern "C"` |
| plantage mystérieux dans Python | `argtypes`/`restype` absents : pointeurs **tronqués** sur 32 bits |
| `terminate called after throwing an instance of …` | exception qui a traversé la frontière C |
| `free(): invalid pointer` | `free` sur une mémoire allouée par `new` |
| `undefined symbol: _ZTV…` au chargement | classe sans définition de son premier membre virtuel (vtable absente) ; ou `.so` incomplet |
| erreurs `__cxx11` | **deux ABI** `std::string` mélangées |
| `symbol lookup error` / mauvais `.so` chargé | `LD_LIBRARY_PATH` pointe vers une ancienne version |

## À retenir
- C++ **décore** les noms (surcharge) ; **`extern "C"`** les rend **C**. C'est le **seul** moyen d'être appelé par C, Python, Rust, Go…
- En-tête partagé : `#ifdef __cplusplus extern "C" { … }`.
- Façade : **type opaque** + `creer`/`detruire` + **`try/catch(...)`** + types simples.
- **Pas d'exception** à travers la frontière ; **qui alloue libère**, avec la **même** bibliothèque.
- Lier avec **`g++`** si du C++ est présent ; **`nm -D`** et **`ldd`** pour contrôler.

## Exercices
1. Retire le bloc `extern "C"` de `api.cpp` (en gardant `#include "api.h"`), recompile, puis `nm -D libpont.so | grep compteur`. Que voit-on, et pourquoi ? Retire ensuite aussi l'`#include` : le test C lie-t-il encore ?
2. Ajoute `int compteur_resume_ecrire(const compteur_t *, char *, size_t)` qui appelle `Compteur::resume()`, tronque proprement, retourne la longueur voulue (comme `snprintf`) et teste-la en C.
3. Fais lever une exception à `Compteur::ajouter` (p. ex. au-delà de 3 valeurs) et vérifie que l'API renvoie `-1` au lieu de terminer le programme.
4. Compile `libpont.so` avec `-fvisibility=hidden` et la macro `API` ; comparer `nm -D` avant/après.
