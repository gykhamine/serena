# 19 — Django : authentification, permissions, sessions, middleware et sécurité

## Le système d'authentification intégré
`django.contrib.auth` fournit : modèle **User**, connexion/déconnexion, hachage des mots de passe, **permissions**, **groupes**, réinitialisation du mot de passe, validateurs de mots de passe.

### Mettre en place connexion et déconnexion
`config/urls.py`
```python
urlpatterns = [
    path("admin/", admin.site.urls),
    path("comptes/", include("django.contrib.auth.urls")),   # login, logout, password_change, password_reset…
    path("comptes/", include("comptes.urls")),                # notre inscription
    path("", include("blog.urls")),
]
```
Les URLs fournies portent des **noms** : `login`, `logout`, `password_change`, `password_reset`, etc. Les templates sont à écrire dans `templates/registration/` (`login.html`, `password_reset_form.html`…).

`settings.py`
```python
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "blog:liste"
LOGOUT_REDIRECT_URL = "blog:liste"
```
`templates/registration/login.html`
```django
{% extends "base.html" %}
{% block contenu %}
  <h1>Connexion</h1>
  <form method="post">
    {% csrf_token %}
    {{ form.as_div }}
    <input type="hidden" name="next" value="{{ next }}">
    <button type="submit">Se connecter</button>
  </form>
{% endblock %}
```
Déconnexion : depuis Django 5.0, elle exige une requête **POST** (une simple lien GET ne marche plus) :
```django
{% if user.is_authenticated %}
  <p>Bonjour {{ user.get_username }}</p>
  <form method="post" action="{% url 'logout' %}">
    {% csrf_token %}<button type="submit">Se déconnecter</button>
  </form>
{% else %}
  <a href="{% url 'login' %}">Connexion</a> · <a href="{% url 'comptes:inscription' %}">Inscription</a>
{% endif %}
```
### Inscription
`comptes/views.py`
```python
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import render, redirect

def inscription(request):
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        user = form.save()
        login(request, user)                 # connecte directement le nouvel utilisateur
        return redirect("blog:liste")
    return render(request, "registration/inscription.html", {"form": form})
```
`comptes/urls.py`
```python
from django.urls import path
from . import views
app_name = "comptes"
urlpatterns = [path("inscription/", views.inscription, name="inscription")]
```

### Authentifier « à la main »
```python
from django.contrib.auth import authenticate, login, logout
user = authenticate(request, username="alice", password="…")
if user is not None:
    login(request, user)
logout(request)
```

## Protéger les vues
```python
from django.contrib.auth.decorators import login_required, permission_required, user_passes_test

@login_required                                       # redirige vers LOGIN_URL?next=…
def mon_profil(request): …

@permission_required("blog.add_article", raise_exception=True)   # 403 si refusé
def creer(request): …

@user_passes_test(lambda u: u.is_staff)
def tableau_de_bord(request): …
```
Vues par classes :
```python
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin, UserPassesTestMixin

class MesArticles(LoginRequiredMixin, ListView):
    def get_queryset(self):
        return Article.objects.filter(auteur=self.request.user)         # filtrer par propriétaire !

class Publier(PermissionRequiredMixin, UpdateView):
    permission_required = "blog.change_article"
```
Dans les templates : `{% if perms.blog.add_article %}`, `{% if user.is_staff %}`.

> **Règle d'or du contrôle d'accès** : *authentification* (qui es-tu ?) ≠ *autorisation* (as-tu le droit ?). Toujours vérifier que l'utilisateur a le droit d'agir sur **cet objet précis**, pas seulement qu'il est connecté (sinon on modifie l'article d'un autre en changeant l'ID dans l'URL — faille IDOR).

## Permissions et groupes
Pour chaque modèle, Django crée `add_`, `change_`, `delete_`, `view_`. Les attribuer à des **groupes** (Rédacteurs, Modérateurs) via l'admin plutôt qu'à des individus.
```python
from django.contrib.auth.models import Group, Permission
redacteurs, _ = Group.objects.get_or_create(name="Rédacteurs")
redacteurs.permissions.add(Permission.objects.get(codename="add_article"))
user.groups.add(redacteurs)
user.has_perm("blog.add_article")
```
Permissions personnalisées :
```python
class Meta:
    permissions = [("publier_article", "Peut publier un article")]
```

## Modèle d'utilisateur personnalisé
À décider **avant la première migration** du projet (changer ensuite est pénible) : même si l'on n'a besoin de rien de plus, partir d'un modèle personnalisé est la pratique recommandée.
```python
# comptes/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models

class Utilisateur(AbstractUser):
    telephone = models.CharField(max_length=20, blank=True)
    ville = models.CharField(max_length=80, blank=True)
```
```python
# settings.py
AUTH_USER_MODEL = "comptes.Utilisateur"
```
Dans le code : `from django.contrib.auth import get_user_model` ; dans les modèles : `settings.AUTH_USER_MODEL`.

### Profil séparé (alternative)
```python
class Profil(models.Model):
    utilisateur = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    bio = models.TextField(blank=True)
```

