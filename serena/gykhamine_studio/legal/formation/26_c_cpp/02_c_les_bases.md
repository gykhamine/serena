# 02 — C : les bases du langage

Exemple de référence : `exemples/c02_types.c` (compilé et exécuté). Standard utilisé : **C17**.

## 1. Un programme C minimal
```c
#include <stdio.h>          /* inclut les déclarations de printf, puts, FILE… */

int main(void) {            /* point d'entrée ; (void) = « aucun paramètre » */
    printf("Bonjour depuis C\n");
    return 0;               /* 0 = succès ; autre valeur = échec (code de sortie) */
}
```
- Une **fonction** a un type de retour, un nom, des paramètres typés.
- Chaque instruction se termine par **`;`**. Les blocs sont entre **`{ }`**.
- `main` peut aussi s'écrire `int main(int argc, char **argv)` pour recevoir les arguments de la ligne de commande (`argv[0]` = nom du programme).
- `return 0;` à la fin de `main` est **implicite** depuis C99, mais on l'écrit.
- **`int main()`** (parenthèses vides) signifie en C « paramètres non précisés » : écrire **`(void)`**.

## 2. Les types fondamentaux
Les tailles **dépendent de la plateforme** ; sur Linux x86-64 (vérifié) :

| Type | Taille | Plage (approx.) | Format `printf` |
|---|---|---|---|
| `char` | 1 | −128..127 ou 0..255 (**signe non défini** par la norme) | `%c`, `%d` |
| `short` | 2 | ±32 767 | `%hd` |
| `int` | 4 | ±2 147 483 647 | `%d` |
| `long` | **8** (4 sous Windows !) | ±9,2·10¹⁸ | `%ld` |
| `long long` | 8 | ±9,2·10¹⁸ | `%lld` |
| `float` | 4 | ~7 chiffres | `%f` |
| `double` | 8 | ~15 chiffres | `%f`, `%.2f` |
| `size_t` | 8 | non signé : tailles et indices | **`%zu`** |
| pointeur | 8 | une adresse | `%p` |

Pour des tailles **garanties**, utiliser `<stdint.h>` :
| Type | Sens |
|---|---|
| `int8_t`, `int16_t`, `int32_t`, `int64_t` | entiers signés de taille **exacte** |
| `uint8_t` … `uint64_t` | non signés |
| `size_t` | taille d'objet / indice de tableau |
| `ptrdiff_t` | différence de deux pointeurs |
| `intptr_t`, `uintptr_t` | entier assez grand pour contenir une adresse |

`<stdbool.h>` apporte `bool`, `true`, `false` (en C ≤ 17 ; ils sont natifs en C23 et en C++). `<limits.h>` donne `INT_MAX`, `UINT_MAX`, `LONG_MAX`…

`sizeof` est un **opérateur** évalué à la compilation : `sizeof(int)`, `sizeof x`. Son résultat est un `size_t`.

## 3. Variables, initialisation, `const`
```c
int a = 5;          /* initialiser TOUJOURS */
int b;              /* ✗ variable locale non initialisée : valeur indéterminée (UB à la lire) */
const double PI = 3.14159265;   /* ne peut plus être modifiée */
```
- Variable **locale** (dans une fonction) : **non initialisée** par défaut. Variable **globale** ou `static` : initialisée à **0** par défaut.
- Déclarer **près de l'usage** (C99) : `for (int i = 0; …)`.
- **`const`** : promesse du programmeur, vérifiée par le compilateur. `const int *p` = pointeur vers un entier non modifiable via `p` ; `int *const p` = pointeur **lui-même** non modifiable (chapitre 03).

## 4. Opérateurs
| Famille | Opérateurs | Remarque |
|---|---|---|
| Arithmétique | `+ - * / %` | `%` = reste ; `/` entier **tronque vers zéro** |
| Comparaison | `== != < <= > >=` | donnent `0` ou `1` (`int`) |
| Logique | `&& \|\| !` | **court-circuit** : `a && f()` n'appelle pas `f` si `a` est faux |
| Bit à bit | `& \| ^ ~ << >>` | sur entiers ; **non signés** de préférence |
| Affectation | `= += -= *= /= %= &= \|= ^= <<= >>=` | `=` est une **expression** (il a une valeur) |
| Incrément | `++ --` | préfixe `++i` / suffixe `i++` |
| Condition | `c ? a : b` | expression |
| Adresse / déréférence | `& *` | chapitre 03 |
| Virgule | `,` | rare ; évite |

Sortie vérifiée de `c02_types.c` :
```text
7/2=3  7%2=1  7/2.0=3.50  -7/2=-3  -7%2=-1
(int)3.99 = 3
a>b = 1, a&b=1, a|b=7, a^b=6, a<<2=20
```
`-7/2` vaut **−3** (troncature vers zéro) et `-7%2` vaut **−1** : le reste prend le signe du dividende. Ce n'est **pas** le comportement de Python (`-7//2 == -4`, `-7%2 == 1`).

### Les pièges classiques
```c
if (x = 3)  { … }        /* ✗ affecte 3 à x et teste « vrai » ; gcc -Wall : suggest parentheses */
if (x == 3) { … }        /* ✓ */
```
Le compilateur **avertit**, mais ne refuse pas : c'est la raison d'être de `-Wall`.

