# 14 — Synthèse : pièges, pont vers Python, projet final `statlib`

## 1. Les 20 pièges les plus coûteux
| # | Piège | Langage | Parade |
|---|---|---|---|
| 1 | Variable locale **non initialisée** | C/C++ | initialiser ; `-Wall -Wextra -O2` |
| 2 | **Débordement** de tableau / tampon | C/C++ | tailles passées, `snprintf`, `std::vector::at`, ASan |
| 3 | **Dépassement d'entier signé** = UB | C/C++ | non signés, vérifier avant, UBSan |
| 4 | Mélange signé / non signé (`i >= 0` avec `size_t`) | C/C++ | `-Wextra`, types adaptés |
| 5 | **`=` dans un `if`** | C/C++ | `-Wall` |
| 6 | Chaîne sans `'\0'` ; `strcpy` sans borne | C | `snprintf`, `std::string` |
| 7 | **`sizeof` d'un paramètre tableau** | C | passer la taille ; `std::span` |
| 8 | `realloc` : `p = realloc(p, …)` | C | pointeur temporaire |
| 9 | Retourner l'adresse d'une **variable locale** | C/C++ | allouer, ou valeur de retour |
| 10 | **Use-after-free**, double `free`, fuite | C/C++ | propriété claire ; RAII ; ASan |
| 11 | Ordre d'évaluation des arguments **non défini** | C/C++ | une instruction = un effet de bord |
| 12 | Macro sans parenthèses / évaluant deux fois | C | `static inline`, `constexpr` |
| 13 | Définition dans un `.h` → `multiple definition` | C/C++ | `inline` ou `.c` ; gardes |
| 14 | **Ordre de `-l`** ; `-lm` oublié | C/C++ | sources d'abord, `-l` à la fin |
| 15 | `new[]` / `delete` ou `malloc` / `delete` mélangés | C++ | `vector`, `make_unique` |
| 16 | Base polymorphe **sans destructeur virtuel** | C++ | `virtual ~Base() = default;` |
| 17 | **Slicing** : copie d'un dérivé dans une base | C++ | pointeurs/références, `unique_ptr` |
| 18 | `string_view`/`span`/itérateur **pendants** | C++ | durée de vie du propriétaire |
| 19 | **Exception** qui traverse une frontière C | C++ | `try { } catch (...)` dans la façade |
| 20 | **Tableau C ↔ `ctypes`** sans `argtypes`/`restype` | C ↔ Python | toujours les déclarer |

## 2. Comparaison C / C++ / Python (pour qui vient de Python)
| Notion | **Python** | **C** | **C++** |
|---|---|---|---|
| Typage | dynamique | statique, faible | statique, plus strict |
| Entiers | **taille illimitée** | taille fixe, **débordent** | idem C |
| `-7 // 2`, `-7 % 2` | `-4`, `1` | `-3`, `-1` (troncature vers 0) | `-3`, `-1` |
| Chaîne | `str` (Unicode) | `char[]` + `'\0'` (octets) | `std::string` (octets) |
| Liste | `list` | tableau + `realloc` | `std::vector` |
| Dictionnaire | `dict` | à écrire / bibliothèque | `std::unordered_map` / `map` |
| Mémoire | **ramasse-miettes** | **manuelle** | **RAII** (automatique, déterministe) |
| Erreurs | exceptions | codes de retour + `errno` | exceptions **et** codes |
| `None` | `None` | `NULL` | `nullptr`, `std::optional` |
| Boucle `for x in v` | native | `for (i…)` | `for (auto &x : v)` |
| Passage de paramètres | références d'objets | **valeur** (copie) ; adresse pour modifier | valeur, `T &`, `const T &` |
| Module / bibliothèque | `import` | `#include` + `-l` | `#include` + `-l` (+ `import` en C++20 modules, peu supporté) |
| Exécution | interprétée | **compilée** | **compilée** |
| Tests rapides | REPL | compiler-lancer | compiler-lancer |

## 3. Le pont vers Python : ce qu'il reste à voir
Le cours **suivant** (« Python + C/C++ ») s'appuiera sur ce qui précède. Voici l'aperçu, pour fixer le vocabulaire :

