# 17 — Django : modèles, ORM, migrations et administration

## Modèles
Un **modèle** est une classe Python qui décrit une **table** ; chaque attribut est une **colonne**. L'**ORM** (Object-Relational Mapper) traduit les objets Python en requêtes SQL.

`blog/models.py`
```python
from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Categorie(models.Model):
    nom = models.CharField("nom", max_length=80, unique=True)
    slug = models.SlugField(unique=True)

    class Meta:
        verbose_name = "catégorie"
        ordering = ["nom"]

    def __str__(self):
        return self.nom


class Article(models.Model):
    class Statut(models.TextChoices):
        BROUILLON = "brouillon", "Brouillon"
        PUBLIE = "publie", "Publié"

    titre = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    contenu = models.TextField()
    statut = models.CharField(max_length=10, choices=Statut.choices, default=Statut.BROUILLON)
    cree_le = models.DateTimeField(default=timezone.now)
    modifie_le = models.DateTimeField(auto_now=True)
    image = models.ImageField(upload_to="articles/", blank=True)    # nécessite Pillow
    auteur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="articles")
    categorie = models.ForeignKey(Categorie, on_delete=models.SET_NULL, null=True, blank=True, related_name="articles")
    tags = models.ManyToManyField("Tag", blank=True, related_name="articles")

    class Meta:
        ordering = ["-cree_le"]
        indexes = [models.Index(fields=["statut", "-cree_le"])]

    def __str__(self):
        return self.titre

    def get_absolute_url(self):
        return reverse("blog:detail", kwargs={"slug": self.slug})


class Tag(models.Model):
    nom = models.CharField(max_length=40, unique=True)
    def __str__(self):
        return self.nom
```

### Types de champs courants
| Champ | Usage |
|---|---|
| `CharField(max_length=…)` | texte court |
| `TextField` | texte long |
| `IntegerField`, `PositiveIntegerField`, `FloatField` | nombres |
| `DecimalField(max_digits, decimal_places)` | **argent** (jamais `FloatField`) |
| `BooleanField` | vrai/faux |
| `DateField`, `DateTimeField`, `TimeField` | dates et heures |
| `EmailField`, `URLField`, `SlugField`, `UUIDField` | formats spécifiques |
| `FileField`, `ImageField` | fichiers (voir `MEDIA_ROOT`) |
| `JSONField` | données JSON |
| `ForeignKey`, `OneToOneField`, `ManyToManyField` | relations |

Options : `null=True` (colonne SQL nullable), `blank=True` (peut être vide dans un formulaire), `default`, `unique`, `choices`, `db_index`, `validators`, `help_text`, `verbose_name`.
Pour les champs texte, éviter `null=True` (utiliser `blank=True` avec chaîne vide).

### Relations
- **`ForeignKey` (un à plusieurs)** : un article a **une** catégorie, une catégorie a **plusieurs** articles. `on_delete` : `CASCADE` (supprime aussi), `PROTECT` (interdit), `SET_NULL`, `SET_DEFAULT`.
- **`ManyToManyField`** : un article a plusieurs tags, un tag plusieurs articles.
- **`OneToOneField`** : par exemple un profil lié à un utilisateur.
- Accès inverse : `categorie.articles.all()` (grâce à `related_name`).

## Migrations
Une **migration** est un fichier qui applique à la base les changements des modèles.
```bash
python manage.py makemigrations      # génère les fichiers de migration
python manage.py migrate             # les applique à la base
python manage.py showmigrations
python manage.py sqlmigrate blog 0001   # affiche le SQL
```
- Les fichiers de `migrations/` sont **versionnés dans Git**.
- Ne pas modifier une migration déjà appliquée en production ; en créer une nouvelle.
- Ajouter un champ non nul sur des données existantes : fournir un `default`.