## Mots de passe
- Hachés par défaut (PBKDF2 ; Argon2 en option avec `argon2-cffi`) : **jamais** de mot de passe en clair.
- Validation : `AUTH_PASSWORD_VALIDATORS` (longueur, mots de passe courants, similarité, tout numérique).
- API : `user.set_password("…")`, `user.check_password("…")`, `User.objects.create_user(...)`.
- Réinitialisation par e-mail : vues `password_reset*` + configuration `EMAIL_*` (en développement : `EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"` affiche les mails dans le terminal).

## Sessions
Le serveur associe à chaque visiteur un identifiant stocké dans un **cookie** (`sessionid`) ; les données sont côté serveur (base de données par défaut).
```python
def ajouter_au_panier(request, produit_id):
    panier = request.session.get("panier", {})
    cle = str(produit_id)                              # les clés de session JSON sont des chaînes
    panier[cle] = panier.get(cle, 0) + 1
    request.session["panier"] = panier                 # réaffecter pour signaler la modification
    # ou : request.session.modified = True
    return redirect("boutique:panier")

request.session.get("panier")
del request.session["panier"]
request.session.flush()                                # vide la session et le cookie
```
Réglages : `SESSION_COOKIE_AGE` (durée), `SESSION_EXPIRE_AT_BROWSER_CLOSE`, `SESSION_ENGINE` (base, cache, cookies signés).

## Middleware
Chaque requête traverse la pile `MIDDLEWARE` (dans l'ordre), chaque réponse la remonte (dans l'ordre inverse).
```python
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
```
Un middleware personnalisé :
```python
import time

def temps_reponse(get_response):
    def middleware(request):
        debut = time.perf_counter()
        response = get_response(request)                       # appelle la suite (vue incluse)
        response["X-Temps-Reponse"] = f"{(time.perf_counter() - debut) * 1000:.1f} ms"
        return response
    return middleware
```
Ajouter son chemin dans `MIDDLEWARE` (`"config.middleware.temps_reponse"`). L'**ordre** compte (par ex. `AuthenticationMiddleware` après `SessionMiddleware`).

## Protections intégrées de Django
| Menace | Protection |
|---|---|
| XSS | échappement automatique des templates |
| CSRF | `CsrfViewMiddleware` + `{% csrf_token %}` |
| Injection SQL | ORM, requêtes paramétrées |
| Clickjacking | `XFrameOptionsMiddleware` |
| Mots de passe | hachage + validateurs |
| Session fixation | rotation de la clé à la connexion |
| Host header | `ALLOWED_HOSTS` |

Ce qui reste à **ta charge** : contrôle d'accès par objet, validation des fichiers, secrets, mises à jour, configuration de production, `|safe` / `mark_safe` réservés au contenu de confiance.

### Réglages de sécurité pour la production
```python
DEBUG = False
ALLOWED_HOSTS = ["mon-site.com", "www.mon-site.com"]
CSRF_TRUSTED_ORIGINS = ["https://mon-site.com"]

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000            # commencer petit, puis augmenter
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_HTTPONLY = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")   # derrière un proxy Nginx qui le positionne
```
**CSP** (Content-Security-Policy) : les versions récentes de Django (6.0 et suivantes, selon la documentation) intègrent un support natif ; sinon, le paquet `django-csp`. Vérifier la documentation de la version utilisée.

Audit automatique :
```bash
python manage.py check --deploy
```

### Secrets
```python
import os
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"
```
Jamais de `SECRET_KEY` dans Git. Si elle fuite : la **régénérer** (cela invalide sessions et jetons).

## Signaux (aperçu)
```python
from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def creer_profil(sender, instance, created, **kwargs):
    if created:
        Profil.objects.create(utilisateur=instance)
```
À réserver aux cas où le code appelant ne peut pas être modifié ; des appels explicites sont souvent plus clairs. Enregistrer les signaux dans `AppConfig.ready()`.

## Journalisation (logging)
```python
LOGGING = {
    "version": 1,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
```
```python
import logging
logger = logging.getLogger(__name__)
logger.warning("Tentative de connexion échouée pour %s", username)    # ne jamais journaliser de mots de passe
```

## Erreurs fréquentes
| Erreur | Cause | Correction |
|---|---|---|
| Un utilisateur modifie les données d'un autre | contrôle par objet absent (IDOR) | filtrer sur `request.user`, `UserPassesTestMixin` |
| Déconnexion en 405 | lien GET (Django ≥ 5.0) | formulaire `POST` avec CSRF |
| `AUTH_USER_MODEL` changé tardivement | migrations déjà faites | décider **avant** la première migration |
| Session non sauvegardée | modification d'un objet imbriqué | réaffecter ou `session.modified = True` |
| `DEBUG=True` en ligne | fuite d'informations | `DEBUG=False`, `check --deploy` |
| `SECRET_KEY` dans Git | secret public | variable d'environnement, la régénérer |
| `.get(pk=…)` sans vérifier le propriétaire | accès non autorisé | `get_object_or_404(Model, pk=…, auteur=request.user)` |

## Exercices
1. Ajoute inscription, connexion, déconnexion (POST) et page de profil protégée avec `@login_required`.
2. Seul l'auteur d'un article peut le modifier ou le supprimer ; teste en changeant l'ID dans l'URL avec un autre compte.
3. Crée un groupe « Rédacteurs » avec `add_article` et `change_article`, un « Lecteurs » sans droits ; vérifie leurs accès.
4. Écris un middleware qui journalise la durée de chaque requête lente (> 500 ms).
