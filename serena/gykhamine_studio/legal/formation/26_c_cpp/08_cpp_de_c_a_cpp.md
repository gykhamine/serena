# 08 — C++ : de C à C++

Exemple de référence : `exemples/cpp08_bases.cpp` (compilé avec `g++ -std=c++20 -Wall -Wextra -Wpedantic`, exécuté).

```bash
g++ -std=c++20 -Wall -Wextra -Wpedantic -O2 -g prog.cpp -o prog
```

## 1. Ce qui change dès la première ligne
```cpp
#include <iostream>               // pas de « .h » pour la bibliothèque standard C++
int main() {                      // (void) inutile : () = aucun paramètre
    std::cout << "Bonjour depuis C++\n";
}                                 // return 0 implicite dans main
```
- La bibliothèque C++ vit dans l'espace de noms **`std::`**. Les en-têtes C sont accessibles sous la forme **`<cstdio>`, `<cstdlib>`, `<cmath>`, `<cstring>`** (noms dans `std::`, et souvent aussi globaux).
- **`using namespace std;`** : évite `std::` mais **pollue** l'espace de noms ; **à ne jamais mettre dans un `.h`** ; en `.cpp`, préférer des `using std::vector;` ciblés.
- `<<` et `>>` : opérateurs de **flux**. `std::cout` (sortie), `std::cerr` (erreurs), `std::cin` (entrée).
- `'\n'` plutôt que `std::endl` (qui **vide** le tampon : lent).

## 2. Les différences avec C qui font des erreurs
| Point | **C** | **C++** |
|---|---|---|
| `void *` → `T *` | conversion **implicite** | **cast obligatoire** (`static_cast<T*>`) ; en pratique on n'utilise plus `malloc` |
| `'a'` | `int` | `char` |
| `bool`, `true`, `false` | `<stdbool.h>` | **natifs** |
| Nom de `struct` | `struct P` à répéter | `P` suffit |
| Fonctions sans prototype | permis (warning) | **erreur** |
| Tableaux de taille variable (VLA) | C99 | **absents** |
| Mots réservés supplémentaires | — | `class`, `new`, `delete`, `this`, `template`, `namespace`, `typename`, `private`… |
| Initialisation `goto` par-dessus | permis | refusé |
| Littéraux de structure `(P){…}` | C99 | **non** (utiliser `P{…}`) |

## 3. Références : des alias, pas des pointeurs
```cpp
void incrementer(int &n) { ++n; }       // n est un ALIAS de l'argument
int x = 10;
incrementer(x);                         // x vaut 11 : pas de &x, pas de *n
```
| | Pointeur `T *` | Référence `T &` |
|---|---|---|
| Peut être nul | oui (`nullptr`) | **non** |
| Peut être réaffecté | oui | **non** (liée à vie) |
| Syntaxe | `*p`, `&x` | comme une variable ordinaire |
| Usage typique | optionnel, tableaux, propriété | **paramètres**, valeurs de retour |

- **`const T &`** : référence en **lecture seule** ; **la** manière de passer un gros objet **sans copie** (`const std::vector<int> &v`). Peut recevoir un temporaire.
- Ne jamais retourner une référence vers une variable **locale**.
- **`nullptr`** remplace `NULL` (type dédié, pas un entier).

## 4. `std::string`
```cpp
std::string nom = "Awa";
std::string salut = "Bonjour " + nom + " !";            // concaténation naturelle
salut.size();                                            // 13 (en octets)
salut.substr(0, 7); salut.find("Awa"); salut.replace(8, 3, "Ngo");
salut += "!"; salut.empty(); salut.c_str();              // c_str() → const char * pour une API C
```
Gère sa mémoire **tout seul** (allocation, croissance, libération) : plus de `\0` ni de tampon à dimensionner. Comme en C, `size()` compte des **octets** (UTF-8 !).
Conversions : `std::to_string(42)`, `std::stoi("42")` (lève `std::invalid_argument` / `std::out_of_range`), `std::stod`.

