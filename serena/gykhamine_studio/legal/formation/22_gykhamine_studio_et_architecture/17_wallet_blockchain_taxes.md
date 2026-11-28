```text
================================================================================
GY PLATFORM — WALLET, BLOCKCHAIN ET SYSTÈME DE TAXES
================================================================================
Système financier interne en FCFA (Franc CFA congolais)
================================================================================


═══════════════════════════════════════════════════════════════════════════════
ARCHITECTURE FINANCIÈRE
═══════════════════════════════════════════════════════════════════════════════

FLUX D'ARGENT :
  Utilisateur → Wallet (solde FCFA) → Taxes → Admin (pk=1) + redistribution
  Utilisateur → Transfert → Wallet autre utilisateur (- taxe_transfert)
  Actions sociales (like, pub, message) → taxe prélevée automatiquement
  Inscription filleul → bonus parrain via Config.montant_parrainage
  Certification atteinte → prime Config.montant_certification

RÈGLE FONDAMENTALE :
  Toute action facturée passe par Wallet.debiter().
  Si solde insuffisant → False retourné → action bloquée.
  WalletCheckMiddleware déconnecte si solde < solde_min_connexion (3 FCFA).


═══════════════════════════════════════════════════════════════════════════════
CONFIG SINGLETON — TOUTES LES TAXES
═══════════════════════════════════════════════════════════════════════════════

Accès : from wallet.models import Config; cfg = Config.get()
Admin : /admin/wallet/config/1/ (une seule instance, PK=1)

TAXES FIXES (FCFA) :
  taxe_depot        1        Dépôt wallet
  taxe_retrait      5        Retrait wallet
  taxe_transfert    2        Transfert entre users (en plus du montant)
  taxe_publication  0        Créer une publication (0 = gratuit par défaut)
  taxe_like         0        Liker une publication
  taxe_commentaire  0        Commenter
  taxe_abonnement   0        S'abonner à quelqu'un
  taxe_boutique     500      Créer une boutique
  taxe_ecole        500      Créer une école
  taxe_groupe       100      Créer un groupe
  taxe_cloud        200      Activer le cloud
  taxe_ia_chat      0        Message IA (0 = gratuit)
  taxe_message      0        Message privé
  taxe_appel_init   0        Initier un appel
  taxe_appel_min    10       Par minute d'appel
  taxe_erp_analyse  500      Lancer une analyse ERP
  taxe_erp_tableur  200      Créer un tableur ERP
  taxe_erp_facture  100      Créer une facture
  taxe_erp_export   50       Exporter depuis ERP

TAXE VARIABLE (%) :
  taxe_bourse       0.5      % commission sur chaque ordre boursier

ABONNEMENTS ET REMUNERATION :
  abonnement_mensuel         500    Prélèvement auto tous les 30j
  montant_parrainage         10     Crédit parrain à chaque filleul
  montant_certification      10000  Prime certification atteinte
  remuneration_hebdo         100    Rémunération hebdo créateurs actifs
  mois_activite_min          3      Mois d'activité requis pour rémunération
  abonnes_min_monetisation   1000   Abonnés requis pour monétisation

SEUILS CERTIFICATION :
  abonnes_min_certification          1000   Abonnés requis
  recommandations_min_certification  100    Recommandations requises

SYSTÈME :
  solde_min_connexion  3       Solde minimum (< → déconnexion auto)
  mode_dev             True    Sandbox (transactions simulées)
  devise               'FCFA'


═══════════════════════════════════════════════════════════════════════════════
WALLET — OPÉRATIONS
═══════════════════════════════════════════════════════════════════════════════

# Crediter un wallet
wallet = Wallet.objects.get(user=user)
wallet.crediter(1000, desc='Dépôt test', type_tx='depot')
# → Transaction créée + ajoute au _pending_pool blockchain

# Debiter
ok = wallet.debiter(500, desc='Achat produit', type_tx='achat')
if not ok:
    # Solde insuffisant
    pass

# Appliquer une taxe configurée
ok = wallet.appliquer_taxe('groupe')   # prélevé + 50% → admin wallet
# Équivalent à debiter(cfg.taxe_groupe)

# Transfert vers un autre user
ok, message = wallet.transferer_vers(autre_user, Decimal('200'), 'Remboursement')
# Prélève 200 + taxe_transfert(2) = 202 FCFA, crédite 200 à autre_user

# Pattern dans les vues
from decimal import Decimal
ok, err = _payer_wallet(request.user, 'groupe')  # helper social/views.py
if not ok:
    messages.error(request, err)
    return redirect('wallet-recharge')


═══════════════════════════════════════════════════════════════════════════════
BLOCKCHAIN PRIVÉE — PROOF OF AUTHORITY
═══════════════════════════════════════════════════════════════════════════════

TYPE : Blockchain de journalisation, pas une vraie monnaie décentralisée.
       Chaque transaction wallet est enregistrée dans un bloc.
       Sert d'audit trail immuable.

FONCTIONNEMENT :
  1. crediter() ou debiter() → Transaction DB créée
  2. Block.ajouter_transaction({type, user, montant, tx_id, desc})
     → Ajout dans _pending_pool (liste en mémoire)
  3. Si _pending_pool >= 5 transactions → création d'un bloc
  4. Block.forcer_bloc() → crée bloc maintenant (appelé après chaque tx)
  5. Hash SHA-256 du contenu → previous_hash du bloc suivant

STRUCTURE D'UN BLOC :
  index          : entier croissant unique
  transactions   : JSONField (liste de dicts)
  previous_hash  : hash du bloc précédent (chaîne de confiance)
  hash           : SHA-256(index + transactions + previous_hash + timestamp)
  timestamp      : time.time() float
  validateur     : 'admin_gy' (Proof of Authority)
  date_creation  : DateTimeField

VÉRIFICATION :
  Block.chaine_valide()
  → vérifie que chaque bloc.previous_hash == bloc_précédent.hash
  → vérifie que chaque bloc.hash == SHA-256 recalculé
  → True si intègre, False si modifié

LIMITATION THREAD SAFETY :
  _pending_pool est une liste module-level.
  En prod multiprocess (gunicorn workers multiples) :
  → remplacer par une queue Redis ou une table DB dédiée.

  Correctif Redis :
    pip install django-channels redis
    Remplacer _pending_pool par :
    import redis
    r = redis.Redis(host='localhost', port=6379)
    def ajouter_transaction(tx): r.rpush('blockchain_pool', json.dumps(tx))


═══════════════════════════════════════════════════════════════════════════════
MIDDLEWARE WALLET — WalletCheckMiddleware
═══════════════════════════════════════════════════════════════════════════════

Fichier : gy/middleware.py

LOGIQUE :
  if not user.is_authenticated → pass
  if user.is_staff → pass (jamais bloqué)
  if path in URLS_LIBRES → pass
  Charger Wallet (Wallet.objects.filter(user).first())
  if wallet.solde <= 0 ou wallet.solde < solde_min_connexion :
    → logout(request)
    → redirect /wallet/recharge/?raison=solde_zero&next=/chemin/actuel/

URLS_LIBRES (jamais bloquées) :
  /compte/connexion/, /inscription/, /deconnexion/
  /static/, /media/, /admin/
  /wallet/recharge/, /wallet/blockchain/
  /favicon.ico

PERSONNALISATION :
  Pour exempter une URL supplémentaire :
  URLS_LIBRES.append('/mon-url-libre/')


═══════════════════════════════════════════════════════════════════════════════
SYSTÈME PARRAINAGE
═══════════════════════════════════════════════════════════════════════════════

FLUX :
  1. Profil.referral_code généré auto à la création (uuid hex 8 chars)
  2. URL de partage : /compte/inscription/?ref=ABCD1234
  3. Vue inscription() : crediter_parrain(filleul_user, code_parrain)
     → Wallet parrain + montant_parrainage (10 FCFA)
     → profil_filleul.referred_by = parrain.user

DATA SCIENCE :
  # Arbre de parrainage
  from comptes.models import Profil
  parrains = Profil.objects.exclude(referred_by=None).select_related('user','referred_by')
  arbre = [(p.referred_by.username, p.user.username) for p in parrains]

  # Top parrains
  from django.db.models import Count
  top = User.objects.annotate(nb_filleuls=Count('filleuls')).order_by('-nb_filleuls')[:10]


═══════════════════════════════════════════════════════════════════════════════
SYSTÈME CERTIFICATION
═══════════════════════════════════════════════════════════════════════════════

CRITÈRES (configurables en admin) :
  abonnes >= abonnes_min_certification (1000)
  ET nb_recommandations >= recommandations_min_certification (100)

DÉCLENCHEMENT :
  → Recommandation.save() → profil.nb_recommandations++ → verifier_certification()
  → Admin : action certifier_selectionnes dans ProfilAdmin

RÉCOMPENSE :
  → Wallet.crediter(montant_certification = 10000 FCFA)
  → profil.certifie = True + date_certification = now

AFFICHAGE :
  Badge "✓ Certifié" sur profil_public.html si profil.certifie


═══════════════════════════════════════════════════════════════════════════════
ABONNEMENT MENSUEL AUTOMATIQUE
═══════════════════════════════════════════════════════════════════════════════

Profil.prelever_abonnement_si_du()
  → Si (today - dernier_prelevement).days >= 30 :
     - Wallet.debiter(abonnement_mensuel = 500 FCFA)
     - Si ok : dernier_prelevement = today, is_blocked = False
     - Si échec : is_blocked = True → WalletCheckMiddleware déconnecte

QUAND APPELER :
  Cette méthode n'est pas appelée automatiquement dans le code actuel.
  Options :
  1. Cron Django (django-crontab) :
     pip install django-crontab
     CRONJOBS = [('0 8 * * *', 'gy.cron.prelever_abonnements')]

  2. Celery + Redis pour tâche périodique :
     pip install celery redis

  3. Dans le middleware (déconseillé, trop fréquent)

  4. Signal login :
     from django.contrib.auth.signals import user_logged_in
     @receiver(user_logged_in)
     def check_abonnement(sender, user, **kwargs):
         try:
             user.profil.prelever_abonnement_si_du()
         except Exception:
             pass
```
