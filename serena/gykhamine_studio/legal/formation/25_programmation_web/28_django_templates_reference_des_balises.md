# 28 — Django templates : référence complète des balises (*tags*)

Une **balise** s'écrit `{% nom arguments %}`. Les balises font ce que les variables ne savent pas faire : **contrôler** le déroulement (`if`, `for`), **structurer** (`extends`, `block`, `include`), **générer** (`url`, `static`, `now`) ou **modifier** le rendu (`autoescape`, `filter`).
Il existe trois familles : les balises **intégrées** (toujours disponibles), les balises des **bibliothèques à charger** (`{% load … %}`) et les balises **personnalisées** (README 24, complété plus bas).

## 1. Balises intégrées : le tableau général
Disponibles partout, **sans** `{% load %}` (sauf `load` lui-même, bien sûr).

| Balise | Rôle | Détails |
|---|---|---|
| `{% if %}` `{% elif %}` `{% else %}` `{% endif %}` | condition | README 22 |
| `{% for %}` `{% empty %}` `{% endfor %}` | boucle | README 23 |
| `{% extends "base.html" %}` | hérite d'un gabarit parent (**1re balise du fichier**) | README 18 |
| `{% block nom %}…{% endblock %}` | zone remplaçable | README 18 |
| `{% include "x.html" with a=1 only %}` | insère un fragment | README 24 |
| `{% url 'nom' arg %}` | génère une URL à partir de son nom | README 16, 25 |
| `{% csrf_token %}` | jeton anti-CSRF (formulaires `POST`) | README 18 |
| `{% with a=b %}…{% endwith %}` | alias temporaire | README 21 |
| `{% load biblio %}` | charge une bibliothèque de balises/filtres | §3 |
| `{% comment %}…{% endcomment %}` | commentaire multiligne | README 21 |
| `{% now "Y" %}` | date/heure actuelles | README 21 |
| `{% firstof a b "x" %}` | première valeur non vide | README 21 |
| `{% cycle 'a' 'b' %}` `{% resetcycle %}` | alterne des valeurs | README 23 |
| `{% ifchanged %}` | contenu affiché seulement si une valeur change | README 23 |
| `{% regroup liste by champ as groupes %}` | regroupe des objets | README 23 |
| `{% autoescape off %}…{% endautoescape %}` | active/désactive l'échappement HTML | README 21 |
| `{% filter %}…{% endfilter %}` | applique des filtres à tout un bloc | §2 |
| `{% spaceless %}…{% endspaceless %}` | supprime les espaces **entre** balises HTML | §2 |
| `{% verbatim %}…{% endverbatim %}` | texte non interprété | README 21 |
| `{% templatetag openblock %}` | écrit littéralement `{%` `%}` `{{` `}}` `{#` `#}` | README 21 |
| `{% widthratio a b 100 %}` | règle de trois (barres de progression) | README 21 |
| `{% lorem 3 p %}` | faux texte pour les maquettes | README 21 |
| `{% debug %}` | affiche le contexte et les modules (développement) | README 21 |
| `{% querystring page=2 %}` | modifie la query string courante (Django 5.1+) | §2 |
| `{% partialdef %}` / `{% partial %}` | fragments nommés **dans** un même fichier (Django 6.0+) | §2 |

## 2. Les balises moins connues, avec exemples

### `{% filter %}` : filtres sur un bloc entier
```django
{% filter upper %}
  Ce paragraphe entier sera en majuscules, {{ nom }} compris.
{% endfilter %}

{% filter lower|truncatechars:60 %}{{ article.titre }}{% endfilter %}
```
Les filtres `escape` et `safe` ne sont **pas** autorisés dans `{% filter %}`.

### `{% spaceless %}` : HTML plus compact
```django
{% spaceless %}
  <ul>
    <li>Un</li>
    <li>Deux</li>
  </ul>
{% endspaceless %}
{# résultat : <ul><li>Un</li><li>Deux</li></ul> #}
```
N'enlève que les espaces **entre** les balises, jamais ceux à l'intérieur du texte. Gain faible : à n'utiliser que dans de rares cas.