## 5. Conversions et dépassements
```c
double d = 3.99;
int i = (int)d;          /* conversion explicite (cast) : 3, la partie décimale est perdue */
```
| Situation | Comportement |
|---|---|
| Entier **non signé** qui dépasse | **défini** : retour modulo 2ⁿ (`uint8_t` 250+10 → **4**, vérifié) |
| Entier **signé** qui dépasse | **comportement indéfini** (UB) : le compilateur suppose que ça n'arrive jamais |
| `int` ↔ `unsigned` dans une comparaison | le signé est converti en non signé : **`-1 < 1u` est faux** |
| `int` → `float`/`double` | peut perdre de la précision (au-delà de 2²⁴ pour `float`) |
| `double` → `int` | tronque ; UB si hors plage |
| `char` en tant qu'indice | attention si `char` est signé |

Règle d'or : **`size_t` et `uint*_t` pour les tailles et les indices ; `int` pour le calcul courant ; jamais de mélange signé/non signé dans une comparaison** (`-Wextra` signale `-Wsign-compare`).

Exemple de piège de boucle :
```c
for (size_t i = n - 1; i >= 0; i--) { … }   /* ✗ boucle infinie : i non signé n'est jamais < 0 */
```

## 6. Structures de contrôle
```c
if (n < 0) { puts("négatif"); }
else if (n == 0) { puts("zéro"); }
else { puts("positif"); }

for (int i = 0; i < 5; i++) { printf("%d ", i); }

int k = 10;
while (k > 0) { k -= 3; }
do { k++; } while (k < 3);         /* exécuté au moins une fois */

switch (c) {
    case 'a': case 'e': puts("voyelle"); break;   /* sans break : ON TOMBE dans le cas suivant */
    default:  puts("autre");
}
```
- Toute valeur **non nulle** est vraie ; `0` est faux.
- `break` sort de la boucle/du `switch` ; `continue` passe à l'itération suivante ; `goto` existe, utile **uniquement** pour le nettoyage en cas d'erreur (chapitre 07).
- `switch` : toujours finir chaque `case` par `break` (ou commenter `/* fallthrough */`) ; `-Wextra` signale les oublis.

## 7. Fonctions
```c
static int carre(int n) { return n * n; }          /* static : visible seulement dans ce fichier */

static void echanger(int *p, int *q) {             /* passage « par adresse » */
    int t = *p; *p = *q; *q = t;
}
```
- **Tout est passé par valeur** : une **copie** de l'argument. Pour modifier l'original, on passe son **adresse** (un pointeur).
- Un **prototype** (déclaration) doit précéder tout appel : `int carre(int n);`. Il va dans le **`.h`** (chapitre 06).
- Une fonction qui ne retourne rien : `void`. Appeler une fonction **non déclarée** est une **erreur en C99+** (warning `implicit declaration` ; erreur depuis GCC 14).
- **Récursion** possible ; la pile est limitée (~8 Mio par défaut ; `ulimit -s`).

### Piège : l'ordre d'évaluation des arguments n'est **pas** défini
```c
printf("norme=%.1f appels=%zu\n", vec_norme(s), vec_compteur());   /* ✗ lequel est appelé d'abord ? */
```
Ce code, dans une première version du projet du chapitre 06, a affiché **`appels=1`** au lieu de `2` : GCC évalue les arguments **de droite à gauche**, un autre compilateur de gauche à droite. **Ne jamais écrire deux expressions à effets de bord dans la même instruction.** Séparer :
```c
double n = vec_norme(s);
printf("norme=%.1f appels=%zu\n", n, vec_compteur());     /* ✓ ordre garanti */
```
Même famille : `i = i++ + ++i;` est un **UB**.

## 8. Entrées/sorties de base
| Fonction | Usage |
|---|---|
| `printf(format, …)` | affichage formaté sur `stdout` |
| `puts(s)` | `s` + saut de ligne |
| `putchar(c)` | un caractère |
| `fprintf(stderr, …)` | messages d'erreur (**non** mis en tampon) |
| `snprintf(buf, taille, fmt, …)` | écrit dans un tampon **borné** (chapitre 03) |
| `scanf`, `fgets`, `getline` | lecture (chapitre 07) |

| Format | Type attendu |
|---|---|
| `%d`, `%i` | `int` |
| `%u` | `unsigned int` |
| `%ld`, `%lld` | `long`, `long long` |
| **`%zu`** | **`size_t`** |
| `%f`, `%.3f` | `double` (aussi pour `float`, promu) |
| `%c`, `%s` | caractère, chaîne |
| `%x`, `%o` | hexadécimal, octal |
| `%p` | pointeur (`(void *)p`) |
| `%%` | un `%` littéral |

**Le format doit correspondre exactement au type** : `printf("%d", 1L)` est un UB ; `-Wall` (`-Wformat`) le détecte tant que le format est un **littéral**. Ne **jamais** passer une chaîne non maîtrisée comme format : `printf(s)` → `printf("%s", s)`.

## À retenir
- `int main(void)` ; `return 0` = succès.
- Tailles de types **dépendantes** de la plateforme : `<stdint.h>` quand la taille compte ; **`%zu`** pour `size_t`.
- Non initialisé = valeur **indéterminée** ; dépassement **signé** = **UB** ; dépassement **non signé** = modulo.
- `=` n'est pas `==` ; `/` entier tronque ; **tout est passé par valeur**.
- L'ordre d'évaluation des arguments est **non spécifié**.

## Exercices
1. Prédis puis vérifie : `printf("%d %d %d\n", 7/2, -7/2, 7%-2);`.
2. Écris `int somme_chiffres(unsigned n)` (par divisions par 10) ; teste-la avec 0, 9, 12345.
3. Que fait `printf("%d\n", (unsigned char)300);` ? Pourquoi `-Wconversion` n'avertit-il pas toujours ?
4. Écris une boucle `for (size_t i = 5; i >= 0; i--)` ; compile avec `-Wall -Wextra`. Quel avertissement ? Corrige-la.
