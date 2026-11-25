# 05 — C : `struct`, `union`, `enum`, `typedef` et pointeurs de fonction

Exemple de référence : `exemples/c05_structures.c` (compilé et exécuté).

## 1. `struct` : regrouper des données
```c
struct Point { double x, y; };
struct Point p = { .x = 1.5, .y = -2 };      /* initialisation désignée (C99) : lisible, ordre libre */
printf("(%.1f, %.1f)\n", p.x, p.y);          /* accès par « . » */

struct Point *q = &p;
q->x = 3;                                    /* via un pointeur : « -> » = (*q).x */
```
- Les champs non cités dans l'initialisation désignée sont mis à **zéro**.
- **`struct` passée par valeur = copie entière** (champ par champ). Pour les grosses structures : passer un pointeur `const struct X *`.
- Deux structures ne se comparent **pas** avec `==` ; `memcmp` est **trompeur** à cause du remplissage (§5).

### `typedef` : donner un nom
```c
typedef struct { char nom[16]; int age; } Personne;          /* anonyme + typedef */
typedef struct Noeud Noeud;                                   /* déclaration anticipée */
struct Noeud { int val; Noeud *suivant; };                    /* structure récursive via POINTEUR */
```
Une structure **ne peut pas se contenir elle-même**, seulement un **pointeur** vers son propre type (listes, arbres).

## 2. `enum` : des constantes nommées
```c
enum Couleur { ROUGE, VERT = 5, BLEU };      /* ROUGE=0, VERT=5, BLEU=6 (vérifié) */
enum Couleur c = BLEU;
```
En C, un `enum` est en réalité un **`int`** : aucune vérification de valeur (`c = 42;` compile). Les noms sont **globaux** (pas de portée) : on les préfixe (`COULEUR_ROUGE`). `-Wswitch` (dans `-Wall`) signale un `switch` sur un `enum` qui oublie une valeur : **ne pas mettre de `default`** si l'on veut cet avertissement.

## 3. `union` : plusieurs lectures du même emplacement
```c
union Mot { uint32_t entier; unsigned char octets[4]; };
union Mot m = { .entier = 0x01020304 };
/* m.octets = 4 3 2 1  → x86 est little-endian : l'octet de poids faible vient en premier */
```
Tous les membres **partagent** la même mémoire ; la taille = celle du plus grand. Usages : **lire les octets** d'une valeur, ou un « type somme » avec une étiquette :
```c
typedef struct { enum { T_ENTIER, T_REEL } type; union { long i; double d; } v; } Valeur;
```
Lire un membre **autre** que le dernier écrit est permis en C (pas en C++ : UB) pour réinterpréter les octets, **mais** le résultat dépend de la plateforme (endianness).

## 4. Champs de bits
```c
struct Drapeaux { unsigned lecture : 1, ecriture : 1, exec : 1; };   /* sizeof = 4 (vérifié) */
```
Pratique pour des champs compacts ; **l'ordre et la disposition des bits sont dépendants de l'implémentation** : **à ne pas utiliser** pour des formats de fichier ou de réseau. Préférer **masques et décalages** :
```c
#define LECTURE (1u << 0)
#define ECRITURE (1u << 1)
unsigned m = 0;
m |= LECTURE | ECRITURE;       /* activer */
m &= ~ECRITURE;                /* désactiver */
if (m & LECTURE) { … }         /* tester */
```

## 5. Alignement et remplissage
```c
struct Mal  { char a; double b; char c; };   /* sizeof = 24 */
struct Bien { double b; char a; char c; };   /* sizeof = 16 */
```
`double` doit être aligné sur 8 octets : le compilateur **insère des octets vides** après `a` (7) et à la fin (7). **Ranger les champs du plus grand au plus petit** réduit le remplissage. Outils : `offsetof(type, champ)` (`<stddef.h>`), `_Alignof`, `_Alignas`, `static_assert(sizeof(X) == 16, "...")` (`<assert.h>`), et **`pahole`** (paquet `dwarves`) pour visualiser.

Attention : `#pragma pack(1)` / `__attribute__((packed))` supprime le remplissage (formats binaires) mais peut provoquer des **accès non alignés** lents ou fatals sur certaines architectures.

