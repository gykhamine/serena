"""Catalogue de balises Django Template Language (DTL/Jinja-like) pour
l'éditeur no-code de templates — Serena.

Même principe que css_catalog.py (propriétés CSS) et html_catalog.py
(balises HTML) : on ne tape jamais un tag « {% ... %} » à la main. On
choisit une CATÉGORIE, puis un TAG dans ce catalogue ; un gabarit prêt à
l'emploi (avec des espaces réservés éditables : condition, variable de
boucle, itérable, nom de bloc...) est inséré directement dans l'arbre du
template, au même endroit et avec la même mécanique d'insertion que pour
une balise HTML (widgets/django_templates_dialog.py::_build_html_insert_box
/ analyzer.write_insert_django_tag).

Chaque entrée porte :
  - une courte explication en français (bouton « Expliquer ») ;
  - un lien vers la documentation Django officielle (bouton « Documenter ») ;
  - un gabarit (`template`) : le texte exact inséré, avec des espaces
    réservés entre chevrons simples (ex. <condition>, <variable>) que
    l'utilisateur édite ensuite dans un champ avant de valider ;
  - `container` : True si le tag ouvre un scope avec un endXXX
    correspondant (if/for/block/with/comment/autoescape/spaceless/
    verbatim/filter) — dans ce cas le gabarit contient déjà les deux
    tags et un saut de ligne entre eux, l'élément inséré devient un vrai
    noeud "django_block" dans l'arbre (récursif : on peut ensuite lui
    ajouter des enfants exactement comme pour un <div>, §philosophie
    logic_editor_widget : les structures imbriquées (if/for) se
    manipulent comme des conteneurs, jamais comme du texte plat).

Volontairement centré sur les tags les plus utiles à l'édition visuelle
(pas un inventaire de TOUTE la bibliothèque de filtres — ceux-ci restent
utilisables tels quels dans les variables `{{ v|filtre }}`, hors du
périmètre "insertion de tag" de ce catalogue)."""
from __future__ import annotations
from dataclasses import dataclass, field
from ..i18n import t_ou

DOC_BASE = "https://docs.djangoproject.com/en/stable/ref/templates/builtins/"

CATEGORIES = [
    "Conditions",
    "Boucles",
    "Blocs & héritage",
    "Variables & affichage",
    "Inclusion & chargement",
    "Divers",
]


@dataclass
class DjangoTagDef:
    tag: str
    category: str
    explain: str
    template: str
    container: bool = False
    doc_url: str = ""
    # nom du placeholder principal mis en avant dans l'UI (celui que
    # l'utilisateur remplit en premier, ex. la condition d'un if) —
    # optionnel, purement pour l'ergonomie du formulaire.
    main_placeholder: str = ""

    def __post_init__(self):
        if not self.doc_url:
            self.doc_url = DOC_BASE + "#" + self.tag

    @property
    def explain_t(self) -> str:
        return t_ou("widgets/django_tag_catalog.py:explain:" + self.tag, self.explain)


