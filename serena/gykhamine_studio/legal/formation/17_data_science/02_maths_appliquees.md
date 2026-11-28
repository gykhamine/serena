```text
================================================================================
     GCI — GYKHAMINE CONCEPT INVESTIGATION
     COURS EXHAUSTIF : MATHÉMATIQUES APPLIQUÉES À LA DATA SCIENCE
     Statistiques · Séries Temporelles · Algèbre Linéaire · Optimisation
================================================================================
     Auteur : GCI — Département Formation & Intelligence Analytique
     Version : 2.0 — Édition Mathématique Complète
     Format : Bible Professionnelle
     Langue : Français
================================================================================

                               TABLE DES MATIÈRES

 PARTIE I   — STATISTIQUES ET PROBABILITÉS EN DATA SCIENCE
 PARTIE II  — ANALYSE DES SÉRIES TEMPORELLES
                 2.1 Par les Moindres Carrés Ordinaires (MCO)
                 2.2 Par le Lissage
 PARTIE III — RÉDUCTION DE MATRICE ET DÉCOMPOSITION
 PARTIE IV — ÉQUATIONS DIFFÉRENTIELLES EN DATA SCIENCE
 PARTIE V   — OPTIMISATION : EXTREMUM, GRADIENT ET HESSIEN

================================================================================
PARTIE I — STATISTIQUES ET PROBABILITÉS EN DATA SCIENCE
================================================================================

────────────────────────────────────────────────────────────────────────────────
1.1 POURQUOI LES STATISTIQUES SONT LE CŒUR DE LA DATA SCIENCE
────────────────────────────────────────────────────────────────────────────────

Un data scientist sans statistiques solides construit sur du sable.
Tout modèle, toute prédiction, toute décision repose sur des fondements
probabilistes et statistiques. Ignorer ces fondements, c'est produire des
résultats impossibles à interpréter, à défendre, et à fiabiliser.

VÉRITÉ FONDAMENTALE :
  "Les données ne parlent pas d'elles-mêmes. Elles murmurent. La statistique
   est l'art d'entendre ce murmure et de le traduire en certitude mesurée."

DISTINCTION ESSENTIELLE
  — Statistique descriptive : décrire ce qui s'est passé
  — Statistique inférentielle : généraliser à partir d'un échantillon
  — Probabilité              : modéliser l'incertitude future
  — Statistique bayésienne   : mettre à jour les croyances avec les preuves

────────────────────────────────────────────────────────────────────────────────
1.2 STATISTIQUES DESCRIPTIVES — SOCLE OPÉRATIONNEL
────────────────────────────────────────────────────────────────────────────────

MESURES DE TENDANCE CENTRALE

 [A] MOYENNE ARITHMÉTIQUE
     μ = (1/n) × Σ xi

     Usage     : variables symétriques sans outliers
     Piège     : sensible aux valeurs extrêmes
     Exemple   : salaire moyen faussé par un PDG à 10M€/an

 [B] MÉDIANE
     Valeur centrale qui divise la distribution en deux parties égales.

     Usage    : distributions asymétriques, revenus, temps de réponse
     Avantage : robuste aux outliers
     Règle    : si moyenne >> médiane → distribution étalée à droite (right-skewed)

 [C] MODE
     Valeur la plus fréquente.

     Usage     : variables catégorielles, distributions multimodales
     Exemple   : taille de chaussure la plus vendue

 RÈGLE PRATIQUE GCI :
 Toujours regarder la DISTRIBUTION avant de calculer une moyenne.
 Une moyenne sans distribution est une illusion de précision.
 → Tracer l'histogramme. Toujours.



                                                                               GCI_Maths_Appliquees_DataScience — page 1/19

MESURES DE DISPERSION

 [A] VARIANCE
     σ² = (1/n) × Σ (xi - μ)²

     Unité au carré → difficile à interpréter directement.
     Mais fondamentale pour l'algèbre linéaire et le ML.

 [B] ÉCART-TYPE
     σ = √σ²

     Même unité que la variable → interprétable directement.
     "Les ventes varient en moyenne de ±1 200€ autour de la moyenne."

 [C] COEFFICIENT DE VARIATION (CV)
     CV = (σ / μ) × 100

     Usage : comparer la dispersion entre variables d'unités différentes.
     CV < 15% → faible variabilité
     CV > 30% → forte variabilité, modèle plus difficile à ajuster

 [D] PERCENTILES ET QUARTILES
     P25 = Q1 (premier quartile)
     P50 = Q2 = Médiane
     P75 = Q3 (troisième quartile)
     IQR = Q3 - Q1 (écart interquartile)

     Détection des outliers par méthode IQR :
     Outlier si : x < Q1 - 1.5 × IQR ou x > Q3 + 1.5 × IQR

 [E] ASYMÉTRIE (SKEWNESS) ET APLATISSEMENT (KURTOSIS)

     Skewness > 0 : queue à droite (revenus, prix immobilier)
     Skewness < 0 : queue à gauche (notes d'étudiants bien préparés)
     Skewness = 0 : distribution symétrique

     Kurtosis > 3 (leptokurtique) : queues épaisses, événements extrêmes fréquents
     Kurtosis < 3 (platykurtique) : queues fines, peu de valeurs extrêmes
     Kurtosis = 3 : distribution normale (mésokurtique)

     Application data science :
     → Kurtosis élevé dans des données financières = risque de tail event
     → Orienter le choix du modèle (normal vs robust vs heavy-tail)

────────────────────────────────────────────────────────────────────────────────
1.3 PROBABILITÉS — MODÉLISER L'INCERTITUDE
────────────────────────────────────────────────────────────────────────────────

AXIOMES DE BASE

 P(A) ∈ [0, 1]
 P(Ω) = 1 (espace total)
 P(A ∪ B) = P(A) + P(B) - P(A ∩ B)

PROBABILITÉ CONDITIONNELLE
  P(A|B) = P(A ∩ B) / P(B)

 Lecture : "Probabilité que A se réalise, sachant que B est déjà réalisé."
 Exemple data science : P(churn | client_premium = True)

THÉORÈME DE BAYES — LA RÈGLE D'OR DU DATA SCIENTIST
  P(A|B) = [ P(B|A) × P(A) ] / P(B)

 — P(A)   : probabilité a priori (avant observation)
 — P(B|A) : vraisemblance (likelihood)
 — P(A|B) : probabilité a posteriori (après observation)
 — P(B)   : évidence (constante de normalisation)

 APPLICATION CONCRÈTE — DÉTECTION DE FRAUDE :
   P(fraude) = 0.01              ← rare (a priori)
   P(alerte | fraude) = 0.95     ← le modèle détecte bien
   P(alerte | non-fraude) = 0.10 ← faux positifs

   P(fraude | alerte) = (0.95 × 0.01) / [(0.95 × 0.01) + (0.10 × 0.99)]
                      = 0.0095 / 0.1090


                                                                             GCI_Maths_Appliquees_DataScience — page 2/19

                      ≈ 8.7%

   INTERPRÉTATION :
   Même avec un modèle à 95% de détection, une alerte n'a que 8.7% de
   chance d'être une vraie fraude si la fraude est rare.
   → Justifie l'importance du seuil de décision et du recall vs precision.

LES DISTRIBUTIONS DE PROBABILITÉ ESSENTIELLES

 [1] LOI NORMALE (GAUSSIENNE)
     f(x) = (1 / σ√2π) × exp(-(x-μ)²/2σ²)

     Paramètres : μ (moyenne), σ (écart-type)
     Usage data science :
       — Résidus d'une régression linéaire (hypothèse MCO)
       — Bruit dans les capteurs IoT
       — Scores standardisés
       — Base du théorème central limite

     Règle 68-95-99.7 :
       68% des valeurs se trouvent dans [μ - σ ; μ + σ]
       95% des valeurs se trouvent dans [μ - 2σ ; μ + 2σ]
       99.7% des valeurs se trouvent dans [μ - 3σ ; μ + 3σ]

 [2] LOI BINOMIALE
     P(X = k) = C(n,k) × p^k × (1-p)^(n-k)

     Paramètres : n (nombre d'essais), p (probabilité de succès)
     Usage data science :
       — Taux de clics (CTR) sur n impressions
       — Tests A/B (k conversions sur n visiteurs)
       — Contrôle qualité (k défauts sur n pièces)

 [3] LOI DE POISSON
     P(X = k) = (λ^k × e^(-λ)) / k!

     Paramètre : λ (nombre moyen d'événements par intervalle)
     Usage data science :
       — Nombre de requêtes serveur par seconde
       — Nombre de pannes machine par mois
       — Nombre d'emails reçus par heure

 [4] LOI EXPONENTIELLE
     f(x) = λ × e^(-λx)   pour x ≥ 0

     Usage data science :
       — Temps entre deux événements (inter-arrivées)
       — Durée de vie d'un composant
       — Temps de réponse d'un service web

 [5] LOI DE BERNOULLI
     P(X = 1) = p, P(X = 0) = 1 - p

     Cas particulier de la binomiale avec n = 1.
     Usage : classification binaire, conversion oui/non

 [6] LOI BETA
     Paramètres : α, β (forme)
     Usage :
       — Modéliser un taux ou une probabilité (valeur entre 0 et 1)
       — Prior conjugué dans les modèles bayésiens de classification
       — Tests A/B bayésiens : prior sur le taux de conversion

 [7] LOI GAMMA
     Usage :
       — Modéliser des durées ou des montants positifs
       — Généralisation de la loi exponentielle
       — Modélisation de la latence dans les systèmes distribués

────────────────────────────────────────────────────────────────────────────────
1.4 INFÉRENCE STATISTIQUE — GÉNÉRALISER À PARTIR DES DONNÉES
────────────────────────────────────────────────────────────────────────────────

THÉORÈME CENTRAL LIMITE (TCL)
  Quelle que soit la distribution d'une variable X, la moyenne d'un


                                                                             GCI_Maths_Appliquees_DataScience — page 3/19

 échantillon de taille n suffisamment grand suit approximativement
 une loi normale.

 X̄ ~ N(μ, σ²/n)

 Seuil pratique : n ≥ 30 (souvent suffisant)
 Importance capitale : justifie l'utilisation de tests paramétriques
 même sur des données non-normales.

TESTS D'HYPOTHÈSES

 STRUCTURE GÉNÉRALE :
   H0 : hypothèse nulle (statu quo, "pas d'effet")
   H1 : hypothèse alternative ("il y a un effet")

   p-value : probabilité d'obtenir un résultat aussi extrême si H0 est vraie
   → p < α (souvent 0.05) : on rejette H0
   → p ≥ α : on ne peut pas rejeter H0 (≠ prouver H0)

 ERREURS À DISTINGUER :
   Erreur de type I (α) : rejeter H0 alors qu'elle est vraie (faux positif)
   Erreur de type II (β) : ne pas rejeter H0 alors qu'elle est fausse (faux négatif)
   Puissance = 1 - β : capacité à détecter un vrai effet

 TESTS COURANTS ET LEURS USAGES DATA SCIENCE :

   t-test à un échantillon
     → Comparer une moyenne à une valeur de référence
     → Exemple : "Le temps de traitement moyen est-il < 2 secondes ?"

   t-test à deux échantillons indépendants
     → Comparer deux moyennes (groupes A vs B)
     → Exemple : "Les ventes du groupe test > groupe contrôle ?"

   t-test apparié (Paired t-test)
     → Mêmes sujets, deux conditions (avant/après)
     → Exemple : "Le modèle améliore-t-il le score après déploiement ?"

   ANOVA (Analysis of Variance)
     → Comparer plus de deux groupes simultanément
     → Exemple : "Les 4 régions ont-elles des ventes moyennes différentes ?"
     → Extension : ANOVA à deux facteurs pour interactions

   Chi-carré d'indépendance
     → Tester l'indépendance entre deux variables catégorielles
     → Exemple : "Le genre influence-t-il le choix du produit ?"

   Test de Kolmogorov-Smirnov
     → Comparer deux distributions empiriques
     → Usage : détecter le data drift (dérive de la distribution en prod)

   Mann-Whitney U (non-paramétrique)
     → Alternative au t-test si distribution non-normale et n petit
     → Robuste mais moins puissant

INTERVALLES DE CONFIANCE

 IC à (1-α)% pour μ :
 [X̄ - z_{α/2} × (σ/√n) ; X̄ + z_{α/2} × (σ/√n)]

 Pour α = 0.05 : z = 1.96
 Pour α = 0.01 : z = 2.576

 Interprétation correcte :
 "Si on répétait l'expérience 100 fois, l'IC contiendrait le vrai
 paramètre dans 95% des cas."
 (≠ "Il y a 95% de chances que μ soit dans cet intervalle")

 Application data science :
 — Intervalle de confiance sur les métriques d'un modèle
 — Borne de l'erreur de prédiction
 — Validation des résultats de tests A/B

────────────────────────────────────────────────────────────────────────────────
1.5 CORRÉLATION, RÉGRESSION ET CAUSALITÉ


                                                                            GCI_Maths_Appliquees_DataScience — page 4/19

────────────────────────────────────────────────────────────────────────────────

CORRÉLATION DE PEARSON
  r = Σ[(xi - x̄)(yi - ȳ)] / [√Σ(xi-x̄)² × √Σ(yi-ȳ)²]

 r ∈ [-1, 1]
 r = +1 : parfaite corrélation positive
 r = 0 : aucune corrélation linéaire
 r = -1 : parfaite corrélation négative

 Règle empirique :
 |r| < 0.3 → faible
 |r| ∈ [0.3, 0.7] → modérée
 |r| > 0.7 → forte

CORRÉLATION DE SPEARMAN
  Basée sur les rangs, robuste aux outliers et non-linéarités.
  Usage : données ordinales ou distributions non normales.

PIÈGE FONDAMENTAL :
  "Corrélation ≠ Causalité"
  Exemple classique : la corrélation entre ventes de glaces et noyades
  est forte. La cause commune est la chaleur estivale, pas les glaces.
  → Toujours chercher les variables confondantes (confounders).

RÉGRESSION LINÉAIRE SIMPLE
  Y = β0 + β1·X + ε

 β1 : variation de Y pour une augmentation unitaire de X
 β0 : valeur de Y quand X = 0 (ordonnée à l'origine)
 ε : terme d'erreur (résidu)

 R² (coefficient de détermination) :
 R² = 1 - [Σ(yi - ŷi)²] / [Σ(yi - ȳ)²]
 R² ∈ [0, 1] : proportion de variance de Y expliquée par X

RÉGRESSION LINÉAIRE MULTIPLE
  Y = β0 + β1·X1 + β2·X2 + ... + βp·Xp + ε

 → Estimée par les Moindres Carrés Ordinaires (voir Partie II)
 → R² ajusté : pénalise l'ajout de variables inutiles
 → VIF (Variance Inflation Factor) : détecter la multicolinéarité

================================================================================
PARTIE II — ANALYSE DES SÉRIES TEMPORELLES
================================================================================

────────────────────────────────────────────────────────────────────────────────
2.0 INTRODUCTION AUX SÉRIES TEMPORELLES
────────────────────────────────────────────────────────────────────────────────

UNE SÉRIE TEMPORELLE EST :
  Une suite d'observations ordonnées dans le temps :
  {y_t} = {y_1, y_2, ..., y_T} avec t = 1, 2, ..., T

 L'ordre temporel est fondamental. Contrairement aux données cross-sectionnelles,
 les observations ne sont PAS indépendantes — chaque valeur dépend
 (potentiellement) de ses valeurs passées.

DÉCOMPOSITION CLASSIQUE D'UNE SÉRIE :
  Yt = Tt + St + Ct + εt

 — Tt : tendance (trend) — évolution de long terme
 — St : saisonnalité — pattern régulier (annuel, mensuel, hebdomadaire)
 — Ct : cycle — fluctuation à long terme (cycles économiques)
 — εt : résidu / bruit (composante aléatoire)

 Modèle additif : Yt = Tt + St + εt (amplitudes constantes)
 Modèle multiplicatif : Yt = Tt × St × εt (amplitudes proportionnelles à Tt)

STATIONNARITÉ — CONCEPT CLEF

 Une série est stationnaire si :
 — E[Yt] = μ (moyenne constante dans le temps)
 — Var[Yt] = σ² (variance constante dans le temps)


                                                                            GCI_Maths_Appliquees_DataScience — page 5/19

 — Cov(Yt, Yt+k) dépend de k mais pas de t

 Test de stationnarité :
   Test ADF (Augmented Dickey-Fuller)
   H0 : la série est non-stationnaire (racine unitaire)
   Si p < 0.05 → rejeter H0 → série stationnaire

 Rendre une série stationnaire :
   — Différenciation : ΔYt = Yt - Yt-1
   — Transformation logarithmique : Zt = ln(Yt)
   — Différenciation saisonnière : ΔsYt = Yt - Yt-s

────────────────────────────────────────────────────────────────────────────────
2.1 ANALYSE PAR LES MOINDRES CARRÉS ORDINAIRES (MCO)
────────────────────────────────────────────────────────────────────────────────

PRINCIPE DES MOINDRES CARRÉS ORDINAIRES

 L'objectif est de trouver les coefficients β qui minimisent la somme des
 carrés des résidus (erreurs) entre les valeurs observées et ajustées :

 Minimiser : S(β) = Σ εt² = Σ (yt - ŷt)²   pour t = 1, ..., T

 En notation matricielle :
 S(β) = (Y - Xβ)ᵀ(Y - Xβ)

 SOLUTION ANALYTIQUE (estimateur OLS) :
 β̂ = (XᵀX)⁻¹ Xᵀ Y

 Conditions d'existence : (XᵀX) doit être inversible → pas de multicolinéarité parfaite.

HYPOTHÈSES DE GAUSS-MARKOV (pour que MCO soit BLUE)
  Best Linear Unbiased Estimator

 [H1] Linéarité      : E[yt] = Xtβ (le modèle est bien linéaire)
 [H2] Exogénéité     : E[εt | X] = 0 (résidus non corrélés aux régresseurs)
 [H3] Sphéricité     : Var[ε | X] = σ²I (homoscédasticité + absence d'autocorrélation)
 [H4] Rang plein     : rang(X) = p (pas de multicolinéarité parfaite)
 [H5] Normalité      : ε ~ N(0, σ²I) (pour l'inférence exacte)

 VIOLATION COURANTE EN SÉRIE TEMPORELLE : [H3]
 Les résidus sont souvent autocorrélés dans le temps → MCO reste non-biaisé
 mais perd son efficacité (les écarts-types sont mal estimés).

RÉGRESSION TEMPORELLE SIMPLE PAR MCO

 MODÈLE DE TENDANCE LINÉAIRE :
 yt = β0 + β1·t + εt

 Ici, le régresseur est le temps t = 1, 2, ..., T.

 Exemple : modéliser la croissance linéaire des ventes dans le temps.

 β̂1 > 0 → tendance haussière
 β̂1 < 0 → tendance baissière
 β̂1 ≈ 0 → pas de tendance linéaire claire

 MODÈLE DE TENDANCE POLYNOMIALE :
 yt = β0 + β1·t + β2·t² + εt

 Usage : capturer une accélération ou un ralentissement de la tendance.

MODÈLE MCO AVEC VARIABLES INDICATRICES (DUMMY) POUR LA SAISONNALITÉ

 Exemple avec données trimestrielles (4 saisons) :
 yt = β0 + β1·t + δ1·D1t + δ2·D2t + δ3·D3t + εt

 Dkt = 1 si t est dans le trimestre k, 0 sinon
 On omet une saison de référence (ici T4) pour éviter la multicolinéarité parfaite.

 δk : l'effet saisonnier du trimestre k par rapport à la référence T4.

 Après estimation, on peut extraire :
   — La tendance : β̂0 + β̂1·t
   — L'effet saisonnier : δ̂k


                                                                              GCI_Maths_Appliquees_DataScience — page 6/19

   — Le résidu désaisonnalisé : εt

MCO AVEC AUTOCORRÉLATION — CORRECTION

 En série temporelle, les résidus εt sont souvent corrélés :
 εt = ρ·εt-1 + ut (processus AR(1))

 Conséquence : les tests t et F deviennent invalides.

 TEST D'AUTOCORRÉLATION :
   Durbin-Watson : d ≈ 2 → pas d'autocorrélation
                  d < 2 → autocorrélation positive
                  d > 2 → autocorrélation négative

   Breusch-Godfrey : test général d'autocorrélation d'ordre q

 CORRECTIONS :
   — GLS (Generalized Least Squares) avec structure d'autocorrélation connue
   — FGLS (Feasible GLS) : estimer ρ d'abord, puis corriger
   — Newey-West : correction des écarts-types (HAC - Heteroskedasticity and
     Autocorrelation Consistent), sans modifier les coefficients

MCO APPLIQUÉ À LA RÉGRESSION AUTOREGRESSIVE

 Modèle AR(p) estimé par MCO :
 yt = φ1·yt-1 + φ2·yt-2 + ... + φp·yt-p + εt

 → OLS régresse yt sur ses propres valeurs passées
 → Choix de p : critère AIC / BIC (minimiser la pénalité)

 AIC = 2k - 2ln(L)
 BIC = k·ln(n) - 2ln(L)
 k = nombre de paramètres, L = vraisemblance maximale
 → Choisir le modèle qui minimise AIC ou BIC.

MODÈLE ARIMA PAR MCO ÉTENDU

 ARIMA(p, d, q) :
   — p : ordre autorégressif (termes AR)
   — d : ordre de différenciation (pour stationnariser)
   — q : ordre de moyenne mobile (termes MA)

 ÉTAPES :
 [1] Différencier d fois pour stationnariser (ADF)
 [2] Identifier p et q via ACF (autocorrélation) et PACF (autocorrélation partielle)
 [3] Estimer par MLE (équivalent MCO pour les composantes MA)
 [4] Valider les résidus (bruit blanc)
 [5] Prédire hors-échantillon

 SARIMA(p,d,q)(P,D,Q)s :
 Extension saisonnière avec paramètres supplémentaires (P, D, Q) et période s.
 Exemple : SARIMA(1,1,1)(1,1,1)12 pour données mensuelles avec saisonnalité annuelle.

VALIDATION DU MODÈLE MCO EN SÉRIES TEMPORELLES

 Validation hors-échantillon obligatoire :
 → Ne jamais utiliser les données futures pour entraîner le modèle
 → Utiliser un split temporel : 80% entraînement / 20% test (chronologique)
 → Jamais un split aléatoire (violerait la structure temporelle)

 Métriques d'évaluation :
   MAE = (1/T) × Σ |yt - ŷt|             (erreur absolue moyenne)
   RMSE = √[(1/T) × Σ (yt - ŷt)²]        (erreur quadratique moyenne)
   MAPE = (100/T) × Σ |yt - ŷt| / |yt|   (erreur absolue en %)

────────────────────────────────────────────────────────────────────────────────
2.2 ANALYSE PAR LE LISSAGE (SMOOTHING)
────────────────────────────────────────────────────────────────────────────────

PRINCIPE DU LISSAGE
  Éliminer le bruit d'une série temporelle pour révéler sa structure
  sous-jacente (tendance, saisonnalité) sans poser d'hypothèses fortes
  sur le processus générateur des données.

 Philosophie : "moins de paramètres, plus de robustesse."


                                                                              GCI_Maths_Appliquees_DataScience — page 7/19

 Adapté aux prévisions opérationnelles à court terme.

LISSAGE PAR MOYENNE MOBILE (Moving Average)

 MOYENNE MOBILE SIMPLE (MMS) d'ordre k :
 MAt = (1/k) × Σ yt-i pour i = 0, ..., k-1

 Ou centrée sur une fenêtre symétrique :
 MAt = (1/(2k+1)) × Σ yt+i pour i = -k, ..., k

 — k petit : réactif aux changements, bruit résiduel élevé
 — k grand : lisse mais réagit lentement aux ruptures

 Usage data science :
 — Détecter la tendance dans une série bruyante
 — Visualisation et communication
 — Prétraitement avant modélisation

 MOYENNE MOBILE PONDÉRÉE :
 MApond_t = Σ wi × yt-i avec Σwi = 1

 → Donner plus de poids aux observations récentes

LISSAGE EXPONENTIEL SIMPLE (LES)

 Ŷt+1 = α·yt + (1-α)·Ŷt

 Ou de façon équivalente :
 Ŷt+1 = Ŷt + α·(yt - Ŷt) = Ŷt + α·et

 α ∈ (0, 1) : paramètre de lissage
 — α proche de 1 : forte réactivité, peu de lissage
 — α proche de 0 : lissage fort, série très amortie

 Développement infini :
 Ŷt+1 = α·yt + α(1-α)·yt-1 + α(1-α)²·yt-2 + ...

 → Toutes les valeurs passées contribuent, avec un poids décroissant
   exponentiellement vers le passé.

 Usage : séries sans tendance ni saisonnalité marquées.
 Optimisation de α : minimiser la SSE = Σ(yt - Ŷt)²

LISSAGE EXPONENTIEL DOUBLE — MÉTHODE DE HOLT

 Pour les séries avec une tendance linéaire mais sans saisonnalité.

 Niveau : Lt = α·yt + (1-α)·(Lt-1 + bt-1)
 Tendance: bt = β·(Lt - Lt-1) + (1-β)·bt-1

 Prévision à h pas :
 Ŷt+h = Lt + h·bt

 α ∈ (0,1) : paramètre de lissage du niveau
 β ∈ (0,1) : paramètre de lissage de la tendance

 → Deux équations permettent de séparer et extrapoler le niveau et la pente.

LISSAGE EXPONENTIEL TRIPLE — MÉTHODE DE HOLT-WINTERS

 Pour les séries avec tendance ET saisonnalité.

 VERSION ADDITIVE (amplitudes saisonnières constantes) :
   Niveau : Lt = α·(yt - St-s) + (1-α)·(Lt-1 + bt-1)
   Tendance: bt = β·(Lt - Lt-1) + (1-β)·bt-1
   Saison : St = γ·(yt - Lt) + (1-γ)·St-s

   Prévision : Ŷt+h = Lt + h·bt + St-s+h

 VERSION MULTIPLICATIVE (amplitudes saisonnières proportionnelles au niveau) :
   Niveau : Lt = α·(yt / St-s) + (1-α)·(Lt-1 + bt-1)
   Tendance: bt = β·(Lt - Lt-1) + (1-β)·bt-1
   Saison : St = γ·(yt / Lt) + (1-γ)·St-s

   Prévision : Ŷt+h = (Lt + h·bt) × St-s+h


                                                                           GCI_Maths_Appliquees_DataScience — page 8/19

 s = période saisonnière (s=12 pour mensuel, s=4 pour trimestriel)
 α, β, γ : optimisés par minimisation de la MSE ou MLE

 AVANTAGE DE HOLT-WINTERS :
 — Simple à implémenter et à interpréter
 — Très efficace pour des prévisions à court et moyen terme
 — Adaptatif : se recalibrer au fil des nouvelles données

LISSAGE PAR NOYAU (KERNEL SMOOTHING)

 Ŷ(x) = Σ K[(x - xi)/h] × yi / Σ K[(x - xi)/h]

 K(·) : fonction noyau (Gaussienne, Epanechnikov, etc.)
 h    : bande passante (bandwidth) — contrôle le degré de lissage

 — Noyau Gaussien : K(u) = (1/√2π) × exp(-u²/2)
 — Epanechnikov : K(u) = (3/4)(1-u²) pour |u| ≤ 1

 Choix de h :
 — h petit → sous-lissage (modèle complexe, overfit)
 — h grand → sur-lissage (modèle trop simple, underfit)
 — Optimal via cross-validation (leave-one-out)

LISSAGE LOESS (Locally Weighted Scatterplot Smoothing)

 Ajustement local de polynômes pondérés par la distance.
 À chaque point x0, on ajuste une régression polynomiale locale
 en pondérant les observations voisines par une fonction noyau.

 Avantages :
 — Capte les non-linéarités locales
 — Robuste aux outliers (version robust LOESS)
 — Aucune hypothèse sur la forme globale de la courbe

 Paramètre : span (α) = fraction des données utilisées localement
 — span proche de 0 : très local, réactif, bruyant
 — span proche de 1 : très global, lisse, proche d'une régression globale

 Application data science :
 — Décomposition STL (Seasonal and Trend decomposition using Loess)
 — Visualisation de tendances dans les dashboards analytiques

COMPARAISON MCO VS LISSAGE

 CRITÈRE              MCO                      LISSAGE
 ─────────────────────────────────────────────────────────────
 Hypothèses           Nombreuses (Gauss-Markov) Peu ou aucune
 Interprétabilité     Forte (coefficients)      Faible (courbe lissée)
 Inférence formelle   Oui (tests, IC)           Limitée
 Prévision            Oui (extrapolation)       Court terme principalement
 Réactivité           Fixe (re-estimer)         Adaptative (exponentiel)
 Données requises     Minimum 30-50 obs.        Fonctionne avec peu de données
 Gestion saisonnalité Variables dummy / SARIMA Holt-Winters directement

================================================================================
PARTIE III — RÉDUCTION DE MATRICE ET DÉCOMPOSITION
================================================================================

────────────────────────────────────────────────────────────────────────────────
3.1 POURQUOI RÉDUIRE LA DIMENSIONNALITÉ
────────────────────────────────────────────────────────────────────────────────

MALÉDICTION DE LA DIMENSIONNALITÉ (CURSE OF DIMENSIONALITY)
  Plus le nombre de dimensions p augmente, plus l'espace devient vide.
  La densité des données décroît exponentiellement.
  Les distances perdent leur sens (tout devient équidistant).
  Les modèles surapprentissent facilement.

 Règle empirique : n >> p (besoin de beaucoup plus d'observations que de variables)
 → Quand p est grand (images, texte, génomique) → réduction obligatoire.

OBJECTIFS DE LA RÉDUCTION DIMENSIONNELLE
  — Compresser l'information sans perte significative
  — Visualiser des données en haute dimension (→ 2D/3D)


                                                                            GCI_Maths_Appliquees_DataScience — page 9/19

 — Accélérer l'entraînement des modèles
 — Réduire le bruit dans les données
 — Traiter la multicolinéarité avant MCO ou régression

────────────────────────────────────────────────────────────────────────────────
3.2 ALGÈBRE LINÉAIRE — FONDATIONS
────────────────────────────────────────────────────────────────────────────────

VALEURS PROPRES ET VECTEURS PROPRES

 Définition :
 Pour une matrice carrée A de taille n×n :
 A·v = λ·v

 v : vecteur propre (direction invariante par transformation)
 λ : valeur propre correspondante (facteur d'étirement)

 Calcul :
 det(A - λI) = 0 ← équation caractéristique
 → Résoudre pour λ → trouver les p valeurs propres
 → Pour chaque λ, résoudre (A - λI)v = 0 → trouver les vecteurs propres

 Propriétés importantes :
 — Trace(A) = Σ λi (somme des valeurs propres = trace de la matrice)
 — det(A) = Π λi (produit des valeurs propres = déterminant)
 — Si tous les λi > 0 → matrice définie positive (important pour Hessien)
 — Les vecteurs propres d'une matrice symétrique sont orthogonaux

DÉCOMPOSITION SPECTRALE (EIGEN DECOMPOSITION)
  Pour une matrice symétrique A (ex: matrice de covariance) :
  A = Q Λ Qᵀ

 Q : matrice des vecteurs propres (colonnes orthonormées)
 Λ : matrice diagonale des valeurs propres (λ1 ≥ λ2 ≥ ... ≥ λn)

 Usage data science :
 — Fondation de PCA
 — Analyse spectrale des graphes
 — Systèmes de recommandation

────────────────────────────────────────────────────────────────────────────────
3.3 ANALYSE EN COMPOSANTES PRINCIPALES (ACP / PCA)
────────────────────────────────────────────────────────────────────────────────

INTUITION
  PCA cherche de nouvelles axes de représentation (composantes principales)
  qui maximisent la variance expliquée, et qui sont orthogonaux entre eux.
  → Projeter les données sur un sous-espace de dimension k << p.

ALGORITHME PCA (ÉTAPE PAR ÉTAPE)

 [1] CENTRER LES DONNÉES
     X_centered = X - mean(X) (colonne par colonne)
     (et standardiser si les variables ont des unités différentes)

 [2] CALCULER LA MATRICE DE COVARIANCE
     C = (1/(n-1)) × Xᵀ·X de taille p × p

 [3] DÉCOMPOSITION SPECTRALE DE C
     C = V · Λ · Vᵀ

     V : matrice des vecteurs propres (composantes principales)
     Λ : valeurs propres λ1 ≥ λ2 ≥ ... ≥ λp

 [4] CHOISIR k COMPOSANTES
     Critère de variance expliquée :
     % var. expliquée par k composantes = Σ(λ1...λk) / Σ(λ1...λp)
     → Choisir k tel que 80-95% de la variance est conservée

     Scree plot : graphique des λi triées → chercher le "coude"

 [5] PROJETER LES DONNÉES
     Z = X_centered · V_k    (n × k)

     Z est le dataset réduit dans le nouvel espace des composantes.


                                                                              GCI_Maths_Appliquees_DataScience — page 10/19

VARIANCE EXPLIQUÉE ET INTERPRÉTATION

 Composante principale 1 (PC1) :
 → Capture la direction de variance maximale dans l'espace original

 Composante principale 2 (PC2) :
 → Orthogonale à PC1, capture la direction de variance maximale résiduelle

 "Loadings" (charges) : coefficients des vecteurs propres
 → Indiquent comment chaque variable originale contribue à chaque CP
 → Permettent une interprétation métier des composantes

LIMITATIONS ET PRÉCAUTIONS
  — PCA est linéaire → ne capture pas les structures non-linéaires
  — Les composantes perdent l'interprétabilité des variables originales
  — Sensible à l'échelle → standardiser impérativement avant PCA
  — Inadapté si les variables sont catégorielles (→ MCA à la place)

APPLICATION PRATIQUE — PIPELINE ML
  from sklearn.preprocessing import StandardScaler
  from sklearn.decomposition import PCA

 scaler = StandardScaler()
 X_scaled = scaler.fit_transform(X_train)

 pca = PCA(n_components=0.95) # conserver 95% de variance
 X_pca = pca.fit_transform(X_scaled)
 # pca.explained_variance_ratio_ → part de variance par composante

────────────────────────────────────────────────────────────────────────────────
3.4 DÉCOMPOSITION EN VALEURS SINGULIÈRES (SVD)
────────────────────────────────────────────────────────────────────────────────

DÉFINITION
  Toute matrice rectangulaire A de taille m × n peut s'écrire :
  A = U · Σ · Vᵀ

 U : matrice m × m des vecteurs singuliers gauches (colonnes orthonormées)
 Σ : matrice m × n diagonale des valeurs singulières σ1 ≥ σ2 ≥ ... ≥ 0
 Vᵀ : matrice n × n des vecteurs singuliers droits (lignes orthonormées)

RELATION AVEC PCA
  Si A est la matrice de données centrée :
  — Les vecteurs propres de AᵀA = colonnes de V (composantes de PCA)
  — Les valeurs propres de AᵀA = σi² (carrés des valeurs singulières)
  → SVD est l'algorithme numérique de référence pour calculer PCA

APPROXIMATION DE RANG RÉDUIT
  On tronque en ne gardant que les k plus grandes valeurs singulières :
  A ≈ Uk · Σk · Vkᵀ

 C'est la meilleure approximation de rang k de A au sens de Frobenius.
 → Compression d'images
 → Filtrage de bruit
 → Systèmes de recommandation (matrix factorization)

APPLICATIONS DATA SCIENCE

 [A] SYSTÈMES DE RECOMMANDATION (Collaborative Filtering)
     Matrice d'interactions utilisateur × produit :
     R ≈ U · Σ · Vᵀ
     → Prédire les valeurs manquantes (notes non données)
     → Netflix Prize : SVD tronquée a été la clé du modèle gagnant

 [B] NLP — ANALYSE SÉMANTIQUE LATENTE (LSA)
     Matrice termes × documents → SVD → réduction
     → Capturer des similarités sémantiques cachées entre documents

 [C] COMPRESSION D'IMAGES
     Image en niveaux de gris = matrice de pixels A (m × n)
     → Garder k = 20 valeurs singulières sur 500
     → Compression ≈ 96%, qualité visuelle préservée

 [D] DÉTECTION D'ANOMALIES


                                                                             GCI_Maths_Appliquees_DataScience — page 11/19

     → Reconstruire A avec SVD tronquée
     → Erreur de reconstruction élevée → observation anormale

────────────────────────────────────────────────────────────────────────────────
3.5 AUTRES MÉTHODES DE RÉDUCTION
────────────────────────────────────────────────────────────────────────────────

t-SNE (t-Distributed Stochastic Neighbor Embedding)
  — Non-linéaire, préserve les structures locales
  — Idéal pour la visualisation 2D/3D
  — Non déterministe (résultats varient d'une exécution à l'autre)
  — Paramètre clé : perplexité (5-50 en pratique)
  — ATTENTION : t-SNE n'est pas fait pour la prédiction, seulement la visualisation

UMAP (Uniform Manifold Approximation and Projection)
  — Plus rapide que t-SNE
  — Préserve mieux la structure globale
  — Peut être utilisé pour réduction et visualisation
  — Paramètres : n_neighbors, min_dist

NMF (Non-negative Matrix Factorization)
  — A ≈ W · H avec W ≥ 0, H ≥ 0
  — Parties additives → meilleure interprétabilité
  — Usage : analyse de topics (NLP), séparation de sources audio

================================================================================
PARTIE IV — ÉQUATIONS DIFFÉRENTIELLES EN DATA SCIENCE
================================================================================

────────────────────────────────────────────────────────────────────────────────
4.1 POURQUOI LES ÉQUATIONS DIFFÉRENTIELLES EN DATA SCIENCE
────────────────────────────────────────────────────────────────────────────────

Les équations différentielles (ED) modélisent des systèmes dynamiques :
phénomènes dont l'état évolue continuellement dans le temps ou l'espace
selon des lois de variation. En data science, elles permettent :

 — D'injecter de la connaissance physique dans les modèles (Physics-Informed ML)
 — De modéliser la diffusion d'informations (épidémies, réseaux sociaux)
 — De décrire les dynamiques derrière les séries temporelles
 — De comprendre l'algorithme de descente de gradient (ED continue)
 — De résoudre des problèmes d'optimisation en temps continu

────────────────────────────────────────────────────────────────────────────────
4.2 ÉQUATIONS DIFFÉRENTIELLES ORDINAIRES (EDO)
────────────────────────────────────────────────────────────────────────────────

DÉFINITION
  Une EDO d'ordre n exprime une relation entre une fonction f(t)
  et ses dérivées jusqu'à l'ordre n :

 F(t, y, y', y'', ..., y^(n)) = 0

 Où y = y(t) est la fonction inconnue.

EDO D'ORDRE 1 — FORME CANONIQUE
  dy/dt = f(t, y)

 — Linéaire : f(t, y) = a(t)·y + b(t)
 — Non-linéaire : f(t, y) est une fonction non-linéaire de y

 Solution générale : y(t) = y_particulière + y_homogène + C (constante d'intégration)
 → Condition initiale y(t0) = y0 pour déterminer C

EXEMPLES FONDAMENTAUX

 [A] CROISSANCE EXPONENTIELLE / DÉCROISSANCE
     dy/dt = k·y
     Solution : y(t) = y0 · e^(kt)

     k > 0 : croissance (population bactérienne, intérêts composés)
     k < 0 : décroissance (désintégration radioactive, amortissement)

     Application data science :
     — Modéliser la décroissance de la valeur d'un actif


                                                                            GCI_Maths_Appliquees_DataScience — page 12/19

     — Modéliser la diffusion initiale d'un virus ou d'un produit viral

 [B] MODÈLE LOGISTIQUE (CROISSANCE LIMITÉE)
     dy/dt = k·y·(1 - y/K)

     K : capacité de charge (population maximale)
     Solution : y(t) = K / [1 + ((K - y0)/y0) · e^(-kt)]

     Application data science :
     — Adoption de produits technologiques (courbe en S)
     — Modèles épidémiologiques (fraction de population infectée)
     — Fonction sigmoïde en ML = cas particulier (K=1, y0=0.5)

 [C] MODÈLE SIR ÉPIDÉMIOLOGIQUE
     dS/dt = -β·S·I
     dI/dt = β·S·I - γ·I
     dR/dt = γ·I

     S : susceptibles, I : infectés, R : rétablis
     β : taux de transmission, γ : taux de guérison
     R0 = β/γ : nombre de reproduction de base

     Application data science :
     — Modélisation COVID-19 (prévisions hospitalières)
     — Propagation virale sur les réseaux sociaux
     — Diffusion de l'information / rumeurs

 [D] OSCILLATEUR HARMONIQUE AMORTI
     d²y/dt² + 2ζω₀·dy/dt + ω₀²·y = 0

     ζ : coefficient d'amortissement
     ω₀ : fréquence propre

     Application data science :
     — Modéliser les cycles économiques (boom/bust)
     — Analyse vibratoire dans la maintenance prédictive
     — Modélisation de la réponse de systèmes de contrôle

────────────────────────────────────────────────────────────────────────────────
4.3 ÉQUATIONS DIFFÉRENTIELLES ET DESCENTE DE GRADIENT
────────────────────────────────────────────────────────────────────────────────

GRADIENT FLOW — L'EDO DERRIÈRE L'OPTIMISATION
  La descente de gradient à pas infinitésimal s'écrit comme une EDO :

 dθ/dt = -∇L(θ)

 θ(t) : paramètres du modèle à l'instant t
 L(θ) : fonction de perte

 → Le paramètre évolue continuellement dans la direction opposée au gradient.
 → La solution θ(t) converge vers un minimum local (si L est convexe : minimum global).

 Version discrète (descente de gradient usuelle) :
 θ_{k+1} = θ_k - η · ∇L(θ_k)
 est une approximation d'Euler de l'EDO :
 θ_{k+1} ≈ θ_k + Δt · (-∇L(θ_k)) avec η = Δt

 Importance : comprendre le gradient flow permet d'analyser la convergence,
 la stabilité, et le choix du pas η (learning rate).

NEURAL ODE — LES RÉSEAUX DE NEURONES COMME EDO
  Concept moderne (Chen et al., 2018) :
  Paramétrer la dérivée d'un état caché par un réseau de neurones :

 dh(t)/dt = f_θ(h(t), t)

 Avec condition initiale h(t0) = x (entrée du réseau).
 La sortie est h(T) = solveur_EDO(f_θ, x, t0→T).

 Avantages :
 — Profondeur continue → mémoire constante
 — Naturellement adapté aux séries temporelles irrégulières
 — Interpolation entre observations non uniformément espacées



                                                                              GCI_Maths_Appliquees_DataScience — page 13/19

────────────────────────────────────────────────────────────────────────────────
4.4 RÉSOLUTION NUMÉRIQUE DES EDO
────────────────────────────────────────────────────────────────────────────────

Quand la solution analytique n'existe pas → résolution numérique.

MÉTHODE D'EULER (ordre 1)
  y_{n+1} = y_n + h · f(t_n, y_n)

 h : pas de temps
 Simple mais imprécis pour les systèmes raides (stiff ODEs).

MÉTHODE DE RUNGE-KUTTA D'ORDRE 4 (RK4)
  k1 = h · f(t_n, y_n)
  k2 = h · f(t_n + h/2, y_n + k1/2)
  k3 = h · f(t_n + h/2, y_n + k2/2)
  k4 = h · f(t_n + h, y_n + k3)
  y_{n+1} = y_n + (k1 + 2k2 + 2k3 + k4) / 6

 Précision d'ordre 4 → erreur locale en O(h⁵).
 Standard de facto pour les EDO non raides.

IMPLÉMENTATION PYTHON
  from scipy.integrate import solve_ivp

 def model(t, y, k):
     return -k * y

 sol = solve_ivp(model, t_span=[0, 10], y0=[1.0], args=(0.5,),
                 method='RK45', dense_output=True)

================================================================================
PARTIE V — OPTIMISATION : EXTREMUM, GRADIENT ET HESSIEN
================================================================================

────────────────────────────────────────────────────────────────────────────────
5.1 FONDEMENTS DE L'OPTIMISATION EN DATA SCIENCE
────────────────────────────────────────────────────────────────────────────────

DÉFINITION DU PROBLÈME D'OPTIMISATION
  Trouver θ* tel que :
  θ* = argmin_{θ ∈ Θ} L(θ)

 L(θ) : fonction objectif (loss function, fonction de perte)
 Θ     : espace des paramètres

 Tout entraînement de modèle ML = résolution d'un problème d'optimisation.
 — Régression linéaire : minimiser Σ(yi - ŷi)²
 — Réseau de neurones : minimiser l'entropie croisée
 — SVM : maximiser la marge de séparation

CONVEXITÉ — LE CONCEPT QUI CHANGE TOUT

 Fonction convexe :
 f[λx + (1-λ)y] ≤ λf(x) + (1-λ)f(y)     pour tout λ ∈ [0,1]

 → Un minimum local d'une fonction convexe est le minimum global.
 → L'optimisation est "facile" sur une fonction convexe.

 Non-convexe (réseaux de neurones) :
 → Minima locaux multiples
 → Selles (saddle points) nombreuses
 → Convergence vers un minimum local, pas nécessairement global

 Heureusement : en pratique, les minima locaux des grands réseaux
 de neurones ont souvent une valeur très proche du minimum global
 (résultat empirique et théorique récent).

────────────────────────────────────────────────────────────────────────────────
5.2 CONDITIONS D'EXTREMUM
────────────────────────────────────────────────────────────────────────────────

EXTREMUM EN UNE VARIABLE (rappel)

 Condition nécessaire du premier ordre (CNO) :


                                                                             GCI_Maths_Appliquees_DataScience — page 14/19

 f'(x*) = 0   ← point critique (stationnaire)

 Condition suffisante du second ordre (CSO) :
 f''(x*) > 0 → minimum local
 f''(x*) < 0 → maximum local
 f''(x*) = 0 → test insuffisant (inflexion possible)

EXTREMUM EN PLUSIEURS VARIABLES

 Condition nécessaire du premier ordre :
 ∇f(x*) = 0 ← gradient nul (point critique)

 C'est-à-dire : ∂f/∂x1 = 0,   ∂f/∂x2 = 0,   ...   ∂f/∂xn = 0

 Condition suffisante du second ordre : étude du Hessien (voir 5.4)

EXTREMUM SOUS CONTRAINTE — MULTIPLICATEURS DE LAGRANGE

 Problème : minimiser f(x) sous contrainte g(x) = 0

 Lagrangien : L(x, λ) = f(x) + λ · g(x)

 Conditions de premier ordre (KKT simplifiées) :
 ∇_x L = 0 → ∇f(x*) + λ · ∇g(x*) = 0
 ∂L/∂λ = 0 → g(x*) = 0

 INTERPRÉTATION :
 λ est le "prix" de la contrainte (combien de valeur on gagnerait
 à relâcher la contrainte d'une unité).

 Application data science :
 — Support Vector Machine : maximiser la marge sous contrainte de classification
 — Régression Ridge : minimiser MSE + λ·||β||² (régularisation)
 — Allocation de portefeuille : maximiser rendement sous contrainte de risque

────────────────────────────────────────────────────────────────────────────────
5.3 LE GRADIENT — DIRECTION DE L'OPTIMISATION
────────────────────────────────────────────────────────────────────────────────

DÉFINITION
  Le gradient d'une fonction scalaire f : ℝⁿ → ℝ est le vecteur des
  dérivées partielles :

 ∇f(x) = [∂f/∂x1, ∂f/∂x2, ..., ∂f/∂xn]ᵀ

 — Le gradient pointe dans la direction de la plus forte montée de f.
 — Son opposé (-∇f) pointe dans la direction de la plus forte descente.
 — Sa norme ||∇f(x)|| mesure la "pente" de f en x.
 — Au minimum (ou maximum) : ∇f(x*) = 0

EXEMPLE — GRADIENT DE LA MSE EN RÉGRESSION LINÉAIRE
  L(β) = (1/n) × ||Y - Xβ||²
       = (1/n) × (Y - Xβ)ᵀ(Y - Xβ)

 ∇_β L(β) = (-2/n) × Xᵀ(Y - Xβ)

 En posant ∇_β L = 0 :
 Xᵀ(Y - Xβ) = 0
 XᵀXβ = XᵀY
 β̂ = (XᵀX)⁻¹XᵀY ← estimateur MCO

DESCENTE DE GRADIENT

 Algorithme itératif pour minimiser L(θ) :
 θ_{k+1} = θ_k - η · ∇L(θ_k)

 η (learning rate / pas) : hyperparamètre critique
 — η trop grand → oscillations, divergence
 — η trop petit → convergence très lente
 — η optimal → convergence stable et rapide

VARIANTES DE LA DESCENTE DE GRADIENT

 [A] GRADIENT BATCH (GD)
     θ_{k+1} = θ_k - η · (1/n) Σᵢ ∇L(θ_k ; xi, yi)


                                                                            GCI_Maths_Appliquees_DataScience — page 15/19

       → Utilise tout le dataset à chaque itération
       → Précis mais lent pour n grand

 [B] GRADIENT STOCHASTIQUE (SGD)
     θ_{k+1} = θ_k - η · ∇L(θ_k ; xi, yi)
     → Une seule observation par mise à jour
     → Rapide, bruyant, bonne généralisation
     → Bruit = "régularisation implicite"

 [C] MINI-BATCH GRADIENT DESCENT
     θ_{k+1} = θ_k - η · (1/|B|) Σ_{i∈B} ∇L(θ_k ; xi, yi)
     → Compromis : batch de taille B (32, 64, 128...)
     → Standard en deep learning

 [D] ADAM (Adaptive Moment Estimation)
     mt = β1·mt-1 + (1-β1)·gt    ← moyenne mobile du gradient
     vt = β2·vt-1 + (1-β2)·gt² ← moyenne mobile du carré du gradient
     m̂t = mt/(1-β1^t)            ← correction du biais
     v̂t = vt/(1-β2^t)
     θ_{t+1} = θt - η · m̂t / (√v̂t + ε)

       β1 = 0.9, β2 = 0.999, ε = 1e-8 (valeurs par défaut)
       → Adapte le learning rate par dimension
       → Converge rapidement → standard en deep learning

 [E] RMSProp, Adagrad, AdamW
     — Adagrad : accumule les carrés des gradients → décroissance du LR
     — RMSProp : version avec fenêtre glissante (corrige la décroissance)
     — AdamW    : Adam + weight decay décorrélé (meilleure généralisation)

────────────────────────────────────────────────────────────────────────────────
5.4 LA MATRICE HESSIENNE — COURBURE ET SECOND ORDRE
────────────────────────────────────────────────────────────────────────────────

DÉFINITION
  Le Hessien d'une fonction f : ℝⁿ → ℝ est la matrice des dérivées
  partielles du second ordre :

       ┌ ∂²f/∂x1²      ∂²f/∂x1∂x2 ... ∂²f/∂x1∂xn ┐
 H =   │ ∂²f/∂x2∂x1   ∂²f/∂x2²    ... ∂²f/∂x2∂xn │
       │ ...            ...          ... ...           │
       └ ∂²f/∂xn∂x1   ...          ... ∂²f/∂xn²    ┘

 Si f est C² (deux fois continûment différentiable) → H est symétrique :
 ∂²f/∂xi∂xj = ∂²f/∂xj∂xi (théorème de Schwarz)

INTERPRÉTATION GÉOMÉTRIQUE
  — H mesure la courbure de la fonction f en un point
  — Valeur propre positive → courbure concave vers le haut (cuvette)
  — Valeur propre négative → courbure concave vers le bas (colline)
  — Valeur propre nulle    → direction plate (selle possible)

CONDITIONS DU SECOND ORDRE EN n DIMENSIONS

 En un point critique x* (où ∇f(x*) = 0) :

 H(x*) définie POSITIVE (toutes valeurs propres > 0)
 → x* est un minimum local

 H(x*) définie NÉGATIVE (toutes valeurs propres < 0)
 → x* est un maximum local

 H(x*) INDÉFINIE (valeurs propres de signes mixtes)
 → x* est un point de selle (saddle point)
 → Ce n'est ni un minimum ni un maximum

 H(x*) semi-définie (au moins une valeur propre = 0)
 → Test inconclus → analyse d'ordre supérieur nécessaire

EXEMPLE — HESSIEN DE LA MSE
  L(β) = (1/n)||Y - Xβ||²

 ∇_β L = (-2/n)Xᵀ(Y - Xβ)
 H_β L = (2/n)XᵀX



                                                                             GCI_Maths_Appliquees_DataScience — page 16/19

 XᵀX est une matrice de Gram → toujours semi-définie positive.
 Si X est de rang plein → XᵀX définie positive → L est strictement convexe
 → Le minimum global est unique et c'est l'estimateur MCO.

DÉTERMINANT ET CRITÈRE DE SYLVESTER (cas 2D)
  Pour f(x, y) en un point critique (x*, y*) :

 H = [fxx   fxy]
     [fyx   fyy]

 D = det(H) = fxx·fyy - (fxy)²

 Si D > 0 et fxx > 0 → minimum local
 Si D > 0 et fxx < 0 → maximum local
 Si D < 0             → point de selle
 Si D = 0             → test inconclus

────────────────────────────────────────────────────────────────────────────────
5.5 MÉTHODE DE NEWTON — OPTIMISATION DU SECOND ORDRE
────────────────────────────────────────────────────────────────────────────────

PRINCIPE
  Utiliser le gradient ET le Hessien pour converger plus rapidement :

 θ_{k+1} = θ_k - H(θ_k)⁻¹ · ∇L(θ_k)

 INTERPRÉTATION :
 On approche L(θ) par une parabole (développement de Taylor d'ordre 2) :
 L(θ) ≈ L(θ_k) + ∇L(θ_k)ᵀ(θ-θ_k) + (1/2)(θ-θ_k)ᵀH(θ_k)(θ-θ_k)

 En minimisant cette approximation quadratique :
 → θ* = θ_k - H(θ_k)⁻¹∇L(θ_k)

AVANTAGES ET INCONVÉNIENTS

 AVANTAGES :
 — Convergence quadratique (très rapide près du minimum)
 — Pas de choix de learning rate
 — Prend en compte la courbure → pas "trop grands" ou "trop petits"

 INCONVÉNIENTS :
 — Calcul de H et de H⁻¹ : coût O(n³) pour n paramètres
 — Inadapté pour les grands réseaux de neurones (milliards de paramètres)
 — H peut ne pas être définie positive → divergence possible

MÉTHODES QUASI-NEWTON (APPROXIMATIONS DU HESSIEN)

 BFGS (Broyden–Fletcher–Goldfarb–Shanno) :
 → Approximer H⁻¹ itérativement sans la calculer exactement
 → Mise à jour : Hk+1⁻¹ = f(Hk⁻¹, gradient, direction)

 L-BFGS (Limited-memory BFGS) :
 → Ne stocker que les m dernières mises à jour (m ≈ 10-20)
 → Coût mémoire O(m·n) au lieu de O(n²)
 → Standard pour optimisation de modèles ML classiques
 → Utilisé dans scikit-learn pour régression logistique, SVM

────────────────────────────────────────────────────────────────────────────────
5.6 EXTREMUM GLOBAL — MÉTHODES AVANCÉES
────────────────────────────────────────────────────────────────────────────────

RECUIT SIMULÉ (Simulated Annealing)
  Inspiré du recuit des métaux en physique.
  Accepte parfois des solutions moins bonnes (contrôlé par la "température").
  → Évite les minima locaux sur des espaces non-convexes.

ALGORITHMES GÉNÉTIQUES
  Population de solutions candidates.
  Sélection, croisement, mutation.
  → Optimisation globale heuristique.
  Usage : feature selection, hyperparameter tuning.

OPTIMISATION BAYÉSIENNE (Bayesian Optimization)
  Construire un modèle probabiliste de la fonction objectif
  (Gaussian Process) puis choisir intelligemment le prochain point à évaluer.


                                                                             GCI_Maths_Appliquees_DataScience — page 17/19

 → Très efficace quand chaque évaluation est coûteuse (entraînement ML).
 → Standard pour l'hyperparameter tuning (Optuna, Hyperopt, Ray Tune).

 Processus :
 [1] Placer un prior gaussien sur L(θ)
 [2] Observer L(θ) en quelques points
 [3] Calculer le posterior (GP mis à jour)
 [4] Choisir le prochain θ via une acquisition function (EI, UCB, PI)
 [5] Répéter jusqu'à convergence

────────────────────────────────────────────────────────────────────────────────
5.7 RÉGULARISATION VUE COMME OPTIMISATION CONTRAINTE
────────────────────────────────────────────────────────────────────────────────

RÉGRESSION RIDGE (L2)
  Minimiser : ||Y - Xβ||² + λ||β||²

 Solution : β̂_ridge = (XᵀX + λI)⁻¹XᵀY

 — λI rend la matrice inversible même en cas de multicolinéarité
 — Shrinkage : les coefficients sont contractés vers 0
 — λ → ∞ : β → 0 (sous-ajustement)
 — λ → 0 : β → β̂_MCO (sans régularisation)

RÉGRESSION LASSO (L1)
  Minimiser : ||Y - Xβ||² + λ||β||₁

 — Produit des solutions parcimonieuses (certains βi = exactement 0)
 — Sélection automatique de variables
 — Pas de solution analytique → descente de gradient ou LARS

ELASTIC NET (L1 + L2)
  Minimiser : ||Y - Xβ||² + λ1||β||₁ + λ2||β||²
  → Combine les avantages de Ridge et Lasso

INTERPRÉTATION DU PARAMÈTRE λ (HESSIEN) :
  Ridge ajoute λI au Hessien XᵀX → rend H définie positive
  même quand XᵀX est mal conditionnée.
  → La régularisation L2 "conditionne" le problème d'optimisation.

================================================================================
SYNTHÈSE — CARTE MENTALE DES CONNEXIONS
================================================================================

 STATISTIQUES ────────────────────────────────────────────────────────┐
 Probabilités     Bayes, distributions, tests d'hypothèses                │
     │                                                                    │
     ▼                                                                    │
 SÉRIES TEMPORELLES                                                       │
 MCO              → estimateur β̂ = (XᵀX)⁻¹XᵀY ──→ Algèbre linéaire │
 Lissage          → Holt-Winters, Loess, Kernel                         │
     │                                                                    │
     ▼                                                                    ▼
 RÉDUCTION DE MATRICE                                       OPTIMISATION
 PCA, SVD         → valeurs propres, vecteurs propres    Gradient, Hessien
     │              → décomposition spectrale              Descente de gradient
     │                    │                                Newton, Adam
     │                    ▼                                       │
     └──────── ÉQUATIONS DIFFÉRENTIELLES ───────────────────────┘
               dθ/dt = -∇L(θ) (gradient flow)
               Modèles dynamiques (SIR, logistique)
               Neural ODEs (deep learning continu)

RÈGLE D'OR GCI :
  "Un data scientist senior ne choisit pas entre statistiques et ML.
   Il comprend que le ML est de la statistique appliquée à grande échelle,
   et que l'optimisation est le moteur caché derrière chaque modèle."

================================================================================
RÉFÉRENCES ET OUTILS PYTHON PAR THÈME
================================================================================

STATISTIQUES & PROBABILITÉS
  scipy.stats         — tests d'hypothèses, distributions, intervalles de confiance
  statsmodels         — régression, tests, analyse statistique complète


                                                                             GCI_Maths_Appliquees_DataScience — page 18/19

 pingouin            — tests statistiques avec sorties lisibles

SÉRIES TEMPORELLES
  statsmodels.tsa    — ARIMA, SARIMA, Holt-Winters, tests ADF
  prophet (Meta)     — prévision avec tendance + saisonnalité
  sktime             — framework unifié séries temporelles ML
  tslearn            — clustering et classification de séries temporelles

ALGÈBRE LINÉAIRE & RÉDUCTION
  numpy.linalg        — valeurs propres, SVD, inverse, rang
  sklearn.decomposition — PCA, NMF, FastICA, TruncatedSVD
  sklearn.manifold    — t-SNE, UMAP (via umap-learn)

ÉQUATIONS DIFFÉRENTIELLES
  scipy.integrate     — solve_ivp, odeint
  torchdiffeq         — Neural ODEs avec PyTorch

OPTIMISATION
  scipy.optimize     — minimize, linprog, curve_fit, BFGS, L-BFGS-B
  cvxpy              — optimisation convexe déclarative
  optuna             — optimisation bayésienne hyperparamètres
  torch.optim        — SGD, Adam, AdamW, RMSProp, LBFGS

================================================================================
     GCI — GYKHAMINE CONCEPT INVESTIGATION
     "La donnée est brute. La mathématique la sculpte. Le sens vous appartient."
================================================================================




                                                                            GCI_Maths_Appliquees_DataScience — page 19/19
```
