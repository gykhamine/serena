# 23 — Django templates : les boucles (`for`, `empty`, `forloop`, `regroup`…)

## La boucle `for`
```django
<ul>
  {% for produit in produits %}
    <li>{{ produit.nom }} — {{ produit.prix }} FCFA</li>
  {% endfor %}
</ul>
```
- Fonctionne avec une **liste**, un **queryset**, un **tuple**, un **dictionnaire**, une chaîne (caractère par caractère)…
- `{% endfor %}` est obligatoire.
- La variable de boucle (`produit`) n'existe qu'à l'intérieur de la boucle.
- `{% break %}` et `{% continue %}` **n'existent pas** : on filtre les données dans la vue ou avec `{% if %}`.

## `{% empty %}` : quand il n'y a rien
```django
<ul>
  {% for produit in produits %}
    <li>{{ produit.nom }}</li>
  {% empty %}
    <li>Aucun produit pour le moment.</li>
  {% endfor %}
</ul>
```
`{% empty %}` s'exécute si la séquence est **vide** (ou inexistante). Équivaut à un `if not produits` autour de la boucle, en plus court.

## La variable `forloop`
À l'intérieur d'un `for`, Django fournit un objet `forloop` :
| Variable | Valeur |
|---|---|
| `forloop.counter` | numéro de l'itération, **à partir de 1** |
| `forloop.counter0` | numéro à partir de **0** |
| `forloop.revcounter` | nombre d'itérations **restantes** (se termine à 1) |
| `forloop.revcounter0` | idem, se termine à 0 |
| `forloop.first` | `True` à la première itération |
| `forloop.last` | `True` à la dernière itération |
| `forloop.parentloop` | la boucle **parente** (boucles imbriquées) |

Exemples :
```django
{% for produit in produits %}
  <tr class="{% cycle 'ligne-claire' 'ligne-sombre' %}">
    <td>{{ forloop.counter }}</td>
    <td>{{ produit.nom }}</td>
  </tr>
{% endfor %}

{# liste séparée par des virgules, sans virgule finale #}
{% for tag in article.tags.all %}{{ tag.nom }}{% if not forloop.last %}, {% endif %}{% endfor %}

{# traiter différemment le premier élément #}
{% for p in produits %}
  {% if forloop.first %}<strong>À la une :</strong>{% endif %}
  {{ p.nom }}
{% endfor %}
```
(Pour une liste séparée par des virgules, le filtre `join` est encore plus court : voir README 24.)

## Sens inverse
```django
{% for commande in commandes reversed %} … {% endfor %}
```
Pour un queryset, préférer trier **dans la vue** : `.order_by("-cree_le")` (la base de données le fait mieux).

## Dictionnaires : `.items`, `.keys`, `.values`
```python
contexte = {"stock_par_ville": {"Brazzaville": 120, "Pointe-Noire": 80}}
```
```django
<dl>
  {% for ville, quantite in stock_par_ville.items %}
    <dt>{{ ville }}</dt>
    <dd>{{ quantite }}</dd>
  {% endfor %}
</dl>
```
Pas de parenthèses : `.items`, pas `.items()`.

## Déballer des tuples ou des listes de listes
```python
contexte = {"points": [("Lundi", 12), ("Mardi", 18), ("Mercredi", 9)]}
```
```django
{% for jour, valeur in points %}
  <li>{{ jour }} : {{ valeur }}</li>
{% endfor %}
```
Le nombre de noms à gauche doit correspondre à la taille de chaque élément.

## Boucles imbriquées
```django
{% for categorie in categories %}
  <h2>{{ categorie.nom }}</h2>
  <ul>
    {% for produit in categorie.produits.all %}
      <li>
        {{ forloop.parentloop.counter }}.{{ forloop.counter }} — {{ produit.nom }}
      </li>
    {% empty %}
      <li>Aucun produit dans cette catégorie.</li>
    {% endfor %}
  </ul>
{% endfor %}
```
`forloop.parentloop.counter` = numéro de la catégorie ; `forloop.counter` = numéro du produit dans la catégorie.

> ⚠ **Performance : le problème « N+1 ».** Dans l'exemple ci-dessus, `categorie.produits.all` fait **une requête par catégorie**. Avec 100 catégories : 101 requêtes. Correction dans la vue (README 17) :
> ```python
> categories = Categorie.objects.prefetch_related("produits")        # relation inverse / ManyToMany
> produits   = Produit.objects.select_related("categorie")          # ForeignKey direct
> ```
> Ne mettez **jamais** de requête lourde dans une boucle de template.

## Alterner des valeurs : `{% cycle %}`
```django
{% for ligne in lignes %}
  <tr class="{% cycle 'pair' 'impair' %}">…</tr>
{% endfor %}

{% cycle 'a' 'b' 'c' as classe silent %}   {# stocke sans afficher #}
<p class="{{ classe }}">…</p>
{% resetcycle %}                            {# repart au début du cycle #}
```
(Pour des lignes de tableau, le CSS `tr:nth-child(even)` suffit souvent.)

