```text
================================================================================
     GUIDE COMPLET — POSTGRESQL SUR LINUX LIVE + INTÉGRATION DJANGO
     Installation offline (RPM téléchargé via DNF), partition dédiée,
     permissions, mots de passe, configuration Django complète
     Préparé par GCI — Gykhamine Concept Investigation
================================================================================

TABLE DES MATIÈRES
------------------
  1. Prérequis et packages nécessaires
  2. Préparation de la partition dédiée
  3. Installation des packages RPM offline
  4. Initialisation de PostgreSQL sur la partition dédiée
  5. Démarrage du service
  6. Gestion des mots de passe et des rôles
  7. Création de la base de données Django
  8. Configuration pg_hba.conf (authentification)
  9. Configuration Django settings.py
 10. Migration Django vers PostgreSQL
 11. Gestion multi-bases (si architecture multi-DB Django)
 12. Commandes de maintenance essentielles
 13. Résolution des problèmes courants


================================================================================
1. PRÉREQUIS ET PACKAGES NÉCESSAIRES
================================================================================

Distributions concernées : Fedora, RHEL, AlmaLinux, Rocky Linux (famille RPM)

Version PostgreSQL recommandée pour Django : 14, 15 ou 16
  - Django 4.x supporte PostgreSQL 12 minimum
  - Django 5.x supporte PostgreSQL 13 minimum

Packages RPM à télécharger (sur une machine avec internet) :
  postgresql-server
  postgresql
  postgresql-libs
  postgresql-contrib
  python3-psycopg2   ← OBLIGATOIRE pour Django

Commande pour télécharger avec toutes les dépendances :
  dnf download --resolve postgresql-server postgresql postgresql-libs \
      postgresql-contrib python3-psycopg2

  → Cela crée tous les fichiers .rpm dans le dossier courant.
  → Transférer ces fichiers sur le serveur live (clé USB, SCP, etc.)

Alternative psycopg2 via pip (si python3-psycopg2 RPM non disponible) :
  pip install psycopg2-binary
  ou
  pip install psycopg2  (nécessite les headers gcc et postgresql-devel)

  Pour télécharger le wheel offline :
  pip download psycopg2-binary -d /chemin/dossier/
  puis sur le serveur :
  pip install --no-index --find-links=/chemin/dossier/ psycopg2-binary


================================================================================
2. PRÉPARATION DE LA PARTITION DÉDIÉE
================================================================================

ÉTAPE 2.1 — Identifier les disques disponibles
------------------------------------------------
  lsblk
  fdisk -l

  Exemple de sortie typique :
    sda    20G   [disque système — OS, Django, code]
    sdb    10G   [disque secondaire — à dédier à PostgreSQL]

ÉTAPE 2.2 — Partitionner et formater (si pas encore fait)
----------------------------------------------------------
  ATTENTION : efface toutes les données sur /dev/sdb

  fdisk /dev/sdb
    Taper : n  → nouvelle partition
    Taper : p  → primaire
    Entrée      → numéro de partition par défaut (1)
    Entrée      → premier secteur par défaut
    Entrée      → dernier secteur par défaut (toute la taille)
    Taper : w  → écrire et quitter

  mkfs.ext4 /dev/sdb1

ÉTAPE 2.3 — Créer le point de montage
--------------------------------------
  mkdir -p /data/postgresql
  chmod 755 /data/postgresql

ÉTAPE 2.4 — Monter la partition
---------------------------------
  mount /dev/sdb1 /data/postgresql

  Vérifier que c'est monté :
  df -h | grep /data/postgresql

ÉTAPE 2.5 — Montage automatique au démarrage (/etc/fstab)
----------------------------------------------------------
  # Récupérer l'UUID de la partition
  blkid /dev/sdb1

  Exemple de sortie :
  /dev/sdb1: UUID="a1b2c3d4-5678-abcd-ef12-34567890abcd" TYPE="ext4"

  # Ouvrir fstab
  nano /etc/fstab

  # Ajouter cette ligne en bas (remplacer l'UUID par le vôtre) :
  UUID=a1b2c3d4-5678-abcd-ef12-34567890abcd  /data/postgresql  ext4  defaults  0 2

  # Tester sans redémarrer
  umount /data/postgresql
  mount -a
  df -h | grep /data/postgresql


================================================================================
3. INSTALLATION DES PACKAGES RPM OFFLINE
================================================================================

ÉTAPE 3.1 — Se placer dans le dossier contenant les RPM
---------------------------------------------------------
  cd /chemin/vers/votre/dossier/rpms/

  Lister les fichiers :
  ls *.rpm

ÉTAPE 3.2 — Installer tous les RPM d'un coup
---------------------------------------------
  dnf install *.rpm
  ou si DNF ne fonctionne pas offline :
  rpm -ivh *.rpm --nodeps

  Option --nodeps à utiliser seulement si toutes les dépendances sont
  déjà présentes sur le système ou incluses dans le dossier RPM.

ÉTAPE 3.3 — Vérifier l'installation
-------------------------------------
  which postgresql
  postgres --version
  rpm -qa | grep postgresql

  Résultat attendu (exemple) :
    postgresql-libs-15.x
    postgresql-15.x
    postgresql-server-15.x
    postgresql-contrib-15.x


================================================================================
4. INITIALISATION DE POSTGRESQL SUR LA PARTITION DÉDIÉE
================================================================================

Par défaut, PostgreSQL stocke ses données dans /var/lib/pgsql/data/
Nous allons rediriger vers /data/postgresql/data/

ÉTAPE 4.1 — Créer le dossier de données sur la partition dédiée
----------------------------------------------------------------
  mkdir -p /data/postgresql/data
  mkdir -p /data/postgresql/logs

ÉTAPE 4.2 — Donner la propriété à l'utilisateur postgres
----------------------------------------------------------
  chown -R postgres:postgres /data/postgresql
  chmod 700 /data/postgresql/data

  IMPORTANT : Le dossier data DOIT avoir les permissions 700
  (lecture/écriture/exécution uniquement pour postgres)
  Sinon PostgreSQL refusera de démarrer.

ÉTAPE 4.3 — Configurer la variable PGDATA dans le service systemd
------------------------------------------------------------------
  # Éditer le fichier de service
  systemctl edit postgresql

  Dans l'éditeur qui s'ouvre, ajouter :
  [Service]
  Environment=PGDATA=/data/postgresql/data

  Sauvegarder et fermer (Ctrl+X, O, Entrée dans nano)

  Recharger systemd :
  systemctl daemon-reload

ÉTAPE 4.4 — Initialiser le cluster de base de données
------------------------------------------------------
  En tant que root, exécuter en tant qu'utilisateur postgres :
  su - postgres -c "initdb -D /data/postgresql/data"

  Ou directement :
  sudo -u postgres initdb -D /data/postgresql/data

  Résultat attendu :
    Success. You can now start the database server using:
    pg_ctl -D /data/postgresql/data -l logfile start


================================================================================
5. DÉMARRAGE DU SERVICE
================================================================================

ÉTAPE 5.1 — Démarrer PostgreSQL
---------------------------------
  systemctl start postgresql

  En cas d'erreur, démarrer avec le chemin explicite :
  sudo -u postgres pg_ctl -D /data/postgresql/data \
       -l /data/postgresql/logs/postgresql.log start

ÉTAPE 5.2 — Activer au démarrage système
-----------------------------------------
  systemctl enable postgresql

ÉTAPE 5.3 — Vérifier le statut
--------------------------------
  systemctl status postgresql

  Résultat attendu : "active (running)"

ÉTAPE 5.4 — Vérifier le port (5432 par défaut)
------------------------------------------------
  ss -tlnp | grep 5432
  ou
  netstat -tlnp | grep 5432

  Résultat attendu :
  LISTEN  0  128  127.0.0.1:5432  ...  postgres


================================================================================
6. GESTION DES MOTS DE PASSE ET DES RÔLES
================================================================================

ÉTAPE 6.1 — Se connecter en tant que superutilisateur postgres
---------------------------------------------------------------
  sudo -u postgres psql

  Vous êtes maintenant dans le shell interactif PostgreSQL (psql).
  L'invite devient : postgres=#

ÉTAPE 6.2 — Définir le mot de passe du superutilisateur postgres
-----------------------------------------------------------------
  Par défaut, l'utilisateur postgres n'a pas de mot de passe.
  Il faut en définir un pour les connexions avec authentification par mot de passe.

  Dans psql :
  ALTER USER postgres WITH PASSWORD 'VotreMotDePassePostgres123!';

  Règles recommandées pour le mot de passe :
    - Minimum 12 caractères
    - Mélange majuscules, minuscules, chiffres, caractères spéciaux
    - Éviter les mots du dictionnaire
    - Exemple fort : P@stgr3s_GCI_2024!

ÉTAPE 6.3 — Créer un utilisateur dédié pour Django (bonne pratique)
--------------------------------------------------------------------
  Ne jamais utiliser le superutilisateur postgres dans Django.
  Créer un utilisateur avec des droits limités :

  Dans psql :

  -- Créer l'utilisateur
  CREATE USER gy_user WITH PASSWORD 'GY_Django_Secure2024!';

  -- Attributs recommandés pour un utilisateur Django
  ALTER USER gy_user CREATEDB;
  -- (CREATEDB permet à Django de créer la base de test lors des tests unitaires)

  -- Vérifier la liste des utilisateurs
  \du

  Résultat attendu :
    Role name | Attributes
    ----------|-----------------------------
    postgres  | Superuser, Create role, ...
    gy_user   | Create DB

ÉTAPE 6.4 — Changer le mot de passe d'un utilisateur existant
--------------------------------------------------------------
  Dans psql :
  ALTER USER gy_user WITH PASSWORD 'NouveauMotDePasse!';

ÉTAPE 6.5 — Supprimer un utilisateur
--------------------------------------
  Dans psql :
  DROP USER nom_utilisateur;

ÉTAPE 6.6 — Quitter psql
--------------------------
  \q


================================================================================
7. CRÉATION DE LA BASE DE DONNÉES DJANGO
================================================================================

ÉTAPE 7.1 — Créer la base de données principale
-------------------------------------------------
  sudo -u postgres psql

  Dans psql :

  -- Créer la base de données avec le bon encodage
  CREATE DATABASE gy_db
    WITH OWNER = gy_user
    ENCODING = 'UTF8'
    LC_COLLATE = 'fr_FR.UTF-8'
    LC_CTYPE = 'fr_FR.UTF-8'
    TEMPLATE = template0;

  NOTE : Si la locale fr_FR.UTF-8 n'est pas disponible sur votre système,
  utiliser 'en_US.UTF-8' ou 'C.UTF-8' :
  CREATE DATABASE gy_db
    WITH OWNER = gy_user
    ENCODING = 'UTF8'
    LC_COLLATE = 'C.UTF-8'
    LC_CTYPE = 'C.UTF-8'
    TEMPLATE = template0;

ÉTAPE 7.2 — Accorder tous les privilèges à gy_user sur la base
---------------------------------------------------------------
  Dans psql :

  GRANT ALL PRIVILEGES ON DATABASE gy_db TO gy_user;

  -- Si des schémas existent déjà :
  \c gy_db
  GRANT ALL ON SCHEMA public TO gy_user;
  GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO gy_user;
  GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO gy_user;

ÉTAPE 7.3 — Vérifier les bases existantes
-------------------------------------------
  Dans psql :
  \l

  Résultat attendu :
    Name   | Owner   | Encoding | ...
    -------|---------|-----------
    gy_db  | gy_user | UTF8     | ...

ÉTAPE 7.4 — (OPTIONNEL) Bases multiples pour architecture Django multi-DB
--------------------------------------------------------------------------
  Si votre projet Django utilise plusieurs bases (comme le projet GY
  avec des bases par utilisateur), créer les bases supplémentaires :

  CREATE DATABASE gy_wallet_db WITH OWNER = gy_user ENCODING = 'UTF8'
    LC_COLLATE = 'C.UTF-8' LC_CTYPE = 'C.UTF-8' TEMPLATE = template0;

  CREATE DATABASE gy_bourse_db WITH OWNER = gy_user ENCODING = 'UTF8'
    LC_COLLATE = 'C.UTF-8' LC_CTYPE = 'C.UTF-8' TEMPLATE = template0;

  GRANT ALL PRIVILEGES ON DATABASE gy_wallet_db TO gy_user;
  GRANT ALL PRIVILEGES ON DATABASE gy_bourse_db TO gy_user;


================================================================================
8. CONFIGURATION pg_hba.conf (AUTHENTIFICATION)
================================================================================

Ce fichier contrôle QUI peut se connecter, DEPUIS OÙ, et COMMENT.
Il est critique pour que Django puisse se connecter avec un mot de passe.

ÉTAPE 8.1 — Localiser le fichier
----------------------------------
  find /data/postgresql -name "pg_hba.conf"
  → /data/postgresql/data/pg_hba.conf

ÉTAPE 8.2 — Éditer le fichier
-------------------------------
  nano /data/postgresql/data/pg_hba.conf

ÉTAPE 8.3 — Configuration recommandée pour Django en développement local
------------------------------------------------------------------------
  Remplacer ou compléter le contenu avec :

  # TYPE  DATABASE    USER        ADDRESS         METHOD

  # Superutilisateur en local (socket Unix) — sans mot de passe
  local   all         postgres                    peer

  # Utilisateur Django via socket Unix — avec mot de passe
  local   all         gy_user                     md5

  # Connexions TCP localhost — avec mot de passe (pour outils graphiques)
  host    all         all         127.0.0.1/32    md5
  host    all         all         ::1/128         md5

  EXPLICATION DES MÉTHODES :
    peer   → Vérifie que l'utilisateur système correspond à l'utilisateur PG
             (fonctionne uniquement via socket Unix, sans mot de passe)
    md5    → Authentification par mot de passe hashé MD5
    scram-sha-256 → Plus sécurisé que md5 (recommandé sur PostgreSQL 14+)
    trust  → PAS de mot de passe (JAMAIS en production)

  Pour PostgreSQL 14+ en production, utiliser scram-sha-256 au lieu de md5 :
  host    all         all         127.0.0.1/32    scram-sha-256

ÉTAPE 8.4 — Recharger la configuration sans redémarrer
-------------------------------------------------------
  sudo -u postgres pg_ctl reload -D /data/postgresql/data
  ou
  systemctl reload postgresql


================================================================================
9. CONFIGURATION DJANGO — settings.py
================================================================================

ÉTAPE 9.1 — Installer psycopg2 dans l'environnement virtuel Django
-------------------------------------------------------------------
  # Activer votre virtualenv
  source /chemin/vers/venv/bin/activate

  # Installation online
  pip install psycopg2-binary

  # Installation offline (depuis fichier .whl téléchargé)
  pip install --no-index --find-links=/chemin/rpms/ psycopg2-binary

  Vérifier :
  python -c "import psycopg2; print(psycopg2.__version__)"

ÉTAPE 9.2 — Configuration DATABASES dans settings.py
------------------------------------------------------

  # Configuration simple (base unique)
  DATABASES = {
      'default': {
          'ENGINE': 'django.db.backends.postgresql',
          'NAME': 'gy_db',
          'USER': 'gy_user',
          'PASSWORD': 'GY_Django_Secure2024!',
          'HOST': 'localhost',
          'PORT': '5432',
          'OPTIONS': {
              'connect_timeout': 10,
          },
          'CONN_MAX_AGE': 60,  # Connexions persistantes (performances)
      }
  }

ÉTAPE 9.3 — Bonnes pratiques : variables d'environnement pour le mot de passe
------------------------------------------------------------------------------
  Ne jamais hardcoder le mot de passe dans settings.py.
  Utiliser os.environ ou python-decouple.

  # Option A : avec os.environ
  import os

  DATABASES = {
      'default': {
          'ENGINE': 'django.db.backends.postgresql',
          'NAME': os.environ.get('DB_NAME', 'gy_db'),
          'USER': os.environ.get('DB_USER', 'gy_user'),
          'PASSWORD': os.environ.get('DB_PASSWORD', ''),
          'HOST': os.environ.get('DB_HOST', 'localhost'),
          'PORT': os.environ.get('DB_PORT', '5432'),
      }
  }

  Puis dans le terminal, avant de lancer Django :
  export DB_PASSWORD="GY_Django_Secure2024!"
  export DB_NAME="gy_db"
  export DB_USER="gy_user"

  # Option B : avec python-decouple (recommandé)
  pip install python-decouple

  Créer un fichier .env dans le dossier du projet :
    DB_NAME=gy_db
    DB_USER=gy_user
    DB_PASSWORD=GY_Django_Secure2024!
    DB_HOST=localhost
    DB_PORT=5432

  Dans settings.py :
  from decouple import config

  DATABASES = {
      'default': {
          'ENGINE': 'django.db.backends.postgresql',
          'NAME': config('DB_NAME'),
          'USER': config('DB_USER'),
          'PASSWORD': config('DB_PASSWORD'),
          'HOST': config('DB_HOST', default='localhost'),
          'PORT': config('DB_PORT', default='5432'),
      }
  }

  Ajouter .env dans .gitignore pour ne pas exposer les credentials.

ÉTAPE 9.4 — Configuration multi-bases Django (si applicable)
-------------------------------------------------------------
  Si votre projet utilise plusieurs bases de données :

  DATABASES = {
      'default': {
          'ENGINE': 'django.db.backends.postgresql',
          'NAME': 'gy_db',
          'USER': 'gy_user',
          'PASSWORD': 'GY_Django_Secure2024!',
          'HOST': 'localhost',
          'PORT': '5432',
      },
      'wallet': {
          'ENGINE': 'django.db.backends.postgresql',
          'NAME': 'gy_wallet_db',
          'USER': 'gy_user',
          'PASSWORD': 'GY_Django_Secure2024!',
          'HOST': 'localhost',
          'PORT': '5432',
      },
      'bourse': {
          'ENGINE': 'django.db.backends.postgresql',
          'NAME': 'gy_bourse_db',
          'USER': 'gy_user',
          'PASSWORD': 'GY_Django_Secure2024!',
          'HOST': 'localhost',
          'PORT': '5432',
      },
  }

  NOTE sur les routers : Si vous utilisez db_router.py avec des bases
  par utilisateur en SQLite, ces bases SQLite et PostgreSQL peuvent coexister.
  Définir clairement dans le router quelle app utilise quelle base.

ÉTAPE 9.5 — Vérifier la connexion depuis Django
-------------------------------------------------
  python manage.py dbshell

  Si vous voyez l'invite psql → connexion réussie.
  Taper \q pour quitter.

  Ou tester avec :
  python manage.py check --database default


================================================================================
10. MIGRATION DJANGO VERS POSTGRESQL
================================================================================

IMPORTANT : Si vous migrez depuis SQLite vers PostgreSQL, suivre cet ordre.

ÉTAPE 10.1 — Sauvegarder les données SQLite existantes
-------------------------------------------------------
  python manage.py dumpdata --natural-foreign --natural-primary \
      --exclude=contenttypes --exclude=auth.Permission \
      -o backup_sqlite.json

ÉTAPE 10.2 — Changer la configuration DATABASES vers PostgreSQL
----------------------------------------------------------------
  Modifier settings.py comme vu à l'étape 9.2

ÉTAPE 10.3 — Appliquer les migrations sur PostgreSQL
-----------------------------------------------------
  python manage.py migrate

  Pour une base spécifique (multi-DB) :
  python manage.py migrate --database=wallet

ÉTAPE 10.4 — Charger les données sauvegardées
----------------------------------------------
  python manage.py loaddata backup_sqlite.json

  En cas d'erreur de contraintes, charger par app :
  python manage.py loaddata backup_sqlite.json --app comptes
  python manage.py loaddata backup_sqlite.json --app wallet

ÉTAPE 10.5 — Créer le superutilisateur Django
----------------------------------------------
  python manage.py createsuperuser

ÉTAPE 10.6 — Collecter les fichiers statiques
----------------------------------------------
  python manage.py collectstatic --noinput

ÉTAPE 10.7 — Lancer le serveur et tester
------------------------------------------
  python manage.py runserver 0.0.0.0:8000

  Vérifier que le site fonctionne et que les données sont présentes.


================================================================================
11. GESTION MULTI-BASES (ARCHITECTURE DJANGO MULTI-DB)
================================================================================

Si votre db_router.py route certaines apps vers des bases spécifiques :

ÉTAPE 11.1 — Structure du router compatible PostgreSQL multi-bases
------------------------------------------------------------------
  # db_router.py

  class GYDatabaseRouter:

      WALLET_APPS = {'wallet', 'transactions'}
      BOURSE_APPS = {'bourse', 'marche'}
      DEFAULT_APPS = {'comptes', 'auth', 'admin', 'sessions', 'ecole', 'social'}

      def db_for_read(self, model, **hints):
          app = model._meta.app_label
          if app in self.WALLET_APPS:
              return 'wallet'
          if app in self.BOURSE_APPS:
              return 'bourse'
          return 'default'

      def db_for_write(self, model, **hints):
          return self.db_for_read(model, **hints)

      def allow_relation(self, obj1, obj2, **hints):
          # Autoriser les relations uniquement dans la même base
          db_set = {
              self._get_db(obj1),
              self._get_db(obj2)
          }
          return len(db_set) == 1

      def allow_migrate(self, db, app_label, model_name=None, **hints):
          if app_label in self.WALLET_APPS:
              return db == 'wallet'
          if app_label in self.BOURSE_APPS:
              return db == 'bourse'
          return db == 'default'

      def _get_db(self, obj):
          app = obj._meta.app_label
          if app in self.WALLET_APPS:
              return 'wallet'
          if app in self.BOURSE_APPS:
              return 'bourse'
          return 'default'

Dans settings.py :
  DATABASE_ROUTERS = ['db_router.GYDatabaseRouter']

ÉTAPE 11.2 — Migrer chaque base séparément
--------------------------------------------
  python manage.py migrate --database=default
  python manage.py migrate --database=wallet
  python manage.py migrate --database=bourse


================================================================================
12. COMMANDES DE MAINTENANCE ESSENTIELLES
================================================================================

--- DÉMARRAGE / ARRÊT ---

  systemctl start postgresql
  systemctl stop postgresql
  systemctl restart postgresql
  systemctl status postgresql

  Démarrage manuel (si systemd ne fonctionne pas) :
  sudo -u postgres pg_ctl -D /data/postgresql/data start
  sudo -u postgres pg_ctl -D /data/postgresql/data stop
  sudo -u postgres pg_ctl -D /data/postgresql/data restart

--- CONNEXION PSQL ---

  # En superutilisateur
  sudo -u postgres psql

  # En tant que gy_user sur gy_db
  psql -U gy_user -d gy_db -h localhost

  # Commandes utiles dans psql
  \l          → lister les bases
  \c gy_db    → se connecter à gy_db
  \dt         → lister les tables
  \du         → lister les utilisateurs/rôles
  \dp         → lister les permissions
  \q          → quitter

--- SAUVEGARDE ET RESTAURATION ---

  # Sauvegarder une base
  sudo -u postgres pg_dump gy_db > /data/postgresql/backup_gy_db.sql

  # Sauvegarder en format compressé binaire (recommandé)
  sudo -u postgres pg_dump -Fc gy_db > /data/postgresql/backup_gy_db.dump

  # Restaurer depuis SQL
  sudo -u postgres psql gy_db < /data/postgresql/backup_gy_db.sql

  # Restaurer depuis dump binaire
  sudo -u postgres pg_restore -d gy_db /data/postgresql/backup_gy_db.dump

  # Sauvegarder toutes les bases
  sudo -u postgres pg_dumpall > /data/postgresql/backup_all.sql

--- SURVEILLANCE ---

  # Voir les connexions actives
  sudo -u postgres psql -c "SELECT * FROM pg_stat_activity;"

  # Taille des bases
  sudo -u postgres psql -c "SELECT pg_database.datname,
      pg_size_pretty(pg_database_size(pg_database.datname))
      FROM pg_database ORDER BY pg_database_size(pg_database.datname) DESC;"

  # Voir les logs
  tail -f /data/postgresql/logs/postgresql.log


================================================================================
13. RÉSOLUTION DES PROBLÈMES COURANTS
================================================================================

PROBLÈME 1 : "FATAL: role 'gy_user' does not exist"
------------------------------------------------------
  Cause : L'utilisateur PostgreSQL n'a pas été créé.
  Solution :
    sudo -u postgres psql
    CREATE USER gy_user WITH PASSWORD 'VotreMotDePasse';
    \q

PROBLÈME 2 : "FATAL: password authentication failed for user 'gy_user'"
------------------------------------------------------------------------
  Cause : Mauvais mot de passe ou méthode d'authentification incorrecte.
  Solutions :
    1. Vérifier le mot de passe dans pg_hba.conf (méthode md5 ou scram-sha-256)
    2. Réinitialiser le mot de passe :
       sudo -u postgres psql
       ALTER USER gy_user WITH PASSWORD 'NouveauMotDePasse';
    3. Recharger la config :
       sudo -u postgres pg_ctl reload -D /data/postgresql/data

PROBLÈME 3 : "FATAL: database 'gy_db' does not exist"
-------------------------------------------------------
  Cause : La base de données n'a pas été créée.
  Solution :
    sudo -u postgres psql
    CREATE DATABASE gy_db WITH OWNER = gy_user ENCODING = 'UTF8'
      LC_COLLATE = 'C.UTF-8' LC_CTYPE = 'C.UTF-8' TEMPLATE = template0;
    \q

PROBLÈME 4 : "could not connect to server: No such file or directory"
----------------------------------------------------------------------
  Cause : PostgreSQL n'est pas démarré ou le socket est introuvable.
  Solutions :
    systemctl status postgresql
    systemctl start postgresql
    # Si PGDATA est mauvais :
    sudo -u postgres pg_ctl -D /data/postgresql/data start

PROBLÈME 5 : "initdb: error: directory '/data/postgresql/data' exists but is not empty"
----------------------------------------------------------------------------------------
  Cause : initdb a déjà été exécuté ou le dossier contient des fichiers.
  Solutions :
    # Si vous voulez réinitialiser (EFFACE TOUTES LES DONNÉES) :
    rm -rf /data/postgresql/data/*
    sudo -u postgres initdb -D /data/postgresql/data
    # Sinon, démarrer directement sans reinitialiser :
    systemctl start postgresql

PROBLÈME 6 : "permission denied for schema public" (PostgreSQL 15+)
--------------------------------------------------------------------
  Cause : PostgreSQL 15 a changé les permissions par défaut sur le schéma public.
  Solution :
    sudo -u postgres psql -d gy_db
    GRANT ALL ON SCHEMA public TO gy_user;
    ALTER DATABASE gy_db OWNER TO gy_user;
    \q

PROBLÈME 7 : Django — "ImproperlyConfigured: Error loading psycopg2 module"
----------------------------------------------------------------------------
  Cause : psycopg2 n'est pas installé dans le virtualenv.
  Solutions :
    # Vérifier que le virtualenv est activé
    which python
    # Installer psycopg2
    pip install psycopg2-binary
    # Vérifier
    python -c "import psycopg2; print('OK')"

PROBLÈME 8 : "SCRAM authentication requires libpq >= 10"
---------------------------------------------------------
  Cause : Version psycopg2 trop ancienne ne supportant pas scram-sha-256.
  Solution : Utiliser md5 dans pg_hba.conf ou mettre à jour psycopg2 :
    pip install --upgrade psycopg2-binary

PROBLÈME 9 : Django tests — "Got an error creating the test database"
----------------------------------------------------------------------
  Cause : gy_user n'a pas le droit CREATEDB.
  Solution :
    sudo -u postgres psql
    ALTER USER gy_user CREATEDB;
    \q

PROBLÈME 10 : Encodage UTF-8 — erreurs avec caractères spéciaux
----------------------------------------------------------------
  Cause : La base n'a pas été créée avec la bonne locale.
  Solution : Recréer la base avec TEMPLATE = template0 :
    DROP DATABASE gy_db;
    CREATE DATABASE gy_db
      WITH OWNER = gy_user
      ENCODING = 'UTF8'
      LC_COLLATE = 'C.UTF-8'
      LC_CTYPE = 'C.UTF-8'
      TEMPLATE = template0;


================================================================================
RÉCAPITULATIF — SÉQUENCE COMPLÈTE D'INSTALLATION
================================================================================

  1.  Télécharger les RPM sur machine avec internet
        dnf download --resolve postgresql-server postgresql postgresql-libs
            postgresql-contrib python3-psycopg2

  2.  Transférer les RPM sur le serveur live

  3.  Préparer la partition dédiée
        fdisk /dev/sdb → mkfs.ext4 /dev/sdb1
        mkdir -p /data/postgresql/data
        Ajouter dans /etc/fstab pour montage auto

  4.  Installer les RPM
        cd /dossier/rpms && dnf install *.rpm

  5.  Configurer PGDATA dans systemd
        systemctl edit postgresql
        → Environment=PGDATA=/data/postgresql/data

  6.  Initialiser le cluster
        chown -R postgres:postgres /data/postgresql
        sudo -u postgres initdb -D /data/postgresql/data

  7.  Démarrer le service
        systemctl start postgresql && systemctl enable postgresql

  8.  Créer utilisateur et base
        sudo -u postgres psql
        ALTER USER postgres WITH PASSWORD '...';
        CREATE USER gy_user WITH PASSWORD '...';
        CREATE DATABASE gy_db WITH OWNER = gy_user ...;
        GRANT ALL PRIVILEGES ON DATABASE gy_db TO gy_user;

  9.  Configurer pg_hba.conf
        local all gy_user md5
        host  all all 127.0.0.1/32 md5

 10.  Recharger la config
        sudo -u postgres pg_ctl reload -D /data/postgresql/data

 11.  Configurer Django settings.py
        DATABASES = { 'default': { ENGINE: postgresql, ... } }

 12.  Installer psycopg2 dans le virtualenv
        pip install psycopg2-binary

 13.  Migrer Django
        python manage.py migrate

 14.  Tester
        python manage.py dbshell

================================================================================
                     GCI — Gykhamine Concept Investigation
                     Congo-Brazzaville — Confidentiel
================================================================================
```
