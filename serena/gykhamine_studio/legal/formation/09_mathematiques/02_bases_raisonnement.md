```text
################################################################################
#                                                                              #
#     COURS : BASES DU RAISONNEMENT MATHÉMATIQUE                               #
#     Théorie · Démonstrations · Code Python natif                             #
#                                                                              #
################################################################################
#
# COMMENT LIRE CE COURS ?
# ──────────────────────────────────────────────────────────────────────────
# Comme un cours de programmation sur les variables et les fonctions :
# on comprend POURQUOI ça existe, puis COMMENT ça marche,
# puis on le voit EN VRAI dans du code Python.
#
# Chaque notion suit ce plan :
#    [THÉORIE]        — L'idée, pourquoi ça existe
#    [DÉFINITION]     — La règle formelle
#    [DÉMONSTRATION] — Preuve pas à pas
#    [EXEMPLE]        — Exemple concret
#    [CODE PYTHON]    — Programme qui illustre la notion
#    [PIÈGE]          — Erreur classique à éviter
#
################################################################################


╔══════════════════════════════════════════════════════════════════════════════╗
║       PARTIE 1 — CE QU'EST UN RAISONNEMENT MATHÉMATIQUE                     ║
╚══════════════════════════════════════════════════════════════════════════════╝

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. LES PROPOSITIONS — la brique de base
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[THÉORIE]
  En programmation, la brique de base c'est la variable : elle contient
  une valeur. En mathématiques, la brique de base c'est la PROPOSITION :
  c'est une phrase qui est soit VRAIE, soit FAUSSE. Pas les deux. Pas "ça
  dépend". Exactement comme un booléen en code (True / False).

 Exemples de propositions :
   "2 + 2 = 4"              → VRAIE
   "7 est un nombre pair"   → FAUSSE
   "x > 0"                  → dépend de x (c'est un PRÉDICAT, pas encore
                              une proposition pure — on y revient)

 Ce qui N'EST PAS une proposition :
   "Les maths sont belles" → opinion, pas de valeur de vérité fixe
   "x + 1"                  → expression, pas une phrase

[DÉFINITION]
  Une proposition P est un énoncé auquel on peut attribuer
  exactement une valeur de vérité : VRAI (V) ou FAUX (F).

[CODE PYTHON]
──────────────────────────────────────────────────────────────
# Les propositions = les booléens en Python

p = (2 + 2 == 4)         # True — proposition vraie
q = (7 % 2 == 0)         # False — 7 n'est pas pair
r = (10 > 3)             # True

print("p:", p)   # True
print("q:", q)   # False
print("r:", r)   # True
──────────────────────────────────────────────────────────────

[PIÈGE]
  "x > 0" n'est pas ENCORE une proposition car x n'a pas de valeur.
  C'est une proposition OUVERTE (prédicat). Elle devient une proposition
  dès qu'on donne une valeur à x : si x = 5, alors "5 > 0" est VRAIE.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
2. LES CONNECTEURS LOGIQUES — assembler des propositions
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


                                                                            bases_raisonnement_mathematique (1) — page 1/13

[THÉORIE]
  Comme en programmation où on combine des conditions avec "and", "or",
  "not", on combine des propositions avec des CONNECTEURS LOGIQUES.
  Le résultat est lui aussi une proposition (vraie ou fausse).

 Les 4 connecteurs fondamentaux :
   ¬P       : NON P    (négation)
   P ∧ Q    : P ET Q   (conjonction)
   P ∨ Q    : P OU Q   (disjonction — OU inclusif)
   P   Q   : SI P ALORS Q (implication)
   P   Q   : P si et seulement si Q (équivalence)

[DÉFINITION — Tables de vérité]

 NÉGATION ¬P :
   P = V → ¬P = F
   P = F → ¬P = V

 ET  P ∧ Q :
   V ∧ V = V        (vrai seulement si LES DEUX sont vrais)
   V ∧ F = F
   F ∧ V = F
   F ∧ F = F

 OU  P ∨ Q :
   V ∨ V = V        (vrai si AU MOINS UN est vrai)
   V ∨ F = V
   F ∨ V = V
   F ∨ F = F

 IMPLICATION   P    Q :
   V   V = V
   V   F = F       ← le seul cas FAUX (promesse tenue → résultat vrai)
   F   V = V       ← hypothèse fausse, on peut conclure n'importe quoi
   F   F = V

 ÉQUIVALENCE   P    Q :
   V   V = V       (même valeur de vérité des deux côtés)
   V   F = F
   F   V = F
   F   F = V

[EXEMPLE]
  P = "il pleut"    Q = "je prends mon parapluie"
  P   Q : "S'il pleut, je prends mon parapluie"
  Ce n'est FAUX que si il pleut ET que je n'ai pas pris mon parapluie.
  Si il ne pleut pas, la promesse n'est ni tenue ni rompue → VRAI.

[CODE PYTHON]
──────────────────────────────────────────────────────────────
# Connecteurs logiques en Python

P = True
Q = False

non_P   = not P           # Négation
P_et_Q = P and Q          # Conjonction
P_ou_Q = P or Q           # Disjonction
implique = (not P) or Q   # Implication P => Q   (pas d'opérateur natif)
equiv    = P == Q          # Équivalence

print("¬P       :", non_P)     # False
print("P ∧ Q    :", P_et_Q)    # False
print("P ∨ Q    :", P_ou_Q)    # True
print("P   Q   :", implique)   # False   (P vrai, Q faux)
print("P   Q   :", equiv)      # False

# Afficher la table de vérité complète pour P ∧ Q
print("\nTable de vérité de P ∧ Q :")
print(f"{'P':<6} {'Q':<6} {'P∧Q'}")
for p in [True, False]:
    for q in [True, False]:
        print(f"{str(p):<6} {str(q):<6} {str(p and q)}")
──────────────────────────────────────────────────────────────


                                                                           bases_raisonnement_mathematique (1) — page 2/13

[PIÈGE]
  L'implication P   Q n'est PAS "P cause Q".
  Elle dit juste : "il est impossible que P soit vrai et Q faux en même temps".
  Si P est faux, l'implication est toujours vraie, même si Q est absurde.
  Exemple : "Si 1 = 2, alors la Lune est en fromage" est mathématiquement VRAI.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
3. LES QUANTIFICATEURS — parler de tous ou d'un seul
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[THÉORIE]
  En programmation on dit souvent "pour chaque élément de la liste, faire..."
  C'est exactement le quantificateur universel ∀ (pour tout).
  Et "il existe au moins un élément tel que..." c'est ∃ (il existe).
  Ces deux symboles transforment un prédicat ouvert en proposition.

[DÉFINITION]
  ∀x ∈ E, P(x)   →   "Pour tout x dans E, P(x) est vraie"
                     Vraie si P(x) est vraie pour CHAQUE élément de E.

 ∃x ∈ E, P(x)    →   "Il existe au moins un x dans E tel que P(x) est vraie"
                     Vraie dès qu'ON TROUVE UN seul x qui vérifie P.

 ∃!x ∈ E, P(x)   →   "Il existe un unique x dans E tel que P(x)"

[EXEMPLE]
  ∀x ∈ ℝ, x² ≥ 0           → VRAIE (le carré est toujours positif)
  ∃x ∈ ℝ, x² = 2            → VRAIE (x = √2 fonctionne)
  ∀x ∈ ℝ, x² = 2            → FAUSSE (x = 1 ne marche pas)
  ∃!x ∈ ℝ, x + 5 = 0        → VRAIE (uniquement x = -5)

[DÉMONSTRATION] de ∀x ∈ ℝ, x² ≥ 0
  Soit x un réel quelconque.
  Cas 1 : x ≥ 0 → x² = x·x ≥ 0 (produit de deux positifs)
  Cas 2 : x < 0 → x² = (-|x|)² = |x|² ≥ 0 (produit de deux négatifs = positif)
  Cas 3 : x = 0 → x² = 0 ≥ 0
  Dans tous les cas x² ≥ 0. □

[NÉGATION des quantificateurs — très important]
  ¬(∀x, P(x)) = ∃x, ¬P(x)     ("pas pour tous" = "il en existe un qui échoue")
  ¬(∃x, P(x)) = ∀x, ¬P(x)     ("il n'en existe aucun" = "tous échouent")

 C'est comme en code :
   "il n'est pas vrai que tous les éléments > 0"
   = "il existe au moins un élément ≤ 0"

[CODE PYTHON]
──────────────────────────────────────────────────────────────
# Simuler ∀ et ∃ sur une liste finie

nombres = list(range(-5, 6))   # [-5, -4, ..., 4, 5]

# ∀x ∈ nombres, x² ≥ 0 ?
pour_tout = all(x**2 >= 0 for x in nombres)
print("∀x, x²≥0 :", pour_tout)   # True

# ∃x ∈ nombres, x² = 9 ?
il_existe = any(x**2 == 9 for x in nombres)
print("∃x, x²=9 :", il_existe)   # True (x=3 et x=-3)

# Trouver les témoins (les x qui vérifient la propriété)
temoins = [x for x in nombres if x**2 == 9]
print("Témoins pour x²=9 :", temoins) # [3, -3]

# Négation : ¬(∀x, x>0) = ∃x, x≤0 → trouver le contre-exemple
contre_exemple = next((x for x in nombres if not (x > 0)), None)
print("Contre-exemple pour ∀x,x>0 :", contre_exemple) # -5 (premier trouvé)
──────────────────────────────────────────────────────────────

[PIÈGE]
  Pour PROUVER ∀x, P(x) il faut le montrer pour UN x QUELCONQUE (général).
  Pour RÉFUTER ∀x, P(x) il suffit d'UN seul contre-exemple.
  Pour PROUVER ∃x, P(x) il suffit d'EXHIBER un exemple qui marche.


                                                                             bases_raisonnement_mathematique (1) — page 3/13

 Pour RÉFUTER ∃x, P(x) il faut montrer que AUCUN x ne fonctionne.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
4. LES TYPES DE DÉMONSTRATIONS — les outils du mathématicien
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[THÉORIE]
  En programmation, pour résoudre un problème tu as plusieurs stratégies :
  boucle for, récursion, divide and conquer...
  En maths, pour PROUVER une propriété tu as aussi des stratégies
  bien définies. Connaître ces stratégies, c'est savoir "penser en maths".

────────────────────────────────────────────────────────────────────────────────
4.1 PREUVE DIRECTE — "aller droit au but"
────────────────────────────────────────────────────────────────────────────────

[THÉORIE]
  On part de l'hypothèse P et on arrive à Q par une chaîne logique.
  C'est comme exécuter un algorithme ligne par ligne.

 Structure : "Supposons P. Alors ... Donc Q."

[EXEMPLE] Théorème : La somme de deux entiers pairs est paire.
  Soient a et b deux entiers pairs.
  Par définition du pair : a = 2m et b = 2n pour des entiers m, n.
  Alors : a + b = 2m + 2n = 2(m + n)
  Donc a + b est de la forme 2 × (entier), donc a + b est pair. □

[CODE PYTHON]
──────────────────────────────────────────────────────────────
# Vérification expérimentale de la preuve directe
def est_pair(n):
    return n % 2 == 0

# Tester : somme de deux pairs = pair
resultats = []
for a in range(0, 20, 2):       # pairs de 0 à 18
    for b in range(0, 20, 2):   # pairs de 0 à 18
        assert est_pair(a + b), f"ERREUR : {a}+{b} n'est pas pair !"
        resultats.append((a, b, a+b))

print("Tous les tests passent : somme de deux pairs = pair ✓")
print("Exemples :", resultats[:5])
──────────────────────────────────────────────────────────────

────────────────────────────────────────────────────────────────────────────────
4.2 PREUVE PAR CONTRAPOSÉE — "retourner l'implication"
────────────────────────────────────────────────────────────────────────────────

[THÉORIE]
  L'implication P   Q est LOGIQUEMENT ÉQUIVALENTE à ¬Q    ¬P.
  C'est la CONTRAPOSÉE.
  Parfois il est plus facile de prouver ¬Q   ¬P que P    Q directement.

 Analogie code :
   if P: do Q
 est équivalent à :
   if not Q: il n'aurait pas dû y avoir P

[DÉMONSTRATION] de l'équivalence P Q     ¬Q ¬P
  Supposons P   Q vraie.
  Soit ¬Q vraie (Q est faux).
  Si P était vrai, alors Q serait vrai (par hypothèse), contradiction avec ¬Q.
  Donc P est faux, c'est-à-dire ¬P est vrai. Donc ¬Q   ¬P. □

[EXEMPLE] Théorème : Si n² est pair, alors n est pair.
  Contraposée : Si n est impair, alors n² est impair.
  Preuve de la contraposée :
    n impair → n = 2k + 1 pour un entier k
    n² = (2k+1)² = 4k² + 4k + 1 = 2(2k² + 2k) + 1
    Donc n² est de la forme 2×(entier) + 1 : impair. □

[CODE PYTHON]
──────────────────────────────────────────────────────────────


                                                                             bases_raisonnement_mathematique (1) — page 4/13

# Vérifier : si n² est pair ↔ n est pair
def verifier_contraposee(limite):
    for n in range(-limite, limite + 1):
        n_carre_pair = (n**2 % 2 == 0)
        n_pair        = (n % 2 == 0)
        # n² pair   n pair
        if n_carre_pair != n_pair:
            print(f"CONTRE-EXEMPLE : n={n}")
            return False
    return True

ok = verifier_contraposee(100)
print("n² pair   n pair vérifiée sur [-100, 100] :", ok)
──────────────────────────────────────────────────────────────

────────────────────────────────────────────────────────────────────────────────
4.3 PREUVE PAR L'ABSURDE (CONTRADICTION) — "supposer le contraire et trouver l'erreur"
────────────────────────────────────────────────────────────────────────────────

[THÉORIE]
  Pour prouver P, on suppose ¬P (le contraire), et on montre que ça
  mène à une contradiction (une chose à la fois vraie et fausse).
  Comme en debug : si le programme plante avec cette hypothèse,
  l'hypothèse est forcément fausse.

 Structure :
   "Supposons par l'absurde que ¬P.
    Alors ... [chaîne de raisonnements] ...
    Donc A et ¬A en même temps : CONTRADICTION.
    Donc P est vrai." □

[EXEMPLE] Théorème : √2 est irrationnel.
  Supposons par l'absurde que √2 ∈ ℚ.
  Alors √2 = p/q avec p, q ∈ ℤ, q ≠ 0, pgcd(p, q) = 1 (fraction irréductible).

 √2 = p/q
 → 2 = p²/q²        (on élève au carré)
 → p² = 2q²         (on multiplie par q²)
 → p² est pair       (divisible par 2)
 → p est pair        (si p² est pair, p est pair — preuve contraposée ci-dessus)
 → p = 2k pour un entier k

 Substituons p = 2k :
 → (2k)² = 2q²
 → 4k² = 2q²
 → q² = 2k²
 → q² est pair → q est pair

 Donc p ET q sont tous deux pairs.
 Mais pgcd(p, q) = 1 impose qu'ils n'ont pas de facteur commun.
 CONTRADICTION.
 Donc √2 ∉ ℚ. □

[CODE PYTHON]
──────────────────────────────────────────────────────────────
import math
from fractions import Fraction

# Illustration : approcher √2 par des rationnels de plus en plus précis
# montre qu'on ne l'atteint jamais exactement

print("Approximations de √2 par fractions :")
valeur_exacte = math.sqrt(2)

# Fractions convergentes de √2 (développement en fraction continue)
convergentes = [(1,1),(3,2),(7,5),(17,12),(41,29),(99,70),(239,169)]

for p, q in convergentes:
    approx = p / q
    erreur = abs(approx - valeur_exacte)
    print(f" {p}/{q} = {approx:.10f} | erreur = {erreur:.2e}")

print(f"\n√2 exact = {valeur_exacte:.15f}")
print("On s'approche mais on n'arrive JAMAIS à la valeur exacte en rationnel.")
──────────────────────────────────────────────────────────────


                                                                          bases_raisonnement_mathematique (1) — page 5/13

────────────────────────────────────────────────────────────────────────────────
4.4 PREUVE PAR RÉCURRENCE — "dominos mathématiques"
────────────────────────────────────────────────────────────────────────────────

[THÉORIE]
  C'est l'équivalent mathématique de la RÉCURSION en programmation.
  Pour prouver qu'une propriété P(n) est vraie pour tout entier n ≥ n₀ :

   ÉTAPE 1 — Initialisation   : montrer que P(n₀) est vraie.
                                 (pousser le premier domino)
   ÉTAPE 2 — Hérédité         : montrer que SI P(k) est vraie
                                 ALORS P(k+1) est vraie.
                                 (chaque domino renverse le suivant)

 Si ces deux étapes sont prouvées, alors P(n) est vraie pour tout n ≥ n₀.

[EXEMPLE] Théorème : ∀n ∈ ℕ*, 1 + 2 + 3 + ... + n = n(n+1)/2

 Notons P(n) : "1 + 2 + ... + n = n(n+1)/2"

 INITIALISATION — P(1) :
   Membre gauche : 1
   Membre droit : 1×2/2 = 1
   Égalité vérifiée. P(1) est vraie. ✓

 HÉRÉDITÉ — Supposons P(k) vraie pour un k ≥ 1 :
   1 + 2 + ... + k = k(k+1)/2     ← hypothèse de récurrence

   Montrons P(k+1) : 1 + 2 + ... + k + (k+1) = (k+1)(k+2)/2

   Membre gauche :
     [1 + 2 + ... + k] + (k+1)
     = k(k+1)/2 + (k+1)            ← on utilise l'hypothèse P(k)
     = (k+1)[k/2 + 1]              ← on factorise (k+1)
     = (k+1)[(k + 2)/2]
     = (k+1)(k+2)/2

   C'est bien le membre droit de P(k+1). ✓

 Par récurrence, P(n) est vraie pour tout n ≥ 1. □

[CODE PYTHON]
──────────────────────────────────────────────────────────────
# Illustration de la récurrence : somme 1+2+...+n

def somme_naive(n):
    """Calcul direct (boucle)"""
    return sum(range(1, n + 1))

def somme_formule(n):
    """Formule de Gauss : n(n+1)/2"""
    return n * (n + 1) // 2

# Vérification : les deux méthodes donnent le même résultat
print("Vérification de la formule de Gauss :")
for n in range(1, 20):
    assert somme_naive(n) == somme_formule(n), f"Erreur à n={n}"
    print(f" n={n:2d} | somme={somme_naive(n):4d} | formule={somme_formule(n):4d}          ✓")

# La récursion Python MIME exactement la récurrence mathématique
def somme_recursive(n):
    """Copie exacte de la preuve par récurrence"""
    if n == 1:                            # Cas de base (initialisation)
        return 1
    return somme_recursive(n - 1) + n    # Hérédité : S(n) = S(n-1) + n

print("\nSomme récursive de 1 à 10 :", somme_recursive(10)) # 55
──────────────────────────────────────────────────────────────

[PIÈGE]
  L'hérédité SEULE ne suffit pas : il faut AUSSI l'initialisation.
  Et l'initialisation SEULE ne suffit pas : il faut AUSSI l'hérédité.
  Les deux sont indispensables, exactement comme une boucle a besoin
  d'une condition de départ ET d'une condition d'arrêt.


                                                                            bases_raisonnement_mathematique (1) — page 6/13

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
5. LES ENSEMBLES — regrouper des objets
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[THÉORIE]
  Un ensemble c'est comme une liste Python, mais sans doublons et sans ordre.
  C'est la structure de base en mathématiques : tout objet mathématique
  vit dans un ensemble (les entiers, les fonctions, les matrices...).

[DÉFINITION]
  Un ensemble E est une collection d'objets appelés éléments.
    x ∈ E : x appartient à E
    x ∉ E : x n'appartient pas à E
    A ⊆ B : A est un sous-ensemble de B (tout élément de A est dans B)
    A = B : A et B ont exactement les mêmes éléments

 Opérations :
   A ∪ B = {x | x ∈ A OU x ∈ B}          union
   A ∩ B = {x | x ∈ A ET x ∈ B}          intersection
   A   B = {x | x ∈ A ET x ∉ B}          différence
   Aᶜ    = {x ∈ Ω | x ∉ A}               complémentaire dans Ω

[EXEMPLE]
  A = {1, 2, 3, 4}    B = {3, 4, 5, 6}
  A ∪ B = {1, 2, 3, 4, 5, 6}
  A ∩ B = {3, 4}
  A   B = {1, 2}

[DÉMONSTRATION] A ∩ B ⊆ A
  Soit x ∈ A ∩ B quelconque.
  Par définition de l'intersection : x ∈ A ET x ∈ B.
  En particulier : x ∈ A.
  Donc tout élément de A ∩ B est dans A, ce qui signifie A ∩ B ⊆ A. □

[CODE PYTHON]
──────────────────────────────────────────────────────────────
# Les ensembles Python = set()

A = {1, 2, 3, 4}
B = {3, 4, 5, 6}

union         = A | B          # A ∪ B
intersection = A & B           # A ∩ B
difference    = A - B          # A   B
sous_ensemble = A <= B         # A ⊆ B ?

print("A ∪ B :", union)           # {1, 2, 3, 4, 5, 6}
print("A ∩ B :", intersection)    # {3, 4}
print("A   B :", difference)      # {1, 2}
print("A ⊆ B :", sous_ensemble)   # False

# Vérifier A ∩ B ⊆ A (notre démonstration)
print("\nVérification A ∩ B ⊆ A :", intersection <= A)     # True ✓

# Ensemble vide
vide = set()
print("Ensemble vide :", vide, "| Cardinal :", len(vide))

# Ensemble des parties (power set)
def power_set(s):
    """Génère tous les sous-ensembles d'un ensemble"""
    s = list(s)
    n = len(s)
    return [frozenset(s[j] for j in range(n) if (i >> j) & 1)
            for i in range(2**n)]

parties = power_set({1, 2, 3})
print("\nEnsemble des parties de {1,2,3} :")
for p in sorted(parties, key=len):
    print(" ", set(p) if p else "∅")
print("Nombre de parties :", len(parties), "= 2³")
──────────────────────────────────────────────────────────────



                                                                          bases_raisonnement_mathematique (1) — page 7/13

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
6. LES FONCTIONS — associer des valeurs
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[THÉORIE]
  Une fonction mathématique C'EST une fonction Python :
  elle prend un input (antécédent), elle donne un output (image).
  La différence : en maths on précise exactement les ensembles
  de départ (domaine) et d'arrivée (codomaine).

[DÉFINITION]
  Une fonction f : A → B est une règle qui associe à chaque
  élément x de A exactement UN élément f(x) de B.

 A = domaine (ensemble de départ)
 B = codomaine (ensemble d'arrivée)
 f(x) = image de x par f
 Im(f) = {f(x) | x ∈ A} = ensemble de toutes les images (⊆ B)

 Propriétés importantes :
   f est INJECTIVE   : x₁ ≠ x₂     f(x₁) ≠ f(x₂) (pas de doublons en sortie)
   f est SURJECTIVE : ∀y ∈ B, ∃x ∈ A, f(x) = y (tout B est atteint)
   f est BIJECTIVE   : injective ET surjective (correspondance parfaite)

[EXEMPLE]
  f : ℝ → ℝ, f(x) = x²
    f(3) = 9, f(-3) = 9    → PAS injective (deux x pour une même image)
    f(-1) = 1 < 0 impossible → PAS surjective sur ℝ (les images sont ≥ 0)

 g : ℝ → [0, +∞), g(x) = x²
   Pas injective mais SURJECTIVE sur [0, +∞)

 h : [0,+∞) → [0,+∞), h(x) = x²
   Injective ET surjective = BIJECTIVE sur ces ensembles

[DÉMONSTRATION] f(x) = 2x + 1 est bijective de ℝ vers ℝ
  INJECTIVITÉ : soient x₁, x₂ ∈ ℝ tels que f(x₁) = f(x₂)
    2x₁ + 1 = 2x₂ + 1
    2x₁ = 2x₂
    x₁ = x₂   ✓ donc f est injective.

 SURJECTIVITÉ : soit y ∈ ℝ quelconque. Cherchons x tel que f(x) = y.
   2x + 1 = y → x = (y-1)/2 ∈ ℝ
   f((y-1)/2) = 2·(y-1)/2 + 1 = (y-1) + 1 = y ✓
   Donc ∀y ∈ ℝ, ∃x ∈ ℝ, f(x) = y : f est surjective.

 f est bijective. □
 Sa bijection réciproque : f⁻¹(y) = (y-1)/2

[CODE PYTHON]
──────────────────────────────────────────────────────────────
# Fonctions : injection, surjection, bijection

def est_injective(f, domaine):
    """Teste si f est injective sur un domaine fini"""
    images = [f(x) for x in domaine]
    return len(images) == len(set(images)) # pas de doublons

def est_surjective(f, domaine, codomaine):
    """Teste si f est surjective : toutes les valeurs du codomaine sont atteintes"""
    images = set(f(x) for x in domaine)
    return set(codomaine) <= images

# Exemple 1 : f(x) = 2x + 1 sur un domaine fini
f = lambda x: 2*x + 1
domaine = list(range(-5, 6))      # [-5, ..., 5]
codomaine = [2*x+1 for x in domaine] # images exactes

print("f(x) = 2x+1 :")
print(" Injective :", est_injective(f, domaine))      # True
print(" Surjective:", est_surjective(f, domaine, codomaine))     # True

# Exemple 2 : g(x) = x² — pas injective
g = lambda x: x**2


                                                                            bases_raisonnement_mathematique (1) — page 8/13

print("\ng(x) = x² :")
print(" Injective :", est_injective(g, domaine))        # False

# Composition de fonctions
def compose(f, g):
    """Retourne f ∘ g"""
    return lambda x: f(g(x))

h = compose(lambda x: x + 1, lambda x: x**2)    # h(x) = x² + 1
print("\nh = f∘g où f(x)=x+1, g(x)=x²")
print("h(3) =", h(3))    # 10 = 3² + 1
print("h(4) =", h(4))    # 17 = 4² + 1

# Fonction inverse
f_inv = lambda y: (y - 1) / 2     # f⁻¹(y) = (y-1)/2
print("\nf(f⁻¹(7)) =", f(f_inv(7)))    # 7.0 ✓
print("f⁻¹(f(3)) =", f_inv(f(3)))     # 3.0 ✓
──────────────────────────────────────────────────────────────


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
7. LES RELATIONS — comparer et ordonner
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[THÉORIE]
  Une relation c'est une façon de "comparer" deux éléments.
  "est inférieur à", "est divisible par", "est de la même couleur que"...
  Certaines relations ont des propriétés spéciales qui les rendent utiles.

[DÉFINITION]
  Une relation R sur un ensemble E est un sous-ensemble de E × E.
  On note a R b pour dire "(a, b) ∈ R" ("a est en relation avec b").

 Propriétés :
   RÉFLEXIVE    : ∀a ∈ E,      a R a           ("tout élément est en relation avec lui-même")
   SYMÉTRIQUE   : a R b     b R a              ("la relation marche dans les deux sens")
   ANTISYMÉTRIQUE: a R b et b R a     a = b    ("si les deux sens, alors égalité")
   TRANSITIVE   : a R b et b R c     a R c     ("on peut "sauter" les intermédiaires")

 RELATION D'ÉQUIVALENCE   = réflexive + symétrique + transitive
 RELATION D'ORDRE         = réflexive + antisymétrique + transitive

[EXEMPLE]
  "≤" sur ℝ :
    Réflexive    : a ≤ a ✓ (tout réel est ≤ à lui-même)
    Antisymétrique: a ≤ b et b ≤ a    a = b ✓
    Transitive   : a ≤ b et b ≤ c    a ≤ c ✓
    → C'est une relation d'ordre.

 "≡ (mod n)" sur ℤ (même reste dans la division par n) :
   Réflexive    : a ≡ a (mod n) ✓
   Symétrique   : a ≡ b   b ≡ a ✓
   Transitive   : a ≡ b et b ≡ c   a ≡ c ✓
   → C'est une relation d'équivalence.

[CODE PYTHON]
──────────────────────────────────────────────────────────────
# Vérifier les propriétés d'une relation

def est_reflexive(R, E):
    return all(R(a, a) for a in E)

def est_symetrique(R, E):
    return all(R(b, a) for a in E for b in E if R(a, b))

def est_antisymetrique(R, E):
    return all(a == b for a in E for b in E if R(a, b) and R(b, a))

def est_transitive(R, E):
    return all(R(a, c) for a in E for b in E for c in E
               if R(a, b) and R(b, c))

E = list(range(1, 6))   # {1, 2, 3, 4, 5}

# Relation ≤


                                                                             bases_raisonnement_mathematique (1) — page 9/13

inferieur = lambda a, b: a <= b
print("Relation ≤ :")
print(" Réflexive        :", est_reflexive(inferieur, E))         # True
print(" Antisymétrique :", est_antisymetrique(inferieur, E))      # True
print(" Transitive       :", est_transitive(inferieur, E))        # True
print(" → ORDRE ✓")

# Relation "même parité"
meme_parite = lambda a, b: a % 2 == b % 2
print("\nRelation 'même parité' :")
print(" Réflexive :", est_reflexive(meme_parite, E))          # True
print(" Symétrique :", est_symetrique(meme_parite, E))        # True
print(" Transitive :", est_transitive(meme_parite, E))        # True
print(" → ÉQUIVALENCE ✓")

# Classes d'équivalence de "même parité"
classes = {}
for a in E:
    cle = a % 2   # représentant de la classe
    classes.setdefault(cle, []).append(a)
print("\nClasses d'équivalence :", list(classes.values()))
# [[2,4], [1,3,5]] ou similaire
──────────────────────────────────────────────────────────────


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
8. LES NOMBRES — compter, mesurer, calculer
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[THÉORIE]
  Les nombres ne sont pas tous "pareils". Chaque famille de nombres
  a été inventée pour résoudre un problème précis.
  C'est exactement comme les types en Python : int, float, complex...

[DÉFINITION]
  ℕ = {0, 1, 2, ...}          → compter (int ≥ 0 en Python)
  ℤ = {...,-2,-1, 0, 1, 2, ...}→ dettes (int en Python)
  ℚ = {p/q}                   → partager (fractions.Fraction)
  ℝ = droite numérique        → mesurer (float en Python, approx.)
  ℂ = a + bi                  → tout résoudre (complex en Python)

  Inclusion : ℕ ⊂ ℤ ⊂ ℚ ⊂ ℝ ⊂ ℂ

[DÉMONSTRATION] √2 ∉ ℚ (déjà prouvée au-dessus, résumé)
  Si √2 = p/q irréductible → p² = 2q² → p pair → p=2k
  → 4k² = 2q² → q² = 2k² → q pair → contradiction pgcd=1. □

[CODE PYTHON]
──────────────────────────────────────────────────────────────
import math
from fractions import Fraction

# Les différents types de nombres

# ℕ et ℤ
n = 42      # entier naturel
z = -7      # entier relatif

# ℚ — fractions exactes (pas d'erreur d'arrondi)
q1 = Fraction(1, 3)
q2 = Fraction(1, 6)
print("1/3 + 1/6 =", q1 + q2)   # 1/2 (exact)
print("1/3 + 1/6 =", 1/3 + 1/6) # 0.49999... (approximation float)

# ℝ — approximation flottante
pi_approx = math.pi
print("\nπ ≈", pi_approx)

# ℂ — nombres complexes natifs Python
c1 = 3 + 4j
c2 = 1 - 2j
print("\nc1 =", c1)
print("c2 =", c2)
print("c1 + c2 =", c1 + c2)    # (4+2j)
print("|c1| =", abs(c1))        # 5.0 (module = √(3²+4²))


                                                                           bases_raisonnement_mathematique (1) — page 10/13

print("c1.real =", c1.real)     # 3.0
print("c1.imag =", c1.imag)     # 4.0

# Démonstration : i² = -1
i = 1j
print("\ni² =", i**2)            # (-1+0j) ✓

# Résoudre x² + 1 = 0 dans ℂ
import cmath
solutions = [cmath.sqrt(-1), -cmath.sqrt(-1)]
print("Solutions de x²+1=0 :", solutions) # [1j, -1j]
──────────────────────────────────────────────────────────────


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
9. DIVISIBILITÉ ET ARITHMÉTIQUE — les briques des entiers
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[THÉORIE]
  L'arithmétique c'est l'étude des entiers. Les notions de divisibilité,
  de nombres premiers, de pgcd sont les fondations de la cryptographie,
  des algorithmes et de toute l'algèbre.

[DÉFINITION]
  a | b ("a divise b") : ∃k ∈ ℤ, b = k·a

 DIVISION EUCLIDIENNE : ∀a ∈ ℤ, ∀b ∈ ℤ*, ∃! (q, r) ∈ ℤ × ℕ tels que :
   a = b·q + r   avec 0 ≤ r < |b|
   q = quotient, r = reste = a mod b

 NOMBRE PREMIER p : p ≥ 2 et ses seuls diviseurs sont 1 et lui-même.

 PGCD(a, b) = Plus Grand Commun Diviseur (algorithme d'Euclide)
 PPCM(a, b) = Plus Petit Commun Multiple = |a·b| / pgcd(a,b)

[DÉMONSTRATION] Algorithme d'Euclide — pgcd(a, b) = pgcd(b, a mod b)
  On veut montrer que pgcd(a, b) = pgcd(b, r) où a = bq + r.

 Soit d = pgcd(a, b).
   d | a et d | b → d | (a - bq) = r → d | r
   Donc d est un diviseur commun de b et r.

 Soit d' un diviseur commun quelconque de b et r.
   d' | b et d' | r → d' | (bq + r) = a
   Donc d' | a et d' | b → d' ≤ pgcd(a,b) = d

 Donc pgcd(b, r) = d = pgcd(a, b). □

[CODE PYTHON]
──────────────────────────────────────────────────────────────
# Arithmétique fondamentale

# Division euclidienne
a, b = 37, 5
q, r = divmod(a, b)
print(f"Division euclidienne : {a} = {b}×{q} + {r}")
# 37 = 5×7 + 2

# Algorithme d'Euclide (récursif — exactement la démonstration ci-dessus)
def pgcd(a, b):
    """pgcd par algorithme d'Euclide"""
    while b != 0:
        a, b = b, a % b   # exactement : pgcd(a,b) = pgcd(b, a mod b)
    return a

def ppcm(a, b):
    return abs(a * b) // pgcd(a, b)

print("\npgcd(48, 18) =", pgcd(48, 18))    # 6
print("ppcm(4, 6)   =", ppcm(4, 6))       # 12

# Crible d'Ératosthène — trouver tous les nombres premiers ≤ n
def crible_eratosthene(n):
    """Retourne la liste des nombres premiers ≤ n"""
    est_premier = [True] * (n + 1)


                                                                            bases_raisonnement_mathematique (1) — page 11/13

   est_premier[0] = est_premier[1] = False
   for i in range(2, int(n**0.5) + 1):
       if est_premier[i]:
           for j in range(i*i, n+1, i):    # marquer les multiples
               est_premier[j] = False
   return [i for i, v in enumerate(est_premier) if v]

premiers = crible_eratosthene(50)
print("\nNombres premiers ≤ 50 :", premiers)

# Décomposition en facteurs premiers
def facteurs_premiers(n):
    facteurs = []
    d = 2
    while d * d <= n:
        while n % d == 0:
            facteurs.append(d)
            n //= d
        d += 1
    if n > 1:
        facteurs.append(n)
    return facteurs

print("\nDécomposition de 360 :", facteurs_premiers(360))
# [2, 2, 2, 3, 3, 5] → 360 = 2³ × 3² × 5

# Théorème de Bézout : pgcd(a,b) = ua + vb
def bezout(a, b):
    """Retourne (u, v) tels que ua + vb = pgcd(a,b)"""
    if b == 0:
        return 1, 0
    u, v = bezout(b, a % b)
    return v, u - (a // b) * v

u, v = bezout(48, 18)
g = pgcd(48, 18)
print(f"\nBézout : {u}×48 + {v}×18 = {u*48 + v*18} = pgcd(48,18) = {g}")
──────────────────────────────────────────────────────────────


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
10. RÉSUMÉ — LES RÈGLES D'OR DU RAISONNEMENT MATHÉMATIQUE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

 ┌──────────────────────────────────────────────────────────────────────┐
 │ RÈGLE 1 — Définir avant d'utiliser                                      │
 │    Comme en code : déclarer une variable avant de l'utiliser.           │
 │    En maths : définir ce que sont vos objets avant de raisonner.        │
 ├──────────────────────────────────────────────────────────────────────┤
 │ RÈGLE 2 — Un contre-exemple suffit à réfuter un ∀                       │
 │    Pour invalider "tous les entiers sont pairs", un seul suffit : 3. │
 ├──────────────────────────────────────────────────────────────────────┤
 │ RÈGLE 3 — Pour prouver ∀, raisonner sur un x QUELCONQUE               │
 │    Pas sur x=2 ou x=5 spécifiquement. Sur "un x générique".             │
 ├──────────────────────────────────────────────────────────────────────┤
 │ RÈGLE 4 — L'implication P Q ≠ causalité                             │
 │    Si P est faux, P Q est toujours vrai peu importe Q.                │
 ├──────────────────────────────────────────────────────────────────────┤
 │ RÈGLE 5 — Choisir la bonne stratégie de preuve                          │
 │    Direct     → quand la chaîne logique est claire                      │
 │    Contraposée → quand ¬Q ¬P est plus simple que P Q              │
 │    Absurde    → quand supposer ¬P mène clairement à une impasse         │
 │    Récurrence → quand la propriété dépend d'un entier n                 │
 ├──────────────────────────────────────────────────────────────────────┤
 │ RÈGLE 6 — Vérifier ≠ Démontrer                                          │
 │    Vérifier sur 1000 exemples ne PROUVE pas le cas général.             │
 │    La preuve doit couvrir TOUS les cas, même infinis.                   │
 └──────────────────────────────────────────────────────────────────────┘

[CODE PYTHON FINAL — Mini-framework de vérification logique]
──────────────────────────────────────────────────────────────
# Un outil pour explorer la logique interactivement

def analyser_implication(P_func, Q_func, domaine, description=""):
    """


                                                                           bases_raisonnement_mathematique (1) — page 12/13

   Analyse P => Q sur un domaine fini.
   Trouve les cas où P est vrai, où Q est vrai, et détecte
   d'éventuels contre-exemples.
   """
   print(f"\nAnalyse de : {description}")
   contre_exemples = []
   cas_P_vrai = []

   for x in domaine:
       p = P_func(x)
       q = Q_func(x)
       if p:
           cas_P_vrai.append(x)
       if p and not q:
           contre_exemples.append(x)

   print(f" Domaine : {len(domaine)} valeurs")
   print(f" P vraie pour : {cas_P_vrai[:10]}{'...' if len(cas_P_vrai)>10 else ''}")
   if contre_exemples:
       print(f"    CONTRE-EXEMPLES trouvés : {contre_exemples[:5]}")
       print(f" → L'implication P Q est FAUSSE")
   else:
       print(f" ✓ Aucun contre-exemple. L'implication SEMBLE vraie sur ce domaine.")
       print(f" (Attention : ceci ne PROUVE pas le cas général !)")

domaine = list(range(-20, 21))

# Test 1 : x > 0   x² > 0   (vraie pour x≠0)
analyser_implication(
    lambda x: x > 0,
    lambda x: x**2 > 0,
    domaine,
    "x > 0   x² > 0"
)

# Test 2 : x² > 0    x > 0 (fausse : contre-exemple x=-1)
analyser_implication(
    lambda x: x**2 > 0,
    lambda x: x > 0,
    domaine,
    "x² > 0   x > 0"
)
──────────────────────────────────────────────────────────────


################################################################################
#
# CE QUE TU MAÎTRISES MAINTENANT :
#
# ✓ Proposition     = le booléen des maths (True/False)
# ✓ Connecteurs     = and, or, not, => , <=>
# ✓ Quantificateurs= for all (∀) et exists (∃) = all() et any()
# ✓ 4 types de preuve : directe, contraposée, absurde, récurrence
# ✓ Ensembles       = set Python, avec union/intersection/différence
# ✓ Fonctions       = fonctions Python + notion injection/surjection/bijection
# ✓ Relations       = réflexive, symétrique, transitive → ordre / équivalence
# ✓ Nombres         = ℕ ⊂ ℤ ⊂ ℚ ⊂ ℝ ⊂ ℂ
# ✓ Divisibilité    = pgcd, ppcm, nombres premiers, Euclide, Bézout
#
# PROCHAINE ÉTAPE NATURELLE :
#    → Algèbre (équations, polynômes, systèmes)
#    → Analyse (limites, dérivées, intégrales)
#    → Probabilités (espaces, variables aléatoires)
#
################################################################################




                                                                         bases_raisonnement_mathematique (1) — page 13/13
```
