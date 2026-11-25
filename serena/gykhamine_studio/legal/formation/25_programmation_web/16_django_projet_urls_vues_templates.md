# 16 — Django : projet, apps, URLs, vues et templates

## Qu'est-ce que Django
**Django** est un framework web Python « tout inclus » : ORM (base de données), administration, authentification, formulaires, templates, sécurité (CSRF, XSS, injection SQL), sessions, internationalisation…
Devise : *« le framework pour les perfectionnistes avec des deadlines »*.

### Architecture MVT (Modèle–Vue–Template)
| Django | Rôle (équivalent MVC) |
|---|---|
| **Model** | données + logique métier (tables de la base) |
| **View** | reçoit la requête, appelle les modèles, choisit la réponse (≈ contrôleur) |
| **Template** | présentation HTML (≈ vue) |
| **URLconf** | table d'aiguillage URL → vue |

```
Navigateur ──requête──► URLs ──► Vue ──► Modèle (base de données)
     ▲                              │
     └───── réponse HTML ◄── Template ◄┘
```

## Installation
```bash
python --version                 # Python récent requis (voir la doc Django pour la compatibilité)
python -m venv .venv             # environnement virtuel (un par projet)
source .venv/bin/activate        # Linux/macOS      |  Windows : .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install django
python -m django --version
pip freeze > requirements.txt    # figer les dépendances
```
Versions : Django publie une version **LTS** (support long, ex. 5.2) et des versions courantes (6.x). Pour un projet durable, un LTS est un bon choix ; vérifier les versions actuelles sur djangoproject.com. Les exemples de ce cours fonctionnent avec les versions 5.x et 6.x.

## Créer un projet et une application
```bash
django-admin startproject config .          # le « . » crée le projet dans le dossier courant
python manage.py startapp blog              # une app = un module fonctionnel réutilisable
python manage.py runserver                  # http://127.0.0.1:8000/
```
Structure :
```
projet/
├─ manage.py                 # commandes d'administration
├─ config/                   # configuration du projet
│  ├─ settings.py            # réglages
│  ├─ urls.py                # URLs racine
│  ├─ asgi.py / wsgi.py      # points d'entrée serveur
├─ blog/                     # application
│  ├─ models.py   views.py   admin.py   apps.py   tests.py
│  ├─ migrations/
│  ├─ templates/blog/        # à créer
│  └─ static/blog/           # à créer
└─ requirements.txt
```
**Projet** = configuration globale ; **app** = brique fonctionnelle (blog, comptes, boutique). Un projet contient plusieurs apps.

## `settings.py` : essentiel
```python
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "…"                       # secret : ne pas publier (voir README 20)
DEBUG = True                           # False en production
ALLOWED_HOSTS = []                     # en production : ["mon-site.com"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "blog",                            # ← enregistrer son application
]

MIDDLEWARE = [ … ]                     # couches de traitement des requêtes (README 19)

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],  # templates communs au projet
    "APP_DIRS": True,                  # cherche aussi templates/ dans chaque app
    "OPTIONS": {"context_processors": [ … ]},
}]

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}

LANGUAGE_CODE = "fr"
TIME_ZONE = "Africa/Brazzaville"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
```

## Les URLs
`config/urls.py`
```python
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("blog.urls")),          # délègue à l'application
]
```
`blog/urls.py`
```python
from django.urls import path
from . import views

app_name = "blog"                             # espace de noms

urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("articles/", views.liste_articles, name="liste"),
    path("articles/<int:pk>/", views.detail_article, name="detail"),
    path("articles/<slug:slug>/", views.par_slug, name="par_slug"),
]
```
Convertisseurs : `<int:x>`, `<str:x>`, `<slug:x>`, `<uuid:x>`, `<path:x>`. Pour les expressions régulières : `re_path`.
**Nommer** chaque URL (`name=`) : on ne code jamais les chemins en dur, on les **retrouve** par leur nom.
```python
from django.urls import reverse
reverse("blog:detail", args=[3])             # "/articles/3/"
```

