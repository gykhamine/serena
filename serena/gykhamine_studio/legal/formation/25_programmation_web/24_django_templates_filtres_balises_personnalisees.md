# 24 — Django templates : filtres, `include`, `extends` et balises personnalisées

## Qu'est-ce qu'un filtre ?
Un filtre transforme une valeur : `{{ valeur|filtre }}` ou `{{ valeur|filtre:argument }}`.
- Un filtre accepte **au plus un argument**, après `:`.
- On peut **enchaîner** : `{{ titre|lower|capfirst|truncatechars:40 }}` (de gauche à droite).
- Les espaces autour du `|` et du `:` sont interdits : `{{ x|default:"—" }}`.
- Un argument contenant un espace se met entre guillemets.

## Filtres pour le texte
| Filtre | Exemple | Résultat |
|---|---|---|
| `upper` / `lower` | `{{ "Congo"\|upper }}` | `CONGO` |
| `title` | `{{ "mon livre"\|title }}` | `Mon Livre` |
| `capfirst` | `{{ "bonjour"\|capfirst }}` | `Bonjour` |
| `truncatechars:N` | `{{ texte\|truncatechars:20 }}` | coupe à N caractères (ajoute « … ») |
| `truncatewords:N` | `{{ texte\|truncatewords:30 }}` | coupe à N mots |
| `wordcount` | `{{ texte\|wordcount }}` | nombre de mots |
| `cut:" "` | `{{ "a b c"\|cut:" " }}` | `abc` |
| `slugify` | `{{ "Mon Titre !"\|slugify }}` | `mon-titre` |
| `linebreaks` | `{{ texte\|linebreaks }}` | sauts de ligne → `<p>` et `<br>` |
| `linebreaksbr` | `{{ texte\|linebreaksbr }}` | sauts de ligne → `<br>` |
| `striptags` | `{{ html\|striptags }}` | retire les balises HTML |
| `urlize` | `{{ texte\|urlize }}` | transforme les URL en liens |
| `urlencode` | `<a href="?q={{ q\|urlencode }}">` | encode pour une URL |
| `ljust:N` / `rjust:N` / `center:N` | `{{ x\|center:10 }}` | cadrage |

## Filtres pour les nombres
| Filtre | Exemple | Résultat |
|---|---|---|
| `floatformat` | `{{ 3.14159\|floatformat:2 }}` | `3,14` (selon la langue) |
| `floatformat:0` | `{{ 1500.0\|floatformat:0 }}` | `1500` |
| `add` | `{{ 5\|add:3 }}` | `8` (fonctionne aussi pour concaténer des listes/textes) |
| `divisibleby` | `{% if n\|divisibleby:2 %}pair{% endif %}` | vrai/faux |
| `stringformat` | `{{ 7\|stringformat:"03d" }}` | `007` |
| `filesizeformat` | `{{ 123456\|filesizeformat }}` | `120,6 Kio` / `120.6 KB` |
| `pluralize` | `{{ n }} produit{{ n\|pluralize }}` | ajoute le « s » |

Le DTL ne sait **pas** faire d'opérations (`+`, `*`) en dehors de `add` : calculer dans la vue, sur le modèle (propriété) ou avec un filtre personnalisé.

### Séparateur de milliers : `humanize`
Ajouter `"django.contrib.humanize"` à `INSTALLED_APPS`, puis :
```django
{% load humanize %}
{{ 1234567|intcomma }}              {# 1 234 567 (ou 1,234,567 selon la langue) #}
{{ 1200000|intword }}               {# 1,2 million #}
{{ date_creation|naturalday }}      {# aujourd'hui / hier / demain / date #}
{{ date_creation|naturaltime }}     {# il y a 3 heures #}
{{ 3|ordinal }}                     {# 3rd (en anglais) #}
```
Pour des **FCFA** sans décimales : `{{ prix|intcomma }} FCFA` ou le filtre personnalisé `fcfa` du README 18.

