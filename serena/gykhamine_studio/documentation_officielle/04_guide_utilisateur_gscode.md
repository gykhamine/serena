# GSCode — Guide de l'utilisateur, de l'interface jusqu'à l'agent Gy

Ce guide s'adresse à la personne qui **utilise** GSCode : il ne demande aucune connaissance technique préalable. Il suit le chemin complet, dans l'ordre où on le parcourt : démarrer, repérer l'interface, ouvrir un projet, éditer par blocs, brancher l'IA, utiliser le Panneau de contrôle, puis **lancer, paramétrer et configurer l'agent Gy** (le projet `agentgy`).

Pour l'agent Gy lui-même (ses onglets, ses tables, son IA de décision), ce guide s'arrête à la porte : le fonctionnement est décrit dans `base_projects/agentgy/docs/users.md` (utilisation), `DOCUMENTATION.md` (fonctionnement) et `maintenance.md` (installation et réparation).

Les boutons de GSCode sont des **icônes sans texte**. Laissez la souris quelques secondes dessus : une infobulle donne leur rôle. Ce guide nomme chaque bouton par son infobulle ou par son rôle.

---

## 1. Le parcours en un coup d'œil

1. Lancer GSCode, accepter les conditions d'utilisation et confirmer le **dossier de travail**.
2. Repérer les zones de l'écran (section 3).
3. Ouvrir le projet de l'agent Gy avec le **bouton rouge « Agent Gy »** (section 4).
4. Parcourir et modifier les fichiers avec l'**éditeur de blocs** (section 5).
5. Brancher l'**IA** dans les Paramètres, puis s'en servir bloc par bloc (section 6).
6. Préparer et démarrer l'agent Gy depuis le **Panneau de contrôle** (sections 7 et 8).
7. Ouvrir l'adresse affichée dans le navigateur, se connecter, configurer le moteur IA de l'agent (section 8).

---

## 2. Démarrer GSCode

### Conditions d'utilisation
Au tout premier démarrage, GSCode affiche les conditions d'utilisation (un onglet par langue). Accepter poursuit le démarrage ; fermer la fenêtre quitte l'application.

### Dossier de travail
Au premier lancement, la fenêtre de **Paramètres** s'ouvre. Choisissez le **dossier de travail** : c'est là que GSCode range vos projets et ses réglages. Tant que vous n'en avez pas choisi, un bandeau en haut de la fenêtre vous le rappelle, avec un bouton pour ouvrir les Paramètres.

Pour changer de dossier plus tard sans redémarrer : bouton **dossier** tout à gauche de la barre du bas, ou Paramètres. L'interface se reconstruit sur place.

### Langue
L'interface existe en français et en anglais. Le choix se fait dans les Paramètres (groupe « Langue »).

---

## 3. L'écran principal

