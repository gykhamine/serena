# Documentation Métier

Ce document reprend le contenu de l'onglet **Serveur** (valeur de la plateforme sur un marché mondial, retour sur investissement, dictionnaire des boutons, feuille de route de mise en production) et l'étend d'une initiation aux notions techniques et scientifiques qui gravitent autour de la plateforme. Consultez l'onglet **Serveur** pour le détail complet du dictionnaire des boutons et de la feuille de route ; ce chapitre se concentre sur la formation.

## Pourquoi cette formation

Comprendre les briques qui composent un projet généré permet de le faire évoluer en toute autonomie, sans dépendre uniquement de l'IA embarquée — c'est exactement la philosophie exposée dans l'onglet Introduction : l'IA accélère, elle ne remplace pas la compréhension.

## 1. Python — les bases utiles ici

Python est le langage du moteur de génération et des projets Django produits. Notions essentielles :
- **Types et structures** : variables, listes, dictionnaires, tuples — la brique de base de toute donnée manipulée par la plateforme.
- **Fonctions et classes** : chaque module généré (modèle, vue, formulaire) est une classe Python ; comprendre l'héritage permet de lire et d'étendre le code généré.
- **Modules et paquets** : organisation d'un projet Django en applications indépendantes, chacune avec ses propres modèles et vues.

## 2. Data science — comprendre ce que la plateforme calcule

Les tableaux de bord (BI) et les graphiques générés reposent sur des opérations de data science classiques : agrégation, filtrage, croisement de tables. Savoir lire un graphique généré, c'est savoir répondre à la question « quelle opération a produit ce nombre ? ».

## 3. Statistiques descriptives

Elles résument un jeu de données sans en tirer de conclusion générale :
- **Moyenne, médiane, mode** : tendance centrale d'une série (ex. chiffre d'affaires moyen par période).
- **Écart-type, variance** : dispersion des valeurs autour de la moyenne (une activité stable a un faible écart-type).
- **Quartiles** : découpage d'une série en quatre parts égales, utile pour repérer les valeurs extrêmes dans un tableau de bord.

## 4. Statistiques inférentielles

Elles permettent de tirer une conclusion sur un ensemble plus large à partir d'un échantillon :
- **Intervalle de confiance** : plage dans laquelle une valeur réelle a de fortes chances de se situer.
- **Test d'hypothèse** : vérifie si une différence observée (ex. avant/après un changement) est significative ou due au hasard.
- **Corrélation** : mesure si deux variables évoluent ensemble — utile pour repérer un lien entre deux indicateurs d'un tableau de bord, sans pour autant conclure à une causalité.

## 5. Bases de données

La plateforme s'appuie sur PostgreSQL par défaut :
- **Table, ligne, colonne** : une table Django correspond à un modèle ; chaque ligne est un enregistrement, chaque colonne un champ.
- **Clé primaire / clé étrangère** : identifiant unique d'une ligne, et lien vers une ligne d'une autre table — c'est ce qui relie, par exemple, une commande à un client.
- **Requête** : instruction qui sélectionne, filtre ou agrège des données — le Panneau de contrôle en génère automatiquement pour les statistiques et archives.
- **Migration** : évolution contrôlée du schéma d'une base (ajout/suppression de champs) sans perte de données, gérée via les commandes Django du Panneau de contrôle.

## 6. Notions d'ontologie

Une ontologie organise les concepts d'un domaine métier et leurs relations (ex. « un client possède des commandes », « une commande contient des lignes de produit »). Le module d'ontologie de la plateforme sert de socle visuel à cette organisation avant même de générer le code : modéliser d'abord la relation entre les objets métier évite de devoir réécrire le schéma de données plus tard.

## 7. Notions de blockchain

Une blockchain est un registre partagé, où chaque nouvel enregistrement est lié cryptographiquement au précédent, rendant l'historique difficile à falsifier après coup. Dans le contexte de la plateforme, ce principe est utile pour tracer des opérations sensibles (paiements, signatures de documents) de façon vérifiable, sans dépendre d'une seule autorité centrale.

## 8. Notions d'intelligence artificielle

- **Modèle** : un programme entraîné sur des données pour reconnaître des motifs (classification, génération de texte, prévision).
- **Entraînement / inférence** : entraîner un modèle consiste à ajuster ses paramètres sur des exemples ; l'inférence consiste à l'utiliser ensuite sur de nouvelles données.
- **Rôle dans cette plateforme** : conformément à la philosophie exposée en introduction, l'IA embarquée assiste — génération de code, explication, suggestions — sans jamais agir seule en autonomie complète sur un environnement de production ; la décision et la supervision restent humaines.
