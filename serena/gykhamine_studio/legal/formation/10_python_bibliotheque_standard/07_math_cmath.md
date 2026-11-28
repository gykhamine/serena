```text
========================================================================================
  BIBLE math & cmath — RÉFÉRENCE EXHAUSTIVE DES FONCTIONS
  LÉGENDE : [m] = math | [cm] = cmath | [s] = scalaire | [c] = complexe
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│ IMPORTS ET PRÉSENTATION
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : math fournit les fonctions mathématiques pour réels (float/int).
                 cmath fournit les mêmes fonctions pour nombres complexes.
                 Les deux sont des modules de la bibliothèque standard Python,
                 implémentés en C, très rapides pour les scalaires.
  POURQUOI     : Calculs mathématiques sans dépendances externes (pas de numpy).
  CONTEXTE     : Scripts légers, calculs scalaires, environnements sans numpy.

 IMPORTS :
   import math                                   Module pour réels
   import cmath                                  Module pour complexes
   from math import pi, e, sqrt, log            Import sélectif
   from cmath import phase, polar, rect          Import sélectif

 DIFFÉRENCES CLÉS math vs cmath :
   math.sqrt(-1)                                 → ValueError (domaine invalide)
   cmath.sqrt(-1)                                → 1j (complexe)
   math.log(-1)                                  → ValueError
   cmath.log(-1)                                 → 3.141592653589793j
   type(math.sqrt(4))                            → float (toujours)
   type(cmath.sqrt(4))                           → complex (toujours)
   math.isnan(float("nan"))                      → True
   math.isinf(float("inf"))                      → True

 COMPATIBILITÉ AVEC NUMPY :
   # math et cmath ne fonctionnent PAS sur des tableaux numpy
   math.sqrt(np.array([4]))                     → TypeError (utiliser np.sqrt)
   # Mais fonctionnent sur des scalaires numpy
   math.sqrt(np.float64(4))                     → 2.0 (OK)
   # Pour les tableaux, toujours utiliser numpy

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [math] Constantes
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Constantes mathématiques prédéfinies de haute précision.
  POURQUOI     : Éviter de taper des approximations, garantir la précision maximale.
  CONTEXTE     : Calculs trigonométriques, probabilités, physique.

 CONSTANTES MATHÉMATIQUES :
   math.pi                                      π = 3.141592653589793
   math.e                                       e = 2.718281828459045
   math.tau                                     τ = 2π = 6.283185307179586
   math.inf                                     +∞ (float("inf"))
   math.nan                                     NaN (float("nan"))
   math.sqrt(2)                                 √2 ≈ 1.4142135623730951
   # Pas de constante φ (nombre d'or), mais facile à calculer :
   phi = (1 + math.sqrt(5)) / 2                 φ ≈ 1.618033988749895

 EXEMPLES     :
   # Conversion degrés ↔ radians
   rad = 180 * math.pi / 180                     → π
   rad = math.radians(180)                       → π (méthode recommandée)
   deg = math.degrees(math.pi)                   → 180.0

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [math] Fonctions d'arrondi et entières
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Arrondi vers entiers, partie entière, modulo et division entière.
  POURQUOI     : Travailler avec des entiers à partir de flottants.
  CONTEXTE     : Calculs financiers, indices, discrétisation.

 ARRONDI :
   math.floor(x)                                 ⌊x⌋ — entier ≤ x (arrondi vers -∞)
   math.floor(3.7)                               → 3
   math.floor(-3.7)                              → -4
   math.ceil(x)                                  ⌈x⌉ — entier ≥ x (arrondi vers +∞)
   math.ceil(3.2)                                → 4
   math.ceil(-3.2)                               → -3


                                                                                           bible_math_cmath — page 1/10

   math.trunc(x)                                 Troncature vers 0 (partie entière)
   math.trunc(3.7)                               → 3
   math.trunc(-3.7)                              → -3
   round(x)                                      Arrondi standard Python (built-in)
   round(3.5)                                    → 4 (banker's rounding)
   round(2.5)                                    → 2 (arrondi vers pair)
   round(3.14159, 2)                             → 3.14
   math.floor(x) vs int(x)                       Différent pour négatifs !
   int(-3.7)                                     → -3 (troncature)
   math.floor(-3.7)                              → -4 (vers -∞)

 ENTIERS :
   math.factorial(n)                             n! — entier exact
   math.factorial(0)                             → 1
   math.factorial(10)                            → 3628800
   math.factorial(100)                           → entier Python exact (grand)
   math.comb(n, k)                               C(n,k) = n!/(k!(n-k)!) — combinaisons
   math.comb(10, 3)                              → 120
   math.comb(10, 0)                              → 1
   math.comb(10, 10)                             → 1
   math.perm(n, k=None)                          P(n,k) = n!/(n-k)! — permutations
   math.perm(5, 3)                               → 60
   math.perm(5)                                  → 120 (= 5!)
   math.gcd(a, b)                                PGCD (plus grand commun diviseur)
   math.gcd(12, 8)                               → 4
   math.gcd(0, 5)                                → 5
   math.gcd(12, 8, 6)                            PGCD de plusieurs entiers (Python 3.9+)
   math.lcm(a, b)                                PPCM (plus petit commun multiple)
   math.lcm(4, 6)                                → 12
   math.lcm(4, 6, 9)                             PPCM de plusieurs (Python 3.9+)
   math.isqrt(n)                                 ⌊√n⌋ — racine carrée entière exacte
   math.isqrt(16)                                → 4
   math.isqrt(17)                                → 4
   math.isqrt(10**20)                            → 10000000000 (grand entier OK)

 ARITHMÉTIQUE FLOTTANTE :
   math.fmod(x, y)                               Modulo flottant (signe de x)
   math.fmod(5.5, 2.2)                           → 1.1
   math.fmod(-5.5, 2.2)                          → -1.1 (différent de %)
   5.5 % 2.2                                     → 1.1000...6 (artefact flottant)
   math.remainder(x, y)                          Reste IEEE 754 (arrondi au plus proche)
   math.remainder(5.5, 2.2)                      → -1.1 (|reste| ≤ y/2)
   math.divmod(x, y)                             (quotient, reste) — non disponible
   # Utiliser divmod() built-in
   divmod(7, 2)                                  → (3, 1)
   math.modf(x)                                  → (partie_fractionnaire, partie_entière)
   math.modf(3.7)                                → (0.7000000000000002, 3.0)
   math.modf(-3.7)                               → (-0.7000000000000002, -3.0)
   frac, entier = math.modf(3.7)
   math.frexp(x)                                 → (mantisse, exposant) où x = m * 2^e
   math.frexp(8.0)                               → (0.5, 4) (0.5 * 2^4 = 8.0)
   math.frexp(1.5)                               → (0.75, 1)
   m, e = math.frexp(x)
   math.ldexp(m, e)                              m * 2^e (inverse de frexp)
   math.ldexp(0.5, 4)                            → 8.0

 EXEMPLES     :
   # Division euclidienne précise
   q = math.floor(7.5 / 2.5)                    → 3
   r = math.fmod(7.5, 2.5)                       → 0.0
   # PGCD et PPCM
   g = math.gcd(48, 36)                          → 12
   l = math.lcm(4, 6)                            → 12

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [math] Puissances, racines et logarithmes
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Fonctions de puissance, racines et logarithmes pour réels.
  POURQUOI     : Calculs courants en science, finance et ingénierie.
  CONTEXTE     : Transformations de données, croissance exponentielle, entropie.

 PUISSANCES ET RACINES :
   math.sqrt(x)                                  √x — racine carrée
   math.sqrt(4)                                  → 2.0
   math.sqrt(2)                                  → 1.4142135623730951


                                                                                            bible_math_cmath — page 2/10

   math.sqrt(0)                                 → 0.0
   math.sqrt(-1)                                → ValueError (utiliser cmath)
   math.pow(x, y)                               x^y — retourne toujours float
   math.pow(2, 10)                              → 1024.0
   math.pow(2, -1)                              → 0.5
   math.pow(2, 0.5)                             → √2
   math.pow(0, 0)                               → 1.0
   x ** y                                       Opérateur puissance Python (peut retourner int)
   pow(x, y)                                    Identique à ** pour flottants
   pow(x, y, mod)                               Puissance modulaire (entiers uniquement)
   pow(2, 10, 1000)                             → 24 (2^10 mod 1000)
   math.cbrt(x)                                 ∛x — racine cubique (Python 3.11+)
   math.cbrt(8)                                 → 2.0
   math.cbrt(-8)                                → -2.0 (supporte les négatifs)
   # Racine n-ième
   x ** (1/n)                                   Racine n-ième (attention aux négatifs)
   math.pow(x, 1/n)                             Identique
   abs(x) ** (1/n) * math.copysign(1, x)        Racine n-ième signée

 EXPONENTIELLES :
   math.exp(x)                                  e^x
   math.exp(0)                                  → 1.0
   math.exp(1)                                  → 2.718281828459045 (= e)
   math.exp(-math.inf)                          → 0.0
   math.exp(math.inf)                           → inf
   math.expm1(x)                                e^x - 1 (précis pour x ≈ 0)
   math.expm1(1e-10)                            → 1.00000000005e-10 (précis)
   math.exp(1e-10) - 1                          → 1.0000000000500001e-10 (moins précis)
   math.exp2(x)                                 2^x (Python 3.11+)
   math.exp2(10)                                → 1024.0

 LOGARITHMES :
   math.log(x)                                  ln(x) — logarithme naturel (base e)
   math.log(math.e)                             → 1.0
   math.log(1)                                  → 0.0
   math.log(0)                                  → ValueError (-inf serait correct)
   math.log(-1)                                 → ValueError (utiliser cmath)
   math.log(x, base)                            log_base(x)
   math.log(8, 2)                               → 3.0
   math.log(1000, 10)                           → 2.9999999999999996 (imprécis)
   math.log10(x)                                log_10(x) — précis (méthode dédiée)
   math.log10(1000)                             → 3.0 (exact)
   math.log10(1)                                → 0.0
   math.log2(x)                                 log_2(x) — précis (méthode dédiée)
   math.log2(8)                                 → 3.0 (exact)
   math.log2(1)                                 → 0.0
   math.log1p(x)                                ln(1+x) — précis pour x ≈ 0
   math.log1p(1e-10)                            → 9.999999999500001e-11 (précis)
   math.log(1 + 1e-10)                          → 1.0000000000000002e-10 (moins précis)
   # Règle : toujours préférer log10 et log2 aux versions log(x, base)
   # Règle : toujours préférer expm1/log1p quand l'argument est proche de 0/1

 EXEMPLES     :
   # Décroissance exponentielle
   def decay(t, t_half): return math.exp(-math.log(2) * t / t_half)
   # Entropie de Shannon (bits)
   def entropy_bit(p): return -math.log2(p) if p > 0 else 0
   # Nombre de chiffres d'un entier
   n_digits = math.floor(math.log10(abs(n))) + 1

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [math] Trigonométrie
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Fonctions trigonométriques directes, inverses et hyperboliques.
  POURQUOI     : Géométrie, signaux, rotations, physique ondulatoire.
  CONTEXTE     : Calculs géométriques, traitement du signal, robotique.

 CONVERSION DEGRÉS / RADIANS :
   math.radians(deg)                            Degrés → radians
   math.radians(180)                            → 3.141592653589793 (= π)
   math.radians(90)                             → 1.5707963267948966 (= π/2)
   math.radians(360)                            → 6.283185307179586 (= 2π)
   math.degrees(rad)                            Radians → degrés
   math.degrees(math.pi)                        → 180.0
   math.degrees(math.pi / 4)                    → 45.0


                                                                                          bible_math_cmath — page 3/10

   math.degrees(2 * math.pi)                    → 360.0

 FONCTIONS TRIGONOMÉTRIQUES DIRECTES (angle en radians) :
   math.sin(x)                                  Sinus
   math.sin(0)                                  → 0.0
   math.sin(math.pi / 2)                        → 1.0
   math.sin(math.pi)                            → 1.2246467991473532e-16 (≈ 0)
   math.cos(x)                                  Cosinus
   math.cos(0)                                  → 1.0
   math.cos(math.pi)                            → -1.0
   math.cos(math.pi / 2)                        → 6.123233995736766e-17 (≈ 0)
   math.tan(x)                                  Tangente
   math.tan(0)                                  → 0.0
   math.tan(math.pi / 4)                        → 0.9999999999999999 (≈ 1)
   math.tan(math.pi / 2)                        → 1.633123935319537e+16 (≈ ∞)

 FONCTIONS TRIGONOMÉTRIQUES INVERSES :
   math.asin(x)                                 Arcsin, x ∈ [-1, 1] → [-π/2, π/2]
   math.asin(1)                                 → 1.5707963267948966 (= π/2)
   math.asin(0)                                 → 0.0
   math.asin(2)                                 → ValueError
   math.acos(x)                                 Arccos, x ∈ [-1, 1] → [0, π]
   math.acos(1)                                 → 0.0
   math.acos(-1)                                → 3.141592653589793 (= π)
   math.atan(x)                                 Arctan, x ∈ ℝ → (-π/2, π/2)
   math.atan(1)                                 → 0.7853981633974483 (= π/4)
   math.atan(math.inf)                          → 1.5707963267948966 (= π/2)
   math.atan2(y, x)                             Arctan2 → (-π, π] (angle du vecteur)
   math.atan2(1, 1)                             → 0.785... (π/4, quadrant 1)
   math.atan2(1, -1)                            → 2.356... (3π/4, quadrant 2)
   math.atan2(-1, -1)                           → -2.356... (-3π/4, quadrant 3)
   math.atan2(0, -1)                            → 3.141592653589793 (= π)
   math.atan2(0, 0)                             → 0.0
   # atan2 est préférable à atan(y/x) : gère les quadrants et la division par 0

 FONCTIONS HYPERBOLIQUES :
   math.sinh(x)                                 Sinus hyperbolique (e^x - e^-x) / 2
   math.sinh(0)                                 → 0.0
   math.sinh(1)                                 → 1.1752011936438014
   math.cosh(x)                                 Cosinus hyperbolique (e^x + e^-x) / 2
   math.cosh(0)                                 → 1.0
   math.cosh(1)                                 → 1.5430806348152417
   math.tanh(x)                                 Tangente hyperbolique
   math.tanh(0)                                 → 0.0
   math.tanh(1)                                 → 0.7615941559557649
   math.tanh(math.inf)                          → 1.0
   math.tanh(-math.inf)                         → -1.0
   math.asinh(x)                                Arcsinh, x ∈ ℝ
   math.acosh(x)                                Arccosh, x ≥ 1
   math.acosh(1)                                → 0.0
   math.atanh(x)                                Arctanh, x ∈ (-1, 1)
   math.atanh(0)                                → 0.0

 IDENTITÉS UTILES :
   # sin²(x) + cos²(x) = 1
   math.sin(x)**2 + math.cos(x)**2              ≈ 1.0
   # cosh²(x) - sinh²(x) = 1
   math.cosh(x)**2 - math.sinh(x)**2            ≈ 1.0
   # tanh(x) = sinh(x) / cosh(x)

 EXEMPLES     :
   # Distance entre deux points GPS (formule haversine simplifiée)
   def haversine(lat1, lon1, lat2, lon2):
       R = 6371 # km
       dlat = math.radians(lat2 - lat1)
       dlon = math.radians(lon2 - lon1)
       a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * \
           math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
       return 2 * R * math.asin(math.sqrt(a))
   # Angle d'un vecteur 2D
   angle_deg = math.degrees(math.atan2(y, x))

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [math] Fonctions spéciales et avancées
└────────────────────────────────────────────────────────────────────────────────────┘


                                                                                         bible_math_cmath — page 4/10

 DESCRIPTION   : Fonctions d'erreur, gamma, et autres fonctions mathématiques avancées.
 POURQUOI      : Statistiques, combinatoires, physique théorique.
 CONTEXTE      : Probabilités, distributions, intégrales spéciales.

 FONCTIONS D'ERREUR :
   math.erf(x)                                  Fonction d'erreur erf(x)
   math.erf(0)                                  → 0.0
   math.erf(1)                                  → 0.8427007929497149
   math.erf(math.inf)                           → 1.0
   math.erfc(x)                                 Complémentaire erfc(x) = 1 - erf(x)
   math.erfc(0)                                 → 1.0
   math.erfc(1)                                 → 0.15729920705028513
   math.erfc(math.inf)                          → 0.0
   # erf et erfc sont complémentaires : erf(x) + erfc(x) = 1
   # CDF normale : Φ(x) = (1 + erf(x / sqrt(2))) / 2
   def norm_cdf(x): return (1 + math.erf(x / math.sqrt(2))) / 2

 FONCTION GAMMA :
   math.gamma(x)                                 Γ(x) — généralisée factorielle
   math.gamma(1)                                 → 1.0
   math.gamma(2)                                 → 1.0 (Γ(2) = 1! = 1)
   math.gamma(5)                                 → 24.0 (Γ(5) = 4! = 24)
   math.gamma(0.5)                               → 1.7724538509055159 (= √π)
   math.gamma(n+1)                               = n! pour entiers ≥ 0
   math.lgamma(x)                                ln(|Γ(x)|) — évite l'overflow
   math.lgamma(1000)                             → 5905.220423209... (Γ(1000) énorme)

 FONCTIONS DIVERSES :
   math.hypot(x, y)                              √(x² + y²) — hypoténuse
   math.hypot(3, 4)                              → 5.0
   math.hypot(x, y, z)                           √(x² + y² + z²) (Python 3.8+)
   math.hypot(*coords)                           Norme euclidienne N-D
   math.hypot(1, 1, 1)                           → 1.7320508075688772 (= √3)
   math.dist(p, q)                               Distance euclidienne entre points
   math.dist([1,2,3], [4,5,6])                   → 5.196152422706632 (= √27)
   math.dist((0,0), (3,4))                       → 5.0
   math.prod(iterable)                           Produit des éléments (Python 3.8+)
   math.prod([1, 2, 3, 4, 5])                    → 120 (= 5!)
   math.prod([1.5, 2.5, 3.5])                    → 13.125
   math.prod(range(1, 6))                        → 120
   math.prod([])                                 → 1 (élément neutre)
   math.prod(iterable, start=1)                  Avec valeur initiale
   math.fsum(iterable)                           Somme précise (évite l'erreur flottante)
   math.fsum([0.1, 0.1, 0.1, 0.1, 0.1,
              0.1, 0.1, 0.1, 0.1, 0.1])         → 1.0 (exact !)
   sum([0.1]*10)                                 → 0.9999999999999999   (imprécis)
   math.fsum([1e100, 1, -1e100])                 → 1.0 (exact)
   sum([1e100, 1, -1e100])                       → 0.0 (perd le 1 !)

 EXEMPLES     :
   # Probabilité cumulée normale
   x = 1.96
   p = (1 + math.erf(x / math.sqrt(2))) / 2   → ≈ 0.975
   # Log-vraisemblance via lgamma (évite l'overflow)
   log_binom = math.lgamma(n+1) - math.lgamma(k+1) - math.lgamma(n-k+1)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [math] Tests et propriétés des flottants
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Vérification des cas particuliers et manipulation des flottants IEEE 754.
  POURQUOI     : Débogage, gestion des cas limites, calcul numérique robuste.
  CONTEXTE     : Validation de données, algorithmes numériques, gestion d'erreurs.

 TESTS :
   math.isnan(x)                                 Vrai si x est NaN (Not a Number)
   math.isnan(float("nan"))                      → True
   math.isnan(0.0)                               → False
   math.isnan(math.nan)                          → True
   math.isinf(x)                                 Vrai si x est infini (±∞)
   math.isinf(float("inf"))                      → True
   math.isinf(-float("inf"))                     → True
   math.isinf(1e308 * 10)                        → True (overflow → inf)
   math.isinf(0.0)                               → False
   math.isfinite(x)                              Vrai si x est fini (ni NaN ni inf)
   math.isfinite(1.0)                            → True


                                                                                            bible_math_cmath — page 5/10

   math.isfinite(math.nan)                      → False
   math.isfinite(math.inf)                      → False
   math.isclose(a, b)                           Vrai si a ≈ b (comparaison floue)
   math.isclose(0.1 + 0.2, 0.3)                → True (!)
   0.1 + 0.2 == 0.3                             → False (!)
   math.isclose(a, b, rel_tol=1e-9)            Tolérance relative (défaut 1e-9)
   math.isclose(a, b, abs_tol=0.0)             Tolérance absolue (défaut 0.0)
   math.isclose(a, b, rel_tol=1e-5, abs_tol=1e-8)
   # Formule : |a-b| ≤ max(rel_tol * max(|a|,|b|), abs_tol)
   # Attention : math.isclose(0.0, 0.0, rel_tol=1e-9) → True
   # Attention : math.isclose(0.0, 1e-10, rel_tol=1e-9) → False (utiliser abs_tol)
   math.isclose(0.0, 1e-10, abs_tol=1e-9)      → True

 MANIPULATION DES FLOTTANTS :
   math.copysign(x, y)                          |x| avec le signe de y
   math.copysign(3, -2)                         → -3.0
   math.copysign(-3, 2)                         → 3.0
   math.copysign(1, -0.0)                       → -1.0 (signe de -0)
   math.copysign(1, 0.0)                        → 1.0
   math.fabs(x)                                 |x| en float (abs() peut retourner int)
   math.fabs(-3)                                → 3.0 (float)
   abs(-3)                                      → 3    (int)
   math.fabs(-3.5)                              → 3.5
   math.nextafter(x, y)                         Prochain flottant vers y (Python 3.9+)
   math.nextafter(0.0, 1.0)                     → 5e-324 (plus petit positif)
   math.nextafter(1.0, 2.0)                     → 1.0000000000000002
   math.nextafter(1.0, 0.0)                     → 0.9999999999999998
   math.ulp(x)                                  Unit in the Last Place (Python 3.9+)
   math.ulp(1.0)                                → 2.220446049250313e-16
   math.ulp(0.0)                                → 5e-324

 CAS SPÉCIAUX (IEEE 754) :
   float("inf")                                 +∞
   float("-inf")                                -∞
   float("nan")                                 NaN
   float("inf") + 1                             → inf
   float("inf") - float("inf")                  → nan
   float("nan") == float("nan")                 → False (NaN ≠ NaN !)
   math.isnan(float("nan"))                     → True   (test correct)
   1.0 / 0.0                                    → ZeroDivisionError
   math.log(0)                                  → ValueError
   math.sqrt(-1)                                → ValueError

 EXEMPLES     :
   # Comparaison sûre de flottants
   def proche(a, b, tol=1e-9):
       return math.isclose(a, b, rel_tol=tol)
   # Valeur absolue signée
   def signe(x): return math.copysign(1, x)
   # Vérification robuste
   if math.isfinite(x) and x > 0:
       result = math.log(x)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [math] Récapitulatif complet de toutes les fonctions
└────────────────────────────────────────────────────────────────────────────────────┘

 ── CONSTANTES ────────────────────────────────────────────────────────────────────
 math.pi      math.e       math.tau     math.inf     math.nan

 ── ARRONDI ET ENTIERS ────────────────────────────────────────────────────────────
 math.floor(x)            math.ceil(x)             math.trunc(x)
 math.factorial(n)        math.comb(n, k)           math.perm(n, k)
 math.gcd(a, b, ...)      math.lcm(a, b, ...)      math.isqrt(n)
 math.fmod(x, y)          math.remainder(x, y)      math.modf(x)
 math.frexp(x)            math.ldexp(m, e)

 ── PUISSANCES ET LOGARITHMES ─────────────────────────────────────────────────────
 math.sqrt(x)             math.cbrt(x) [3.11+]      math.pow(x, y)
 math.exp(x)              math.expm1(x)              math.exp2(x) [3.11+]
 math.log(x)              math.log(x, base)          math.log10(x)
 math.log2(x)             math.log1p(x)

 ── TRIGONOMÉTRIE ─────────────────────────────────────────────────────────────────
 math.sin(x)              math.cos(x)               math.tan(x)


                                                                                          bible_math_cmath — page 6/10

 math.asin(x)             math.acos(x)               math.atan(x)
 math.atan2(y, x)         math.hypot(*coords)         math.dist(p, q)
 math.degrees(x)          math.radians(x)

 ── HYPERBOLIQUES ─────────────────────────────────────────────────────────────────
 math.sinh(x)             math.cosh(x)              math.tanh(x)
 math.asinh(x)            math.acosh(x)             math.atanh(x)

 ── FONCTIONS SPÉCIALES ───────────────────────────────────────────────────────────
 math.erf(x)              math.erfc(x)
 math.gamma(x)            math.lgamma(x)
 math.fsum(iterable)      math.prod(iterable)

 ── TESTS ET MANIPULATION FLOTTANTS ──────────────────────────────────────────────
 math.isnan(x)            math.isinf(x)             math.isfinite(x)
 math.isclose(a, b)       math.fabs(x)              math.copysign(x, y)
 math.nextafter(x, y)     math.ulp(x)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [cmath] Constantes complexes
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Constantes du module cmath (identiques à math mais contexte complexe).
  POURQUOI     : Cohérence avec les calculs complexes.
  CONTEXTE     : Traitement du signal, physique quantique, électronique.

 CONSTANTES :
   cmath.pi                                     π = 3.141592653589793
   cmath.e                                      e = 2.718281828459045
   cmath.tau                                    τ = 2π = 6.283185307179586
   cmath.inf                                    +∞ réel
   cmath.nan                                    NaN réel
   cmath.infj                                   +∞ imaginaire pur (0+infj)
   cmath.nanj                                   NaN imaginaire pur (0+nanj)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [cmath] Représentation des complexes
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Représentation cartésienne et polaire des nombres complexes.
  POURQUOI     : Travailler avec deux représentations selon le contexte.
  CONTEXTE     : Électronique (impédance), signal (spectre), géométrie.

 NOMBRES COMPLEXES EN PYTHON :
   z = 3 + 4j                                   Notation littérale
   z = complex(3, 4)                            Constructeur
   z = complex(3)                               → (3+0j)
   z = complex("3+4j")                          Depuis une chaîne
   z.real                                       Partie réelle → 3.0
   z.imag                                       Partie imaginaire → 4.0
   z.conjugate()                                Conjugué → (3-4j)
   abs(z)                                       Module |z| = √(3²+4²) = 5.0
   # Représentation cartésienne : z = x + jy
   # Représentation polaire    : z = r * e^(jθ) = r * (cos θ + j sin θ)

 CONVERSION POLAIRE / CARTÉSIENNE :
   cmath.phase(z)                               Argument (angle) θ ∈ (-π, π]
   cmath.phase(1+0j)                            → 0.0
   cmath.phase(0+1j)                            → 1.5707963267948966 (= π/2)
   cmath.phase(-1+0j)                           → 3.141592653589793   (= π)
   cmath.phase(0-1j)                            → -1.5707963267948966 (= -π/2)
   cmath.phase(1+1j)                            → 0.7853981633974483 (= π/4)
   abs(z)                                       Module r = |z| = √(x²+y²)
   abs(3+4j)                                    → 5.0
   cmath.polar(z)                               → (module, phase) = (r, θ)
   cmath.polar(3+4j)                            → (5.0, 0.9272952180016122)
   r, theta = cmath.polar(z)
   cmath.rect(r, phi)                           r * e^(jφ) = r*cos(φ) + j*r*sin(φ)
   cmath.rect(5, cmath.phase(3+4j))             → (3+4j) environ
   cmath.rect(1, 0)                             → (1+0j)
   cmath.rect(1, cmath.pi/2)                    → (0+1j) environ
   cmath.rect(1, cmath.pi)                      → (-1+0j) environ
   cmath.rect(0, 0)                             → 0j

 EXEMPLES     :
   z = 3 + 4j
   r, theta = cmath.polar(z)                    r=5.0, theta≈0.927


                                                                                         bible_math_cmath — page 7/10

   z_back = cmath.rect(r, theta)                 → (3+4j)
   # Rotation d'un point 2D de 90°
   point = 3 + 4j
   rotated = point * cmath.rect(1, cmath.pi/2)   → (−4+3j) environ

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [cmath] Fonctions élémentaires complexes
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Racines, exponentielle, logarithme et puissances pour complexes.
  POURQUOI     : Les fonctions réelles sont insuffisantes pour les domaines complexes.
  CONTEXTE     : Signal, contrôle, physique quantique, algèbre.

 RACINE ET PUISSANCE :
   cmath.sqrt(z)                                Racine carrée complexe
   cmath.sqrt(-1)                               → 1j
   cmath.sqrt(-4)                               → 2j
   cmath.sqrt(0)                                → 0j
   cmath.sqrt(4)                                → (2+0j)
   cmath.sqrt(3+4j)                             → (2+1j) environ
   # Toutes les racines n-ièmes d'un complexe :
   # z^(1/n) donne une racine, les n racines sont : r^(1/n) * e^(j*(θ+2kπ)/n)
   # Puissance complexe
   (1+1j) ** 2                                  → 2j (opérateur Python)
   cmath.exp(1j * cmath.pi)                     → (-1+0j) — formule d'Euler !!

 EXPONENTIELLE ET LOGARITHME :
   cmath.exp(z)                                 e^z
   cmath.exp(0)                                 → (1+0j)
   cmath.exp(1j * cmath.pi / 2)                 → (0+1j) (e^(jπ/2) = j)
   cmath.exp(1j * cmath.pi)                     → (-1+1.2e-16j) (≈ -1, formule Euler)
   cmath.exp(1j * 2 * cmath.pi)                 → (1+0j) (périodicité)
   cmath.log(z)                                 ln(z) — logarithme naturel complexe
   cmath.log(-1)                                → 3.141592653589793j (= jπ)
   cmath.log(1j)                                → 1.5707963267948966j (= jπ/2)
   cmath.log(0)                                 → ValueError
   cmath.log(z, base)                           log_base(z)
   cmath.log10(z)                               log₁₀(z) complexe
   cmath.log(z) == math.log(abs(z)) + 1j * cmath.phase(z)    # Identité fondamentale
   # ln(z) = ln|z| + j*arg(z)

 EXEMPLES     :
   # Formule d'Euler : e^(jπ) + 1 = 0
   euler = cmath.exp(1j * cmath.pi) + 1
   print(abs(euler) < 1e-15)                     → True
   # Logarithme complexe
   cmath.log(complex(-1, 0))                     → 3.14159...j (= jπ)
   cmath.log(complex(-1, 1e-20))                 → petit positive + jπ

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [cmath] Trigonométrie complexe
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Fonctions trigonométriques et hyperboliques pour complexes.
  POURQUOI     : Les relations entre trig. et hyperbolique deviennent transparentes.
  CONTEXTE     : Physique mathématique, traitement du signal, théorie des réseaux.

 TRIGONOMÉTRIE :
   cmath.sin(z)                                  sin(z) complexe
   cmath.sin(0)                                  → 0j
   cmath.sin(cmath.pi/2)                         → (1+0j)
   cmath.sin(1j)                                 → 1.1752011936438014j (= j*sinh(1))
   cmath.cos(z)                                  cos(z) complexe
   cmath.cos(0)                                  → (1+0j)
   cmath.cos(1j)                                 → (1.5430806348152417+0j) (= cosh(1))
   cmath.tan(z)                                  tan(z) complexe
   cmath.asin(z)                                 arcsin complexe → valeur principale
   cmath.asin(2)                                 → (1.5707963...-1.3169578...j)
   cmath.acos(z)                                 arccos complexe → valeur principale
   cmath.atan(z)                                 arctan complexe → valeur principale

 HYPERBOLIQUES :
   cmath.sinh(z)                                 sinh(z) complexe
   cmath.sinh(1j * cmath.pi / 2)                 → (0+1j) (= j*sin(π/2) = j)
   cmath.cosh(z)                                 cosh(z) complexe
   cmath.cosh(1j * cmath.pi)                     → (-1+0j) (= cos(π) = -1)
   cmath.tanh(z)                                 tanh(z) complexe


                                                                                         bible_math_cmath — page 8/10

   cmath.asinh(z)                                arcsinh complexe
   cmath.acosh(z)                                arccosh complexe
   cmath.atanh(z)                                arctanh complexe

 RELATIONS FONDAMENTALES trig ↔ hyperbolique :
   # sin(jx) = j*sinh(x)
   cmath.sin(1j * x) ≈ 1j * math.sinh(x)
   # cos(jx) = cosh(x)
   cmath.cos(1j * x) ≈ math.cosh(x)
   # sinh(jx) = j*sin(x)
   cmath.sinh(1j * x) ≈ 1j * math.sin(x)
   # cosh(jx) = cos(x)
   cmath.cosh(1j * x) ≈ math.cos(x)
   # Formule d'Euler : e^(jx) = cos(x) + j*sin(x)
   cmath.exp(1j * x) ≈ math.cos(x) + 1j * math.sin(x)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [cmath] Tests et propriétés des complexes
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Vérification des cas particuliers pour les complexes.
  POURQUOI     : Robustesse numérique avec des nombres complexes.
  CONTEXTE     : Calcul scientifique, traitement du signal.

 TESTS :
   cmath.isnan(z)                               Vrai si z.real ou z.imag est NaN
   cmath.isnan(complex(float("nan"), 0))        → True
   cmath.isnan(complex(0, float("nan")))        → True
   cmath.isnan(1+2j)                            → False
   cmath.isinf(z)                               Vrai si z.real ou z.imag est infini
   cmath.isinf(complex(float("inf"), 0))        → True
   cmath.isinf(complex(0, float("inf")))        → True
   cmath.isinf(1+2j)                            → False
   cmath.isfinite(z)                            Vrai si z.real et z.imag sont finis
   cmath.isfinite(1+2j)                         → True
   cmath.isfinite(complex(float("inf"), 1))     → False
   cmath.isclose(a, b)                          Vrai si a ≈ b (complexes)
   cmath.isclose(1+2j, 1.0000001+2j, rel_tol=1e-6)   → True
   cmath.isclose(a, b, rel_tol=1e-9)           Tolérance relative (défaut)
   cmath.isclose(a, b, abs_tol=0.0)            Tolérance absolue

 ── RÉCAPITULATIF COMPLET DE CMATH ────────────────────────────────────────────────
 # Constantes
 cmath.pi     cmath.e   cmath.tau    cmath.inf    cmath.nan
 cmath.infj cmath.nanj

 # Représentation polaire
 cmath.phase(z)         cmath.polar(z)          cmath.rect(r, phi)

 # Puissances et logarithmes
 cmath.sqrt(z)          cmath.exp(z)            cmath.log(z)
 cmath.log(z, base)     cmath.log10(z)

 # Trigonométrie
 cmath.sin(z)           cmath.cos(z)            cmath.tan(z)
 cmath.asin(z)          cmath.acos(z)           cmath.atan(z)

 # Hyperboliques
 cmath.sinh(z)          cmath.cosh(z)           cmath.tanh(z)
 cmath.asinh(z)         cmath.acosh(z)          cmath.atanh(z)

 # Tests
 cmath.isnan(z)         cmath.isinf(z)          cmath.isfinite(z)
 cmath.isclose(a, b)

========================================================================================
  COMPARATIF math vs cmath vs numpy
========================================================================================

 FONCTION       math (réel)          cmath (complexe)       numpy (tableau)
 ─────────────────────────────────────────────────────────────────────────────────
 Racine         math.sqrt(x)         cmath.sqrt(z)          np.sqrt(arr)
 Exponentielle math.exp(x)           cmath.exp(z)           np.exp(arr)
 Logarithme     math.log(x)          cmath.log(z)           np.log(arr)
 Log base 10    math.log10(x)        cmath.log10(z)         np.log10(arr)
 Log base 2     math.log2(x)         — (log(z,2))           np.log2(arr)


                                                                                           bible_math_cmath — page 9/10

 Sin / Cos       math.sin/cos(x)      cmath.sin/cos(z)      np.sin/cos(arr)
 Atan2           math.atan2(y, x)     — (utiliser phase)    np.arctan2(y, x)
 Module          abs(x)               abs(z)                np.abs(arr)
 Phase           — (math.atan2)       cmath.phase(z)        np.angle(arr)
 Polaire         — (hypot + atan2)    cmath.polar(z)        np.abs, np.angle
 FFT             —                    —                     np.fft.fft(arr)
 Isnan           math.isnan(x)        cmath.isnan(z)        np.isnan(arr)
 Isinf           math.isinf(x)        cmath.isinf(z)        np.isinf(arr)
 Isclose         math.isclose(a, b)   cmath.isclose(a, b)   np.isclose(a, b)
 Arrondi bas     math.floor(x)        — (x.real, x.imag)    np.floor(arr)
 Arrondi haut    math.ceil(x)         —                     np.ceil(arr)
 Entier sqrt     math.isqrt(n)        —                     —
 Factorielle     math.factorial(n)    —                     — (scipy.special.factorial)
 Gamma           math.gamma(x)        —                     scipy.special.gamma(arr)
 Erf             math.erf(x)          —                     scipy.special.erf(arr)
 Somme précise   math.fsum(iter)      —                     —
 Produit         math.prod(iter)      —                     np.prod(arr)
 Distance        math.dist(p, q)      —                     np.linalg.norm(p-q)
 Hypot           math.hypot(*args)    —                     np.hypot(x, y)

 ── QUAND UTILISER QUOI ────────────────────────────────────────────────────────────
 math       → Calcul scalaire sur réels, sans numpy. Léger, rapide, standard.
 cmath      → Calcul scalaire sur complexes. Indispensable pour physique, signal.
 numpy      → Calculs vectorisés sur tableaux. ML, data science, traitement de signal.
 scipy      → Fonctions avancées (gamma, erf, Bessel...) sur tableaux.

 ── PIÈGES COURANTS ───────────────────────────────────────────────────────────────
 math.sqrt(-1)          → ValueError, pas une solution silencieuse
 0.1 + 0.2 == 0.3       → False ! Utiliser math.isclose()
 sum([0.1]*10) == 1.0   → False ! Utiliser math.fsum()
 int(-3.7)              → -3 (troncature), math.floor(-3.7) → -4 (vers -∞)
 math.log(0)            → ValueError, pas -inf
 float("nan") == float("nan") → False ! Utiliser math.isnan()
 math.factorial(n)      → entier Python arbitrairement grand (pas d'overflow)
 math.gcd(-12, 8)       → 4 (accepte les négatifs, résultat toujours positif)
 math.pow(x, y)         → float toujours, x**y peut retourner int
 cmath.sqrt(4)          → (2+0j), pas 2 (toujours complexe)
 cmath.log(z)           → valeur principale, partie imag ∈ (-π, π]
 math.atan2(y, x)       → toujours préférer à math.atan(y/x) (gère x=0)

========================================================================================




                                                                                           bible_math_cmath — page 10/10
```
