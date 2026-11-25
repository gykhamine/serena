```text
================================================================================
GY PLATFORM — DOCUMENTATION MODÈLES (Models)
================================================================================
Toutes les tables → DB 'default' (SQLite / PostgreSQL)
Convention : auteur_id = PositiveIntegerField (pas FK cross-app sur auth.User
             sauf dans comptes/ et wallet/ qui sont les apps propriétaires)
================================================================================


═══════════════════════════════════════════════════════════════════════════════
APP : comptes
═══════════════════════════════════════════════════════════════════════════════

── Profil ──────────────────────────────────────────────────────────────────
Table         : comptes_profil
Lié à         : auth_user (OneToOne, CASCADE)
related_name  : user.profil

Champs principaux :
  telephone, date_naissance, lieu_naissance
  adresse_num, adresse_rue, adresse_quartier, adresse_arrond, ville
  num_passeport, num_cni, num_niu         (documents officiels, facultatifs)
  profession, bio (500c), signature, avatar, banniere
  experiences, diplomes, langues, passions (CV numérique)
  db_alias                                (multi-DB, non utilisé actuellement)

Extensions :
  referral_code     CharField unique (uuid hex 8 chars, auto-généré)
  referred_by       FK → User (parrain), null
  certifie          BooleanField (auto via verifier_certification())
  date_certification, nb_recommandations
  qr_code           ImageField (généré via qrutils.py)
  date_inscription  DateTimeField (set au premier save post-création)
  is_blocked        BooleanField (bloqué par middleware solde)
  dernier_prelevement DateField (abonnement mensuel)

Méthodes clés :
  adresse_complete()            → str formaté
  nb_abonnes()                  → count Abonnement.cible
  nb_abonnements()              → count Abonnement.abonne
  score_engagement()            → int (likes*3 + vues + abonnés*2)
  generer_qr_code()             → sauvegarde QR dans media/qrcodes/
  verifier_certification()      → bool (attribution auto si seuils atteints)
  prelever_abonnement_si_du()   → bool (prélève wallet si > 30j depuis dernier)

POUR MISE À JOUR :
  Ajouter un champ → migration + éventuellement ProfilAdmin.list_display
  NE PAS renommer les champs existants (risque de perte de données)


── Abonnement ──────────────────────────────────────────────────────────────
Table         : comptes_abonnement
Champs        : abonne (FK User), cible (FK User), date
Contrainte    : unique_together(abonne, cible)
Usage         : toggle via views.toggle_abonnement ou views.abonner


── Message (messagerie privée) ─────────────────────────────────────────────
Table         : comptes_message
Ordering      : ['date']

Champs :
  expediteur, destinataire       FK → User (CASCADE)
  type_msg                       choices : texte|audio|fichier|argent
  contenu                        TextField blank
  fichier                        FileField upload_to='messages/'
  note_vocale                    FileField upload_to='voicenotes/'
  montant                        Decimal(10,2) null (transfert argent)
  lu                             bool (simple flag lu/non lu)
  statut_envoi                   choices : envoye|recu|lu

Extensions WhatsApp :
  contenu_original               (avant édition)
  edite, date_edition
  supprime, supprime_pour_tous
  reponse_a                      FK → self null (citation)
  supprime_par_moi               M2M → User (masquage côté expéditeur)
  date_lecture                   DateTimeField null

Méthodes :
  marquer_recu()                 update statut_envoi='recu'
  marquer_lu()                   update lu=True, statut_envoi='lu'
  editer_contenu(nouveau)        sauvegarde contenu_original, edite=True
  supprimer_doux(pour_tous)      supprime=True, vide contenu si pour_tous

POUR MISE À JOUR :
  Le champ 'type_msg' distingue audio de vocal. 'audio' = fichier audio
  générique, la note vocale enregistrée in-app va dans note_vocale.
  Pour ajouter un type : étendre choices TYPE_MSG + gérer côté template.


── BlockContact ─────────────────────────────────────────────────────────────
  bloqueur, bloque (FK User), motif, date
  unique_together(bloqueur, bloque)
  Vérifié dans services.envoyer_message() avant tout envoi.


── Recommandation ───────────────────────────────────────────────────────────
  auteur, cible (FK User), texte, date
  unique_together(auteur, cible)
  save() → incrémente profil.nb_recommandations + verifier_certification()


── ConversationSettings ─────────────────────────────────────────────────────
  user, interlocuteur (FK User), bloque, muet, date_blocage
  Utilisé dans views.conv_params() pour blocage par paire.


═══════════════════════════════════════════════════════════════════════════════
APP : social
═══════════════════════════════════════════════════════════════════════════════

── Publication ──────────────────────────────────────────────────────────────
Table         : social_publication
Ordering      : ['-date_creation']
Index         : date_creation DESC, auteur_id

  auteur_id     PositiveIntegerField (PAS une FK — cross-app)
  type_pub      choices : texte|photo|video_courte|video_longue|audio|
                          document|sondage|story
  contenu       TextField blank
  media         FileField upload_to='publications/'
  vignette      ImageField upload_to='vignettes/'
  telechargeable bool
  vues, partages PositiveIntegerField
  publie        bool
  expire_le     DateTimeField null (stories = now+24h)

Méthodes :
  get_auteur()              → User ou None (requête DB)
  est_expire()              → bool
  score_recommandation()    → float (algorithme engagement/âge)
    formule : (likes*3 + comments*2 + vues + partages*4) / age_heures

POUR MISE À JOUR :
  Le score_recommandation() est appelé sur les 100 dernières publications
  pour le mode 'engagement'. Si la charge augmente, mettre ce calcul en
  cache (Redis) ou en colonne DB précalculée.


── Like ─────────────────────────────────────────────────────────────────────
  publication (FK), auteur_id, date
  unique_together(publication, auteur_id)


── Commentaire ──────────────────────────────────────────────────────────────
  publication (FK), auteur_id, contenu (1000c), date
  Ordering : ['date']


── OptionSondage / VoteSondage ──────────────────────────────────────────────
  OptionSondage : publication, texte, votes (dénormalisé pour perf)
  VoteSondage   : option, auteur_id | unique_together(option, auteur_id)


── Groupe ───────────────────────────────────────────────────────────────────
  nom, description, createur_id, avatar, prive, date_creation
  membres : M2M → auth.User via MembreGroupe (through)


── MembreGroupe ─────────────────────────────────────────────────────────────
TABLE DE JONCTION UNIQUEMENT — rôles, pas de messages.
[BUGFIX 0008 : les champs message ont été déplacés sur MessageGroupe]

  groupe (FK Groupe CASCADE), user (FK User CASCADE)
  role : membre|admin|moderateur
  date : DateTimeField auto_add
  unique_together(groupe, user)


── MessageGroupe ────────────────────────────────────────────────────────────
Table         : social_messagegroupe
Ordering      : ['date']

[CHAMPS CORRIGÉS — étaient sur MembreGroupe avant migration 0008]

  groupe        FK Groupe CASCADE related_name='messages'
  auteur_id     PositiveIntegerField
  contenu       TextField blank
  type_msg      choices : texte|vocal|fichier|transfert_argent
  fichier       FileField upload_to='groupes/fichiers/'
  note_vocale   FileField upload_to='groupe_voicenotes/'
  date          DateTimeField auto_add
  modifie       bool
  supprime_pour_tous bool
  supprime_par  M2M → User related_name='msgs_groupe_caches'
  reponse_a     FK → self null related_name='reponses'

POUR MISE À JOUR :
  - Pour filtrer les messages visibles d'un user :
    MessageGroupe.objects.exclude(supprime_pour_tous=True)
                         .exclude(supprime_par=request.user)
  - Le polling AJAX retourne les messages avec pk > last_id


── LectureGroupe ────────────────────────────────────────────────────────────
  message (FK MessageGroupe), user (FK User), date_lu
  unique_together(message, user)
  Accusé de réception groupe : nb lectures vs nb_membres-1 = "tous ont lu"


── TransfertArgentGroupe ────────────────────────────────────────────────────
  message (OneToOne MessageGroupe), montant, emetteur (FK User), date, statut
  statut : en_attente|distribue


═══════════════════════════════════════════════════════════════════════════════
APP : wallet
═══════════════════════════════════════════════════════════════════════════════

── Config (Singleton) ───────────────────────────────────────────────────────
Table : wallet_config  |  PK = 1 toujours  |  Config.get() → get_or_create(pk=1)

Taxes (Decimal) :
  taxe_depot, taxe_retrait, taxe_transfert
  taxe_publication, taxe_like, taxe_commentaire, taxe_abonnement
  taxe_boutique (500), taxe_ecole (500), taxe_groupe (100), taxe_cloud (200)
  taxe_ia_chat (0 = gratuit par défaut)
  taxe_message (0), taxe_appel_init (0), taxe_appel_min (10)
  taxe_erp_analyse (500), taxe_erp_tableur (200), taxe_erp_facture (100)
  taxe_erp_export (50), taxe_bourse (0.5 = % commission)

Paramètres système :
  solde_min_connexion (3 FCFA)      seuil de déconnexion automatique
  abonnement_mensuel (500 FCFA)     prélèvement auto mensuel
  montant_parrainage (10 FCFA)      crédit parrain à chaque filleul
  montant_certification (10000 FCFA) prime certification
  abonnes_min_certification (1000)
  recommandations_min_certification (100)
  remuneration_hebdo (100 FCFA)     rémunération hebdo créateurs actifs
  mois_activite_min (3)
  abonnes_min_monetisation (1000)
  mode_dev (True)                   sandbox
  devise ('FCFA')

Méthodes :
  Config.get()        → instance singleton (get_or_create pk=1)
  Config.taxe_pour(action) → Decimal


── Wallet ───────────────────────────────────────────────────────────────────
Table : wallet_wallet  |  OneToOne → User

  solde    Decimal(14,2) default 0
  actif    bool

Méthodes clés :
  crediter(montant, desc, type_tx)   → Transaction créée + bloc blockchain
  debiter(montant, desc, type_tx)    → bool (False si solde insuffisant)
  appliquer_taxe(action)             → bool (déduit + redistribue 50% admin)
  transferer_vers(destinataire, montant, desc) → (bool, str)
    formule : total_débité = montant + taxe_transfert

ATTENTION : crediter/debiter créent automatiquement une Transaction
            ET ajoutent au _pending_pool blockchain → bloc si >= 5 tx.
            Utiliser des transactions DB atomiques pour les opérations complexes.


── Transaction ──────────────────────────────────────────────────────────────
  wallet (FK), type_tx, montant, description, statut, date
  type_tx : depot|retrait|transfert|taxe|remuneration|achat
  statut  : en_attente|valide|refuse
  Ordering : ['-date']


── Block (Blockchain PoA) ───────────────────────────────────────────────────
  index (unique), transactions (JSONField), previous_hash, hash, timestamp,
  validateur, date_creation

Méthodes statiques/classiques :
  Block.genesis()                   → crée le bloc 0 si inexistant
  Block.ajouter_transaction(dict)   → ajoute au _pending_pool, crée bloc si >=5
  Block.forcer_bloc()               → force la création maintenant
  Block.chaine_valide()             → bool (vérification hash chain)

THREAD SAFETY : _blockchain_lock (threading.Lock) au niveau module.
Le _pending_pool est une liste module-level (attention en multiprocess/gunicorn).
En prod multiprocess : remplacer _pending_pool par Redis ou DB queue.


═══════════════════════════════════════════════════════════════════════════════
APP : ia_chat
═══════════════════════════════════════════════════════════════════════════════

── Conversation ─────────────────────────────────────────────────────────────
  user_id (PositiveIntegerField), titre, modele ('gy-ia-1'), archivee
  date_creation, date_modif (auto)
  Ordering : ['-date_modif']

Méthodes :
  get_user()       → User ou None
  nb_messages()    → int
  dernier_message() → MessageIA ou None


── MessageIA ────────────────────────────────────────────────────────────────
  conversation (FK CASCADE related_name='messages')
  role : user|assistant|system
  contenu, tokens (estimé ~4 chars/token)
  date, fichier, note_vocale    [NOUVEAU — migration 0005]

POUR BRANCHER UNE VRAIE IA :
  Modifier ia_chat/views.py → _ia_repondre(question, historique)
  L'historique est une liste de dicts {'role': ..., 'contenu': ...}

  # Anthropic Claude :
  import anthropic
  client = anthropic.Anthropic(api_key=os.environ['ANTHROPIC_API_KEY'])
  msgs = [{"role": m["role"], "content": m["contenu"]} for m in historique]
  msgs.append({"role": "user", "content": question})
  response = client.messages.create(
      model="claude-opus-4-6",
      max_tokens=1024,
      system="Tu es GY-IA, assistant de la plateforme Gykhamine au Congo-Brazzaville.",
      messages=msgs,
  )
  return response.content[0].text


═══════════════════════════════════════════════════════════════════════════════
APP : boutique
═══════════════════════════════════════════════════════════════════════════════

Boutique (OneToOne User), Produit (FK Boutique), Panier (OneToOne User),
ItemPanier (FK Panier + Produit), Commande, LigneCommande
chatbot_config : JSONField sur Boutique pour réponses auto FAQ.


═══════════════════════════════════════════════════════════════════════════════
APP : ecole
═══════════════════════════════════════════════════════════════════════════════

Ecole (FK User proprietaire), Cours (FK Ecole, type_contenu, fichier, prix),
Inscription (unique_together etudiant+ecole), Progression (etudiant+cours, score)


═══════════════════════════════════════════════════════════════════════════════
APP : bourse
═══════════════════════════════════════════════════════════════════════════════

Actif (code ticker unique, prix_actuel, quantite_dispo)
Cotation (Actif, prix, volume, date)  ← time series des cours
Portefeuille (OneToOne User)
PositionPortefeuille (FK Portefeuille + Actif, quantite, prix_moyen)
Ordre (Actif, user, type: achat|vente, quantite, prix_limite, statut)
AlertePrix (Actif, user, seuil_haut, seuil_bas)
InvestissementGCI (user, description, montant, rendement_attendu, date)

DATA SCIENCE — requêtes utiles :
  # Historique cours pour plot
  Cotation.objects.filter(actif__code='GYB01').order_by('date').values('prix','date','volume')

  # Variation 24h tous actifs
  [a.variation_24h() for a in Actif.objects.filter(actif=True)]


═══════════════════════════════════════════════════════════════════════════════
APP : erp
═══════════════════════════════════════════════════════════════════════════════

Comptabilité : PlanComptable, EntreeComptable, Exercice, Budget
CRM          : Client (prospect|actif|inactif|vip), Contact, Opportunite, Activite
Stock        : ArticleStock, MouvementStock
GRH          : Employe, Conge, FichePaie
Facturation  : Facture (avec LigneFacture), BonCommande
Projets      : Projet, TacheProjet, MembreProjet
Analyseur    : AnalyseDonnees (JSONField pour résultats)
Tableurs     : Tableur (en-têtes JSON, cellules JSON), DocumentRedacteur
Carte visite : CarteVisite (QR + coordonnées)

Tous les modèles ERP ont user (FK User) — isolation totale par utilisateur.


═══════════════════════════════════════════════════════════════════════════════
APP : cloud
═══════════════════════════════════════════════════════════════════════════════

FichierCloud :
  proprietaire (FK User), nom, fichier (FileField upload_to='cloud/'),
  taille (auto-calculé au save), mime_type,
  permission : prive|public|partage
  partage_avec : M2M → User
  taille_lisible() → '2.4 Mo'


═══════════════════════════════════════════════════════════════════════════════
NOTES INTER-APPS ET REQUÊTES DATA SCIENCE
═══════════════════════════════════════════════════════════════════════════════

# Tous les messages d'un groupe avec lectures
from social.models import MessageGroupe, LectureGroupe
msgs = MessageGroupe.objects.filter(
    groupe_id=1
).prefetch_related('lectures', 'supprime_par').select_related('reponse_a')

# Transactions wallet par type sur 30 jours
from wallet.models import Transaction
from django.utils import timezone
import pandas as pd

qs = Transaction.objects.filter(
    date__gte=timezone.now() - timezone.timedelta(days=30)
).values('type_tx', 'montant', 'date', 'wallet__user__username')
df = pd.DataFrame(list(qs))

# Score engagement tous profils
from comptes.models import Profil
scores = [(p.user.username, p.score_engagement()) for p in Profil.objects.select_related('user')]

# Volume bourse par actif
from bourse.models import Cotation
from django.db.models import Sum, Avg
stats = Cotation.objects.values('actif__code').annotate(
    volume_total=Sum('volume'), prix_moyen=Avg('prix')
)
```