| Technique | Principe | Prérequis C/C++ |
|---|---|---|
| **`ctypes`** | charger un `.so` **C** et l'appeler, sans compiler d'extension | `.so` (`-fPIC -shared`), **`extern "C"`**, types simples (chapitres 06, 12) |
| **`cffi`** | idem, avec lecture des en-têtes C | idem |
| **API C de CPython** (`Python.h`) | écrire un **module** natif (`PyInit_xxx`) | C ; comptage de références ; `python3-dev` |
| **`pybind11`**, **`nanobind`** | lier du **C++** moderne à Python (classes, `std::vector`, lambdas) | C++17/20 (chapitres 08–11) |
| **Cython** | du Python annoté et compilé en C | C |
| **`setuptools` + `Extension`**, **`meson-python`**, **`scikit-build-core` (CMake)** | **construire** et empaqueter | `gcc`/`g++` (chapitre 01) |

### Aperçu vérifié : une extension C minimale compilée à la main
`exemples/apercu_extension/cdemo.c` (≈ 20 lignes) :
```c
#define PY_SSIZE_T_CLEAN
#include <Python.h>

static PyObject *cdemo_carre(PyObject *self, PyObject *args) {
    (void)self;
    long n;
    if (!PyArg_ParseTuple(args, "l", &n)) return NULL;    /* exception Python déjà levée */
    return PyLong_FromLong(n * n);
}
static PyMethodDef methodes[] = {
    {"carre", cdemo_carre, METH_VARARGS, "Retourne n au carre."},
    {NULL, NULL, 0, NULL}
};
static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "cdemo", .m_doc = "Apercu d'extension C", .m_size = -1, .m_methods = methodes,
};
PyMODINIT_FUNC PyInit_cdemo(void) { return PyModule_Create(&module); }
```
```bash
python3-config --includes
#   -I/usr/include/python3.12 -I/usr/include/python3.12
python3-config --extension-suffix
#   .cpython-312-x86_64-linux-gnu.so
gcc -std=c17 -Wall -Wextra -O2 -fPIC -shared $(python3-config --includes) cdemo.c \
    -o cdemo$(python3-config --extension-suffix)
python3 -c "import cdemo; print(cdemo.carre(12))"          # 144
python3 -c "import cdemo; cdemo.carre('x')"                # TypeError: 'str' object cannot be interpreted as an integer
```
Vérifié avec Python 3.12.3. **Rien de magique** : une extension Python est un **`.so`** (chapitres 01, 06) qui exporte `PyInit_nom`, compilé avec les **en-têtes de Python** (`python3-dev`) et le nom de fichier attendu par l'interpréteur (`.cpython-312-x86_64-linux-gnu.so`). Les prochains chapitres détailleront : le **comptage de références** (`Py_INCREF`/`Py_DECREF`), la gestion des **exceptions**, le **GIL**, la **construction** avec `setuptools`, et `pybind11` pour le C++.

## 4. Projet final : `statlib` — un coeur C, une façade C++, un appel Python
Tous les fichiers sont dans `exemples/statlib/` ; **tout a été compilé, testé et exécuté**, y compris sous `-fsanitize=address,undefined`.

### Architecture
```text
        ┌──────────────────────────┐
        │  stats.h  (API C)         │  ← « contrat » : codes d'erreur + sorties par pointeur
        │  stats.c  (coeur en C)    │  ← moyenne, variance, médiane, min/max
        └──────┬───────────┬───────┘
               │           │
   libstats.a  │           │  libstats.so (-fPIC -shared)
               │           │
   ┌───────────▼──┐   ┌────▼──────────────────┐
   │ series.hpp    │   │ test_stats.py          │
   │ (façade C++,  │   │ ctypes : argtypes,     │
   │  RAII,        │   │ restype, POINTER       │
   │  exceptions)  │   └────────────────────────┘
   │ main.cpp (CLI)│      test_stats.c (assert)
   └───────────────┘
```
| Fichier | Rôle | Chapitres mobilisés |
|---|---|---|
| `stats.h` | API C : `stats_status`, 4 fonctions, `stats_message`, gardes `extern "C"` | 05, 06, 07, 12 |
| `stats.c` | implémentation ; `qsort` sur une **copie** pour la médiane ; macro `VERIFIER` | 02–05, 07 |
| `series.hpp` | classe `Series` : `vector<double>`, **codes d'erreur → exceptions**, `std::span`, `initializer_list` | 08–11 |
| `main.cpp` | lit des nombres sur l'entrée standard, affiche les statistiques | 08, 11 |
| `test_stats.c` | tests avec `assert` et comparaison à tolérance | 07, 13 |
| `test_stats.py` | appel via `ctypes` du `.so` | 12 |
| `Makefile` | `libstats.a`, `libstats.so`, `statcli`, `test_stats`, **`make check`**, **`SAN=`** | 01, 06, 13 |

