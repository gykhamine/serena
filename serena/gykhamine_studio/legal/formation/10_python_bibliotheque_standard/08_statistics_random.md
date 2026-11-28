```text
========================================================================================
  BIBLE statistics & random — RÉFÉRENCE EXHAUSTIVE DES FONCTIONS
  LÉGENDE : [st] = statistics | [r] = random | [s] = scalaire | [it] = itérable
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  IMPORTS ET PRÉSENTATION
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : statistics fournit des calculs statistiques descriptifs sur données
                 Python pures (listes, tuples, iterables). random fournit des
                 générateurs de nombres pseudo-aléatoires et des distributions.
                 Les deux modules font partie de la bibliothèque standard Python.
  POURQUOI     : Statistiques légères sans numpy, génération de données de test,
                 simulations, jeux, cryptographie (secrets).
  CONTEXTE     : Scripts légers, pédagogie, tests, simulations Monte-Carlo simples.

  IMPORTS :
    import statistics                            Module statistiques descriptives
    import random                                Module nombres aléatoires (PRNG)
    import secrets                               Module cryptographiquement sûr
    from statistics import mean, stdev, median  Import sélectif
    from random import randint, choice, shuffle Import sélectif

  COMPARAISON statistics vs numpy vs scipy.stats :
    statistics    → scalaires Python, bibliothèque standard, exact (Fraction/Decimal)
    numpy         → tableaux, vectorisé, float64, très rapide
    scipy.stats   → distributions, tests, statistiques avancées
    # statistics.mean([0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1])
    # → 0.1 exact si entrée Fraction, sinon float

  COMPARAISON random vs numpy.random vs secrets :
    random        → PRNG Mersenne Twister, reproductible avec seed, usage général
    numpy.random  → PRNG vectorisé, tableaux, ML/science des données
    secrets       → CSPRNG (cryptographiquement sûr), mots de passe, tokens

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [statistics]  Mesures de tendance centrale
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Calcule les valeurs représentatives d'un ensemble de données.
  POURQUOI     : Résumer un jeu de données par une valeur typique.
  CONTEXTE     : Analyse de données, rapports, comparaisons.

  MOYENNE :
    statistics.mean(data)                        Moyenne arithmétique
    statistics.mean([1, 2, 3, 4, 5])            → 3
    statistics.mean([0.1, 0.2, 0.3])            → 0.2
    statistics.mean(range(1, 6))                 → 3  (accepte tout itérable)
    statistics.mean([])                          → StatisticsError (vide interdit)
    statistics.mean(data)                        Retourne float ou Fraction/Decimal si entrée
    from fractions import Fraction
    statistics.mean([Fraction(1,3), Fraction(2,3)])   → Fraction(1, 2) exact !
    from decimal import Decimal
    statistics.mean([Decimal("0.1"), Decimal("0.2")]) → Decimal("0.15") exact !
    statistics.fmean(data)                       Moyenne flottante rapide (Python 3.8+)
    statistics.fmean([1, 2, 3, 4, 5])           → 3.0  (toujours float)
    statistics.fmean(range(1, 6))               → 3.0
    statistics.fmean(data, weights)              Moyenne pondérée (Python 3.11+)
    statistics.fmean([1,2,3], [1,2,1])          → 2.0  ((1+4+3)/4)
    statistics.geometric_mean(data)              Moyenne géométrique (Python 3.8+)
    statistics.geometric_mean([1, 2, 4, 8])     → 2.8284...  (= 2^(7/4))
    statistics.geometric_mean([4, 36])           → 12.0  (= √(4*36))
    statistics.geometric_mean([0, 1, 2])        → 0.0  (si zéro, résultat = 0)
    statistics.geometric_mean([])               → StatisticsError
    statistics.harmonic_mean(data)               Moyenne harmonique (Python 3.6+)
    statistics.harmonic_mean([40, 60])           → 48.0  (vitesse moy. aller-retour)
    statistics.harmonic_mean([1, 2, 4])         → 1.7142857142857142
    statistics.harmonic_mean(data, weights)      Pondérée (Python 3.10+)
    statistics.harmonic_mean([1,2,3], [1,2,1])

  MÉDIANE :
    statistics.median(data)                      Médiane (interpole si paire)
    statistics.median([1, 3, 5])                → 3
    statistics.median([1, 3, 5, 7])             → 4.0  (= (3+5)/2)
    statistics.median([1, 3, 5, 7, 9])          → 5
    statistics.median([])                        → StatisticsError
    statistics.median_low(data)                  Médiane basse (valeur réelle ≤ médiane)
    statistics.median_low([1, 3, 5, 7])         → 3   (valeur du bas)
    statistics.median_high(data)                 Médiane haute (valeur réelle ≥ médiane)
    statistics.median_high([1, 3, 5, 7])        → 5   (valeur du haut)
    statistics.median_grouped(data, interval=1) Médiane interpolée (données groupées)
    statistics.median_grouped([52, 52, 53, 54]) → 52.5
    statistics.median_grouped([1, 2, 2, 3, 4], interval=2) → 2.0

  MODE :
    statistics.mode(data)                        Mode (valeur la plus fréquente)
    statistics.mode([1, 1, 2, 3, 3, 3, 4])     → 3
    statistics.mode(["rouge","bleu","rouge"])   → "rouge"
    statistics.mode([1, 2, 3])                  → 1  (premier rencontré si ex-aequo)
    statistics.mode([])                          → StatisticsError
    statistics.multimode(data)                   Tous les modes (Python 3.8+)
    statistics.multimode([1, 1, 2, 2, 3])       → [1, 2]  (liste de tous les modes)
    statistics.multimode([1, 2, 3])             → [1, 2, 3]  (tous uniques)
    statistics.multimode([])                     → []  (liste vide, pas d'erreur)
    statistics.multimode("aababcc")             → ["a", "b"]

  EXEMPLES     :
    data = [2, 4, 4, 4, 5, 5, 7, 9]
    statistics.mean(data)                        → 5.0
    statistics.median(data)                      → 4.5
    statistics.mode(data)                        → 4
    statistics.geometric_mean(data)              → 4.7287...

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [statistics]  Mesures de dispersion
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Calcule la variabilité et l'étalement des données.
  POURQUOI     : La tendance centrale seule est insuffisante sans mesure de dispersion.
  CONTEXTE     : Contrôle qualité, finance (volatilité), sciences.

  VARIANCE ET ÉCART-TYPE :
    statistics.variance(data)                    Variance d'échantillon (divise par n-1)
    statistics.variance([2, 4, 4, 4, 5, 5, 7, 9])  → 4.571428571428571
    statistics.variance(data, xbar=None)         xbar = moyenne précalculée (performance)
    statistics.variance(data, xbar=statistics.mean(data))
    statistics.variance([1, 2, 3])              → 1.0
    statistics.variance([1])                    → StatisticsError (n≥2 requis)
    statistics.variance([])                     → StatisticsError
    statistics.pvariance(data)                   Variance de population (divise par n)
    statistics.pvariance([2, 4, 4, 4, 5, 5, 7, 9])  → 4.0
    statistics.pvariance([1, 2, 3])             → 0.6666666666666666
    statistics.pvariance(data, mu=None)          mu = moyenne de la population
    statistics.pvariance([1])                   → 0.0  (variance d'une population = 0)
    statistics.stdev(data)                       Écart-type d'échantillon (= √variance)
    statistics.stdev([2, 4, 4, 4, 5, 5, 7, 9]) → 2.138089935
    statistics.stdev(data, xbar=None)            xbar précalculée
    statistics.pstdev(data)                      Écart-type de population
    statistics.pstdev([2, 4, 4, 4, 5, 5, 7, 9]) → 2.0
    # variance vs pvariance : utiliser variance pour des échantillons
    # (estimateur non-biaisé), pvariance pour la population entière

  QUANTILES :
    statistics.quantiles(data, n=4)             Découpe en n intervalles égaux
    statistics.quantiles([1,2,3,4,5,6,7,8,9], n=4)  → [2.5, 5.0, 7.5]  (quartiles)
    statistics.quantiles(data, n=10)            → 9 déciles
    statistics.quantiles(data, n=100)           → 99 percentiles
    statistics.quantiles(data, n=4, method="inclusive")   Méthode inclusive
    statistics.quantiles(data, n=4, method="exclusive")   Méthode exclusive (défaut)
    # method="exclusive" : interpolation entre les points (Hyndman & Fan type 6)
    # method="inclusive" : utilise les valeurs réelles des extrêmes
    q1, q2, q3 = statistics.quantiles(data, n=4)
    iqr = q3 - q1                               Écart interquartile

  COVARIANCE ET CORRÉLATION (Python 3.10+) :
    statistics.covariance(x, y)                 Covariance (échantillon, n-1)
    statistics.covariance([1,2,3], [4,5,6])    → 1.0
    statistics.covariance([1,2,3], [6,5,4])    → -1.0
    statistics.covariance(x, y)                 Longueurs doivent être égales
    statistics.correlation(x, y)               Corrélation de Pearson [-1, 1]
    statistics.correlation([1,2,3], [4,5,6])   → 1.0  (parfaitement corrélés)
    statistics.correlation([1,2,3], [6,5,4])   → -1.0 (parfaitement anti-corrélés)
    statistics.correlation([1,2,3], [1,3,2])   → 0.5
    statistics.correlation(x, y, method="linear")   Pearson (défaut)
    statistics.correlation(x, y, method="ranked")   Spearman (Python 3.12+)
    statistics.linear_regression(x, y)         Régression linéaire (Python 3.10+)
    res = statistics.linear_regression([1,2,3], [4,5,6])
    res.slope                                   → 1.0  (pente)
    res.intercept                               → 3.0  (ordonnée à l'origine)
    statistics.linear_regression(x, y, proportional=True)  Force intercept=0 (Python 3.11+)

  EXEMPLES     :
    data = [2, 4, 4, 4, 5, 5, 7, 9]
    print(f"Var éch: {statistics.variance(data):.3f}")    → 4.571
    print(f"Var pop: {statistics.pvariance(data):.3f}")   → 4.000
    print(f"σ éch:   {statistics.stdev(data):.3f}")       → 2.138
    print(f"σ pop:   {statistics.pstdev(data):.3f}")      → 2.000
    q1, q2, q3 = statistics.quantiles(data, n=4)
    print(f"Q1={q1}, médiane={q2}, Q3={q3}")

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [statistics]  Distributions (Python 3.8+)
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Classes de distributions statistiques pour calculs de probabilités.
  POURQUOI     : Calculer PDF, CDF, quantiles sans scipy ni numpy.
  CONTEXTE     : Modélisation, tests statistiques simples, pédagogie.

  DISTRIBUTION NORMALE :
    from statistics import NormalDist
    nd = NormalDist(mu=0, sigma=1)               Distribution normale standard
    nd = NormalDist(mu=100, sigma=15)            QI (μ=100, σ=15)
    nd = NormalDist()                            Défaut : μ=0, σ=1
    nd.mean                                      → μ (moyenne)
    nd.median                                    → μ (médiane = moyenne pour normale)
    nd.mode                                      → μ (mode = moyenne pour normale)
    nd.stdev                                     → σ (écart-type)
    nd.variance                                  → σ² (variance)
    nd.pdf(x)                                    Densité de probabilité en x
    nd.pdf(0)                                    → 0.3989422804014327  (pour N(0,1))
    nd.cdf(x)                                    Probabilité cumulée P(X ≤ x)
    nd.cdf(0)                                    → 0.5
    nd.cdf(1)                                    → 0.8413447460685429
    nd.cdf(1.96)                                 → 0.9750021048517796  (≈ 97.5%)
    nd.inv_cdf(p)                                Quantile (inverse de CDF)
    nd.inv_cdf(0.5)                              → 0.0  (médiane)
    nd.inv_cdf(0.975)                            → 1.9599639845400536 (≈ 1.96)
    nd.inv_cdf(0.025)                            → -1.9599639845400536
    nd.overlap(other)                            Aire d'intersection avec une autre dist.
    nd.overlap(NormalDist(0, 1))                → 1.0 (même distribution)
    nd.overlap(NormalDist(1, 1))                → 0.6827...
    nd.samples(n)                               n tirages aléatoires
    nd.samples(5)                               → [val1, val2, ...]
    nd.samples(5, seed=42)                       Reproductible
    nd.zscore(x)                                 Score Z = (x - μ) / σ
    nd.zscore(115)                               → 1.0  (pour N(100,15))
    # Opérations arithmétiques sur distributions normales
    nd1 + nd2                                    Somme (μ1+μ2, √(σ1²+σ2²))
    nd1 - nd2                                    Différence (μ1-μ2, √(σ1²+σ2²))
    nd * 2                                       Mise à l'échelle (2μ, 2σ)
    nd / 2                                       Division
    nd + 5                                       Décalage (μ+5, σ)
    nd - 3                                       Décalage (μ-3, σ)
    # Créer depuis des données
    NormalDist.from_samples([1,2,3,4,5])         Estime μ et σ depuis les données
    nd = NormalDist.from_samples(data)
    nd.mean, nd.stdev

  EXEMPLES     :
    # Intervalle de confiance à 95%
    nd = NormalDist(mu=100, sigma=15)
    lower = nd.inv_cdf(0.025)                    → 70.6
    upper = nd.inv_cdf(0.975)                    → 129.4
    # Probabilité d'être dans [85, 115]
    p = nd.cdf(115) - nd.cdf(85)                → ≈ 0.683  (règle 68%)
    # Score Z
    z = nd.zscore(130)                           → 2.0  (2 écarts-types au-dessus)
    p_above = 1 - nd.cdf(130)                   → ≈ 2.28%

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [random]  Graine et état du générateur
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Contrôle de la reproductibilité du générateur pseudo-aléatoire.
  POURQUOI     : Reproduire des expériences, déboguer, tester.
  CONTEXTE     : Tests unitaires, expériences scientifiques, tutoriels.

  GRAINE (SEED) :
    random.seed(a=None)                          Initialise le générateur
    random.seed(42)                              Graine entière
    random.seed("hello")                         Graine chaîne (hachée)
    random.seed(3.14)                            Graine flottante
    random.seed(b"\x00\x01")                    Graine bytes
    random.seed()                                Graine depuis l'OS (défaut, aléatoire)
    random.seed(None)                            Idem
    # Après random.seed(42), la séquence est entièrement déterministe
    random.seed(42); random.random()             → 0.6394267984578837 (toujours)

  ÉTAT :
    state = random.getstate()                    Sauvegarde l'état complet du PRNG
    random.setstate(state)                       Restaure l'état (reprend la séquence)
    # Utile pour suspendre / reprendre une simulation
    state = random.getstate()
    random.random()                              → val1
    random.setstate(state)
    random.random()                              → val1 (identique !)

  CLASSE Random (générateur indépendant) :
    rng = random.Random()                        Nouvelle instance indépendante
    rng = random.Random(seed=42)                 Avec graine
    rng.seed(42)
    rng.random()                                 Usage identique au module
    rng.getstate(), rng.setstate(state)
    # Utile pour avoir des flux indépendants dans un programme multi-thread

  GÉNÉRATEUR SYSTÈME (SystemRandom) :
    srng = random.SystemRandom()                 Utilise os.urandom() (non reproductible)
    srng.random()                                Aléatoire système
    srng.randint(1, 10)
    srng.choice(seq)
    # SystemRandom ne supporte pas seed() ni getstate()
    # Pour cryptographie, préférer le module secrets

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [random]  Nombres aléatoires réels
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Génère des flottants pseudo-aléatoires selon diverses distributions.
  POURQUOI     : Simulations, Monte-Carlo, tests, initialisation de poids ML.
  CONTEXTE     : Simulations physiques, optimisation stochastique, tests.

  UNIFORME :
    random.random()                              Flottant uniforme dans [0.0, 1.0)
    random.random()                              → ex: 0.37454011884736246
    random.uniform(a, b)                         Flottant uniforme dans [a, b]
    random.uniform(1, 10)                        → ex: 5.872...
    random.uniform(0, 1)                         ≈ random.random() (mais inclut 1.0)
    random.uniform(-5, 5)                        Centré
    # random.random() exclut 1.0, random.uniform(a,b) peut inclure b

  GAUSSIENNE ET NORMALE :
    random.gauss(mu, sigma)                      Loi normale (Ziggurat, rapide)
    random.gauss(0, 1)                           → ex: -0.4654...  N(0,1)
    random.gauss(100, 15)                        → ex: 108.3...  N(100,15)
    random.normalvariate(mu, sigma)              Loi normale (Box-Muller, thread-safe)
    random.normalvariate(0, 1)                   Identique mais plus lent
    # gauss() est plus rapide mais non thread-safe
    # normalvariate() est thread-safe (mutex interne)

  LOGNORMALE ET EXPONENTIELLE :
    random.lognormvariate(mu, sigma)             Loi log-normale
    random.lognormvariate(0, 1)                  → toujours positif
    random.expovariate(lambd)                    Loi exponentielle (λ > 0)
    random.expovariate(1)                        → moyenne = 1/λ = 1.0
    random.expovariate(0.5)                      → moyenne = 1/0.5 = 2.0
    random.expovariate(2)                        → moyenne = 0.5

  AUTRES DISTRIBUTIONS CONTINUES :
    random.vonmisesvariate(mu, kappa)            Von Mises (angles, circulaire)
    random.vonmisesvariate(0, 1)                 mu=angle moyen, kappa=concentration
    random.vonmisesvariate(0, 0)                 → uniforme sur [0, 2π)
    random.gammavariate(alpha, beta)             Loi Gamma (alpha>0, beta>0)
    random.gammavariate(1, 1)                    → exponentielle(1)
    random.betavariate(alpha, beta)              Loi Bêta dans (0, 1)
    random.betavariate(0.5, 0.5)                Distribution en U
    random.betavariate(2, 5)                     Asymétrique vers 0
    random.betavariate(1, 1)                     → uniforme
    random.paretovariate(alpha)                  Loi de Pareto (heavy tail)
    random.paretovariate(1)                      → moyenne infinie (α≤1)
    random.paretovariate(3)                      → moyenne = 1.5
    random.weibullvariate(alpha, beta)           Loi de Weibull
    random.weibullvariate(1, 1)                  → exponentielle(1)
    random.triangular(low, high, mode)           Distribution triangulaire
    random.triangular(0, 10, 5)                  → symétrique autour de 5
    random.triangular(0, 10, 2)                  → asymétrique vers le bas
    random.triangular(0, 10)                     mode = (low+high)/2 par défaut
    random.triangular(0, 1)                      → [0, 1] symétrique

  EXEMPLES     :
    # Monte-Carlo : estimation de π
    import random
    n = 1_000_000
    inside = sum(1 for _ in range(n)
                 if random.random()**2 + random.random()**2 < 1)
    pi_est = 4 * inside / n                      → ≈ 3.1416

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [random]  Nombres entiers aléatoires
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Génère des entiers pseudo-aléatoires dans diverses plages.
  POURQUOI     : Simulations discrètes, dés, indices, protocoles.
  CONTEXTE     : Jeux, tests, cryptographie légère (random), simulations.

  ENTIERS UNIFORMES :
    random.randint(a, b)                         Entier dans [a, b] (b inclus !)
    random.randint(1, 6)                         → dé à 6 faces (1, 2, 3, 4, 5 ou 6)
    random.randint(0, 1)                         → pile ou face
    random.randrange(stop)                       Entier dans [0, stop)
    random.randrange(10)                         → 0, 1, ..., 9
    random.randrange(start, stop)                Entier dans [start, stop)
    random.randrange(1, 7)                       → 1, 2, 3, 4, 5 ou 6
    random.randrange(start, stop, step)          Entier dans range(start,stop,step)
    random.randrange(0, 100, 2)                  → pair dans [0, 98]
    random.randrange(10, 0, -1)                  → 1, 2, ..., 10
    # randint(a, b) = randrange(a, b+1)
    # randrange est légèrement plus rapide car pas de vérification de type

  BITS ET OCTETS ALÉATOIRES :
    random.getrandbits(k)                        Entier aléatoire sur k bits
    random.getrandbits(1)                        → 0 ou 1
    random.getrandbits(8)                        → 0..255
    random.getrandbits(32)                       → 0..4294967295
    random.getrandbits(256)                      → grand entier
    # Fondamental : random() utilise getrandbits(53) en interne

  EXEMPLES     :
    # Simulation de dés
    [random.randint(1, 6) for _ in range(5)]     → [3, 1, 4, 1, 5]
    # Indice aléatoire
    idx = random.randrange(len(liste))
    # Biais de pièce (70% pile)
    pile = random.random() < 0.7

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [random]  Sélection et permutation de séquences
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Choisit des éléments ou réordonne des séquences aléatoirement.
  POURQUOI     : Échantillonnage, mélange de données, tirage au sort.
  CONTEXTE     : ML (shuffle des données), jeux de cartes, simulations.

  CHOIX :
    random.choice(seq)                           Choisit 1 élément (séquence non-vide)
    random.choice([1, 2, 3, 4, 5])              → ex: 3
    random.choice("abcde")                       → ex: "c"
    random.choice([])                            → IndexError
    random.choices(population, k=1)             Tire k éléments avec remise
    random.choices([1, 2, 3], k=5)              → [3, 1, 3, 2, 1] (répétitions possibles)
    random.choices([1, 2, 3], weights=[1,2,3], k=5)  Poids relatifs
    random.choices([1, 2, 3], cum_weights=[1,3,6], k=5)  Poids cumulatifs
    random.choices("ACGT", k=100)               Séquence ADN aléatoire
    random.choices(population, weights=None, cum_weights=None, k=1)
    # weights et cum_weights ne peuvent pas être utilisés ensemble
    # Si les deux sont None, distribution uniforme

  ÉCHANTILLONNAGE SANS REMISE :
    random.sample(population, k)                Tire k éléments SANS remise
    random.sample([1,2,3,4,5], 3)               → ex: [4, 1, 3] (sans doublons)
    random.sample(range(100), 10)               → 10 entiers distincts dans [0,99]
    random.sample("ABCDEFG", 4)                 → ['D', 'B', 'A', 'F']
    random.sample({1, 2, 3, 4, 5}, 3)           Accepte tout itérable (set, dict...)
    random.sample(range(10**18), k=6)           Très efficace sur grands ranges
    random.sample(population, k=len(population))  → permutation aléatoire
    random.sample(population, k, counts=[2,3,1]) Avec multiplicités (Python 3.9+)
    # counts : [2,3,1] = chaque élem 1 a 2 occurrences, élem 2 a 3, élem 3 a 1
    random.sample([1,2,3], counts=[2,2,2], k=4)
    # k > len(population) → ValueError sans counts
    # k == 0 → [] (liste vide)

  MÉLANGE (SHUFFLE) :
    random.shuffle(lst)                          Mélange en place (modifie la liste)
    lst = [1, 2, 3, 4, 5]
    random.shuffle(lst)                          lst est maintenant mélangée
    random.shuffle(lst)                          → None (pas de valeur de retour !)
    # IMPORTANT : shuffle modifie la liste EN PLACE, ne retourne pas de nouvelle liste
    # Pour une copie mélangée :
    mélangée = random.sample(lst, len(lst))      Nouvelle liste mélangée
    mélangée = lst.copy(); random.shuffle(mélangée)  Copie puis mélange
    # random.shuffle ne fonctionne que sur des séquences mutables (listes)
    # Pour tuples ou strings, utiliser sample

  EXEMPLES     :
    # Mélange d'un dataset ML
    data = list(range(1000))
    random.seed(42)
    random.shuffle(data)
    # Tirage de loto (6 numéros sur 49)
    tirage = sorted(random.sample(range(1, 50), 6))
    # Simulation pondérée (dé pipé)
    faces = [1, 2, 3, 4, 5, 6]
    poids = [1, 1, 1, 1, 1, 3]            → 6 apparaît 3× plus souvent
    résultat = random.choices(faces, weights=poids, k=1)[0]
    # Génération de mot de passe
    import string
    chars = string.ascii_letters + string.digits + string.punctuation
    pwd = "".join(random.choices(chars, k=16))
    # Pour un vrai mot de passe sécurisé, utiliser secrets (ci-dessous)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [secrets]  Nombres aléatoires cryptographiquement sûrs
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Génère des nombres aléatoires via l'OS (non prédictibles).
  POURQUOI     : Sécurité : mots de passe, tokens, URL de réinitialisation.
  CONTEXTE     : Authentification, cryptographie, génération de clés.

  ATTENTION     : Ne jamais utiliser random pour la sécurité. Toujours utiliser secrets.
  POURQUOI     : random est un PRNG déterministe — prédictible si l'état est connu.

  FONCTIONS PRINCIPALES :
    import secrets
    secrets.token_bytes(nbytes=None)             n octets aléatoires (bytes)
    secrets.token_bytes(16)                      → b'\x3f\xa2...' (16 octets)
    secrets.token_bytes(32)                      Clé 256 bits
    secrets.token_hex(nbytes=None)               Chaîne hexadécimale (2*n chars)
    secrets.token_hex(16)                        → "3fa2b1c4..." (32 chars hex)
    secrets.token_urlsafe(nbytes=None)           Chaîne URL-safe base64
    secrets.token_urlsafe(32)                    → "..." (token pour URL)
    secrets.token_urlsafe(16)                    Token de 22 caractères env.
    secrets.choice(seq)                          Choix cryptographique (comme random.choice)
    secrets.choice("abcdefghijklmnopqrstuvwxyz")
    secrets.choice(range(6))                     Dé crypto-sûr
    secrets.randbelow(n)                         Entier dans [0, n) crypto-sûr
    secrets.randbelow(10)                        → 0..9
    secrets.randbits(k)                          k bits aléatoires crypto-sûrs
    secrets.randbits(256)                        Clé 256 bits
    # Comparaison sécurisée (résistante aux timing attacks)
    secrets.compare_digest(a, b)                 Vrai si a == b (temps constant)
    import hmac
    hmac.compare_digest(token_reçu, token_attendu)  Alternative

  RECETTES SÉCURISÉES :
    # Mot de passe aléatoire sécurisé
    import string, secrets
    alphabet = string.ascii_letters + string.digits + "!@#$%"
    pwd = "".join(secrets.choice(alphabet) for _ in range(16))
    # Token de réinitialisation de mot de passe
    token = secrets.token_urlsafe(32)            → 43 caractères URL-safe
    reset_url = f"https://example.com/reset?token={token}"
    # Clé secrète d'API
    api_key = secrets.token_hex(32)              → 64 chars hexadécimaux
    # UUID sécurisé
    import uuid
    uid = uuid.UUID(bytes=secrets.token_bytes(16))
    # Passphrase (mémorisable mais sécurisée)
    with open("/usr/share/dict/words") as f:
        words = f.read().split()
    passphrase = " ".join(secrets.choice(words) for _ in range(4))

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [random]  Patterns avancés et recettes
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Patterns courants combinant les fonctions du module random.
  POURQUOI     : Résoudre des problèmes concrets avec le bon outil.
  CONTEXTE     : Simulations, jeux, ML, tests.

  SIMULATION DE MARCHE ALÉATOIRE :
    def marche_aleatoire(n_steps):
        position = 0
        for _ in range(n_steps):
            position += random.choice([-1, 1])
        return position
    # En 2D
    x, y = 0, 0
    for _ in range(1000):
        dx, dy = random.choice([(0,1),(0,-1),(1,0),(-1,0)])
        x += dx; y += dy

  BOOTSTRAP (RÉÉCHANTILLONNAGE) :
    def bootstrap_mean(data, n_bootstrap=1000):
        means = [statistics.mean(random.choices(data, k=len(data)))
                 for _ in range(n_bootstrap)]
        return means
    data = [2.3, 3.1, 2.9, 4.1, 3.5]
    bootstrap_means = bootstrap_mean(data)
    ci_lower = statistics.quantiles(bootstrap_means, n=40)[0]    → 2.5e percentile
    ci_upper = statistics.quantiles(bootstrap_means, n=40)[-1]   → 97.5e percentile

  GÉNÉRATEUR PSEUDO-ALÉATOIRE REPRODUCTIBLE :
    class ReproductibleRNG:
        def __init__(self, seed):
            self.rng = random.Random(seed)
        def next_float(self): return self.rng.random()
        def next_int(self, a, b): return self.rng.randint(a, b)
    rng1 = ReproductibleRNG(42)
    rng2 = ReproductibleRNG(42)
    assert rng1.next_float() == rng2.next_float()

  TIRAGE PONDÉRÉ SANS REMISE :
    def weighted_sample_no_replace(population, weights, k):
        """Tire k éléments sans remise avec poids."""
        result = []
        pop = list(population)
        wts = list(weights)
        for _ in range(k):
            total = sum(wts)
            cum = 0; r = random.uniform(0, total)
            for i, w in enumerate(wts):
                cum += w
                if cum >= r:
                    result.append(pop.pop(i))
                    wts.pop(i)
                    break
        return result

  TEST AB (ASSIGNATION ALÉATOIRE) :
    def assigner_groupe(user_id, ratio_A=0.5):
        """Assignation déterministe reproductible par user."""
        rng = random.Random(user_id)
        return "A" if rng.random() < ratio_A else "B"
    # Même user_id → toujours même groupe

  SHUFFLE REPRODUCTIBLE :
    def shuffle_reproductible(lst, seed=42):
        rng = random.Random(seed)
        result = list(lst)
        rng.shuffle(result)
        return result
    # Utile pour reproduire un split train/test

========================================================================================
  RÉCAPITULATIF COMPLET
========================================================================================

  ── STATISTICS — TOUTES LES FONCTIONS ────────────────────────────────────────────
  # Tendance centrale
  statistics.mean(data)                         Moyenne arithmétique
  statistics.fmean(data, weights=None)          Moyenne flottante rapide (3.8+)
  statistics.geometric_mean(data)               Moyenne géométrique (3.8+)
  statistics.harmonic_mean(data, weights=None)  Moyenne harmonique (3.6+)
  statistics.median(data)                       Médiane (interpolée si paire)
  statistics.median_low(data)                   Médiane basse
  statistics.median_high(data)                  Médiane haute
  statistics.median_grouped(data, interval=1)   Médiane interpolée groupée
  statistics.mode(data)                         Mode (premier si ex-aequo)
  statistics.multimode(data)                    Tous les modes (3.8+)

  # Dispersion
  statistics.variance(data, xbar=None)          Variance d'échantillon (n-1)
  statistics.pvariance(data, mu=None)           Variance de population (n)
  statistics.stdev(data, xbar=None)             Écart-type d'échantillon
  statistics.pstdev(data, mu=None)              Écart-type de population
  statistics.quantiles(data, n=4, method="exclusive")  Quantiles (3.8+)

  # Corrélation / régression (3.10+)
  statistics.covariance(x, y)                   Covariance d'échantillon
  statistics.correlation(x, y, method="linear") Corrélation (Pearson ou Spearman)
  statistics.linear_regression(x, y)            Régression linéaire → (slope, intercept)

  # Distributions (3.8+)
  NormalDist(mu, sigma)                         Distribution normale
  NormalDist.from_samples(data)                 Depuis des données
  nd.pdf(x)  nd.cdf(x)  nd.inv_cdf(p)
  nd.overlap(other)  nd.zscore(x)  nd.samples(n)
  nd.mean  nd.median  nd.mode  nd.stdev  nd.variance

  # Exception
  statistics.StatisticsError                    Levée si données insuffisantes

  ── RANDOM — TOUTES LES FONCTIONS ─────────────────────────────────────────────────
  # Graine et état
  random.seed(a)                random.getstate()           random.setstate(state)
  random.Random(seed)           random.SystemRandom()

  # Flottants continus
  random.random()               [0.0, 1.0)
  random.uniform(a, b)          [a, b]
  random.gauss(mu, sigma)       Normale (rapide)
  random.normalvariate(mu, sigma) Normale (thread-safe)
  random.lognormvariate(mu, sigma)
  random.expovariate(lambd)     Exponentielle
  random.gammavariate(alpha, beta)
  random.betavariate(alpha, beta)
  random.paretovariate(alpha)
  random.weibullvariate(alpha, beta)
  random.triangular(low, high, mode)
  random.vonmisesvariate(mu, kappa)

  # Entiers
  random.randint(a, b)          [a, b] inclus
  random.randrange(start, stop, step)   [start, stop)
  random.getrandbits(k)         Entier sur k bits

  # Séquences
  random.choice(seq)            1 élément au hasard
  random.choices(pop, weights, k)   k éléments AVEC remise
  random.sample(pop, k, counts) k éléments SANS remise
  random.shuffle(lst)           Mélange EN PLACE (retourne None)

  ── SECRETS — TOUTES LES FONCTIONS ────────────────────────────────────────────────
  secrets.token_bytes(n)        n octets aléatoires
  secrets.token_hex(n)          2n chars hexadécimaux
  secrets.token_urlsafe(n)      ~4n/3 chars URL-safe
  secrets.choice(seq)           Choix sécurisé
  secrets.randbelow(n)          Entier dans [0, n)
  secrets.randbits(k)           k bits aléatoires
  secrets.compare_digest(a, b)  Comparaison temps constant

  ── GUIDE DE CHOIX ────────────────────────────────────────────────────────────────
  BESOIN                                   MODULE RECOMMANDÉ
  ─────────────────────────────────────────────────────────────────────────────────
  Stats descriptives sur liste Python      statistics
  Stats descriptives sur tableau numpy     numpy (mean, std, median...)
  Distributions, tests statistiques        scipy.stats
  Distribution normale (CDF, quantiles)    statistics.NormalDist ou scipy.stats
  Aléatoire reproductible (science, ML)    random avec seed
  Aléatoire vectorisé sur tableaux         numpy.random.default_rng(seed)
  Mots de passe, tokens, sécurité          secrets (jamais random !)
  Choix pondéré avec remise                random.choices(weights=...)
  Échantillonnage sans remise              random.sample()
  Mélanger une liste                       random.shuffle() (en place)
  Copie mélangée                           random.sample(lst, len(lst))
  Simulation Monte-Carlo                   random ou numpy.random
  Génération de données de test            random.seed(42) + random.*

  ── PIÈGES COURANTS ───────────────────────────────────────────────────────────────
  random.shuffle(lst)       → retourne None, pas une nouvelle liste !
  random.choice([])         → IndexError (séquence vide)
  random.sample(pop, k>len) → ValueError (k > taille population)
  random.choices(pop, k)    → peut avoir des doublons (AVEC remise)
  random.sample(pop, k)     → sans doublons (SANS remise)
  statistics.variance([x])  → StatisticsError (besoin d'au moins 2 valeurs)
  statistics.mode([1,2,3])  → 1 (pas d'erreur, retourne le premier rencontré)
  random pour mots de passe → NON ! Utiliser secrets
  statistics.mean vs fmean  → mean peut retourner Fraction, fmean toujours float
  random.randint(1,6)       → 6 inclus ! (différent de range(1,6))
  random.randrange(1,7)     → 6 inclus (équivalent randint(1,6))

========================================================================================
```
