# 01 — La chaîne de compilation GCC

Toute la suite repose sur ce chapitre. Comprendre **quelle étape produit quelle erreur** économise des heures.

## 1. Les quatre étapes
Un `gcc fichier.c -o prog` enchaîne **quatre** programmes :

| # | Étape | Outil | Entrée → Sortie | Option pour s'arrêter après |
|---|---|---|---|---|
| 1 | **Préprocesseur** | `cpp` | `.c` → texte C (`#include`, `#define`, `#if` développés) | **`-E`** |
| 2 | **Compilation** | `cc1` / `cc1plus` | texte C → **assembleur** (`.s`) | **`-S`** |
| 3 | **Assemblage** | `as` | `.s` → **objet** `.o` (code machine non lié) | **`-c`** |
| 4 | **Édition de liens** | `ld` (via `collect2`) | `.o` + bibliothèques → **exécutable** | (aucune : c'est la fin) |

```bash
gcc -E c01_bonjour.c | wc -l        # 819 lignes : stdio.h a été recopié dedans
gcc -E -P c01_bonjour.c | tail -3   # -P : sans les marqueurs de ligne ; on retrouve notre main
gcc -S -O0 -masm=intel c01_bonjour.c -o -   # assembleur sur la sortie standard
gcc -c c01_bonjour.c                # produit c01_bonjour.o
gcc c01_bonjour.o -o bonjour        # lie
gcc -v c01_bonjour.c -o /dev/null   # montre toutes les commandes réellement lancées
```

Dans l'assembleur de `c01_bonjour.c`, le compilateur a **remplacé `printf("...\n")` par `puts`** (même effet, plus rapide) : le compilateur **réécrit** le code, pas seulement le traduit.

## 2. Le fichier objet : ce qu'il contient, ce qu'il manque
```bash
nm c01_bonjour.o
# 0000000000000000 T main      ← T : défini ici, dans la section « text » (code)
#                  U puts      ← U : *undefined* : « à trouver ailleurs » (l'éditeur de liens le fera)
```
Un `.o` contient du **code machine** et une **table de symboles**. Tout symbole `U` doit être résolu à l'étape 4, sinon : **`undefined reference to 'puts'`**. Cette erreur vient donc **de l'éditeur de liens**, jamais du compilateur.

| Lettre `nm` | Sens |
|---|---|
| `T` / `t` | code (fonction) global / local (`static`) |
| `D` / `d` | donnée initialisée globale / locale |
| `B` / `b` | donnée non initialisée (`.bss`) |
| `R` / `r` | donnée en lecture seule (`const`, chaînes) |
| `U` | symbole **non défini**, à résoudre |
| `W` | symbole **faible** (typique en C++ : fonctions `inline`, templates) |

## 3. Les messages d'erreur : à quelle étape sont-ils ?
| Message | Étape | Cause typique |
|---|---|---|
| `fatal error: foo.h: No such file or directory` | préprocesseur | mauvais `#include` ou manque de **`-I dossier`** |
| `error: expected ';' before …`, `unknown type name` | compilation | syntaxe, en-tête oublié |
| `warning: implicit declaration of function` | compilation | fonction utilisée **sans** déclaration (en-tête manquant) |
| `undefined reference to 'f'` | **liens** | définition absente : fichier `.c` non listé, **`-lm`** oublié, mauvais ordre |
| `multiple definition of 'x'` | **liens** | variable/fonction définie **dans un `.h`** inclus deux fois |
| `cannot find -lfoo` | liens | bibliothèque absente ou absence de **`-L dossier`** |
| `error while loading shared libraries: libfoo.so` | **exécution** | le chargeur dynamique ne trouve pas le `.so` (§7) |

## 4. Les options à connaître
### Standard du langage
| Option | Effet |
|---|---|
| `-std=c11`, `-std=c17`, `-std=c2x` | C **strict** (GCC 13 : `c2x` ; `c23` à partir de GCC 14) |
| `-std=gnu17` | C17 **+ extensions GNU** (**défaut** de GCC 13) |
| `-std=c++17`, `-std=c++20`, `-std=c++23` | C++ strict (`c++23` = `c++2b` partiel en GCC 13) |
| `-std=gnu++17` | **défaut** de `g++` 13 |
| `-pedantic` / `-Wpedantic` | avertit de tout ce qui sort de la norme |

Piège réel : avec `-std=c17` **strict**, certaines fonctions POSIX (`getline`, `ssize_t`) sont **masquées**. Il faut alors `#define _POSIX_C_SOURCE 200809L` **avant** les `#include` (voir `exemples/c07_fichiers.c`) ou utiliser `-std=gnu17`.

### Avertissements (à activer **toujours**)
```bash
gcc -std=c17 -Wall -Wextra -Wpedantic fichier.c
```
| Option | Pourquoi |
|---|---|
| **`-Wall`** | les erreurs courantes (variables inutilisées, `=` dans un `if`, format `printf` faux…) |
| **`-Wextra`** | comparaisons signé/non signé, paramètres inutilisés… |
| `-Wpedantic` | strictement la norme |
| `-Wshadow` | une variable locale **masque** une autre |
| `-Wconversion` | conversions pouvant **perdre** de l'information (bruyant, très utile) |
| `-Wformat=2` | contrôle strict des formats |
| `-Werror` | transforme les warnings en erreurs (en intégration continue) |
| `-Wno-xxx` | désactive un avertissement précis |

Exemple vérifié : `int a[3]; return a[3];` avec `-Wall -O2` donne `warning: array subscript 3 is above array bounds`. **Certains** avertissements n'apparaissent **qu'avec `-O2`**, car ils dépendent de l'analyse que seule l'optimisation fait : testez les deux.

### Optimisation et débogage
| Option | Effet |
|---|---|
| `-O0` | aucune optimisation (**défaut**) ; débogage fidèle |
| `-O1`, **`-O2`**, `-O3` | de plus en plus d'optimisation ; **`-O2`** est le standard de production |
| `-Os` | optimise la **taille** |
| `-Og` | optimise **en gardant** le code déboguable |
| **`-g`** | ajoute les **informations de débogage** (DWARF) ; `-g3` : avec macros |
| `-DNDEBUG` | désactive les `assert()` (production) |
| `-march=native` | exploite le CPU **de la machine de compilation** (binaire **non portable**) |
| `-flto` | optimisation **à l'édition de liens** (inter-fichiers) |

`-O0 -g` pour déboguer, `-O2` pour livrer. Dans l'échantillon : `-O0 -g` produit un objet de 135 octets de code contre 124 pour `-O2`.

### Préprocesseur et liens
| Option | Effet |
|---|---|
| `-I chemin` | ajoute un dossier de recherche pour les **`#include`** |
| `-D NOM` / `-D NOM=valeur` | équivaut à `#define NOM` / `#define NOM valeur` |
| `-U NOM` | annule |
| `-L chemin` | dossier de recherche des **bibliothèques** à lier |
| `-l nom` | lie `libnom.so` ou `libnom.a` (`-lm` → `libm`, la maths) |
| `-o fichier` | nom de sortie |
| `-c` | compile **sans lier** |
| `-shared` | produit une bibliothèque partagée (`.so`) |
| `-fPIC` | code **indépendant de la position** : obligatoire pour un `.so` |
| `-static` | lie **tout** en statique (exécutable autonome, plus gros) |
| `-MMD -MP` | génère les dépendances d'en-têtes pour `make` |
| `-fsanitize=…` | instrumente le code (chapitre 13) |
| `-fanalyzer` | analyseur statique de GCC (C surtout) |
| `-Wl,option` | passe une option à l'éditeur de liens (`-Wl,-rpath,'$ORIGIN'`) |

### Ordre des options : **le piège numéro un des liens**
L'éditeur de liens lit **de gauche à droite** : une bibliothèque ne sert qu'aux `.o` **placés avant**.
```bash
gcc main.c -lm          # OK
gcc -lm main.c          # ✗ undefined reference to 'sqrt' (sur la plupart des distributions)
```
Règle : **sources/objets d'abord, bibliothèques (`-l`) à la fin**.

## 5. Inspecter ce que l'on a produit
| Commande | Rôle |
|---|---|
| `gcc -dumpmachine` | triplet cible (`x86_64-linux-gnu`) |
| `gcc -dM -E -x c /dev/null` | liste **toutes les macros prédéfinies** (`__GNUC__`, `__STDC_VERSION__`) |
| `g++ -dM -E -x c++ /dev/null \| grep __cplusplus` | version du C++ active (`201703L` = C++17 ; `202100L` = C++23 « 2b ») |
| `file prog` | type du fichier (ELF 64-bit…) |
| `nm prog` / `nm -C` | symboles ; **`-C`** : *démêle* les noms C++ (chapitre 12) |
| `nm -D lib.so` | symboles **exportés** par une bibliothèque |
| `objdump -d prog` / `-M intel` | désassemble |
| `readelf -h`, `readelf -d prog` | en-tête ELF, dépendances dynamiques (`NEEDED`, `RPATH`) |
| `ldd prog` | quelles bibliothèques partagées seront chargées, et où |
| `size prog` | taille des sections (text, data, bss) |
| `strip prog` | enlève les symboles (exécutable plus petit) |

## 6. Compiler plusieurs fichiers
```bash
gcc -std=c17 -Wall -Wextra -c vec.c -o vec.o
gcc -std=c17 -Wall -Wextra -c main.c -o main.o
gcc main.o vec.o -o app -lm
# ou, en une fois (recompile tout à chaque fois) :
gcc -std=c17 -Wall -Wextra main.c vec.c -o app -lm
```
Séparer `-c` et lien permet de **ne recompiler que les fichiers modifiés** : c'est le métier de **`make`** (chapitre 06).

## 7. Exécution : le chargeur dynamique
Un exécutable lié dynamiquement (**le défaut**) cherche ses `.so` au démarrage dans l'ordre suivant :
1. `RPATH`/`RUNPATH` inscrit dans le binaire (**`-Wl,-rpath,'$ORIGIN'`** : « à côté de l'exécutable »)
2. la variable d'environnement **`LD_LIBRARY_PATH`**
3. le cache `/etc/ld.so.cache` (mis à jour par `ldconfig`)
4. `/lib`, `/usr/lib`

```bash
LD_LIBRARY_PATH=. ./app_dyn          # essai rapide
ldd ./app_dyn                        # « libvec.so => not found » signale le problème
```
**`LD_LIBRARY_PATH` est un outil de test**, pas de déploiement : préférer `RPATH` ou installer dans un dossier connu et lancer `ldconfig`.

## 8. Premier `Makefile` minimal
```make
CC     = gcc
CFLAGS = -std=c17 -Wall -Wextra -Wpedantic -O2 -g
app: main.o vec.o
	$(CC) $^ -o $@ -lm
%.o: %.c vec.h
	$(CC) $(CFLAGS) -c $< -o $@
clean:
	rm -f *.o app
```
**Les retraits des commandes sont des tabulations**, jamais des espaces. `$@` = la cible, `$<` = la première dépendance, `$^` = toutes. Version complète au chapitre 06.

## À retenir
- **Préprocesseur → compilation → assemblage → liens** : chaque erreur a son étage ; `undefined reference` = liens.
- Toujours : **`-Wall -Wextra`** (+ `-Wpedantic`), **`-g`** pour déboguer, **`-O2`** pour livrer.
- `-std=` choisit le langage ; `gnu…` ajoute des extensions.
- **Sources d'abord, `-l` à la fin.** `-fPIC -shared` pour un `.so`.
- `nm`, `ldd`, `readelf` : on **regarde** ce qui a été produit au lieu de deviner.

## Exercices
1. Compile `c02_types.c` avec `-std=c17 -Wall -Wextra -Wpedantic` et note l'avertissement. Dans quelle ligne est le bug, et que corrige-t-on ?
2. Fais `gcc -E` sur un programme qui inclut `<stdio.h>` et `<stdlib.h>` ; combien de lignes ? Retrouve ta fonction `main` à la fin.
3. Écris un programme qui appelle `sqrt`. Compile-le sans, puis avec `-lm`. Compile-le aussi avec `-lm` **avant** le source. Que constates-tu ?
4. Compile `c07_fichiers.c` avec `-std=c17` en **supprimant** la ligne `#define _POSIX_C_SOURCE`. Lis les erreurs : quelle est la cause ?
