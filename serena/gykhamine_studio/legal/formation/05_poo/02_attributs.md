# 02 — Les attributs

## Types d'attributs
- **Attribut d'instance** : propre à chaque objet.
- **Attribut de classe** : partagé par toutes les instances.
- **Attribut dynamique** : ajouté après création (Python et JS le permettent).

## Python (principal)
```python
class Compteur:
    total = 0                         # attribut de classe
    def __init__(self, nom):
        self.nom = nom                # attribut d'instance
        Compteur.total += 1           # modification de l'attribut de CLASSE

a, b = Compteur("a"), Compteur("b")
print(Compteur.total, a.total)        # 2 2 (a.total lit l'attribut de classe)
a.total = 99                          # crée un attribut d'INSTANCE qui masque celui de classe
print(a.total, b.total, Compteur.total)   # 99 2 2
```
**Ordre de recherche** : d'abord l'instance (`__dict__`), puis la classe, puis les classes parentes.

### Piège : attribut de classe mutable
```python
class Panier:
    articles = []                     # PARTAGÉ entre toutes les instances !
    def ajouter(self, x): self.articles.append(x)
p1, p2 = Panier(), Panier()
p1.ajouter("pomme")
print(p2.articles)                    # ['pomme'] : bug

class PanierOK:
    def __init__(self):
        self.articles = []            # une liste PAR instance
```

### Outils d'introspection
```python
o = Compteur("x")
print(hasattr(o, "nom"), getattr(o, "nom"), getattr(o, "zzz", "défaut"))
setattr(o, "couleur", "rouge")
delattr(o, "couleur")
print(o.__dict__)                     # attributs d'instance
print(Compteur.__dict__.keys())       # contenu de la classe
print(dir(o))                         # tous les noms accessibles
```

### `__slots__` : figer les attributs et économiser la mémoire
```python
class Point:
    __slots__ = ("x", "y")            # pas de __dict__, pas d'attributs supplémentaires
    def __init__(self, x, y): self.x, self.y = x, y
p = Point(1, 2)
# p.z = 3  # AttributeError
```

## JavaScript
```js
class Compteur {
  static total = 0;                   // statique : appartient à la classe
  nom;                                // champ d'instance (déclaré)
  constructor(nom) { this.nom = nom; Compteur.total++; }
}
const a = new Compteur("a");
a.couleur = "rouge";                  // ajout dynamique permis
console.log(Compteur.total, Object.keys(a));   // 1 [ 'nom', 'couleur' ]
console.log("nom" in a, a.hasOwnProperty("nom"), Object.hasOwn(a, "nom"));
delete a.couleur;
Object.freeze(a);                     // interdit toute modification
```
Un champ défini sur le **prototype** est partagé comme un attribut de classe Python.

## C
```c
typedef struct { int x, y; } Point;       // champs fixes, pas d'ajout dynamique
static int total_points = 0;               // « attribut de classe » : variable statique du fichier
Point p = {1, 2};
p.x = 10;
```
Pas d'introspection : la structure est connue à la compilation uniquement.

## À retenir
Instance = donnée propre ; classe = donnée partagée. Ne jamais mettre de liste ou dictionnaire vide comme attribut de classe pour stocker un état d'instance.

## Exercices
1. Crée un compteur d'instances avec un attribut de classe.
2. Reproduis le piège du panier puis corrige-le.
3. Utilise `__slots__` et vérifie l'erreur à l'ajout d'un attribut.