## 5. `std::vector`, le tableau dynamique
```cpp
std::vector<int> v = {3, 1, 4, 1, 5};
v.push_back(9);                      // ajoute en fin (capacité doublée si besoin)
v.size();  v[2];  v.at(2);           // at() VÉRIFIE la borne (lève std::out_of_range)
v.front(); v.back(); v.pop_back(); v.clear();
v.data();                            // int * vers les données contiguës (pour une API C !)
v.reserve(1000);                     // prépare la capacité pour éviter les réallocations
```
**Contiguïté garantie** : `v.data()` et `v.size()` se passent directement à une fonction C (`stats_moyenne(v.data(), v.size(), &r)` : c'est ce que fait `statlib`, chapitre 14).

Boucles modernes :
```cpp
for (int x : v) s += x;                       // copie de chaque élément
for (const auto &x : v) std::cout << x;       // sans copie
for (auto &x : v) x *= 2;                     // modifie en place
```

## 6. `auto`, initialisation uniforme, `constexpr`, structured bindings
```cpp
auto n = 10;                         // int
auto nom = std::string("x");         // std::string
std::vector<int> a{1, 2, 3};         // initialisation par accolades : refuse les conversions qui perdent
int  b{3.5};                         // ERREUR : narrowing (utile !)
constexpr double PI = 3.14159265358979;       // constante évaluée à la compilation
constexpr int carre(int n) { return n * n; }  // fonction utilisable à la compilation
static_assert(carre(4) == 16);
std::map<std::string,int> m = {{"Awa", 25}};
for (const auto &[cle, val] : m) { … }       // décomposition (C++17)
```
`auto` : **n'écrivez pas** un type à rallonge qu'on déduit ; mais gardez les types **explicites** quand ils documentent l'intention (`size_t taille`, `double ratio`).

## 7. Espaces de noms et surcharge
```cpp
namespace maths {
    constexpr double PI = 3.14159265358979;
    inline double aire(double r) { return PI * r * r; }
    inline int    carre(int n)    { return n * n; }
    inline double carre(double x) { return x * x; }      // SURCHARGE : même nom, types différents
}
maths::aire(2);                      // 12.5664 (sortie vérifiée)
maths::carre(3); maths::carre(1.5);  // 9 ; 2.25
```
- **Surcharge** : le compilateur choisit selon les **types** des arguments (résolution parfois subtile ; **ambiguïtés** → erreur).
- **Arguments par défaut** : `void f(int a, int b = 10);`.
- `namespace { … }` (anonyme) : équivalent C++ du `static` de fichier.
- **`inline`** sur une fonction définie dans un `.hpp` : évite `multiple definition` (une définition par unité).

## 8. Conteneurs associatifs
```cpp
std::map<std::string, int> age = {{"Awa", 25}, {"Boris", 40}};   // arbre ordonné (par clé)
age["Chloe"] = 31;                    // [] CRÉE l'entrée si absente (valeur 0)
auto it = age.find("Zoe");            // find() ne crée rien
bool trouve = (it != age.end());
std::unordered_map<std::string,int> h;   // table de hachage, accès moyen O(1)
```
Sortie vérifiée : `Awa=25 Boris=40 Chloe=31` (ordre alphabétique de `map`) et `Zoe trouvee ? false`. `contains(clé)` existe en C++20.

## 9. Mémoire : `new`/`delete`… **à éviter**
```cpp
int *p = new int(5);       delete p;           // un objet
int *t = new int[10];      delete[] t;          // un tableau : delete[] OBLIGATOIRE
```
Ne pas mélanger `new`/`free` ou `malloc`/`delete`. **En C++ moderne, on n'écrit presque jamais `new`/`delete`** : on utilise `std::vector`, `std::string`, `std::unique_ptr` (chapitres 09 et 11).

## 10. Entrées/sorties C++
```cpp
std::cout << std::fixed << std::setprecision(2) << 3.14159 << '\n';    // <iomanip> ; 3.14
std::string ligne;  std::getline(std::cin, ligne);
double x;  while (std::cin >> x) { … }          // lit jusqu'à échec
std::ifstream in("donnees.txt");   // <fstream> ; fermé AUTOMATIQUEMENT à la sortie de portée (RAII)
if (!in) { std::cerr << "ouverture impossible\n"; return 1; }
```
C++20 : **`std::format`** (`<format>`) : **disponible avec GCC 13** (vérifié : `std::format("{} + {} = {:.2f}\n", 1, 2, 3.14159)` affiche `1 + 2 = 3.14` avec `-std=c++20`) ; absent des versions plus anciennes de GCC (< 13), où l'on utilise les flux, `printf` C (permis) ou la bibliothèque **{fmt}**.

## 11. Compiler et lier du C++ avec C
- Les en-têtes de la bibliothèque C se trouvent via `<cmath>`, etc. ; une bibliothèque C se lie normalement **mais** ses déclarations doivent être entourées de **`extern "C"`** (chapitre 12 ; les bons en-têtes le font déjà).
- `g++` lie **`libstdc++`** automatiquement.

## À retenir
- C++ ≠ C : `g++`, `std::`, plus de VLA, `void *` explicite, `nullptr`.
- **Références** (`T &`, `const T &`) pour les paramètres ; pointeurs pour l'**optionnel**.
- **`std::string`**, **`std::vector`**, **`std::map`** remplacent tableaux et `malloc` à la main ; `v.data()` pour parler à une API C.
- `at()` vérifie les bornes, `[]` non ; `map[]` **crée** l'entrée.
- `new`/`delete` : réserver à des cas rares ; préférer les conteneurs et les pointeurs intelligents.

## Exercices
1. Réécris `c04_memoire.c` (vecteur d'entiers) en **C++** avec `std::vector`. Combien de lignes disparaissent ?
2. Compte les fréquences de mots d'un fichier avec `std::ifstream` + `std::unordered_map<std::string,int>` ; affiche les 5 plus fréquents (indice : copie dans un `vector<pair<…>>` et `std::sort`).
3. Teste `v[10]` et `v.at(10)` sur un vecteur de 3 éléments, avec et sans `-fsanitize=address`.
4. Pourquoi `int b{3.5};` est-il refusé alors que `int b = 3.5;` ne l'est pas ? (Cherche *narrowing conversion*.)
