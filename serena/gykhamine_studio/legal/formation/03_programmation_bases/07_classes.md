# 07 — Les classes et les objets

## L'idée
Une **classe** est un plan de construction : elle regroupe des **données** (attributs) et des **actions** (méthodes). Un **objet** (ou instance) est un exemplaire créé à partir de la classe. C'est la base de la **programmation orientée objet (POO)**.

## Vocabulaire
- **Attribut** : variable propre à l'objet (`nom`, `solde`).
- **Méthode** : fonction propre à l'objet (`deposer()`).
- **Constructeur** : méthode appelée à la création de l'objet.
- **Encapsulation** : cacher les détails internes (privé / public).
- **Héritage** : une classe fille reprend et étend une classe mère.

## JavaScript
```js
class Compte {
  #solde = 0;                       // attribut privé
  constructor(titulaire) { this.titulaire = titulaire; }
  deposer(montant) { this.#solde += montant; }
  get solde() { return this.#solde; }
}
class Epargne extends Compte {      // héritage
  ajouterInterets() { this.deposer(this.solde * 0.02); }
}
const c = new Compte("Awa");
c.deposer(100);
console.log(c.titulaire, c.solde);
```

## Python
```python
class Compte:
    def __init__(self, titulaire):       # constructeur
        self.titulaire = titulaire
        self._solde = 0                  # _ = convention « privé »

    def deposer(self, montant):
        self._solde += montant

    def __str__(self):
        return f"{self.titulaire} : {self._solde}"

class Epargne(Compte):                   # héritage
    def ajouter_interets(self):
        self.deposer(self._solde * 0.02)

c = Compte("Awa")
c.deposer(100)
print(c)
```
`self` désigne l'objet courant (premier paramètre de chaque méthode).

## C
Le C n'a pas de classes. On simule avec une **structure** et des fonctions :
```c
#include <stdio.h>
typedef struct {
    char titulaire[50];
    double solde;
} Compte;

void deposer(Compte *c, double montant) { c->solde += montant; }

int main(void) {
    Compte c = {"Awa", 0};
    deposer(&c, 100);
    printf("%s : %.2f\n", c.titulaire, c.solde);
    return 0;
}
```

## C++
```cpp
#include <iostream>
#include <string>
using namespace std;

class Compte {
private:
    double solde = 0;
protected:
    string titulaire;
public:
    Compte(string t) : titulaire(t) {}            // constructeur
    void deposer(double m) { solde += m; }
    double getSolde() const { return solde; }
    virtual ~Compte() = default;
};
class Epargne : public Compte {                   // héritage
public:
    using Compte::Compte;
    void ajouterInterets() { deposer(getSolde() * 0.02); }
};
int main() {
    Compte c("Awa");
    c.deposer(100);
    cout << c.getSolde() << endl;
}
```
Trois niveaux d'accès : `private`, `protected`, `public`.

## HTML
Pas de classes au sens POO. L'attribut `class` sert à **étiqueter** des éléments pour le CSS ou JavaScript :
```html
<p class="alerte important">Attention</p>
```

## CSS
Une **classe CSS** (`.nom`) est un style réutilisable appliqué à tous les éléments qui la portent :
```css
.alerte { color: red; }
.important { font-weight: bold; }
```
Un élément peut avoir plusieurs classes (comme un objet combine plusieurs rôles).

## Bash (optionnel)
Pas de classes. On regroupe des fonctions et on utilise des tableaux associatifs pour simuler un objet simple.

## À retenir
Classe = plan, objet = exemplaire. Attributs + méthodes + constructeur. L'héritage évite de réécrire du code.

## Exercices
1. Crée une classe `Rectangle` avec une méthode `aire()`.
2. Crée `Carre` qui hérite de `Rectangle`.
3. Crée trois objets et affiche leur aire.