```
+--------------------- En-tête : actions projet · navigateur · compteur de tokens ---------------------+
| Barre   | Explorateur | Éditeur de blocs                                                              |
| d'acti- | de fichiers | (cartes de code)                                                              |
| vité    |             |                                                                               |
|         |             +-------------------------------------------------------------------------------+
|         |             | Terminal                                                                      |
+---------+-------------+-------------------------------------------------------------------------------+
| Barre du bas : dossier · outils · projet · fichier · encodage · langage · Formation (rouge)           |
+---------------------------------------------------------------------------------------------------------+
```
Le Panneau de contrôle n'est pas une colonne : il prend **toute la page** quand on l'ouvre (F8 ou barre d'activité), puis on revient à l'éditeur par le même bouton.

### 3.1 L'en-tête (en haut)
| Bouton | Rôle |
|---|---|
| Dossier (bleu) | Ouvrir un projet existant. |
| Nouveau document | Créer un nouveau projet Django et l'ouvrir automatiquement. |
| **Rouge — Agent Gy** | Ouvre le projet de l'agent Gy (section 4). |
| Copier | Cloner un projet : dépôt git ou archive ZIP, éventuellement via Tor. |
| Au centre : enregistrer / exporter en `.gyboard` | Emballer tout le projet (code, base, médias) dans un seul fichier `.gyboard`. |
| Au centre : navigateur intégré | Ouvre un navigateur complet dans l'application. |
| À droite : compteur de tokens | Consommation de l'IA (section 6.6). |

### 3.2 La barre d'activité (colonne d'icônes à gauche)
En haut : **Explorateur de fichiers**, **Panneau de contrôle**, **Terminal**. Dessous, les **constructeurs sans code** (un clic ouvre un assistant visuel qui écrit le code à votre place) :

Modèles · Formulaires · Vues · Logique · Templates · Middleware / Celery · URLs · Admin / AppConfig · Migrations · Modèles IA · Natif C/C++ · JavaScript · CSS · README · Signals · Templatetags.

En bas : **Paramètres du projet** et **Configuration Django** (`settings.py`). Si la colonne est trop haute pour l'écran, la zone des constructeurs défile.

### 3.3 L'explorateur de fichiers
Il liste le projet ouvert. Un clic droit (ou le mode sélection) offre : ouvrir, ouvrir avec une autre application, éditer, renommer, copier, couper, coller, nouveau fichier ici, importer ici, supprimer. Dans l'explorateur : **Suppr** supprime, **F2** renomme, **Entrée** ouvre.

### 3.4 Le terminal
Un champ de commande en bas, l'historique au-dessus. Haut / Bas rappellent les commandes précédentes, **Ctrl+L** efface le journal. Un bouton bascule entre « commandes en root » et « session utilisateur graphique ». Le bouton **Console** montre ce que le système dit de l'application elle-même.

### 3.5 La barre du bas (barre de statut)
De gauche à droite :
- **Dossier de travail** : changer de dossier.
- **Espace pour les informations** : masque les boutons d'outils pour donner toute la largeur au nom du projet et du fichier ; un second clic les réaffiche.
- **Contextes réduits** (n'apparaît que s'il y en a) : affiche ou replie la liste des fenêtres que vous avez réduites. Elles restent ouvertes en arrière-plan.
- **Outils système** (toujours visibles) : gestionnaire de fichiers, console, éditeur de texte, disques, moniteur système, réglages avancés, apparence, manettes. Chacun lance l'outil du même nom.
- **Boutons de maintenance** (poste du mainteneur seulement, absents en live) : racine de l'application, `.conf`, nettoyage des traces, etc. L'utilisateur final ne les voit pas.
- Nom du projet, du fichier, chemin, encodage, langage du fichier.
- **Bouton rouge « Formation »** (extrémité droite) : ouvre le dossier des formations, qui contient ce guide.

### 3.6 Raccourcis clavier
| Touche | Action |
|---|---|
| **Ctrl+P** | Ouvrir un projet |
| **Ctrl+N** | Nouveau fichier |
| **Ctrl+S** | Enregistrer |
| **Ctrl+Z** / **Ctrl+Maj+Z** | Annuler / rétablir |
| **Ctrl+W** | Fermer l'onglet actif |
| **Ctrl+Tab** / **Ctrl+Maj+Tab** | Onglet suivant / précédent |
| **F5** | Exécuter le fichier courant |
| **F9** | Afficher / masquer l'explorateur |
| **F8** | Ouvrir / fermer le Panneau de contrôle |
| **F12** | Ouvrir / fermer le terminal |
| **Alt+1** | Focus sur l'explorateur |
| **Alt+2** | Focus sur le premier bloc de l'éditeur |
| **Alt+3** | Focus sur la recherche du Panneau de contrôle |
| **Alt+4** | Focus sur le champ de commande du terminal |

Attention : les infobulles de la barre d'activité indiquent « Panneau de contrôle (F12) » et « Terminal (F8) ». Ce sont les touches ci-dessus qui font foi.

---

## 4. Ouvrir le projet de l'agent Gy

Cliquez sur le **bouton rouge de l'en-tête (Agent Gy)**. Il ouvre directement le dossier `base_projects/agentgy` de GSCode et affiche ses fichiers dans l'explorateur. Il **ne fait aucune copie** : ce que vous modifiez est le projet livré avec l'application.

Si vous voulez travailler sur une copie à vous, utilisez **Cloner** ou copiez le dossier dans votre dossier de travail, puis ouvrez-le avec le bouton **Dossier**.

Vous y trouverez notamment :
- `manage.py` et `gyplatform/` : le point d'entrée et les réglages (`settings.py`) ;
- `engine/` : le cœur de l'application web (les 12 onglets, l'IA, les calculs) ;
- `IA/` : l'entraînement des modèles ;
- `docs/` : les trois guides de l'agent Gy.

---

## 5. Éditer le code avec l'éditeur de blocs

GSCode ne vous montre pas un fichier d'un seul tenant : il le découpe en **blocs** (une fonction, une classe, une balise HTML…). Chaque bloc est une **carte** que l'on peut lire, modifier, copier, déplacer ou supprimer.

### 5.1 Ouvrir un fichier
Cliquez sur un fichier dans l'explorateur : ses blocs apparaissent. Un fichier hors du projet s'ouvre avec le bouton **Ouvrir un fichier indépendant**.

