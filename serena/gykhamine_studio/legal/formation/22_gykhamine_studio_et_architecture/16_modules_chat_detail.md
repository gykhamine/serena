```text
================================================================================
GY PLATFORM — DOCUMENTATION MODULES CHAT (Refactoring avril 2026)
================================================================================
Concerne : social/groupe_detail, comptes/conversation, ia_chat/chat
================================================================================


═══════════════════════════════════════════════════════════════════════════════
PHILOSOPHIE DU REFACTORING
═══════════════════════════════════════════════════════════════════════════════

AVANT : 3 interfaces différentes, incohérentes, bugs dans Groupe.
APRÈS : Design system unifié (chat_shared.css + chat_shared.js)
        avec des différences intentionnelles selon le contexte.

Interface dominante   → ia_chat (glassmorphisme, layout professionnel)
Implémentation référence → groupe (le plus complet fonctionnellement)
Supprimé              → Daphne / Channels (Django pur, polling Ajax)


═══════════════════════════════════════════════════════════════════════════════
DIFFÉRENCES INTENTIONNELLES ENTRE LES 3 MODULES
═══════════════════════════════════════════════════════════════════════════════

                    IA CHAT         MESSAGE (1:1)    GROUPE
─────────────────── ─────────────── ──────────────── ─────────────────────
Sidebar gauche      ✅ liste convs  ✅ liste contacts  ❌ (pas de liste)
Layout class        ch-layout       ch-layout          ch-layout no-sidebar
Polling Ajax        ❌ (sync)       ✅ 8s reload       ✅ 4s append
Note vocale         ✅              ✅                  ✅
Fichier joint       ✅              ✅                  ✅
Transfert argent    ❌              ✅                  ✅
Répondre (quote)    ❌              ✅                  ✅
Modifier message    ❌              ✅                  ✅
Supprimer message   ❌              ✅ (pour moi/tous)  ✅ (pour moi/tous)
Accusé réception    ❌ (ia)         ✅ (✓ ✓✓ bleu)     ✅ (count lectures)
Nom auteur visible  ❌ (juste moi/ia) ❌ (1:1 évident)  ✅ (si pas moi)
Menu contextuel     ❌              ✅ (clic droit)     ✅ (clic droit)
Typing indicator    ✅ (simulé)     ❌                  ✅ (polling)
Renommer titre      ✅ (dbl-clic)   ❌                  ❌


═══════════════════════════════════════════════════════════════════════════════
MODULE GROUPE — FLUX COMPLET
═══════════════════════════════════════════════════════════════════════════════

ENVOI D'UN MESSAGE :
  1. User remplit textarea + éventuellement fichier/vocal
  2. form#ch-form submit (POST /social/groupes/<pk>/)
  3. Vue groupe_detail() côté POST :
     - Détermine type_msg (vocal si note_vocale, fichier si fichier, texte sinon)
     - MessageGroupe.objects.create(groupe, auteur_id, contenu, type_msg, fichier, note_vocale, reponse_a)
     - LectureGroupe.get_or_create(message, user=request.user)  → expéditeur marque comme lu
     - redirect('groupe-detail', pk=pk)

RÉCEPTION (POLLING) :
  1. setInterval 4s → fetch GET /social/groupes/<pk>/?poll=1&last_id=N
     avec header X-Requested-With: XMLHttpRequest
  2. Vue groupe_detail() détecte AJAX poll :
     - Filtre messages pk > last_id, exclude supprimés
     - LectureGroupe.get_or_create pour chaque → accusé auto
     - Retourne JsonResponse({messages: [dict]})
  3. JS appendMsg(m) :
     - Crée .ch-msg mine/theirs selon m.est_moi
     - Rendu selon m.type_msg (audio, fichier-link, texte)
     - Ajoute dans #ch-msgs, scroll bottom
     - Met à jour lastMsgId

MENU CONTEXTUEL :
  - oncontextmenu → showCtx(event, mid, contenu, estMoi)
  - Items : Répondre, Modifier (si estMoi), Supprimer pour tous (si estMoi), Masquer
  - Modifier → prompt() + fetch POST /social/groupes/<gid>/messages/<mid>/modifier/
  - Supprimer → confirm() + fetch POST /social/groupes/<gid>/messages/<mid>/supprimer/
  - Répondre → chReply(mid, contenu) → affiche ch-reply-bar, set reponse_a input

ACCUSÉ DE RÉCEPTION :
  Template Django (rendu initial) :
    {% with nb=m.lectures.count %}
      {% if nb == 0 %}✓{% elif nb < membres_count|add:"-1" %}✓✓{% else %}✓✓ (bleu){% endif %}
    {% endwith %}
  Polling : les nouvelles lectures du destinataire mettent à jour côté
            serveur (LectureGroupe) mais pas rafraîchissement côté expéditeur
            sauf au prochain rechargement de page.

NOTE VOCALE :
  Côté client :
    MediaRecorder API → blob audio/ogg
    Blob → File → DataTransfer → input[name="note_vocale"].files
  Côté serveur :
    Vue POST → request.FILES.get('note_vocale')
    → MessageGroupe.note_vocale = FileField → sauvegardé dans groupe_voicenotes/
  Rendu template :
    {% if m.type_msg == 'vocal' and m.note_vocale %}
      <audio controls src="{{ m.note_vocale.url }}"></audio>
    {% endif %}

TRANSFERT ARGENT :
  1. Clic 💸 → showTransfert() → modal visible
  2. User entre montant → envoyerTransfert()
  3. fetch POST /social/groupes/<gid>/transfert/
  4. Vue transfert_argent_groupe() :
     - _payer_wallet(user, 'groupe', montant)
     - Wallet.crediter(part) pour chaque membre
     - MessageGroupe type='transfert_argent' + TransfertArgentGroupe
  5. JsonResponse({ok, contenu}) → location.reload()


═══════════════════════════════════════════════════════════════════════════════
MODULE MESSAGE 1:1 — FLUX COMPLET
═══════════════════════════════════════════════════════════════════════════════

LISTE CONTACTS (messagerie_liste.html) :
  - Sidebar affiche les users ayant échangé des messages
  - Requête : Message.filter(Q(expediteur|destinataire=user))
              → extract ids → User.filter(pk__in=ids)
  - Recherche dynamique : GET /compte/messages/rechercher/?q=xxx
    → JsonResponse({resultats: [{username, nom, avatar}]})
  - Clic item → redirect /compte/messages/<username>/

CONVERSATION (conversation.html) :
  - Load : Message.filter(...).exclude(supprime_pour_tous=True).order_by('date')
           marquer_recu() + marquer_lu() sur les messages du destinataire
  - Sidebar : utilisateur actif en ch-item.active + recherche

ENVOI (texte AJAX) :
  1. Enter ou clic ➤ → envoyerMessage() JS
  2. Si pas de fichier : FormData + fetch AJAX
  3. Bulle locale immédiate (appendBulleLocale) + champ vidé
  4. POST /compte/messages/<username>/envoyer/ → services.envoyer_message()
  5. statut_envoi='envoye' (✓)

ENVOI (fichier/vocal) :
  1. Fichier sélectionné → form submit normal (pas AJAX)
  2. Vue envoyer_msg() : type_msg=audio si audio sinon fichier
  3. redirect conversation

STATUTS ACCUSÉS :
  envoye → ✓ (gris)
  recu   → ✓✓ (gris)
  lu     → ✓✓ (bleu, #53bdeb)
  Mis à jour : marquer_recu() au chargement de la vue par le destinataire
               marquer_lu() immédiatement après

POLLING :
  setInterval 8s → /social/messages/poll/<username>/?last_id=N
  → count messages reçus récents → si count > 0 → location.reload()
  Stratégie simple (reload entier) adaptée à la fréquence faible.


═══════════════════════════════════════════════════════════════════════════════
MODULE IA CHAT — FLUX COMPLET
═══════════════════════════════════════════════════════════════════════════════

ARCHITECTURE CONVERSATION :
  Conversation (titre, user_id, archivee)
    └── MessageIA[] (role: user|assistant, contenu, fichier?, note_vocale?)

ENVOI TEXTE :
  1. Enter ou clic ➤ → click handler #ia-send-btn
  2. Bulle user locale + typing indicator (setTimeout 200ms)
  3. Simuler "réflexion" (600-1400ms aléatoire)
  4. fetch POST /ia/conv/<id>/send/ avec JSON {message: "..."}
  5. Vue ia_envoyer() :
     - Taxe wallet (cfg.taxe_ia_chat, 0 par défaut)
     - MessageIA.create(role='user', contenu, tokens)
     - Titre auto si premier message
     - _ia_repondre(question, historique[:20])
     - MessageIA.create(role='assistant', contenu, tokens)
  6. JsonResponse({ok, reponse, conv_titre, date, fichier_url, vocal_url})
  7. addBulleIA('assistant', reponse) + typing removed

ENVOI FICHIER/VOCAL :
  1. Fichier sélectionné (onIaFichierChange) → attachFile variable JS
  2. Note vocale : recorder.onstop → vocalFile variable JS
  3. Clic ➤ : si vocalFile ou attachFile → FormData (multipart)
  4. Vue ia_envoyer() détecte multipart :
     request.FILES.get('fichier') | request.FILES.get('note_vocale')
  5. MessageIA.create(role='user', fichier=..., note_vocale=...)
  6. Répond "🎤 [Note vocale]" ou "📎 [Fichier joint]" comme question

SIDEBAR CONVERSATIONS :
  - Active : ch-item.active (conversation courante)
  - Récentes : 15 conversations triées -date_modif
  - Archiver : [data-archive-url] → fetch POST ia-archiver → remove .ch-item
  - Renommer : dblclick sur .ch-header-name → contentEditable → blur → fetch ia-renommer

RENDERMARKDOWN() :
  Appliqué sur les bulles assistant :
  **gras** → <strong>, *italique* → <em>, `code` → <code>
  listes numérotées, \n\n → </p><p>, \n → <br>


═══════════════════════════════════════════════════════════════════════════════
FICHIERS MODIFIÉS (résumé refactoring)
═══════════════════════════════════════════════════════════════════════════════

NOUVEAUX :
  static/css/chat_shared.css                    CSS unifié 3 modules
  static/js/chat_shared.js                      JS partagé 3 modules
  social/migrations/0008_fix_messagegroupe.py   Bugfix model
  ia_chat/migrations/0005_messageia_media.py    Ajout fichier+vocal MessageIA

RÉÉCRITS :
  social/models.py                              Fix MembreGroupe/MessageGroupe
  social/views.py                               Vue groupe_detail + poll AJAX
  social/forms.py                               MessageGroupeForm mis à jour
  ia_chat/models.py                             Ajout fichier+note_vocale
  ia_chat/views.py                              Support multipart + fichier+vocal
  social/templates/social/groupe_detail.html    Design unifié (no-sidebar)
  social/templates/social/groupes.html          Cards glassmorphisme
  comptes/templates/comptes/messagerie_liste.html Sidebar + liste contacts
  comptes/templates/comptes/conversation.html   Design unifié (avec sidebar)
  ia_chat/templates/ia_chat/chat.html           Design unifié + vocal + fichier
  ia_chat/templates/ia_chat/accueil.html        Rafraîchi

NON MODIFIÉS (conservés as-is) :
  comptes/views.py                              Vues messagerie inchangées
  comptes/models.py                             Message inchangé
  comptes/urls.py                               URLs inchangées
  gy/settings.py                                Settings inchangés
  template/base.html                            Template base inchangé
  static/css/style.css                          Design system inchangé


═══════════════════════════════════════════════════════════════════════════════
DÉPENDANCES FRONT (CDN dans base.html)
═══════════════════════════════════════════════════════════════════════════════

  Bootstrap CSS (classes utilitaires)
  Google Fonts : Inter, Space Mono
  MediaRecorder API (navigateur natif, pas de lib externe)
  fetch API (navigateur natif)

Pas de jQuery, pas de React, pas de Vue.
JavaScript vanilla + CSS custom.
```
