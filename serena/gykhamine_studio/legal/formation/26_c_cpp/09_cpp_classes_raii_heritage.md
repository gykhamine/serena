# 09 — C++ : classes, RAII, héritage

Exemple de référence : `exemples/cpp09_classes.cpp` (compilé et exécuté).

## 1. Une classe : données + opérations
```cpp
class Compteur {
    int n_ = 0;                      // PRIVÉ par défaut dans « class » ; initialisé ici
public:
    void incrementer() { ++n_; }
    int  valeur() const { return n_; }     // const : « ne modifie pas l'objet »
};
Compteur c;  c.incrementer();  c.valeur();
```
| Élément | Rôle |
|---|---|
| `class` / `struct` | identiques, sauf accès **par défaut** : `class` = privé, `struct` = public |
| `public` / `protected` / `private` | qui peut accéder au membre |
| **fonction membre `const`** | ne peut pas modifier l'objet ; appelable sur un objet `const` |
| `this` | pointeur vers l'objet courant (implicite) |
| convention | suffixe `_` (ou préfixe `m_`) pour les membres de données |
| `static` (membre) | partagé par **toute** la classe, sans objet |

**`.hpp` / `.cpp`** : déclaration de la classe dans le `.hpp`, définitions longues dans le `.cpp` (`void Compteur::incrementer() { … }`) ; courtes en ligne dans le `.hpp`.

## 2. Constructeurs, destructeur
```cpp
class Point {
    double x_, y_;
public:
    Point() : x_(0), y_(0) {}                         // par défaut
    Point(double x, double y) : x_(x), y_(y) {}       // liste d'initialisation
    explicit Point(double v) : x_(v), y_(v) {}        // explicit : pas de conversion implicite
};
Point a;  Point b(1, 2);  Point c{3, 4};  Point d = Point{5, 6};
```
- **Liste d'initialisation** (`: x_(x)`) : construit directement les membres. **L'ordre réel** est celui de la **déclaration** dans la classe, pas celui de la liste (`-Wreorder`).
- **`explicit`** sur les constructeurs à un argument : évite des conversions implicites surprenantes.
- **`= default`** / **`= delete`** : demander / interdire une fonction générée.
- **Destructeur** `~Classe()` : exécuté **automatiquement** à la fin de vie de l'objet (sortie de portée, `delete`, destruction du conteneur) — dans l'**ordre inverse** de la construction.

## 3. **RAII** : l'idée la plus importante du C++
> **Resource Acquisition Is Initialization** : une ressource (mémoire, fichier, verrou, socket) est **acquise par un constructeur** et **libérée par le destructeur**.

Conséquence : **aucun `free`/`fclose`/`unlock` à écrire**, et la libération a lieu **même en cas d'exception ou de `return` anticipé**.
```cpp
{
    std::ifstream f("x.txt");          // ouvre
    std::lock_guard<std::mutex> g(m);  // verrouille
    std::vector<int> v(1000);          // alloue
    // … même si une exception est levée ici …
}                                      // tout est fermé, déverrouillé, libéré, dans l'ordre inverse
```
C'est la réponse C++ au motif `goto sortie` du chapitre 04.

### Exemple vérifié : une classe qui possède un tampon
```cpp
class Tampon {
    int *d_; size_t n_;
public:
    explicit Tampon(size_t n) : d_(new int[n]()), n_(n) {}
    ~Tampon() { delete[] d_; }
    // … copie et déplacement : section suivante …
};
```
Trace d'exécution (vérifiée) du `main` de l'exemple :
```text
  [ctor 4]          ← Tampon a(4)
  [copie 4]         ← Tampon b = a
  [deplacement]     ← Tampon c = std::move(a)
  c[0]=7 a.taille=0
  [dtor 4]          ← c détruit en premier (ordre inverse)
  [dtor 4]          ← puis b
  [dtor 0]          ← puis a (vidé par le déplacement)
```

## 4. Les fonctions spéciales : règle de 0, de 3, de 5
Le compilateur peut générer : constructeur par défaut, **destructeur**, **constructeur de copie**, **affectation par copie**, **constructeur de déplacement**, **affectation par déplacement**.