### 5.2 La barre d'outils de l'éditeur
| Bouton | Rôle |
|---|---|
| Ajouter | Ajouter un bloc au point d'insertion. |
| Compacté | Découpage strict : une balise = un bloc (HTML et templates). |
| Deeper | Continuer avec une IA web (section 6.5). |
| Annuler / Rétablir | Revenir en arrière ou avancer (Ctrl+Z / Ctrl+Maj+Z). |
| Tout développer / Tout réduire | Ouvrir ou refermer toutes les cartes. |
| Exécuter | Lance le fichier courant (F5). |
| Lien CSS | Ouvre la feuille de style liée au fichier. |
| Aperçu Markdown | Pour les `.md` : rendu comme sur GitHub. |
| Ouvrir un fichier indépendant | Fichier hors projet. |
| **Enregistrer** | Écrit le fichier sur le disque (Ctrl+S). |
| Enregistrer sous | Écrit une copie indépendante. |
| Génération IA du fichier entier | Section 6.3. |
| Mode mono | Affiche le fichier entier dans un seul éditeur, avec sa recherche. |
| Flèche haut / bas | Masque ou réaffiche la barre de recherche et les boutons pour laisser toute la place aux blocs. |

La zone d'action principale (barre de recherche et boutons) est **masquée par défaut** : utilisez la flèche pour la faire apparaître.

### 5.3 Une carte de bloc
Les boutons d'une carte **n'apparaissent qu'au survol**, quand le bloc est sélectionné (clic sur son en-tête, seul moyen sur écran tactile) ou quand le clavier est dedans. Ils offrent :
- **Voir / Éditer** et **Édition inline** : lire ou modifier le code ;
- **Copier**, **Supprimer**, **Monter / Descendre** ;
- **IA** (modifier avec l'IA) et **Expliquer** (section 6) ;
- **Éditeur sans code** (selon le type de bloc) : un formulaire pour modifier la logique sans écrire de syntaxe ;
- **Utiliser comme contexte** : copie le bloc pour le coller dans une IA externe.

Au clavier : **Haut / Bas** passent d'un bloc à l'autre, **Entrée** ouvre l'édition, **Suppr** supprime. Ctrl+clic sélectionne plusieurs blocs à la fois (ils servent alors de contexte à Deeper).

### 5.4 Les constructeurs sans code
Chaque icône de la barre d'activité ouvre un assistant (liste de l'existant en lecture seule, plus un bouton « + » pour ajouter). L'assistant écrit le code correct dans le bon fichier. Dans ces assistants, le bouton **Utiliser** transforme une fonction déjà détectée en appel prêt à l'emploi, et **Documenter** ajoute une explication au bloc.

---

## 6. Brancher et utiliser l'IA

