```text
================================================================================
GY PLATFORM — DOCUMENTATION ARCHITECTURE
================================================================================
Public : dev Django + Data Scientist | Version post-refactoring chat (avr 2026)
Django 5.2/6.0 | Python 3.13 | SQLite (→ PostgreSQL recommandé en prod)
================================================================================


1. VUE D'ENSEMBLE
─────────────────────────────────────────────────────────────────────────────

GY est une plateforme sociale verticale congolaise (Brazzaville) : réseau
social, messagerie privée, groupes WhatsApp-like, assistant IA, wallet FCFA
avec blockchain privée Proof-of-Authority, bourse locale, ERP, cloud personnel
et école en ligne.

Philosophie technique :
  - Django pur, aucun Daphne/Channels. Le "temps réel" = polling Ajax.
  - Une seule base SQLite (→ PostgreSQL en prod).
  - Tous les accès fichiers passent par MEDIA_ROOT (uploads utilisateurs).
  - Authentification Django native (session cookie, 8h).
  - Système de taxes configurables via admin (wallet/Config singleton).


2. STRUCTURE DES DOSSIERS
─────────────────────────────────────────────────────────────────────────────

gy/
├── gy/                     Package core (settings, urls, middleware, wsgi)
├── comptes/                Auth + Profil national + Messagerie privée
├── social/                 Feed + Groupes (WhatsApp-like)
├── wallet/                 Wallet FCFA + Blockchain PoA + Config taxes
├── ia_chat/                Assistant IA conversationnel (style Claude)
├── boutique/               E-commerce / Marketplace
├── ecole/                  E-learning
├── bourse/                 Bourse locale (actifs, ordres, cotations)
├── erp/                    ERP complet (compta, CRM, GRH, stock, facture)
├── cloud/                  Stockage fichiers personnel
├── acceuil/                CMS articles / landing page
├── media_device/           Gestion périphériques audio/vidéo
├── template/base.html      Template de base global
├── static/
│   ├── css/style.css       Design system GY complet (variables CSS, composants)
│   ├── css/chat_shared.css CSS unifié des 3 modules chat [NOUVEAU]
│   ├── js/main.js          JS global
│   └── js/chat_shared.js   JS partagé des 3 modules chat [NOUVEAU]
├── logs/erreurs.log
└── media/                  Uploads (gitignore)


3. APPS ET RESPONSABILITÉS
─────────────────────────────────────────────────────────────────────────────

APP           RESPONSABILITÉ                          TABLES DB PREFIX
────────────  ──────────────────────────────────────  ──────────────────
comptes       User/Profil/Auth/Message privé/Blocage  comptes_*
social        Feed/Publication/Groupes/Msgs groupe    social_*
wallet        Wallet/Transaction/Block/Config          wallet_*
ia_chat       Conversation/MessageIA                  ia_chat_*
boutique      Boutique/Produit/Panier/Commande         boutique_*
ecole         Ecole/Cours/Inscription/Progression     ecole_*
bourse        Actif/Cotation/Portefeuille/Ordre        bourse_*
erp           Compta/CRM/GRH/Stock/Facture/Projet     erp_*
cloud         FichierCloud                             cloud_*
acceuil       Article/Photo                           acceuil_*
media_device  Périphériques                           media_device_*


4. ROUTAGE URL RACINE (gy/urls.py)
─────────────────────────────────────────────────────────────────────────────

  ""          → social.urls       (feed, groupes)
  "compte/"   → comptes.urls      (auth, profil, messagerie)
  "wallet/"   → wallet.urls
  "ia/"       → ia_chat.urls
  "boutique/" → boutique.urls
  "ecole/"    → ecole.urls
  "bourse/"   → bourse.urls
  "erp/"      → erp.urls
  "cloud/"    → cloud.urls
  "acceuil/"  → acceuil.urls
  "device/"   → media_device.urls
  "admin/"    → Django admin


5. MIDDLEWARE (ordre strict)
─────────────────────────────────────────────────────────────────────────────

  1. SecurityMiddleware
  2. SessionMiddleware
  3. CommonMiddleware
  4. CsrfViewMiddleware
  5. AuthenticationMiddleware
  6. WalletCheckMiddleware      ← CUSTOM : déconnexion si solde < solde_min
  7. MessageMiddleware
  8. XFrameOptionsMiddleware

WalletCheckMiddleware bypass (jamais bloqué) :
  - Utilisateurs staff (is_staff=True)
  - URLs : /compte/connexion/, /inscription/, /deconnexion/,
           /static/, /media/, /admin/, /wallet/recharge/, /wallet/blockchain/


6. SETTINGS CRITIQUES
─────────────────────────────────────────────────────────────────────────────

  SECRET_KEY            → env DJANGO_SECRET_KEY (OBLIGATOIRE en prod)
  DEBUG                 → env DJANGO_DEBUG (False en prod)
  ALLOWED_HOSTS         → env DJANGO_ALLOWED_HOSTS
  TIME_ZONE             → 'Africa/Brazzaville' (UTC+1, pas de DST)
  USE_TZ                → True (tous les datetimes sont UTC en DB)
  DATABASE              → SQLite par défaut → remplacer PostgreSQL en prod
  DATA_UPLOAD_MAX_MEMORY_SIZE → 100 MB (audio/vidéo)
  SESSION_COOKIE_AGE    → 28800 (8h)
  MEDIA_URL / MEDIA_ROOT → /media/ / BASE_DIR/media/
  LOGIN_URL             → /compte/connexion/


7. SIGNAL PRINCIPAL
─────────────────────────────────────────────────────────────────────────────

comptes/signals.py — post_save(User) → post_save_user()
  - Si created : crée Profil + Wallet
  - Initialise profil.date_inscription
  - Verrou _post_save_en_cours (set) pour éviter les boucles récursives


8. DESIGN FRONT — VARIABLES CSS
─────────────────────────────────────────────────────────────────────────────

  Fond          : --navy-950 (#03070f) → --navy-500 (#1e3058)
  Accent or     : --gold-500 (#c9963c) → --gold-200 (#f5dfa0)
  Accent teal   : --teal-500 (#0d9488) → --teal-400 (#14b8a6)
  Emerald       : #10b981
  Glassmorphisme: rgba(255,255,255,0.03..0.10) + backdrop-filter:blur()
  Bordures      : rgba(255,255,255,0.07) (--border)
  Texte         : #e8edf5 (--text)
  Police        : Inter, Space Mono (code)


9. POLLING AJAX — DÉCISION "PAS DE WEBSOCKET"
─────────────────────────────────────────────────────────────────────────────

Groupe  : setInterval 4s → GET /social/groupes/<pk>/?poll=1&last_id=<N>
          Header X-Requested-With: XMLHttpRequest
          → JsonResponse({messages: [...]})

Message : setInterval 8s → GET /social/messages/poll/<username>/
          → JsonResponse({count: N})
          → si count > dernier_connu → location.reload()

IA Chat : pas de polling (réponse synchrone simulée)

Pour passer aux WebSockets :
  pip install channels daphne
  Créer consumers.py + modifier asgi.py (URLRouter)
  Remplacer setInterval par new WebSocket() côté client


10. COMMANDES POST-DÉPLOIEMENT
─────────────────────────────────────────────────────────────────────────────

  python manage.py migrate                    # Appliquer toutes les migrations
  python manage.py createsuperuser            # Créer admin
  python manage.py collectstatic --noinput    # Statics prod
  python manage.py shell                      # Shell interactif

  # Vérifier intégrité blockchain
  python manage.py shell -c "from wallet.models import Block; print(Block.chaine_valide())"

  # Export data science
  python manage.py dumpdata social wallet comptes --indent 2 > backup.json
```
