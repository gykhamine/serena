```text
================================================================================
GY PLATFORM — DOCUMENTATION FORMULAIRES, TEMPLATES ET STATIQUES
================================================================================


═══════════════════════════════════════════════════════════════════════════════
FORMULAIRES (Forms)
═══════════════════════════════════════════════════════════════════════════════

── comptes/forms.py ────────────────────────────────────────────────────────

InscriptionForm (UserCreationForm)
  Champs : username, email, password1, password2
  Widgets : classes Bootstrap/GY sur tous les inputs

ConnexionForm (AuthenticationForm)
  Champs : username, password

ProfilForm (ModelForm → Profil)
  Tous les champs sauf : user, db_alias, referral_code, certifie,
                         date_certification, nb_recommandations, qr_code,
                         date_inscription, is_blocked, dernier_prelevement

UserForm (ModelForm → User)
  Champs : first_name, last_name, email

ChangerMdpForm (PasswordChangeForm)

MessageForm (ModelForm → Message)
  Champs : type_msg, contenu, fichier, montant
  NOTE : utilisé dans l'ancienne vue messagerie(). La vue conversation()
         gère l'envoi directement (pas via form) pour plus de contrôle.


── social/forms.py ─────────────────────────────────────────────────────────

PublicationForm (ModelForm → Publication)
  Champs : type_pub, contenu, media, vignette, telechargeable

CommentaireForm (ModelForm → Commentaire)
  Champs : contenu (TextInput)

GroupeForm (ModelForm → Groupe)
  Champs : nom, description, avatar, prive

MessageGroupeForm (ModelForm → MessageGroupe)
  Champs : contenu, fichier, note_vocale
  NOTE : non utilisé directement dans la vue (gestion manuelle POST)
         Conservé pour compatibilité future ou admin inlines.


── wallet/forms.py ─────────────────────────────────────────────────────────
  RechargementForm : montant (Decimal)
  (Les autres formes de paiement sont gérées directement en vue)


── boutique/forms.py ───────────────────────────────────────────────────────
  BoutiqueForm, ProduitForm


── ecole/forms.py ──────────────────────────────────────────────────────────
  EcoleForm, CoursForm


── erp/forms.py ────────────────────────────────────────────────────────────
  Nombreux ModelForms pour chaque entité ERP :
  EntreeComptableForm, ClientForm, FichePayeForm, ArticleStockForm,
  FactureForm, ProjetForm, AnalyseDonneesForm, etc.


═══════════════════════════════════════════════════════════════════════════════
TEMPLATES — ORGANISATION
═══════════════════════════════════════════════════════════════════════════════

TEMPLATE DE BASE GLOBAL
  template/base.html
    → Inclut : Inter (Google Fonts), Bootstrap CSS (CDN), style.css
    → Navigation top (navbar) avec logo, recherche, icônes
    → Bottom navigation mobile (feed, messagerie, groupes, ia, profil)
    → Gestion splash screen (first visit)
    → Block content, block extra_css, block extra_js, block title


── comptes/templates/comptes/ ──────────────────────────────────────────────

  inscription.html        → formulaire inscription
  connexion.html          → formulaire connexion
  profil.html             → mon profil (édition + stats)
  profil_public.html      → profil d'un autre user (abonnement, publications)
  qr_code.html            → affichage QR code profil
  cv_pdf.html             → template pour génération PDF profil

  messagerie_liste.html   [REFAIT] → layout ch-layout sidebar + liste contacts actifs
    - Sidebar : contacts avec ch-item + recherche dynamique AJAX
    - Zone principale : ch-empty (écran de bienvenue)
    - JS : recherche /compte/messages/rechercher/?q=xxx

  conversation.html       [REFAIT] → messagerie 1:1 design unifié
    - Layout : ch-layout avec sidebar contacts + zone messages
    - Bulle : ch-msg.mine / .theirs
    - Saisie : ch-input-area avec vocal + fichier + transfert argent
    - JS polling : /social/messages/poll/<username>/ (8s)
    - AJAX send (texte) / form submit (fichier)

  messagerie.html         [ANCIEN - à terme migrer vers conversation.html]
    → Gardé pour compatibilité URL /compte/messagerie/<username>/

  conv_params.html        → paramètres conversation (bloquer, supprimer)
  admin_dashboard.html    → stats admin (staff only)
  admin_db.html           → gestion bases de données
  recherche_users.html    → recherche utilisateurs
  utilisateurs.html       → liste utilisateurs admin
  historique_appels.html  → historique appels (media_device)
  salle_appel.html        → salle d'appel audio/vidéo
  changer_mdp.html        → changement mot de passe
  supprimer_compte.html   → suppression compte


── social/templates/social/ ────────────────────────────────────────────────

  feed.html               → fil d'actualité (stories + publications + form création)
  recherche.html          → résultats recherche publications + users

  groupes.html            [REFAIT] → grille des groupes (cards style ia_chat)
    - Header glassmorphisme + bouton créer
    - Grid CSS auto-fill 220px
    - groupe-card avec cover, nom, nombre membres, badge privé

  groupe_form.html        → formulaire création groupe
  groupe_detail.html      [REFAIT] → chat groupe design unifié
    - Layout : ch-layout no-sidebar (pas de liste - distinction groupes)
    - Rendu messages par type (texte/vocal/fichier/transfert_argent)
    - Accusé de réception (LectureGroupe count vs membres_count-1)
    - Menu contextuel clic droit (modifier/supprimer/répondre)
    - Modal transfert argent
    - JS polling 4s → /social/groupes/<pk>/?poll=1&last_id=N
    - Note vocale via MediaRecorder API

  groupe_parametres.html  → admin groupe (membres, rôles, bannissement)


── ia_chat/templates/ia_chat/ ──────────────────────────────────────────────

  accueil.html            → page d'accueil IA (hero + suggestions + historique)
    - ia-home, ia-home-hero, ia-suggestions-home, ia-conv-grid

  chat.html               [REFAIT] → conversation IA design unifié
    - Layout : ch-layout avec sidebar conversations (UNIQUE à IA)
    - Sidebar : liste conversations + bouton nouvelle
    - Zone messages : bulles user/assistant + typing indicator
    - Input : textarea + fichier + vocal + send
    - Features : renommage dbl-clic, suggestions, archivage sidebar
    - JS : envoi JSON (texte) ou FormData multipart (fichier/vocal)
    - Réponse IA : renderMarkdown() appliqué aux bulles assistant


── Autres apps (templates standard) ────────────────────────────────────────

  wallet/   : dashboard.html, recharger.html, blockchain.html, admin_config.html
  boutique/ : liste.html, detail.html, ma_boutique.html, panier.html, commandes.html
  ecole/    : liste.html, detail.html, cours.html, form.html, dashboard_apprenant.html
  bourse/   : marche.html, portefeuille.html, actif_detail.html, gci.html
  erp/      : dashboard.html + un template par module (comptabilite, crm, grh, stock...)
  cloud/    : cloud.html
  acceuil/  : article_liste.html, article_detail.html, article_form.html
  media_device/ : dashboard.html


═══════════════════════════════════════════════════════════════════════════════
STATIQUES — static/
═══════════════════════════════════════════════════════════════════════════════

── static/css/style.css ────────────────────────────────────────────────────
  Design system complet GY. Variables :root (couleurs, radius, nav-h, bottom-h).
  Composants : .card, .btn-gold, .btn-glass, .btn-teal, .form-control,
               .badge, .avatar-sm, .avatar-xs, .avatar-wrap,
               .chat-* (ancien système messagerie), .convo-*, .bubble-*
               .ia-* (composants IA chat)
  Layout : .grid-3, .container-fluid, navbar, bottom-nav

IMPORTANT : chat_shared.css REMPLACE les .chat-* pour les 3 modules refaits.
            .chat-*, .convo-*, .bubble-* sont conservés pour rétrocompatibilité
            (messagerie.html ancien). Les supprimer quand messagerie.html est
            totalement migré.


── static/css/chat_shared.css ──────────────────────────────────────────────
[NOUVEAU] CSS unifié pour les 3 modules chat.

Classes principales :
  Layout       : .ch-layout, .ch-layout.no-sidebar, .ch-main, .ch-sidebar
  Sidebar      : .ch-sidebar-header, .ch-sidebar-logo, .ch-sidebar-title,
                 .ch-sidebar-action, .ch-sidebar-search, .ch-list,
                 .ch-section-label, .ch-item, .ch-item-avatar, .ch-item-info,
                 .ch-item-name, .ch-item-preview, .ch-item-meta, .ch-badge,
                 .ch-item-del, .ch-sidebar-footer
  Header       : .ch-header, .ch-header-avatar, .ch-header-info,
                 .ch-header-name, .ch-header-sub, .ch-header-badge,
                 .ch-back, .ch-menu-btn
  Messages     : .ch-messages, .ch-msg, .ch-msg.mine, .ch-msg.theirs,
                 .ch-msg.assistant, .ch-msg-avatar, .ch-msg-body,
                 .ch-msg-author, .ch-msg-reply, .ch-bubble,
                 .ch-bubble.deleted, .ch-bubble.money,
                 .ch-msg-meta, .ch-status, .ch-status.read, .ch-edited,
                 .ch-bubble audio, .ch-bubble-file
  Typing       : .ch-typing, .ch-typing-dots, .ch-dot
  Reply bar    : .ch-reply-bar, .ch-reply-bar.show, .ch-reply-cancel
  Input        : .ch-input-area, .ch-input-wrap, .ch-textarea,
                 .ch-btn-icon, .ch-btn-icon.recording, .ch-send-btn,
                 .ch-input-hint, .ch-media-status, .ch-media-status.show
  Modal        : .ch-modal-overlay, .ch-modal-overlay.show, .ch-modal,
                 .ch-btn-gold, .ch-btn-outline
  Context menu : .ch-ctx, .ch-ctx-item, .ch-ctx-item.danger, .ch-ctx-sep
  Empty state  : .ch-empty, .ch-empty-icon, .ch-suggestions, .ch-suggestion
  Responsive   : @media(max-width:768px) → sidebar cachée / toggle mobile


── static/js/chat_shared.js ────────────────────────────────────────────────
[NOUVEAU] JS partagé pour les 3 modules chat.

Fonctions exportées (global scope) :
  getCsrf()              → lit csrfmiddlewaretoken cookie/input
  nowTime()              → heure locale 'HH:MM'
  renderMarkdown(text)   → gras/italique/code/listes basiques
  setupTextarea(el)      → auto-resize + listener input
  scrollBottom(el)       → el.scrollTop = scrollHeight
  showCtx(e, mid, contenu, estMoi, extraItems) → affiche menu contextuel
  hideCtx()              → cache menu
  ctxItem(icon, label, onclick, danger) → HTML item menu
  onTouchStart/onTouchEnd → long press mobile (500ms → showCtx)
  chReply(mid, contenu)  → affiche barre de réponse
  chCancelReply()        → cache barre de réponse
  chEdit(mid, contenu)   → prompt + fetch modifier
  chDel(mid, pourTous)   → confirm + fetch supprimer
  setupVocal(btn, statusEl, inputEl) → configure MediaRecorder
  setupSidebarToggle(btn, layout) → toggle .sidebar-open
  showTransfert()        → modal-overlay.classList.add('show')
  hideTransfert()        → modal-overlay.classList.remove('show')

Variables globales attendues par certaines fonctions :
  window.CH_EDIT_URL     → '/compte/messages/0/editer/' (Message privé)
  window.CH_DEL_URL      → '/compte/messages/0/supprimer/' (Message privé)
  window.CH_GID          → group pk (Groupe)


── ia_chat/static/ia_chat/css/ia_chat.css ──────────────────────────────────
CSS spécifique IA chat (conservé pour composants home : .ia-home-hero,
.ia-suggestions-home, .ia-conv-grid, .ia-conv-card, .ia-start-btn,
.ia-suggestion-card, etc.)
Peut être progressivement migré dans chat_shared.css.


── ia_chat/static/ia_chat/js/ia_chat.js ────────────────────────────────────
JS spécifique IA accueil (renommage conversation, archivage, suggestions home).
Rechargé dans chat.html mais surchargé par le <script> inline du template.


═══════════════════════════════════════════════════════════════════════════════
COMMENT AJOUTER UN NOUVEAU TEMPLATE CHAT
═══════════════════════════════════════════════════════════════════════════════

1. Étendre base.html
2. Dans extra_css : <link rel="stylesheet" href="/static/css/chat_shared.css">
3. Utiliser .ch-layout (+ .no-sidebar si pas de liste)
4. Respecter les différences structurelles :
   - IA Chat   : .ch-sidebar avec liste conversations
   - Message   : .ch-sidebar avec liste contacts actifs
   - Groupe    : .no-sidebar (pas de liste)
5. Charger chat_shared.js avant le <script> inline
6. Dans le script inline : appeler setupTextarea(), setupVocal(),
   setupSidebarToggle(), scrollBottom()
7. Configurer window.CH_EDIT_URL et window.CH_DEL_URL si message privé


═══════════════════════════════════════════════════════════════════════════════
TEMPLATE TAGS / FILTRES UTILISÉS
═══════════════════════════════════════════════════════════════════════════════

Django built-in :
  |date:"H:i"          → heure format 24h
  |date:"d/m/Y H:i"   → date complète
  |truncatechars:N     → tronquer
  |linebreaks          → \n → <br> + <p>
  |escapejs            → échapper pour JS string
  |default_if_none:0  → valeur par défaut
  |divisibleby:7|yesno:"x,y"  → couleur auteur dans groupe
  |pluralize           → singulier/pluriel
  |first               → premier char (initiale avatar)
  |upper, |lower, |slice

App spécifique (erp) : erp/templatetags/erp_tags.py
```