## Filtres pour les dates
```django
{{ commande.cree_le|date:"d/m/Y" }}             {# 17/11/2026 #}
{{ commande.cree_le|date:"d F Y à H:i" }}       {# 17 novembre 2026 à 09:30 #}
{{ commande.cree_le|date:"SHORT_DATE_FORMAT" }} {# format de la langue active #}
{{ heure|time:"H:i" }}
{{ commande.cree_le|timesince }}                {# « 3 jours, 2 heures » depuis #}
{{ evenement.date|timeuntil }}                  {# « dans 5 jours » #}
```
Codes courants : `d` jour (01–31), `j` jour sans zéro, `m` mois numérique, `F` mois en lettres, `M` mois abrégé, `Y` année (4 chiffres), `y` (2 chiffres), `H` heure 24 h, `i` minutes, `s` secondes. Avec `USE_TZ = True`, les dates sont converties automatiquement dans le fuseau actif (`TIME_ZONE`).

## Filtres pour les listes et dictionnaires
| Filtre | Exemple | Rôle |
|---|---|---|
| `length` | `{{ produits\|length }}` | nombre d'éléments |
| `join` | `{{ noms\|join:", " }}` | assemble en texte |
| `first` / `last` | `{{ liste\|first }}` | premier / dernier |
| `slice` | `{{ liste\|slice:":3" }}` | découpe |
| `dictsort` | `{{ liste\|dictsort:"prix" }}` | tri d'une liste de dictionnaires/objets |
| `random` | `{{ liste\|random }}` | un élément au hasard |
| `make_list` | `{{ "abc"\|make_list }}` | `['a','b','c']` |
| `unordered_list` | `{{ arbre\|unordered_list }}` | liste HTML imbriquée |
| `get_digit` | `{{ 12345\|get_digit:2 }}` | un chiffre |

## Filtres de valeurs de repli et de sécurité
| Filtre | Rôle |
|---|---|
| `default:"x"` | remplace toute valeur fausse |
| `default_if_none:"x"` | remplace seulement `None` |
| `yesno:"oui,non,inconnu"` | texte selon vrai/faux/None |
| `escape` | échappe le HTML (utile **dans** un `autoescape off`) |
| `force_escape` | échappe toujours, même une valeur marquée sûre |
| `safe` | **désactive** l'échappement (HTML de confiance uniquement) |
| `escapejs` | échappe pour une chaîne JavaScript |
| `json_script:"id"` | insère un objet en JSON de façon sûre |

## Récapitulatif : trois façons de réutiliser du HTML
| Besoin | Outil | Quand |
|---|---|---|
| Une mise en page commune à toutes les pages | `{% extends %}` + `{% block %}` | cadre du site (README 18) |
| Un petit morceau répété (carte produit) | `{% include "x/_carte.html" with produit=p only %}` | fragment simple |
| Un fragment avec **sa propre logique** (requête, calcul) | `inclusion_tag` | menu, derniers articles, panier |

```django
{% include "boutique/_carte.html" with produit=p %}         {# hérite du contexte parent #}
{% include "boutique/_carte.html" with produit=p only %}    {# SEUL « produit » est visible : plus propre #}
{% include nom_du_fragment %}                               {# nom dans une variable #}
```
Dans un `{% extends %}` :
```django
{% block contenu %}
  {{ block.super }}              {# garde le contenu du bloc parent #}
  <p>… contenu ajouté …</p>
{% endblock %}
```
Les blocs peuvent être **imbriqués** ; seuls les blocs du parent peuvent être remplacés ; une page peut hériter d'un gabarit qui hérite lui-même d'un autre (`base.html` → `boutique/base_boutique.html` → page).

