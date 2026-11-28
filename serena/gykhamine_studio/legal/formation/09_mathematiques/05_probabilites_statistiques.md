```text
================================================================================
       PROBABILITÉS & STATISTIQUES INFÉRENTIELLES — GUIDE COMPLET
       À l'usage des professionnels, analystes et data scientists
================================================================================

TABLE DES MATIÈRES
──────────────────
CHAPITRE 1 — PROBABILITÉS
  1.1 Fondements de la probabilité
  1.2 Vraisemblance
  1.3 Espérance
  1.4 Densité de probabilité
  1.5 Lois discrètes
         • Loi de Bernoulli
         • Loi Binomiale
         • Loi de Poisson
         • Loi Géométrique
         • Loi Hypergéométrique
         • Loi Binomiale Négative
  1.6 Lois continues
         • Loi Uniforme
         • Loi Normale (Gaussienne)
         • Loi Exponentielle
         • Loi Gamma
         • Loi Beta
         • Loi de Weibull
         • Loi du Chi-deux (χ²)
         • Loi de Student (t)
         • Loi de Fisher (F)
         • Loi Log-Normale

CHAPITRE 2 — STATISTIQUES INFÉRENTIELLES
  2.1 Introduction et vocabulaire
  2.2 Estimation ponctuelle
  2.3 Intervalles de confiance
  2.4 Tests d'hypothèses
  2.5 Tests paramétriques
  2.6 Tests non paramétriques
  2.7 Régression linéaire
  2.8 Analyse de la variance (ANOVA)
  2.9 Corrélation
  2.10 Puissance d'un test et taille d'échantillon


================================================================================
                    CHAPITRE 1 — PROBABILITÉS
================================================================================

────────────────────────────────────────────────────────────────────────────────
1.1 FONDEMENTS DE LA PROBABILITÉ
────────────────────────────────────────────────────────────────────────────────

■ DÉFINITIONS DE BASE

Un espace probabilisable est un triplet (Ω, F, P) où :
  • Ω est l'espace d'états (ensemble de tous les résultats possibles)
  • F est une tribu (σ-algèbre) d'événements
  • P est une mesure de probabilité

AXIOMES DE KOLMOGOROV (1933)
  (A1) P(A) ≥ 0   pour tout événement A
  (A2) P(Ω) = 1
  (A3) Si A₁, A₂, ... sont deux à deux disjoints :
       P(⋃ Aᵢ) = Σ P(Aᵢ)   (additivité dénombrable)

■ PROPRIÉTÉS FONDAMENTALES

 • P(∅) = 0
 • P(Aᶜ) = 1 − P(A)
 • Si A ⊂ B alors P(A) ≤ P(B)
 • P(A ∪ B) = P(A) + P(B) − P(A ∩ B)      [formule d'inclusion-exclusion]

■ PROBABILITÉ CONDITIONNELLE

 P(A|B) = P(A ∩ B) / P(B)      si P(B) > 0


                                                                                   probabilites_et_statistiques — page 1/19

Interprétation : la probabilité que A se réalise, sachant que B est déjà réalisé.

■ INDÉPENDANCE

A et B sont indépendants si et seulement si :
  P(A ∩ B) = P(A) × P(B)

■ THÉORÈME DE BAYES

 P(A|B) = [P(B|A) × P(A)] / P(B)

Formule des probabilités totales (si A₁,...,Aₙ est une partition de Ω) :
  P(B) = Σᵢ P(B|Aᵢ) × P(Aᵢ)

Donc :
  P(Aᵢ|B) = [P(B|Aᵢ) × P(Aᵢ)] / [Σⱼ P(B|Aⱼ) × P(Aⱼ)]

EXEMPLE ENTREPRISE — Contrôle qualité :
  Une usine a 3 lignes de production : L1 (50%), L2 (30%), L3 (20%).
  Taux de défaut : P(D|L1)=0.02, P(D|L2)=0.05, P(D|L3)=0.03.
  Un produit est défectueux. De quelle ligne vient-il ?

 P(D) = 0.02×0.50 + 0.05×0.30 + 0.03×0.20 = 0.010 + 0.015 + 0.006 = 0.031
 P(L1|D) = (0.02×0.50)/0.031 ≈ 0.323
 P(L2|D) = (0.05×0.30)/0.031 ≈ 0.484 ← ligne la plus probable
 P(L3|D) = (0.06×0.20)/0.031 ≈ 0.194


────────────────────────────────────────────────────────────────────────────────
1.2 VRAISEMBLANCE (LIKELIHOOD)
────────────────────────────────────────────────────────────────────────────────

■ DÉFINITION

Soit X₁, X₂, ..., Xₙ un échantillon de loi paramétrée par θ.

La fonction de vraisemblance est :
  L(θ | x₁, ..., xₙ) = ∏ᵢ f(xᵢ; θ)

où f est la densité (ou la masse de probabilité).

La log-vraisemblance est :
  ℓ(θ) = ln L(θ) = Σᵢ ln f(xᵢ; θ)

■ ESTIMATEUR DU MAXIMUM DE VRAISEMBLANCE (EMV / MLE)

On cherche θ̂ qui maximise L(θ) :
  θ̂ = argmax_θ L(θ) = argmax_θ ℓ(θ)

On résout généralement l'équation de score :
  ∂ℓ(θ)/∂θ = 0

■ DÉMONSTRATION — MLE de la loi normale

Données : x₁, ..., xₙ   i.i.d. ~ N(μ, σ²)

 L(μ,σ²) = ∏ᵢ [1/(√(2πσ²))] × exp[−(xᵢ−μ)²/(2σ²)]

  ℓ(μ,σ²) = −(n/2)ln(2π) − (n/2)ln(σ²) − [1/(2σ²)] Σᵢ(xᵢ−μ)²

Dérivée par rapport à μ :
  ∂ℓ/∂μ = [1/σ²] Σᵢ(xᵢ−μ) = 0
    μ̂ = (1/n) Σᵢ xᵢ = x̄   (moyenne empirique)

Dérivée par rapport à σ² :
  ∂ℓ/∂σ² = −n/(2σ²) + Σᵢ(xᵢ−μ)²/(2σ⁴) = 0
    σ̂² = (1/n) Σᵢ(xᵢ−x̄)²   (variance empirique, biaisée)

CAS D'UTILISATION ENTREPRISE :
  Un analyste financier observe n=200 rendements journaliers d'une action.
  Il estime μ̂ et σ̂² par MLE pour calibrer un modèle de risque (VaR, pricing options).


────────────────────────────────────────────────────────────────────────────────


                                                                                   probabilites_et_statistiques — page 2/19

1.3 ESPÉRANCE
────────────────────────────────────────────────────────────────────────────────

■ DÉFINITION

Pour une variable discrète :
  E[X] = Σₓ x × P(X = x)

Pour une variable continue :
  E[X] = ∫₋∞^+∞ x f(x) dx

■ PROPRIÉTÉS

 • Linéarité : E[aX + b] = aE[X] + b
 • E[X + Y] = E[X] + E[Y]   (toujours, même si X,Y dépendants)
 • Si X, Y indépendants : E[XY] = E[X] × E[Y]

■ VARIANCE ET ÉCART-TYPE

 Var(X) = E[(X − E[X])²] = E[X²] − (E[X])²
 σ = √Var(X)

 Var(aX + b) = a² Var(X)
 Var(X + Y) = Var(X) + Var(Y) + 2Cov(X,Y)

■ MOMENTS D'ORDRE SUPÉRIEUR

 Moment d'ordre k : E[Xᵏ]
 Moment centré d'ordre k : E[(X − μ)ᵏ]

 Asymétrie (skewness) : γ₁ = E[(X−μ)³] / σ³
 Kurtosis : γ₂ = E[(X−μ)⁴] / σ⁴   (kurtosis = 3 pour la normale)

■ ESPÉRANCE CONDITIONNELLE

 E[X|Y=y] = Σₓ x P(X=x|Y=y)

Loi des espérances itérées :
  E[X] = E[E[X|Y]]

CAS D'UTILISATION ENTREPRISE :
  Un e-commerçant veut estimer l'espérance du panier moyen par client.
  Il peut conditionner sur la catégorie client (E[panier|segment]) et
  pondérer par la proportion de chaque segment pour obtenir E[panier global].


────────────────────────────────────────────────────────────────────────────────
1.4 DENSITÉ DE PROBABILITÉ
────────────────────────────────────────────────────────────────────────────────

■ DÉFINITION

Pour une variable aléatoire continue X, la densité f(x) est une fonction telle que :
  • f(x) ≥ 0 pour tout x
  • ∫₋∞^+∞ f(x) dx = 1
  • P(a ≤ X ≤ b) = ∫ₐ^b f(x) dx

■ FONCTION DE RÉPARTITION (CDF)

 F(x) = P(X ≤ x) = ∫₋∞^x f(t) dt

Propriétés :
  • F est croissante, continue à droite
  • lim_{x→-∞} F(x) = 0,   lim_{x→+∞} F(x) = 1
  • f(x) = F'(x)   (quand la dérivée existe)

■ QUANTILES

Le quantile d'ordre p est : x_p = F⁻¹(p) = inf{x : F(x) ≥ p}

 Médiane = quantile 50% = x_{0.5}
 Q1 = x_{0.25}, Q3 = x_{0.75}
 IQR = Q3 − Q1 (intervalle interquartile)

■ CHANGEMENT DE VARIABLE


                                                                                   probabilites_et_statistiques — page 3/19

Si Y = g(X) avec g bijective et dérivable :
  f_Y(y) = f_X(g⁻¹(y)) × |d/dy g⁻¹(y)|

CAS D'UTILISATION ENTREPRISE :
  Un risk manager modélise les pertes quotidiennes par une densité f(x).
  La Value at Risk (VaR) au seuil 99% est le quantile x_{0.99} :
  P(Perte > VaR₉₉) = 1 − F(VaR₉₉) = 1%.


================================================================================
                    1.5 LOIS DISCRÈTES
================================================================================

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI DE BERNOULLI — Bernoulli(p)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DESCRIPTION : Expérience à deux issues — succès (1) ou échec (0).

PARAMÈTRE : p ∈ [0,1]    (probabilité de succès)

MASSE DE PROBABILITÉ :
  P(X=1) = p
  P(X=0) = 1 − p = q

FORMULE COMPACTE : P(X=k) = pᵏ(1−p)^(1−k)     pour k ∈ {0,1}

ESPÉRANCE    : E[X] = p
VARIANCE     : Var(X) = p(1−p) = pq
ÉCART-TYPE   : σ = √(pq)

FONCTION GÉNÉRATRICE DES MOMENTS :
  M_X(t) = E[e^{tX}] = q + pe^t

DÉMONSTRATION DE E[X] :
  E[X] = 0 × P(X=0) + 1 × P(X=1) = 0×q + 1×p = p ✓

DÉMONSTRATION DE Var(X) :
  E[X²] = 0²×q + 1²×p = p
  Var(X) = E[X²] − (E[X])² = p − p² = p(1−p) ✓

CAS D'UTILISATION ENTREPRISE :
  → Un email marketing aboutit-il à une conversion ? (oui=1 / non=0)
  → Un client rembourse-t-il son crédit ? (solvable=1 / défaut=0)
  → Une transaction est-elle frauduleuse ? (fraude=1 / légitime=0)
  → Un candidat passe-t-il un entretien ? (retenu=1 / refusé=0)


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI BINOMIALE — Binomiale(n, p)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DESCRIPTION : Nombre de succès dans n épreuves de Bernoulli indépendantes.

PARAMÈTRES : n ∈ ℕ* (nombre d'épreuves), p ∈ [0,1]

MASSE DE PROBABILITÉ :
  P(X = k) = C(n,k) × pᵏ × (1−p)^(n−k)     pour k = 0, 1, ..., n

où C(n,k) = n! / (k!(n−k)!)    est le coefficient binomial.

ESPÉRANCE    : E[X] = np
VARIANCE     : Var(X) = np(1−p) = npq
ÉCART-TYPE   : σ = √(npq)

DÉMONSTRATION DE E[X] :
  E[X] = Σ_{k=0}^{n} k × C(n,k) × pᵏ × qⁿ⁻ᵏ

 Pour k=0, le terme est nul. Pour k≥1 :
   k × C(n,k) = k × n!/(k!(n−k)!) = n × (n−1)!/((k−1)!(n−k)!)
              = n × C(n−1, k−1)

 Donc :
 E[X] = np × Σ_{k=1}^{n} C(n−1, k−1) × p^(k−1) × q^(n−k)


                                                                                   probabilites_et_statistiques — page 4/19

      = np × Σ_{j=0}^{n−1} C(n−1, j) × pʲ × q^(n−1−j)      [j = k−1]
      = np × (p + q)^(n−1) = np × 1 = np ✓

PROPRIÉTÉ : Si X ~ B(n,p) et Y ~ B(m,p) indépendantes → X+Y ~ B(n+m, p)

APPROXIMATION : Si n grand et p petit (np constant) → approximation par Poisson(λ=np)

CAS D'UTILISATION ENTREPRISE :
  → Sur 1000 emails envoyés avec taux d'ouverture 20%,
    X ~ B(1000, 0.20), E[X]=200 ouvertures, σ=√160≈12.65.
  → Contrôle qualité : lot de 500 pièces, taux de défaut=3%.
    P(X ≥ 20) = ? → aide à décider d'accepter ou rejeter le lot.
  → A/B Testing : sur 300 visiteurs, combien cliquent sur la variante B ?

DÉMONSTRATION NUMÉRIQUE :
  n=10, p=0.3, P(X=4) = C(10,4) × 0.3⁴ × 0.7⁶
  = 210 × 0.0081 × 0.117649
  = 210 × 0.000952 ≈ 0.2001 (≈20% de chance d'avoir exactement 4 succès)


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI DE POISSON — Poisson(λ)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DESCRIPTION : Nombre d'événements rares sur un intervalle de temps ou d'espace.

PARAMÈTRE : λ > 0   (taux moyen d'occurrences)

MASSE DE PROBABILITÉ :
  P(X = k) = e^(−λ) × λᵏ / k!     pour k = 0, 1, 2, ...

ESPÉRANCE    : E[X] = λ
VARIANCE     : Var(X) = λ      ← propriété remarquable : E = Var
ÉCART-TYPE   : σ = √λ

DÉMONSTRATION DE E[X] = λ :
  E[X] = Σ_{k=0}^{∞} k × e^{−λ} × λᵏ / k!
       = Σ_{k=1}^{∞} k × e^{−λ} × λᵏ / k!        (terme k=0 nul)
       = Σ_{k=1}^{∞} e^{−λ} × λᵏ / (k−1)!
       = λ × e^{−λ} × Σ_{j=0}^{∞} λʲ / j!         (j = k−1)
       = λ × e^{−λ} × e^λ = λ ✓

DÉMONSTRATION DE Var(X) = λ :
  E[X(X-1)] = Σ_{k=2}^{∞} k(k−1) e^{−λ} λᵏ / k!
            = λ² e^{−λ} Σ_{j=0}^∞ λʲ / j! = λ²
  E[X²] = E[X(X-1)] + E[X] = λ² + λ
  Var(X) = E[X²] − (E[X])² = λ² + λ − λ² = λ ✓

ADDITIVITÉ : Si X ~ P(λ₁) et Y ~ P(λ₂) indépendantes → X+Y ~ P(λ₁+λ₂)

CAS D'UTILISATION ENTREPRISE :
  → Nombre d'appels reçus par un call center par heure (λ = 120 appels/h).
    Dimensionnement des équipes : P(X > 140) = ?
  → Nombre de pannes machines par semaine dans une usine.
  → Nombre de commandes e-commerce par minute (λ = 5 cmd/min).
    P(X = 0) = e^{−5} ≈ 0.0067 : 0.67% de chance d'aucune commande en 1 minute.
  → Nombre de cyberattaques détectées par jour.

DÉMONSTRATION NUMÉRIQUE :
  λ = 3 pannes/semaine.
  P(0 panne) = e^{−3} × 3⁰/0! = e^{−3} ≈ 0.0498   (5% de semaines sans panne)
  P(1 panne) = e^{−3} × 3¹/1! = 3e^{−3} ≈ 0.1494
  P(≥5 pannes) = 1 − Σ_{k=0}^{4} P(X=k) ≈ 1 − 0.815 = 0.185 (18.5%)


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI GÉOMÉTRIQUE — Géom(p)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DESCRIPTION : Nombre d'épreuves avant le premier succès.

PARAMÈTRE : p ∈ (0,1]

MASSE DE PROBABILITÉ :
  P(X = k) = (1−p)^(k−1) × p     pour k = 1, 2, 3, ...


                                                                                  probabilites_et_statistiques — page 5/19

ESPÉRANCE    : E[X] = 1/p
VARIANCE     : Var(X) = (1−p)/p²

PROPRIÉTÉ SANS MÉMOIRE :
  P(X > m+n | X > m) = P(X > n)
  La loi géométrique est la seule loi discrète sans mémoire.

DÉMONSTRATION DE E[X] :
  Soit S = Σ_{k=1}^∞ k × pqᵏ⁻¹ = p × Σ_{k=1}^∞ k × qᵏ⁻¹
  Rappel : Σ_{k=1}^∞ k × xᵏ⁻¹ = d/dx [Σ_{k=0}^∞ xᵏ] = d/dx [1/(1−x)] = 1/(1−x)²
  Donc S = p × 1/(1−q)² = p × 1/p² = 1/p ✓

CAS D'UTILISATION ENTREPRISE :
  → Prospection commerciale : combien d'appels avant la première vente ?
    Si taux conversion = 5%, E[X] = 1/0.05 = 20 appels en moyenne.
  → Combien de candidats tester avant d'en embaucher un qui réussit ?
  → Durée avant le premier bug critique en production.
  → Nombre de transactions avant le premier incident de fraude.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI HYPERGÉOMÉTRIQUE — Hyper(N, K, n)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DESCRIPTION : Nombre de succès dans un tirage SANS remise dans une population finie.

PARAMÈTRES :
  N = taille de la population
  K = nombre de succès dans la population
  n = taille de l'échantillon tiré

MASSE DE PROBABILITÉ :
  P(X = k) = [C(K,k) × C(N−K, n−k)] / C(N,n)
  pour k = max(0, n+K−N), ..., min(n, K)

ESPÉRANCE : E[X] = n × K/N
VARIANCE : Var(X) = n × (K/N) × (1 − K/N) × (N−n)/(N−1)

Le facteur (N−n)/(N−1) est le facteur de correction pour population finie.
Si N→∞ avec K/N→p : loi hypergéométrique → loi binomiale B(n,p)

CAS D'UTILISATION ENTREPRISE :
  → Audit : lot de N=1000 factures dont K=50 erronées.
    On en audite n=100. Combien d'erreurs détecte-t-on ?
    E[X] = 100 × 50/1000 = 5 erreurs attendues.
  → Sondage sans remise dans une base de clients.
  → Contrôle qualité : inspection d'un lot fini sans remise.
  → Tirage de cartes (blackjack, poker) : main de n cartes dans un jeu de N.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI BINOMIALE NÉGATIVE — BN(r, p)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DESCRIPTION : Nombre d'échecs avant d'obtenir r succès.

PARAMÈTRES : r ∈ ℕ* (nombre de succès cibles), p ∈ (0,1]

MASSE DE PROBABILITÉ :
  P(X = k) = C(k+r−1, k) × pʳ × (1−p)ᵏ   pour k = 0, 1, 2, ...

ESPÉRANCE : E[X] = r(1−p)/p
VARIANCE : Var(X) = r(1−p)/p²

Note : Pour r=1 → loi géométrique (décalée).

CAS D'UTILISATION ENTREPRISE :
  → Ventes : combien de prospects contacter avant d'obtenir r=5 contrats ?
    Si p=0.1 : E[X] = 5×0.9/0.1 = 45 échecs, soit 50 contacts au total.
  → RH : combien d'entretiens mener avant d'embaucher r=3 candidats qualifiés ?
  → Tests de médicaments : combien de patients traiter avant r=10 guérisons ?


================================================================================


                                                                                   probabilites_et_statistiques — page 6/19

                    1.6 LOIS CONTINUES
================================================================================

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI UNIFORME — U(a, b)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DESCRIPTION : Toutes les valeurs dans [a, b] sont équiprobables.

PARAMÈTRES : a < b

DENSITÉ     : f(x) = 1/(b−a)   pour x ∈ [a, b],    0 sinon
CDF         : F(x) = (x−a)/(b−a)   pour x ∈ [a, b]

ESPÉRANCE      : E[X] = (a+b)/2
VARIANCE       : Var(X) = (b−a)²/12

DÉMONSTRATION DE E[X] :
  E[X] = ∫ₐ^b x × 1/(b−a) dx = [x²/2]ₐ^b / (b−a)
       = (b²−a²) / [2(b−a)] = (b+a)(b−a) / [2(b−a)] = (a+b)/2 ✓

CAS D'UTILISATION ENTREPRISE :
  → Temps d'attente à une caisse entre 0 et 5 minutes, sans information supplémentaire.
  → Génération de nombres aléatoires (simulation Monte-Carlo).
  → Prix de vente aléatoire dans une fourchette [prix_min, prix_max].
  → Délai de livraison si tout ce qu'on sait est qu'il est entre a et b jours.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI NORMALE (GAUSSIENNE) — N(μ, σ²)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DESCRIPTION : Loi centrale du Théorème Central Limite. Incontournable en statistique.

PARAMÈTRES : μ ∈ ℝ (moyenne), σ² > 0 (variance)

DENSITÉ :
  f(x) = [1 / (σ√(2π))] × exp[−(x−μ)²/(2σ²)]

STANDARDISATION : Si X ~ N(μ, σ²), alors Z = (X−μ)/σ ~ N(0,1)

PROPRIÉTÉS :
  • Symétrique autour de μ
  • Mode = Médiane = Moyenne = μ
  • Les points d'inflexion sont en μ±σ
  • Règle empirique :
      P(μ−σ ≤ X ≤ μ+σ)   ≈ 68.3%
      P(μ−2σ ≤ X ≤ μ+2σ) ≈ 95.4%
      P(μ−3σ ≤ X ≤ μ+3σ) ≈ 99.7%

ADDITIVITÉ : X₁~N(μ₁,σ₁²), X₂~N(μ₂,σ₂²) indépendantes
    X₁+X₂ ~ N(μ₁+μ₂, σ₁²+σ₂²)

THÉORÈME CENTRAL LIMITE (TCL) :
  Soient X₁,...,Xₙ i.i.d. d'espérance μ et variance σ².
  Alors √n(X̄ₙ − μ)/σ → N(0,1) en loi quand n → ∞.

CAS D'UTILISATION ENTREPRISE :
  → Modélisation des rendements financiers : R ~ N(μ, σ²).
    VaR 5% = μ − 1.645σ (quantile 5% de la normale standard).
  → Contrôle qualité SPC (Statistical Process Control) : diamètre de pièces.
    Limites de contrôle = μ ± 3σ (carte de contrôle).
  → Scores de crédit, notes d'évaluation employés (après normalisation).
  → Modélisation des erreurs de prévision de ventes.

DÉMONSTRATION NUMÉRIQUE (VaR) :
  Rendement journalier : μ = 0.1%, σ = 2%.
  VaR 1% = μ − 2.326σ = 0.001 − 2.326×0.02 = 0.001 − 0.04652 = −4.55%
  On perdra plus de 4.55% dans seulement 1% des jours.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI EXPONENTIELLE — Exp(λ)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━



                                                                                   probabilites_et_statistiques — page 7/19

DESCRIPTION : Temps d'attente entre deux événements d'un processus de Poisson.

PARAMÈTRE : λ > 0 (taux, inverse de la durée moyenne)

DENSITÉ     : f(x) = λe^{−λx}    pour x ≥ 0
CDF         : F(x) = 1 − e^{−λx}

ESPÉRANCE      : E[X] = 1/λ
VARIANCE       : Var(X) = 1/λ²
MÉDIANE        : ln(2)/λ ≈ 0.693/λ

PROPRIÉTÉ SANS MÉMOIRE (analogue continue de la géométrique) :
  P(X > s+t | X > s) = P(X > t)   pour tout s,t ≥ 0

DÉMONSTRATION DE E[X] :
  E[X] = ∫₀^∞ x λe^{−λx} dx
  Intégration par parties : u=x, dv=λe^{-λx}dx, du=dx, v=-e^{-λx}
  = [−xe^{-λx}]₀^∞ + ∫₀^∞ e^{-λx} dx
  = 0 + [−e^{-λx}/λ]₀^∞ = 0 + 1/λ = 1/λ ✓

LIEN AVEC POISSON :
  Si le nombre d'événements par unité de temps ~ Poisson(λ),
  alors le temps entre deux événements ~ Exp(λ).

CAS D'UTILISATION ENTREPRISE :
  → Durée de vie d'un composant électronique (si taux de panne constant).
  → Temps entre deux appels dans un call center (λ = nb appels/heure).
  → Délai de traitement d'une transaction bancaire.
  → Temps avant qu'un client quitte un site web (session duration).

EXEMPLE :
  λ = 5 pannes/heure (serveur informatique).
  E[temps entre pannes] = 1/5 = 12 minutes.
  P(pas de panne pendant 30 min) = P(X > 0.5h) = e^{−5×0.5} = e^{−2.5} ≈ 8.2%.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI GAMMA — Gamma(α, β)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DESCRIPTION : Généralisation de l'exponentielle. Somme de α variables Exp(β).

PARAMÈTRES : α > 0 (forme / shape), β > 0 (taux / rate)

DENSITÉ :
  f(x) = [βᵅ / Γ(α)] × x^{α−1} × e^{−βx}      pour x > 0

où Γ(α) = ∫₀^∞ t^{α−1} e^{−t} dt est la fonction Gamma.

ESPÉRANCE : E[X] = α/β
VARIANCE : Var(X) = α/β²

PROPRIÉTÉS :
  • Si α=1 → Exp(β)
  • Si α=n/2 et β=1/2 → Chi-deux(n)
  • Additivité : Gamma(α₁,β) + Gamma(α₂,β) = Gamma(α₁+α₂, β)

CAS D'UTILISATION ENTREPRISE :
  → Durée totale d'un projet composé de α phases exponentielles.
  → Modélisation des sinistres en assurance (montants des claims).
  → Temps de réparation cumulé d'une machine.
  → En finance : processus de taux d'intérêt (modèle CIR).


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI BETA — Beta(α, β)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DESCRIPTION : Distribution sur [0,1], idéale pour modéliser des proportions.

PARAMÈTRES : α > 0, β > 0

DENSITÉ :
  f(x) = [1/B(α,β)] × x^{α−1} × (1−x)^{β−1}      pour x ∈ [0,1]



                                                                                 probabilites_et_statistiques — page 8/19

où B(α,β) = Γ(α)Γ(β)/Γ(α+β) est la fonction Beta.

ESPÉRANCE : E[X] = α/(α+β)
VARIANCE : Var(X) = αβ / [(α+β)²(α+β+1)]

FORMES :
  • α=β=1 → U(0,1) uniforme
  • α>1, β>1 → unimodale, mode = (α−1)/(α+β−2)
  • α<1, β<1 → bimodale, concentrée près de 0 et 1
  • α>β → asymétrie à gauche (masse vers 1)

CAS D'UTILISATION ENTREPRISE :
  → Taux de conversion (clic → achat) : prior bayésien sur une proportion.
  → En inférence bayésienne : la Beta est le prior conjugué de la Binomiale.
    Si X|p ~ B(n,p) et p ~ Beta(α,β), alors p|X ~ Beta(α+X, β+n−X).
  → Modélisation de la fiabilité (probabilité qu'un composant soit en état).
  → Marketing : taux d'engagement sur les réseaux sociaux.

EXEMPLE BAYÉSIEN :
  Un produit a reçu 70 avis positifs sur 100. Prior : Beta(1,1) = Uniforme.
  Posterior : Beta(1+70, 1+30) = Beta(71, 31).
  E[p|data] = 71/(71+31) = 71/102 ≈ 69.6%.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI DE WEIBULL — Weibull(k, λ)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DESCRIPTION : Loi de survie flexible, utilisée en analyse de fiabilité.

PARAMÈTRES : k > 0 (forme), λ > 0 (échelle)

DENSITÉ :
  f(x) = (k/λ) × (x/λ)^{k−1} × exp[−(x/λ)ᵏ]   pour x ≥ 0

CDF :
  F(x) = 1 − exp[−(x/λ)ᵏ]

ESPÉRANCE : E[X] = λ × Γ(1 + 1/k)
VARIANCE : Var(X) = λ² × [Γ(1+2/k) − (Γ(1+1/k))²]

INTERPRÉTATION DU PARAMÈTRE k :
  • k < 1 : taux de panne décroissant (rodage, mortalité infantile)
  • k = 1 : taux de panne constant → Exp(1/λ)
  • k > 1 : taux de panne croissant (usure)
  • k ≈ 3.4 : approxime la loi normale

TAUX DE DÉFAILLANCE (hazard rate) :
  h(x) = f(x)/(1−F(x)) = (k/λ)(x/λ)^{k−1}

CAS D'UTILISATION ENTREPRISE :
  → Durée de vie de batteries (smartphones, véhicules électriques).
  → Analyse de fiabilité de turbines, moteurs, roulements.
  → Durée de vie de câbles sous tension.
  → Modélisation de la durée de vie de clients (churn survival analysis).
  → Garanties produit : combien de pièces tomberont en panne avant n mois ?


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI DU CHI-DEUX — χ²(n)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DESCRIPTION : Somme de carrés de variables normales centrées réduites.

CONSTRUCTION :
  Si Z₁,...,Zₙ ~ N(0,1) i.i.d., alors X = Σᵢ Zᵢ² ~ χ²(n)

PARAMÈTRE : n ∈ ℕ* (degrés de liberté)

DENSITÉ :
  f(x) = [1/(2^{n/2} Γ(n/2))] × x^{n/2−1} × e^{−x/2}   pour x > 0
  (Cas particulier de Gamma(n/2, 1/2))

ESPÉRANCE : E[X] = n
VARIANCE : Var(X) = 2n


                                                                                 probabilites_et_statistiques — page 9/19

ADDITIVITÉ : χ²(m) + χ²(n) = χ²(m+n)

LIEN AVEC LA VARIANCE EMPIRIQUE :
  Si X₁,...,Xₙ ~ N(μ,σ²), alors (n−1)S²/σ² ~ χ²(n−1)
  où S² = [1/(n−1)] Σᵢ(Xᵢ−X̄)²

CAS D'UTILISATION ENTREPRISE :
  → Test du chi-deux d'adéquation (goodness-of-fit) : les données suivent-elles une loi donnée ?
  → Test d'indépendance entre deux variables catégorielles (ex. : satisfaction client vs région).
  → Construction des intervalles de confiance pour σ².
  → En contrôle qualité : test de la variance d'un processus.

EXEMPLE :
  On veut tester si la satisfaction client est indépendante du canal d'achat.
  Tableau de contingence 3×4, ddl = (3−1)(4−1) = 6.
  Statistique χ² observée = 14.3.
  Valeur critique χ²_{0.05}(6) = 12.59.
  14.3 > 12.59 → on rejette l'indépendance au seuil 5%.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI DE STUDENT — t(n)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DESCRIPTION : Rapport d'une normale sur la racine d'un chi-deux / ddl.

CONSTRUCTION :
  Si Z ~ N(0,1) et V ~ χ²(n) indépendants, alors T = Z / √(V/n) ~ t(n)

PARAMÈTRE : n ∈ ℕ* (degrés de liberté)

DENSITÉ :
  f(t) = [Γ((n+1)/2) / (√(nπ) Γ(n/2))] × (1 + t²/n)^{−(n+1)/2}

PROPRIÉTÉS :
  • Symétrique autour de 0
  • Queues plus épaisses que la normale
  • E[T] = 0 (si n > 1)
  • Var(T) = n/(n−2) (si n > 2)
  • Quand n → ∞ : t(n) → N(0,1)

UTILISATION CLÉE :
  Si X₁,...,Xₙ ~ N(μ,σ²) avec σ inconnu :
    T = (X̄ − μ) / (S/√n) ~ t(n−1)

 C'est la statistique centrale des tests t de Student.

CAS D'UTILISATION ENTREPRISE :
  → Test t sur la moyenne : le chiffre d'affaires moyen a-t-il changé ?
    Avec petit échantillon (n < 30) et σ inconnue → on utilise t, pas z.
  → Comparaison de deux moyennes (test t à deux échantillons).
  → Régression linéaire : significativité des coefficients.
  → A/B Testing avec petits échantillons.

EXEMPLE :
  n=25 mesures, X̄=102, S=8, tester H₀: μ=100.
  T = (102−100) / (8/√25) = 2 / 1.6 = 1.25
  t critique bilatéral à 5%, ddl=24 : t_{0.025}(24) = 2.064
  |1.25| < 2.064 → on ne rejette pas H₀.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI DE FISHER — F(d₁, d₂)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DESCRIPTION : Rapport de deux chi-deux divisés par leurs degrés de liberté.

CONSTRUCTION :
  Si U ~ χ²(d₁) et V ~ χ²(d₂) indépendants :
    F = (U/d₁) / (V/d₂) ~ F(d₁, d₂)

PARAMÈTRES : d₁, d₂ > 0 (degrés de liberté du numérateur et dénominateur)

ESPÉRANCE : E[F] = d₂/(d₂−2)   pour d₂ > 2


                                                                                 probabilites_et_statistiques — page 10/19

VARIANCE    : Var(F) = 2d₂²(d₁+d₂−2) / [d₁(d₂−2)²(d₂−4)]    pour d₂ > 4

LIEN AVEC T : Si T ~ t(n), alors T² ~ F(1, n)

CAS D'UTILISATION ENTREPRISE :
  → ANOVA (Analysis of Variance) : les moyennes de plusieurs groupes diffèrent-elles ?
    F = variance inter-groupes / variance intra-groupes.
  → Régression multiple : le modèle est-il globalement significatif ?
  → Comparaison de deux variances : F = S₁²/S₂² ~ F(n₁−1, n₂−1).
  → Test F d'un sous-ensemble de variables en régression.

EXEMPLE (ANOVA) :
  3 équipes de vente (k=3), n_total = 30.
  F observé = 4.8, F critique F_{0.05}(2,27) = 3.35.
  4.8 > 3.35 → les performances moyennes diffèrent significativement.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOI LOG-NORMALE — LogN(μ, σ²)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DESCRIPTION : X est log-normale si ln(X) ~ N(μ, σ²).

PARAMÈTRES : μ ∈ ℝ, σ² > 0    (paramètres de ln(X))

DENSITÉ :
  f(x) = [1/(xσ√(2π))] × exp[−(ln(x)−μ)²/(2σ²)]       pour x > 0

ESPÉRANCE    : E[X] = exp(μ + σ²/2)
VARIANCE     : Var(X) = [exp(σ²)−1] × exp(2μ+σ²)
MÉDIANE      : exp(μ)
MODE         : exp(μ−σ²)

PROPRIÉTÉ MULTIPLICATIVE :
  Produit de log-normales indépendantes → log-normale.

CAS D'UTILISATION ENTREPRISE :
  → Revenus, salaires (fortement asymétriques à droite).
  → Prix des actifs financiers (Black-Scholes : S_t = S₀ exp((μ−σ²/2)t + σW_t)).
  → Montants des sinistres en assurance.
  → Taille des entreprises (chiffre d'affaires).
  → Temps de réparation, durée de certaines tâches.

EXEMPLE (Black-Scholes simplifié) :
  Action S₀=100, μ=10%/an, σ=20%/an, T=1 an.
  S_T ~ LogN(ln(100) + (0.10−0.02)×1, 0.04×1)
  E[S_T] = 100 × e^{0.10} ≈ 110.52 €
  P(S_T > 110) = P(Z > (ln(110)−ln(100)−0.08)/0.2) = ?
  ln(110/100) ≈ 0.0953
  z = (0.0953 − 0.08)/0.2 = 0.0765
  P(S_T > 110) = 1 − Φ(0.0765) ≈ 46.9%


================================================================================
                 CHAPITRE 2 — STATISTIQUES INFÉRENTIELLES
================================================================================

────────────────────────────────────────────────────────────────────────────────
2.1 INTRODUCTION ET VOCABULAIRE
────────────────────────────────────────────────────────────────────────────────

■ OBJECTIF

Les statistiques inférentielles permettent de tirer des conclusions sur une
POPULATION à partir d'un ÉCHANTILLON, en quantifiant l'incertitude liée à
cette généralisation.

■ CONCEPTS FONDAMENTAUX

POPULATION : Ensemble complet des individus/unités d'intérêt.
  Exemple : Tous les clients d'une banque.

ÉCHANTILLON : Sous-ensemble tiré de la population.
  Exemple : 500 clients interrogés.



                                                                                 probabilites_et_statistiques — page 11/19

PARAMÈTRE (θ) : Caractéristique numérique de la population.
  Exemples : μ (moyenne), σ² (variance), p (proportion).

STATISTIQUE : Fonction des données de l'échantillon (variable aléatoire).
  Exemples : X̄ (moyenne empirique), S² (variance empirique), p̂ (proportion).

ESTIMATEUR : Statistique utilisée pour estimer un paramètre.

BIAIS d'un estimateur θ̂ : Biais(θ̂) = E[θ̂] − θ
  → θ̂ est sans biais si E[θ̂] = θ

ERREUR QUADRATIQUE MOYENNE (MSE) :
  MSE(θ̂) = E[(θ̂−θ)²] = Var(θ̂) + [Biais(θ̂)]²

CONVERGENCE (CONSISTANCE) :
  θ̂ₙ est convergent si θ̂ₙ →^P θ quand n → ∞.

■ ERREUR STANDARD

L'erreur standard de X̄ est σ/√n.
  Elle mesure la dispersion de la moyenne d'échantillon autour de μ.
  Plus n est grand, plus X̄ est précis.

CAS D'UTILISATION :
  Une banque veut estimer le revenu moyen de ses 2 millions de clients.
  Elle tire un échantillon de n=1000 clients. Même si la population est immense,
  √1000 ≈ 31.6 : l'erreur standard est σ/31.6.
  Doubler la précision demande de quadrupler n (passer à 4000).


────────────────────────────────────────────────────────────────────────────────
2.2 ESTIMATION PONCTUELLE
────────────────────────────────────────────────────────────────────────────────

■ ESTIMATEURS CLASSIQUES

Pour X₁,...,Xₙ i.i.d. :

 Moyenne      : X̄ = (1/n) Σᵢ Xᵢ
 Variance (sans biais) : S² = [1/(n−1)] Σᵢ(Xᵢ−X̄)²
 Proportion   : p̂ = nombre de succès / n

■ POURQUOI (n−1) ET PAS n ?

E[S²] = σ²   (sans biais)   mais   E[σ̂²] = (n−1)/n × σ²   (biaisé)

DÉMONSTRATION :
  Σᵢ(Xᵢ−X̄)² = Σᵢ[(Xᵢ−μ) − (X̄−μ)]²
              = Σᵢ(Xᵢ−μ)² − n(X̄−μ)²

 E[Σᵢ(Xᵢ−μ)²] = nσ²
 E[n(X̄−μ)²] = n × Var(X̄) = n × σ²/n = σ²

 Donc E[Σᵢ(Xᵢ−X̄)²] = nσ² − σ² = (n−1)σ²
   E[S²] = σ² si on divise par (n−1) ✓

■ BORNE DE CRAMÉR-RAO (borne inférieure de la variance)

Tout estimateur sans biais θ̂ satisfait :
  Var(θ̂) ≥ 1 / I(θ)

où I(θ) = E[(∂ ln f(X;θ)/∂θ)²] est l'information de Fisher.

Un estimateur atteignant cette borne est dit efficient.
Le MLE est asymptotiquement efficient.

CAS D'UTILISATION ENTREPRISE :
  → Un data scientist calibre un modèle de scoring crédit (μ,σ) sur un échantillon.
  → Un directeur marketing estime le taux de conversion p̂ d'une campagne.
  → Un actuaire estime λ̂ (sinistres/an) pour tarifier une assurance.


────────────────────────────────────────────────────────────────────────────────
2.3 INTERVALLES DE CONFIANCE
────────────────────────────────────────────────────────────────────────────────


                                                                                 probabilites_et_statistiques — page 12/19

■ DÉFINITION

Un intervalle de confiance (IC) de niveau (1−α) pour θ est [L, U] tel que :
  P(L ≤ θ ≤ U) = 1 − α

INTERPRÉTATION CORRECTE :
  Si l'on répète l'expérience de nombreuses fois, (1−α)×100% des intervalles
  calculés contiendront le vrai paramètre θ.
  (Ce n'est PAS : θ a 95% de chance d'être dans [L,U].)

■ IC POUR LA MOYENNE — σ connue

 IC_{1−α}(μ) = [X̄ − z_{α/2} × σ/√n ;      X̄ + z_{α/2} × σ/√n]

où z_{α/2} est le quantile de la loi N(0,1) :
  α=5% → z_{0.025} = 1.96
  α=1% → z_{0.005} = 2.576

■ IC POUR LA MOYENNE — σ inconnue (cas le plus fréquent)

 IC_{1−α}(μ) = [X̄ − t_{α/2,n−1} × S/√n ;      X̄ + t_{α/2,n−1} × S/√n]

■ IC POUR UNE PROPORTION

 p̂ ± z_{α/2} × √(p̂(1−p̂)/n)

Valide si np̂ ≥ 5 et n(1−p̂) ≥ 5.

■ IC POUR LA VARIANCE

 [(n−1)S²/χ²_{α/2,n−1}     ;   (n−1)S²/χ²_{1−α/2,n−1}]

■ TAILLE D'ÉCHANTILLON REQUISE

Pour une marge d'erreur E donnée à niveau 1−α :
  n = (z_{α/2} × σ / E)² (moyenne, σ connue)
  n = (z_{α/2})² × p̂(1−p̂) / E² (proportion)

DÉMONSTRATION (IC pour μ) :
  X̄ ~ N(μ, σ²/n) (par TCL ou hypothèse normale).
  Z = (X̄ − μ) / (σ/√n) ~ N(0,1)
  P(−z_{α/2} ≤ Z ≤ z_{α/2}) = 1−α
    P(X̄ − z_{α/2}σ/√n ≤ μ ≤ X̄ + z_{α/2}σ/√n) = 1−α ✓

CAS D'UTILISATION ENTREPRISE :
  → Sondage : 300 clients satisfaits sur 500. p̂=0.60.
    IC 95% pour p : 0.60 ± 1.96 × √(0.60×0.40/500) = 0.60 ± 0.043 = [0.557 ; 0.643]
  → Délais livraison : X̄=4.2j, S=0.8j, n=36.
    IC 95% : 4.2 ± 2.03 × 0.8/6 = 4.2 ± 0.271 = [3.93 ; 4.47] jours.
  → Dimensionnement : pour E=0.05, p̂=0.5, α=5% : n=(1.96)²×0.25/0.0025 = 1537.


────────────────────────────────────────────────────────────────────────────────
2.4 TESTS D'HYPOTHÈSES
────────────────────────────────────────────────────────────────────────────────

■ LOGIQUE GÉNÉRALE

1. Formuler H₀ (hypothèse nulle) et H₁ (hypothèse alternative)
2. Choisir la statistique de test T
3. Calculer la valeur observée t_obs
4. Calculer la p-valeur = P(|T| ≥ |t_obs| | H₀ vraie)
5. Décider : rejeter H₀ si p-valeur < α

■ TYPES D'HYPOTHÈSES

 H₀ : μ = μ₀    H₁ : μ ≠ μ₀     → test bilatéral
 H₀ : μ ≤ μ₀    H₁ : μ > μ₀     → test unilatéral droit
 H₀ : μ ≥ μ₀    H₁ : μ < μ₀     → test unilatéral gauche

■ ERREURS DE DÉCISION

                     │ H₀ vraie      │ H₀ fausse
 ────────────────────┼───────────────┼────────────────


                                                                               probabilites_et_statistiques — page 13/19

 On rejette H₀        │   Erreur I (α) │   Décision correcte
 On ne rejette pas    │   Correct      │   Erreur II (β)

 α = P(erreur Type I) = P(rejeter H₀ | H₀ vraie) → seuil de signification
 β = P(erreur Type II) = P(ne pas rejeter H₀ | H₀ fausse)
 Puissance = 1 − β = P(rejeter H₀ | H₁ vraie)

■ P-VALEUR

La p-valeur est la probabilité d'observer un résultat au moins aussi extrême
que celui observé, en supposant H₀ vraie.

 → p-valeur < α : on rejette H₀ au seuil α
 → p-valeur ≥ α : on ne rejette pas H₀

ATTENTION : p-valeur ≠ probabilité que H₀ soit vraie.

CAS D'UTILISATION ENTREPRISE :
  → Un directeur commercial teste si le nouveau script de vente améliore
    le taux de closing (H₀: μ_new ≤ μ_old vs H₁: μ_new > μ_old).
  → Un contrôleur de gestion teste si les coûts moyens ont dérivé (H₀: μ=μ₀).


────────────────────────────────────────────────────────────────────────────────
2.5 TESTS PARAMÉTRIQUES
────────────────────────────────────────────────────────────────────────────────

■ TEST Z (grande taille d'échantillon ou σ connue)

H₀ : μ = μ₀
Statistique : Z = (X̄ − μ₀) / (σ/√n) ~ N(0,1)

Utilisation : n ≥ 30 (TCL), σ connue ou estimation stable.

■ TEST T DE STUDENT — 1 échantillon

H₀ : μ = μ₀
Statistique : T = (X̄ − μ₀) / (S/√n) ~ t(n−1)

Utilisation : petits échantillons, σ inconnue, données ≈ normales.

■ TEST T — 2 ÉCHANTILLONS INDÉPENDANTS

H₀ : μ₁ = μ₂
Statistique : T = (X̄₁ − X̄₂) / Sp × √(1/n₁ + 1/n₂) ~ t(n₁+n₂−2)

où Sp = √{[(n₁−1)S₁² + (n₂−1)S₂²] / (n₁+n₂−2)}    (variance poolée)

Si les variances sont inégales (test de Welch) :
  T = (X̄₁ − X̄₂) / √(S₁²/n₁ + S₂²/n₂) avec ddl de Welch-Satterthwaite.

■ TEST T APPARIÉ

H₀ : μ_D = 0 (D = X₁ − X₂, différences)
Statistique : T = D̄ / (S_D/√n) ~ t(n−1)

Utilisation : Mesures avant/après sur les mêmes individus.

■ TEST SUR UNE PROPORTION

H₀ : p = p₀
Statistique : Z = (p̂ − p₀) / √(p₀(1−p₀)/n) ~ N(0,1)    (approx.)

■ TEST DE COMPARAISON DE DEUX PROPORTIONS

H₀ : p₁ = p₂
Statistique : Z = (p̂₁ − p̂₂) / √(p̂(1−p̂)(1/n₁+1/n₂))
  où p̂ = (X₁+X₂)/(n₁+n₂) est la proportion poolée.

■ TEST F DE COMPARAISON DE DEUX VARIANCES

H₀ : σ₁² = σ₂²
Statistique : F = S₁²/S₂² ~ F(n₁−1, n₂−1)

CAS D'UTILISATION ENTREPRISE :


                                                                                probabilites_et_statistiques — page 14/19

 → A/B Testing digital : test z ou t sur le taux de conversion (p̂₁ vs p̂₂).
 → RH : les salaires moyens diffèrent-ils entre hommes et femmes (t 2 échantillons) ?
 → Test apparié : productivité avant/après une formation.
 → Test F : la variabilité du délai de livraison a-t-elle changé après refonte logistique ?

EXEMPLE A/B TEST :
  Variante A : 50 conversions / 1000 visiteurs → p̂_A = 5%
  Variante B : 65 conversions / 1000 visiteurs → p̂_B = 6.5%
  p̂ poolé = 115/2000 = 0.0575
  Z = (0.065−0.050) / √(0.0575×0.9425×(2/1000))
    = 0.015 / √(0.0001083) = 0.015 / 0.01041 ≈ 1.44
  p-valeur bilatérale ≈ 0.150 > 0.05 → différence NON significative.


────────────────────────────────────────────────────────────────────────────────
2.6 TESTS NON PARAMÉTRIQUES
────────────────────────────────────────────────────────────────────────────────

Ces tests ne supposent pas de distribution particulière. Plus robustes, moins
puissants que les tests paramétriques équivalents.

■ TEST DU SIGNE

H₀ : médiane = m₀
Statistique : nombre de valeurs > m₀ ~ B(n, 0.5) sous H₀.

■ TEST DE WILCOXON SIGNÉ-RANGÉ (1 ou 2 échantillons appariés)

Basé sur les rangs des différences absolues.
Alternative non-paramétrique au test t apparié.

■ TEST DE MANN-WHITNEY (U)

H₀ : les deux distributions sont identiques.
Alternative non-paramétrique au test t à deux échantillons.

Calcul : U = n₁n₂ + n₁(n₁+1)/2 − R₁   (R₁ = somme des rangs du groupe 1)

■ TEST DE KRUSKAL-WALLIS

Extension de Mann-Whitney à k > 2 groupes.
Alternative non-paramétrique à l'ANOVA.

H = [12/(n(n+1))] × Σᵢ [Rᵢ²/nᵢ] − 3(n+1) ~ χ²(k−1)

■ TEST DE KOLMOGOROV-SMIRNOV

H₀ : les données suivent une distribution donnée (ou deux distributions sont égales).
Statistique : D = max|F_n(x) − F(x)|

■ TEST DU χ² D'INDÉPENDANCE

H₀ : deux variables catégorielles sont indépendantes.
Statistique : χ² = Σᵢⱼ (O_ij − E_ij)² / E_ij ~ χ²((r−1)(c−1))

 O_ij = effectifs observés,    E_ij = effectifs attendus sous H₀ = (ligne_i × col_j) / n

CAS D'UTILISATION ENTREPRISE :
  → Satisfaction client (1 à 5) : comparer deux régions sans supposer normalité.
  → NPS (Net Promoter Score) : Mann-Whitney pour comparer promoteurs/détracteurs.
  → χ² d'indépendance : la fidélité client dépend-elle du genre ?
  → KS test : les retours de produits suivent-ils une loi exponentielle ?


────────────────────────────────────────────────────────────────────────────────
2.7 RÉGRESSION LINÉAIRE
────────────────────────────────────────────────────────────────────────────────

■ MODÈLE SIMPLE

Y = β₀ + β₁X + ε   où ε ~ N(0, σ²) i.i.d.

HYPOTHÈSES (BLUE — Gauss-Markov) :
  (H1) Linéarité : E[Y|X] = β₀ + β₁X
  (H2) Homoscédasticité : Var(ε) = σ² constant


                                                                                probabilites_et_statistiques — page 15/19

 (H3) Indépendance des résidus
 (H4) (Pour les tests) ε ~ N(0,σ²)

ESTIMATEURS MCO (Moindres Carrés Ordinaires) :
  β̂₁ = Σᵢ(Xᵢ−X̄)(Yᵢ−Ȳ) / Σᵢ(Xᵢ−X̄)² = S_{XY} / S_{XX}
  β̂₀ = Ȳ − β̂₁X̄

DÉMONSTRATION de β̂₁ :
  On minimise Q = Σᵢ(Yᵢ − β₀ − β₁Xᵢ)²
  ∂Q/∂β₁ = −2Σᵢ Xᵢ(Yᵢ − β₀ − β₁Xᵢ) = 0
  ∂Q/∂β₀ = −2Σᵢ (Yᵢ − β₀ − β₁Xᵢ) = 0
  De la 2ème : β₀ = Ȳ − β₁X̄
  Substituant dans la 1ère :
  Σᵢ Xᵢ(Yᵢ − (Ȳ−β₁X̄) − β₁Xᵢ) = 0
  Σᵢ Xᵢ(Yᵢ−Ȳ) − β₁Σᵢ Xᵢ(Xᵢ−X̄) = 0
  β̂₁ = Σᵢ(Xᵢ−X̄)(Yᵢ−Ȳ) / Σᵢ(Xᵢ−X̄)² ✓

VARIANCE DE β̂₁ : Var(β̂₁) = σ² / S_{XX}

ESTIMATEUR DE σ² : S² = SCR/(n−2)     où   SCR = Σᵢ(Yᵢ − Ŷᵢ)²

■ COEFFICIENT DE DÉTERMINATION R²

R² = SCE/SCT = 1 − SCR/SCT     ∈ [0,1]

 SCT = Σᵢ(Yᵢ−Ȳ)² (variation totale)
 SCE = Σᵢ(Ŷᵢ−Ȳ)² (variation expliquée)
 SCR = Σᵢ(Yᵢ−Ŷᵢ)² (variation résiduelle)

 SCT = SCE + SCR

R² mesure la proportion de variance de Y expliquée par X.

■ TEST DE SIGNIFICATION

H₀ : β₁ = 0
T = β̂₁ / SE(β̂₁) ~ t(n−2)    où SE(β̂₁) = S / √S_{XX}

■ RÉGRESSION MULTIPLE

Y = β₀ + β₁X₁ + β₂X₂ + ... + βₖXₖ + ε

En notation matricielle : Y = Xβ + ε
  β̂ = (XᵀX)⁻¹ Xᵀ Y

R² ajusté : R²_adj = 1 − [(1−R²)(n−1)/(n−k−1)]
  → Pénalise les variables inutiles.

■ DIAGNOSTIC DES RÉSIDUS

 • Graphique résidus vs valeurs ajustées : détecter hétéroscédasticité.
 • QQ-plot : tester normalité des résidus.
 • Graphique résidus vs ordre : détecter autocorrélation.
 • Test Durbin-Watson : H₀ d'absence d'autocorrélation.
 • Facteur d'inflation de variance (VIF) : détecter multicolinéarité.
   VIF_j = 1/(1−Rⱼ²) > 10 → problème de multicolinéarité.

CAS D'UTILISATION ENTREPRISE :
  → Prévision des ventes en fonction du budget publicitaire.
    β̂₁ = 2.3 → chaque euro supplémentaire génère 2.3€ de CA en moyenne.
  → Tarification immobilière : prix ~ surface + étage + distance gare + ...
  → Modèle de mix marketing : quels canaux génèrent le plus de revenus ?
  → Prédiction du churn : durée_contrat ~ satisfaction + nb_incidents + ancienneté


────────────────────────────────────────────────────────────────────────────────
2.8 ANALYSE DE LA VARIANCE (ANOVA)
────────────────────────────────────────────────────────────────────────────────

■ ANOVA À UN FACTEUR

Hypothèse : k groupes, chaque groupe i a nᵢ observations Yᵢⱼ.

Modèle : Yᵢⱼ = μ + αᵢ + εᵢⱼ
  μ = moyenne générale


                                                                               probabilites_et_statistiques — page 16/19

 αᵢ = effet du groupe i (Σ αᵢ = 0)
 εᵢⱼ ~ N(0,σ²) i.i.d.

H₀ : μ₁ = μ₂ = ... = μₖ (toutes les moyennes sont égales)
H₁ : au moins deux moyennes diffèrent.

DÉCOMPOSITION DE LA VARIANCE :
  SCT = SC_entre + SC_intra

 SC_entre = Σᵢ nᵢ(Ȳᵢ. − Ȳ..)²     (ddl = k−1)
 SC_intra = Σᵢ Σⱼ (Yᵢⱼ − Ȳᵢ.)²    (ddl = n−k)
 SCT      = Σᵢ Σⱼ (Yᵢⱼ − Ȳ..)²    (ddl = n−1)

STATISTIQUE F :
  F = (SC_entre/(k−1)) / (SC_intra/(n−k)) = MS_entre / MS_intra ~ F(k−1, n−k)

TABLEAU ANOVA :
  Source        | SS         | ddl   | MS             | F
  ─────────────┼─────────────┼───────┼────────────────┼──────
  Entre groupes| SC_entre    | k−1   | MS_entre       | F
  Intra groupes| SC_intra    | n−k   | MS_intra       |
  Total         | SCT        | n−1   |                |

TESTS POST-HOC (si H₀ rejetée) :
  → Tukey HSD, Bonferroni, Scheffé : identifier quels groupes diffèrent.

■ ANOVA À DEUX FACTEURS

Modèle : Yᵢⱼₖ = μ + αᵢ + βⱼ + (αβ)ᵢⱼ + εᵢⱼₖ
  Permet de tester l'effet de deux facteurs et leur interaction.

CAS D'UTILISATION ENTREPRISE :
  → Comparer les ventes moyennes de 4 équipes commerciales.
    F > F_{0.05}(3, 96) → au moins une équipe performe différemment.
  → Tester l'effet de 3 niveaux de prix et 2 canaux de distribution (ANOVA 2 facteurs).
  → Comparer l'efficacité de 5 formations sur la productivité.
  → Test clinique : comparer 3 traitements sur 4 groupes d'âge.


────────────────────────────────────────────────────────────────────────────────
2.9 CORRÉLATION
────────────────────────────────────────────────────────────────────────────────

■ COEFFICIENT DE CORRÉLATION DE PEARSON

 r = Cov(X,Y) / (σ_X × σ_Y) = S_{XY} / (S_X × S_Y)

 r ∈ [−1, 1]
 • r = 1 : corrélation parfaite positive
 • r = 0 : aucune corrélation linéaire
 • r = −1 : corrélation parfaite négative

ESTIMATION :
  r̂ = Σᵢ(Xᵢ−X̄)(Yᵢ−Ȳ) / √[Σᵢ(Xᵢ−X̄)² × Σᵢ(Yᵢ−Ȳ)²]

TEST DE SIGNIFICATION :
H₀ : ρ = 0
  T = r̂√(n−2) / √(1−r̂²) ~ t(n−2)

TRANSFORMATION DE FISHER (pour IC sur ρ) :
  z = arctanh(r̂) = (1/2)ln[(1+r̂)/(1−r̂)] ~ N(atanh(ρ), 1/(n−3))

■ CORRÉLATION DE SPEARMAN (non paramétrique)

 rs = 1 − [6Σᵢdᵢ²] / [n(n²−1)]

 où dᵢ = rang(Xᵢ) − rang(Yᵢ)

Résistante aux valeurs aberrantes, valable pour données ordinales.

MISE EN GARDE — CORRÉLATION ≠ CAUSALITÉ :
  • La corrélation mesure l'association linéaire, pas la cause à effet.
  • Variables confondantes : une 3ème variable peut expliquer la corrélation.
  • Causalité inverse possible.
  • Corrélations fallacieuses (spurious correlations).


                                                                                probabilites_et_statistiques — page 17/19

CAS D'UTILISATION ENTREPRISE :
  → Corrélation entre budget pub et CA : r̂ = 0.85, T=12.3, p<0.001 → significative.
  → Corrélation entre satisfaction employé et productivité.
  → Finance : corrélation entre rendements de deux actifs → diversification.
  → Corrélation entre NPS et taux de réachat clients.


────────────────────────────────────────────────────────────────────────────────
2.10 PUISSANCE D'UN TEST ET TAILLE D'ÉCHANTILLON
────────────────────────────────────────────────────────────────────────────────

■ DÉFINITIONS

 Puissance = 1 − β = P(rejeter H₀ | H₁ vraie)

Facteurs qui augmentent la puissance :
  • Augmenter n (réduire l'erreur standard)
  • Augmenter α (accepter plus de faux positifs)
  • Réduire σ (réduire la variabilité)
  • Augmenter l'effet réel |μ₁ − μ₀| (effet plus large)

■ TAILLE D'EFFET (Cohen's d)

 d = |μ₁ − μ₀| / σ

Conventions de Cohen :
  d = 0.2 → petit effet
  d = 0.5 → effet moyen
  d = 0.8 → grand effet

■ CALCUL DE LA TAILLE D'ÉCHANTILLON (test t bilatéral)

Pour atteindre puissance 1−β au seuil α :
  n ≈ (z_{α/2} + z_β)² / d²

Où z_β = quantile 1−β de N(0,1).
  Puissance 80% → z_β = 0.842
  Puissance 90% → z_β = 1.282
  Puissance 95% → z_β = 1.645

EXEMPLE :
  α=5% (z_{0.025}=1.96), Puissance=80% (z_{0.8}=0.842), d=0.5.
  n = (1.96 + 0.842)² / 0.25 = 7.849 / 0.25 ≈ 32 par groupe.

■ ANALYSE DE PUISSANCE A POSTERIORI

 Après une étude : quelle était la puissance pour l'effet observé ?
 Utile pour interpréter les résultats non significatifs.
 (Un test non significatif avec faible puissance est peu informatif.)

■ CORRECTION POUR TESTS MULTIPLES

Quand on réalise m tests simultanément, le risque global d'erreur I s'emballe.

MÉTHODE DE BONFERRONI :
  Rejeter H₀ᵢ si p-valeur_i < α/m.
  Très conservatrice.

MÉTHODE DE BENJAMINI-HOCHBERG (contrôle du FDR) :
  FDR (False Discovery Rate) : proportion de faux positifs parmi les rejets.
  Moins conservatrice, préférée en génomique et big data.

CAS D'UTILISATION ENTREPRISE :
  → Avant de lancer un A/B test coûteux, calculer n pour 80% de puissance.
    Si d=0.3 (petit effet), α=5% : n=(1.96+0.842)²/0.09≈87 par groupe.
  → Analyse de biomarqueurs : 10 000 tests → correction Benjamini-Hochberg.
  → Sondage marketing : combien de répondants pour détecter un lift de +5% ?
  → Essai clinique : FDA exige souvent puissance ≥ 80% à α=5%.


================================================================================
                     SYNTHÈSE — TABLEAU DE RÉFÉRENCE
================================================================================



                                                                                 probabilites_et_statistiques — page 18/19

LOIS DISCRÈTES
──────────────────────────────────────────────────────────────────────────
Loi              | Paramètres | E[X]      | Var(X)         | Cas d'usage
─────────────────┼────────────┼───────────┼────────────────┼─────────────
Bernoulli(p)     | p          | p         | p(1−p)         | Oui/Non
Binomiale(n,p)   | n, p       | np        | np(1−p)        | Succès sur n
Poisson(λ)       | λ          | λ         | λ              | Événements rares
Géométrique(p)   | p          | 1/p       | (1−p)/p²       | 1er succès
Hypergéométrique | N,K,n      | nK/N      | corrigée       | Sans remise
Binomiale Nég(r,p)| r, p      | r(1−p)/p | r(1−p)/p²      | r succès

LOIS CONTINUES
──────────────────────────────────────────────────────────────────────────────
Loi              | Paramètres | E[X]         | Var(X)          | Cas d'usage
─────────────────┼────────────┼──────────────┼─────────────────┼────────────
Uniforme(a,b)    | a, b       | (a+b)/2      | (b−a)²/12       | Équiprobable
Normale(μ,σ²)    | μ, σ²      | μ            | σ²              | TCL, mesures
Exponentielle(λ) | λ          | 1/λ          | 1/λ²            | Durée de vie
Gamma(α,β)       | α, β       | α/β          | α/β²            | Sommes exp
Beta(α,β)        | α, β       | α/(α+β)      | complexe        | Proportions
Weibull(k,λ)     | k, λ       | λΓ(1+1/k)    | complexe        | Fiabilité
Chi-deux(n)      | n          | n            | 2n              | Tests variances
Student t(n)     | n          | 0 (n>1)      | n/(n−2) (n>2) | Tests moyennes
Fisher F(d₁,d₂) | d₁, d₂     | d₂/(d₂−2)   | complexe        | ANOVA
Log-Normale(μ,σ²)| μ, σ²     | e^(μ+σ²/2) | complexe         | Revenus, prix

TESTS STATISTIQUES
──────────────────────────────────────────────────────────────────────────────
Test             | Hypothèse       | Statistique       | Loi sous H₀
─────────────────┼─────────────────┼───────────────────┼────────────
z-test (μ)       | μ = μ₀          | (X̄−μ₀)/(σ/√n)   | N(0,1)
t-test 1 éch     | μ = μ₀          | (X̄−μ₀)/(S/√n)   | t(n−1)
t-test 2 éch     | μ₁ = μ₂         | (X̄₁−X̄₂)/Sp√... | t(n₁+n₂−2)
t-test apparié   | μ_D = 0         | D̄/(S_D/√n)       | t(n−1)
z-test prop.     | p = p₀          | (p̂−p₀)/√(...)    | N(0,1)
F-test variance | σ₁² = σ₂²        | S₁²/S₂²           | F(n₁−1,n₂−1)
χ²-test indép.   | indépendance    | Σ(O−E)²/E         | χ²((r−1)(c−1))
ANOVA 1 facteur | μ₁=...=μₖ       | MS_entre/MS_intra | F(k−1,n−k)


================================================================================
                         FIN DU DOCUMENT
================================================================================

Auteur   : Claude (Anthropic)
Date     : Mars 2026
Niveau   : Avancé — Master / Professionnel
Usage    : Formation interne, référence analytique, data science

NOTE : Ce document est une synthèse pédagogique. Pour les applications critiques
(modèles réglementaires, études cliniques, décisions financières), consultez des
statisticiens professionnels et des références académiques spécialisées.
================================================================================




                                                                                 probabilites_et_statistiques — page 19/19
```
