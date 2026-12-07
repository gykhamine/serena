```text

════════════════════════════════════════════════════════════════════
              BESOINS MÉTIER — MICROFINANCE
      Ce qu'il faut connaître pour intervenir dans ce secteur
                          Leçon 31
════════════════════════════════════════════════════════════════════

  « La microfinance prête à ceux que la banque refuse.
    Elle décide sur des données imparfaites, des profils
    atypiques, et des montants qui semblent petits mais
    qui changent des vies. L'analyse y est un acte
    à la fois financier et humain. »


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE I — COMPRENDRE LE SECTEUR
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── CE QU'EST LA MICROFINANCE ────────────────────────────────────

La microfinance désigne l'ensemble des services financiers
— crédit, épargne, assurance, transferts — proposés à
des personnes exclues du système bancaire traditionnel.
Elle s'adresse aux micro-entrepreneurs, aux travailleurs
informels, aux populations à faibles revenus, et aux
personnes sans historique bancaire suffisant.

Le microcrédit est le produit central. Il s'agit de
prêts de petits montants — de quelques centaines à
quelques dizaines de milliers d'euros — accordés sans
les garanties habituellement exigées par les banques.
En France, le microcrédit professionnel finance la
création ou le développement de très petites entreprises.
Le microcrédit personnel finance des projets de vie
pour des personnes en difficulté d'insertion.

Les acteurs principaux en France sont l'ADIE (Association
pour le Droit à l'Initiative Économique), France Active,
Initiative France, et les coopératives de crédit à
vocation sociale. À l'international, les IMF (Institutions
de Micro Finance) et les fintechs de microcrédit mobile
dominent les marchés émergents.

La spécificité fondamentale de la microfinance est
d'évaluer des risques de crédit sur des profils pour
lesquels les données classiques — revenus stables,
historique bancaire, patrimoine — sont absentes ou
insuffisantes. C'est précisément là que la data science
apporte sa valeur la plus distinctive.


── LES ACTEURS ET LEURS LOGIQUES ────────────────────────────────

Le directeur général ou directeur exécutif pilote
la mission sociale et la viabilité financière. Ces
deux objectifs sont parfois en tension — accepter plus
de risque pour inclure davantage, ou resserrer les
critères pour améliorer le taux de remboursement.
Ses indicateurs prioritaires sont le PAR, le taux
de remboursement, le volume de prêts accordés,
et les indicateurs d'impact social.

Le responsable du portefeuille ou responsable des risques
pilote la qualité du portefeuille de prêts. Il surveille
les retards, les défauts, et les concentrations de
risque. C'est ton interlocuteur opérationnel pour
tout ce qui touche à l'analyse du risque de crédit.

Le chargé de prêt ou loan officer est l'agent de terrain
qui instruit les dossiers, rencontre les demandeurs,
évalue le projet, et décide ou recommande l'octroi.
Sa qualité de jugement est un facteur de performance
clé — et une variable importante à analyser. Des taux
de remboursement significativement différents entre
chargés de prêt révèlent des pratiques d'instruction
différentes.

Le responsable du suivi et de l'impact collecte les
données post-prêt sur la situation des bénéficiaires.
Il produit les rapports d'impact pour les bailleurs
de fonds. C'est un interlocuteur clé pour les analyses
d'évaluation d'impact.


── LE VOCABULAIRE INDISPENSABLE ─────────────────────────────────

Le PAR (Portfolio At Risk) est la valeur des prêts
avec des impayés supérieurs à un seuil défini — généralement
30 jours — exprimée en pourcentage du portefeuille
total. C'est l'indicateur de risque standard universel
en microfinance. Un PAR30 inférieur à 5% est généralement
satisfaisant. Au-delà de 10%, l'institution est en
difficulté.

Le taux de remboursement ou taux de recouvrement mesure
la proportion des montants prêtés effectivement remboursés
à l'échéance. C'est l'indicateur de performance opérationnel
central du point de vue de la direction.

Le taux de perte ou taux de défaut net mesure la proportion
des créances définitivement irrécouvrables après toutes
les actions de recouvrement. C'est le coût réel du
risque de crédit qui s'impute sur la rentabilité.

Le scoring crédit est l'évaluation quantitative du
risque de non-remboursement d'un demandeur. En microfinance,
il doit intégrer des variables alternatives — comportement
de paiement des loyers et factures, stabilité de
résidence, réseau social, qualité du projet — en l'absence
de données bancaires classiques.

Le loan officer performance ou performance du chargé
de prêt agrège le taux de remboursement, le volume
d'instruction, et la qualité des dossiers des prêts
accordés par chaque agent. Cet indicateur est sensible
à gérer humainement mais analytiquement très révélateur.

L'OSS (Operational Self-Sufficiency) mesure si l'institution
couvre ses charges opérationnelles par ses revenus
d'intérêts. Un OSS supérieur à 100% signifie que
l'institution est opérationnellement autonome. En dessous,
elle dépend des subventions pour survivre.

L'impact social désigne les effets mesurables du microcrédit
sur la situation des bénéficiaires — emplois créés
ou pérennisés, revenus améliorés, sortie de précarité,
inclusion financière. C'est un indicateur spécifique
à ce secteur sans équivalent dans la finance classique.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE II — LES DONNÉES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── LES SOURCES DE DONNÉES ───────────────────────────────────────

Le portefeuille de prêts contient pour chaque crédit
le montant accordé, la durée, le taux d'intérêt, les
échéances planifiées, les paiements reçus, les retards
avec leur ancienneté, et l'historique complet des
actions de recouvrement. C'est la source analytique
centrale pour tout ce qui touche au risque et à la
performance du portefeuille.

Le dossier emprunteur contient les informations collectées
lors de l'instruction — situation personnelle et familiale,
secteur d'activité, description du projet, revenus
estimés, dépenses, charges, garanties éventuelles,
et évaluation qualitative du chargé de prêt. Ces données
sont souvent hétérogènes selon les agents et les périodes.

Les données de remboursement enregistrent chaque paiement
reçu avec sa date et son montant, les retards constatés,
les relances effectuées par quel canal, les arrangements
de paiement accordés. Elles constituent la base de
la détection précoce des difficultés.

Les données alternatives sont particulièrement précieuses
en microfinance parce qu'elles compensent l'absence
de données bancaires classiques. Comportement de paiement
des loyers et factures d'énergie, durée à l'adresse
actuelle, ancienneté dans le même emploi ou activité,
taille et qualité du réseau de garants, participation
à des groupes d'épargne ou associations, historique
dans la structure d'accompagnement. Ces variables
prédisent souvent le remboursement mieux que les
variables financières classiques sur ces profils.

Les données d'impact — situation du bénéficiaire
6 mois et 18 mois après le prêt, emplois créés ou
maintenus, évolution du revenu estimé, accès à d'autres
services financiers — sont collectées lors de suivis
périodiques. Elles servent au reporting des bailleurs
et à l'évaluation de l'efficacité sociale.


── LES SYSTÈMES D'INFORMATION ───────────────────────────────────

Les logiciels de gestion de portefeuille dédiés —
Mambu, Musoni, MifOS, LMCS — sont utilisés par les
institutions les plus structurées. Ils exportent leurs
données en CSV ou via API et produisent des rapports
standards de portefeuille.

Les structures plus petites gèrent parfois leur portefeuille
dans des tableaux Excel complexes ou dans des bases
Access maison. Ces systèmes artisanaux ont une qualité
de données très variable selon les pratiques de saisie.

Le CRM de gestion des prospects et emprunteurs est
souvent un outil généraliste adapté — Salesforce,
HubSpot — plutôt qu'un outil dédié microfinance.

Dans les IMF des pays émergents, les données mobiles
sont des sources alternatives majeures. L'historique
de transactions via M-Pesa, Orange Money, ou Wave
est un des meilleurs prédicteurs de remboursement
disponibles sur ces marchés.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE III — LES BESOINS STRATÉGIQUES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── SCORING ET DÉCISION D'OCTROI ─────────────────────────────────

Le développement d'un modèle de scoring adapté aux
profils spécifiques de l'institution est l'application
de data science à plus fort impact en microfinance.
Il standardise l'évaluation du risque, réduit les biais
individuels des chargés de prêt, et améliore la précision
des décisions d'octroi tout en documentant la logique
décisionnelle.

Le scoring microfinance doit intégrer les variables
alternatives décrites plus haut. Les modèles classiques
de scoring bancaire basés sur les revenus et le patrimoine
sont inadaptés et discriminants par construction.

La calibration de l'équilibre entre inclusion et risque
est critique. Un modèle trop restrictif exclut des
emprunteurs qui auraient remboursé — ce qui viole la
mission sociale. Un modèle trop permissif augmente
le taux de défaut et menace la viabilité financière.
Cet équilibre est une décision de gouvernance avant
d'être une décision technique.

La comparaison des prédictions du modèle avec les
décisions réelles des chargés de prêt révèle les biais
systémiques dans les pratiques d'instruction — biais
de genre, d'origine géographique, de secteur d'activité.
Cette analyse est politiquement sensible mais analytiquement
précieuse.


── PILOTAGE DU PORTEFEUILLE ─────────────────────────────────────

Le tableau de bord du portefeuille en temps réel
est le livrable opérationnel le plus demandé. Il affiche
le PAR par tranche d'ancienneté (PAR7, PAR30, PAR90),
la concentration du risque par secteur d'activité
et par zone géographique, l'évolution mensuelle des
indicateurs, et les prêts dont le statut a changé
depuis le dernier reporting.

La détection précoce des défauts identifie les emprunteurs
dont le comportement de remboursement signale un risque
croissant avant le défaut avéré. Un premier retard
de quelques jours, suivi d'un arrangement de paiement,
suivi d'un deuxième retard dans les 60 jours — ce
pattern est très prédictif d'un défaut futur. L'alerter
tôt permet une action ciblée au bon moment.

L'analyse de la concentration du portefeuille révèle
les expositions excessives. Un portefeuille concentré
à 40% sur un secteur d'activité spécifique — restauration,
taxi, textile — est vulnérable à un choc sectoriel.
La diversification est un objectif de risque autant
qu'un objectif social.

L'analyse des vintages compare le comportement de
remboursement des cohortes de prêts accordés à différentes
périodes. Si les prêts accordés au second semestre
d'une année ont un PAR significativement plus élevé,
quelque chose a changé dans les pratiques d'instruction
ou dans le contexte économique.


── MESURE ET REPORTING D'IMPACT SOCIAL ──────────────────────────

La mesure de l'impact social est une obligation croissante
pour accéder aux financements publics et philanthropiques.
Les bailleurs exigent des preuves quantifiées de l'efficacité
sociale des institutions qu'ils soutiennent.

L'analyse des trajectoires des bénéficiaires compare
leur situation avant et après le crédit sur les indicateurs
d'impact définis. La difficulté est de distinguer l'effet
propre du microcrédit de l'évolution spontanée. Les
méthodes d'évaluation d'impact rigoureuses — différence-en-
différences, appariement par score de propension — sont
des applications directes de la data science.

L'analyse de la récurrence des prêts — proportion
d'emprunteurs qui reviennent pour un deuxième puis
un troisième crédit, avec des montants croissants —
est un indicateur indirect de satisfaction et de
transformation positive de la situation économique.

Le reporting standardisé selon les cadres IRIS+, SROI,
ou les indicateurs définis par les bailleurs spécifiques
est souvent une obligation contractuelle. Son automatisation
économise des jours de travail manuel par trimestre.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE IV — LES BESOINS OPÉRATIONNELS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── RECOUVREMENT CIBLÉ ───────────────────────────────────────────

L'analyse prédictive du risque de défaut par emprunteur
permet de prioriser les actions de recouvrement sur
les dossiers à plus haute probabilité de non-remboursement.
Appeler en priorité les emprunteurs dont le modèle
signale un risque croissant — avant même le premier
retard — est beaucoup plus efficace que d'appeler
tous les retards dans l'ordre de leur ancienneté.

La segmentation des retards par cause probable — difficulté
économique conjoncturelle, problème de trésorerie
temporaire, mauvaise volonté — guide le type d'action.
Un emprunteur en difficulté économique réelle mérite
un arrangement de paiement. Un emprunteur qui évite
les contacts mérite une relance plus directe.

Le suivi de l'efficacité des actions de recouvrement
par type de contact, par chargé de recouvrement, et
par profil d'emprunteur permet d'optimiser les méthodes
et les ressources allouées.


── PERFORMANCE DES CHARGÉS DE PRÊT ─────────────────────────────

L'analyse comparée des taux de remboursement par chargé
de prêt, ajustée du profil de risque des dossiers
instruits, révèle les différences de qualité d'instruction.
Cette analyse est sensible — elle évalue des personnes —
et doit être présentée avec beaucoup de pédagogie
et une approche formative plutôt que sanctionnante.

L'analyse des biais de sélection par agent identifie
si certains chargés de prêt favorisent systématiquement
certains profils d'emprunteurs (secteur, genre, zone
géographique) au détriment d'autres. Ces biais peuvent
être inconscients mais leurs effets sur la mission
d'inclusion sont réels.

La formation ciblée des chargés de prêt sur les patterns
de risque que l'analyse révèle est l'utilisation la
plus constructive de ces données. Montrer à un agent
que ses dossiers sur un secteur spécifique ont un
taux de défaut deux fois plus élevé que la moyenne
est une information pédagogique, pas une sanction.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE V — LES INDICATEURS CLÉS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Le PAR30 et PAR90 — part du portefeuille avec retard
de plus de 30 et 90 jours. Objectifs respectifs inférieurs
à 5% et 3%.

Le taux de remboursement global et par cohorte de prêts.
Objectif supérieur à 95% en microcrédit professionnel.

Le taux de perte nette — créances définitivement perdues
après recouvrement. Objectif inférieur à 3%.

L'OSS — couverture des charges opérationnelles par
les revenus d'intérêts. Objectif supérieur à 100%.

Le volume de prêts accordés et décaissés par période —
indicateur de croissance de l'activité.

Le nombre de bénéficiaires actifs et nouveaux par
période — indicateur d'inclusion et de portée sociale.

Le nombre d'emplois créés ou maintenus par les projets
financés — indicateur d'impact économique.

Le taux de renouvellement des prêts — proportion
d'emprunteurs qui reviennent pour un nouveau crédit
après remboursement complet.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE VI — COMMENT ENTRER ET CONVAINCRE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── LES PORTES D'ENTRÉE ──────────────────────────────────────────

La direction générale est accessible dans les structures
de taille moyenne qui n'ont pas d'analyste interne.
Un rendez-vous via une introduction du réseau associatif
ou financier est la voie la plus directe.

Les réseaux nationaux — ADIE, France Active, Initiative
France — ont des directions nationales qui coordonnent
plusieurs centaines d'antennes locales. Une solution
développée pour le réseau national se déploie dans
tous les points de contact simultanément.

Les bailleurs et investisseurs à impact (Bpifrance,
fondations privées, fonds d'impact) sont des prescripteurs
puissants. Une introduction par un bailleur ouvre
des portes que la prospection directe n'ouvre pas.


── LES ARGUMENTS QUI RÉSONNENT ──────────────────────────────────

La détection précoce. "Sur votre portefeuille actuel,
je peux identifier les emprunteurs à risque de défaut
dans les 60 jours avec une précision de 75 à 80%.
Cette alerte précoce permet une intervention au bon
moment et peut réduire votre PAR30 de 15 à 25%."

L'automatisation du reporting bailleurs. "La production
de vos rapports trimestriels aux bailleurs prend combien
de jours de travail ? Je peux l'automatiser avec
des données fraîches à chaque rapport et libérer
ce temps pour l'accompagnement des emprunteurs."

Le scoring adapté à vos profils. "Votre taux de défaut
peut être réduit sans réduire votre taux d'inclusion
par un modèle qui utilise les bons indicateurs pour
vos profils d'emprunteurs. Je peux construire ce
modèle sur vos données historiques en 6 semaines."


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  VÉRITÉS DU TERRAIN
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

La tension entre mission sociale et viabilité financière
est permanente et fondamentale en microfinance. Tout
modèle que tu proposes doit être évalué à l'aune des
deux objectifs. Un scoring plus précis qui exclut
des personnes qui auraient remboursé contredit la
mission. Un scoring trop permissif menace la survie
de l'institution. Formule toujours tes recommandations
en présentant cet équilibre explicitement.

Les données sont souvent hétérogènes et incomplètes
parce que les profils sont atypiques par définition.
Les dossiers anciens sont moins bien documentés que
les récents. Les chargés de prêt ne saisissent pas
tous les mêmes champs avec la même rigueur. La valeur
de l'analyste est de trouver du signal dans ce bruit
imparfait.

L'impact de ce travail est différent de tous les
autres secteurs. Améliorer le taux de remboursement
de 3 points dans une IMF, c'est permettre à l'institution
de prêter à 15% de bénéficiaires supplémentaires avec
les mêmes ressources. Ce sont des vies qui changent.

════════════════════════════════════════════════════════════════════
```
