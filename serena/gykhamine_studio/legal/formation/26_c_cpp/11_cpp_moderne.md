# 11 — C++ moderne : pointeurs intelligents, déplacement, exceptions, types utilitaires

Exemple de référence : `exemples/cpp11_moderne.cpp` (compilé et exécuté).

## 1. Pointeurs intelligents (`<memory>`)
Un **pointeur intelligent** est un objet RAII qui **possède** un objet alloué et le **détruit** au bon moment. **On n'écrit plus `delete`.**

| Type | Propriété | Copie | Usage |
|---|---|---|---|
| **`std::unique_ptr<T>`** | **exclusive** | **interdite** (déplacement seulement) | **le choix par défaut** ; coût nul par rapport à un pointeur brut |
| **`std::shared_ptr<T>`** | **partagée** (compteur de références) | permise | propriété réellement partagée |
| `std::weak_ptr<T>` | **observe** sans posséder | permise | casser les **cycles**, caches |
| pointeur brut `T *`, référence `T &` | **aucune** | — | **emprunt** non possédant |

```cpp
auto u = std::make_unique<std::vector<int>>(3, 7);   // créer : make_unique, pas « new »
auto u2 = std::move(u);                              // transfert de propriété
// u == nullptr maintenant (vérifié) ; u2->size() == 3
```
Sortie vérifiée : `u est nul apres move : true, u2->size=3`.

