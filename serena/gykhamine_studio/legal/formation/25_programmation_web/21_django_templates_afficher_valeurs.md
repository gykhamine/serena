# 21 — Django templates : afficher des valeurs (contexte, variables, échappement)

> Ce chapitre prolonge les README 16 et 18. Le langage de templates de Django s'appelle **DTL** (*Django Template Language*). Sa syntaxe ressemble à celle de **Jinja2** (voir README 26), mais ce n'est **pas** Jinja : c'est le moteur par défaut de Django.

## Les trois sortes de balises
| Syntaxe | Rôle | Exemple |
|---|---|---|
| `{{ … }}` | **affiche** une valeur | `{{ article.titre }}` |
| `{% … %}` | **instruction** (condition, boucle, héritage, URL…) | `{% if user.is_authenticated %}` |
| `{# … #}` | commentaire sur une seule ligne (invisible dans le HTML produit) | `{# à revoir #}` |
| `{% comment %} … {% endcomment %}` | commentaire sur plusieurs lignes | |

Les balises `{% %}` ne s'écrivent **jamais** à l'intérieur d'un `{{ }}`.

## Le contexte : ce que la vue donne au template
Le template ne va jamais chercher les données lui-même : la vue les lui **transmet** dans un dictionnaire appelé *contexte*.
```python
# blog/views.py
from django.shortcuts import render
from .models import Produit

def catalogue(request):
    produits = Produit.objects.filter(actif=True)
    contexte = {
        "titre_page": "Catalogue",
        "produits": produits,
        "total": produits.count(),
    }
    return render(request, "boutique/catalogue.html", contexte)
```
```django
<h1>{{ titre_page }}</h1>
<p>{{ total }} produit(s) disponible(s).</p>
```
Les clés du dictionnaire deviennent des **noms de variables** dans le template.

## La notation par point
Dans `{{ a.b }}`, Django essaie **dans cet ordre** :
1. recherche dans un dictionnaire : `a["b"]`
2. recherche d'un attribut : `a.b`
3. recherche par indice de liste : `a[b]` (avec un nombre)

Et si le résultat est une fonction/méthode **sans argument obligatoire**, Django l'**appelle** automatiquement.