### L'API C (extrait de `stats.h`)
```c
typedef enum { STATS_OK = 0, STATS_ERR_ARG = -1, STATS_ERR_MEM = -2 } stats_status;

/* Toutes les fonctions : tab non NULL et n > 0, sinon STATS_ERR_ARG. Résultat dans *out. */
stats_status stats_moyenne(const double *tab, size_t n, double *out);
stats_status stats_variance(const double *tab, size_t n, double *out);   /* population */
stats_status stats_mediane(const double *tab, size_t n, double *out);    /* ne modifie pas tab */
stats_status stats_minmax(const double *tab, size_t n, double *min, double *max);
const char *stats_message(stats_status s);
```
Choix de conception (à comprendre, pas à copier) :
1. **Code retourné + résultat par pointeur** : pas d'exception, pas de valeur magique ; appelable depuis **tout** langage.
2. **`(const double *tab, size_t n)`** : le « tableau » **universel** de l'interopérabilité ; correspond à `vector::data()/size()` et au tableau `ctypes`.
3. **La médiane ne modifie pas l'entrée** : elle **copie** puis trie ; elle peut échouer pour manque de mémoire (`STATS_ERR_MEM`).
4. **Aucune mémoire allouée n'est rendue à l'appelant** : pas de question de propriété à la frontière.

### La façade C++ : codes d'erreur → exceptions
```cpp
class Series {
    std::vector<double> d_;
    static void verifier(stats_status s) { if (s != STATS_OK) throw std::runtime_error(stats_message(s)); }
public:
    Series() = default;
    Series(std::initializer_list<double> l) : d_(l) {}
    explicit Series(std::span<const double> s) : d_(s.begin(), s.end()) {}
    void ajouter(double x) { d_.push_back(x); }
    double moyenne() const { double r; verifier(stats_moyenne(d_.data(), d_.size(), &r)); return r; }
    /* variance, mediane, minmax : même schéma */
};
```
`Series` suit la **règle de 0** (chapitre 09) : un seul membre, `vector`, donc aucune fonction spéciale à écrire.

### Résultats vérifiés
```bash
$ make check
./test_stats
test_stats : tout est OK
python3 test_stats.py
statut : ok | moyenne = 5.0
statut : argument invalide

$ echo "3 1 4 1 5 9 2 6" | ./statcli
n=8 moyenne=3.875 mediane=3.5 variance=6.60938 min=1 max=9

$ echo -n "" | ./statcli
erreur : argument invalide        (code de sortie 1)

$ make clean && make SAN="-fsanitize=address,undefined" && make check     # tests sous sanitizers : OK
```

### Construire et tester
```bash
cd exemples/statlib
make                  # libstats.a  libstats.so  statcli  test_stats
make check            # tests C, puis test Python/ctypes
make SAN="-fsanitize=address,undefined" check
echo "10 20 30" | ./statcli
make clean
```

### Les appels `ctypes` du test (à garder en tête pour la suite)
```python
lib = ctypes.CDLL(str(pathlib.Path(__file__).with_name("libstats.so")))
lib.stats_moyenne.argtypes = [ctypes.POINTER(ctypes.c_double), ctypes.c_size_t, ctypes.POINTER(ctypes.c_double)]
lib.stats_moyenne.restype = ctypes.c_int
lib.stats_message.restype = ctypes.c_char_p
tab = (ctypes.c_double * 8)(2, 4, 4, 4, 5, 5, 7, 9)
out = ctypes.c_double()
st = lib.stats_moyenne(tab, 8, ctypes.byref(out))          # statut 0 ; out.value == 5.0
```
`size_t` ↔ `c_size_t`, `double *` ↔ `POINTER(c_double)`, `byref(out)` ↔ `&out`, tableau C ↔ `(c_double * n)(...)`.

