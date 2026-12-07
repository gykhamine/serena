# 00 — C et C++ avec GCC : vue d'ensemble

Ce cours enseigne **C** et **C++** « en brut », avec la chaîne **GCC / G++** sous Linux. Il va du premier `main` jusqu'à une petite bibliothèque utilisable depuis un autre langage, et sert de **référence** : chaque chapitre peut être relu seul.

Pourquoi dans un cadre **Python** ? Parce que CPython est lui-même écrit en C, que ses extensions (NumPy, cryptographie, `pybind11`, Cython, `ctypes`…) sont du C ou du C++, et que **compiler, lier, déboguer** ces extensions suppose de maîtriser les deux langages et leurs outils. **Ici, on ne fait pas encore de Python** : on apprend d'abord C et C++ pour eux-mêmes. Le chapitre 14 pose seulement la dernière pierre (un `.so` appelé depuis Python avec `ctypes`) pour préparer la suite.

## Deux langages, une famille d'outils
| | **C** | **C++** |
|---|---|---|
| Né en | 1972 (Dennis Ritchie) | 1985 (Bjarne Stroustrup), « C avec classes » |
| Style | procédural, **minimal**, tout est explicite | multi-paradigme : objets, **génériques** (templates), RAII, fonctionnel |
| Gestion mémoire | **manuelle** (`malloc` / `free`) | manuelle **possible**, mais on utilise des **objets qui libèrent seuls** (RAII, pointeurs intelligents) |
| Bibliothèque standard | petite (`stdio`, `stdlib`, `string`, `math`…) | **riche** (`vector`, `string`, `map`, algorithmes, threads…) |
| Compilateur GNU | **`gcc`** | **`g++`** |
| Extension des fichiers | `.c` (source), `.h` (en-tête) | `.cpp` / `.cc` / `.cxx` (source), `.hpp` / `.h` (en-tête) |
| Normes courantes | C99, **C11**, **C17**, C2x (C23) | C++11, 14, **17**, **20**, 23 |

**Idée-clé** : C++ n'est **pas** « C en mieux » ; c'est **un autre langage**, qui peut appeler du C et que le C peut appeler **à condition de respecter des règles** (chapitre 12). Un programme C valide n'est pas toujours un programme C++ valide (`void *` implicite, noms réservés, tableaux de taille variable…).

## GCC, G++, `cc`, `c++` : qui est qui ?
| Nom | Signification |
|---|---|
| **GCC** | *GNU Compiler Collection* : la famille entière (C, C++, Fortran, Ada, Go…) |
| **`gcc`** | le **programme pilote** : compile du C, et pilote aussi l'éditeur de liens |
| **`g++`** | le même pilote, mais en **mode C++** : fichiers `.c` traités comme C++, et **lie automatiquement `libstdc++`** |
| **`cc`**, **`c++`** | alias système vers `gcc` et `g++` (via `/usr/bin/alternatives`) |
| **`cpp`** | le seul **préprocesseur** |
| **`as`**, **`ld`**, **`ar`**, **`nm`**, **`objdump`** | les **binutils** : assembleur, éditeur de liens, archiveur, inspecteurs |
| **`clang` / `clang++`** | autre compilateur (LLVM), quasi compatible avec les options GCC |
| **`make`** | outil qui relance seulement ce qui a changé |
| **glibc** | la bibliothèque C standard de Linux ; **libstdc++** : la bibliothèque C++ standard de GCC |

Règle pratique : **un `.cpp` se compile avec `g++`**, un `.c` avec `gcc`. Compiler du C++ avec `gcc` marche à la compilation mais **échoue à l'édition de liens** (`undefined reference to std::…`), car `libstdc++` n'est pas liée.

## Versions de ce cours
Tous les exemples ont été **compilés et exécutés** avec :
```text
gcc (Ubuntu 13.3.0) 13.3.0   — Linux x86-64, glibc
g++ (Ubuntu 13.3.0) 13.3.0   — par défaut gnu++17 ; ce cours utilise -std=c++20
Python 3.12 (uniquement pour le test ctypes du chapitre 14)
```
Le **C** se compile par défaut en `gnu17`, le **C++** en `gnu++17` (GCC 13). Les options exactes figurent au chapitre 01.

