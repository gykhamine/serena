# 01 — Classes et objets

## Définition
Une **classe** décrit un type d'objet : ses attributs et ses méthodes. Un **objet** est une **instance** de cette classe, avec ses propres valeurs.

## Python (principal)
```python
class Chien:
    espece = "Canis familiaris"          # attribut de classe (partagé)

    def __init__(self, nom, age):        # initialiseur (« constructeur »)
        self.nom = nom                   # attributs d'instance
        self.age = age

    def aboyer(self):                    # méthode : 1er paramètre = self
        return f"{self.nom} aboie"

    def __repr__(self):                  # représentation pour le développeur
        return f"Chien({self.nom!r}, {self.age})"

rex = Chien("Rex", 3)                    # création d'une instance
mina = Chien("Mina", 5)
print(rex.aboyer(), rex, mina.age)
print(type(rex), isinstance(rex, Chien), rex.__class__.__name__)
```
Points essentiels :
- `self` désigne l'objet courant ; Python le passe automatiquement (`rex.aboyer()` ≡ `Chien.aboyer(rex)`).
- Deux étapes à la création : `__new__` **crée** l'objet, `__init__` l'**initialise** (on redéfinit presque toujours seulement `__init__`).
- **Tout est objet** en Python : entiers, fonctions, et même les classes (`type(Chien)` est `type`).
- `__init__` ne retourne rien (`None`).
```python
print(vars(rex))          # {'nom': 'Rex', 'age': 3} : dictionnaire des attributs
class Vide: pass          # classe minimale
o = Vide(); o.x = 1       # on peut ajouter des attributs à la volée
```

## JavaScript
```js
class Chien {
  static espece = "Canis familiaris";      // attribut statique (de classe)
  constructor(nom, age) {
    this.nom = nom;
    this.age = age;
  }
  aboyer() { return `${this.nom} aboie`; }
  toString() { return `Chien(${this.nom}, ${this.age})`; }
}
const rex = new Chien("Rex", 3);           // new est obligatoire
console.log(rex.aboyer(), `${rex}`);
console.log(rex instanceof Chien, typeof Chien);   // true "function"
```
`class` est du **sucre syntaxique** sur les prototypes : les méthodes vivent sur `Chien.prototype`, partagées par toutes les instances.

## C (simulation)
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    char nom[32];
    int age;
} Chien;

Chien *chien_creer(const char *nom, int age) {     // « constructeur »
    Chien *c = malloc(sizeof(Chien));
    if (c == NULL) return NULL;
    strncpy(c->nom, nom, sizeof(c->nom) - 1);
    c->nom[sizeof(c->nom) - 1] = '\0';
    c->age = age;
    return c;
}
void chien_aboyer(const Chien *self) { printf("%s aboie\n", self->nom); }
void chien_detruire(Chien *c) { free(c); }          // « destructeur »

int main(void) {
    Chien *rex = chien_creer("Rex", 3);
    if (rex) { chien_aboyer(rex); chien_detruire(rex); }
    return 0;
}
```
Convention : `self` est passé **explicitement** ; il faut libérer soi-même la mémoire.

## À retenir
Classe = plan, instance = exemplaire. Python : `__init__` + `self`. JS : `constructor` + `this` + `new`. C : `struct` + fonctions.

## Exercices
1. Crée une classe `Rectangle(largeur, hauteur)` avec `aire()` et `perimetre()`.
2. Crée trois instances et affiche-les avec `__repr__`.
3. Écris l'équivalent en JS puis en C.
