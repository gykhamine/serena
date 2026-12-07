# 13 — Débogage et qualité : avertissements, sanitizers, `gdb`, `valgrind`, performances

Exemples de référence : `exemples/bugs/bug_tas.c` et `exemples/bugs/bug_ub.c` (quatre bugs chacun, choisis par un argument). **Les sorties d'ASan, de LeakSanitizer et d'UBSan ci-dessous sont réelles** (GCC 13.3). `gdb` et `valgrind` n'étaient **pas installés** dans l'environnement de rédaction : leurs commandes sont **documentées mais non exécutées ici**.

## 1. La stratégie en quatre filets
| Filet | Quand | Coût | Attrape |
|---|---|---|---|
| **1. Avertissements** `-Wall -Wextra -Wpedantic` | **à chaque compilation** | nul | erreurs de syntaxe/typage, formats faux, variables non initialisées |
| **2. Sanitizers** `-fsanitize=…` | tests, intégration continue | ×2 en vitesse, ×2–3 en mémoire | erreurs mémoire, comportements indéfinis, fuites, courses |
| **3. Analyse statique** `-fanalyzer`, `cppcheck`, `clang-tidy` | revue, CI | compilation plus lente | double `free`, fuites, `NULL`, chemins d'erreur |
| **4. Débogueur / Valgrind** | quand un bug **résiste** | lent | **comprendre** pourquoi |

## 2. Avertissements : des bugs trouvés avant d'exécuter
Cas vérifiés :
```text
un.c:2:24: warning: 'x' is used uninitialized [-Wuninitialized]        (-Wall -Wextra -O2)
w.c:1:34: warning: array subscript 3 is above array bounds of 'int[3]' [-Warray-bounds=]
bug_tas.c:9: warning: '__builtin_memcpy' writing 10 bytes into a region of size 8 overflows the destination [-Wstringop-overflow=]
c02_types.c:28: warning: suggest parentheses around assignment used as truth value [-Wparentheses]
c03_pointeurs.c:27: warning: '%d' directive output truncated writing 6 bytes into a region of size 1 [-Wformat-truncation=]
```
**Politique d'équipe** : zéro avertissement toléré ; `-Werror` en CI (mais **pas** pour les utilisateurs qui compilent avec un autre compilateur : ne pas l'imposer dans un paquet publié).

## 3. Les sanitizers de GCC/Clang
```bash
gcc -std=c17 -g -fsanitize=address,undefined -fno-omit-frame-pointer prog.c -o prog
./prog
```
| Option | Détecte | Remarque |
|---|---|---|
| **`-fsanitize=address`** (**ASan**) | débordements (tas, pile, globales), **use-after-free**, double free, **fuites** (LeakSanitizer, intégré sous Linux) | **le plus utile** |
| **`-fsanitize=undefined`** (**UBSan**) | dépassement d'entier signé, décalages invalides, déréférencement `NULL`, division par zéro, accès mal alignés… | compatible avec ASan |
| `-fsanitize=leak` | fuites seules | |
| `-fsanitize=thread` (**TSan**) | **courses de données** entre threads | **incompatible** avec ASan |
| `-fsanitize=memory` | lecture mémoire non initialisée | **Clang seulement** |
| `-fno-sanitize-recover=all` | arrête au premier problème | utile en CI |

Règles : compiler **avec `-g`** (numéros de ligne), **sans optimisation élevée** (`-O1` ou `-O0` donne des rapports plus lisibles), **ne pas mélanger** objets instrumentés et non instrumentés pour une même bibliothèque sans réfléchir, ne **pas** livrer un binaire instrumenté.

