```text
================================================================================
GY PLATFORM — MIGRATIONS ET GUIDE DE MISE À JOUR
================================================================================
Section critique pour éviter la perte de données lors des évolutions.
================================================================================


═══════════════════════════════════════════════════════════════════════════════
HISTORIQUE DES MIGRATIONS CLÉS
═══════════════════════════════════════════════════════════════════════════════

── social/ ─────────────────────────────────────────────────────────────────

0001_initial
  → Crée : Publication, Like, Commentaire, OptionSondage, VoteSondage,
            Groupe, MembreGroupe, MessageGroupe
  MessageGroupe initial : groupe, auteur_id, contenu, fichier, date seulement.

0002_rename_*
  → Renomme des index (maintenance)

0003_groupe_invite_link_membregroupe_muet_and_more
  → Ajout : Groupe.invite_link, MembreGroupe.muet

0004_remove_groupe_invite_link_*
  → Suppression : invite_link, muet (annulé)

0005_groupe_invite_link_*
  → Ré-ajout : invite_link, muet (re-ajouté)

0006_remove_groupe_invite_link_*
  → Suppression définitive : invite_link, muet

0007_membregroupe_modifie_membregroupe_note_vocale_and_more
  → ERREUR ARCHITECTURALE : ajoute modifie, note_vocale, reponse_a,
    supprime_par, supprime_pour_tous, type_msg sur MembreGroupe.
  → Crée aussi : LectureGroupe, TransfertArgentGroupe.
  → CORRIGÉ par 0008.

0008_fix_messagegroupe    [NOUVEAU - refactoring avril 2026]
  → BUGFIX CRITIQUE : déplace les 6 champs sur MessageGroupe
  → Ajoute sur MessageGroupe : type_msg, note_vocale, modifie,
    supprime_pour_tous, supprime_par (M2M), reponse_a (FK self)
  → Supprime de MembreGroupe : les 6 mêmes champs


── ia_chat/ ─────────────────────────────────────────────────────────────────

0001_initial   → Conversation, MessageIA (base)
0002           → alter MessageIA.tokens
0003           → AddField MessageIA.fichier + note_vocale
0004           → RemoveField MessageIA.fichier + note_vocale + facture
               (régression — champs supprimés)
0005_messageia_media   [NOUVEAU]
  → Ré-ajoute : MessageIA.fichier, MessageIA.note_vocale
  → Nécessaire pour support vocal+fichier dans IA Chat


── comptes/ ─────────────────────────────────────────────────────────────────

0001 → User/Profil/Message/Abonnement initiaux
0004 → Message : reponse_a, statut_envoi et plus
0005 → Remove (rollback)
0006 → Remise en place champs Message WhatsApp
0007 → BlockContact
0008 → alter BlockContact (ID BigAuto)
0009 → alter unique_together BlockContact
0010 → Extension Profil + Message (edite, supprime_par_moi, etc.)
0011 → BlockContact + Recommandation
0012 → Message.date_lecture + note_vocale + supprime_par_moi

NOTE : Les migrations comptes/ contiennent des aller-retours (ajout/remove).
En cas de problème avec migrate, vérifier avec :
  python manage.py showmigrations comptes
  python manage.py sqlmigrate comptes 0012


═══════════════════════════════════════════════════════════════════════════════
PROCÉDURE DE MISE À JOUR — CHECKLIST
═══════════════════════════════════════════════════════════════════════════════

AVANT toute modification :
  □ Sauvegarder la DB : cp gy.db gy.db.backup_$(date +%Y%m%d)
  □ Git commit de l'état actuel
  □ Tester en dev (python manage.py check)

AJOUT D'UN CHAMP SUR UN MODÈLE EXISTANT :
  1. Modifier le modèle (models.py) avec blank=True, null=True ou default=
  2. python manage.py makemigrations <app>
  3. Vérifier la migration générée (inspecter le SQL si doute)
  4. python manage.py migrate
  5. Si le champ est utilisé en template ou vue : adapter
  6. Si le champ est en admin : adapter list_display/fieldsets

AJOUT D'UN NOUVEAU MODÈLE :
  1. Créer dans models.py
  2. makemigrations + migrate
  3. Enregistrer dans admin.py (@admin.register)
  4. Créer les vues et URLs si nécessaire

MODIFICATION D'UN CHOICES :
  → Ne JAMAIS changer une valeur existante de choices (données existantes cassées)
  → Seulement AJOUTER de nouvelles valeurs en fin de liste
  → Si renommage nécessaire : migration data avec RunPython pour convertir

RENOMMAGE D'UN CHAMP :
  → Django crée une migration RemoveField + AddField (perte de données!)
  → Utiliser RenameField(model_name, old_name, new_name) manuellement dans la migration

SUPPRESSION D'UN CHAMP :
  → migrations.RemoveField → données perdues en prod sans backup
  → Préférer nullable + déprecation progressive

AJOUT D'UN INDEX :
  migrations.AddIndex(model_name='...',
      index=models.Index(fields=['champ'], name='app_model_champ_idx'))


═══════════════════════════════════════════════════════════════════════════════
AJOUTER UN MODULE COMPLET (nouvelle app Django)
═══════════════════════════════════════════════════════════════════════════════

  1. python manage.py startapp mon_module
  2. Ajouter 'mon_module' dans INSTALLED_APPS (settings.py)
  3. Créer models.py, views.py, urls.py, admin.py, forms.py, apps.py
  4. Inclure dans gy/urls.py : path('mon_module/', include('mon_module.urls'))
  5. Créer templates/mon_module/ avec vos templates
  6. python manage.py makemigrations mon_module
  7. python manage.py migrate
  8. Ajouter dans la navigation (template/base.html si nécessaire)


═══════════════════════════════════════════════════════════════════════════════
INTÉGRER UNE VRAIE IA DANS ia_chat
═══════════════════════════════════════════════════════════════════════════════

Fichier : ia_chat/views.py → fonction _ia_repondre(question, historique)

Option 1 — Anthropic Claude :
  pip install anthropic
  export ANTHROPIC_API_KEY=sk-ant-xxx

  import anthropic, os

  def _ia_repondre(question, historique):
      client = anthropic.Anthropic(api_key=os.environ['ANTHROPIC_API_KEY'])
      msgs = [{"role": m["role"], "content": m["contenu"]}
              for m in historique if m["role"] in ("user", "assistant")]
      msgs.append({"role": "user", "content": question})
      response = client.messages.create(
          model="claude-opus-4-6",
          max_tokens=1024,
          system="Tu es GY-IA, assistant de la plateforme Gykhamine, Congo-Brazzaville.",
          messages=msgs,
      )
      return response.content[0].text

Option 2 — OpenAI :
  pip install openai
  import openai, os

  def _ia_repondre(question, historique):
      client = openai.OpenAI(api_key=os.environ['OPENAI_API_KEY'])
      msgs = [{"role": m["role"], "content": m["contenu"]} for m in historique]
      msgs.append({"role": "user", "content": question})
      response = client.chat.completions.create(
          model="gpt-4o-mini", messages=msgs, max_tokens=1024
      )
      return response.choices[0].message.content

Option 3 — Ollama (IA locale, gratuit) :
  pip install requests
  # Installer Ollama sur le serveur : ollama pull llama3

  import requests

  def _ia_repondre(question, historique):
      payload = {"model": "llama3", "prompt": question, "stream": False}
      r = requests.post("http://localhost:11434/api/generate", json=payload, timeout=60)
      return r.json()["response"]

Option streaming (avancé) :
  → Modifier ia_envoyer() pour retourner StreamingHttpResponse
  → Côté client : EventSource ou fetch avec ReadableStream
  → Nécessite gunicorn avec --worker-class gevent ou uvicorn


═══════════════════════════════════════════════════════════════════════════════
PASSER AUX WEBSOCKETS (temps réel vrai)
═══════════════════════════════════════════════════════════════════════════════

1. pip install channels daphne

2. settings.py :
   INSTALLED_APPS += ['channels', 'daphne']
   CHANNEL_LAYERS = {
       'default': {
           'BACKEND': 'channels.layers.InMemoryChannelLayer',
           # En prod avec Redis :
           # 'BACKEND': 'channels_redis.core.RedisChannelLayer',
           # 'CONFIG': {'hosts': [('127.0.0.1', 6379)]},
       }
   }
   ASGI_APPLICATION = 'gy.asgi.application'

3. gy/asgi.py :
   from channels.routing import ProtocolTypeRouter, URLRouter
   from channels.auth import AuthMiddlewareStack
   from django.urls import path
   from social import consumers

   application = ProtocolTypeRouter({
       'http': get_asgi_application(),
       'websocket': AuthMiddlewareStack(
           URLRouter([
               path('ws/groupe/<int:gid>/', consumers.GroupeConsumer.as_asgi()),
               path('ws/messages/<str:username>/', consumers.MessageConsumer.as_asgi()),
           ])
       ),
   })

4. social/consumers.py :
   from channels.generic.websocket import AsyncWebsocketConsumer
   import json

   class GroupeConsumer(AsyncWebsocketConsumer):
       async def connect(self):
           self.group_name = f'groupe_{self.scope["url_route"]["kwargs"]["gid"]}'
           await self.channel_layer.group_add(self.group_name, self.channel_name)
           await self.accept()

       async def disconnect(self, close_code):
           await self.channel_layer.group_discard(self.group_name, self.channel_name)

       async def receive(self, text_data):
           data = json.loads(text_data)
           await self.channel_layer.group_send(self.group_name, {
               'type': 'chat_message', 'message': data
           })

       async def chat_message(self, event):
           await self.send(text_data=json.dumps(event['message']))

5. Côté client (JS) : remplacer setInterval par :
   const ws = new WebSocket(`wss://${location.host}/ws/groupe/${GID}/`);
   ws.onmessage = (e) => appendMsg(JSON.parse(e.data));


