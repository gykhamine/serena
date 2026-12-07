```text
================================================================================
GY PLATFORM — DOCUMENTATION SETTINGS, URLS ET ADMIN
================================================================================


═══════════════════════════════════════════════════════════════════════════════
SETTINGS COMPLET ANNOTÉ (gy/settings.py)
═══════════════════════════════════════════════════════════════════════════════

── Sécurité ────────────────────────────────────────────────────────────────

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '<valeur_dev>')
  → EN PRODUCTION : export DJANGO_SECRET_KEY='valeur_longue_aléatoire_50chars+'
  → Générer : python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

DEBUG = os.environ.get('DJANGO_DEBUG', 'True') == 'True'
  → EN PRODUCTION : export DJANGO_DEBUG=False

ALLOWED_HOSTS = os.environ.get('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')
  → EN PRODUCTION : export DJANGO_ALLOWED_HOSTS=gykhamine.cg,www.gykhamine.cg


── Apps installées ──────────────────────────────────────────────────────────

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Apps métier
    'comptes',    # Auth + Profil
    'social',     # Feed + Groupes
    'wallet',     # Wallet FCFA + Blockchain
    'boutique',   # E-commerce
    'ecole',      # E-learning
    'cloud',      # Stockage
    'erp',        # ERP
    'acceuil',    # CMS (note: faute de frappe intentionnelle conservée)
    'media_device',
    'ia_chat',    # Assistant IA
    'bourse',     # Bourse locale
]
# ABSENT intentionnellement : channels, daphne (pas de WebSocket)
# Si ajout futur : pip install channels daphne + modifier asgi.py


── Base de données ──────────────────────────────────────────────────────────

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'gy.db',
        'ATOMIC_REQUESTS': True,    # Chaque vue dans une transaction atomique
        'CONN_MAX_AGE': 0,          # Pas de connexions persistantes (SQLite)
    }
}

MIGRATION POSTGRESQL (recommandée en prod) :
  pip install psycopg2-binary
  DATABASES = {
      'default': {
          'ENGINE': 'django.db.backends.postgresql',
          'NAME': 'gy_db',
          'USER': 'gy_user',
          'PASSWORD': os.environ.get('DB_PASSWORD'),
          'HOST': 'localhost',
          'PORT': '5432',
          'CONN_MAX_AGE': 60,
          'OPTIONS': {'connect_timeout': 10},
      }
  }


── Middleware (ordre critique) ───────────────────────────────────────────────

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',      # HTTPS headers
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    # COMMENTÉ (multi-DB non utilisé) :
    # 'gy.middleware.UserDatabaseMiddleware',
    'gy.middleware.WalletCheckMiddleware',               # CUSTOM - check solde
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


── Templates ────────────────────────────────────────────────────────────────

TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [BASE_DIR / 'template'],    # Template global (base.html)
    'APP_DIRS': True,                   # Cherche dans app/templates/
    'OPTIONS': {
        'context_processors': [
            'django.template.context_processors.debug',
            'django.template.context_processors.request',   # request disponible
            'django.contrib.auth.context_processors.auth',  # user disponible
            'django.contrib.messages.context_processors.messages',
            'django.template.context_processors.media',     # MEDIA_URL disponible
        ],
    },
}]


── Auth & Sessions ──────────────────────────────────────────────────────────

LOGIN_URL           = '/compte/connexion/'
LOGIN_REDIRECT_URL  = '/'
LOGOUT_REDIRECT_URL = '/compte/connexion/'
SESSION_COOKIE_AGE  = 3600 * 8    # 8 heures


── Fichiers statiques et médias ─────────────────────────────────────────────

STATIC_URL   = '/static/'
STATIC_ROOT  = BASE_DIR / 'staticfiles'    # collectstatic target
STATICFILES_DIRS = [BASE_DIR / 'static']   # sources dev

MEDIA_URL    = '/media/'
MEDIA_ROOT   = BASE_DIR / 'media'          # uploads utilisateurs

# Limites upload (important pour audio/vidéo)
DATA_UPLOAD_MAX_MEMORY_SIZE   = 100 * 1024 * 1024   # 100 MB
FILE_UPLOAD_MAX_MEMORY_SIZE   = 100 * 1024 * 1024   # 100 MB

ALLOWED_IMAGE_EXTENSIONS = ['.jpg','.jpeg','.png','.gif','.webp']
ALLOWED_DOC_EXTENSIONS   = ['.pdf','.doc','.docx','.txt','.mp3','.mp4','.ogg','.wav']


── Localisation ─────────────────────────────────────────────────────────────

LANGUAGE_CODE = 'fr-fr'
TIME_ZONE     = 'Africa/Brazzaville'   # UTC+1, jamais de DST
USE_I18N      = True
USE_TZ        = True    # IMPORTANT : tous les datetimes en UTC en DB


── Logging ──────────────────────────────────────────────────────────────────

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file':    {'level': 'ERROR', 'class': 'logging.FileHandler',
                    'filename': BASE_DIR/'logs/erreurs.log'},
        'console': {'class': 'logging.StreamHandler'},
    },
    'root': {'handlers': ['console'], 'level': 'WARNING'},
}
# Fichier logs/erreurs.log — ne pas oublier de créer le dossier en prod
# Pour enrichir le logging en prod :
# 'loggers': {'social': {'level': 'INFO'}, 'wallet': {'level': 'INFO'}}


── Variables applicatives GY ────────────────────────────────────────────────

GY_DEVISE          = 'FCFA'
GY_MODE_DEV        = True   # Flag applicatif (distinct de DEBUG)
GY_WALLET_BLOQUE   = True   # Active le contrôle solde dans le middleware

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


── Email ────────────────────────────────────────────────────────────────────

EMAIL_BACKEND = os.environ.get(
    'DJANGO_EMAIL_BACKEND',
    'django.core.mail.backends.console.EmailBackend'  # Dev : log console
)
# En prod :
# DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
# DJANGO_EMAIL_HOST=smtp.example.com
# DJANGO_EMAIL_PORT=587
# DJANGO_EMAIL_USE_TLS=True
# DJANGO_EMAIL_HOST_USER=noreply@gykhamine.cg
# DJANGO_EMAIL_HOST_PASSWORD=xxx


═══════════════════════════════════════════════════════════════════════════════
URLS COMPLÈTES PAR APP
═══════════════════════════════════════════════════════════════════════════════

── comptes/urls.py — prefix /compte/ ──────────────────────────────────────

  /compte/inscription/                  inscription                [GET/POST]
  /compte/connexion/                    connexion                  [GET/POST]
  /compte/deconnexion/                  deconnexion                [POST]
  /compte/profil/                       mon-profil                 [GET/POST]
  /compte/profil/<username>/            profil-public              [GET]
  /compte/abonner/<username>/           abonner                    [POST]
  /compte/changer-mdp/                  changer-mdp                [GET/POST]
  /compte/supprimer-compte/             supprimer-compte           [GET/POST]
  /compte/cv-pdf/                       cv-pdf                     [GET]
  /compte/mon-qr-code/                  mon-qr-code                [GET]
  /compte/toggle-abonnement/<id>/       toggle-abonnement          [POST]
  /compte/recherche/                    recherche-users            [GET]
  /compte/recommander/<username>/       recommander-user           [POST]

  # Messagerie privée
  /compte/messages/<username>/          conversation               [GET]
  /compte/messages/<username>/envoyer/  envoyer-message            [POST]
  /compte/messages/<id>/editer/         editer-message             [POST → JSON]
  /compte/messages/<id>/supprimer/      supprimer-message          [POST → JSON]
  /compte/messages/<id>/lu/             message-lu                 [POST → JSON]
  /compte/messages/<username>/params/   conv-params                [GET/POST]
  /compte/messages/rechercher/          messages-rechercher        [GET → JSON]
  /compte/messagerie/                   messagerie                 [GET]
  /compte/messagerie/<username>/        messagerie-user            [GET/POST]
  /compte/bloquer/<username>/           bloquer-user               [POST]
  /compte/debloquer/<username>/         debloquer-user             [POST]

  # Admin
  /compte/admin-dashboard/              admin-dashboard            [GET, staff]


── social/urls.py — prefix / ───────────────────────────────────────────────

  /                                     feed                       [GET]
  /rechercher/                          rechercher                 [GET]
  /publier/                             publier                    [POST]
  /like/<pub_id>/                       liker                      [POST → JSON]
  /like/<pub_id>/count/                 like-count                 [GET → JSON]
  /commenter/<pub_id>/                  commenter                  [POST → JSON]
  /voter/<option_id>/                   voter                      [POST → JSON]
  /discussion/<pub_id>/                 demarrer-discussion        [GET]

  # Groupes
  /groupes/                             groupes                    [GET]
  /groupes/creer/                       creer-groupe               [GET/POST]
  /groupes/<pk>/                        groupe-detail              [GET/POST/AJAX]
  /groupes/<pk>/params/                 groupe-parametres          [GET/POST]

  # Actions messages groupe
  /groupes/<gid>/messages/<mid>/modifier/   groupe-msg-editer     [POST → JSON]
  /groupes/<gid>/messages/<mid>/supprimer/  groupe-msg-supprimer  [POST → JSON]
  /groupes/<gid>/messages/<mid>/lu/         groupe-msg-lu         [POST → JSON]
  /groupes/<gid>/transfert/                 groupe-transfert      [POST → JSON]

  # Polling messaging privé
  /social/messages/poll/<username>/     messagerie-poll            [GET → JSON]

NOTE POLLING GROUPE :
  /groupes/<pk>/   avec ?poll=1&last_id=N et header X-Requested-With=XMLHttpRequest
  → même URL que groupe-detail, discriminée dans la vue


── ia_chat/urls.py — prefix /ia/ ───────────────────────────────────────────

  /ia/                              ia-accueil                     [GET]
  /ia/nouvelle/                     ia-nouvelle                    [GET]
  /ia/conv/<conv_id>/               ia-chat                        [GET]
  /ia/conv/<conv_id>/send/          ia-envoyer                     [POST → JSON]
  /ia/conv/<conv_id>/archiver/      ia-archiver                    [POST → JSON]
  /ia/conv/<conv_id>/renommer/      ia-renommer                    [POST → JSON]


── wallet/urls.py — prefix /wallet/ ────────────────────────────────────────

  /wallet/                          wallet                         [GET]
  /wallet/recharger/                wallet-recharge                [GET/POST]
  /wallet/blockchain/               blockchain                     [GET]
  /wallet/admin-config/             wallet-admin-config            [GET/POST, staff]


── Autres apps (patterns standard) ─────────────────────────────────────────

  /boutique/                        liste boutiques
  /boutique/ma-boutique/            ma boutique
  /boutique/<id>/                   détail produit
  /boutique/panier/                 panier
  /boutique/commandes/              mes commandes

  /ecole/                           liste écoles
  /ecole/<id>/                      détail école + cours
  /ecole/<id>/inscrire/             inscription

  /bourse/                          marché (cotations live)
  /bourse/portefeuille/             mon portefeuille
  /bourse/<code>/                   détail actif

  /erp/                             dashboard ERP
  /erp/comptabilite/, /erp/crm/, /erp/grh/, /erp/stock/,
  /erp/facturation/, /erp/achats/, /erp/projets/,
  /erp/analyseur/, /erp/tableurs/

  /cloud/                           mes fichiers
  /acceuil/                         articles CMS
  /device/                          media device dashboard


═══════════════════════════════════════════════════════════════════════════════
ADMIN DJANGO — /admin/
═══════════════════════════════════════════════════════════════════════════════

── comptes/admin.py ────────────────────────────────────────────────────────

ProfilAdmin
  list_display  : user, certifie, is_blocked, referral_code,
                  nb_recommandations, nb_abonnes_display, ville
  list_filter   : certifie, is_blocked
  search_fields : user__username, user__email, referral_code, telephone
  readonly      : qr_code, date_certification, nb_recommandations,
                  date_creation, date_modif
  Actions custom :
    certifier_selectionnes   → certifie=True + date_certification=now
    debloquer_selectionnes   → is_blocked=False
    generer_qr_codes         → appelle profil.generer_qr_code()

MessageAdmin
  list_display  : expediteur, destinataire, type_msg, statut_envoi,
                  edite, supprime, date
  list_filter   : type_msg, statut_envoi, supprime, edite
  date_hierarchy : date

AbonnementAdmin, BlockContactAdmin, RecommandationAdmin
  → registered avec champs standards


── social/admin.py ──────────────────────────────────────────────────────────

PubAdmin   : auteur_id, type_pub, vues, date_creation, publie
             list_filter : type_pub, publie
Groupe, MembreGroupe : enregistrés simplement (admin.site.register)

AMÉLIORATIONS POSSIBLES :
  @admin.register(MessageGroupe)
  class MessageGroupeAdmin(admin.ModelAdmin):
      list_display = ['groupe', 'auteur_id', 'type_msg', 'date', 'modifie', 'supprime_pour_tous']
      list_filter  = ['type_msg', 'supprime_pour_tous', 'modifie']
      date_hierarchy = 'date'


── wallet/admin.py ──────────────────────────────────────────────────────────

ConfigAdmin   (Singleton)
  Fieldsets organisés :
    💬 Messagerie & IA   : taxe_message, taxe_ia_chat, taxe_appel_*
    💰 Abonnements       : abonnement_mensuel, montant_parrainage, montant_certification,
                           abonnes/recommandations_min_certification
    🏪 Services          : taxe_boutique, taxe_ecole, taxe_groupe, taxe_cloud
    🏦 Transactions      : taxe_depot, taxe_retrait, taxe_transfert
    📈 Bourse            : taxe_bourse
    🛠 ERP               : taxe_erp_*
    ⚙️ Système           : mode_dev, solde_min_connexion, devise, etc.
  has_add_permission → False si Config existe déjà (singleton garanti)
  has_delete_permission → toujours False

WalletAdmin : user, solde, actif, date_creation | search: username, email
TransactionAdmin : wallet, type_tx, montant, statut, description, date
                   date_hierarchy: date
BlockAdmin  : index, hash[:12], nb_transactions, validateur, date_creation

CONSEIL : En prod, désactiver l'ajout/suppression de blocs blockchain via admin
          (has_add_permission=False, has_delete_permission=False).


── Personnalisation admin site ──────────────────────────────────────────────

À ajouter dans gy/settings.py ou n'importe quel apps.py prêt :
  from django.contrib import admin
  admin.site.site_header = 'GY Platform — Administration'
  admin.site.site_title  = 'GY Admin'
  admin.site.index_title = 'Tableau de bord'


═══════════════════════════════════════════════════════════════════════════════
VARIABLES D'ENVIRONNEMENT — RÉCAPITULATIF
═══════════════════════════════════════════════════════════════════════════════

Variable                          Défaut dev         Requis prod
────────────────────────────────  ─────────────────  ──────────────────────
DJANGO_SECRET_KEY                 valeur hardcodée   OUI (50+ chars random)
DJANGO_DEBUG                      True               False
DJANGO_ALLOWED_HOSTS              localhost,...      domaine réel
DJANGO_EMAIL_BACKEND              console            smtp
DJANGO_EMAIL_HOST                 localhost          smtp.provider.com
DJANGO_EMAIL_PORT                 25                 587
DJANGO_EMAIL_USE_TLS              False              True
DJANGO_EMAIL_HOST_USER            ''                 noreply@domain.com
DJANGO_EMAIL_HOST_PASSWORD        ''                 password
DB_PASSWORD                       (sqlite, N/A)     password PostgreSQL

Fichier .env recommandé (python-dotenv ou django-environ) :
  pip install django-environ
  import environ
  env = environ.Env()
  environ.Env.read_env(BASE_DIR / '.env')


═══════════════════════════════════════════════════════════════════════════════
CONFIGURATION NGINX + GUNICORN (exemple prod)
═══════════════════════════════════════════════════════════════════════════════

# gunicorn
gunicorn gy.wsgi:application \
    --workers 4 \
    --bind 127.0.0.1:8000 \
    --timeout 120 \
    --max-requests 1000 \
    --access-logfile /var/log/gunicorn/access.log \
    --error-logfile /var/log/gunicorn/error.log

# nginx.conf (extrait)
server {
    listen 80;
    server_name gykhamine.cg www.gykhamine.cg;

    client_max_body_size 110M;   # > DATA_UPLOAD_MAX_MEMORY_SIZE

    location /static/ { alias /var/www/gy/staticfiles/; }
    location /media/  { alias /var/www/gy/media/; }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 120s;
    }
}
```