## Créer ses propres filtres et balises
Structure (déjà vue au README 18) :
```
boutique/
└─ templatetags/
   ├─ __init__.py            # vide, obligatoire
   └─ boutique_extras.py
```
(Redémarrer le serveur après avoir créé le dossier.)
```python
# boutique/templatetags/boutique_extras.py
from django import template
from django.utils.html import format_html

register = template.Library()

# 1. Filtre
@register.filter(name="fcfa")
def fcfa(valeur):
    try:
        return f"{int(valeur):,}".replace(",", " ") + " FCFA"
    except (TypeError, ValueError):
        return valeur

# 2. Filtre avec argument
@register.filter
def remise(prix, pourcent):
    return round(prix * (100 - int(pourcent)) / 100)

# 3. simple_tag : calcule et renvoie une valeur (peut recevoir plusieurs arguments)
@register.simple_tag
def prix_ttc(prix, taux=18):
    return round(prix * (100 + taux) / 100)

# 4. simple_tag avec le contexte (accès à request, user…)
@register.simple_tag(takes_context=True)
def lien_actif(context, url):
    return "actif" if context["request"].path == url else ""

# 5. Un badge HTML construit proprement
@register.simple_tag
def badge(texte, couleur="gris"):
    return format_html('<span class="badge badge-{}">{}</span>', couleur, texte)

# 6. inclusion_tag : rend un petit template avec ses propres données
@register.inclusion_tag("boutique/_derniers_produits.html")
def derniers_produits(nombre=5):
    from boutique.models import Produit
    return {"produits": Produit.objects.order_by("-cree_le")[:nombre]}
```
```django
{% load boutique_extras %}

{{ produit.prix|fcfa }}
{{ produit.prix|remise:20|fcfa }}                 {# chaînage #}
{% prix_ttc produit.prix 18 as total %}{{ total|fcfa }}
<a class="{% lien_actif request.path %}" href="…">Accueil</a>
{% badge "Promo" "rouge" %}
{% derniers_produits 3 %}
```
```django
{# boutique/templates/boutique/_derniers_produits.html #}
<ul>
  {% for p in produits %}<li><a href="{{ p.get_absolute_url }}">{{ p.nom }}</a></li>{% endfor %}
</ul>
```
- `{% load nom_du_module %}` est **obligatoire dans chaque template** qui s'en sert (même s'il hérite d'un parent qui l'a chargé).
- Un `simple_tag` renvoyant du texte est **échappé** automatiquement ; pour du HTML, utiliser `format_html`.
- Depuis Django 5.2, `@register.simple_block_tag` permet aussi de créer des balises qui entourent un bloc (`{% ma_balise %} … {% endma_balise %}`).
- Un filtre personnalisé doit rester **pur** (pas de requête base de données, pas d'effet de bord).

## Erreurs fréquentes
| Erreur | Cause | Correction |
|---|---|---|
| `'xxx' is not a registered tag library` | dossier `templatetags` sans `__init__.py`, app non installée, serveur non redémarré | vérifier les trois |
| `Invalid filter: 'xxx'` | `{% load %}` oublié ou faute de frappe | `{% load boutique_extras %}` |
| Filtre avec deux arguments | non supporté | `simple_tag` ou passer un tuple/dict |
| `Could not parse the remainder` | espace autour de `\|` ou `:` | `{{ x\|date:"d/m/Y" }}` |
| Le HTML d'un tag s'affiche en texte | valeur non marquée sûre | `format_html` |
| `humanize` introuvable | absent d'`INSTALLED_APPS` | l'ajouter |

## Exercices
1. Affiche une date de trois façons différentes (`d/m/Y`, texte complet, `timesince`).
2. Crée le filtre `fcfa` et affiche un prix `1500000` en `1 500 000 FCFA`.
3. Crée un `simple_tag` `prix_ttc` et utilise-le avec `as`.
4. Crée un `inclusion_tag` `derniers_produits` qui affiche les 5 derniers produits dans la barre latérale.
5. Compare `{% include … %}` avec et sans `only`, en affichant `{{ request.user }}` dans le fragment.