## Les vues
### Vue fonction
`blog/views.py`
```python
from django.http import HttpResponse, Http404
from django.shortcuts import render, get_object_or_404

def accueil(request):
    return HttpResponse("Bonjour depuis Django !")

def liste_articles(request):
    articles = [{"id": 1, "titre": "Premier"}, {"id": 2, "titre": "Second"}]
    return render(request, "blog/liste.html", {"articles": articles})

def detail_article(request, pk):
    if pk > 100:
        raise Http404("Article introuvable")
    return render(request, "blog/detail.html", {"pk": pk})
```
- La vue reçoit un objet `HttpRequest` (`request.method`, `request.GET`, `request.POST`, `request.user`, `request.FILES`, `request.headers`, `request.session`) et **retourne une réponse**.
- `render(request, gabarit, contexte)` fabrique la réponse HTML.
- Autres réponses : `JsonResponse`, `redirect(...)`, `HttpResponseNotFound`, `FileResponse`, `HttpResponseRedirect`.
```python
from django.shortcuts import redirect
def ancienne_page(request):
    return redirect("blog:liste")                # redirection par nom d'URL
```

### Paramètres d'URL (query string)
```python
def recherche(request):
    q = request.GET.get("q", "").strip()         # /recherche/?q=django
    return render(request, "blog/recherche.html", {"q": q})
```

## Les templates (langage de gabarits de Django)
`blog/templates/blog/liste.html`
```django
<!DOCTYPE html>
<html lang="fr">
<head><meta charset="UTF-8"><title>Articles</title></head>
<body>
  <h1>Articles</h1>
  <ul>
    {% for article in articles %}
      <li><a href="{% url 'blog:detail' article.id %}">{{ article.titre }}</a></li>
    {% empty %}
      <li>Aucun article.</li>
    {% endfor %}
  </ul>
</body>
</html>
```
Syntaxe :
| Élément | Rôle |
|---|---|
| `{{ variable }}` | affiche une valeur (**échappée automatiquement** : protection XSS) |
| `{{ valeur\|filtre }}` | filtre : `upper`, `lower`, `date:"d/m/Y"`, `truncatewords:20`, `default:"—"`, `length`, `safe` (⚠ désactive l'échappement) |
| `{% if %} … {% elif %} … {% else %} … {% endif %}` | condition |
| `{% for x in liste %} … {% empty %} … {% endfor %}` | boucle (`forloop.counter`, `forloop.first`, `forloop.last`) |
| `{% url 'nom' arg %}` | génère une URL |
| `{% comment %} … {% endcomment %}` / `{# … #}` | commentaire |
| `{% include "fichier.html" %}` | inclut un fragment |

Les templates **ne contiennent pas de logique métier lourde** : préparer les données dans la vue.
> **Pour aller plus loin sur les templates** : afficher des valeurs (README 21), conditions (22), boucles (23), filtres et balises personnalisées (24), redirections (25), Jinja2 (26), projet pratique (27) et référence complète des balises (28).

> Ne jamais utiliser `|safe` ni `{% autoescape off %}` sur des données fournies par des utilisateurs.

### Organisation des fichiers de templates
Convention : `app/templates/app/nom.html` (le dossier du même nom évite les collisions entre apps).

## Le cycle d'une requête Django
1. Le serveur reçoit la requête, le **middleware** la traite (sessions, sécurité…).
2. Le **URLconf** trouve la vue correspondante.
3. La **vue** exécute la logique, lit/écrit les **modèles**.
4. Le **template** produit le HTML (ou la vue renvoie du JSON, une redirection…).
5. La réponse repart (middleware dans l'autre sens) vers le navigateur.

## Commandes `manage.py` à connaître
```bash
python manage.py runserver 0.0.0.0:8000
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py shell
python manage.py test
python manage.py collectstatic
```

## Erreurs fréquentes
| Erreur | Cause | Correction |
|---|---|---|
| `TemplateDoesNotExist` | mauvais chemin, app non enregistrée | `templates/blog/x.html` + app dans `INSTALLED_APPS` |
| `NoReverseMatch` | nom d'URL ou arguments faux | vérifier `app_name`, `name`, arguments |
| 404 sur une URL existante | `include` ou slash final manquant | vérifier les `urls.py` |
| `ModuleNotFoundError: No module named 'django'` | environnement virtuel non activé | activer `.venv` |
| Changements invisibles | cache navigateur / mauvais serveur | rechargement forcé, vérifier le terminal |
| `DisallowedHost` | `ALLOWED_HOSTS` | l'ajuster (production) |

## Exercices
1. Crée un projet `config` et une app `blog`, une URL `/` qui affiche « Bonjour ».
2. Ajoute `/articles/` (liste fictive en dur) et `/articles/<int:pk>/` avec des templates.
3. Utilise `reverse` et `{% url %}` : aucun lien ne doit être écrit en dur.
