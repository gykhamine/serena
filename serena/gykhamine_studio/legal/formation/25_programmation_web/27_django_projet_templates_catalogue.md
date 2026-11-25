# 27 — Projet pratique : catalogue de produits (templates, conditions, boucles, redirections)

Objectif : appliquer **tout** ce qui a été vu dans les README 21 à 26 dans un mini-projet. Résultat : une boutique de catalogue avec liste filtrée et paginée, détail, création/modification protégées, messages et redirections.

## Plan
| Étape | Notions utilisées |
|---|---|
| 1. Modèles | `choices`, `get_absolute_url`, propriété `prix_ttc` |
| 2. Vues | contexte, `redirect`, PRG, `select_related`, pagination |
| 3. Templates | `extends`, `include … only`, `if/elif`, `for/empty`, `forloop`, `regroup`, filtres |
| 4. Balise personnalisée | filtre `fcfa`, `inclusion_tag` |
| 5. Tests | `assertRedirects`, contenu de la page |

## 1. Modèles (`boutique/models.py`)
```python
from django.conf import settings
from django.db import models
from django.urls import reverse

class Categorie(models.Model):
    nom = models.CharField(max_length=80, unique=True)
    class Meta:
        ordering = ["nom"]
    def __str__(self):
        return self.nom

class Produit(models.Model):
    class Statut(models.TextChoices):
        BROUILLON = "brouillon", "Brouillon"
        PUBLIE = "publie", "Publié"

    nom = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    prix = models.PositiveIntegerField(help_text="Prix en FCFA")
    stock = models.PositiveIntegerField(default=0)
    categorie = models.ForeignKey(Categorie, on_delete=models.PROTECT, related_name="produits")
    statut = models.CharField(max_length=10, choices=Statut.choices, default=Statut.BROUILLON)
    auteur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["categorie__nom", "nom"]

    def __str__(self):
        return self.nom

    def get_absolute_url(self):
        return reverse("boutique:detail", kwargs={"pk": self.pk})

    @property
    def prix_ttc(self):
        return round(self.prix * 1.18)
```
```bash
python manage.py makemigrations boutique && python manage.py migrate
```
Enregistrer les deux modèles dans `admin.py` et créer quelques données depuis l'admin (README 17).

## 2. Vues (`boutique/views.py`)
```python
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from .forms import ProduitForm
from .models import Categorie, Produit

def liste(request):
    produits = Produit.objects.filter(statut="publie").select_related("categorie")
    q = request.GET.get("q", "").strip()
    cat = request.GET.get("categorie")
    if q:
        produits = produits.filter(nom__icontains=q)
    if cat:
        produits = produits.filter(categorie_id=cat)

    page_obj = Paginator(produits, 6).get_page(request.GET.get("page"))
    return render(request, "boutique/liste.html", {
        "page_obj": page_obj,
        "categories": Categorie.objects.all(),
        "q": q,
        "categorie_choisie": cat,
    })

def detail(request, pk):
    produit = get_object_or_404(Produit.objects.select_related("categorie"), pk=pk)
    return render(request, "boutique/detail.html", {"produit": produit})

@login_required
def creer(request):
    form = ProduitForm(request.POST or None)
    if form.is_valid():
        produit = form.save(commit=False)
        produit.auteur = request.user
        produit.save()
        messages.success(request, f"« {produit.nom} » a été créé.")
        return redirect(produit)                      # PRG → get_absolute_url()
    return render(request, "boutique/formulaire.html", {"form": form, "titre": "Nouveau produit"})

@login_required
def modifier(request, pk):
    produit = get_object_or_404(Produit, pk=pk, auteur=request.user)   # sécurité côté vue
    form = ProduitForm(request.POST or None, instance=produit)
    if form.is_valid():
        form.save()
        messages.success(request, "Produit mis à jour.")
        return redirect("boutique:detail", pk=produit.pk)
    return render(request, "boutique/formulaire.html", {"form": form, "titre": "Modifier le produit"})

@login_required
def supprimer(request, pk):
    produit = get_object_or_404(Produit, pk=pk, auteur=request.user)
    if request.method == "POST":
        produit.delete()
        messages.success(request, "Produit supprimé.")
        return redirect("boutique:liste")
    return render(request, "boutique/confirmer_suppression.html", {"produit": produit})
```
`boutique/forms.py` : `ProduitForm` est un `ModelForm` avec `fields = ["nom", "description", "prix", "stock", "categorie", "statut"]` (liste explicite, `auteur` exclu).

`boutique/urls.py`
```python
from django.urls import path
from . import views

app_name = "boutique"
urlpatterns = [
    path("", views.liste, name="liste"),
    path("produits/nouveau/", views.creer, name="creer"),
    path("produits/<int:pk>/", views.detail, name="detail"),
    path("produits/<int:pk>/modifier/", views.modifier, name="modifier"),
    path("produits/<int:pk>/supprimer/", views.supprimer, name="supprimer"),
]
```
Dans `config/urls.py` : `path("", include("boutique.urls"))` et `path("comptes/", include("django.contrib.auth.urls"))` avec `LOGIN_URL = "login"`, `LOGIN_REDIRECT_URL = "boutique:liste"`, `LOGOUT_REDIRECT_URL = "boutique:liste"`.

