# 06 — C : plusieurs fichiers, préprocesseur, bibliothèques, Makefile

Projet de référence : `exemples/c06_multifichiers/` (`vec.h`, `vec.c`, `main.c`, `Makefile`) — construit, exécuté, inspecté avec `nm` et `ldd`.

## 1. Le préprocesseur : un traitement **de texte**, avant le compilateur
Il ne connaît ni types ni fonctions : il **remplace du texte**.

| Directive | Rôle |
|---|---|
| `#include <x.h>` | recopie l'en-tête système (dossiers standards + `-I`) |
| `#include "x.h"` | cherche **d'abord** à côté du fichier, puis comme `<…>` |
| `#define N 10` | constante symbolique (remplacement de texte) |
| `#define CARRE(x) ((x)*(x))` | macro avec paramètres |
| `#undef N` | supprime |
| `#if`, `#ifdef`, `#ifndef`, `#elif`, `#else`, `#endif` | compilation **conditionnelle** |
| `#error "msg"`, `#warning "msg"` | message à la compilation |
| `#pragma once` | garde d'inclusion (non standard, très répandu) |
| `#` / `##` dans une macro | mise en chaîne / concaténation de jetons |

Macros prédéfinies utiles : `__FILE__`, `__LINE__`, `__func__` (C99), `__DATE__`, `__STDC_VERSION__`, `__GNUC__`, `__linux__`.

### Les pièges des macros
```c
#define CARRE(x) x * x
CARRE(2 + 3)         /* → 2 + 3 * 2 + 3 = 11, pas 25 ✗ */
#define CARRE(x) ((x) * (x))     /* ✓ parenthèses partout */
CARRE(i++)           /* ✗ i++ est évalué DEUX fois */
```
Préférer des **fonctions `static inline`** ou des **`enum`/`const`** aux macros ; réserver les macros à ce que seul le préprocesseur sait faire (gardes, `#ifdef`, `__FILE__`).

Macro à plusieurs instructions : `do { … } while (0)` (comme dans `stats.c`) pour qu'elle se comporte comme **une** instruction (compatible avec `if`/`else`).

## 2. Séparer **déclaration** (`.h`) et **définition** (`.c`)
```c
/* vec.h : le CONTRAT public */
#ifndef VEC_H
#define VEC_H
#include <stddef.h>
typedef struct { double x, y; } Vec2;
Vec2   vec_add(Vec2 a, Vec2 b);
double vec_norme(Vec2 v);
size_t vec_compteur(void);
#endif
```
```c
/* vec.c : l'IMPLÉMENTATION */
#include "vec.h"
#include <math.h>
static size_t appels = 0;                /* static : INVISIBLE hors de ce fichier */
Vec2 vec_add(Vec2 a, Vec2 b) { appels++; return (Vec2){ a.x + b.x, a.y + b.y }; }
double vec_norme(Vec2 v)     { appels++; return sqrt(v.x*v.x + v.y*v.y); }
size_t vec_compteur(void)    { return appels; }
```
| Dans le `.h` | Dans le `.c` |
|---|---|
| prototypes, `typedef`, `struct`, `enum`, `#define`, `extern`, `static inline` | **définitions** de fonctions et de variables, fonctions `static` |

