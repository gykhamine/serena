# 05 — L'héritage simple

## Définition
Une **classe fille** (sous-classe) reprend les attributs et méthodes d'une **classe mère** (super-classe), puis les complète ou les remplace. Relation **« est un »** : un `Chien` *est un* `Animal`.

## Python (principal)
```python
class Animal:
    def __init__(self, nom):
        self.nom = nom
    def parler(self):
        return "..."
    def presenter(self):
        return f"{self.nom} dit {self.parler()}"

class Chien(Animal):                      # hérite de Animal
    def __init__(self, nom, race):
        super().__init__(nom)             # appelle le constructeur du parent
        self.race = race
    def parler(self):                     # redéfinition (override)
        return "Wouf"

class Chat(Animal):
    def parler(self):
        return "Miaou"

for a in (Chien("Rex", "Berger"), Chat("Mina"), Animal("X")):
    print(a.presenter())                  # Rex dit Wouf / Mina dit Miaou / X dit ...
```
Points essentiels :
- `super()` donne accès à la classe parente (appel du parent dans `__init__` **ou** dans toute méthode redéfinie).
- Si la fille ne définit pas `__init__`, celui du parent est utilisé.
- Une méthode redéfinie peut **étendre** le comportement du parent :
```python
class ChienGuide(Chien):
    def parler(self):
        return super().parler() + " (calme)"
```

### Vérifier les relations
```python
rex = Chien("Rex", "Berger")
print(isinstance(rex, Chien), isinstance(rex, Animal))    # True True
print(issubclass(Chien, Animal), type(rex) is Animal)      # True False
print(Chien.__bases__, Chien.__mro__)
print(rex.__class__.__name__)
```
Préférer `isinstance` à la comparaison `type(x) == ...` (qui ignore l'héritage).

### Ce qui est hérité
Attributs de classe, méthodes (instance, classe, statiques), propriétés. Les attributs d'**instance** n'existent que si le parent a exécuté son `__init__` : d'où l'appel à `super().__init__`.

### Tout hérite de `object`
```python
class A: pass            # équivaut à class A(object)
print(A.__mro__)         # (<class 'A'>, <class 'object'>)
```

## JavaScript
```js
class Animal {
  constructor(nom) { this.nom = nom; }
  parler() { return "..."; }
  presenter() { return `${this.nom} dit ${this.parler()}`; }
}
class Chien extends Animal {
  constructor(nom, race) {
    super(nom);                 // OBLIGATOIRE avant d'utiliser this
    this.race = race;
  }
  parler() { return super.parler() + " Wouf"; }
}
console.log(new Chien("Rex", "Berger").presenter());
console.log(Object.getPrototypeOf(Chien) === Animal);   // true : chaîne de prototypes
```
JS : **héritage simple** uniquement ; l'héritage se fait par la chaîne de **prototypes** (`rex → Chien.prototype → Animal.prototype → Object.prototype`).

## C (simulation)
On place la structure « mère » en **premier champ** de la fille :
```c
typedef struct { char nom[32]; } Animal;
typedef struct { Animal base; char race[32]; } Chien;

Chien rex = { .base = { "Rex" }, .race = "Berger" };
Animal *a = (Animal *)&rex;      // valide : base est le premier membre
printf("%s\n", a->nom);
```
Le pointeur vers `Chien` peut être utilisé comme pointeur vers `Animal` (« upcast »).

## Bonnes pratiques
- N'hériter que si la relation « est un » est vraie (sinon : composition, README 09).
- Éviter les hiérarchies profondes (plus de 3 niveaux).
- Respecter le **principe de substitution de Liskov** (README 15) : une fille doit pouvoir remplacer sa mère sans casser le programme.

## Exercices
1. `Vehicule` → `Voiture` et `Moto`, chacune avec sa méthode `description()`.
2. Étends une méthode du parent avec `super()`.
3. Teste `isinstance` et `issubclass` sur ta hiérarchie.
