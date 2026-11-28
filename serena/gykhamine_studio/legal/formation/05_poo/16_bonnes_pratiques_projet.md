# 16 — Bonnes pratiques, erreurs fréquentes et projet final

## Bonnes pratiques
- **Noms** : classes en `CamelCase` (`CompteBancaire`), méthodes et attributs en `snake_case` (Python) ou `camelCase` (JS), constantes en `MAJUSCULES`.
- **Petites classes**, méthodes courtes, une responsabilité.
- Toujours définir `__repr__` ; ajouter `__eq__` + `__hash__` si l'identité par valeur a un sens.
- **Composition** avant héritage ; héritage seulement pour « est un ».
- Valider dans le constructeur et les setters ; garder les objets **cohérents**.
- Préférer l'**immutabilité** (`frozen=True`, `Object.freeze`, `const`) quand c'est possible.
- Documenter avec des docstrings ; typer avec des annotations.
- Tester les classes (`unittest`, `pytest`) : une méthode, un test.

## Erreurs fréquentes

| Erreur | Symptôme | Correction |
|---|---|---|
| Oublier `self` (Python) | `TypeError: takes 1 positional argument but 2 were given` | `def methode(self, ...)` |
| Oublier `super().__init__()` | attributs du parent manquants | appeler `super().__init__(...)` |
| Attribut de classe mutable | état partagé entre instances | créer dans `__init__` |
| Valeur par défaut mutable `def f(x=[])` | liste partagée entre appels | `x=None` puis créer |
| `__eq__` sans `__hash__` | objets non hashables | définir `__hash__` |
| `this` perdu (JS) | `undefined` | `bind` ou fonction fléchée |
| Oublier `new` (JS) | erreur de classe | `new Classe()` |
| Hériter pour réutiliser du code | hiérarchie bancale | composition |
| Hiérarchie profonde | code fragile | aplatir, composer |
| Fuite mémoire (C) | mémoire croissante | un `free` par `malloc`, outils `valgrind` |
| Comparer avec `is` au lieu de `==` | résultats surprenants | `is` seulement pour `None` |
| Modifier une liste en la parcourant | éléments sautés | parcourir une copie |

## Aide-mémoire Python

```python
class Nom(Parent):
    attribut_classe = 0
    def __init__(self, a): super().__init__(); self.a = a
    def __repr__(self): ...
    @property
    def x(self): ...
    @x.setter
    def x(self, v): ...
    @classmethod
    def depuis(cls, ...): ...
    @staticmethod
    def util(...): ...
```
Outils : `isinstance`, `issubclass`, `super`, `vars`, `dir`, `getattr`, `hasattr`, `type`, `id`, `copy`, `abc`, `dataclasses`, `enum`, `typing`, `functools`.

## Projet final : gestion d'une bibliothèque
Un exemple complet qui réunit encapsulation, héritage, polymorphisme, abstraction, composition, exceptions, dataclass, méthodes spéciales.

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from datetime import date, timedelta


class ErreurBibliotheque(Exception): ...
class LivreIndisponible(ErreurBibliotheque): ...
class LimiteAtteinte(ErreurBibliotheque): ...


class Etat(Enum):
    LIBRE = "libre"
    EMPRUNTE = "emprunté"


class Document(ABC):
    def __init__(self, titre: str, auteur: str):
        self.titre = titre
        self.auteur = auteur
        self._etat = Etat.LIBRE

    @property
    def etat(self): return self._etat

    @property
    @abstractmethod
    def duree_pret(self) -> int: ...                 # jours

    def sortir(self):
        if self._etat is Etat.EMPRUNTE:
            raise LivreIndisponible(self.titre)
        self._etat = Etat.EMPRUNTE

    def rentrer(self): self._etat = Etat.LIBRE

    def __repr__(self): return f"{type(self).__name__}({self.titre!r}, {self.auteur!r})"


class Livre(Document):
    duree_pret = 21

class Revue(Document):
    duree_pret = 7


@dataclass(frozen=True)
class Pret:
    document: Document
    echeance: date


class Membre:
    LIMITE = 3

    def __init__(self, nom: str):
        self.nom = nom
        self._prets: list[Pret] = []

    def emprunter(self, doc: Document):
        if len(self._prets) >= self.LIMITE:
            raise LimiteAtteinte(self.nom)
        doc.sortir()
        self._prets.append(Pret(doc, date.today() + timedelta(days=doc.duree_pret)))

    def rendre(self, doc: Document):
        self._prets = [p for p in self._prets if p.document is not doc]
        doc.rentrer()

    def __len__(self): return len(self._prets)
    def __iter__(self): return iter(self._prets)


class Bibliotheque:
    def __init__(self):
        self._catalogue: list[Document] = []
        self._membres: dict[str, Membre] = {}

    def ajouter(self, doc: Document): self._catalogue.append(doc)
    def inscrire(self, nom: str) -> Membre:
        return self._membres.setdefault(nom, Membre(nom))
    def rechercher(self, mot: str):
        return [d for d in self._catalogue if mot.lower() in d.titre.lower()]


# Utilisation
b = Bibliotheque()
b.ajouter(Livre("Les Misérables", "Hugo"))
b.ajouter(Revue("Science & Vie", "Collectif"))
awa = b.inscrire("Awa")
doc = b.rechercher("misérables")[0]
awa.emprunter(doc)
print(doc, doc.etat, len(awa))
try:
    b.inscrire("Moussa").emprunter(doc)
except LivreIndisponible as e:
    print("Indisponible :", e)
```

### Pistes d'extension (exercices)
1. Ajouter `DVD(Document)` avec une durée de prêt de 14 jours.
2. Calculer les retards et une amende avec une stratégie interchangeable (`Strategy`).
3. Notifier le membre par un `Observer` à l'approche de l'échéance.
4. Sauvegarder/charger en JSON (`asdict`, `__init_subclass__` pour le registre des types).
5. Réécrire le cœur (Livre, Membre, prêt) en **JavaScript** avec champs privés.
6. Réécrire un module minimal en **C** (structures + pointeurs de fonctions pour `duree_pret`).
7. Écrire des tests `pytest` pour les cas d'erreur.

## À retenir
La POO est un moyen de **structurer la complexité** : des objets petits, cohésifs, qui collaborent par des interfaces claires.
