# 08 — L'abstraction : classes abstraites et interfaces

## Définition
Une classe **abstraite** définit un contrat (méthodes à fournir) sans l'implémenter entièrement ; elle ne peut pas être instanciée. Une **interface** est un contrat pur.

## Python (principal)
### Classes abstraites avec `abc`
```python
from abc import ABC, abstractmethod

class Paiement(ABC):
    @abstractmethod
    def payer(self, montant): ...

    @property
    @abstractmethod
    def nom(self): ...

    def recu(self, montant):                  # méthode concrète partagée
        return f"Reçu {self.nom} : {montant}"

class Carte(Paiement):
    nom = "carte"
    def payer(self, montant): return f"{montant} payés par carte"

# Paiement()               # TypeError : classe abstraite
c = Carte()
print(c.payer(10), c.recu(10))
class Incomplet(Paiement): pass
# Incomplet()              # TypeError : méthodes abstraites non implémentées
```
Les sous-classes **doivent** implémenter toutes les méthodes abstraites pour être instanciables.

### Hiérarchie ouverte : `register`
```python
Paiement.register(dict)        # « virtuelle » : isinstance({}, Paiement) → True
```

### Interfaces structurelles : `typing.Protocol`
Pas besoin d'hériter : il suffit d'avoir les bonnes méthodes (duck typing vérifiable par un outil comme mypy).
```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class Ferme(Protocol):
    def close(self) -> None: ...

class Fichier:
    def close(self) -> None: print("fermé")

def terminer(x: Ferme) -> None:
    x.close()
terminer(Fichier())
print(isinstance(Fichier(), Ferme))     # True
```

### Méthode de gabarit (*Template Method*)
```python
class Rapport(ABC):
    def produire(self):                  # squelette fixe
        return f"{self.entete()}\n{self.corps()}\n{self.pied()}"
    @abstractmethod
    def corps(self): ...
    def entete(self): return "== Rapport =="
    def pied(self): return "== Fin =="
```

## JavaScript
Pas de mot-clé `abstract` : on lève une erreur.
```js
class Paiement {
  constructor() {
    if (new.target === Paiement) throw new Error("Classe abstraite");
  }
  payer(montant) { throw new Error("payer() à implémenter"); }
}
class Carte extends Paiement {
  payer(m) { return `${m} payés par carte`; }
}
// new Paiement();      // Error
console.log(new Carte().payer(10));
```
TypeScript ajoute `abstract` et `interface`.

## C : table de fonctions (interface)
```c
typedef struct {
    int  (*ouvrir)(void *self);
    void (*fermer)(void *self);
} FluxInterface;

typedef struct { FluxInterface *vt; int fd; } Fichier;
static int  f_ouvrir(void *s) { /* ... */ return 0; }
static void f_fermer(void *s) { /* ... */ }
static FluxInterface fichier_vt = { f_ouvrir, f_fermer };

Fichier f = { &fichier_vt, 3 };
f.vt->ouvrir(&f);              // appel via l'interface
```
Plusieurs implémentations partagent la même `FluxInterface`.

## À retenir
Abstraire = définir le contrat. Python : `ABC` + `@abstractmethod`, ou `Protocol`. JS : convention. C : table de fonctions.

## Exercices
1. Crée `Stockage(ABC)` avec `lire()` et `ecrire()`, puis `StockageFichier` et `StockageMemoire`.
2. Écris une méthode de gabarit `Traitement.executer()`.
3. Définis un `Protocol` `Imprimable` et une fonction qui l'accepte.
