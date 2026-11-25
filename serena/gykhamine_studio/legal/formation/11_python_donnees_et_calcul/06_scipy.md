```text
========================================================================================
  BIBLE SCIPY — RÉFÉRENCE EXHAUSTIVE DES FONCTIONS
  LÉGENDE : [sp] = scipy | [arr] = ndarray | [s] = scalaire
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  IMPORTS ET ORGANISATION DE SCIPY
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : SciPy est organisé en sous-modules spécialisés, chacun à importer
                 séparément. Le module racine scipy n'exporte pas ses sous-modules
                 automatiquement.
  POURQUOI     : Architecture modulaire pour ne charger que ce dont on a besoin.

  IMPORTS PAR SOUS-MODULE :
    import scipy                                 Module racine (utilitaires de base)
    from scipy import stats                      Statistiques et distributions
    from scipy import optimize                   Optimisation et recherche de racines
    from scipy import linalg                     Algèbre linéaire (plus complète que numpy)
    from scipy import integrate                  Intégration numérique et EDO
    from scipy import interpolate                Interpolation et splines
    from scipy import signal                     Traitement du signal
    from scipy import fft                        Transformées de Fourier
    from scipy import ndimage                    Traitement d'images N-D
    from scipy import sparse                     Matrices creuses
    from scipy import sparse.linalg             Algèbre linéaire creuse
    from scipy import spatial                    Structures spatiales et distances
    from scipy import cluster                    Clustering (k-means, hiérarchique)
    from scipy import io                         Lecture/écriture de fichiers
    from scipy import special                    Fonctions mathématiques spéciales
    from scipy import constants                  Constantes physiques
    from scipy import datasets                   Datasets de référence
    from scipy import misc                       Utilitaires divers

  VERSION ET INFO :
    scipy.__version__                            Version de scipy
    scipy.show_config()                          Configuration de compilation

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [stats]  Statistiques et distributions  —  scipy.stats
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Distributions de probabilités, tests statistiques, statistiques
                 descriptives et génération de données aléatoires.
  POURQUOI     : Analyse statistique complète, tests d'hypothèses, modélisation.
  CONTEXTE     : Data science, recherche, qualité, A/B testing.

  ── DISTRIBUTIONS CONTINUES ───────────────────────────────────────────────────────
  # Chaque distribution expose les méthodes : pdf, cdf, ppf, sf, isf, rvs, fit, stats
    stats.norm                                   Distribution normale N(0,1)
    stats.norm(loc=5, scale=2)                   N(μ=5, σ=2) — distribution figée
    stats.norm.pdf(x, loc=0, scale=1)            Densité de probabilité f(x)
    stats.norm.cdf(x, loc=0, scale=1)            Fonction de répartition F(x)
    stats.norm.ppf(q, loc=0, scale=1)            Quantile (inverse de cdf)
    stats.norm.sf(x)                             Fonction de survie 1-F(x)
    stats.norm.isf(q)                            Quantile de la survie (inverse sf)
    stats.norm.rvs(loc=0, scale=1, size=1000)    Tirages aléatoires
    stats.norm.rvs(loc=0, scale=1, size=(3,4))   Matrice de tirages
    stats.norm.rvs(random_state=42)              Reproductible
    stats.norm.fit(données)                      Estimation MLE des paramètres
    stats.norm.fit(données, floc=0)              Avec paramètre fixé
    stats.norm.stats(moments="mvsk")             Moyenne, variance, skewness, kurtosis
    stats.norm.mean(loc=0, scale=1)              Moyenne théorique
    stats.norm.var(loc=0, scale=1)               Variance théorique
    stats.norm.std(loc=0, scale=1)               Écart-type théorique
    stats.norm.median(loc=0, scale=1)            Médiane théorique
    stats.norm.interval(0.95, loc=0, scale=1)    Intervalle à 95%
    stats.norm.expect(func, loc=0, scale=1)      Espérance d'une fonction
    stats.norm.entropy(loc=0, scale=1)           Entropie de la distribution
    stats.norm.logpdf(x)                         Log-densité
    stats.norm.logcdf(x)                         Log-CDF
    stats.norm.logsf(x)                          Log-survie

  DISTRIBUTIONS CONTINUES COURANTES :
    stats.uniform(loc=0, scale=1)               Uniforme [0, 1]
    stats.expon(scale=1)                         Exponentielle λ=1
    stats.t(df=5)                                Distribution de Student
    stats.chi2(df=5)                             Chi-deux
    stats.f(dfn=5, dfd=10)                       Distribution F
    stats.beta(a=2, b=5)                         Bêta
    stats.gamma(a=2, scale=1)                    Gamma
    stats.lognorm(s=1, loc=0, scale=1)          Log-normale
    stats.weibull_min(c=1.5)                     Weibull
    stats.pareto(b=2)                            Pareto
    stats.cauchy(loc=0, scale=1)                 Cauchy
    stats.laplace(loc=0, scale=1)                Laplace
    stats.logistic(loc=0, scale=1)               Logistique
    stats.gumbel_r(loc=0, scale=1)              Gumbel droit
    stats.gumbel_l(loc=0, scale=1)              Gumbel gauche
    stats.triang(c=0.5, loc=0, scale=1)         Triangulaire
    stats.truncnorm(a=-2, b=2, loc=0, scale=1)  Normale tronquée
    stats.halfnorm(loc=0, scale=1)              Demi-normale
    stats.powerlaw(a=2)                          Loi de puissance
    stats.rayleigh(loc=0, scale=1)              Rayleigh
    stats.vonmises(kappa=1)                      Von Mises (circulaire)
    stats.kstwobign                              Kolmogorov-Smirnov
    stats.levy(loc=0, scale=1)                   Lévy

  ── DISTRIBUTIONS DISCRÈTES ───────────────────────────────────────────────────────
  # Méthodes : pmf, cdf, ppf, sf, rvs, stats, mean, var, std, median
    stats.binom(n=10, p=0.5)                     Binomiale
    stats.binom.pmf(k, n=10, p=0.5)             Probabilité P(X=k)
    stats.binom.cdf(k, n=10, p=0.5)             P(X≤k)
    stats.binom.ppf(q, n=10, p=0.5)             Quantile
    stats.binom.rvs(n=10, p=0.5, size=1000)     Tirages
    stats.poisson(mu=5)                          Poisson(λ=5)
    stats.poisson.pmf(k, mu=5)                  P(X=k)
    stats.geom(p=0.5)                            Géométrique
    stats.hypergeom(M=20, n=7, N=12)            Hypergéométrique
    stats.nbinom(n=5, p=0.5)                     Binomiale négative
    stats.bernoulli(p=0.5)                       Bernoulli
    stats.randint(low=0, high=10)               Entier uniforme
    stats.zipf(a=2)                              Zipf
    stats.planck(lambda_=1)                      Planck
    stats.logser(p=0.5)                          Logarithmique
    stats.multinomial(n=10, p=[0.3,0.3,0.4])    Multinomiale

  ── DISTRIBUTIONS MULTIVARIÉES ────────────────────────────────────────────────────
    stats.multivariate_normal(mean, cov)         Normale multivariée
    stats.multivariate_normal.pdf(x, mean, cov) Densité
    stats.multivariate_normal.rvs(mean, cov, size=100)  Tirages
    stats.multivariate_normal.logpdf(x, mean, cov)
    stats.multivariate_t(loc, shape, df)         Student multivariée
    stats.dirichlet(alpha)                       Dirichlet
    stats.dirichlet.rvs(alpha=[1,2,3], size=100)
    stats.wishart(df=5, scale=cov)               Wishart
    stats.invwishart(df=5, scale=cov)            Wishart inverse
    stats.ortho_group(dim=3)                     Groupe orthogonal aléatoire
    stats.special_ortho_group(dim=3)             SO(n) aléatoire

  ── STATISTIQUES DESCRIPTIVES ─────────────────────────────────────────────────────
    stats.describe(données)                      Résumé statistique complet
    # → (nobs, minmax, mean, variance, skewness, kurtosis)
    stats.gmean(données)                         Moyenne géométrique
    stats.hmean(données)                         Moyenne harmonique
    stats.pmean(données, p=2)                    Moyenne de puissance
    stats.trim_mean(données, proportiontocut=0.1) Moyenne tronquée (10%)
    stats.tmean(données, limits=(a,b))           Moyenne sur intervalle
    stats.tvar(données, limits=(a,b))            Variance sur intervalle
    stats.tstd(données, limits=(a,b))            Écart-type sur intervalle
    stats.tsem(données, limits=(a,b))            Erreur standard sur intervalle
    stats.sem(données)                           Erreur standard de la moyenne
    stats.iqr(données)                           Écart interquartile
    stats.iqr(données, rng=(25,75))              IQR personnalisé
    stats.median_abs_deviation(données)          MAD (déviation médiane absolue)
    stats.median_abs_deviation(données, scale=1.4826) MAD normalisée
    stats.mode(données)                          Mode et compte
    stats.skew(données)                          Asymétrie (skewness)
    stats.kurtosis(données)                      Kurtosis
    stats.kurtosis(données, fisher=True)         Kurtosis de Fisher (défaut)
    stats.kurtosis(données, fisher=False)        Kurtosis de Pearson
    stats.variation(données)                     Coefficient de variation
    stats.entropy(pk)                            Entropie de Shannon
    stats.entropy(pk, qk)                        Divergence KL
    stats.entropy(pk, base=2)                    Entropie en bits
    stats.differential_entropy(données)          Entropie différentielle
    stats.moment(données, moment=3)              Moment d'ordre 3
    stats.central_moment(données, order=2)       Moment central
    stats.find_repeats(données)                  Valeurs répétées et comptages
    stats.rankdata(données)                      Rangs des données
    stats.rankdata(données, method="average")    Méthode de ranking
    stats.rankdata(données, method="min")        Rang minimum
    stats.rankdata(données, method="dense")      Rang dense
    stats.percentileofscore(données, score)      Percentile d'une valeur
    stats.scoreatpercentile(données, per)        Valeur à un percentile
    stats.idealfourths(données)                  Quartiles idéaux (Tukey)
    stats.boxcox(données)                        Transformation Box-Cox
    stats.boxcox(données, lmbda=0)               Log-transformation (λ=0)
    stats.boxcox_normmax(données)                λ optimal Box-Cox
    stats.yeojohnson(données)                    Transformation Yeo-Johnson
    stats.zscore(données)                        Z-score (standardisation)
    stats.zscore(données, axis=0)                Par colonne
    stats.zscore(données, ddof=1)                Avec correction de biais
    stats.gzscore(données)                       Z-score géométrique
    stats.sigmaclip(données, low=4, high=4)      Suppression par sigma-clipping
    stats.winsorize(données, limits=[0.05,0.05]) Winsorisation

  ── TESTS D'HYPOTHÈSE — NORMALITÉ ─────────────────────────────────────────────────
    stats.shapiro(données)                       Test de Shapiro-Wilk
    # → (statistique, p-valeur)
    stats.normaltest(données)                    Test D'Agostino-Pearson
    stats.kstest(données, "norm")                Test de Kolmogorov-Smirnov
    stats.kstest(données, "norm", args=(mu,sigma))  Avec paramètres
    stats.ks_1samp(données, stats.norm.cdf)      KS 1 échantillon
    stats.ks_2samp(données1, données2)           KS 2 échantillons
    stats.anderson(données)                      Test d'Anderson-Darling
    stats.anderson(données, dist="norm")         Contre une distribution
    stats.jarque_bera(données)                   Test de Jarque-Bera
    stats.lilliefors(données)                    Test de Lilliefors

  ── TESTS D'HYPOTHÈSE — COMPARAISON DE MOYENNES ──────────────────────────────────
    stats.ttest_1samp(données, popmean=0)        Test t à 1 échantillon
    stats.ttest_1samp(données, 0, alternative="greater")  Unilatéral
    stats.ttest_ind(g1, g2)                      Test t à 2 échantillons indépendants
    stats.ttest_ind(g1, g2, equal_var=True)      Hypothèse de variances égales
    stats.ttest_ind(g1, g2, equal_var=False)     Test de Welch (défaut recommandé)
    stats.ttest_rel(avant, après)                Test t apparié (données liées)
    stats.ttest_rel(avant, après, alternative="less")
    stats.f_oneway(g1, g2, g3)                   ANOVA à un facteur
    stats.f_oneway(*groupes)                     Avec liste de groupes
    stats.kruskal(g1, g2, g3)                    Kruskal-Wallis (non-paramétrique)
    stats.alexandergovern(g1, g2, g3)            Alexander-Govern (hétéroscédasticité)
    stats.fligner(g1, g2, g3)                    Test de Fligner-Killeen
    stats.bartlett(g1, g2, g3)                   Test de Bartlett (égalité variances)
    stats.levene(g1, g2, g3)                     Test de Levene (égalité variances)
    stats.mood(g1, g2)                           Test de Mood (égalité d'échelle)
    stats.ansari(g1, g2)                         Test d'Ansari-Bradley

  ── TESTS D'HYPOTHÈSE — NON PARAMÉTRIQUES ────────────────────────────────────────
    stats.mannwhitneyu(g1, g2)                   Mann-Whitney U
    stats.mannwhitneyu(g1, g2, alternative="greater")
    stats.wilcoxon(données)                      Test de Wilcoxon (signé, 1 éch.)
    stats.wilcoxon(avant, après)                 Test de Wilcoxon apparié
    stats.wilcoxon(avant, après, alternative="two-sided")
    stats.ranksums(g1, g2)                       Test de Wilcoxon-Mann-Whitney
    stats.friedmanchisquare(b1, b2, b3)          Test de Friedman
    stats.kendalltau(x, y)                       Tau de Kendall
    stats.kendalltau(x, y, variant="b")          Variante b (données liées)
    stats.spearmanr(x, y)                        Corrélation de Spearman
    stats.spearmanr(matrice)                     Matrice de corrélation
    stats.pointbiserialr(x, y)                   Corrélation point-bisériale
    stats.cramervonmises(données, "norm")         Test de Cramér-von Mises
    stats.cramervonmises_2samp(g1, g2)           CVM 2 échantillons

  ── TESTS D'HYPOTHÈSE — TABLEAUX DE CONTINGENCE ──────────────────────────────────
    stats.chi2_contingency(tableau)              Test chi-deux d'indépendance
    stats.chi2_contingency(tableau, correction=True)  Correction de Yates
    # → (chi2, p, ddl, attendu)
    stats.fisher_exact(tableau_2x2)              Test exact de Fisher
    stats.fisher_exact(tableau_2x2, alternative="two-sided")
    stats.barnard_exact(tableau_2x2)             Test exact de Barnard
    stats.boschloo_exact(tableau_2x2)            Test de Boschloo
    stats.mcnemar(tableau_2x2)                   Test de McNemar
    stats.cochrans_q(table)                      Test Q de Cochran

  ── TESTS D'HYPOTHÈSE — CORRÉLATIONS ─────────────────────────────────────────────
    stats.pearsonr(x, y)                         Corrélation de Pearson + p-valeur
    stats.pearsonr(x, y).statistic               Coefficient de corrélation r
    stats.pearsonr(x, y).pvalue                  P-valeur
    stats.pearsonr(x, y).confidence_interval(0.95)  IC à 95%
    stats.spearmanr(x, y)                        Corrélation de Spearman
    stats.kendalltau(x, y)                       Tau de Kendall
    stats.pointbiserialr(x, y)                   Corrélation point-bisériale

  ── INTERVALLES DE CONFIANCE ET TESTS DE PUISSANCE ───────────────────────────────
    stats.norm.interval(0.95, loc=mu, scale=se)  IC normale
    stats.t.interval(0.95, df=n-1, loc=mu, scale=se)  IC de Student
    stats.proportion_confint(count, nobs, alpha=0.05)  IC proportion
    stats.power_divergence(f_obs, f_exp)         Test de divergence de puissance

  ── RÉGRESSION ET AJUSTEMENT ──────────────────────────────────────────────────────
    stats.linregress(x, y)                       Régression linéaire simple
    # → (slope, intercept, rvalue, pvalue, stderr)
    res = stats.linregress(x, y)
    res.slope                                    Pente
    res.intercept                                Ordonnée à l'origine
    res.rvalue                                   Coefficient de corrélation r
    res.pvalue                                   P-valeur (test slope=0)
    res.stderr                                   Erreur standard de la pente
    res.intercept_stderr                         Erreur standard de l'ordonnée
    stats.theilslopes(y, x)                      Régression de Theil-Sen (robuste)
    stats.siegelslopes(y, x)                     Régression de Siegel (robuste)
    stats.mstats.theilslopes(y, x)               Version tableaux masqués

  ── ESTIMATION DE DENSITÉ ─────────────────────────────────────────────────────────
    stats.gaussian_kde(données)                  Estimation KDE gaussienne
    kde = stats.gaussian_kde(données)
    kde.evaluate(x)                              Évalue la densité en x
    kde(x)                                       Identique (callable)
    kde.pdf(x)                                   Identique
    kde.integrate_box_1d(low, high)             Intégrale sur [low, high]
    kde.integrate_gaussian(mean, cov)            Intégrale contre une gaussienne
    kde.resample(size=1000)                      Tirages depuis le KDE
    kde.set_bandwidth(bw_method="silverman")     Méthode de bande passante
    kde.set_bandwidth(bw_method="scott")         Règle de Scott
    kde.set_bandwidth(bw_method=0.1)             Bande passante manuelle
    kde.factor                                   Facteur de bande passante
    stats.gaussian_kde(données, bw_method=0.2)  Bande passante à la création

  EXEMPLES     :
    # Test t et intervalle de confiance
    t_stat, p_val = stats.ttest_ind(groupe_A, groupe_B)
    ci = stats.t.interval(0.95, df=len(données)-1,
                          loc=np.mean(données),
                          scale=stats.sem(données))
    # Ajustement de distribution
    mu, sigma = stats.norm.fit(données)
    # KDE
    kde = stats.gaussian_kde(données)
    x_grid = np.linspace(données.min(), données.max(), 200)
    plt.plot(x_grid, kde(x_grid))

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [optimize]  Optimisation  —  scipy.optimize
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Minimisation, recherche de racines, moindres carrés, programmation
                 linéaire et non-linéaire.
  POURQUOI     : Calibrage de modèles, optimisation de paramètres, résolution d'équations.
  CONTEXTE     : Machine learning, finance, ingénierie, recherche opérationnelle.

  ── MINIMISATION SCALAIRE ─────────────────────────────────────────────────────────
    optimize.minimize_scalar(f)                  Minimise f(x) sur ℝ
    optimize.minimize_scalar(f, bounds=(a,b))    Minimise sur [a, b]
    optimize.minimize_scalar(f, method="brent")  Méthode de Brent (défaut)
    optimize.minimize_scalar(f, method="golden") Méthode du nombre d'or
    optimize.minimize_scalar(f, method="bounded", bounds=(a,b))
    res = optimize.minimize_scalar(f)
    res.x                                        Solution optimale
    res.fun                                      Valeur de f à la solution
    res.nit                                      Nombre d'itérations
    res.success                                  Vrai si convergé

  ── MINIMISATION MULTIVARIÉE ─────────────────────────────────────────────────────
    optimize.minimize(f, x0)                     Minimise f(x) depuis x0
    optimize.minimize(f, x0, method="BFGS")      Méthode BFGS (défaut si sans gradient)
    optimize.minimize(f, x0, method="L-BFGS-B")  L-BFGS-B (mémoire limitée)
    optimize.minimize(f, x0, method="Nelder-Mead") Simplex (sans gradient)
    optimize.minimize(f, x0, method="CG")        Gradient conjugué
    optimize.minimize(f, x0, method="Newton-CG") Newton avec gradient conjugué
    optimize.minimize(f, x0, method="trust-ncg") Trust-region Newton
    optimize.minimize(f, x0, method="trust-krylov")
    optimize.minimize(f, x0, method="SLSQP")    Moindres carrés séquentiels
    optimize.minimize(f, x0, method="cobyla")    COBYLA (contraintes linéaires)
    optimize.minimize(f, x0, method="Powell")    Direction set (sans gradient)
    optimize.minimize(f, x0, method="TNC")       Newton tronqué avec bornes
    optimize.minimize(f, x0, jac=grad_f)         Avec gradient explicite
    optimize.minimize(f, x0, jac="2-point")      Gradient numérique 2 points
    optimize.minimize(f, x0, jac="3-point")      Gradient numérique 3 points
    optimize.minimize(f, x0, hess=hess_f)        Avec hessien explicite
    optimize.minimize(f, x0, hess=optimize.BFGS()) Hessien approché
    optimize.minimize(f, x0,
        bounds=[(lb1,ub1),(lb2,ub2)])            Avec bornes sur chaque variable
    optimize.minimize(f, x0,
        constraints={"type":"eq","fun": g})      Contrainte d'égalité g(x)=0
    optimize.minimize(f, x0,
        constraints={"type":"ineq","fun": h})    Contrainte h(x)≥0
    optimize.minimize(f, x0,
        constraints=[c1, c2, c3])               Plusieurs contraintes
    optimize.minimize(f, x0, tol=1e-8)          Tolérance de convergence
    optimize.minimize(f, x0,
        options={"maxiter":1000, "disp":True})   Options d'itération
    res = optimize.minimize(f, x0)
    res.x                                        Solution x*
    res.fun                                      f(x*)
    res.jac                                      Gradient à x*
    res.hess_inv                                 Hessien inverse approché
    res.nit                                      Nombre d'itérations
    res.nfev                                     Nombre d'évaluations de f
    res.success                                  Convergé ?
    res.message                                  Message de statut

  ── OPTIMISATION GLOBALE ──────────────────────────────────────────────────────────
    optimize.differential_evolution(f, bounds)   Évolution différentielle
    optimize.differential_evolution(f, bounds, seed=42)
    optimize.differential_evolution(f, bounds, popsize=15)  Taille population
    optimize.differential_evolution(f, bounds, tol=1e-7)
    optimize.differential_evolution(f, bounds, maxiter=1000)
    optimize.differential_evolution(f, bounds, workers=4)  Parallèle
    optimize.differential_evolution(f, bounds, mutation=(0.5,1))
    optimize.differential_evolution(f, bounds, recombination=0.7)
    optimize.basinhopping(f, x0)                 Basin-hopping
    optimize.basinhopping(f, x0, niter=100)      Nombre d'itérations
    optimize.basinhopping(f, x0, T=1.0)          Température
    optimize.basinhopping(f, x0, stepsize=0.5)   Taille du pas
    optimize.basinhopping(f, x0, minimizer_kwargs={"method":"BFGS"})
    optimize.dual_annealing(f, bounds)           Recuit simulé dual
    optimize.dual_annealing(f, bounds, seed=42)
    optimize.dual_annealing(f, bounds, maxiter=1000)
    optimize.shgo(f, bounds)                     Homologie simpliciale
    optimize.shgo(f, bounds, n=100)              Nombre de points d'échantillonnage
    optimize.brute(f, ranges)                    Recherche par force brute
    optimize.brute(f, ranges, Ns=20)             Nombre de points par dim
    optimize.brute(f, ranges, finish=None)       Sans raffinement final
    optimize.direct(f, bounds)                   Méthode DIRECT
    optimize.direct(f, bounds, maxiter=1000)

  ── RECHERCHE DE RACINES 1D ───────────────────────────────────────────────────────
    optimize.brentq(f, a, b)                     Méthode de Brent (robuste, recommandée)
    optimize.brentq(f, a, b, xtol=1e-12)        Tolérance sur x
    optimize.brentq(f, a, b, rtol=1e-12)        Tolérance relative
    optimize.brentq(f, a, b, maxiter=100)        Nombre max d'itérations
    optimize.brentq(f, a, b, full_output=True)   Avec info de convergence
    optimize.bisect(f, a, b)                     Dichotomie (plus lente)
    optimize.ridder(f, a, b)                     Méthode de Ridder
    optimize.illinois(f, a, b)                   Méthode Illinois
    optimize.regula_falsi(f, a, b)              Fausse position
    optimize.newton(f, x0)                       Méthode de Newton-Raphson
    optimize.newton(f, x0, fprime=df)            Avec dérivée explicite
    optimize.newton(f, x0, fprime2=d2f)         Avec dérivée seconde (Halley)
    optimize.newton(f, x0, tol=1e-10)           Tolérance
    optimize.secant(f, x0, x1)                   Méthode de la sécante

  ── RECHERCHE DE RACINES N-D ──────────────────────────────────────────────────────
    optimize.fsolve(f, x0)                       Résout f(x)=0 (MINPACK)
    optimize.fsolve(f, x0, fprime=jac)           Avec jacobien
    optimize.fsolve(f, x0, full_output=True)     Avec information complète
    optimize.fsolve(f, x0, xtol=1e-8)           Tolérance
    optimize.root(f, x0)                         Résout f(x)=0 (méthodes variées)
    optimize.root(f, x0, method="hybr")          Hybride Powell (défaut)
    optimize.root(f, x0, method="lm")            Levenberg-Marquardt
    optimize.root(f, x0, method="broyden1")      Méthode de Broyden
    optimize.root(f, x0, method="broyden2")      Broyden 2
    optimize.root(f, x0, method="anderson")      Mélange d'Anderson
    optimize.root(f, x0, method="krylov")        Krylov
    optimize.root(f, x0, jac=jac_f)             Avec jacobien
    optimize.root(f, x0, tol=1e-10)             Tolérance
    res = optimize.root(f, x0)
    res.x                                        Solution
    res.fun                                      Résidu f(x*)
    res.success                                  Convergé ?
    optimize.root_scalar(f, bracket=[a,b])       Racine scalaire (interface unifiée)
    optimize.root_scalar(f, x0=x0, fprime=df)   Avec dérivée

  ── MOINDRES CARRÉS ET AJUSTEMENT ────────────────────────────────────────────────
    optimize.least_squares(residus, x0)          Moindres carrés non-linéaires
    optimize.least_squares(residus, x0, method="lm")   Levenberg-Marquardt
    optimize.least_squares(residus, x0, method="trf")  Trust Region Reflective (défaut)
    optimize.least_squares(residus, x0, method="dogbox")  Dogleg
    optimize.least_squares(residus, x0, bounds=(lb, ub))  Avec bornes
    optimize.least_squares(residus, x0, jac=jac)  Avec jacobien
    optimize.least_squares(residus, x0, jac="2-point") Jacobien numérique
    optimize.least_squares(residus, x0, loss="soft_l1")  Perte robuste
    optimize.least_squares(residus, x0, loss="huber")    Perte de Huber
    optimize.least_squares(residus, x0, loss="cauchy")   Perte de Cauchy
    optimize.least_squares(residus, x0, ftol=1e-8)
    res = optimize.least_squares(residus, x0)
    res.x                                        Paramètres optimaux
    res.cost                                     Coût 0.5 * sum(residus²)
    res.fun                                      Résidus à la solution
    res.jac                                      Jacobien à la solution
    res.optimality                               Mesure d'optimalité
    optimize.curve_fit(f, xdata, ydata, p0=None) Ajustement de courbe (wrapper)
    optimize.curve_fit(f, xdata, ydata, p0=p_init, sigma=erreurs)
    optimize.curve_fit(f, xdata, ydata, bounds=(lb, ub))
    optimize.curve_fit(f, xdata, ydata, method="lm")
    popt, pcov = optimize.curve_fit(f, x, y)
    popt                                         Paramètres optimaux
    pcov                                         Matrice de covariance
    perr = np.sqrt(np.diag(pcov))               Erreurs standard

  ── PROGRAMMATION LINÉAIRE ────────────────────────────────────────────────────────
    optimize.linprog(c, A_ub=A, b_ub=b)         Minimise c·x sous Ax≤b
    optimize.linprog(c, A_eq=Aeq, b_eq=beq)     Contraintes d'égalité
    optimize.linprog(c, bounds=[(lb,ub),...])    Bornes sur les variables
    optimize.linprog(c, method="highs")          Méthode HiGHS (défaut, recommandée)
    optimize.linprog(c, method="highs-ds")       HiGHS dual simplex
    optimize.linprog(c, method="highs-ipm")      HiGHS point intérieur
    res = optimize.linprog(c, A_ub=A, b_ub=b)
    res.x                                        Solution optimale
    res.fun                                      Valeur de l'objectif c·x*
    res.success                                  Résolu avec succès ?

  ── PROGRAMMATION LINÉAIRE ENTIÈRE (MILP) ────────────────────────────────────────
    from scipy.optimize import milp, LinearConstraint, Bounds
    optimize.milp(c, constraints=contraintes, integrality=int_flags, bounds=bornes)
    # integrality: 0=continu, 1=entier, 2=semi-continu, 3=semi-entier

  ── PROGRAMMATION QUADRATIQUE ────────────────────────────────────────────────────
    # Via minimize avec method="SLSQP" ou "trust-constr"
    optimize.minimize(lambda x: 0.5*x@Q@x + c@x, x0,
                      method="SLSQP",
                      constraints=contraintes, bounds=bornes)

  EXEMPLES     :
    # Ajustement exponentiel
    def modele(x, a, b, c): return a * np.exp(-b * x) + c
    popt, pcov = optimize.curve_fit(modele, x_data, y_data, p0=[1, 0.1, 0])
    # Minimisation avec contraintes
    res = optimize.minimize(objectif, x0,
                            method="SLSQP",
                            constraints={"type":"eq","fun":lambda x: x.sum()-1},
                            bounds=[(0,1)]*n)
    # Recherche de racine
    racine = optimize.brentq(lambda x: np.cos(x) - x, 0, 2)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [linalg]  Algèbre linéaire  —  scipy.linalg
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Algèbre linéaire plus complète que numpy.linalg, avec routines LAPACK.
  POURQUOI     : Décompositions avancées, systèmes structurés, fonctions de matrices.
  CONTEXTE     : Calcul scientifique haute performance, signaux, contrôle.

  ── SYSTÈMES LINÉAIRES ────────────────────────────────────────────────────────────
    linalg.solve(A, b)                           Résout Ax = b
    linalg.solve(A, b, assume_a="gen")           Matrice générale (défaut)
    linalg.solve(A, b, assume_a="sym")           Matrice symétrique
    linalg.solve(A, b, assume_a="her")           Matrice hermitienne
    linalg.solve(A, b, assume_a="pos")           Matrice définie positive
    linalg.solve(A, b, lower=True)               Triangulaire inférieure
    linalg.solve_triangular(A, b, lower=True)    Système triangulaire (rapide)
    linalg.solve_triangular(A, b, trans="T")     Avec transposée
    linalg.solve_banded(l_and_u, ab, b)          Système à bande
    linalg.solveh_banded(ab, b)                  Hermitienne à bande
    linalg.lstsq(A, b)                           Moindres carrés linéaires
    linalg.lstsq(A, b, cond=None)               Seuil de conditionnement
    x, res, rank, sv = linalg.lstsq(A, b)

  ── INVERSIONS ────────────────────────────────────────────────────────────────────
    linalg.inv(A)                                Inverse de A
    linalg.pinv(A)                               Pseudo-inverse de Moore-Penrose
    linalg.pinv(A, rcond=1e-15)                 Avec seuil de coupure
    linalg.pinvh(A)                              Pseudo-inverse hermitienne

  ── DÉCOMPOSITIONS ────────────────────────────────────────────────────────────────
    linalg.lu(A)                                 Factorisation LU → (P, L, U)
    linalg.lu(A, permute_l=True)                 → (PL, U)
    linalg.lu_factor(A)                          LU pour résolutions répétées
    linalg.lu_solve((lu, piv), b)               Résout avec LU précalculée
    linalg.qr(A)                                 Décomposition QR → (Q, R)
    linalg.qr(A, mode="economic")               QR économique
    linalg.qr(A, pivoting=True)                  QR avec pivotement → (Q,R,P)
    linalg.qr_multiply(A, c, mode="left")       Q·c sans calculer Q explicitement
    linalg.qr_update(Q, R, u, v)               Mise à jour rang-1
    linalg.qr_delete(Q, R, k, p)               Suppression de lignes/colonnes
    linalg.qr_insert(Q, R, u, k)               Insertion de lignes/colonnes
    linalg.svd(A)                                SVD → (U, s, Vh)
    linalg.svd(A, full_matrices=False)          SVD économique
    linalg.svd(A, compute_uv=False)             Valeurs singulières seulement
    linalg.svdvals(A)                            Valeurs singulières seulement
    linalg.diagsvd(s, M, N)                      Matrice Σ depuis les val. sing.
    linalg.cholesky(A)                           Cholesky → L (A = L·L*)
    linalg.cholesky(A, lower=True)               Facteur inférieur (défaut)
    linalg.cholesky(A, lower=False)              Facteur supérieur
    linalg.cho_factor(A)                         Cholesky pour résolutions répétées
    linalg.cho_solve((c, low), b)               Résout avec Cholesky précalculée
    linalg.cholesky_banded(ab)                   Cholesky à bande
    linalg.cho_solve_banded((cb, low), b)        Résolution bande Cholesky
    linalg.eig(A)                                Valeurs/vecteurs propres → (w, v)
    linalg.eig(A, right=True)                    Vecteurs propres droits (défaut)
    linalg.eig(A, left=True)                     Vecteurs propres gauches
    linalg.eig(A, B)                             Problème aux valeurs propres généralisé
    linalg.eigh(A)                               Hermitienne → (w, v)
    linalg.eigh(A, B)                            Généralisé hermitien
    linalg.eigh(A, subset_by_index=[0,5])        Sous-ensemble par indice
    linalg.eigh(A, subset_by_value=[-1,1])       Sous-ensemble par valeur
    linalg.eigvals(A)                            Valeurs propres seulement
    linalg.eigvalsh(A)                           Valeurs propres (hermitien)
    linalg.hessenberg(A)                         Forme de Hessenberg → (H, Q)
    linalg.schur(A)                              Décomposition de Schur → (T, Z)
    linalg.schur(A, output="real")               Schur réelle
    linalg.schur(A, output="complex")            Schur complexe
    linalg.rsf2csf(T, Z)                         Schur réelle → complexe
    linalg.interpolative.interp_decomp(A, k)    Décomposition interpolative
    linalg.ldl(A)                                Factorisation LDL*

  ── NORMES ET PROPRIÉTÉS ──────────────────────────────────────────────────────────
    linalg.norm(A)                               Norme de Frobenius
    linalg.norm(A, ord=2)                        Norme spectrale
    linalg.norm(A, ord="fro")                    Norme de Frobenius
    linalg.norm(v, ord=1)                        Norme L1
    linalg.norm(v, ord=np.inf)                  Norme L∞
    linalg.det(A)                                Déterminant
    linalg.slogdet(A)                            Signe + log|det|
    linalg.matrix_rank(A)                        Rang de la matrice
    linalg.cond(A)                               Nombre de conditionnement
    linalg.subspace_angles(A, B)                 Angles entre sous-espaces

  ── FONCTIONS DE MATRICES ─────────────────────────────────────────────────────────
    linalg.expm(A)                               Exponentielle de matrice e^A
    linalg.logm(A)                               Logarithme de matrice
    linalg.sqrtm(A)                              Racine carrée de matrice
    linalg.signm(A)                              Signe de matrice
    linalg.sinm(A)                               Sinus de matrice
    linalg.cosm(A)                               Cosinus de matrice
    linalg.tanm(A)                               Tangente de matrice
    linalg.sinhm(A)                              Sinus hyperbolique de matrice
    linalg.coshm(A)                              Cosinus hyperbolique de matrice
    linalg.tanhm(A)                              Tangente hyperbolique de matrice
    linalg.funm(A, func)                         Fonction matricielle générique
    linalg.fractional_matrix_power(A, t)         Puissance fractionnaire A^t
    linalg.matrix_power(A, n)                    Puissance entière A^n
    linalg.expm_frechet(A, E)                    Dérivée de Fréchet de l'exponentielle
    linalg.expm_cond(A)                          Condition de l'exponentielle
    linalg.khatri_rao(A, B)                      Produit de Khatri-Rao

  ── MATRICES SPÉCIALES ────────────────────────────────────────────────────────────
    linalg.block_diag(A, B, C)                   Matrice bloc-diagonale
    linalg.companion(p)                          Matrice compagnon d'un polynôme
    linalg.hadamard(n)                           Matrice de Hadamard
    linalg.hilbert(n)                            Matrice de Hilbert
    linalg.invhilbert(n)                         Inverse de la matrice de Hilbert
    linalg.leslie(f, s)                          Matrice de Leslie
    linalg.pascal(n)                             Matrice de Pascal
    linalg.invpascal(n)                          Inverse de la matrice de Pascal
    linalg.dft(n)                                Matrice DFT
    linalg.fiedler(a)                            Matrice de Fiedler
    linalg.helmert(n)                            Matrice de Helmert
    linalg.toeplitz(c, r=None)                   Matrice de Toeplitz
    linalg.circulant(c)                          Matrice circulante
    linalg.hankel(c, r=None)                     Matrice de Hankel
    linalg.tri(n)                                Matrice triangulaire
    linalg.kron(A, B)                            Produit de Kronecker

  EXEMPLES     :
    # Résolution répétée avec le même A
    lu, piv = linalg.lu_factor(A)
    for b in rhs_list:
        x = linalg.lu_solve((lu, piv), b)
    # Exponentielle de matrice (équation diff. linéaire)
    A_t = linalg.expm(A * t)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [integrate]  Intégration numérique et EDO  —  scipy.integrate
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Intégration de fonctions, résolution d'équations différentielles.
  POURQUOI     : Calcul d'intégrales définies, simulation de dynamiques, physique.
  CONTEXTE     : Physique, biologie, finance, ingénierie.

  ── INTÉGRATION DE FONCTIONS ─────────────────────────────────────────────────────
    integrate.quad(f, a, b)                      Intégrale de f sur [a, b]
    integrate.quad(f, a, b, limit=50)            Nombre max de sous-intervalles
    integrate.quad(f, a, b, epsabs=1e-10)        Tolérance absolue
    integrate.quad(f, a, b, epsrel=1e-10)        Tolérance relative
    integrate.quad(f, a, b, args=(p1, p2))       Arguments supplémentaires à f
    integrate.quad(f, 0, np.inf)                 Intégrale sur [0, +∞)
    integrate.quad(f, -np.inf, np.inf)           Intégrale sur ℝ
    integrate.quad(f, a, b, points=[c1,c2])      Points de singularité
    integrate.quad(f, a, b, weight="cos", wvar=w)  Avec poids cos(w·x)
    integrate.quad(f, a, b, full_output=True)    Résultat complet
    val, err = integrate.quad(f, a, b)
    val                                          Valeur de l'intégrale
    err                                          Estimation de l'erreur absolue
    integrate.dblquad(f, a, b, gfun, hfun)      Double intégrale ∫∫f(y,x)dy dx
    integrate.tplquad(f, a, b, gfun, hfun, qfun, rfun)  Triple intégrale
    integrate.nquad(f, ranges)                   Intégrale N-dimensionnelle
    integrate.nquad(f, [(a1,b1),(a2,b2)])       Avec intervalles fixes
    integrate.quad_vec(f, a, b)                  Intégrale vectorisée
    # Intégration sur données discrètes
    integrate.trapezoid(y, x=None)               Règle des trapèzes
    integrate.trapezoid(y, dx=0.1)               Avec pas fixe
    integrate.cumulative_trapezoid(y, x)         Intégrale cumulée
    integrate.simpson(y, x=None)                 Règle de Simpson
    integrate.simpson(y, dx=0.1)                 Avec pas fixe
    integrate.romb(y, dx=1.0)                    Méthode de Romberg (2^k+1 points)
    integrate.quad_explain()                     Explique les drapeaux d'erreur

  ── ÉQUATIONS DIFFÉRENTIELLES ORDINAIRES (EDO) ───────────────────────────────────
    integrate.solve_ivp(f, t_span, y0)           Résolution d'EDO (interface moderne)
    integrate.solve_ivp(f, (t0,tf), y0, method="RK45")   Runge-Kutta 4(5) (défaut)
    integrate.solve_ivp(f, t_span, y0, method="RK23")    Runge-Kutta 2(3)
    integrate.solve_ivp(f, t_span, y0, method="DOP853")  Runge-Kutta 8
    integrate.solve_ivp(f, t_span, y0, method="Radau")   Radau (raide)
    integrate.solve_ivp(f, t_span, y0, method="BDF")     BDF (raide)
    integrate.solve_ivp(f, t_span, y0, method="LSODA")   LSODA (adaptatif)
    integrate.solve_ivp(f, t_span, y0, t_eval=t_points)  Points de sortie
    integrate.solve_ivp(f, t_span, y0, dense_output=True) Solution continue
    integrate.solve_ivp(f, t_span, y0, rtol=1e-6)        Tolérance relative
    integrate.solve_ivp(f, t_span, y0, atol=1e-9)        Tolérance absolue
    integrate.solve_ivp(f, t_span, y0, max_step=0.1)     Pas maximum
    integrate.solve_ivp(f, t_span, y0, first_step=0.01)  Premier pas
    integrate.solve_ivp(f, t_span, y0, jac=jac_f)        Jacobien analytique
    integrate.solve_ivp(f, t_span, y0,
        events=event_func)                       Détection d'événements
    integrate.solve_ivp(f, t_span, y0,
        events=event_func, dense_output=True)
    sol = integrate.solve_ivp(f, t_span, y0)
    sol.t                                        Points de temps
    sol.y                                        Solution (shape: n_eq × n_points)
    sol.success                                  Résolu avec succès ?
    sol.message                                  Message de statut
    sol.nfev                                     Nombre d'évaluations de f
    sol.sol(t)                                   Évalue la solution continue (dense)
    sol.t_events                                 Temps des événements détectés
    sol.y_events                                 Valeurs aux événements

  ── ÉQUATIONS DIFFÉRENTIELLES AUX VALEURS LIMITES ────────────────────────────────
    integrate.solve_bvp(f, bc, x, y)             Problème aux valeurs limites
    integrate.solve_bvp(f, bc, x, y, tol=1e-3)  Tolérance
    integrate.solve_bvp(f, bc, x, y, max_nodes=1000)

  EXEMPLES     :
    # Intégrale de Gauss
    val, err = integrate.quad(lambda x: np.exp(-x**2), -np.inf, np.inf)
    # EDO : oscillateur harmonique
    def harmo(t, y): return [y[1], -y[0]]
    sol = integrate.solve_ivp(harmo, [0, 10], [1, 0],
                               method="RK45", t_eval=np.linspace(0,10,300))

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [interpolate]  Interpolation  —  scipy.interpolate
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Interpolation 1D, 2D et N-D, splines et approximations.
  POURQUOI     : Estimer des valeurs entre des points connus, lisser des courbes.
  CONTEXTE     : Resampling, lissage, reconstruction de signaux, géophysique.

  ── INTERPOLATION 1D ──────────────────────────────────────────────────────────────
    interpolate.interp1d(x, y)                   Interpolation linéaire 1D
    interpolate.interp1d(x, y, kind="linear")    Linéaire (défaut)
    interpolate.interp1d(x, y, kind="nearest")   Plus proche voisin
    interpolate.interp1d(x, y, kind="zero")      Escalier (ordre 0)
    interpolate.interp1d(x, y, kind="slinear")   Spline linéaire
    interpolate.interp1d(x, y, kind="quadratic") Spline quadratique
    interpolate.interp1d(x, y, kind="cubic")     Spline cubique
    interpolate.interp1d(x, y, kind=5)           Spline d'ordre 5
    interpolate.interp1d(x, y, bounds_error=True)  Erreur hors domaine (défaut)
    interpolate.interp1d(x, y, bounds_error=False) Silencieux hors domaine
    interpolate.interp1d(x, y, fill_value="extrapolate")  Extrapolation
    interpolate.interp1d(x, y, fill_value=(gauche, droite))  Valeurs de remplissage
    interpolate.interp1d(x, y, assume_sorted=True)  Optimisation si x trié
    f = interpolate.interp1d(x, y, kind="cubic")
    f(x_new)                                     Évalue l'interpolation
    # Interface moderne (recommandée)
    interpolate.make_interp_spline(x, y)         BSpline optimale
    interpolate.make_interp_spline(x, y, k=3)   Spline d'ordre k
    spl = interpolate.make_interp_spline(x, y, k=3)
    spl(x_new)                                   Évalue
    spl(x_new, nu=1)                             Première dérivée
    spl(x_new, nu=2)                             Deuxième dérivée

  ── SPLINES ───────────────────────────────────────────────────────────────────────
    interpolate.CubicSpline(x, y)                Spline cubique (pas de nœuds)
    interpolate.CubicSpline(x, y, bc_type="not-a-knot")  Condition aux bords
    interpolate.CubicSpline(x, y, bc_type="periodic")    Périodique
    interpolate.CubicSpline(x, y, bc_type="clamped")     Dérivée nulle aux bords
    interpolate.CubicSpline(x, y, bc_type="natural")     Dérivée seconde nulle
    cs = interpolate.CubicSpline(x, y)
    cs(x_new)                                    Évalue la spline
    cs(x_new, nu=1)                              Première dérivée
    cs(x_new, nu=2)                              Deuxième dérivée
    cs.integrate(a, b)                           Intégrale sur [a, b]
    cs.roots()                                   Racines de la spline
    interpolate.Akima1DInterpolator(x, y)        Spline Akima (lisse, locale)
    interpolate.PchipInterpolator(x, y)          PCHIP (préserve la monotonie)
    pchip = interpolate.PchipInterpolator(x, y)
    pchip(x_new)
    pchip.derivative()(x_new)                   Dérivée
    pchip.antiderivative()(x_new)               Primitive
    # Splines paramétriques
    interpolate.splrep(x, y)                     Représentation B-spline (nœuds, coeff, deg)
    interpolate.splrep(x, y, k=3)               Degré 3 (cubique, défaut)
    interpolate.splrep(x, y, s=0)               Interpolation exacte (s=lissage)
    interpolate.splrep(x, y, s=0.5)             Avec lissage
    tck = interpolate.splrep(x, y, k=3)
    interpolate.splev(x_new, tck)               Évalue la spline
    interpolate.splev(x_new, tck, der=1)        Dérivée
    interpolate.splint(a, b, tck)               Intégrale sur [a, b]
    interpolate.sproot(tck)                      Racines de la spline
    interpolate.splder(tck, n=1)                Dérive la spline
    interpolate.splantider(tck, n=1)            Intègre la spline
    # Courbes paramétriques
    tck, u = interpolate.splprep([x, y], k=3, s=0)  Courbe 2D paramétrique
    x_new, y_new = interpolate.splev(u_new, tck)
    # Classes de BSpline
    interpolate.BSpline(t, c, k)                Objet BSpline depuis t, c, k
    interpolate.make_lsq_spline(x, y, t, k=3)  BSpline moindres carrés

  ── INTERPOLATION 2D ET N-D ───────────────────────────────────────────────────────
    interpolate.interp2d(x, y, z)               Interpolation 2D (dépréciée)
    interpolate.RectBivariateSpline(x, y, z)    Spline 2D sur grille rectangulaire
    interpolate.RectBivariateSpline(x, y, z, kx=3, ky=3)  Degrés
    spl2d = interpolate.RectBivariateSpline(x, y, z)
    spl2d(x_new, y_new)                         Évalue
    spl2d.ev(xi, yi)                             Évalue sur points dispersés
    interpolate.SmoothBivariateSpline(x, y, z)  Spline 2D sur points dispersés
    interpolate.LSQBivariateSpline(x, y, z, tx, ty) Moindres carrés 2D
    interpolate.RegularGridInterpolator(        Interpolation N-D sur grille régulière
        (x, y, z), valeurs)
    interpolate.RegularGridInterpolator(
        points, values, method="linear")         Méthode : linear, nearest, slinear,
                                                 cubic, quintic, pchip
    interpolate.RegularGridInterpolator(
        points, values, bounds_error=False,
        fill_value=None)                         Extrapolation
    rgi = interpolate.RegularGridInterpolator((x,y,z), vals)
    rgi([[xi,yi,zi]])                            Évalue sur points
    interpolate.NearestNDInterpolator(points, values)   Plus proche voisin N-D
    interpolate.LinearNDInterpolator(points, values)    Linéaire N-D (triangulation)
    interpolate.CloughTocher2DInterpolator(pts, vals)   Cubique 2D (CT)
    interpolate.RBFInterpolator(points, values)         Fonctions de base radiale
    interpolate.RBFInterpolator(points, values, kernel="thin_plate_spline")
    interpolate.RBFInterpolator(points, values, kernel="multiquadric")
    interpolate.RBFInterpolator(points, values, kernel="gaussian")
    interpolate.RBFInterpolator(points, values, smoothing=0)  Interpolation exacte
    rbf = interpolate.RBFInterpolator(points, values)
    rbf(query_points)                            Évalue

  EXEMPLES     :
    # Spline cubique lisse
    cs = interpolate.CubicSpline(x, y)
    x_fine = np.linspace(x.min(), x.max(), 500)
    plt.plot(x_fine, cs(x_fine))
    # Grille 2D
    rgi = interpolate.RegularGridInterpolator((lon, lat), température)
    T_pts = rgi(np.column_stack([lon_pts, lat_pts]))

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [signal]  Traitement du signal  —  scipy.signal
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Filtrage, convolution, corrélation, transformées et spectres.
  POURQUOI     : Analyser et transformer des signaux temporels ou fréquentiels.
  CONTEXTE     : Audio, télécommunications, biomédicale, séries temporelles.

  ── CONVOLUTION ET CORRÉLATION ────────────────────────────────────────────────────
    signal.convolve(in1, in2)                    Convolution 1D
    signal.convolve(in1, in2, mode="full")       Mode full (taille n1+n2-1)
    signal.convolve(in1, in2, mode="same")       Taille max(n1,n2)
    signal.convolve(in1, in2, mode="valid")      Taille |n1-n2|+1
    signal.convolve(in1, in2, method="fft")      Via FFT (rapide pour grands signaux)
    signal.convolve(in1, in2, method="direct")   Directe (rapide pour petits noyaux)
    signal.convolve(in1, in2, method="auto")     Choisit automatiquement
    signal.convolve2d(in1, in2)                  Convolution 2D
    signal.fftconvolve(in1, in2)                 Convolution via FFT (toujours)
    signal.oaconvolve(in1, in2)                  Convolution overlap-add (très grands)
    signal.correlate(in1, in2)                   Corrélation croisée 1D
    signal.correlate(in1, in2, mode="full")      Mode full
    signal.correlate2d(in1, in2)                 Corrélation croisée 2D
    signal.correlation_lags(n1, n2, mode="full") Décalages correspondants

  ── FILTRES NUMÉRIQUES ────────────────────────────────────────────────────────────
    # Conception de filtres
    signal.butter(N, Wn)                         Filtre Butterworth passe-bas
    signal.butter(N, Wn, btype="low")            Passe-bas (défaut)
    signal.butter(N, Wn, btype="high")           Passe-haut
    signal.butter(N, [Wn1,Wn2], btype="band")   Passe-bande
    signal.butter(N, [Wn1,Wn2], btype="bandstop") Coupe-bande
    signal.butter(N, Wn, fs=Fs)                  Fréquence de coupure en Hz
    signal.butter(N, Wn, output="ba")            Coefficients b, a
    signal.butter(N, Wn, output="sos")           Sections du second ordre (recommandé)
    signal.butter(N, Wn, output="zpk")           Zéros, pôles, gain
    signal.cheby1(N, rp, Wn)                     Chebyshev type I (ondulation passe)
    signal.cheby2(N, rs, Wn)                     Chebyshev type II (ondulation coupe)
    signal.ellip(N, rp, rs, Wn)                  Elliptique (Cauer)
    signal.bessel(N, Wn)                         Bessel (phase linéaire)
    signal.firwin(numtaps, cutoff)               FIR fenêtré passe-bas
    signal.firwin(numtaps, cutoff, window="hamming")
    signal.firwin(numtaps, [low,high], pass_zero=False)  Passe-bande FIR
    signal.firwin2(numtaps, freq, gain)          FIR à réponse fréquentielle donnée
    signal.remez(numtaps, bands, desired)        FIR algorithme de Remez
    signal.minimum_phase(h)                      FIR à phase minimale
    signal.iirfilter(N, Wn, btype="low", ftype="butter")  Interface unifiée IIR
    signal.iirdesign(wp, ws, gpass, gstop)       Design par gabarits
    signal.buttord(wp, ws, gpass, gstop)         Ordre Butterworth minimal
    signal.cheb1ord(wp, ws, gpass, gstop)        Ordre Chebyshev I minimal
    signal.cheb2ord(wp, ws, gpass, gstop)        Ordre Chebyshev II minimal
    signal.ellipord(wp, ws, gpass, gstop)        Ordre elliptique minimal
    signal.kaiserord(ripple, width)              Ordre FIR Kaiser

    # Application de filtres
    b, a = signal.butter(4, 0.2)
    signal.lfilter(b, a, x)                      Filtrage causal (en temps réel)
    signal.lfilter(b, a, x, axis=0)             Sur l'axe 0
    signal.lfilter(b, a, x, zi=zi_init)         Avec conditions initiales
    sos = signal.butter(4, 0.2, output="sos")
    signal.sosfilt(sos, x)                       Filtrage SOS (plus stable)
    signal.sosfilt(sos, x, zi=zi_init)          Avec conditions initiales
    signal.filtfilt(b, a, x)                     Filtrage zéro-phase (avant+arrière)
    signal.filtfilt(b, a, x, padlen=150)         Longueur de padding
    signal.sosfiltfilt(sos, x)                   Filtrage zéro-phase SOS (recommandé)
    signal.lfilter_zi(b, a)                      Conditions initiales steady-state
    signal.sosfilt_zi(sos)                       Conditions initiales SOS
    signal.detrend(x)                            Supprime la tendance linéaire
    signal.detrend(x, type="constant")           Supprime la moyenne
    signal.detrend(x, type="linear")             Supprime la tendance linéaire
    signal.medfilt(x, kernel_size=3)             Filtre médian
    signal.medfilt2d(image, kernel_size=3)       Filtre médian 2D
    signal.wiener(x, mysize=5)                   Filtre de Wiener adaptatif
    signal.savgol_filter(x, window_length=11, polyorder=3)  Savitzky-Golay
    signal.savgol_filter(x, 11, 3, deriv=1)     Avec dérivée

  ── ANALYSE SPECTRALE ─────────────────────────────────────────────────────────────
    signal.periodogram(x, fs=Fs)                 Périodogramme
    signal.periodogram(x, fs=Fs, window="hann")  Avec fenêtre
    signal.periodogram(x, fs=Fs, nfft=1024)     Avec zero-padding
    signal.periodogram(x, fs=Fs, scaling="density")  PSD (défaut)
    signal.periodogram(x, fs=Fs, scaling="spectrum") Puissance du spectre
    f, Pxx = signal.periodogram(x, fs=Fs)
    signal.welch(x, fs=Fs)                       Méthode de Welch (réduit la variance)
    signal.welch(x, fs=Fs, nperseg=256)          Longueur des segments
    signal.welch(x, fs=Fs, noverlap=128)         Chevauchement
    signal.welch(x, fs=Fs, window="hann")        Fenêtre
    signal.welch(x, fs=Fs, nfft=1024)           Zero-padding
    f, Pxx = signal.welch(x, fs=Fs)
    signal.csd(x, y, fs=Fs)                      Densité spectrale croisée
    signal.coherence(x, y, fs=Fs)               Cohérence
    signal.spectrogram(x, fs=Fs)                 Spectrogramme STFT
    signal.spectrogram(x, fs=Fs, nperseg=256)    Longueur de segment
    signal.spectrogram(x, fs=Fs, noverlap=128)   Chevauchement
    f, t, Sxx = signal.spectrogram(x, fs=Fs)
    signal.lombscargle(x, y, freqs)              Périodogramme de Lomb-Scargle
    signal.stft(x, fs=Fs)                        Transformée de Fourier à court terme
    signal.istft(Zxx, fs=Fs)                     STFT inverse

  ── FENÊTRES ──────────────────────────────────────────────────────────────────────
    signal.get_window("hann", N)                 Fenêtre de Hann
    signal.get_window("hamming", N)              Fenêtre de Hamming
    signal.get_window("blackman", N)             Fenêtre de Blackman
    signal.get_window("bartlett", N)             Fenêtre de Bartlett
    signal.get_window("flattop", N)              Fenêtre flat-top
    signal.get_window("boxcar", N)               Fenêtre rectangulaire
    signal.get_window("kaiser", N, beta=8.6)     Fenêtre de Kaiser
    signal.get_window("tukey", N, alpha=0.5)     Fenêtre de Tukey
    signal.get_window("gaussian", N, std=7)      Fenêtre gaussienne
    signal.get_window("dpss", N, NW=4)          DPSS/Slepian
    signal.hann(N), signal.hamming(N)            Accès direct aux fenêtres
    signal.blackman(N), signal.bartlett(N)
    signal.flattop(N), signal.boxcar(N)
    signal.kaiser(N, beta=8.6)
    signal.windows.dpss(N, NW=4, Kmax=6)        DPSS multitaper

  ── DÉTECTION ET ANALYSE ──────────────────────────────────────────────────────────
    signal.find_peaks(x)                         Détecte les pics
    signal.find_peaks(x, height=0.5)             Avec hauteur minimale
    signal.find_peaks(x, distance=10)            Distance minimale entre pics
    signal.find_peaks(x, prominence=0.3)         Proéminence minimale
    signal.find_peaks(x, width=5)               Largeur minimale
    peaks, props = signal.find_peaks(x, height=0.5, prominence=0.3)
    props["peak_heights"]                        Hauteurs des pics
    signal.peak_prominences(x, peaks)            Proéminences des pics
    signal.peak_widths(x, peaks, rel_height=0.5) Largeurs des pics
    signal.argrelmax(x)                          Maxima relatifs (ancienne API)
    signal.argrelmin(x)                          Minima relatifs
    signal.argrelextrema(x, np.greater)         Extrema avec comparateur
    signal.hilbert(x)                            Transformée de Hilbert → signal analytique
    signal.hilbert(x, N=512)                     Avec zero-padding
    signal.envelope = np.abs(signal.hilbert(x)) # Enveloppe du signal
    signal.resample(x, num)                      Rééchantillonne à num points (FFT)
    signal.resample_poly(x, up, down)            Rééchantillonnage polyphase
    signal.resample_poly(x, up, down, window=("kaiser",5))
    signal.decimate(x, q)                        Décime par facteur q
    signal.decimate(x, q, ftype="iir")           Type de filtre anti-repliement
    signal.upfirdn(h, x, up=1, down=1)          Filtre FIR + rééchantillonnage
    signal.zpk2tf(z, p, k)                       Zéros/pôles/gain → b,a
    signal.tf2zpk(b, a)                          b,a → zéros/pôles/gain
    signal.sos2tf(sos)                           SOS → b,a
    signal.tf2sos(b, a)                          b,a → SOS
    signal.freqz(b, a, fs=Fs)                    Réponse en fréquence
    signal.sosfreqz(sos, fs=Fs)                  Réponse en fréquence (SOS)
    signal.freqs(b, a, worN)                     Réponse en fréquence analogique
    signal.group_delay((b, a))                   Délai de groupe
    signal.bode(system)                          Diagramme de Bode
    signal.chirp(t, f0, t1, f1)                  Signal chirp (fréquence variable)
    signal.gausspulse(t, fc=1000)               Impulsion gaussienne modulée
    signal.sweep_poly(t, poly)                   Chirp à phase polynomiale
    signal.unit_impulse(shape)                   Impulsion unité
    signal.square(t)                             Signal carré
    signal.sawtooth(t)                           Signal en dents de scie

  EXEMPLES     :
    # Filtrage passe-bas Butterworth zéro-phase
    sos = signal.butter(4, 50, btype="low", fs=1000, output="sos")
    x_filt = signal.sosfiltfilt(sos, x)
    # Détection de pics
    peaks, _ = signal.find_peaks(x, height=0.5, distance=20, prominence=0.1)
    # Spectrogramme
    f, t, Sxx = signal.spectrogram(x, fs=1000, nperseg=256)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [fft]  Transformées de Fourier  —  scipy.fft
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : FFT plus complète et performante que numpy.fft, avec plans et workers.
  POURQUOI     : Calculs FFT optimisés, support multi-thread, types avancés.
  CONTEXTE     : Traitement du signal, images, convolutions rapides.

  FONCTIONS PRINCIPALES :
    fft.fft(x)                                   FFT 1D complexe
    fft.fft(x, n=512)                            Avec zero-padding
    fft.fft(x, axis=0)                           Sur l'axe 0
    fft.fft(x, workers=4)                        Parallèle (multi-thread)
    fft.ifft(X)                                  FFT inverse 1D
    fft.rfft(x)                                  FFT réelle (spectre positif uniquement)
    fft.irfft(X)                                 FFT réelle inverse
    fft.irfft(X, n=len(x))                       Avec taille de sortie
    fft.hfft(x)                                  FFT signal hermitien
    fft.ihfft(X)                                 FFT hermitien inverse
    fft.fft2(x)                                  FFT 2D
    fft.ifft2(X)                                 FFT 2D inverse
    fft.rfft2(x)                                 FFT 2D réelle
    fft.irfft2(X)                                FFT 2D réelle inverse
    fft.fftn(x)                                  FFT N-D
    fft.ifftn(X)                                 FFT N-D inverse
    fft.rfftn(x)                                 FFT N-D réelle
    fft.irfftn(X)                                FFT N-D réelle inverse
    fft.fftshift(X)                              Déplace fréquence 0 au centre
    fft.ifftshift(X)                             Inverse du fftshift
    fft.fftfreq(n, d=1)                          Fréquences associées
    fft.rfftfreq(n, d=1)                         Fréquences pour rfft
    fft.next_fast_len(n)                         Prochain entier FFT rapide
    fft.next_fast_len(n, real=True)              Pour rfft
    # Plans (optimisation pour appels répétés)
    with fft.set_workers(4):                     Contexte multi-thread
        résultat = fft.fft(x)
    fft.get_workers()                            Nombre de workers actuels

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [spatial]  Structures spatiales  —  scipy.spatial
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Triangulation, arbres de recherche, enveloppes convexes, distances.
  POURQUOI     : Recherche de voisins, calcul de distances, géométrie computationnelle.
  CONTEXTE     : Géospatial, vision par ordinateur, clustering, graphes.

  ── ARBRES DE RECHERCHE ───────────────────────────────────────────────────────────
    spatial.KDTree(points)                       KD-tree pour recherche de voisins
    spatial.KDTree(points, leafsize=10)          Taille des feuilles
    tree = spatial.KDTree(points)
    tree.query(x, k=1)                           k plus proches voisins
    tree.query(x, k=5)                           5 plus proches voisins
    tree.query(x, k=1, p=2)                      Distance L2 (défaut)
    tree.query(x, k=1, p=1)                      Distance L1
    tree.query(x, k=1, p=np.inf)               Distance L∞
    dist, idx = tree.query(x, k=3)
    tree.query_ball_point(x, r)                  Points dans un rayon r
    tree.query_ball_tree(tree2, r)               Paires entre deux arbres dans r
    tree.query_pairs(r)                          Toutes les paires dans r
    tree.count_neighbors(tree2, r)               Compte des paires
    tree.sparse_distance_matrix(tree2, r)        Matrice de distances creuse
    spatial.cKDTree(points)                      Version C (plus rapide, alias)
    # KD-tree avec des performances identiques depuis scipy 1.7

  ── DISTANCES ─────────────────────────────────────────────────────────────────────
    spatial.distance.euclidean(u, v)             Distance euclidienne
    spatial.distance.cityblock(u, v)             Distance Manhattan (L1)
    spatial.distance.cosine(u, v)                Distance cosinus (1 - similarité)
    spatial.distance.correlation(u, v)           Distance de corrélation
    spatial.distance.chebyshev(u, v)             Distance Chebyshev (L∞)
    spatial.distance.minkowski(u, v, p=3)        Distance de Minkowski
    spatial.distance.mahalanobis(u, v, VI)       Distance de Mahalanobis
    spatial.distance.hamming(u, v)               Distance de Hamming (binaire)
    spatial.distance.jaccard(u, v)               Distance de Jaccard (sets)
    spatial.distance.rogerstanimoto(u, v)        Rogers-Tanimoto
    spatial.distance.canberra(u, v)              Distance de Canberra
    spatial.distance.braycurtis(u, v)            Bray-Curtis
    spatial.distance.directed_hausdorff(u, v)    Distance de Hausdorff
    # Matrices de distances (cdist et pdist)
    spatial.distance.cdist(XA, XB)              Distances toutes paires XA × XB
    spatial.distance.cdist(XA, XB, metric="euclidean")
    spatial.distance.cdist(XA, XB, metric="cosine")
    spatial.distance.cdist(XA, XB, metric="minkowski", p=3)
    spatial.distance.pdist(X)                   Distances intra-set (forme condensée)
    spatial.distance.pdist(X, metric="euclidean")
    spatial.distance.squareform(distmat)         Condensée ↔ carrée
    # Trouver les paires les plus proches
    D = spatial.distance.pdist(X)
    D_sq = spatial.distance.squareform(D)

  ── TRIANGULATION ET GÉOMÉTRIE ────────────────────────────────────────────────────
    spatial.Delaunay(points)                     Triangulation de Delaunay
    tri = spatial.Delaunay(points)
    tri.simplices                                Indices des triangles
    tri.neighbors                                Triangles voisins
    tri.find_simplex(p)                          Trouve le triangle contenant p
    tri.convex_hull                              Enveloppe convexe (indices)
    spatial.ConvexHull(points)                   Enveloppe convexe
    hull = spatial.ConvexHull(points)
    hull.vertices                                Indices des sommets
    hull.simplices                               Facettes
    hull.area                                    Aire (2D) ou surface (3D)
    hull.volume                                  Volume (3D) ou aire (2D)
    hull.equations                               Équations des hyperplans
    spatial.Voronoi(points)                      Diagramme de Voronoï
    vor = spatial.Voronoi(points)
    vor.vertices                                 Coordonnées des sommets
    vor.regions                                  Régions (listes d'indices)
    vor.ridge_points                             Paires de points par arête
    vor.ridge_vertices                           Sommets de chaque arête
    vor.point_region                             Indice de région par point
    spatial.voronoi_plot_2d(vor)                 Trace le diagramme
    spatial.SphericalVoronoi(points)             Voronoï sur sphère
    spatial.geometric_slerp(start, end, t)       Interpolation sphérique
    spatial.convex_hull_plot_2d(hull)            Trace l'enveloppe convexe
    spatial.delaunay_plot_2d(tri)                Trace la triangulation

  ── TRANSFORMATIONS ───────────────────────────────────────────────────────────────
    spatial.transform.Rotation.from_euler("xyz", angles)    Rotation depuis Euler
    spatial.transform.Rotation.from_matrix(R)               Depuis matrice
    spatial.transform.Rotation.from_quat(q)                 Depuis quaternion
    spatial.transform.Rotation.from_rotvec(v)               Depuis vecteur rotation
    rot = spatial.transform.Rotation.from_euler("z", 45, degrees=True)
    rot.apply(points)                            Applique la rotation
    rot.as_matrix()                              Vers matrice
    rot.as_quat()                                Vers quaternion
    rot.as_rotvec()                              Vers vecteur rotation
    rot.as_euler("xyz")                          Vers angles d'Euler
    rot.inv()                                    Rotation inverse
    rot1 * rot2                                  Composition de rotations
    spatial.transform.Slerp(times, rotations)    Interpolation sphérique de rotations
    spatial.transform.RotationSpline(times, rotations)  Spline de rotations

  EXEMPLES     :
    # k plus proches voisins
    tree = spatial.KDTree(X_train)
    dist, idx = tree.query(X_test, k=5)
    # Matrice de distances cosinus
    D = spatial.distance.cdist(embeddings_A, embeddings_B, metric="cosine")

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sparse]  Matrices creuses  —  scipy.sparse
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Stockage et opérations sur matrices avec la plupart d'éléments nuls.
  POURQUOI     : Économiser la mémoire et accélérer les calculs sur grandes matrices.
  CONTEXTE     : NLP (TF-IDF), graphes, FEM, ML grandes dimensions.

  ── FORMATS DE STOCKAGE ───────────────────────────────────────────────────────────
    sparse.csr_matrix(data)                      Compressed Sparse Row (opérations rapides)
    sparse.csc_matrix(data)                      Compressed Sparse Column
    sparse.coo_matrix(data)                      COOrdinate (construction rapide)
    sparse.lil_matrix((m, n))                    List of Lists (modification rapide)
    sparse.dok_matrix((m, n))                    Dictionary of Keys
    sparse.bsr_matrix(data)                      Block Sparse Row
    sparse.dia_matrix(data)                      Diagonal Storage
    # Construction depuis des données
    sparse.coo_matrix((data, (row, col)), shape=(m,n))
    sparse.csr_matrix((data, indices, indptr), shape=(m,n))
    sparse.eye(n)                                Identité creuse
    sparse.eye(m, n, k=0)                        Identité creuse décalée
    sparse.diags([d1,d2,d3], [0,1,-1])          Matrice diagonale creuse
    sparse.diags(diagonale, 0)                   Diagonale principale
    sparse.block_diag([A, B, C])                 Matrice bloc-diagonale creuse
    sparse.bmat([[A, B],[C, D]])                  Assemblage par blocs
    sparse.random(m, n, density=0.1)             Matrice creuse aléatoire
    sparse.rand(m, n, density=0.1)              Alias
    sparse.vstack([A, B])                        Empile verticalement
    sparse.hstack([A, B])                        Empile horizontalement
    # Classe moderne (scipy 1.7+)
    from scipy.sparse import csr_array, csc_array, coo_array
    sparse.csr_array((data, (row, col)), shape=(m,n))

  MÉTHODES DES MATRICES CREUSES :
    A.toarray()                                  Convertit en dense (ndarray)
    A.todense()                                  Convertit en matrix (np.matrix)
    A.tocsr()                                    Convertit en CSR
    A.tocsc()                                    Convertit en CSC
    A.tocoo()                                    Convertit en COO
    A.tolil()                                    Convertit en LIL
    A.nnz                                        Nombre d'éléments non-nuls
    A.shape                                      Dimensions
    A.dtype                                      Type des données
    A.T                                          Transposée
    A.H                                          Conjuguée transposée
    A.conj()                                     Conjuguée
    A.copy()                                     Copie
    A.diagonal()                                 Diagonale principale
    A.sum()                                      Somme de tous les éléments
    A.sum(axis=0)                               Somme par colonne
    A.mean()                                     Moyenne
    A.max(), A.min()                             Maximum, minimum
    A.multiply(B)                                Produit élément par élément
    A.dot(B)                                     Produit matriciel
    A @ B                                        Produit matriciel (opérateur)
    A.power(n)                                   Puissance élément par élément
    A.eliminate_zeros()                          Supprime les zéros explicites
    A.sorted_indices()                           Trie les indices
    A.check_format()                             Vérifie la cohérence du format
    sparse.issparse(A)                           Vrai si matrice creuse
    sparse.isspmatrix_csr(A)                     Vrai si CSR

  ALGÈBRE LINÉAIRE CREUSE :
    from scipy.sparse import linalg as spla
    spla.spsolve(A, b)                           Résout Ax = b (direct)
    spla.spsolve_triangular(A, b, lower=True)    Triangulaire
    spla.factorized(A)                           Factorisation LU (callable)
    spla.splu(A)                                 LU (SuperLU)
    spla.spilu(A)                                LU incomplet (préconditionneur)
    spla.cg(A, b)                                Gradient conjugué
    spla.cg(A, b, tol=1e-8, maxiter=1000)       Avec tolérance
    spla.cg(A, b, M=préconditionneur)           Avec préconditionneur
    spla.cgne(A, b)                              CG normale équations
    spla.cgnr(A, b)                              CG résidus normaux
    spla.bicg(A, b)                              Bi-gradient conjugué
    spla.bicgstab(A, b)                          BiCGSTAB
    spla.gmres(A, b)                             GMRES
    spla.gmres(A, b, restart=30)                 GMRES avec restart
    spla.lgmres(A, b)                            LGMRES (variante)
    spla.minres(A, b)                            MINRES (symétrique)
    spla.qmr(A, b)                               QMR
    spla.gcrotmk(A, b)                           GCROTmk
    spla.tfqmr(A, b)                             TFQMR
    spla.eigs(A, k=6)                            k valeurs propres (ARPACK)
    spla.eigs(A, k=6, which="LM")               Les plus grandes en module
    spla.eigs(A, k=6, which="SM")               Les plus petites en module
    spla.eigs(A, k=6, which="LR")               Plus grande partie réelle
    spla.eigs(A, k=6, sigma=0)                  Proches de sigma
    spla.eigsh(A, k=6)                           Valeurs propres (symétrique)
    spla.svds(A, k=6)                            k plus grandes valeurs singulières
    spla.svds(A, k=6, which="LM")               Plus grandes (défaut)
    spla.svds(A, k=6, which="SM")               Plus petites
    spla.norm(A)                                 Norme de la matrice creuse
    spla.inv(A)                                  Inverse (retourne une matrice creuse)
    spla.LinearOperator((m,n), matvec=f)         Opérateur linéaire abstrait

  EXEMPLES     :
    # TF-IDF matrix produit creux
    from sklearn.feature_extraction.text import TfidfVectorizer
    X = TfidfVectorizer().fit_transform(corpus)  # Déjà creux (CSR)
    # Résoudre un grand système creux
    x = spla.spsolve(A_creux, b)
    # SVD tronquée
    U, s, Vt = spla.svds(X, k=50)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ndimage]  Traitement d'images N-D  —  scipy.ndimage
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Filtrage, morphologie, mesures et transformations sur images N-D.
  POURQUOI     : Prétraitement d'images, segmentation, extraction de features.
  CONTEXTE     : Vision par ordinateur, imagerie médicale, microscopie.

  ── FILTRES DE LISSAGE ────────────────────────────────────────────────────────────
    ndimage.gaussian_filter(img, sigma=2)        Filtre gaussien
    ndimage.gaussian_filter(img, sigma=[2,1])    Sigma différent par axe
    ndimage.gaussian_filter(img, sigma=2, mode="reflect")  Mode de bord
    ndimage.gaussian_filter(img, sigma=2, truncate=4.0)   Troncature
    ndimage.uniform_filter(img, size=3)          Filtre uniforme (moyenne)
    ndimage.uniform_filter(img, size=[3,5])      Taille différente par axe
    ndimage.median_filter(img, size=3)           Filtre médian
    ndimage.percentile_filter(img, 75, size=3)   Filtre percentile
    ndimage.rank_filter(img, rank=5, size=3)     Filtre de rang
    ndimage.maximum_filter(img, size=3)          Filtre maximum
    ndimage.minimum_filter(img, size=3)          Filtre minimum
    ndimage.convolve(img, noyau)                 Convolution N-D
    ndimage.correlate(img, noyau)                Corrélation N-D
    ndimage.sobel(img, axis=0)                   Filtre de Sobel (bords)
    ndimage.laplace(img)                         Filtre laplacien
    ndimage.gaussian_laplace(img, sigma=1)       Laplacien de la gaussienne
    ndimage.gaussian_gradient_magnitude(img, sigma=1)  Magnitude du gradient
    ndimage.prewitt(img, axis=0)                 Filtre de Prewitt

  ── MORPHOLOGIE ───────────────────────────────────────────────────────────────────
    ndimage.binary_erosion(img)                  Érosion binaire
    ndimage.binary_erosion(img, structure=se)    Avec élément structurant
    ndimage.binary_dilation(img)                 Dilatation binaire
    ndimage.binary_opening(img)                  Ouverture (érosion puis dilatation)
    ndimage.binary_closing(img)                  Fermeture (dilatation puis érosion)
    ndimage.binary_fill_holes(img)               Remplissage des trous
    ndimage.binary_hit_or_miss(img, se1, se2)   Hit-or-miss
    ndimage.grey_erosion(img, size=3)            Érosion en niveaux de gris
    ndimage.grey_dilation(img, size=3)           Dilatation en niveaux de gris
    ndimage.grey_opening(img, size=3)            Ouverture en niveaux de gris
    ndimage.grey_closing(img, size=3)            Fermeture en niveaux de gris
    ndimage.morphological_gradient(img, size=3)  Gradient morphologique
    ndimage.morphological_laplace(img, size=3)   Laplacien morphologique
    ndimage.white_tophat(img, size=3)            Chapeau haut-de-forme blanc
    ndimage.black_tophat(img, size=3)            Chapeau haut-de-forme noir
    ndimage.generate_binary_structure(2, 1)      Élément structurant 2D (croix)
    ndimage.generate_binary_structure(2, 2)      Élément structurant 2D (carré)
    ndimage.iterate_structure(se, 3)             Itère l'élément structurant

  ── MESURES ET LABELS ─────────────────────────────────────────────────────────────
    ndimage.label(img)                           Étiquette les régions connexes
    ndimage.label(img, structure=se)             Avec connexité personnalisée
    labeled, n_features = ndimage.label(img)
    n_features                                   Nombre de régions
    ndimage.find_objects(labeled)                Bounding boxes des régions
    ndimage.center_of_mass(img)                  Centre de masse
    ndimage.center_of_mass(img, labeled, index=[1,2,3])  Par région
    ndimage.sum(img, labeled, index=[1,2])       Somme par région
    ndimage.mean(img, labeled, index=[1,2])      Moyenne par région
    ndimage.maximum(img, labeled, index=[1,2])   Maximum par région
    ndimage.minimum(img, labeled, index=[1,2])   Minimum par région
    ndimage.variance(img, labeled, index=[1,2])  Variance par région
    ndimage.standard_deviation(img, labeled, index=[1,2])
    ndimage.histogram(img, min, max, bins)       Histogramme
    ndimage.watershed_ift(img, marqueurs)        Segmentation watershed

  ── TRANSFORMATIONS GÉOMÉTRIQUES ─────────────────────────────────────────────────
    ndimage.rotate(img, angle=45)                Rotation
    ndimage.rotate(img, angle=45, reshape=True)  Redimensionne pour contenir l'image
    ndimage.rotate(img, angle=45, order=3)       Interpolation spline d'ordre 3
    ndimage.zoom(img, zoom=2)                    Zoom
    ndimage.zoom(img, zoom=[2,1])               Zoom différent par axe
    ndimage.shift(img, shift=[10,5])             Décalage
    ndimage.affine_transform(img, matrix)        Transformation affine
    ndimage.map_coordinates(img, coords)         Remap de coordonnées
    ndimage.map_coordinates(img, coords, order=3) Avec interpolation

  EXEMPLES     :
    # Segmentation d'objets
    img_binaire = img > 128
    labeled, n = ndimage.label(img_binaire)
    tailles = ndimage.sum(img_binaire, labeled, range(1, n+1))
    # Lissage + bords
    img_lissé = ndimage.gaussian_filter(img, sigma=1)
    bords = ndimage.sobel(img_lissé, axis=0)**2 + ndimage.sobel(img_lissé, axis=1)**2

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [cluster]  Clustering  —  scipy.cluster
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : K-means vectoriel et clustering hiérarchique (agglomératif).
  POURQUOI     : Grouper des données non étiquetées, analyse exploratoire.
  CONTEXTE     : Segmentation, compression, analyse de données.

  ── K-MEANS VECTORIEL ─────────────────────────────────────────────────────────────
    from scipy.cluster.vq import kmeans, vq, whiten
    cluster.vq.whiten(données)                   Normalise les features
    données_w = cluster.vq.whiten(données)       (division par std)
    cluster.vq.kmeans(données, k)                K-means (k centres)
    cluster.vq.kmeans(données, k, iter=10)       Nombre d'itérations
    cluster.vq.kmeans(données, k, thresh=1e-5)   Seuil de convergence
    centres, distortion = cluster.vq.kmeans(données, k)
    cluster.vq.kmeans2(données, k)               K-means avec initialisation avancée
    cluster.vq.kmeans2(données, k, iter=10)
    cluster.vq.kmeans2(données, k, minit="points")  Init depuis points aléatoires
    cluster.vq.kmeans2(données, k, minit="++")   Init k-means++ (recommandé)
    cluster.vq.kmeans2(données, k, minit="matrix") Init depuis matrice fournie
    centres, labels = cluster.vq.kmeans2(données, k)
    cluster.vq.vq(données, centres)             Assigne chaque point au centre le + proche
    codes, dist = cluster.vq.vq(données, centres)

  ── CLUSTERING HIÉRARCHIQUE ───────────────────────────────────────────────────────
    from scipy.cluster.hierarchy import linkage, dendrogram, fcluster
    cluster.hierarchy.linkage(données, method="ward")         Linkage de Ward
    cluster.hierarchy.linkage(données, method="complete")     Lien complet
    cluster.hierarchy.linkage(données, method="average")      Lien moyen (UPGMA)
    cluster.hierarchy.linkage(données, method="single")       Lien simple
    cluster.hierarchy.linkage(données, method="weighted")     Lien pondéré
    cluster.hierarchy.linkage(données, method="centroid")     Centroïde
    cluster.hierarchy.linkage(données, method="median")       Médiane
    cluster.hierarchy.linkage(données, metric="euclidean")    Distance euclidienne
    cluster.hierarchy.linkage(données, metric="cosine")       Distance cosinus
    cluster.hierarchy.linkage(D_condensée, method="ward")     Depuis matrice de dist.
    Z = cluster.hierarchy.linkage(données, method="ward")
    Z.shape                                      (n-1, 4) : [i,j,dist,count]
    cluster.hierarchy.dendrogram(Z)              Trace le dendrogramme
    cluster.hierarchy.dendrogram(Z, truncate_mode="level", p=5)
    cluster.hierarchy.dendrogram(Z, color_threshold=5)
    cluster.hierarchy.dendrogram(Z, labels=noms)
    cluster.hierarchy.dendrogram(Z, orientation="left")
    cluster.hierarchy.fcluster(Z, t=5, criterion="maxclust")  k clusters
    cluster.hierarchy.fcluster(Z, t=1.5, criterion="distance") Par distance
    cluster.hierarchy.fcluster(Z, t=0.5, criterion="inconsistent")
    labels = cluster.hierarchy.fcluster(Z, t=k, criterion="maxclust")
    cluster.hierarchy.fclusterdata(données, t, criterion="maxclust")  Tout en un
    cluster.hierarchy.cut_tree(Z, n_clusters=[2,3,5])  Plusieurs coupes
    cluster.hierarchy.inconsistent(Z)            Mesure d'inconsistance
    cluster.hierarchy.maxinconsts(Z, R)          Max inconsistance par cluster
    cluster.hierarchy.maxdists(Z)                Distance max par cluster
    cluster.hierarchy.leaders(Z, labels)         Représentants des clusters
    cluster.hierarchy.cophenet(Z, pdist_X)       Coefficient cophénétique
    cluster.hierarchy.is_valid_linkage(Z)        Vérifie la matrice de linkage
    cluster.hierarchy.num_obs_linkage(Z)         Nombre d'observations
    cluster.hierarchy.to_tree(Z)                 Convertit en arbre
    cluster.hierarchy.leaves_list(Z)             Ordre des feuilles
    cluster.hierarchy.optimal_leaf_ordering(Z, données)  Réordonne les feuilles

  EXEMPLES     :
    # Clustering hiérarchique + dendrogramme
    Z = cluster.hierarchy.linkage(données, method="ward")
    plt.figure(figsize=(12, 5))
    cluster.hierarchy.dendrogram(Z)
    labels = cluster.hierarchy.fcluster(Z, t=5, criterion="maxclust")
    # K-means
    données_w = cluster.vq.whiten(données)
    centres, _ = cluster.vq.kmeans(données_w, 3)
    codes, _ = cluster.vq.vq(données_w, centres)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [io]  Lecture/écriture de fichiers  —  scipy.io
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lit et écrit des fichiers de formats scientifiques variés.
  POURQUOI     : Interopérabilité avec MATLAB, Fortran, IDL, et autres outils.
  CONTEXTE     : Collaboration inter-langages, données expérimentales, archives.

  MATLAB :
    io.loadmat("fichier.mat")                    Charge un fichier MATLAB (.mat)
    io.loadmat("fichier.mat", squeeze_me=True)   Supprime dimensions inutiles
    io.loadmat("fichier.mat", mat_dtype=True)    Conserve les types MATLAB
    io.savemat("fichier.mat", {"var1": arr1})    Sauvegarde en format MATLAB
    io.savemat("fichier.mat", mdict, do_compression=True)
    io.whosmat("fichier.mat")                    Liste les variables sans charger

  FORTRAN / NETCDF :
    io.FortranFile("fichier.f", "r")             Fichier Fortran binaire non formaté
    ff = io.FortranFile("fichier.f", "r")
    ff.read_record(dtype=float)                  Lit un enregistrement
    ff.write_record(arr)                         Écrit un enregistrement
    io.netcdf_file("fichier.nc", "r")            Fichier NetCDF (basique)

  IDL :
    io.readsav("fichier.sav")                    Lit un fichier IDL/GDL .sav
    io.readsav("fichier.sav", verbose=True)      Avec informations

  ONDES :
    io.wavfile.read("audio.wav")                 Lit un fichier WAV
    rate, data = io.wavfile.read("audio.wav")
    io.wavfile.write("audio.wav", rate, data)    Écrit un fichier WAV

  ARFF :
    io.arff.loadarff("fichier.arff")             Lit un fichier ARFF (Weka)
    data, meta = io.arff.loadarff("fichier.arff")

  EXEMPLES     :
    # Charger données MATLAB
    mat = io.loadmat("expérience.mat", squeeze_me=True)
    temps = mat["t"]
    signal_x = mat["signal"]

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [special]  Fonctions mathématiques spéciales  —  scipy.special
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Fonctions mathématiques spéciales : gamma, Bessel, erf, etc.
  POURQUOI     : Calculs scientifiques avancés impossibles avec numpy seul.
  CONTEXTE     : Physique, statistiques, théorie des probabilités.

  FONCTIONS GAMMA :
    special.gamma(x)                             Fonction gamma Γ(x)
    special.gammaln(x)                           log(|Γ(x)|)
    special.gammasgn(x)                          Signe de Γ(x)
    special.gammainc(a, x)                       Gamma incomplet régularisé
    special.gammaincc(a, x)                      Gamma incomplet complémentaire
    special.gammaincinv(a, y)                    Inverse de gammainc
    special.gammainccinv(a, y)                   Inverse de gammaincc
    special.beta(a, b)                           Fonction beta B(a,b)
    special.betaln(a, b)                         log(|B(a,b)|)
    special.betainc(a, b, x)                     Beta incomplète régularisée
    special.betaincinv(a, b, y)                  Inverse de betainc
    special.factorial(n)                         n! (flottant)
    special.comb(n, k)                           Combinaisons C(n,k)
    special.perm(n, k)                           Permutations P(n,k)
    special.binom(n, k)                          Coefficient binomial
    special.digamma(x)                           Digamma ψ(x) = Γ'(x)/Γ(x)
    special.polygamma(n, x)                      Polygamma d^n/dx^n ψ(x)

  FONCTIONS D'ERREUR :
    special.erf(x)                               Fonction d'erreur erf(x)
    special.erfc(x)                              Complémentaire erfc(x) = 1-erf(x)
    special.erfcinv(y)                           Inverse de erfc
    special.erfinv(y)                            Inverse de erf
    special.erfi(x)                              Imaginaire erf (erfi)
    special.erfcx(x)                             erfc(x)*e^(x²) (version mise à l'échelle)
    special.ndtr(x)                              CDF normale standard Φ(x)
    special.ndtri(y)                             Inverse de ndtr (quantile normal)

  FONCTIONS DE BESSEL :
    special.jv(v, x)                             Bessel de première espèce J_v(x)
    special.jn(n, x)                             Bessel entier J_n(x)
    special.j0(x)                                J_0(x) (optimisée)
    special.j1(x)                                J_1(x) (optimisée)
    special.yv(v, x)                             Bessel de seconde espèce Y_v(x)
    special.y0(x), special.y1(x)                Y_0, Y_1
    special.iv(v, x)                             Bessel modifiée I_v(x)
    special.kv(v, x)                             Bessel modifiée K_v(x)
    special.hankel1(v, x)                        Fonction de Hankel H1
    special.hankel2(v, x)                        Fonction de Hankel H2
    special.jvp(v, x)                            Dérivée de J_v
    special.yvp(v, x)                            Dérivée de Y_v
    special.jn_zeros(n, nt)                      Zéros de J_n

  AUTRES FONCTIONS SPÉCIALES :
    special.expit(x)                             Sigmoïde 1/(1+e^-x)
    special.logit(x)                             Logit log(x/(1-x))
    special.log1p(x)                             log(1+x) (précis pour x≈0)
    special.expm1(x)                             e^x - 1 (précis pour x≈0)
    special.xlogy(x, y)                          x*log(y) (0 si x=0)
    special.xlog1py(x, y)                        x*log(1+y)
    special.entr(x)                              -x*log(x) (entropie)
    special.rel_entr(x, y)                       x*log(x/y) (entropie relative)
    special.kl_div(x, y)                         Divergence KL
    special.huber(delta, r)                      Perte de Huber
    special.pseudo_huber(delta, r)               Pseudo-Huber
    special.logsumexp(a)                         log(sum(exp(a))) stable
    special.logsumexp(a, axis=0)                Par axe
    special.logsumexp(a, b=b)                   log(sum(b*exp(a)))
    special.softmax(x)                           Softmax stable
    special.softmax(x, axis=0)                  Par axe
    special.log_softmax(x)                       Log-softmax stable
    special.zeta(x, q)                           Fonction zeta de Hurwitz
    special.riemann_zeta(x)                      Fonction zeta de Riemann
    special.airy(x)                              Fonctions d'Airy Ai, Bi
    special.ellipk(m)                            Intégrale elliptique complète K
    special.ellipe(m)                            Intégrale elliptique complète E
    special.ellipj(u, m)                         Fonctions de Jacobi
    special.sph_harm(m, n, theta, phi)           Harmoniques sphériques Y_n^m
    special.lpmv(m, v, x)                        Fonctions de Legendre associées

  EXEMPLES     :
    # Sigmoïde (plus stable que 1/(1+exp(-x)))
    y = special.expit(x)
    # Log-sum-exp stable
    result = special.logsumexp(log_probs, axis=1)
    # Softmax
    probs = special.softmax(logits, axis=-1)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [constants]  Constantes physiques  —  scipy.constants
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Constantes physiques et mathématiques du CODATA.
  POURQUOI     : Valeurs précises et à jour pour les calculs scientifiques.
  CONTEXTE     : Physique, chimie, ingénierie.

  CONSTANTES MATHÉMATIQUES :
    constants.pi                                 π = 3.14159...
    constants.golden                             Nombre d'or φ ≈ 1.618
    constants.golden_ratio                       Alias

  CONSTANTES PHYSIQUES FONDAMENTALES :
    constants.c                                  Vitesse de la lumière (m/s)
    constants.speed_of_light                     Alias
    constants.h                                  Constante de Planck (J·s)
    constants.Planck                             Alias
    constants.hbar                               ħ = h/(2π)
    constants.G                                  Constante gravitationnelle
    constants.g                                  Accélération gravité (m/s²)
    constants.e                                  Charge de l'électron (C)
    constants.elementary_charge                  Alias
    constants.epsilon_0                          Permittivité du vide
    constants.mu_0                               Perméabilité du vide
    constants.N_A                                Nombre d'Avogadro
    constants.Avogadro                           Alias
    constants.k                                  Constante de Boltzmann (J/K)
    constants.Boltzmann                          Alias
    constants.R                                  Constante des gaz parfaits
    constants.gas_constant                       Alias
    constants.sigma                              Constante de Stefan-Boltzmann
    constants.Stefan_Boltzmann                   Alias
    constants.alpha                              Constante de structure fine
    constants.fine_structure                     Alias
    constants.m_e                                Masse de l'électron (kg)
    constants.electron_mass                      Alias
    constants.m_p                                Masse du proton (kg)
    constants.proton_mass                        Alias
    constants.m_n                                Masse du neutron (kg)
    constants.neutron_mass                       Alias
    constants.Rydberg                            Constante de Rydberg

  FACTEURS DE CONVERSION :
    constants.inch                               1 pouce en mètres
    constants.foot                               1 pied en mètres
    constants.mile                               1 mile en mètres
    constants.lb                                 1 livre en kg
    constants.gram                               1 gramme en kg
    constants.ounce                              1 once en kg
    constants.degree                             1 degré en radians
    constants.arcmin                             1 arcminute en radians
    constants.minute                             1 minute en secondes
    constants.hour                               1 heure en secondes
    constants.day                                1 jour en secondes
    constants.year                               1 an en secondes
    constants.liter                              1 litre en m³
    constants.gallon                             1 gallon US en m³
    constants.eV                                 1 électron-volt en joules
    constants.calorie                            1 calorie en joules
    constants.atm                                1 atmosphère en Pa
    constants.bar                                1 bar en Pa
    constants.mmHg                               1 mmHg en Pa
    constants.psi                                1 psi en Pa
    constants.hp                                 1 cheval-vapeur en watts
    constants.kmh                                1 km/h en m/s
    constants.mph                                1 mph en m/s
    constants.mach                               1 Mach en m/s
    constants.find("farad")                      Cherche les constantes liées à "farad"
    constants.physical_constants                 Dict de toutes les constantes CODATA
    constants.value("speed of light in vacuum")  Valeur par nom CODATA
    constants.unit("speed of light in vacuum")   Unité de la constante
    constants.precision("speed of light in vacuum")  Incertitude relative

========================================================================================
  RÉCAPITULATIF DES SOUS-MODULES PAR USAGE
========================================================================================

  BESOIN                               SOUS-MODULE        FONCTIONS CLÉS
  ─────────────────────────────────────────────────────────────────────────────────
  Tests statistiques                   scipy.stats        ttest_*, chi2_contingency,
                                                          mannwhitneyu, ks_2samp
  Distributions de proba.              scipy.stats        norm, t, binom, poisson...
                                                          .pdf .cdf .ppf .rvs .fit
  Régression                           scipy.stats        linregress, theilslopes
  KDE                                  scipy.stats        gaussian_kde
  Minimisation scalaire                scipy.optimize     minimize_scalar
  Minimisation N-D                     scipy.optimize     minimize (BFGS, L-BFGS-B...)
  Optimisation globale                 scipy.optimize     differential_evolution,
                                                          dual_annealing, basinhopping
  Recherche de racines                 scipy.optimize     brentq, fsolve, root
  Ajustement de courbe                 scipy.optimize     curve_fit, least_squares
  Prog. linéaire                       scipy.optimize     linprog, milp
  Algèbre linéaire avancée             scipy.linalg       solve, svd, eig, expm, lu...
  Intégration numérique                scipy.integrate    quad, dblquad, trapezoid
  EDO                                  scipy.integrate    solve_ivp
  Interpolation 1D                     scipy.interpolate  CubicSpline, interp1d, PCHIP
  Interpolation N-D                    scipy.interpolate  RegularGridInterpolator, RBF
  Splines                              scipy.interpolate  splrep, splev, BSpline
  Filtrage de signaux                  scipy.signal       butter, sosfiltfilt, savgol
  Analyse spectrale                    scipy.signal       welch, spectrogram, stft
  Détection de pics                    scipy.signal       find_peaks
  FFT avancée                          scipy.fft          rfft, fftshift, next_fast_len
  Distances N-D                        scipy.spatial      cdist, pdist, KDTree
  k-NN                                 scipy.spatial      KDTree.query
  Géométrie comp.                      scipy.spatial      Delaunay, ConvexHull, Voronoi
  Rotations 3D                         scipy.spatial      transform.Rotation
  Matrices creuses                     scipy.sparse       csr_matrix, coo_matrix
  Systèmes creux                       scipy.sparse.linalg spsolve, eigs, svds, cg
  Traitement d'images                  scipy.ndimage      gaussian_filter, label,
                                                          binary_erosion, zoom
  Clustering hiérarchique              scipy.cluster      linkage, dendrogram, fcluster
  K-means                              scipy.cluster.vq   kmeans, kmeans2, vq
  Fichiers MATLAB                      scipy.io           loadmat, savemat
  Fichiers WAV                         scipy.io           wavfile.read/write
  Fonctions spéciales                  scipy.special      gamma, erf, bessel, logsumexp,
                                                          expit, softmax
  Constantes physiques                 scipy.constants    c, h, e, k, N_A, G...

========================================================================================
```
