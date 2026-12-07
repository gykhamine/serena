```text
================================================================================
     GCI — GYKHAMINE CONCEPT INVESTIGATION
     COURS EXHAUSTIF : DATA SCIENCE & RÉSEAUX SOCIAUX
     Maîtriser la Donnée Sociale avec Django
================================================================================
     Auteur  : GCI — Département Formation & Intelligence Analytique
     Version : 1.0 — Édition Complète
     Format  : Bible Professionnelle
     Langue  : Français
     Spécialité : Analyse des Réseaux Sociaux — Django Backend — Big Data Social
================================================================================

                              TABLE DES MATIÈRES

  PARTIE I    — L'ÉCOSYSTÈME DE LA DONNÉE SOCIALE
  PARTIE II   — ARCHITECTURE DJANGO POUR LA DATA SCIENCE
  PARTIE III  — COLLECTE ET INGESTION DES DONNÉES SOCIALES
  PARTIE IV   — MODÉLISATION DES DONNÉES SOCIALES AVEC DJANGO
  PARTIE V    — ANALYSE EXPLORATOIRE DES DONNÉES SOCIALES (EDA)
  PARTIE VI   — TRAITEMENT DU LANGAGE NATUREL (NLP) POUR LES RÉSEAUX
  PARTIE VII  — ANALYSE DE GRAPHES ET DE RÉSEAUX
  PARTIE VIII — MACHINE LEARNING APPLIQUÉ AUX RÉSEAUX SOCIAUX
  PARTIE IX   — PIPELINES DE DONNÉES TEMPS RÉEL AVEC DJANGO
  PARTIE X    — SYSTÈMES DE RECOMMANDATION SOCIAUX
  PARTIE XI   — DÉTECTION D'ANOMALIES ET MODÉRATION AUTOMATIQUE
  PARTIE XII  — TABLEAUX DE BORD ET APIs ANALYTIQUES AVEC DJANGO
  PARTIE XIII — DÉPLOIEMENT, SCALABILITÉ ET ÉTHIQUE

================================================================================
PARTIE I — L'ÉCOSYSTÈME DE LA DONNÉE SOCIALE
================================================================================

────────────────────────────────────────────────────────────────────────────────
1.1  QU'EST-CE QUE LA DONNÉE SOCIALE ?
────────────────────────────────────────────────────────────────────────────────

La donnée sociale est toute trace numérique produite par un individu
dans le cadre de ses interactions sur une plateforme sociale.
Elle est fondamentalement différente des données transactionnelles classiques.

CARACTÉRISTIQUES DISTINCTIVES :

  [A] RELATIONNELLE
      — La donnée sociale n'existe pas isolément
      — Elle prend sens dans le réseau d'interactions (qui suit qui, qui like quoi)
      — Un utilisateur sans connexion est une île sans valeur analytique

  [B] TEMPORELLE ET VIVE
      — Elle vieillit très vite (un tweet de 2020 est déjà historique)
      — Les tendances peuvent émerger en quelques minutes
      — Requiert des pipelines temps réel, pas des traitements batch mensuels

  [C] MULTIMODALE
      — Texte (posts, commentaires, bio)
      — Images (photos, miniatures, stories)
      — Vidéos (Reels, TikTok, Lives)
      — Graphes (connexions, followers, mentions)
      — Méta-données (horaire, géolocalisation, appareil)

  [D] BRUITÉE ET BIAISÉE
      — Faux comptes (bots), trolls, spam
      — Sur-représentation de certaines populations
      — Biais de confirmation dans les interactions
      — Données manquantes stratégiques (comptes privés)

  [E] VOLUMINEUSE ET VÉLOCE
      — Twitter : ~500 millions de tweets/jour
      — Instagram : ~100 millions de photos/jour
      — TikTok : ~1 milliard de vidéos regardées/jour
      — Les règles du Big Data s'appliquent : Volume, Vélocité, Variété, Véracité

DÉFINITION OPÉRATIONNELLE :

  "La donnée sociale est la matière première d'une économie de l'attention.
   L'analyser, c'est comprendre les comportements humains à l'échelle.
   La modéliser, c'est construire des systèmes capables de prédire, recommander
   et influencer des décisions collectives."

────────────────────────────────────────────────────────────────────────────────
1.2  LES TYPES DE DONNÉES PRODUITES SUR LES RÉSEAUX SOCIAUX
────────────────────────────────────────────────────────────────────────────────

DONNÉES UTILISATEUR (Profil)
  — Identifiant unique (user_id)
  — Pseudonyme, nom réel (si public)
  — Biographie, centres d'intérêt
  — Date d'inscription, localisation déclarée
  — Nombre de followers/following
  — Score de vérification (compte certifié ou non)

DONNÉES DE CONTENU (Posts)
  — Texte brut du post
  — Médias attachés (image, vidéo, audio)
  — Hashtags, mentions, URLs intégrées
  — Langue détectée
  — Horodatage précis (timestamp)
  — Géolocalisation (si activée)
  — Plateforme source (mobile, web, API)

DONNÉES D'ENGAGEMENT (Interactions)
  — Likes / Reactions (type de réaction sur Facebook)
  — Commentaires (avec leur propre structure récursive)
  — Partages / Retweets / Reposts
  — Vues (impressions vs engagements distincts)
  — Clics sur liens
  — Durée de visionnage (vidéos)
  — Temps passé sur un post (scroll depth)

DONNÉES RELATIONNELLES (Graphes)
  — Relations de suivi (following/followers)
  — Relations de blocage ou silence
  — Groupes, communautés, espaces
  — Co-mentions (A mentionne B dans le même post que C)
  — Réseaux de partage (qui retweete qui)

DONNÉES COMPORTEMENTALES (Signaux implicites)
  — Sessions de navigation (séquence de pages visitées)
  — Heure de connexion
  — Appareils utilisés
  — Recherches effectuées
  — Contenus regardés sans interaction (signal silencieux)

DONNÉES CONTEXTUELLES (Méta)
  — Campagnes publicitaires associées
  — A/B tests en cours sur la plateforme
  — Événements mondiaux corrélés (élections, crises)
  — Tendances algorithmiques (sujet boosté ou non)

────────────────────────────────────────────────────────────────────────────────
1.3  ENJEUX DE LA DATA SCIENCE POUR LES RÉSEAUX SOCIAUX
────────────────────────────────────────────────────────────────────────────────

Les questions auxquelles répond un Data Scientist dans ce domaine :

  QUESTION 1 — COMPRENDRE L'ENGAGEMENT
    → Quels contenus génèrent le plus d'engagement et pourquoi ?
    → Quel est le meilleur horaire de publication pour mon audience ?
    → Quel format (texte, image, vidéo) performe le mieux selon la niche ?

  QUESTION 2 — DÉTECTER LES COMMUNAUTÉS
    → Qui sont les groupes d'influence dans mon réseau ?
    → Comment segmenter mes utilisateurs par comportement ?
    → Quels clusters partagent les mêmes valeurs ou intérêts ?

  QUESTION 3 — ANALYSER LE SENTIMENT
    → Que pensent vraiment les utilisateurs de ma marque ?
    → Quelle est la tonalité dominante autour d'un hashtag ?
    → Comment évolue le sentiment dans le temps ?

  QUESTION 4 — PRÉDIRE LES COMPORTEMENTS
    → Quels utilisateurs vont se désinscrire (churn) ?
    → Quels contenus vont devenir viraux ?
    → Quel utilisateur va convertir en client payant ?

  QUESTION 5 — RECOMMANDER ET PERSONNALISER
    → Quel contenu montrer à quel utilisateur et à quel moment ?
    → Quels comptes suggérer de suivre ?
    → Quelles publicités sont les plus pertinentes pour ce segment ?

  QUESTION 6 — MODÉRER ET PROTÉGER
    → Comment détecter les faux comptes automatiquement ?
    → Comment identifier les discours haineux en temps réel ?
    → Comment repérer les campagnes de désinformation ?

================================================================================
PARTIE II — ARCHITECTURE DJANGO POUR LA DATA SCIENCE
================================================================================

────────────────────────────────────────────────────────────────────────────────
2.1  POURQUOI DJANGO POUR UN PROJET DATA SCIENCE SOCIAL ?
────────────────────────────────────────────────────────────────────────────────

Django est un framework web Python orienté "batteries included".
Dans un contexte de data science pour les réseaux sociaux, il joue plusieurs
rôles critiques simultanément.

RÔLES DE DJANGO DANS UN PROJET DATA SCIENCE SOCIAL :

  [1] INGESTION DE DONNÉES
      → Gestion des webhooks (réception de données push)
      → Collecteurs périodiques (avec Celery + Beat)
      → APIs d'import pour les datasets historiques

  [2] STOCKAGE ET GESTION DES DONNÉES
      → ORM puissant pour structurer les entités sociales
      → Migrations pour faire évoluer le schéma de données
      → Connexion native aux bases PostgreSQL, MySQL, SQLite

  [3] EXPOSITION DES ANALYSES
      → Django REST Framework pour servir les résultats ML
      → Endpoints analytiques pour les tableaux de bord
      → Webhooks sortants pour notifier des systèmes tiers

  [4] INTERFACE D'ADMINISTRATION
      → Django Admin pour superviser les pipelines
      → Visualisation des modèles ML déployés
      → Gestion des utilisateurs et des droits d'accès aux données

  [5] ORCHESTRATION
      → Intégration avec Celery pour les tâches asynchrones
      → Scheduler pour les jobs de retraining de modèles
      → File d'attente pour les traitements NLP intensifs

AVANTAGES CLÉS POUR LA DATA SCIENCE :
  — Même langage que la stack data (Python)
  — ORM génère des requêtes SQL optimisées
  — Écosystème riche d'intégrations (Redis, Elasticsearch, S3)
  — Facilité d'intégration de scripts Pandas/scikit-learn directement
  — Sécurité native (CSRF, XSS, injection SQL)

────────────────────────────────────────────────────────────────────────────────
2.2  STRUCTURE D'UN PROJET DJANGO DATA SCIENCE SOCIAL
────────────────────────────────────────────────────────────────────────────────

ORGANISATION RECOMMANDÉE DU PROJET :

  social_ds_project/
  │
  ├── config/                        # Configuration centrale
  │   ├── settings/
  │   │   ├── base.py                # Paramètres communs
  │   │   ├── dev.py                 # Développement local
  │   │   └── prod.py                # Production
  │   ├── urls.py
  │   └── wsgi.py
  │
  ├── apps/
  │   ├── ingestion/                 # Collecte de données sociales
  │   │   ├── models.py              # RawPost, RawUser, RawEngagement
  │   │   ├── collectors/            # Scripts de collecte par plateforme
  │   │   │   ├── twitter.py
  │   │   │   ├── instagram.py
  │   │   │   └── tiktok.py
  │   │   └── tasks.py               # Tâches Celery d'ingestion
  │   │
  │   ├── processing/                # Nettoyage et transformation
  │   │   ├── cleaners.py            # Fonctions de nettoyage
  │   │   ├── feature_engineering.py # Construction des features
  │   │   └── tasks.py               # Tâches Celery de traitement
  │   │
  │   ├── analytics/                 # Analyses et statistiques
  │   │   ├── models.py              # AnalyticsReport, MetricSnapshot
  │   │   ├── services/
  │   │   │   ├── sentiment.py       # Analyse de sentiment
  │   │   │   ├── engagement.py      # Métriques d'engagement
  │   │   │   └── community.py       # Détection de communautés
  │   │   └── views.py               # API endpoints analytiques
  │   │
  │   ├── ml/                        # Machine Learning
  │   │   ├── models_registry/       # Modèles ML sérialisés (.pkl, .joblib)
  │   │   ├── trainers/              # Scripts d'entraînement
  │   │   ├── predictors/            # Inférence en production
  │   │   └── evaluators/            # Métriques et monitoring
  │   │
  │   ├── recommender/               # Système de recommandation
  │   │   ├── collaborative.py       # Filtrage collaboratif
  │   │   ├── content_based.py       # Filtrage par contenu
  │   │   └── hybrid.py              # Système hybride
  │   │
  │   └── api/                       # API REST principale
  │       ├── serializers.py
  │       ├── views.py
  │       └── urls.py
  │
  ├── data/                          # Données locales (dev uniquement)
  │   ├── raw/                       # Données brutes importées
  │   ├── processed/                 # Données nettoyées
  │   └── exports/                   # Exports analytiques
  │
  ├── notebooks/                     # Jupyter Notebooks d'exploration
  │   ├── 01_eda_users.ipynb
  │   ├── 02_sentiment_analysis.ipynb
  │   └── 03_community_detection.ipynb
  │
  ├── requirements/
  │   ├── base.txt
  │   ├── dev.txt
  │   └── prod.txt
  │
  └── docker-compose.yml

────────────────────────────────────────────────────────────────────────────────
2.3  STACK TECHNOLOGIQUE COMPLÈTE
────────────────────────────────────────────────────────────────────────────────

BACKEND FRAMEWORK
  — Django 4.2+ (LTS recommandé pour la production)
  — Django REST Framework : API JSON robuste
  — Django Channels : WebSocket pour données temps réel

BASE DE DONNÉES
  — PostgreSQL 15+ : base principale (JSONB pour données semi-structurées)
  — Redis 7+ : cache, sessions, broker Celery, pub/sub temps réel
  — Elasticsearch 8+ : indexation full-text et recherche analytique
  — ClickHouse (optionnel) : entrepôt analytique haute performance (OLAP)

TRAITEMENT ASYNCHRONE
  — Celery 5+ : file de tâches asynchrones
  — Celery Beat : scheduling périodique (cron-like)
  — Flower : monitoring des tâches Celery

DATA SCIENCE
  — Pandas / Polars : manipulation de DataFrames
  — NumPy : calculs numériques
  — scikit-learn : ML classique
  — SpaCy / HuggingFace Transformers : NLP
  — NetworkX : analyse de graphes
  — Surprise / LightFM : systèmes de recommandation

STOCKAGE OBJETS (pour médias et modèles)
  — AWS S3 / MinIO : stockage des fichiers lourds
  — Django Storages : intégration native

MONITORING ET OBSERVABILITÉ
  — Sentry : suivi des erreurs
  — Prometheus + Grafana : métriques système
  — Django Silk : profiling des requêtes

REQUIREMENTS BASE (requirements/base.txt) :

  django==4.2.11
  djangorestframework==3.15.1
  django-cors-headers==4.3.1
  celery==5.3.6
  redis==5.0.1
  psycopg2-binary==2.9.9
  pandas==2.2.1
  numpy==1.26.4
  scikit-learn==1.4.1
  spacy==3.7.4
  transformers==4.39.0
  networkx==3.2.1
  elasticsearch==8.12.1
  django-storages==1.14.2
  boto3==1.34.54
  gunicorn==21.2.0
  python-dotenv==1.0.1

────────────────────────────────────────────────────────────────────────────────
2.4  CONFIGURATION DJANGO OPTIMISÉE POUR LA DATA SCIENCE
────────────────────────────────────────────────────────────────────────────────

SETTINGS/BASE.PY :

  import os
  from pathlib import Path
  from dotenv import load_dotenv

  load_dotenv()

  BASE_DIR = Path(__file__).resolve().parent.parent.parent

  INSTALLED_APPS = [
      'django.contrib.admin',
      'django.contrib.auth',
      'django.contrib.contenttypes',
      'django.contrib.sessions',
      'django.contrib.messages',
      'django.contrib.staticfiles',
      # Third-party
      'rest_framework',
      'corsheaders',
      'django_celery_beat',
      'django_celery_results',
      # Apps internes
      'apps.ingestion',
      'apps.processing',
      'apps.analytics',
      'apps.ml',
      'apps.recommender',
      'apps.api',
  ]

  DATABASES = {
      'default': {
          'ENGINE': 'django.db.backends.postgresql',
          'NAME': os.getenv('DB_NAME', 'social_ds'),
          'USER': os.getenv('DB_USER', 'postgres'),
          'PASSWORD': os.getenv('DB_PASSWORD'),
          'HOST': os.getenv('DB_HOST', 'localhost'),
          'PORT': os.getenv('DB_PORT', '5432'),
          'CONN_MAX_AGE': 60,  # Connexions persistantes
          'OPTIONS': {
              'connect_timeout': 10,
          }
      }
  }

  CACHES = {
      'default': {
          'BACKEND': 'django.core.cache.backends.redis.RedisCache',
          'LOCATION': os.getenv('REDIS_URL', 'redis://localhost:6379/0'),
          'OPTIONS': {
              'CLIENT_CLASS': 'django_redis.client.DefaultClient',
              'CONNECTION_POOL_KWARGS': {'max_connections': 100},
          },
          'TIMEOUT': 300,  # 5 minutes par défaut
      }
  }

  # Celery
  CELERY_BROKER_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/1')
  CELERY_RESULT_BACKEND = 'django-db'
  CELERY_ACCEPT_CONTENT = ['application/json']
  CELERY_TASK_SERIALIZER = 'json'
  CELERY_RESULT_SERIALIZER = 'json'
  CELERY_TIMEZONE = 'UTC'
  CELERY_TASK_TRACK_STARTED = True
  CELERY_TASK_TIME_LIMIT = 30 * 60  # 30 minutes max par tâche

  # DRF
  REST_FRAMEWORK = {
      'DEFAULT_AUTHENTICATION_CLASSES': [
          'rest_framework.authentication.TokenAuthentication',
          'rest_framework.authentication.SessionAuthentication',
      ],
      'DEFAULT_PERMISSION_CLASSES': [
          'rest_framework.permissions.IsAuthenticated',
      ],
      'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
      'PAGE_SIZE': 50,
      'DEFAULT_THROTTLE_CLASSES': [
          'rest_framework.throttling.UserRateThrottle',
      ],
      'DEFAULT_THROTTLE_RATES': {
          'user': '1000/day',
          'analytics': '100/hour',
      }
  }

================================================================================
PARTIE III — COLLECTE ET INGESTION DES DONNÉES SOCIALES
================================================================================

────────────────────────────────────────────────────────────────────────────────
3.1  STRATÉGIES DE COLLECTE DE DONNÉES SOCIALES
────────────────────────────────────────────────────────────────────────────────

La collecte de données sociales est la fondation de tout projet.
Elle doit être légale, robuste, reproductible et traçable.

MÉTHODES DE COLLECTE :

  [1] APIS OFFICIELLES
      → Twitter/X API v2, Instagram Graph API, TikTok Display API
      → Avantage : données structurées, légales, fiables
      → Inconvénient : rate limits stricts, accès payant pour les volumes
      → Recommandé pour : projets professionnels, production

  [2] WEB SCRAPING
      → BeautifulSoup, Scrapy, Playwright (pour le JS dynamique)
      → Avantage : accès à des données non exposées via API
      → Inconvénient : fragile, potentiellement illégal selon les CGU
      → Recommandé pour : recherche académique, prototypage

  [3] DATASETS PUBLICS
      → Kaggle, HuggingFace Datasets, SNAP (Stanford Network Analysis Project)
      → Avantage : prêts à l'emploi, anonymisés, légaux
      → Inconvénient : données historiques, contexte parfois limité
      → Recommandé pour : apprentissage, développement de modèles

  [4] WEBHOOKS / STREAMING
      → Twitter Filtered Stream, Meta Webhooks, YouTube Data API push
      → Avantage : données en temps réel, pas de polling
      → Inconvénient : complexité d'infrastructure, gestion des connexions
      → Recommandé pour : monitoring temps réel, alertes

  [5] DONNÉES PROPRIÉTAIRES
      → Export de votre propre plateforme
      → Partenariats data avec d'autres plateformes
      → Avantage : données complètes, pas de restrictions
      → Inconvénient : limité à votre écosystème

RÈGLE ÉTHIQUE ET LÉGALE FONDAMENTALE :

  "Toute collecte de données sociales doit respecter :
   — Le RGPD (si utilisateurs européens)
   — Les Conditions Générales d'Utilisation de la plateforme
   — Le principe de minimisation des données
   — Le droit à l'oubli des utilisateurs"

────────────────────────────────────────────────────────────────────────────────
3.2  COLLECTEUR TWITTER/X AVEC DJANGO
────────────────────────────────────────────────────────────────────────────────

APPS/INGESTION/COLLECTORS/TWITTER.PY :

  import tweepy
  import logging
  from django.conf import settings
  from django.utils import timezone
  from apps.ingestion.models import RawPost, RawUser

  logger = logging.getLogger(__name__)

  class TwitterCollector:
      """
      Collecteur de données Twitter/X via API v2.
      Gère la pagination, les erreurs et le stockage.
      """

      def __init__(self):
          self.client = tweepy.Client(
              bearer_token=settings.TWITTER_BEARER_TOKEN,
              consumer_key=settings.TWITTER_API_KEY,
              consumer_secret=settings.TWITTER_API_SECRET,
              access_token=settings.TWITTER_ACCESS_TOKEN,
              access_token_secret=settings.TWITTER_ACCESS_SECRET,
              wait_on_rate_limit=True  # Respecte les rate limits automatiquement
          )

      def collect_recent_tweets(self, query: str, max_results: int = 100) -> int:
          """
          Collecte les tweets récents selon une requête.
          Retourne le nombre de tweets collectés.
          """
          tweet_fields = [
              'id', 'text', 'created_at', 'author_id',
              'public_metrics', 'lang', 'geo', 'entities',
              'referenced_tweets', 'context_annotations'
          ]

          user_fields = [
              'id', 'name', 'username', 'description',
              'public_metrics', 'created_at', 'verified',
              'location'
          ]

          collected = 0

          try:
              paginator = tweepy.Paginator(
                  self.client.search_recent_tweets,
                  query=query,
                  tweet_fields=tweet_fields,
                  user_fields=user_fields,
                  expansions=['author_id'],
                  max_results=min(max_results, 100)
              )

              for response in paginator:
                  if response.data is None:
                      break

                  # Créer un dict d'utilisateurs pour lookup rapide
                  users_dict = {}
                  if response.includes and 'users' in response.includes:
                      for user in response.includes['users']:
                          users_dict[user.id] = user
                          self._save_user(user)

                  # Sauvegarder chaque tweet
                  for tweet in response.data:
                      author = users_dict.get(tweet.author_id)
                      self._save_tweet(tweet, author, query)
                      collected += 1

                      if collected >= max_results:
                          break

                  if collected >= max_results:
                      break

          except tweepy.TweepyException as e:
              logger.error(f"Erreur Twitter API: {e}", exc_info=True)
              raise

          logger.info(f"Collecte terminée: {collected} tweets pour '{query}'")
          return collected

      def _save_tweet(self, tweet, author, query: str) -> None:
          """Sauvegarde un tweet en base de données."""
          metrics = tweet.public_metrics or {}

          RawPost.objects.update_or_create(
              external_id=str(tweet.id),
              platform='twitter',
              defaults={
                  'text': tweet.text,
                  'author_external_id': str(tweet.author_id),
                  'author_username': author.username if author else None,
                  'created_at': tweet.created_at or timezone.now(),
                  'collected_at': timezone.now(),
                  'language': tweet.lang,
                  'like_count': metrics.get('like_count', 0),
                  'repost_count': metrics.get('retweet_count', 0),
                  'reply_count': metrics.get('reply_count', 0),
                  'quote_count': metrics.get('quote_count', 0),
                  'raw_data': tweet.data,
                  'search_query': query,
              }
          )

      def _save_user(self, user) -> None:
          """Sauvegarde un utilisateur en base de données."""
          metrics = user.public_metrics or {}

          RawUser.objects.update_or_create(
              external_id=str(user.id),
              platform='twitter',
              defaults={
                  'username': user.username,
                  'display_name': user.name,
                  'bio': user.description,
                  'followers_count': metrics.get('followers_count', 0),
                  'following_count': metrics.get('following_count', 0),
                  'post_count': metrics.get('tweet_count', 0),
                  'is_verified': user.verified or False,
                  'location': user.location,
                  'account_created_at': user.created_at,
                  'raw_data': dict(user),
              }
          )

────────────────────────────────────────────────────────────────────────────────
3.3  MODÈLES DE DONNÉES BRUTES (INGESTION LAYER)
────────────────────────────────────────────────────────────────────────────────

APPS/INGESTION/MODELS.PY :

  from django.db import models
  from django.contrib.postgres.fields import ArrayField
  import uuid

  class RawUser(models.Model):
      """
      Représente un utilisateur tel que collecté depuis une plateforme.
      Données brutes — pas encore nettoyées ni enrichies.
      """

      PLATFORM_CHOICES = [
          ('twitter', 'Twitter/X'),
          ('instagram', 'Instagram'),
          ('tiktok', 'TikTok'),
          ('facebook', 'Facebook'),
          ('linkedin', 'LinkedIn'),
          ('youtube', 'YouTube'),
      ]

      id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
      external_id = models.CharField(max_length=255)       # ID sur la plateforme
      platform = models.CharField(max_length=50, choices=PLATFORM_CHOICES)
      username = models.CharField(max_length=255, null=True, blank=True)
      display_name = models.CharField(max_length=500, null=True, blank=True)
      bio = models.TextField(null=True, blank=True)
      followers_count = models.BigIntegerField(default=0)
      following_count = models.BigIntegerField(default=0)
      post_count = models.BigIntegerField(default=0)
      like_count = models.BigIntegerField(default=0)
      is_verified = models.BooleanField(default=False)
      location = models.CharField(max_length=500, null=True, blank=True)
      profile_image_url = models.URLField(null=True, blank=True)
      website_url = models.URLField(null=True, blank=True)
      account_created_at = models.DateTimeField(null=True, blank=True)
      raw_data = models.JSONField(default=dict)             # Données brutes complètes
      first_seen_at = models.DateTimeField(auto_now_add=True)
      last_updated_at = models.DateTimeField(auto_now=True)
      is_processed = models.BooleanField(default=False)

      class Meta:
          unique_together = ('external_id', 'platform')
          indexes = [
              models.Index(fields=['platform', 'username']),
              models.Index(fields=['followers_count']),
              models.Index(fields=['is_processed']),
          ]

      def __str__(self):
          return f"@{self.username} ({self.platform})"

      @property
      def engagement_ratio(self):
          """Ratio likes/followers — indicateur d'authenticité."""
          if self.followers_count == 0:
              return 0
          return round(self.like_count / self.followers_count, 4)

      @property
      def follow_ratio(self):
          """Ratio followers/following — indicateur d'influence."""
          if self.following_count == 0:
              return float('inf')
          return round(self.followers_count / self.following_count, 2)


  class RawPost(models.Model):
      """
      Représente un contenu publié (tweet, post, vidéo, etc.)
      tel que collecté depuis une plateforme.
      """

      id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
      external_id = models.CharField(max_length=255)
      platform = models.CharField(max_length=50)
      author_external_id = models.CharField(max_length=255, null=True, blank=True)
      author_username = models.CharField(max_length=255, null=True, blank=True)
      text = models.TextField(null=True, blank=True)
      media_urls = ArrayField(models.URLField(), default=list, blank=True)
      hashtags = ArrayField(models.CharField(max_length=255), default=list, blank=True)
      mentions = ArrayField(models.CharField(max_length=255), default=list, blank=True)
      urls = ArrayField(models.URLField(), default=list, blank=True)
      language = models.CharField(max_length=10, null=True, blank=True)
      like_count = models.BigIntegerField(default=0)
      repost_count = models.BigIntegerField(default=0)
      reply_count = models.BigIntegerField(default=0)
      quote_count = models.BigIntegerField(default=0)
      view_count = models.BigIntegerField(default=0)
      created_at = models.DateTimeField()
      collected_at = models.DateTimeField()
      is_repost = models.BooleanField(default=False)
      original_post_id = models.CharField(max_length=255, null=True, blank=True)
      geo_lat = models.FloatField(null=True, blank=True)
      geo_lon = models.FloatField(null=True, blank=True)
      search_query = models.CharField(max_length=500, null=True, blank=True)
      raw_data = models.JSONField(default=dict)
      is_processed = models.BooleanField(default=False)

      class Meta:
          unique_together = ('external_id', 'platform')
          indexes = [
              models.Index(fields=['platform', 'created_at']),
              models.Index(fields=['author_external_id']),
              models.Index(fields=['language']),
              models.Index(fields=['is_processed']),
              models.Index(fields=['like_count']),
          ]

      def __str__(self):
          preview = (self.text or "")[:60]
          return f"[{self.platform}] {preview}..."

      @property
      def total_engagement(self):
          """Somme de toutes les interactions."""
          return (self.like_count + self.repost_count +
                  self.reply_count + self.quote_count)

      @property
      def engagement_rate(self):
          """Taux d'engagement relatif aux vues."""
          if self.view_count == 0:
              return 0
          return round(self.total_engagement / self.view_count * 100, 4)

────────────────────────────────────────────────────────────────────────────────
3.4  TÂCHES CELERY D'INGESTION AUTOMATIQUE
────────────────────────────────────────────────────────────────────────────────

APPS/INGESTION/TASKS.PY :

  from celery import shared_task
  from celery.utils.log import get_task_logger
  from django.utils import timezone
  from .collectors.twitter import TwitterCollector

  logger = get_task_logger(__name__)

  @shared_task(
      bind=True,
      max_retries=3,
      default_retry_delay=60,
      name='ingestion.collect_twitter_query'
  )
  def collect_twitter_query(self, query: str, max_results: int = 500):
      """
      Tâche Celery pour collecter des tweets selon une requête.
      Retry automatique en cas d'erreur réseau.
      """
      try:
          logger.info(f"Démarrage collecte Twitter: '{query}'")
          collector = TwitterCollector()
          count = collector.collect_recent_tweets(query, max_results)
          logger.info(f"Collecte réussie: {count} tweets")
          return {'status': 'success', 'collected': count, 'query': query}

      except Exception as exc:
          logger.error(f"Erreur collecte: {exc}", exc_info=True)
          raise self.retry(exc=exc)


  @shared_task(name='ingestion.schedule_daily_collection')
  def schedule_daily_collection():
      """
      Tâche maître déclenchée chaque jour.
      Lance les collectes pour toutes les queries configurées.
      """
      from django.conf import settings

      queries = getattr(settings, 'SOCIAL_MONITORING_QUERIES', [])

      for query_config in queries:
          collect_twitter_query.delay(
              query=query_config['query'],
              max_results=query_config.get('max_results', 200)
          )

      logger.info(f"{len(queries)} collectes programmées")
      return {'queries_scheduled': len(queries)}


CONFIGURATION CELERY BEAT (CONFIG/CELERY.PY) :

  from celery import Celery
  from celery.schedules import crontab

  app = Celery('social_ds')
  app.config_from_object('django.conf:settings', namespace='CELERY')
  app.autodiscover_tasks()

  app.conf.beat_schedule = {
      # Collecte toutes les heures
      'collect-social-hourly': {
          'task': 'ingestion.collect_twitter_query',
          'schedule': crontab(minute=0),
          'args': ['data science lang:fr', 100],
      },
      # Collecte quotidienne approfondie
      'collect-social-daily': {
          'task': 'ingestion.schedule_daily_collection',
          'schedule': crontab(hour=3, minute=0),  # 3h du matin
      },
      # Traitement des données non traitées
      'process-raw-data-every-30min': {
          'task': 'processing.process_pending_posts',
          'schedule': crontab(minute='*/30'),
      },
  }

================================================================================
PARTIE IV — MODÉLISATION DES DONNÉES SOCIALES AVEC DJANGO
================================================================================

────────────────────────────────────────────────────────────────────────────────
4.1  COUCHE DE DONNÉES ENRICHIES (PROCESSED LAYER)
────────────────────────────────────────────────────────────────────────────────

PRINCIPE DE L'ARCHITECTURE EN COUCHES :

  COUCHE 1 — RAW (Données brutes)
    → Stocke les données exactement telles que collectées
    → Jamais modifiées après ingestion (source of truth)
    → Modèles : RawPost, RawUser

  COUCHE 2 — PROCESSED (Données nettoyées et enrichies)
    → Données nettoyées, normalisées, enrichies
    → Features calculées (sentiment, hashtags parsés, engagement)
    → Modèles : Post, User, Hashtag, Engagement

  COUCHE 3 — ANALYTICS (Données agrégées)
    → Métriques calculées sur des fenêtres temporelles
    → Snapshots périodiques des KPIs
    → Modèles : UserMetricSnapshot, HashtagTrend, CommunityStats

  COUCHE 4 — ML (Features pour les modèles)
    → Features engineerées spécifiquement pour les modèles ML
    → Vecteurs d'embedding précalculés
    → Modèles : UserFeatureVector, PostEmbedding

────────────────────────────────────────────────────────────────────────────────
4.2  MODÈLES ENRICHIS (PROCESSED LAYER)
────────────────────────────────────────────────────────────────────────────────

APPS/ANALYTICS/MODELS.PY :

  from django.db import models
  from django.contrib.postgres.fields import ArrayField
  from django.contrib.postgres.indexes import GinIndex
  import uuid

  class Post(models.Model):
      """
      Post nettoyé et enrichi après traitement NLP et feature engineering.
      """

      SENTIMENT_CHOICES = [
          ('positive', 'Positif'),
          ('negative', 'Négatif'),
          ('neutral', 'Neutre'),
          ('mixed', 'Mixte'),
      ]

      CONTENT_TYPE_CHOICES = [
          ('text', 'Texte'),
          ('image', 'Image'),
          ('video', 'Vidéo'),
          ('link', 'Lien'),
          ('poll', 'Sondage'),
          ('thread', 'Thread'),
      ]

      id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
      raw_post_id = models.UUIDField(unique=True)  # Référence à RawPost
      platform = models.CharField(max_length=50)
      author = models.ForeignKey(
          'User', on_delete=models.SET_NULL, null=True, related_name='posts'
      )
      text_cleaned = models.TextField(null=True, blank=True)
      text_normalized = models.TextField(null=True, blank=True)  # Minuscules, sans ponctuation
      hashtags = models.ManyToManyField('Hashtag', related_name='posts', blank=True)
      mentions = ArrayField(models.CharField(max_length=255), default=list, blank=True)
      urls = ArrayField(models.URLField(), default=list, blank=True)
      language = models.CharField(max_length=10, null=True, blank=True)
      content_type = models.CharField(max_length=50, choices=CONTENT_TYPE_CHOICES, default='text')

      # Métriques d'engagement
      like_count = models.BigIntegerField(default=0)
      repost_count = models.BigIntegerField(default=0)
      reply_count = models.BigIntegerField(default=0)
      quote_count = models.BigIntegerField(default=0)
      view_count = models.BigIntegerField(default=0)
      engagement_score = models.FloatField(default=0.0)    # Score normalisé 0-1

      # Résultats NLP
      sentiment = models.CharField(
          max_length=20, choices=SENTIMENT_CHOICES, null=True, blank=True
      )
      sentiment_score = models.FloatField(null=True, blank=True)   # -1 à +1
      sentiment_confidence = models.FloatField(null=True, blank=True)  # 0 à 1
      topics = ArrayField(models.CharField(max_length=255), default=list, blank=True)
      named_entities = models.JSONField(default=dict)  # {personne: [], lieu: [], org: []}
      readability_score = models.FloatField(null=True, blank=True)
      word_count = models.IntegerField(default=0)
      has_question = models.BooleanField(default=False)
      has_call_to_action = models.BooleanField(default=False)

      # Temporel
      posted_at = models.DateTimeField()
      hour_of_day = models.IntegerField(null=True, blank=True)   # 0-23
      day_of_week = models.IntegerField(null=True, blank=True)   # 0=Lundi
      is_weekend = models.BooleanField(default=False)
      week_number = models.IntegerField(null=True, blank=True)

      # Flags qualité
      is_spam = models.BooleanField(default=False)
      is_bot_generated = models.BooleanField(default=False)
      spam_score = models.FloatField(default=0.0)

      # Vecteur d'embedding (stocké en JSONB pour PostgreSQL)
      embedding = models.JSONField(null=True, blank=True)  # [float, float, ...]

      processed_at = models.DateTimeField(auto_now_add=True)

      class Meta:
          indexes = [
              models.Index(fields=['platform', 'posted_at']),
              models.Index(fields=['sentiment']),
              models.Index(fields=['language']),
              models.Index(fields=['engagement_score']),
              models.Index(fields=['is_spam']),
              GinIndex(fields=['topics'], name='post_topics_gin_idx'),
          ]


  class User(models.Model):
      """
      Utilisateur enrichi avec features calculées.
      """

      INFLUENCE_TIER = [
          ('nano', 'Nano (<10K)'),
          ('micro', 'Micro (10K-100K)'),
          ('macro', 'Macro (100K-1M)'),
          ('mega', 'Mega (>1M)'),
      ]

      id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
      raw_user_id = models.UUIDField(unique=True)
      platform = models.CharField(max_length=50)
      username = models.CharField(max_length=255)
      followers_count = models.BigIntegerField(default=0)
      following_count = models.BigIntegerField(default=0)
      post_count = models.BigIntegerField(default=0)
      is_verified = models.BooleanField(default=False)
      influence_tier = models.CharField(max_length=20, choices=INFLUENCE_TIER, null=True)

      # Features calculées
      avg_engagement_rate = models.FloatField(default=0.0)
      avg_likes_per_post = models.FloatField(default=0.0)
      avg_reposts_per_post = models.FloatField(default=0.0)
      avg_replies_per_post = models.FloatField(default=0.0)
      posting_frequency_per_day = models.FloatField(default=0.0)
      peak_posting_hour = models.IntegerField(null=True, blank=True)
      dominant_language = models.CharField(max_length=10, null=True, blank=True)
      dominant_sentiment = models.CharField(max_length=20, null=True, blank=True)
      top_hashtags = ArrayField(models.CharField(max_length=255), default=list, blank=True)
      top_topics = ArrayField(models.CharField(max_length=255), default=list, blank=True)

      # Scores ML
      bot_probability = models.FloatField(default=0.0)    # 0 = humain, 1 = bot
      influence_score = models.FloatField(default=0.0)    # Score calculé 0-100
      churn_risk_score = models.FloatField(default=0.0)   # Probabilité de désengagement

      # Embedding profil
      profile_embedding = models.JSONField(null=True, blank=True)

      first_seen_at = models.DateTimeField()
      last_active_at = models.DateTimeField(null=True, blank=True)
      processed_at = models.DateTimeField(auto_now=True)

      class Meta:
          unique_together = ('username', 'platform')
          indexes = [
              models.Index(fields=['followers_count']),
              models.Index(fields=['influence_score']),
              models.Index(fields=['bot_probability']),
              models.Index(fields=['influence_tier']),
          ]

      @property
      def days_since_last_active(self):
          from django.utils import timezone
          if not self.last_active_at:
              return None
          delta = timezone.now() - self.last_active_at
          return delta.days


  class Hashtag(models.Model):
      """
      Hashtag avec ses métriques agrégées.
      """

      id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
      tag = models.CharField(max_length=255, unique=True)  # Sans le #
      platform = models.CharField(max_length=50)
      total_uses = models.BigIntegerField(default=0)
      unique_users = models.IntegerField(default=0)
      first_seen_at = models.DateTimeField(auto_now_add=True)
      last_used_at = models.DateTimeField(null=True, blank=True)
      is_trending = models.BooleanField(default=False)
      trend_score = models.FloatField(default=0.0)   # Vitesse de croissance
      related_hashtags = ArrayField(
          models.CharField(max_length=255), default=list, blank=True
      )
      dominant_sentiment = models.CharField(max_length=20, null=True, blank=True)

      class Meta:
          indexes = [
              models.Index(fields=['platform', 'trend_score']),
              models.Index(fields=['is_trending']),
              models.Index(fields=['last_used_at']),
          ]

      def __str__(self):
          return f"#{self.tag}"

================================================================================
PARTIE V — ANALYSE EXPLORATOIRE DES DONNÉES SOCIALES (EDA)
================================================================================

────────────────────────────────────────────────────────────────────────────────
5.1  EDA SPÉCIFIQUE AUX DONNÉES SOCIALES
────────────────────────────────────────────────────────────────────────────────

L'EDA sociale est différente de l'EDA classique.
Elle doit prendre en compte la dimension relationnelle et temporelle.

DIMENSIONS À EXPLORER :

  [1] DISTRIBUTION DES UTILISATEURS
      → Distribution des followers (très asymétrique — loi de puissance)
      → Ratio verified / non-verified
      → Répartition par langue et géographie
      → Analyse des bios (longueur, mots-clés fréquents)

  [2] DISTRIBUTION DES CONTENUS
      → Volume de posts par plateforme et par jour
      → Types de contenu dominants (texte, image, vidéo)
      → Distribution de la longueur des posts
      → Langues utilisées
      → Hashtags les plus fréquents (top 50, top 100)

  [3] ANALYSE DES MÉTRIQUES D'ENGAGEMENT
      → Distribution des likes (log-normale typiquement)
      → Corrélations entre types d'engagement
      → Engagement rate moyen par niche / tier d'influence
      → Variance de l'engagement selon l'heure

  [4] ANALYSE TEMPORELLE
      → Volume de posts par heure de la journée
      → Volume par jour de la semaine
      → Tendances sur la période analysée
      → Détection de pics (événements)

  [5] ANALYSE DES GRAPHES DE RELATIONS
      → Distribution du degree (nombre de connexions)
      → Densité du réseau
      → Présence de hubs (nœuds très connectés)
      → Composantes connexes (ilots isolés)

────────────────────────────────────────────────────────────────────────────────
5.2  EDA EN PRATIQUE AVEC DJANGO ORM + PANDAS
────────────────────────────────────────────────────────────────────────────────

NOTEBOOKS/01_EDA_SOCIAL.PY (SCRIPT D'ANALYSE) :

  import pandas as pd
  import numpy as np
  import matplotlib.pyplot as plt
  import seaborn as sns
  import django
  import os

  os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
  django.setup()

  from apps.ingestion.models import RawPost, RawUser
  from django.db.models import Count, Avg, Sum, F, Q
  from django.db.models.functions import TruncHour, TruncDay, TruncWeek


  # ═══════════════════════════════════════════════════════════════
  # SECTION 1 — CHARGEMENT RAPIDE VIA DJANGO ORM → PANDAS
  # ═══════════════════════════════════════════════════════════════

  def load_posts_dataframe(platform='twitter', days=30):
      """
      Charge les posts récents en DataFrame Pandas via l'ORM Django.
      Plus efficace que de requêter directement PostgreSQL.
      """
      from django.utils import timezone
      from datetime import timedelta

      since = timezone.now() - timedelta(days=days)

      qs = RawPost.objects.filter(
          platform=platform,
          created_at__gte=since
      ).values(
          'external_id', 'text', 'language', 'like_count',
          'repost_count', 'reply_count', 'quote_count',
          'view_count', 'created_at', 'author_username',
          'is_repost'
      )

      df = pd.DataFrame.from_records(qs)

      if df.empty:
          print("Aucun post trouvé pour les critères donnés.")
          return df

      # Conversion des types
      df['created_at'] = pd.to_datetime(df['created_at'], utc=True)
      df['total_engagement'] = (
          df['like_count'] + df['repost_count'] +
          df['reply_count'] + df['quote_count']
      )
      df['hour_of_day'] = df['created_at'].dt.hour
      df['day_of_week'] = df['created_at'].dt.dayofweek
      df['day_name'] = df['created_at'].dt.day_name()
      df['is_weekend'] = df['day_of_week'] >= 5

      print(f"Dataset chargé: {len(df)} posts")
      print(f"Période: {df['created_at'].min()} → {df['created_at'].max()}")

      return df


  # ═══════════════════════════════════════════════════════════════
  # SECTION 2 — AUDIT INITIAL
  # ═══════════════════════════════════════════════════════════════

  def audit_dataset(df):
      """Audit complet du dataset."""
      print("=" * 60)
      print("AUDIT INITIAL DU DATASET")
      print("=" * 60)

      print(f"\n[DIMENSIONS] {df.shape[0]} lignes × {df.shape[1]} colonnes")

      print("\n[TYPES DE DONNÉES]")
      print(df.dtypes)

      print("\n[VALEURS MANQUANTES]")
      missing = df.isnull().sum()
      missing_pct = (missing / len(df) * 100).round(2)
      missing_df = pd.DataFrame({'Count': missing, 'Pct %': missing_pct})
      print(missing_df[missing_df['Count'] > 0])

      print("\n[STATISTIQUES ENGAGEMENT]")
      cols = ['like_count', 'repost_count', 'reply_count', 'total_engagement']
      print(df[cols].describe().round(2))

      print("\n[DISTRIBUTION DES LANGUES]")
      print(df['language'].value_counts().head(10))

      print("\n[POSTS ORIGINAUX vs REPOSTS]")
      print(df['is_repost'].value_counts())

      return missing_df


  # ═══════════════════════════════════════════════════════════════
  # SECTION 3 — ANALYSE DE LA LOI DE PUISSANCE (Engagement)
  # ═══════════════════════════════════════════════════════════════

  def analyze_engagement_distribution(df):
      """
      Les données d'engagement suivent une loi de puissance.
      Quelques posts concentrent la majorité de l'engagement.
      Analyse et visualisation.
      """
      fig, axes = plt.subplots(2, 2, figsize=(14, 10))
      fig.suptitle('Distribution de l\'Engagement', fontsize=16, fontweight='bold')

      # Histogramme brut (skewed)
      axes[0, 0].hist(df['like_count'].clip(upper=df['like_count'].quantile(0.99)),
                      bins=50, color='#1DA1F2', alpha=0.7, edgecolor='white')
      axes[0, 0].set_title('Distribution des Likes (Brute)')
      axes[0, 0].set_xlabel('Nombre de likes')
      axes[0, 0].set_ylabel('Fréquence')

      # Distribution log (révèle la structure réelle)
      log_likes = np.log1p(df['like_count'])
      axes[0, 1].hist(log_likes, bins=50, color='#FF6B6B', alpha=0.7, edgecolor='white')
      axes[0, 1].set_title('Distribution des Likes (Log)')
      axes[0, 1].set_xlabel('log(1 + likes)')

      # Boxplot par jour de semaine
      df_filtered = df[df['like_count'] < df['like_count'].quantile(0.95)]
      day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
      df_filtered.boxplot(column='like_count', by='day_name',
                          ax=axes[1, 0], order=day_order)
      axes[1, 0].set_title('Engagement par Jour de Semaine')
      axes[1, 0].set_xlabel('Jour')
      plt.setp(axes[1, 0].xaxis.get_majorticklabels(), rotation=45)

      # Heatmap heure × jour
      pivot = df.pivot_table(
          values='total_engagement', index='hour_of_day',
          columns='day_of_week', aggfunc='median'
      )
      pivot.columns = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim']
      sns.heatmap(pivot, ax=axes[1, 1], cmap='YlOrRd',
                  fmt='.0f', annot=True, linewidths=0.5)
      axes[1, 1].set_title('Engagement Médian par Heure × Jour')
      axes[1, 1].set_xlabel('Jour de la semaine')
      axes[1, 1].set_ylabel('Heure (0-23)')

      plt.tight_layout()
      plt.savefig('engagement_distribution.png', dpi=150, bbox_inches='tight')
      plt.show()

      # Règle de Pareto sociale
      sorted_engagement = df['total_engagement'].sort_values(ascending=False)
      top_10pct_idx = int(len(sorted_engagement) * 0.10)
      top_10pct_share = sorted_engagement.iloc[:top_10pct_idx].sum() / sorted_engagement.sum()

      print(f"\n[RÈGLE DE PARETO SOCIALE]")
      print(f"  Les 10% de posts les plus engagés représentent {top_10pct_share:.1%} de l'engagement total")


  # ═══════════════════════════════════════════════════════════════
  # SECTION 4 — ANALYSE TEMPORELLE
  # ═══════════════════════════════════════════════════════════════

  def analyze_temporal_patterns(df):
      """
      Analyse les patterns temporels de publication et d'engagement.
      Identifie les fenêtres optimales de publication.
      """
      # Volume horaire
      hourly = df.groupby('hour_of_day').agg(
          nb_posts=('external_id', 'count'),
          avg_engagement=('total_engagement', 'median'),
          avg_likes=('like_count', 'median')
      ).reset_index()

      # Trouver les meilleures heures
      best_hours_volume = hourly.nlargest(3, 'nb_posts')['hour_of_day'].tolist()
      best_hours_engagement = hourly.nlargest(3, 'avg_engagement')['hour_of_day'].tolist()

      print(f"\n[ANALYSE TEMPORELLE]")
      print(f"  Heures de plus fort volume: {best_hours_volume}")
      print(f"  Heures de plus fort engagement: {best_hours_engagement}")

      # Tendance quotidienne
      daily = df.set_index('created_at').resample('D').agg(
          nb_posts=('external_id', 'count'),
          total_engagement=('total_engagement', 'sum')
      )

      fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), sharex=True)

      ax1.fill_between(daily.index, daily['nb_posts'], alpha=0.6, color='#1DA1F2')
      ax1.set_title('Volume de Publications par Jour')
      ax1.set_ylabel('Nombre de posts')

      ax2.fill_between(daily.index, daily['total_engagement'], alpha=0.6, color='#FF6B6B')
      ax2.set_title('Engagement Total par Jour')
      ax2.set_ylabel('Engagement total')
      ax2.set_xlabel('Date')

      plt.tight_layout()
      plt.savefig('temporal_patterns.png', dpi=150, bbox_inches='tight')
      plt.show()

      return hourly, daily

────────────────────────────────────────────────────────────────────────────────
5.3  MÉTRIQUES CLÉS DES RÉSEAUX SOCIAUX
────────────────────────────────────────────────────────────────────────────────

MÉTRIQUES D'AUDIENCE
  — Reach : nombre d'utilisateurs uniques ayant vu un contenu
  — Impressions : nombre total d'affichages (un utilisateur peut être compté N fois)
  — Follower Growth Rate = (nouveaux followers / followers totaux) × 100

MÉTRIQUES D'ENGAGEMENT
  — Engagement Rate = (likes + commentaires + partages) / impressions × 100
  — Amplification Rate = partages / posts × 100
  — Virality Rate = partages / impressions × 100
  — Save Rate = sauvegardes / impressions × 100 (Instagram, Pinterest)
  — Comment Rate = commentaires / impressions × 100

BENCHMARKS D'ENGAGEMENT PAR TIER (Instagram 2024)
  — Nano influenceurs (<10K)  : 3-8% (fort engagement, communauté proche)
  — Micro influenceurs (10-100K) : 1.5-3%
  — Macro influenceurs (100K-1M) : 0.5-1.5%
  — Mega influenceurs (>1M)   : 0.2-0.5% (portée maximale, engagement dilué)

  RÈGLE : Plus la communauté est grande, plus l'engagement individuel baisse.
  Un nano-influenceur avec 5% d'engagement est souvent plus rentable
  pour une marque qu'un méga avec 0.3%.

MÉTRIQUES DE PERFORMANCE DES HASHTAGS
  — Reach par hashtag : nombre de posts touchés via ce hashtag
  — Hashtag Engagement Rate = engagement des posts avec ce hashtag / portée
  — Trending Score = (utilisation actuelle - utilisation moyenne) / écart-type

MÉTRIQUES DE QUALITÉ DE COMPTE
  — Bot Score : probabilité que le compte soit automatisé
  — Authenticity Score = engagement réel / followers total
  — Content Consistency = variance de l'engagement dans le temps

================================================================================
PARTIE VI — TRAITEMENT DU LANGAGE NATUREL (NLP) POUR LES RÉSEAUX
================================================================================

────────────────────────────────────────────────────────────────────────────────
6.1  PIPELINE NLP POUR LES DONNÉES SOCIALES
────────────────────────────────────────────────────────────────────────────────

Les données textuelles des réseaux sociaux posent des défis spécifiques au NLP :
abréviations, emojis, fautes orthographiques, argot, hashtags collés, mentions.

DÉFIS SPÉCIFIQUES DES TEXTES SOCIAUX :

  PROBLÈME 1 — TEXTE COURT ET DENSE
    → Un tweet = 280 caractères max
    → Peu de contexte → modèles pré-entraînés (BERT, RoBERTa) plus adaptés
    → Solutions : modèles BERTweet, Twitter-RoBERTa

  PROBLÈME 2 — BRUIT TEXTUEL
    → @mentions, #hashtags, URLs, emojis, acronymes (lol, omg, tbh)
    → Require preprocessing spécifique
    → Ne pas supprimer les emojis — ils portent du sentiment !

  PROBLÈME 3 — MULTILINGUALISME
    → Mélange de langues dans un même post (code-switching)
    → Solution : modèles multilingues (mBERT, XLM-RoBERTa)

  PROBLÈME 4 — IRONIE ET SARCASME
    → "Super, encore une réunion inutile 🙄" → sentiment négatif malgré "super"
    → Difficile à détecter sans contexte
    → Solutions : modèles fine-tunés sur données annotées d'ironie

────────────────────────────────────────────────────────────────────────────────
6.2  PREPROCESSING NLP POUR RÉSEAUX SOCIAUX
────────────────────────────────────────────────────────────────────────────────

APPS/PROCESSING/CLEANERS.PY :

  import re
  import emoji
  import unicodedata
  import spacy
  from typing import Dict, List, Tuple

  nlp = spacy.load('fr_core_news_sm')  # Modèle SpaCy français

  class SocialTextCleaner:
      """
      Nettoyeur de texte spécialisé pour les données de réseaux sociaux.
      Préserve l'information sémantique tout en standardisant le format.
      """

      def __init__(self, language: str = 'fr'):
          self.language = language

      def clean_for_analysis(self, text: str) -> str:
          """
          Nettoyage pour l'analyse NLP.
          Préserve les emojis (convertis en texte) et les hashtags.
          """
          if not text:
              return ''

          # Convertir les emojis en texte descriptif
          text = emoji.demojize(text, language='fr')
          # Ex: "😀" → ":visage_souriant_aux_grands_yeux:"

          # Supprimer les URLs
          text = re.sub(r'https?://\S+|www\.\S+', ' URL ', text)

          # Normaliser les mentions (préserver l'info mais anonymiser)
          text = re.sub(r'@\w+', ' MENTION ', text)

          # Normaliser les hashtags (garder le texte sans #)
          text = re.sub(r'#(\w+)', r' \1 ', text)

          # Supprimer les caractères de contrôle
          text = ''.join(c for c in text if not unicodedata.category(c).startswith('C'))

          # Normaliser les espaces multiples
          text = re.sub(r'\s+', ' ', text).strip()

          return text

      def extract_metadata(self, text: str) -> Dict:
          """
          Extrait les métadonnées structurées du texte brut.
          """
          if not text:
              return {}

          hashtags = re.findall(r'#(\w+)', text, re.IGNORECASE)
          mentions = re.findall(r'@(\w+)', text, re.IGNORECASE)
          urls = re.findall(r'https?://\S+|www\.\S+', text)
          emojis_found = [char for char in text if char in emoji.EMOJI_DATA]

          has_question = '?' in text or any(
              word in text.lower() for word in ['comment', 'pourquoi', 'quand', 'qui']
          )

          has_cta = any(
              word in text.lower() for word in [
                  'suivez', 'likez', 'partagez', 'commentez', 'abonnez',
                  'cliquez', 'lien en bio', 'swipe up', 'découvrez'
              ]
          )

          word_count = len(text.split())

          return {
              'hashtags': [h.lower() for h in hashtags],
              'mentions': [m.lower() for m in mentions],
              'urls': urls,
              'emojis': emojis_found,
              'emoji_count': len(emojis_found),
              'word_count': word_count,
              'char_count': len(text),
              'has_question': has_question,
              'has_cta': has_cta,
              'has_url': len(urls) > 0,
              'has_media_indicator': any(
                  kw in text.lower() for kw in ['📸', '📹', '🎥', '🖼️', 'photo', 'vidéo']
              )
          }

      def extract_named_entities(self, text: str) -> Dict[str, List[str]]:
          """
          Extraction d'entités nommées avec SpaCy.
          Identifie personnes, lieux, organisations dans le texte.
          """
          cleaned = self.clean_for_analysis(text)
          doc = nlp(cleaned)

          entities = {
              'PER': [],    # Personnes
              'LOC': [],    # Lieux
              'ORG': [],    # Organisations
              'MISC': []    # Autres
          }

          for ent in doc.ents:
              if ent.label_ in entities:
                  entities[ent.label_].append(ent.text)

          return {k: list(set(v)) for k, v in entities.items()}

────────────────────────────────────────────────────────────────────────────────
6.3  ANALYSE DE SENTIMENT AVEC TRANSFORMERS
────────────────────────────────────────────────────────────────────────────────

APPS/ANALYTICS/SERVICES/SENTIMENT.PY :

  from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
  from django.core.cache import cache
  import hashlib
  import logging

  logger = logging.getLogger(__name__)

  class SentimentAnalyzer:
      """
      Analyseur de sentiment basé sur CamemBERT (français) ou
      Twitter-RoBERTa (anglais/multilingue).
      Utilise le cache Redis pour éviter de recalculer les mêmes textes.
      """

      MODEL_MAP = {
          'fr': 'tblard/tf-allocine',            # CamemBERT fine-tuné français
          'en': 'cardiffnlp/twitter-roberta-base-sentiment-latest',
          'multilingual': 'nlptown/bert-base-multilingual-uncased-sentiment',
      }

      def __init__(self, language: str = 'fr'):
          self.language = language
          model_name = self.MODEL_MAP.get(language, self.MODEL_MAP['multilingual'])
          self.analyzer = pipeline(
              'sentiment-analysis',
              model=model_name,
              tokenizer=model_name,
              max_length=512,
              truncation=True
          )
          logger.info(f"Modèle de sentiment chargé: {model_name}")

      def analyze(self, text: str) -> dict:
          """
          Analyse le sentiment d'un texte.
          Retourne label, score et classification normalisée.
          """
          if not text or len(text.strip()) < 5:
              return {'label': 'neutral', 'score': 0.0, 'confidence': 0.0}

          # Cache Redis pour éviter les recalculs
          cache_key = f"sentiment:{hashlib.md5(text.encode()).hexdigest()}"
          cached = cache.get(cache_key)
          if cached:
              return cached

          try:
              result = self.analyzer(text[:512])[0]  # Tronquer si trop long
              label = result['label'].lower()
              confidence = round(result['score'], 4)

              # Normaliser les labels selon le modèle
              label_map = {
                  'positive': 'positive', 'pos': 'positive',
                  'negative': 'negative', 'neg': 'negative',
                  'neutral': 'neutral', 'neu': 'neutral',
                  '5 stars': 'positive', '4 stars': 'positive',
                  '3 stars': 'neutral',
                  '2 stars': 'negative', '1 star': 'negative',
              }
              normalized_label = label_map.get(label, 'neutral')

              # Score continu -1 à +1
              score_map = {'positive': confidence, 'negative': -confidence, 'neutral': 0.0}
              sentiment_score = score_map[normalized_label]

              output = {
                  'label': normalized_label,
                  'score': round(sentiment_score, 4),
                  'confidence': confidence
              }

              # Mettre en cache 24h
              cache.set(cache_key, output, timeout=86400)
              return output

          except Exception as e:
              logger.error(f"Erreur analyse sentiment: {e}")
              return {'label': 'neutral', 'score': 0.0, 'confidence': 0.0}

      def analyze_batch(self, texts: list, batch_size: int = 32) -> list:
          """
          Analyse de sentiment en batch.
          Beaucoup plus efficace que les appels individuels.
          """
          results = []
          for i in range(0, len(texts), batch_size):
              batch = texts[i:i + batch_size]
              # Filtrer les textes vides
              valid_indices = [j for j, t in enumerate(batch) if t and len(t.strip()) > 5]
              valid_texts = [batch[j] for j in valid_indices]

              if valid_texts:
                  try:
                      raw_results = self.analyzer(
                          [t[:512] for t in valid_texts],
                          batch_size=batch_size
                      )
                      # Reconstruire en incluant les textes vides
                      batch_results = [
                          {'label': 'neutral', 'score': 0.0, 'confidence': 0.0}
                      ] * len(batch)
                      for idx, raw in zip(valid_indices, raw_results):
                          batch_results[idx] = self.analyze(batch[idx])
                      results.extend(batch_results)
                  except Exception as e:
                      logger.error(f"Erreur batch sentiment: {e}")
                      results.extend(
                          [{'label': 'neutral', 'score': 0.0, 'confidence': 0.0}] * len(batch)
                      )
              else:
                  results.extend(
                      [{'label': 'neutral', 'score': 0.0, 'confidence': 0.0}] * len(batch)
                  )

          return results

================================================================================
PARTIE VII — ANALYSE DE GRAPHES ET DE RÉSEAUX
================================================================================

────────────────────────────────────────────────────────────────────────────────
7.1  THÉORIE DES GRAPHES APPLIQUÉE AUX RÉSEAUX SOCIAUX
────────────────────────────────────────────────────────────────────────────────

Un réseau social est fondamentalement un graphe.
Comprendre sa structure mathématique révèle des patterns invisibles autrement.

VOCABULAIRE FONDAMENTAL :

  NŒUD (Node/Vertex)
    → Représente un utilisateur, un compte, une entité
    → Attributs : followers_count, engagement_rate, bot_score

  ARÊTE (Edge/Link)
    → Représente une relation : suivi, mention, retweet, réponse
    → Dirigée (A suit B ≠ B suit A) ou non dirigée (amis mutuels)
    → Pondérée (force de la relation : 1 mention vs 100 mentions)

MÉTRIQUES DE CENTRALITÉ — QUI EST IMPORTANT ?

  CENTRALITÉ DE DEGRÉ (Degree Centrality)
    → Nombre de connexions directes d'un nœud
    → En entrant (in-degree) : combien de personnes suivent ce compte ?
    → En sortant (out-degree) : combien de comptes ce nœud suit-il ?
    → Mesure : popularité brute, influence directe

  CENTRALITÉ D'INTERMÉDIARITÉ (Betweenness Centrality)
    → Combien de fois un nœud est sur le chemin le plus court entre deux autres ?
    → Mesure : rôle de pont, contrôle de l'information
    → Un compte avec haute betweenness est un "courtier d'information"
    → Formule : BC(v) = Σ σ(s,t|v) / σ(s,t) pour tous les nœuds s≠v≠t

  CENTRALITÉ DE PROXIMITÉ (Closeness Centrality)
    → Inverse de la distance moyenne à tous les autres nœuds
    → Mesure : vitesse de propagation d'une information depuis ce nœud
    → Un compte avec haute closeness diffuse l'info plus vite

  PAGERANK (Centralité d'autorité)
    → Algorithme de Google adapté aux réseaux sociaux
    → Un nœud est important s'il est suivi par des nœuds importants
    → Mesure : influence qualitative (être suivi par des experts vaut plus)
    → Utilisé par Twitter pour le classement des comptes

MÉTRIQUES STRUCTURELLES DU RÉSEAU

  DENSITÉ = edges_count / (n × (n-1))
    → Proportion de connexions existantes sur le total possible
    → Les réseaux sociaux réels ont une densité très faible (< 1%)

  COEFFICIENT DE CLUSTERING
    → Proportion des voisins d'un nœud qui sont connectés entre eux
    → Mesure la tendance à former des "triangles"
    → Élevé dans les communautés soudées (groupes d'amis)

  DIAMÈTRE DU RÉSEAU
    → Longueur du plus long chemin le plus court entre deux nœuds
    → Théorie des 6 degrés de séparation (diamètre ≈ 6 dans les réseaux mondiaux)

────────────────────────────────────────────────────────────────────────────────
7.2  ANALYSE DE GRAPHES AVEC NETWORKX ET DJANGO
────────────────────────────────────────────────────────────────────────────────

APPS/ANALYTICS/SERVICES/COMMUNITY.PY :

  import networkx as nx
  import community as community_louvain  # python-louvain
  import pandas as pd
  import numpy as np
  from typing import Dict, List, Tuple
  import logging

  logger = logging.getLogger(__name__)

  class SocialGraphAnalyzer:
      """
      Construit et analyse le graphe de relations d'un réseau social.
      Détecte les communautés, calcule les métriques de centralité.
      """

      def __init__(self):
          self.graph = None
          self.centrality_cache = {}

      def build_graph_from_django(self, platform: str = 'twitter',
                                   relation_type: str = 'mention') -> nx.DiGraph:
          """
          Construit le graphe à partir des données Django.
          relation_type : 'mention', 'repost', 'reply', 'follow'
          """
          from apps.analytics.models import Post

          G = nx.DiGraph()

          if relation_type == 'mention':
              # Construire le graphe de mentions
              posts = Post.objects.filter(
                  platform=platform,
                  author__isnull=False
              ).prefetch_related('author')

              for post in posts:
                  if not post.author:
                      continue

                  source = post.author.username
                  G.add_node(
                      source,
                      followers=post.author.followers_count,
                      influence=post.author.influence_score,
                      bot_prob=post.author.bot_probability
                  )

                  for mention in (post.mentions or []):
                      target = mention.lower()
                      G.add_node(target)
                      if G.has_edge(source, target):
                          G[source][target]['weight'] += 1
                      else:
                          G.add_edge(source, target, weight=1)

          self.graph = G
          logger.info(f"Graphe construit: {G.number_of_nodes()} nœuds, {G.number_of_edges()} arêtes")
          return G

      def compute_centrality_metrics(self) -> pd.DataFrame:
          """
          Calcule toutes les métriques de centralité.
          Retourne un DataFrame avec les résultats.
          """
          G = self.graph
          if G is None:
              raise ValueError("Le graphe n'a pas été construit. Appeler build_graph_from_django() d'abord.")

          logger.info("Calcul des métriques de centralité...")

          # In-degree (être mentionné)
          in_degree = dict(G.in_degree(weight='weight'))
          # Out-degree (mentionner les autres)
          out_degree = dict(G.out_degree(weight='weight'))

          # PageRank
          pagerank = nx.pagerank(G, weight='weight', alpha=0.85)

          # Betweenness (limité pour performance sur grands graphes)
          if G.number_of_nodes() < 5000:
              betweenness = nx.betweenness_centrality(G, weight='weight', normalized=True)
          else:
              # Approximation sur sous-échantillon
              betweenness = nx.betweenness_centrality(G, k=500, weight='weight', normalized=True)

          df = pd.DataFrame({
              'username': list(G.nodes()),
              'in_degree': [in_degree.get(n, 0) for n in G.nodes()],
              'out_degree': [out_degree.get(n, 0) for n in G.nodes()],
              'pagerank': [pagerank.get(n, 0) for n in G.nodes()],
              'betweenness': [betweenness.get(n, 0) for n in G.nodes()],
          })

          # Composite influence score
          for col in ['in_degree', 'pagerank', 'betweenness']:
              max_val = df[col].max()
              if max_val > 0:
                  df[f'{col}_norm'] = df[col] / max_val

          df['composite_influence'] = (
              df['in_degree_norm'] * 0.4 +
              df['pagerank_norm'] * 0.4 +
              df['betweenness_norm'] * 0.2
          )

          df.sort_values('composite_influence', ascending=False, inplace=True)
          df.reset_index(drop=True, inplace=True)

          return df

      def detect_communities(self) -> Dict[str, int]:
          """
          Détection de communautés avec l'algorithme de Louvain.
          Retourne un dict {username: community_id}.
          
          L'algorithme de Louvain optimise la modularité du graphe.
          Modularité haute = communautés bien séparées.
          """
          G_undirected = self.graph.to_undirected()

          # Supprimer les nœuds isolés
          G_clean = G_undirected.copy()
          isolates = list(nx.isolates(G_clean))
          G_clean.remove_nodes_from(isolates)

          partition = community_louvain.best_partition(G_clean, weight='weight')

          # Statistiques par communauté
          community_sizes = pd.Series(partition).value_counts()
          modularity = community_louvain.modularity(partition, G_clean)

          logger.info(f"Communautés détectées: {len(community_sizes)}")
          logger.info(f"Modularité: {modularity:.4f}")
          logger.info(f"Plus grande communauté: {community_sizes.iloc[0]} membres")

          return partition, modularity

      def find_influencers(self, top_n: int = 20) -> List[Dict]:
          """
          Identifie les top influenceurs selon le score composite.
          """
          df = self.compute_centrality_metrics()
          top = df.head(top_n)

          influencers = []
          for _, row in top.iterrows():
              influencers.append({
                  'username': row['username'],
                  'in_degree': int(row['in_degree']),
                  'pagerank': round(row['pagerank'], 6),
                  'betweenness': round(row['betweenness'], 6),
                  'composite_influence': round(row['composite_influence'], 4),
              })

          return influencers

================================================================================
PARTIE VIII — MACHINE LEARNING APPLIQUÉ AUX RÉSEAUX SOCIAUX
================================================================================

────────────────────────────────────────────────────────────────────────────────
8.1  DÉTECTION DE BOTS ET FAUX COMPTES
────────────────────────────────────────────────────────────────────────────────

La détection de bots est l'un des problèmes ML les plus importants des réseaux
sociaux. Les faux comptes faussent les métriques et propagent la désinformation.

FEATURES POUR LA DÉTECTION DE BOTS :

  FEATURES DE PROFIL
    — Ratio followers/following : les bots ont souvent un ratio anormal
    — Âge du compte en jours : comptes récents + forte activité = suspect
    — Photo de profil : absence de photo ou photo générique
    — Longueur de la bio : bios vides ou génériques
    — Compte vérifié : rarement bot (mais pas impossible)

  FEATURES D'ACTIVITÉ
    — Fréquence de publication (posts/jour) : bots publient très fréquemment
    — Variance de l'engagement : les bots ont une variance très faible
    — Heure de publication : activité à des heures inhabituelles (3h, 4h du matin)
    — Ratio réponses/posts : les bots publient rarement des réponses
    — Diversité des hashtags utilisés : bots répètent les mêmes hashtags

  FEATURES TEXTUELLES
    — Diversité lexicale (type-token ratio) : textes répétitifs = bot
    — Longueur moyenne des posts : trop courts ou trop longs
    — Présence de patterns réguliers dans les textes
    — Score de perplexité (probabilité que le texte soit naturel)

  FEATURES RÉSEAU
    — Clustering coefficient : bots souvent isolés, peu de triangles
    — Rapidité d'acquisition de followers : croissance anormale
    — Mutualité des suivis : bots suivent souvent sans être suivis en retour

PIPELINE DE DÉTECTION :

  APPS/ML/TRAINERS/BOT_DETECTOR.PY :

  import pandas as pd
  import numpy as np
  from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
  from sklearn.pipeline import Pipeline
  from sklearn.preprocessing import StandardScaler, RobustScaler
  from sklearn.model_selection import StratifiedKFold, cross_validate
  from sklearn.metrics import (
      classification_report, roc_auc_score, precision_recall_curve, average_precision_score
  )
  import joblib
  from pathlib import Path

  class BotDetectorTrainer:
      """
      Entraîne un modèle de détection de bots sur les données Django.
      """

      FEATURE_COLUMNS = [
          'followers_count', 'following_count', 'post_count',
          'follow_ratio', 'avg_engagement_rate', 'posting_frequency_per_day',
          'account_age_days', 'is_verified', 'has_profile_image',
          'bio_length', 'avg_likes_per_post', 'avg_reposts_per_post',
          'peak_posting_hour',
      ]

      def __init__(self, model_dir: str = 'apps/ml/models_registry'):
          self.model_dir = Path(model_dir)
          self.model_dir.mkdir(parents=True, exist_ok=True)
          self.model = None
          self.feature_importance_ = None

      def prepare_features(self) -> pd.DataFrame:
          """
          Prépare le dataset de features depuis Django ORM.
          """
          from apps.analytics.models import User
          from django.utils import timezone

          users = User.objects.filter(
              bot_probability__isnull=False
          ).values(*self.FEATURE_COLUMNS, 'bot_probability', 'first_seen_at')

          df = pd.DataFrame.from_records(users)

          if df.empty:
              raise ValueError("Aucun utilisateur annoté trouvé.")

          # Feature engineering supplémentaire
          df['account_age_days'] = (
              (timezone.now() - df['first_seen_at'])
              .apply(lambda x: x.days if hasattr(x, 'days') else 0)
          )

          df['follow_ratio'] = np.where(
              df['following_count'] > 0,
              df['followers_count'] / df['following_count'],
              df['followers_count']
          )

          df['engagement_per_follower'] = np.where(
              df['followers_count'] > 0,
              df['avg_engagement_rate'] / df['followers_count'],
              0
          )

          # Cible binaire
          df['is_bot'] = (df['bot_probability'] >= 0.7).astype(int)

          return df

      def train(self, df: pd.DataFrame) -> dict:
          """
          Entraîne le modèle avec validation croisée stratifiée.
          """
          features = [col for col in self.FEATURE_COLUMNS if col in df.columns]
          features += ['follow_ratio', 'engagement_per_follower', 'account_age_days']
          features = [f for f in features if f in df.columns]

          X = df[features].fillna(0)
          y = df['is_bot']

          # Vérification de l'équilibre des classes
          class_distribution = y.value_counts(normalize=True)
          print(f"Distribution des classes:\n{class_distribution}")

          # Pipeline avec preprocessing
          pipeline = Pipeline([
              ('scaler', RobustScaler()),
              ('classifier', GradientBoostingClassifier(
                  n_estimators=200,
                  learning_rate=0.05,
                  max_depth=5,
                  subsample=0.8,
                  random_state=42,
                  class_weight='balanced'
              ))
          ])

          # Validation croisée stratifiée (5 folds)
          cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
          cv_results = cross_validate(
              pipeline, X, y, cv=cv,
              scoring=['roc_auc', 'average_precision', 'f1'],
              return_train_score=True
          )

          print(f"\n[RÉSULTATS VALIDATION CROISÉE]")
          print(f"  ROC-AUC     : {cv_results['test_roc_auc'].mean():.4f} ± {cv_results['test_roc_auc'].std():.4f}")
          print(f"  PR-AUC      : {cv_results['test_average_precision'].mean():.4f} ± {cv_results['test_average_precision'].std():.4f}")
          print(f"  F1-Score    : {cv_results['test_f1'].mean():.4f} ± {cv_results['test_f1'].std():.4f}")

          # Entraînement final sur toutes les données
          pipeline.fit(X, y)
          self.model = pipeline

          # Importance des features
          if hasattr(pipeline.named_steps['classifier'], 'feature_importances_'):
              self.feature_importance_ = pd.DataFrame({
                  'feature': features,
                  'importance': pipeline.named_steps['classifier'].feature_importances_
              }).sort_values('importance', ascending=False)
              print(f"\n[TOP 10 FEATURES]")
              print(self.feature_importance_.head(10).to_string(index=False))

          # Sauvegarde du modèle
          model_path = self.model_dir / 'bot_detector.joblib'
          joblib.dump({
              'model': pipeline,
              'features': features,
              'cv_results': cv_results,
          }, model_path)
          print(f"\n[MODÈLE SAUVEGARDÉ] {model_path}")

          return {
              'roc_auc': float(cv_results['test_roc_auc'].mean()),
              'pr_auc': float(cv_results['test_average_precision'].mean()),
              'f1': float(cv_results['test_f1'].mean()),
              'model_path': str(model_path),
          }

      def predict(self, user_data: dict) -> float:
          """
          Prédit la probabilité qu'un utilisateur soit un bot.
          Retourne un score entre 0 (humain) et 1 (bot).
          """
          if self.model is None:
              model_path = self.model_dir / 'bot_detector.joblib'
              saved = joblib.load(model_path)
              self.model = saved['model']
              self.features = saved['features']

          X = pd.DataFrame([user_data])[self.features].fillna(0)
          proba = self.model.predict_proba(X)[0][1]
          return round(float(proba), 4)

================================================================================
PARTIE IX — PIPELINES DE DONNÉES TEMPS RÉEL AVEC DJANGO
================================================================================

────────────────────────────────────────────────────────────────────────────────
9.1  STREAMING DE DONNÉES SOCIALES EN TEMPS RÉEL
────────────────────────────────────────────────────────────────────────────────

Le temps réel est une exigence fondamentale pour les réseaux sociaux modernes.
Un hashtag peut exploser en quelques minutes. Les alertes doivent être immédiates.

ARCHITECTURE STREAMING :

  PRODUCTEURS (Sources de données)
    ↓
  KAFKA / REDIS STREAMS (File de messages distribuée)
    ↓
  CONSOMMATEURS DJANGO + CELERY (Traitement)
    ↓
  ELASTICSEARCH (Indexation pour recherche rapide)
    ↓
  WEBSOCKET DJANGO CHANNELS (Push vers les clients)
    ↓
  TABLEAUX DE BORD TEMPS RÉEL (Frontend)

GESTION DU STREAMING AVEC REDIS STREAMS :

  APPS/INGESTION/STREAMING.PY :

  import redis
  import json
  import logging
  from django.conf import settings

  logger = logging.getLogger(__name__)

  class SocialDataStreamProducer:
      """
      Producteur de données temps réel.
      Publie les données collectées dans Redis Streams.
      """

      def __init__(self):
          self.redis_client = redis.from_url(settings.REDIS_URL)
          self.stream_name = 'social:posts:stream'
          self.max_len = 100000  # Garder les 100K derniers messages

      def publish_post(self, post_data: dict) -> str:
          """
          Publie un post dans le stream Redis.
          Retourne l'ID du message généré.
          """
          # Redis Streams nécessite des champs string simples
          flat_data = {
              'platform': post_data.get('platform', ''),
              'post_id': str(post_data.get('external_id', '')),
              'author': str(post_data.get('author_username', '')),
              'text': (post_data.get('text', '') or '')[:500],
              'likes': str(post_data.get('like_count', 0)),
              'reposts': str(post_data.get('repost_count', 0)),
              'timestamp': str(post_data.get('created_at', '')),
              'json_data': json.dumps(post_data, default=str)
          }

          msg_id = self.redis_client.xadd(
              self.stream_name,
              flat_data,
              maxlen=self.max_len,
              approximate=True
          )

          return msg_id.decode('utf-8')

      def get_recent_posts(self, count: int = 100) -> list:
          """
          Récupère les derniers posts du stream.
          """
          messages = self.redis_client.xrevrange(
              self.stream_name,
              '+', '-',
              count=count
          )

          posts = []
          for msg_id, fields in messages:
              try:
                  if b'json_data' in fields:
                      post = json.loads(fields[b'json_data'].decode('utf-8'))
                  else:
                      post = {k.decode(): v.decode() for k, v in fields.items()}
                  posts.append(post)
              except Exception as e:
                  logger.error(f"Erreur décodage message {msg_id}: {e}")

          return posts


  class TrendingHashtagDetector:
      """
      Détecte les hashtags tendance en temps réel.
      Utilise une fenêtre glissante avec Redis Sorted Sets.
      """

      def __init__(self, window_minutes: int = 60):
          self.redis_client = redis.from_url(settings.REDIS_URL)
          self.window_minutes = window_minutes
          self.trending_key = f'social:trending:{window_minutes}m'

      def record_hashtag_usage(self, hashtags: list) -> None:
          """
          Enregistre l'utilisation des hashtags avec score temporel.
          """
          import time
          current_time = time.time()

          pipeline = self.redis_client.pipeline()
          for tag in hashtags:
              tag = tag.lower().strip('#')
              if tag:
                  pipeline.zincrby(self.trending_key, 1, tag)

          # Expiration de la clé (fenêtre + marge)
          pipeline.expire(self.trending_key, self.window_minutes * 60 * 2)
          pipeline.execute()

      def get_trending(self, top_n: int = 20) -> list:
          """
          Retourne les hashtags les plus tendance.
          """
          results = self.redis_client.zrevrange(
              self.trending_key,
              0, top_n - 1,
              withscores=True
          )

          return [
              {'hashtag': tag.decode('utf-8'), 'count': int(score)}
              for tag, score in results
          ]

================================================================================
PARTIE X — SYSTÈMES DE RECOMMANDATION SOCIAUX
================================================================================

────────────────────────────────────────────────────────────────────────────────
10.1  TYPES DE SYSTÈMES DE RECOMMANDATION
────────────────────────────────────────────────────────────────────────────────

Les systèmes de recommandation sont le cœur algorithmique des réseaux sociaux.
"Quel contenu montrer à quel utilisateur ?" est la question à 1000 milliards de $.

APPROCHE 1 — FILTRAGE COLLABORATIF
  → "Les utilisateurs qui te ressemblent ont aimé X"
  → Basé sur la matrice interactions utilisateurs × contenus
  → User-based CF : trouver des utilisateurs similaires
  → Item-based CF : trouver des contenus similaires
  → Avantage : découverte de nouveaux contenus inattendus (sérendipité)
  → Problème : cold start (nouveaux utilisateurs sans historique)

APPROCHE 2 — FILTRAGE BASÉ SUR LE CONTENU
  → "Ce post ressemble à ce que tu as aimé avant"
  → Basé sur les features du contenu (texte, hashtags, auteur)
  → Utilise les embeddings de texte (BERT, TF-IDF)
  → Avantage : fonctionne dès le premier post
  → Problème : bulle de filtre (répète ce que l'utilisateur connaît déjà)

APPROCHE 3 — HYBRIDE
  → Combine CF + Content-based
  → TikTok, Instagram, YouTube utilisent cette approche
  → Pondération adaptative selon le contexte

APPROCHE 4 — BASÉE SUR LE GRAPHE
  → "Contenu populaire dans ta communauté"
  → Utilise la structure du réseau social
  → GraphSAGE, Graph Attention Networks (GNN)
  → Avantage : capture les influences sociales directes

────────────────────────────────────────────────────────────────────────────────
10.2  SYSTÈME DE RECOMMANDATION HYBRIDE AVEC DJANGO
────────────────────────────────────────────────────────────────────────────────

APPS/RECOMMENDER/HYBRID.PY :

  import numpy as np
  import pandas as pd
  from sklearn.metrics.pairwise import cosine_similarity
  from sklearn.decomposition import TruncatedSVD
  from django.core.cache import cache
  import logging

  logger = logging.getLogger(__name__)

  class HybridRecommender:
      """
      Système de recommandation hybride combinant :
      - Filtrage collaboratif (SVD sur matrice d'engagement)
      - Filtrage par contenu (similarité cosinus sur embeddings)
      - Popularité contextuelle (hashtags trending, heure)
      """

      def __init__(self, n_factors: int = 50, cache_ttl: int = 3600):
          self.n_factors = n_factors
          self.cache_ttl = cache_ttl
          self.user_factors = None
          self.item_factors = None
          self.user_index = {}
          self.item_index = {}

      def build_interaction_matrix(self) -> np.ndarray:
          """
          Construit la matrice interactions utilisateurs × posts.
          Valeur = score d'engagement pondéré.
          """
          from apps.analytics.models import Post, User
          from django.db.models import Q

          # Récupérer les interactions
          interactions = Post.objects.filter(
              author__isnull=False,
              total_engagement__gt=0
          ).values(
              'author__username', 'id',
              'like_count', 'repost_count', 'reply_count'
          )[:50000]  # Limite pour la mémoire

          df = pd.DataFrame.from_records(interactions)
          if df.empty:
              return np.array([])

          # Score d'engagement pondéré
          df['engagement_score'] = (
              df['like_count'] * 1.0 +
              df['reply_count'] * 2.0 +   # Commentaire = plus d'intention
              df['repost_count'] * 3.0    # Partage = plus fort signal
          )

          # Créer les index
          users = df['author__username'].unique()
          items = df['id'].unique()
          self.user_index = {u: i for i, u in enumerate(users)}
          self.item_index = {item: i for i, item in enumerate(items)}

          # Construire la matrice sparse → dense
          matrix = np.zeros((len(users), len(items)))
          for _, row in df.iterrows():
              u_idx = self.user_index[row['author__username']]
              i_idx = self.item_index[row['id']]
              matrix[u_idx, i_idx] = row['engagement_score']

          # Normalisation logarithmique
          matrix = np.log1p(matrix)

          return matrix

      def train_svd(self) -> None:
          """
          Décomposition en valeurs singulières pour le filtrage collaboratif.
          Réduit la matrice d'interaction en facteurs latents.
          """
          matrix = self.build_interaction_matrix()
          if matrix.size == 0:
              logger.warning("Matrice vide — pas d'entraînement SVD")
              return

          svd = TruncatedSVD(n_components=self.n_factors, random_state=42)
          self.user_factors = svd.fit_transform(matrix)
          self.item_factors = svd.components_.T

          variance_explained = svd.explained_variance_ratio_.sum()
          logger.info(f"SVD entraîné. Variance expliquée: {variance_explained:.2%}")

      def recommend_for_user(
          self,
          username: str,
          n_recommendations: int = 20,
          exclude_seen: bool = True
      ) -> list:
          """
          Génère des recommandations personnalisées pour un utilisateur.
          """
          cache_key = f'reco:{username}:{n_recommendations}'
          cached = cache.get(cache_key)
          if cached:
              return cached

          if self.user_factors is None:
              self.train_svd()

          recommendations = []

          # 1. Filtrage collaboratif (si utilisateur connu)
          if username in self.user_index:
              u_idx = self.user_index[username]
              user_vector = self.user_factors[u_idx]

              # Scores pour tous les items
              scores = self.item_factors.dot(user_vector)

              # Exclure les posts déjà vus
              if exclude_seen:
                  seen_indices = np.where(
                      self.build_interaction_matrix()[u_idx] > 0
                  )[0]
                  scores[seen_indices] = -np.inf

              top_indices = np.argsort(scores)[::-1][:n_recommendations]
              reverse_index = {v: k for k, v in self.item_index.items()}
              cf_recommendations = [
                  {'post_id': str(reverse_index[i]), 'score': float(scores[i]), 'method': 'collaborative'}
                  for i in top_indices if i in reverse_index
              ]
              recommendations.extend(cf_recommendations)

          # 2. Si pas assez de recommandations → fallback popularité
          if len(recommendations) < n_recommendations:
              from apps.analytics.models import Post
              popular = Post.objects.filter(
                  is_spam=False,
                  is_bot_generated=False
              ).order_by('-engagement_score')[:n_recommendations]

              for post in popular:
                  recommendations.append({
                      'post_id': str(post.id),
                      'score': post.engagement_score,
                      'method': 'popularity'
                  })

          # Déduplication et limitation
          seen_ids = set()
          final_recs = []
          for rec in recommendations:
              if rec['post_id'] not in seen_ids:
                  seen_ids.add(rec['post_id'])
                  final_recs.append(rec)
                  if len(final_recs) >= n_recommendations:
                      break

          cache.set(cache_key, final_recs, timeout=self.cache_ttl)
          return final_recs

================================================================================
PARTIE XI — DÉTECTION D'ANOMALIES ET MODÉRATION AUTOMATIQUE
================================================================================

────────────────────────────────────────────────────────────────────────────────
11.1  DÉTECTION D'ANOMALIES DANS LES DONNÉES SOCIALES
────────────────────────────────────────────────────────────────────────────────

La détection d'anomalies permet d'identifier :
  — Les pics de désinformation (viral anormal)
  — Les campagnes coordonnées de manipulation
  — Les comportements de comptes compromis
  — Les crises de réputation émergentes

MÉTHODES DE DÉTECTION D'ANOMALIES :

  MÉTHODE 1 — STATISTIQUE (Z-score, IQR)
    → Simple, rapide, interprétable
    → Anomalie si z-score > 3 sur une métrique
    → Limites : suppose une distribution normale

  MÉTHODE 2 — ISOLATION FOREST
    → Algorithme non supervisé basé sur des arbres d'isolation
    → Efficace sur des données multidimensionnelles
    → Robuste aux outliers dans l'ensemble d'entraînement
    → Paramètre clé : contamination (proportion attendue d'anomalies)

  MÉTHODE 3 — AUTOENCODER (Deep Learning)
    → Encode puis reconstruit les données normales
    → Erreur de reconstruction élevée = anomalie
    → Puissant pour les données de séries temporelles
    → Plus lourd à entraîner

  MÉTHODE 4 — DÉTECTION DE RUPTURES (Changepoint Detection)
    → Identifie les changements brusques dans une série temporelle
    → Bibliothèques : Prophet, ruptures, pychangepoint
    → Utile pour détecter les débuts de crises de réputation

APPS/ANALYTICS/SERVICES/ANOMALY.PY :

  import numpy as np
  import pandas as pd
  from sklearn.ensemble import IsolationForest
  from sklearn.preprocessing import StandardScaler
  from django.core.cache import cache
  import logging

  logger = logging.getLogger(__name__)

  class SocialAnomalyDetector:
      """
      Détecte les anomalies dans les métriques des réseaux sociaux.
      """

      def __init__(self, contamination: float = 0.05):
          self.contamination = contamination
          self.model = IsolationForest(
              contamination=contamination,
              random_state=42,
              n_estimators=200,
              max_samples='auto'
          )
          self.scaler = StandardScaler()

      def detect_post_anomalies(self, hours_window: int = 24) -> list:
          """
          Détecte les posts anormaux dans la fenêtre temporelle.
          Un post anormal peut signifier : contenu viral suspect,
          bot amplifié, campagne coordonnée.
          """
          from apps.analytics.models import Post
          from django.utils import timezone
          from datetime import timedelta

          since = timezone.now() - timedelta(hours=hours_window)

          posts = Post.objects.filter(
              posted_at__gte=since,
              is_spam=False
          ).values(
              'id', 'like_count', 'repost_count', 'reply_count',
              'view_count', 'engagement_score', 'word_count',
              'sentiment_score'
          )

          df = pd.DataFrame.from_records(posts)
          if len(df) < 20:
              return []

          feature_cols = [
              'like_count', 'repost_count', 'reply_count',
              'view_count', 'engagement_score', 'word_count'
          ]
          df[feature_cols] = df[feature_cols].fillna(0)

          X = self.scaler.fit_transform(df[feature_cols])
          predictions = self.model.fit_predict(X)
          anomaly_scores = self.model.decision_function(X)

          df['is_anomaly'] = predictions == -1
          df['anomaly_score'] = anomaly_scores

          anomalies = df[df['is_anomaly']].sort_values('anomaly_score')

          logger.info(f"Anomalies détectées: {len(anomalies)} sur {len(df)} posts analysés")

          return anomalies['id'].tolist()

      def detect_coordinated_behavior(self) -> dict:
          """
          Détecte les comportements coordonnés (campagnes de manipulation).
          Identifie des groupes de comptes qui publient de manière synchronisée.
          """
          from apps.ingestion.models import RawPost
          from django.utils import timezone
          from datetime import timedelta

          # Analyser les 24 dernières heures
          since = timezone.now() - timedelta(hours=24)

          posts = RawPost.objects.filter(
              created_at__gte=since,
              hashtags__len__gt=0
          ).values('author_username', 'created_at', 'hashtags')

          df = pd.DataFrame.from_records(posts)
          if df.empty:
              return {}

          # Arrondir les timestamps à la minute (détecte la synchronisation)
          df['created_at'] = pd.to_datetime(df['created_at'], utc=True)
          df['minute_bucket'] = df['created_at'].dt.floor('T')

          # Groupes de comptes qui publient dans la même minute avec les mêmes hashtags
          suspicious_groups = []

          for minute, group in df.groupby('minute_bucket'):
              if len(group) >= 5:  # Au moins 5 comptes synchronisés
                  accounts = group['author_username'].unique().tolist()
                  suspicious_groups.append({
                      'timestamp': str(minute),
                      'account_count': len(accounts),
                      'accounts': accounts[:10],  # Top 10
                  })

          return {
              'coordinated_events': len(suspicious_groups),
              'events': suspicious_groups[:20]
          }

================================================================================
PARTIE XII — TABLEAUX DE BORD ET APIs ANALYTIQUES AVEC DJANGO
================================================================================

────────────────────────────────────────────────────────────────────────────────
12.1  API ANALYTIQUE AVEC DJANGO REST FRAMEWORK
────────────────────────────────────────────────────────────────────────────────

APPS/API/VIEWS.PY :

  from rest_framework.views import APIView
  from rest_framework.response import Response
  from rest_framework.permissions import IsAuthenticated
  from rest_framework.decorators import api_view, permission_classes
  from django.core.cache import cache
  from django.db.models import Count, Avg, Sum, F
  from django.db.models.functions import TruncHour, TruncDay
  from django.utils import timezone
  from datetime import timedelta
  import logging

  logger = logging.getLogger(__name__)


  class EngagementDashboardView(APIView):
      """
      API principale du tableau de bord d'engagement.
      Retourne toutes les métriques clés pour la période demandée.
      """
      permission_classes = [IsAuthenticated]

      def get(self, request):
          days = int(request.query_params.get('days', 7))
          platform = request.query_params.get('platform', 'twitter')

          cache_key = f'dashboard:{platform}:{days}:{request.user.id}'
          cached = cache.get(cache_key)
          if cached:
              return Response(cached)

          since = timezone.now() - timedelta(days=days)

          from apps.analytics.models import Post

          qs = Post.objects.filter(
              platform=platform,
              posted_at__gte=since,
              is_spam=False
          )

          # KPIs globaux
          totals = qs.aggregate(
              total_posts=Count('id'),
              total_likes=Sum('like_count'),
              total_reposts=Sum('repost_count'),
              total_replies=Sum('reply_count'),
              total_views=Sum('view_count'),
              avg_engagement_score=Avg('engagement_score'),
          )

          # Distribution des sentiments
          sentiment_dist = (
              qs.values('sentiment')
              .annotate(count=Count('id'))
              .order_by('-count')
          )

          # Engagement par heure
          hourly_engagement = (
              qs.annotate(hour=TruncHour('posted_at'))
              .values('hour')
              .annotate(
                  posts=Count('id'),
                  avg_likes=Avg('like_count'),
                  total_engagement=Sum('like_count') + Sum('repost_count')
              )
              .order_by('hour')
          )

          # Tendance quotidienne
          daily_trend = (
              qs.annotate(day=TruncDay('posted_at'))
              .values('day')
              .annotate(
                  posts=Count('id'),
                  avg_engagement=Avg('engagement_score'),
                  total_reach=Sum('view_count')
              )
              .order_by('day')
          )

          # Top langues
          top_languages = (
              qs.values('language')
              .annotate(count=Count('id'))
              .order_by('-count')[:5]
          )

          response_data = {
              'period': {'days': days, 'platform': platform},
              'kpis': totals,
              'sentiment_distribution': list(sentiment_dist),
              'hourly_engagement': list(hourly_engagement),
              'daily_trend': list(daily_trend),
              'top_languages': list(top_languages),
          }

          cache.set(cache_key, response_data, timeout=300)  # Cache 5 minutes
          return Response(response_data)


  class TrendingHashtagsView(APIView):
      """
      Hashtags en tendance en temps réel.
      """
      permission_classes = [IsAuthenticated]

      def get(self, request):
          from apps.ingestion.streaming import TrendingHashtagDetector

          window = int(request.query_params.get('window_minutes', 60))
          top_n = int(request.query_params.get('top_n', 20))

          detector = TrendingHashtagDetector(window_minutes=window)
          trending = detector.get_trending(top_n=top_n)

          return Response({
              'window_minutes': window,
              'trending_hashtags': trending,
              'generated_at': timezone.now().isoformat(),
          })


  class UserInfluenceView(APIView):
      """
      Score d'influence et métriques détaillées pour un utilisateur.
      """
      permission_classes = [IsAuthenticated]

      def get(self, request, username: str):
          from apps.analytics.models import User

          try:
              user = User.objects.get(username=username)
          except User.DoesNotExist:
              return Response({'error': 'Utilisateur non trouvé'}, status=404)

          recent_posts = user.posts.filter(
              posted_at__gte=timezone.now() - timedelta(days=30)
          ).aggregate(
              total_posts=Count('id'),
              avg_likes=Avg('like_count'),
              avg_engagement=Avg('engagement_score'),
              dominant_sentiment_count=Count('sentiment')
          )

          return Response({
              'username': user.username,
              'platform': user.platform,
              'metrics': {
                  'followers': user.followers_count,
                  'following': user.following_count,
                  'influence_tier': user.influence_tier,
                  'influence_score': user.influence_score,
                  'avg_engagement_rate': user.avg_engagement_rate,
                  'bot_probability': user.bot_probability,
                  'churn_risk': user.churn_risk_score,
                  'days_since_active': user.days_since_last_active,
              },
              'last_30_days': recent_posts,
              'top_hashtags': user.top_hashtags[:10],
              'top_topics': user.top_topics[:5],
          })


URLS.PY :

  from django.urls import path, include
  from . import views

  urlpatterns = [
      path('dashboard/engagement/', views.EngagementDashboardView.as_view()),
      path('trending/hashtags/', views.TrendingHashtagsView.as_view()),
      path('users/<str:username>/influence/', views.UserInfluenceView.as_view()),
      path('recommendations/<str:username>/', views.RecommendationView.as_view()),
      path('anomalies/', views.AnomalyDetectionView.as_view()),
  ]

================================================================================
PARTIE XIII — DÉPLOIEMENT, SCALABILITÉ ET ÉTHIQUE
================================================================================

────────────────────────────────────────────────────────────────────────────────
13.1  DÉPLOIEMENT PRODUCTION AVEC DJANGO
────────────────────────────────────────────────────────────────────────────────

DOCKER-COMPOSE.YML (Production-like) :

  version: '3.9'

  services:
    db:
      image: postgres:15-alpine
      environment:
        POSTGRES_DB: social_ds
        POSTGRES_USER: postgres
        POSTGRES_PASSWORD: ${DB_PASSWORD}
      volumes:
        - postgres_data:/var/lib/postgresql/data
      ports:
        - "5432:5432"

    redis:
      image: redis:7-alpine
      command: redis-server --maxmemory 512mb --maxmemory-policy allkeys-lru
      ports:
        - "6379:6379"

    web:
      build: .
      command: gunicorn config.wsgi:application --workers 4 --worker-class gthread --threads 2 --bind 0.0.0.0:8000
      volumes:
        - .:/app
      ports:
        - "8000:8000"
      depends_on:
        - db
        - redis
      env_file:
        - .env

    celery_worker:
      build: .
      command: celery -A config worker --loglevel=info --concurrency=4 -Q default,analytics,ml
      volumes:
        - .:/app
      depends_on:
        - db
        - redis
      env_file:
        - .env

    celery_beat:
      build: .
      command: celery -A config beat --loglevel=info --scheduler django_celery_beat.schedulers:DatabaseScheduler
      volumes:
        - .:/app
      depends_on:
        - db
        - redis
      env_file:
        - .env

    flower:
      build: .
      command: celery -A config flower --port=5555
      ports:
        - "5555:5555"
      depends_on:
        - redis

    elasticsearch:
      image: elasticsearch:8.12.1
      environment:
        - discovery.type=single-node
        - xpack.security.enabled=false
        - "ES_JAVA_OPTS=-Xms512m -Xmx512m"
      ports:
        - "9200:9200"
      volumes:
        - es_data:/usr/share/elasticsearch/data

  volumes:
    postgres_data:
    es_data:

────────────────────────────────────────────────────────────────────────────────
13.2  SCALABILITÉ : GÉRER LES VOLUMES MASSIFS
────────────────────────────────────────────────────────────────────────────────

STRATÉGIES DE SCALABILITÉ POUR LES DONNÉES SOCIALES :

  [1] PARTITIONNEMENT DE TABLES (Table Partitioning)
    → PostgreSQL permet de partitionner par date (PARTITION BY RANGE)
    → Les posts peuvent être partitionnés par mois
    → Les requêtes sur une période n'accèdent qu'aux partitions pertinentes

    CREATE TABLE raw_posts (
        id UUID NOT NULL,
        platform VARCHAR(50),
        created_at TIMESTAMPTZ NOT NULL,
        text TEXT,
        ...
    ) PARTITION BY RANGE (created_at);

    CREATE TABLE raw_posts_2024_01
    PARTITION OF raw_posts
    FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');

  [2] READ REPLICAS
    → Séparer les lectures (analyses) des écritures (ingestion)
    → Django supporte le routing multi-base de données natif
    → Configurer DATABASE_ROUTERS dans settings.py

  [3] MATERIALIZED VIEWS
    → Précalculer les agrégations coûteuses
    → Rafraîchir périodiquement via Celery Beat
    → Exemple : hashtag_daily_stats précalculé toutes les heures

  [4] INDEXATION ELASTICSEARCH
    → Full-text search sur les textes des posts
    → Agrégations analytiques ultra-rapides
    → Faceting sur les hashtags, langues, sentiments

  [5] CACHING MULTI-NIVEAUX
    → Niveau 1 : cache in-process (lru_cache Python)
    → Niveau 2 : cache Redis (données calculées)
    → Niveau 3 : CDN (endpoints API publics)

────────────────────────────────────────────────────────────────────────────────
13.3  ÉTHIQUE ET RGPD DANS LA DATA SCIENCE SOCIALE
────────────────────────────────────────────────────────────────────────────────

La donnée sociale est parmi les plus sensibles qui existent.
L'éthique n'est pas optionnelle — c'est une obligation légale et morale.

PRINCIPES FONDAMENTAUX DU RGPD :

  PRINCIPE 1 — LICÉITÉ
    → Toute collecte nécessite une base légale
    → Pour les réseaux sociaux : consentement, intérêt légitime, ou contrat
    → Les données scrapées sans accord sont généralement illégales pour des usages commerciaux

  PRINCIPE 2 — MINIMISATION
    → Ne collecter que les données nécessaires à la finalité déclarée
    → Ne pas stocker des données "au cas où" sans raison précise

  PRINCIPE 3 — LIMITATION DE LA CONSERVATION
    → Définir une durée de rétention maximale
    → Supprimer automatiquement les données expirées

  PRINCIPE 4 — DROIT À L'OUBLI
    → Permettre aux utilisateurs de demander la suppression de leurs données
    → Implémenter la cascade de suppression dans Django

  IMPLÉMENTATION DANS DJANGO :

  APPS/ANALYTICS/GDPR.PY :

    from django.contrib.auth.models import User as DjangoUser

    class GDPRManager:
        """
        Gestionnaire RGPD pour les données utilisateurs.
        """

        def export_user_data(self, username: str) -> dict:
            """
            Export de toutes les données d'un utilisateur (droit d'accès).
            """
            from apps.analytics.models import User, Post
            from apps.ingestion.models import RawUser, RawPost

            try:
                user = User.objects.get(username=username)
            except User.DoesNotExist:
                return {'error': 'Utilisateur non trouvé'}

            return {
                'profile': {
                    'username': user.username,
                    'platform': user.platform,
                    'followers': user.followers_count,
                    'first_seen': str(user.first_seen_at),
                    'last_active': str(user.last_active_at),
                },
                'posts_count': user.posts.count(),
                'computed_scores': {
                    'influence': user.influence_score,
                    'bot_probability': user.bot_probability,
                },
                'export_date': str(timezone.now()),
            }

        def delete_user_data(self, username: str) -> bool:
            """
            Suppression totale des données d'un utilisateur (droit à l'oubli).
            """
            from apps.analytics.models import User
            from apps.ingestion.models import RawUser

            deleted_count = 0

            try:
                User.objects.filter(username=username).delete()
                RawUser.objects.filter(username=username).delete()
                deleted_count += 1
            except Exception as e:
                logger.error(f"Erreur suppression RGPD pour {username}: {e}")
                return False

            logger.info(f"Données supprimées pour {username} (RGPD)")
            return deleted_count > 0

BONNES PRATIQUES ÉTHIQUES :

  1. ANONYMISATION : Supprimer ou hacher les identifiants directs
     dans les datasets d'entraînement ML

  2. BIAIS ALGORITHMIQUES : Auditer régulièrement les modèles
     pour détecter les discriminations non intentionnelles

  3. TRANSPARENCE : Documenter les données utilisées,
     les finalités, les modèles déployés

  4. SÉCURITÉ : Chiffrer les données au repos et en transit.
     Limiter l'accès aux données sensibles (principe du moindre privilège)

  5. HUMAIN DANS LA BOUCLE : Pour les décisions à fort impact
     (suspensions de comptes, modération), prévoir une révision humaine

================================================================================
ANNEXE A — RÉCAPITULATIF DES MÉTRIQUES CLÉS
================================================================================

  MÉTRIQUES D'ENGAGEMENT
  ─────────────────────────────────────────────────────────
  Engagement Rate     = (Likes + Commentaires + Partages) / Impressions × 100
  Amplification Rate  = Partages / Posts × 100
  Virality Rate       = Partages / Impressions × 100
  Follower Growth     = (Nouveaux - Perdus) / Total × 100

  MÉTRIQUES DE QUALITÉ DE DONNÉES
  ─────────────────────────────────────────────────────────
  Complétude          = Champs remplis / Total champs × 100
  Fraîcheur           = Posts collectés < 24h / Total collecté
  Bot Score           = Probabilité prédite d'être un bot (0-1)
  Authenticity        = Engagement réel / Followers

  MÉTRIQUES ML
  ─────────────────────────────────────────────────────────
  ROC-AUC             = Area Under the ROC Curve (0.5 = aléatoire, 1 = parfait)
  PR-AUC              = Area Under Precision-Recall Curve (robuste aux déséquilibres)
  F1-Score            = 2 × (Precision × Recall) / (Precision + Recall)
  NDCG@K              = Normalized Discounted Cumulative Gain (évaluation recommandation)

================================================================================
ANNEXE B — GLOSSAIRE TECHNIQUE
================================================================================

  TERME             DÉFINITION
  ─────────────────────────────────────────────────────────────────────────────
  Bot               Compte automatisé simulant un comportement humain
  Engagement        Ensemble des interactions sur un contenu
  Follower          Abonné qui reçoit les publications d'un compte
  Hashtag           Mot-clé précédé de # pour catégoriser un contenu
  Impression        Affichage d'un contenu (vues totales)
  Influenceur       Compte à forte capacité d'engagement de son audience
  Loi de puissance  Distribution où quelques éléments concentrent la majorité
  Modularité        Mesure de la qualité d'une partition en communautés
  PageRank          Algorithme mesurant l'importance relative d'un nœud
  Reach             Nombre d'utilisateurs uniques touchés par un contenu
  Sentiment         Tonalité émotionnelle d'un texte (positif/négatif/neutre)
  Thread            Série de posts connectés d'un même auteur
  Trending          Sujet ou hashtag en forte croissance d'utilisation
  Viralit           Diffusion rapide et exponentielle d'un contenu

================================================================================
ANNEXE C — RESSOURCES ET OUTILS DE RÉFÉRENCE
================================================================================

  BIBLIOTHÈQUES PYTHON ESSENTIELLES
  — tweepy          : API Twitter/X officielle
  — instagrapi      : API Instagram non-officielle (prudence légale)
  — networkx        : Analyse de graphes
  — python-louvain  : Détection de communautés (algorithme Louvain)
  — transformers    : Modèles pré-entraînés HuggingFace
  — spacy           : NLP industriel
  — emoji           : Gestion des emojis en Python
  — django-channels : WebSocket pour Django
  — celery          : Tâches asynchrones
  — django-redis    : Cache Redis pour Django

  DATASETS PUBLICS RÉSEAUX SOCIAUX
  — SNAP (Stanford) : snap.stanford.edu (graphes sociaux réels)
  — Kaggle          : kaggle.com (competitions et datasets sociaux)
  — HuggingFace     : huggingface.co/datasets (NLP social)
  — CommonCrawl     : commoncrawl.org (web crawl massif)
  — TweetEval       : benchmark NLP pour Twitter

  MODÈLES PRÉ-ENTRAÎNÉS RECOMMANDÉS
  — BERTweet        : BERT fine-tuné sur tweets anglais
  — CamemBERT       : BERT français (données générales)
  — XLM-RoBERTa     : Multilingue 100 langues
  — Twitter-RoBERTa : Sentiment analysis optimisé Twitter
  — mBERT           : BERT multilingue (bert-base-multilingual-cased)

================================================================================
     FIN DU COURS — GCI DATA SCIENCE & RÉSEAUX SOCIAUX
     "Les données sociales ne mentent pas sur qui nous sommes vraiment."
     GCI — GYKHAMINE CONCEPT INVESTIGATION — Département Formation
================================================================================

```
