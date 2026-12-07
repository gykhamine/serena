```text
================================================================================
GY PLATFORM — DOCUMENTATION VUES (Views)
================================================================================
Convention : @login_required sur toutes les vues sensibles.
             Réponses : render() pour HTML, JsonResponse() pour AJAX.
             @require_POST sur toutes les mutations d'état.
================================================================================


═══════════════════════════════════════════════════════════════════════════════
APP : comptes — comptes/views.py
═══════════════════════════════════════════════════════════════════════════════

AUTHENTIFICATION
  inscription(request)
    GET  → render inscription.html + InscriptionForm
    POST → création User + Profil (via signal) + Wallet (via signal)
           Parrainage via GET param ?ref=CODE → services.crediter_parrain()

  connexion(request)
    POST → authenticate() + login() → redirect '/'

  deconnexion(request)
    POST → logout() → redirect connexion

PROFIL
  mon_profil(request)
    GET  → render profil.html (ProfilForm + UserForm)
    POST → save profil + user → redirect

  profil_public(request, username)
    → render profil_public.html (autre user, abonnements, publications)

  toggle_abonnement(request, user_id)   @require_POST
    → get_or_create Abonnement / delete si existe → JsonResponse

  abonner(request, username)            @require_POST
    → idem toggle

  recommander_user(request, username)   @require_POST
    → Recommandation.objects.get_or_create()
    → déclenche verifier_certification() via signal save()

  mon_qr_code(request)
    → génère QR code si absent → render qr_code.html

  generer_cv_pdf(request)
    → génère PDF profil via ReportLab → HttpResponse PDF

MESSAGERIE PRIVÉE
  messagerie(request, username=None)
    Sans username : liste contacts (via Message filter Q expediteur|destinataire)
                  → render messagerie_liste.html
    Avec username : historique conversation
                  → render messagerie.html (ancien template, à terme désactiver)

  conversation(request, username)       [VUE PRINCIPALE MESSAGERIE]
    → charge messages (exclude supprime_pour_tous)
    → marque recu + lu à l'ouverture
    → render conversation.html (design unifié ch-layout)

  envoyer_msg(request, username)        @require_POST
    → services.envoyer_message() (vérifie blocages + taxe)
    → détecte type : texte / audio / fichier
    → redirect conversation

  editer_message(request, msg_id)       @require_POST
    → vérifie expediteur=request.user
    → msg.editer_contenu(nouveau) → JsonResponse

  supprimer_message(request, msg_id)    @require_POST
    → msg.supprimer_doux(pour_tous) → JsonResponse

  marquer_lu_ajax(request, msg_id)      @require_POST
    → vérifie destinataire=request.user → msg.marquer_lu()

  rechercher_contacts_ajax(request)
    GET ?q=xxx → User Q(username|first_name|last_name) → JsonResponse({resultats})

  conv_params(request, username)
    GET  → render conv_params.html
    POST actions : bloquer|debloquer|supprimer_conv|effacer_messages|effacer_contenu

  bloquer_user / debloquer_user
    @require_POST → BlockContact create/delete → redirect

ADMIN DASHBOARD (staff seulement)
  admin_dashboard(request)
    → stats globales (users, messages, transactions 24h, wallets)
    → render admin_dashboard.html


═══════════════════════════════════════════════════════════════════════════════
APP : social — social/views.py
═══════════════════════════════════════════════════════════════════════════════

FEED
  feed(request)
    → Publications filtrées (pas stories, pas expirées)
    → Posts admin prioritaires (< 10 min)
    → Modes recommandation : engagement (score) | lineaire | aleatoire
    → Liked_ids pour coloration instantanée des likes
    → render feed.html

  creer_publication(request)      @require_POST
    → taxe publication via _payer_wallet()
    → gestion stories (expire_le = now+24h)
    → gestion options sondage (option_1..4 en POST)

  liker(request, pub_id)          @require_POST
    → get_or_create Like / delete → JsonResponse({liked, nb})

  commenter(request, pub_id)      @require_POST
    → CommentaireForm → save → JsonResponse({ok, auteur, contenu, date})

  voter_sondage(request, option_id)  @require_POST
    → VoteSondage create si pas déjà voté → JsonResponse({resultats})
    → resultats : dict {option_pk: {texte, votes, pct}}

  rechercher(request)
    GET ?q=xxx → Publication + User icontains → render recherche.html

  demarrer_discussion(request, pub_id)
    → récupère auteur publication → redirect conversation

GROUPES
  groupes(request)
    → Groupe.objects.filter(membres=request.user) → render groupes.html

  creer_groupe(request)
    → taxe groupe → GroupeForm → save + MembreGroupe admin → redirect

  groupe_detail(request, pk)                              [VUE CENTRALE GROUPE]
    GET normal :
      → vérifie membership
      → messages (exclude supprime_pour_tous + supprime_par=user)[:100]
      → marque tous lus (LectureGroupe.get_or_create)
      → render groupe_detail.html

    POST (envoi message) :
      → détecte type : vocal (note_vocale) / fichier / texte
      → MessageGroupe.objects.create(...)
      → LectureGroupe pour l'expéditeur
      → redirect

    GET + X-Requested-With: XMLHttpRequest + ?poll=1&last_id=N :
      → [POLLING AJAX] messages pk > last_id
      → pour chaque : LectureGroupe.get_or_create
      → JsonResponse({messages: [dict...]})
      → dict : id, auteur_id, auteur_nom, contenu, type_msg,
               fichier_url, vocal_url, date, est_moi, reponse

  editer_message_groupe(request, gid, mid)     @require_POST
    → vérifie auteur_id=request.user.pk
    → modifie contenu + modifie=True → JsonResponse

  supprimer_message_groupe(request, gid, mid)  @require_POST
    → pour_tous : vérifie auteur, supprime_pour_tous=True + vide contenu
    → pour moi : supprime_par.add(request.user) → JsonResponse

  marquer_lu_groupe(request, gid, mid)         @require_POST
    → LectureGroupe.get_or_create → JsonResponse

  transfert_argent_groupe(request, gid)        @require_POST
    → vérifie membership
    → _payer_wallet(montant)
    → distribue part égale aux membres via Wallet.crediter()
    → MessageGroupe type=transfert_argent + TransfertArgentGroupe
    → JsonResponse({ok, contenu})

  groupe_parametres(request, pk)
    → vérifie est_admin
    POST actions : bannir | nommer_admin | restreindre | ajouter
    POST update  : nom, description, avatar groupe
    → render groupe_parametres.html

HELPERS INTERNES
  _payer_wallet(user, action, montant=None)
    → Config.get() → taxe_map[action]
    → Wallet.debiter() → (bool, str_erreur)
    → Silencieux si wallet app absent (try/except)

  messagerie_poll(request, username)
    → Message.filter(expediteur=autre, destinataire=user, pk__gt=last_id).count()
    → JsonResponse({count})


═══════════════════════════════════════════════════════════════════════════════
APP : ia_chat — ia_chat/views.py
═══════════════════════════════════════════════════════════════════════════════

  ia_accueil(request)
    → Conversation.filter(user_id, archivee=False)[:20]
    → render accueil.html

  ia_nouvelle_conversation(request)
    → Conversation.objects.create()
    → si GET ?q=xxx → redirect avec q
    → redirect ia-chat

  ia_chat(request, conv_id)
    → vérifie user_id=request.user.pk
    → messages.order_by('date'), autres_convs[:15]
    → render chat.html

  ia_envoyer(request, conv_id)             @require_POST
    → supporte JSON (texte pur) ET multipart (fichier + vocal)
    → taxe wallet (cfg.taxe_ia_chat)
    → MessageIA user créé (avec fichier/note_vocale)
    → titre auto (premier message)
    → historique[:20] pour contexte IA
    → _ia_repondre(question, historique)
    → MessageIA assistant créé
    → JsonResponse({ok, reponse, conv_titre, msg_id, date,
                   fichier_url, vocal_url})

  ia_archiver(request, conv_id)            @require_POST
    → Conversation.update(archivee=True) → JsonResponse

  ia_renommer(request, conv_id)            @require_POST
    → body JSON {titre} → Conversation.update(titre) → JsonResponse

_ia_repondre(question, historique)   [POINT D'INTÉGRATION API IA]
  → Actuellement : réponses statiques (démo)
  → À remplacer par : Anthropic/OpenAI/Ollama
  → L'historique est une liste de dicts {role, contenu}


═══════════════════════════════════════════════════════════════════════════════
APP : wallet — wallet/views.py (aperçu)
═══════════════════════════════════════════════════════════════════════════════

  wallet(request)         → dashboard : solde, transactions récentes
  recharger(request)      → formulaire rechargement (en mode dev : simulation)
  blockchain(request)     → liste des blocs + chaine_valide()
  admin_config(request)   → config singleton (staff only)


═══════════════════════════════════════════════════════════════════════════════
PATTERNS RÉCURRENTS POUR MISE À JOUR
═══════════════════════════════════════════════════════════════════════════════

1. AJOUTER UNE ACTION GROUPE
   → Ajouter URL dans social/urls.py
   → Créer view @login_required @require_POST dans social/views.py
   → Ajouter bouton dans groupe_detail.html (ctxItem dans ch-ctx ou bouton dédié)

2. AJOUTER UN TYPE DE MESSAGE
   → Étendre TYPE_MSG dans social/models.py + migration
   → Ajouter cas dans groupe_detail (view POST) pour détecter le type
   → Ajouter rendu dans groupe_detail.html ({% if m.type_msg == 'xxx' %})
   → Ajouter dans appendMsg() JavaScript (polling)

3. AJOUTER UN ENDPOINT AJAX
   → Pattern standard :
     @login_required
     @require_POST
     def ma_vue(request, pk):
         obj = get_object_or_404(MonModel, pk=pk)
         # ... logique ...
         return JsonResponse({'ok': True, 'data': ...})

4. ENDPOINT POLL PERSONNALISÉ
   → Utiliser X-Requested-With: XMLHttpRequest comme discriminant
   → Retourner JsonResponse, render() sinon
   → Exemple : groupe_detail() détecte le poll via request.headers.get(...)
```