| Règle | Énoncé |
|---|---|
| **Règle de 0** (idéal) | la classe **ne gère aucune ressource à la main** (elle n'utilise que `vector`, `string`, `unique_ptr`…) → n'écris **aucune** de ces fonctions ; les versions générées sont correctes |
| **Règle de 3** (C++98) | si tu écris un destructeur **ou** une copie, écris **les trois** : destructeur, constructeur de copie, affectation par copie |
| **Règle de 5** (C++11) | idem **+ déplacement** (constructeur et affectation) |

Une classe qui possède un pointeur brut **sans** ces fonctions est **buguée** : la copie par défaut recopie le pointeur, puis **les deux** objets font `delete[]` sur le même bloc (**double libération**). L'exemple implémente la règle de 5 :
```cpp
Tampon(const Tampon &o) : d_(new int[o.n_]), n_(o.n_) { /* copie profonde */ }
Tampon(Tampon &&o) noexcept : d_(std::exchange(o.d_, nullptr)), n_(std::exchange(o.n_, 0)) {}
Tampon &operator=(Tampon o) noexcept { std::swap(d_, o.d_); std::swap(n_, o.n_); return *this; }   // copy-and-swap
```
- Le **déplacement** (`&&`) **vole** les ressources de l'objet source au lieu de les copier (O(1)) et le laisse **valide mais vide**.
- **`noexcept`** sur le déplacement : `std::vector` ne **déplace** ses éléments à l'agrandissement **que** si le déplacement ne peut pas lever d'exception.
- **`std::move(x)`** ne déplace rien : c'est un **cast** vers une référence de valeur droite qui **autorise** le déplacement.
- **Règle pratique : viser la règle de 0.** Utiliser `std::vector<int>` au lieu de `int*` rend tout le bloc ci-dessus inutile.

## 5. Surcharge d'opérateurs
```cpp
#include <compare>                                         // pour <=> (C++20)
struct Vec2 {
    double x, y;
    bool operator==(const Vec2 &) const = default;         // == généré, champ par champ
    auto operator<=>(const Vec2 &) const = default;        // <, <=, >, >= générés
};
Vec2 operator+(Vec2 a, Vec2 b) { return {a.x + b.x, a.y + b.y}; }
std::ostream &operator<<(std::ostream &os, Vec2 v) { return os << '(' << v.x << ", " << v.y << ')'; }
```
Les opérateurs `==` et `<=>` par défaut doivent être des **membres** (ou des `friend`) ; oublier `#include <compare>` donne l'erreur `'strong_ordering' is not a member of 'std'` (vérifié).

Surcharger quand le sens est **évident** (`+` pour un vecteur, `<<` pour afficher) ; jamais pour de l'astuce (`+` qui fait un envoi réseau).

## 6. Héritage et polymorphisme
```cpp
class Forme {
public:
    virtual ~Forme() = default;                 // OBLIGATOIRE dans une base polymorphe
    virtual double aire() const = 0;            // virtuelle PURE : classe abstraite
    virtual std::string nom() const { return "forme"; }
};
class Rect : public Forme {
    double l_, h_;
public:
    Rect(double l, double h) : l_(l), h_(h) {}
    double aire() const override { return l_ * h_; }       // override : le compilateur vérifie
    std::string nom() const override { return "rectangle"; }
};
```
```cpp
std::vector<std::unique_ptr<Forme>> formes;
formes.push_back(std::make_unique<Rect>(2, 3));
formes.push_back(std::make_unique<Cercle>(1));
for (const auto &f : formes) std::cout << f->nom() << " aire=" << f->aire() << '\n';
```
Sortie vérifiée : `rectangle aire=6` puis `cercle aire=3.14159`.

| Notion | Détail |
|---|---|
| **`virtual`** | l'appel est résolu **à l'exécution** selon le type **réel** (via la **vtable**, un pointeur caché dans l'objet) |
| **`override`** | **toujours** l'écrire : erreur de compilation si la signature ne correspond à rien |
| **`final`** | interdit de redéfinir ou d'hériter |
| **`= 0`** | fonction virtuelle pure → classe **abstraite**, non instanciable |
| **destructeur virtuel** | sans lui, `delete` via un `Forme *` **ne détruit pas** la partie dérivée (**UB**) |
| **slicing** | copier un `Rect` dans une variable `Forme` **tronque** la partie dérivée ; on passe/stocke des **pointeurs ou références** |
| héritage multiple | permis ; surtout pour des **interfaces** (classes purement abstraites) |
| `public` / `protected` / `private` (héritage) | `public` = « est un » ; les autres = « implémenté avec » |

Avertissement : l'héritage est **un** outil. **Composition** (un membre) est souvent préférable à l'héritage (« a un » plutôt que « est un »). Les **templates** (chapitre 10) offrent un polymorphisme **à la compilation**, sans vtable.

## 7. Membres statiques, amis, classes imbriquées
```cpp
class Id {
    static inline int prochain_ = 1;      // C++17 : définition à l'intérieur
public:
    static int nouveau() { return prochain_++; }
};
Id::nouveau();
```
`friend` donne l'accès au privé à une fonction/classe précise (à utiliser avec parcimonie, p. ex. pour `operator<<`).

## 8. Ce que contient un objet (idée du coût)
Un objet = ses **membres de données**, plus un **pointeur de vtable** s'il a au moins une fonction `virtual`. Pas de surcoût autrement : une classe sans virtuel a **la même disposition** qu'une `struct` C équivalente. C'est pourquoi **une classe C++ simple peut être interprétée comme une `struct` C** (utile pour l'interopérabilité, chapitre 12).

## À retenir
- **RAII** : le **constructeur acquiert**, le **destructeur libère**, automatiquement, dans l'ordre inverse.
- **Règle de 0** si possible ; sinon **règle de 5**. Pointeur brut possédé = destructeur + copie + déplacement à écrire.
- Base polymorphe : **destructeur `virtual`**, `override` partout, objets manipulés par **pointeur/référence** (jamais par valeur).
- `std::move` autorise le déplacement ; l'objet source est ensuite **valide mais vide**.
- Préférer la **composition** à l'héritage quand on hésite.

## Exercices
1. Supprime le constructeur de copie de `Tampon` dans l'exemple et compile avec `-fsanitize=address` : que rapporte ASan à la destruction ? (double libération.)
2. Écris une classe `Fichier` RAII autour de `FILE *` (ouvre dans le constructeur, ferme dans le destructeur, **copie interdite** avec `= delete`, déplacement permis).
3. Ajoute `Triangle` à la hiérarchie de formes sans modifier `main`'s boucle. Pourquoi cela marche-t-il ?
4. Retire `virtual` du destructeur de `Forme` et détruis un `Rect` via un `Forme *`. Que dit `-Wall` ? (`-Wdelete-non-virtual-dtor`).
