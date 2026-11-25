# 10 — C++ : templates, STL et lambdas

Exemple de référence : `exemples/cpp10_templates.cpp` (compilé et exécuté).

## 1. Les templates : écrire le code **une fois**, pour tous les types
```cpp
template <typename T>
T maximum(T a, T b) { return (a < b) ? b : a; }

maximum(3, 7);                        // T = int
maximum(2.5, 1.5);                    // T = double
maximum<std::string>("a", "b");       // T imposé (sinon : deux const char*, comparaison d'adresses !)
```
Sortie vérifiée : `7 2.5 b`.

Le compilateur **génère** une version par type utilisé (**instanciation**) : aucune surcharge à l'exécution (≠ polymorphisme virtuel), mais **code plus gros** et **messages d'erreur longs**.

### Règles pratiques
| Point | Détail |
|---|---|
| **Le code d'un template va dans le `.hpp`** | le compilateur doit **voir la définition** lors de l'instanciation ; sinon `undefined reference` |
| Déduction | les types des arguments donnent `T` ; ambiguïté (`maximum(1, 2.5)`) → erreur, on précise `maximum<double>(1, 2.5)` |
| Opérations exigées | `maximum` exige `operator<` : un type qui ne l'a pas → erreur **à l'instanciation** |
| Paramètres non types | `template <typename T, std::size_t N>` (ex. `std::array<T,N>`) |
| Variables, alias | `template <typename T> using Vec = std::vector<T>;` |

### Classe générique
```cpp
template <typename T>
class Pile {
    std::vector<T> d_;
public:
    void empiler(T x) { d_.push_back(std::move(x)); }
    T depiler() { T x = std::move(d_.back()); d_.pop_back(); return x; }
    bool vide() const { return d_.empty(); }
    std::size_t taille() const { return d_.size(); }
};
Pile<std::string> p;  p.empiler("un");  p.empiler("deux");
p.depiler();          // "deux" ; il en reste 1 (sortie vérifiée)
```
(`std::stack<T>` existe : ceci est pédagogique.) **CTAD** (C++17) : `std::pair p{1, 2.5};` déduit `pair<int,double>`.

### Contraintes (C++20 : **concepts**)
```cpp
#include <concepts>
template <std::totally_ordered T>
T maximum(T a, T b) { return (a < b) ? b : a; }
```
Un concept **documente** et **vérifie** ce qu'un type doit offrir ; l'erreur devient « `T` ne satisfait pas `totally_ordered` » au lieu de trente lignes d'instanciation. Autres : `std::integral`, `std::floating_point`, `std::invocable`, ou `requires` maison :
```cpp
template <typename T> requires requires(T a, T b) { a + b; }
T somme(T a, T b) { return a + b; }
```

## 2. La STL : conteneurs, itérateurs, algorithmes
Trois familles qui **se combinent** grâce à des interfaces communes.

### Conteneurs
| Conteneur | Structure | Accès | Insertion | À utiliser pour… |
|---|---|---|---|---|
| **`std::vector<T>`** | tableau contigu dynamique | O(1) indice | O(1) amorti en fin | **le choix par défaut** |
| `std::array<T,N>` | tableau de taille fixe | O(1) | — | taille connue à la compilation |
| `std::deque<T>` | blocs | O(1) | O(1) aux deux bouts | file à double extrémité |
| `std::list<T>` | liste doublement chaînée | O(n) | O(1) en position connue | rare (mauvaise localité mémoire) |
| `std::map<K,V>` / `std::set<K>` | arbre équilibré, **ordonné** | O(log n) | O(log n) | clés triées, parcours ordonné |
| **`std::unordered_map<K,V>`** / `unordered_set` | table de hachage | O(1) moyen | O(1) moyen | dictionnaire général |
| `std::stack`, `std::queue`, `std::priority_queue` | adaptateurs | | | pile, file, tas |
| `std::string`, `std::string_view` | chaînes | | | texte |
| `std::pair`, `std::tuple` | agrégats hétérogènes | | | valeurs groupées |

**Règle** : **`vector` d'abord**, mesurer ensuite. Sa contiguïté (cache processeur) bat souvent les structures « théoriquement meilleures ».

### Itérateurs : des « pointeurs généralisés »
```cpp
std::vector<int> v = {5, 2, 8, 1, 9, 3};
for (auto it = v.begin(); it != v.end(); ++it) std::cout << *it;   // begin() = premier, end() = APRÈS le dernier
```
`v.begin()`, `v.end()`, `v.rbegin()` (inverse), `v.cbegin()` (const). **Invalidation** : `push_back` (réallocation), `erase`, `insert` **invalident** les itérateurs sur un `vector` : ne pas en garder pendant une modification.

### Algorithmes de `<algorithm>` et `<numeric>`
```cpp
std::sort(v.begin(), v.end());                               // 1 2 3 5 8 9
std::sort(v.begin(), v.end(), [](int a, int b) { return a > b; });   // 9 8 5 3 2 1
auto n = std::count_if(v.begin(), v.end(), [seuil](int x) { return x > seuil; });
int  s = std::accumulate(v.begin(), v.end(), 0);             // <numeric> ; 28
v.erase(std::remove_if(v.begin(), v.end(), [](int x) { return x % 2 == 0; }), v.end());   // « erase-remove »
```
Sorties vérifiées : `1 2 3 5 8 9`, puis `9 8 5 3 2 1`, `3 valeurs > 4`, `somme=28`, `9 5 3 1` (après suppression des pairs).

