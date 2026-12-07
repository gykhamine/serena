# 06 — Héritage multiple, MRO et mixins

## Héritage multiple (Python)
Une classe peut avoir **plusieurs** parents :
```python
class Volant:
    def voler(self): return "vole"
class Nageur:
    def nager(self): return "nage"
class Canard(Volant, Nageur):
    pass
c = Canard()
print(c.voler(), c.nager())
```

## Le problème du « diamant »
```python
class A:
    def salut(self): print("A")
class B(A):
    def salut(self): print("B"); super().salut()
class C(A):
    def salut(self): print("C"); super().salut()
class D(B, C):
    def salut(self): print("D"); super().salut()

D().salut()          # D, B, C, A  (A n'est appelé qu'UNE fois)
print(D.__mro__)     # (D, B, C, A, object)
```
**MRO** (*Method Resolution Order*) : ordre dans lequel Python cherche une méthode. Il est calculé par l'algorithme **C3** : les enfants avant les parents, et l'ordre de déclaration des parents est respecté.

`super()` ne veut pas dire « le parent » mais « **le suivant dans le MRO** ». C'est ce qui rend l'héritage multiple coopératif.

Un MRO impossible provoque `TypeError: Cannot create a consistent method resolution order`.

### Initialisation coopérative
```python
class Base:
    def __init__(self, **kw):
        super().__init__(**kw)          # termine la chaîne vers object
class AvecNom(Base):
    def __init__(self, nom, **kw):
        super().__init__(**kw)
        self.nom = nom
class AvecAge(Base):
    def __init__(self, age, **kw):
        super().__init__(**kw)
        self.age = age
class Personne(AvecNom, AvecAge): pass
p = Personne(nom="Awa", age=30)
```
Règle : tout le monde utilise `super()` et passe `**kw`.

## Les mixins : l'usage sain de l'héritage multiple
Un **mixin** est une petite classe qui apporte **une capacité** précise et n'est pas faite pour être instanciée seule.
```python
import json
class JsonMixin:
    def to_json(self):
        return json.dumps(self.__dict__)
class ReprMixin:
    def __repr__(self):
        attrs = ", ".join(f"{k}={v!r}" for k, v in self.__dict__.items())
        return f"{type(self).__name__}({attrs})"
class Utilisateur(JsonMixin, ReprMixin):
    def __init__(self, nom): self.nom = nom
u = Utilisateur("Awa")
print(u, u.to_json())
```
Convention : les mixins se placent **avant** la classe de base dans la liste des parents.

## JavaScript : pas d'héritage multiple
On compose avec des **mixins fonctionnels** :
```js
const JsonMixin = (Base) => class extends Base {
  toJSONString() { return JSON.stringify(this); }
};
const LogMixin = (Base) => class extends Base {
  log() { console.log(`[${this.constructor.name}]`, this); }
};
class Utilisateur { constructor(nom) { this.nom = nom; } }
class UtilisateurComplet extends JsonMixin(LogMixin(Utilisateur)) {}
const u = new UtilisateurComplet("Awa");
u.log(); console.log(u.toJSONString());
```
Autre option : `Object.assign(Classe.prototype, mixinObjet)` (copie des méthodes).

## C
Pas d'héritage : on **compose** plusieurs structures. Pour « être » deux choses, on inclut deux membres et on fournit des fonctions de conversion :
```c
typedef struct { void (*voler)(void *); } Volant;
typedef struct { void (*nager)(void *); } Nageur;
typedef struct { Volant v; Nageur n; char nom[32]; } Canard;
// Récupérer l'objet entier depuis un Nageur* : arithmétique de pointeurs (offsetof)
```

## À retenir
Héritage multiple = puissant mais délicat. Utiliser le MRO pour comprendre ; préférer les **mixins** étroits et la **composition** pour le reste.

## Exercices
1. Affiche le MRO d'une hiérarchie en diamant et explique-le.
2. Écris un `HorodatageMixin` qui ajoute `cree_le`.
3. Reproduis le mixin JSON en JS.