## Ce qu'il faut sur la machine
| Besoin | Paquet Debian/Ubuntu | Vérification |
|---|---|---|
| Compilateurs C et C++ | `build-essential` (gcc, g++, make, libc-dev) | `gcc --version`, `g++ --version` |
| Débogueur | `gdb` | `gdb --version` |
| Détecteur d'erreurs mémoire | `valgrind` | `valgrind --version` |
| En-têtes Python (pour la suite) | `python3-dev` | `python3-config --includes` |
| Documentation locale | `man-db`, `manpages-dev`, `manpages-posix-dev` | `man 3 malloc` |

Sur Fedora : `sudo dnf install gcc gcc-c++ make gdb valgrind python3-devel`. Sur Arch : `sudo pacman -S base-devel gdb valgrind`.

## Ce qui fait peur en C et C++ (et la parade)
| Danger | Pourquoi | Parade enseignée |
|---|---|---|
| **Comportement indéfini** (UB) | le langage ne dit **rien** de ce qui se passe : tout est permis, y compris « ça marche aujourd'hui » | **warnings** + **sanitizers** (chapitre 13) |
| Mémoire non initialisée, débordements | pas de vérification à l'exécution | tailles passées, `snprintf`, `vector`, ASan |
| Fuites, double `free`, *use-after-free* | la mémoire est **à vous** | une propriété claire par bloc ; en C++ : **RAII** |
| Erreurs de lien | séparation compilation / édition de liens | chapitres 01, 06, 12 |

La **seule** discipline qui paie : **compiler avec les avertissements au maximum, tester avec les sanitizers, et lire les messages du compilateur**.

## Plan du cours (15 chapitres)
| Partie | Chapitres |
|---|---|
| **Les outils** | 01 la chaîne GCC : préprocesseur, compilation, assemblage, liens ; options essentielles |
| **Le langage C** | 02 bases · 03 tableaux, chaînes, pointeurs · 04 mémoire dynamique · 05 `struct`, `union`, `enum`, pointeurs de fonction · 06 plusieurs fichiers, préprocesseur, bibliothèques, Makefile · 07 bibliothèque standard, fichiers, erreurs |
| **Le langage C++** | 08 de C à C++ · 09 classes, RAII, héritage · 10 templates, STL, lambdas · 11 C++ moderne : pointeurs intelligents, déplacement, exceptions, `optional`/`variant` |
| **C + C++ ensemble** | 12 lier C et C++ : `extern "C"`, ABI, noms décorés, bibliothèques partagées |
| **Qualité** | 13 débogage : warnings, sanitizers, `gdb`, `valgrind`, performances |
| **Synthèse** | 14 pièges, pont vers Python, projet final `statlib` |

Les programmes complets sont dans `exemples/` (voir `exemples/LISEZMOI.md`).

## Conseil de lecture
- **Débutant** : 01 → 07 dans l'ordre, **taper** chaque exemple, ne sauter aucun exercice. Ne passez à C++ qu'une fois les pointeurs et la mémoire **vraiment** compris.
- **Vient de Python** : lire en particulier 03 (les chaînes **ne sont pas** des objets), 04 (la mémoire n'est pas gérée pour vous), 02 (les entiers ont une **taille fixe** : ils débordent).
- **Connaît déjà C** : survoler 02–07, lire 01 (options), puis **08 → 14**.

## À retenir
- `gcc` compile du **C**, `g++` du **C++** ; ce sont des **pilotes** qui appellent préprocesseur, compilateur, assembleur, éditeur de liens.
- C++ n'est pas un sur-ensemble exact de C ; le lien entre les deux passe par `extern "C"`.
- Le coût de la liberté : **comportement indéfini**. On le combat avec `-Wall -Wextra` et les sanitizers.

## Exercices
1. Exécute `gcc --version`, `g++ --version` et `which cc c++`. Vers quoi pointent `cc` et `c++` ?
2. Écris un `bonjour.c` et un `bonjour.cpp` qui affichent une ligne ; compile-les avec `gcc` et `g++`. Puis compile le `.cpp` avec `gcc` : quelle erreur apparaît, et à quelle **étape** ?
3. Cherche dans `man 3 printf` la signature de `printf` ; dans quelle section du manuel se trouve-t-elle, et que signifie le « 3 » ?
