# 03 — C : tableaux, chaînes et pointeurs

Exemple de référence : `exemples/c03_pointeurs.c` (compilé et exécuté). C'est **le** chapitre à ne pas survoler : toute la suite (mémoire, `struct`, liens avec Python) en dépend.

## 1. La mémoire est une suite d'octets numérotés
Une variable est une **zone** de mémoire : une **adresse** (son numéro d'octet de départ), un **type** (sa taille et son interprétation). Un **pointeur** est une variable qui **contient une adresse**.

| Écriture | Lecture |
|---|---|
| `int x = 5;` | `x` est un `int` qui vaut 5 |
| `int *p = &x;` | `p` est un **pointeur vers `int`** ; **`&x`** = « adresse de `x` » |
| `*p` | **déréférencement** : l'`int` situé à l'adresse `p` (ici 5) |
| `*p = 9;` | écrit 9 dans `x` (via `p`) |
| `int *q = NULL;` | pointeur « vers rien » (`NULL` = adresse 0) |

```c
void echanger(int *p, int *q) { int t = *p; *p = *q; *q = t; }
int a = 1, b = 2;
echanger(&a, &b);          /* a=2, b=1 (sortie vérifiée) */
```
Déréférencer `NULL`, un pointeur non initialisé ou un pointeur **vers un objet détruit** = **comportement indéfini** (souvent un *segmentation fault*, mais pas toujours : parfois pire, un résultat faux **silencieux**).

## 2. Tableaux
```c
int t[5] = {10, 20, 30, 40, 50};
int z[5] = {0};              /* tout à zéro */
int u[] = {1, 2, 3};         /* taille déduite : 3 */
int m[2][3] = {{1,2,3},{4,5,6}};   /* matrice : 2 lignes de 3, stockée ligne par ligne */
```
- Les indices vont de **0 à n−1**. **Aucune vérification** de bornes : `t[5]` est un UB (lecture ou écriture dans la mémoire voisine).
- Un tableau a une **taille fixe** connue du compilateur : `sizeof t / sizeof t[0]` = nombre d'éléments (5, vérifié ; `sizeof t` = 20).
- **Un tableau passé à une fonction se réduit à un pointeur** (sa taille est perdue) :
```c
void f(int t[])  {…}     /* identique à : */
void f(int *t)   {…}     /* sizeof t y vaut 8, pas 20 ! Toujours passer la taille à côté : */
void f(const int *t, size_t n) {…}
```
- **VLA** (tableaux de taille variable, `int t[n]`) : facultatifs depuis C11, absents de C++ ; risque de **dépassement de pile** ; à éviter.

## 3. Arithmétique de pointeurs
Un pointeur `int *p` avance **d'un élément** (4 octets), pas d'un octet :
```c
int *p = t;                 /* « t » se décompose en &t[0] */
*(p + 2) == t[2];           /* 30 : t[i] est exactement *(t + i) */
p++;                        /* pointe maintenant sur t[1] */
size_t k = &t[4] - &t[1];   /* 3 : différence = nombre d'éléments (ptrdiff_t) */
```
| Opération | Autorisée | Remarque |
|---|---|---|
| `p + n`, `p - n`, `p++` | oui | reste dans le tableau, **ou un élément après la fin** |
| `p - q` | oui | uniquement **dans le même tableau** |
| `p < q`, `p == q` | oui | idem |
| `p + q`, `p * 2` | **non** | n'a pas de sens |
| déréférencer « un après la fin » | **non** | UB |

`void *` : pointeur **sans type** ; peut recevoir n'importe quelle adresse (en C, conversion implicite ; **en C++, un cast est obligatoire**) ; on ne peut ni le déréférencer ni faire de l'arithmétique dessus (extension GNU mise à part).

## 4. `const` et pointeurs : la règle de lecture « de droite à gauche »
| Déclaration | Ce qu'on ne peut pas faire |
|---|---|
| `const int *p` (ou `int const *p`) | modifier `*p` (la donnée) ; `p` peut changer |
| `int *const p` | modifier `p` (l'adresse) ; `*p` peut changer |
| `const int *const p` | rien des deux |

Lire : « `p` est un pointeur (`*`) vers un `int` constant ». **Mettre `const` sur tout paramètre pointeur qu'on ne modifie pas** : c'est la documentation la plus fiable.

## 5. Les chaînes de caractères : des tableaux de `char` terminés par `'\0'`
**C n'a pas de type « chaîne »**. `"abc"` est un tableau de **4** `char` : `'a' 'b' 'c' '\0'`. Le zéro final (l'octet nul) marque la fin.

```c
char nom[16] = "Awa";           /* copie modifiable, dans un tableau de 16 octets */
const char *msg = "banane";     /* pointe vers un littéral : NE PAS MODIFIER (UB) */
```
| | `char s[] = "abc";` | `const char *s = "abc";` |
|---|---|---|
| Nature | tableau (copie) | pointeur vers un littéral |
| Modifier `s[0]` | **oui** | **UB** (zone en lecture seule) |
| `sizeof s` | 4 | 8 (taille du pointeur) |

### Fonctions de `<string.h>`
| Fonction | Rôle | Piège |
|---|---|---|
| `strlen(s)` | longueur (sans le `\0`), **parcourt** la chaîne | O(n) : ne pas l'appeler dans la condition d'une boucle |
| `strcmp(a, b)` | compare : `<0`, `0`, `>0` | ne **pas** utiliser `==` sur des chaînes (compare des adresses) |
| `strncmp(a, b, n)` | compare n caractères | |
| `strcpy(d, s)` | copie | **aucune** vérification de taille : à **proscrire** |
| `strncpy(d, s, n)` | copie, **sans garantir** le `\0` | à utiliser avec précaution (voir ci-dessous) |
| `strcat(d, s)` / `strncat(d, s, n)` | concatène | `n` = **place restante**, pas la taille totale |
| `strchr(s, c)` / `strrchr` / `strstr(s, sous)` | recherche | retournent un **pointeur** ou `NULL` |
| `memcpy(d, s, n)` / `memmove` / `memset` / `memcmp` | travaillent sur des **octets** | `memcpy` : zones **ne se chevauchant pas** ; sinon `memmove` |

### La bonne manière : `snprintf`
```c
char tampon[8];
int n = snprintf(tampon, sizeof tampon, "valeur=%d", 123456);
/* écrit AU PLUS 7 caractères + '\0' : tampon = "valeur=", n vaut 13 (longueur voulue) */
if (n < 0 || (size_t)n >= sizeof tampon) { /* tronqué : à traiter */ }
```
Sortie vérifiée : `snprintf voulait ecrire 13 caracteres, tampon="valeur="`. GCC, avec `-Wall`, **avertit à la compilation** (`-Wformat-truncation`) parce qu'il voit que la chaîne sera tronquée : *l'avertissement est ici l'illustration voulue*. **`snprintf` est la fonction à privilégier** pour construire une chaîne : taille bornée, `\0` garanti, valeur de retour utile.

### Concaténation bornée
```c
char nom[16] = "Awa";
strncat(nom, "-Ngo", sizeof nom - strlen(nom) - 1);   /* place restante - 1 pour le '\0' */
```

### Caractères et octets
- `'a'` est un **`int`** en C (un `char` en C++) ; `"a"` est un tableau de 2 `char`.
- `<ctype.h>` : `isdigit`, `isalpha`, `isspace`, `toupper`, `tolower` — argument : un `unsigned char` converti (ou `EOF`).
- **UTF-8** : un caractère peut occuper 1 à 4 octets ; `strlen` compte des **octets**, pas des caractères (`"é"` fait 2). Pour du vrai texte Unicode : bibliothèque (ICU, `libunistring`) ou `mbstowcs` ; à garder en tête quand on échange des chaînes avec **Python** (qui, lui, travaille en points de code Unicode).

## 6. Exemple : parcourir une chaîne avec un pointeur
```c
static size_t compter(const char *s, char c) {
    size_t n = 0;
    for (; *s != '\0'; s++)       /* on s'arrête à l'octet nul */
        if (*s == c) n++;
    return n;
}
/* compter("banane", 'a') → 2 */
```

## 7. Pointeurs sur pointeurs, tableaux de chaînes
```c
int main(int argc, char **argv) {          /* argv : tableau de pointeurs vers des chaînes */
    for (int i = 0; i < argc; i++) printf("argv[%d] = %s\n", i, argv[i]);
    return 0;
}
```
`char **argv` = « pointeur vers pointeur vers `char` » = tableau de `argc` chaînes (suivi d'un `NULL`). Lire les déclarations **de l'identificateur vers l'extérieur** (l'outil **`cdecl`** aide : *« declare argv as array of pointer to char »*).

## 8. Erreurs fréquentes (toutes des UB)
| Erreur | Exemple |
|---|---|
| Sortie des bornes | `t[5]` sur un tableau de 5 |
| Chaîne sans `\0` | copier exactement `n` caractères avec `strncpy` puis utiliser comme chaîne |
| Pointeur vers variable locale | `int *f(void) { int x = 3; return &x; }` ← `x` meurt au `return` |
| Modifier un littéral | `char *s = "abc"; s[0] = 'X';` |
| `sizeof` d'un paramètre tableau | donne la taille d'un **pointeur** |
| Oublier la place du `\0` | `char t[3] = "abc";` (trop petit d'un octet) |

Le chapitre 13 montre **comment ASan les attrape**.

## À retenir
- Un pointeur contient une **adresse** ; `&` prend l'adresse, `*` suit le pointeur.
- Un tableau n'a **pas de vérification de bornes** ; passé à une fonction, il devient un pointeur → **toujours passer la taille**.
- Une chaîne = `char[]` terminé par `'\0'` ; comparer avec `strcmp`, construire avec **`snprintf`**.
- `const` sur tout pointeur qui ne modifie pas ; ne jamais renvoyer l'adresse d'une variable locale.

## Exercices
1. Écris `size_t ma_strlen(const char *s)` avec un pointeur uniquement, puis compare avec `strlen` sur 5 chaînes.
2. Écris `void inverser(char *s)` qui retourne une chaîne sur place. Que se passe-t-il si tu l'appelles avec un **littéral** ?
3. Écris `char *dupliquer(const char *s)` (chapitre 04 : `malloc`) qui retourne une copie ; qui doit appeler `free` ?
4. Pourquoi `sizeof(argv)` ne donne-t-il pas le nombre d'arguments ? Comment l'obtenir ?
