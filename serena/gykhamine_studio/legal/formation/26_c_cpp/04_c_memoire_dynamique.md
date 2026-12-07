# 04 — C : la mémoire dynamique

Exemple de référence : `exemples/c04_memoire.c` (compilé, exécuté, et contrôlé avec ASan au chapitre 13).

## 1. Où vivent les données ?
| Zone | Contenu | Durée de vie | Taille |
|---|---|---|---|
| **Code (text)** | instructions, constantes de chaînes | tout le programme | fixe |
| **Données (`.data`, `.bss`)** | globales et `static` | tout le programme | fixe |
| **Pile (stack)** | variables **locales**, paramètres, adresses de retour | **jusqu'à la sortie de la fonction** | limitée (~8 Mio) |
| **Tas (heap)** | blocs obtenus par `malloc` | **jusqu'au `free`** (ou la fin du processus) | grande |

La pile se gère **seule** (entrer dans une fonction réserve, en sortir libère). Le tas se gère **à la main** : c'est là que sont les fuites et les corruptions.

## 2. Les quatre fonctions de `<stdlib.h>`
| Fonction | Rôle | Retour en cas d'échec |
|---|---|---|
| `malloc(n)` | réserve `n` octets **non initialisés** | `NULL` |
| `calloc(k, n)` | réserve `k*n` octets **mis à zéro** ; vérifie le dépassement du produit | `NULL` |
| `realloc(p, n)` | **redimensionne** un bloc (peut le **déplacer**) | `NULL` (l'ancien bloc **reste valide**) |
| `free(p)` | libère ; `free(NULL)` est **permis** | — |

```c
int *t = malloc(10 * sizeof *t);       /* sizeof *t : suit le type de t automatiquement */
if (t == NULL) { perror("malloc"); return 1; }
for (int i = 0; i < 10; i++) t[i] = i * i;
free(t);
t = NULL;                               /* évite l'usage et le double free accidentels */
```
Idiomes à retenir :
- **`p = malloc(n * sizeof *p)`** plutôt que `sizeof(int)` : on ne se trompe plus quand le type change.
- **Toujours tester le retour** (sous Linux avec l'« overcommit » on obtient rarement `NULL`, mais le code doit rester correct ; et sur système embarqué, c'est vital).
- Tout `malloc` doit avoir **un** `free` correspondant, exécuté **une fois** : la **propriété** (qui libère ?) doit être **claire** pour chaque bloc.
- `n * sizeof *p` peut **déborder** si `n` vient de l'extérieur : `calloc(n, sizeof *p)` le détecte.

## 3. `realloc` : l'erreur à ne jamais commettre
```c
t = realloc(t, nouveau);              /* ✗ si realloc échoue, t devient NULL : l'ancien bloc est PERDU (fuite) */

int *tmp = realloc(t, nouveau);       /* ✓ */
if (tmp == NULL) { free(t); return -1; }   /* ou : conserver t et signaler l'erreur */
t = tmp;
```
Après un `realloc` réussi, **tous les anciens pointeurs vers le bloc sont invalides** (il a peut-être bougé).

## 4. Un tableau dynamique : le vecteur de l'exemple
C'est l'équivalent du `list` de Python / `std::vector` de C++ : on **double la capacité** quand elle est pleine (coût **amorti** O(1) par ajout).

```c
typedef struct { int *data; size_t len; size_t cap; } Vecteur;

static int vec_push(Vecteur *v, int x) {
    if (v->len == v->cap) {
        size_t ncap = v->cap ? v->cap * 2 : 4;
        int *tmp = realloc(v->data, ncap * sizeof *tmp);
        if (tmp == NULL) return -1;           /* v->data reste valide */
        v->data = tmp;
        v->cap = ncap;
    }
    v->data[v->len++] = x;
    return 0;
}
static void vec_free(Vecteur *v) { free(v->data); v->data = NULL; v->len = v->cap = 0; }
```
Sortie vérifiée après 10 ajouts : `len=10 cap=16` (4 → 8 → 16).

## 5. Les trois grandes catégories de bugs
| Bug | Exemple | Effet |
|---|---|---|
| **Débordement** (*overflow*) | écrire 10 octets dans un bloc de 8 | corrompt le tas ; plantage **plus tard**, ailleurs |
| **Utilisation après libération** (*use-after-free*) | `free(p); *p = 1;` | lit/écrit une mémoire réutilisée par autre chose |
| **Double libération** (*double free*) | `free(p); free(p);` | corruption du gestionnaire de mémoire, `abort()` |
| **Fuite** (*leak*) | perdre le pointeur sans `free` | la consommation grandit ; fatal pour un **serveur** |
| **Lecture non initialisée** | lire un `malloc` avant d'écrire | valeurs aléatoires (parfois **fuite de secrets**) |

Ces bugs **ne se voient pas à l'exécution normale**. On les détecte avec **AddressSanitizer** et **Valgrind** (chapitre 13). Les compiler en `-O0` ou en `-O2` change souvent **quand** ils se manifestent.

## 5 bis. Pile : le retour d'une adresse locale
```c
int *mauvais(void) { int x = 3; return &x; }   /* ✗ x n'existe plus après le return */
int *bon(void)     { int *p = malloc(sizeof *p); if (p) *p = 3; return p; }   /* l'appelant libère */
```
`gcc -Wall` avertit du premier cas (`-Wreturn-local-addr`).

## 6. Règles de propriété (la vraie solution)
1. **Une seule entité** est propriétaire d'un bloc : celle qui **doit** le libérer.
2. Convention de nommage : `xxx_creer` / `xxx_detruire` (ou `xxx_init` / `xxx_free`) en paire.
3. Une fonction qui **retourne** un bloc alloué le **documente** (« l'appelant libère »).
4. Les autres ne reçoivent que des **`const T *`** (emprunt, pas de propriété).
5. **Nettoyage en cas d'erreur** : le motif `goto sortie` évite la duplication :

```c
int traiter(const char *chemin) {
    int rc = -1;
    FILE *f = fopen(chemin, "r");
    if (!f) return -1;
    char *buf = malloc(4096);
    if (!buf) goto fermer;
    /* … travail … */
    rc = 0;
    free(buf);
fermer:
    fclose(f);
    return rc;
}
```
(En C++, **RAII** rend tout cela automatique : chapitre 09.)

## 7. Autres moyens d'obtenir de la mémoire
| Moyen | Usage |
|---|---|
| `alloca(n)` | réserve sur la **pile** ; libérée à la sortie ; dangereux, évite |
| VLA `int t[n]` | idem, normalisé en C99 |
| `mmap` | gros blocs, fichiers projetés en mémoire (POSIX) |
| `posix_memalign`, `aligned_alloc` | blocs **alignés** (SIMD, E/S directes) |
| `strdup(s)` | copie d'une chaîne sur le tas (à libérer avec `free`) |

## 8. Alignement et remplissage
Le processeur lit plus vite à des adresses multiples de la taille de l'objet : le compilateur insère du **remplissage** (*padding*) dans les `struct` (chapitre 05). `malloc` renvoie une adresse alignée pour **tout** type standard (16 octets sur x86-64).

## À retenir
- **Pile** : automatique, petite, locale. **Tas** : manuelle, grande, durée libre.
- `p = malloc(n * sizeof *p)` ; **tester `NULL`** ; **un `free` par `malloc`**.
- **`realloc` : jamais `p = realloc(p, …)`** ; passer par un pointeur temporaire.
- Débordement, use-after-free, double free, fuite : **les quatre** bugs, tous détectables avec ASan/Valgrind.
- Nommer qui **possède** chaque bloc ; `xxx_creer`/`xxx_detruire` en paire.

## Exercices
1. Complète le vecteur de l'exemple : `vec_pop`, `vec_get(v, i, &out)` avec vérification de borne, et `vec_reserve(v, n)`.
2. Écris `char *lire_ligne(FILE *f)` qui retourne une ligne de longueur **quelconque** (indice : `realloc` en boucle ; puis compare avec `getline`).
3. Introduis volontairement un `free` doublé, compile en `-fsanitize=address` : lis le rapport (chapitre 13).
4. Combien de fois `realloc` est-il appelé pour insérer 1 000 000 d'éléments avec doublement de capacité ? Et avec une croissance de **+4** à chaque fois ? Mesure avec `clock()`.
