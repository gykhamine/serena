# 15 — Principes de conception (SOLID) et patrons de conception

## Les principes SOLID

### S — Responsabilité unique
Une classe = **une raison de changer**.
```python
# Mauvais : calcule, formate ET enregistre
class Facture:
    def total(self): ...
    def en_pdf(self): ...
    def sauvegarder_en_base(self): ...
# Bon : trois classes (Facture, FacturePdf, FactureRepository)
```

### O — Ouvert/fermé
Ouvert à l'**extension**, fermé à la **modification** : on ajoute une classe au lieu de modifier du code existant.
```python
class Remise:
    def appliquer(self, p): return p
class Soldes(Remise):
    def appliquer(self, p): return p * 0.8
def total(prix, remise: Remise): return remise.appliquer(prix)   # ne change plus
```

### L — Substitution de Liskov
Une sous-classe doit pouvoir **remplacer** sa mère sans casser le programme.
Contre-exemple classique : `Carre(Rectangle)` qui modifie la largeur et la hauteur ensemble, brisant les attentes sur `Rectangle`.

### I — Ségrégation des interfaces
Plusieurs petites interfaces précises plutôt qu'une grande :
```python
class Imprimable(Protocol):
    def imprimer(self): ...
class Scannable(Protocol):
    def scanner(self): ...
```

### D — Inversion des dépendances
Dépendre d'**abstractions**, pas d'implémentations (voir injection de dépendances, README 09).

### Autres principes
- **DRY** : ne pas se répéter. **KISS** : rester simple. **YAGNI** : ne pas coder ce dont on n'a pas besoin.
- **Loi de Déméter** : ne parler qu'à ses voisins immédiats (`a.b.c.d()` est un signal d'alerte).
- **Tell, don't ask** : dire à l'objet de faire, plutôt que lui demander ses données pour décider à sa place.

## Patrons de conception courants

### Singleton — une seule instance
```python
class Config:
    _instance = None
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
assert Config() is Config()
```
En Python, un **module** est déjà un singleton. À utiliser avec modération.

### Fabrique (*Factory*)
```python
class Forme: ...
class Cercle(Forme): ...
class Carre(Forme): ...
def creer_forme(type_):
    return {"cercle": Cercle, "carre": Carre}[type_]()
```

### Stratégie (*Strategy*) — algorithme interchangeable
```python
class Panier:
    def __init__(self, strategie): self.strategie = strategie    # une simple fonction suffit
    def total(self, prix): return self.strategie(prix)
print(Panier(lambda p: p * 0.9).total(100))
```
En C : pointeur de fonction. En JS : fonction passée en paramètre.

### Observateur (*Observer*) — notifications
```python
class Sujet:
    def __init__(self): self._abonnes = []
    def abonner(self, f): self._abonnes.append(f)
    def notifier(self, evt):
        for f in self._abonnes: f(evt)
s = Sujet(); s.abonner(lambda e: print("reçu", e)); s.notifier("clic")
```
```js
class Sujet {
  #abonnes = new Set();
  abonner(f) { this.#abonnes.add(f); return () => this.#abonnes.delete(f); }
  notifier(e) { this.#abonnes.forEach(f => f(e)); }
}
```

### Décorateur (*Decorator*) — ajouter un comportement en enveloppant
```python
class Cafe:
    def prix(self): return 2.0
class AvecLait:
    def __init__(self, base): self.base = base
    def prix(self): return self.base.prix() + 0.5
print(AvecLait(Cafe()).prix())      # 2.5
```
(À ne pas confondre avec la syntaxe `@decorateur` de Python, qui en est une application aux fonctions.)

### Adaptateur (*Adapter*)
```python
class ApiExterne:
    def donner_valeur(self): return 42
class Adaptateur:
    def __init__(self, api): self.api = api
    def valeur(self): return self.api.donner_valeur()   # interface attendue par notre code
```

### Fabrique abstraite, Monteur (*Builder*), Commande, Itérateur, État, Visiteur
- **Builder** : construire un objet complexe par étapes (interface fluide).
- **Commande** : transformer une action en objet (annuler/rétablir).
- **État** : l'objet change de comportement selon son état interne.
- **Itérateur** : intégré à Python (`__iter__`).
- **Visiteur** : séparer les algorithmes de la structure des objets.

## En C
Les mêmes patrons se réalisent avec structures et pointeurs de fonctions (Stratégie, Observateur = tableau de callbacks, État = pointeur vers la structure d'état courante).

## À retenir
Les patrons sont des **solutions éprouvées**, pas des obligations. Appliquer SOLID d'abord, ajouter un patron seulement quand un problème réel le justifie.

## Exercices
1. Refactore une classe qui fait trois choses selon S de SOLID.
2. Implémente une stratégie de tri interchangeable.
3. Écris un `Observer` JS et le même en Python.