═══════════════════════════════════════════════════════════════════════════════
DATA SCIENCE — REQUÊTES ET EXPORT
═══════════════════════════════════════════════════════════════════════════════

# Shell Django
python manage.py shell

# Import pandas depuis Django ORM
import pandas as pd
from django.utils import timezone
from wallet.models import Transaction, Wallet
from social.models import Publication, MessageGroupe
from comptes.models import Message, Profil
from bourse.models import Cotation, Actif

# ── Analyse transactions (30 jours) ──────────────────────────────────────────
qs = Transaction.objects.filter(
    date__gte=timezone.now() - timezone.timedelta(days=30)
).values('type_tx', 'montant', 'date', 'wallet__user__username', 'statut')

df_tx = pd.DataFrame(list(qs))
df_tx['montant'] = pd.to_numeric(df_tx['montant'])
df_tx['date'] = pd.to_datetime(df_tx['date'])

# Volume par type de transaction
print(df_tx.groupby('type_tx')['montant'].agg(['sum','count','mean']))

# ── Analyse messages groupe ───────────────────────────────────────────────────
qs_msgs = MessageGroupe.objects.values(
    'groupe__nom', 'auteur_id', 'type_msg', 'date', 'modifie'
)
df_msgs = pd.DataFrame(list(qs_msgs))
df_msgs['date'] = pd.to_datetime(df_msgs['date'])
df_msgs['heure'] = df_msgs['date'].dt.hour

