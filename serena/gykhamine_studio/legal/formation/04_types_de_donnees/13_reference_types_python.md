```text
================================================================================
         GUIDE DES TYPES DE DONNÉES PYTHON — RÉFÉRENCE COMPLÈTE
================================================================================

Auteur  : GCI / Gykhamine Concept Investigation
Thème   : Fondamentaux Python — Types de données natifs
Format  : Référence structurée (bible format)
--------------------------------------------------------------------------------


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 1. TYPES NUMÉRIQUES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌─────────────┬──────────────────────────────────────────────────────────────┐
│ Type        │ Description                                                  │
├─────────────┼──────────────────────────────────────────────────────────────┤
│ int         │ Entier (positif, négatif, zéro). Taille illimitée.           │
│ float       │ Nombre décimal (virgule flottante). Précision ~15 chiffres.  │
│ complex     │ Nombre complexe. Partie réelle + imaginaire (j).             │
│ bool        │ Booléen. Sous-classe de int : True == 1, False == 0.         │
└─────────────┴──────────────────────────────────────────────────────────────┘

Exemples :
    age       = 25              # int
    prix      = 9.99            # float
    signal    = 3 + 4j          # complex
    actif     = True            # bool

Conversions :
    int("42")       → 42
    float(10)       → 10.0
    bool(0)         → False
    bool("texte")   → True  (toute chaîne non vide est truthy)

Opérateurs arithmétiques :
    +   Addition          5 + 3   = 8
    -   Soustraction      5 - 3   = 2
    *   Multiplication    5 * 3   = 15
    /   Division réelle   5 / 2   = 2.5
    //  Division entière  5 // 2  = 2
    %   Modulo            5 % 2   = 1
    **  Puissance         5 ** 2  = 25


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 2. CHAÎNES DE CARACTÈRES — str
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Définition :
    Séquence immuable de caractères Unicode. Délimitée par ' ', " " ou """ """.

Exemples :
    nom       = "Gykhamine"
    message   = 'Bonjour le monde'
    multiline = """Première ligne
    Deuxième ligne"""

Indexation et slicing :
    s = "Python"
    s[0]        → 'P'          (premier caractère)
    s[-1]       → 'n'          (dernier caractère)
    s[1:4]      → 'yth'        (indice 1 inclus → 4 exclus)
    s[::-1]     → 'nohtyP'     (chaîne inversée)

Méthodes essentielles :
    .upper()            → "PYTHON"
    .lower()            → "python"
    .strip()            → supprime espaces début/fin
    .replace(a, b)      → remplace a par b
    .split(sep)         → découpe en liste selon séparateur
    .join(liste)        → assemble une liste en chaîne
    .startswith(...)    → booléen
    .endswith(...)      → booléen
    .find(sub)          → indice de la première occurrence
    .count(sub)         → nombre d'occurrences

Formatage (f-string recommandé) :
    nom   = "GCI"
    annee = 2024
    print(f"Bienvenue chez {nom} en {annee}")
    → "Bienvenue chez GCI en 2024"

Caractères spéciaux :
    \n   Saut de ligne
    \t   Tabulation
    \\   Antislash littéral
    \'   Apostrophe dans une chaîne simple


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 3. LISTES — list
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Définition :
    Collection ordonnée et MUTABLE d'éléments hétérogènes.

Syntaxe :
    fruits  = ["mangue", "banane", "ananas"]
    mixte   = [1, "texte", True, 3.14]
    vide    = []

Opérations de base :
    fruits[0]               → "mangue"
    fruits[-1]              → "ananas"
    fruits[0:2]             → ["mangue", "banane"]
    len(fruits)             → 3
    "banane" in fruits      → True

Méthodes essentielles :
    .append(x)       → ajoute x à la fin
    .insert(i, x)    → insère x à l'indice i
    .remove(x)       → supprime la première occurrence de x
    .pop(i)          → supprime et retourne l'élément à l'indice i
    .sort()          → tri en place (ascendant par défaut)
    .reverse()       → inverse en place
    .index(x)        → indice de x
    .count(x)        → nombre d'occurrences de x
    .extend(autre)   → fusionne une autre liste
    .copy()          → copie superficielle

Compréhension de liste :
    carres = [x**2 for x in range(1, 6)]
    → [1, 4, 9, 16, 25]

    pairs  = [x for x in range(20) if x % 2 == 0]
    → [0, 2, 4, 6, 8, 10, 12, 14, 16, 18]


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 4. TUPLES — tuple
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Définition :
    Collection ordonnée et IMMUABLE. Idéale pour des données fixes.

Syntaxe :
    coordonnees = (4.267, 15.283)   # Brazzaville
    couleurs    = ("navy", "gold", "teal")
    singleton   = (42,)             # virgule obligatoire pour un seul élément

Quand utiliser un tuple plutôt qu'une liste ?
    - Données constantes (coordonnées GPS, configuration)
    - Clés de dictionnaire (les listes ne peuvent pas être clés)
    - Retour multiple d'une fonction

Déstructuration :
    x, y = (10, 20)
    a, b, *reste = (1, 2, 3, 4, 5)   → a=1, b=2, reste=[3,4,5]

Méthodes disponibles (limitées) :
    .count(x)    → nombre d'occurrences
    .index(x)    → indice de x


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 5. ENSEMBLES — set
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Définition :
    Collection NON ordonnée, sans doublons. Optimisée pour les tests d'appartenance.

Syntaxe :
    tags    = {"python", "data", "django", "python"}   # "python" dédoublonné
    vide    = set()   # ATTENTION : {} crée un dict vide, pas un set

Opérations ensemblistes :
    A = {1, 2, 3, 4}
    B = {3, 4, 5, 6}

    A | B     → {1, 2, 3, 4, 5, 6}    Union
    A & B     → {3, 4}                 Intersection
    A - B     → {1, 2}                 Différence (dans A mais pas B)
    A ^ B     → {1, 2, 5, 6}           Différence symétrique

Méthodes essentielles :
    .add(x)           → ajoute x
    .remove(x)        → supprime x (erreur si absent)
    .discard(x)       → supprime x (silencieux si absent)
    .issubset(autre)  → True si self ⊆ autre
    .issuperset(...)  → True si self ⊇ autre

Cas d'usage typique :
    # Supprimer les doublons d'une liste
    liste    = [1, 2, 2, 3, 3, 3]
    uniques  = list(set(liste))   → [1, 2, 3]


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 6. DICTIONNAIRES — dict
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Définition :
    Collection de paires clé-valeur. Clés uniques et immuables.
    Ordonné par ordre d'insertion depuis Python 3.7.

Syntaxe :
    utilisateur = {
        "nom"    : "Gykhamine",
        "pays"   : "Congo-Brazzaville",
        "solde"  : 15000.0,
        "actif"  : True
    }

Accès :
    utilisateur["nom"]                  → "Gykhamine"
    utilisateur.get("email", "N/A")     → "N/A"  (valeur par défaut si absent)

Modification :
    utilisateur["solde"] = 20000.0      # modifier
    utilisateur["email"] = "r@gci.cg"  # ajouter
    del utilisateur["actif"]            # supprimer

Itération :
    for cle in utilisateur:                      # clés
    for val in utilisateur.values():             # valeurs
    for cle, val in utilisateur.items():         # paires

Méthodes essentielles :
    .keys()           → vue sur les clés
    .values()         → vue sur les valeurs
    .items()          → vue sur les paires (cle, valeur)
    .update(autre)    → fusionne un autre dict
    .pop(cle)         → supprime et retourne la valeur
    .setdefault(k,v)  → retourne la valeur si présente, sinon l'initialise à v

Compréhension de dict :
    carres = {x: x**2 for x in range(1, 6)}
    → {1: 1, 2: 4, 3: 9, 4: 16, 5: 25}


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 7. NONE — NoneType
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Définition :
    Représente l'absence de valeur. Équivalent de NULL en SQL.

Usage :
    resultat = None

    if resultat is None:       # toujours tester avec "is", jamais avec "=="
        print("Aucun résultat")

    def chercher(id):
        if id not in base:
            return None        # retour explicite d'absence

Attention :
    None != False != 0 != ""   (ce sont 4 valeurs distinctes)
    bool(None) → False         (mais None n'est pas False)


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 8. TYPES BINAIRES — bytes, bytearray, memoryview
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌─────────────────┬──────────────────────────────────────────────────────────┐
│ Type            │ Description                                              │
├─────────────────┼──────────────────────────────────────────────────────────┤
│ bytes           │ Séquence immuable d'octets. Utilisée en réseau/fichiers. │
│ bytearray       │ Version mutable de bytes. Modifiable octet par octet.    │
│ memoryview      │ Vue sur un buffer binaire sans copie mémoire.            │
└─────────────────┴──────────────────────────────────────────────────────────┘

Exemples :
    b      = b"hello"               # bytes littéral
    ba     = bytearray(b"hello")
    ba[0]  = 72                     # modifie le premier octet (H)

Conversions :
    "texte".encode("utf-8")         → b'texte'
    b"texte".decode("utf-8")        → "texte"

Usage typique :
    - Lecture/écriture de fichiers binaires (images, PDF…)
    - Communication socket TCP/UDP
    - Cryptographie et hachage


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 9. TABLEAU DE SYNTHÈSE GÉNÉRAL
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌──────────────┬───────────┬──────────┬─────────────┬───────────────────────┐
│ Type         │ Catégorie │ Mutable  │ Ordonné     │ Doublons autorisés    │
├──────────────┼───────────┼──────────┼─────────────┼───────────────────────┤
│ int          │ Numérique │   Non    │   N/A       │   N/A                 │
│ float        │ Numérique │   Non    │   N/A       │   N/A                 │
│ complex      │ Numérique │   Non    │   N/A       │   N/A                 │
│ bool         │ Numérique │   Non    │   N/A       │   N/A                 │
│ str          │ Séquence  │   Non    │   Oui       │   Oui                 │
│ list         │ Séquence  │   Oui    │   Oui       │   Oui                 │
│ tuple        │ Séquence  │   Non    │   Oui       │   Oui                 │
│ set          │ Ensemble  │   Oui    │   Non       │   Non                 │
│ frozenset    │ Ensemble  │   Non    │   Non       │   Non                 │
│ dict         │ Mapping   │   Oui    │   Oui (3.7+)│   Clés : Non          │
│ bytes        │ Binaire   │   Non    │   Oui       │   Oui                 │
│ bytearray    │ Binaire   │   Oui    │   Oui       │   Oui                 │
│ NoneType     │ Spécial   │   Non    │   N/A       │   N/A                 │
└──────────────┴───────────┴──────────┴─────────────┴───────────────────────┘


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 10. VÉRIFICATION ET CONVERSION DE TYPES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Vérifier le type :
    type(42)            → <class 'int'>
    type("GCI")         → <class 'str'>
    isinstance(42, int) → True
    isinstance(42, (int, float)) → True  (vérifie plusieurs types)

Conversions courantes :
    str(42)         → "42"
    int("42")       → 42
    int(3.9)        → 3      (troncature, pas arrondi)
    float("3.14")   → 3.14
    list((1,2,3))   → [1, 2, 3]
    tuple([1,2,3])  → (1, 2, 3)
    set([1,1,2,3])  → {1, 2, 3}
    dict([("a",1)]) → {"a": 1}

Valeurs "falsy" (évaluées comme False dans un if) :
    False, 0, 0.0, 0j, "", [], (), {}, set(), None


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 11. TYPES AVANCÉS (modules standards)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from collections import OrderedDict, defaultdict, Counter, deque
from decimal import Decimal
from fractions import Fraction

┌─────────────────┬──────────────────────────────────────────────────────────┐
│ Type            │ Utilité                                                  │
├─────────────────┼──────────────────────────────────────────────────────────┤
│ OrderedDict     │ Dict avec ordre garanti (avant Python 3.7)               │
│ defaultdict     │ Dict avec valeur par défaut automatique                  │
│ Counter         │ Comptage de fréquences                                   │
│ deque           │ File double entrée optimisée (FIFO/LIFO)                 │
│ Decimal         │ Calcul financier sans erreur d'arrondi flottant          │
│ Fraction        │ Arithmétique exacte sur les fractions                    │
└─────────────────┴──────────────────────────────────────────────────────────┘

Exemple Counter (très utile en data analysis) :
    from collections import Counter
    mots    = ["python", "data", "python", "django", "data", "python"]
    freq    = Counter(mots)
    → Counter({'python': 3, 'data': 2, 'django': 1})
    freq.most_common(2)   → [('python', 3), ('data', 2)]

Exemple Decimal (important en comptabilité / wallets) :
    from decimal import Decimal, ROUND_HALF_UP
    prix   = Decimal("9.99")
    taxe   = Decimal("0.18")
    total  = (prix * (1 + taxe)).quantize(Decimal("0.01"), ROUND_HALF_UP)
    → Decimal('11.79')


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 12. CONSEILS PRATIQUES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  ✔  Utiliser tuple pour des données fixes → gain de mémoire et sécurité.
  ✔  Utiliser set pour tester l'appartenance sur de grands volumes (O(1) vs O(n)).
  ✔  Préférer .get() sur les dict pour éviter les KeyError.
  ✔  Utiliser Decimal et non float pour les montants financiers (wallets, prix).
  ✔  Annoter les types avec les hints (PEP 484) :
         def calculer(montant: float, taux: float) -> float:
  ✔  Ne jamais modifier une liste en itérant dessus → copier d'abord.
  ✔  is vs == : "is" compare l'identité mémoire, "==" compare la valeur.
         None → toujours tester avec "is None", jamais "== None".

================================================================================
 FIN DU DOCUMENT — GCI © 2024 | gykhamine.concept.investigation
================================================================================
```
