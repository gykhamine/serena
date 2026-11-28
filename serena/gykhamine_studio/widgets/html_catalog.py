"""Catalogue de balises HTML pour l'éditeur no-code de templates —
Serena.

Même principe que css_catalog.py, appliqué cette fois au NOM de la balise
plutôt qu'au nom de la propriété CSS : on ne tape jamais une balise à la
main dans le champ libre de l'onglet « Structure » (§22 « insérer »). On
choisit une CATÉGORIE, puis une BALISE dans ce catalogue, et le bouton
« 🧩 Utiliser » pré-remplit le formulaire d'insertion existant
(can_write_insert / write_insert_element dans django_template_analyzer.py)
— aucune nouvelle mécanique d'écriture, on réutilise celle déjà en place.

Chaque entrée porte :
  - une courte explication en français (bouton "Expliquer") ;
  - un lien de documentation MDN (bouton "Documenter") ;
  - une liste d'attributs usuels avec une valeur de départ (appliqués d'un
    clic dans le champ attributs, ou utilisés comme point de départ
    éditable) — le pendant des "presets" de css_catalog.py ;
  - si la balise est auto-fermante (void element, ex. <img>, <br>), le
    champ "contenu texte" du formulaire d'insertion est désactivé côté UI.

Volontairement large (pas seulement les balises les plus courantes) pour
que l'utilisateur n'ait plus jamais besoin de chercher un nom de balise
ailleurs — même exigence que pour le catalogue CSS."""
from __future__ import annotations
from dataclasses import dataclass, field
from ..i18n import t_ou

MDN_BASE = "https://developer.mozilla.org/fr/docs/Web/HTML/Element/"

CATEGORIES = [
    "Structure & sémantique",
    "Titres & texte",
    "Listes",
    "Tableaux",
    "Liens & navigation",
    "Formulaires",
    "Médias & embarqué",
    "Scripts & métadonnées",
    "Interactif (HTML5)",
    "Autres",
]

# Balises auto-fermantes (aucun contenu ni balise fermante) — même liste que
# VOID_ELEMENTS dans django_template_analyzer.py ; dupliquée ici volontai-
# rement (petit ensemble figé par la norme HTML, ne bouge jamais) pour que
# ce module reste autonome, sans import croisé widgets -> analyzer -> widgets.
VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}


@dataclass
class HtmlTagDef:
    tag: str
    category: str
    explain: str
    # (nom d'attribut, valeur de départ usuelle) — presets appliqués d'un
    # clic dans le champ « attributs » du formulaire d'insertion existant.
    attrs: list = field(default_factory=list)
    doc_url: str = ""
    void: bool = False

    def __post_init__(self):
        if not self.doc_url:
            self.doc_url = MDN_BASE + self.tag
        if not self.void:
            self.void = self.tag in VOID_TAGS

    @property
    def explain_t(self) -> str:
        return t_ou("widgets/html_catalog.py:explain:" + self.tag, self.explain)


