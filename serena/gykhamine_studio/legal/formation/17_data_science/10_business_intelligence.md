```text
════════════════════════════════════════════════════════════════════
              APPLIQUER LA BUSINESS INTELLIGENCE
         De la donnée brute à l'intelligence opérationnelle
                          Leçon 21
════════════════════════════════════════════════════════════════════

 « La BI n'est pas un outil. C'est une culture.
   Les outils changent. La culture, elle, transforme
   une organisation de l'intérieur. »


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE I — CE QU'EST VRAIMENT LA BI
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── DÉFINITION OPÉRATIONNELLE ────────────────────────────────────

La Business Intelligence est l'ensemble des processus,
technologies, et pratiques qui transforment des données
brutes en informations exploitables pour soutenir les
décisions d'une organisation. Ce n'est pas simplement
produire des graphiques — c'est créer une capacité
organisationnelle durable à voir, comprendre, et agir
sur les données.

La BI répond à quatre questions dans cet ordre précis.
Ce qui s'est passé — analyse descriptive rétrospective.
Pourquoi c'est arrivé — analyse diagnostique des causes.
Ce qui va se passer — analyse prédictive prospective.
Ce qu'on devrait faire — analyse prescriptive et aide
à la décision.

Beaucoup d'organisations s'arrêtent à la première question
et appellent ça de la BI. La vraie valeur commence à la
deuxième et se réalise pleinement à la quatrième.


── BI VS DATA SCIENCE — LA DISTINCTION QUI COMPTE ───────────────

La BI est orientée vers le passé et le présent. Elle mesure,
consolide, et présente ce qui s'est passé pour que les
décideurs comprennent l'état actuel de l'activité. Elle
s'appuie sur des données structurées, des indicateurs
définis, et des rafraîchissements réguliers.

La Data Science est orientée vers le futur et l'inconnu.
Elle modélise, prédit, et découvre des patterns non évidents
dans des données parfois non structurées. Elle répond
à des questions que l'organisation n'a pas encore posées.

En pratique, les deux se complètent. La BI fournit les
fondations — des données propres, des indicateurs fiables,
une culture de la mesure. La Data Science construit dessus
pour aller plus loin. Un projet de Data Science livré dans
une organisation sans culture BI échouera presque toujours
à l'adoption.


── LES COUCHES DE L'ARCHITECTURE BI ─────────────────────────────

La couche source regroupe tous les systèmes qui produisent
des données : ERP, CRM, e-commerce, outils métier, fichiers
Excel, APIs externes. Ces sources sont hétérogènes, souvent
incohérentes entre elles, et constituent la matière première
brute de toute la chaîne.

La couche ETL transforme les données sources en données
utilisables. Extraction, nettoyage, normalisation, enrichissement.
C'est là que vivent les 80% du travail réel — et c'est
ce que le client ne voit jamais.

La couche stockage est l'entrepôt de données — Data Warehouse
ou Data Lake selon le volume et la nature des données.


                                                                       21_business_intelligence — page 1/5

C'est la mémoire centralisée et historisée de l'organisation.
Sans elle, chaque rapport repart de zéro depuis les sources.

La couche sémantique traduit les données techniques en
langage métier. Elle définit les métriques, les dimensions,
les règles de calcul de façon partagée et cohérente entre
tous les utilisateurs. C'est le glossaire vivant de
l'organisation.

La couche présentation est ce que les utilisateurs voient :
dashboards, rapports, alertes. C'est la partie la plus
visible — et la moins importante techniquement. Un beau
dashboard sur des fondations fragiles est un mensonge bien
présenté.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE II — METTRE EN PLACE UNE BI
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── ÉTAPE 1 : CARTOGRAPHIER LES DÉCISIONS ────────────────────────

Commence par les décisions, jamais par les données.
Quelles décisions l'organisation prend-elle régulièrement ?
Qui les prend ? Sur quelle base sont-elles prises aujourd'hui ?
Quelle information manque pour les prendre mieux ?

Une BI qui répond à des décisions réelles sera utilisée.
Une BI construite sur "quelles données on a" ne le sera pas.
L'erreur classique est de commencer par l'inventaire des
données disponibles plutôt que par les besoins décisionnels.

Établis une liste priorisée de cinq à dix décisions clés
de l'organisation. Pour chacune, identifie les indicateurs
nécessaires, la fréquence de mise à jour requise, et le
format de présentation adapté au décideur concerné.


── ÉTAPE 2 : DÉFINIR LES INDICATEURS ────────────────────────────

Un indicateur mal défini est pire qu'un indicateur absent.
Il crée l'illusion de la mesure tout en produisant des
discussions sans fin sur les chiffres plutôt que sur ce
qu'ils impliquent.

Chaque indicateur doit avoir un nom, une définition précise,
une formule de calcul explicite, une source de données,
une fréquence de mise à jour, un responsable, une cible,
et une valeur de référence historique.

Distingue les indicateurs de résultat — ce qui s'est passé,
mesurable après coup — et les indicateurs avancés — ce qui
prédit le résultat futur, mesurable maintenant. Les premiers
mesurent la performance passée. Les seconds permettent
d'agir avant que la performance soit acquise ou perdue.


── ÉTAPE 3 : CONSTRUIRE LA COUCHE DE DONNÉES ────────────────────

Avant tout dashboard, il faut des données fiables, cohérentes,
et accessibles. Cette étape est la plus longue, la moins
visible, et la plus critique.

Identifie les tables sources pour chaque indicateur.
Documente les règles de jointure, les règles de filtrage,
et les règles de calcul. Teste chaque calcul sur un
échantillon dont tu connais le résultat attendu. Si le
chiffre d'affaires calculé ne correspond pas au chiffre
de la comptabilité, l'erreur est dans ta logique, pas
dans la comptabilité.

Construis une couche de données intermédiaire propre et
stable — un ensemble de tables ou de vues SQL qui calculent
les indicateurs de façon cohérente. Tout le reporting se


                                                                     21_business_intelligence — page 2/5

construit ensuite depuis cette couche, jamais directement
depuis les sources.


── ÉTAPE 4 : CONCEVOIR LES TABLEAUX DE BORD ─────────────────────

Un tableau de bord est une réponse à une question, pas
une démonstration de toutes les données disponibles.
Commence par la question, construis le minimum de visuels
nécessaires pour y répondre.

La règle des trois niveaux. Le niveau stratégique donne
une vision globale en un coup d'oeil — cinq KPIs maximum,
avec variation par rapport à la référence. Le niveau
tactique permet de comprendre ce qui se passe derrière
les KPIs — décomposition par dimension, analyse des
tendances. Le niveau opérationnel permet d'agir — listes
d'actions, alertes, détail transaction par transaction.

Ne construis pas ces trois niveaux dans le même tableau de
bord. Construis trois outils différents pour trois usages
différents. Un directeur général et un responsable commercial
n'ont pas besoin du même outil — même s'ils regardent
les mêmes indicateurs.


── ÉTAPE 5 : DÉPLOYER ET FORMER ─────────────────────────────────

La phase de déploiement est celle où la plupart des projets
BI échouent. Le livrable technique est prêt mais l'organisation
n'est pas prête à l'utiliser. Former les utilisateurs à
lire et interpréter les données est aussi important que
construire les visuels.

Commence par les utilisateurs les plus motivés — les
early adopters qui vont porter le changement dans leur
équipe. Leurs succès précoces créent la traction pour
les autres.

Crée un guide de lecture pour chaque tableau de bord :
comment lire cet indicateur, que faire quand il est vert,
que faire quand il est rouge, quelles questions se poser
quand une valeur semble anormale. Ce guide transforme
un outil passif en outil actif.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE III — LES INDICATEURS PAR DOMAINE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── PERFORMANCE COMMERCIALE ──────────────────────────────────────

Chiffre d'affaires total, par segment, par région, par
commercial, par canal. Évolution vs N-1 et vs budget.

Taux de conversion par étape du funnel. Durée du cycle
de vente. Panier moyen. Nombre de nouvelles opportunités
ouvertes par période. Taux de closing. Pipeline pondéré.

Indicateurs avancés : nombre de rendez-vous planifiés,
volume de propositions envoyées, taux de réponse aux
relances. Ces chiffres prédisent le CA des semaines
suivantes bien avant qu'il soit connu.


── RÉTENTION ET SATISFACTION CLIENT ─────────────────────────────

Taux de rétention par cohorte et par segment. Taux de churn
mensuel et annuel. Valeur vie client par segment. Coût
d'acquisition client par canal. Ratio LTV/CAC par source.

Net Promoter Score et évolution mensuelle. Taux de
réachat. Délai entre deux achats. Nombre de produits
par client. Indice d'engagement par segment.


                                                                     21_business_intelligence — page 3/5

L'indicateur le plus précieux : le taux de churn à 90 jours
par cohorte d'acquisition. Il révèle si les clients récents
se comportent différemment des anciens — et donc si
quelque chose a changé dans l'acquisition ou dans le produit.


── PERFORMANCE OPÉRATIONNELLE ───────────────────────────────────

Temps de cycle de bout en bout par processus. Taux d'erreur
par étape. Délai de traitement des demandes. Taux d'utilisation
des ressources. Coût par unité produite ou traitée.

Pour l'industrie : TRS, taux de rebut, MTBF, temps d'arrêt
planifié vs non planifié. Pour les services : taux
d'utilisation par profil, rentabilité par mission, délai
de livraison vs engagement contractuel.


── PERFORMANCE FINANCIÈRE ───────────────────────────────────────

CA, marge brute, marge nette par ligne de produit, par
client, par canal. Évolution du BFR. Délai moyen de
paiement clients et fournisseurs. Trésorerie disponible
à 30, 60, 90 jours.

Coût d'acquisition par unité vendue. EBITDA et évolution.
Rentabilité par segment comparée à la rentabilité globale.
Les deux derniers sont souvent révélateurs : un segment
qui représente 30% du CA mais 5% de la marge est une
décision stratégique masquée par les agrégats.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE IV — BI AVEC PYTHON
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── LA STACK PYTHON BI ───────────────────────────────────────────

Extraction et transformation : pandas, sqlalchemy, requests.
Stockage : sqlite3 pour les projets légers, PostgreSQL
ou DuckDB pour les volumes importants.
Visualisation statique : matplotlib, seaborn.
Visualisation interactive : plotly, altair.
Dashboard : streamlit pour la rapidité de déploiement,
dash pour les besoins plus complexes.
Automatisation et planification : schedule, cron, airflow.
Rapports automatiques : reportlab (PDF), openpyxl (Excel),
jinja2 (HTML), yagmail (email).


── CONSTRUIRE UN PIPELINE BI COMPLET EN PYTHON ──────────────────

Un pipeline BI Python complet suit une structure claire.

Le module d'extraction lit depuis les sources (SQL, CSV,
API) et stocke les données brutes dans un dossier data/raw.
Le module de transformation nettoie, normalise, et calcule
les indicateurs métier depuis les données brutes. Le résultat
est stocké dans data/processed.
Le module de présentation lit depuis data/processed et
génère les visuels — dashboard Streamlit, rapport PDF,
email automatique selon le canal choisi.
Le module d'orchestration planifie l'exécution de la chaîne
complète à la fréquence requise et alerte en cas d'anomalie.

Cette séparation en modules rend chaque partie testable,
remplaçable, et maintenable indépendamment.


── STREAMLIT — BI INTERACTIVE EN 20 LIGNES ──────────────────────

Streamlit est l'outil le plus rapide pour livrer un dashboard
BI interactif à un client non technique. Aucune connaissance


                                                                     21_business_intelligence — page 4/5

web requise. Déploiement en une commande.

Structure minimale d'un dashboard BI Streamlit :
chargement des données depuis la source, calcul des KPIs,
affichage des métriques avec variations, graphiques
d'évolution et de répartition, filtres sidebar par
dimension, et bouton d'export CSV ou PDF.

Ce qui fait la qualité d'un dashboard Streamlit n'est
pas la technologie — c'est la clarté des questions
auxquelles il répond et la rigueur des indicateurs
qu'il calcule.


── AUTOMATISER LES RAPPORTS ─────────────────────────────────────

Un rapport automatique qui arrive chaque matin dans
la boîte mail du directeur avant sa première réunion
est l'une des livrables les plus impactantes qu'un
freelance data puisse produire. Sa valeur est continue,
visible chaque jour, et pratiquement impossible à ignorer.

Le principe : un script Python tourne chaque matin,
lit les données de la veille, calcule les indicateurs,
génère un PDF ou un HTML, et l'envoie par email.
Le tout en moins de 5 minutes d'exécution, sans
intervention humaine.

Ce livrable simple justifie un abonnement mensuel
à lui seul. Sa valeur n'est pas dans la sophistication
technique — elle est dans la régularité et la fiabilité.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  VÉRITÉS DU TERRAIN BI
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Un tableau de bord que personne ne regarde est un projet
raté, peu importe sa qualité technique. L'adoption est
le seul critère de succès qui compte en BI.

Les organisations n'ont pas besoin de plus de données.
Elles ont besoin de moins d'indicateurs, mieux définis,
plus fiables, et directement connectés à leurs décisions.

La BI n'échoue pas sur la technologie. Elle échoue sur
la gouvernance des données, sur le manque d'adoption,
et sur des indicateurs mal définis qui créent des disputes
au lieu de décisions.

Le meilleur moment pour définir les indicateurs c'est
avant de construire quoi que ce soit. Le pire moment
c'est après avoir livré le dashboard et découvert que
personne n'est d'accord sur ce que le chiffre signifie.

════════════════════════════════════════════════════════════════════




                                                                       21_business_intelligence — page 5/5
```
