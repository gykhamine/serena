# 26 — DTL ou Jinja2 : deux langages de templates

## Mise au point importante
La syntaxe `{{ … }}` / `{% … %}` vue dans les chapitres précédents est celle du **DTL** (*Django Template Language*), le moteur **par défaut** de Django. Elle **ressemble** à **Jinja2** (un autre moteur Python, utilisé notamment par Flask), mais ce sont deux langages **différents**. Tout ce qui précède (README 16, 18, 21 à 25) est du DTL.

Django sait aussi utiliser Jinja2 **à la place ou en plus** du DTL. Il faut alors l'installer et le déclarer.

## Pourquoi (ne pas) choisir Jinja2 ?
| | DTL (par défaut) | Jinja2 |
|---|---|---|
| Intégré à Django | **oui** : admin, formulaires, `{% csrf_token %}`, `{% url %}`, `{% static %}` | non : à installer (`pip install jinja2`) |
| Philosophie | volontairement **limité** (pas de logique lourde dans le template) | plus **expressif** (appels de fonctions avec arguments, expressions Python) |
| Rapidité | bonne | souvent plus rapide pour de très gros templates |
| Apps tierces | tout leur HTML est en DTL | peuvent coexister avec Jinja2 |
| Pour un débutant | **recommandé** | à envisager plus tard |

