# 📘 GY Platform — Documentation de développement

> Version 16 · Django · FCFA · Congo-Brazzaville  
> Référence complète pour ajouter ou modifier des modules.

---

## Table des matières

1. [Architecture du projet](#1-architecture-du-projet)
2. [Frontend — Design System CSS](#2-frontend--design-system-css)
3. [Créer un nouveau module](#3-créer-un-nouveau-module)
4. [Système de paiement Wallet](#4-système-de-paiement-wallet)
5. [Interaction sociale](#5-interaction-sociale)
6. [Gestion des utilisateurs](#6-gestion-des-utilisateurs)
7. [URL names de référence](#7-url-names-de-référence)

---

## 1. Architecture du projet

```
gy_project/gy/
├── gy/               ← settings.py, urls.py principal
├── static/
│   ├── css/style.css ← Design system global
│   ├── js/main.js
│   └── img/logo.png
├── template/
│   └── base.html     ← Template de base de tout le site
├── comptes/          ← Auth, profils, messages, appels
├── social/           ← Feed, likes, commentaires, groupes
├── wallet/           ← FCFA, transactions, blockchain
├── erp/              ← ERP, KPI, comptabilité, projets
├── boutique/         ← E-commerce
├── ecole/            ← E-learning
├── bourse/           ← Marché boursier
├── immobilier/       ← Annonces immobilières
├── cloud/            ← Stockage de fichiers
├── ia_chat/          ← Chat IA
└── media_device/     ← Médias
```

### Enregistrer un module dans Django

**`gy/settings.py`** — ajouter dans `INSTALLED_APPS` :
```python
INSTALLED_APPS = [
    ...
    'mon_module',
]
```

**`gy/urls.py`** — ajouter le préfixe :
```python
path('mon-module/', include('mon_module.urls')),
```

---

## 2. Frontend — Design System CSS

> Tout est dans `static/css/style.css`. Pas de framework externe (pas de Bootstrap).

### 2.1 Variables CSS (`:root`)

#### Couleurs
| Variable | Valeur | Usage |
|---|---|---|
| `--navy-950` | `#03070f` | Fond le plus sombre |
| `--navy-900` | `#070d1a` | Fond cards |
| `--navy-700` | `#101e38` | Sélects, options |
| `--gold-500` | `#c9963c` | Couleur principale |
| `--gold-400` | `#d9a94a` | Textes dorés, liens actifs |
| `--gold-300` | `#e8c472` | Titres, hover |
| `--teal-500` | `#0d9488` | Secondaire (succès, info) |
| `--crimson` | `#e74c3c` | Danger, erreurs |
| `--emerald` | `#10b981` | Succès, positif |
| `--text` | `#e8edf5` | Texte courant |
| `--muted` | `#8b9ab5` | Texte secondaire, labels |

#### Glassmorphisme
| Variable | Usage |
|---|---|
| `--glass` | `rgba(255,255,255,0.03)` — fond très subtil |
| `--glass2` | `rgba(255,255,255,0.06)` — boutons, inputs |
| `--glass3` | `rgba(255,255,255,0.10)` — hover |
| `--glass-gold` | Fond doré translucide |
| `--border` | `rgba(255,255,255,0.07)` — bordures discrètes |
| `--border2` | `rgba(255,255,255,0.12)` — bordures visibles |
| `--blur` | `blur(24px) saturate(160%)` — navbar, modals |
| `--blur-sm` | `blur(12px) saturate(140%)` — cards |

#### Espacements & formes
| Variable | Valeur |
|---|---|
| `--radius` | `16px` |
| `--radius-lg` | `24px` |
| `--radius-xl` | `32px` |
| `--radius-sm` | `10px` |
| `--nav-h` | `58px` (hauteur navbar top) |
| `--bottom-h` | `68px` (hauteur navbar bottom) |
| `--font` | `'Inter', system-ui` |
| `--font-mono` | `'Space Mono'` (chiffres, soldes) |

---

### 2.2 Composants disponibles

#### Boutons `.btn`
```html
<!-- Doré (action principale) -->
<button class="btn btn-gold">Confirmer</button>

<!-- Turquoise (action secondaire) -->
<button class="btn btn-teal">Enregistrer</button>

<!-- Contour glass -->
<button class="btn btn-outline">Annuler</button>

<!-- Danger -->
<button class="btn btn-danger">Supprimer</button>

<!-- Modificateurs -->
<button class="btn btn-gold btn-sm">Petit</button>
<button class="btn btn-gold btn-lg">Grand</button>
<button class="btn btn-gold btn-full">Pleine largeur</button>
```

#### Cards `.card`
```html
<div class="card">
  <div class="card-header">🏆 Titre</div>
  <div style="padding:1rem">
    <p class="card-title">Sous-titre</p>
    Contenu...
  </div>
</div>

<!-- Variantes -->
<div class="card card-glow">...</div>   <!-- bordure dorée lumineuse -->
<div class="card card-teal">...</div>   <!-- bordure turquoise -->
```

#### Formulaires
```html
<div class="form-group">
  <label>Nom</label>
  <input type="text" class="form-control" placeholder="...">
</div>

<div class="form-group">
  <label>Catégorie</label>
  <select class="form-select">
    <option>Option 1</option>
  </select>
</div>

<!-- Deux colonnes -->
<div class="form-row-2">
  <div class="form-group">...</div>
  <div class="form-group">...</div>
</div>
```

#### Badges
```html
<span class="badge badge-gold">Actif</span>
<span class="badge badge-teal">Info</span>
<span class="badge badge-emerald">Succès</span>
<span class="badge badge-crimson">Erreur</span>
<span class="badge badge-muted">Archivé</span>
```

#### Alertes
```html
<div class="alert alert-success">✅ Opération réussie</div>
<div class="alert alert-danger">❌ Une erreur est survenue</div>
<div class="alert alert-warning">⚠️ Attention</div>
<div class="alert alert-info">ℹ️ Information</div>
```

#### Statistiques `.stat-box`
```html
<div class="stats-grid">
  <div class="stat-box">
    <div class="stat-val">1 250</div>
    <div class="stat-lbl">Transactions</div>
  </div>
  <div class="stat-box">
    <div class="stat-val text-emerald">+350</div>
    <div class="stat-lbl">Entrées FCFA</div>
  </div>
</div>
```

#### Onglets `.tabs`
```html
<div class="tabs">
  <button class="tab-btn active" onclick="switchTab('tab1',this)">Onglet 1</button>
  <button class="tab-btn"        onclick="switchTab('tab2',this)">Onglet 2</button>
</div>
<div id="tab1" class="tab-panel active">Contenu 1</div>
<div id="tab2" class="tab-panel">Contenu 2</div>

<script>
function switchTab(id, btn) {
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  btn.classList.add('active');
}
</script>
```

#### Tableau `.table-gy`
```html
<div class="card">
  <table class="table-gy">
    <thead>
      <tr><th>Nom</th><th>Montant</th><th>Statut</th></tr>
    </thead>
    <tbody>
      <tr>
        <td>Jean</td>
        <td class="tx-montant-plus">+5 000</td>
        <td><span class="badge badge-emerald">Payé</span></td>
      </tr>
    </tbody>
  </table>
</div>
```

#### Grilles utilitaires
```html
<div class="grid-2">...</div>  <!-- 2 colonnes auto (min 270px) -->
<div class="grid-3">...</div>  <!-- 3 colonnes auto (min 210px) -->
<div class="grid-4">...</div>  <!-- 4 colonnes auto (min 170px) -->
```

#### Layout avec sidebar
```html
<div class="sidebar-layout">
  <aside><!-- sidebar 245px --></aside>
  <main><!-- contenu principal --></main>
</div>
```

#### Utilitaires texte & espacement
```html
<span class="text-gold">doré</span>
<span class="text-muted">discret</span>
<span class="text-emerald">vert</span>
<span class="text-crimson">rouge</span>
<span class="text-teal">turquoise</span>
<span class="text-sm">petit</span>
<span class="fw-bold">gras</span>
<div class="text-center">centré</div>

<!-- Espacements -->
<div class="mt-1">margin-top 0.5rem</div>
<div class="mt-2">margin-top 1rem</div>
<div class="mt-3">margin-top 1.5rem</div>
<div class="mb-1 mb-2 mb-3">margin-bottom</div>

<!-- Flexbox -->
<div class="d-flex align-center justify-between gap-2">...</div>
```

#### Spinner & live dot
```html
<span class="spinner"></span>
<span class="live-dot"></span> En direct
```

#### Avatar
```html
<div class="avatar-wrap">
  <img src="{{ user.profil.avatar.url }}" alt="">
  <!-- ou initiale si pas d'avatar -->
</div>
<div class="avatar-wrap avatar-sm">...</div>
<div class="avatar-wrap avatar-xs">...</div>
```

#### Section title
```html
<div class="section-title">📦 Mes produits</div>
```

---

### 2.3 Template de base `base.html`

```django
{% extends "base.html" %}
{% load static %}

{% block title %}Mon Module{% endblock %}

{% block extra_css %}
<style>
/* CSS spécifique à cette page */
</style>
{% endblock %}

{% block content %}
<!-- Votre HTML ici -->
{% endblock %}

{% block extra_js %}
<script>
// JS spécifique à cette page
</script>
{% endblock %}
```

---

## 3. Créer un nouveau module

### Structure minimale

```
mon_module/
├── __init__.py
├── apps.py
├── models.py
├── views.py
├── urls.py
├── forms.py        (optionnel)
├── admin.py
├── migrations/
│   └── __init__.py
└── templates/
    └── mon_module/
        └── index.html
```

### `apps.py`
```python
from django.apps import AppConfig

class MonModuleConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'mon_module'
    verbose_name = 'Mon Module'
```

### `models.py` — Modèle de base
```python
from django.db import models
from django.contrib.auth.models import User


class MonObjet(models.Model):
    STATUTS = [
        ('actif',    'Actif'),
        ('inactif',  'Inactif'),
        ('archive',  'Archivé'),
    ]

    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mes_objets')
    titre       = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    statut      = models.CharField(max_length=20, choices=STATUTS, default='actif')
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modif    = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_creation']
        verbose_name = 'Mon Objet'

    def __str__(self):
        return f'{self.titre} ({self.user.username})'
```

### `admin.py`
```python
from django.contrib import admin
from .models import MonObjet

@admin.register(MonObjet)
class MonObjetAdmin(admin.ModelAdmin):
    list_display = ['titre', 'user', 'statut', 'date_creation']
    list_filter  = ['statut']
    search_fields = ['titre', 'user__username']
```

### `urls.py`
```python
from django.urls import path
from . import views

urlpatterns = [
    path('',            views.index,   name='mon-module'),
    path('creer/',      views.creer,   name='mon-module-creer'),
    path('<int:pk>/',   views.detail,  name='mon-module-detail'),
    path('<int:pk>/supprimer/', views.supprimer, name='mon-module-supprimer'),
]
```

### `views.py` — Vue standard avec paiement optionnel
```python
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import MonObjet


@login_required
def index(request):
    objets = MonObjet.objects.filter(user=request.user)
    return render(request, 'mon_module/index.html', {'objets': objets})


@login_required
def creer(request):
    if request.method == 'POST':

        # ── Prélèvement wallet optionnel ──────────────────────────────────
        # Décommente si cette action est payante :
        # from wallet.payment import require_payment
        # ok, resp = require_payment(request, 'mon_action')
        # if not ok:
        #     return resp
        # ──────────────────────────────────────────────────────────────────

        titre = request.POST.get('titre', '').strip()
        if titre:
            MonObjet.objects.create(user=request.user, titre=titre)
            messages.success(request, 'Créé avec succès.')
            return redirect('mon-module')
        messages.error(request, 'Le titre est requis.')

    return render(request, 'mon_module/index.html', {
        'objets': MonObjet.objects.filter(user=request.user)
    })


@login_required
def supprimer(request, pk):
    obj = get_object_or_404(MonObjet, pk=pk, user=request.user)
    if request.method == 'POST':
        obj.delete()
        messages.success(request, 'Supprimé.')
    return redirect('mon-module')
```

### Template `index.html`
```django
{% extends "base.html" %}
{% block title %}Mon Module{% endblock %}

{% block content %}
<div style="padding-top:1rem">

  <div class="d-flex align-center justify-between mb-2">
    <h2 style="color:var(--gold-400);font-size:1.1rem">📦 Mon Module</h2>
    <button class="btn btn-gold btn-sm" onclick="document.getElementById('form-creer').style.display='block'">
      + Nouveau
    </button>
  </div>

  <!-- Formulaire de création -->
  <div id="form-creer" class="card mb-2" style="display:none;padding:1rem">
    <form method="post" action="{% url 'mon-module-creer' %}">
      {% csrf_token %}
      <div class="form-group">
        <label>Titre</label>
        <input type="text" name="titre" class="form-control" placeholder="Nom de l'objet" required>
      </div>
      <div class="d-flex gap-1">
        <button type="submit" class="btn btn-gold btn-sm">Créer</button>
        <button type="button" class="btn btn-outline btn-sm"
                onclick="this.closest('#form-creer').style.display='none'">Annuler</button>
      </div>
    </form>
  </div>

  <!-- Liste -->
  {% if objets %}
  <div class="card">
    <table class="table-gy">
      <thead>
        <tr><th>Titre</th><th>Statut</th><th>Date</th><th></th></tr>
      </thead>
      <tbody>
        {% for obj in objets %}
        <tr>
          <td class="fw-bold">{{ obj.titre }}</td>
          <td><span class="badge badge-emerald">{{ obj.get_statut_display }}</span></td>
          <td class="text-muted text-sm">{{ obj.date_creation|date:"d/m/Y" }}</td>
          <td>
            <form method="post" action="{% url 'mon-module-supprimer' obj.pk %}"
                  onsubmit="return confirm('Supprimer ?')">
              {% csrf_token %}
              <button type="submit" class="btn btn-danger btn-sm">🗑</button>
            </form>
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
  {% else %}
  <div class="card text-center" style="padding:2rem;color:var(--muted)">
    Aucun élément pour l'instant.
  </div>
  {% endif %}

</div>
{% endblock %}
```

### Ajouter le KPI dans `erp/views.py`

Dans la fonction `kpi_perso`, ajouter dans la section concernée :

```python
# ── MON MODULE ─────────────────────────────────────────────────
from mon_module.models import MonObjet
nb_mes_objets = MonObjet.objects.filter(user=u).count()
```

Et dans le `return render(...)` :
```python
'nb_mes_objets': nb_mes_objets,
```

Dans `erp/templates/erp/kpi_perso.html`, ajouter une section :
```html
<div class="section-sep">📦 Mon Module</div>
<div class="erp-kpi">
  <div class="kpi-card">
    <div class="kpi-icon">📦</div>
    <div class="kpi-val">{{ nb_mes_objets }}</div>
    <div class="kpi-label">Objets créés</div>
  </div>
</div>
```

---

## 4. Système de paiement Wallet

### 4.1 Fonctionnement global

Chaque utilisateur a un `Wallet` (solde en FCFA). Chaque action payante prélève une **taxe** configurée par l'admin. Une partie est redistribuée à l'auteur du contenu interagi, le reste va à la caisse GCI (user `pk=1`).

```
Utilisateur A like une publication de B
→ Taxe like (ex: 1 FCFA) prélevée sur wallet A
→ 50% (part_auteur) crédité sur wallet B
→ 50% crédité sur wallet GCI (pk=1)
```

### 4.2 Utiliser `require_payment` dans une vue

```python
from wallet.payment import require_payment

@login_required
def mon_action(request, pk):
    objet = get_object_or_404(MonObjet, pk=pk)

    # Cas 1 : action vers un auteur (redistribution)
    ok, resp = require_payment(request, 'like', auteur_user=objet.user)
    if not ok:
        return resp  # redirige vers /wallet/recharger/ si solde insuffisant

    # Cas 2 : action sans auteur (tout à GCI)
    ok, resp = require_payment(request, 'boutique')
    if not ok:
        return resp

    # Cas 3 : montant personnalisé
    ok, resp = require_payment(request, 'mon_action', montant=250)
    if not ok:
        return resp

    # Cas 4 : vue JSON (pas de redirect, retourne 402)
    ok, resp = require_payment(request, 'like', auteur_user=objet.user, json_error=True)
    if not ok:
        return resp  # JsonResponse {'erreur': '...'} status=402

    # Suite de la logique si paiement OK
    ...
```

### 4.3 Actions prédéfinies et taxes par défaut

| Action | Taxe défaut | Redistribution auteur |
|---|---|---|
| `depot` | 1 FCFA | Non |
| `retrait` | 5 FCFA | Non |
| `transfert` | 2 FCFA | Non |
| `publication` | 10 FCFA | Non → GCI |
| `like` | 1 FCFA | Oui (50% auteur) |
| `commentaire` | 2 FCFA | Oui (50% auteur) |
| `abonnement` | 5 FCFA | Oui (50% auteur) |
| `vue` | 0.5 FCFA | Oui (50% auteur) |
| `message` | 1 FCFA | Oui (50% auteur) |
| `boutique` | 500 FCFA | Non → GCI |
| `ecole` | 500 FCFA | Non → GCI |
| `groupe` | 100 FCFA | Non → GCI |
| `cloud` | 200 FCFA | Non → GCI |
| `ia_chat` | 5 FCFA | Non → GCI |
| `appel_init` | 10 FCFA | Non → GCI |
| `erp_analyse` | 500 FCFA | Non → GCI |
| `erp_tableur` | 200 FCFA | Non → GCI |
| `erp_facture` | 100 FCFA | Non → GCI |
| `erp_export` | 50 FCFA | Non → GCI |
| `immobilier_annonce` | 500 FCFA | Non → GCI |
| `immobilier_contact` | 100 FCFA | Non → GCI |
| `inscription` | 0 FCFA | Non |

> Toutes ces taxes sont modifiables via l'admin Django → `Config` (singleton).

### 4.4 Ajouter une nouvelle taxe pour un module

**`wallet/models.py`** — dans `class Config` :
```python
taxe_mon_module = models.DecimalField(
    max_digits=10, decimal_places=2, default=Decimal('100'),
    help_text='Taxe pour créer un objet dans Mon Module (FCFA)'
)
```

Dans la méthode `taxe_pour` :
```python
def taxe_pour(self, action):
    return {
        ...
        'mon_module': self.taxe_mon_module,
    }.get(action, Decimal('0'))
```

Puis créer une migration : `python manage.py makemigrations wallet`

### 4.5 Opérations Wallet directes

```python
from wallet.models import Wallet

w, _ = Wallet.objects.get_or_create(user=request.user)

# Créditer
w.crediter(500, desc='Bonus parrainage', type_tx='remuneration')

# Débiter
ok = w.debiter(200, desc='Achat service', type_tx='achat')
if not ok:
    # Solde insuffisant

# Transférer vers un autre user
ok, msg = w.transferer_vers(destinataire_user, montant=1000, desc='Paiement')
```

### 4.6 Vérifier le solde sans prélever

```python
from wallet.models import Wallet, Config

w, _ = Wallet.objects.get_or_create(user=request.user)
cfg  = Config.get()
taxe = cfg.taxe_pour('mon_module')

if w.solde < taxe:
    messages.error(request, f'Solde insuffisant. Requis: {taxe} FCFA')
    return redirect('wallet-recharge')
```

---

## 5. Interaction sociale

### 5.1 Modèles clés

```python
# social/models.py
Publication      # auteur_id (int, pas FK), type_pub, publie, vues, partages
Like             # publication, auteur_id — unique_together
Commentaire      # publication, auteur_id, texte, date
Groupe           # nom, description, invite_link
MembreGroupe     # groupe, user, role ('admin'/'membre')
MessageGroupe    # groupe, auteur, contenu, date

# comptes/models.py
Abonnement       # abonne (user), cible (user)
Message          # expediteur, destinataire, contenu, date, lu
Appel            # appelant, receveur, type_appel, statut, duree
```

> ⚠️ `Publication.auteur_id` est un `PositiveIntegerField` (pas une FK).  
> Pour récupérer l'auteur : `Publication.get_auteur()` ou `User.objects.get(pk=pub.auteur_id)`

### 5.2 Compter les interactions d'un user

```python
from social.models import Publication, Like, Commentaire, Groupe, MembreGroupe
from comptes.models import Abonnement, Message

# Publications publiées
nb_pubs = Publication.objects.filter(auteur_id=u.pk, publie=True).count()

# Likes reçus sur ses publications
nb_likes = Like.objects.filter(publication__auteur_id=u.pk).count()

# Abonnés
nb_abonnes = Abonnement.objects.filter(cible=u).count()

# Groupes dont il est admin
nb_admin = MembreGroupe.objects.filter(user=u, role='admin').count()

# Messages reçus non lus
nb_non_lus = Message.objects.filter(destinataire=u, lu=False).count()
```

### 5.3 Intégrer `require_payment` sur une interaction

```python
# Exemple : like avec redistribution à l'auteur
@login_required
@require_POST
def liker(request, pub_id):
    pub    = get_object_or_404(Publication, pk=pub_id)
    auteur = pub.get_auteur()  # User ou None

    ok, resp = require_payment(request, 'like', auteur_user=auteur, json_error=True)
    if not ok:
        return resp  # JsonResponse 402

    # Logique like/unlike
    existing = Like.objects.filter(publication=pub, auteur_id=request.user.pk)
    if existing.exists():
        existing.delete()
        liked = False
    else:
        Like.objects.create(publication=pub, auteur_id=request.user.pk)
        liked = True

    return JsonResponse({'liked': liked, 'count': pub.likes.count()})
```

### 5.4 Créer une publication depuis un module

```python
from social.models import Publication

pub = Publication.objects.create(
    auteur_id = request.user.pk,
    type_pub  = 'texte',       # 'texte' | 'image' | 'video' | 'audio' | 'story' | 'sondage'
    contenu   = 'Mon texte',
    publie    = True,
)
```

### 5.5 Vérifier si deux users se suivent

```python
from comptes.models import Abonnement

se_suivent = Abonnement.objects.filter(abonne=user_a, cible=user_b).exists()
```

---

## 6. Gestion des utilisateurs

### 6.1 Modèle `Profil` (extension de `User`)

```python
# comptes/models.py
class Profil(models.Model):
    user        = OneToOneField(User)
    avatar      = ImageField(upload_to='avatars/', blank=True)
    banniere    = ImageField(upload_to='bannieres/', blank=True)
    bio         = TextField(blank=True)
    site_web    = URLField(blank=True)
    localisation = CharField(max_length=100, blank=True)
    certifie    = BooleanField(default=False)
    mode_prive  = BooleanField(default=False)
    db_alias    = CharField(max_length=50, blank=True)  # non utilisé actuellement
```

Accès depuis un user :
```python
request.user.profil.avatar
request.user.profil.certifie
request.user.profil.bio
```

> Le profil est créé automatiquement via signal Django lors de la création d'un `User`.

### 6.2 Inscription & connexion

```python
# URLs disponibles
{% url 'inscription' %}   # POST: username, password1, password2, email
{% url 'connexion' %}     # POST: username, password
{% url 'deconnexion' %}   # POST (csrf)
{% url 'changer-mdp' %}   # POST: old_password, new_password1, new_password2
{% url 'supprimer-compte' %}
```

### 6.3 Vérifications courantes dans les vues

```python
# Utilisateur connecté
@login_required
def ma_vue(request):
    u = request.user

    # Vérifier que l'objet appartient bien à cet user
    obj = get_object_or_404(MonObjet, pk=pk, user=u)

    # Vérifier si admin Django
    if not u.is_staff:
        return redirect('feed')

    # Vérifier si profil certifié
    if not u.profil.certifie:
        messages.warning(request, 'Compte non certifié.')
```

### 6.4 Blocage utilisateur

```python
from comptes.models import BlockContact

# Vérifier si B a bloqué A
bloque = BlockContact.objects.filter(bloqueur=user_b, bloque=user_a).exists()
```

### 6.5 Caisse GCI (user pk=1)

L'utilisateur `pk=1` est la **caisse de la plateforme**. Toutes les taxes non redistribuées lui sont créditées. Ne jamais supprimer cet utilisateur.

```python
from django.contrib.auth.models import User
gci = User.objects.get(pk=1)
```

---

## 7. URL names de référence

### Authentification & profil
| Name | URL | Description |
|---|---|---|
| `feed` | `/` | Fil d'actualité |
| `inscription` | `/compte/inscription/` | Formulaire inscription |
| `connexion` | `/compte/connexion/` | Formulaire connexion |
| `mon-profil` | `/compte/profil/` | Profil personnel |
| `profil-public` | `/compte/profil/<username>/` | Profil public |
| `toggle-abonnement` | `/compte/toggle-abonnement/<id>/` | S'abonner/désabonner |
| `messagerie` | `/compte/messagerie/` | Liste des conversations |
| `conversation` | `/compte/messages/<username>/` | Conversation privée |

### Wallet
| Name | URL | Description |
|---|---|---|
| `wallet` | `/wallet/` | Dashboard wallet |
| `wallet-recharge` | `/wallet/recharge/` | Recharger le solde |
| `wallet-retirer` | `/wallet/retirer/` | Retrait |
| `wallet-transferer` | `/wallet/transferer/` | Transfert P2P |
| `blockchain` | `/wallet/blockchain/` | Explorateur blockchain |

### Social
| Name | URL | Description |
|---|---|---|
| `publier` | `/publier/` | Créer une publication |
| `liker` | `/like/<pub_id>/` | Liker (POST) |
| `commenter` | `/commenter/<pub_id>/` | Commenter (POST) |
| `rechercher` | `/rechercher/` | Recherche globale |
| `groupes` | `/groupes/` | Liste des groupes |

### ERP & KPI
| Name | URL | Description |
|---|---|---|
| `erp-dashboard` | `/erp/` | Dashboard ERP |
| `app-dashboard` | `/erp/app/` | Modules & Apps |
| `kpi-perso` | `/erp/kpi/` | KPI personnels |
| `erp-compta` | `/erp/compta/` | Comptabilité |
| `erp-facturation` | `/erp/facturation/` | Factures |
| `erp-projets` | `/erp/projets/` | Projets |
| `erp-crm` | `/erp/crm/` | CRM clients |
| `erp-grh` | `/erp/grh/` | RH employés |
| `erp-stock` | `/erp/stock/` | Gestion stock |

### Autres modules
| Name | URL | Description |
|---|---|---|
| `mon-cloud` | `/cloud/` | Stockage cloud |
| `ia-accueil` | `/ia/` | Chat IA |
| `wallet` | `/wallet/` | Portefeuille |
| `admin-config` | `/wallet/admin/config/` | Config taxes (admin) |

---

## Rappels importants

- **Migrations** : après chaque modification de modèle → `python manage.py makemigrations && python manage.py migrate`
- **Static** : après ajout de fichiers CSS/JS → `python manage.py collectstatic`
- **CSRF** : tous les formulaires POST doivent avoir `{% csrf_token %}`
- **`@login_required`** : ne jamais oublier sur les vues privées
- **Caisse GCI** : l'user `pk=1` est la caisse plateforme, ne pas supprimer
- **`auteur_id` dans Publication** : c'est un `int`, pas une FK — utiliser `.get_auteur()` pour le User
- **`require_payment`** retourne toujours `(True, None)` en cas d'erreur technique (fail-safe)
