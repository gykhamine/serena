```text

════════════════════════════════════════════════════════════════════
          BESOINS MÉTIER — ÉTABLISSEMENTS SCOLAIRES
      Ce qu'il faut connaître pour intervenir dans l'éducation
                          Leçon 28
════════════════════════════════════════════════════════════════════

  « Une école ne pilote pas des chiffres d'affaires.
    Elle pilote des trajectoires humaines. La data science
    au service de l'éducation a pour enjeu d'aider
    chaque élève à aller plus loin — et c'est différent
    de tout ce que tu feras ailleurs. »


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE I — COMPRENDRE L'ÉCOLE COMME ORGANISATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── LES TYPES D'ÉTABLISSEMENTS ───────────────────────────────────

Le paysage éducatif est très diversifié et chaque type
d'établissement a ses propres besoins, ses propres données,
et ses propres décideurs.

Les établissements publics du premier et second degré —
écoles primaires, collèges, lycées — sont sous tutelle
du ministère de l'Éducation nationale et des rectorats.
Leurs budgets sont contraints et leurs données sont
soumises à des réglementations spécifiques. Le décideur
y est le directeur ou le proviseur, mais il dépend de
sa hiérarchie académique pour les grandes orientations.

Les établissements privés sous contrat ont plus d'autonomie
de gestion tout en respectant les programmes nationaux.
Ils ont souvent des conseils d'administration actifs
et une direction plus entrepreneuriale. Ils sont plus
accessibles pour un freelance car les décisions se prennent
plus localement.

Les écoles privées hors contrat, les écoles bilingues,
les écoles internationales ont la plus grande autonomie.
Elles pilotent leur recrutement, leur réputation, et
leur modèle économique comme des entreprises de services.
Ce sont les clients les plus faciles d'accès et souvent
les plus demandeurs d'analyse.

Les établissements d'enseignement supérieur — universités,
grandes écoles, BTS, IUT — ont des problématiques très
différentes du secondaire. Ils gèrent des flux d'étudiants,
des taux de réussite, des débouchés professionnels, et
une réputation qui conditionne leur attractivité.

Les réseaux de formation privée — groupes scolaires,
franchises d'enseignement, organismes de formation continue
— sont des structures entrepreneuriales avec des besoins
data très proches du secteur des services.


── LES ACTEURS ET LEURS LOGIQUES ────────────────────────────────

Le directeur ou proviseur est le chef d'établissement.
Il porte la responsabilité pédagogique, administrative,
et souvent financière de l'école. Ses préoccupations sont
les résultats des élèves, le recrutement, les relations
avec les familles, et la gestion des équipes enseignantes.
C'est ton interlocuteur principal pour tout projet stratégique.

Le directeur administratif et financier existe dans les
établissements privés et les grandes structures. Il pilote
le budget, les effectifs, et les ressources. C'est ton
interlocuteur pour les analyses financières.

Les enseignants sont les utilisateurs finaux de beaucoup
d'analyses. Mais ils ne sont pas toujours les commanditaires.
Proposer des outils qui allègent leur charge administrative
ou qui les aident à suivre leurs élèves est plus efficace
que de proposer des outils qui changent leurs pratiques
pédagogiques — sujet sur lequel ils sont légitimement
souverains.

Le conseiller principal d'éducation (CPE) pilote la vie
scolaire, la discipline, et souvent l'absentéisme. C'est
un interlocuteur précieux pour les analyses comportementales
et de présence.

Les parents d'élèves sont des parties prenantes dont
les attentes structurent beaucoup de décisions. Dans
les établissements privés, ils sont aussi des clients.
Leurs données de satisfaction et d'engagement sont une
source analytique peu exploitée.

Le conseil d'administration dans les établissements privés
est souvent la vraie instance de décision stratégique.
Présenter une analyse à un CA d'école requiert des
compétences de communication différentes d'une présentation
à un comité de direction d'entreprise.


── LE VOCABULAIRE INDISPENSABLE ─────────────────────────────────

Le taux de réussite aux examens est l'indicateur de
performance le plus connu et le plus suivi. Baccalauréat,
brevet, BTS — ces taux conditionnent la réputation
de l'établissement et l'attractivité pour les familles.

La valeur ajoutée est la différence entre les résultats
obtenus par les élèves d'un établissement et les résultats
attendus compte tenu de leur profil d'entrée. Un lycée
qui obtient 90% de réussite au bac avec des élèves qui
avaient 14 de moyenne en troisième crée moins de valeur
qu'un lycée qui obtient 85% avec des élèves à 10 de
moyenne. C'est l'indicateur le plus juste de l'efficacité
pédagogique.

L'indice de position sociale (IPS) mesure le niveau
socio-économique moyen des familles d'un établissement.
Il permet de contextualiser les résultats — un faible
taux de réussite dans un établissement à IPS bas est
très différent du même taux dans un établissement à IPS
élevé.

Le décrochage scolaire désigne le processus par lequel
un élève se désengage progressivement puis quitte le
système scolaire sans diplôme. C'est un enjeu social
majeur et une préoccupation de toutes les directions.

La continuité pédagogique est la capacité à maintenir
un enseignement de qualité en cas d'absence d'enseignant
ou de situation exceptionnelle. C'est devenu un sujet
de pilotage depuis la pandémie.

L'orientation désigne les choix de parcours des élèves
après chaque cycle. C'est un moment décisif qui engage
la trajectoire de l'élève. Son analyse est un sujet
analytique riche et peu exploité.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE II — LES DONNÉES SCOLAIRES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── LES SOURCES DE DONNÉES ───────────────────────────────────────

Les données de résultats scolaires contiennent les notes,
les appréciations, les bulletins trimestriels, les résultats
aux contrôles continus et aux examens. Ce sont les données
les plus sensibles pédagogiquement et parmi les plus
protégées réglementairement.

Les données d'assiduité et d'absentéisme enregistrent
les présences, absences, retards, et motifs pour chaque
élève. Elles sont collectées quotidiennement et constituent
une source de signaux précoces de décrochage.

Les données de vie scolaire contiennent les incidents
disciplinaires, les avertissements, les conseils de classe.
Elles révèlent les tensions comportementales avant qu'elles
ne deviennent des ruptures.

Les données d'inscription et de recrutement couvrent
les dossiers de candidature, les critères de sélection,
les listes d'attente, les taux de remplissage. Pour les
établissements privés, c'est aussi une donnée commerciale.

Les données financières incluent les frais de scolarité,
les bourses, les aides, les subventions, les dépenses
par élève et par classe. Pour les privés hors contrat,
c'est un enjeu de survie économique.

Les données de ressources humaines couvrent les effectifs
enseignants, les remplacements, les absences de personnels,
les formations suivies. Elles permettent d'analyser la
stabilité des équipes et son impact sur les résultats.

Les données de satisfaction famille sont collectées via
des enquêtes, des questionnaires de rentrée, des entretiens.
Peu structurées dans la plupart des établissements, elles
représentent une mine d'informations qualitatives.

Les données d'orientation et de devenir des élèves
permettent de tracer les trajectoires après la sortie
de l'établissement. Quels lycées après le collège.
Quelle filière après le lycée. Quelle insertion après
la formation. Ces données sont précieuses pour évaluer
la pertinence des conseils d'orientation.


── LES SYSTÈMES D'INFORMATION ───────────────────────────────────

Pronote est le logiciel de vie scolaire le plus répandu
en France. Il centralise les notes, les absences, les
cahiers de texte, et la communication avec les familles.
Il produit des données structurées mais son outil
d'analyse intégré reste limité.

École Directe, Educonnect, et LifeProfit sont d'autres
logiciels courants selon les réseaux et les types
d'établissements. Chacun a ses exports et ses formats.

Le logiciel de gestion administrative de l'établissement
(Charlemagne, Ginaé, ou des outils maison) gère les
inscriptions, la facturation, et les dossiers élèves.
C'est souvent un système vieillissant avec des exports
complexes.

Parcoursup collecte les vœux d'orientation des lycéens
vers l'enseignement supérieur. Ses données sont riches
sur les aspirations et les trajectoires d'orientation.

Les plateformes numériques éducatives — ENT (Espace
Numérique de Travail), plateformes d'apprentissage comme
Moodle — génèrent des données de comportement d'apprentissage
(temps passé, exercices réalisés, progressions) encore
très peu exploitées analytiquement.


── LES CONTRAINTES RÉGLEMENTAIRES ───────────────────────────────

Les données des élèves sont des données personnelles
de mineurs. La protection qui s'y applique est renforcée.
Le consentement parental est requis pour tout traitement
qui sort de la gestion administrative normale.

Les données de résultats scolaires sont couvertes par
le secret professionnel pédagogique. Elles ne peuvent
être communiquées qu'aux personnes directement concernées
(élève, parents) et aux personnels ayant besoin d'en
connaître pour l'exercice de leurs fonctions.

Les fichiers d'élèves sont soumis à une réglementation
spécifique de l'Éducation nationale pour les établissements
publics. Les traitements doivent être déclarés à la CNIL
ou inscrits dans le registre des activités de traitement.

L'anonymisation est indispensable pour toute analyse
agrégée présentée à des tiers — conseils d'administration,
rapports, comparaisons inter-établissements. Aucune
analyse ne doit permettre d'identifier un élève individuel.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE III — LES BESOINS STRATÉGIQUES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── PILOTAGE DES RÉSULTATS ────────────────────────────────────────

Le tableau de bord des résultats aux examens est le besoin
le plus universel. Taux de réussite au bac, au brevet,
au BTS selon la filière, la série, le professeur principal.
Évolution sur cinq ans. Comparaison avec les établissements
similaires du secteur et du bassin de recrutement.

L'analyse de la valeur ajoutée est l'analyse stratégique
la plus précieuse pour un chef d'établissement. Elle lui
permet de défendre son établissement face aux comparaisons
brutes qui ignorent le profil des élèves. Calculer la
valeur ajoutée sur ses propres données, sans attendre
les publications ministérielles, est un avantage de
pilotage significatif.

Le suivi de la progression intra-annuelle des classes
et des élèves permet d'identifier tôt les classes qui
décrochent par rapport aux objectifs de l'année. Sans
attendre les résultats du bac en juillet pour constater
que quelque chose n'a pas fonctionné depuis septembre.

L'analyse des écarts de résultats entre filières, entre
classes de même niveau, entre enseignants de la même
matière — avec toute la précaution que cette analyse
requiert — est une information de pilotage pédagogique
précieuse. Présentée avec discernement, elle permet
d'identifier les pratiques efficaces et de les diffuser.


── RECRUTEMENT ET ATTRACTIVITÉ ──────────────────────────────────

Pour les établissements privés, le recrutement est un
enjeu existentiel. La démographie des bassins scolaires,
les tendances d'orientation, la réputation de l'établissement
sur les réseaux et dans les associations de parents
conditionnent les inscriptions de l'année suivante.

L'analyse du taux de remplissage par niveau et par classe
révèle les tensions et les excédents de capacité.
Un niveau sous-rempli alerte sur un problème de recrutement.
Un niveau en liste d'attente révèle une opportunité
d'expansion ou de sélection.

L'analyse de la provenance géographique des élèves
révèle le bassin de recrutement réel et son évolution.
Est-il en expansion ou en contraction ? L'établissement
perd-il des parts sur son bassin naturel au profit
de concurrents ?

L'analyse des motifs de désinscription — pourquoi des
familles quittent l'établissement — est une source
d'information stratégique souvent non exploitée. Un
entretien de sortie bien documenté et analysé révèle
les irritants avant qu'ils ne deviennent une tendance.

La prévision des effectifs à deux ou trois ans, basée
sur les taux de passage historiques et les données
démographiques du bassin, permet d'anticiper les
ouvertures et fermetures de classes — décisions qui
ont des impacts RH et financiers majeurs.


── PILOTAGE FINANCIER ────────────────────────────────────────────

Pour les établissements privés et hors contrat, le pilotage
financier est un enjeu de survie. Les charges sont
principalement fixes — enseignants, locaux, charges
sociales — alors que les recettes sont directement
liées aux effectifs.

L'analyse du seuil de rentabilité par niveau et par
classe permet de savoir combien d'élèves sont nécessaires
pour couvrir les charges d'une classe. Une classe de
vingt élèves dans un lycée privé hors contrat peut être
déficitaire si le seuil est à vingt-deux.

Le budget prévisionnel et son suivi mensuel automatisé
est un livrable à fort impact. La plupart des établissements
privés de taille moyenne font ce suivi manuellement
dans Excel chaque mois. L'automatisation libère du temps
et améliore la réactivité.

L'analyse des impayés de frais de scolarité par ancienneté
de la dette est un outil de recouvrement et d'alerte
financière. Les créances anciennes coûtent en temps
de gestion et en trésorerie différée.

L'analyse du coût par élève par niveau et par filière
permet de comparer l'efficience des ressources allouées
entre les différentes parties de l'établissement.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE IV — LES BESOINS OPÉRATIONNELS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── DÉTECTION PRÉCOCE DU DÉCROCHAGE ──────────────────────────────

Le décrochage scolaire ne survient pas du jour au lendemain.
Il s'installe progressivement à travers une accumulation
de signaux faibles que chaque acteur voit partiellement
mais que personne ne croise systématiquement.

Les signaux précurseurs documentés sont l'absentéisme
croissant, les retards répétés, la chute des notes,
les incidents disciplinaires, le changement des fréquentations,
le désengagement des activités parascolaires. Aucun de
ces signaux seul ne suffit — c'est leur combinaison
dans le temps qui crée le risque.

Un modèle de détection précoce qui croise ces signaux
et produit un score de risque par élève est l'analyse
à plus fort impact social que tu puisses réaliser dans
une école. Identifier les élèves fragiles en octobre
pour qu'une action de soutien soit engagée en novembre
change des trajectoires.

Ce type d'analyse nécessite une attention particulière
à l'usage qui en sera fait. Un score de risque ne doit
pas stigmatiser — il doit orienter une aide bienveillante.
La communication autour de cet outil est aussi importante
que l'outil lui-même.


── SUIVI DE L'ABSENTÉISME ───────────────────────────────────────

L'absentéisme est à la fois un symptôme de difficulté
scolaire et une cause de décrochage. Son suivi automatisé
et la détection des patterns anormaux sont des besoins
universels dans tous les établissements.

L'analyse de l'absentéisme par jour de la semaine révèle
souvent des patterns très clairs — les lundis et vendredis
concentrent une part disproportionnée des absences dans
certains établissements, ce qui pose la question de
l'organisation de la semaine ou de certains emplois
du temps.

L'analyse par matière — les absences sont-elles concentrées
sur certains cours ? — révèle parfois des difficultés
avec un enseignant spécifique ou un contenu particulier.
C'est une information pédagogiquement sensible qui doit
être traitée avec beaucoup de délicatesse.

L'alerte automatique à destination du CPE quand un élève
dépasse un seuil d'absentéisme ou quand son pattern
change brutalement est un outil opérationnel simple
à construire et très valorisé par les équipes de vie
scolaire.


── GESTION DES EMPLOIS DU TEMPS ET RESSOURCES ───────────────────

L'emploi du temps est l'un des exercices les plus complexes
de la gestion scolaire. Il doit satisfaire des contraintes
de disponibilité des enseignants, de capacité des salles,
de règles pédagogiques sur l'alternance des matières,
et de préférences des équipes.

L'analyse du taux d'utilisation des salles spécialisées
— laboratoires, salles informatiques, gymnases — révèle
souvent une sous-utilisation par rapport à la capacité
disponible. Cette information est utile pour optimiser
l'allocation ou justifier des investissements.

Le suivi des remplacements d'enseignants absents est
un enjeu administratif majeur. Automatiser le suivi
des heures de remplacement réalisées, dues, et restant
à planifier économise des heures de travail administratif
chaque semaine.

L'analyse des emplois du temps par rapport aux recommandations
pédagogiques — espacement des matières denses, alternance
de cours assis et d'activités — est un sujet émergent
qui intéresse les directions pédagogiques soucieuses
de bien-être scolaire.


── COMMUNICATION ET RELATION AUX FAMILLES ───────────────────────

La communication avec les familles est une dimension
fondamentale de la vie scolaire et un facteur important
de la satisfaction et de la fidélisation.

L'analyse des taux d'ouverture et de lecture des communications
envoyées via les plateformes numériques révèle les familles
peu engagées dans la vie scolaire. Ces familles sont souvent
celles dont les enfants ont le plus besoin d'attention.

Le suivi des demandes et réclamations des familles par
type, par fréquence, et par délai de traitement est un
outil de pilotage de la qualité du service. Les réclamations
récurrentes signalent des problèmes structurels à résoudre,
pas des cas isolés à gérer.

L'analyse des réponses aux questionnaires de satisfaction
annuels permet de suivre dans le temps la perception
des familles et d'identifier les dimensions qui méritent
une amélioration.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE V — LES INDICATEURS CLÉS À CONNAÎTRE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── INDICATEURS PÉDAGOGIQUES ─────────────────────────────────────

Le taux de réussite aux examens est l'indicateur de
réputation le plus immédiat. Bac, brevet, BTS, CAP selon
les niveaux. Son évolution sur cinq ans dit beaucoup
sur la trajectoire pédagogique de l'établissement.

Le taux de mention au baccalauréat — part des reçus
avec une mention assez bien, bien, ou très bien —
dit plus sur l'excellence que le taux de réussite global
qui peut être artificiellement élevé par un public
sélectionné.

La valeur ajoutée calculée sur le taux de réussite
au bac compare les résultats obtenus aux résultats
attendus compte tenu du profil des élèves à l'entrée
en lycée. C'est l'indicateur le plus juste de l'efficacité
pédagogique de l'équipe enseignante.

Le taux de passage en classe supérieure mesure la
proportion d'élèves qui progressent normalement dans
leur scolarité. Un taux de redoublement élevé est un
signal de difficulté pédagogique ou d'inadéquation
entre le profil des élèves et les exigences du niveau.

Le taux d'orientation positif mesure la proportion
d'élèves dont le vœu d'orientation a été satisfait.
Il est un indicateur de la qualité du conseil d'orientation
et de l'adéquation entre les ambitions des élèves
et les voies disponibles.


── INDICATEURS DE VIE SCOLAIRE ──────────────────────────────────

Le taux d'absentéisme par niveau et par trimestre est
l'indicateur opérationnel principal du CPE. Un taux
qui augmente sur un trimestre est un signal précoce
de dégradation du climat scolaire ou de difficultés
collectives.

Le taux d'élèves en risque de décrochage mesure la
proportion d'élèves qui cumulent plusieurs signaux
de fragilité. C'est un indicateur de pilotage des
ressources de soutien et d'accompagnement.

Le nombre d'incidents disciplinaires par niveau, par
type, et par période révèle les tensions de l'établissement.
Sa décomposition temporelle montre souvent des pics
prévisibles autour des examens et des conseils de classe.


── INDICATEURS FINANCIERS ────────────────────────────────────────

Le taux de remplissage par niveau mesure la part des
places disponibles effectivement occupées. Sous 80%,
le signal est préoccupant pour l'équilibre financier.

Le chiffre d'affaires par élève et sa décomposition
entre frais de scolarité, activités périscolaires,
et restauration révèlent les sources de revenus et
leur évolution.

Le coût enseignant par élève croise les données RH
avec les effectifs. Il permet de comparer l'efficience
entre niveaux et d'évaluer l'impact des décisions
d'organisation.

Le délai moyen de paiement des familles et le taux
d'impayés sont des indicateurs de trésorerie et de
risque financier directement actionnables par le
service administratif.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE VI — COMMENT ENTRER ET CONVAINCRE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── LES PORTES D'ENTRÉE ──────────────────────────────────────────

Le directeur ou proviseur d'un établissement privé est
ta porte d'entrée directe. Contrairement à l'hôpital,
la chaîne de décision est courte. Un premier entretien
avec le directeur suffit souvent pour évaluer le potentiel
et proposer un premier projet.

Le réseau des parents d'élèves est une voie d'introduction
efficace. Un parent actif dans l'association de parents
d'élèves qui comprend ta valeur peut faciliter une
introduction auprès de la direction en quelques jours.

Les fédérations d'enseignement privé — APEL, OGEC,
FNOGEC pour le privé catholique, CNEAP pour l'agricole —
organisent régulièrement des événements où les directeurs
se retrouvent. C'est un réseau à construire sur la durée.

Les directions diocésaines (DDEC) ou régionales des
réseaux confessionnels supervisent des dizaines à des
centaines d'établissements. Une approche à ce niveau
peut ouvrir plusieurs établissements en même temps.


── LES ARGUMENTS QUI RÉSONNENT ──────────────────────────────────

L'automatisation du reporting mensuel. "Votre secrétaire
de direction passe combien d'heures chaque trimestre
à préparer les tableaux de bord des résultats pour
le conseil d'administration ? Je peux réduire ce travail
à quelques minutes tout en améliorant la qualité et
la profondeur des analyses."

La détection précoce du décrochage. "Combien d'élèves
quittent votre établissement chaque année sans diplôme
ou avec un retard scolaire qui était prévisible dès
octobre ? Je peux vous donner les outils pour les
identifier plus tôt et mobiliser le soutien au bon moment."

La prévision d'effectifs. "À combien d'élèves vous attendez-vous
l'année prochaine ? Et dans trois ans ? Ces prévisions
conditionnent vos décisions de recrutement d'enseignants
et d'ouverture de classes. Je peux les construire sur
vos données historiques."

La valeur ajoutée. "Vos résultats au bac sont dans la
moyenne nationale, mais vos élèves arrivaient avec
un niveau inférieur à la moyenne. Votre valeur ajoutée
est probablement supérieure à la moyenne. Je peux
le démontrer avec des données — et c'est un argument
fort pour votre réputation et votre recrutement."


── CE QU'IL FAUT ADAPTER AU CONTEXTE SCOLAIRE ───────────────────

Le vocabulaire compte enormément. Ne parle jamais de
"performance" pour désigner les résultats d'élèves
en première approche — le mot est mal perçu dans
le monde enseignant qui l'associe à une logique marchande
incompatible avec les valeurs éducatives. Parle de
"réussite", de "progrès", de "trajectoire".

La dimension humaine est omniprésente. Chaque chiffre
représente un enfant avec une famille, une histoire,
des difficultés et des talents. Cela ne signifie pas
qu'on ne peut pas analyser — cela signifie qu'on présente
les analyses avec une conscience de ce qu'elles représentent.

Les enseignants sont des professionnels autonomes dans
leur classe. Toute analyse qui peut être perçue comme
une évaluation de leur pratique sera rejetée si elle
n'est pas construite et présentée avec leur implication.
Les analyses sur les classes ou les matières se font
avec les équipes pédagogiques, pas sur elles.

La temporalité de l'école est particulière. L'année
scolaire structure tout — les données se lisent par
trimestre, par année scolaire, par cohorte d'élèves.
Les décisions importantes se prennent au conseil
de classe de juin ou au conseil de rentrée de septembre.
Adapte ton rythme d'intervention à ce calendrier.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  VÉRITÉS DU TERRAIN
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

L'école n'est pas imperméable à la data science —
elle est méfiante par culture à l'égard de tout ce
qui ressemble à une mise en concurrence ou à une évaluation
des enseignants. Montre que tu travailles pour les élèves
d'abord et pour l'institution ensuite, et les portes
s'ouvrent.

Les données scolaires sont souvent meilleures qu'on
ne le croit. Pronote et les systèmes associés produisent
des données structurées et fréquentes sur les absences,
les notes, et les incidents. Le problème n'est pas
la donnée — c'est son exploitation.

Un établissement qui suit cent élèves et peut identifier
en novembre les cinq qui risquent de décrocher en juin
fait un meilleur travail qu'un établissement qui découvre
les mêmes cinq élèves en conseil de classe de juin.
C'est cette différence que tu peux créer.

La réussite de tes missions dans ce secteur ne se mesure
pas en euros économisés. Elle se mesure en élèves qui
ont obtenu leur diplôme et qui n'auraient peut-être
pas pu sans l'alerte précoce que ton analyse a permis.
C'est une mesure différente — et plus exigeante.

Les réseaux d'établissements scolaires privés sont
des marchés à fort potentiel parce qu'une solution
développée pour un établissement peut être déployée
dans dix ou vingt établissements du même réseau avec
peu d'adaptation. Le premier établissement est le
prototype. Le réseau est le marché.

════════════════════════════════════════════════════════════════════
```
