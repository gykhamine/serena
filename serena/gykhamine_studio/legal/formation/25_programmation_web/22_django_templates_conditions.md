# 22 — Django templates : les conditions (`if`, `elif`, `else`, opérateurs)

## La structure de base
```django
{% if produit.stock > 10 %}
  <span class="ok">En stock</span>
{% elif produit.stock > 0 %}
  <span class="attention">Plus que {{ produit.stock }} !</span>
{% else %}
  <span class="rupture">Rupture de stock</span>
{% endif %}
```
- `{% elif %}` et `{% else %}` sont facultatifs et peuvent apparaître plusieurs fois (`elif`) ou une fois (`else`).
- **`{% endif %}` est obligatoire.** Pas de `endif` = erreur `Unclosed tag`.
- Contrairement à Python, il n'y a pas de `:` et pas d'indentation significative.

## Ce qui est « vrai » ou « faux »
Comme en Python, une valeur peut servir de condition directement.
| Valeur | Considérée comme |
|---|---|
| `True`, nombre ≠ 0, texte non vide, liste/dictionnaire non vide, queryset non vide | **vrai** |
| `False`, `0`, `""`, `None`, liste vide `[]`, dictionnaire vide `{}`, queryset vide | **faux** |
| une variable **inexistante** | **faux** (aucune erreur) |

```django
{% if produits %}
  <p>Il y a des produits.</p>
{% else %}
  <p>Aucun produit.</p>
{% endif %}

{% if client.telephone %}Tél. : {{ client.telephone }}{% endif %}
```

## Les opérateurs
| Catégorie | Opérateurs | Exemple |
|---|---|---|
| Comparaison | `==`  `!=`  `<`  `>`  `<=`  `>=` | `{% if age >= 18 %}` |
| Appartenance | `in`  `not in` | `{% if "admin" in groupes %}` |
| Identité | `is`  `is not` | `{% if valeur is None %}` |
| Logiques | `and`  `or`  `not` | `{% if actif and not archive %}` |

Exemples :
```django
{% if commande.statut == "payee" %} … {% endif %}
{% if produit.categorie.nom != "Divers" %} … {% endif %}
{% if mot in phrase %} … {% endif %}                  {# sous-chaîne ou élément de liste #}
{% if produit.description is None %} … {% endif %}    {# distingue None d'une chaîne vide #}
{% if user.is_authenticated and user.is_staff %} … {% endif %}
{% if not messages %} … {% endif %}
```

### Priorité des opérateurs (important)
- Dans le DTL, **`and` passe avant `or`**, comme en Python.
- ⚠ **Les parenthèses ne sont pas autorisées** dans `{% if %}`.
```django
{% if a or b and c %}      {# se lit : a or (b and c) #}
```
Pour exprimer `(a or b) and c`, **deux solutions** :
1. imbriquer deux `if` :
```django
{% if a or b %}
  {% if c %} … {% endif %}
{% endif %}
```
2. calculer la condition dans la vue (ou une propriété du modèle) et tester une seule variable :
```python
contexte["peut_commander"] = (client.actif or client.vip) and not client.bloque
```
La seconde solution est **préférable** dès que la condition devient compliquée : la logique métier reste dans Python (testable), le template reste lisible.

## Utiliser des filtres dans une condition
```django
{% if produits|length > 3 %} … {% endif %}
{% if nom|lower == "django" %} … {% endif %}
{% if liste|length_is:"0" %}   {# filtre supprimé en Django 5.1 : utiliser |length == 0 #}
```
`{% if produits|length == 0 %}` est possible, mais `{% if not produits %}` est plus simple et ne force pas Django à compter inutilement.

## Conditions courantes dans un projet Django
### Utilisateur connecté, droits, groupes
```django
{% if user.is_authenticated %}
  <a href="{% url 'logout' %}">Déconnexion ({{ user.username }})</a>
{% else %}
  <a href="{% url 'login' %}">Connexion</a>
{% endif %}

{% if perms.boutique.add_produit %}
  <a href="{% url 'boutique:creer' %}">Ajouter un produit</a>
{% endif %}

{% if user.is_superuser %} … {% endif %}
```
`perms` est la variable des **permissions** (`app.codename`), fournie par le context processor `auth`.