| Écriture | Ce qui se passe |
|---|---|
| `{{ produit.nom }}` | attribut du modèle |
| `{{ produit.categorie.nom }}` | on traverse une relation (ForeignKey) |
| `{{ produit.get_statut_display }}` | méthode appelée sans parenthèses (libellé d'un `choices`) |
| `{{ produits.0.nom }}` | premier élément d'une liste |
| `{{ prix_par_devise.xaf }}` | clé d'un dictionnaire |
| `{{ categorie.produit_set.count }}` | méthode du gestionnaire de relation inverse |

⚠ **On n'écrit jamais de parenthèses ni d'arguments** : `{{ produit.prix_avec_taxe(18) }}` est une erreur. Solutions : calculer dans la vue, écrire une **méthode/propriété** sur le modèle, ou créer un **filtre / une balise personnalisée** (README 24).
```python
class Produit(models.Model):
    prix = models.PositiveIntegerField()
    @property
    def prix_ttc(self):
        return round(self.prix * 1.18)
```
```django
{{ produit.prix_ttc }}
```
Une méthode qui **modifie** des données (par exemple `supprimer()`) ne doit pas être appelable depuis un template : on lui ajoute l'attribut `alters_data = True` et Django refuse de l'exécuter. Les méthodes de suppression des modèles sont déjà protégées ainsi.

## Quand une variable n'existe pas
Django **ne plante pas** : il affiche une chaîne vide. Pratique, mais cela cache les fautes de frappe.
```django
{{ titre_pgae }}      {# faute de frappe : rien ne s'affiche, aucune erreur #}
```
Pour détecter ces erreurs en développement, dans `settings.py` :
```python
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {
        "context_processors": [ … ],
        "string_if_invalid": "⚠ VARIABLE INCONNUE : %s",   # uniquement en développement
    },
}]
```
Pour afficher une valeur de repli : `{{ produit.description|default:"Pas de description." }}` (voir README 24 pour `default` et `default_if_none`).

## L'échappement automatique (protection XSS)
Tout ce qui sort d'un `{{ }}` est **échappé** : les caractères HTML dangereux sont transformés.
| Caractère | Devient |
|---|---|
| `<` | `&lt;` |
| `>` | `&gt;` |
| `&` | `&amp;` |
| `"` | `&quot;` |
| `'` | `&#x27;` |

Un utilisateur qui saisit `<script>alert(1)</script>` comme nom verra ce texte **affiché tel quel**, sans qu'il soit exécuté.

Pour désactiver l'échappement (rarement justifié) :
```django
{{ contenu_html|safe }}                     {# une seule valeur #}
{% autoescape off %} … {% endautoescape %}  {# un bloc entier #}
```
> **Règle d'or** : n'utilisez `|safe` / `autoescape off` que sur du HTML **que vous avez écrit ou nettoyé vous-même**. Jamais sur une saisie d'utilisateur (commentaire, nom, message…), sinon vous ouvrez une faille XSS.

Côté Python, deux outils :
```python
from django.utils.html import format_html
from django.utils.safestring import mark_safe

format_html("<strong>{}</strong>", nom_utilisateur)   # échappe nom_utilisateur, garde <strong>
mark_safe("<br>")                                      # à réserver à du HTML 100 % maîtrisé
```
Utilisez `format_html` plutôt que `mark_safe` dès qu'une variable entre dans le HTML.

## Garder une valeur dans un nom court : `{% with %}`
```django
{% with total=commande.lignes.count nom=client.profil.nom_complet %}
  <p>{{ nom }} : {{ total }} ligne(s).</p>
{% endwith %}
```
Utile pour éviter de répéter une longue expression ou une requête. La variable n'existe que **jusqu'à `{% endwith %}`**.

## Autres balises d'affichage
```django
{% now "d/m/Y H:i" %}                          {# date et heure actuelles #}
{% now "Y" as annee %}{{ annee }}              {# stocker le résultat #}

{% firstof user.get_full_name user.username "Anonyme" %}   {# première valeur non vide #}

{% lorem 2 p %}                                {# 2 paragraphes de faux texte (maquettes) #}

<img src="…" width="{% widthratio valeur max 100 %}">      {# règle de trois : valeur/max*100 #}

{% verbatim %}{{ ceci n'est pas interprété par Django }}{% endverbatim %}   {# utile avec Vue/Alpine/Handlebars #}

{% templatetag openblock %} if {% templatetag closeblock %}  {# affiche littéralement {% if %} #}

{% debug %}                                    {# affiche le contexte (développement seulement) #}
```

## Insérer des valeurs ailleurs que dans du texte
### Dans un attribut HTML
Toujours entre guillemets :
```django
<input type="text" name="nom" value="{{ form.nom.value|default:'' }}">
<a href="{% url 'boutique:detail' produit.pk %}" title="{{ produit.nom }}">Voir</a>
<div class="carte {% if produit.en_promo %}promo{% endif %}">…</div>
```
### Dans une URL
```django
<a href="{% url 'boutique:detail' pk=produit.pk %}">…</a>
{% url 'boutique:detail' produit.pk as lien %}      {# stocke l'URL dans une variable #}
<a href="{{ lien }}">{{ produit.nom }}</a>
```
Ne jamais écrire `/produits/12/` à la main (README 16).
### Dans du JavaScript
Ne **pas** écrire `var x = "{{ valeur }}";`. Utiliser `json_script` (README 18) :
```django
{{ stats|json_script:"stats-data" }}
<script>
  const stats = JSON.parse(document.getElementById("stats-data").textContent);
</script>
```
Alternative pour une courte chaîne dans du JS : `{{ valeur|escapejs }}`.

## Variables disponibles partout : les context processors
Certaines variables sont présentes dans **tous** les templates sans que la vue les transmette : `user`, `perms`, `messages`, `request`, `csrf_token`, `LANGUAGE_CODE`, `STATIC_URL`… Elles viennent des *context processors* de `settings.py` (`OPTIONS["context_processors"]`).
```django
Bonjour {{ user.username }} — page : {{ request.path }}
```
(`request` exige `django.template.context_processors.request`, activé par défaut dans un nouveau projet.)

Créer le sien, par exemple pour afficher le nom du site partout :
```python
# boutique/context_processors.py
def infos_site(request):
    return {"NOM_SITE": "Ma Boutique", "DEVISE": "FCFA"}
```
```python
# settings.py → TEMPLATES[0]["OPTIONS"]["context_processors"]
"boutique.context_processors.infos_site",
```
```django
<footer>© {% now "Y" %} {{ NOM_SITE }} — prix en {{ DEVISE }}</footer>
```
Un context processor s'exécute à **chaque** rendu : il doit rester léger (pas de grosse requête).

## Erreurs fréquentes
| Symptôme | Cause | Correction |
|---|---|---|
| Rien ne s'affiche | variable mal écrite ou absente du contexte | `string_if_invalid`, `{% debug %}`, relire la vue |
| `Could not parse the remainder` | parenthèses/arguments dans `{{ }}` | propriété, filtre ou balise personnalisée |
| `&lt;b&gt;` visible à l'écran | échappement d'un HTML voulu | `\|safe` **uniquement** si le HTML est de confiance |
| `{{ }}` mangés par Vue/Alpine | Django les interprète | `{% verbatim %}` |
| `request` / `user` introuvable | context processor absent, ou rendu sans `request` | `render(request, …)` et vérifier `settings.py` |
| Texte accentué cassé | fichier non enregistré en UTF-8 | UTF-8 + `<meta charset="UTF-8">` |

## Exercices
1. Crée un modèle `Produit` (nom, prix, description facultative) et une page qui affiche chaque champ avec la notation par point, y compris `get_FOO_display` d'un champ `choices`.
2. Ajoute une propriété `prix_ttc` sur le modèle et affiche-la.
3. Active `string_if_invalid` en développement, provoque une faute de frappe, repère-la, corrige-la.
4. Saisis `<b>gras</b>` dans un champ puis affiche-le avec et sans `|safe` ; explique la différence et le risque.
5. Écris un context processor `infos_site` et affiche le nom du site dans le pied de page de `base.html`.