## 3. Balises personnalisées (`boutique/templatetags/boutique_extras.py`)
```python
from django import template
register = template.Library()

@register.filter
def fcfa(valeur):
    try:
        return f"{int(valeur):,}".replace(",", " ") + " FCFA"
    except (TypeError, ValueError):
        return valeur

@register.inclusion_tag("boutique/_categories_menu.html")
def menu_categories():
    from boutique.models import Categorie
    return {"categories": Categorie.objects.all()}
```

## 4. Templates

### `templates/base.html`
```django
{% load static boutique_extras %}
<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block titre %}Ma Boutique{% endblock %}</title>
  <link rel="stylesheet" href="{% static 'css/site.css' %}">
</head>
<body>
  <header>
    <nav aria-label="Navigation principale">
      {% url 'boutique:liste' as url_liste %}
      <a href="{{ url_liste }}" {% if request.path == url_liste %}aria-current="page"{% endif %}>Catalogue</a>
      {% if user.is_authenticated %}
        <a href="{% url 'boutique:creer' %}">Ajouter un produit</a>
        <form method="post" action="{% url 'logout' %}" class="en-ligne">{% csrf_token %}<button>Déconnexion ({{ user.username }})</button></form>
      {% else %}
        <a href="{% url 'login' %}?next={{ request.path|urlencode }}">Connexion</a>
      {% endif %}
    </nav>
  </header>

  {% if messages %}
    <ul class="messages" role="status">
      {% for message in messages %}<li class="{{ message.tags }}">{{ message }}</li>{% endfor %}
    </ul>
  {% endif %}

  <main id="contenu">{% block contenu %}{% endblock %}</main>
  <footer>© {% now "Y" %} Ma Boutique — prix en FCFA</footer>
</body>
</html>
```

### `boutique/templates/boutique/_carte.html` (fragment)
```django
{% load boutique_extras %}
<article class="carte {% if produit.stock == 0 %}epuise{% endif %}">
  <h3><a href="{{ produit.get_absolute_url }}">{{ produit.nom }}</a></h3>
  <p class="categorie">{{ produit.categorie.nom }}</p>
  <p class="prix">{{ produit.prix|fcfa }}</p>
  <p>{{ produit.description|default:"Pas de description."|truncatewords:15 }}</p>

  {% if produit.stock > 10 %}
    <span class="badge ok">En stock</span>
  {% elif produit.stock > 0 %}
    <span class="badge attention">Plus que {{ produit.stock }} !</span>
  {% else %}
    <span class="badge rupture">Rupture de stock</span>
  {% endif %}
</article>
```

