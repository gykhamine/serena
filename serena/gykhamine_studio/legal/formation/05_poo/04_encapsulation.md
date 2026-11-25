# 04 — L'encapsulation

## Définition
Protéger l'état interne d'un objet : on expose une **interface publique** et on cache le reste, pour garantir la cohérence des données (un solde ne doit pas devenir négatif par accident).

## Python (principal) : la convention plutôt que l'interdiction
| Écriture | Signification |
|---|---|
| `nom` | public |
| `_nom` | « protégé » : usage interne, par convention |
| `__nom` | « privé » : le nom est transformé (*name mangling*) en `_Classe__nom` |

```python
class Compte:
    def __init__(self, titulaire, solde=0):
        self.titulaire = titulaire
        self._solde = solde          # interne
        self.__code = 1234           # fortement masqué

c = Compte("Awa")
print(c._solde)                      # possible, mais déconseillé
# print(c.__code)                    # AttributeError
print(c._Compte__code)               # 1234 : Python ne cache pas vraiment
```
Philosophie Python : « nous sommes tous des adultes consentants ».

### `@property` : contrôler l'accès
```python
class Compte:
    def __init__(self, titulaire, solde=0):
        self.titulaire = titulaire
        self._solde = 0
        self.solde = solde           # passe par le setter (validation)

    @property
    def solde(self):                 # lecture
        return self._solde

    @solde.setter
    def solde(self, valeur):         # écriture contrôlée
        if valeur < 0:
            raise ValueError("Le solde ne peut pas être négatif")
        self._solde = valeur

    @solde.deleter
    def solde(self):
        raise AttributeError("Suppression interdite")

    def deposer(self, montant):
        if montant <= 0:
            raise ValueError("Montant invalide")
        self._solde += montant

c = Compte("Awa", 50)
c.deposer(25)
print(c.solde)                       # 75
# c.solde = -5                       # ValueError
```
Propriété **en lecture seule** : définir `@property` sans setter.
**Intérêt** : on démarre avec un simple attribut `solde`, et on ajoute la validation plus tard **sans changer** le code appelant.

## JavaScript
```js
class Compte {
  #solde = 0;                        // champ réellement privé (syntaxe #)
  #valider(m) { if (m <= 0) throw new Error("Montant invalide"); }   // méthode privée
  constructor(titulaire, solde = 0) { this.titulaire = titulaire; this.solde = solde; }
  get solde() { return this.#solde; }
  set solde(v) {
    if (v < 0) throw new Error("Solde négatif interdit");
    this.#solde = v;
  }
  deposer(m) { this.#valider(m); this.#solde += m; }
}
const c = new Compte("Awa", 50);
c.deposer(25);
console.log(c.solde);
// c.#solde;                         // SyntaxError : inaccessible hors de la classe
```
Avant `#`, on utilisait la convention `_nom` ou des **fermetures** (closures).

## C : type opaque
Fichier `compte.h` (interface publique) :
```c
typedef struct Compte Compte;                 // type incomplet : le contenu est caché
Compte *compte_creer(const char *titulaire);
int compte_deposer(Compte *c, double montant);
double compte_solde(const Compte *c);
void compte_detruire(Compte *c);
```
Fichier `compte.c` (implémentation privée) :
```c
#include "compte.h"
#include <stdlib.h>
#include <string.h>
struct Compte { char titulaire[32]; double solde; };   // invisible pour l'appelant
static int montant_valide(double m) { return m > 0; }  // fonction privée (static)

Compte *compte_creer(const char *t) {
    Compte *c = calloc(1, sizeof *c);
    if (c) strncpy(c->titulaire, t, sizeof c->titulaire - 1);
    return c;
}
int compte_deposer(Compte *c, double m) {
    if (!montant_valide(m)) return -1;
    c->solde += m; return 0;
}
double compte_solde(const Compte *c) { return c->solde; }
void compte_detruire(Compte *c) { free(c); }
```
L'appelant ne peut pas écrire `c->solde` : le compilateur ne connaît pas la structure. C'est la vraie encapsulation du C.

## À retenir
Python : convention + `property`. JS : `#privé`. C : type opaque + `static`. Valider dans les setters et méthodes, pas dans le code appelant.

## Exercices
1. Crée une classe `Personne` dont l'âge est validé (0 à 150) par un setter.
2. Ajoute une propriété en lecture seule `majeur`.
3. Tente d'accéder à un champ privé JS et observe l'erreur.
