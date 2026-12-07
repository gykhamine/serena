# 18 — Django : templates avancés, fichiers statiques, formulaires et vues par classes

> Le langage de templates est détaillé dans les README 21 (valeurs), 22 (conditions), 23 (boucles), 24 (filtres et balises personnalisées), 25 (redirections), 26 (Jinja2), 27 (projet pratique) et 28 (référence complète des balises).

## Héritage de templates
`templates/base.html` (gabarit commun à tout le site)
```django
{% load static %}
<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block titre %}Mon site{% endblock %}</title>
  <link rel="stylesheet" href="{% static 'css/site.css' %}">
  {% block extra_head %}{% endblock %}
</head>
<body>
  <header>
    <nav aria-label="Navigation principale">
      <a href="{% url 'blog:liste' %}">Articles</a>
      <a href="{% url 'blog:contact' %}">Contact</a>
    </nav>
  </header>

  {% if messages %}
    <ul class="messages" role="status">
      {% for message in messages %}<li class="{{ message.tags }}">{{ message }}</li>{% endfor %}
    </ul>
  {% endif %}

  <main id="contenu">
    {% block contenu %}{% endblock %}
  </main>

  <footer>&copy; {% now "Y" %} Mon site</footer>
  <script src="{% static 'js/site.js' %}" defer></script>
  {% block extra_js %}{% endblock %}
</body>
</html>
```
`blog/templates/blog/liste.html`
```django
{% extends "base.html" %}
{% block titre %}Articles — Mon site{% endblock %}
{% block contenu %}
  <h1>Articles</h1>
  {% for article in articles %}
    {% include "blog/_carte.html" with article=article %}
  {% empty %}
    <p>Aucun article pour le moment.</p>
  {% endfor %}
{% endblock %}
```
- `{% extends %}` doit être la **première** balise du fichier.
- `{{ block.super }}` réutilise le contenu du bloc parent.
- Les fragments réutilisables s'écrivent en `_nom.html` et s'incluent avec `{% include %}`.

### Filtres et balises utiles
```django
{{ article.cree_le|date:"d F Y" }}            {# 17 novembre 2026 #}
{{ article.contenu|truncatewords:30 }}
{{ article.contenu|linebreaks }}              {# \n → <p> / <br> #}
{{ prix|floatformat:2 }}
{{ liste|length }}  {{ valeur|default:"—" }}  {{ texte|slugify }}
{{ nombre|pluralize }}                         {# ajoute « s » si > 1 #}
{% with total=articles.count %}{{ total }} articles{% endwith %}
{% if user.is_authenticated %} … {% endif %}
{% cycle "pair" "impair" %}
```
### Filtres et balises personnalisés
`blog/templatetags/__init__.py` (vide) et `blog/templatetags/blog_extras.py`
```python
from django import template
register = template.Library()

@register.filter
def fcfa(valeur):
    return f"{int(valeur):,}".replace(",", " ") + " FCFA"

@register.simple_tag
def url_page(request, numero):
    params = request.GET.copy()
    params["page"] = numero
    return "?" + params.urlencode()
```
```django
{% load blog_extras %}
{{ produit.prix|fcfa }}
<a href="{% url_page request 2 %}">Page 2</a>
```
(redémarrer le serveur après avoir créé le dossier `templatetags`).

## Fichiers statiques (CSS, JavaScript, images du site)
```
blog/static/blog/css/blog.css      # statiques propres à l'app
static/css/site.css                # statiques communs (STATICFILES_DIRS)
static/js/site.js
static/img/logo.svg
```
`settings.py`
```python
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]           # sources de développement
STATIC_ROOT = BASE_DIR / "staticfiles"             # destination de `collectstatic` en production
```
Dans les templates :
```django
{% load static %}
<link rel="stylesheet" href="{% static 'css/site.css' %}">
<img src="{% static 'img/logo.svg' %}" alt="Logo">
<script src="{% static 'js/site.js' %}" defer></script>
```
- **Développement** : `runserver` (avec `django.contrib.staticfiles`) sert les statiques automatiquement.
- **Production** : `python manage.py collectstatic`, puis servir `STATIC_ROOT` avec Nginx ou **WhiteNoise** (middleware simple, sans serveur supplémentaire).
- Ne jamais coder `/static/...` en dur : toujours `{% static %}`.