### ASan en action (vérifié) : `bug_tas 1` à `4`
**1. Débordement de tas** : `strcpy` de 10 octets dans `malloc(8)` :
```text
==370==ERROR: AddressSanitizer: heap-buffer-overflow on address 0x502000000018 …
    #0 … in memcpy …
    #1 … in main exemples/bugs/bug_tas.c:9
0x502000000018 is located 0 bytes after 8-byte region [0x502000000010,0x502000000018)
allocated by thread T0 here:
    #0 … in malloc …
```
**2. Utilisation après libération** :
```text
==373==ERROR: AddressSanitizer: heap-use-after-free on address 0x502000000010 …
    #0 … in main bug_tas.c:16                ← l'accès fautif
0x502000000010 is located 0 bytes inside of 4-byte region [0x502000000010,0x502000000014)
freed by thread T0 here:                      ← et OÙ le bloc a été libéré
    #0 … in free …
```
**3. Fuite** :
```text
==376==ERROR: LeakSanitizer: detected memory leaks
Direct leak of 100 byte(s) in 1 object(s) allocated from:
    #1 … in main bug_tas.c:18
SUMMARY: AddressSanitizer: 100 byte(s) leaked in 1 allocation(s).
```
**4. Débordement de pile** (`t[4]` sur un tableau de 4) :
```text
==380==ERROR: AddressSanitizer: stack-buffer-overflow on address 0x7f503cb00034 …
Address 0x7f503cb00034 is located in stack of thread T0 at offset 52 in frame
SUMMARY: AddressSanitizer: stack-buffer-overflow bug_tas.c:23 in main
```
**Lire un rapport ASan** : (1) première ligne = **type** de bug ; (2) premier `#0/#1` **dans votre code** = **où** ; (3) « allocated by » / « freed by » = **qui** a créé / libéré le bloc ; (4) `SUMMARY` en bas.
**Sans** ASan (mesuré, mêmes programmes compilés normalement) : le mode 1 affiche simplement `123456789` (« ça marche », alors que le tas est corrompu), le mode 2 affiche **`1622186438`** au lieu de `42` (valeur d'un bloc réutilisé), le mode 3 n'affiche **rien** (la fuite est invisible), le mode 4 affiche **`32766`** (un octet de pile voisin). Quatre bugs, **aucun plantage** : c'est précisément le danger. (Pour `bug_ub`, les modes 3 et 4 plantent en `Segmentation fault` / `Floating point exception` ; les modes 1 et 2 « réussissent » avec `-2147483647` et `2`.)

### UBSan en action (vérifié) : `bug_ub 1` à `4`
```text
bug_ub.c:9:11:  runtime error: signed integer overflow: 2147483647 + 2 cannot be represented in type 'int'
bug_ub.c:13:26: runtime error: shift exponent 33 is too large for 32-bit type 'int'
bug_ub.c:16:23: runtime error: load of null pointer of type 'int'
bug_ub.c:19:27: runtime error: division by zero
```
Remarque : sans UBSan, le 1er programme affiche `-2147483647` (« ça marche » par enroulement) et le 2ᵉ `2` : des **résultats faux acceptés en silence** (le compilateur est libre de faire autre chose en `-O2`).

### Variables d'environnement
```bash
ASAN_OPTIONS=detect_leaks=1:abort_on_error=1:halt_on_error=1 ./prog
UBSAN_OPTIONS=print_stacktrace=1 ./prog
```

## 4. L'analyseur statique : `-fanalyzer`
```bash
gcc -std=c17 -Wall -Wextra -fanalyzer an.c -o an
# an.c:7:5: warning: pointer 'p' used after 'free' [-Wuse-after-free]
# an.c:7:5: warning: double-'free' of 'p' [CWE-415] [-Wanalyzer-double-free]
```
Vérifié sur un double `free`. Très bon en **C** (fuites, `NULL`, double libération, descripteurs de fichiers) ; **encore limité en C++** (GCC 13) : préférer `clang-tidy` et `cppcheck` pour du C++. Il produit des **faux positifs** : un avertissement n'est pas un verdict.

## 5. `gdb` : le débogueur (non exécuté ici)
```bash
gcc -std=c17 -g -O0 prog.c -o prog         # -g indispensable, -O0 recommandé
gdb ./prog
```
| Commande | Effet |
|---|---|
| `run [args]` / `r` | lance |
| `break main` / `b fichier.c:42` / `b fonction` | point d'arrêt |
| `next` (`n`) / `step` (`s`) / `finish` / `continue` (`c`) | ligne suivante / entre dans la fonction / sort / reprend |
| `print x` (`p`) / `p *ptr` / `p tab[0]@5` / `p/x n` | valeur ; **`@5`** : 5 éléments ; `/x` hexadécimal |
| `display x` | réaffiche `x` à chaque arrêt |
| `watch x` | **s'arrête quand `x` change** (le meilleur outil contre une corruption) |
| `backtrace` (`bt`) / `frame 2` / `up` / `down` | pile d'appels |
| `info locals` / `info args` / `info breakpoints` | état |
| `x/16xb p` | examine 16 octets en hexadécimal à `p` |
| `ptype T` / `whatis x` | type |
| `tbreak`, `condition 1 i==5`, `ignore 1 100` | arrêts conditionnels |
| `quit` | quitte |

**Analyse post-mortem** (*core dump*) :
```bash
ulimit -c unlimited          # autorise les fichiers core ; sur systemd : coredumpctl gdb
./prog                       # plante : « Segmentation fault (core dumped) »
gdb ./prog core              # bt : où a eu lieu le plantage
```
`gdb --args ./prog a b c` ; `gdb -tui` (interface texte) ; `layout src`. `rr` (enregistrement/rejeu) pour les bugs **non déterministes**. En **C++** : `set print pretty on`, et l'**affichage des conteneurs de la STL** nécessite les *pretty-printers* de libstdc++ (installés avec GCC sur la plupart des distributions).

### Déboguer un `.so` appelé depuis Python (aperçu pour la suite)
```bash
gdb --args python3 test.py        # puis « run » ; « bt » après un plantage ;  « set breakpoint pending on » pour poser un point d'arrêt dans le .so avant son chargement
```
C'est **la** méthode quand un plantage vient de l'extension native.

## 6. `valgrind` (non exécuté ici)
```bash
valgrind --leak-check=full --show-leak-kinds=all --track-origins=yes ./prog
```
- **Aucune recompilation** nécessaire (mais `-g` aide) ; **×20–50** plus lent ; détecte débordements de tas, use-after-free, **lectures de mémoire non initialisée** (que ASan **ne** voit pas), fuites.
- Complémentaire d'ASan : **ASan** pour la vitesse et la pile ; **Valgrind** pour les lectures non initialisées et les binaires déjà construits.
- Autres outils de la famille : `helgrind`/`drd` (threads), `callgrind` + **`kcachegrind`** (profil), `massif` (profil mémoire : `ms_print`).

## 7. Observer un processus : `strace`, `ltrace`, `ldd`, `lsof`
| Outil | Rôle |
|---|---|
| **`strace -f ./prog`** | **appels système** (ouvertures de fichiers, `read`, `write`, erreurs `ENOENT`…) : « quel fichier cherche-t-il ? » |
| `ltrace ./prog` | appels aux **bibliothèques** |
| `ldd prog` | `.so` chargés |
| `LD_DEBUG=libs ./prog` | explique **où** le chargeur cherche les `.so` |
| `lsof -p PID` | fichiers ouverts |
| `/proc/PID/maps` | cartographie mémoire du processus |

## 8. Performances : mesurer avant d'optimiser
Mesure réelle (boucle de 2·10⁹ itérations, même code) :
| Compilation | Durée |
|---|---|
| `gcc -O0` | **3,7 s** |
| `gcc -O2` | **0,9 s** |

**Toujours comparer en `-O2`** ; un binaire `-O0` ne dit rien sur les performances réelles.
Méthode : (1) **mesurer** (`time`, `clock_gettime`, `std::chrono`) ; (2) **profiler** ; (3) corriger **le point chaud** ; (4) mesurer à nouveau.
| Outil | Usage |
|---|---|
| `time ./prog` | temps total (réel, utilisateur, système) |
| `perf stat ./prog`, `perf record` / `perf report` | compteurs matériels, échantillonnage (Linux) |
| `gprof` (`-pg`) | profil d'appels (ancien) |
| `valgrind --tool=callgrind` | profil précis, lent |
| `-fopt-info-vec`, `-fopt-info-missed` | **ce que l'optimiseur a fait ou raté** (vectorisation…) |
| `-flto`, `-march=native`, **PGO** (`-fprofile-generate` / `-fprofile-use`) | optimisations avancées |

Heuristique : les gains énormes viennent de l'**algorithme** et de la **localité mémoire** (tableaux contigus), pas de micro-astuces.

## 9. Tests et couverture
- **Tests unitaires** : `assert` pour commencer (`exemples/statlib/test_stats.c`), puis **Catch2**, **GoogleTest**, **doctest** (C++), **Unity**, **Check**, **cmocka** (C). Intégrer à `make check`.
- **Couverture** : `gcc --coverage -O0 …`, exécuter, `gcov fichier.c` ou `lcov`/`genhtml`. Indique le code **jamais testé**.
- **Fuzzing** : `-fsanitize=fuzzer` (Clang `libFuzzer`) ou **AFL++** : trouve les bugs sur des **entrées** inattendues (analyseurs de fichiers, protocoles).
- **Exécuter la suite de tests sous ASan+UBSan** : `make SAN="-fsanitize=address,undefined" check` (le `Makefile` de `statlib` le prévoit ; vérifié : les tests passent sous sanitizers).

## 10. Check-list avant de livrer
- [ ] Compilation **sans avertissement** (`-Wall -Wextra -Wpedantic`), avec **deux** compilateurs si possible.
- [ ] Suite de tests **verte** sous **ASan + UBSan** ; sous **TSan** si multi-thread.
- [ ] Analyse statique passée ; faux positifs documentés.
- [ ] Binaire final en **`-O2`** (ou `-O3`) **sans** `-g` ni sanitizers, avec `-DNDEBUG` si prévu ; symboles exportés **minimaux** (`-fvisibility=hidden`).
- [ ] `ldd` : dépendances **attendues** uniquement.
- [ ] Chaque `malloc`/`new` a un propriétaire ; chaque erreur possible est **testée**.

## À retenir
- **Compiler avec `-Wall -Wextra -Wpedantic -g`, tester avec `-fsanitize=address,undefined`** : 90 % des bugs mémoire sont attrapés **avant** un débogueur.
- Un rapport ASan se lit : **type**, **où** (`#0`/`#1` dans votre code), **qui a alloué/libéré**.
- Le comportement indéfini peut « marcher » : seul **UBSan** le révèle.
- `gdb` : `bt`, `watch`, `finish`, `x/…`, core dumps ; `valgrind` pour la **mémoire non initialisée**.
- **Mesurer** (`-O2`, profil) avant d'optimiser.

## Exercices
1. Compile `bug_tas.c` **sans** sanitizer et lance les modes 1 à 4 : lesquels « semblent » fonctionner ? Recompile avec `-fsanitize=address` et compare.
2. Corrige chacun des quatre bugs de `bug_tas.c` et vérifie que ASan est silencieux.
3. Pour `bug_ub.c`, remplace le calcul par une version **bien définie** (valeurs non signées, test avant division, vérification de décalage).
4. Écris un programme avec une course de données (deux threads incrémentant la même variable sans mutex) ; compile avec `-fsanitize=thread -pthread` et lis le rapport.
