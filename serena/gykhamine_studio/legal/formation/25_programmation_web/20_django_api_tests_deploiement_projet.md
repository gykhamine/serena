# 20 — Django : API JSON, tests, déploiement et projet final

## Relier Django et JavaScript : deux approches
| Approche | Principe | Quand |
|---|---|---|
| **Pages rendues par le serveur** | Django produit le HTML (templates) ; JS ajoute des comportements | sites de contenu, back-offices, la plupart des projets |
| **API JSON + JS** | Django renvoie du JSON ; le JS construit l'interface | interfaces très interactives, application mobile, plusieurs clients |
Les deux se combinent : pages rendues par Django, avec des **îlots** interactifs qui appellent une petite API (c'est ce que fait le projet final ci-dessous).

## Réponses JSON avec Django seul
```python
import json
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods, require_GET

@require_GET
def api_articles(request):
    data = [{"id": a.id, "titre": a.titre} for a in Article.objects.filter(statut="publie")[:20]]
    return JsonResponse({"articles": data})                    # liste en racine : JsonResponse(liste, safe=False)

@require_http_methods(["POST"])
def api_creer(request):
    try:
        donnees = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"erreur": "JSON invalide"}, status=400)
    …
    return JsonResponse({"id": obj.id}, status=201)
```
Principes d'une bonne API :
- codes HTTP justes : `200`, `201`, `204`, `400`, `401`, `403`, `404`, `405`, `500` ;
- **valider** toutes les entrées ; ne jamais faire confiance au client ;
- **filtrer par propriétaire** (`filter(proprietaire=request.user)`) ;
- messages d'erreur cohérents (`{"erreur": "…"}`) ;
- pagination des listes ; vérification des permissions ;
- **CSRF** : une API appelée depuis une page du même site avec cookie de session reste soumise au jeton CSRF (`X-CSRFToken`).

### Envoyer le jeton CSRF depuis le JavaScript
Dans le template :
```django
<meta name="csrf-token" content="{{ csrf_token }}">
```
Dans le JS :
```js
const jeton = document.querySelector('meta[name="csrf-token"]').content;
fetch("/api/taches/", {
  method: "POST",
  headers: { "Content-Type": "application/json", "X-CSRFToken": jeton },
  credentials: "same-origin",
  body: JSON.stringify({ titre: "Réviser" }),
});
```
Variante : lire le cookie `csrftoken` :
```js
function lireCookie(nom) {
  return document.cookie.split("; ").find(c => c.startsWith(nom + "="))?.split("=")[1];
}
```

## Django REST Framework (DRF) : aperçu
Bibliothèque très utilisée pour construire des API complètes. `pip install djangorestframework` (vérifier la compatibilité avec la version de Django).
```python
# settings.py
INSTALLED_APPS += ["rest_framework"]
REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
}
```
```python
# taches/serializers.py
from rest_framework import serializers
from .models import Tache

class TacheSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tache
        fields = ["id", "titre", "faite", "cree_le"]
        read_only_fields = ["id", "cree_le"]
```
```python
# taches/api.py
from rest_framework import viewsets
from .models import Tache
from .serializers import TacheSerializer

class TacheViewSet(viewsets.ModelViewSet):
    serializer_class = TacheSerializer
    def get_queryset(self):
        return Tache.objects.filter(proprietaire=self.request.user)      # isolation par utilisateur
    def perform_create(self, serializer):
        serializer.save(proprietaire=self.request.user)
```
```python
# config/urls.py
from rest_framework.routers import DefaultRouter
router = DefaultRouter()
router.register("taches", TacheViewSet, basename="tache")
urlpatterns += [path("api/", include(router.urls))]
```
Résultat : liste, création, lecture, modification, suppression (`GET/POST /api/taches/`, `GET/PUT/PATCH/DELETE /api/taches/<id>/`) avec validation, pagination, permissions et une interface navigable.

## Tests avec Django
```python
# taches/tests.py
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Tache

class TachesApiTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.alice = User.objects.create_user("alice", password="mdp-test-123")
        self.bob = User.objects.create_user("bob", password="mdp-test-123")
        self.client.login(username="alice", password="mdp-test-123")

    def test_creation(self):
        r = self.client.post(reverse("taches:api_liste"),
                             data={"titre": "Réviser"}, content_type="application/json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Tache.objects.filter(proprietaire=self.alice).count(), 1)

    def test_titre_vide_refuse(self):
        r = self.client.post(reverse("taches:api_liste"),
                             data={"titre": "  "}, content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_on_ne_touche_pas_aux_taches_des_autres(self):
        t = Tache.objects.create(proprietaire=self.bob, titre="secret")
        r = self.client.delete(reverse("taches:api_detail", args=[t.pk]))
        self.assertEqual(r.status_code, 404)
        self.assertTrue(Tache.objects.filter(pk=t.pk).exists())

    def test_page_exige_connexion(self):
        self.client.logout()
        r = self.client.get(reverse("taches:index"))
        self.assertEqual(r.status_code, 302)
```
```bash
python manage.py test                    # tous les tests
python manage.py test taches             # une app
python manage.py test taches.tests.TachesApiTests.test_creation
```
- Chaque test s'exécute dans une **base temporaire** isolée.
- Le client de test n'impose pas la vérification CSRF par défaut (sauf `Client(enforce_csrf_checks=True)`).
- Tester : modèles (méthodes, validations), vues (codes, redirections, contenu), permissions (qui **ne doit pas** accéder), formulaires.
- Mesurer la couverture : `coverage run manage.py test && coverage report`.

## Préparer la production
### Checklist
1. `DEBUG = False`, `ALLOWED_HOSTS`, `SECRET_KEY` en variable d'environnement.
2. Base **PostgreSQL** (pas SQLite si plusieurs utilisateurs en écriture).
3. `python manage.py collectstatic` ; servir `STATIC_ROOT` (Nginx ou WhiteNoise) et `MEDIA_ROOT` (Nginx ou stockage objet).
4. **HTTPS** + réglages de sécurité (README 19) + `python manage.py check --deploy`.
5. Serveur d'application (**gunicorn** ou uvicorn) derrière **Nginx**.
6. Migrations appliquées ; sauvegardes de la base programmées et **testées**.
7. Journaux (logging) et surveillance des erreurs.
8. E-mail configuré (SMTP ou service transactionnel).

### Exemple de déploiement Linux classique
```bash
pip install gunicorn psycopg[binary] whitenoise
gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 3
```
Service systemd (`/etc/systemd/system/monprojet.service`) :
```ini
[Unit]
Description=Mon projet Django
After=network.target

[Service]
User=www-data
WorkingDirectory=/srv/monprojet
EnvironmentFile=/srv/monprojet/.env
ExecStart=/srv/monprojet/.venv/bin/gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 3
Restart=always

[Install]
WantedBy=multi-user.target
```
Nginx :
```nginx
server {
    listen 80;
    server_name mon-site.com www.mon-site.com;

    location /static/ { alias /srv/monprojet/staticfiles/; }
    location /media/  { alias /srv/monprojet/media/; }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```
Puis activer **HTTPS** avec Let's Encrypt (`certbot`).

### Mise à jour d'un site en production
```bash
git pull
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
sudo systemctl restart monprojet
```
Alternatives : **Docker** (image reproductible), hébergeurs PaaS (Render, Railway, Fly.io…), VPS. Choisir selon budget, connexion disponible et compétences.

## PROJET FINAL : gestionnaire de tâches (HTML + CSS + JavaScript + Django)
Un mini-projet qui réunit tout le cours : modèles, ORM, authentification, templates, statiques, API JSON, `fetch`, DOM, CSS responsive, tests.

### Arborescence
```
projet/
├─ manage.py
├─ config/ (settings.py, urls.py)
├─ templates/
│  ├─ base.html                      # README 18
│  └─ registration/login.html        # README 19
└─ taches/
   ├─ models.py  views.py  urls.py  tests.py  admin.py
   ├─ templates/taches/index.html
   └─ static/taches/{css/taches.css, js/taches.js}
```
### Modèle
```python
# taches/models.py
from django.conf import settings
from django.db import models

class Tache(models.Model):
    proprietaire = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="taches")
    titre = models.CharField(max_length=200)
    faite = models.BooleanField(default=False)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["faite", "-cree_le"]

    def __str__(self):
        return self.titre
```
### Vues
```python
# taches/views.py
import json
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_http_methods
from .models import Tache

def vers_dict(t):
    return {"id": t.id, "titre": t.titre, "faite": t.faite}

def lire_json(request):
    try:
        donnees = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return None
    return donnees if isinstance(donnees, dict) else None

@login_required
def index(request):
    return render(request, "taches/index.html")

@login_required
@require_http_methods(["GET", "POST"])
def api_liste(request):
    if request.method == "GET":
        taches = Tache.objects.filter(proprietaire=request.user)
        return JsonResponse({"taches": [vers_dict(t) for t in taches]})

    donnees = lire_json(request)
    if donnees is None:
        return JsonResponse({"erreur": "JSON invalide"}, status=400)
    titre = str(donnees.get("titre", "")).strip()
    if not titre or len(titre) > 200:
        return JsonResponse({"erreur": "Le titre est obligatoire (200 caractères maximum)."}, status=400)
    tache = Tache.objects.create(proprietaire=request.user, titre=titre)
    return JsonResponse(vers_dict(tache), status=201)

@login_required
@require_http_methods(["PATCH", "DELETE"])
def api_detail(request, pk):
    tache = get_object_or_404(Tache, pk=pk, proprietaire=request.user)   # 404 si ce n'est pas la sienne
    if request.method == "DELETE":
        tache.delete()
        return HttpResponse(status=204)

    donnees = lire_json(request)
    if donnees is None:
        return JsonResponse({"erreur": "JSON invalide"}, status=400)
    if "faite" in donnees:
        tache.faite = bool(donnees["faite"])
        tache.save(update_fields=["faite"])
    return JsonResponse(vers_dict(tache))
```
### URLs
```python
# taches/urls.py
from django.urls import path
from . import views

app_name = "taches"
urlpatterns = [
    path("", views.index, name="index"),
    path("api/taches/", views.api_liste, name="api_liste"),
    path("api/taches/<int:pk>/", views.api_detail, name="api_detail"),
]
```
```python
# config/urls.py
urlpatterns = [
    path("admin/", admin.site.urls),
    path("comptes/", include("django.contrib.auth.urls")),
    path("", include("taches.urls")),
]
```
(Dans `settings.py` : ajouter `"taches"` à `INSTALLED_APPS`, `LOGIN_URL = "login"`, `LOGIN_REDIRECT_URL = "taches:index"`.)

### Template
```django
{# taches/templates/taches/index.html #}
{% extends "base.html" %}
{% load static %}
{% block extra_head %}
  <meta name="csrf-token" content="{{ csrf_token }}">
  <link rel="stylesheet" href="{% static 'taches/css/taches.css' %}">
{% endblock %}

{% block contenu %}
  <h1>Mes tâches</h1>

  <form id="form-tache" class="form-tache">
    <label for="titre">Nouvelle tâche</label>
    <input id="titre" name="titre" maxlength="200" required autocomplete="off">
    <button type="submit">Ajouter</button>
  </form>

  <p id="etat" role="status" aria-live="polite"></p>
  <ul id="liste" class="liste-taches"></ul>
{% endblock %}

{% block extra_js %}
  <script src="{% static 'taches/js/taches.js' %}" defer></script>
{% endblock %}
```
### CSS
```css
/* taches/static/taches/css/taches.css */
:root { --bord: #d0d7de; --accent: #0b57d0; --ok: #1a7f37; --danger: #b42318; }

.form-tache { display: flex; flex-wrap: wrap; gap: .5rem; align-items: end; margin-block: 1rem; }
.form-tache label { flex-basis: 100%; font-weight: 600; }
.form-tache input { flex: 1 1 14rem; padding: .6rem .8rem; border: 1px solid var(--bord); border-radius: 8px; }
.form-tache button, .liste-taches button {
  padding: .55rem .9rem; border: 0; border-radius: 8px; cursor: pointer;
  background: var(--accent); color: #fff;
}
.liste-taches { list-style: none; padding: 0; display: grid; gap: .5rem; }
.liste-taches li {
  display: flex; align-items: center; gap: .75rem;
  padding: .6rem .8rem; border: 1px solid var(--bord); border-radius: 10px;
  transition: background-color .2s;
}
.liste-taches li:hover { background: #f6f8fa; }
.liste-taches .titre { flex: 1; overflow-wrap: anywhere; }
.liste-taches li.faite .titre { text-decoration: line-through; color: #6e7781; }
.liste-taches .supprimer { background: var(--danger); }
:focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
```
### JavaScript
```js
// taches/static/taches/js/taches.js
const jeton = document.querySelector('meta[name="csrf-token"]').content;
const form = document.querySelector("#form-tache");
const liste = document.querySelector("#liste");
const etat = document.querySelector("#etat");

async function api(url, options = {}) {
  const reponse = await fetch(url, {
    credentials: "same-origin",
    ...options,
    headers: { "Content-Type": "application/json", "X-CSRFToken": jeton, ...options.headers },
  });
  if (!reponse.ok) {
    let message = `Erreur ${reponse.status}`;
    try { message = (await reponse.json()).erreur ?? message; } catch { /* pas de JSON */ }
    throw new Error(message);
  }
  return reponse.status === 204 ? null : reponse.json();
}

function creerLigne(tache) {
  const li = document.createElement("li");
  li.dataset.id = tache.id;
  li.classList.toggle("faite", tache.faite);

  const coche = document.createElement("input");
  coche.type = "checkbox";
  coche.checked = tache.faite;
  coche.setAttribute("aria-label", `Terminer : ${tache.titre}`);

  const titre = document.createElement("span");
  titre.className = "titre";
  titre.textContent = tache.titre;                      // textContent : pas de XSS

  const supprimer = document.createElement("button");
  supprimer.type = "button";
  supprimer.className = "supprimer";
  supprimer.textContent = "Supprimer";

  li.append(coche, titre, supprimer);
  return li;
}

async function charger() {
  etat.textContent = "Chargement…";
  try {
    const { taches } = await api("/api/taches/");
    liste.replaceChildren(...taches.map(creerLigne));
    etat.textContent = taches.length ? `${taches.length} tâche(s)` : "Aucune tâche pour le moment.";
  } catch (e) {
    etat.textContent = `Impossible de charger : ${e.message}`;
  }
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const titre = form.titre.value.trim();
  if (!titre) return;
  try {
    const tache = await api("/api/taches/", { method: "POST", body: JSON.stringify({ titre }) });
    liste.prepend(creerLigne(tache));
    form.reset();
    form.titre.focus();
    etat.textContent = "Tâche ajoutée.";
  } catch (err) {
    etat.textContent = err.message;
  }
});

// Délégation : un seul écouteur pour toute la liste
liste.addEventListener("change", async (e) => {
  if (!e.target.matches('input[type="checkbox"]')) return;
  const li = e.target.closest("li");
  try {
    const tache = await api(`/api/taches/${li.dataset.id}/`, {
      method: "PATCH", body: JSON.stringify({ faite: e.target.checked }),
    });
    li.classList.toggle("faite", tache.faite);
  } catch (err) {
    e.target.checked = !e.target.checked;               // annule visuellement
    etat.textContent = err.message;
  }
});

liste.addEventListener("click", async (e) => {
  const bouton = e.target.closest("button.supprimer");
  if (!bouton) return;
  const li = bouton.closest("li");
  try {
    await api(`/api/taches/${li.dataset.id}/`, { method: "DELETE" });
    li.remove();
    etat.textContent = "Tâche supprimée.";
  } catch (err) {
    etat.textContent = err.message;
  }
});

charger();
```
### Lancer le projet
```bash
python -m venv .venv && source .venv/bin/activate
pip install django
python manage.py makemigrations taches
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Se connecter via `/comptes/login/`, puis ouvrir `/`. Lancer ensuite `python manage.py test`.

### Ce que ce projet met en pratique
| Notion | README |
|---|---|
| HTML sémantique, formulaire accessible, `aria-live` | 03, 04 |
| CSS : flexbox, grid, variables, focus visible, mouvement réduit | 05–07, 13 |
| JS : DOM, événements, délégation, `fetch`, `async/await` | 08–11 |
| Sécurité : `textContent`, CSRF, filtrage par propriétaire | 14, 19 |
| Django : URLs, vues, templates, héritage, statiques | 16, 18 |
| ORM, migrations | 17 |
| Authentification, 404 plutôt que 403 sur les objets d'autrui | 19 |
| Tests, déploiement | 15, 20 |

## Pour aller plus loin
- **Améliorer le projet** : modification du titre, échéances, catégories, filtres, pagination, glisser-déposer, mode sombre, DRF à la place des vues JSON.
- **Django** : cache (`django.core.cache`), tâches asynchrones (Celery, ou tâches d'arrière-plan selon la version), WebSockets (Channels), internationalisation (`gettext`, fichiers `.po`), envoi d'e-mails, Django admin personnalisé, `django-debug-toolbar`.
- **Front-end** : un framework (React, Vue, Svelte) une fois les bases solides ; HTMX pour rendre des pages Django dynamiques avec peu de JS ; TypeScript.
- **Pratique** : lire la documentation officielle (MDN pour le web, docs.djangoproject.com pour Django), lire du code d'autres projets, publier ses projets sur Git.

## Erreurs fréquentes
| Erreur | Cause | Correction |
|---|---|---|
| `403 CSRF` sur les appels `fetch` | jeton absent | en-tête `X-CSRFToken` + `credentials: "same-origin"` |
| `405 Method Not Allowed` | méthode non prévue dans `require_http_methods` | ajouter la méthode ou corriger l'appel |
| Le JS ne trouve pas le jeton | `{{ csrf_token }}` absent du template | meta-balise dans le template |
| `request.POST` vide pour du JSON | le corps est dans `request.body` | `json.loads(request.body)` |
| Tests qui passent mais pas en production | `DEBUG`, statiques, base différentes | tester avec une config proche de la production |
| Site lent | N+1, images lourdes | `select_related`, optimisation des images, cache |

## Exercices
1. Réalise le projet en entier, puis écris un test pour `PATCH` (marquer comme faite) et un pour une requête non connectée à l'API (doit rediriger vers la connexion).
2. Ajoute une catégorie à chaque tâche (modèle, API, interface) et un filtre côté interface.
3. Remplace les vues JSON par Django REST Framework en gardant le même JavaScript.
4. Déploie le projet sur un VPS ou un hébergeur, avec HTTPS, `DEBUG=False` et `check --deploy` sans avertissement.