# (balise, catégorie, explication FR, [(attribut, valeur de départ), ...])
_RAW = [
    # ── Structure & sémantique ───────────────────────────────────────────
    ("html", "Structure & sémantique", "Élément racine du document (rare dans un template qui extends une base).",
     [("lang", "fr")]),
    ("head", "Structure & sémantique", "Métadonnées de la page (titre, liens CSS, meta) — non affiché.", []),
    ("title", "Structure & sémantique", "Titre de l'onglet/de la fenêtre du navigateur.", []),
    ("body", "Structure & sémantique", "Contenu visible de la page (rare dans un template qui extends une base).", []),
    ("div", "Structure & sémantique", "Bloc générique sans sens particulier, pour regrouper/mettre en page.", []),
    ("span", "Structure & sémantique", "Élément en ligne générique, pour styler une portion de texte.", []),
    ("header", "Structure & sémantique", "En-tête d'une page ou d'une section (souvent logo/titre/nav).", []),
    ("nav", "Structure & sémantique", "Bloc de liens de navigation principaux.", []),
    ("main", "Structure & sémantique", "Contenu principal unique de la page (un seul par page).", []),
    ("section", "Structure & sémantique", "Section thématique de contenu, généralement avec son propre titre.", []),
    ("article", "Structure & sémantique",
     "Contenu autonome et réutilisable seul (article de blog, carte produit…).", []),
    ("aside", "Structure & sémantique", "Contenu complémentaire, en marge du contenu principal.", []),
    ("footer", "Structure & sémantique", "Pied d'une page ou d'une section (crédits, liens légaux…).", []),
    ("figure", "Structure & sémantique", "Regroupe une illustration (image, code, graphique) et sa légende.", []),
    ("figcaption", "Structure & sémantique", "Légende d'un élément <figure>.", []),
    ("address", "Structure & sémantique", "Coordonnées de contact pour l'auteur du document ou de l'article.", []),
    ("details", "Structure & sémantique", "Bloc de contenu repliable/dépliable par l'utilisateur.", []),
    ("summary", "Structure & sémantique", "Résumé toujours visible d'un <details>, sert de bouton d'ouverture.", []),
    ("dialog", "Structure & sémantique", "Boîte de dialogue native (modale ou non).", [("open", "")]),
    ("template", "Structure & sémantique",
     "Contenu inerte, non rendu, réutilisé par du script (cloné dynamiquement).", []),
    ("search", "Structure & sémantique", "Zone regroupant les commandes de recherche/filtrage du site ou de la page.", []),
    ("hgroup", "Structure & sémantique",
     "Regroupe un titre (h1-h6) avec son sous-titre ou son slogan associé.", []),
    ("slot", "Structure & sémantique",
     "Emplacement réservé dans un composant web (<template>/Shadow DOM) où insérer du contenu externe.",
     [("name", "")]),

    # ── Titres & texte ───────────────────────────────────────────────────
    ("h1", "Titres & texte", "Titre de plus haut niveau (un par page idéalement).", []),
    ("h2", "Titres & texte", "Titre de section de niveau 2.", []),
    ("h3", "Titres & texte", "Titre de section de niveau 3.", []),
    ("h4", "Titres & texte", "Titre de section de niveau 4.", []),
    ("h5", "Titres & texte", "Titre de section de niveau 5.", []),
    ("h6", "Titres & texte", "Titre de section de niveau 6 (le plus bas).", []),
    ("p", "Titres & texte", "Paragraphe de texte.", []),
    ("strong", "Titres & texte", "Texte à forte importance (généralement affiché en gras).", []),
    ("em", "Titres & texte", "Texte mis en emphase (généralement affiché en italique).", []),
    ("small", "Titres & texte", "Texte de portée secondaire (mentions légales, petits caractères).", []),
    ("mark", "Titres & texte", "Texte surligné, pertinent dans le contexte actuel.", []),
    ("abbr", "Titres & texte", "Abréviation ou sigle, avec sa signification complète en info-bulle.",
     [("title", "signification complète")]),
    ("blockquote", "Titres & texte", "Citation longue, mise en retrait.", [("cite", "https://source.example")]),
    ("q", "Titres & texte", "Citation courte, en ligne (avec guillemets automatiques).",
     [("cite", "https://source.example")]),
    ("cite", "Titres & texte", "Référence au titre d'une œuvre citée (livre, film, article…).", []),
    ("code", "Titres & texte", "Extrait de code informatique, affiché avec une police à chasse fixe.", []),
    ("pre", "Titres & texte", "Texte préformaté : les espaces et retours à la ligne sont conservés tels quels.", []),
    ("br", "Titres & texte", "Saut de ligne forcé à l'intérieur d'un bloc de texte.", []),
    ("hr", "Titres & texte", "Séparateur thématique horizontal entre deux blocs de contenu.", []),
    ("sup", "Titres & texte", "Texte en exposant (ex. puissance mathématique, note de bas de page).", []),
    ("sub", "Titres & texte", "Texte en indice (ex. formule chimique).", []),
    ("time", "Titres & texte", "Date ou heure, lisible par les machines via l'attribut datetime.",
     [("datetime", "2026-01-01")]),
    ("del", "Titres & texte", "Texte supprimé par rapport à une version précédente (affiché barré).", []),
    ("ins", "Titres & texte", "Texte ajouté par rapport à une version précédente (affiché souligné).", []),
    ("i", "Titres & texte",
     "Texte dans une voix/humeur différente sans importance particulière (terme technique, pensée…).", []),
    ("b", "Titres & texte", "Texte mis en avant visuellement sans importance particulière (mot-clé, marque…).", []),
    ("u", "Titres & texte", "Texte annoté non textuellement (ex. faute repérée) — rarement le bon choix.", []),
    ("s", "Titres & texte", "Texte qui n'est plus exact ou plus pertinent (mais pas une suppression, voir <del>).", []),
    ("dfn", "Titres & texte", "Terme dont la définition est donnée juste à côté ou dans le même paragraphe.", []),
    ("bdi", "Titres & texte",
     "Isole un texte dont le sens de lecture (LTR/RTL) est inconnu, pour ne pas perturber la mise en page.", []),
    ("bdo", "Titres & texte", "Force le sens de lecture du texte (gauche à droite ou l'inverse).",
     [("dir", "rtl")]),
    ("ruby", "Titres & texte", "Annotation phonétique au-dessus d'un texte (lecture de caractères d'Asie de l'Est).", []),
    ("rt", "Titres & texte", "Texte de l'annotation phonétique à l'intérieur d'un <ruby>.", []),
    ("rp", "Titres & texte",
     "Parenthèses de repli pour les navigateurs ne supportant pas l'affichage <ruby>.", []),

    # ── Listes ───────────────────────────────────────────────────────────
    ("ul", "Listes", "Liste non ordonnée (à puces).", []),
    ("ol", "Listes", "Liste ordonnée (numérotée).", []),
    ("li", "Listes", "Élément d'une liste <ul> ou <ol>.", []),
    ("dl", "Listes", "Liste de définitions (paires terme/description).", []),
    ("dt", "Listes", "Terme défini dans une liste de définitions <dl>.", []),
    ("dd", "Listes", "Description associée à un terme <dt> dans une <dl>.", []),

    # ── Tableaux ─────────────────────────────────────────────────────────
    ("table", "Tableaux", "Tableau de données.", []),
    ("caption", "Tableaux", "Légende/titre du tableau.", []),
    ("thead", "Tableaux", "Groupe des lignes d'en-tête du tableau.", []),
    ("tbody", "Tableaux", "Groupe des lignes de contenu du tableau.", []),
    ("tfoot", "Tableaux", "Groupe des lignes de pied du tableau (totaux…).", []),
    ("tr", "Tableaux", "Ligne du tableau.", []),
    ("th", "Tableaux", "Cellule d'en-tête du tableau (titre de colonne/ligne).", [("scope", "col")]),
    ("td", "Tableaux", "Cellule de données du tableau.", []),
    ("colgroup", "Tableaux", "Regroupe des colonnes pour leur appliquer un style commun.", []),
    ("col", "Tableaux", "Définit le style d'une ou plusieurs colonnes à l'intérieur d'un <colgroup>.",
     [("span", "1")]),

    # ── Liens & navigation ───────────────────────────────────────────────
    ("a", "Liens & navigation", "Lien hypertexte vers une autre page, une ancre ou une ressource.",
     [("href", "#"), ("target", "_blank"), ("rel", "noopener")]),
    ("map", "Liens & navigation", "Définit une carte cliquable associée à une image (avec des <area>).",
     [("name", "carte")]),
    ("area", "Liens & navigation", "Zone cliquable d'une carte d'image <map>, avec sa propre destination.",
     [("shape", "rect"), ("coords", ""), ("href", "")]),

    # ── Formulaires ──────────────────────────────────────────────────────
    ("form", "Formulaires", "Formulaire de saisie, envoyé au serveur à la validation.",
     [("method", "post"), ("action", "")]),
    ("label", "Formulaires", "Légende associée à un champ de formulaire (accessibilité, clic ciblé).",
     [("for", "id-du-champ")]),
    ("input", "Formulaires", "Champ de saisie générique (texte, case à cocher, fichier… selon type).",
     [("type", "text"), ("name", ""), ("placeholder", "")]),
    ("textarea", "Formulaires", "Champ de saisie de texte multiligne.",
     [("name", ""), ("rows", "4")]),
    ("select", "Formulaires", "Liste déroulante de choix.", [("name", "")]),
    ("option", "Formulaires", "Choix disponible à l'intérieur d'un <select>.", [("value", "")]),
    ("optgroup", "Formulaires", "Regroupe visuellement plusieurs <option> sous un même libellé.",
     [("label", "")]),
    ("button", "Formulaires", "Bouton cliquable (soumission de formulaire ou action via script).",
     [("type", "button")]),
    ("fieldset", "Formulaires", "Regroupe un ensemble de champs liés, avec une bordure visuelle.", []),
    ("legend", "Formulaires", "Titre d'un <fieldset>.", []),
    ("datalist", "Formulaires", "Liste de suggestions pré-remplies pour un champ <input>.", []),
    ("output", "Formulaires", "Résultat d'un calcul, généralement mis à jour par script.",
     [("for", "id-du-champ")]),
    ("progress", "Formulaires", "Barre de progression d'une tâche.",
     [("value", "50"), ("max", "100")]),
    ("meter", "Formulaires", "Jauge de mesure dans une plage connue (ex. niveau, score).",
     [("value", "0.6"), ("min", "0"), ("max", "1")]),

    # ── Médias & embarqué ────────────────────────────────────────────────
    ("img", "Médias & embarqué", "Image intégrée dans la page.",
     [("src", ""), ("alt", ""), ("loading", "lazy")]),
    ("picture", "Médias & embarqué",
     "Conteneur pour plusieurs sources d'image alternatives (responsive/format).", []),
    ("source", "Médias & embarqué", "Source alternative pour <picture>, <video> ou <audio>.",
     [("srcset", ""), ("type", "")]),
    ("audio", "Médias & embarqué", "Lecteur audio intégré.", [("controls", "")]),
    ("video", "Médias & embarqué", "Lecteur vidéo intégré.", [("controls", "")]),
    ("track", "Médias & embarqué", "Piste de sous-titres/légendes pour <video> ou <audio>.",
     [("kind", "subtitles"), ("srclang", "fr")]),
    ("iframe", "Médias & embarqué", "Intègre une autre page HTML dans un cadre.",
     [("src", ""), ("title", "")]),
    ("embed", "Médias & embarqué", "Intègre un contenu externe géré par un plugin/le navigateur.",
     [("src", ""), ("type", "")]),
    ("object", "Médias & embarqué", "Intègre une ressource externe (PDF, contenu multimédia…).",
     [("data", ""), ("type", "")]),
    ("param", "Médias & embarqué", "Paramètre passé à un <object> (obsolescent, encore rencontré sur d'anciens sites).",
     [("name", ""), ("value", "")]),
    ("canvas", "Médias & embarqué", "Zone de dessin pilotée par script (graphiques, jeux…).",
     [("width", "300"), ("height", "150")]),
    ("svg", "Médias & embarqué", "Graphique vectoriel intégré directement dans le HTML.", []),

    # ── Scripts & métadonnées ────────────────────────────────────────────
    ("script", "Scripts & métadonnées", "Code JavaScript exécuté par le navigateur, ou fichier externe.",
     [("src", ""), ("defer", "")]),
    ("noscript", "Scripts & métadonnées", "Contenu affiché uniquement si JavaScript est désactivé.", []),
    ("link", "Scripts & métadonnées", "Ressource externe liée au document (feuille de style, icône…).",
     [("rel", "stylesheet"), ("href", "")]),
    ("meta", "Scripts & métadonnées",
     "Métadonnée du document (encodage, description, réglages d'affichage mobile…).",
     [("name", "description"), ("content", "")]),
    ("style", "Scripts & métadonnées", "Feuille de style CSS intégrée directement dans le document.", []),
    ("base", "Scripts & métadonnées", "URL de base par défaut pour tous les liens relatifs de la page.",
     [("href", "/")]),

    # ── Interactif (HTML5) ───────────────────────────────────────────────
    ("menu", "Interactif (HTML5)", "Liste d'éléments pouvant représenter des commandes/actions.", []),
    ("data", "Interactif (HTML5)", "Associe une valeur machine-lisible à un contenu (via l'attribut value).",
     [("value", "")]),

    # ── Autres ───────────────────────────────────────────────────────────
    ("wbr", "Autres", "Point de coupure de mot optionnel, si le navigateur en a besoin pour ne pas déborder.", []),
    ("kbd", "Autres", "Texte représentant une saisie clavier de l'utilisateur.", []),
    ("samp", "Autres", "Texte représentant la sortie d'un programme ou d'un script.", []),
    ("var", "Autres", "Variable dans une expression mathématique ou un extrait de code.", []),
    # § 15/09/2026 « catalogue HTML exhaustif » : les deux seules balises
    # de la spécification HTML absentes jusqu'ici (comparé à l'inventaire
    # complet des catégories de contenu du living standard) — rarement
    # utilisées dans un template Django classique, mais un catalogue qui
    # se veut exhaustif ne doit pas forcer à sortir chercher ailleurs.
    ("math", "Autres", "Racine d'une formule MathML intégrée directement dans le HTML.", []),
    ("portal", "Autres",
     "Aperçu intégré d'une autre page, activable en navigation plein document (API expérimentale).",
     [("src", "")]),
]