Les deux moteurs peuvent **cohabiter** dans un même projet (l'admin et les apps tierces restent en DTL).

## Les différences de syntaxe
| Besoin | DTL | Jinja2 |
|---|---|---|
| Afficher | `{{ produit.nom }}` | `{{ produit.nom }}` |
| Appeler une méthode | `{{ cat.produits.all }}` (sans parenthèses, sans argument) | `{{ cat.produits.all() }}` (parenthèses **obligatoires**, arguments permis) |
| Filtre avec argument | `{{ x\|date:"d/m/Y" }}` | `{{ x\|truncate(20) }}` (arguments entre parenthèses) |
| Condition | `{% if a and b %}` (pas de parenthèses) | `{% if (a or b) and c %}` (parenthèses permises) |
| Sinon-si | `{% elif %}` | `{% elif %}` |
| Boucle | `{% for x in l %}…{% empty %}…{% endfor %}` | `{% for x in l %}…{% else %}…{% endfor %}` |
| Compteur de boucle | `forloop.counter`, `forloop.first`, `forloop.last` | `loop.index`, `loop.first`, `loop.last` |
| Variable locale | `{% with a=1 %}…{% endwith %}` | `{% set a = 1 %}` |
| Commentaire | `{# … #}` | `{# … #}` |
| Texte brut | `{% verbatim %}…{% endverbatim %}` | `{% raw %}…{% endraw %}` |
| Héritage | `{% extends %}` + `{% block %}` | `{% extends %}` + `{% block %}` (identique) |
| Inclusion | `{% include "x.html" with a=1 %}` | `{% include "x.html" %}` (partage le contexte) |
| Fragment réutilisable | `inclusion_tag` | **macro** : `{% macro carte(p) %}…{% endmacro %}` |
| Opérations | pas d'opérateurs arithmétiques | `{{ prix * 1.18 }}`, `{{ a + b }}`, `{{ a ~ b }}` (concaténation) |
| Opérateur ternaire | `{{ x\|yesno:"a,b" }}` | `{{ "a" if x else "b" }}` |
| Jeton CSRF | `{% csrf_token %}` | `{{ csrf_input }}` |
| URL nommée | `{% url 'nom' arg %}` | à fournir soi-même : `{{ url('nom', args=[arg]) }}` |
| Fichiers statiques | `{% load static %}{% static 'x' %}` | à fournir soi-même : `{{ static('x') }}` |
| Variable absente | chaîne vide, silencieux | chaîne vide par défaut (peut être rendu strict) |

Le même exemple dans les deux langages :
```django
{# DTL #}
{% for p in produits %}
  <li class="{% cycle 'a' 'b' %}">{{ forloop.counter }}. {{ p.nom }} — {{ p.prix|floatformat:0 }}</li>
{% empty %}
  <li>Aucun produit.</li>
{% endfor %}
```
```jinja
{# Jinja2 #}
{% for p in produits %}
  <li class="{{ loop.cycle('a', 'b') }}">{{ loop.index }}. {{ p.nom }} — {{ p.prix | round | int }}</li>
{% else %}
  <li>Aucun produit.</li>
{% endfor %}
```
Les délimiteurs sont les mêmes ; ce sont les **noms de balises**, les **arguments** et les **variables de boucle** qui changent.

## Activer Jinja2 dans un projet Django
```bash
python -m pip install jinja2
```
`config/settings.py`
```python
TEMPLATES = [
    {   # moteur Jinja2 : cherche les templates dans le dossier « jinja2/ » de chaque app
        "BACKEND": "django.template.backends.jinja2.Jinja2",
        "DIRS": [BASE_DIR / "templates_jinja"],
        "APP_DIRS": True,
        "OPTIONS": {"environment": "config.jinja2.environment"},
    },
    {   # moteur DTL conservé pour l'admin et les apps tierces
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": [ … ]},
    },
]
```
`config/jinja2.py` : l'« environnement » ajoute les fonctions dont Jinja2 a besoin
```python
from django.templatetags.static import static
from django.urls import reverse
from jinja2 import Environment

def environment(**options):
    env = Environment(**options)
    env.globals.update({
        "static": static,
        "url": reverse,
    })
    return env
```
Template `boutique/jinja2/boutique/liste.html` (dossier `jinja2/` dans l'app)
```jinja
<!DOCTYPE html>
<html lang="fr">
<head><link rel="stylesheet" href="{{ static('css/site.css') }}"></head>
<body>
  <h1>Produits</h1>
  <ul>
    {% for p in produits %}
      <li><a href="{{ url('boutique:detail', args=[p.pk]) }}">{{ p.nom }}</a></li>
    {% else %}
      <li>Aucun produit.</li>
    {% endfor %}
  </ul>
  <form method="post">{{ csrf_input }}…</form>
</body>
</html>
```
La vue ne change pas : `render(request, "boutique/liste.html", {"produits": …})`. Django choisit le **premier** moteur qui trouve le fichier ; il faut donc des noms de fichiers **sans collision** entre les deux moteurs (ou des sous-dossiers distincts).

Points d'attention :
- L'échappement automatique (`autoescape`) est activé par défaut avec le moteur Jinja2 de Django.
- Les **filtres Django** (`floatformat`, `date`, `intcomma`…) **n'existent pas** en Jinja2 : on utilise ceux de Jinja2 (`round`, `format`, `truncate`…) ou on ajoute les siens dans `env.filters`.
- Avec le moteur Jinja2, `request`, `csrf_input` et `csrf_token` sont toujours disponibles ; en revanche la liste de `context_processors` est **vide par défaut** : `user`, `messages`, etc. ne sont présents que si on les ajoute dans `OPTIONS["context_processors"]` du moteur Jinja2.
- Les formulaires Django (`{{ form.as_p }}`) fonctionnent en Jinja2 ; les widgets, eux, sont rendus par le moteur de formulaires de Django.

## Tableau : quel outil pour quel besoin (DTL)
| Besoin | DTL |
|---|---|
| Afficher une valeur | `{{ x }}` (README 21) |
| Condition | `{% if %} / {% elif %} / {% else %}` (README 22) |
| Boucle | `{% for %} / {% empty %}` + `forloop` (README 23) |
| Transformer | filtres, balises personnalisées (README 24) |
| Naviguer | `{% url %}`, `redirect()` (README 25) |
| Réutiliser | `{% extends %}`, `{% include %}`, `inclusion_tag` (README 18 et 24) |

## Conseils
1. Pour apprendre Django et suivre sa documentation : **restez en DTL**.
2. Pensez à Jinja2 si votre équipe vient de Flask, ou si vous avez des templates très lourds en logique d'affichage.
3. Quel que soit le moteur : **peu de logique dans les templates**, la logique dans les vues et les modèles.
4. Ne mélangez pas les deux syntaxes dans un même fichier.

## Erreurs fréquentes
| Erreur | Cause | Correction |
|---|---|---|
| `TemplateSyntaxError` en Jinja2 avec `{{ x\|date:"…" }}` | syntaxe DTL des filtres | `{{ x\|truncate(20) }}`, arguments entre parenthèses |
| `jinja2.exceptions.UndefinedError` | variable inconnue en mode strict | corriger la vue ou le nom |
| `TypeError: 'method' object is not iterable` | oubli des `()` en Jinja2 (`cat.produits.all`) | Jinja2 : `cat.produits.all()` ; DTL : sans parenthèses |
| `TemplateDoesNotExist` pour un fichier Jinja2 | dossier `jinja2/` absent, ou `APP_DIRS` | `app/jinja2/app/x.html` |
| `{% url %}` / `{% static %}` inconnus | balises DTL | fonctions `url()` / `static()` dans l'environnement |
| `{% csrf_token %}` sans effet | balise DTL | `{{ csrf_input }}` |

## Exercices
1. Réécris en Jinja2 une page DTL contenant une boucle `for/empty`, une condition `elif` et un lien `{% url %}`.
2. Installe Jinja2, configure l'environnement avec `static` et `url`, et affiche une page de test.
3. Ajoute dans `env.filters` un filtre `fcfa` et utilise-le en Jinja2.
4. Fais cohabiter les deux moteurs : une page admin (DTL) et une page publique (Jinja2).
5. Écris un tableau personnel « DTL → Jinja2 » de dix équivalences.