**Règles d'or**
1. **Garde d'inclusion** (`#ifndef … #define … #endif` ou `#pragma once`) dans chaque `.h` : sinon une double inclusion cause *redefinition of …*.
2. Un `.c` **inclut son propre `.h` en premier** : cela prouve que l'en-tête est **autosuffisant**.
3. **Jamais de définition de variable ou de fonction dans un `.h`** (sauf `static inline`) : sinon `multiple definition` à l'édition de liens.
4. Variable partagée : `extern int compteur;` dans le `.h`, `int compteur = 0;` dans **un seul** `.c`. (Mieux : l'encapsuler derrière des fonctions.)
5. Ce qui n'a pas besoin d'être public est **`static`**. Le préfixe (`vec_`) évite les collisions de noms (C n'a pas d'espaces de noms).

### Visibilité des symboles (vérifié avec `nm`)
```text
$ nm vec.o
0000000000000000 b appels        ← minuscule b : local au fichier (static)
0000000000000000 T vec_add       ← majuscule T : exporté
0000000000000050 T vec_norme
0000000000000070 T vec_compteur
```
`appels` est en minuscule : l'éditeur de liens **ne la voit pas**.

## 3. Le Makefile complet du projet
```make
CC      = gcc
CFLAGS  = -std=c17 -Wall -Wextra -Wpedantic -O2 -g
LDLIBS  = -lm

all: app libvec.a libvec.so

app: main.o vec.o
	$(CC) $^ -o $@ $(LDLIBS)

libvec.a: vec.o                  # bibliothèque STATIQUE : archive de .o
	ar rcs $@ $^

vec.pic.o: vec.c vec.h           # version « position-independent » pour le .so
	$(CC) $(CFLAGS) -fPIC -c $< -o $@

libvec.so: vec.pic.o             # bibliothèque PARTAGÉE
	$(CC) -shared -o $@ $< $(LDLIBS)

%.o: %.c vec.h
	$(CC) $(CFLAGS) -c $< -o $@

clean:
	rm -f *.o app libvec.a libvec.so
.PHONY: all clean
```
| Élément | Sens |
|---|---|
| `cible: dépendances` puis **commande (tabulation)** | refait la cible si une dépendance est **plus récente** |
| `$@`, `$<`, `$^` | cible, première dépendance, toutes les dépendances |
| `%.o: %.c` | règle générique |
| `.PHONY` | cibles qui **ne sont pas des fichiers** (`all`, `clean`) |
| `make -j8` | 8 compilations **en parallèle** |
| `make -n` | **affiche** sans exécuter |
| `make VAR=valeur` | surcharge une variable (`make CFLAGS="-O0 -g"`) |

**Dépendances automatiques sur les en-têtes** : sans elles, modifier `vec.h` ne recompile pas ce qui en dépend (bug sournois). Solution standard :
```make
CFLAGS += -MMD -MP
-include $(wildcard *.d)
```
`-MMD` écrit un `.d` par objet listant ses en-têtes ; `-include` les relit.

## 4. Bibliothèque **statique** (`.a`) ou **partagée** (`.so`) ?
| | **Statique** `libx.a` | **Partagée** `libx.so` |
|---|---|---|
| Contenu | archive de fichiers `.o` (`ar rcs`) | un objet ELF chargeable |
| Lien | le code **est copié** dans l'exécutable | l'exécutable garde une **référence** |
| Exécutable | plus gros (`app_stat` : 18 032 o) ; **autonome** | plus petit (`app_dyn` : 16 064 o) ; **dépend** du `.so` |
| Mise à jour | recompiler l'exécutable | remplacer le `.so` (si l'interface ne change pas) |
| Compilation | normale | **`-fPIC`** obligatoire (code relogeable) |
| Utilisable par Python (`ctypes`) | **non** | **oui** (`ctypes.CDLL("libx.so")`) |

```bash
# statique
gcc main.c libvec.a -o app_stat -lm
# partagée : -L (où chercher), -l (nom sans « lib » ni « .so »)
gcc main.c -L. -lvec -o app_dyn -lm
LD_LIBRARY_PATH=. ldd app_dyn
#   libvec.so => ./libvec.so
#   libc.so.6 => /lib/x86_64-linux-gnu/libc.so.6
LD_LIBRARY_PATH=. ./app_dyn
```
Pour que le binaire retrouve **sans** variable d'environnement un `.so` placé à côté de lui :
```bash
gcc main.c -L. -lvec -Wl,-rpath,'$ORIGIN' -o app_dyn -lm
```