### `{% querystring %}` : garder les filtres en changeant de page (Django 5.1+)
```django
<a href="{% querystring page=2 %}">Page 2</a>           {# ?q=riz&page=2 : q est conservé #}
<a href="{% querystring page=None %}">Première page</a> {# retire le paramètre page #}
<a href="{% querystring tri='prix' page=1 %}">Trier par prix</a>
<a href="{% querystring %}">Même page, mêmes paramètres</a>
```
Cette balise remplace avantageusement la balise personnalisée `url_page` du README 18. Depuis Django 6.0, le résultat commence **toujours** par `?`.

### `{% partialdef %}` et `{% partial %}` : fragments dans le même fichier (Django 6.0+)
```django
{# boutique/liste.html #}
{% partialdef carte %}
  <article>
    <h3>{{ produit.nom }}</h3>
    <p>{{ produit.prix }} FCFA</p>
  </article>
{% endpartialdef %}

{% for produit in produits %}
  {% partial carte %}
{% endfor %}
```
- Un *partial* est défini une fois et réutilisable dans le fichier, sans créer un fichier `_carte.html` séparé.
- On peut aussi l'appeler depuis une vue ou un autre template avec la notation `nom_du_template#nom_du_partial` : `render(request, "boutique/liste.html#carte", ctx)` ou `{% include "boutique/liste.html#carte" %}` (pratique pour renvoyer un fragment à HTMX ou à `fetch`).
- Avant Django 6.0, ce besoin se couvrait avec le paquet tiers `django-template-partials` ou avec `{% include %}`.

### `{% include %}` : tous les arguments
```django
{% include "boutique/_carte.html" %}                                  {# contexte complet du parent #}
{% include "boutique/_carte.html" with produit=p badge="Promo" %}     {# ajoute des variables #}
{% include "boutique/_carte.html" with produit=p only %}              {# seules ces variables #}
{% include modele_choisi %}                                           {# nom de fichier dans une variable #}
{% include "boutique/_carte.html" ignore missing %}                   {# pas d'erreur si le fichier manque #}
```

### `{% url %}` : toutes les formes
```django
{% url 'boutique:detail' produit.pk %}               {# arguments positionnels #}
{% url 'boutique:detail' pk=produit.pk %}            {# arguments nommés (plus lisible) #}
{% url 'boutique:liste' as url_liste %}              {# stocke dans une variable #}
{% url 'blog:article' slug=a.slug %}?commentaire=1   {# on ajoute à la main la query string #}
```
- Si le nom n'existe pas, Django lève `NoReverseMatch`, **sauf** avec la forme `as variable` (la variable est alors vide).
- On ne mélange **pas** arguments positionnels et nommés.

### `{% csrf_token %}`
À placer **dans** chaque `<form method="post">` interne. Pour un formulaire qui envoie des données vers un **autre** site : ne **pas** l'inclure (le jeton fuirait).

### `{% load %}` : variantes
```django
{% load static %}                              {# toute la bibliothèque #}
{% load static humanize boutique_extras %}     {# plusieurs à la fois #}
{% load fcfa remise from boutique_extras %}    {# seulement certains filtres/balises #}
```
Le `{% load %}` est **local au fichier** : il ne se transmet pas aux templates enfants (`extends`) ni aux fragments inclus.

## 3. Balises des bibliothèques à charger

### `{% load static %}`
```django
{% load static %}
<link rel="stylesheet" href="{% static 'css/site.css' %}">
<img src="{% static 'img/logo.svg' %}" alt="Logo">
{% static 'css/site.css' as chemin_css %}
{% get_static_prefix as STATIC_PREFIX %}
{% get_media_prefix as MEDIA_PREFIX %}               {# préfixe des fichiers téléversés (MEDIA_URL) #}
```
Les fichiers **téléversés** par les utilisateurs s'affichent avec `{{ produit.image.url }}`, pas avec `{% static %}`.

### `{% load i18n %}` : traduction
```django
{% load i18n %}
{% translate "Bienvenue" %}
{% translate "Bienvenue" as titre %}<h1>{{ titre }}</h1>

{% blocktranslate with nom=user.first_name %}Bonjour {{ nom }}, bienvenue !{% endblocktranslate %}

{% blocktranslate count n=produits|length %}
  {{ n }} produit
{% plural %}
  {{ n }} produits
{% endblocktranslate %}

{% get_current_language as LANGUAGE_CODE %}
{% get_available_languages as LANGUES %}
{% language "en" %}{% translate "Contact" %}{% endlanguage %}
```
(Les anciennes formes `{% trans %}` et `{% blocktrans %}` fonctionnent encore ; préférer `translate` / `blocktranslate`.) Pour que cela marche : `USE_I18N = True`, `LocaleMiddleware`, fichiers `.po` (`makemessages`, `compilemessages`).

