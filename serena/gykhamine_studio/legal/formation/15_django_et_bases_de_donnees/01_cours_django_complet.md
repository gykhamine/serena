```text
================================================================================
                     COURS COMPLET DJANGO - GUIDE DE RÉFÉRENCE
================================================================================
Auteur   : Cours généré par Claude (Anthropic)
Version  : Django 4.x / Python 3.10+
Date     : 2026
================================================================================

TABLE DES MATIÈRES
==================
  1.  L'ORM Django
  2.  Les Modèles
  3.  Les Vues
  4.  manage.py
  5.  Les Migrations
  6.  Les Formulaires
  7.  Les Templates
  8.  Les Fichiers Statiques
  9.  Les Fichiers Média
  10. La Sécurité
  11. La Gestion des Cookies
  12. Création d'un Projet
  13. Création d'une Nouvelle Application
  14. Les API (Création et Intégration)
  15. Le Chiffrement
  16. Gestion de MySQL
  17. Gestion de SQLite
  18. Lien avec Nginx via Gunicorn
  19. Options CMD Gunicorn
  20. Standards de Production
  21. Astuces & Bonnes Pratiques

================================================================================
1. L'ORM DJANGO
================================================================================

L'ORM (Object-Relational Mapper) de Django permet d'interagir avec la base de
données en utilisant du Python pur, sans écrire de SQL manuellement.

--- REQUÊTES DE BASE ---

from myapp.models import Article

# Récupérer tous les objets
articles = Article.objects.all()

# Filtrer
articles = Article.objects.filter(titre="Bonjour")

# Exclure
articles = Article.objects.exclude(publie=False)

# Récupérer un seul objet (lève une exception si introuvable)
article = Article.objects.get(id=1)

# Trier
articles = Article.objects.order_by('-date_creation')  # - = décroissant

# Limiter les résultats
articles = Article.objects.all()[:10]

# Compter
nb = Article.objects.filter(publie=True).count()

--- LOOKUPS (FILTRES AVANCÉS) ---

# Contient (LIKE %val%)
Article.objects.filter(titre__contains="django")

# Insensible à la casse
Article.objects.filter(titre__icontains="django")

# Commence par
Article.objects.filter(titre__startswith="Dj")

# Supérieur / inférieur
Article.objects.filter(vues__gte=100)   # >=
Article.objects.filter(vues__lte=50)    # <=
Article.objects.filter(vues__gt=10)     # >
Article.objects.filter(vues__lt=5)      # <

# Dans une liste
Article.objects.filter(id__in=[1, 2, 3])

# Est nul
Article.objects.filter(date_modification__isnull=True)

# Date
Article.objects.filter(date_creation__year=2025)
Article.objects.filter(date_creation__month=6)

--- CRÉER / MODIFIER / SUPPRIMER ---

# Créer
article = Article.objects.create(titre="Mon titre", contenu="Bonjour")

# Ou en deux étapes
article = Article(titre="Mon titre")
article.save()

# Modifier
article = Article.objects.get(id=1)
article.titre = "Nouveau titre"
article.save()

# update() sur un queryset (sans charger les objets en mémoire)
Article.objects.filter(publie=False).update(publie=True)

# Supprimer
article.delete()
Article.objects.filter(vues=0).delete()

--- GET OR CREATE ---

article, created = Article.objects.get_or_create(
    titre="Mon titre",
    defaults={"contenu": "Contenu par défaut"}
)

--- RELATIONS ---

# ForeignKey (accès à l'objet lié)
commentaire.article  # -> objet Article
article.commentaire_set.all()  # -> tous les commentaires liés

# Avec related_name
# commentaire = ForeignKey(Article, related_name='commentaires')
article.commentaires.all()

# ManyToMany
article.tags.all()
article.tags.add(tag)
article.tags.remove(tag)
article.tags.clear()

--- Q OBJECTS (CONDITIONS OR / AND / NOT) ---

from django.db.models import Q

# OR
Article.objects.filter(Q(titre="A") | Q(titre="B"))

# AND
Article.objects.filter(Q(publie=True) & Q(vues__gte=100))

# NOT
Article.objects.filter(~Q(publie=False))

--- AGRÉGATIONS ---

from django.db.models import Count, Sum, Avg, Max, Min

Article.objects.aggregate(total=Count('id'))
Article.objects.aggregate(total_vues=Sum('vues'))
Article.objects.aggregate(moyenne=Avg('vues'))

# Annoter chaque objet
Article.objects.annotate(nb_commentaires=Count('commentaires'))

--- SELECT RELATED (optimisation) ---

# Évite les N+1 requêtes pour ForeignKey/OneToOne
commentaires = Commentaire.objects.select_related('article', 'auteur')

# Pour ManyToMany
articles = Article.objects.prefetch_related('tags')

--- RAW SQL ---

articles = Article.objects.raw("SELECT * FROM myapp_article WHERE publie = 1")

================================================================================
2. LES MODÈLES
================================================================================

Les modèles définissent la structure de vos données (tables en base).
Chaque classe hérite de django.db.models.Model.

--- DÉFINITION D'UN MODÈLE ---

# myapp/models.py

from django.db import models
from django.contrib.auth.models import User

class Categorie(models.Model):
    nom = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.nom

    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"
        ordering = ['nom']


class Article(models.Model):
    STATUT_CHOICES = [
        ('brouillon', 'Brouillon'),
        ('publie', 'Publié'),
        ('archive', 'Archivé'),
    ]

    titre        = models.CharField(max_length=200)
    slug         = models.SlugField(unique=True)
    contenu      = models.TextField()
    resume       = models.TextField(blank=True)
    auteur       = models.ForeignKey(User, on_delete=models.CASCADE,
                                     related_name='articles')
    categorie    = models.ForeignKey(Categorie, on_delete=models.SET_NULL,
                                     null=True, blank=True)
    tags         = models.ManyToManyField('Tag', blank=True)
    statut       = models.CharField(max_length=10, choices=STATUT_CHOICES,
                                    default='brouillon')
    publie       = models.BooleanField(default=False)
    vues         = models.PositiveIntegerField(default=0)
    date_creation     = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    image        = models.ImageField(upload_to='articles/', blank=True, null=True)

    def __str__(self):
        return self.titre

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('article-detail', kwargs={'slug': self.slug})

    class Meta:
        ordering = ['-date_creation']
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['-date_creation']),
        ]


class Tag(models.Model):
    nom = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.nom

--- TYPES DE CHAMPS COURANTS ---

models.CharField(max_length=N)         # Texte court
models.TextField()                     # Texte long
models.IntegerField()                  # Entier
models.PositiveIntegerField()          # Entier positif
models.FloatField()                    # Flottant
models.DecimalField(max_digits=10, decimal_places=2)  # Décimal précis
models.BooleanField(default=False)     # Booléen
models.DateField()                     # Date (YYYY-MM-DD)
models.TimeField()                     # Heure
models.DateTimeField()                 # Date + Heure
models.EmailField()                    # Email (valide)
models.URLField()                      # URL
models.SlugField()                     # Slug (URL-friendly)
models.UUIDField()                     # UUID
models.FileField(upload_to='fichiers/')# Fichier
models.ImageField(upload_to='images/') # Image (nécessite Pillow)
models.JSONField()                     # JSON (Django 3.1+)
models.ForeignKey(Model, on_delete=)   # Clé étrangère
models.ManyToManyField(Model)          # Many-to-many
models.OneToOneField(Model, on_delete=)# One-to-one

--- OPTIONS COMMUNES SUR LES CHAMPS ---

null=True          # Autorise NULL en base
blank=True         # Autorise vide dans les formulaires
default=valeur     # Valeur par défaut
unique=True        # Valeur unique dans la table
choices=[...]      # Liste de choix
verbose_name=""    # Nom lisible
db_index=True      # Crée un index en base
editable=False     # Non éditable dans l'admin

--- ON_DELETE OPTIONS (ForeignKey) ---

models.CASCADE      # Supprime les objets liés
models.SET_NULL     # Met NULL (null=True requis)
models.SET_DEFAULT  # Met la valeur par défaut
models.PROTECT      # Empêche la suppression
models.DO_NOTHING   # Ne fait rien (dangereux)

--- META OPTIONS ---

class Meta:
    ordering = ['-date']         # Tri par défaut
    verbose_name = "Article"     # Nom singulier dans l'admin
    verbose_name_plural = "Articles"
    db_table = "mon_article"     # Nom de la table SQL
    unique_together = [['champ1', 'champ2']]  # Contrainte d'unicité combinée
    indexes = [models.Index(fields=['champ'])]
    abstract = True              # Modèle abstrait (non créé en base)

--- MÉTHODES UTILES ---

def save(self, *args, **kwargs):
    # Logique avant sauvegarde
    if not self.slug:
        from django.utils.text import slugify
        self.slug = slugify(self.titre)
    super().save(*args, **kwargs)

def delete(self, *args, **kwargs):
    # Logique avant suppression
    super().delete(*args, **kwargs)

@property
def est_publie(self):
    return self.statut == 'publie'

--- SIGNAUX ---

from django.db.models.signals import post_save, pre_delete
from django.dispatch import receiver

@receiver(post_save, sender=Article)
def apres_sauvegarde(sender, instance, created, **kwargs):
    if created:
        print(f"Nouvel article créé : {instance.titre}")

================================================================================
3. LES VUES
================================================================================

Les vues traitent les requêtes HTTP et retournent des réponses HTTP.
Django propose des vues basées sur des fonctions (FBV) et sur des classes (CBV).

--- VUES BASÉES SUR DES FONCTIONS (FBV) ---

# myapp/views.py

from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse, JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET, require_POST
from .models import Article
from .forms import ArticleForm

def liste_articles(request):
    articles = Article.objects.filter(publie=True)
    context = {'articles': articles}
    return render(request, 'myapp/liste.html', context)

def detail_article(request, slug):
    article = get_object_or_404(Article, slug=slug, publie=True)
    return render(request, 'myapp/detail.html', {'article': article})

@login_required
def creer_article(request):
    if request.method == 'POST':
        form = ArticleForm(request.POST, request.FILES)
        if form.is_valid():
            article = form.save(commit=False)
            article.auteur = request.user
            article.save()
            return redirect('article-detail', slug=article.slug)
    else:
        form = ArticleForm()
    return render(request, 'myapp/formulaire.html', {'form': form})

@require_GET
def api_articles(request):
    articles = list(Article.objects.values('id', 'titre', 'date_creation'))
    return JsonResponse({'articles': articles})

--- VUES BASÉES SUR DES CLASSES (CBV) ---

from django.views import View
from django.views.generic import (
    ListView, DetailView, CreateView,
    UpdateView, DeleteView, TemplateView
)
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy

# ListView
class ArticleListView(ListView):
    model = Article
    template_name = 'myapp/liste.html'
    context_object_name = 'articles'
    paginate_by = 10

    def get_queryset(self):
        return Article.objects.filter(publie=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titre_page'] = "Liste des articles"
        return context

# DetailView
class ArticleDetailView(DetailView):
    model = Article
    template_name = 'myapp/detail.html'
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

# CreateView
class ArticleCreateView(LoginRequiredMixin, CreateView):
    model = Article
    form_class = ArticleForm
    template_name = 'myapp/formulaire.html'
    success_url = reverse_lazy('article-liste')

    def form_valid(self, form):
        form.instance.auteur = self.request.user
        return super().form_valid(form)

# UpdateView
class ArticleUpdateView(LoginRequiredMixin, UpdateView):
    model = Article
    form_class = ArticleForm
    template_name = 'myapp/formulaire.html'

# DeleteView
class ArticleDeleteView(LoginRequiredMixin, DeleteView):
    model = Article
    template_name = 'myapp/confirmer_suppression.html'
    success_url = reverse_lazy('article-liste')

# TemplateView simple
class AccueilView(TemplateView):
    template_name = 'myapp/accueil.html'

--- PAGINATION ---

from django.core.paginator import Paginator

def liste_articles(request):
    tous_les_articles = Article.objects.filter(publie=True)
    paginator = Paginator(tous_les_articles, 10)  # 10 par page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'myapp/liste.html', {'page_obj': page_obj})

--- RÉPONSES SPÉCIALES ---

from django.http import (
    HttpResponse, HttpResponseRedirect, HttpResponseNotFound,
    HttpResponseForbidden, HttpResponseServerError, JsonResponse,
    FileResponse, StreamingHttpResponse
)

# Réponse simple
return HttpResponse("Bonjour", content_type="text/plain")

# Redirection
return HttpResponseRedirect('/autre-page/')
return redirect('nom-url')
return redirect('nom-url', slug='mon-slug')

# JSON
return JsonResponse({'cle': 'valeur'})
return JsonResponse({'erreur': 'introuvable'}, status=404)

# Fichier
return FileResponse(open('monfichier.pdf', 'rb'))

================================================================================
4. MANAGE.PY
================================================================================

manage.py est l'outil en ligne de commande de Django.

--- COMMANDES ESSENTIELLES ---

# Démarrer le serveur de développement
python manage.py runserver
python manage.py runserver 0.0.0.0:8000

# Créer un projet
django-admin startproject monprojet

# Créer une application
python manage.py startapp monapp

# Shell interactif Django
python manage.py shell
python manage.py shell_plus  # (avec django-extensions)

# Migrations
python manage.py makemigrations
python manage.py makemigrations monapp
python manage.py migrate
python manage.py migrate monapp 0003  # Revenir à une migration spécifique
python manage.py showmigrations
python manage.py sqlmigrate monapp 0001  # Afficher le SQL généré

# Créer un superutilisateur
python manage.py createsuperuser

# Collecter les fichiers statiques (production)
python manage.py collectstatic

# Vider le cache de sessions
python manage.py clearsessions

# Vérifier le projet
python manage.py check
python manage.py check --deploy  # Vérifications spécifiques à la production

# Charger / vider des données (fixtures)
python manage.py loaddata fixtures/data.json
python manage.py dumpdata myapp.Article --indent 2 > fixtures/articles.json

# Inspectdb : générer des modèles depuis une BD existante
python manage.py inspectdb > models.py

# Envoyer des e-mails de test
python manage.py sendtestemail mon@email.com

--- CRÉER UNE COMMANDE PERSONNALISÉE ---

# Structure : myapp/management/commands/macommande.py

from django.core.management.base import BaseCommand
from myapp.models import Article

class Command(BaseCommand):
    help = "Description de ma commande"

    def add_arguments(self, parser):
        parser.add_argument('nombre', type=int, help="Nombre d'articles")
        parser.add_argument('--force', action='store_true', help="Forcer")

    def handle(self, *args, **options):
        nb = options['nombre']
        self.stdout.write(f"Traitement de {nb} articles...")
        # logique ici
        self.stdout.write(self.style.SUCCESS("Terminé !"))

# Utilisation :
# python manage.py macommande 10 --force

================================================================================
5. LES MIGRATIONS
================================================================================

Les migrations gèrent l'évolution du schéma de la base de données.

--- WORKFLOW DE BASE ---

1. Modifier models.py
2. python manage.py makemigrations   -> génère un fichier de migration
3. python manage.py migrate          -> applique en base

--- COMMANDES UTILES ---

# Voir l'état des migrations
python manage.py showmigrations
python manage.py showmigrations myapp

# Voir le SQL d'une migration
python manage.py sqlmigrate myapp 0001

# Remettre à zéro une application
python manage.py migrate myapp zero

# Fausse migration (marquer comme faite sans exécuter)
python manage.py migrate myapp --fake
python manage.py migrate myapp 0001 --fake

# Créer une migration vide (pour du SQL personnalisé)
python manage.py makemigrations myapp --empty --name=ma_migration_custom

--- EXEMPLE DE MIGRATION GÉNÉRÉE ---

# myapp/migrations/0001_initial.py

from django.db import migrations, models

class Migration(migrations.Migration):

    initial = True
    dependencies = []

    operations = [
        migrations.CreateModel(
            name='Article',
            fields=[
                ('id', models.AutoField(primary_key=True)),
                ('titre', models.CharField(max_length=200)),
                ('contenu', models.TextField()),
                ('publie', models.BooleanField(default=False)),
                ('date_creation', models.DateTimeField(auto_now_add=True)),
            ],
        ),
    ]

--- MIGRATION AVEC SQL PERSONNALISÉ ---

from django.db import migrations

def migrer_donnees(apps, schema_editor):
    Article = apps.get_model('myapp', 'Article')
    Article.objects.filter(statut='').update(statut='brouillon')

def annuler_migration(apps, schema_editor):
    pass

class Migration(migrations.Migration):

    dependencies = [('myapp', '0002_article_statut')]

    operations = [
        migrations.RunPython(migrer_donnees, annuler_migration),
    ]

--- SQUASH (REGROUPER DES MIGRATIONS) ---

python manage.py squashmigrations myapp 0001 0010

================================================================================
6. LES FORMULAIRES
================================================================================

--- FORMULAIRE SIMPLE ---

# myapp/forms.py

from django import forms
from .models import Article

class ContactForm(forms.Form):
    nom    = forms.CharField(max_length=100, label="Votre nom")
    email  = forms.EmailField(label="Votre e-mail")
    sujet  = forms.CharField(max_length=200)
    message = forms.CharField(widget=forms.Textarea(attrs={'rows': 5}))

    def clean_email(self):
        email = self.cleaned_data['email']
        if not email.endswith('@example.com'):
            raise forms.ValidationError("Email non autorisé.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        nom = cleaned_data.get('nom')
        message = cleaned_data.get('message')
        if nom and message and nom in message:
            raise forms.ValidationError("Le message ne doit pas contenir votre nom.")
        return cleaned_data

--- MODELFORM ---

class ArticleForm(forms.ModelForm):

    class Meta:
        model = Article
        fields = ['titre', 'contenu', 'categorie', 'tags', 'statut', 'image']
        # Ou exclure des champs :
        # exclude = ['auteur', 'date_creation']
        widgets = {
            'contenu': forms.Textarea(attrs={'rows': 10, 'class': 'editor'}),
            'titre':   forms.TextInput(attrs={'placeholder': 'Titre...'}),
        }
        labels = {
            'titre': 'Titre de l\'article',
        }
        help_texts = {
            'slug': 'Laissez vide pour générer automatiquement.',
        }

    def save(self, commit=True):
        instance = super().save(commit=False)
        if not instance.slug:
            from django.utils.text import slugify
            instance.slug = slugify(instance.titre)
        if commit:
            instance.save()
        return instance

--- TYPES DE WIDGETS ---

forms.TextInput()
forms.Textarea()
forms.EmailInput()
forms.PasswordInput()
forms.NumberInput()
forms.CheckboxInput()
forms.Select()
forms.SelectMultiple()
forms.RadioSelect()
forms.CheckboxSelectMultiple()
forms.FileInput()
forms.ClearableFileInput()
forms.HiddenInput()
forms.DateInput(attrs={'type': 'date'})
forms.DateTimeInput(attrs={'type': 'datetime-local'})

--- UTILISATION DANS LA VUE ---

def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST, request.FILES)
        if form.is_valid():
            nom     = form.cleaned_data['nom']
            email   = form.cleaned_data['email']
            message = form.cleaned_data['message']
            # traitement...
            return redirect('merci')
    else:
        form = ContactForm(initial={'nom': 'Dupont'})
    return render(request, 'contact.html', {'form': form})

--- FORMULAIRE DANS LE TEMPLATE ---

<form method="post" enctype="multipart/form-data">
    {% csrf_token %}
    {{ form.as_p }}
    {# Ou field par field : #}
    <div>
        {{ form.titre.label_tag }}
        {{ form.titre }}
        {% if form.titre.errors %}
            <ul class="erreurs">{% for e in form.titre.errors %}<li>{{ e }}</li>{% endfor %}</ul>
        {% endif %}
    </div>
    <button type="submit">Envoyer</button>
</form>

--- FORMSETS ---

from django.forms import formset_factory, modelformset_factory

# Formset basique
ArticleFormSet = formset_factory(ArticleForm, extra=3)

# ModelFormset
ArticleModelFormSet = modelformset_factory(Article, fields=['titre', 'publie'])

def gerer_articles(request):
    formset = ArticleModelFormSet(request.POST or None,
                                  queryset=Article.objects.filter(auteur=request.user))
    if request.method == 'POST' and formset.is_valid():
        formset.save()
        return redirect('liste')
    return render(request, 'formset.html', {'formset': formset})

================================================================================
7. LES TEMPLATES
================================================================================

--- STRUCTURE DE BASE ---

{# monprojet/templates/base.html #}

<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <title>{% block titre %}Mon Site{% endblock %}</title>
    {% load static %}
    <link rel="stylesheet" href="{% static 'css/style.css' %}">
</head>
<body>
    <header>
        <nav>
            <a href="{% url 'accueil' %}">Accueil</a>
            {% if user.is_authenticated %}
                <a href="{% url 'logout' %}">Déconnexion ({{ user.username }})</a>
            {% else %}
                <a href="{% url 'login' %}">Connexion</a>
            {% endif %}
        </nav>
    </header>

    <main>
        {% if messages %}
            {% for message in messages %}
                <div class="alert alert-{{ message.tags }}">{{ message }}</div>
            {% endfor %}
        {% endif %}

        {% block contenu %}{% endblock %}
    </main>

    <footer>© 2026 Mon Site</footer>
    <script src="{% static 'js/main.js' %}"></script>
    {% block scripts %}{% endblock %}
</body>
</html>

--- PAGE ENFANT ---

{% extends "base.html" %}
{% load static %}

{% block titre %}Liste des articles{% endblock %}

{% block contenu %}
<h1>Articles</h1>
{% for article in articles %}
    <article>
        <h2><a href="{{ article.get_absolute_url }}">{{ article.titre }}</a></h2>
        <p>{{ article.resume|truncatewords:30 }}</p>
        <p>Par {{ article.auteur.get_full_name }} le {{ article.date_creation|date:"d/m/Y" }}</p>
    </article>
{% empty %}
    <p>Aucun article disponible.</p>
{% endfor %}

{# Pagination #}
{% if page_obj.has_other_pages %}
    {% if page_obj.has_previous %}
        <a href="?page={{ page_obj.previous_page_number }}">Précédent</a>
    {% endif %}
    Page {{ page_obj.number }} sur {{ page_obj.paginator.num_pages }}
    {% if page_obj.has_next %}
        <a href="?page={{ page_obj.next_page_number }}">Suivant</a>
    {% endif %}
{% endif %}
{% endblock %}

--- TAGS ET FILTRES COURANTS ---

# Tags
{% if condition %}...{% elif autre %}...{% else %}...{% endif %}
{% for item in liste %}...{% empty %}...{% endfor %}
{% block nom %}...{% endblock %}
{% extends "parent.html" %}
{% include "partiel.html" %}
{% include "partiel.html" with var=valeur only %}
{% load static %}
{% static 'chemin/fichier.css' %}
{% url 'nom-url' arg1 arg2 %}
{% csrf_token %}
{% comment %}...{% endcomment %}
{% with alias=valeur_longue %}...{% endwith %}
{% autoescape off %}...{% endautoescape %}

# Filtres
{{ valeur|lower }}                    # minuscules
{{ valeur|upper }}                    # majuscules
{{ valeur|title }}                    # Première lettre en majuscule
{{ valeur|truncatechars:50 }}         # Tronquer à N caractères
{{ valeur|truncatewords:10 }}         # Tronquer à N mots
{{ valeur|default:"vide" }}           # Valeur par défaut
{{ valeur|default_if_none:"vide" }}   # Si None seulement
{{ valeur|date:"d/m/Y H:i" }}         # Formater une date
{{ valeur|time:"H:i" }}               # Formater une heure
{{ valeur|length }}                   # Longueur
{{ valeur|pluralize }}                # "s" si > 1
{{ valeur|pluralize:"x,aux" }}        # Pluriel personnalisé
{{ valeur|linebreaks }}               # Sauts de ligne -> <p>
{{ valeur|linebreaksbr }}             # Sauts de ligne -> <br>
{{ valeur|safe }}                     # Autoriser le HTML (attention XSS)
{{ valeur|escape }}                   # Échapper le HTML
{{ valeur|join:", " }}                # Joindre une liste
{{ valeur|slice:":5" }}               # Slicing
{{ valeur|floatformat:2 }}            # 2 décimales
{{ valeur|filesizeformat }}           # 1.2 KB
{{ valeur|add:10 }}                   # Addition
{{ valeur|divisibleby:3 }}            # Divisible par 3 ?
{{ forloop.counter }}                 # Compteur dans une boucle (1-based)
{{ forloop.counter0 }}                # Compteur (0-based)
{{ forloop.first }}                   # Premier élément ?
{{ forloop.last }}                    # Dernier élément ?

--- TAGS PERSONNALISÉS ---

# myapp/templatetags/mes_tags.py

from django import template
from myapp.models import Article

register = template.Library()

# Filtre personnalisé
@register.filter(name='initiales')
def initiales(valeur):
    return ''.join([m[0].upper() for m in valeur.split()])

# Tag simple
@register.simple_tag
def articles_recents(nombre=5):
    return Article.objects.filter(publie=True)[:nombre]

# Inclusion tag
@register.inclusion_tag('myapp/partials/sidebar.html')
def sidebar_articles():
    articles = Article.objects.filter(publie=True)[:5]
    return {'articles': articles}

# Dans le template :
# {% load mes_tags %}
# {{ "jean dupont"|initiales }}    -> JD
# {% articles_recents 3 as recents %}
# {% sidebar_articles %}

================================================================================
8. LES FICHIERS STATIQUES
================================================================================

--- CONFIGURATION ---

# settings.py

STATIC_URL = '/static/'

# Dossier(s) source des statiques (dev)
STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

# Dossier de collecte (production)
STATIC_ROOT = BASE_DIR / 'staticfiles'

STATICFILES_FINDERS = [
    'django.contrib.staticfiles.finders.FileSystemFinder',
    'django.contrib.staticfiles.finders.AppDirectoriesFinder',
]

--- STRUCTURE RECOMMANDÉE ---

monprojet/
├── static/                    # Statiques globaux
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── main.js
│   └── images/
│       └── logo.png
└── myapp/
    └── static/
        └── myapp/             # Statiques de l'app (namespace)
            ├── css/
            └── js/

--- UTILISATION DANS LES TEMPLATES ---

{% load static %}

<link rel="stylesheet" href="{% static 'css/style.css' %}">
<script src="{% static 'js/main.js' %}"></script>
<img src="{% static 'images/logo.png' %}" alt="Logo">

--- COLLECTE POUR LA PRODUCTION ---

python manage.py collectstatic

# Copie tous les fichiers statiques dans STATIC_ROOT
# À servir ensuite par Nginx

--- DANS LES VUES (rare) ---

from django.templatetags.static import static
url = static('images/logo.png')  # -> '/static/images/logo.png'

================================================================================
9. LES FICHIERS MÉDIA
================================================================================

Les fichiers média sont les fichiers uploadés par les utilisateurs.

--- CONFIGURATION ---

# settings.py

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

--- URLs (DÉVELOPPEMENT UNIQUEMENT) ---

# monprojet/urls.py

from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # ... vos URLs
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# En production, Nginx doit servir les médias directement.

--- MODÈLE AVEC UPLOAD ---

class Photo(models.Model):
    titre  = models.CharField(max_length=100)
    image  = models.ImageField(upload_to='photos/%Y/%m/%d/')
    fichier = models.FileField(upload_to='documents/')

# L'argument upload_to peut être une fonction :
def chemin_upload(instance, filename):
    return f"utilisateurs/{instance.user.id}/{filename}"

image = models.ImageField(upload_to=chemin_upload)

--- ACCÈS DANS LE TEMPLATE ---

{% if article.image %}
    <img src="{{ article.image.url }}" alt="{{ article.titre }}">
    <p>Taille : {{ article.image.size }} octets</p>
{% endif %}

--- TRAITEMENT D'UN UPLOAD DANS LA VUE ---

from django.core.files.storage import default_storage

def upload_fichier(request):
    if request.method == 'POST' and request.FILES.get('fichier'):
        fichier = request.FILES['fichier']
        nom     = default_storage.save(f'uploads/{fichier.name}', fichier)
        url     = default_storage.url(nom)
        return JsonResponse({'url': url})

--- SUPPRIMER UN FICHIER MÉDIA ---

import os
from django.conf import settings

def supprimer_photo(request, pk):
    photo = get_object_or_404(Photo, pk=pk)
    if photo.image:
        chemin = photo.image.path  # Chemin absolu sur le disque
        if os.path.isfile(chemin):
            os.remove(chemin)
    photo.delete()
    return redirect('liste-photos')

--- VALIDATION DE FICHIER ---

from django.core.exceptions import ValidationError

def valider_image(valeur):
    limite_mb = 5
    if valeur.size > limite_mb * 1024 * 1024:
        raise ValidationError(f"L'image ne doit pas dépasser {limite_mb} Mo.")

image = models.ImageField(upload_to='photos/', validators=[valider_image])

================================================================================
10. LA SÉCURITÉ
================================================================================

--- PARAMÈTRES ESSENTIELS (settings.py) ---

# Ne jamais committer la clé secrète !
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'clé-de-dev-seulement')

DEBUG = False  # JAMAIS True en production

ALLOWED_HOSTS = ['mondomaine.com', 'www.mondomaine.com']

# HTTPS
SECURE_SSL_REDIRECT = True             # Rediriger HTTP -> HTTPS
SESSION_COOKIE_SECURE = True           # Cookie de session en HTTPS uniquement
CSRF_COOKIE_SECURE = True              # Cookie CSRF en HTTPS uniquement
SECURE_HSTS_SECONDS = 31536000        # HSTS : 1 an
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'              # Empêcher l'intégration dans des iframes

--- PROTECTION CSRF ---

# Django inclut une protection CSRF par défaut.
# Dans chaque formulaire POST :
<form method="post">{% csrf_token %}...</form>

# Dans les vues AJAX (via header)
fetch('/api/endpoint/', {
    method: 'POST',
    headers: {
        'X-CSRFToken': getCookie('csrftoken'),
        'Content-Type': 'application/json',
    },
    body: JSON.stringify(data)
});

# Exempter une vue (API stateless avec JWT par exemple)
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def ma_vue_api(request):
    ...

--- PROTECTION XSS ---

# Django échappe automatiquement les variables dans les templates.
# DANGER : {{ valeur|safe }} désactive cette protection !
# N'utiliser |safe que sur du contenu que vous contrôlez totalement.

--- AUTHENTIFICATION ET AUTORISATIONS ---

from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin

# FBV
@login_required(login_url='/connexion/')
def vue_protegee(request):
    ...

@permission_required('myapp.can_publish', raise_exception=True)
def publier(request):
    ...

# CBV
class VueProtegee(LoginRequiredMixin, View):
    login_url = '/connexion/'
    ...

# Vérification manuelle
def ma_vue(request):
    if not request.user.is_authenticated:
        return redirect('login')
    if not request.user.has_perm('myapp.can_publish'):
        return HttpResponseForbidden()
    ...

--- PERMISSIONS PERSONNALISÉES ---

class Article(models.Model):
    ...
    class Meta:
        permissions = [
            ("can_publish", "Peut publier des articles"),
            ("can_feature", "Peut mettre en avant des articles"),
        ]

# Assigner une permission à un utilisateur
from django.contrib.auth.models import Permission
perm = Permission.objects.get(codename='can_publish')
user.user_permissions.add(perm)

# Assigner via un groupe
from django.contrib.auth.models import Group
groupe = Group.objects.get(name='Rédacteurs')
groupe.permissions.add(perm)
user.groups.add(groupe)

--- PROTECTION CONTRE L'INJECTION SQL ---

# Toujours utiliser l'ORM. Si vous écrivez du SQL brut, utilisez les
# paramètres bindés, jamais de formatage de chaîne !

# DANGER (injection SQL possible)
Article.objects.raw(f"SELECT * FROM article WHERE titre = '{titre}'")

# CORRECT
Article.objects.raw("SELECT * FROM article WHERE titre = %s", [titre])

# Ou avec cursor
from django.db import connection
with connection.cursor() as cursor:
    cursor.execute("SELECT * FROM article WHERE titre = %s", [titre])

--- RATE LIMITING ---

# Avec django-ratelimit
pip install django-ratelimit

from ratelimit.decorators import ratelimit

@ratelimit(key='ip', rate='5/m', method='POST', block=True)
def login_view(request):
    ...

--- VARIABLES D'ENVIRONNEMENT ---

pip install python-decouple

# .env
SECRET_KEY=ma-clé-secrète
DATABASE_URL=postgresql://user:pass@localhost/db
DEBUG=False

# settings.py
from decouple import config
SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)

================================================================================
11. LA GESTION DES COOKIES
================================================================================

--- LIRE / ÉCRIRE DES COOKIES ---

# Lire un cookie
def ma_vue(request):
    valeur = request.COOKIES.get('ma_cle', 'valeur_par_defaut')
    ...

# Écrire un cookie
from django.http import HttpResponse

def ma_vue(request):
    response = HttpResponse("OK")
    response.set_cookie(
        'ma_cle',
        'ma_valeur',
        max_age=3600,           # En secondes (1h)
        expires=None,           # Ou un objet datetime
        path='/',
        domain=None,            # Domaine (None = domaine courant)
        secure=True,            # HTTPS uniquement
        httponly=True,          # Inaccessible par JavaScript
        samesite='Lax',         # 'Strict', 'Lax', 'None'
    )
    return response

# Cookie signé (protégé contre la falsification)
response.set_signed_cookie('ma_cle', 'ma_valeur', salt='mon_sel_secret')
valeur = request.get_signed_cookie('ma_cle', salt='mon_sel_secret',
                                   default=None)

# Supprimer un cookie
response.delete_cookie('ma_cle')

--- SESSIONS ---

# settings.py
SESSION_ENGINE = 'django.contrib.sessions.backends.db'  # Par défaut
# Alternatives :
# 'django.contrib.sessions.backends.cache'
# 'django.contrib.sessions.backends.cached_db'
# 'django.contrib.sessions.backends.file'
# 'django.contrib.sessions.backends.signed_cookies'

SESSION_COOKIE_AGE = 1209600   # 2 semaines (en secondes)
SESSION_COOKIE_NAME = 'sessionid'
SESSION_SAVE_EVERY_REQUEST = False

# Utilisation dans les vues
def ma_vue(request):
    # Écrire
    request.session['panier'] = {'article_id': 1, 'quantite': 2}
    request.session.modified = True  # Forcer la sauvegarde

    # Lire
    panier = request.session.get('panier', {})

    # Supprimer une clé
    if 'panier' in request.session:
        del request.session['panier']

    # Vider toute la session
    request.session.flush()

    # Changer la clé de session (après login pour éviter fixation de session)
    request.session.cycle_key()

================================================================================
12. LA CRÉATION D'UN PROJET
================================================================================

--- INSTALLER DJANGO ---

python -m venv venv
source venv/bin/activate          # Linux/Mac
venv\Scripts\activate             # Windows
pip install django

--- CRÉER UN PROJET ---

django-admin startproject monprojet
cd monprojet

--- STRUCTURE GÉNÉRÉE ---

monprojet/
├── manage.py
└── monprojet/
    ├── __init__.py
    ├── settings.py       # Configuration
    ├── urls.py           # URLs racine
    ├── asgi.py           # ASGI (async)
    └── wsgi.py           # WSGI (Gunicorn)

--- SETTINGS DE BASE (settings.py) ---

from pathlib import Path
import os
from decouple import config

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost').split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Vos apps :
    'myapp',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'monprojet.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

LANGUAGE_CODE = 'fr-fr'
TIME_ZONE = 'Europe/Paris'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = '/connexion/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'

--- URLS RACINE ---

# monprojet/urls.py

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('myapp.urls')),
    path('accounts/', include('django.contrib.auth.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

================================================================================
13. LA CRÉATION D'UNE NOUVELLE APPLICATION
================================================================================

--- CRÉER L'APPLICATION ---

python manage.py startapp monapp

--- STRUCTURE GÉNÉRÉE ---

monapp/
├── __init__.py
├── admin.py          # Enregistrement dans l'admin
├── apps.py           # Configuration de l'app
├── migrations/
│   └── __init__.py
├── models.py
├── tests.py
├── views.py
└── urls.py           # À créer manuellement

--- ENREGISTRER DANS INSTALLED_APPS ---

# settings.py
INSTALLED_APPS = [
    ...
    'monapp.apps.MonappConfig',  # Ou simplement 'monapp'
]

--- apps.py ---

from django.apps import AppConfig

class MonappConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'monapp'
    verbose_name = 'Mon Application'

    def ready(self):
        import monapp.signals  # Charger les signaux au démarrage

--- URLS DE L'APPLICATION ---

# monapp/urls.py

from django.urls import path
from . import views

app_name = 'monapp'  # Namespace pour les URLs

urlpatterns = [
    path('', views.ArticleListView.as_view(), name='liste'),
    path('<slug:slug>/', views.ArticleDetailView.as_view(), name='detail'),
    path('creer/', views.ArticleCreateView.as_view(), name='creer'),
    path('<slug:slug>/modifier/', views.ArticleUpdateView.as_view(), name='modifier'),
    path('<slug:slug>/supprimer/', views.ArticleDeleteView.as_view(), name='supprimer'),
]

# Dans les templates : {% url 'monapp:liste' %}

--- ADMIN ---

# monapp/admin.py

from django.contrib import admin
from .models import Article, Categorie, Tag

@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display    = ['titre', 'auteur', 'statut', 'publie', 'date_creation']
    list_filter     = ['statut', 'publie', 'categorie']
    search_fields   = ['titre', 'contenu', 'auteur__username']
    prepopulated_fields = {'slug': ('titre',)}
    readonly_fields = ['date_creation', 'date_modification']
    list_editable   = ['publie']
    date_hierarchy  = 'date_creation'
    ordering        = ['-date_creation']
    filter_horizontal = ['tags']

    fieldsets = [
        ('Contenu', {'fields': ['titre', 'slug', 'contenu', 'resume']}),
        ('Publication', {'fields': ['auteur', 'categorie', 'tags', 'statut', 'publie']}),
        ('Médias', {'fields': ['image']}),
        ('Dates', {'fields': ['date_creation', 'date_modification'],
                   'classes': ['collapse']}),
    ]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not request.user.is_superuser:
            return qs.filter(auteur=request.user)
        return qs

admin.site.register(Categorie)
admin.site.register(Tag)

admin.site.site_header = "Administration de Mon Site"
admin.site.site_title  = "Mon Site Admin"
admin.site.index_title = "Tableau de bord"

================================================================================
14. LES API (CRÉATION ET INTÉGRATION)
================================================================================

--- AVEC DJANGO REST FRAMEWORK (DRF) ---

pip install djangorestframework

# settings.py
INSTALLED_APPS = [..., 'rest_framework']

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/day',
        'user': '1000/day',
    },
}

--- SÉRIALISEURS (serializers.py) ---

from rest_framework import serializers
from .models import Article, Categorie

class CategorieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categorie
        fields = ['id', 'nom', 'slug']

class ArticleSerializer(serializers.ModelSerializer):
    auteur_nom  = serializers.CharField(source='auteur.get_full_name', read_only=True)
    categorie   = CategorieSerializer(read_only=True)
    categorie_id = serializers.PrimaryKeyRelatedField(
        queryset=Categorie.objects.all(), source='categorie', write_only=True
    )

    class Meta:
        model = Article
        fields = ['id', 'titre', 'slug', 'contenu', 'auteur_nom',
                  'categorie', 'categorie_id', 'publie', 'date_creation']
        read_only_fields = ['slug', 'date_creation']

    def validate_titre(self, valeur):
        if len(valeur) < 5:
            raise serializers.ValidationError("Le titre doit faire au moins 5 caractères.")
        return valeur

    def create(self, validated_data):
        validated_data['auteur'] = self.context['request'].user
        return super().create(validated_data)

--- VUES API (views.py) ---

from rest_framework import generics, viewsets, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView

# ViewSet complet (CRUD automatique)
class ArticleViewSet(viewsets.ModelViewSet):
    queryset = Article.objects.filter(publie=True)
    serializer_class = ArticleSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        categorie = self.request.query_params.get('categorie')
        if categorie:
            qs = qs.filter(categorie__slug=categorie)
        return qs

    def perform_create(self, serializer):
        serializer.save(auteur=self.request.user)

# Vues génériques
class ArticleListCreateView(generics.ListCreateAPIView):
    queryset = Article.objects.filter(publie=True)
    serializer_class = ArticleSerializer

class ArticleDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Article.objects.all()
    serializer_class = ArticleSerializer
    lookup_field = 'slug'

# Vue API basique avec @api_view
@api_view(['GET', 'POST'])
@permission_classes([permissions.IsAuthenticated])
def articles_vue(request):
    if request.method == 'GET':
        articles = Article.objects.all()
        serializer = ArticleSerializer(articles, many=True)
        return Response(serializer.data)
    elif request.method == 'POST':
        serializer = ArticleSerializer(data=request.data,
                                       context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

--- URLS API ---

from rest_framework.routers import DefaultRouter
from django.urls import path, include
from .views import ArticleViewSet, ArticleListCreateView

router = DefaultRouter()
router.register(r'articles', ArticleViewSet, basename='article')

urlpatterns = [
    path('api/v1/', include(router.urls)),
    path('api/v1/articles/', ArticleListCreateView.as_view()),
    path('api/v1/auth/', include('rest_framework.urls')),
]

--- AUTHENTIFICATION PAR TOKEN ---

# settings.py -> INSTALLED_APPS -> 'rest_framework.authtoken'

python manage.py migrate

# Générer un token pour un utilisateur
from rest_framework.authtoken.models import Token
token, created = Token.objects.get_or_create(user=user)

# Vue de login pour obtenir le token
from rest_framework.authtoken.views import obtain_auth_token
path('api/token/', obtain_auth_token)

# Utilisation côté client :
# Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4f

--- JWT AVEC SIMPLEJWT ---

pip install djangorestframework-simplejwt

# settings.py
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
}

# urls.py
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
path('api/token/', TokenObtainPairView.as_view()),
path('api/token/refresh/', TokenRefreshView.as_view()),

--- CONSOMMER UNE API EXTERNE ---

import requests

def obtenir_meteo(ville):
    url = f"https://api.openweathermap.org/data/2.5/weather"
    params = {'q': ville, 'appid': 'VOTRE_CLÉ', 'units': 'metric', 'lang': 'fr'}
    try:
        response = requests.get(url, params=params, timeout=5)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Erreur API : {e}")
        return None

--- CORS (pour les frontends séparés) ---

pip install django-cors-headers

# settings.py
INSTALLED_APPS = [..., 'corsheaders']
MIDDLEWARE = ['corsheaders.middleware.CorsMiddleware', ...]

CORS_ALLOWED_ORIGINS = [
    "https://monfrontend.com",
    "http://localhost:3000",
]
# Ou pour tout autoriser (dev seulement) :
# CORS_ALLOW_ALL_ORIGINS = True

================================================================================
15. LE CHIFFREMENT
================================================================================

--- HACHAGE DES MOTS DE PASSE ---

# Django utilise PBKDF2 par défaut. Configuration dans settings.py :
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.Argon2PasswordHasher',   # Recommandé
    'django.contrib.auth.hashers.BCryptSHA256PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher',
]

pip install argon2-cffi bcrypt

# Manuellement
from django.contrib.auth.hashers import make_password, check_password

hache = make_password('monmotdepasse')
est_valide = check_password('monmotdepasse', hache)  # True

--- CHIFFREMENT SYMÉTRIQUE AVEC CRYPTOGRAPHY ---

pip install cryptography

from cryptography.fernet import Fernet

# Générer une clé (à stocker de façon sécurisée, pas dans le code)
cle = Fernet.generate_key()  # -> bytes
f = Fernet(cle)

# Chiffrer
message = b"donnee confidentielle"
chiffre = f.encrypt(message)

# Déchiffrer
clair = f.decrypt(chiffre)

--- CHIFFREMENT DES CHAMPS (django-encrypted-fields) ---

pip install django-encrypted-fields

from encrypted_fields.fields import EncryptedCharField

class ProfilMedical(models.Model):
    patient      = models.OneToOneField(User, on_delete=models.CASCADE)
    numero_secu  = EncryptedCharField(max_length=20)
    diagnostic   = EncryptedCharField(max_length=500)

--- SIGNATURES ET TOKENS ---

# Django fournit des tokens signés via signing
from django.core import signing

# Signer une valeur
token = signing.dumps({'user_id': 42}, salt='email-confirm')

# Vérifier (expire après max_age secondes)
try:
    data = signing.loads(token, salt='email-confirm', max_age=3600)
except signing.SignatureExpired:
    print("Token expiré")
except signing.BadSignature:
    print("Token invalide")

# Token de réinitialisation de mot de passe
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

token = default_token_generator.make_token(user)
uid   = urlsafe_base64_encode(force_bytes(user.pk))

--- SSL/TLS ---

# En production, configurer Nginx pour gérer SSL avec Let's Encrypt.
# Certbot (Nginx) :
# sudo certbot --nginx -d mondomaine.com -d www.mondomaine.com

# Dans Django :
SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

================================================================================
16. GESTION DE MYSQL
================================================================================

--- INSTALLATION ---

pip install mysqlclient
# ou
pip install PyMySQL  # Pure Python, plus simple à installer

# Pour PyMySQL, ajouter dans __init__.py du projet :
import pymysql
pymysql.install_as_MySQLdb()

--- CONFIGURATION ---

# settings.py
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME':     config('DB_NAME', default='mabase'),
        'USER':     config('DB_USER', default='root'),
        'PASSWORD': config('DB_PASSWORD', default=''),
        'HOST':     config('DB_HOST', default='localhost'),
        'PORT':     config('DB_PORT', default='3306'),
        'OPTIONS': {
            'charset': 'utf8mb4',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
        },
        'CONN_MAX_AGE': 60,  # Connexions persistantes (secondes)
    }
}

--- CRÉER LA BASE ET L'UTILISATEUR (MySQL CLI) ---

CREATE DATABASE mabase CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'monuser'@'localhost' IDENTIFIED BY 'motdepasse';
GRANT ALL PRIVILEGES ON mabase.* TO 'monuser'@'localhost';
FLUSH PRIVILEGES;

--- OPTIMISATIONS MYSQL ---

# Index dans les modèles
class Article(models.Model):
    titre = models.CharField(max_length=200, db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=['titre', '-date_creation']),
        ]

# Connexions persistantes
CONN_MAX_AGE = 300  # 5 minutes

# Utiliser InnoDB (par défaut dans MySQL 5.7+)

--- BACKUP MYSQL ---

mysqldump -u monuser -p mabase > backup.sql
mysql -u monuser -p mabase < backup.sql

================================================================================
17. GESTION DE SQLITE
================================================================================

SQLite est la base par défaut de Django, idéale pour le développement.

--- CONFIGURATION ---

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
        'OPTIONS': {
            'timeout': 20,  # Secondes avant erreur "database is locked"
        }
    }
}

--- OPTIMISATIONS SQLITE ---

# settings.py
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
        'OPTIONS': {
            'timeout': 20,
        },
        'TEST': {
            'NAME': ':memory:',  # Tests en mémoire (plus rapides)
        },
    }
}

# Activer WAL mode pour de meilleures performances
from django.db.backends.signals import connection_created

def activer_wal(sender, connection, **kwargs):
    if connection.vendor == 'sqlite':
        connection.cursor().execute('PRAGMA journal_mode=WAL;')
        connection.cursor().execute('PRAGMA synchronous=NORMAL;')
        connection.cursor().execute('PRAGMA cache_size=10000;')

connection_created.connect(activer_wal)

--- SQLITE EN PRODUCTION ---

SQLite convient pour de petits sites (<100k requêtes/jour) avec peu d'écriture.
Limitations :
- Pas de support multi-processus en écriture (Gunicorn avec workers=1 seulement)
- Pas de types de données avancés (JSON, Array)
- Pour les sites à fort trafic, préférer PostgreSQL ou MySQL

--- OUTILS SQLITE ---

# Accéder à la base en ligne de commande
sqlite3 db.sqlite3

# Commandes utiles
.tables               # Lister les tables
.schema myapp_article # Structure d'une table
.mode column
.headers on
SELECT * FROM myapp_article LIMIT 5;
.quit

# Backup
sqlite3 db.sqlite3 ".backup backup.sqlite3"

================================================================================
18. LIEN AVEC NGINX VIA GUNICORN
================================================================================

--- ARCHITECTURE ---

Internet -> Nginx (port 80/443) -> Gunicorn (port 8000/socket Unix) -> Django

Nginx : serveur web rapide qui gère :
  - Les connexions SSL/TLS
  - Les fichiers statiques et médias
  - Le proxy vers Gunicorn
  - La compression (gzip)
  - Le rate limiting

Gunicorn : serveur WSGI Python qui gère :
  - L'exécution de Django
  - La gestion des workers

--- INSTALLATION ---

pip install gunicorn
sudo apt install nginx

--- CONFIGURATION GUNICORN ---

# /etc/systemd/system/monprojet.service

[Unit]
Description=Gunicorn daemon pour monprojet
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/monprojet
ExecStart=/var/www/monprojet/venv/bin/gunicorn \
    --workers 3 \
    --bind unix:/run/monprojet.sock \
    --access-logfile /var/log/gunicorn/access.log \
    --error-logfile /var/log/gunicorn/error.log \
    --log-level warning \
    --timeout 120 \
    monprojet.wsgi:application
Restart=always
RestartSec=5
StandardOutput=syslog
StandardError=syslog
SyslogIdentifier=gunicorn

[Install]
WantedBy=multi-user.target

sudo systemctl daemon-reload
sudo systemctl enable monprojet
sudo systemctl start monprojet
sudo systemctl status monprojet

--- CONFIGURATION NGINX ---

# /etc/nginx/sites-available/monprojet

server {
    listen 80;
    server_name mondomaine.com www.mondomaine.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name mondomaine.com www.mondomaine.com;

    # SSL
    ssl_certificate     /etc/letsencrypt/live/mondomaine.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/mondomaine.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
    ssl_session_cache shared:SSL:10m;

    # Logs
    access_log /var/log/nginx/monprojet_access.log;
    error_log  /var/log/nginx/monprojet_error.log;

    # Taille max d'upload
    client_max_body_size 20M;

    # Fichiers statiques (Django collectstatic)
    location /static/ {
        alias /var/www/monprojet/staticfiles/;
        expires 30d;
        add_header Cache-Control "public, immutable";
        gzip_static on;
    }

    # Fichiers médias
    location /media/ {
        alias /var/www/monprojet/media/;
        expires 7d;
        add_header Cache-Control "public";
    }

    # Proxy vers Gunicorn
    location / {
        proxy_pass http://unix:/run/monprojet.sock;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120;
        proxy_connect_timeout 120;
        proxy_redirect off;

        # Buffers
        proxy_buffering on;
        proxy_buffer_size 128k;
        proxy_buffers 4 256k;
    }

    # Sécurité
    add_header X-Content-Type-Options nosniff;
    add_header X-Frame-Options DENY;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
}

# Activer le site
sudo ln -s /etc/nginx/sites-available/monprojet /etc/nginx/sites-enabled/
sudo nginx -t        # Tester la configuration
sudo systemctl reload nginx

--- SETTINGS DJANGO POUR PRODUCTION ---

# settings.py
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

--- ROUTAGE NGINX (EXPLICATIONS) ---

location /static/ {...}   # Route exacte : sert les fichiers statiques
location /media/  {...}   # Route exacte : sert les médias
location /        {...}   # Route par défaut : proxy vers Gunicorn

# Ordre de priorité Nginx :
# 1. Correspondance exacte (=)
# 2. Correspondance de préfixe prioritaire (^~)
# 3. Correspondance regex (~ ou ~*)
# 4. Correspondance de préfixe normale

--- FICHIER .DSL / CONFIGURATION AVANCÉE ---

# Rate limiting dans Nginx
limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;

server {
    ...
    location /api/ {
        limit_req zone=api burst=20 nodelay;
        proxy_pass http://unix:/run/monprojet.sock;
        ...
    }
}

# Compression gzip
gzip on;
gzip_types text/plain text/css application/json application/javascript
           text/xml application/xml application/xml+rss text/javascript;
gzip_min_length 1000;
gzip_comp_level 6;

# Cache des assets
proxy_cache_path /var/cache/nginx levels=1:2 keys_zone=django_cache:10m
                 max_size=1g inactive=60m;

================================================================================
19. OPTIONS CMD GUNICORN
================================================================================

gunicorn [OPTIONS] module:application

--- WORKERS ET CONCURRENCE ---

--workers N             # Nombre de workers (recommandé : 2*CPU+1)
                        # Ex: 4 CPU -> 9 workers
--worker-class CLASS    # Type de worker :
                        #   sync (défaut)
                        #   gevent (async, pip install gevent)
                        #   eventlet (pip install eventlet)
                        #   gthread (threads)
                        #   uvicorn.workers.UvicornWorker (ASGI)
--threads N             # Threads par worker (avec gthread)
--worker-connections N  # Connexions max par worker async (défaut: 1000)

--- BINDING ---

--bind ADDRESS          # Adresse d'écoute
                        # Ex: 0.0.0.0:8000
                        # Ex: unix:/run/gunicorn.sock
--backlog N             # File d'attente de connexions (défaut: 2048)

--- TIMEOUTS ---

--timeout N             # Timeout worker (secondes, défaut: 30)
--graceful-timeout N    # Délai d'arrêt gracieux (défaut: 30)
--keep-alive N          # Keep-alive HTTP (défaut: 2)

--- LOGS ---

--access-logfile FILE   # Fichier de log d'accès (- pour stdout)
--error-logfile FILE    # Fichier de log d'erreurs
--log-level LEVEL       # debug, info, warning, error, critical
--log-file FILE         # Fichier de log principal
--access-logformat FMT  # Format des logs d'accès
--capture-output        # Rediriger stdout/stderr vers les logs

--- PROCESSUS ---

--daemon                # Lancer en arrière-plan (déconseillé avec systemd)
--pidfile FILE          # Fichier PID
--user USER             # Utilisateur Unix
--group GROUP           # Groupe Unix
--umask MASK            # umask pour les fichiers créés

--- RECHARGEMENT ---

--reload                # Recharger auto si le code change (dev seulement)
--reload-engine ENGINE  # Moteur de détection : auto, poll, inotify
--preload               # Charger l'app avant de forker (économise mémoire)
--max-requests N        # Redémarrer un worker après N requêtes
--max-requests-jitter N # Jitter aléatoire sur max-requests

--- SÉCURITÉ ---

--limit-request-line N          # Taille max de la ligne de requête
--limit-request-fields N        # Nb max de headers (défaut: 100)
--limit-request-field_size N    # Taille max d'un header
--forwarded-allow-ips IPs       # IPs autorisées à envoyer X-Forwarded-*

--- EXEMPLE DE COMMANDE COMPLÈTE ---

gunicorn monprojet.wsgi:application \
    --workers 5 \
    --worker-class gevent \
    --worker-connections 1000 \
    --bind unix:/run/monprojet.sock \
    --timeout 120 \
    --graceful-timeout 30 \
    --max-requests 1000 \
    --max-requests-jitter 50 \
    --preload \
    --access-logfile /var/log/gunicorn/access.log \
    --error-logfile /var/log/gunicorn/error.log \
    --log-level warning \
    --user www-data \
    --group www-data

--- FICHIER DE CONFIGURATION GUNICORN ---

# gunicorn.conf.py (dans le dossier du projet)

import multiprocessing

workers          = multiprocessing.cpu_count() * 2 + 1
worker_class     = 'sync'
threads          = 2
bind             = 'unix:/run/monprojet.sock'
timeout          = 120
graceful_timeout = 30
max_requests     = 1000
max_requests_jitter = 50
preload_app      = True
accesslog        = '/var/log/gunicorn/access.log'
errorlog         = '/var/log/gunicorn/error.log'
loglevel         = 'warning'
user             = 'www-data'
group            = 'www-data'

# Lancement avec ce fichier :
# gunicorn -c gunicorn.conf.py monprojet.wsgi:application

================================================================================
20. STANDARDS DE PRODUCTION
================================================================================

--- CHECKLIST DE DÉPLOIEMENT ---

[✓] DEBUG = False
[✓] SECRET_KEY depuis variable d'environnement
[✓] ALLOWED_HOSTS configuré
[✓] Base de données de production (PostgreSQL/MySQL)
[✓] python manage.py check --deploy (0 erreur)
[✓] python manage.py collectstatic
[✓] python manage.py migrate
[✓] SSL/TLS configuré (Let's Encrypt)
[✓] SECURE_SSL_REDIRECT = True
[✓] SESSION_COOKIE_SECURE = True
[✓] CSRF_COOKIE_SECURE = True
[✓] SECURE_HSTS_SECONDS configuré
[✓] Logs configurés
[✓] Sauvegardes automatiques
[✓] Monitoring configuré
[✓] Firewall configuré

--- STRUCTURE DE SETTINGS PAR ENVIRONNEMENT ---

monprojet/settings/
├── __init__.py
├── base.py         # Paramètres communs
├── development.py  # Dev : DEBUG=True, SQLite, etc.
└── production.py   # Prod : sécurité, base de données, etc.

# base.py
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# development.py
from .base import *
DEBUG = True
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', ...}}

# production.py
from .base import *
DEBUG = False
ALLOWED_HOSTS = ['mondomaine.com']
DATABASES = {...}  # MySQL ou PostgreSQL

# Lancement :
# export DJANGO_SETTINGS_MODULE=monprojet.settings.production
# ou dans le service systemd :
# Environment="DJANGO_SETTINGS_MODULE=monprojet.settings.production"

--- LOGGING EN PRODUCTION ---

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'ERROR',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/var/log/django/error.log',
            'maxBytes': 10 * 1024 * 1024,  # 10 MB
            'backupCount': 5,
            'formatter': 'verbose',
        },
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['file', 'console'],
        'level': 'WARNING',
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'ERROR',
            'propagate': True,
        },
        'myapp': {
            'handlers': ['file'],
            'level': 'WARNING',
            'propagate': False,
        },
    },
}

# Utilisation dans le code
import logging
logger = logging.getLogger(__name__)

logger.debug("Message de debug")
logger.info("Information")
logger.warning("Avertissement")
logger.error("Erreur")
logger.critical("Critique")
logger.exception("Erreur avec traceback")  # Dans un bloc except

--- CACHE EN PRODUCTION ---

pip install django-redis

# settings.py
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        },
        'TIMEOUT': 300,  # 5 minutes
    }
}

# Utilisation
from django.core.cache import cache

cache.set('cle', 'valeur', timeout=600)
valeur = cache.get('cle', 'defaut')
cache.delete('cle')

# Décorateur
from django.views.decorators.cache import cache_page

@cache_page(60 * 15)  # 15 minutes
def ma_vue(request):
    ...

--- CELERY (TÂCHES ASYNCHRONES) ---

pip install celery redis

# monprojet/celery.py
import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'monprojet.settings.production')
app = Celery('monprojet')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

# settings.py
CELERY_BROKER_URL = 'redis://localhost:6379/0'
CELERY_RESULT_BACKEND = 'redis://localhost:6379/0'

# myapp/tasks.py
from celery import shared_task

@shared_task
def envoyer_email_async(destinataire, sujet, contenu):
    from django.core.mail import send_mail
    send_mail(sujet, contenu, 'from@exemple.com', [destinataire])

# Appel dans une vue
envoyer_email_async.delay('user@exemple.com', 'Bienvenue', 'Merci !')

================================================================================
21. ASTUCES ET BONNES PRATIQUES
================================================================================

--- PERFORMANCE ---

# 1. Utilisez select_related et prefetch_related
# Mauvais (N+1 requêtes)
for commentaire in Commentaire.objects.all():
    print(commentaire.article.titre)

# Bon (2 requêtes au total)
for commentaire in Commentaire.objects.select_related('article'):
    print(commentaire.article.titre)

# 2. Utilisez only() et defer() pour sélectionner des champs
Article.objects.only('titre', 'date_creation')   # Uniquement ces champs
Article.objects.defer('contenu')                  # Tous sauf contenu

# 3. Utilisez values() ou values_list() quand vous n'avez pas besoin d'objets
Article.objects.values('id', 'titre')           # Liste de dicts
Article.objects.values_list('id', flat=True)    # Liste de valeurs

# 4. Évitez count() si vous avez déjà évalué le queryset
articles = Article.objects.all()
len(articles)  # Mieux que articles.count() si déjà chargé

# 5. Utilisez exists() plutôt que count() > 0
if Article.objects.filter(titre="X").exists():  # Plus rapide
    pass

# 6. Indexez correctement vos champs fréquemment filtrés
class Meta:
    indexes = [models.Index(fields=['slug', 'statut'])]

--- SÉCURITÉ ---

# 1. Validez toujours les données utilisateur via des formulaires ou sérialiseurs
# 2. N'utilisez jamais eval() ou exec() sur des données utilisateur
# 3. Utilisez des signed cookies pour les données sensibles côté client
# 4. Réinitialisez la clé de session après login
request.session.cycle_key()

# 5. Protégez les vues d'admin avec 2FA
pip install django-otp

# 6. Auditez vos dépendances régulièrement
pip install pip-audit
pip-audit

--- QUALITÉ DU CODE ---

# 1. Structure de projet recommandée
monprojet/
├── manage.py
├── requirements/
│   ├── base.txt
│   ├── development.txt
│   └── production.txt
├── monprojet/
│   ├── settings/
│   │   ├── base.py
│   │   ├── development.py
│   │   └── production.py
│   ├── urls.py
│   └── wsgi.py
├── apps/
│   └── myapp/
│       ├── models.py
│       ├── views.py
│       ├── urls.py
│       ├── forms.py
│       ├── admin.py
│       ├── serializers.py
│       ├── services.py         # Logique métier
│       ├── selectors.py        # Requêtes ORM complexes
│       └── tests/
│           ├── test_models.py
│           ├── test_views.py
│           └── test_forms.py
├── templates/
├── static/
└── media/

# 2. Séparez la logique métier dans des services
# views.py : redirige vers des fonctions de service
# services.py : logique métier (création, envoi d'email, etc.)
# selectors.py : requêtes ORM (lecture)

# 3. Écrivez des tests
from django.test import TestCase, Client
from django.contrib.auth.models import User
from .models import Article

class ArticleTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('test', password='test')
        self.article = Article.objects.create(
            titre="Test",
            contenu="Contenu test",
            auteur=self.user,
            publie=True
        )

    def test_article_str(self):
        self.assertEqual(str(self.article), "Test")

    def test_article_publie(self):
        self.assertTrue(self.article.publie)

class ArticleViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user('test', password='test')

    def test_liste_articles(self):
        response = self.client.get('/articles/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'myapp/liste.html')

    def test_creer_article_authentifie(self):
        self.client.login(username='test', password='test')
        response = self.client.post('/articles/creer/', {
            'titre': 'Mon article',
            'contenu': 'Contenu',
        })
        self.assertEqual(response.status_code, 302)

# Lancer les tests
python manage.py test
python manage.py test myapp
python manage.py test --verbosity 2
python manage.py test --keepdb  # Garde la BD de test entre les runs

--- DÉBOGAGE ---

# 1. Django Debug Toolbar (dev)
pip install django-debug-toolbar

# 2. PDB dans le code
import pdb; pdb.set_trace()  # Point d'arrêt
# Ou Python 3.7+ :
breakpoint()

# 3. Afficher les requêtes SQL
from django.db import connection
print(connection.queries)
print(len(connection.queries))

# 4. Voir les requêtes en temps réel (dev)
import logging
logging.getLogger('django.db.backends').setLevel(logging.DEBUG)

# 5. Shell pour tester
python manage.py shell
>>> from myapp.models import Article
>>> Article.objects.all()

--- COMMANDES UTILES AU QUOTIDIEN ---

# Réinitialiser les migrations d'une app (dev seulement)
python manage.py migrate myapp zero
rm myapp/migrations/0*.py
python manage.py makemigrations myapp
python manage.py migrate myapp

# Exporter toutes les données
python manage.py dumpdata --indent 2 > all_data.json

# Exporter une seule app
python manage.py dumpdata myapp --indent 2 > myapp_data.json

# Charger des données
python manage.py loaddata myapp_data.json

# Vérifier la configuration pour la production
python manage.py check --deploy

# Voir les URLs disponibles
python manage.py show_urls  # Avec django-extensions

# Profiler les requêtes
python manage.py shell
>>> from django.test.utils import CaptureQueriesContext
>>> from django.db import connection

--- PACKAGES RECOMMANDÉS ---

# Production
django-environ ou python-decouple   # Variables d'environnement
gunicorn                            # Serveur WSGI
whitenoise                          # Servir les statiques simplement
django-storages + boto3             # Stocker médias sur S3
django-redis                        # Cache Redis
celery + redis                      # Tâches asynchrones
sentry-sdk                          # Suivi des erreurs

# Développement
django-debug-toolbar                # Barre de debug
django-extensions                   # Commandes et utilitaires bonus
factory-boy                         # Fixtures pour les tests
pytest-django                       # Tests avec pytest

# API
djangorestframework                 # API REST
djangorestframework-simplejwt       # JWT
django-cors-headers                 # CORS
drf-spectacular                     # Documentation OpenAPI/Swagger

# Formulaires et UI
django-crispy-forms                 # Formulaires stylisés
django-widget-tweaks                # Modifier les widgets dans les templates

# Admin
django-admin-rangefilter            # Filtres par plage de dates
django-import-export                # Import/export Excel/CSV dans l'admin

================================================================================
FIN DU COURS COMPLET DJANGO
================================================================================

Ce document couvre les aspects essentiels de Django pour aller du développement
à la production. Pour aller plus loin, consultez la documentation officielle :
https://docs.djangoproject.com/

Bonne programmation !
================================================================================
```