### Passer des données de Django à JavaScript
```django
{{ donnees|json_script:"donnees-graphique" }}
<script src="{% static 'js/graphique.js' %}" defer></script>
```
```js
const donnees = JSON.parse(document.getElementById("donnees-graphique").textContent);
```
`json_script` échappe correctement les données (évite l'injection XSS). **Ne pas** écrire `var x = {{ valeur }};` à la main.

## Formulaires Django
### Pourquoi
Un `Form` Django : génère le HTML, **valide côté serveur**, nettoie (`cleaned_data`), affiche les erreurs, applique la protection **CSRF**.

### Formulaire simple
`blog/forms.py`
```python
from django import forms

class ContactForm(forms.Form):
    nom = forms.CharField(max_length=100, label="Nom")
    email = forms.EmailField(label="Courriel")
    message = forms.CharField(widget=forms.Textarea(attrs={"rows": 5}), min_length=10)

    def clean_nom(self):                                  # validation d'un champ
        nom = self.cleaned_data["nom"].strip()
        if nom.isdigit():
            raise forms.ValidationError("Le nom ne peut pas être uniquement numérique.")
        return nom

    def clean(self):                                      # validation croisée
        data = super().clean()
        return data
```
### ModelForm : formulaire lié à un modèle
```python
from .models import Article

class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ["titre", "slug", "contenu", "categorie", "tags", "image"]   # liste explicite : jamais "__all__" sans réflexion
        widgets = {"contenu": forms.Textarea(attrs={"rows": 10})}
```
### La vue (motif GET / POST / redirection)
```python
from django.contrib import messages
from django.shortcuts import render, redirect
from .forms import ContactForm

def contact(request):
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            donnees = form.cleaned_data
            # … envoyer un e-mail, enregistrer, etc.
            messages.success(request, "Message envoyé, merci !")
            return redirect("blog:contact")               # PRG : Post / Redirect / Get
    else:
        form = ContactForm()
    return render(request, "blog/contact.html", {"form": form})
```
Avec modèle et fichiers :
```python
def creer_article(request):
    form = ArticleForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        article = form.save(commit=False)
        article.auteur = request.user            # champ non exposé dans le formulaire
        article.save()
        form.save_m2m()                          # nécessaire après commit=False pour les ManyToMany
        return redirect(article)                 # utilise get_absolute_url()
    return render(request, "blog/article_form.html", {"form": form})
```
### Le template
```django
<form method="post" enctype="multipart/form-data" novalidate>
  {% csrf_token %}
  {{ form.non_field_errors }}
  {% for champ in form %}
    <div class="champ">
      {{ champ.label_tag }}
      {{ champ }}
      {% if champ.help_text %}<small>{{ champ.help_text }}</small>{% endif %}
      {{ champ.errors }}
    </div>
  {% endfor %}
  <button type="submit">Envoyer</button>
</form>
```
Rendu rapide : `{{ form.as_p }}`, `{{ form.as_div }}`, `{{ form.as_table }}`.
- **`{% csrf_token %}` est obligatoire** dans tout formulaire `POST` (sinon erreur 403).
- Ajouter des classes CSS : `forms.TextInput(attrs={"class": "champ-texte"})`, ou une bibliothèque comme `django-crispy-forms` / `django-widget-tweaks`.
- Si l'on met `enctype="multipart/form-data"`, la vue doit transmettre `request.FILES`.

### Formsets (plusieurs formulaires liés)
```python
from django.forms import inlineformset_factory
LigneFormSet = inlineformset_factory(Commande, LigneCommande, fields=["produit", "quantite"], extra=2, can_delete=True)
```

## Vues basées sur des classes (CBV)
Pour les cas courants, Django propose des vues génériques prêtes à l'emploi.
`blog/views.py`
```python
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from .models import Article
from .forms import ArticleForm

class ArticleListView(ListView):
    model = Article
    template_name = "blog/liste.html"
    context_object_name = "articles"                 # nom dans le template
    paginate_by = 10
    def get_queryset(self):
        qs = Article.objects.filter(statut="publie").select_related("auteur", "categorie")
        q = self.request.GET.get("q")
        return qs.filter(titre__icontains=q) if q else qs

class ArticleDetailView(DetailView):
    model = Article
    slug_url_kwarg = "slug"
    template_name = "blog/detail.html"

class ArticleCreateView(LoginRequiredMixin, CreateView):
    model = Article
    form_class = ArticleForm
    template_name = "blog/article_form.html"
    def form_valid(self, form):
        form.instance.auteur = self.request.user
        return super().form_valid(form)               # sauvegarde + redirection vers get_absolute_url

class ArticleUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Article
    form_class = ArticleForm
    template_name = "blog/article_form.html"
    def test_func(self):
        return self.get_object().auteur == self.request.user     # seul l'auteur peut modifier

class ArticleDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Article
    success_url = reverse_lazy("blog:liste")
    template_name = "blog/article_confirm_delete.html"
    def test_func(self):
        return self.get_object().auteur == self.request.user
```
`blog/urls.py`
```python
from . import views
urlpatterns = [
    path("", views.ArticleListView.as_view(), name="liste"),
    path("articles/nouveau/", views.ArticleCreateView.as_view(), name="creer"),
    path("articles/<slug:slug>/", views.ArticleDetailView.as_view(), name="detail"),
    path("articles/<slug:slug>/modifier/", views.ArticleUpdateView.as_view(), name="modifier"),
    path("articles/<slug:slug>/supprimer/", views.ArticleDeleteView.as_view(), name="supprimer"),
]
```
**Fonction ou classe ?** Les CBV évitent la répétition pour du CRUD standard ; les vues fonctions restent plus simples et plus lisibles pour une logique particulière. Les deux se mélangent librement.

## Messages flash
```python
from django.contrib import messages
messages.success(request, "Enregistré.")
messages.error(request, "Une erreur est survenue.")
```
Ils s'affichent une seule fois dans le template (voir `base.html` plus haut).

## Erreurs fréquentes
| Erreur | Cause | Correction |
|---|---|---|
| 403 « CSRF verification failed » | `{% csrf_token %}` oublié | l'ajouter dans le `<form method="post">` |
| Fichier non enregistré | `enctype` ou `request.FILES` manquant | corriger les deux |
| Statiques introuvables (404) | `STATICFILES_DIRS` / `{% static %}` / `collectstatic` | vérifier les chemins |
| Données non sauvegardées avec `commit=False` | oubli de `save()` / `save_m2m()` | les appeler |
| Formulaire qui se renvoie à l'actualisation | pas de redirection après `POST` | motif **PRG** |
| `fields = "__all__"` | exposition de champs sensibles | liste explicite |
| `{% extends %}` ignoré | pas en première ligne | le placer en premier |

## Exercices
1. Crée `base.html` avec en-tête, navigation et blocs ; fais-en hériter toutes tes pages ; branche un `site.css` et un `site.js` via `{% static %}`.
2. Crée un formulaire de contact avec validation personnalisée et message de succès.
3. Remplace tes vues fonctions CRUD par des vues génériques (`ListView`, `CreateView`…), avec restriction à l'auteur.