## 5. Grille de contrôle du projet
- [ ] Le coeur **C** compile en `-std=c17 -Wall -Wextra -Wpedantic` **sans avertissement**.
- [ ] Le `.so` est compilé en `-fPIC -shared` ; `nm -D libstats.so | grep ' T '` montre **uniquement** les cinq fonctions `stats_*` avec des **noms C**.
- [ ] `make check` passe, **et** sous `-fsanitize=address,undefined`.
- [ ] Aucune exception ni type C++ dans l'API C (`stats.h`).
- [ ] Les entrées invalides (`NULL`, `n == 0`) renvoient `STATS_ERR_ARG`, jamais un plantage.
- [ ] `ldd libstats.so` ne montre que `libc` (le coeur C n'a **pas** besoin de `libstdc++`).

## 6. Récapitulatif du cours
| Chapitre | Idée-clé |
|---|---|
| 00 | `gcc` = C, `g++` = C++ ; C++ ≠ sur-ensemble de C ; UB = le grand danger |
| 01 | préprocesseur → compilation → assemblage → **liens** ; `-Wall -Wextra`, `-g`, `-O2`, `-fPIC -shared`, **sources avant `-l`** |
| 02 | types à taille fixe, conversions, débordements (signé = UB), `printf` exact, ordre d'évaluation indéfini |
| 03 | pointeurs, tableaux sans bornes, chaînes `\0`, `const`, `snprintf` |
| 04 | pile / tas, `malloc`/`free`, `realloc` sûr, quatre bugs mémoire, propriété |
| 05 | `struct`, `union`, `enum`, remplissage, pointeurs de fonction, callbacks |
| 06 | `.h` / `.c`, gardes, `static`, bibliothèques `.a` / `.so`, Makefile, `-MMD`, `nm`/`ldd` |
| 07 | stdio, `getline`, `errno`, `strtol`, `assert`, mise en tampon, POSIX |
| 08 | `std::string`, `vector`, `map`, références, `auto`, espaces de noms |
| 09 | classes, **RAII**, règle de 0/3/5, déplacement, héritage, `virtual`, `override` |
| 10 | templates, STL, itérateurs, algorithmes, lambdas, concepts, ranges |
| 11 | `unique_ptr`/`shared_ptr`/`weak_ptr`, `move`, exceptions, `optional`/`variant`/`span` |
| 12 | `extern "C"`, name mangling, façade C, **ABI**, pas d'exception à la frontière |
| 13 | warnings, **ASan/UBSan/TSan**, `-fanalyzer`, `gdb`, `valgrind`, mesures |
| 14 | pièges, ponts vers Python, projet `statlib` |

## 7. Pour continuer
- **Langage C** : *The C Programming Language* (Kernighan & Ritchie), *Modern C* (Jens Gustedt, gratuit en ligne), *C: A Reference Manual*, le manuel `man 3`, **cppreference.com** (section C).
- **Langage C++** : *A Tour of C++* (Stroustrup), **cppreference.com**, **isocpp.org**, **C++ Core Guidelines** (règles de style et de sûreté), *Effective Modern C++* (Meyers).
- **Outils** : manuel de **GCC** (gcc.gnu.org/onlinedocs), `info make`, **GDB** (sourceware.org/gdb), documentation des **sanitizers** (clang.llvm.org/docs/AddressSanitizer.html, valide aussi pour GCC), **Compiler Explorer** (godbolt.org) pour lire l'assembleur produit.
- **Python et natif** : *Extending and Embedding the Python Interpreter* et *Python/C API Reference* (docs.python.org), documentation de **`ctypes`**, **`pybind11`**, **`nanobind`**, **Cython**, **PyPA** (packaging).
- **Pratique** : lire le code de petites bibliothèques C bien écrites (`cJSON`, `sqlite` par extraits, `zlib`), refaire ses propres structures de données, **toujours** sous sanitizers.

## À retenir
Le C et le C++ donnent la **maîtrise** ; le prix est la **responsabilité** : tailles, durées de vie, propriété. Les outils (**warnings, sanitizers, tests**) transforment cette responsabilité en **habitude vérifiable**. Pour parler à Python : **un coeur simple, une API C plate, des types élémentaires, des erreurs par codes, la mémoire rendue par qui l'a prise.**

## Exercices finaux
1. Réalise `statlib` de bout en bout (fichiers + `make check`), puis ajoute `stats_ecart_type` et `stats_percentile(tab, n, p, &out)` ; teste en C, via `Series`, et via `ctypes`.
2. Ajoute à l'API un **rappel** : `stats_pour_chaque(tab, n, void (*cb)(double, void *), void *ctx)` ; utilise-le depuis C++ avec une **lambda sans capture** et depuis `ctypes` avec `CFUNCTYPE`.
3. Rends `libstats.so` **minimal** : `-fvisibility=hidden` + macro `API` ; vérifie avec `nm -D`.
4. Écris un second binaire `statcli2` (C pur, sans C++) qui lit un fichier de nombres avec `getline` + `strtod` et affiche les mêmes statistiques ; compare les résultats avec `statcli`.
5. Introduis volontairement un bug (une fuite dans `stats_mediane`, un off-by-one dans `stats_minmax`) et retrouve-le **uniquement avec les outils** du chapitre 13.
