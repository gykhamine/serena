```text
========================================================================================
  BIBLE STATSMODELS — RÉFÉRENCE EXHAUSTIVE DES FONCTIONS
  LÉGENDE : [sm] = statsmodels | [res] = résultat de fit() | [endog] = variable dépendante
            [exog] = variables explicatives | [formula] = formule R-style
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  IMPORTS ET ORGANISATION
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : statsmodels est organisé en sous-modules par famille de modèles.
                 Deux API coexistent : l'API tableau (arrays numpy) et l'API formule (R-style).
  POURQUOI     : Modèles statistiques avec inférence complète (tests, IC, p-valeurs).
                 Contrairement à sklearn, statsmodels fournit les tables de régression.
  CONTEXTE     : Économétrie, biostatistique, séries temporelles, recherche.

  IMPORTS PRINCIPAUX :
    import statsmodels.api as sm                 API principale (tableau)
    import statsmodels.formula.api as smf        API formule (R-style)
    import statsmodels.stats.api as sms          Tests statistiques
    from statsmodels.graphics.gofplots import qqplot
    from statsmodels.stats.outliers_influence import variance_inflation_factor
    from statsmodels.stats.diagnostic import (het_breuschpagan, het_white,
        acorr_ljungbox, acorr_breusch_godfrey)
    from statsmodels.stats.stattools import (durbin_watson, jarque_bera,
        omni_normtest)
    from statsmodels.tsa.stattools import (adfuller, kpss, coint, acf, pacf,
        grangercausalitytests, ccf, bds)
    from statsmodels.tsa.seasonal import seasonal_decompose, STL
    from statsmodels.tsa.holtwinters import ExponentialSmoothing, SimpleExpSmoothing
    from statsmodels.tsa.arima.model import ARIMA
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    from statsmodels.tsa.vector_ar.var_model import VAR
    from statsmodels.duration.hazard_regression import PHReg
    from statsmodels.duration.survfunc import SurvfuncRight

  DIFFÉRENCES SKLEARN VS STATSMODELS :
    sklearn         → performance, pas d'inférence, scikit API fit/predict
    statsmodels     → inférence statistique complète, p-valeurs, IC, tests
    # statsmodels retourne un objet résultat riche avec .summary()
    # sklearn retourne un estimateur avec .score()

  DEUX API :
    # API tableau (sm) — données comme arrays numpy ou DataFrames
    X = sm.add_constant(X)                       Ajoute la constante (ordonnée à l'orig.)
    model = sm.OLS(y, X)
    results = model.fit()
    # API formule (smf) — formules R-style avec pandas DataFrames
    results = smf.ols("y ~ x1 + x2", data=df).fit()
    results = smf.ols("y ~ x1 + x2 + x1:x2", data=df).fit()  Interaction
    results = smf.ols("y ~ x1 * x2", data=df).fit()           x1 + x2 + x1:x2

  SYNTAXE DES FORMULES (R-STYLE) :
    "y ~ x"                                      Régression simple
    "y ~ x1 + x2"                                Régression multiple
    "y ~ x1 + x2 + x3"                           Plusieurs prédicteurs
    "y ~ x1 - 1"                                 Sans constante
    "y ~ x1:x2"                                  Interaction seulement
    "y ~ x1 * x2"                                x1 + x2 + x1:x2
    "y ~ (x1 + x2) ** 2"                         Toutes interactions d'ordre 2
    "y ~ np.log(x1) + np.sqrt(x2)"              Transformations dans la formule
    "y ~ C(x1)"                                  x1 traité comme catégoriel
    "y ~ C(x1, Treatment('ref'))"               Catégoriel avec référence spécifique
    "y ~ I(x1**2)"                               Terme polynomial (I() isole l'expression)
    "y ~ x1 + I(x1**2) + I(x1**3)"             Polynomial d'ordre 3
    "np.log(y) ~ x1 + x2"                       Transformation de y

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sm / smf]  Régression linéaire ordinaire (OLS)
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Moindres carrés ordinaires — le modèle de base de l'économétrie.
  POURQUOI     : Estimer des relations linéaires avec inférence statistique complète.
  CONTEXTE     : Économétrie, sciences sociales, biostatistique, tout modèle linéaire.

  AJUSTEMENT :
    # API tableau
    X = sm.add_constant(X)                       Ajoute la colonne de 1 (obligatoire !)
    model = sm.OLS(endog=y, exog=X)
    model = sm.OLS(y, X, missing="drop")         Supprime les NaN
    model = sm.OLS(y, X, missing="raise")        Lève une erreur si NaN (défaut)
    model = sm.OLS(y, X, hasconst=True)          Indique que la constante est présente
    results = model.fit()
    results = model.fit(method="pinv")           Pseudo-inverse (défaut)
    results = model.fit(method="qr")             Décomposition QR
    results = model.fit(cov_type="HC0")          Erreurs standard robustes (White)
    results = model.fit(cov_type="HC1")          HC1 (corrections de degrés de liberté)
    results = model.fit(cov_type="HC2")          HC2
    results = model.fit(cov_type="HC3")          HC3 (recommandé pour petits échantillons)
    results = model.fit(cov_type="HAC",          Newey-West (autocorrélation)
                        cov_kwds={"maxlags": 4})
    results = model.fit(cov_type="cluster",      Erreurs clustérisées
                        cov_kwds={"groups": cluster_var})
    # API formule
    results = smf.ols("y ~ x1 + x2", data=df).fit()
    results = smf.ols("y ~ x1 + x2", data=df).fit(cov_type="HC3")

  RÉSULTATS (results.*) :
    results.summary()                            Table complète (texte)
    results.summary2()                           Table alternative
    results.summary().tables[0]                  Table des stats globales
    results.summary().tables[1]                  Table des coefficients
    results.params                               Coefficients estimés (Series)
    results.bse                                  Erreurs standard des coefficients
    results.tvalues                              Statistiques t
    results.pvalues                              P-valeurs des coefficients
    results.conf_int()                           IC à 95% des coefficients
    results.conf_int(alpha=0.05)                 IC à 95%
    results.conf_int(alpha=0.01)                 IC à 99%
    results.rsquared                             R²
    results.rsquared_adj                         R² ajusté
    results.fvalue                               Statistique F globale
    results.f_pvalue                             P-valeur du test F global
    results.aic                                  AIC
    results.bic                                  BIC
    results.llf                                  Log-vraisemblance
    results.nobs                                 Nombre d'observations
    results.df_model                             Degrés de liberté du modèle (k-1)
    results.df_resid                             Degrés de liberté résiduel (n-k)
    results.mse_model                            MSE du modèle
    results.mse_resid                            MSE résiduel (= σ²)
    results.mse_total                            MSE total
    results.resid                                Résidus (y - ŷ)
    results.fittedvalues                         Valeurs ajustées ŷ
    results.outlier_test()                       Test outliers (Bonferroni)
    results.influence.hat_matrix_diag            Valeurs de levier (hi)
    results.get_influence()                      Mesures d'influence complètes
    infl = results.get_influence()
    infl.summary_frame()                         DataFrame avec DFFITS, Cook, levier...
    infl.cooks_distance                          Distance de Cook (valeurs, p-valeurs)
    infl.dffits                                  DFFITS
    infl.dfbetas                                 DFBETAS par coefficient
    infl.hat_matrix_diag                         Leviers
    infl.resid_studentized_external              Résidus studentisés externes

  PRÉDICTION :
    results.predict()                            Prédit sur les données d'entraînement
    results.predict(X_new)                       Prédit sur nouvelles données (API tableau)
    results.predict(df_new)                      Prédit (API formule)
    results.get_prediction(X_new)               Prédiction avec intervalles
    pred = results.get_prediction(X_new)
    pred.summary_frame()                         DataFrame avec mean, IC, IP
    pred.summary_frame(alpha=0.05)               mean, mean_se, mean_ci_lower, upper,
                                                  obs_ci_lower, obs_ci_upper
    pred.predicted_mean                          Valeurs prédites
    pred.se_mean                                 Erreurs standard des prédictions moyennes

  TESTS SUR LES COEFFICIENTS :
    results.t_test("x1 = 0")                     Test t : H0: β_x1 = 0
    results.t_test("x1 = x2")                    Test t : H0: β_x1 = β_x2
    results.t_test([[0, 1, 0], [0, 0, 1]])       Test sur combinaison linéaire
    results.f_test("x1 = x2 = 0")               Test F : H0: β_x1 = β_x2 = 0
    results.f_test(np.eye(len(results.params))) Test F global (tous les coef. = 0)
    results.wald_test("x1 = x2")                 Test de Wald
    results.wald_test_terms()                    Test de Wald par terme

  EXEMPLES     :
    import statsmodels.formula.api as smf
    results = smf.ols("salaire ~ age + education + C(sexe)", data=df).fit()
    print(results.summary())
    # Intervalles de confiance et prédiction
    pred = results.get_prediction(df_new)
    print(pred.summary_frame(alpha=0.05))

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sm / smf]  Régressions linéaires variantes
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Variantes de l'OLS pour des situations spécifiques.
  POURQUOI     : Hétéroscédasticité, autocorrélation, contraintes, observations pondérées.
  CONTEXTE     : Données de panel, séries temporelles, données groupées.

  WLS — MOINDRES CARRÉS PONDÉRÉS :
    sm.WLS(y, X, weights=w)                      Pondère les observations
    smf.wls("y ~ x1 + x2", data=df, weights=df["poids"]).fit()
    # weights : poids relatifs (grandes valeurs = plus de poids)
    # Utile si la variance des résidus n'est pas constante

  GLS — MOINDRES CARRÉS GÉNÉRALISÉS :
    sm.GLS(y, X, sigma=matrice_cov)              Variance-covariance des erreurs connue
    sm.GLSAR(y, X, rho=1)                        GLS avec autocorrélation AR(rho)
    glsar = sm.GLSAR(y, X, rho=1)
    rho, sigma = sm.regression.linear_model.yule_walker(results.resid, order=1)
    results_gls = sm.GLS(y, X, sigma=sigma).fit()

  RÉGRESSION ROBUSTE :
    sm.RLM(y, X, M=sm.robust.norms.HuberT())    Robuste (Huber)
    sm.RLM(y, X, M=sm.robust.norms.TukeyBiweight())
    sm.RLM(y, X, M=sm.robust.norms.Hampel())
    sm.RLM(y, X, M=sm.robust.norms.AndrewWave())
    sm.RLM(y, X, M=sm.robust.norms.RamsayE())
    sm.RLM(y, X, M=sm.robust.norms.LeastSquares())  → identique OLS
    rlm_results = sm.RLM(y, X).fit()
    rlm_results.weights                          Poids finaux (faibles pour outliers)
    smf.rlm("y ~ x1 + x2", data=df).fit()

  QUANTILE REGRESSION :
    smf.quantreg("y ~ x1 + x2", data=df).fit(q=0.5)   Médiane
    smf.quantreg("y ~ x1 + x2", data=df).fit(q=0.9)   90ème percentile
    smf.quantreg("y ~ x1 + x2", data=df).fit(q=0.1)   10ème percentile
    # Utile pour analyser l'effet sur différentes parties de la distribution

  RIDGE / CONTRAINTES :
    sm.OLS(y, X).fit_regularized(alpha=1.0)      Ridge (L2)
    sm.OLS(y, X).fit_regularized(alpha=1.0, L1_wt=0)   Ridge pure
    sm.OLS(y, X).fit_regularized(alpha=1.0, L1_wt=1)   LASSO
    sm.OLS(y, X).fit_regularized(alpha=1.0, L1_wt=0.5) ElasticNet
    sm.OLS(y, X).fit_regularized(alpha=1.0, L1_wt=0.5,
                                  refit=True)            Réajuste sans régularisation

  RÉGRESSION RÉCURSIVE :
    from statsmodels.regression.recursive_ls import RecursiveLSResults
    sm.RecursiveLS(y, X).fit()                   Moindres carrés récursifs (CUSUM)
    rls_res = sm.RecursiveLS(y, X).fit()
    rls_res.plot_recursive_coefficient()         Trace les coeff. récursifs
    rls_res.plot_cusum()                         Test CUSUM de stabilité

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sm / smf]  Modèles linéaires généralisés (GLM)
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : GLM pour variables dépendantes non-gaussiennes (binaire, comptages…).
  POURQUOI     : Régression logistique, Poisson, Gamma, Binomiale négative…
  CONTEXTE     : Classification, modélisation de comptages, durées, proportions.

  AJUSTEMENT :
    sm.GLM(y, X, family=sm.families.Gaussian())  Régression linéaire (= OLS)
    sm.GLM(y, X, family=sm.families.Binomial())  Régression logistique (lien logit)
    sm.GLM(y, X, family=sm.families.Poisson())   Régression de Poisson (lien log)
    sm.GLM(y, X, family=sm.families.NegativeBinomial(alpha=1)) Binomiale négative
    sm.GLM(y, X, family=sm.families.Gamma())     Régression Gamma (lien log inverse)
    sm.GLM(y, X, family=sm.families.InverseGaussian())  Inverse Gaussienne
    sm.GLM(y, X, family=sm.families.Tweedie(var_power=1.5))  Tweedie
    # API formule
    smf.glm("y ~ x1 + x2", data=df,
            family=sm.families.Binomial()).fit()  Logistique
    smf.glm("count ~ x1 + x2", data=df,
            family=sm.families.Poisson()).fit()   Poisson

  FAMILLES ET LIENS :
    # Gaussian
    sm.families.Gaussian()                       Lien identité (défaut)
    sm.families.Gaussian(sm.families.links.Log())
    # Binomial (logistique)
    sm.families.Binomial()                       Lien logit (défaut)
    sm.families.Binomial(sm.families.links.Probit())   Lien probit
    sm.families.Binomial(sm.families.links.CLogLog())  Lien log-log comp.
    sm.families.Binomial(sm.families.links.LogLog())   Lien log-log
    # Poisson
    sm.families.Poisson()                        Lien log (défaut)
    sm.families.Poisson(sm.families.links.Identity())
    # NegativeBinomial
    sm.families.NegativeBinomial(alpha=1.0)      alpha = paramètre de dispersion
    # Gamma
    sm.families.Gamma()                          Lien log inverse (défaut)
    sm.families.Gamma(sm.families.links.Log())   Lien log
    sm.families.Gamma(sm.families.links.Identity())
    # Tweedie
    sm.families.Tweedie(var_power=0)             → Gaussienne
    sm.families.Tweedie(var_power=1)             → Poisson
    sm.families.Tweedie(var_power=2)             → Gamma
    sm.families.Tweedie(var_power=3)             → Inverse Gaussienne

  RÉSULTATS GLM :
    results.summary()
    results.params                               Coefficients (échelle log/logit/...)
    results.pvalues
    results.conf_int()
    results.aic, results.bic
    results.llf                                  Log-vraisemblance
    results.deviance                             Déviance
    results.null_deviance                        Déviance nulle
    results.pearson_chi2                         Chi-deux de Pearson
    results.df_resid                             Degrés de liberté résiduels
    results.fittedvalues                         Valeurs ajustées (échelle de la réponse)
    results.predict()                            Probas/comptages prédits
    results.predict(X_new)
    results.predict(X_new, which="mean")         Prédictions de la moyenne
    results.predict(X_new, which="linear")       Prédictions du prédicteur linéaire (η)
    results.resid_response                       Résidus de la réponse
    results.resid_pearson                        Résidus de Pearson
    results.resid_deviance                       Résidus de déviance
    results.resid_working                        Résidus de travail
    results.resid_anscombe                       Résidus d'Anscombe
    # Test de rapport de vraisemblance
    from statsmodels.stats.anova import anova_lm
    anova_lm(res1, res2)                         Comparer deux modèles emboîtés

  RÉGRESSION LOGISTIQUE SPÉCIFIQUE :
    smf.logit("y ~ x1 + x2", data=df).fit()     Logit (équivalent à GLM Binomial logit)
    smf.probit("y ~ x1 + x2", data=df).fit()    Probit
    smf.mnlogit("y ~ x1 + x2", data=df).fit()   Logit multinomial
    # Effets marginaux (dP/dX à la moyenne ou à chaque observation)
    results.get_margeff()                        Effets marginaux moyens (AME)
    marg = results.get_margeff()
    marg.summary()
    marg.margeff                                 Effets marginaux
    marg.pvalues
    results.get_margeff(at="mean")               AME à la moyenne des X
    results.get_margeff(at="overall")            Moyenne des effets marginaux individuels
    results.get_margeff(at="median")
    results.get_margeff(method="dydx")           dP/dx (continus, défaut)
    results.get_margeff(method="eyex")           Élasticités
    results.get_margeff(method="dyex")           Semi-élasticité
    results.get_margeff(method="eydx")           Semi-élasticité (autre sens)
    results.pred_table()                         Table de classification (confusion matrix)

  EXEMPLES     :
    # Régression logistique
    res = smf.glm("churn ~ age + montant + C(region)",
                  data=df, family=sm.families.Binomial()).fit()
    print(res.summary())
    # Odds ratios
    np.exp(res.params)
    np.exp(res.conf_int())

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [smf]  Modèles de survie et durée
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Modèles pour des données de durée avec censure.
  POURQUOI     : Analyse de survie, temps jusqu'à un événement, churn.
  CONTEXTE     : Médecine, actuariat, marketing (durée de vie client).

  KAPLAN-MEIER :
    from statsmodels.duration.survfunc import SurvfuncRight
    sf = SurvfuncRight(times, status)            times=durées, status=1 si événement
    sf.summary()                                 Table de Kaplan-Meier
    sf.plot()                                    Courbe de survie
    sf.quantile(0.5)                             Médiane de survie
    sf.quantile_ci(0.5)                          IC de la médiane

  COX PROPORTIONAL HAZARDS :
    from statsmodels.duration.hazard_regression import PHReg
    mod = PHReg(endog=times, exog=X, status=status)
    mod = PHReg(endog=times, exog=X, status=status, ties="efron")
    mod = PHReg(endog=times, exog=X, status=status, ties="breslow")
    res = mod.fit()
    res.summary()
    res.params                                   log(Hazard Ratios)
    np.exp(res.params)                           Hazard Ratios
    res.pvalues
    res.conf_int()
    np.exp(res.conf_int())                       IC des HR
    res.baseline_cumulative_hazard_              Risque de base cumulé
    # Via formule
    smf.phreg("durée ~ x1 + x2", data=df, status="event").fit()

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sm]  Modèles à effets mixtes (données longitudinales)
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Modèles linéaires mixtes avec effets fixes et aléatoires.
  POURQUOI     : Données groupées/répétées (patients, écoles, pays…).
  CONTEXTE     : Essais cliniques, études longitudinales, données de panel.

  LME (LINEAR MIXED EFFECTS) :
    from statsmodels.regression.mixed_linear_model import MixedLM
    sm.MixedLM(endog=y, exog=X, groups=groupes)
    sm.MixedLM(endog=y, exog=X, groups=groupes, exog_re=Z)  Effets aléatoires
    smf.mixedlm("y ~ x1 + x2", data=df, groups=df["groupe"]).fit()
    smf.mixedlm("y ~ x1 + x2", data=df, groups=df["groupe"],
                re_formula="~x1").fit()          Pente aléatoire sur x1
    res = smf.mixedlm("y ~ temps", data=df, groups=df["sujet"]).fit()
    res.summary()
    res.params                                   Effets fixes
    res.fe_params                                Effets fixes (idem)
    res.random_effects                           Effets aléatoires par groupe
    res.cov_re                                   Variance-covariance des effets aléatoires
    res.scale                                    Variance résiduelle
    res.aic, res.bic, res.llf

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sm]  Tests statistiques
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Gamme complète de tests statistiques paramétriques et non-paramétriques.
  POURQUOI     : Vérifier des hypothèses sur les données et les résidus.
  CONTEXTE     : Validation de modèles, analyses exploratoires, hypothèses.

  ── TESTS DE NORMALITÉ ────────────────────────────────────────────────────────────
    from statsmodels.stats.stattools import jarque_bera, omni_normtest
    from statsmodels.stats.diagnostic import kstest_normal, lilliefors
    jarque_bera(resid)                           Test Jarque-Bera → (stat, p, skew, kurtosis)
    jb, p, skew, kurtosis = jarque_bera(resid)
    omni_normtest(resid)                         Test d'Omnibus → (stat, p)
    stat, p = omni_normtest(resid)
    from scipy.stats import shapiro, normaltest
    shapiro(resid)                               Shapiro-Wilk → (stat, p)
    from statsmodels.stats.diagnostic import kstest_normal
    kstest_normal(resid)                         KS test vs normale → (stat, p)
    lilliefors(resid)                            Lilliefors → (stat, p)
    # Graphique QQ
    from statsmodels.graphics.gofplots import qqplot
    qqplot(resid, line="s")                      QQ-plot avec droite standardisée
    qqplot(resid, line="45")                     QQ-plot avec droite y=x
    qqplot(resid, line="q")                      QQ-plot avec droite des quantiles

  ── TESTS D'HÉTÉROSCÉDASTICITÉ ────────────────────────────────────────────────────
    from statsmodels.stats.diagnostic import het_breuschpagan, het_white, het_goldfeldquandt
    het_breuschpagan(resid, X)                   Test Breusch-Pagan → (lm, p, fval, fp)
    lm, lm_p, fval, f_p = het_breuschpagan(resid, X)
    het_white(resid, X)                          Test White → (lm, p, fval, fp)
    het_goldfeldquandt(y, X)                     Test Goldfeld-Quandt → (fstat, p, order)
    # Si p < 0.05 : hétéroscédasticité → utiliser cov_type="HC3"

  ── TESTS D'AUTOCORRÉLATION ───────────────────────────────────────────────────────
    from statsmodels.stats.stattools import durbin_watson
    from statsmodels.stats.diagnostic import acorr_ljungbox, acorr_breusch_godfrey
    durbin_watson(resid)                         Stat DW → ∈ [0,4], ≈2 = pas d'autocorr.
    acorr_ljungbox(resid, lags=[10])             Test Ljung-Box → DataFrame (stat, p)
    acorr_ljungbox(resid, lags=range(1, 11))     Plusieurs lags
    acorr_breusch_godfrey(results, nlags=2)      Test BG → (lm, p, fval, f_p)
    lm, lm_p, fval, f_p = acorr_breusch_godfrey(results, nlags=2)
    # Si p < 0.05 : autocorrélation → utiliser cov_type="HAC" ou ARMA

  ── TESTS DE SPÉCIFICATION ────────────────────────────────────────────────────────
    from statsmodels.stats.diagnostic import (linear_reset, spec_white,
        linear_harvey_collier, het_arch)
    linear_reset(results, power=3)               Test RESET de Ramsey → (fstat, p, df_denom, df_num)
    spec_white(results.resid, results.model.exog)  Test de spécification de White
    linear_harvey_collier(results)               Test Harvey-Collier (linéarité)
    het_arch(resid, nlags=4)                     Test ARCH → (lm, p, fval, fp)

  ── TESTS DE RACINE UNITAIRE ──────────────────────────────────────────────────────
    from statsmodels.tsa.stattools import adfuller, kpss, zivot_andrews
    adfuller(series)                             Test ADF → (stat, p, nb_lags, nobs, valeurs crit.)
    adf_stat, p, lags, nobs, crit, icbest = adfuller(series)
    adfuller(series, maxlag=12)                  Lag maximum
    adfuller(series, regression="c")             Avec constante seulement (défaut)
    adfuller(series, regression="ct")            Avec constante et tendance
    adfuller(series, regression="ctt")           Avec constante, tendance, tendance quadratique
    adfuller(series, regression="n")             Sans constante ni tendance
    adfuller(series, autolag="AIC")              Sélection auto du lag (AIC, défaut)
    adfuller(series, autolag="BIC")              BIC
    adfuller(series, autolag=None, maxlag=4)     Lag fixé
    # H0 : présence d'une racine unitaire (série non-stationnaire)
    # Si p < 0.05 : série stationnaire
    kpss(series)                                 Test KPSS → (stat, p, lags, valeurs crit.)
    kpss_stat, p, lags, crit = kpss(series)
    kpss(series, regression="c")                 Stationnaire autour d'une constante (défaut)
    kpss(series, regression="ct")                Stationnaire autour d'une tendance
    # H0 KPSS : série stationnaire (inverse d'ADF !)
    # Si p < 0.05 : série non-stationnaire
    zivot_andrews(series)                        Test ADF avec rupture structurelle
    from statsmodels.tsa.stattools import coint
    coint(series1, series2)                      Test de cointégration → (stat, p, crit)
    coint(series1, series2, trend="c")

  ── TESTS DE COMPARAISON DE MOYENNES ─────────────────────────────────────────────
    import statsmodels.stats.api as sms
    sms.ttest_ind(group1, group2)                T-test bilatéral 2 groupes indépenants
    from statsmodels.stats.weightstats import ttest_ind, ttost_ind, DescrStatsW
    ttest_ind(group1, group2)                    → (stat, p, df)
    ttest_ind(group1, group2, alternative="larger")   Unilatéral (>)
    ttest_ind(group1, group2, alternative="smaller")  Unilatéral (<)
    ttest_ind(group1, group2, usevar="unequal")  Test de Welch (variances inégales)
    ttest_ind(group1, group2, usevar="pooled")   Test classique (défaut)
    from statsmodels.stats.weightstats import DescrStatsW
    d1 = DescrStatsW(data1)
    d1.mean, d1.std, d1.nobs
    d1.ttest_mean(0)                             T-test : μ = 0
    d1.ztest_mean(0)                             Z-test : μ = 0
    d1.tconfint_mean()                           IC de la moyenne
    d1.zconfint_mean()                           IC Z de la moyenne
    d1.ttest_mean(value, alternative="two-sided")

  ── TESTS DE PROPORTION ───────────────────────────────────────────────────────────
    from statsmodels.stats.proportion import (proportions_ztest, proportion_confint,
        proportions_chisquare, binom_test)
    proportions_ztest(count, nobs, value=0.5)    Z-test proportion → (stat, p)
    proportions_ztest([c1,c2], [n1,n2])          Comparaison 2 proportions
    proportions_ztest(count, nobs, alternative="larger")
    proportion_confint(count, nobs)              IC Wilson pour proportion
    proportion_confint(count, nobs, method="normal")   IC normal
    proportion_confint(count, nobs, method="wilson")   IC Wilson (défaut)
    proportion_confint(count, nobs, method="jeffreys")
    proportion_confint(count, nobs, method="beta")
    proportion_confint(count, nobs, method="agresti_coull")
    proportions_chisquare([c1,c2], [n1,n2])     Test chi-deux de proportion
    binom_test(count, nobs, prop=0.5)            Test binomial exact

  ── PUISSANCE ET TAILLE D'ÉCHANTILLON ─────────────────────────────────────────────
    from statsmodels.stats.power import (TTestPower, TTestIndPower, FTestPower,
                                          NormalIndPower, GofChisquarePower)
    power_analysis = TTestIndPower()             Test t à 2 groupes indépendants
    # Calculer la puissance
    power = power_analysis.power(effect_size=0.5, nobs1=50, alpha=0.05)
    # Calculer n nécessaire
    n = power_analysis.solve_power(effect_size=0.5, power=0.8, alpha=0.05)
    # Calculer l'effect size
    es = power_analysis.solve_power(nobs1=50, power=0.8, alpha=0.05)
    power_analysis.plot_power(dep_var="nobs", nobs=range(10, 200),
                               effect_size=[0.2, 0.5, 0.8])
    TTestPower()                                 Test t à 1 échantillon
    NormalIndPower()                             Test Z à 2 groupes
    FTestPower()                                 Test F
    from statsmodels.stats.power import zt_ind_solve_power
    zt_ind_solve_power(effect_size=0.5, alpha=0.05, power=0.8)

  ── ANOVA ─────────────────────────────────────────────────────────────────────────
    from statsmodels.stats.anova import anova_lm, AnovaRM
    # ANOVA (via OLS)
    model = smf.ols("y ~ C(groupe)", data=df).fit()
    anova_lm(model)                              Table ANOVA de type I
    anova_lm(model, typ=1)                       Type I (séquentiel)
    anova_lm(model, typ=2)                       Type II
    anova_lm(model, typ=3)                       Type III (avec constante)
    anova_lm(model1, model2)                     Comparaison de modèles emboîtés
    # ANOVA à mesures répétées
    aovrm = AnovaRM(data=df, depvar="score", subject="sujet",
                    within=["temps"])
    aovrm.fit().summary()
    # Tests post-hoc (via pairwise_tukeyhsd)
    from statsmodels.stats.multicomp import pairwise_tukeyhsd, MultiComparison
    tukey = pairwise_tukeyhsd(endog=df["score"], groups=df["groupe"], alpha=0.05)
    tukey.summary()
    tukey.plot_simultaneous()                    Graphique des IC simultanés
    mc = MultiComparison(df["score"], df["groupe"])
    tukey_result = mc.tukeyhsd()
    bonferroni_result = mc.allpairtest(stats.ttest_ind, method="bonf")

  ── CORRECTIONS DE TESTS MULTIPLES ───────────────────────────────────────────────
    from statsmodels.stats.multitest import multipletests
    reject, pvals_corrected, _, _ = multipletests(pvals, method="fdr_bh")
    reject, pvals_corrected, _, _ = multipletests(pvals, method="bonferroni")
    reject, pvals_corrected, _, _ = multipletests(pvals, method="holm")
    reject, pvals_corrected, _, _ = multipletests(pvals, method="fdr_by")
    reject, pvals_corrected, _, _ = multipletests(pvals, method="sidak")
    reject, pvals_corrected, _, _ = multipletests(pvals, alpha=0.05, method="fdr_bh")
    # reject : booléen (True = rejet H0)
    # pvals_corrected : p-valeurs corrigées
    # Méthodes : "bonferroni", "sidak", "holm-sidak", "holm", "simes-hochberg",
    #            "hommel", "fdr_bh" (Benjamini-Hochberg), "fdr_by", "fdr_tsbh"
    from statsmodels.stats.multitest import fdrcorrection, bonferroni
    fdrcorrection(pvals)                         Benjamini-Hochberg uniquement
    fdrcorrection(pvals, alpha=0.05)

  EXEMPLES     :
    # Vérification des hypothèses OLS
    results = smf.ols("y ~ x1 + x2", data=df).fit()
    dw = durbin_watson(results.resid)            Test autocorrélation
    lm, p, _, _ = het_breuschpagan(results.resid, results.model.exog)
    jb, p_jb, _, _ = jarque_bera(results.resid)
    print(f"DW: {dw:.2f} | BP p: {p:.3f} | JB p: {p_jb:.3f}")

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tsa]  Séries temporelles — Analyse
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Outils pour analyser la structure des séries temporelles.
  POURQUOI     : Identifier l'autocorrélation, la saisonnalité, la stationnarité.
  CONTEXTE     : Finance, macroéconomie, prévision, IoT.

  ACF ET PACF :
    from statsmodels.tsa.stattools import acf, pacf
    acf_vals = acf(series, nlags=40)             Autocorrélation → array de longueur nlags+1
    acf_vals, confint = acf(series, nlags=40, alpha=0.05)
    acf_vals, confint, qstat, pvalues = acf(series, nlags=40, qstat=True)
    pacf_vals = pacf(series, nlags=20)           Autocorrélation partielle
    pacf_vals, confint = pacf(series, nlags=20, alpha=0.05)
    pacf_vals = pacf(series, method="yw")        Yule-Walker (défaut)
    pacf_vals = pacf(series, method="ols")       OLS
    pacf_vals = pacf(series, method="ldbiased")  Levinson-Durbin biaisé
    from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
    plot_acf(series, lags=40)                    Graphique ACF
    plot_pacf(series, lags=20)                   Graphique PACF
    plot_acf(series, lags=40, alpha=0.05)        Avec IC
    plot_acf(series, lags=40, zero=False)        Sans lag 0
    plot_acf(series, lags=40, title="Mon ACF")

  DÉCOMPOSITION :
    from statsmodels.tsa.seasonal import seasonal_decompose, STL
    # Décomposition classique
    result = seasonal_decompose(series, model="additive", period=12)
    result = seasonal_decompose(series, model="multiplicative", period=12)
    result.trend                                 Composante tendance
    result.seasonal                              Composante saisonnière
    result.resid                                 Résidus
    result.observed                              Série originale
    result.plot()                                Graphique des 4 composantes
    # STL (Seasonal and Trend decomposition using Loess — plus robuste)
    stl = STL(series, period=12)
    stl = STL(series, period=12, seasonal=7)     Fenêtre saisonnière
    stl = STL(series, period=12, trend=13)       Fenêtre de tendance
    stl = STL(series, period=12, seasonal_deg=1) Degré polynomial loess saisonnier
    stl = STL(series, period=12, robust=True)    Robuste aux outliers
    res = stl.fit()
    res.trend, res.seasonal, res.resid
    res.plot()

  CAUSALITÉ DE GRANGER :
    from statsmodels.tsa.stattools import grangercausalitytests, ccf
    grangercausalitytests(data, maxlag=4)        Test : x2 cause Granger x1 ?
    grangercausalitytests(data, maxlag=4, verbose=True)
    # data : array 2D où data[:,0]=série à expliquer, data[:,1]=série causale
    ccf_vals = ccf(x, y, nlags=20)              Corrélation croisée

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tsa]  Séries temporelles — Modèles de lissage
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lissage exponentiel pour la prévision.
  POURQUOI     : Modèles simples, rapides, efficaces pour de nombreuses séries.
  CONTEXTE     : Prévision à court terme, stock, demande.

  LISSAGE EXPONENTIEL SIMPLE :
    from statsmodels.tsa.holtwinters import SimpleExpSmoothing
    model = SimpleExpSmoothing(series)
    fit = model.fit()
    fit = model.fit(smoothing_level=0.2)         α fixé
    fit = model.fit(optimized=True)              α optimisé (défaut)
    fit.fittedvalues
    fit.forecast(5)                              Prévision 5 périodes
    fit.summary()
    fit.params["smoothing_level"]                α optimal

  HOLT-WINTERS (LISSAGE EXPONENTIEL DOUBLE ET TRIPLE) :
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    # Double (tendance)
    model = ExponentialSmoothing(series, trend="add")
    model = ExponentialSmoothing(series, trend="mul")
    # Triple (tendance + saisonnalité)
    model = ExponentialSmoothing(series, trend="add", seasonal="add",
                                  seasonal_periods=12)
    model = ExponentialSmoothing(series, trend="add", seasonal="mul",
                                  seasonal_periods=12)
    model = ExponentialSmoothing(series, trend="add", seasonal="add",
                                  seasonal_periods=12, damped_trend=True)
    fit = model.fit()
    fit = model.fit(optimized=True)              Optimise tous les paramètres
    fit = model.fit(smoothing_level=0.2,
                    smoothing_trend=0.1,
                    smoothing_seasonal=0.3)
    fit.forecast(12)                             Prévision 12 périodes
    fit.fittedvalues
    fit.sse                                      Somme des erreurs au carré
    fit.aic, fit.bic, fit.aicc
    fit.summary()
    fit.params
    fit.simulate(nsimulations=100, anchor="end") Simulations de trajectoires

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tsa]  Séries temporelles — Modèles ARIMA / SARIMA
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Modèles autorégressifs et à moyennes mobiles pour séries temporelles.
  POURQUOI     : Capture l'autocorrélation temporelle pour la prévision.
  CONTEXTE     : Finance, macroéconomie, toute série temporelle stationnaire.

  ARIMA :
    from statsmodels.tsa.arima.model import ARIMA
    model = ARIMA(series, order=(p, d, q))       (AR, différenciation, MA)
    model = ARIMA(series, order=(1, 1, 1))       ARIMA(1,1,1)
    model = ARIMA(series, order=(2, 0, 0))       AR(2) (série stationnaire)
    model = ARIMA(series, order=(0, 0, 2))       MA(2)
    model = ARIMA(series, order=(1, 0, 0))       AR(1)
    model = ARIMA(series, order=(0, 1, 1))       IMA(1,1) = simple exp. smoothing
    model = ARIMA(series, order=(1, 1, 1), trend="c")  Avec constante
    model = ARIMA(series, order=(1, 1, 1), trend="n")  Sans constante
    model = ARIMA(series, order=(1, 1, 1), trend="t")  Avec tendance
    model = ARIMA(series, order=(1, 1, 1), trend="ct") Constante + tendance
    fit = model.fit()
    fit = model.fit(method="innovations_mle")    MLE via innovations (défaut)
    fit = model.fit(method="css")                CSS (conditional sum of squares)
    fit = model.fit(method="hannan_rissanen")    Hannan-Rissanen
    fit.summary()
    fit.params
    fit.aic, fit.bic, fit.hqic                   Critères de sélection
    fit.llf                                      Log-vraisemblance
    fit.resid                                    Résidus
    fit.fittedvalues                             Valeurs ajustées
    fit.forecast(10)                             Prévision 10 pas → array
    fit.forecast(10, alpha=0.05)                 Avec IC 95%
    fit.get_forecast(10)                         Objet prévision avec IC
    pred = fit.get_forecast(10)
    pred.predicted_mean                          Valeurs prévues
    pred.conf_int()                              IC des prévisions
    pred.conf_int(alpha=0.05)                    IC à 95%
    pred.summary_frame()                         DataFrame complet
    fit.predict(start=0, end=len(series))        Prédictions in-sample
    fit.predict(start=len(series), end=len(series)+10)  Prédictions out-of-sample
    fit.plot_diagnostics()                       4 graphiques de diagnostic
    fit.plot_diagnostics(figsize=(12, 8))

  SARIMAX :
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    # SARIMA — avec saisonnalité
    model = SARIMAX(series, order=(p, d, q),
                    seasonal_order=(P, D, Q, s))
    model = SARIMAX(series, order=(1, 1, 1),
                    seasonal_order=(1, 1, 1, 12))  Mensuel
    model = SARIMAX(series, order=(1, 1, 1),
                    seasonal_order=(1, 1, 1, 4))   Trimestriel
    # SARIMAX — avec variables exogènes
    model = SARIMAX(series, exog=X,
                    order=(1, 1, 1),
                    seasonal_order=(1, 1, 1, 12))
    model = SARIMAX(series, order=(1, 1, 1),
                    trend="c")
    fit = model.fit()
    fit = model.fit(disp=False)                  Sans affichage de convergence
    fit = model.fit(method="lbfgs")
    fit = model.fit(method="nm")                 Nelder-Mead
    fit = model.fit(method="powell")
    fit = model.fit(maxiter=200)
    fit.summary()
    fit.aic, fit.bic
    fit.forecast(12)                             12 prochains pas
    pred = fit.get_forecast(12)
    pred.predicted_mean
    pred.conf_int()
    fit.apply(series_new)                        Réapplique le modèle à de nouvelles données
    fit.append(series_new)                       Étend le modèle avec nouvelles obs.
    fit.extend(series_new)                       Étend sans ré-estimer

  SÉLECTION AUTOMATIQUE D'ORDRE (pm.auto_arima) :
    # Via pmdarima (bibliothèque externe, basée sur statsmodels)
    from pmdarima import auto_arima
    model = auto_arima(series, seasonal=True, m=12,
                       information_criterion="aic",
                       stepwise=True, trace=True)

  STATE SPACE MODELS (ESPACE D'ÉTAT) :
    from statsmodels.tsa.statespace.structural import UnobservedComponents
    # Modèle de composantes non observées (tendance + saisonnalité + cycle)
    model = UnobservedComponents(series, level="local level")
    model = UnobservedComponents(series, level="local linear trend")
    model = UnobservedComponents(series, level="local linear trend",
                                  seasonal=12)
    model = UnobservedComponents(series, level="local linear trend",
                                  cycle=True, stochastic_cycle=True)
    fit = model.fit(disp=False)
    fit.summary()
    fit.smoothed_state                           États lissés
    fit.predicted_state                          États prédits

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tsa]  Modèles VAR (Vector AutoRegression)
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Modèles vectoriels autorégressifs pour séries multivariées.
  POURQUOI     : Analyser les interactions entre plusieurs séries temporelles.
  CONTEXTE     : Macroéconomie (PIB, inflation, chômage), finance multivariée.

  VAR :
    from statsmodels.tsa.vector_ar.var_model import VAR
    model = VAR(data)                            data : DataFrame ou array (T, k)
    fit = model.fit(maxlags=4)                   Ajuste avec lag max
    fit = model.fit(maxlags=15, ic="aic")        Sélection auto de l'ordre par AIC
    fit = model.fit(maxlags=15, ic="bic")        BIC
    fit = model.fit(maxlags=15, ic="hqic")       HQIC
    fit = model.fit(4)                           Fixe le lag à 4
    fit.summary()
    fit.aic, fit.bic, fit.hqic, fit.fpe          Critères d'information
    fit.params                                   Coefficients
    fit.pvalues                                  P-valeurs
    fit.k_ar                                     Ordre AR sélectionné
    fit.nobs                                     Nombre d'observations
    fit.fittedvalues                             Valeurs ajustées
    fit.resid                                    Résidus
    fit.forecast(fit.endog[-fit.k_ar:], steps=10)   Prévision 10 pas
    fit.forecast_interval(fit.endog[-fit.k_ar:],    Avec IC
                          steps=10, alpha=0.05)
    # IRF (Impulse Response Function)
    irf = fit.irf(periods=10)
    irf.plot(impulse="variable1", response="variable2")
    irf.plot_cum_effects()
    # Variance Decomposition
    fevd = fit.fevd(periods=10)
    fevd.summary()
    fevd.plot()
    # Tests dans VAR
    fit.test_causality("var1", ["var2"], kind="f")  Test de Granger
    fit.test_whiteness()                         Test de bruit blanc
    fit.test_normality()                         Test de normalité des résidus
    fit.test_inst_causality("var1", "var2")      Causalité instantanée

  VECM (VECTOR ERROR CORRECTION) :
    from statsmodels.tsa.vector_ar.vecm import VECM, coint_johansen
    # Test de cointégration de Johansen
    joh = coint_johansen(data, det_order=0, k_ar_diff=1)
    joh.lr1                                      Statistiques de trace
    joh.lr2                                      Statistiques de valeur propre max
    joh.cvt                                      Valeurs critiques de trace
    joh.cvm                                      Valeurs critiques max
    joh.eig                                      Valeurs propres
    joh.evec                                     Vecteurs propres (coint. vecteurs)
    # Ajustement VECM
    model = VECM(data, k_ar_diff=1, coint_rank=1)
    model = VECM(data, k_ar_diff=1, coint_rank=1, deterministic="ci")
    fit = model.fit()
    fit.summary()
    fit.predict(steps=10)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sm]  Analyse des diagnostics de régression
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Mesures d'influence, multicolinéarité et graphiques de diagnostic.
  POURQUOI     : Identifier les observations influentes, la multicolinéarité.
  CONTEXTE     : Validation du modèle OLS, vérification des hypothèses CLM.

  MULTICOLINÉARITÉ :
    from statsmodels.stats.outliers_influence import variance_inflation_factor
    vif_data = pd.DataFrame()
    vif_data["variable"] = X.columns
    vif_data["VIF"] = [variance_inflation_factor(X.values, i)
                       for i in range(X.shape[1])]
    # VIF > 10 : multicolinéarité sévère
    # VIF > 5 : multicolinéarité modérée
    # Condition number
    np.linalg.cond(X)                            Nombre de conditionnement
    # > 30 : multicolinéarité probable

  MESURES D'INFLUENCE :
    infl = results.get_influence()
    infl.summary_frame()                         Toutes les mesures d'influence
    infl.hat_matrix_diag                         Leviers hi (> 2k/n : influent)
    infl.cooks_distance[0]                       Distance de Cook (> 4/n : influent)
    infl.cooks_distance[1]                       P-valeurs de Cook
    infl.dffits[0]                               DFFITS
    infl.dfbetas                                 DFBETAS (n × k+1)
    infl.resid_studentized_external              Résidus externement studentisés
    infl.resid_studentized_internal              Résidus internement studentisés
    from statsmodels.stats.outliers_influence import OLSInfluence
    infl2 = OLSInfluence(results)
    infl2.influence                              Valeurs d'influence
    # Graphique DFFITS
    from statsmodels.graphics.regressionplots import plot_leverage_resid2
    plot_leverage_resid2(results)
    from statsmodels.graphics.regressionplots import (influence_plot,
        plot_ccpr, plot_partregress, plot_regress_exog)
    influence_plot(results)                      Graphique influence vs levier
    plot_partregress("y", "x1", ["x2","x3"], data=df)  Régression partielle
    plot_ccpr(results, "x1")                     Component-Component Plus Residual
    plot_regress_exog(results, "x1")             Diagnostics pour x1

  GRAPHIQUES DE DIAGNOSTIC :
    from statsmodels.graphics.regressionplots import plot_fit
    from statsmodels.graphics.gofplots import qqplot
    # QQ-plot des résidus
    qqplot(results.resid, line="s")
    # Résidus vs valeurs ajustées
    plt.scatter(results.fittedvalues, results.resid)
    # Scale-Location
    plt.scatter(results.fittedvalues, np.sqrt(np.abs(results.resid)))
    # Résidus vs ordre
    plt.plot(results.resid)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sm]  Modèles pour données discrètes et comptages
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Modèles spécialisés pour comptages et données binaires/ordinales.
  POURQUOI     : OLS inadapté pour les comptages (négatifs, distribution discrète).
  CONTEXTE     : Épidémiologie, économie de la santé, sciences sociales.

  COMPTAGES :
    smf.poisson("count ~ x1 + x2", data=df).fit()   Poisson (= GLM Poisson)
    smf.negativebinomial("count ~ x1+x2", data=df).fit()  Binomiale négative
    smf.glm("count ~ x1", data=df,
            family=sm.families.Poisson()).fit()
    # Zero-inflated
    from statsmodels.discrete.count_model import ZeroInflatedPoisson, ZeroInflatedNegativeBinomialP
    ZeroInflatedPoisson(endog=y, exog=X).fit()
    ZeroInflatedNegativeBinomialP(endog=y, exog=X).fit()
    smf.zeroflatedpoisson("count ~ x1 + x2", data=df,
                           exog_inflate=df[["x3"]]).fit()
    # Truncated counts
    from statsmodels.discrete.truncated_model import TruncatedLFPoisson
    TruncatedLFPoisson(endog=y, exog=X).fit()      Poisson tronqué

  ORDINAL ET MULTINOMIAL :
    from statsmodels.miscmodels.ordinal_model import OrderedModel
    OrderedModel(endog=y_ord, exog=X, distr="logit").fit()   Logit ordonné
    OrderedModel(endog=y_ord, exog=X, distr="probit").fit()  Probit ordonné
    smf.mnlogit("y ~ x1 + x2", data=df).fit()    Logit multinomial
    # Logit conditionnel (données appariées)
    from statsmodels.discrete.conditional_models import ConditionalLogit
    ConditionalLogit(endog=y, exog=X, groups=groups).fit()
    # Modèle Tobit (censure)
    from statsmodels.regression.linear_model import OLS
    # Utiliser la librairie linearmodels pour le Tobit complet

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sm]  Matrices et tableaux de résultats
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Exportation des résultats pour rapports et publications.
  POURQUOI     : Présenter des résultats dans des formats standard.
  CONTEXTE     : Articles scientifiques, rapports d'analyse.

  AFFICHAGE ET EXPORT :
    results.summary()                            Affiche la table (texte)
    results.summary().as_text()                  Chaîne texte
    results.summary().as_html()                  Chaîne HTML
    results.summary().as_latex()                 Chaîne LaTeX
    results.summary().as_csv()                   Chaîne CSV
    # Tables individuelles
    results.summary().tables[0]                  Tableau des stats globales (SimpleTable)
    results.summary().tables[1]                  Tableau des coefficients
    results.summary().tables[2]                  Tableau des tests
    # Export vers DataFrame
    coef_table = pd.DataFrame({
        "coef": results.params,
        "std_err": results.bse,
        "t": results.tvalues,
        "p": results.pvalues,
        "IC_low": results.conf_int()[0],
        "IC_high": results.conf_int()[1]
    })
    # Plusieurs modèles côte à côte (stargazer-like)
    from statsmodels.iolib.summary2 import summary_col
    table = summary_col([res1, res2, res3], stars=True)
    table = summary_col([res1, res2], model_names=["Modèle 1", "Modèle 2"],
                        stars=True, float_format="%0.3f",
                        info_dict={"N": lambda x: f"{int(x.nobs)}",
                                   "R²": lambda x: f"{x.rsquared:.3f}"})
    print(table)
    table.as_latex()
    table.as_html()

========================================================================================
  RÉCAPITULATIF COMPLET
========================================================================================

  ── MODÈLES DE RÉGRESSION ─────────────────────────────────────────────────────────
  sm.OLS / smf.ols           Moindres carrés ordinaires
  sm.WLS / smf.wls           Moindres carrés pondérés
  sm.GLS                     Moindres carrés généralisés
  sm.GLSAR                   GLS avec autocorrélation AR
  sm.RLM / smf.rlm           Régression robuste (M-estimateurs)
  smf.quantreg               Régression par quantile

  ── GLM ───────────────────────────────────────────────────────────────────────────
  sm.GLM + families.*        Modèles linéaires généralisés
  smf.logit / smf.probit     Régression logistique / probit
  smf.mnlogit                Logit multinomial
  smf.poisson                Régression de Poisson
  smf.negativebinomial       Binomiale négative
  ZeroInflatedPoisson        ZIP
  OrderedModel               Logit / probit ordonné

  ── SÉRIES TEMPORELLES ────────────────────────────────────────────────────────────
  SimpleExpSmoothing         Lissage exp. simple
  ExponentialSmoothing       Holt-Winters
  ARIMA(p, d, q)             ARIMA
  SARIMAX(p,d,q)(P,D,Q,s)   SARIMA + exogènes
  UnobservedComponents       Modèles structurels espace d'état
  VAR                        Vector AutoRegression
  VECM                       Vector Error Correction

  ── TESTS STATISTIQUES ────────────────────────────────────────────────────────────
  # Normalité
  jarque_bera               omni_normtest          qqplot
  # Hétéroscédasticité
  het_breuschpagan          het_white              het_goldfeldquandt
  # Autocorrélation
  durbin_watson             acorr_ljungbox         acorr_breusch_godfrey
  # Racine unitaire
  adfuller                  kpss                   zivot_andrews           coint
  # Spécification
  linear_reset              spec_white             het_arch
  # Comparaison de moyennes / proportions
  ttest_ind                 proportions_ztest      proportion_confint
  # ANOVA
  anova_lm                  AnovaRM                pairwise_tukeyhsd
  # Tests multiples
  multipletests             fdrcorrection
  # Puissance
  TTestIndPower             NormalIndPower

  ── DIAGNOSTICS ───────────────────────────────────────────────────────────────────
  get_influence()           variance_inflation_factor      plot_leverage_resid2
  cooks_distance            hat_matrix_diag                dfbetas

  ── EXPORT ────────────────────────────────────────────────────────────────────────
  results.summary()          .as_text() / .as_html() / .as_latex()
  summary_col([res1, res2])  Plusieurs modèles côte à côte

  ── CHECKLIST ANALYSE DE RÉGRESSION ──────────────────────────────────────────────
  1. Explorer      df.describe(), corrélation, scatter plots
  2. Ajuster       smf.ols("y ~ x1 + x2", data=df).fit()
  3. Résumé        results.summary()
  4. Normalité     jarque_bera(resid), qqplot(resid)
  5. Homosc.       het_breuschpagan(resid, X) → si H0 rejetée : cov_type="HC3"
  6. Autocorrél.   durbin_watson(resid) → si ≠ 2 : acorr_ljungbox()
  7. Influents     get_influence() → Cook > 4/n, levier > 2k/n
  8. Multicolinéar VIF > 10 → retirer une variable
  9. Prévoir       get_prediction(X_new).summary_frame()
  10. Reporter     summary_col([res1, res2]).as_latex()

  ── CHECKLIST ANALYSE SÉRIELLE ────────────────────────────────────────────────────
  1. Visualiser    series.plot(), seasonal_decompose().plot()
  2. Stationnarité adfuller(series) + kpss(series)
  3. Différencier  series.diff() si non-stationnaire
  4. ACF/PACF      plot_acf(series, lags=40), plot_pacf(series, lags=20)
  5. Ordre ARIMA   Identifier (p,d,q) depuis ACF/PACF
  6. Ajuster       SARIMAX(series, order=(p,d,q), seasonal_order=(P,D,Q,s)).fit()
  7. Diagnostics   fit.plot_diagnostics()
  8. AIC/BIC       Comparer plusieurs ordres
  9. Résidus       acorr_ljungbox(fit.resid, lags=[10])
  10. Prévoir      fit.get_forecast(12).summary_frame()

========================================================================================
```
