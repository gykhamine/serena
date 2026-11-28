```text
================================================================================
     GCI — GYKHAMINE CONCEPT INVESTIGATION
     COURS EXHAUSTIF : MACHINE LEARNING & DEEP LEARNING EN PYTHON
     De Junior à Architecte IA
================================================================================
     Auteur  : GCI — Département Formation & Intelligence Artificielle
     Version : 1.0 — Édition Complète (NumPy Edition)
     Format  : Bible Professionnelle
     Langue  : Français
================================================================================

                              TABLE DES MATIÈRES

  PARTIE I    — FONDEMENTS : ML VS DL, PHILOSOPHIE ET OUTILLAGE
  PARTIE II   — SCIKIT-LEARN : MACHINE LEARNING CLASSIQUE
  PARTIE III  — NUMPY : FONDEMENTS DU DEEP LEARNING
  PARTIE IV   — ALGORITHMES NATIFS DEEP LEARNING
  PARTIE V    — RÉSEAUX DE NEURONES CONVOLUTIFS (CNN)
  PARTIE VI   — RÉSEAUX RÉCURRENTS (RNN, LSTM, GRU)
  PARTIE VII  — GENERATIVE ADVERSARIAL NETWORKS (GAN)
  PARTIE VIII — LATENT DIFFUSION MODELS (LDM)
  PARTIE IX   — TRANSFORMERS ET LARGE LANGUAGE MODELS (LLM)
  PARTIE X    — PIPELINES, DÉPLOIEMENT ET BONNES PRATIQUES
  PARTIE XI   — PROJETS COMPLETS COMMENTÉS

================================================================================
PARTIE I — FONDEMENTS : ML VS DL, PHILOSOPHIE ET OUTILLAGE
================================================================================

────────────────────────────────────────────────────────────────────────────────
1.1  MACHINE LEARNING VS DEEP LEARNING : QUELLE DIFFÉRENCE ?
────────────────────────────────────────────────────────────────────────────────

Le Machine Learning (ML) et le Deep Learning (DL) sont deux branches de
l'Intelligence Artificielle. Comprendre leur différence fondamentale est
indispensable pour choisir le bon outil face à un problème.

  MACHINE LEARNING
    — L'algorithme apprend à partir de features (caractéristiques) choisies
      manuellement par l'expert.
    — Le feature engineering est central : c'est l'humain qui décide quelles
      variables donner au modèle.
    — Fonctionne très bien sur des données tabulaires structurées.
    — Interprétable, rapide à entraîner, nécessite moins de données.
    — Outils : scikit-learn, XGBoost, LightGBM, CatBoost.

  DEEP LEARNING
    — L'algorithme apprend lui-même les features à partir des données brutes
      via des couches de neurones empilées.
    — Pas (ou peu) de feature engineering : on donne l'image, le texte,
      le son brut.
    — Excelle sur données non structurées : images, texte, audio, vidéo.
    — Nécessite de grandes quantités de données et de puissance de calcul (GPU).
    — Outils : NumPy (fondamentaux), PyTorch, scikit-learn.

RÈGLE D'OR :
  → Données tabulaires, peu de données, besoin d'interprétabilité → ML classique
  → Images, texte, séquences, gros volumes → Deep Learning

────────────────────────────────────────────────────────────────────────────────
1.2  LES TROIS TYPES D'APPRENTISSAGE
────────────────────────────────────────────────────────────────────────────────

  [A] APPRENTISSAGE SUPERVISÉ
      — On fournit des données étiquetées (X → y connue).
      — Le modèle apprend à prédire y à partir de X.
      — Exemples : classification, régression, détection d'objets.

  [B] APPRENTISSAGE NON SUPERVISÉ
      — Pas d'étiquettes. Le modèle découvre des structures cachées.
      — Exemples : clustering, réduction de dimension, génération.

  [C] APPRENTISSAGE PAR RENFORCEMENT
      — Un agent interagit avec un environnement et apprend par
        récompenses et pénalités.
      — Exemples : jeux vidéo, robotique, trading algorithmique.

────────────────────────────────────────────────────────────────────────────────
1.3  ENVIRONNEMENT ET OUTILLAGE PYTHON
────────────────────────────────────────────────────────────────────────────────

INSTALLATION RECOMMANDÉE :

  # Créer un environnement virtuel dédié
  python -m venv env_ml
  source env_ml/bin/activate  # Linux/Mac
  env_ml\Scripts\activate     # Windows

  # Installer les bibliothèques essentielles
  pip install numpy pandas matplotlib seaborn
  pip install scikit-learn
  pip install torch torchvision  # optionnel si PyTorch préféré

IMPORTS DE BASE :

  import numpy as np
  import pandas as pd
  import matplotlib.pyplot as plt
  import seaborn as sns

  from sklearn.model_selection import train_test_split
  from sklearn.preprocessing import StandardScaler
  from sklearn.metrics import accuracy_score, classification_report

VÉRIFICATION GPU (sans TensorFlow) :

  import torch
  print(torch.cuda.is_available())
  print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU only")

────────────────────────────────────────────────────────────────────────────────
1.4  LE PIPELINE UNIVERSEL D'UN PROJET ML/DL
────────────────────────────────────────────────────────────────────────────────

  ÉTAPE 1 — Définir le problème (classification ? régression ? génération ?)
  ÉTAPE 2 — Collecter et explorer les données (EDA)
  ÉTAPE 3 — Préparer les données (nettoyage, normalisation, split)
  ÉTAPE 4 — Choisir et construire le modèle
  ÉTAPE 5 — Entraîner le modèle
  ÉTAPE 6 — Évaluer et valider (métriques, courbes)
  ÉTAPE 7 — Optimiser (hyperparamètres, architecture)
  ÉTAPE 8 — Déployer et monitorer

Ce pipeline s'applique aussi bien à un Random Forest qu'à un Transformer.
La rigueur de chaque étape détermine la qualité du résultat final.


================================================================================
PARTIE II — SCIKIT-LEARN : MACHINE LEARNING CLASSIQUE
================================================================================

────────────────────────────────────────────────────────────────────────────────
2.1  PHILOSOPHIE DE SCIKIT-LEARN
────────────────────────────────────────────────────────────────────────────────

Scikit-learn (sklearn) est la bibliothèque de référence pour le Machine
Learning en Python. Sa philosophie repose sur trois principes :

  — COHÉRENCE : tous les modèles partagent la même API (fit / predict / score)
  — MODULARITÉ : chaque composant est interchangeable dans un pipeline
  — DOCUMENTATION : l'une des meilleures de l'écosystème Python

L'API universelle sklearn :

  from sklearn.xxx import MonModele

  modele = MonModele(hyperparametre=valeur)
  modele.fit(X_train, y_train)          # Entraînement
  predictions = modele.predict(X_test)  # Prédiction
  score = modele.score(X_test, y_test)  # Évaluation

────────────────────────────────────────────────────────────────────────────────
2.2  PRÉPARATION DES DONNÉES AVEC SKLEARN
────────────────────────────────────────────────────────────────────────────────

SPLIT TRAIN/TEST :

  from sklearn.model_selection import train_test_split

  X_train, X_test, y_train, y_test = train_test_split(
      X, y,
      test_size=0.2,      # 20% pour le test
      random_state=42,    # reproductibilité
      stratify=y          # maintenir les proportions de classes
  )

NORMALISATION :

  from sklearn.preprocessing import StandardScaler, MinMaxScaler

  scaler = StandardScaler()
  X_train_scaled = scaler.fit_transform(X_train)  # fit ET transform
  X_test_scaled  = scaler.transform(X_test)       # transform SEULEMENT

  # PIÈGE CLASSIQUE : ne jamais faire fit sur X_test → fuite de données

ENCODAGE DES VARIABLES CATÉGORIELLES :

  from sklearn.preprocessing import LabelEncoder, OneHotEncoder

  # LabelEncoder : pour les labels (y)
  le = LabelEncoder()
  y_encoded = le.fit_transform(y)

  # OneHotEncoder : pour les features (X)
  from sklearn.preprocessing import OneHotEncoder
  ohe = OneHotEncoder(sparse_output=False)
  X_cat_encoded = ohe.fit_transform(X_cat)

GESTION DES VALEURS MANQUANTES :

  from sklearn.impute import SimpleImputer

  imputer = SimpleImputer(strategy='mean')   # ou 'median', 'most_frequent'
  X_imputed = imputer.fit_transform(X)

────────────────────────────────────────────────────────────────────────────────
2.3  ALGORITHMES DE CLASSIFICATION
────────────────────────────────────────────────────────────────────────────────

RÉGRESSION LOGISTIQUE (baseline incontournable) :

  from sklearn.linear_model import LogisticRegression

  modele = LogisticRegression(max_iter=1000, C=1.0)
  modele.fit(X_train, y_train)
  y_pred = modele.predict(X_test)

  # Interprétation des coefficients
  print(modele.coef_)       # poids de chaque feature
  print(modele.intercept_)  # biais

  QUAND UTILISER : baseline rapide, données linéairement séparables,
                   interprétabilité requise.

────────────────────────────

SUPPORT VECTOR MACHINE (SVM) :

  from sklearn.svm import SVC

  modele = SVC(kernel='rbf', C=1.0, gamma='scale', probability=True)
  modele.fit(X_train, y_train)
  y_pred = modele.predict(X_test)
  y_proba = modele.predict_proba(X_test)  # probabilités

  KERNELS DISPONIBLES :
    — 'linear'  : séparation linéaire, rapide
    — 'rbf'     : (Radial Basis Function) non-linéaire, polyvalent
    — 'poly'    : polynômial, utile pour relations complexes
    — 'sigmoid' : similaire à un réseau de neurones simple

  QUAND UTILISER : datasets petits à moyens, haute dimension, marges claires.

────────────────────────────

K-NEAREST NEIGHBORS (KNN) :

  from sklearn.neighbors import KNeighborsClassifier

  modele = KNeighborsClassifier(n_neighbors=5, metric='euclidean')
  modele.fit(X_train, y_train)
  y_pred = modele.predict(X_test)

  CONSEIL : tester plusieurs valeurs de k (3, 5, 7, 11) et valider.
  ATTENTION : pas de phase d'entraînement réelle (lazy learner) →
              lent à la prédiction sur gros datasets.

────────────────────────────

ARBRES DE DÉCISION :

  from sklearn.tree import DecisionTreeClassifier
  from sklearn import tree
  import matplotlib.pyplot as plt

  modele = DecisionTreeClassifier(
      max_depth=5,
      min_samples_split=10,
      criterion='gini'  # ou 'entropy'
  )
  modele.fit(X_train, y_train)

  # Visualisation de l'arbre
  plt.figure(figsize=(20, 10))
  tree.plot_tree(modele, feature_names=features, class_names=classes,
                 filled=True)
  plt.show()

  QUAND UTILISER : interprétabilité maximale, règles métier nécessaires.
  ATTENTION : sur-apprentissage facile → limiter max_depth.

────────────────────────────

RANDOM FOREST (ensemble d'arbres) :

  from sklearn.ensemble import RandomForestClassifier

  modele = RandomForestClassifier(
      n_estimators=200,      # nombre d'arbres
      max_depth=10,
      max_features='sqrt',   # features par arbre
      min_samples_leaf=5,
      n_jobs=-1,             # utiliser tous les coeurs CPU
      random_state=42
  )
  modele.fit(X_train, y_train)

  # Importance des features
  importances = modele.feature_importances_
  indices = np.argsort(importances)[::-1]
  plt.bar(range(X.shape[1]), importances[indices])
  plt.xticks(range(X.shape[1]), [features[i] for i in indices], rotation=45)
  plt.title("Importance des features — Random Forest")
  plt.show()

  QUAND UTILISER : données tabulaires, robustesse, feature importance.

────────────────────────────

GRADIENT BOOSTING (XGBoost / sklearn) :

  from sklearn.ensemble import GradientBoostingClassifier

  modele = GradientBoostingClassifier(
      n_estimators=300,
      learning_rate=0.05,
      max_depth=4,
      subsample=0.8
  )
  modele.fit(X_train, y_train)

  # Version XGBoost (plus rapide, plus puissante)
  # pip install xgboost
  from xgboost import XGBClassifier

  modele_xgb = XGBClassifier(
      n_estimators=300,
      learning_rate=0.05,
      max_depth=4,
      subsample=0.8,
      use_label_encoder=False,
      eval_metric='logloss'
  )
  modele_xgb.fit(X_train, y_train,
                 eval_set=[(X_test, y_test)],
                 early_stopping_rounds=20,
                 verbose=50)

  QUAND UTILISER : compétitions ML, performances maximales sur tabulaire.

────────────────────────────────────────────────────────────────────────────────
2.4  ALGORITHMES DE RÉGRESSION
────────────────────────────────────────────────────────────────────────────────

RÉGRESSION LINÉAIRE :

  from sklearn.linear_model import LinearRegression, Ridge, Lasso, ElasticNet

  # Régression linéaire simple
  modele = LinearRegression()
  modele.fit(X_train, y_train)
  y_pred = modele.predict(X_test)

  # Ridge (régularisation L2) — pour multicolinéarité
  ridge = Ridge(alpha=1.0)

  # Lasso (régularisation L1) — pour sélection de features
  lasso = Lasso(alpha=0.1)

  # ElasticNet (L1 + L2)
  elastic = ElasticNet(alpha=0.1, l1_ratio=0.5)

MÉTRIQUES DE RÉGRESSION :

  from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

  mse  = mean_squared_error(y_test, y_pred)
  rmse = np.sqrt(mse)
  mae  = mean_absolute_error(y_test, y_pred)
  r2   = r2_score(y_test, y_pred)

  print(f"RMSE : {rmse:.4f}")
  print(f"MAE  : {mae:.4f}")
  print(f"R²   : {r2:.4f}")  # 1.0 = parfait, 0 = nul, <0 = pire que moyenne

────────────────────────────────────────────────────────────────────────────────
2.5  ALGORITHMES DE CLUSTERING (NON SUPERVISÉ)
────────────────────────────────────────────────────────────────────────────────

K-MEANS :

  from sklearn.cluster import KMeans

  # Méthode du coude pour choisir k
  inerties = []
  for k in range(1, 11):
      km = KMeans(n_clusters=k, random_state=42, n_init=10)
      km.fit(X)
      inerties.append(km.inertia_)

  plt.plot(range(1, 11), inerties, 'bo-')
  plt.xlabel('Nombre de clusters k')
  plt.ylabel('Inertie')
  plt.title('Méthode du coude')
  plt.show()

  # Entraînement final
  km = KMeans(n_clusters=3, random_state=42, n_init=10)
  labels = km.fit_predict(X)

────────────────────────────

DBSCAN (clusters de formes arbitraires) :

  from sklearn.cluster import DBSCAN

  dbscan = DBSCAN(eps=0.5, min_samples=5)
  labels = dbscan.fit_predict(X)
  # labels == -1 → points aberrants (noise)

────────────────────────────

RÉDUCTION DE DIMENSION :

  from sklearn.decomposition import PCA
  from sklearn.manifold import TSNE

  # PCA : linéaire, rapide
  pca = PCA(n_components=2)
  X_2d = pca.fit_transform(X)
  print(f"Variance expliquée : {pca.explained_variance_ratio_.sum():.2%}")

  # t-SNE : non-linéaire, pour visualisation uniquement
  tsne = TSNE(n_components=2, random_state=42, perplexity=30)
  X_tsne = tsne.fit_transform(X)

────────────────────────────────────────────────────────────────────────────────
2.6  ÉVALUATION ET VALIDATION DES MODÈLES
────────────────────────────────────────────────────────────────────────────────

MÉTRIQUES DE CLASSIFICATION :

  from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                                f1_score, roc_auc_score, confusion_matrix,
                                classification_report)

  print(classification_report(y_test, y_pred))

  # Matrice de confusion
  cm = confusion_matrix(y_test, y_pred)
  sns.heatmap(cm, annot=True, fmt='d', cmap='Blues')
  plt.xlabel('Prédit')
  plt.ylabel('Réel')
  plt.title('Matrice de confusion')
  plt.show()

  # Courbe ROC
  from sklearn.metrics import roc_curve
  fpr, tpr, thresholds = roc_curve(y_test, y_proba[:, 1])
  plt.plot(fpr, tpr, label=f'AUC = {roc_auc_score(y_test, y_proba[:,1]):.3f}')
  plt.plot([0, 1], [0, 1], 'k--')
  plt.xlabel('Taux faux positifs')
  plt.ylabel('Taux vrais positifs')
  plt.title('Courbe ROC')
  plt.legend()
  plt.show()

VALIDATION CROISÉE :

  from sklearn.model_selection import cross_val_score, StratifiedKFold

  cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
  scores = cross_val_score(modele, X, y, cv=cv, scoring='f1_macro')

  print(f"F1 moyen  : {scores.mean():.4f}")
  print(f"Écart-type : {scores.std():.4f}")

OPTIMISATION DES HYPERPARAMÈTRES :

  from sklearn.model_selection import GridSearchCV, RandomizedSearchCV

  # GridSearchCV : exhaustif
  param_grid = {
      'n_estimators': [100, 200, 300],
      'max_depth':    [5, 10, None],
      'max_features': ['sqrt', 'log2']
  }
  grid = GridSearchCV(RandomForestClassifier(), param_grid, cv=5,
                      scoring='f1_macro', n_jobs=-1)
  grid.fit(X_train, y_train)
  print(f"Meilleurs params : {grid.best_params_}")
  print(f"Meilleur score   : {grid.best_score_:.4f}")

  # RandomizedSearchCV : plus rapide sur grand espace
  from scipy.stats import randint
  param_dist = {
      'n_estimators': randint(50, 500),
      'max_depth':    randint(3, 20)
  }
  rand = RandomizedSearchCV(RandomForestClassifier(), param_dist, n_iter=50,
                            cv=5, random_state=42, n_jobs=-1)
  rand.fit(X_train, y_train)

────────────────────────────────────────────────────────────────────────────────
2.7  PIPELINES SKLEARN
────────────────────────────────────────────────────────────────────────────────

Un Pipeline enchaîne les étapes de transformation et de modélisation de
manière propre, évitant les fuites de données (data leakage).

  from sklearn.pipeline import Pipeline
  from sklearn.preprocessing import StandardScaler
  from sklearn.ensemble import RandomForestClassifier

  pipe = Pipeline([
      ('scaler',    StandardScaler()),
      ('classifier', RandomForestClassifier(n_estimators=200))
  ])

  pipe.fit(X_train, y_train)
  y_pred = pipe.predict(X_test)

  # Pipeline avec ColumnTransformer (features mixtes)
  from sklearn.compose import ColumnTransformer
  from sklearn.preprocessing import OneHotEncoder

  preprocesseur = ColumnTransformer([
      ('num', StandardScaler(),  cols_numeriques),
      ('cat', OneHotEncoder(),   cols_categorielles)
  ])

  pipe_complet = Pipeline([
      ('prep',   preprocesseur),
      ('modele', RandomForestClassifier())
  ])

  pipe_complet.fit(X_train, y_train)

RÈGLE D'OR : En production, toujours utiliser un Pipeline pour garantir
             la cohérence entre entraînement et inférence.


================================================================================
PARTIE III — NUMPY : FONDEMENTS DU DEEP LEARNING
================================================================================

────────────────────────────────────────────────────────────────────────────────
3.1  POURQUOI NUMPY POUR LE DEEP LEARNING ?
────────────────────────────────────────────────────────────────────────────────

Implémenter les algorithmes de Deep Learning avec NumPy seul est la meilleure
façon de comprendre les mécanismes fondamentaux. Chaque opération est explicite,
aucun moteur ne masque la mécanique interne.

  import numpy as np

DEUX APPROCHES PRINCIPALES POUR CONSTRUIRE UN RÉSEAU :

  [A] IMPLÉMENTATION SCRATCH — classes Python + NumPy, tout contrôlé
  [B] MODULES RÉUTILISABLES  — classes Layer / Network pour architectures
                               complexes (multi-couches, CNN, RNN)

────────────────────────────────────────────────────────────────────────────────
3.2  CONSTRUIRE UN RÉSEAU DENSE (FULLY-CONNECTED) EN NUMPY
────────────────────────────────────────────────────────────────────────────────

  import numpy as np

  # ── Fonctions d'activation ──────────────────────────────────────────────────

  def relu(z):
      return np.maximum(0, z)

  def relu_deriv(z):
      return (z > 0).astype(float)

  def sigmoid(z):
      return 1.0 / (1.0 + np.exp(-np.clip(z, -500, 500)))

  def sigmoid_deriv(z):
      s = sigmoid(z)
      return s * (1 - s)

  def softmax(z):
      e = np.exp(z - z.max(axis=1, keepdims=True))
      return e / e.sum(axis=1, keepdims=True)

  # ── Initialisation des paramètres (He / Xavier) ──────────────────────────────

  def init_params(layer_dims):
      """layer_dims = [n_entrées, n_h1, n_h2, ..., n_sorties]"""
      params = {}
      for l in range(1, len(layer_dims)):
          fan_in  = layer_dims[l - 1]
          fan_out = layer_dims[l]
          # Initialisation He (pour ReLU)
          params[f'W{l}'] = np.random.randn(fan_in, fan_out) * np.sqrt(2.0 / fan_in)
          params[f'b{l}'] = np.zeros((1, fan_out))
      return params

  # ── Propagation avant ────────────────────────────────────────────────────────

  def forward(X, params, activations):
      """
      activations : liste de fonctions, ex. [relu, relu, sigmoid]
      Retourne la sortie finale et le cache (Z, A) pour la rétropropagation.
      """
      cache = {'A0': X}
      A = X
      nb_layers = len(activations)
      for l, act in enumerate(activations, start=1):
          Z = A @ params[f'W{l}'] + params[f'b{l}']
          A = act(Z)
          cache[f'Z{l}'] = Z
          cache[f'A{l}'] = A
      return A, cache

  # ── Fonctions de coût ────────────────────────────────────────────────────────

  def binary_crossentropy(y_pred, y_true, eps=1e-12):
      y_pred = np.clip(y_pred, eps, 1 - eps)
      return -np.mean(y_true * np.log(y_pred) + (1 - y_true) * np.log(1 - y_pred))

  def categorical_crossentropy(y_pred, y_true, eps=1e-12):
      """y_true : one-hot ou entiers (sera converti)"""
      if y_true.ndim == 1:
          n_classes = y_pred.shape[1]
          y_ohe = np.eye(n_classes)[y_true.astype(int)]
      else:
          y_ohe = y_true
      return -np.mean(np.sum(y_ohe * np.log(np.clip(y_pred, eps, 1)), axis=1))

  def mse_loss(y_pred, y_true):
      return np.mean((y_pred - y_true) ** 2)

  # ── Rétropropagation ─────────────────────────────────────────────────────────

  def backward(y_pred, y_true, params, cache, activations, deriv_fns):
      """
      deriv_fns : dérivées des activations, ex. [relu_deriv, relu_deriv, sigmoid_deriv]
      Retourne les gradients dW et db pour chaque couche.
      """
      grads = {}
      m     = y_true.shape[0]
      nb_layers = len(activations)

      # Gradient de la sortie (cross-entropy + sigmoid/softmax)
      dA = (y_pred - y_true) / m

      for l in range(nb_layers, 0, -1):
          Z   = cache[f'Z{l}']
          A_prev = cache[f'A{l-1}']
          dZ  = dA * deriv_fns[l - 1](Z)
          grads[f'dW{l}'] = A_prev.T @ dZ
          grads[f'db{l}'] = dZ.sum(axis=0, keepdims=True)
          dA = dZ @ params[f'W{l}'].T

      return grads

  # ── Mise à jour SGD ───────────────────────────────────────────────────────────

  def sgd_update(params, grads, lr, nb_layers):
      for l in range(1, nb_layers + 1):
          params[f'W{l}'] -= lr * grads[f'dW{l}']
          params[f'b{l}'] -= lr * grads[f'db{l}']
      return params

────────────────────────────────────────────────────────────────────────────────
3.3  COMPILATION : OPTIMISEUR, LOSS, MÉTRIQUES (NUMPY)
────────────────────────────────────────────────────────────────────────────────

CHOIX DE LA LOSS SELON LE PROBLÈME :

  CLASSIFICATION BINAIRE     → binary_crossentropy
  CLASSIFICATION MULTI-CLASS → categorical_crossentropy
  RÉGRESSION                 → mse_loss (Mean Squared Error)
                              ou MAE : np.mean(np.abs(y_pred - y_true))

OPTIMISEURS EN NUMPY :

  # SGD avec momentum
  def sgd_momentum_update(params, grads, velocity, lr, momentum, nb_layers):
      for l in range(1, nb_layers + 1):
          velocity[f'vW{l}'] = momentum * velocity.get(f'vW{l}', 0) - lr * grads[f'dW{l}']
          velocity[f'vb{l}'] = momentum * velocity.get(f'vb{l}', 0) - lr * grads[f'db{l}']
          params[f'W{l}'] += velocity[f'vW{l}']
          params[f'b{l}'] += velocity[f'vb{l}']
      return params, velocity

  # Adam (Adaptive Moment Estimation)
  class AdamOptimizer:
      def __init__(self, lr=1e-3, beta1=0.9, beta2=0.999, eps=1e-8):
          self.lr    = lr
          self.beta1 = beta1
          self.beta2 = beta2
          self.eps   = eps
          self.m     = {}   # premier moment
          self.v     = {}   # second moment
          self.t     = 0    # pas de temps

      def update(self, params, grads, nb_layers):
          self.t += 1
          for l in range(1, nb_layers + 1):
              for p in ('W', 'b'):
                  key  = f'{p}{l}'
                  gkey = f'd{p}{l}'
                  g = grads[gkey]

                  self.m[key] = self.beta1 * self.m.get(key, 0) + (1 - self.beta1) * g
                  self.v[key] = self.beta2 * self.v.get(key, 0) + (1 - self.beta2) * g**2

                  m_hat = self.m[key] / (1 - self.beta1 ** self.t)
                  v_hat = self.v[key] / (1 - self.beta2 ** self.t)

                  params[key] -= self.lr * m_hat / (np.sqrt(v_hat) + self.eps)
          return params

────────────────────────────────────────────────────────────────────────────────
3.4  ENTRAÎNEMENT ET CALLBACKS (NUMPY)
────────────────────────────────────────────────────────────────────────────────

  import numpy as np
  import matplotlib.pyplot as plt

  def train(X_train, y_train, X_val, y_val,
            layer_dims, activations, deriv_fns,
            loss_fn, epochs=100, batch_size=32,
            lr=1e-3, patience=10):
      """
      Boucle d'entraînement complète avec mini-batches,
      Adam, et early stopping.
      """
      params    = init_params(layer_dims)
      optimizer = AdamOptimizer(lr=lr)
      nb_layers = len(activations)

      history = {'train_loss': [], 'val_loss': []}
      best_val_loss = np.inf
      best_params   = None
      wait          = 0

      m = X_train.shape[0]

      for epoch in range(1, epochs + 1):
          # Mélange aléatoire
          idx = np.random.permutation(m)
          X_shuf, y_shuf = X_train[idx], y_train[idx]

          # Mini-batches
          for start in range(0, m, batch_size):
              Xb = X_shuf[start:start + batch_size]
              yb = y_shuf[start:start + batch_size]

              y_pred, cache = forward(Xb, params, activations)
              grads = backward(y_pred, yb, params, cache, activations, deriv_fns)
              params = optimizer.update(params, grads, nb_layers)

          # Métriques d'epoch
          y_train_pred, _ = forward(X_train, params, activations)
          y_val_pred,   _ = forward(X_val,   params, activations)
          tl = loss_fn(y_train_pred, y_train)
          vl = loss_fn(y_val_pred,   y_val)
          history['train_loss'].append(tl)
          history['val_loss'].append(vl)

          if epoch % 10 == 0:
              print(f"Epoch {epoch:4d} | Train Loss: {tl:.4f} | Val Loss: {vl:.4f}")

          # Early stopping
          if vl < best_val_loss:
              best_val_loss = vl
              best_params   = {k: v.copy() for k, v in params.items()}
              wait = 0
          else:
              wait += 1
              if wait >= patience:
                  print(f"  → Early stopping à l'epoch {epoch}")
                  break

      return best_params, history

  # Visualisation de l'entraînement
  def plot_history(history):
      plt.figure(figsize=(8, 4))
      plt.plot(history['train_loss'], label='Train Loss')
      plt.plot(history['val_loss'],   label='Val Loss')
      plt.xlabel('Epoch')
      plt.ylabel('Loss')
      plt.title('Courbe de Loss')
      plt.legend()
      plt.tight_layout()
      plt.show()

────────────────────────────────────────────────────────────────────────────────
3.5  RÉSEAU RÉSIDUEL SIMPLIFIÉ EN NUMPY
────────────────────────────────────────────────────────────────────────────────

Pour les architectures non-linéaires (connexions résiduelles) :

  class DenseLayer:
      def __init__(self, n_in, n_out, activation, activation_deriv):
          self.W    = np.random.randn(n_in, n_out) * np.sqrt(2.0 / n_in)
          self.b    = np.zeros((1, n_out))
          self.act  = activation
          self.dact = activation_deriv
          self.cache = {}

      def forward(self, A_prev):
          Z = A_prev @ self.W + self.b
          A = self.act(Z)
          self.cache = {'Z': Z, 'A_prev': A_prev}
          return A

      def backward(self, dA):
          Z      = self.cache['Z']
          A_prev = self.cache['A_prev']
          m      = A_prev.shape[0]
          dZ     = dA * self.dact(Z)
          self.dW = A_prev.T @ dZ / m
          self.db = dZ.sum(axis=0, keepdims=True) / m
          return dZ @ self.W.T

  class ResidualBlock:
      """Bloc résiduel : sortie = relu(x + F(x)) avec projection si nécessaire."""
      def __init__(self, n_dim):
          self.layer1 = DenseLayer(n_dim, n_dim, relu, relu_deriv)
          self.layer2 = DenseLayer(n_dim, n_dim, lambda z: z, lambda z: np.ones_like(z))

      def forward(self, x):
          h = self.layer1.forward(x)
          h = self.layer2.forward(h)
          return relu(x + h)   # skip connection

────────────────────────────────────────────────────────────────────────────────
3.6  COUCHES ESSENTIELLES EN NUMPY
────────────────────────────────────────────────────────────────────────────────

  DENSE (fully-connected)  → matrice W + biais b + activation
  DROPOUT                  → masque binaire aléatoire / (1-rate) à l'entraînement
  BATCH NORMALIZATION      → normaliser µ=0, σ=1 + paramètres γ, β apprenables
  EMBEDDING                → tableau de lookup : W[token_ids]
  SOFTMAX                  → normalisation probabiliste en sortie multi-classe

  # Dropout NumPy
  class DropoutLayer:
      def __init__(self, rate=0.5):
          self.rate  = rate
          self.mask  = None

      def forward(self, A, training=True):
          if training:
              self.mask = (np.random.rand(*A.shape) > self.rate) / (1 - self.rate)
              return A * self.mask
          return A

      def backward(self, dA):
          return dA * self.mask

  # Batch Normalization NumPy
  class BatchNorm:
      def __init__(self, n_features, eps=1e-8, momentum=0.9):
          self.gamma   = np.ones((1, n_features))
          self.beta    = np.zeros((1, n_features))
          self.eps     = eps
          self.momentum = momentum
          self.running_mean = np.zeros((1, n_features))
          self.running_var  = np.ones((1,  n_features))
          self.cache   = {}

      def forward(self, X, training=True):
          if training:
              mu    = X.mean(axis=0, keepdims=True)
              var   = X.var(axis=0,  keepdims=True)
              X_hat = (X - mu) / np.sqrt(var + self.eps)
              self.cache = {'X_hat': X_hat, 'mu': mu, 'var': var, 'X': X}
              self.running_mean = self.momentum * self.running_mean + (1 - self.momentum) * mu
              self.running_var  = self.momentum * self.running_var  + (1 - self.momentum) * var
          else:
              X_hat = (X - self.running_mean) / np.sqrt(self.running_var + self.eps)
          return self.gamma * X_hat + self.beta


================================================================================
PARTIE IV — ALGORITHMES NATIFS DU DEEP LEARNING
================================================================================

────────────────────────────────────────────────────────────────────────────────
4.1  LE NEURONE ARTIFICIEL : FONDEMENT DE TOUT
────────────────────────────────────────────────────────────────────────────────

Un neurone artificiel calcule :

  sortie = activation( Σ(poids_i × entrée_i) + biais )

Le réseau apprend en ajustant les poids par rétropropagation du gradient
(backpropagation).

────────────────────────────────────────────────────────────────────────────────
4.2  LA DESCENTE DE GRADIENT STOCHASTIQUE (SGD)
────────────────────────────────────────────────────────────────────────────────

Algorithme fondateur de l'apprentissage profond.

PRINCIPE :
  1. Calculer la loss sur un mini-batch de données
  2. Calculer le gradient de la loss par rapport aux poids
  3. Mettre à jour les poids : w = w - lr × ∇L(w)
  4. Répéter jusqu'à convergence

SGD EN NUMPY :

  import numpy as np

  def sgd(params, grads, lr, nb_layers):
      """Mise à jour SGD simple."""
      for l in range(1, nb_layers + 1):
          params[f'W{l}'] -= lr * grads[f'dW{l}']
          params[f'b{l}'] -= lr * grads[f'db{l}']
      return params

ADAM (Adaptive Moment Estimation) — version avancée du SGD :
  — Maintient des moyennes mobiles du gradient (momentum)
  — Maintient des moyennes mobiles du gradient au carré (variance)
  — Taux d'apprentissage adaptatif par paramètre
  — Default : lr=0.001, beta1=0.9, beta2=0.999, epsilon=1e-8

  # (voir classe AdamOptimizer en Partie III.3)
  optimizer = AdamOptimizer(lr=1e-3, beta1=0.9, beta2=0.999)

────────────────────────────────────────────────────────────────────────────────
4.3  FONCTIONS D'ACTIVATION
────────────────────────────────────────────────────────────────────────────────

  import numpy as np

  # ReLU (Rectified Linear Unit) → max(0, x)
  # Standard pour couches cachées, rapide, évite vanishing gradient
  # Problème : "dying ReLU" (neurones toujours à 0)
  def relu(z):          return np.maximum(0, z)
  def relu_deriv(z):    return (z > 0).astype(float)

  # Leaky ReLU → max(alpha*x, x) — résout le dying ReLU
  def leaky_relu(z, alpha=0.01):
      return np.where(z >= 0, z, alpha * z)
  def leaky_relu_deriv(z, alpha=0.01):
      return np.where(z >= 0, 1.0, alpha)

  # ELU (Exponential Linear Unit) → x si x>0 sinon α(eˣ-1)
  def elu(z, alpha=1.0):
      return np.where(z >= 0, z, alpha * (np.exp(z) - 1))
  def elu_deriv(z, alpha=1.0):
      return np.where(z >= 0, 1.0, alpha * np.exp(z))

  # GELU (Gaussian Error Linear Unit)
  # Utilisé dans BERT, GPT, Transformers
  # Approximation : 0.5x(1 + tanh(√(2/π)(x + 0.044715x³)))
  def gelu(z):
      return 0.5 * z * (1 + np.tanh(np.sqrt(2/np.pi) * (z + 0.044715 * z**3)))
  def gelu_deriv(z):
      tanh_val = np.tanh(np.sqrt(2/np.pi) * (z + 0.044715 * z**3))
      sech2    = 1 - tanh_val**2
      inner    = np.sqrt(2/np.pi) * (1 + 3 * 0.044715 * z**2)
      return 0.5 * (1 + tanh_val) + 0.5 * z * sech2 * inner

  # Sigmoid → 1/(1+e⁻ˣ) → sortie binaire (entre 0 et 1)
  def sigmoid(z):       return 1.0 / (1.0 + np.exp(-np.clip(z, -500, 500)))
  def sigmoid_deriv(z): s = sigmoid(z); return s * (1 - s)

  # Tanh → centré en 0, pour RNN
  def tanh_act(z):      return np.tanh(z)
  def tanh_deriv(z):    return 1 - np.tanh(z)**2

  # Softmax → normalisation probabiliste → sortie multi-classe
  def softmax(z):
      e = np.exp(z - z.max(axis=1, keepdims=True))
      return e / e.sum(axis=1, keepdims=True)

  # RÈGLE : couches cachées → ReLU/GELU | sortie binaire → sigmoid |
  #         sortie multi-classe → softmax | sortie régression → linear

────────────────────────────────────────────────────────────────────────────────
4.4  RÉGULARISATION EN DEEP LEARNING (NUMPY)
────────────────────────────────────────────────────────────────────────────────

  import numpy as np

  # ── DROPOUT ──────────────────────────────────────────────────────────────────
  # Pendant l'entraînement, désactive rate% des neurones aléatoirement.
  # Empêche la co-adaptation, force la robustesse.

  def dropout_forward(A, rate=0.5, training=True):
      if not training:
          return A, None
      mask = (np.random.rand(*A.shape) > rate) / (1 - rate)
      return A * mask, mask

  def dropout_backward(dA, mask):
      return dA * mask

  # ── L2 REGULARIZATION (Weight Decay) ─────────────────────────────────────────
  # Ajouter λ * ||W||² à la loss et λ * W au gradient.

  def l2_loss(params, nb_layers, lam=1e-4):
      reg = 0.0
      for l in range(1, nb_layers + 1):
          reg += np.sum(params[f'W{l}'] ** 2)
      return 0.5 * lam * reg

  def l2_grad(params, grads, nb_layers, lam=1e-4):
      for l in range(1, nb_layers + 1):
          grads[f'dW{l}'] += lam * params[f'W{l}']
      return grads

  # ── BATCH NORMALIZATION ───────────────────────────────────────────────────────
  # (voir classe BatchNorm en Partie III.6)
  # Normalise les activations à chaque mini-batch.
  # Permet des learning rates plus élevés.
  # Réduit la sensibilité à l'initialisation.

  # ── DATA AUGMENTATION (pour images, avec NumPy) ───────────────────────────────

  def random_flip_horizontal(X):
      """X : (N, H, W, C) ou (N, H, W)"""
      idx = np.random.rand(X.shape[0]) > 0.5
      X[idx] = X[idx, :, ::-1]
      return X

  def random_crop(X, crop_size):
      """Découpe aléatoire de (H, W) → (crop_size, crop_size) par image."""
      N, H, W = X.shape[:3]
      out = np.zeros((N, crop_size, crop_size) + X.shape[3:], dtype=X.dtype)
      for i in range(N):
          top  = np.random.randint(0, H - crop_size + 1)
          left = np.random.randint(0, W - crop_size + 1)
          out[i] = X[i, top:top+crop_size, left:left+crop_size]
      return out

────────────────────────────────────────────────────────────────────────────────
4.5  AUTOENCODEURS (REPRÉSENTATION NON SUPERVISÉE)
────────────────────────────────────────────────────────────────────────────────

Un autoencodeur apprend à compresser puis reconstruire les données.
Architecture : Encodeur → Espace latent (bottleneck) → Décodeur

  import numpy as np

  # ── Autoencodeur simple en NumPy ─────────────────────────────────────────────

  def build_autoencoder_params(n_input=784, dims_enc=[128, 64, 32]):
      """
      Construit les paramètres encodeur + décodeur symétriques.
      dims_enc : dimensions des couches de l'encodeur.
      """
      dims_dec = dims_enc[::-1][1:] + [n_input]
      all_dims = [n_input] + dims_enc + dims_dec
      return init_params(all_dims)   # init_params définie en Partie III.2

  def autoencoder_forward(X, params, nb_enc_layers):
      """
      Propagation avant complète (encodeur + décodeur).
      nb_enc_layers : nombre de couches dans l'encodeur.
      """
      nb_total = len([k for k in params if k.startswith('W')])
      # Encodeur : ReLU sur toutes les couches sauf la dernière (espace latent)
      act_enc  = [relu] * nb_enc_layers
      act_dec  = [relu] * (nb_total - nb_enc_layers - 1) + [sigmoid]
      acts     = act_enc + act_dec
      y_pred, cache = forward(X, params, acts)
      return y_pred, cache

  # Entraînement : minimiser MSE(X_recon, X_original)
  # L'encodeur seul est récupéré en tronquant la propagation avant
  # aux nb_enc_layers premières couches.

  APPLICATIONS :
    — Réduction de dimension non-linéaire
    — Détection d'anomalies (erreur de reconstruction élevée = anomalie)
    — Débruitage (Denoising Autoencoder : corrompre X en entrée, reconstruire X propre)
    — Génération via Variational Autoencoder (VAE)

VARIATIONAL AUTOENCODER (VAE) EN NUMPY :

  def vae_encode(X, W_mu, b_mu, W_logvar, b_logvar):
      """Encodeur VAE : prédit µ et log(σ²)."""
      mu     = X @ W_mu     + b_mu
      logvar = X @ W_logvar + b_logvar
      return mu, logvar

  def vae_reparametrize(mu, logvar):
      """Reparameterization trick : z = µ + ε*σ, ε ~ N(0,1)."""
      eps = np.random.randn(*mu.shape)
      return mu + eps * np.exp(0.5 * logvar)

  def vae_loss(X_recon, X, mu, logvar, eps=1e-12):
      """Loss = reconstruction MSE + KL divergence."""
      recon_loss = np.mean((X_recon - X) ** 2)
      kl_loss    = -0.5 * np.mean(1 + logvar - mu**2 - np.exp(logvar))
      return recon_loss + kl_loss


================================================================================
PARTIE V — RÉSEAUX DE NEURONES CONVOLUTIFS (CNN)
================================================================================

────────────────────────────────────────────────────────────────────────────────
5.1  POURQUOI LES CNN POUR LES IMAGES ?
────────────────────────────────────────────────────────────────────────────────

Une image de 224×224×3 contient 150 528 pixels. Un Dense layer connecté à
l'entrée aurait des millions de paramètres pour la première couche seulement.

Les CNN résolvent ce problème via :
  — POIDS PARTAGÉS : le même filtre est appliqué partout sur l'image
  — INVARIANCE LOCALE : détection de features indépendamment de leur position
  — HIÉRARCHIE : couches basses → bords/textures, couches hautes → objets

────────────────────────────────────────────────────────────────────────────────
5.2  OPÉRATION DE CONVOLUTION EN NUMPY
────────────────────────────────────────────────────────────────────────────────

Un filtre (kernel) de taille k×k glisse sur l'image et calcule un produit
scalaire à chaque position → Feature Map.

PARAMÈTRES CLÉS :
  — filters     : nombre de filtres (canaux de sortie)
  — kernel_size : taille du filtre (3×3, 5×5)
  — strides     : pas de déplacement (1 = dense, 2 = sous-échantillonnage)
  — padding     : 'same' (conserve dimensions) ou 'valid' (réduit dimensions)

  import numpy as np

  def conv2d_forward(X, W, b, stride=1, padding='same'):
      """
      X : (N, H, W, C_in)
      W : (kH, kW, C_in, C_out)  — filtres
      b : (C_out,)
      Retourne la feature map (N, H_out, W_out, C_out).
      """
      N, H, W_in, C_in = X.shape
      kH, kW, _, C_out = W.shape

      if padding == 'same':
          pH = (kH - 1) // 2
          pW = (kW - 1) // 2
          X_pad = np.pad(X, ((0,0),(pH,pH),(pW,pW),(0,0)), mode='constant')
      else:
          X_pad = X

      H_out = (X_pad.shape[1] - kH) // stride + 1
      W_out = (X_pad.shape[2] - kW) // stride + 1
      out   = np.zeros((N, H_out, W_out, C_out))

      for i in range(H_out):
          for j in range(W_out):
              h_s, w_s = i * stride, j * stride
              patch = X_pad[:, h_s:h_s+kH, w_s:w_s+kW, :]  # (N, kH, kW, C_in)
              # Somme sur kH, kW, C_in → (N, C_out)
              out[:, i, j, :] = np.tensordot(patch, W, axes=([1,2,3],[0,1,2])) + b

      return out

  def maxpool2d(X, pool_size=2, stride=2):
      """MaxPooling : sous-échantillonnage spatial."""
      N, H, W, C = X.shape
      H_out = (H - pool_size) // stride + 1
      W_out = (W - pool_size) // stride + 1
      out   = np.zeros((N, H_out, W_out, C))
      for i in range(H_out):
          for j in range(W_out):
              h_s, w_s = i * stride, j * stride
              out[:, i, j, :] = X[:, h_s:h_s+pool_size, w_s:w_s+pool_size, :].max(axis=(1,2))
      return out

────────────────────────────────────────────────────────────────────────────────
5.3  CNN COMPLET POUR CLASSIFICATION D'IMAGES (NUMPY)
────────────────────────────────────────────────────────────────────────────────

  import numpy as np

  # Architecture : Conv → Pool → Conv → Pool → Flatten → Dense → Softmax

  def init_cnn_params(n_classes=10):
      """Initialisation He pour tous les noyaux et poids."""
      params = {}
      # Bloc 1 : 1 canal gris → 32 filtres 3x3
      params['W_conv1'] = np.random.randn(3,3,1,32)  * np.sqrt(2/(3*3*1))
      params['b_conv1'] = np.zeros(32)
      # Bloc 2 : 32 → 64 filtres 3x3
      params['W_conv2'] = np.random.randn(3,3,32,64) * np.sqrt(2/(3*3*32))
      params['b_conv2'] = np.zeros(64)
      # Couche dense : après deux MaxPool sur 28x28 → 7x7x64 = 3136
      params['W_fc1']   = np.random.randn(3136,128)  * np.sqrt(2/3136)
      params['b_fc1']   = np.zeros((1,128))
      params['W_fc2']   = np.random.randn(128, n_classes) * np.sqrt(2/128)
      params['b_fc2']   = np.zeros((1, n_classes))
      return params

  def cnn_forward(X, params):
      """
      X : (N, 28, 28, 1) — ex: MNIST
      Retourne les logits softmax et le cache.
      """
      # Bloc 1
      Z1 = conv2d_forward(X, params['W_conv1'], params['b_conv1'])
      A1 = relu(Z1)
      P1 = maxpool2d(A1, pool_size=2, stride=2)   # → (N,14,14,32)

      # Bloc 2
      Z2 = conv2d_forward(P1, params['W_conv2'], params['b_conv2'])
      A2 = relu(Z2)
      P2 = maxpool2d(A2, pool_size=2, stride=2)   # → (N,7,7,64)

      # Flatten
      N   = X.shape[0]
      F   = P2.reshape(N, -1)                      # → (N, 3136)

      # Dense
      Z3  = F  @ params['W_fc1'] + params['b_fc1']
      A3  = relu(Z3)
      Z4  = A3 @ params['W_fc2'] + params['b_fc2']
      out = softmax(Z4)

      cache = {'Z1':Z1,'A1':A1,'P1':P1,'Z2':Z2,'A2':A2,'P2':P2,
               'F':F,'Z3':Z3,'A3':A3,'Z4':Z4}
      return out, cache

────────────────────────────────────────────────────────────────────────────────
5.4  TRANSFER LEARNING : RÉUTILISER DES CNN PRÉ-ENTRAÎNÉS
────────────────────────────────────────────────────────────────────────────────

Le Transfer Learning est l'une des techniques les plus puissantes du DL :
réutiliser un modèle entraîné sur ImageNet pour votre tâche.

En NumPy pur, le Transfer Learning se pratique en chargeant des poids
pré-entraînés depuis des fichiers NPZ, puis en geleant les couches basses.

  import numpy as np

  # Charger des poids pré-entraînés sauvegardés au format NumPy
  def load_pretrained_weights(path='weights_pretrained.npz'):
      data = np.load(path, allow_pickle=True)
      return dict(data)

  def freeze_layers(params, layers_to_freeze):
      """
      Retourne un ensemble de noms de paramètres entraînables.
      layers_to_freeze : liste de préfixes, ex. ['W_conv1','b_conv1']
      """
      trainable = {k for k in params if k not in layers_to_freeze}
      return trainable

  # ÉTAPE 1 : Feature Extraction — passer les images dans les couches gelées
  #   → extraire les feature maps, puis entraîner seulement la tête dense
  # ÉTAPE 2 : Fine-Tuning — dégeler les dernières couches avec un très faible lr

  ARCHITECTURES DISPONIBLES (poids à charger via fichiers NPZ ou convertis) :
    — VGG16 / VGG19    → nombreux paramètres, bon point de départ
    — ResNet50         → connexions résiduelles (voir ResidualBlock Partie III.5)
    — MobileNetV2      → léger, idéal pour ressources limitées

────────────────────────────────────────────────────────────────────────────────
5.5  CHARGEMENT DES IMAGES AVEC NUMPY / PILLOW
────────────────────────────────────────────────────────────────────────────────

  import numpy as np
  from PIL import Image
  import os

  def load_image_dataset(data_dir, img_size=(32,32), classes=None):
      """
      Charge un dossier organisé par sous-dossiers (un par classe).
      Retourne X (N,H,W,C) float32 normalisé [0,1] et y (N,) entiers.
      """
      if classes is None:
          classes = sorted(os.listdir(data_dir))
      class_to_idx = {c: i for i, c in enumerate(classes)}

      X_list, y_list = [], []
      for cls in classes:
          cls_dir = os.path.join(data_dir, cls)
          if not os.path.isdir(cls_dir):
              continue
          for fname in os.listdir(cls_dir):
              fpath = os.path.join(cls_dir, fname)
              try:
                  img = Image.open(fpath).convert('RGB').resize(img_size)
                  X_list.append(np.array(img, dtype=np.float32) / 255.0)
                  y_list.append(class_to_idx[cls])
              except Exception:
                  pass

      return np.array(X_list), np.array(y_list)

  # Augmentation légère en NumPy
  def augment_batch(X):
      X = random_flip_horizontal(X.copy())
      X = random_crop(X, crop_size=X.shape[1] - 4)  # crop léger
      return X

────────────────────────────────────────────────────────────────────────────────
5.6  DÉTECTION D'OBJETS (YOLO, SSD)
────────────────────────────────────────────────────────────────────────────────

La détection d'objets localise ET classe plusieurs objets dans une image.

  # pip install ultralytics
  from ultralytics import YOLO

  # Charger YOLOv8 pré-entraîné
  model = YOLO('yolov8n.pt')   # 'n' = nano (rapide), 's', 'm', 'l', 'x'

  # Inférence sur une image
  results = model('mon_image.jpg')
  results[0].show()  # afficher les boîtes de détection

  # Fine-tuning sur données personnalisées (format YOLO)
  model.train(
      data='mon_dataset.yaml',
      epochs=100,
      imgsz=640,
      batch=16
  )


================================================================================
PARTIE VI — RÉSEAUX RÉCURRENTS (RNN, LSTM, GRU)
================================================================================

────────────────────────────────────────────────────────────────────────────────
6.1  POURQUOI LES RÉSEAUX RÉCURRENTS ?
────────────────────────────────────────────────────────────────────────────────

Les réseaux Dense et CNN traitent des entrées de taille fixe sans mémoire.
Les RNN sont conçus pour les données séquentielles :
  — Texte (séquence de mots/tokens)
  — Séries temporelles (prix, capteurs, météo)
  — Audio (séquence d'échantillons)
  — ADN (séquence de bases)

Principe : à chaque pas de temps t, le réseau reçoit l'entrée xₜ ET
           l'état caché hₜ₋₁ (mémoire du passé).

  hₜ = activation(W_h × hₜ₋₁ + W_x × xₜ + b)

────────────────────────────────────────────────────────────────────────────────
6.2  PROBLÈME DU VANISHING GRADIENT ET SOLUTION : LSTM
────────────────────────────────────────────────────────────────────────────────

Le RNN simple souffre du vanishing gradient : les gradients s'évaporent
pour les longues séquences → la mémoire à long terme est perdue.

LSTM (Long Short-Term Memory) résout ce problème via 3 portes :
  — PORTE D'OUBLI  (forget gate) : quoi oublier de la mémoire cellulaire
  — PORTE D'ENTRÉE (input gate)  : quoi stocker dans la mémoire cellulaire
  — PORTE DE SORTIE (output gate): quoi exposer comme état caché

GRU (Gated Recurrent Unit) : version simplifiée du LSTM (2 portes),
moins de paramètres, souvent aussi performant.

────────────────────────────────────────────────────────────────────────────────
6.3  LSTM EN NUMPY POUR PRÉVISION DE SÉRIES TEMPORELLES
────────────────────────────────────────────────────────────────────────────────

  import numpy as np

  class LSTMCell:
      """Une cellule LSTM pour un pas de temps."""
      def __init__(self, n_input, n_hidden):
          # Initialisation Xavier
          scale = np.sqrt(1.0 / (n_input + n_hidden))
          # Poids concaténés [W_x | W_h] pour chaque porte
          self.W_f = np.random.randn(n_input + n_hidden, n_hidden) * scale
          self.W_i = np.random.randn(n_input + n_hidden, n_hidden) * scale
          self.W_c = np.random.randn(n_input + n_hidden, n_hidden) * scale
          self.W_o = np.random.randn(n_input + n_hidden, n_hidden) * scale
          self.b_f = np.ones((1, n_hidden))   # biais forget gate initialisé à 1
          self.b_i = np.zeros((1, n_hidden))
          self.b_c = np.zeros((1, n_hidden))
          self.b_o = np.zeros((1, n_hidden))

      def step(self, x_t, h_prev, c_prev):
          """
          x_t    : (batch, n_input)
          h_prev : (batch, n_hidden)
          c_prev : (batch, n_hidden)
          """
          combined = np.concatenate([x_t, h_prev], axis=1)

          f_t = sigmoid(combined @ self.W_f + self.b_f)  # porte oubli
          i_t = sigmoid(combined @ self.W_i + self.b_i)  # porte entrée
          g_t = np.tanh(combined @ self.W_c + self.b_c)  # candidats mémoire
          o_t = sigmoid(combined @ self.W_o + self.b_o)  # porte sortie

          c_t = f_t * c_prev + i_t * g_t                 # nouvelle mémoire
          h_t = o_t * np.tanh(c_t)                       # nouvel état caché
          return h_t, c_t

  class LSTMLayer:
      """LSTM sur une séquence entière."""
      def __init__(self, n_input, n_hidden):
          self.cell     = LSTMCell(n_input, n_hidden)
          self.n_hidden = n_hidden

      def forward(self, X, return_sequences=False):
          """
          X : (batch, timesteps, n_input)
          Retourne soit toute la séquence, soit seulement le dernier état.
          """
          batch, T, _ = X.shape
          h = np.zeros((batch, self.n_hidden))
          c = np.zeros((batch, self.n_hidden))
          outputs = []
          for t in range(T):
              h, c = self.cell.step(X[:, t, :], h, c)
              outputs.append(h)
          if return_sequences:
              return np.stack(outputs, axis=1)   # (batch, T, n_hidden)
          return h                               # (batch, n_hidden)

  # ── Création des séquences : fenêtre glissante ───────────────────────────────

  def creer_sequences(serie, lookback=60):
      X, y = [], []
      for i in range(lookback, len(serie)):
          X.append(serie[i-lookback:i])
          y.append(serie[i])
      return np.array(X)[..., np.newaxis], np.array(y)  # X:(N,60,1), y:(N,)

  # ── Modèle LSTM empilé pour séries temporelles ───────────────────────────────

  class StackedLSTM:
      """LSTM double couche + tête Dense."""
      def __init__(self, n_input=1, n_h1=128, n_h2=64, n_out=1):
          self.lstm1  = LSTMLayer(n_input, n_h1)
          self.lstm2  = LSTMLayer(n_h1,   n_h2)
          self.W_out  = np.random.randn(n_h2, n_out) * np.sqrt(2/n_h2)
          self.b_out  = np.zeros((1, n_out))

      def forward(self, X):
          h1 = self.lstm1.forward(X, return_sequences=True)   # (N, T, n_h1)
          h2 = self.lstm2.forward(h1, return_sequences=False) # (N, n_h2)
          out = h2 @ self.W_out + self.b_out                  # (N, n_out)
          return out

  PARAMÈTRE CLÉS :
    return_sequences=True  → retourner la séquence complète (pour stacker LSTM)
    return_sequences=False → retourner seulement le dernier état (défaut)

────────────────────────────────────────────────────────────────────────────────
6.4  GRU EN NUMPY POUR LE TRAITEMENT DU TEXTE (NLP CLASSIQUE)
────────────────────────────────────────────────────────────────────────────────

  import numpy as np

  class GRUCell:
      """Cellule GRU (2 portes : reset et update)."""
      def __init__(self, n_input, n_hidden):
          scale = np.sqrt(1.0 / (n_input + n_hidden))
          self.W_z = np.random.randn(n_input + n_hidden, n_hidden) * scale
          self.W_r = np.random.randn(n_input + n_hidden, n_hidden) * scale
          self.W_h = np.random.randn(n_input + n_hidden, n_hidden) * scale
          self.b_z = np.zeros((1, n_hidden))
          self.b_r = np.zeros((1, n_hidden))
          self.b_h = np.zeros((1, n_hidden))

      def step(self, x_t, h_prev):
          combined = np.concatenate([x_t, h_prev], axis=1)
          z_t = sigmoid(combined @ self.W_z + self.b_z)  # update gate
          r_t = sigmoid(combined @ self.W_r + self.b_r)  # reset gate
          combined_r = np.concatenate([x_t, r_t * h_prev], axis=1)
          h_cand = np.tanh(combined_r @ self.W_h + self.b_h)
          h_t = (1 - z_t) * h_prev + z_t * h_cand
          return h_t

  # ── Tokenisation simple en NumPy ─────────────────────────────────────────────

  def build_vocab(textes, max_words=10000):
      from collections import Counter
      all_words = [w for t in textes for w in t.lower().split()]
      vocab = ['<PAD>', '<OOV>'] + [w for w, _ in Counter(all_words).most_common(max_words - 2)]
      word2idx = {w: i for i, w in enumerate(vocab)}
      return word2idx

  def texts_to_sequences(textes, word2idx, maxlen=200):
      seqs = []
      for t in textes:
          seq = [word2idx.get(w, 1) for w in t.lower().split()][:maxlen]
          seq = seq + [0] * (maxlen - len(seq))   # padding
          seqs.append(seq)
      return np.array(seqs)

  # ── Embedding lookup en NumPy ─────────────────────────────────────────────────

  class EmbeddingLayer:
      def __init__(self, vocab_size, embed_dim):
          self.W = np.random.randn(vocab_size, embed_dim) * 0.01

      def forward(self, token_ids):
          """token_ids : (N, T) entiers → retourne (N, T, embed_dim)."""
          return self.W[token_ids]

  # ── Modèle Embedding + BiGRU pour classification de sentiments ───────────────

  class SentimentGRU:
      def __init__(self, vocab_size=10000, embed_dim=128, n_hidden=64, n_out=1):
          self.embed   = EmbeddingLayer(vocab_size, embed_dim)
          self.gru_fwd = GRUCell(embed_dim, n_hidden)
          self.gru_bwd = GRUCell(embed_dim, n_hidden)
          self.W_out   = np.random.randn(2 * n_hidden, n_out) * np.sqrt(2 / (2*n_hidden))
          self.b_out   = np.zeros((1, n_out))
          self.n_hidden = n_hidden

      def forward(self, token_ids):
          """token_ids : (N, T)"""
          E = self.embed.forward(token_ids)   # (N, T, embed_dim)
          N, T, _ = E.shape
          # Forward pass
          h_f = np.zeros((N, self.n_hidden))
          for t in range(T):
              h_f = self.gru_fwd.step(E[:, t, :], h_f)
          # Backward pass (séquence inversée)
          h_b = np.zeros((N, self.n_hidden))
          for t in range(T - 1, -1, -1):
              h_b = self.gru_bwd.step(E[:, t, :], h_b)
          # Concaténer les deux directions
          h_concat = np.concatenate([h_f, h_b], axis=1)  # (N, 2*n_hidden)
          logits = h_concat @ self.W_out + self.b_out
          return sigmoid(logits)

  NOTE : Pour les tâches NLP modernes, les Transformers (BERT, GPT) surpassent
  largement les LSTM/GRU. Utiliser les implémentations ci-dessus pour comprendre
  les mécanismes fondamentaux ou pour des cas avec contraintes de ressources.


================================================================================
PARTIE VII — GENERATIVE ADVERSARIAL NETWORKS (GAN)
================================================================================

────────────────────────────────────────────────────────────────────────────────
7.1  PHILOSOPHIE DES GAN
────────────────────────────────────────────────────────────────────────────────

Inventés par Ian Goodfellow en 2014, les GAN sont composés de deux réseaux
en compétition :

  GÉNÉRATEUR (G) :
    — Prend un vecteur de bruit aléatoire z (espace latent)
    — Génère une donnée synthétique (image, texte, audio)
    — Objectif : tromper le discriminateur

  DISCRIMINATEUR (D) :
    — Prend une donnée (réelle ou générée)
    — Prédit si elle est réelle (1) ou fausse (0)
    — Objectif : ne pas se laisser tromper

ÉQUILIBRE DE NASH : G et D améliorent mutuellement leurs compétences
jusqu'à ce que G génère des données indiscernables des vraies données.

────────────────────────────────────────────────────────────────────────────────
7.2  GAN EN NUMPY
────────────────────────────────────────────────────────────────────────────────

  import numpy as np

  LATENT_DIM = 128

  # ── Générateur ────────────────────────────────────────────────────────────────

  def init_generator_params(latent_dim=128, output_dim=784):
      """Générateur : bruit → image aplatie."""
      dims   = [latent_dim, 256, 512, output_dim]
      params = init_params(dims)
      return params

  def generator_forward(z, params):
      """
      z : (batch, latent_dim) bruit gaussien
      Sorties dans [-1, 1] via tanh en dernière couche.
      """
      acts = [leaky_relu, leaky_relu, np.tanh]
      out, cache = forward(z, params, acts)
      return out, cache

  # ── Discriminateur ────────────────────────────────────────────────────────────

  def init_discriminator_params(input_dim=784):
      """Discriminateur : image → logit réel/faux."""
      dims   = [input_dim, 512, 256, 1]
      params = init_params(dims)
      return params

  def discriminator_forward(x, params):
      """
      x : (batch, input_dim)  image réelle ou générée
      Retourne le logit (pas de sigmoid, utilisé dans la loss).
      """
      acts = [leaky_relu, leaky_relu, lambda z: z]  # sortie linéaire
      out, cache = forward(x, params, acts)
      return out, cache

  # ── Fonctions de loss ─────────────────────────────────────────────────────────

  def discriminator_loss(real_logits, fake_logits):
      """Binary cross-entropy sur vrais=1, faux=0."""
      eps = 1e-12
      real_prob = sigmoid(real_logits)
      fake_prob = sigmoid(fake_logits)
      loss  = -np.mean(np.log(real_prob + eps))
      loss += -np.mean(np.log(1 - fake_prob + eps))
      return loss

  def generator_loss(fake_logits):
      """Le générateur veut que le discriminateur classe ses images comme réelles."""
      eps  = 1e-12
      prob = sigmoid(fake_logits)
      return -np.mean(np.log(prob + eps))

────────────────────────────────────────────────────────────────────────────────
7.3  BOUCLE D'ENTRAÎNEMENT GAN EN NUMPY
────────────────────────────────────────────────────────────────────────────────

  import numpy as np

  def train_gan(X_real, epochs=100, batch_size=64,
                latent_dim=128, lr=1e-4):
      """
      X_real : (N, input_dim) données réelles normalisées dans [-1,1]
      """
      input_dim = X_real.shape[1]
      G_params  = init_generator_params(latent_dim, input_dim)
      D_params  = init_discriminator_params(input_dim)
      G_opt     = AdamOptimizer(lr=lr)
      D_opt     = AdamOptimizer(lr=lr)

      nb_G = len([k for k in G_params if k.startswith('W')])
      nb_D = len([k for k in D_params if k.startswith('W')])

      for epoch in range(1, epochs + 1):
          idx   = np.random.choice(len(X_real), batch_size, replace=False)
          reals = X_real[idx]

          # ── Entraîner le discriminateur ──────────────────────────────────────
          z              = np.random.randn(batch_size, latent_dim)
          fakes, _       = generator_forward(z, G_params)
          real_logits, _ = discriminator_forward(reals, D_params)
          fake_logits, _ = discriminator_forward(fakes, D_params)

          d_loss  = discriminator_loss(real_logits, fake_logits)
          # Gradients D approximés par différences finies ou analytiques
          # (dans une implémentation complète, utiliser la rétropropagation)
          # → d_grads calculés via backward() sur la loss D

          # ── Entraîner le générateur ──────────────────────────────────────────
          z              = np.random.randn(batch_size, latent_dim)
          fakes, _       = generator_forward(z, G_params)
          fake_logits, _ = discriminator_forward(fakes, D_params)
          g_loss         = generator_loss(fake_logits)
          # → g_grads calculés via backward() sur la loss G

          if epoch % 10 == 0:
              print(f"Epoch {epoch:4d} | D Loss: {d_loss:.4f} | G Loss: {g_loss:.4f}")

      return G_params, D_params

────────────────────────────────────────────────────────────────────────────────
7.4  VARIANTES DE GAN ET PROBLÈMES COURANTS
────────────────────────────────────────────────────────────────────────────────

PROBLÈMES CLASSIQUES :
  — MODE COLLAPSE    : le générateur produit toujours les mêmes images
  — INSTABILITÉ      : les pertes oscillent sans converger
  — DISPARITION GRAD : le discriminateur devient trop fort trop vite

SOLUTIONS ET VARIANTES :
  WGAN (Wasserstein GAN)       → distance Wasserstein, plus stable
  WGAN-GP                      → gradient penalty, référence pour la stabilité
  StyleGAN2/3                  → génération d'images photo-réalistes (NVIDIA)
  CycleGAN                     → traduction image→image sans paires supervisées
  Pix2Pix                      → traduction image→image avec paires supervisées
  CGAN (Conditional GAN)       → génération conditionnée par un label
  BigGAN                       → génération haute résolution, haute fidélité

IMPLÉMENTATION WGAN EN NUMPY :

  def wasserstein_discriminator_loss(real_logits, fake_logits):
      """Distance Wasserstein : maximiser E[D(real)] - E[D(fake)]."""
      return -(np.mean(real_logits) - np.mean(fake_logits))

  def wasserstein_generator_loss(fake_logits):
      return -np.mean(fake_logits)

  def gradient_penalty(D_params, reals, fakes, nb_D, lam=10.0):
      """WGAN-GP : pénalité sur la norme du gradient du discriminateur."""
      eps    = np.random.rand(reals.shape[0], 1)
      interp = eps * reals + (1 - eps) * fakes
      logits, _ = discriminator_forward(interp, D_params)
      # ∇ approximé par différences finies sur interp
      delta = 1e-5
      grad_norms = []
      for i in range(interp.shape[1]):
          interp_plus = interp.copy(); interp_plus[:, i] += delta
          interp_minus = interp.copy(); interp_minus[:, i] -= delta
          logp, _ = discriminator_forward(interp_plus,  D_params)
          logm, _ = discriminator_forward(interp_minus, D_params)
          grad_norms.append(((logp - logm) / (2 * delta)).ravel())
      grad_matrix = np.stack(grad_norms, axis=1)
      norms = np.linalg.norm(grad_matrix, axis=1)
      return lam * np.mean((norms - 1) ** 2)

  CONSEILS PRATIQUES :
    → Utiliser WGAN-GP plutôt que GAN standard
    → Appliquer Spectral Normalization dans le discriminateur
    → Ne pas utiliser Batch Normalization dans le discriminateur
    → Utiliser Leaky ReLU (alpha=0.2) partout sauf sortie générateur (tanh)


================================================================================
PARTIE VIII — LATENT DIFFUSION MODELS (LDM)
================================================================================

────────────────────────────────────────────────────────────────────────────────
8.1  DES GAN AUX MODÈLES DE DIFFUSION
────────────────────────────────────────────────────────────────────────────────

Les Diffusion Models (2020+) ont supplanté les GAN pour la génération
d'images grâce à une stabilité d'entraînement bien supérieure et une
qualité d'image exceptionnelle.

PRINCIPE DU PROCESSUS DE DIFFUSION :
  — FORWARD  : ajouter progressivement du bruit gaussien à une image
               (T étapes, ex: T=1000) jusqu'à obtenir du bruit pur
  — BACKWARD : entraîner un réseau de neurones à débruiter pas à pas,
               apprenant ainsi à reconstruire des images depuis le bruit

────────────────────────────────────────────────────────────────────────────────
8.2  LATENT DIFFUSION MODEL : L'INNOVATION CLÉ
────────────────────────────────────────────────────────────────────────────────

Les LDM (Rombach et al., 2022 — base de Stable Diffusion) résolvent le
coût computationnel en opérant dans l'ESPACE LATENT plutôt que l'espace pixel.

ARCHITECTURE D'UN LDM :
  [1] AUTOENCODEUR VARIATIONNEL (VAE)
      — Encodeur : image haute résolution → espace latent compressé (ex: 64×4)
      — Décodeur : espace latent → image reconstruite
      → Entraîné séparément, indépendant du processus de diffusion

  [2] U-NET DÉBRUITEUR
      — Réseau en forme de U avec skip connections
      — Prédit le bruit ajouté à chaque étape t
      — Inclut des couches d'attention (Self-Attention, Cross-Attention)
      → C'est le cœur du processus de diffusion

  [3] ENCODEUR DE TEXTE (CLIP / T5)
      — Convertit le prompt texte en embeddings
      — Ces embeddings guident la génération via Cross-Attention dans le U-Net

────────────────────────────────────────────────────────────────────────────────
8.3  PROCESSUS DE DIFFUSION EN NUMPY (DDPM SIMPLIFIÉ)
────────────────────────────────────────────────────────────────────────────────

  import numpy as np

  # ── Planning du bruit ─────────────────────────────────────────────────────────

  def make_beta_schedule(T=1000, beta_start=1e-4, beta_end=0.02):
      """Schedule linéaire des betas."""
      betas      = np.linspace(beta_start, beta_end, T)
      alphas     = 1.0 - betas
      alpha_bars = np.cumprod(alphas)
      return betas, alphas, alpha_bars

  # ── Forward process : ajouter du bruit à l'étape t ───────────────────────────

  def q_sample(x0, t, alpha_bars):
      """
      x0       : image originale (batch, dim)
      t        : indices de pas de temps (batch,)
      Retourne : image bruitée xₜ et le bruit ε ajouté
      """
      eps       = np.random.randn(*x0.shape)
      ab_t      = alpha_bars[t][:, np.newaxis]
      x_t       = np.sqrt(ab_t) * x0 + np.sqrt(1 - ab_t) * eps
      return x_t, eps

  # ── Débruiteur (U-Net simplifié) ─────────────────────────────────────────────

  def sinusoidal_timestep_embedding(t, dim=128):
      """Encodage sinusoïdal du pas de temps t → vecteur de dimension dim."""
      half = dim // 2
      freqs = np.exp(-np.log(10000) * np.arange(half) / (half - 1))
      args  = t[:, np.newaxis] * freqs[np.newaxis, :]
      emb   = np.concatenate([np.cos(args), np.sin(args)], axis=1)
      return emb

  class SimpleDenoisingNet:
      """Réseau de débruitage minimaliste (MLP) en NumPy."""
      def __init__(self, data_dim=784, t_embed_dim=128, hidden=512):
          self.t_embed_dim = t_embed_dim
          dim_in = data_dim + t_embed_dim
          self.W1 = np.random.randn(dim_in, hidden)   * np.sqrt(2/dim_in)
          self.b1 = np.zeros((1, hidden))
          self.W2 = np.random.randn(hidden, hidden)   * np.sqrt(2/hidden)
          self.b2 = np.zeros((1, hidden))
          self.W3 = np.random.randn(hidden, data_dim) * np.sqrt(2/hidden)
          self.b3 = np.zeros((1, data_dim))

      def forward(self, x_t, t):
          t_emb = sinusoidal_timestep_embedding(t, self.t_embed_dim)
          h     = np.concatenate([x_t, t_emb], axis=1)
          h     = relu(h @ self.W1 + self.b1)
          h     = relu(h @ self.W2 + self.b2)
          eps_pred = h @ self.W3 + self.b3    # bruit prédit
          return eps_pred

  # ── Entraînement DDPM ─────────────────────────────────────────────────────────

  def train_ddpm(X, epochs=100, batch_size=64, T=1000, lr=2e-4):
      betas, alphas, alpha_bars = make_beta_schedule(T)
      model = SimpleDenoisingNet(data_dim=X.shape[1])
      opt   = AdamOptimizer(lr=lr)

      for epoch in range(1, epochs + 1):
          idx    = np.random.choice(len(X), batch_size, replace=False)
          x0     = X[idx]
          t      = np.random.randint(0, T, batch_size)
          x_t, eps = q_sample(x0, t, alpha_bars)

          eps_pred = model.forward(x_t, t.astype(float))
          loss     = np.mean((eps_pred - eps) ** 2)   # MSE sur le bruit

          if epoch % 10 == 0:
              print(f"Epoch {epoch:4d} | DDPM Loss: {loss:.6f}")

      return model, (betas, alphas, alpha_bars)

  # ── Génération (débruitage itératif) ─────────────────────────────────────────

  def ddpm_sample(model, betas, alphas, alpha_bars, data_dim=784, n_samples=16, T=1000):
      x = np.random.randn(n_samples, data_dim)
      for t in range(T - 1, -1, -1):
          t_arr    = np.full(n_samples, float(t))
          eps_pred = model.forward(x, t_arr)
          beta_t   = betas[t]
          alpha_t  = alphas[t]
          ab_t     = alpha_bars[t]
          # Formule de débruitage DDPM
          x = (1 / np.sqrt(alpha_t)) * (x - beta_t / np.sqrt(1 - ab_t) * eps_pred)
          if t > 0:
              z = np.random.randn(*x.shape)
              x += np.sqrt(beta_t) * z
      return np.clip(x, -1, 1)

────────────────────────────────────────────────────────────────────────────────
8.4  UTILISER STABLE DIFFUSION AVEC DIFFUSERS (INTERFACE EXTERNE)
────────────────────────────────────────────────────────────────────────────────

Pour des générations d'images photo-réalistes en production, utiliser la
bibliothèque diffusers (indépendante de TensorFlow) :

  # pip install diffusers transformers accelerate torch
  from diffusers import StableDiffusionPipeline
  import torch

  # Charger le pipeline
  pipe = StableDiffusionPipeline.from_pretrained(
      "runwayml/stable-diffusion-v1-5",
      torch_dtype=torch.float16
  )
  pipe = pipe.to("cuda")

  prompt          = "a futuristic city at sunset, cyberpunk, detailed, 8k"
  negative_prompt = "blurry, low quality, deformed"

  image = pipe(
      prompt=prompt,
      negative_prompt=negative_prompt,
      num_inference_steps=50,
      guidance_scale=7.5,
      width=512, height=512
  ).images[0]

  image.save("generation.png")

────────────────────────────────────────────────────────────────────────────────
8.5  FINE-TUNING D'UN LDM : DREAMBOOTH ET LORA
────────────────────────────────────────────────────────────────────────────────

DREAMBOOTH :
  — Fine-tune tout le modèle sur ~5-20 images personnalisées
  — Associe un concept rare (ex: "sks chien") à ces images
  — Lourd en VRAM (~24 Go), long à entraîner

LoRA (Low-Rank Adaptation) :
  — Fine-tune seulement des matrices de faible rang ajoutées au U-Net
  — Beaucoup plus léger (fichier de quelques centaines de Mo)
  — Se combine avec le modèle de base au moment de l'inférence

  # pip install peft
  from peft import LoraConfig, get_peft_model

  lora_config = LoraConfig(
      r=4,
      lora_alpha=32,
      target_modules=['to_q', 'to_v'],
      lora_dropout=0.05
  )
  unet_lora = get_peft_model(unet, lora_config)

  SCHEDULERS DE BRUIT (SAMPLER) :
  from diffusers import DPMSolverMultistepScheduler

  pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config)
  # DPM-Solver++ → très rapide (20 étapes suffisent), haute qualité

────────────────────────────────────────────────────────────────────────────────
8.6  U-NET AVEC ATTENTION EN NUMPY
────────────────────────────────────────────────────────────────────────────────

  import numpy as np

  def self_attention_numpy(X, n_heads=4):
      """
      Self-attention multi-têtes simplifié en NumPy.
      X : (N, T, d_model) — séquence de features spatiales aplaties
      """
      N, T, d = X.shape
      d_head  = d // n_heads
      # Projections Q, K, V (poids aléatoires pour illustration)
      W_q = np.random.randn(d, d) * 0.01
      W_k = np.random.randn(d, d) * 0.01
      W_v = np.random.randn(d, d) * 0.01

      Q = X @ W_q   # (N, T, d)
      K = X @ W_k
      V = X @ W_v

      # Scores d'attention
      scores = Q @ K.transpose(0, 2, 1) / np.sqrt(d_head)   # (N, T, T)
      scores = scores - scores.max(axis=-1, keepdims=True)   # stabilité
      weights = np.exp(scores) / np.exp(scores).sum(axis=-1, keepdims=True)
      out = weights @ V   # (N, T, d)
      return out + X      # connexion résiduelle

  class UNetBlock:
      """Bloc résiduel U-Net avec normalisation de couche."""
      def __init__(self, n_filters):
          self.W1 = np.random.randn(3*3*n_filters, n_filters) * np.sqrt(2/(9*n_filters))
          self.W2 = np.random.randn(3*3*n_filters, n_filters) * np.sqrt(2/(9*n_filters))
          self.gamma = np.ones((1, n_filters))
          self.beta  = np.zeros((1, n_filters))

      # Le U-Net complet ajoute :
      # — Self-Attention entre les blocs résiduel
      # — Injection du timestep t via sinusoidal embedding + couche Dense
      # — Cross-Attention avec les embeddings texte (génération conditionnée)


================================================================================
PARTIE IX — TRANSFORMERS ET LARGE LANGUAGE MODELS (LLM)
================================================================================

────────────────────────────────────────────────────────────────────────────────
9.1  LA RÉVOLUTION TRANSFORMER (2017)
────────────────────────────────────────────────────────────────────────────────

Le papier "Attention Is All You Need" (Vaswani et al., 2017) a révolutionné
le Deep Learning en proposant une architecture sans récurrence, basée
entièrement sur le mécanisme d'attention.

AVANTAGES SUR LES RNN :
  — Parallélisation totale de l'entraînement (vs séquentiel pour RNN)
  — Capture les dépendances à longue distance efficacement
  — Scalabilité : plus le modèle est grand, plus il est performant

────────────────────────────────────────────────────────────────────────────────
9.2  LE MÉCANISME D'ATTENTION EN NUMPY
────────────────────────────────────────────────────────────────────────────────

L'attention permet à chaque token de "regarder" tous les autres tokens
et de pondérer leur importance.

SCALED DOT-PRODUCT ATTENTION :

  Attention(Q, K, V) = softmax(QKᵀ / √d_k) × V

  — Q (Query)  : "Que suis-je en train de chercher ?"
  — K (Key)    : "Que contient chaque position ?"
  — V (Value)  : "Quelle information retourner ?"
  — d_k        : dimension des clés (facteur d'échelle)

  import numpy as np

  def scaled_dot_product_attention(Q, K, V, mask=None):
      """
      Q, K, V : (batch, n_heads, seq_len, d_head)
      mask    : (batch, 1, seq_len, seq_len) optionnel (causal mask pour GPT)
      """
      d_k     = Q.shape[-1]
      scores  = Q @ K.transpose(0, 1, 3, 2) / np.sqrt(d_k)  # (b, h, T, T)
      if mask is not None:
          scores = np.where(mask == 0, -1e9, scores)
      weights = np.exp(scores - scores.max(axis=-1, keepdims=True))
      weights /= weights.sum(axis=-1, keepdims=True)
      return weights @ V   # (b, h, T, d_head)

  class MultiHeadAttention:
      def __init__(self, d_model, n_heads):
          self.n_heads = n_heads
          self.d_head  = d_model // n_heads
          self.d_model = d_model
          scale = np.sqrt(1.0 / d_model)
          self.W_q = np.random.randn(d_model, d_model) * scale
          self.W_k = np.random.randn(d_model, d_model) * scale
          self.W_v = np.random.randn(d_model, d_model) * scale
          self.W_o = np.random.randn(d_model, d_model) * scale

      def forward(self, query, key, value, mask=None):
          N, T, _ = query.shape
          h, dh   = self.n_heads, self.d_head

          Q = (query @ self.W_q).reshape(N, T, h, dh).transpose(0, 2, 1, 3)
          K = (key   @ self.W_k).reshape(N, T, h, dh).transpose(0, 2, 1, 3)
          V = (value @ self.W_v).reshape(N, T, h, dh).transpose(0, 2, 1, 3)

          attn = scaled_dot_product_attention(Q, K, V, mask)
          attn = attn.transpose(0, 2, 1, 3).reshape(N, T, self.d_model)
          return attn @ self.W_o

MULTI-HEAD ATTENTION :
  — h têtes d'attention en parallèle, chacune apprend différentes relations
  — Résultats concaténés et projetés linéairement
  — h=8 ou 12 typiquement

────────────────────────────────────────────────────────────────────────────────
9.3  ARCHITECTURE TRANSFORMER ENCODER EN NUMPY
────────────────────────────────────────────────────────────────────────────────

  import numpy as np

  def layer_norm(X, gamma, beta, eps=1e-6):
      mu  = X.mean(axis=-1, keepdims=True)
      std = X.std(axis=-1,  keepdims=True)
      return gamma * (X - mu) / (std + eps) + beta

  class TransformerEncoderBlock:
      def __init__(self, d_model=128, n_heads=8, d_ff=512, dropout=0.1):
          self.attn    = MultiHeadAttention(d_model, n_heads)
          self.W_ff1   = np.random.randn(d_model, d_ff)    * np.sqrt(2/d_model)
          self.b_ff1   = np.zeros((1, d_ff))
          self.W_ff2   = np.random.randn(d_ff, d_model)    * np.sqrt(2/d_ff)
          self.b_ff2   = np.zeros((1, d_model))
          self.gamma1  = np.ones((1, d_model))
          self.beta1   = np.zeros((1, d_model))
          self.gamma2  = np.ones((1, d_model))
          self.beta2   = np.zeros((1, d_model))
          self.dropout = dropout

      def forward(self, x, mask=None, training=True):
          # Multi-Head Self-Attention + connexion résiduelle
          x_norm = layer_norm(x, self.gamma1, self.beta1)
          attn   = self.attn.forward(x_norm, x_norm, x_norm, mask)
          if training:
              attn, _ = dropout_forward(attn, self.dropout)
          x = x + attn

          # Feed-Forward Network + connexion résiduelle
          x_norm = layer_norm(x, self.gamma2, self.beta2)
          ff     = gelu(x_norm @ self.W_ff1 + self.b_ff1)
          if training:
              ff, _ = dropout_forward(ff, self.dropout)
          ff     = ff @ self.W_ff2 + self.b_ff2
          x      = x + ff
          return x

POSITIONAL ENCODING :
  Les Transformers n'ont pas de sens de l'ordre naturel → on injecte
  des informations de position via encodage sinusoïdal.

  def positional_encoding(max_len, d_model):
      positions = np.arange(max_len)[:, np.newaxis]
      dims      = np.arange(d_model)[np.newaxis, :]
      angles    = positions / np.power(10000, (2*(dims//2)) / np.float32(d_model))
      angles[:, 0::2] = np.sin(angles[:, 0::2])  # dimensions paires → sin
      angles[:, 1::2] = np.cos(angles[:, 1::2])  # dimensions impaires → cos
      return angles[np.newaxis, :, :]             # (1, max_len, d_model)

────────────────────────────────────────────────────────────────────────────────
9.4  BERT : ENCODER BIDIRECTIONNEL
────────────────────────────────────────────────────────────────────────────────

BERT (Bidirectional Encoder Representations from Transformers, 2018)
utilise uniquement l'encodeur Transformer et prédit dans les deux directions.

PRÉ-ENTRAÎNEMENT :
  — Masked Language Modeling (MLM) : prédire les tokens masqués [MASK]
  — Next Sentence Prediction (NSP) : prédire si deux phrases se suivent

UTILISATION VIA HUGGING FACE :

  # pip install transformers
  from transformers import AutoTokenizer, AutoModel
  import torch

  tokenizer   = AutoTokenizer.from_pretrained('bert-base-uncased')
  modele_bert = AutoModel.from_pretrained('bert-base-uncased')

  texte  = "The movie was absolutely fantastic and I loved it!"
  tokens = tokenizer(texte, return_tensors='pt', padding=True,
                     truncation=True, max_length=128)

  with torch.no_grad():
      outputs = modele_bert(**tokens)

  # CLS token → représentation de la phrase entière
  cls_embedding    = outputs.last_hidden_state[:, 0, :]
  # token_embeddings → représentation de chaque token
  token_embeddings = outputs.last_hidden_state

────────────────────────────────────────────────────────────────────────────────
9.5  FINE-TUNING DE BERT POUR CLASSIFICATION DE TEXTE
────────────────────────────────────────────────────────────────────────────────

  from transformers import AutoTokenizer, AutoModelForSequenceClassification
  from transformers import TrainingArguments, Trainer
  from datasets import Dataset
  import torch

  data    = {'text': textes, 'label': labels}
  dataset = Dataset.from_dict(data)
  dataset = dataset.train_test_split(test_size=0.2)

  tokenizer = AutoTokenizer.from_pretrained('bert-base-uncased')

  def tokenize(batch):
      return tokenizer(batch['text'], padding=True,
                       truncation=True, max_length=128)

  dataset = dataset.map(tokenize, batched=True)

  modele = AutoModelForSequenceClassification.from_pretrained(
      'bert-base-uncased', num_labels=2
  )

  args = TrainingArguments(
      output_dir='./bert_finetune',
      num_train_epochs=3,
      per_device_train_batch_size=16,
      per_device_eval_batch_size=32,
      warmup_steps=200,
      weight_decay=0.01,
      learning_rate=2e-5,
      evaluation_strategy='epoch',
      save_strategy='epoch',
      load_best_model_at_end=True
  )

  trainer = Trainer(
      model=modele,
      args=args,
      train_dataset=dataset['train'],
      eval_dataset=dataset['test']
  )
  trainer.train()

────────────────────────────────────────────────────────────────────────────────
9.6  GPT : DECODER AUTORÉGRESSIF
────────────────────────────────────────────────────────────────────────────────

GPT (Generative Pre-trained Transformer) utilise uniquement le décodeur
Transformer avec attention causale (masquée) : chaque token ne "voit"
que les tokens précédents.

PRÉ-ENTRAÎNEMENT : Next Token Prediction sur des milliards de tokens.

MASQUE CAUSAL EN NUMPY :

  def causal_mask(seq_len):
      """Masque triangulaire inférieur : token i ne voit que 0..i."""
      return np.tril(np.ones((seq_len, seq_len)))[np.newaxis, np.newaxis, :, :]

UTILISATION AVEC HUGGING FACE :

  from transformers import AutoTokenizer, AutoModelForCausalLM
  import torch

  tokenizer   = AutoTokenizer.from_pretrained('gpt2')
  modele_gpt  = AutoModelForCausalLM.from_pretrained('gpt2')

  input_text  = "La science des données est"
  inputs      = tokenizer(input_text, return_tensors='pt')

  with torch.no_grad():
      outputs = modele_gpt.generate(
          **inputs,
          max_new_tokens=100,
          do_sample=True,
          temperature=0.8,
          top_k=50,
          top_p=0.9,
          repetition_penalty=1.2
      )

  print(tokenizer.decode(outputs[0], skip_special_tokens=True))

────────────────────────────────────────────────────────────────────────────────
9.7  LES GRANDS LLM : LANDSCAPE ACTUEL
────────────────────────────────────────────────────────────────────────────────

MODÈLES OPEN SOURCE :
  Llama 3 (Meta)     → très performant, plusieurs tailles (8B, 70B, 405B)
  Mistral 7B         → compact et efficace, excellent rapport perf/taille
  Mixtral 8×7B       → architecture MoE (Mixture of Experts)
  Falcon             → entraîné sur de grandes données web
  Gemma (Google)     → léger, disponible en 2B et 7B

MODÈLES PROPRIÉTAIRES :
  GPT-4o (OpenAI)       → multimodal, référence
  Claude (Anthropic)    → raisonnement, sécurité
  Gemini (Google)       → multimodal, contexte long
  Command R+ (Cohere)   → optimisé RAG

INFÉRENCE LOCALE AVEC OLLAMA :
  # Installer ollama, puis :
  # ollama pull llama3
  # ollama run llama3

  import requests

  def query_ollama(prompt, model='llama3'):
      response = requests.post(
          'http://localhost:11434/api/generate',
          json={'model': model, 'prompt': prompt, 'stream': False}
      )
      return response.json()['response']

  reponse = query_ollama("Explique la descente de gradient en 3 lignes.")
  print(reponse)

────────────────────────────────────────────────────────────────────────────────
9.8  RAG : RETRIEVAL AUGMENTED GENERATION
────────────────────────────────────────────────────────────────────────────────

Le RAG enrichit un LLM avec des documents externes sans le fine-tuner.

PIPELINE RAG COMPLET :
  [1] INGESTION : charger les documents, les découper en chunks
  [2] EMBEDDING : convertir chaque chunk en vecteur dense
  [3] INDEXATION : stocker les vecteurs dans une base vectorielle
  [4] RETRIEVAL : pour une question, récupérer les chunks les plus similaires
  [5] GÉNÉRATION : injecter les chunks comme contexte dans le prompt LLM

  # pip install langchain chromadb sentence-transformers
  from langchain.text_splitter import RecursiveCharacterTextSplitter
  from langchain.embeddings import HuggingFaceEmbeddings
  from langchain.vectorstores import Chroma
  from langchain.llms import Ollama
  from langchain.chains import RetrievalQA

  splitter  = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
  chunks    = splitter.split_documents(documents)

  embeddings = HuggingFaceEmbeddings(
      model_name='sentence-transformers/all-MiniLM-L6-v2'
  )

  vectorstore = Chroma.from_documents(chunks, embeddings,
                                       persist_directory='./chroma_db')

  llm      = Ollama(model='llama3')
  qa_chain = RetrievalQA.from_chain_type(
      llm=llm,
      retriever=vectorstore.as_retriever(search_kwargs={'k': 4})
  )
  reponse = qa_chain.run("Quelle est la différence entre LSTM et GRU ?")
  print(reponse)

────────────────────────────────────────────────────────────────────────────────
9.9  FINE-TUNING LLM AVEC QLORA
────────────────────────────────────────────────────────────────────────────────

QLoRA (Quantized LoRA) : fine-tune un LLM quantifié en 4-bits avec LoRA.
Permet d'adapter LLama 7B sur une GPU de 16 Go.

  # pip install transformers peft bitsandbytes trl datasets

  from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
  from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
  from trl import SFTTrainer, TrainingArguments

  bnb_config = BitsAndBytesConfig(
      load_in_4bit=True,
      bnb_4bit_quant_type='nf4',
      bnb_4bit_compute_dtype=torch.bfloat16,
      bnb_4bit_use_double_quant=True
  )

  model = AutoModelForCausalLM.from_pretrained(
      'meta-llama/Llama-3-8b',
      quantization_config=bnb_config,
      device_map='auto'
  )

  model = prepare_model_for_kbit_training(model)

  lora_config = LoraConfig(
      r=16, lora_alpha=32,
      target_modules=['q_proj', 'v_proj', 'k_proj', 'o_proj'],
      lora_dropout=0.05, bias='none',
      task_type='CAUSAL_LM'
  )
  model = get_peft_model(model, lora_config)
  model.print_trainable_parameters()  # ~1% des paramètres seulement !

  trainer = SFTTrainer(
      model=model,
      train_dataset=dataset,
      dataset_text_field='text',
      max_seq_length=1024,
      args=TrainingArguments(
          output_dir='./qlora_output',
          num_train_epochs=3,
          per_device_train_batch_size=4,
          gradient_accumulation_steps=4,
          learning_rate=2e-4,
          fp16=True,
          logging_steps=10
      )
  )
  trainer.train()


================================================================================
PARTIE X — PIPELINES, DÉPLOIEMENT ET BONNES PRATIQUES
================================================================================

────────────────────────────────────────────────────────────────────────────────
10.1  SAUVEGARDE ET CHARGEMENT DES MODÈLES
────────────────────────────────────────────────────────────────────────────────

MODÈLES NUMPY :
  import numpy as np

  # Sauvegarde des paramètres
  np.savez('mon_modele.npz', **params)

  # Chargement
  data   = np.load('mon_modele.npz')
  params = dict(data)

SKLEARN :
  import joblib

  joblib.dump(pipeline, 'pipeline_ml.joblib')
  pipeline_charge = joblib.load('pipeline_ml.joblib')

PYTORCH :
  torch.save(model.state_dict(), 'modele.pth')
  model.load_state_dict(torch.load('modele.pth'))

────────────────────────────────────────────────────────────────────────────────
10.2  SERVIR UN MODÈLE AVEC FASTAPI
────────────────────────────────────────────────────────────────────────────────

  # pip install fastapi uvicorn pydantic
  from fastapi import FastAPI
  from pydantic import BaseModel
  import numpy as np
  import joblib

  app    = FastAPI(title="API ML GCI")
  modele = joblib.load('pipeline_ml.joblib')

  class InputData(BaseModel):
      features: list[float]

  class Prediction(BaseModel):
      classe: int
      probabilite: float

  @app.post('/predict', response_model=Prediction)
  def predict(data: InputData):
      X      = np.array(data.features).reshape(1, -1)
      classe = int(modele.predict(X)[0])
      proba  = float(modele.predict_proba(X)[0].max())
      return Prediction(classe=classe, probabilite=proba)

  # Lancer avec : uvicorn main:app --host 0.0.0.0 --port 8000 --reload

────────────────────────────────────────────────────────────────────────────────
10.3  BONNES PRATIQUES INCONTOURNABLES
────────────────────────────────────────────────────────────────────────────────

  [1] REPRODUCTIBILITÉ
      Fixer les seeds partout :
      np.random.seed(42)
      torch.manual_seed(42)

  [2] SPLIT CHRONOLOGIQUE (séries temporelles)
      Ne jamais mélanger train/test sur données temporelles → fuite future

  [3] NORMALISATION
      Toujours fitter le scaler sur train, transformer train ET test
      Ne jamais fitter sur test ou l'ensemble complet

  [4] BASELINE D'ABORD
      Commencer par le modèle le plus simple (régression logistique,
      DummyClassifier) avant complexité → comprendre l'apport réel

  [5] MONITORING DU DRIFT
      Les données changent dans le temps → surveiller la distribution des
      données d'inférence vs données d'entraînement (Evidently AI)

  [6] DOCUMENTATION DES EXPÉRIENCES
      Utiliser MLflow ou Weights & Biases pour tracer chaque expérience :
      hyperparamètres, métriques, artefacts

      import mlflow

      with mlflow.start_run():
          mlflow.log_param('lr', 0.001)
          mlflow.log_param('epochs', 50)
          mlflow.log_metric('val_accuracy', 0.923)
          mlflow.log_artifact('mon_modele.npz')

  [7] EXPLIQUER LES PRÉDICTIONS
      Utiliser SHAP pour l'interprétabilité :
      pip install shap

      import shap
      explainer  = shap.TreeExplainer(model_xgb)
      shap_values = explainer.shap_values(X_test)
      shap.summary_plot(shap_values, X_test, feature_names=feature_names)


================================================================================
PARTIE XI — PROJETS COMPLETS COMMENTÉS
================================================================================

────────────────────────────────────────────────────────────────────────────────
11.1  PROJET 1 : CLASSIFICATION DE TEXTE AVEC BERT (SENTIMENT)
────────────────────────────────────────────────────────────────────────────────

  """
  Objectif : classifier des avis en positif/négatif avec BERT fine-tuné
  Dataset  : IMDb, Amazon reviews, ou données propriétaires
  """

  from datasets import load_dataset
  from transformers import (AutoTokenizer, AutoModelForSequenceClassification,
                             TrainingArguments, Trainer)
  import numpy as np
  from sklearn.metrics import accuracy_score, f1_score

  dataset   = load_dataset('imdb')
  tokenizer = AutoTokenizer.from_pretrained('distilbert-base-uncased')

  def preprocess(batch):
      return tokenizer(batch['text'], truncation=True, padding='max_length',
                       max_length=256)

  dataset = dataset.map(preprocess, batched=True)
  dataset = dataset.rename_column('label', 'labels')
  dataset.set_format(type='torch', columns=['input_ids', 'attention_mask',
                                             'labels'])

  modele = AutoModelForSequenceClassification.from_pretrained(
      'distilbert-base-uncased', num_labels=2
  )

  def compute_metrics(eval_pred):
      logits, labels = eval_pred
      predictions = np.argmax(logits, axis=-1)
      return {
          'accuracy': accuracy_score(labels, predictions),
          'f1':       f1_score(labels, predictions, average='weighted')
      }

  args = TrainingArguments(
      output_dir='./sentiment_bert',
      evaluation_strategy='epoch',
      num_train_epochs=3,
      per_device_train_batch_size=32,
      per_device_eval_batch_size=64,
      learning_rate=2e-5,
      weight_decay=0.01,
      load_best_model_at_end=True,
      metric_for_best_model='f1'
  )

  trainer = Trainer(
      model=modele,
      args=args,
      train_dataset=dataset['train'],
      eval_dataset=dataset['test'],
      compute_metrics=compute_metrics
  )
  trainer.train()

  def predire_sentiment(texte):
      tokens = tokenizer(texte, return_tensors='pt', truncation=True,
                         max_length=256)
      with torch.no_grad():
          logits = modele(**tokens).logits
      classe = torch.argmax(logits).item()
      return 'Positif' if classe == 1 else 'Négatif'

  print(predire_sentiment("This film was absolutely amazing!"))
  # → Positif

────────────────────────────────────────────────────────────────────────────────
11.2  PROJET 2 : DÉTECTION D'ANOMALIES AVEC AUTOENCODEUR NUMPY
────────────────────────────────────────────────────────────────────────────────

  """
  Objectif : détecter les transactions frauduleuses (anomalies rares)
  Idée     : entraîner l'autoencodeur sur les transactions normales.
             Une transaction anormale aura une erreur de reconstruction élevée.
  """

  import numpy as np
  import pandas as pd
  from sklearn.preprocessing import StandardScaler

  scaler = StandardScaler()
  X_train_scaled = scaler.fit_transform(X_normal)
  X_test_scaled  = scaler.transform(X_test_all)

  n_features = X_train_scaled.shape[1]

  # Paramètres : encodeur [n_features→64→32→16] + décodeur [16→32→64→n_features]
  dims   = [n_features, 64, 32, 16, 32, 64, n_features]
  params = init_params(dims)

  # Activations : ReLU partout sauf dernière couche (linéaire)
  acts_ae   = [relu] * (len(dims)-2) + [lambda z: z]
  dacts_ae  = [relu_deriv] * (len(dims)-2) + [lambda z: np.ones_like(z)]
  nb_layers = len(dims) - 1

  optimizer = AdamOptimizer(lr=1e-3)

  for epoch in range(1, 101):
      idx = np.random.permutation(len(X_train_scaled))
      for start in range(0, len(X_train_scaled), 256):
          Xb = X_train_scaled[idx[start:start+256]]
          y_pred, cache = forward(Xb, params, acts_ae)
          loss  = mse_loss(y_pred, Xb)
          grads = backward(y_pred, Xb, params, cache, acts_ae, dacts_ae)
          params = optimizer.update(params, grads, nb_layers)
      if epoch % 10 == 0:
          X_recon_t = forward(X_train_scaled, params, acts_ae)[0]
          print(f"Epoch {epoch:3d} | MSE train: {mse_loss(X_recon_t, X_train_scaled):.6f}")

  # Erreur de reconstruction sur le set de test
  X_recon  = forward(X_test_scaled, params, acts_ae)[0]
  erreurs  = np.mean(np.square(X_test_scaled - X_recon), axis=1)

  # Seuil au percentile 95 des erreurs d'entraînement
  X_recon_train = forward(X_train_scaled, params, acts_ae)[0]
  erreurs_train = np.mean(np.square(X_train_scaled - X_recon_train), axis=1)
  seuil = np.percentile(erreurs_train, 95)

  anomalies = erreurs > seuil
  print(f"Anomalies détectées : {anomalies.sum()} / {len(anomalies)}")

────────────────────────────────────────────────────────────────────────────────
11.3  PROJET 3 : CNN POUR CLASSIFICATION D'IMAGES MÉDICALES
────────────────────────────────────────────────────────────────────────────────

  """
  Objectif : classifier des images radiologiques (normal vs pathologie)
  Approche : CNN NumPy from scratch sur images redimensionnées en 28x28
  """

  import numpy as np
  from PIL import Image
  import os

  IMG_SIZE   = 28
  NB_CLASSES = 2
  BATCH_SIZE = 32

  # Chargement des données
  X_train, y_train = load_image_dataset('data/train', (IMG_SIZE, IMG_SIZE))
  X_val,   y_val   = load_image_dataset('data/val',   (IMG_SIZE, IMG_SIZE))

  # Convertir RGB en niveaux de gris si nécessaire
  if X_train.ndim == 4 and X_train.shape[-1] == 3:
      X_train = X_train.mean(axis=-1, keepdims=True)
      X_val   = X_val.mean(axis=-1, keepdims=True)

  # Normalisation [0,1] → [-1,1]
  X_train = X_train * 2 - 1
  X_val   = X_val   * 2 - 1

  # One-hot encoding des labels
  def to_onehot(y, n_classes):
      return np.eye(n_classes)[y.astype(int)]

  y_train_oh = to_onehot(y_train, NB_CLASSES)
  y_val_oh   = to_onehot(y_val,   NB_CLASSES)

  # Initialisation CNN
  params = init_cnn_params(n_classes=NB_CLASSES)
  opt    = AdamOptimizer(lr=1e-3)
  best_val_acc = 0

  for epoch in range(1, 51):
      idx = np.random.permutation(len(X_train))
      for start in range(0, len(X_train), BATCH_SIZE):
          Xb  = X_train[idx[start:start+BATCH_SIZE]]
          Xb_aug = augment_batch(Xb)
          yb  = y_train_oh[idx[start:start+BATCH_SIZE]]
          # Propagation avant + loss + rétropropagation (voir section 5.3)
          out, cache = cnn_forward(Xb_aug, params)
          # ... (rétropropagation CNN complète non détaillée ici)

      # Évaluation
      out_val, _ = cnn_forward(X_val, params)
      y_pred_cls = out_val.argmax(axis=1)
      val_acc    = (y_pred_cls == y_val).mean()
      if val_acc > best_val_acc:
          best_val_acc = val_acc
          np.savez('best_cnn.npz', **params)
      if epoch % 10 == 0:
          print(f"Epoch {epoch:3d} | Val Acc: {val_acc:.4f} | Best: {best_val_acc:.4f}")

  # Chargement du meilleur modèle
  params = dict(np.load('best_cnn.npz'))

────────────────────────────────────────────────────────────────────────────────
11.4  RÉCAPITULATIF : CHOISIR SON ARCHITECTURE
────────────────────────────────────────────────────────────────────────────────

  PROBLÈME                          ARCHITECTURE RECOMMANDÉE
  ─────────────────────────────────────────────────────────────────────────────
  Données tabulaires, < 1M lignes   Scikit-learn : RF, XGBoost, SVR
  Données tabulaires, > 1M lignes   LightGBM, XGBoost avec early stopping
  Classification d'images           CNN NumPy (scratch) ou Transfer (PyTorch)
  Détection d'objets                YOLOv8, EfficientDet
  Séries temporelles courtes        LSTM NumPy, GRU NumPy, 1D-CNN
  Séries temporelles longues        Transformer (Temporal Fusion Transformer)
  Classification de texte           BERT / DistilBERT fine-tuné (HuggingFace)
  Génération de texte               GPT-2 fine-tuné ou LLama via LoRA
  Q&A sur documents privés          RAG (LLM + VectorDB)
  Génération d'images               Stable Diffusion (diffusers)
  Données synthétiques              WGAN-GP NumPy, StyleGAN3
  Détection d'anomalies             Autoencodeur NumPy, Isolation Forest
  Clustering                        K-Means, DBSCAN, HDBSCAN
  ─────────────────────────────────────────────────────────────────────────────

================================================================================
CONCLUSION — LA VOIE DU MAÎTRE EN ML/DL
================================================================================

Le Machine Learning et le Deep Learning ne sont pas des baguettes magiques.
Ils sont des outils. La valeur vient de la rigueur du praticien, pas du
modèle.

  PRINCIPE 1 — TOUJOURS COMMENCER PAR UN BASELINE SIMPLE
    Un modèle simple qui fonctionne vaut mieux qu'un modèle complexe mystérieux.

  PRINCIPE 2 — LES DONNÉES DOMINENT
    80% du travail est dans les données. Un bon dataset avec un modèle moyen
    surpasse un mauvais dataset avec le meilleur modèle.

  PRINCIPE 3 — COMPRENDRE AVANT D'OPTIMISER
    Avant de tuner, comprendre pourquoi le modèle se trompe.
    La matrice de confusion, les courbes de loss et SHAP sont vos alliés.

  PRINCIPE 4 — REPRODUIRE AVANT D'INNOVER
    Implémenter les architectures classiques soi-même avant d'utiliser
    les librairies. Comprendre les mécanismes fondamentaux.

  PRINCIPE 5 — DÉPLOYER OU CE N'EST PAS DU ML
    Un modèle non déployé n'a aucune valeur. Apprendre FastAPI, Docker,
    la surveillance de modèles en production.

  PRINCIPE 6 — L'IA ÉVOLUE VITE, LES FONDAMENTAUX NON
    Les architectures changent. Les mathématiques, la rigueur statistique,
    et la pensée algorithmique restent.

  "Un senior ML/DL ne sait pas tout. Il sait chercher, comprendre,
   adapter et valider rigoureusement. Et il sait quand ne PAS utiliser
   le Deep Learning."
                                          — GCI, Département Formation IA

================================================================================
     GCI — GYKHAMINE CONCEPT INVESTIGATION
     FIN DU COURS — ML & DEEP LEARNING EN PYTHON (NumPy Edition)
     © GCI — Usage interne — Formation & Intelligence Artificielle
================================================================================
```