### Le propriétaire de l'objet
```django
{% if article.auteur == request.user %}
  <a href="{% url 'blog:modifier' article.slug %}">Modifier</a>
{% endif %}
```
> Masquer un bouton dans le template **n'est pas de la sécurité**. La vue doit aussi refuser l'accès (`UserPassesTestMixin`, `LoginRequiredMixin`, README 18 et 19).

### Messages et erreurs de formulaire
```django
{% if form.errors %}
  <p class="erreur">Merci de corriger les champs indiqués.</p>
{% endif %}
{% if form.email.errors %} … {% endif %}
```

### Classes CSS conditionnelles
```django
<li class="produit {% if produit.en_promo %}promo{% endif %} {% if not produit.stock %}epuise{% endif %}">
<a class="{% if request.path == lien %}actif{% endif %}" href="{{ lien }}">…</a>
```
Menu actif avec le nom de la vue :
```django
{% url 'boutique:liste' as url_liste %}
<a href="{{ url_liste }}" {% if request.path == url_liste %}aria-current="page"{% endif %}>Produits</a>
```

## Alternatives plus courtes aux `if`
### `yesno` : trois valeurs selon vrai / faux / None
```django
{{ produit.actif|yesno:"oui,non" }}
{{ produit.actif|yesno:"oui,non,inconnu" }}
```
### `default` et `default_if_none`
```django
{{ produit.description|default:"Aucune description." }}        {# remplace toute valeur FAUSSE (vide, 0, None…) #}
{{ produit.rabais|default_if_none:"—" }}                       {# remplace UNIQUEMENT None (garde 0 et "") #}
```
Piège : `{{ stock|default:"inconnu" }}` affiche « inconnu » quand le stock vaut **0** ; si 0 est une vraie valeur, utilisez `default_if_none`.
### `firstof`
```django
{% firstof produit.nom_court produit.nom "Sans nom" %}
```
### `pluralize`
```django
{{ total }} produit{{ total|pluralize }}              {# 1 produit / 2 produits #}
{{ n }} cheva{{ n|pluralize:"l,ux" }}                 {# 1 cheval / 2 chevaux #}
```
### `{% ifchanged %}` (dans une boucle, voir README 23)
Affiche un contenu uniquement quand une valeur change d'une itération à l'autre.

## Pas de `switch` : comment faire ?
Le DTL n'a pas de `switch/case`. On enchaîne des `elif`, ou — mieux — on prépare le libellé :
```django
{% if c.statut == "attente" %}⏳ En attente
{% elif c.statut == "payee" %}✅ Payée
{% elif c.statut == "livree" %}📦 Livrée
{% else %}Inconnu{% endif %}
```
Ou : `{{ c.get_statut_display }}` si le champ a des `choices` ; ou un dictionnaire dans la vue.

## Erreurs fréquentes
| Erreur | Cause | Correction |
|---|---|---|
| `Unclosed tag 'if'` | `{% endif %}` oublié | fermer chaque `if` |
| `Expected ... got '('` ou `Could not parse` | parenthèses dans la condition | imbriquer ou calculer dans la vue |
| `{% if a==b %}` ne marche pas | espaces obligatoires autour des opérateurs | `{% if a == b %}` |
| `{% else if %}` | syntaxe inventée | `{% elif %}` |
| La condition est toujours fausse | variable mal nommée (silencieux) | `string_if_invalid`, `{% debug %}` |
| `0` traité comme « vide » | `default` au lieu de `default_if_none` | choisir le bon filtre |
| Bouton masqué mais action possible via l'URL | sécurité faite seulement dans le template | contrôle dans la **vue** |

## Exercices
1. Affiche pour chaque produit : « En stock » (> 10), « Presque épuisé » (1 à 10), « Rupture » (0), avec `if / elif / else`.
2. Affiche le bouton « Modifier » uniquement à l'auteur de l'article, et « Supprimer » uniquement à qui possède la permission `blog.delete_article`. Vérifie ensuite que la **vue** protège aussi l'accès.
3. Réécris la condition `(a or b) and c` de deux façons (imbrication, calcul dans la vue).
4. Compare `default` et `default_if_none` sur une valeur égale à `0`.
5. Fais un menu où le lien de la page courante reçoit `aria-current="page"`.