## L'ORM : créer, lire, modifier, supprimer
Dans `python manage.py shell` :
```python
from blog.models import Article, Categorie
from django.contrib.auth import get_user_model
User = get_user_model()
alice = User.objects.create_user("alice", password="motdepasse-solide")

# CREATE
cat = Categorie.objects.create(nom="Python", slug="python")
a = Article(titre="Bonjour", slug="bonjour", contenu="…", auteur=alice, categorie=cat)
a.save()

# READ
Article.objects.all()                              # QuerySet (paresseux)
Article.objects.get(pk=1)                          # exactement un, sinon DoesNotExist / MultipleObjectsReturned
Article.objects.filter(statut="publie")
Article.objects.exclude(statut="brouillon")
Article.objects.filter(titre__icontains="django")  # contient, insensible à la casse
Article.objects.filter(cree_le__year=2026)
Article.objects.filter(auteur__username="alice")   # traverse une relation avec __
Article.objects.order_by("-cree_le")[:5]           # 5 derniers
Article.objects.first(); Article.objects.last()
Article.objects.exists(); Article.objects.count()
Article.objects.values("titre", "statut")          # dictionnaires
Article.objects.values_list("titre", flat=True)

# UPDATE
a.titre = "Bonjour Django"; a.save()
Article.objects.filter(statut="brouillon").update(statut="publie")   # en une requête

# DELETE
a.delete()
Article.objects.filter(statut="brouillon").delete()
```
### Opérateurs de recherche (`champ__opérateur`)
`exact`, `iexact`, `contains`, `icontains`, `startswith`, `endswith`, `in`, `gt`, `gte`, `lt`, `lte`, `range`, `isnull`, `year`, `month`, `date`.

### Requêtes complexes
```python
from django.db.models import Q, F, Count, Avg, Sum, Max

Article.objects.filter(Q(titre__icontains="django") | Q(contenu__icontains="django"))
Article.objects.filter(~Q(statut="brouillon"))
Produit.objects.update(prix=F("prix") * 1.1)                # calcul côté base, sans race condition

Categorie.objects.annotate(nb=Count("articles")).filter(nb__gt=0).order_by("-nb")
Article.objects.aggregate(total=Count("id"), dernier=Max("cree_le"))
```

### Les QuerySets sont paresseux
Aucune requête SQL n'est exécutée avant qu'on **consomme** le résultat (itération, `list()`, `len()`, `[0]`, `bool()`). On peut chaîner les filtres :
```python
qs = Article.objects.filter(statut="publie")
qs = qs.filter(categorie__slug="python").order_by("-cree_le")
print(qs.query)            # voir le SQL généré
```

### Le problème N+1 et son remède
```python
# MAUVAIS : 1 requête + 1 par article pour l'auteur
for a in Article.objects.all():
    print(a.auteur.username)

# BON : jointure en une requête (ForeignKey / OneToOne)
for a in Article.objects.select_related("auteur", "categorie"):
    print(a.auteur.username)

# BON : requête supplémentaire unique pour les relations plusieurs-à-plusieurs / inverses
Article.objects.prefetch_related("tags")
```
Outil : **django-debug-toolbar** pour compter les requêtes.

### Transactions
```python
from django.db import transaction
with transaction.atomic():
    commande.save()
    for ligne in lignes:
        ligne.save()                 # tout réussit ou tout est annulé
```

### Gestionnaires et méthodes personnalisées
```python
class ArticleQuerySet(models.QuerySet):
    def publies(self):
        return self.filter(statut="publie")

class Article(models.Model):
    …
    objects = ArticleQuerySet.as_manager()

Article.objects.publies().filter(categorie__slug="python")
```

### Validation dans le modèle
```python
from django.core.exceptions import ValidationError

class Article(models.Model):
    def clean(self):
        if self.statut == "publie" and len(self.contenu) < 50:
            raise ValidationError("Un article publié doit contenir au moins 50 caractères.")
```
`clean()` est appelé par les formulaires et l'admin, **pas** par `save()` : appeler `full_clean()` si nécessaire.