- `std::make_unique<T>(args…)` / `std::make_shared<T>(args…)` : **toujours** les préférer à `new` (sûreté face aux exceptions, une seule allocation pour `shared_ptr`).
- `.get()` : le pointeur brut (**emprunt** : à ne pas stocker ni `delete`) ; `.reset()`, `.release()` (abandon de propriété) ; `if (p)` teste la nullité.
- Tableau : `std::unique_ptr<int[]>` ; mais **préférer `std::vector`**.
- **`unique_ptr` avec libération personnalisée** : très utile pour envelopper une ressource **C** :
```cpp
struct FermerFichier { void operator()(FILE *f) const { if (f) fclose(f); } };   // le « deleter »
std::unique_ptr<FILE, FermerFichier> f(fopen("x.txt", "r"));
if (!f) { /* échec d'ouverture */ }
fgets(buf, sizeof buf, f.get());                         // pas de fclose à écrire
```
(Vérifié. Écrire `decltype(&fclose)` à la place d'un foncteur fonctionne mais GCC 13 émet `-Wignored-attributes`, car `fclose` porte des attributs ignorés dans le type.)

### `shared_ptr`, `weak_ptr` et les cycles
```cpp
struct Noeud {
    int val;
    std::shared_ptr<Noeud> suivant;
    std::weak_ptr<Noeud> precedent;           // weak : ne compte pas → pas de cycle
    explicit Noeud(int v) : val(v) {}
    ~Noeud() { std::cout << "  ~Noeud(" << val << ")\n"; }
};
auto a = std::make_shared<Noeud>(1);
auto b = std::make_shared<Noeud>(2);
a->suivant = b;  b->precedent = a;
// use_count(a)=1  use_count(b)=2   (vérifié)
a.reset(); b.reset();                          // les deux sont détruits
```
Sortie vérifiée : `use_count(a)=1 use_count(b)=2`, puis `~Noeud(1)`, `~Noeud(2)`, `fin`. **Si `precedent` était un `shared_ptr`**, les deux nœuds se tiendraient mutuellement en vie : **fuite** (le compteur n'atteint jamais zéro). `weak_ptr::lock()` renvoie un `shared_ptr` (nul si l'objet n'existe plus).

Le comptage de références de `shared_ptr` est **atomique** (sûr entre threads pour le compteur, **pas** pour l'objet pointé) : coût mesurable.

## 2. Sémantique de déplacement
- **Valeur gauche (lvalue)** : a un nom et une adresse (`x`). **Valeur droite (rvalue)** : temporaire (`f()`, `x + y`).
- `T &&` : référence de valeur droite : se lie à un temporaire, permet de **voler** son contenu.
- **`std::move(x)`** : convertit `x` en `T &&` (autorise le déplacement ; **ne déplace rien lui-même**).
- Retourner un objet local par valeur : **`return v;`** (pas `return std::move(v);`) : élision garantie (**copy elision / RVO**) ou déplacement automatique.
- Après un déplacement, l'objet est **valide mais d'état non spécifié** : on peut le **détruire** ou lui **réaffecter**, on ne **relit** pas sa valeur.
- `std::vector<std::string>` : `push_back(std::move(s))` **ne copie pas** le texte.
- **`emplace_back(args…)`** construit l'élément **en place** (pas de temporaire) : `v.emplace_back("abc")`.

Règle pratique : **passer par valeur** ce qu'on va **stocker** puis le **déplacer** (`void set_nom(std::string n) { nom_ = std::move(n); }`) ; **`const T &`** ce qu'on se contente de **lire**.

## 3. Exceptions
```cpp
double diviser(double a, double b) {
    if (b == 0) throw std::invalid_argument("division par zero");
    return a / b;
}
try { diviser(1, 0); }
catch (const std::invalid_argument &e) { std::cout << "exception : " << e.what() << '\n'; }
```
Sortie vérifiée : `exception : division par zero`.

| Règle | Détail |
|---|---|
| **Lever** un objet de `<stdexcept>` | `invalid_argument`, `out_of_range`, `runtime_error`, `logic_error`… (toutes dérivent de `std::exception`) |
| **Attraper par référence `const`** | `catch (const std::exception &e)` : **jamais par valeur** (slicing) |
| **Du plus précis au plus général** | l'ordre des `catch` compte |
| **`catch (...)`** | attrape tout ; **obligatoire** à la frontière avec C (chapitre 12) |
| **Déroulement de pile** | à la levée, les destructeurs des objets locaux sont **appelés** (c'est ce qui rend RAII sûr) |
| **`noexcept`** | promet de ne **pas** lever ; si c'est violé : `std::terminate` |
| **Exception non attrapée** | `std::terminate` → `abort()` |
| **Coût** | quasi nul quand rien n'est levé ; **cher** quand c'est levé : pour des cas **exceptionnels**, pas du flux normal |

**Exceptions ou codes d'erreur ?** Exceptions pour les erreurs **rares et non locales**, codes/`optional`/`expected` pour les échecs **attendus** (« fichier absent », « analyse invalide »). Les **constructeurs** n'ont pas de valeur de retour : une exception est **le** moyen d'échouer.

`-fno-exceptions` existe (embarqué), mais interdit une grande partie de la bibliothèque standard.

## 4. `std::optional`, `std::variant`, `std::string_view`
### `optional<T>` : « une valeur, ou rien »
```cpp
std::optional<int> analyser(std::string_view s) {
    try {
        std::size_t pos = 0;
        int v = std::stoi(std::string(s), &pos);
        if (pos != s.size()) return std::nullopt;       // « 4x » : invalide
        return v;
    } catch (const std::exception &) { return std::nullopt; }
}
auto r = analyser("42");
if (r) std::cout << *r;  r.value_or(-1);  r.has_value();
```
Sorties vérifiées : `"42" -> 42`, `"4x" -> invalide`, `"" -> invalide`. Remplace les valeurs **magiques** (`-1`, `NULL`) et les paramètres de sortie.

### `variant<A, B, …>` : « un parmi plusieurs types »
```cpp
std::variant<int, std::string> v = std::string("texte");
std::visit([](const auto &x) { std::cout << x; }, v);       // visite générique
std::get<std::string>(v);   std::holds_alternative<int>(v);  v.index();
```
Type somme **sûr** : remplace `union` + étiquette (chapitre 05). `std::visit` **oblige** à traiter **tous** les cas.

### `string_view` : à manier avec soin
```cpp
std::string_view sv = "banane";                    // OK : littéral éternel
std::string_view mal = std::string("temp");        // ✗ le std::string temporaire meurt : sv PENDANTE
```
**Une `string_view` ne possède rien** : à utiliser comme **paramètre** (`void f(std::string_view s)`), **jamais** comme membre ou retour sans réfléchir à la durée de vie. Non terminée par `\0` : **ne pas** la passer telle quelle à une API C (`std::string(sv).c_str()`).

### Autres outils utiles
| Outil | Usage |
|---|---|
| `std::span<T>` (C++20) | **vue** sur un tableau contigu (`vector`, tableau C, pointeur+taille) |
| `std::array<T,N>` | tableau fixe avec interface de conteneur |
| `std::pair`, `std::tuple`, structured bindings | grouper des valeurs |
| `std::expected<T,E>` (C++23) | résultat **ou** erreur, sans exception (GCC 12+ : `-std=c++23`) |
| `std::filesystem` (C++17) | chemins, répertoires, tailles |
| `std::chrono` | durées et horloges (`steady_clock`) |
| `std::thread`, `std::mutex`, `std::atomic`, `std::jthread` | concurrence (**lier avec `-pthread`**) |
| `std::format` (C++20, GCC 13) | formatage typé |
| `std::source_location` | fichier/ligne pour les journaux |

`std::span` est le type idéal pour une fonction qui **lit** un tableau, qu'il vienne d'un `vector`, d'un tableau C, ou d'un `ctypes` Python : `void f(std::span<const double> d)`. Il fait le pont avec le style C `(const double *, size_t)`.

## 5. `const` correctness et `constexpr`
- **`const` partout où c'est possible** : variables, paramètres `const T &`, fonctions membres `const`.
- `constexpr` : évalué à la **compilation** si les arguments sont constants (`static_assert`, tailles de tableaux, tables précalculées). `consteval` (C++20) : **toujours** à la compilation. `constinit` : initialisation statique garantie.
- Les `if constexpr` (C++17) choisissent une branche **à la compilation** dans un template.

## 6. Un style C++ « moderne » en dix règles
1. **RAII** : toute ressource a un propriétaire objet.
2. **Pas de `new`/`delete`** nus : `make_unique`, conteneurs.
3. **Pas de `malloc`/`free`** en C++ (sauf frontière avec du code C).
4. **`vector` et `string`** plutôt que tableaux C et `char *`.
5. **`const T &`** pour lire, valeur + `std::move` pour stocker.
6. **`override`**, destructeur `virtual` dans les bases polymorphes.
7. **Algorithmes** de la STL plutôt que boucles manuelles quand c'est lisible.
8. **`auto`** quand le type est évident ou verbeux, **types explicites** quand ils documentent.
9. **`-Wall -Wextra -Wpedantic`** + **sanitizers** en développement.
10. Ne **pas** lever d'exception à travers une frontière **C** (chapitre 12).

## À retenir
- **`unique_ptr`** par défaut ; **`shared_ptr`** seulement pour une propriété partagée ; **`weak_ptr`** pour les cycles.
- **Déplacer** = transférer des ressources en O(1) ; **`std::move`** autorise, n'effectue pas ; l'objet déplacé reste utilisable mais **vide**.
- **Exceptions** : lever des `std::exception`, attraper par `const &`, le **déroulement** garantit le RAII.
- **`optional`**, **`variant`**, **`span`** remplacent valeurs magiques, `union` et couples `(pointeur, taille)`.
- **`string_view`** et **`span`** sont des **vues** : durée de vie du propriétaire à surveiller.

## Exercices
1. Écris une classe `Fichier` qui enveloppe `FILE *` avec un `unique_ptr` + deleter, avec une méthode `lire_ligne()` retournant `std::optional<std::string>`.
2. Crée un cycle de `shared_ptr` volontairement et compile avec `-fsanitize=address` : que signale **LeakSanitizer** ? Corrige-le avec `weak_ptr`.
3. Écris `std::variant<int, double, std::string>` et une fonction qui retourne sa description via `std::visit`.
4. Écris une fonction qui reçoit un `std::span<const int>` et appelle-la avec un `vector`, un tableau C `int t[5]`, et un `std::array<int,3>`.
