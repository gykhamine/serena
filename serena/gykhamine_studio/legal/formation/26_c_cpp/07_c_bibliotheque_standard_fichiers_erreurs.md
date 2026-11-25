# 07 — C : bibliothèque standard, fichiers, erreurs

Exemple de référence : `exemples/c07_fichiers.c` (compilé et exécuté). Note : il commence par `#define _POSIX_C_SOURCE 200809L` pour rendre `getline` disponible sous `-std=c17` strict.

## 1. Les en-têtes standards à connaître
| En-tête | Contenu |
|---|---|
| `<stdio.h>` | `printf`, `fopen`, `fgets`, `fread`, `FILE`, `stdin/stdout/stderr` |
| `<stdlib.h>` | `malloc`, `free`, `exit`, `atoi`, `strtol`, `qsort`, `getenv`, `rand` |
| `<string.h>` | `strlen`, `strcmp`, `memcpy`, `strerror` |
| `<ctype.h>` | `isdigit`, `toupper` |
| `<math.h>` | `sqrt`, `pow`, `fabs`, `floor`… (lier avec **`-lm`**) |
| `<errno.h>` | variable `errno` et codes (`ENOENT`, `EINVAL`…) |
| `<stdint.h>`, `<stddef.h>`, `<stdbool.h>`, `<limits.h>`, `<float.h>` | types et limites |
| `<time.h>` | `time`, `clock`, `strftime`, `localtime` |
| `<assert.h>` | `assert(cond)`, `static_assert` |
| `<signal.h>`, `<setjmp.h>`, `<stdarg.h>` | signaux, sauts non locaux, variadiques |
| `<unistd.h>`, `<fcntl.h>`, `<sys/stat.h>`, `<sys/types.h>` | **POSIX** : `read`, `write`, `open`, `close`, `fork`, `stat` |

## 2. Fichiers : le flux `FILE *`
```c
FILE *f = fopen("/tmp/exemple_c07.txt", "w");      /* "r" lire, "w" écraser, "a" ajouter, "+" lecture+écriture, "b" binaire */
if (!f) { fprintf(stderr, "ouverture : %s\n", strerror(errno)); return 1; }
fprintf(f, "ligne 1\nligne 2\nligne 3\n");
if (fclose(f) != 0) { perror("fclose"); return 1; }      /* fclose peut échouer : les données sont vidées ici ! */
```
**Tester `fclose`** après une écriture : une erreur disque (disque plein) n'apparaît parfois qu'au vidage du tampon.

### Lecture
| Fonction | Usage | Précaution |
|---|---|---|
| **`getline(&ligne, &cap, f)`** (POSIX) | une ligne de **longueur quelconque** ; alloue/réalloue | `free(ligne)` à la fin |
| `fgets(buf, taille, f)` | une ligne dans un tampon **borné** | tronque si trop longue ; vérifier la présence du `\n` |
| `fread(buf, taille, n, f)` | blocs binaires | retourne le **nombre d'éléments** lus |
| `fgetc` / `getc` | un caractère | retourne un `int` (pour distinguer **`EOF`**) |
| `scanf` | lecture formatée | **déconseillé** : mal borné, mal récupérable |
| `fscanf`, `sscanf` | idem sur fichier/chaîne | **toujours** borner `%15s`, tester la valeur retournée |

```c
char *ligne = NULL; size_t cap = 0; ssize_t n;
while ((n = getline(&ligne, &cap, f)) != -1) {
    ligne[strcspn(ligne, "\n")] = '\0';          /* retire le '\n' final */
    printf("%s (%zd octets)\n", ligne, n);
}
free(ligne);
```
Sortie vérifiée :
```text
1: ligne 1 (8 octets lus)
2: ligne 2 (8 octets lus)
3: ligne 3 (8 octets lus)
```
**Ne jamais** utiliser `gets` (supprimé de C11) ni `while (!feof(f))` (boucle une fois de trop) : tester le **retour** de la fonction de lecture.

### Autres opérations
`fseek`/`ftell`/`rewind` (position), `fflush` (vide le tampon), `remove`, `rename`, `tmpfile`, `setvbuf` (mode de mise en tampon), `ferror`/`feof` (diagnostic après coup).

### La mise en tampon, ou « pourquoi mon `printf` n'apparaît pas »
- `stdout` vers un terminal : **ligne par ligne**. Vers un **tube** ou un fichier : **par blocs** → la sortie peut apparaître **après** celle de `stderr`, ou **ne jamais apparaître** si le programme plante.
- `stderr` n'est **pas** mis en tampon.
- `fflush(stdout)` force l'écriture ; `setvbuf(stdout, NULL, _IONBF, 0)` la désactive.
C'est un classique quand un programme C est lancé par Python (`subprocess`) : la sortie arrive **en retard** par blocs.

## 3. Gérer les erreurs : `errno`, valeur de retour, `perror`
C n'a **pas d'exceptions**. La convention :
- La fonction **signale** l'erreur par sa valeur de retour (`NULL`, `-1`, `EOF`, code négatif).
- Les fonctions du système positionnent aussi **`errno`** (variable **par thread**), valide **uniquement juste après** l'échec, et **uniquement** si la fonction a échoué.
```c
FILE *absent = fopen("/inexistant/x", "r");
if (!absent)
    printf("errno=%d (%s)\n", errno, strerror(errno));     /* 2 : No such file or directory */
perror("fopen");                                            /* « fopen: No such file or directory » sur stderr */
```
| `errno` fréquents | Sens |
|---|---|
| `ENOENT` | fichier absent |
| `EACCES` | permission refusée |
| `EEXIST` | existe déjà |
| `EINVAL` | argument invalide |
| `ENOMEM` | mémoire insuffisante |
| `EINTR` | appel interrompu par un signal (**à relancer**) |
| `EAGAIN` | réessayer plus tard |