### `{% load l10n %}` : localisation des nombres
```django
{% load l10n %}
{{ 1234.5 }}                                   {# 1 234,5 en français #}
{% localize off %}{{ 1234.5 }}{% endlocalize %}   {# 1234.5 : utile pour du JavaScript/CSS #}
{{ valeur|unlocalize }}   {{ valeur|localize }}
```

### `{% load tz %}` : fuseaux horaires
```django
{% load tz %}
{% localtime off %}{{ commande.cree_le }}{% endlocaltime %}    {# affiche en UTC, sans conversion #}
{% timezone "Africa/Brazzaville" %}{{ commande.cree_le }}{% endtimezone %}
{% get_current_timezone as FUSEAU %}
{{ date|localtime }}  {{ date|utc }}  {{ date|timezone:"Europe/Paris" }}
```

### `{% load cache %}` : mettre en cache un fragment
```django
{% load cache %}
{% cache 600 menu_categories %}                              {# 600 secondes #}
  {% for c in categories %}<a href="{{ c.get_absolute_url }}">{{ c.nom }}</a>{% endfor %}
{% endcache %}

{% cache 300 panier user.pk %}…{% endcache %}                {# une copie par utilisateur #}
```
Nécessite un backend de cache configuré (`CACHES`). Ne **jamais** mettre en cache un fragment contenant des données privées sans les différencier par utilisateur (`user.pk`).

### `{% load humanize %}`
Ajouter `django.contrib.humanize` à `INSTALLED_APPS`. Il fournit des **filtres** (`intcomma`, `intword`, `naturalday`, `naturaltime`, `ordinal`, `apnumber`), pas de balises (README 24).

## 4. Créer ses propres balises : le panorama complet
Dossier `templatetags/` + `__init__.py` + `{% load nom_du_module %}` (README 24). Quatre outils :

| Outil | Syntaxe d'utilisation | Quand l'utiliser |
|---|---|---|
| `@register.filter` | `{{ x\|filtre:arg }}` | transformer **une valeur** |
| `@register.simple_tag` | `{% balise a b %}` ou `{% balise a b as var %}` | calculer/renvoyer une valeur ou un petit HTML |
| `@register.inclusion_tag("x.html")` | `{% balise a b %}` | rendre un **fragment** avec ses propres données |
| `@register.simple_block_tag` (Django 5.2+) / `@register.tag` | `{% balise %}…{% endbalise %}` | balise qui **entoure** du contenu |

### `simple_tag`, `takes_context` et `as`
```python
from django import template
register = template.Library()

@register.simple_tag(takes_context=True)
def est_page_courante(context, nom_url):
    from django.urls import reverse
    return context["request"].path == reverse(nom_url)

@register.simple_tag
def somme(*valeurs, **options):                  # nombre libre d'arguments
    total = sum(int(v) for v in valeurs)
    return f"{total} {options.get('unite', '')}".strip()
```
```django
{% est_page_courante 'boutique:liste' as courante %}
{% if courante %}<span>Vous êtes ici</span>{% endif %}
{% somme 10 20 30 unite="FCFA" %}
```

### `inclusion_tag` avec le contexte
```python
@register.inclusion_tag("boutique/_panier_resume.html", takes_context=True)
def panier_resume(context):
    request = context["request"]
    panier = request.session.get("panier", {})
    return {"nb_articles": sum(panier.values())}
```
```django
{% panier_resume %}
```

### Balise qui entoure un bloc (Django 5.2+) : `simple_block_tag`
```python
from django.utils.html import format_html

@register.simple_block_tag
def encadre(contenu, titre="Info"):
    return format_html('<aside class="encadre"><strong>{}</strong>{}</aside>', titre, contenu)
```
```django
{% encadre titre="Astuce" %}
  Pensez à <code>select_related</code>.
{% endencadre %}
```

