# 09 — Composition, agrégation, association et délégation

## Les relations entre objets
| Relation | Sens | Durée de vie |
|---|---|---|
| **Héritage** | « est un » | — |
| **Composition** | « est composé de » (partie indissociable) | la partie meurt avec le tout |
| **Agrégation** | « possède » (partie partageable) | la partie existe sans le tout |
| **Association** | « utilise / connaît » | indépendante |

Principe : **préférer la composition à l'héritage** quand on hésite.

## Python (principal)
### Composition
```python
class Moteur:
    def __init__(self, puissance): self.puissance = puissance
    def demarrer(self): return "vroum"

class Voiture:
    def __init__(self, puissance):
        self.moteur = Moteur(puissance)      # créé par Voiture, lié à elle
    def demarrer(self):
        return self.moteur.demarrer()        # délégation
```

### Agrégation
```python
class Equipe:
    def __init__(self, nom):
        self.nom = nom
        self.membres = []
    def ajouter(self, personne):             # les personnes existent ailleurs
        self.membres.append(personne)
```

### Association
```python
class Livre:
    def __init__(self, titre): self.titre = titre
class Lecteur:
    def emprunter(self, livre: Livre): return f"emprunte {livre.titre}"
```

### Délégation automatique avec `__getattr__`
```python
class Enveloppe:
    def __init__(self, cible): self._cible = cible
    def __getattr__(self, nom):              # appelé seulement si l'attribut n'est pas trouvé
        return getattr(self._cible, nom)
e = Enveloppe([3, 1, 2])
e.sort(); print(e._cible)
```

### Pourquoi préférer la composition ?
Mauvais : `class Pile(list)` (une pile n'**est pas** une liste : on hérite de `insert`, `sort`...).
Bon :
```python
class Pile:
    def __init__(self): self._items = []
    def empiler(self, x): self._items.append(x)
    def depiler(self): return self._items.pop()
    def __len__(self): return len(self._items)
```
Interface réduite, implémentation interchangeable.

### Injection de dépendances
```python
class Notificateur:
    def __init__(self, canal):            # le canal est fourni de l'extérieur
        self.canal = canal
    def alerter(self, msg): self.canal.envoyer(msg)
class Email:
    def envoyer(self, msg): print("email:", msg)
class Sms:
    def envoyer(self, msg): print("sms:", msg)
Notificateur(Email()).alerter("Salut")    # facile à tester et à remplacer
```

## JavaScript
```js
class Moteur { demarrer() { return "vroum"; } }
class Voiture {
  #moteur = new Moteur();                  // composition
  demarrer() { return this.#moteur.demarrer(); }
}
class Equipe {
  membres = [];
  ajouter(p) { this.membres.push(p); }     // agrégation
}
class Notificateur {
  constructor(canal) { this.canal = canal; }
  alerter(msg) { this.canal.envoyer(msg); }
}
new Notificateur({ envoyer: (m) => console.log("email:", m) }).alerter("Salut");
```
Délégation dynamique possible avec `Proxy` (README 12).

## C
```c
typedef struct { int puissance; } Moteur;
typedef struct { Moteur moteur; char marque[32]; } Voiture;   // composition : struct imbriquée
typedef struct { Moteur *moteur; } VoitureRef;                // agrégation / association : pointeur
```
Composition = champ **par valeur** (même durée de vie). Agrégation = **pointeur** (l'objet pointé vit ailleurs : attention à qui fait `free`).

## À retenir
Héritage : « est un ». Composition : « a un ». En cas de doute, composer.

## Exercices
1. Modélise `Ordinateur` composé de `Processeur` et `Memoire`.
2. Remplace `class Pile(list)` par une version par composition.
3. Fais varier le canal de notification sans toucher à `Notificateur`.
