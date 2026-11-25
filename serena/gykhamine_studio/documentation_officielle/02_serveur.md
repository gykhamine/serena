# Documentation Serveur

## 1. Une plateforme, un marché mondial

Le besoin auquel répond cette plateforme n'est pas local : toute organisation qui gère des activités — clients, stocks, équipes, documents, paiements — a besoin, un jour, d'un système capable de centraliser et d'automatiser cette gestion. C'est un marché mondial, continu, qui ne dépend d'aucune saison ni d'aucune zone géographique : partout où une activité se digitalise, ce besoin existe.

Cette plateforme n'est pas conçue pour un seul cas d'usage : elle produit des projets Django complets, prêts à être adaptés à n'importe quel secteur (gestion commerciale, facturation, suivi d'agents, tableaux de bord décisionnels, intelligence artificielle embarquée...). Chaque projet livré est une base réutilisable, qui peut être dupliquée, personnalisée et revendue autant de fois que nécessaire.

## 2. Ce que ça change pour votre gestion

Ce que cette plateforme automatise représente, en temps normal, des semaines de développement, de mise en production et de maintenance technique. Ici, ce travail est ramené à quelques clics guidés : constructeur visuel, génération automatique du code, environnement de test intégré, outils de mise en production.

La question n'est donc pas « combien ça coûte », mais **ce que vous en tirez** : chaque projet généré, chaque serveur mis en production, chaque heure de développement évitée représente une valeur considérable. L'accès n'est qu'une porte d'entrée ; ce qu'il ouvre — la capacité de produire et de vendre des solutions logicielles en continu — n'a pas de plafond.

## 3. Dictionnaire des boutons et rôle dans la maintenance

Ce chapitre recense les familles de boutons de l'interface et leur rôle dans le fonctionnement et l'entretien de la plateforme.

### 3.1 Barre de statut (bas de fenêtre)

| Bouton | Rôle |
|---|---|
| 📂 Dossier de travail | Change le projet actif sans redémarrer l'application. |
| Racine de l'application | Ouvre l'application elle-même comme un projet, pour l'éditer directement (réservé à la maintenance). |
| `.conf` | Édite les valeurs de configuration chargées au démarrage. |
| Nettoyage | Efface les traces d'utilisation (historiques, journaux) selon une liste prédéfinie et une liste personnalisée. |
| Liste personnalisée | Édite la liste des fichiers/dossiers supplémentaires à nettoyer. |
| Exclusions (penguins-eggs) | Édite directement la liste d'exclusion du système utilisé pour la remasterisation de l'image système. |
| **Documentation officielle** (bouton rouge, à l'opposé de la famille maintenance) | Ouvre ce document — introduction, valeur métier, dictionnaire des boutons et feuille de route serveur. |

### 3.2 Éditeur et constructeur visuel (no-code)

| Bouton | Rôle |
|---|---|
| Insérer dans le code | Ajoute l'élément construit visuellement dans le fichier source réel. |
| Générer comme méthode | Transforme un bloc en méthode de classe réutilisable. |
| Choisir une dépendance | Sélectionne un appel de fonction/méthode existant à réutiliser. |
| Documenter | Ajoute une explication au bloc sélectionné. |
| Utiliser | Applique l'élément choisi dans le catalogue courant. |
| Éditer la logique | Ouvre l'éditeur de logique (jumeau Python/JS/C) pour un bloc donné. |

### 3.3 Panneau de fichiers et édition

| Bouton | Rôle |
|---|---|
| Renommer / Supprimer / Actualiser | Opérations standard de gestion de fichiers et dossiers du projet. |
| Enregistrer | Écrit les modifications du fichier ouvert sur le disque. |
| Rechercher | Recherche dans les fichiers ou dans une liste (dépendances, sections). |
| Exporter en PDF | Génère un export imprimable du contenu couramment affiché. |
| Aperçu (bascule) | Affiche ou masque le rendu (HTML/Markdown) du contenu édité. |

### 3.4 Panneau de contrôle (Control Panel) — administration du serveur

Chaque section correspond à un service ou un sous-système administrable directement depuis l'interface, sans passer par une console distante :

- **Lancement** — démarre/arrête les serveurs de développement et de production (`runserver`, Gunicorn).
- **Recherche** — retrouve instantanément une section ou une action du panneau.
- **Services IA** — configuration des moteurs d'intelligence artificielle connectés au projet.
- **Commandes Django** — exécute les commandes de gestion (migrations, création de super-utilisateur, etc.) sans terminal.
- **Serveurs** — supervision des processus serveur actifs.
- **Réseau système** — configuration réseau de la machine hôte.
- **DNS / hôtes** — gestion des résolutions de noms locales.
- **Tor** — bascule et supervision d'un relai Tor, pour un accès chiffré/anonymisé si nécessaire.
- **Paquets système** — installation/mise à jour des dépendances système.
- **PostgreSQL** — démarrage, arrêt et statistiques de la base de données principale.
- **Redis** — démarrage/arrêt du service de cache et de files d'attente.
- **Nginx / SSH** — reverse proxy et accès distant sécurisé.
- **Serveur NFS / réplication** — partage et réplication de fichiers entre machines.
- **Environnements virtuels** — gestion des environnements Python isolés.
- **Extensions (plugins)** — modules additionnels activables sans modifier le cœur de l'application.
- **Archives de base de données** — sauvegarde et consultation des tables.
- **Tableau de bord** — vue de synthèse, en tuiles, de toutes les sections ci-dessus.
- **Tableau de bord HUD** — vue temps réel (charge, mémoire, réseau, tables, journal applicatif) avec actions directes sur les vrais services.

### 3.5 Navigateur intégré et passerelle IA (« Deeper »)

| Bouton | Rôle |
|---|---|
| Navigateur intégré | Ouvre un navigateur web complet sans quitter l'application. |
| Deeper | Poursuit une tâche avec une IA web externe, en conservant le contexte du projet. |
| Fichiers du projet (Mode Projet) | Partage tout ou partie du projet avec l'IA externe choisie. |
| Ramener | Rapatrie dans le projet le texte produit par l'IA externe. |

## 4. Feuille de route : démarrer, maintenir et déboguer un serveur en production

1. **Générer le projet** via le constructeur visuel (no-code) ou l'import d'un projet Django existant.
2. **Configurer l'environnement** : base de données (PostgreSQL), cache (Redis), variables d'environnement — tout se fait depuis le Panneau de contrôle, sans édition manuelle de fichiers système.
3. **Tester en local** : lancement du serveur de développement (`runserver`), vérification via le tableau de bord.
4. **Passer en production** : bascule vers Gunicorn + Nginx (reverse proxy), activation SSH pour l'administration distante.
5. **Superviser** : le tableau de bord HUD donne, en continu, la charge CPU/mémoire, l'état des services, les tables de la base et le journal applicatif — sans avoir besoin d'ouvrir un terminal.
6. **Maintenir et faire évoluer** : le code généré reste un projet Django standard — il peut être ouvert, édité, débogué avec les outils habituels (éditeur intégré, commandes Django) à tout moment, sans dépendance à un format propriétaire.
7. **Monter en charge** : l'architecture générée est compatible avec un déploiement en cluster (plusieurs instances derrière le même reverse proxy) dès que le volume d'activité le justifie.