### Balise compilée classique (toutes les versions) : `@register.tag` + `Node`
Pour contrôler entièrement le rendu (ou si l'on est sur une version antérieure à 5.2) :
```python
from django import template
register = template.Library()

class PourStaffNode(template.Node):
    def __init__(self, nodelist):
        self.nodelist = nodelist                      # le contenu entre début et fin de balise

    def render(self, context):
        user = context.get("user")
        if user and user.is_staff:
            return self.nodelist.render(context)      # rend le contenu enfant
        return ""

@register.tag
def pour_staff(parser, token):
    nodelist = parser.parse(("endpour_staff",))       # lit jusqu'à la balise de fin
    parser.delete_first_token()                       # supprime la balise de fin
    return PourStaffNode(nodelist)
```
```django
{% load boutique_extras %}
{% pour_staff %}
  <a href="{% url 'admin:index' %}">Administration</a>
{% endpour_staff %}
```
Fonctionnement : au **chargement**, `pour_staff()` analyse le template et construit un objet `Node` ; à chaque **rendu**, `Node.render(context)` est appelé et renvoie du texte.

### Bonnes pratiques
- Un nom de balise = un verbe ou un nom court, sans espace.
- Pas de requête lourde, pas d'effet de bord, pas d'écriture en base dans une balise.
- Du HTML renvoyé ? → `format_html`, jamais de concaténation avec des données utilisateur.
- Documenter chaque balise (docstring) : elle devient la documentation de l'équipe.

## 5. Autres usages des balises à connaître
### Commentaires et conditions imbriquées
```django
{% comment "à supprimer après la recette" %}
  <p>Bloc temporaire</p>
{% endcomment %}
```
Le texte après `comment` est une **note** facultative.

### Balises **dans** des attributs HTML
```django
<option value="{{ c.pk }}" {% if c.pk == choisi %}selected{% endif %}>{{ c.nom }}</option>
<input type="checkbox" name="actif" {% if form.actif.value %}checked{% endif %}>
```

### Plusieurs balises sur une même ligne
```django
{% for t in tags %}{{ t }}{% if not forloop.last %}, {% endif %}{% endfor %}
```
Une balise `{% %}` **ne peut pas** s'étendre sur plusieurs lignes (contrairement à un commentaire `{% comment %}`) : tout ce qui est entre `{%` et `%}` doit rester sur **une seule ligne**.

## Erreurs fréquentes
| Erreur | Cause | Correction |
|---|---|---|
| `Invalid block tag on line N: 'xxx'` | `{% load %}` oublié, faute de frappe, ou balise de fin manquante | charger la bibliothèque ; équilibrer `if/endif`, `for/endfor`… |
| `'xxx' is not a registered tag library` | `templatetags/` sans `__init__.py`, app absente d'`INSTALLED_APPS`, serveur non redémarré | corriger et relancer |
| `Unclosed tag on line N` | balise de fin manquante | ajouter `{% endxxx %}` |
| `TemplateSyntaxError: 'extends' must be the first tag` | `{% extends %}` pas en tête | le remonter |
| `{% load %}` hérité attendu mais ignoré | le `load` n'est pas hérité | recharger dans chaque fichier |
| `Reverse for 'x' not found` | nom d'URL ou `app_name` faux | `{% url 'app:nom' %}` |
| `{% partial %}` inconnu | Django < 6.0 | mettre à jour ou utiliser `{% include %}` |
| `{% querystring %}` inconnu | Django < 5.1 | mettre à jour ou utiliser la balise `url_page` |
| Balise multiligne ignorée | `{% … %}` coupé sur plusieurs lignes | tout sur une ligne |

## Exercices
1. Remplis un tableau personnel : pour chaque balise intégrée du §1, écris un exemple de 1 ligne **sans regarder** le cours.
2. Remplace ta balise `url_page` par `{% querystring %}` dans une pagination qui conserve `?q=`.
3. Crée un fragment avec `{% partialdef %}` (Django 6.0) et réutilise-le dans une boucle ; puis appelle-le depuis une vue avec `"liste.html#carte"`.
4. Mets en cache le menu des catégories avec `{% cache %}` pendant 5 minutes et vérifie la réduction du nombre de requêtes.
5. Traduis une page en français et en anglais avec `{% translate %}` et `{% blocktranslate %}`.
6. Écris la balise `{% pour_staff %}…{% endpour_staff %}` avec `Node`, puis la version `simple_block_tag` si tu es en Django 5.2+.
7. Écris une balise `{% somme 10 20 30 %}` qui accepte un nombre libre d'arguments.