### 6.1 Choisir le moteur
Ouvrez les **Paramètres** (barre d'activité, en bas). Deux voies :

**Local (llama.cpp)** — l'IA tourne sur votre machine.
- *llama-server path* : le programme (par défaut `/bin/llama-server`) ;
- *.gguf model path* : le fichier modèle ;
- *Host* et *Port* : `127.0.0.1` et `8080` par défaut.
Le Panneau de contrôle (section « Services IA ») permet de démarrer, arrêter et installer ce serveur.

**Externe** — un fournisseur compatible OpenAI. Choisissez dans la liste : OpenAI, Anthropic (Claude), DeepSeek, Qwen (DashScope), GLM (Z.ai). Le choix remplit l'adresse et le modèle ; ajoutez votre **clé d'API**. Laissez le fournisseur sur « Local » pour revenir au serveur local.

Rien n'est envoyé à un fournisseur externe tant que vous n'avez pas rempli son adresse.

### 6.2 Modifier un bloc avec l'IA
1. Sur la carte du bloc, cliquez sur **IA**.
2. La fenêtre montre le code actuel à gauche et la proposition à droite. Décrivez la modification voulue dans le champ de saisie (150 mots maximum).
3. Relisez la proposition à droite.
4. **Conserver** (bouton de validation) pour l'appliquer, ou le bouton de fermeture pour quitter sans rien changer.

Deux interrupteurs en haut : **Auto-Apply** (la proposition est appliquée dès qu'elle arrive) et **Fichier entier** (l'IA travaille sur tout le fichier au lieu du seul bloc). Laissez Auto-Apply désactivé tant que vous n'avez pas l'habitude : vous gardez la décision.

### 6.3 Générer ou réécrire un fichier entier
Bouton **génération IA du fichier entier** de la barre d'outils : l'IA reçoit le contenu actuel et votre consigne, et renvoie le fichier complet, qui remplace les blocs existants. Utilisez-le pour un nouveau fichier ou une réécriture assumée.

### 6.4 Comprendre sans rien changer
Bouton **Expliquer** d'une carte : l'IA traduit le bloc en langage courant, **sans modifier ni recommander** quoi que ce soit. Une plage de lignes (de / à) permet de n'expliquer qu'un passage. Même principe pour l'analyseur de logs et le générateur de commandes.

### 6.5 Mode Projet et Deeper
- **Mode Projet** : l'IA répond avec plusieurs fichiers. GSCode les liste, vous confirmez, puis il les crée dans le dossier choisi.
- **Deeper** : poursuit la tâche avec une IA web (dans le navigateur intégré) en gardant le contexte du projet. Bouton **Ramener** : tant qu'il est actif, toute sélection de texte dans la fenêtre vous propose de la rapatrier dans le projet.

### 6.6 Compteur de tokens et prompts
- Le **compteur de tokens** (en haut à droite) cumule ce que l'IA consomme, local comme externe ; sa remise à zéro (heure, jour, semaine, mois, jamais) se règle dans son menu.
- Le **gestionnaire de prompts** garde vos consignes réutilisables : les voir, éditer, copier, supprimer, en ajouter.

### 6.7 La voix (facultatif)
Reconnaissance vocale (Whisper) et synthèse vocale (CrispASR) se règlent dans les Paramètres ; leurs serveurs se démarrent depuis « Services IA » du Panneau de contrôle.

**Règle d'or** : l'IA propose et explique, **vous décidez**. Rien n'est écrit dans un fichier sans que vous l'ayez validé (hors Auto-Apply que vous auriez activé vous-même).

---

## 7. Le Panneau de contrôle

Ouvrez-le avec **F8** ou le bouton de la barre d'activité. Il se présente en **cartes** (une par service), plus un tableau de bord en tuiles, un tableau de bord temps réel (charge, mémoire, réseau, tables, journal) et une barre de **recherche** (Alt+3) pour retrouver une action.

Cartes utiles ici :
- **Lancement** : démarre et arrête le serveur de développement (**Dev Server**), **Gunicorn** et **Uvicorn**, chacun avec un voyant (vert = actif) et le port utilisé. Des boutons à côté publient le serveur sur Tor.
- **Commandes Django** : `makemigrations`, `migrate`, `createsuperuser`, `collectstatic`, `check`, `shell`, `startapp`… sans ouvrir de terminal.
- **Ports et URLs** : vérifier les ports, libérer un port, ouvrir le pare-feu, **URLs accessibles** (ouvre l'adresse dans le navigateur du système), **gérer les serveurs actifs**.
- **Services IA** : serveurs Llama, Whisper et CrispASR.
- **Serveurs de base** : PostgreSQL, Redis, Nginx, SSH, réplication, environnements virtuels.
- **Extensions (plugins)** et **Archives de base de données**.

Quand une action du panneau écrit dans le terminal, GSCode vous y ramène et un message propose de revenir au panneau.

---

## 8. Lancer, paramétrer et configurer l'agent Gy

Le projet est ouvert (section 4). Suivez les étapes dans l'ordre.

### 8.1 Préparer la base (une seule fois)
Dans le Panneau de contrôle, carte **Commandes Django** :
1. **makemigrations** (application `engine`) ;
2. **migrate** ;
3. **createcachetable** (aussi fait automatiquement au premier appel) ;
4. **collectstatic** ;
5. **check** : ne doit signaler aucun point bloquant.

La base est un fichier SQLite (`db.sqlite3`) créé dans le projet. Rien à installer.

### 8.2 Lancer le serveur
Carte **Lancement** :
- **Dev Server** pour essayer : il choisit un port libre à partir de 8000 et l'affiche. Le mode debug n'est actif qu'avec ce serveur.
- **Gunicorn** pour un usage réel (derrière Nginx si vous exposez le site).
- Pour une exposition anonyme, démarrez le **relais Tor** puis le bouton Tor correspondant au serveur choisi.

Le terminal affiche « Dev server on port … ». Ouvrez ensuite l'adresse avec **URLs accessibles** ou dans le navigateur intégré.

### 8.3 Lancer le worker Celery (obligatoire pour l'IA)
L'IA de l'agent, l'entraînement des modèles, les imports et les documents tournent en arrière-plan grâce à un **worker Celery**. Le Panneau de contrôle n'a pas de bouton pour lui : lancez dans le **terminal** de GSCode, depuis le dossier du projet :

```
celery -A gyplatform worker --pool=solo
```

Sans worker, les cartes du Dashboard et les entraînements restent « en attente ».

### 8.4 Redis (pour le temps réel)
La progression en direct (tâches, notifications, tableaux BI) passe par WebSocket et Redis (adresse 127.0.0.1:6379 par défaut, modifiable par `GYPLATFORM_REDIS_HOST` / `GYPLATFORM_REDIS_PORT`). Démarrez **Redis** depuis le Panneau de contrôle. Pour un simple essai local sans Redis, la couche de messages peut être remplacée par une version en mémoire dans `gyplatform/settings.py` (voir `maintenance.md`).

### 8.5 Créer le compte administrateur et se connecter
Carte **Commandes Django** : **superuser** (créer le super-utilisateur Django, pour l'administration). Ouvrez ensuite la page de connexion de l'agent Gy. Les employés se connectent avec leur adresse et leur mot de passe ; l'inscription de nouveaux employés et l'espace client sont décrits dans `users.md` (sections 2 et 12).

### 8.6 Configurer le moteur IA de l'agent
L'agent Gy a **son propre réglage** de moteur IA, distinct de celui de GSCode. Dans l'interface web, ouvrez la **configuration IA** (bouton dédié du Dashboard) et choisissez :
- **Local** : adresse et port du serveur llama.cpp (127.0.0.1 et 8080 par défaut, comme dans GSCode — vous pouvez donc partager le même serveur lancé depuis « Services IA ») ;
- **Externe** : adresse compatible OpenAI (ou Anthropic), nom du modèle, clé d'API. La clé n'est jamais réaffichée en clair.

Un compteur de tokens par entreprise prévient quand un seuil est atteint.

### 8.7 Premier essai
1. Ouvrez une table, onglet **Dashboard**, posez une question puis **Créer la carte**.
2. Vous devez voir la progression, puis une carte avec résultats et graphiques.
3. Si rien ne bouge : vérifiez que le worker Celery tourne et que le moteur IA répond (section 9).

La suite (créer des tables, les 12 onglets, recommandations, paiement, client) est dans `base_projects/agentgy/docs/users.md`.

### 8.8 Au quotidien
- **Sauvegarde** : `python manage.py sauvegarder` (base + médias, archive datée). À planifier chaque jour et à copier hors de la machine.
- **Contrôle** : l'adresse `/sante/` répond « ok » quand tout va bien.
- **Arrêt** : arrêtez les services depuis le Panneau de contrôle (bouton stop de chaque ligne) ; la liste « Gérer les serveurs » montre tous ceux qui tournent, tous projets confondus.

---

## 9. Si quelque chose ne marche pas

| Symptôme | Que faire |
|---|---|
| Aucun projet affiché | Vérifier le dossier de travail (barre du bas) ou utiliser le bouton **Dossier** de l'en-tête. |
| Le bouton Formation dit « Dossier introuvable » | Les cours s'ouvrent depuis `legal/formation/`, livré avec l'application (à côté des conditions d'utilisation) ; s'il manque, l'installation est incomplète : réinstallez ou ouvrez le dossier `documentation_officielle` du projet. |
| L'IA ne répond pas (GSCode) | Paramètres : vérifier host et port, ou l'adresse et la clé du fournisseur ; démarrer le serveur depuis « Services IA ». |
| L'IA ne répond pas (agent Gy) | Vérifier le worker Celery (8.3), puis la configuration IA de l'agent (8.6). |
| Le Dev Server ne démarre pas | Regarder le terminal : port occupé (le panneau en cherche un libre), migrations manquantes (8.1). |
| Page sans style | Lancer **collectstatic**. |
| Pas de progression en direct | Démarrer Redis (8.4). |
| Un bouton semble absent | Les boutons de maintenance n'existent qu'en mode persistant ; les boutons d'une carte de bloc n'apparaissent qu'au survol ou à la sélection. |
| Autre | Ouvrir le **terminal** puis la **console** : ils montrent ce que dit l'application. Signalez le message exact au mainteneur. |

---

## 10. Aide-mémoire

1. **Bouton rouge de l'en-tête** : ouvre l'agent Gy.
2. **Paramètres** : brancher l'IA (local ou externe).
3. **Panneau de contrôle (F8)** : migrations, Dev Server / Gunicorn, Redis.
4. **Terminal (F12)** : `celery -A gyplatform worker --pool=solo`.
5. **Navigateur** : se connecter, puis configuration IA de l'agent.
6. **Bouton rouge de la barre du bas** : les formations, dont ce guide.