## Utiliser les modèles dans les vues
```python
from django.shortcuts import render, get_object_or_404
from .models import Article

def liste_articles(request):
    articles = (Article.objects.filter(statut=Article.Statut.PUBLIE)
                .select_related("auteur", "categorie"))
    return render(request, "blog/liste.html", {"articles": articles})

def detail_article(request, slug):
    article = get_object_or_404(Article, slug=slug, statut="publie")   # 404 automatique
    return render(request, "blog/detail.html", {"article": article})
```
Pagination :
```python
from django.core.paginator import Paginator
page = Paginator(articles, 10).get_page(request.GET.get("page"))
```
```django
{% for a in page %}…{% endfor %}
{% if page.has_previous %}<a href="?page={{ page.previous_page_number }}">Précédent</a>{% endif %}
Page {{ page.number }} / {{ page.paginator.num_pages }}
{% if page.has_next %}<a href="?page={{ page.next_page_number }}">Suivant</a>{% endif %}
```

## L'administration Django
```bash
python manage.py createsuperuser
```
`blog/admin.py`
```python
from django.contrib import admin
from .models import Article, Categorie, Tag

@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("titre", "auteur", "statut", "cree_le")
    list_filter = ("statut", "categorie", "cree_le")
    search_fields = ("titre", "contenu")
    prepopulated_fields = {"slug": ("titre",)}
    list_select_related = ("auteur", "categorie")
    date_hierarchy = "cree_le"
    ordering = ("-cree_le",)
    readonly_fields = ("modifie_le",)
    autocomplete_fields = ("categorie",)

    @admin.action(description="Publier les articles sélectionnés")
    def publier(self, request, queryset):
        queryset.update(statut="publie")
    actions = ["publier"]

@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("nom",)}
    search_fields = ("nom",)      # requis pour autocomplete_fields

admin.site.register(Tag)
```
Accès : `http://127.0.0.1:8000/admin/`.
L'admin est un outil **interne** pour le personnel : pour les utilisateurs finaux, construire de vraies pages.

## Fichiers téléversés (media)
`settings.py`
```python
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
```
`config/urls.py` (développement uniquement)
```python
from django.conf import settings
from django.conf.urls.static import static
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```
Installer `Pillow` pour `ImageField`. En production, servir les médias via Nginx ou un stockage objet.

## Autres bases de données
`PostgreSQL` recommandé en production :
```python
DATABASES = {"default": {
    "ENGINE": "django.db.backends.postgresql",
    "NAME": "mabase", "USER": "monuser", "PASSWORD": "…", "HOST": "localhost", "PORT": "5432",
}}
```
(installer `psycopg`). Le code des modèles ne change pas.

## Données de test (fixtures)
```bash
python manage.py dumpdata blog --indent 2 > blog/fixtures/donnees.json
python manage.py loaddata donnees
```

## Erreurs fréquentes
| Erreur | Cause | Correction |
|---|---|---|
| `no such table` | migrations non appliquées | `makemigrations` puis `migrate` |
| `DoesNotExist` | `get()` sans résultat | `get_object_or_404`, ou `filter().first()` |
| Requêtes lentes, nombreuses | N+1 | `select_related`, `prefetch_related` |
| Oublier d'enregistrer l'app | modèle ignoré | `INSTALLED_APPS` |
| `FloatField` pour de l'argent | erreurs d'arrondi | `DecimalField` |
| `blank=True` oublié | champ obligatoire dans les formulaires | l'ajouter |
| `ImageField` sans Pillow | erreur au démarrage | `pip install Pillow` |

## Exercices
1. Modélise un `Produit` (nom, prix `DecimalField`, stock) et une `Commande` avec lignes de commande ; migre ; remplis via l'admin.
2. Dans le shell : produits en rupture, 5 plus chers, chiffre d'affaires par catégorie (`annotate` + `Sum`).
3. Affiche la liste paginée des articles avec `select_related` et vérifie le nombre de requêtes.