### `boutique/templates/boutique/liste.html`
```django
{% extends "base.html" %}
{% block titre %}Catalogue — Ma Boutique{% endblock %}

{% block contenu %}
  <h1>Catalogue</h1>

  <form method="get" class="filtres">
    <label for="q">Recherche</label>
    <input id="q" type="search" name="q" value="{{ q }}">
    <label for="categorie">Catégorie</label>
    <select id="categorie" name="categorie">
      <option value="">Toutes</option>
      {% for c in categories %}
        <option value="{{ c.pk }}" {% if categorie_choisie == c.pk|stringformat:"d" %}selected{% endif %}>{{ c.nom }}</option>
      {% endfor %}
    </select>
    <button type="submit">Filtrer</button>
  </form>

  <p>{{ page_obj.paginator.count }} produit{{ page_obj.paginator.count|pluralize }} trouvé{{ page_obj.paginator.count|pluralize }}.</p>

  <section class="grille">
    {% for produit in page_obj %}
      {% ifchanged produit.categorie %}
        <h2 class="titre-groupe">{{ produit.categorie.nom }}</h2>
      {% endifchanged %}
      {% include "boutique/_carte.html" with produit=produit only %}
    {% empty %}
      <p>Aucun produit ne correspond à votre recherche.</p>
    {% endfor %}
  </section>

  {% if page_obj.has_other_pages %}
    <nav aria-label="Pagination">
      {% if page_obj.has_previous %}
        <a href="?page={{ page_obj.previous_page_number }}&q={{ q|urlencode }}&categorie={{ categorie_choisie|default:''|urlencode }}">« Précédent</a>
      {% endif %}
      <span>Page {{ page_obj.number }} / {{ page_obj.paginator.num_pages }}</span>
      {% if page_obj.has_next %}
        <a href="?page={{ page_obj.next_page_number }}&q={{ q|urlencode }}&categorie={{ categorie_choisie|default:''|urlencode }}">Suivant »</a>
      {% endif %}
    </nav>
  {% endif %}
{% endblock %}
```
> `{% include … only %}` : le fragment n'a accès qu'à `produit` ; il faut donc `{% load boutique_extras %}` **dans le fragment** lui-même (c'est fait plus haut).

### `boutique/templates/boutique/detail.html`
```django
{% extends "base.html" %}
{% load boutique_extras %}
{% block titre %}{{ produit.nom }} — Ma Boutique{% endblock %}
{% block contenu %}
  <h1>{{ produit.nom }}</h1>
  <dl>
    <dt>Catégorie</dt><dd>{{ produit.categorie }}</dd>
    <dt>Statut</dt><dd>{{ produit.get_statut_display }}</dd>
    <dt>Prix</dt><dd>{{ produit.prix|fcfa }} (TTC : {{ produit.prix_ttc|fcfa }})</dd>
    <dt>Ajouté le</dt><dd>{{ produit.cree_le|date:"d F Y" }} ({{ produit.cree_le|timesince }})</dd>
  </dl>
  {{ produit.description|linebreaks }}

  {% if produit.auteur == request.user %}
    <p>
      <a href="{% url 'boutique:modifier' produit.pk %}">Modifier</a>
      <a href="{% url 'boutique:supprimer' produit.pk %}">Supprimer</a>
    </p>
  {% endif %}
  <p><a href="{% url 'boutique:liste' %}">← Retour au catalogue</a></p>
{% endblock %}
```

### `boutique/templates/boutique/formulaire.html`
```django
{% extends "base.html" %}
{% block titre %}{{ titre }}{% endblock %}
{% block contenu %}
  <h1>{{ titre }}</h1>
  <form method="post" novalidate>
    {% csrf_token %}
    {% if form.non_field_errors %}<div class="erreur">{{ form.non_field_errors }}</div>{% endif %}
    {% for champ in form %}
      <div class="champ">
        {{ champ.label_tag }} {{ champ }}
        {% if champ.help_text %}<small>{{ champ.help_text }}</small>{% endif %}
        {% for erreur in champ.errors %}<p class="erreur">{{ erreur }}</p>{% endfor %}
      </div>
    {% endfor %}
    <button type="submit">Enregistrer</button>
    <a href="{% url 'boutique:liste' %}">Annuler</a>
  </form>
{% endblock %}
```

## 5. Tests (`boutique/tests.py`)
```python
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Categorie, Produit

class BoutiqueTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("awa", password="motdepasse-solide-123")
        self.cat = Categorie.objects.create(nom="Boissons")
        self.p = Produit.objects.create(nom="Jus de gingembre", prix=1500, stock=0,
                                         categorie=self.cat, statut="publie", auteur=self.user)

    def test_liste_affiche_produit_et_rupture(self):
        r = self.client.get(reverse("boutique:liste"))
        self.assertContains(r, "Jus de gingembre")
        self.assertContains(r, "Rupture de stock")

    def test_creer_exige_connexion(self):
        r = self.client.get(reverse("boutique:creer"))
        self.assertRedirects(r, f"{reverse('login')}?next={reverse('boutique:creer')}")

    def test_creation_redirige_vers_detail(self):
        self.client.login(username="awa", password="motdepasse-solide-123")
        r = self.client.post(reverse("boutique:creer"), {
            "nom": "Pain", "description": "", "prix": 200, "stock": 50,
            "categorie": self.cat.pk, "statut": "publie"})
        produit = Produit.objects.get(nom="Pain")
        self.assertRedirects(r, produit.get_absolute_url())

    def test_autre_utilisateur_ne_peut_pas_modifier(self):
        get_user_model().objects.create_user("bob", password="motdepasse-solide-123")
        self.client.login(username="bob", password="motdepasse-solide-123")
        r = self.client.get(reverse("boutique:modifier", args=[self.p.pk]))
        self.assertEqual(r.status_code, 404)
```
```bash
python manage.py test
```

## Défis supplémentaires
1. Remplace le filtre de catégorie par un **menu** généré avec `{% menu_categories %}` (`inclusion_tag`).
2. Utilise `{% regroup %}` pour une page « tous les produits par catégorie ».
3. Affiche le menu actif avec `aria-current` sur **tous** les liens de la barre de navigation.
4. Remplace les vues fonctions par `ListView`, `DetailView`, `CreateView`… (README 18) en gardant les mêmes templates.
5. Réécris `_carte.html` et `liste.html` en **Jinja2** (README 26) dans un second moteur.
6. Ajoute une `RedirectView` permanente de `/catalogue/` vers `/`, puis son test.
7. Vérifie qu'aucun appel de base de données n'est fait dans une boucle de template (Django Debug Toolbar).

## Liste de contrôle finale
- [ ] aucune URL ni chemin statique écrit en dur (`{% url %}`, `{% static %}`)
- [ ] chaque formulaire `POST` contient `{% csrf_token %}`
- [ ] chaque `POST` réussi se termine par une redirection (PRG)
- [ ] aucun `|safe` sur des données saisies par des utilisateurs
- [ ] les conditions complexes sont calculées dans la vue ou le modèle
- [ ] `select_related` / `prefetch_related` pour les relations affichées dans une boucle
- [ ] les droits sont contrôlés dans la **vue**, pas seulement masqués dans le template
- [ ] tests écrits pour les redirections et les pages protégées