## Détecter un changement : `{% ifchanged %}`
Idéal pour des titres de groupes dans une liste **triée** :
```django
{% for produit in produits %}                   {# triés par catégorie dans la vue #}
  {% ifchanged produit.categorie %}
    <h2>{{ produit.categorie.nom }}</h2>
  {% endifchanged %}
  <p>{{ produit.nom }}</p>
{% endfor %}
```
Le titre n'est affiché que lorsque la catégorie change d'un produit au suivant.

## Regrouper : `{% regroup %}`
```django
{% regroup produits by categorie as groupes %}
{% for groupe in groupes %}
  <h2>{{ groupe.grouper.nom }}</h2>
  <ul>
    {% for p in groupe.list %}
      <li>{{ p.nom }}</li>
    {% endfor %}
  </ul>
{% endfor %}
```
- `groupe.grouper` : la valeur commune ; `groupe.list` : les éléments du groupe.
- ⚠ Les données **doivent déjà être triées** par le champ de regroupement (`.order_by("categorie")` dans la vue), sinon on obtient plusieurs groupes de même nom.

## Découper et trier dans le template
```django
{% for p in produits|slice:":3" %} … {% endfor %}                       {# 3 premiers #}
{% for p in produits|slice:"-3:" %} … {% endfor %}                      {# 3 derniers #}
{% for p in produits|dictsort:"prix" %} … {% endfor %}                  {# tri croissant #}
{% for p in produits|dictsortreversed:"prix" %} … {% endfor %}          {# tri décroissant #}
```
Pour un queryset, **faire le tri et la limite dans la vue** (`order_by`, `[:3]`) : la base de données est plus efficace et la vue reste testable.

## Un tableau HTML complet avec pagination
```django
<table>
  <caption>Produits ({{ page_obj.paginator.count }})</caption>
  <thead><tr><th scope="col">#</th><th scope="col">Nom</th><th scope="col">Prix</th></tr></thead>
  <tbody>
    {% for produit in page_obj %}
      <tr>
        <td>{{ page_obj.start_index|add:forloop.counter0 }}</td>
        <td><a href="{% url 'boutique:detail' produit.pk %}">{{ produit.nom }}</a></td>
        <td>{{ produit.prix|floatformat:0 }} FCFA</td>
      </tr>
    {% empty %}
      <tr><td colspan="3">Aucun produit.</td></tr>
    {% endfor %}
  </tbody>
</table>

<nav aria-label="Pagination">
  {% if page_obj.has_previous %}
    <a href="?page={{ page_obj.previous_page_number }}">« Précédent</a>
  {% endif %}
  <span>Page {{ page_obj.number }} / {{ page_obj.paginator.num_pages }}</span>
  {% if page_obj.has_next %}
    <a href="?page={{ page_obj.next_page_number }}">Suivant »</a>
  {% endif %}
</nav>
```
Avec `ListView` et `paginate_by = 10` (README 18), `page_obj` est fourni automatiquement. Pour **conserver** les autres paramètres (`?q=...`) en changeant de page, utilisez la balise `url_page` du README 18, ou `{% querystring page=2 %}` (Django 5.1+).

## Parcourir les erreurs d'un formulaire
```django
{% for champ in form %}
  <div>
    {{ champ.label_tag }} {{ champ }}
    {% for erreur in champ.errors %}<p class="erreur">{{ erreur }}</p>{% endfor %}
  </div>
{% endfor %}
```

## Erreurs fréquentes
| Erreur | Cause | Correction |
|---|---|---|
| `Invalid block tag: 'endfor'` / `Unclosed tag 'for'` | `{% endfor %}` manquant ou en trop | équilibrer les balises |
| `{% for x in liste() %}` | parenthèses interdites | `liste` ou une méthode sans argument |
| `{% for k, v in dico %}` n'affiche rien/erreur | oubli de `.items` | `dico.items` |
| Plusieurs groupes de même nom avec `regroup` | données non triées | `order_by` dans la vue |
| Page très lente | requêtes dans la boucle (N+1) | `select_related` / `prefetch_related` |
| `{% break %}` introuvable | n'existe pas | filtrer dans la vue |
| `forloop` introuvable | utilisé hors d'un `for` | seulement à l'intérieur |

## Exercices
1. Affiche une liste de produits avec numérotation (`forloop.counter`), `{% empty %}`, et une ligne sur deux colorée.
2. Affiche les tags d'un article séparés par des virgules, sans virgule après le dernier.
3. Avec `{% regroup %}`, affiche les produits regroupés par catégorie ; provoque l'erreur du non-tri puis corrige-la.
4. Remplace une boucle imbriquée lente par `prefetch_related` ; compte les requêtes avec Django Debug Toolbar ou `connection.queries`.
5. Parcours un dictionnaire `{"Brazzaville": 120, "Pointe-Noire": 80}` avec `.items`.
6. Ajoute une pagination à 10 éléments avec numéro de page courant.