`strerror` n'est pas sûr entre threads : `strerror_r` ou `%m` dans `printf` (extension glibc).

### Convertir proprement un nombre : `strtol` plutôt que `atoi`
```c
char *fin;
errno = 0;
long v = strtol("42abc", &fin, 10);       /* v = 42, fin → "abc" */
if (errno == ERANGE || fin == texte || *fin != '\0') { /* invalide ou débordement */ }
```
`atoi` ne signale **aucune erreur** (`atoi("abc")` = 0). Idem `strtoul`, `strtod`.

### Le motif de gestion d'erreurs recommandé
```c
typedef enum { OK = 0, ERR_ARG = -1, ERR_MEM = -2, ERR_IO = -3 } statut;   /* codes explicites */
statut charger(const char *chemin, double **sortie, size_t *n);
/* convention : *sortie et *n sont INCHANGÉS ou valides ; l'appelant libère *sortie */
```
Un code d'erreur **retourné**, les résultats par **pointeurs de sortie** : c'est exactement le style de l'API de `statlib` (chapitre 14), facile à appeler depuis Python.

## 4. `assert` : vérifier les **hypothèses** du programmeur
```c
#include <assert.h>
assert(n > 0 && "n doit être strictement positif");
```
Un `assert` qui échoue **arrête** le programme avec fichier et ligne. Compilé avec **`-DNDEBUG`**, il **disparaît** : ne **jamais** y mettre d'effets de bord (`assert(fermer(f) == 0)` ✗). À réserver aux **bugs** (« cela ne peut pas arriver »), jamais aux erreurs d'**entrée** (fichier absent, saisie invalide).

## 5. Quitter, nettoyer
| Fonction | Effet |
|---|---|
| `return n;` dans `main` | équivaut à `exit(n)` |
| `exit(n)` | appelle les fonctions `atexit`, **vide** les `FILE *`, termine |
| `_Exit(n)` / `_exit(n)` | termine **tout de suite**, sans vidage (après un `fork`, dans un gestionnaire de signal) |
| `abort()` | termine avec **SIGABRT** (fichier core) |
| `atexit(f)` | enregistre `f` à exécuter à la sortie |

Le **code de sortie** (0–255) est lu par le shell : `echo $?`. `EXIT_SUCCESS`/`EXIT_FAILURE` (`<stdlib.h>`).

## 6. Mesurer le temps et le hasard
```c
#include <time.h>
clock_t t0 = clock();
/* … travail … */
double sec = (double)(clock() - t0) / CLOCKS_PER_SEC;       /* temps **processeur** */

struct timespec a, b;
clock_gettime(CLOCK_MONOTONIC, &a);                         /* temps **réel** monotone (POSIX) */
```
`rand()` est un générateur **médiocre** ; `srand(time(NULL))` pour graine. Pour la sécurité : `getrandom()` (Linux) ou `/dev/urandom`.

## 7. Aperçu POSIX : les appels système sous `stdio`
`FILE *` est une **couche** de mise en tampon au-dessus des **descripteurs** (entiers) du noyau :
```c
#include <fcntl.h>
#include <unistd.h>
int fd = open("/tmp/x", O_RDONLY);
if (fd < 0) { perror("open"); return 1; }
char buf[256];
ssize_t n = read(fd, buf, sizeof buf);       /* peut lire MOINS que demandé : boucler */
close(fd);
```
`read`/`write` peuvent traiter **moins** d'octets que demandé et échouer avec `EINTR` : on **boucle**. Les descripteurs 0, 1, 2 sont `stdin`, `stdout`, `stderr`. Pour les droits, `fork`, `execve` : voir la série « permissions ».

## À retenir
- **`getline`** pour lire des lignes de longueur libre ; **`snprintf`**, **`strtol`** plutôt que `sprintf`, `atoi`.
- Chaque fonction peut échouer : **tester le retour**, lire `errno` **tout de suite**, `perror`/`strerror`.
- `fclose` peut échouer ; `stdout` en tube est mis en tampon par blocs ; `stderr` ne l'est pas.
- `assert` = hypothèses du **programmeur**, pas validation d'entrée ; disparaît avec `-DNDEBUG`.
- Style « code d'erreur retourné + sorties par pointeur » = API facile à exposer à d'autres langages.

## Exercices
1. Écris `wc` en C : compte lignes, mots, octets d'un fichier passé en argument ; gère les erreurs d'ouverture avec `perror` et un code de sortie non nul.
2. Remplace `atoi` par `strtol` dans un petit programme qui lit un entier en argument et refuse `12x`, `""` et `99999999999999999999`.
3. Lance `./prog | cat` puis `./prog` pour un programme qui alterne `printf` et `fprintf(stderr, …)`. Explique l'ordre observé.
4. Écris `copier(src, dst)` avec `open`/`read`/`write` qui gère `EINTR` et les écritures partielles.
