# 03 — Les méthodes

## Les trois sortes de méthodes (Python)
| Type | Décorateur | 1er paramètre | Accès |
|---|---|---|---|
| Instance | (aucun) | `self` | instance + classe |
| Classe | `@classmethod` | `cls` | classe seulement |
| Statique | `@staticmethod` | aucun | rien d'implicite |

## Python (principal)
```python
class Temperature:
    FACTEUR = 9 / 5

    def __init__(self, celsius):
        self.celsius = celsius

    def en_fahrenheit(self):                   # méthode d'instance
        return self.celsius * self.FACTEUR + 32

    @classmethod
    def depuis_fahrenheit(cls, f):             # constructeur alternatif
        return cls((f - 32) / cls.FACTEUR)

    @staticmethod
    def est_valide(c):                         # utilitaire sans état
        return c >= -273.15

t = Temperature(100)
print(t.en_fahrenheit())                       # 212.0
t2 = Temperature.depuis_fahrenheit(212)
print(Temperature.est_valide(-300))            # False
```
`cls` permet à un constructeur alternatif de fonctionner aussi dans les **sous-classes**.

### Méthodes liées
```python
f = t.en_fahrenheit          # méthode « liée » : t est mémorisé
print(f())
g = Temperature.en_fahrenheit
print(g(t))                  # méthode non liée : on passe self à la main
```

### Propriétés (`@property`)
```python
class Cercle:
    def __init__(self, r): self.r = r
    @property
    def aire(self):                  # s'utilise comme un attribut : c.aire
        return 3.14159 * self.r ** 2
```
Voir README 04 pour les setters.

### Chaînage de méthodes (interface fluide)
```python
class Texte:
    def __init__(self, s): self.s = s
    def strip(self): self.s = self.s.strip(); return self
    def maj(self): self.s = self.s.upper(); return self
print(Texte("  salut ").strip().maj().s)   # SALUT
```

## JavaScript
```js
class Temperature {
  static FACTEUR = 9 / 5;
  constructor(celsius) { this.celsius = celsius; }
  enFahrenheit() { return this.celsius * Temperature.FACTEUR + 32; }
  static depuisFahrenheit(f) { return new this((f - 32) / this.FACTEUR); }
  get kelvin() { return this.celsius + 273.15; }          // getter
}
const t = new Temperature(100);
console.log(t.enFahrenheit(), t.kelvin);
```
**Piège `this`** : une méthode extraite perd son contexte.
```js
const f = t.enFahrenheit;
// f();                          // TypeError : this est undefined
const g = t.enFahrenheit.bind(t);  // liaison explicite
class Bouton {
  clic = () => console.log(this);   // fonction fléchée : this fixé à l'instance
}
```

## C
```c
typedef struct { double celsius; } Temperature;
double temperature_en_fahrenheit(const Temperature *self) {   // « méthode d'instance »
    return self->celsius * 9.0 / 5.0 + 32.0;
}
int temperature_est_valide(double c) { return c >= -273.15; }  // « méthode statique »
```
Pointeur de fonction dans la structure pour une « méthode » liée à l'objet :
```c
typedef struct Compteur Compteur;
struct Compteur { int n; void (*incrementer)(Compteur *self); };
void inc(Compteur *self) { self->n++; }
Compteur c = {0, inc};
c.incrementer(&c);            // self passé à la main
```

## À retenir
Méthode d'instance = comportement de l'objet ; `@classmethod` = fabriques ; `@staticmethod` = fonction rangée dans la classe. En JS, attention à `this`.

## Exercices
1. Ajoute un constructeur alternatif `depuis_chaine("12:30")` à une classe `Heure`.
2. Crée une propriété calculée `diametre`.
3. En JS, provoque puis corrige la perte de `this`.
