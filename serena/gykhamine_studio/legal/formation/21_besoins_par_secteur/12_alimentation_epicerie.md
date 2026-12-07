```text

════════════════════════════════════════════════════════════════════
          BESOINS MÉTIER — ALIMENTATION & ÉPICERIE
      Ce qu'il faut connaître pour intervenir dans ce secteur
                          Leçon 38
════════════════════════════════════════════════════════════════════

  « L'épicerie de quartier connaît ses clients par prénom
    et sait ce que chacun achète. Mais cette connaissance
    informelle ne suffit plus face aux grandes surfaces
    et aux livraisons en ligne. La data science peut
    transformer cette intimité client en avantage
    compétitif durable. »


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE I — COMPRENDRE LE SECTEUR
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── CE QU'EST UNE ALIMENTATION ───────────────────────────────────

Le commerce d'alimentation regroupe tous les points
de vente qui commercialisent des produits alimentaires —
épiceries de quartier, supérettes, marchés de plein
air, épiceries fines, magasins bio, caves à vins,
et épiceries ethniques spécialisées. C'est l'un des
commerces de proximité les plus fréquentés et les plus
concurrencés simultanément.

La spécificité de ce secteur est la combinaison de
produits frais périssables — fruits, légumes, produits
laitiers, charcuterie — et de produits secs à longue
durée de conservation. Cette dualité crée des enjeux
de gestion très différents selon les rayons.

La concurrence est féroce et multi-fronts. Les grandes
surfaces offrent plus de références à prix plus bas.
Les acteurs de la livraison à domicile (Gorillas, Cajoo,
Blink, et désormais les services de supermarchés)
offrent la commodité. La survie de l'épicerie de
proximité passe par la différenciation — qualité des
produits, accueil, spécialisation, et connaissance
client — que la data science peut valoriser.

Le client de l'épicerie de proximité a des comportements
très réguliers. Il vient souvent, il achète des volumes
limités à chaque passage, et il est très sensible
à la disponibilité et à la fraîcheur des produits.
Sa fidélité est forte mais fragile — une rupture
répétée sur ses produits habituels suffit à le faire
partir.


── LES ACTEURS ET LEURS LOGIQUES ────────────────────────────────

Le gérant ou propriétaire est la figure centrale.
Il connaît souvent ses clients individuellement, gère
ses achats au quotidien, et pilote son magasin à l'instinct.
Dans les structures familiales, il est parfois aidé
par des membres de sa famille.

Le responsable rayon dans les supérettes plus structurées
pilote un ou plusieurs univers — frais, épicerie sèche,
fruits et légumes. Son enjeu est la disponibilité
et la fraîcheur des produits sous sa responsabilité.

Le livreur ou acheteur en marché de gros fait les
achats directs au Min (marché d'intérêt national)
pour les fruits et légumes. La qualité et le prix
de ses achats déterminent la marge et la fraîcheur
des rayons.


── LE VOCABULAIRE INDISPENSABLE ─────────────────────────────────

La démarque connue est la perte de marchandise liée
à des causes identifiées — casse, produits périmés,
invendus soldés. La démarque inconnue est la perte
non expliquée — vol, erreurs de caisse, marchandise
mal inventoriée. Ensemble, elles représentent souvent
2 à 5% du chiffre d'affaires dans une épicerie bien
gérée.

La rotation de stock mesure la vitesse à laquelle
les articles se renouvellent. Pour les produits frais,
une rotation de 3 à 7 fois par semaine est attendue.
Pour les produits secs, une rotation mensuelle est
normale.

Le coefficient multiplicateur est le rapport entre
le prix de vente et le prix d'achat. Il varie considérablement
selon les familles — élevé sur les produits frais
et les épiceries fines, faible sur les produits de
grande consommation concurrencés par les grandes surfaces.

La DLC (Date Limite de Consommation) et la DDM
(Date de Durabilité Minimale) sont des contraintes
réglementaires qui conditionnent la gestion des stocks
de produits frais et de certains produits secs. Un
produit dont la DLC approche doit être écoulé ou jeté.

Le facing est le nombre de produits visibles en rayon
pour une même référence. Optimiser le facing en fonction
de la rotation est une décision de gestion de l'espace
linéaire.

La rupture de stock est l'absence d'un produit en
rayon alors que le client en a besoin. En alimentation
de proximité, la rupture sur un produit du quotidien
— lait, pain de mie, yaourt — est une cause directe
de perte du client.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE II — LES DONNÉES ET SYSTÈMES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── LES SOURCES DE DONNÉES ───────────────────────────────────────

La caisse enregistreuse moderne enregistre chaque article
vendu avec son code-barres, sa quantité, son prix,
l'heure, et le mode de paiement. Pour les épiceries
équipées de caisses à scanner, ces données sont très
précises et très granulaires. C'est la source centrale
de toutes les analyses de vente.

Le logiciel de gestion commerciale intégré — ERP léger
ou logiciel de caisse avec gestion des stocks — suit
les entrées et les sorties de stock et produit des
alertes de réapprovisionnement. Il est parfois absent
dans les petites épiceries qui gèrent à l'œil.

Les bons de commande et factures fournisseurs documentent
les achats par produit, prix, et date. Ils permettent
de calculer les marges réelles et de suivre les prix
d'achat dans le temps.

Les données d'inventaire produites lors des comptages
périodiques permettent de calculer la démarque et
les écarts théoriques-réels.

Les données des fournisseurs grossistes — Métro, Pomona,
Transgourmet, et les plateformes e-commerce BtoB —
incluent souvent des historiques de commandes exploitables.

Les données de satisfaction client via les avis Google
et le bouche-à-oreille informel sont des sources
qualitatives précieuses sur les irritants et les points
forts.


── LES SYSTÈMES D'INFORMATION ───────────────────────────────────

Les logiciels de caisse comme Cashpad, JDC, ou des
solutions ERP légères (EBP, Sage) gèrent la vente
et parfois les stocks. Leurs exports CSV sont exploitables.

Les épiceries les plus avancées utilisent des solutions
de gestion des stocks automatisées avec des seuils
de réapprovisionnement par article — mais cela reste
marginal dans les petites structures.

Le carnet de commandes papier et Excel sont encore
dominants dans les épiceries de proximité pour la
gestion des achats chez les grossistes.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE III — LES BESOINS STRATÉGIQUES ET OPÉRATIONNELS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


── ANALYSE DE LA RENTABILITÉ PAR RAYON ─────────────────────────

L'analyse de la marge brute par famille de produits —
frais, épicerie sèche, boissons, fruits et légumes,
produits ethniques — révèle la contribution de chaque
rayon à la rentabilité globale. Certains rayons à
fort volume ont des marges faibles parce qu'ils sont
concurrencés. D'autres rayons à volume modéré sont
très marginaux parce qu'ils répondent à un besoin
de spécialisation.

La règle des 80/20 s'applique invariablement en alimentation.
20% des références font 80% du chiffre d'affaires.
L'identification précise de ces références permet
d'optimiser les espaces linéaires, de garantir leur
disponibilité en priorité, et de concentrer les efforts
d'approvisionnement.

L'analyse de la performance par mètre linéaire — chiffre
d'affaires et marge générés par mètre de rayon — permet
d'optimiser l'allocation de l'espace entre les familles
de produits. Un rayon qui génère peu par mètre linéaire
mérite d'être réduit au profit d'un rayon plus performant.


── GESTION DES STOCKS ET RÉAPPROVISIONNEMENT ────────────────────

L'optimisation des niveaux de stock par article est
l'enjeu opérationnel central. Pour les produits frais,
commander juste assez pour les vendre avant la DLC.
Pour les produits secs, trouver l'équilibre entre
les coûts de rupture et les coûts d'immobilisation.

La prévision de la demande par article et par jour
de la semaine — plus précisément pour les produits
frais — permet de calibrer les commandes quotidiennes.
Un vendredi vend toujours plus de fruits et légumes
qu'un mardi. Un dimanche matin vide les rayons de
pain et de lait.

La détection des produits proches de leur DLC pour
une promotion ciblée avant la perte permet de récupérer
de la marge sur des produits qui seraient autrement
jetés. Une réduction de 30% sur un produit à J-2
de sa DLC est toujours plus rentable que le jeter.

Le suivi de la démarque par famille de produits révèle
les rayons problématiques. Une démarque élevée sur
les fruits et légumes peut signifier des commandes
trop importantes ou une qualité insuffisante.


── FIDÉLISATION ET CONNAISSANCE CLIENT ──────────────────────────

L'épicerie de proximité dispose d'un avantage compétitif
unique — la connaissance personnelle de ses clients.
La data science peut formaliser et amplifier cette
connaissance.

Un programme de fidélité simple — carte ou application —
permet d'identifier les clients et de suivre leurs
achats. La segmentation RFM révèle les clients les
plus précieux, ceux qui ralentissent leur fréquentation,
et ceux qui ont disparu.

L'analyse des paniers d'achat révèle les associations
fréquentes — les produits souvent achetés ensemble.
Ces associations guident le placement des produits
en rayon pour maximiser les ventes croisées et le
ticket moyen.

La prévision des besoins par client fidèle — basée
sur ses habitudes d'achat — est une opportunité de
personnalisation que seule l'épicerie de proximité
peut offrir face aux grandes surfaces.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CHAPITRE IV — INDICATEURS CLÉS ET COMMENT CONVAINCRE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Chiffre d'affaires par famille de produits et son évolution.
Marge brute par rayon et par mètre linéaire.
Taux de démarque global et par famille — objectif < 3%.
Taux de rupture sur les 50 références best-sellers.
Rotation de stock par famille — produits frais vs secs.
Ticket moyen et nombre de passages quotidiens.

L'argument qui résonne. "Combien de produits frais
vous jetez ou bradez chaque semaine ? Si c'est 200€
par semaine de produits jetés, c'est 10 000€ par an
qui partent à la poubelle. Une meilleure gestion des
commandes basée sur vos données de vente peut réduire
ça de moitié en quelques semaines."

La porte d'entrée la plus efficace est l'expert-comptable
de l'épicier ou les groupements d'épiciers indépendants
(Coccinelle, Vival, Spar). Ces réseaux ont des dizaines
de points de vente avec des besoins communs.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  VÉRITÉS DU TERRAIN
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

L'épicier gère souvent des dizaines de milliers d'euros
de stock à l'œil et à la mémoire. Sa connaissance
est réelle mais non formalisée. Lui montrer que ses
données de caisse contiennent déjà toutes les informations
dont il a besoin pour décider mieux est souvent une
révélation.

La concurrence des grandes surfaces et de la livraison
en ligne est une menace existentielle pour les petites
épiceries. La data science ne les sauvera pas seule —
mais elle peut les aider à mieux différencier leur
offre, mieux gérer leur stock, et mieux fidéliser
leurs clients. Ce positionnement est défensif autant
qu'offensif.

Les réseaux d'épiceries indépendantes sous enseigne
(Spar, Vival, U Express) sont un marché structuré
avec des standards et des outils communs. Une solution
développée pour un réseau se déploie dans tous les
points de vente affiliés.

════════════════════════════════════════════════════════════════════
```
