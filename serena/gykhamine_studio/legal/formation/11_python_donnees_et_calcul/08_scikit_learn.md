```text
========================================================================================
  BIBLE SCIKIT-LEARN (sklearn) — RÉFÉRENCE EXHAUSTIVE DES FONCTIONS
  LÉGENDE : [sk] = sklearn | [est] = estimateur | [X] = features | [y] = cible
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  IMPORTS ET ORGANISATION DE SKLEARN
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : scikit-learn est organisé en sous-modules par famille d'algorithmes.
  POURQUOI     : Architecture modulaire, API unifiée (fit/predict/transform).
  CONTEXTE     : Machine learning supervisé, non-supervisé, prétraitement, évaluation.

  IMPORTS PAR SOUS-MODULE :
    import sklearn
    from sklearn import datasets                 Jeux de données intégrés
    from sklearn import preprocessing            Prétraitement et encodage
    from sklearn import feature_selection        Sélection de variables
    from sklearn import feature_extraction       Extraction (texte, image)
    from sklearn import decomposition            Réduction de dimension
    from sklearn import model_selection          Validation croisée, grid search
    from sklearn import pipeline                 Pipelines
    from sklearn import linear_model             Modèles linéaires
    from sklearn import tree                     Arbres de décision
    from sklearn import ensemble                 Méthodes d'ensemble
    from sklearn import neighbors                k plus proches voisins
    from sklearn import svm                      Machines à vecteurs de support
    from sklearn import naive_bayes              Classifieurs naïfs de Bayes
    from sklearn import discriminant_analysis    Analyse discriminante
    from sklearn import neural_network           Réseaux de neurones (MLP)
    from sklearn import gaussian_process         Processus gaussiens
    from sklearn import cluster                  Clustering
    from sklearn import mixture                  Modèles de mélange
    from sklearn import manifold                 Apprentissage de variétés
    from sklearn import metrics                  Métriques d'évaluation
    from sklearn import inspection               Interprétabilité
    from sklearn import calibration              Calibration des probabilités
    from sklearn import multiclass               Stratégies multi-classes
    from sklearn import multioutput              Sorties multiples
    from sklearn import impute                   Imputation des valeurs manquantes
    from sklearn import compose                  ColumnTransformer
    from sklearn import isotonic                 Régression isotonique
    from sklearn import covariance               Estimation de covariance
    from sklearn import kernel_approximation     Approximation de noyau

  VERSION ET INFO :
    sklearn.__version__                          Version de scikit-learn
    sklearn.show_versions()                      Versions de toutes les dépendances
    sklearn.set_config(display="diagram")        Affichage HTML des pipelines
    sklearn.set_config(print_changed_only=True)  Affiche seulement les params modifiés

  INTERFACE UNIFIÉE (API sklearn) :
    est.fit(X, y)                                Entraîne le modèle
    est.fit(X)                                   Entraîne (non-supervisé)
    est.predict(X)                               Prédit les classes/valeurs
    est.predict_proba(X)                         Probabilités de classe
    est.predict_log_proba(X)                     Log-probabilités
    est.score(X, y)                              Score par défaut (R² ou accuracy)
    est.transform(X)                             Transforme les données
    est.fit_transform(X, y)                      Entraîne et transforme
    est.inverse_transform(X)                     Transformation inverse
    est.get_params()                             Retourne les hyperparamètres
    est.set_params(**params)                     Modifie les hyperparamètres
    est.get_feature_names_out()                  Noms des features en sortie
    est.n_features_in_                           Nombre de features attendues
    est.feature_names_in_                        Noms des features (si DataFrame)
    from sklearn.base import clone
    clone(est)                                   Clone un estimateur (params inchangés)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [datasets]  Jeux de données  —  load_*, fetch_*, make_*
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Datasets intégrés, téléchargeables et générés artificiellement.
  POURQUOI     : Tester des algorithmes, apprendre, benchmarker.
  CONTEXTE     : Prototypage, tutoriels, comparaisons d'algorithmes.

  ── DATASETS INTÉGRÉS (PETITS) ────────────────────────────────────────────────────
    datasets.load_iris()                         Classification (3 classes, 150 éch.)
    datasets.load_wine()                         Classification (3 classes, 178 éch.)
    datasets.load_breast_cancer()                Classification binaire (569 éch.)
    datasets.load_digits()                       Chiffres manuscrits (1797, 64 feat)
    datasets.load_diabetes()                     Régression (442 éch., 10 feat)
    datasets.load_linnerud()                     Régression multi-output
    datasets.load_sample_image("china.jpg")      Image de test
    bunch = datasets.load_iris()
    bunch.data                                   X (features) — ndarray
    bunch.target                                 y (cible) — ndarray
    bunch.target_names                           Noms des classes
    bunch.feature_names                          Noms des features
    bunch.DESCR                                  Description du dataset
    X, y = datasets.load_iris(return_X_y=True)  Directement X, y
    df = datasets.load_iris(as_frame=True).frame DataFrame pandas

  ── DATASETS TÉLÉCHARGEABLES (GRANDS) ────────────────────────────────────────────
    datasets.fetch_california_housing()          Régression prix immobilier CA
    datasets.fetch_california_housing(data_home="/tmp")
    datasets.fetch_20newsgroups(subset="train")  Textes (20 catégories)
    datasets.fetch_20newsgroups(categories=["sci.med","talk.politics.guns"])
    datasets.fetch_20newsgroups(remove=("headers","footers","quotes"))
    datasets.fetch_20newsgroups_vectorized()     Version déjà vectorisée
    datasets.fetch_rcv1()                        Reuters (classification texte)
    datasets.fetch_covtype()                     Type de forêt (multiclasse)
    datasets.fetch_lfw_people(min_faces_per_person=70, resize=0.4)
    datasets.fetch_olivetti_faces()              Visages Olivetti (400 images)
    datasets.fetch_openml(name="mnist_784")      Depuis OpenML
    datasets.fetch_openml(data_id=554)           Par ID OpenML
    datasets.fetch_openml(name="iris", version=1, as_frame=True)

  ── DATASETS GÉNÉRÉS ──────────────────────────────────────────────────────────────
    # Classification
    datasets.make_classification(n_samples=1000, n_features=20,
                                 n_informative=10, n_redundant=5,
                                 n_classes=3, n_clusters_per_class=1,
                                 class_sep=1.0, random_state=42)
    datasets.make_blobs(n_samples=300, centers=3, cluster_std=1.0)
    datasets.make_moons(n_samples=200, noise=0.1)
    datasets.make_circles(n_samples=200, noise=0.05, factor=0.5)
    datasets.make_multilabel_classification(n_samples=100, n_classes=5)
    datasets.make_hastie_10_2(n_samples=12000)
    # Régression
    datasets.make_regression(n_samples=1000, n_features=20,
                             n_informative=10, noise=0.1, random_state=42)
    datasets.make_friedman1(n_samples=1000, n_features=10, noise=0.0)
    datasets.make_friedman2(n_samples=1000, noise=0.0)
    datasets.make_friedman3(n_samples=1000, noise=0.0)
    # Géométrique
    datasets.make_s_curve(n_samples=1000, noise=0.1)
    datasets.make_swiss_roll(n_samples=1000, noise=0.05)
    datasets.make_low_rank_matrix(n_samples=100, n_features=50, effective_rank=5)

  EXEMPLES     :
    X, y = datasets.make_classification(n_samples=1000, n_features=10,
                                        n_informative=5, random_state=42)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [model_selection]  Sélection de modèles et validation
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Division des données, validation croisée, recherche d'hyperparamètres.
  POURQUOI     : Évaluer les modèles honnêtement et optimiser les hyperparamètres.
  CONTEXTE     : Évaluation, tuning, comparaison de modèles.

  ── DIVISION DES DONNÉES ──────────────────────────────────────────────────────────
    from sklearn.model_selection import train_test_split
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, train_size=0.7)

  ── VALIDATION CROISÉE ────────────────────────────────────────────────────────────
    from sklearn.model_selection import cross_val_score, cross_validate
    cross_val_score(est, X, y, cv=5)
    cross_val_score(est, X, y, cv=5, scoring="accuracy")
    cross_val_score(est, X, y, cv=5, scoring="roc_auc")
    cross_val_score(est, X, y, cv=5, scoring="neg_mean_squared_error")
    cross_val_score(est, X, y, cv=5, n_jobs=-1)
    cross_val_score(est, X, y, cv=5, verbose=1)
    cross_val_score(est, X, y, cv=cv_obj)        Avec objet CV personnalisé
    results = cross_validate(est, X, y, cv=5,
                             scoring=["accuracy","f1"],
                             return_train_score=True,
                             return_estimator=True)
    results["test_score"]
    results["train_score"]
    results["fit_time"]
    results["estimator"]
    from sklearn.model_selection import cross_val_predict
    y_pred = cross_val_predict(est, X, y, cv=5)
    y_pred = cross_val_predict(est, X, y, cv=5, method="predict_proba")

  ── OBJETS DE VALIDATION CROISÉE ─────────────────────────────────────────────────
    from sklearn.model_selection import (KFold, StratifiedKFold, ShuffleSplit,
        StratifiedShuffleSplit, GroupKFold, GroupShuffleSplit,
        LeaveOneOut, LeavePOut, LeaveOneGroupOut, LeavePGroupsOut,
        RepeatedKFold, RepeatedStratifiedKFold, TimeSeriesSplit)
    KFold(n_splits=5, shuffle=True, random_state=42)
    StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    ShuffleSplit(n_splits=10, test_size=0.2)
    StratifiedShuffleSplit(n_splits=10, test_size=0.2)
    GroupKFold(n_splits=5)
    GroupShuffleSplit(n_splits=5, test_size=0.2)
    LeaveOneOut()
    LeavePOut(p=2)
    LeaveOneGroupOut()
    LeavePGroupsOut(n_groups=2)
    RepeatedKFold(n_splits=5, n_repeats=10)
    RepeatedStratifiedKFold(n_splits=5, n_repeats=10)
    TimeSeriesSplit(n_splits=5)
    TimeSeriesSplit(n_splits=5, max_train_size=1000, gap=0)
    for train_idx, test_idx in KFold(5).split(X):
        X_tr, X_te = X[train_idx], X[test_idx]
    for train_idx, test_idx in StratifiedKFold(5).split(X, y):
        pass
    for train_idx, test_idx in GroupKFold(5).split(X, y, groups=groups):
        pass

  ── RECHERCHE D'HYPERPARAMÈTRES ───────────────────────────────────────────────────
    from sklearn.model_selection import GridSearchCV, RandomizedSearchCV
    # GridSearchCV
    param_grid = {"C": [0.1, 1, 10], "kernel": ["rbf", "linear"]}
    gs = GridSearchCV(SVC(), param_grid, cv=5, scoring="accuracy",
                      n_jobs=-1, verbose=1, refit=True,
                      return_train_score=True)
    gs.fit(X_train, y_train)
    gs.best_params_
    gs.best_score_
    gs.best_estimator_
    gs.cv_results_                               Dict complet de tous les résultats
    gs.best_index_
    gs.predict(X_test)
    gs.score(X_test, y_test)
    # RandomizedSearchCV
    from scipy.stats import randint, uniform
    param_dist = {"n_estimators": randint(50, 500),
                  "max_depth": [3, 5, 7, None],
                  "min_samples_split": randint(2, 20)}
    rs = RandomizedSearchCV(RandomForestClassifier(), param_dist,
                            n_iter=100, cv=5, n_jobs=-1, random_state=42)
    rs.fit(X_train, y_train)
    rs.best_params_
    # HalvingGridSearchCV / HalvingRandomSearchCV (plus rapides)
    from sklearn.model_selection import HalvingGridSearchCV, HalvingRandomSearchCV
    hs = HalvingGridSearchCV(est, param_grid, cv=5, factor=3)
    hrs = HalvingRandomSearchCV(est, param_dist, n_candidates=100, cv=5)
    hrs.fit(X_train, y_train)

  ── LEARNING CURVES ET VALIDATION CURVES ─────────────────────────────────────────
    from sklearn.model_selection import learning_curve, validation_curve
    train_sizes, train_scores, test_scores = learning_curve(
        est, X, y, cv=5,
        train_sizes=np.linspace(0.1, 1.0, 10),
        scoring="accuracy", n_jobs=-1)
    train_scores, test_scores = validation_curve(
        est, X, y, param_name="C",
        param_range=[0.001, 0.01, 0.1, 1, 10, 100],
        cv=5, scoring="accuracy")

  ── PERMUTATION TEST ──────────────────────────────────────────────────────────────
    from sklearn.model_selection import permutation_test_score
    score, perm_scores, pvalue = permutation_test_score(
        est, X, y, n_permutations=100, cv=5, scoring="accuracy")

  EXEMPLES     :
    pipe = Pipeline([("scaler", StandardScaler()), ("svc", SVC())])
    param_grid = {"svc__C": [0.1, 1, 10], "svc__kernel": ["rbf","linear"]}
    gs = GridSearchCV(pipe, param_grid, cv=5, n_jobs=-1)
    gs.fit(X_train, y_train)
    print(f"Best: {gs.best_score_:.3f} | Test: {gs.score(X_test,y_test):.3f}")

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [preprocessing]  Prétraitement  —  scalers, encoders, transformers
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Normalisation, encodage, et transformation des données.
  POURQUOI     : La plupart des algorithmes ML nécessitent des données prétraitées.
  CONTEXTE     : Toujours dans un pipeline, jamais fit sur le test set.

  ── SCALERS ───────────────────────────────────────────────────────────────────────
    from sklearn.preprocessing import (StandardScaler, MinMaxScaler,
        MaxAbsScaler, RobustScaler, Normalizer, QuantileTransformer,
        PowerTransformer)
    # StandardScaler : (X - mean) / std → N(0,1)
    StandardScaler()
    StandardScaler(with_mean=False)              Ne pas centrer (matrices creuses)
    StandardScaler(with_std=False)               Ne pas mettre à l'échelle
    scaler = StandardScaler()
    X_tr = scaler.fit_transform(X_train)
    X_te = scaler.transform(X_test)
    scaler.mean_                                 Moyennes par feature
    scaler.scale_                                Écarts-types par feature
    scaler.var_                                  Variances par feature
    scaler.inverse_transform(X_scaled)
    # MinMaxScaler : (X - min) / (max - min) → [feature_range]
    MinMaxScaler()                               Vers [0, 1]
    MinMaxScaler(feature_range=(-1, 1))          Vers [-1, 1]
    scaler.data_min_, scaler.data_max_
    scaler.data_range_
    # RobustScaler : (X - médiane) / IQR — robuste aux outliers
    RobustScaler()
    RobustScaler(quantile_range=(25.0, 75.0))
    RobustScaler(with_centering=True, with_scaling=True)
    # MaxAbsScaler : X / max(|X|) → [-1, 1], préserve les zéros
    MaxAbsScaler()
    # Normalizer : norme de chaque ligne = 1
    Normalizer(norm="l2")                        Défaut
    Normalizer(norm="l1")
    Normalizer(norm="max")
    # QuantileTransformer : vers distribution uniforme ou normale
    QuantileTransformer(output_distribution="uniform", n_quantiles=1000)
    QuantileTransformer(output_distribution="normal")
    # PowerTransformer : Yeo-Johnson ou Box-Cox
    PowerTransformer(method="yeo-johnson")       Défaut, supporte négatifs
    PowerTransformer(method="box-cox")           Valeurs > 0 uniquement
    PowerTransformer(standardize=True)

  ── ENCODEURS CATÉGORIELS ─────────────────────────────────────────────────────────
    from sklearn.preprocessing import (LabelEncoder, OrdinalEncoder,
        OneHotEncoder, LabelBinarizer, MultiLabelBinarizer)
    # LabelEncoder : classe → entier (pour y, pas X)
    le = LabelEncoder()
    le.fit_transform(["chat","chien","chat","oiseau"])   → [0, 1, 0, 2]
    le.classes_
    le.inverse_transform([0, 1, 2])
    # OrdinalEncoder : plusieurs colonnes → entiers
    OrdinalEncoder()
    OrdinalEncoder(categories=[["L","M","H"]])   Ordre explicite
    OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
    enc.categories_
    # OneHotEncoder : catégories → vecteur binaire
    OneHotEncoder()                              Matrice creuse par défaut
    OneHotEncoder(sparse_output=False)           Dense (sklearn ≥ 1.2)
    OneHotEncoder(drop="first")                  Supprime première catégorie
    OneHotEncoder(drop="if_binary")              Supprime si binaire
    OneHotEncoder(handle_unknown="ignore")       Encode à zéro si inconnu
    OneHotEncoder(handle_unknown="infrequent_if_exist")
    OneHotEncoder(min_frequency=10)              Catégories rares → "infrequent"
    OneHotEncoder(max_categories=20)
    OneHotEncoder(categories=[["a","b","c"]])    Catégories explicites
    enc.categories_
    enc.get_feature_names_out()
    # LabelBinarizer
    LabelBinarizer(neg_label=0, pos_label=1)
    # MultiLabelBinarizer
    MultiLabelBinarizer()
    mlb.fit_transform([["chat","chien"],["chat","oiseau"]])

  ── TRANSFORMATION DE FEATURES ────────────────────────────────────────────────────
    from sklearn.preprocessing import (PolynomialFeatures, Binarizer,
        KBinsDiscretizer, SplineTransformer, FunctionTransformer)
    PolynomialFeatures(degree=2)
    PolynomialFeatures(degree=3, include_bias=False)
    PolynomialFeatures(degree=2, interaction_only=True)
    pf.get_feature_names_out(["x1","x2"])
    Binarizer(threshold=0.5)
    KBinsDiscretizer(n_bins=5, encode="ordinal", strategy="uniform")
    KBinsDiscretizer(n_bins=5, encode="onehot", strategy="quantile")
    KBinsDiscretizer(n_bins=5, encode="onehot-dense", strategy="kmeans")
    kbd.bin_edges_
    SplineTransformer(n_knots=5, degree=3)
    SplineTransformer(knots="quantile", extrapolation="periodic")
    FunctionTransformer(np.log1p)
    FunctionTransformer(np.sqrt, validate=True)
    FunctionTransformer(lambda X: X**2, feature_names_out="one-to-one")

  ── IMPUTATION ────────────────────────────────────────────────────────────────────
    from sklearn.impute import (SimpleImputer, KNNImputer,
                                IterativeImputer, MissingIndicator)
    SimpleImputer(strategy="mean")               Remplace par la moyenne
    SimpleImputer(strategy="median")
    SimpleImputer(strategy="most_frequent")      Mode
    SimpleImputer(strategy="constant", fill_value=0)
    SimpleImputer(missing_values=np.nan)
    imp.statistics_
    KNNImputer(n_neighbors=5, weights="uniform")
    KNNImputer(n_neighbors=5, weights="distance")
    IterativeImputer(max_iter=10, random_state=42)  MICE
    IterativeImputer(estimator=BayesianRidge())
    IterativeImputer(initial_strategy="mean")
    MissingIndicator(features="missing-only")
    MissingIndicator(features="all")

  ── TRANSFORMATEURS DE COLONNES ───────────────────────────────────────────────────
    from sklearn.compose import (ColumnTransformer, make_column_transformer,
                                 make_column_selector, TransformedTargetRegressor)
    ColumnTransformer([
        ("num", StandardScaler(), num_cols),
        ("cat", OneHotEncoder(), cat_cols),
    ])
    ColumnTransformer([...], remainder="drop")        Supprime le reste
    ColumnTransformer([...], remainder="passthrough") Garde le reste inchangé
    ColumnTransformer([...], n_jobs=-1)
    ct.get_feature_names_out()
    make_column_selector(dtype_include=np.number)     Colonnes numériques
    make_column_selector(dtype_exclude="object")
    make_column_selector(pattern="^feat_")
    make_column_transformer(
        (StandardScaler(), num_cols),
        (OneHotEncoder(), cat_cols))
    TransformedTargetRegressor(regressor=Ridge(),
                                transformer=StandardScaler())
    TransformedTargetRegressor(regressor=Ridge(),
                                func=np.log1p, inverse_func=np.expm1)

  EXEMPLES     :
    num_pipe = Pipeline([("impute", SimpleImputer()), ("scale", StandardScaler())])
    cat_pipe = Pipeline([("impute", SimpleImputer(strategy="most_frequent")),
                         ("encode", OneHotEncoder(handle_unknown="ignore"))])
    ct = ColumnTransformer([("num", num_pipe, num_cols),
                             ("cat", cat_pipe, cat_cols)])

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pipeline]  Pipelines  —  Pipeline, make_pipeline
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Enchaîne des transformateurs et un estimateur final.
  POURQUOI     : Éviter les fuites de données, simplifier le code, compatibilité CV.
  CONTEXTE     : Toujours utiliser des pipelines en production.

  FONCTIONS PRINCIPALES :
    from sklearn.pipeline import Pipeline, make_pipeline, FeatureUnion
    Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression())])
    Pipeline([("imputer", SimpleImputer()),
              ("scaler", StandardScaler()),
              ("pca", PCA(n_components=10)),
              ("clf", SVC())])
    Pipeline([...], verbose=True)
    Pipeline([...], memory="/tmp/cache")         Cache les transformations
    pipe.steps                                   Liste (name, estimator)
    pipe.named_steps                             Dict {name: estimator}
    pipe["scaler"]                               Accès par nom
    pipe[-1]                                     Dernier estimateur
    pipe.set_params(scaler__with_mean=False)     Notation double underscore
    pipe.get_params()
    pipe.fit(X_train, y_train)
    pipe.predict(X_test)
    pipe.predict_proba(X_test)
    pipe.score(X_test, y_test)
    pipe.transform(X)                            Sans l'étape finale
    # Raccourci (noms automatiques)
    make_pipeline(StandardScaler(), PCA(10), SVC())
    # FeatureUnion : combine en parallèle
    FeatureUnion([("pca", PCA(5)), ("kbest", SelectKBest(k=10))])
    fu.fit_transform(X)                          Concatène les sorties

  NOTATION DOUBLE UNDERSCORE (hyperparamètres) :
    # Format : nom_étape__paramètre
    pipe.set_params(clf__C=10)
    param_grid = {"clf__C": [0.1, 1, 10],
                  "pca__n_components": [5, 10, 20]}
    GridSearchCV(pipe, param_grid, cv=5)

  EXEMPLES     :
    pipe = make_pipeline(StandardScaler(), SVC(kernel="rbf"))
    param_grid = {"svc__C": [0.1, 1, 10], "svc__gamma": ["scale","auto"]}
    gs = GridSearchCV(pipe, param_grid, cv=5)
    gs.fit(X_train, y_train)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [linear_model]  Modèles linéaires
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Régression linéaire, logistique, régularisée et GLM.
  POURQUOI     : Modèles interpétables, rapides, baseline solide.
  CONTEXTE     : Régression, classification, départ d'analyse.

  ── RÉGRESSION ────────────────────────────────────────────────────────────────────
    from sklearn.linear_model import (LinearRegression, Ridge, Lasso, ElasticNet,
        BayesianRidge, HuberRegressor, TheilSenRegressor, RANSACRegressor,
        QuantileRegressor, TweedieRegressor, SGDRegressor,
        LassoCV, RidgeCV, ElasticNetCV)
    LinearRegression()
    LinearRegression(fit_intercept=True)
    LinearRegression(positive=True)              Coefficients positifs
    LinearRegression(n_jobs=-1)
    reg.coef_
    reg.intercept_
    reg.rank_
    reg.singular_
    Ridge(alpha=1.0)                             L2 — régularisation ridge
    Ridge(alpha=10.0)                            Alpha plus grand = plus régularisé
    Ridge(solver="auto")                         Choix automatique
    Ridge(solver="svd")
    Ridge(solver="cholesky")
    Ridge(solver="lsqr")
    Ridge(solver="sag")                          Grandes données
    Ridge(solver="saga")
    Ridge(positive=True)
    RidgeCV(alphas=[0.1, 1, 10])                 CV intégrée
    RidgeCV(cv=5, scoring="r2")
    rcv.alpha_                                   Alpha optimal
    Lasso(alpha=1.0)                             L1 — sélection de variables
    Lasso(max_iter=1000, tol=1e-4, warm_start=True)
    Lasso(selection="cyclic")
    Lasso(selection="random")
    LassoCV(cv=5, n_alphas=100, eps=1e-3)
    lcv.alpha_
    lcv.alphas_
    ElasticNet(alpha=1.0, l1_ratio=0.5)          L1+L2
    ElasticNet(l1_ratio=0)                       → Ridge
    ElasticNet(l1_ratio=1)                       → Lasso
    ElasticNetCV(l1_ratio=[0.1,0.5,0.9,1], cv=5)
    BayesianRidge()
    BayesianRidge(n_iter=300, tol=1e-3, compute_score=True)
    reg.lambda_                                  Précision du bruit
    reg.alpha_
    reg.sigma_                                   Covariance postérieure
    HuberRegressor(epsilon=1.35, alpha=0.0001)   Robuste aux outliers
    TheilSenRegressor()                          Robuste (Theil-Sen)
    RANSACRegressor(min_samples=0.5, residual_threshold=1.0, max_trials=100)
    QuantileRegressor(quantile=0.5, alpha=1.0)   Régression par quantile
    TweedieRegressor(power=0, alpha=1.0)         GLM (0=norm, 1=Poisson, 2=Gamma)
    SGDRegressor(loss="squared_error", penalty="l2",
                 alpha=0.0001, max_iter=1000, tol=1e-3)
    SGDRegressor(loss="huber", epsilon=0.1)
    SGDRegressor(learning_rate="invscaling", warm_start=True)
    # Chemin de régularisation
    from sklearn.linear_model import lasso_path, enet_path
    alphas, coefs, _ = lasso_path(X, y, n_alphas=100)

  ── CLASSIFICATION ────────────────────────────────────────────────────────────────
    from sklearn.linear_model import (LogisticRegression, RidgeClassifier,
        SGDClassifier, Perceptron, PassiveAggressiveClassifier,
        LogisticRegressionCV)
    LogisticRegression(C=1.0)                    C = 1/alpha (inverse régularisation)
    LogisticRegression(penalty="l2")             L2 (défaut)
    LogisticRegression(penalty="l1", solver="saga")
    LogisticRegression(penalty="elasticnet", l1_ratio=0.5, solver="saga")
    LogisticRegression(penalty=None)             Sans régularisation
    LogisticRegression(solver="lbfgs")           Défaut, multi-classes
    LogisticRegression(solver="liblinear")       Petit datasets
    LogisticRegression(solver="sag")             Grands datasets
    LogisticRegression(solver="saga")            L1, grands datasets
    LogisticRegression(solver="newton-cg")
    LogisticRegression(solver="newton-cholesky")
    LogisticRegression(multi_class="auto")       Défaut
    LogisticRegression(multi_class="ovr")        One-vs-rest
    LogisticRegression(multi_class="multinomial") Softmax
    LogisticRegression(max_iter=1000)
    LogisticRegression(class_weight="balanced")
    LogisticRegression(class_weight={0:1, 1:5})
    LogisticRegression(warm_start=True)
    clf.coef_
    clf.intercept_
    LogisticRegressionCV(Cs=10, cv=5)
    LogisticRegressionCV(Cs=[0.01,0.1,1,10])
    lcv.C_
    RidgeClassifier(alpha=1.0, class_weight="balanced")
    SGDClassifier(loss="hinge")                  Perceptron SVM
    SGDClassifier(loss="modified_huber")         Probas calibrées
    SGDClassifier(loss="log_loss")               Régression logistique SGD
    SGDClassifier(penalty="l2", alpha=0.0001, class_weight="balanced", n_jobs=-1)
    Perceptron()
    PassiveAggressiveClassifier(C=1.0)

  EXEMPLES     :
    ridge = RidgeCV(alphas=np.logspace(-3, 3, 100), cv=5)
    ridge.fit(X_train, y_train)
    print(f"Alpha optimal : {ridge.alpha_:.4f}")
    lasso = LassoCV(cv=5, random_state=42).fit(X_train, y_train)
    selected = np.where(lasso.coef_ != 0)[0]

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ensemble]  Méthodes d'ensemble
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Forêts aléatoires, gradient boosting, bagging, voting, stacking.
  POURQUOI     : Généralement les modèles les plus performants sur données tabulaires.
  CONTEXTE     : Compétitions, production, baseline solide.

  ── FORÊTS ALÉATOIRES ────────────────────────────────────────────────────────────
    from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
    RandomForestClassifier(n_estimators=100)
    RandomForestClassifier(max_features="sqrt")  √p features par split (défaut clf)
    RandomForestClassifier(max_features="log2")
    RandomForestClassifier(max_features=0.3)     30% des features
    RandomForestClassifier(max_features=None)    Toutes
    RandomForestClassifier(max_depth=10)
    RandomForestClassifier(min_samples_split=2)
    RandomForestClassifier(min_samples_leaf=1)
    RandomForestClassifier(max_leaf_nodes=None)
    RandomForestClassifier(min_impurity_decrease=0.0)
    RandomForestClassifier(bootstrap=True)
    RandomForestClassifier(oob_score=True)       Score out-of-bag
    RandomForestClassifier(class_weight="balanced")
    RandomForestClassifier(class_weight="balanced_subsample")
    RandomForestClassifier(ccp_alpha=0.0)        Cost-complexity pruning
    RandomForestClassifier(n_jobs=-1, random_state=42, warm_start=True)
    rf.feature_importances_                      Importance MDI par feature
    rf.oob_score_
    rf.oob_decision_function_
    rf.estimators_                               Liste des arbres
    RandomForestRegressor(n_estimators=100, max_features=1.0)
    rf.predict(X)                                Moyenne des arbres
    from sklearn.ensemble import ExtraTreesClassifier, ExtraTreesRegressor
    ExtraTreesClassifier(n_estimators=100)       Mêmes params que RandomForest

  ── GRADIENT BOOSTING ─────────────────────────────────────────────────────────────
    from sklearn.ensemble import (GradientBoostingClassifier,
        GradientBoostingRegressor, HistGradientBoostingClassifier,
        HistGradientBoostingRegressor)
    GradientBoostingClassifier(n_estimators=100, learning_rate=0.1, max_depth=3)
    GradientBoostingClassifier(loss="log_loss")  Défaut
    GradientBoostingClassifier(loss="exponential")
    GradientBoostingClassifier(subsample=0.8)    Stochastic GB
    GradientBoostingClassifier(max_features="sqrt")
    GradientBoostingClassifier(warm_start=True)
    GradientBoostingClassifier(validation_fraction=0.1, n_iter_no_change=10)
    gb.feature_importances_
    gb.train_score_
    # HistGradientBoosting — beaucoup plus rapide, supporte NaN nativement
    HistGradientBoostingClassifier(max_iter=100, learning_rate=0.1)
    HistGradientBoostingClassifier(max_depth=None, max_leaf_nodes=31)
    HistGradientBoostingClassifier(min_samples_leaf=20)
    HistGradientBoostingClassifier(l2_regularization=0.0)
    HistGradientBoostingClassifier(max_bins=255)
    HistGradientBoostingClassifier(categorical_features=None)
    HistGradientBoostingClassifier(monotonic_cst={"feat1": 1, "feat2": -1})
    HistGradientBoostingClassifier(interaction_cst=[[0,1],[2,3]])
    HistGradientBoostingClassifier(early_stopping=True,
                                   validation_fraction=0.1,
                                   n_iter_no_change=10, tol=1e-7)
    HistGradientBoostingClassifier(class_weight="balanced", random_state=42)
    hgb.n_iter_
    hgb.train_score_
    hgb.validation_score_
    GradientBoostingRegressor(loss="squared_error")
    GradientBoostingRegressor(loss="absolute_error")
    GradientBoostingRegressor(loss="huber", alpha=0.9)
    GradientBoostingRegressor(loss="quantile", alpha=0.5)
    HistGradientBoostingRegressor(loss="squared_error")
    HistGradientBoostingRegressor(loss="absolute_error")
    HistGradientBoostingRegressor(loss="gamma")
    HistGradientBoostingRegressor(loss="poisson")
    HistGradientBoostingRegressor(loss="quantile", quantile=0.5)

  ── ADABOOST ──────────────────────────────────────────────────────────────────────
    from sklearn.ensemble import AdaBoostClassifier, AdaBoostRegressor
    AdaBoostClassifier(n_estimators=50, learning_rate=1.0)
    AdaBoostClassifier(estimator=DecisionTreeClassifier(max_depth=1))
    AdaBoostClassifier(algorithm="SAMME")
    AdaBoostClassifier(algorithm="SAMME.R")      Défaut
    AdaBoostRegressor(n_estimators=50, loss="linear")
    AdaBoostRegressor(loss="square")
    AdaBoostRegressor(loss="exponential")

  ── BAGGING ───────────────────────────────────────────────────────────────────────
    from sklearn.ensemble import BaggingClassifier, BaggingRegressor
    BaggingClassifier(estimator=DecisionTreeClassifier(), n_estimators=10)
    BaggingClassifier(max_samples=1.0, max_features=1.0)
    BaggingClassifier(bootstrap=True, oob_score=True, n_jobs=-1)

  ── VOTING ────────────────────────────────────────────────────────────────────────
    from sklearn.ensemble import VotingClassifier, VotingRegressor
    VotingClassifier([("lr", LogisticRegression()),
                      ("rf", RandomForestClassifier()),
                      ("svc", SVC(probability=True))])
    VotingClassifier(estimators=[...], voting="hard")    Vote majoritaire
    VotingClassifier(estimators=[...], voting="soft")    Moyenne probas
    VotingClassifier(estimators=[...], voting="soft", weights=[2,1,1])
    VotingRegressor(estimators=[...], weights=[1,2,1])

  ── STACKING ──────────────────────────────────────────────────────────────────────
    from sklearn.ensemble import StackingClassifier, StackingRegressor
    StackingClassifier(estimators=[("lr", LogisticRegression()),
                                    ("rf", RandomForestClassifier())],
                       final_estimator=LogisticRegression(),
                       cv=5, passthrough=False, n_jobs=-1)
    StackingRegressor(estimators=[...], final_estimator=Ridge())

  ── ISOLATION FOREST ──────────────────────────────────────────────────────────────
    from sklearn.ensemble import IsolationForest
    IsolationForest(n_estimators=100, contamination=0.1, random_state=42)
    IsolationForest(max_samples="auto")
    IsolationForest(max_features=1.0)
    iso.fit_predict(X)                           1=normal, -1=anomalie
    iso.score_samples(X)                         Score d'anomalie (négatif)
    iso.decision_function(X)                     Score centré autour de 0

  EXEMPLES     :
    hgb = HistGradientBoostingClassifier(max_iter=200, early_stopping=True,
                                          random_state=42)
    hgb.fit(X_train, y_train)  # NaN supportés nativement
    importances = rf.feature_importances_
    indices = np.argsort(importances)[::-1]

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [svm]  Machines à vecteurs de support
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Classification, régression et détection d'anomalies par SVM.
  POURQUOI     : Performant en haute dimension, noyaux flexibles.
  CONTEXTE     : Texte, images, bioinformatique, petits datasets.

  FONCTIONS PRINCIPALES :
    from sklearn.svm import SVC, SVR, LinearSVC, LinearSVR, NuSVC, NuSVR, OneClassSVM
    SVC(C=1.0)
    SVC(kernel="rbf")                            Défaut
    SVC(kernel="linear")
    SVC(kernel="poly", degree=3, coef0=0)
    SVC(kernel="sigmoid", coef0=0)
    SVC(kernel=custom_func)                      Noyau personnalisé
    SVC(gamma="scale")                           γ = 1/(n_features * Var(X)) défaut
    SVC(gamma="auto")                            γ = 1/n_features
    SVC(gamma=0.01)
    SVC(probability=True)                        Active predict_proba (Platt scaling)
    SVC(class_weight="balanced")
    SVC(decision_function_shape="ovr")           Défaut
    SVC(decision_function_shape="ovo")
    SVC(cache_size=200)                          Cache kernel en MB
    SVC(max_iter=-1, shrinking=True, tol=1e-3)
    SVC(random_state=42)                         Avec probability=True
    clf.support_vectors_
    clf.support_
    clf.n_support_
    clf.dual_coef_
    clf.coef_                                    Noyau linéaire uniquement
    clf.intercept_
    SVR(kernel="rbf", C=1.0, epsilon=0.1)
    LinearSVC(C=1.0, penalty="l2", loss="squared_hinge", max_iter=1000)
    LinearSVC(penalty="l1", loss="squared_hinge", dual=False)
    LinearSVC(multi_class="ovr")
    LinearSVC(multi_class="crammer_singer")
    LinearSVC(class_weight="balanced")
    LinearSVR(C=1.0, epsilon=0.0)
    NuSVC(nu=0.5)                                nu ∈ (0,1] = proportion de SV
    NuSVR(nu=0.5, C=1.0)
    OneClassSVM(nu=0.1, kernel="rbf")            Détection d'anomalies

  EXEMPLES     :
    pipe = make_pipeline(StandardScaler(), SVC(kernel="rbf", C=10, gamma=0.01))
    pipe.fit(X_train, y_train)
    # Toujours normaliser avant SVM

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tree]  Arbres de décision
└────────────────────────────────────────────────────────────────────────────────────┘
  FONCTIONS PRINCIPALES :
    from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
    DecisionTreeClassifier()
    DecisionTreeClassifier(criterion="gini")     Défaut
    DecisionTreeClassifier(criterion="entropy")
    DecisionTreeClassifier(criterion="log_loss")
    DecisionTreeClassifier(splitter="best")      Défaut
    DecisionTreeClassifier(splitter="random")
    DecisionTreeClassifier(max_depth=5)
    DecisionTreeClassifier(min_samples_split=2)
    DecisionTreeClassifier(min_samples_leaf=1)
    DecisionTreeClassifier(max_features="sqrt")
    DecisionTreeClassifier(max_leaf_nodes=None)
    DecisionTreeClassifier(min_impurity_decrease=0.0)
    DecisionTreeClassifier(class_weight="balanced")
    DecisionTreeClassifier(ccp_alpha=0.0)        Cost-Complexity Pruning
    DecisionTreeClassifier(random_state=42)
    tree.feature_importances_
    tree.get_depth()
    tree.get_n_leaves()
    tree.tree_                                   Structure interne
    DecisionTreeRegressor(criterion="squared_error")
    DecisionTreeRegressor(criterion="friedman_mse")
    DecisionTreeRegressor(criterion="absolute_error")
    DecisionTreeRegressor(criterion="poisson")
    # Élagage
    path = tree.cost_complexity_pruning_path(X_train, y_train)
    path.ccp_alphas
    # Visualisation
    from sklearn.tree import plot_tree, export_text, export_graphviz
    plot_tree(tree, feature_names=feat_names, class_names=class_names,
              filled=True, rounded=True)
    print(export_text(tree, feature_names=feat_names))
    export_graphviz(tree, out_file="tree.dot", filled=True, rounded=True)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [neighbors]  k plus proches voisins
└────────────────────────────────────────────────────────────────────────────────────┘
  FONCTIONS PRINCIPALES :
    from sklearn.neighbors import (KNeighborsClassifier, KNeighborsRegressor,
        RadiusNeighborsClassifier, RadiusNeighborsRegressor,
        NearestNeighbors, KernelDensity, LocalOutlierFactor,
        NeighborhoodComponentsAnalysis)
    KNeighborsClassifier(n_neighbors=5, weights="uniform")
    KNeighborsClassifier(n_neighbors=5, weights="distance")
    KNeighborsClassifier(algorithm="auto")       Défaut
    KNeighborsClassifier(algorithm="ball_tree")
    KNeighborsClassifier(algorithm="kd_tree")
    KNeighborsClassifier(algorithm="brute")
    KNeighborsClassifier(metric="euclidean")
    KNeighborsClassifier(metric="manhattan")
    KNeighborsClassifier(metric="minkowski", p=2)
    KNeighborsClassifier(metric="chebyshev")
    KNeighborsClassifier(metric="cosine")
    KNeighborsClassifier(n_jobs=-1)
    KNeighborsRegressor(n_neighbors=5)
    RadiusNeighborsClassifier(radius=1.0)
    # Recherche de voisins (sans classification)
    nn = NearestNeighbors(n_neighbors=5, algorithm="ball_tree")
    nn.fit(X)
    distances, indices = nn.kneighbors(X_query)
    nn.radius_neighbors(X, radius=1.0)
    nn.kneighbors_graph(X, mode="connectivity")
    # KDE
    KernelDensity(bandwidth=1.0, kernel="gaussian")
    KernelDensity(kernel="tophat")
    KernelDensity(kernel="epanechnikov")
    kde.score_samples(X)                         Log-densité par point
    kde.sample(n_samples=100)
    # Détection d'anomalies
    LocalOutlierFactor(n_neighbors=20, contamination=0.1)
    lof.fit_predict(X)                           1=normal, -1=anomalie
    lof.negative_outlier_factor_

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [naive_bayes]  Naïfs de Bayes  |  [discriminant_analysis]
└────────────────────────────────────────────────────────────────────────────────────┘
  FONCTIONS PRINCIPALES :
    from sklearn.naive_bayes import (GaussianNB, MultinomialNB, BernoulliNB,
                                     ComplementNB, CategoricalNB)
    GaussianNB()                                 Features continus
    GaussianNB(var_smoothing=1e-9)
    GaussianNB(priors=[0.3, 0.7])
    gnb.class_prior_
    gnb.theta_                                   Moyennes par classe
    gnb.var_                                     Variances par classe
    MultinomialNB(alpha=1.0)                     Comptages (TF-IDF)
    MultinomialNB(alpha=0)                       Sans lissage Laplace
    BernoulliNB(alpha=1.0, binarize=0.0)         Features binaires
    ComplementNB(alpha=1.0)                      Texte déséquilibré
    CategoricalNB(alpha=1.0)
    from sklearn.discriminant_analysis import (LinearDiscriminantAnalysis,
                                               QuadraticDiscriminantAnalysis)
    LinearDiscriminantAnalysis()
    LinearDiscriminantAnalysis(solver="svd")     Défaut
    LinearDiscriminantAnalysis(solver="eigen")
    LinearDiscriminantAnalysis(n_components=2)   Réduction de dimension
    LinearDiscriminantAnalysis(shrinkage="auto") Ledoit-Wolf
    LinearDiscriminantAnalysis(shrinkage=0.5)    Manuel [0,1]
    lda.transform(X)
    lda.explained_variance_ratio_
    QuadraticDiscriminantAnalysis(reg_param=0.0)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [neural_network]  Réseaux de neurones  —  MLP
└────────────────────────────────────────────────────────────────────────────────────┘
  FONCTIONS PRINCIPALES :
    from sklearn.neural_network import MLPClassifier, MLPRegressor
    MLPClassifier(hidden_layer_sizes=(100,))     1 couche de 100
    MLPClassifier(hidden_layer_sizes=(256,128,64))  3 couches
    MLPClassifier(activation="relu")             Défaut
    MLPClassifier(activation="tanh")
    MLPClassifier(activation="logistic")
    MLPClassifier(solver="adam")                 Défaut
    MLPClassifier(solver="sgd")
    MLPClassifier(solver="lbfgs")                Petits datasets
    MLPClassifier(alpha=0.0001)                  L2 régularisation
    MLPClassifier(batch_size="auto")
    MLPClassifier(learning_rate="constant")      Défaut SGD
    MLPClassifier(learning_rate="adaptive")
    MLPClassifier(learning_rate_init=0.001)
    MLPClassifier(max_iter=200, tol=1e-4)
    MLPClassifier(early_stopping=True,
                  validation_fraction=0.1, n_iter_no_change=10)
    MLPClassifier(momentum=0.9, nesterovs_momentum=True)
    MLPClassifier(beta_1=0.9, beta_2=0.999)      Adam betas
    MLPClassifier(random_state=42)
    mlp.loss_
    mlp.best_loss_
    mlp.loss_curve_
    mlp.coefs_                                   Poids par couche
    mlp.intercepts_                              Biais par couche
    mlp.n_iter_
    MLPRegressor(hidden_layer_sizes=(100,))

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [gaussian_process]  Processus gaussiens
└────────────────────────────────────────────────────────────────────────────────────┘
  FONCTIONS PRINCIPALES :
    from sklearn.gaussian_process import GaussianProcessClassifier, GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import (RBF, Matern, DotProduct,
        ConstantKernel, WhiteKernel, ExpSineSquared, RationalQuadratic,
        Sum, Product)
    GaussianProcessRegressor(kernel=RBF())
    GaussianProcessRegressor(kernel=RBF() + WhiteKernel())
    GaussianProcessRegressor(kernel=Matern(nu=2.5))
    GaussianProcessRegressor(alpha=1e-10)        Bruit de régularisation
    GaussianProcessRegressor(n_restarts_optimizer=5)
    GaussianProcessRegressor(normalize_y=True)
    y_pred, y_std = gpr.predict(X, return_std=True)
    y_pred, y_cov = gpr.predict(X, return_cov=True)
    gpr.sample_y(X, n_samples=10)
    gpr.log_marginal_likelihood_value_
    GaussianProcessClassifier(kernel=RBF())
    GaussianProcessClassifier(n_restarts_optimizer=5)
    # Kernels
    RBF(length_scale=1.0, length_scale_bounds=(1e-2, 1e2))
    Matern(length_scale=1.0, nu=1.5)             nu=0.5,1.5,2.5,∞
    ConstantKernel(constant_value=1.0)
    WhiteKernel(noise_level=1.0)
    ExpSineSquared(length_scale=1.0, periodicity=3.0)
    RationalQuadratic(length_scale=1.0, alpha=1.0)
    DotProduct(sigma_0=1.0)
    k1 + k2                                      Somme de kernels
    k1 * k2                                      Produit de kernels

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [cluster]  Clustering
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Clustering partitionnel, hiérarchique et par densité.
  POURQUOI     : Explorer données non étiquetées, segmenter des populations.
  CONTEXTE     : Segmentation clients, exploration, compression.

  FONCTIONS PRINCIPALES :
    from sklearn.cluster import (KMeans, MiniBatchKMeans, AgglomerativeClustering,
        DBSCAN, HDBSCAN, OPTICS, SpectralClustering, Birch, MeanShift,
        AffinityPropagation, FeatureAgglomeration)
    # K-Means
    KMeans(n_clusters=8)
    KMeans(n_clusters=5, init="k-means++")       Défaut
    KMeans(n_clusters=5, init="random")
    KMeans(n_clusters=5, init=centres_init)
    KMeans(n_clusters=5, n_init=10)              10 initialisations
    KMeans(n_clusters=5, n_init="auto")
    KMeans(n_clusters=5, max_iter=300, tol=1e-4)
    KMeans(n_clusters=5, algorithm="lloyd")      Défaut
    KMeans(n_clusters=5, algorithm="elkan")
    KMeans(n_clusters=5, random_state=42)
    km.labels_
    km.cluster_centers_
    km.inertia_                                  WCSS
    km.n_iter_
    km.predict(X_new)
    MiniBatchKMeans(n_clusters=5, batch_size=1024)
    # Agglomératif
    AgglomerativeClustering(n_clusters=5)
    AgglomerativeClustering(n_clusters=5, linkage="ward")    Défaut
    AgglomerativeClustering(n_clusters=5, linkage="complete")
    AgglomerativeClustering(n_clusters=5, linkage="average")
    AgglomerativeClustering(n_clusters=5, linkage="single")
    AgglomerativeClustering(n_clusters=None, distance_threshold=5)
    AgglomerativeClustering(metric="euclidean")
    AgglomerativeClustering(metric="cosine", linkage="average")
    AgglomerativeClustering(connectivity=connectivity_matrix)
    agg.labels_
    agg.children_                                Pour le dendrogramme
    # DBSCAN
    DBSCAN(eps=0.5, min_samples=5)
    DBSCAN(metric="euclidean")
    DBSCAN(metric="precomputed")                 Matrice de distances précalculée
    DBSCAN(n_jobs=-1)
    dbs.labels_                                  -1 = bruit
    dbs.core_sample_indices_
    dbs.components_
    # HDBSCAN (sklearn ≥ 1.3)
    HDBSCAN(min_cluster_size=5)
    HDBSCAN(min_samples=None, cluster_selection_epsilon=0.0)
    HDBSCAN(metric="euclidean", n_jobs=-1)
    hdbscan.labels_                              -1 = bruit
    hdbscan.probabilities_
    hdbscan.cluster_persistence_
    # OPTICS
    OPTICS(min_samples=5, xi=0.05, min_cluster_size=0.1)
    # Spectral
    SpectralClustering(n_clusters=5, affinity="rbf")
    SpectralClustering(n_clusters=5, affinity="nearest_neighbors")
    SpectralClustering(n_clusters=5, affinity="precomputed")
    SpectralClustering(n_clusters=5, assign_labels="kmeans")
    SpectralClustering(n_clusters=5, assign_labels="discretize")
    SpectralClustering(n_clusters=5, assign_labels="cluster_qr")
    # MeanShift
    MeanShift(bandwidth=None, bin_seeding=True)
    from sklearn.cluster import estimate_bandwidth
    bw = estimate_bandwidth(X, quantile=0.3, n_samples=500)
    ms.cluster_centers_
    # AffinityPropagation
    AffinityPropagation(damping=0.5, preference=None, max_iter=200)
    ap.cluster_centers_indices_
    # Birch
    Birch(n_clusters=5, threshold=0.5, branching_factor=50)
    # FeatureAgglomeration
    FeatureAgglomeration(n_clusters=10, linkage="ward")
    fa.labels_                                   Cluster de chaque feature
    fa.transform(X)                              Réduit à n_clusters features

  EXEMPLES     :
    inertias = []
    for k in range(1, 11):
        km = KMeans(n_clusters=k, n_init=10, random_state=42)
        inertias.append(km.fit(X).inertia_)
    plt.plot(range(1,11), inertias, marker="o")

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [decomposition]  Réduction de dimension
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : PCA, NMF, ICA, SVD tronquée et autres décompositions.
  POURQUOI     : Visualisation, réduction du bruit, compression.
  CONTEXTE     : Avant clustering, visualisation, compression de features.

  FONCTIONS PRINCIPALES :
    from sklearn.decomposition import (PCA, TruncatedSVD, NMF, FastICA,
        LatentDirichletAllocation, IncrementalPCA, KernelPCA,
        SparsePCA, DictionaryLearning, FactorAnalysis)
    # PCA
    PCA(n_components=2)
    PCA(n_components=0.95)                       Garde 95% de la variance
    PCA(n_components=None)                       Toutes les composantes
    PCA(n_components="mle")                      Estimation auto (Minka)
    PCA(whiten=True)                             Blanchiment (var = 1)
    PCA(svd_solver="auto")                       Défaut
    PCA(svd_solver="full")
    PCA(svd_solver="randomized")                 Rapide pour grandes matrices
    PCA(svd_solver="arpack")                     Grand, peu de composantes
    PCA(random_state=42)
    pca.explained_variance_ratio_
    pca.cumsum()                                 Variance cumulée
    pca.components_                              Axes (n_comp × n_feat)
    pca.singular_values_
    pca.mean_
    pca.n_components_
    pca.transform(X)
    pca.inverse_transform(X_pca)
    # KernelPCA
    KernelPCA(n_components=5, kernel="rbf")
    KernelPCA(kernel="poly", degree=3)
    KernelPCA(kernel="cosine")
    KernelPCA(fit_inverse_transform=True)
    # IncrementalPCA
    IncrementalPCA(n_components=10, batch_size=200)
    ipca.partial_fit(X_batch)
    # TruncatedSVD (matrices creuses)
    TruncatedSVD(n_components=100, algorithm="randomized", n_iter=5)
    svd.explained_variance_ratio_
    # NMF
    NMF(n_components=10, init="nndsvd")
    NMF(n_components=10, init="random", random_state=42)
    NMF(max_iter=200, tol=1e-4)
    nmf.components_                              Matrice H (composantes)
    nmf.reconstruction_err_
    # FastICA
    FastICA(n_components=10, algorithm="parallel")
    FastICA(fun="logcosh")                       Défaut
    FastICA(fun="exp")
    FastICA(whiten="unit-variance")
    # LDA (topic modeling)
    LatentDirichletAllocation(n_components=10, max_iter=10)
    LatentDirichletAllocation(learning_method="batch")
    LatentDirichletAllocation(learning_method="online")
    lda_model.components_                        Topics (n_topics × n_words)
    # FactorAnalysis
    FactorAnalysis(n_components=10)
    fa.components_
    fa.noise_variance_

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [manifold]  Apprentissage de variétés (non-linéaire)
└────────────────────────────────────────────────────────────────────────────────────┘
  FONCTIONS PRINCIPALES :
    from sklearn.manifold import (TSNE, MDS, Isomap, LocallyLinearEmbedding,
                                   SpectralEmbedding)
    TSNE(n_components=2, perplexity=30)
    TSNE(n_components=2, perplexity=30, n_iter=1000)
    TSNE(learning_rate="auto")                   Défaut sklearn ≥ 1.2
    TSNE(method="barnes_hut")                    Défaut (rapide)
    TSNE(method="exact")                         Lent
    TSNE(metric="euclidean", n_jobs=-1, random_state=42)
    tsne.embedding_
    tsne.kl_divergence_
    MDS(n_components=2, metric=True)
    MDS(n_components=2, metric=False)            MDS non-métrique
    MDS(dissimilarity="precomputed")             Depuis matrice de distances
    Isomap(n_neighbors=5, n_components=2)
    LocallyLinearEmbedding(n_neighbors=5, n_components=2, method="standard")
    SpectralEmbedding(n_components=2, affinity="rbf")

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mixture]  Modèles de mélange
└────────────────────────────────────────────────────────────────────────────────────┘
  FONCTIONS PRINCIPALES :
    from sklearn.mixture import GaussianMixture, BayesianGaussianMixture
    GaussianMixture(n_components=3)
    GaussianMixture(n_components=3, covariance_type="full")   Défaut
    GaussianMixture(n_components=3, covariance_type="tied")
    GaussianMixture(n_components=3, covariance_type="diag")
    GaussianMixture(n_components=3, covariance_type="spherical")
    GaussianMixture(n_components=3, max_iter=100, tol=1e-3)
    GaussianMixture(n_components=3, n_init=5)    Plusieurs initialisations
    GaussianMixture(n_components=3, init_params="kmeans")  Défaut
    GaussianMixture(n_components=3, init_params="k-means++")
    GaussianMixture(n_components=3, init_params="random")
    GaussianMixture(n_components=3, reg_covar=1e-6)
    GaussianMixture(n_components=3, random_state=42)
    gm.fit(X)
    gm.predict(X)                                Labels de cluster
    gm.predict_proba(X)                          Proba d'appartenance
    gm.score_samples(X)                          Log-vraisemblance par point
    gm.score(X)                                  Log-vraisemblance moyenne
    gm.sample(n_samples=100)
    gm.bic(X)                                    BIC (sélection du nb de composantes)
    gm.aic(X)                                    AIC
    gm.means_
    gm.covariances_
    gm.weights_
    gm.precisions_
    gm.converged_
    gm.n_iter_
    BayesianGaussianMixture(n_components=10)     Détermine n automatiquement
    BayesianGaussianMixture(weight_concentration_prior=1e-2)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [feature_selection]  Sélection de features
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Sélectionne les features les plus informatives.
  POURQUOI     : Réduire la dimensionnalité, améliorer les modèles.
  CONTEXTE     : Preprocessing avant entraînement.

  FONCTIONS PRINCIPALES :
    from sklearn.feature_selection import (SelectKBest, SelectPercentile,
        chi2, f_classif, f_regression, mutual_info_classif,
        mutual_info_regression, VarianceThreshold, RFE, RFECV,
        SelectFromModel, SequentialFeatureSelector)
    # Tests univariés
    SelectKBest(f_classif, k=10)                 F-test classification
    SelectKBest(chi2, k=10)                      Chi-deux (données ≥ 0)
    SelectKBest(mutual_info_classif, k=10)       Information mutuelle
    SelectKBest(f_regression, k=10)              F-test régression
    SelectKBest(mutual_info_regression, k=10)
    SelectKBest(f_classif, k="all")              Tous les scores
    skb.scores_
    skb.pvalues_
    skb.get_feature_names_out()
    skb.get_support()                            Masque booléen
    SelectPercentile(f_classif, percentile=10)   Top 10%
    # Seuil de variance
    VarianceThreshold(threshold=0.0)             Supprime les features constantes
    VarianceThreshold(threshold=0.01)
    vt.variances_
    # RFE
    RFE(estimator=SVC(kernel="linear"), n_features_to_select=10)
    RFE(estimator=LinearSVC(), step=1)
    RFE(estimator=LinearSVC(), step=0.1)         10% par étape
    rfe.support_
    rfe.ranking_
    RFECV(estimator=SVC(), cv=5)
    RFECV(estimator=SVC(), min_features_to_select=5, scoring="accuracy")
    rfecv.n_features_
    rfecv.cv_results_
    # SelectFromModel
    SelectFromModel(RandomForestClassifier())
    SelectFromModel(Lasso(alpha=0.01))
    SelectFromModel(estimator, threshold="mean")
    SelectFromModel(estimator, threshold="median")
    SelectFromModel(estimator, threshold="1.25*mean")
    SelectFromModel(estimator, max_features=10)
    SelectFromModel(estimator, prefit=True)
    # Sequential Feature Selection
    SequentialFeatureSelector(estimator, n_features_to_select=5,
                               direction="forward", cv=5)
    SequentialFeatureSelector(estimator, n_features_to_select=5,
                               direction="backward")
    SequentialFeatureSelector(estimator, n_features_to_select="auto",
                               tol=0.01, cv=5)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [feature_extraction]  Extraction de features texte et image
└────────────────────────────────────────────────────────────────────────────────────┘
  FONCTIONS PRINCIPALES :
    from sklearn.feature_extraction.text import (CountVectorizer, TfidfVectorizer,
        TfidfTransformer, HashingVectorizer)
    # CountVectorizer
    CountVectorizer()
    CountVectorizer(max_features=10000)
    CountVectorizer(min_df=5)                    Min 5 documents
    CountVectorizer(max_df=0.95)                 Max 95% des docs
    CountVectorizer(ngram_range=(1,2))           Uni et bigrammes
    CountVectorizer(analyzer="word")             Défaut
    CountVectorizer(analyzer="char")
    CountVectorizer(analyzer="char_wb")
    CountVectorizer(stop_words="english")
    CountVectorizer(stop_words=["le","la","les"])
    CountVectorizer(lowercase=True)              Défaut
    CountVectorizer(strip_accents="unicode")
    CountVectorizer(token_pattern=r"(?u)\b\w+\b")
    CountVectorizer(tokenizer=custom_tokenizer)
    CountVectorizer(vocabulary=vocab_dict)
    CountVectorizer(binary=True)                 0/1 pas de comptage
    cv.vocabulary_
    cv.get_feature_names_out()
    cv.transform(corpus)                         Matrice creuse CSR
    # TfidfVectorizer
    TfidfVectorizer()
    TfidfVectorizer(use_idf=True, smooth_idf=True)  Défaut
    TfidfVectorizer(sublinear_tf=True)           log(1+tf)
    TfidfVectorizer(norm="l2")                   Défaut
    TfidfVectorizer(norm="l1")
    TfidfVectorizer(norm=None)
    TfidfVectorizer(ngram_range=(1,2), max_features=50000)
    tv.idf_
    # HashingVectorizer
    HashingVectorizer(n_features=2**20)
    HashingVectorizer(alternate_sign=True, norm="l2")
    # TfidfTransformer (depuis CountVectorizer)
    TfidfTransformer(use_idf=True, smooth_idf=True, sublinear_tf=False)
    # Images
    from sklearn.feature_extraction import image
    image.extract_patches_2d(img, patch_size=(5,5))

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [metrics]  Métriques d'évaluation
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Métriques pour classification, régression et clustering.
  POURQUOI     : Choisir la bonne métrique selon le problème.
  CONTEXTE     : Évaluation, comparaison, monitoring.

  ── CLASSIFICATION ────────────────────────────────────────────────────────────────
    from sklearn.metrics import (accuracy_score, balanced_accuracy_score,
        precision_score, recall_score, f1_score, fbeta_score,
        precision_recall_fscore_support, classification_report,
        confusion_matrix, ConfusionMatrixDisplay,
        roc_auc_score, roc_curve, auc, precision_recall_curve,
        average_precision_score, brier_score_loss, log_loss,
        cohen_kappa_score, matthews_corrcoef, jaccard_score, hamming_loss)
    accuracy_score(y_true, y_pred)
    accuracy_score(y_true, y_pred, normalize=False)  Nombre correct
    balanced_accuracy_score(y_true, y_pred)
    balanced_accuracy_score(y_true, y_pred, adjusted=True)
    precision_score(y_true, y_pred)
    precision_score(y_true, y_pred, average="binary")   Défaut
    precision_score(y_true, y_pred, average="micro")
    precision_score(y_true, y_pred, average="macro")
    precision_score(y_true, y_pred, average="weighted")
    precision_score(y_true, y_pred, average=None)        Par classe
    precision_score(y_true, y_pred, zero_division=0)
    recall_score(y_true, y_pred, average="macro")
    f1_score(y_true, y_pred, average="weighted")
    fbeta_score(y_true, y_pred, beta=2)          β>1 → favorise recall
    fbeta_score(y_true, y_pred, beta=0.5)        β<1 → favorise precision
    precision_recall_fscore_support(y_true, y_pred)
    classification_report(y_true, y_pred)
    classification_report(y_true, y_pred, target_names=class_names)
    classification_report(y_true, y_pred, output_dict=True)
    confusion_matrix(y_true, y_pred)
    confusion_matrix(y_true, y_pred, normalize="true")   Par ligne
    confusion_matrix(y_true, y_pred, normalize="pred")   Par colonne
    confusion_matrix(y_true, y_pred, normalize="all")
    ConfusionMatrixDisplay.from_predictions(y_true, y_pred)
    ConfusionMatrixDisplay.from_estimator(est, X, y)
    ConfusionMatrixDisplay(cm, display_labels=class_names).plot(cmap="Blues")
    roc_auc_score(y_true, y_score)               Binaire
    roc_auc_score(y_true, y_score, multi_class="ovr")
    roc_auc_score(y_true, y_score, multi_class="ovo")
    roc_curve(y_true, y_score)                   → (fpr, tpr, thresholds)
    fpr, tpr, thresholds = roc_curve(y_true, y_score)
    auc(fpr, tpr)
    precision_recall_curve(y_true, probas)        → (precision, recall, thresholds)
    average_precision_score(y_true, y_score)      AUC-PR
    brier_score_loss(y_true, y_prob)              [0,1] ↓ mieux
    log_loss(y_true, y_pred_proba)
    log_loss(y_true, y_pred_proba, labels=classes)
    cohen_kappa_score(y_true, y_pred)
    matthews_corrcoef(y_true, y_pred)             MCC [-1, 1]
    jaccard_score(y_true, y_pred)
    hamming_loss(y_true, y_pred)
    # Noms de scoring pour cross_val_score / GridSearchCV :
    # Classification : "accuracy", "balanced_accuracy", "top_k_accuracy",
    #   "precision", "precision_macro", "precision_weighted",
    #   "recall", "recall_macro", "recall_weighted",
    #   "f1", "f1_macro", "f1_weighted", "f1_micro",
    #   "roc_auc", "roc_auc_ovr", "roc_auc_ovo",
    #   "average_precision", "neg_brier_score", "neg_log_loss",
    #   "jaccard", "matthews_corrcoef"

  ── RÉGRESSION ────────────────────────────────────────────────────────────────────
    from sklearn.metrics import (mean_squared_error, root_mean_squared_error,
        mean_absolute_error, mean_absolute_percentage_error,
        median_absolute_error, r2_score, explained_variance_score,
        max_error, mean_squared_log_error, root_mean_squared_log_error,
        mean_poisson_deviance, mean_gamma_deviance)
    mean_squared_error(y_true, y_pred)           MSE
    root_mean_squared_error(y_true, y_pred)      RMSE (sklearn ≥ 1.4)
    mean_absolute_error(y_true, y_pred)          MAE
    mean_absolute_percentage_error(y_true, y_pred)  MAPE
    median_absolute_error(y_true, y_pred)        MedAE
    r2_score(y_true, y_pred)                     Coefficient R²
    r2_score(y_true, y_pred, multioutput="uniform_average")
    explained_variance_score(y_true, y_pred)
    max_error(y_true, y_pred)
    mean_squared_log_error(y_true, y_pred)       Valeurs positives
    root_mean_squared_log_error(y_true, y_pred)
    mean_poisson_deviance(y_true, y_pred)
    mean_gamma_deviance(y_true, y_pred)
    # Noms de scoring :
    # "r2", "neg_mean_squared_error", "neg_root_mean_squared_error",
    # "neg_mean_absolute_error", "neg_mean_absolute_percentage_error",
    # "neg_median_absolute_error", "explained_variance",
    # "neg_mean_poisson_deviance", "neg_mean_gamma_deviance"

  ── CLUSTERING ────────────────────────────────────────────────────────────────────
    from sklearn.metrics import (silhouette_score, silhouette_samples,
        davies_bouldin_score, calinski_harabasz_score,
        adjusted_rand_score, normalized_mutual_info_score,
        homogeneity_score, completeness_score, v_measure_score,
        fowlkes_mallows_score)
    silhouette_score(X, labels)                  [-1,1] ↑ mieux
    silhouette_score(X, labels, metric="euclidean")
    silhouette_samples(X, labels)               Par point
    davies_bouldin_score(X, labels)              ↓ mieux
    calinski_harabasz_score(X, labels)           ↑ mieux
    adjusted_rand_score(labels_true, labels_pred)
    normalized_mutual_info_score(labels_true, labels_pred)
    homogeneity_score(labels_true, labels_pred)
    completeness_score(labels_true, labels_pred)
    v_measure_score(labels_true, labels_pred)
    fowlkes_mallows_score(labels_true, labels_pred)

  ── SCOREURS PERSONNALISÉS ────────────────────────────────────────────────────────
    from sklearn.metrics import make_scorer
    make_scorer(f1_score, average="macro")
    make_scorer(mean_squared_error, greater_is_better=False)
    make_scorer(custom_metric, needs_proba=True)
    make_scorer(custom_metric, needs_threshold=True)

  ── COURBES ET VISUALISATIONS ─────────────────────────────────────────────────────
    from sklearn.metrics import (RocCurveDisplay, PrecisionRecallDisplay,
                                  DetCurveDisplay, ConfusionMatrixDisplay)
    RocCurveDisplay.from_predictions(y_true, y_score)
    RocCurveDisplay.from_estimator(clf, X_test, y_test)
    PrecisionRecallDisplay.from_predictions(y_true, y_score)
    PrecisionRecallDisplay.from_estimator(clf, X_test, y_test)
    ConfusionMatrixDisplay.from_predictions(y_true, y_pred)
    ConfusionMatrixDisplay.from_estimator(clf, X_test, y_test)

  EXEMPLES     :
    print(classification_report(y_test, y_pred, target_names=classes))
    cm = confusion_matrix(y_test, y_pred, normalize="true")
    ConfusionMatrixDisplay(cm, display_labels=classes).plot(cmap="Blues")
    fpr, tpr, _ = roc_curve(y_test, clf.predict_proba(X_test)[:,1])
    plt.plot(fpr, tpr, label=f"AUC = {auc(fpr,tpr):.3f}")

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [inspection]  Interprétabilité
└────────────────────────────────────────────────────────────────────────────────────┘
  FONCTIONS PRINCIPALES :
    from sklearn.inspection import (permutation_importance,
        partial_dependence, PartialDependenceDisplay)
    result = permutation_importance(est, X_test, y_test, n_repeats=30,
                                     random_state=42, scoring="accuracy", n_jobs=-1)
    result.importances_mean
    result.importances_std
    result.importances                           (n_features, n_repeats)
    sorted_idx = result.importances_mean.argsort()[::-1]
    partial_dependence(est, X, features=[0, 1])
    partial_dependence(est, X, features=[(0, 1)])  Interaction 2D
    partial_dependence(est, X, features=[0], kind="average")   PDP
    partial_dependence(est, X, features=[0], kind="individual") ICE
    partial_dependence(est, X, features=[0], kind="both")
    PartialDependenceDisplay.from_estimator(est, X, features=[0,1,2])
    PartialDependenceDisplay.from_estimator(est, X,
                                             features=[(0,1)], kind="average")

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [calibration]  Calibration  |  [multiclass/multioutput]  Stratégies multi
└────────────────────────────────────────────────────────────────────────────────────┘
  CALIBRATION :
    from sklearn.calibration import CalibratedClassifierCV, calibration_curve
    CalibratedClassifierCV(base_estimator=SVC(), method="sigmoid")
    CalibratedClassifierCV(base_estimator=SVC(), method="isotonic")
    CalibratedClassifierCV(base_estimator=SVC(), cv=5)
    CalibratedClassifierCV(base_estimator=SVC(), cv="prefit")
    prob_true, prob_pred = calibration_curve(y_true, y_prob, n_bins=10)
    from sklearn.calibration import CalibrationDisplay
    CalibrationDisplay.from_predictions(y_true, y_prob, n_bins=10)
    CalibrationDisplay.from_estimator(clf, X_test, y_test)

  MULTI-CLASSES :
    from sklearn.multiclass import (OneVsRestClassifier, OneVsOneClassifier,
                                     OutputCodeClassifier)
    OneVsRestClassifier(SVC(), n_jobs=-1)
    OneVsOneClassifier(SVC(), n_jobs=-1)
    OutputCodeClassifier(SVC(), code_size=2)

  MULTI-OUTPUT :
    from sklearn.multioutput import (MultiOutputClassifier, MultiOutputRegressor,
                                      ClassifierChain, RegressorChain)
    MultiOutputClassifier(RandomForestClassifier(), n_jobs=-1)
    MultiOutputRegressor(Ridge(), n_jobs=-1)
    ClassifierChain(LogisticRegression(), order="random", random_state=42)
    ClassifierChain(LogisticRegression(), order=[0,2,1])

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [covariance]  Estimation de covariance  |  [semi_supervised]
└────────────────────────────────────────────────────────────────────────────────────┘
  COVARIANCE :
    from sklearn.covariance import (EmpiricalCovariance, LedoitWolf, OAS,
                                     MinCovDet, ShrunkCovariance,
                                     GraphicalLasso, EllipticEnvelope)
    EmpiricalCovariance().fit(X)
    LedoitWolf().fit(X)                          Shrinkage optimal
    OAS().fit(X)                                 Oracle Approximating Shrinkage
    MinCovDet().fit(X)                           Robuste aux outliers
    ShrunkCovariance(shrinkage=0.1).fit(X)
    GraphicalLasso(alpha=0.1).fit(X)             Matrice de précision sparse
    EllipticEnvelope(contamination=0.1).fit(X)   Détection d'anomalies
    cov.covariance_
    cov.precision_
    cov.location_
    cov.predict(X)                               1=inlier, -1=outlier (EllipticEnvelope)

  SEMI-SUPERVISÉ :
    from sklearn.semi_supervised import LabelPropagation, LabelSpreading, SelfTrainingClassifier
    LabelPropagation(kernel="rbf", gamma=20, max_iter=1000)
    LabelPropagation(kernel="knn", n_neighbors=7)
    LabelSpreading(kernel="rbf", alpha=0.2)
    # -1 dans y = non-étiqueté
    SelfTrainingClassifier(base_estimator=SVC(probability=True))
    SelfTrainingClassifier(base_estimator=SVC(probability=True),
                           threshold=0.75, max_iter=10)

========================================================================================
  RÉCAPITULATIF DES ALGORITHMES PAR USAGE
========================================================================================

  PROBLÈME                ALGORITHMES RECOMMANDÉS          MODULE
  ─────────────────────────────────────────────────────────────────────────────────
  Classif. binaire        LogisticRegression, RandomForest  linear_model, ensemble
  (démarrage)             HistGradientBoosting, SVC         ensemble, svm
  Classif. multi-classes  RandomForest, HistGB, LinearSVC   ensemble, svm
  Régression (démarrage)  Ridge, RandomForestReg, HistGB    linear_model, ensemble
  Régression robuste      HuberRegressor, RANSACRegressor   linear_model
  Texte                   LogReg + TF-IDF, LinearSVC        linear_model + text
  Déséquilibre classes    class_weight="balanced" partout   n'importe lequel
  Petites données (<1k)   SVC(kernel="rbf"), KNN, LDA       svm, neighbors, da
  Grandes données (>100k) HistGB, SGD*, LinearSVC, KMeans   ensemble, linear_model
  Features catégorielles  HistGB (natif), + OneHotEncoder   ensemble, preprocessing
  Valeurs manquantes      HistGB (natif), + SimpleImputer   ensemble, impute
  Clustering              KMeans, HDBSCAN, AggloClustering  cluster
  Réduction de dimension  PCA, TruncatedSVD                 decomposition
  Visualisation 2D/3D     TSNE, UMAP, PCA                   manifold, decomposition
  Sélection de features   RFE, SelectFromModel, LassoCV     feature_selection
  Détection d'anomalies   IsolationForest, LOF, OneClassSVM ensemble, neighbors, svm
  Probas calibrées        CalibratedClassifierCV            calibration
  Probabilités par région GaussianProcess, GaussianMixture  gaussian_process, mixture

  ── CHECKLIST PIPELINE SKLEARN ───────────────────────────────────────────────────
  1. Exploration     pd.DataFrame.describe(), .value_counts(), corrélations
  2. Division        train_test_split(X, y, test_size=0.2, stratify=y)
  3. Pipeline        Pipeline([imputer, scaler, encoder, model])
  4. Baseline        DummyClassifier(strategy="most_frequent") ou DummyRegressor
  5. Premier modèle  LogisticRegression() ou RandomForestClassifier()
  6. Évaluation      cross_val_score(pipe, X_train, y_train, cv=5)
  7. Métriques       classification_report() / confusion_matrix()
  8. Tuning          GridSearchCV ou RandomizedSearchCV sur pipe
  9. Interprétation  permutation_importance() ou feature_importances_
  10. Test final     pipe.score(X_test, y_test) — UNE SEULE FOIS !

  ── SCORING RAPIDE ────────────────────────────────────────────────────────────────
  Problème                 Métrique principale             Métriques secondaires
  Classif. équilibrée      accuracy                        f1_macro, roc_auc
  Classif. déséquilibrée   balanced_accuracy               f1_weighted, roc_auc
  Détection (recall++)     recall                          f1, average_precision
  Précision++              precision                        f1, roc_auc
  Régression               neg_root_mean_squared_error     r2, neg_mae
  Régression robuste       neg_mean_absolute_error         r2, neg_rmse
  Régression comptages     neg_mean_poisson_deviance       neg_rmse

========================================================================================
```
