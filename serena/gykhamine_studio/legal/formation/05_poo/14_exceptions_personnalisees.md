# 14 — Exceptions personnalisées et POO

## L'idée
Les exceptions sont des **classes** : elles forment une hiérarchie, et on peut créer les siennes pour décrire précisément les erreurs d'un domaine métier.

## Python (principal)

### Créer sa hiérarchie
```python
class ErreurBanque(Exception):
    """Racine de toutes les erreurs de l'application bancaire."""

class SoldeInsuffisant(ErreurBanque):
    def __init__(self, solde, montant):
        self.solde = solde
        self.montant = montant
        super().__init__(f"Solde {solde} insuffisant pour retirer {montant}")

class CompteInconnu(ErreurBanque, KeyError):    # peut aussi hériter d'une exception standard
    pass
```
Règles :
- Hériter de `Exception` (jamais de `BaseException` directement).
- Une racine commune par bibliothèque permet d'attraper « toutes les erreurs de ma librairie » avec un seul `except`.
- Nommer en `...Erreur` / `...Error`.

### Lever et attraper
```python
class Compte:
    def __init__(self, solde): self.solde = solde
    def retirer(self, m):
        if m > self.solde:
            raise SoldeInsuffisant(self.solde, m)
        self.solde -= m

try:
    Compte(50).retirer(80)
except SoldeInsuffisant as e:
    print(e, e.solde, e.montant)           # des données utiles dans l'exception
except ErreurBanque:
    print("autre erreur bancaire")
```
L'ordre des `except` compte : du plus **spécifique** au plus **général**.

### Chaînage : `raise ... from ...`
```python
try:
    int("abc")
except ValueError as e:
    raise ErreurBanque("montant invalide") from e    # conserve la cause d'origine
```
`from None` supprime le contexte.

### Groupes d'exceptions (Python 3.11+)
```python
try:
    raise ExceptionGroup("plusieurs", [ValueError("a"), TypeError("b")])
except* ValueError as eg:
    print("ValueError gérées :", eg.exceptions)
except* TypeError:
    print("TypeError gérées")
```

### Notes et nettoyage
```python
try:
    ...
except Exception as e:
    e.add_note("contexte supplémentaire")   # 3.11+
    raise                                    # relance la même exception
finally:
    ...                                      # toujours exécuté
```

### Exceptions et invariants
Une méthode qui échoue doit laisser l'objet dans un état **cohérent** (valider avant de modifier).

## JavaScript
```js
class ErreurBanque extends Error {
  constructor(message, options) {
    super(message, options);                  // options.cause : chaînage
    this.name = this.constructor.name;
  }
}
class SoldeInsuffisant extends ErreurBanque {
  constructor(solde, montant) {
    super(`Solde ${solde} insuffisant pour retirer ${montant}`);
    this.solde = solde; this.montant = montant;
  }
}
try {
  throw new SoldeInsuffisant(50, 80);
} catch (e) {
  if (e instanceof SoldeInsuffisant) console.log(e.message, e.montant);
  else throw e;                               // on ne traite que ce qu'on connaît
}
try { JSON.parse("{"); }
catch (e) { throw new ErreurBanque("JSON invalide", { cause: e }); }
```
JS n'a pas de `catch` par type : on teste avec `instanceof`.

## C : codes d'erreur
```c
typedef enum { OK = 0, ERR_SOLDE, ERR_COMPTE, ERR_MEMOIRE } Erreur;
typedef struct { double solde; } Compte;

Erreur compte_retirer(Compte *c, double m) {
    if (!c) return ERR_COMPTE;
    if (m > c->solde) return ERR_SOLDE;
    c->solde -= m;
    return OK;
}
const char *erreur_texte(Erreur e) {
    static const char *t[] = {"ok", "solde insuffisant", "compte inconnu", "mémoire"};
    return t[e];
}
// Usage : if ((err = compte_retirer(c, 80)) != OK) fprintf(stderr, "%s\n", erreur_texte(err));
```
Variante : structure d'erreur renvoyée par pointeur (`Erreur *out`).

## À retenir
Une exception = une classe. Hiérarchie claire, messages utiles, données attachées, chaînage avec `from` / `cause`.

## Exercices
1. Crée une hiérarchie d'erreurs pour une application de réservation.
2. Transforme une erreur technique (`KeyError`) en erreur métier avec `raise ... from`.
3. Écris l'équivalent JS avec `cause`.