### Visibilité dans un `.so`
Par défaut, **tous** les symboles non `static` sont exportés. On limite la surface publique :
```c
#define API __attribute__((visibility("default")))
API double vec_norme(Vec2 v);
```
puis compiler avec `-fvisibility=hidden` : seul ce qui est marqué `API` est exporté. Vérification : `nm -D libvec.so | grep ' T '`.
**Piège vérifié** : si l'on ne marque `API` que `vec_norme`, l'édition de liens d'un programme qui utilise aussi `vec_add` échoue (`undefined reference to 'vec_add'`) — **toute** fonction publique doit porter la macro. Le `rpath` `$ORIGIN` a été contrôlé : le binaire s'exécute depuis un autre dossier (`readelf -d` montre `RUNPATH`).

### Versions : **SONAME**
```bash
gcc -shared -Wl,-soname,libvec.so.1 -o libvec.so.1.0.0 vec.pic.o
ln -s libvec.so.1.0.0 libvec.so.1     # nom d'exécution
ln -s libvec.so.1 libvec.so            # nom de compilation (-lvec)
```
Un changement **incompatible** de l'interface = nouveau SONAME (`.so.2`).

## 5. Les bibliothèques système : `pkg-config`
```bash
pkg-config --cflags --libs zlib        # -lz
gcc app.c -o app $(pkg-config --cflags --libs glib-2.0)
```
`pkg-config` fournit **`-I`**, **`-L`** et **`-l`** corrects ; indispensable pour GLib, GTK, OpenSSL, etc. Les en-têtes se trouvent dans le paquet **`-dev`** (`zlib1g-dev`, `libglib2.0-dev`).

## 6. Organisation conseillée d'un projet
```text
projet/
├── include/projet/      # en-têtes PUBLICS
├── src/                 # .c et .h privés
├── tests/               # programmes de test
├── Makefile
└── README.md
```
`-Iinclude` pour trouver les en-têtes publics.

## 7. Pièges de ce chapitre
| Symptôme | Cause |
|---|---|
| `multiple definition of …` | fonction ou variable **définie dans un `.h`** inclus par deux `.c` |
| `undefined reference to 'vec_norme'` | `vec.o` absent de la ligne de lien, ou `-lvec` avant les sources |
| modifie `vec.h`, rien ne change | dépendances d'en-têtes absentes (→ `-MMD -MP`) |
| `error while loading shared libraries: libvec.so` | `LD_LIBRARY_PATH` / `rpath` / `ldconfig` |
| `relocation R_X86_64_32 … recompile with -fPIC` | objet **non** compilé en `-fPIC` mis dans un `.so` |
| deux copies d'une variable globale | variable **définie** (et non `extern`) dans un `.h` |

## À retenir
- Préprocesseur = **texte** : parenthèses dans les macros, gardes dans les en-têtes.
- `.h` = déclarations ; `.c` = définitions ; `static` = privé ; préfixe = « espace de noms ».
- `.a` = copié dans l'exécutable ; **`.so` = `-fPIC -shared`**, partagé, **seul cas utilisable depuis Python**.
- `make` ne reconstruit que ce qui a changé ; ajouter **`-MMD -MP`** pour les en-têtes.
- `nm`, `ldd`, `readelf -d` pour **voir** ce qui est exporté et chargé.

## Exercices
1. Reprends `c06_multifichiers/`, ajoute `vec_sub` et `vec_dot` ; vérifie que `make` ne recompile **que** `vec.c` et `main.c`.
2. Ajoute `-MMD -MP` au Makefile, modifie `vec.h` et observe que `main.o` est bien reconstruit.
3. Compile `libvec.so` **sans** `-fPIC` ; lis l'erreur de l'éditeur de liens (si elle apparaît sur ton architecture).
4. Utilise `-fvisibility=hidden` et un macro `API` ; compare `nm -D` avant/après.