# Distribution par heure
print(df_msgs.groupby('heure').size())

# ── Distribution des soldes wallet ───────────────────────────────────────────
wallets = pd.DataFrame(list(Wallet.objects.values('solde', 'user__username')))
wallets['solde'] = pd.to_numeric(wallets['solde'])
print(wallets['solde'].describe())
print(wallets[wallets['solde'] > 0]['solde'].quantile([0.25, 0.5, 0.75, 0.9, 0.99]))

# ── Time series cours bourse ─────────────────────────────────────────────────
cotations = pd.DataFrame(list(
    Cotation.objects.filter(actif__code='GYB01')
    .order_by('date').values('prix', 'volume', 'date')
))
cotations['date'] = pd.to_datetime(cotations['date'])
cotations.set_index('date', inplace=True)
# OHLCV par heure
ohlcv = cotations['prix'].resample('1H').ohlc()
print(ohlcv.tail(24))

# ── Score engagement top profils ─────────────────────────────────────────────
from comptes.models import Profil
scores = pd.DataFrame([
    {'username': p.user.username, 'score': p.score_engagement(),
     'abonnes': p.nb_abonnes(), 'certifie': p.certifie}
    for p in Profil.objects.select_related('user')
])
top = scores.sort_values('score', ascending=False).head(20)
print(top.to_string())

# ── Export CSV ───────────────────────────────────────────────────────────────
df_tx.to_csv('transactions_30j.csv', index=False)
cotations.to_csv('cotations_GYB01.csv')

# ── Vérification intégrité blockchain ────────────────────────────────────────
from wallet.models import Block
print("Chaîne valide :", Block.chaine_valide())
print("Nombre de blocs :", Block.objects.count())
df_blocks = pd.DataFrame(list(Block.objects.values('index','timestamp','validateur')))
print(df_blocks.describe())
```