| Famille | Fonctions |
|---|---|
| Recherche | `find`, `find_if`, `binary_search`, `lower_bound`, `min_element`, `max_element` |
| Transformation | `transform`, `for_each`, `fill`, `iota`, `copy`, `reverse`, `rotate` |
| Tri | `sort`, `stable_sort`, `partial_sort`, `nth_element` |
| Réduction | `accumulate`, `reduce`, `inner_product`, `count`, `any_of`, `all_of`, `none_of` |
| Ensembles (triés) | `set_union`, `set_intersection`, `merge` |

**Erase-remove** : `remove_if` **ne réduit pas** le conteneur : il range les éléments à garder au début et renvoie la nouvelle fin ; **`erase`** supprime ensuite la queue. (C++20 : **`std::erase_if(v, pred)`**, plus simple.)

### Ranges (C++20)
```cpp
#include <ranges>
auto carres_pairs = v | std::views::filter([](int x){ return x % 2 == 0; })
                      | std::views::transform([](int x){ return x * x; });
for (int x : carres_pairs) std::cout << x << ' ';
std::ranges::sort(v);                                // plus de begin()/end()
```
Les **vues** sont **paresseuses** (rien n'est calculé avant l'itération) et **ne possèdent pas** les données : ne pas les garder au-delà de la vie du conteneur.

## 3. Lambdas : fonctions anonymes
```cpp
int seuil = 4;
auto plus_grand = [seuil](int x) { return x > seuil; };    // [capture](paramètres) { corps }
plus_grand(7);                                              // true
```
| Capture | Sens |
|---|---|
| `[]` | rien |
| `[x]` | **copie** de `x` |
| `[&x]` | **référence** à `x` (attention à la durée de vie !) |
| `[=]` | copie de tout ce qui est utilisé (déconseillé si `this` impliqué) |
| `[&]` | références à tout ce qui est utilisé |
| `[x = std::move(y)]` | capture **initialisée** (C++14), utile pour déplacer |
| `[this]` | le pointeur `this` ; `[*this]` copie de l'objet (C++17) |

- Une lambda est un **objet** (de type anonyme) avec un `operator()`. Équivalent C++ du **callback + `void *contexte`** du chapitre 05, **sans** rien de manuel.
- **`mutable`** si la lambda doit modifier ses copies capturées.
- Lambda générique : `[](auto a, auto b) { return a + b; }` (C++14).
- **Piège** : capturer par référence une variable locale **puis** retourner la lambda → référence **pendante**.
- Pour stocker/passer une lambda quelconque : **`std::function<int(int)>`** (type-erasure ; léger coût) ou un **paramètre template** (`template <typename F> void f(F fn)`, plus rapide).

## 4. `std::unordered_map` et la fréquence de mots
```cpp
std::unordered_map<std::string, int> freq;
for (const char *m : {"a", "b", "a", "c", "a"}) ++freq[m];     // [] crée à 0 puis incrémente
std::cout << freq["a"];                                          // 3
```
(`freq["a"]` sur une clé **absente** la **crée** : pour tester sans modifier, `freq.contains("a")` ou `find`.)

Clé personnalisée : fournir `operator==` et une **fonction de hachage** (`std::hash<T>` spécialisé).

## 5. Texte : `std::string_view` (aperçu)
`std::string_view` = « **fenêtre** » (pointeur + longueur) **sans copie** sur des caractères que **quelqu'un d'autre** possède. Parfait en **paramètre** d'une fonction de lecture ; **dangereux** si la chaîne sous-jacente disparaît (chapitre 11).

## 6. Erreurs de template : comment les lire
Les messages d'erreur de templates sont **longs**. Méthode :
1. Lire **la première ligne `error:`** (pas la dernière).
2. Repérer **« required from here »** : l'endroit de **votre** code qui a déclenché l'instanciation.
3. `-fconcepts-diagnostics-depth=2` (GCC) affine les erreurs de concepts.
4. Isoler : recopier l'appel dans un petit fichier.
5. Dans le doute : `-std=c++20` + **concepts** pour des messages plus clairs.

## À retenir
- Un **template** = du code **générique** instancié à la compilation ; **tout le code d'un template va dans le `.hpp`**.
- **`vector` par défaut**, `unordered_map` pour les dictionnaires, `map` si l'**ordre** compte.
- **Itérateurs + algorithmes** (`sort`, `find_if`, `accumulate`, `erase-remove`) remplacent les boucles écrites à la main.
- **Lambda** = fonction anonyme + capture (`[x]` copie, `[&x]` référence) ; attention à la **durée de vie** des références.
- C++20 : **concepts** et **ranges** rendent le code générique **lisible**.

## Exercices
1. Écris un `template <typename T> T minimum(const std::vector<T> &v)` qui lève `std::invalid_argument` si `v` est vide. Teste avec `int`, `double`, `std::string`.
2. À partir d'une liste de mots, produis (avec `std::sort` et une lambda) la liste triée **par longueur puis alphabétiquement**.
3. Écris `Pile<T>` avec une opération `sommet()` (lecture) ; que faire si la pile est vide ? Compare avec `std::optional<T>` (chapitre 11).
4. Reprends l'exemple `cpp10_templates.cpp` avec `-O2 -g` puis `nm -C` : combien d'instanciations de `std::sort` apparaissent ?