## 6. Pointeurs de fonction
```c
typedef int (*Operation)(int, int);          /* « Operation » = pointeur vers fonction (int,int) → int */
static int add(int a, int b) { return a + b; }
static int mul(int a, int b) { return a * b; }

Operation ops[] = { add, mul };
printf("%d %d\n", ops[0](3, 4), ops[1](3, 4));      /* 7 12 */
```
Lecture d'une déclaration : `int (*f)(int, int)` → « f est un pointeur vers une fonction qui prend deux `int` et retourne un `int` ». Les parenthèses autour de `*f` sont **indispensables** (`int *f(int,int)` = une fonction qui retourne un pointeur). **`typedef`** rend cela lisible.

C'est l'outil du C pour les **rappels (*callbacks*)** et le « polymorphisme » : exactement ce qu'utilisera Python pour appeler du C (`ctypes.CFUNCTYPE`).

### `qsort` : le callback standard
```c
static int cmp_age(const void *pa, const void *pb) {
    const Personne *a = pa, *b = pb;
    return (a->age > b->age) - (a->age < b->age);     /* ✓ jamais « a - b » : dépassement possible */
}
qsort(g, 3, sizeof g[0], cmp_age);
```
Sortie vérifiée : `Awa(25) Chloe(31) Boris(40)`. Autres : `bsearch` (recherche dichotomique), `atexit` (fonction appelée à la sortie), `signal`.

### Données utilisateur : le motif « fonction + `void *contexte` »
C n'a pas de fermetures : on passe à côté un pointeur opaque.
```c
typedef void (*Rappel)(int valeur, void *contexte);
void pour_chaque(const int *t, size_t n, Rappel f, void *contexte) {
    for (size_t i = 0; i < n; i++) f(t[i], contexte);
}
static void additionner(int v, void *ctx) { *(long *)ctx += v; }
long s = 0;  pour_chaque(tab, 5, additionner, &s);
```

## 7. Structures de données courantes (esquisses)
| Besoin | Approche en C |
|---|---|
| Liste dynamique | **vecteur** (chapitre 04) |
| Liste chaînée | `struct Noeud { T val; struct Noeud *suivant; }` |
| Dictionnaire | table de hachage maison, ou bibliothèque (`glib` : `GHashTable`, `uthash`) |
| Chaîne extensible | `struct { char *s; size_t len, cap; }` |
| « Objet » avec méthodes | `struct` + **table de pointeurs de fonction** (vtable manuelle) |

C++ (chapitres 08–10) fournit tout cela **prêt à l'emploi** et sûr ; C vous apprend ce que ces objets **font réellement**.

## 8. Fonctions variadiques et `static`/`extern`/`inline`
```c
#include <stdarg.h>
static int somme(int n, ...) {               /* n = nombre d'arguments qui suivent */
    va_list ap; va_start(ap, n);
    int s = 0;
    for (int i = 0; i < n; i++) s += va_arg(ap, int);
    va_end(ap);
    return s;
}
```
**Aucune vérification de type** sur `...` : `va_arg(ap, int)` sur un `double` = UB. C'est ce qui rend `printf` dangereux avec un mauvais format.

`static` (fonction/variable globale) = **portée limitée au fichier**. `static` (variable locale) = **conserve sa valeur** entre les appels. `extern` = « déclarée ici, **définie ailleurs** ». `inline` = suggestion au compilateur (chapitre 06).

## À retenir
- `struct` = données groupées ; passage **par copie** ; `.` sur valeur, `->` sur pointeur.
- `enum` = `int` déguisé ; `union` = même mémoire, plusieurs lectures ; **champs de bits : ne jamais pour des formats externes**.
- Le **remplissage** existe : ranger les champs du plus grand au plus petit ; `sizeof` ≠ somme.
- Un **pointeur de fonction** = un callback ; `typedef` le rend lisible ; on passe un `void *contexte` à côté.
- `qsort` : comparer avec `(a > b) - (a < b)`.

## Exercices
1. Définis `Rect { Point min, max; }` et `double aire(const Rect *r)`. Teste avec un rectangle inversé : que décides-tu ?
2. Implémente une **liste chaînée** de `int` : `ajouter_en_tete`, `longueur`, `liberer`. Vérifie avec ASan qu'il n'y a **aucune fuite**.
3. Affiche `sizeof` et `offsetof` de chaque champ de `struct Mal`, puis propose un réordonnancement.
4. Écris `int appliquer(int (*f)(int), int x)` et appelle-la avec `abs`, puis avec ta propre fonction.