# § 15/09/2026 « catalogue HTML exhaustif » (suite) : attributs UNIVERSELS,
# valides sur (quasiment) N'IMPORTE QUELLE balise — id/class/style/title/
# lang/dir/tabindex/data-*/aria-*/role... — jusqu'ici absents du picker dès
# qu'une balise n'avait pas d'attrs "usuels" spécifiques (ex. <p>, <div> :
# `attrs: []` ci-dessus). Présentés à part (jamais dupliqués dans chaque
# HtmlTagDef.attrs) et ajoutés en plus des présets spécifiques à la balise
# dans open_html_attr_picker (widgets/html_editor_widget.py) — même
# principe que les propriétés CSS "universelles" (margin/padding) ne sont
# pas répétées pour chaque sélecteur dans css_catalog.py.
GLOBAL_ATTRS = [
    ("id", ""), ("class", ""), ("style", ""), ("title", ""),
    ("lang", "fr"), ("dir", "ltr"), ("hidden", ""), ("tabindex", "0"),
    ("contenteditable", "true"), ("draggable", "true"), ("spellcheck", "true"),
    ("translate", "yes"), ("data-", ""),
    ("role", ""), ("aria-label", ""), ("aria-hidden", "true"),
    ("aria-describedby", ""), ("aria-live", "polite"),
]

CATALOG: dict = {
    tag: HtmlTagDef(tag=tag, category=cat, explain=explain, attrs=list(attrs))
    for tag, cat, explain, attrs in _RAW
}


def catalog_by_category() -> dict:
    """Retourne {catégorie: [HtmlTagDef, ...]} trié, pour peupler l'UI
    (sélection catégorie -> balise -> attributs, jamais de texte libre
    pour le NOM de la balise) — même signature que
    css_catalog.catalog_by_category()."""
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
    return [t_ou("widgets/html_catalog.py:categorie:" + c, c) for c in CATEGORIES]