# (tag, catégorie, explication FR, gabarit, conteneur, placeholder principal)
_RAW = [
    # ── Conditions ───────────────────────────────────────────────────────
    ("if", "Conditions",
     "Affiche le contenu seulement si la condition est vraie.",
     "{% if <condition> %}\n\n{% endif %}", True, "<condition>"),
    ("if / else", "Conditions",
     "Condition avec un contenu alternatif si elle est fausse.",
     "{% if <condition> %}\n\n{% else %}\n\n{% endif %}", True, "<condition>"),
    ("if / elif / else", "Conditions",
     "Condition à plusieurs branches (comme elif en Python).",
     "{% if <condition> %}\n\n{% elif <autre_condition> %}\n\n{% else %}\n\n{% endif %}",
     True, "<condition>"),
    ("ifchanged", "Conditions",
     "N'affiche le contenu que si sa valeur a changé depuis le dernier passage (dans une boucle).",
     "{% ifchanged %}\n\n{% endifchanged %}", True, ""),
    ("firstof", "Conditions",
     "Affiche la première variable de la liste qui n'est pas vide/false.",
     "{% firstof <var1> <var2> \"valeur par défaut\" %}", False, "<var1>"),

    # ── Boucles ──────────────────────────────────────────────────────────
    ("for", "Boucles",
     "Répète le contenu pour chaque élément d'une liste/queryset.",
     "{% for <item> in <iterable> %}\n\n{% endfor %}", True, "<iterable>"),
    ("for / empty", "Boucles",
     "Boucle avec un contenu de repli si la liste est vide.",
     "{% for <item> in <iterable> %}\n\n{% empty %}\n\n{% endfor %}", True, "<iterable>"),
    ("cycle", "Boucles",
     "Alterne entre plusieurs valeurs à chaque tour de boucle (ex. classes CSS zébrées).",
     '{% cycle "ligne-paire" "ligne-impaire" %}', False, ""),
    ("regroup", "Boucles",
     "Regroupe une liste par la valeur d'un attribut commun, pour l'afficher par groupes.",
     '{% regroup <iterable> by <attribut> as <groupes> %}\n\n{% endregroup %}', True, "<iterable>"),

    # ── Blocs & héritage ─────────────────────────────────────────────────
    ("block", "Blocs & héritage",
     "Définit une zone remplaçable par un template enfant (héritage de templates).",
     "{% block <nom_du_bloc> %}\n\n{% endblock %}", True, "<nom_du_bloc>"),
    ("extends", "Blocs & héritage",
     "Ce template hérite d'un template de base — doit être la toute première ligne du fichier.",
     '{% extends "<base.html>" %}', False, "<base.html>"),
    ("include", "Blocs & héritage",
     "Insère un autre template ici (fragment réutilisable).",
     '{% include "<fragment.html>" %}', False, "<fragment.html>"),
    ("with", "Blocs & héritage",
     "Définit une variable locale le temps du bloc (évite de répéter une expression coûteuse).",
     "{% with <nom>=<valeur> %}\n\n{% endwith %}", True, "<nom>"),

    # ── Variables & affichage ────────────────────────────────────────────
    ("{{ variable }}", "Variables & affichage",
     "Affiche la valeur d'une variable du contexte.",
     "{{ <variable> }}", False, "<variable>"),
    ("{{ variable|filtre }}", "Variables & affichage",
     "Affiche une variable transformée par un filtre (mise en forme, valeur par défaut...).",
     "{{ <variable>|<filtre> }}", False, "<variable>"),
    ("autoescape", "Variables & affichage",
     "Active/désactive l'échappement HTML automatique pour la zone.",
     "{% autoescape on %}\n\n{% endautoescape %}", True, ""),
    ("filter", "Variables & affichage",
     "Applique un filtre à tout le contenu texte de la zone.",
     "{% filter <filtre> %}\n\n{% endfilter %}", True, "<filtre>"),
    ("now", "Variables & affichage",
     "Affiche la date/heure actuelle selon un format donné.",
     '{% now "DATE_FORMAT" %}', False, ""),
    ("spaceless", "Variables & affichage",
     "Retire les espaces blancs entre les balises HTML de la zone (rendu plus compact).",
     "{% spaceless %}\n\n{% endspaceless %}", True, ""),
    ("verbatim", "Variables & affichage",
     "Empêche Django d'interpréter le contenu comme du DTL (utile pour afficher du code contenant {{ }}).",
     "{% verbatim %}\n\n{% endverbatim %}", True, ""),

    # ── Inclusion & chargement ───────────────────────────────────────────
    ("load", "Inclusion & chargement",
     "Charge une bibliothèque de tags/filtres personnalisée avant de l'utiliser.",
     "{% load <nom_librairie> %}", False, "<nom_librairie>"),
    ("static", "Inclusion & chargement",
     "Construit l'URL d'un fichier statique (CSS, JS, image) — nécessite {% load static %}.",
     '{% static "<chemin/vers/fichier>" %}', False, "<chemin/vers/fichier>"),
    ("url", "Inclusion & chargement",
     "Construit l'URL correspondant à un nom de vue (sans coder l'URL en dur).",
     "{% url '<nom_de_vue>' %}", False, "<nom_de_vue>"),
    ("csrf_token", "Inclusion & chargement",
     "Jeton de protection CSRF, obligatoire dans tout <form method=\"post\">.",
     "{% csrf_token %}", False, ""),

    # ── Divers ───────────────────────────────────────────────────────────
    ("comment", "Divers",
     "Bloc de commentaire multi-lignes, jamais rendu (contrairement à {# #} qui est sur une ligne).",
     "{% comment %}\n\n{% endcomment %}", True, ""),
    ("{# commentaire #}", "Divers",
     "Commentaire court sur une ligne, jamais rendu.",
     "{# <commentaire> #}", False, "<commentaire>"),
    ("widthratio", "Divers",
     "Calcule un pourcentage/ratio, utile pour une largeur de barre de progression.",
     "{% widthratio <valeur> <max> 100 %}", False, "<valeur>"),
    ("templatetag", "Divers",
     "Affiche littéralement une accolade/pourcentage de syntaxe DTL (openblock, closevar...).",
     "{% templatetag openblock %}", False, ""),
    ("lorem", "Divers",
     "Génère du texte de remplissage (lorem ipsum) — utile pour prototyper une mise en page.",
     "{% lorem 2 p %}", False, ""),
]

CATALOG: dict = {
    tag: DjangoTagDef(tag=tag, category=cat, explain=explain, template=tmpl,
                       container=container, main_placeholder=ph)
    for tag, cat, explain, tmpl, container, ph in _RAW
}


def catalog_by_category() -> dict:
    """Retourne {catégorie: [DjangoTagDef, ...]} trié, pour peupler l'UI
    (sélection catégorie -> tag -> gabarit éditable, jamais de texte libre
    pour le NOM du tag) — même signature que css_catalog/html_catalog."""
    out = {cat: [] for cat in CATEGORIES}
    for entry in CATALOG.values():
        out.setdefault(entry.category, []).append(entry)
    for cat in out:
        out[cat].sort(key=lambda e: e.tag)
    return out


def get_tag(tag: str):
    return CATALOG.get(tag)


def categories_affichees() -> list:
    """Noms de catégories traduits pour l'affichage (CATEGORIES reste la clé interne de regroupement)."""
    return [t_ou("widgets/django_tag_catalog.py:categorie:" + c, c) for c in CATEGORIES]
