"""Catalogue de propriétés CSS pour l'éditeur no-code de templates —
Serena.

Principe demandé par le client : on n'écrit jamais du CSS à la main. On
choisit un sélecteur (voir `list_page_selectors` dans
django_template_analyzer.py), puis on choisit un STYLE dans ce catalogue,
organisé par catégorie, et on l'applique directement — jamais de champ
texte libre pour le nom de la propriété. Chaque entrée porte :
  - une courte explication en français (bouton "Expliquer") ;
  - un lien de documentation MDN (bouton "Documenter") ;
  - une liste de valeurs prédéfinies usuelles (appliquées d'un clic, ou
    utilisées comme point de départ éditable).

Volontairement large (pas seulement "les plus utilisées") pour que
l'utilisateur n'ait plus jamais besoin de chercher un attribut CSS
ailleurs — cf. demande explicite du client.

v2/v3 (élargissements successifs du catalogue) : les 9 catégories
d'origine sont complétées (propriétés logiques, formes/masques, 3D,
compteurs, plus de raccourcis…) et 5 nouvelles catégories couvrent ce qui
manquait — variables/fonctions, défilement & ancrage, colonnes &
tableaux, accessibilité & impression, compteurs & génération de contenu.
Même structure de données, même API (`catalog_by_category`,
`get_property`) : rien à changer côté UI pour en bénéficier."""
from __future__ import annotations
from dataclasses import dataclass, field
from ..i18n import t_ou

MDN_BASE = "https://developer.mozilla.org/fr/docs/Web/CSS/"

CATEGORIES = [
    "Boîte / Layout",
    "Flexbox",
    "Grid",
    "Typographie",
    "Couleurs & fond",
    "Bordures & arrondis",
    "Effets",
    "Transitions & animations",
    "Variables & fonctions",
    "Défilement & ancrage",
    "Colonnes & tableaux",
    "Accessibilité & impression",
    "Compteurs & génération de contenu",
    "Autres",
]


@dataclass
class CssPropertyDef:
    prop: str
    category: str
    explain: str
    presets: list = field(default_factory=list)
    doc_url: str = ""

    def __post_init__(self):
        if not self.doc_url:
            self.doc_url = MDN_BASE + self.prop

    @property
    def explain_t(self) -> str:
        return t_ou("widgets/css_catalog.py:explain:" + self.prop, self.explain)


# (propriété, catégorie, explication FR, valeurs prédéfinies usuelles)
_RAW = [
    # ── Boîte / Layout ───────────────────────────────────────────────────
    ("display", "Boîte / Layout", "Définit le mode d'affichage de l'élément (bloc, en ligne, flex, grid, masqué…).",
     ["block", "inline", "inline-block", "flex", "grid", "none", "contents"]),
    ("position", "Boîte / Layout", "Définit comment l'élément est positionné dans la page.",
     ["static", "relative", "absolute", "fixed", "sticky"]),
    ("top", "Boîte / Layout", "Décalage depuis le haut quand la position n'est pas statique.", ["0", "10px", "50%"]),
    ("right", "Boîte / Layout", "Décalage depuis la droite quand la position n'est pas statique.", ["0", "10px", "50%"]),
    ("bottom", "Boîte / Layout", "Décalage depuis le bas quand la position n'est pas statique.", ["0", "10px", "50%"]),
    ("left", "Boîte / Layout", "Décalage depuis la gauche quand la position n'est pas statique.", ["0", "10px", "50%"]),
    ("inset", "Boîte / Layout", "Raccourci pour top/right/bottom/left en une seule valeur.", ["0", "10px", "0 auto"]),
    ("width", "Boîte / Layout", "Largeur de l'élément.", ["auto", "100%", "50%", "200px", "100vw", "fit-content"]),
    ("height", "Boîte / Layout", "Hauteur de l'élément.", ["auto", "100%", "200px", "100vh", "fit-content"]),
    ("min-width", "Boîte / Layout", "Largeur minimale autorisée.", ["0", "100px", "50%"]),
    ("max-width", "Boîte / Layout", "Largeur maximale autorisée.", ["none", "100%", "600px"]),
    ("min-height", "Boîte / Layout", "Hauteur minimale autorisée.", ["0", "100px", "50vh"]),
    ("max-height", "Boîte / Layout", "Hauteur maximale autorisée.", ["none", "100%", "600px"]),
    ("margin", "Boîte / Layout", "Marge extérieure sur les 4 côtés (raccourci).", ["0", "auto", "8px", "16px", "0 auto"]),
    ("margin-top", "Boîte / Layout", "Marge extérieure du haut.", ["0", "8px", "16px", "auto"]),
    ("margin-right", "Boîte / Layout", "Marge extérieure de droite.", ["0", "8px", "16px", "auto"]),
    ("margin-bottom", "Boîte / Layout", "Marge extérieure du bas.", ["0", "8px", "16px", "auto"]),
    ("margin-left", "Boîte / Layout", "Marge extérieure de gauche.", ["0", "8px", "16px", "auto"]),
    ("margin-inline", "Boîte / Layout", "Marge logique gauche/droite (s'adapte au sens de lecture).", ["0", "auto", "8px"]),
    ("margin-block", "Boîte / Layout", "Marge logique haut/bas (s'adapte au mode d'écriture).", ["0", "8px", "16px"]),
    ("padding", "Boîte / Layout", "Espace intérieur sur les 4 côtés (raccourci).", ["0", "8px", "16px", "24px"]),
    ("padding-top", "Boîte / Layout", "Espace intérieur du haut.", ["0", "8px", "16px"]),
    ("padding-right", "Boîte / Layout", "Espace intérieur de droite.", ["0", "8px", "16px"]),
    ("padding-bottom", "Boîte / Layout", "Espace intérieur du bas.", ["0", "8px", "16px"]),
    ("padding-left", "Boîte / Layout", "Espace intérieur de gauche.", ["0", "8px", "16px"]),
    ("padding-inline", "Boîte / Layout", "Espace intérieur logique gauche/droite.", ["0", "8px", "16px"]),
    ("padding-block", "Boîte / Layout", "Espace intérieur logique haut/bas.", ["0", "8px", "16px"]),
    ("box-sizing", "Boîte / Layout", "Détermine si padding/bordure sont inclus dans la largeur/hauteur déclarées.",
     ["content-box", "border-box"]),
    ("overflow", "Boîte / Layout", "Comportement quand le contenu dépasse la boîte.", ["visible", "hidden", "scroll", "auto"]),
    ("overflow-x", "Boîte / Layout", "Débordement horizontal.", ["visible", "hidden", "scroll", "auto"]),
    ("overflow-y", "Boîte / Layout", "Débordement vertical.", ["visible", "hidden", "scroll", "auto"]),
    ("visibility", "Boîte / Layout",
     "Cache l'élément sans retirer l'espace qu'il occupe (contrairement à display:none).",
     ["visible", "hidden", "collapse"]),
    ("z-index", "Boîte / Layout", "Ordre d'empilement des éléments qui se superposent.", ["auto", "0", "1", "10", "100"]),
    ("float", "Boîte / Layout", "Fait flotter l'élément à gauche ou à droite (mise en page ancienne).",
     ["none", "left", "right"]),
    ("clear", "Boîte / Layout", "Empêche l'élément de se placer à côté d'un élément flottant.",
     ["none", "left", "right", "both"]),
    ("inline-size", "Boîte / Layout", "Largeur logique (équivalent de width, s'adapte au mode d'écriture).",
     ["auto", "100%", "200px"]),
    ("block-size", "Boîte / Layout", "Hauteur logique (équivalent de height, s'adapte au mode d'écriture).",
     ["auto", "100%", "200px"]),
    ("isolation", "Boîte / Layout", "Force un nouveau contexte d'empilement, utile avec z-index/blend.",
     ["auto", "isolate"]),
    ("contain", "Boîte / Layout", "Isole le rendu/la mise en page de l'élément pour de meilleures performances.",
     ["none", "layout", "paint", "content", "strict"]),
    ("content-visibility", "Boîte / Layout",
     "Saute le rendu du contenu hors écran pour accélérer l'affichage (listes longues…).",
     ["visible", "auto", "hidden"]),
    ("contain-intrinsic-size", "Boîte / Layout",
     "Taille de substitution réservée pour un élément dont le rendu est sauté (content-visibility: auto).",
     ["auto 300px", "300px 200px"]),
    ("inset-inline", "Boîte / Layout", "Décalage logique gauche/droite (position non statique), s'adapte au sens de lecture.",
     ["0", "10px", "auto"]),
    ("inset-block", "Boîte / Layout", "Décalage logique haut/bas (position non statique), s'adapte au mode d'écriture.",
     ["0", "10px", "auto"]),
    ("margin-inline-start", "Boîte / Layout", "Marge logique de début de ligne (gauche en français).",
     ["0", "8px", "16px"]),
    ("margin-inline-end", "Boîte / Layout", "Marge logique de fin de ligne (droite en français).",
     ["0", "8px", "16px"]),
    ("padding-inline-start", "Boîte / Layout", "Espace intérieur logique de début de ligne.", ["0", "8px", "16px"]),
    ("padding-inline-end", "Boîte / Layout", "Espace intérieur logique de fin de ligne.", ["0", "8px", "16px"]),

    # ── Flexbox ───────────────────────────────────────────────────────────
    ("flex-direction", "Flexbox", "Sens des éléments dans un conteneur flex.",
     ["row", "row-reverse", "column", "column-reverse"]),
    ("flex-wrap", "Flexbox", "Autorise ou non les éléments flex à passer à la ligne.",
     ["nowrap", "wrap", "wrap-reverse"]),
    ("flex-flow", "Flexbox", "Raccourci pour flex-direction + flex-wrap.", ["row wrap", "column nowrap"]),
    ("justify-content", "Flexbox", "Alignement des éléments le long de l'axe principal.",
     ["flex-start", "center", "flex-end", "space-between", "space-around", "space-evenly"]),
    ("align-items", "Flexbox", "Alignement des éléments le long de l'axe transversal.",
     ["stretch", "flex-start", "center", "flex-end", "baseline"]),
    ("align-content", "Flexbox", "Alignement des lignes flex quand il y en a plusieurs.",
     ["stretch", "flex-start", "center", "flex-end", "space-between"]),
    ("align-self", "Flexbox", "Alignement d'un élément flex précis, remplace align-items pour lui.",
     ["auto", "flex-start", "center", "flex-end", "stretch"]),
    ("justify-self", "Flexbox", "Alignement horizontal d'un élément flex/grid précis sur son axe.",
     ["auto", "start", "center", "end", "stretch"]),
    ("gap", "Flexbox", "Espace entre les éléments d'un conteneur flex ou grid.", ["0", "8px", "16px", "24px"]),
    ("row-gap", "Flexbox", "Espace entre les lignes uniquement.", ["0", "8px", "16px"]),
    ("column-gap", "Flexbox", "Espace entre les colonnes uniquement.", ["0", "8px", "16px"]),
    ("flex", "Flexbox", "Raccourci grow/shrink/basis en une seule valeur.", ["1", "auto", "0 1 200px", "none"]),
    ("flex-grow", "Flexbox", "Capacité de l'élément à grandir pour occuper l'espace disponible.", ["0", "1", "2"]),
    ("flex-shrink", "Flexbox", "Capacité de l'élément à rétrécir si nécessaire.", ["0", "1"]),
    ("flex-basis", "Flexbox", "Taille de base de l'élément avant répartition de l'espace.", ["auto", "0", "200px"]),
    ("order", "Flexbox", "Ordre d'affichage de l'élément par rapport à ses frères flex.", ["0", "1", "-1"]),

    # ── Grid ─────────────────────────────────────────────────────────────
    ("grid-template-columns", "Grid", "Définit les colonnes de la grille.",
     ["repeat(3, 1fr)", "1fr 1fr 1fr", "200px auto", "repeat(auto-fit, minmax(200px, 1fr))"]),
    ("grid-template-rows", "Grid", "Définit les lignes de la grille.", ["repeat(2, 1fr)", "auto auto"]),
    ("grid-template-areas", "Grid", "Nomme des zones de la grille pour placer des éléments par nom.",
     ['"header header" "sidebar content"']),
    ("grid-template", "Grid", "Raccourci pour rows/columns/areas en une déclaration.",
     ['"header" auto "content" 1fr / auto']),
    ("grid-column", "Grid", "Position/étendue de l'élément sur les colonnes.", ["1 / 3", "span 2"]),
    ("grid-row", "Grid", "Position/étendue de l'élément sur les lignes.", ["1 / 3", "span 2"]),
    ("grid-column-start", "Grid", "Ligne de colonne de départ de l'élément.", ["1", "2", "auto"]),
    ("grid-column-end", "Grid", "Ligne de colonne de fin de l'élément.", ["3", "span 2", "auto"]),
    ("grid-row-start", "Grid", "Ligne de départ de l'élément.", ["1", "2", "auto"]),
    ("grid-row-end", "Grid", "Ligne de fin de l'élément.", ["3", "span 2", "auto"]),
    ("grid-area", "Grid", "Place l'élément dans une zone nommée de la grille.", ["header"]),
    ("grid-auto-flow", "Grid", "Sens de placement automatique des éléments non positionnés explicitement.",
     ["row", "column", "row dense", "column dense"]),
    ("grid-auto-columns", "Grid", "Taille des colonnes créées implicitement.", ["auto", "1fr", "100px"]),
    ("grid-auto-rows", "Grid", "Taille des lignes créées implicitement.", ["auto", "1fr", "100px"]),
    ("grid-gap", "Grid", "Espace entre les cellules de la grille (alias de gap pour grid).", ["8px", "16px"]),
    ("justify-items", "Grid", "Alignement horizontal du contenu dans chaque cellule de la grille.",
     ["stretch", "start", "center", "end"]),
    ("place-items", "Grid", "Raccourci pour align-items + justify-items.", ["center", "stretch"]),
    ("place-content", "Grid", "Raccourci pour align-content + justify-content.", ["center", "space-between"]),
    ("place-self", "Grid", "Raccourci pour align-self + justify-self sur un élément précis.", ["center", "stretch"]),

    # ── Typographie ──────────────────────────────────────────────────────
    ("font-family", "Typographie", "Police de caractères utilisée.",
     ["Arial, sans-serif", "'Helvetica Neue', sans-serif", "Georgia, serif", "monospace"]),
    ("font-size", "Typographie", "Taille du texte.", ["14px", "16px", "1rem", "1.25rem", "2em"]),
    ("font-weight", "Typographie", "Graisse du texte.", ["normal", "bold", "300", "600", "700"]),
    ("font-style", "Typographie", "Style italique ou normal du texte.", ["normal", "italic", "oblique"]),
    ("font-variant", "Typographie", "Variante typographique (ex. petites capitales).",
     ["normal", "small-caps"]),
    ("font", "Typographie", "Raccourci style/graisse/taille/interligne/police en une déclaration.",
     ["italic bold 16px/1.5 Arial, sans-serif"]),
    ("line-height", "Typographie", "Hauteur de ligne (interligne).", ["normal", "1.2", "1.5", "1.8"]),
    ("letter-spacing", "Typographie", "Espacement entre les lettres.", ["normal", "0.5px", "1px", "2px"]),
    ("word-spacing", "Typographie", "Espacement entre les mots.", ["normal", "2px", "4px"]),
    ("text-align", "Typographie", "Alignement horizontal du texte.", ["left", "center", "right", "justify"]),
    ("text-align-last", "Typographie", "Alignement de la dernière ligne d'un paragraphe justifié.",
     ["auto", "left", "center", "right"]),
    ("text-indent", "Typographie", "Retrait de la première ligne d'un bloc de texte.", ["0", "1em", "2em"]),
    ("text-decoration", "Typographie", "Décoration du texte (soulignement, barré…).",
     ["none", "underline", "line-through", "overline"]),
    ("text-decoration-color", "Typographie", "Couleur du trait de décoration du texte.",
     ["currentColor", "#ff0000"]),
    ("text-decoration-style", "Typographie", "Style du trait de décoration du texte.",
     ["solid", "double", "dotted", "dashed", "wavy"]),
    ("text-transform", "Typographie", "Transformation de la casse du texte.",
     ["none", "uppercase", "lowercase", "capitalize"]),
    ("white-space", "Typographie", "Gestion des espaces et retours à la ligne dans le texte.",
     ["normal", "nowrap", "pre", "pre-wrap"]),
    ("text-overflow", "Typographie", "Comportement quand le texte dépasse (souvent avec overflow:hidden).",
     ["clip", "ellipsis"]),
    ("word-break", "Typographie", "Règles de coupure des mots trop longs.", ["normal", "break-all", "break-word"]),
    ("overflow-wrap", "Typographie", "Autorise la coupure d'un mot trop long pour ne pas déborder.",
     ["normal", "break-word", "anywhere"]),
    ("hyphens", "Typographie", "Active la coupure automatique des mots avec un trait d'union.",
     ["none", "manual", "auto"]),
    ("vertical-align", "Typographie", "Alignement vertical d'un élément en ligne ou d'une cellule.",
     ["baseline", "top", "middle", "bottom"]),
    ("writing-mode", "Typographie", "Sens d'écriture du texte (horizontal, vertical…).",
     ["horizontal-tb", "vertical-rl", "vertical-lr"]),
    ("direction", "Typographie", "Sens de lecture du texte (gauche à droite ou l'inverse).", ["ltr", "rtl"]),
    ("text-wrap", "Typographie", "Contrôle fin du retour à la ligne (ex. titres équilibrés).",
     ["wrap", "nowrap", "balance", "pretty"]),
    ("text-underline-offset", "Typographie", "Distance entre le texte et son trait de soulignement.",
     ["auto", "2px", "0.2em"]),
    ("text-decoration-thickness", "Typographie", "Épaisseur du trait de décoration du texte.",
     ["auto", "from-font", "2px"]),
    ("text-emphasis", "Typographie",
     "Ajoute une marque d'emphase au-dessus/en-dessous de chaque caractère (typographie d'Asie de l'Est notamment).",
     ["none", "filled dot", "open circle"]),
    ("font-variant-numeric", "Typographie", "Style d'affichage des chiffres (chasse fixe, fractions, ordinaux…).",
     ["normal", "tabular-nums", "oldstyle-nums"]),
    ("font-feature-settings", "Typographie", "Active des fonctionnalités OpenType précises de la police.",
     ["normal", "'liga' 1", "'smcp' 1"]),
    ("font-optical-sizing", "Typographie", "Ajuste automatiquement la graisse/forme des lettres selon la taille affichée.",
     ["auto", "none"]),
    ("tab-size", "Typographie", "Largeur d'une tabulation dans du texte préformaté (<pre>).", ["4", "2", "8"]),
    ("line-clamp", "Typographie", "Tronque un bloc de texte à un nombre de lignes donné, avec des points de suspension.",
     ["3", "2", "none"]),
    ("orphans", "Typographie", "Nombre minimal de lignes laissées en bas d'une page/colonne avant coupure.",
     ["2", "3"]),
    ("widows", "Typographie", "Nombre minimal de lignes reportées en haut de la page/colonne suivante.",
     ["2", "3"]),
    ("unicode-bidi", "Typographie", "Contrôle avancé de l'algorithme bidirectionnel (textes mêlant LTR/RTL).",
     ["normal", "embed", "isolate"]),
    ("line-break", "Typographie", "Règles de césure pour les langues qui n'utilisent pas d'espaces (CJK).",
     ["auto", "loose", "strict", "anywhere"]),

    # ── Couleurs & fond ──────────────────────────────────────────────────
    ("color", "Couleurs & fond", "Couleur du texte.", ["#000000", "#ffffff", "#333333", "currentColor"]),
    ("background", "Couleurs & fond", "Raccourci couleur/image/position/taille/répétition du fond.",
     ["#ffffff", "url('image.jpg') center / cover no-repeat"]),
    ("background-color", "Couleurs & fond", "Couleur de fond de l'élément.",
     ["#ffffff", "#000000", "#f5f5f5", "transparent"]),
    ("background-image", "Couleurs & fond", "Image ou dégradé utilisé comme fond.",
     ["url('image.jpg')", "linear-gradient(to right, #000, #fff)", "radial-gradient(circle, #fff, #000)"]),
    ("background-position", "Couleurs & fond", "Position de l'image de fond.", ["center", "top left", "0 0"]),
    ("background-size", "Couleurs & fond", "Taille de l'image de fond.", ["auto", "cover", "contain"]),
    ("background-repeat", "Couleurs & fond", "Répétition de l'image de fond.",
     ["repeat", "no-repeat", "repeat-x", "repeat-y"]),
    ("background-attachment", "Couleurs & fond", "Le fond défile avec la page ou reste fixe.",
     ["scroll", "fixed", "local"]),
    ("background-clip", "Couleurs & fond", "Zone de la boîte couverte par le fond.",
     ["border-box", "padding-box", "content-box", "text"]),
    ("background-origin", "Couleurs & fond", "Point de référence pour position/taille du fond.",
     ["border-box", "padding-box", "content-box"]),
    ("background-blend-mode", "Couleurs & fond", "Mode de fusion entre l'image de fond et la couleur de fond.",
     ["normal", "multiply", "screen", "overlay"]),
    ("mix-blend-mode", "Couleurs & fond", "Mode de fusion de l'élément avec ce qu'il y a derrière lui.",
     ["normal", "multiply", "screen", "darken", "lighten"]),
    ("opacity", "Couleurs & fond", "Opacité globale de l'élément (0 = invisible, 1 = opaque).",
     ["1", "0.75", "0.5", "0"]),
    ("accent-color", "Couleurs & fond", "Couleur d'accentuation des contrôles de formulaire natifs.",
     ["auto", "#0d6efd", "currentColor"]),
    ("caret-color", "Couleurs & fond", "Couleur du curseur de saisie dans un champ éditable.",
     ["auto", "#000000", "currentColor"]),
    ("background-position-x", "Couleurs & fond", "Position horizontale de l'image de fond uniquement.",
     ["center", "0", "50%"]),
    ("background-position-y", "Couleurs & fond", "Position verticale de l'image de fond uniquement.",
     ["center", "0", "50%"]),
    ("color-scheme", "Couleurs & fond",
     "Indique les thèmes clair/sombre supportés, pour que les contrôles natifs s'y adaptent.",
     ["normal", "light", "dark", "light dark"]),
    ("print-color-adjust", "Couleurs & fond", "Autorise l'impression à conserver couleurs/fonds (au lieu de les retirer).",
     ["economy", "exact"]),
    ("image-rendering", "Couleurs & fond", "Algorithme utilisé pour agrandir/réduire une image (net vs lissé).",
     ["auto", "crisp-edges", "pixelated"]),

    # ── Bordures & arrondis ──────────────────────────────────────────────
    ("border", "Bordures & arrondis", "Bordure complète (épaisseur, style, couleur) sur les 4 côtés.",
     ["1px solid #000000", "2px dashed #cccccc", "none"]),
    ("border-width", "Bordures & arrondis", "Épaisseur de la bordure.", ["1px", "2px", "4px"]),
    ("border-style", "Bordures & arrondis", "Style du trait de bordure.", ["solid", "dashed", "dotted", "none"]),
    ("border-color", "Bordures & arrondis", "Couleur de la bordure.", ["#000000", "#cccccc", "currentColor"]),
    ("border-top", "Bordures & arrondis", "Bordure du haut uniquement.", ["1px solid #000000"]),
    ("border-right", "Bordures & arrondis", "Bordure de droite uniquement.", ["1px solid #000000"]),
    ("border-bottom", "Bordures & arrondis", "Bordure du bas uniquement.", ["1px solid #000000"]),
    ("border-left", "Bordures & arrondis", "Bordure de gauche uniquement.", ["1px solid #000000"]),
    ("border-radius", "Bordures & arrondis", "Arrondi des coins de la boîte.", ["0", "4px", "8px", "16px", "50%"]),
    ("border-top-left-radius", "Bordures & arrondis", "Arrondi du coin haut-gauche uniquement.", ["0", "8px", "50%"]),
    ("border-top-right-radius", "Bordures & arrondis", "Arrondi du coin haut-droit uniquement.", ["0", "8px", "50%"]),
    ("border-bottom-left-radius", "Bordures & arrondis", "Arrondi du coin bas-gauche uniquement.", ["0", "8px", "50%"]),
    ("border-bottom-right-radius", "Bordures & arrondis", "Arrondi du coin bas-droit uniquement.", ["0", "8px", "50%"]),
    ("border-collapse", "Bordures & arrondis", "Fusionne ou sépare les bordures adjacentes d'un tableau.",
     ["collapse", "separate"]),
    ("outline", "Bordures & arrondis",
     "Contour affiché autour de l'élément (souvent au focus), n'affecte pas la mise en page.",
     ["none", "2px solid #4d90fe"]),
    ("outline-offset", "Bordures & arrondis", "Décale le contour vers l'extérieur de la bordure.",
     ["0", "2px", "4px"]),
    ("outline-color", "Bordures & arrondis", "Couleur du contour, indépendamment de son style/épaisseur.",
     ["#4d90fe", "currentColor", "invert"]),
    ("outline-style", "Bordures & arrondis", "Style du trait du contour.", ["solid", "dashed", "dotted", "none"]),
    ("outline-width", "Bordures & arrondis", "Épaisseur du contour.", ["1px", "2px", "thick"]),
    ("border-image", "Bordures & arrondis", "Remplace la bordure par une image découpée en 9 zones.",
     ["url('border.png') 30 round", "none"]),

    # ── Effets ───────────────────────────────────────────────────────────
    ("box-shadow", "Effets", "Ombre portée autour de la boîte.",
     ["0 1px 3px rgba(0,0,0,0.2)", "0 4px 12px rgba(0,0,0,0.15)", "none"]),
    ("text-shadow", "Effets", "Ombre portée sur le texte.", ["1px 1px 2px rgba(0,0,0,0.3)", "none"]),
    ("filter", "Effets", "Effets graphiques appliqués (flou, luminosité, contraste…).",
     ["blur(4px)", "brightness(0.9)", "grayscale(1)", "none"]),
    ("backdrop-filter", "Effets", "Effet appliqué au fond situé derrière l'élément (verre dépoli…).",
     ["blur(10px)", "none"]),
    ("transform", "Effets", "Transformation géométrique (déplacer, tourner, agrandir…).",
     ["scale(1.05)", "rotate(5deg)", "translateY(-4px)", "none"]),
    ("transform-origin", "Effets", "Point autour duquel s'applique la transformation.",
     ["center", "top left", "50% 50%"]),
    ("clip-path", "Effets", "Découpe visuellement l'élément selon une forme.",
     ["circle(50%)", "polygon(0 0, 100% 0, 50% 100%)", "none"]),
    ("mask-image", "Effets", "Utilise une image comme masque de transparence.",
     ["url('mask.svg')", "linear-gradient(black, transparent)"]),
    ("cursor", "Effets", "Icône du curseur de la souris au survol.",
     ["default", "pointer", "not-allowed", "move", "text"]),
    ("pointer-events", "Effets", "Détermine si l'élément réagit aux clics/survols de la souris.", ["auto", "none"]),
    ("user-select", "Effets", "Autorise ou empêche la sélection du texte.", ["auto", "none", "text", "all"]),
    ("appearance", "Effets", "Affiche/masque le style natif du système sur un contrôle (bouton, champ…).",
     ["auto", "none"]),
    ("rotate", "Effets", "Rotation seule, indépendante de transform (se combine avec scale/translate).",
     ["0deg", "45deg", "-90deg"]),
    ("scale", "Effets", "Mise à l'échelle seule, indépendante de transform.", ["1", "1.1", "0.9 1.2"]),
    ("translate", "Effets", "Déplacement seul, indépendant de transform.", ["0", "10px", "10px 20px"]),
    ("backface-visibility", "Effets", "Affiche ou masque la face arrière d'un élément retourné en 3D.",
     ["visible", "hidden"]),
    ("perspective", "Effets", "Distance de la caméra, donne de la profondeur aux transformations 3D des enfants.",
     ["none", "800px", "1200px"]),
    ("perspective-origin", "Effets", "Point de fuite utilisé par perspective.", ["center", "top left", "50% 50%"]),
    ("transform-style", "Effets", "Les enfants sont-ils positionnés dans le même espace 3D que le parent ?",
     ["flat", "preserve-3d"]),
    ("touch-action", "Effets", "Gestes tactiles autorisés sur l'élément (défilement, zoom…).",
     ["auto", "none", "pan-x", "pan-y", "manipulation"]),
    ("shape-outside", "Effets", "Fait épouser le texte environnant à une forme plutôt qu'à la boîte rectangulaire.",
     ["none", "circle(50%)", "polygon(0 0, 100% 0, 50% 100%)"]),
    ("shape-margin", "Effets", "Marge ajoutée autour de la forme définie par shape-outside.", ["0", "8px", "16px"]),

    # ── Transitions & animations ─────────────────────────────────────────
    ("transition", "Transitions & animations", "Anime le changement d'une ou plusieurs propriétés (raccourci).",
     ["all 0.2s ease", "background-color 0.3s ease-in-out", "none"]),
    ("transition-property", "Transitions & animations", "Propriété(s) concernée(s) par la transition.",
     ["all", "background-color", "transform"]),
    ("transition-duration", "Transitions & animations", "Durée de la transition.", ["0.2s", "0.3s", "0.5s"]),
    ("transition-delay", "Transitions & animations", "Délai avant que la transition ne démarre.",
     ["0s", "0.1s", "0.5s"]),
    ("transition-timing-function", "Transitions & animations", "Courbe d'accélération de la transition.",
     ["ease", "ease-in", "ease-out", "linear"]),
    ("animation", "Transitions & animations", "Applique une animation @keyframes déjà définie (raccourci).",
     ["nom-animation 1s ease-in-out infinite"]),
    ("animation-name", "Transitions & animations", "Nom de la règle @keyframes à utiliser.", ["nom-animation"]),
    ("animation-duration", "Transitions & animations", "Durée d'un cycle d'animation.", ["1s", "2s", "0.5s"]),
    ("animation-delay", "Transitions & animations", "Délai avant que l'animation ne démarre.", ["0s", "0.5s", "1s"]),
    ("animation-timing-function", "Transitions & animations", "Courbe d'accélération de l'animation.",
     ["ease", "linear", "ease-in-out"]),
    ("animation-iteration-count", "Transitions & animations", "Nombre de répétitions de l'animation.",
     ["1", "3", "infinite"]),
    ("animation-direction", "Transitions & animations", "Sens de lecture de l'animation à chaque cycle.",
     ["normal", "reverse", "alternate", "alternate-reverse"]),
    ("animation-fill-mode", "Transitions & animations",
     "État visuel appliqué avant/après l'animation (garder le premier/dernier état…).",
     ["none", "forwards", "backwards", "both"]),
    ("animation-play-state", "Transitions & animations", "Joue ou met en pause l'animation.",
     ["running", "paused"]),
    ("will-change", "Transitions & animations",
     "Prévient le navigateur qu'une propriété va changer, pour optimiser le rendu.",
     ["transform", "opacity", "auto"]),
    ("view-transition-name", "Transitions & animations",
     "Nomme l'élément pour qu'il soit animé automatiquement lors d'une transition de vue.",
     ["none", "carte-produit"]),

    # ── Variables & fonctions ────────────────────────────────────────────
    ("--variable-personnalisee", "Variables & fonctions",
     "Déclare une variable CSS personnalisée (nom libre après --), réutilisable via var().",
     ["#0d6efd", "16px", "'Arial', sans-serif"]),
    ("color-mix-exemple", "Variables & fonctions",
     "Exemple d'usage de la fonction color-mix() pour mélanger deux couleurs (à coller dans une valeur).",
     ["color-mix(in srgb, #0d6efd 60%, white)"]),
    ("calc-exemple", "Variables & fonctions",
     "Exemple d'usage de calc() pour combiner unités et opérations dans une valeur (largeur, marge…).",
     ["calc(100% - 32px)", "calc(1rem + 2vw)"]),
    ("clamp-exemple", "Variables & fonctions",
     "Exemple d'usage de clamp(min, valeur idéale, max) — taille fluide bornée, utile en typographie responsive.",
     ["clamp(1rem, 2vw + 1rem, 2rem)"]),
    ("min-max-exemple", "Variables & fonctions",
     "Exemple d'usage des fonctions min()/max() pour choisir la plus petite/grande valeur.",
     ["min(90vw, 600px)", "max(50%, 300px)"]),

    # ── Défilement & ancrage ─────────────────────────────────────────────
    ("scroll-behavior", "Défilement & ancrage", "Défilement instantané ou animé en douceur (ex. lien d'ancre).",
     ["auto", "smooth"]),
    ("overscroll-behavior", "Défilement & ancrage",
     "Empêche le défilement de se propager au conteneur parent une fois arrivé au bord.",
     ["auto", "contain", "none"]),
    ("scroll-snap-type", "Défilement & ancrage", "Active l'alignement automatique du défilement sur des points.",
     ["none", "x mandatory", "y mandatory", "both proximity"]),
    ("scroll-snap-align", "Défilement & ancrage", "Point d'alignement de cet élément lors d'un défilement à ancrage.",
     ["none", "start", "center", "end"]),
    ("scroll-margin", "Défilement & ancrage", "Marge prise en compte lors de l'alignement par défilement à ancrage.",
     ["0", "8px", "16px"]),
    ("scroll-padding", "Défilement & ancrage", "Décalage du conteneur pour laisser de la place (ex. header fixe).",
     ["0", "16px", "60px"]),
    ("scroll-margin-top", "Défilement & ancrage",
     "Décale la cible d'une ancre vers le bas (utile avec un header fixe en haut de page).",
     ["0", "60px", "80px"]),
    ("scroll-snap-stop", "Défilement & ancrage", "Empêche de sauter plusieurs points d'ancrage en un seul geste.",
     ["normal", "always"]),
    ("scrollbar-width", "Défilement & ancrage", "Épaisseur de la barre de défilement (support navigateur variable).",
     ["auto", "thin", "none"]),
    ("scrollbar-color", "Défilement & ancrage", "Couleurs (curseur / piste) de la barre de défilement.",
     ["auto", "#888888 #f1f1f1"]),

    # ── Colonnes & tableaux ──────────────────────────────────────────────
    ("columns", "Colonnes & tableaux", "Raccourci pour organiser le contenu en colonnes de type journal.",
     ["3", "200px", "3 200px"]),
    ("column-count", "Colonnes & tableaux", "Nombre de colonnes de texte.", ["2", "3", "4"]),
    ("column-width", "Colonnes & tableaux", "Largeur cible de chaque colonne.", ["150px", "200px", "auto"]),
    # (column-gap : déjà catalogué dans « Flexbox », s'applique aussi aux colonnes de texte)
    ("column-rule", "Colonnes & tableaux", "Trait de séparation entre les colonnes de texte.",
     ["1px solid #cccccc", "none"]),
    ("table-layout", "Colonnes & tableaux", "Algorithme de calcul de la largeur des colonnes d'un tableau.",
     ["auto", "fixed"]),
    ("border-spacing", "Colonnes & tableaux", "Espace entre les bordures des cellules (si border-collapse: separate).",
     ["0", "2px", "4px 8px"]),
    ("caption-side", "Colonnes & tableaux", "Position de la légende (<caption>) par rapport au tableau.",
     ["top", "bottom"]),
    ("empty-cells", "Colonnes & tableaux", "Affiche ou masque la bordure/fond des cellules vides d'un tableau.",
     ["show", "hide"]),

    # ── Accessibilité & impression ───────────────────────────────────────
    ("forced-color-adjust", "Accessibilité & impression",
     "Autorise ou empêche l'ajustement automatique des couleurs en mode contraste élevé du système.",
     ["auto", "none"]),
    ("prefers-reduced-motion-note", "Accessibilité & impression",
     "Rappel : combiner avec @media (prefers-reduced-motion: reduce) pour désactiver les animations non essentielles.",
     ["/* voir @media (prefers-reduced-motion: reduce) { ... } */"]),
    ("break-inside", "Accessibilité & impression",
     "Empêche ou autorise une coupure de page/colonne au milieu de l'élément (impression, colonnes).",
     ["auto", "avoid", "avoid-page", "avoid-column"]),
    ("break-before", "Accessibilité & impression", "Force ou empêche une coupure de page/colonne avant l'élément.",
     ["auto", "always", "avoid", "page"]),
    ("break-after", "Accessibilité & impression", "Force ou empêche une coupure de page/colonne après l'élément.",
     ["auto", "always", "avoid", "page"]),

    # ── Compteurs & génération de contenu ────────────────────────────────
    ("counter-reset", "Compteurs & génération de contenu",
     "Crée ou remet à zéro un compteur nommé, réutilisable ensuite avec counter().",
     ["nom-compteur", "nom-compteur 0"]),
    ("counter-increment", "Compteurs & génération de contenu", "Incrémente un compteur nommé à chaque occurrence.",
     ["nom-compteur", "nom-compteur 1"]),
    ("quotes", "Compteurs & génération de contenu", "Guillemets utilisés par le contenu généré via <q> ou open-quote.",
     ["none", '\'"\' \'"\' "\'" "\'"', "auto"]),
    ("hanging-punctuation", "Compteurs & génération de contenu",
     "Laisse un signe de ponctuation déborder légèrement en début/fin de ligne.",
     ["none", "first", "last", "first last"]),

    # ── Autres ───────────────────────────────────────────────────────────
    ("list-style", "Autres", "Style des puces/numéros d'une liste (raccourci).", ["none", "disc", "decimal"]),
    ("list-style-type", "Autres", "Type de puce/numérotation d'une liste.",
     ["disc", "circle", "square", "decimal", "none"]),
    ("list-style-position", "Autres", "Position des puces par rapport au texte de la liste.",
     ["outside", "inside"]),
    ("object-fit", "Autres", "Façon dont une image/vidéo remplit sa boîte.", ["fill", "contain", "cover", "none"]),
    ("object-position", "Autres", "Position du contenu (image/vidéo) à l'intérieur de sa boîte.",
     ["center", "top", "50% 50%"]),
    ("aspect-ratio", "Autres", "Impose un ratio largeur/hauteur à l'élément.", ["16 / 9", "1 / 1", "4 / 3"]),
    ("resize", "Autres", "Autorise l'utilisateur à redimensionner l'élément (souvent un textarea).",
     ["none", "both", "horizontal", "vertical"]),
    ("content", "Autres", "Contenu généré, utilisé avec ::before/::after.", ['""', "'→'", "attr(data-label)"]),
    ("all", "Autres", "Réinitialise toutes les propriétés de l'élément (sauf direction/unicode-bidi).",
     ["unset", "initial", "revert"]),
]

CATALOG: dict = {
    prop: CssPropertyDef(prop=prop, category=cat, explain=explain, presets=list(presets))
    for prop, cat, explain, presets in _RAW
}


def catalog_by_category() -> dict:
    """Retourne {catégorie: [CssPropertyDef, ...]} trié, pour peupler
    l'UI (sélection catégorie -> propriété -> valeur, jamais de texte
    libre pour le nom de la propriété)."""
    out = {cat: [] for cat in CATEGORIES}
    for entry in CATALOG.values():
        out.setdefault(entry.category, []).append(entry)
    for cat in out:
        out[cat].sort(key=lambda e: e.prop)
    return out


def get_property(prop: str):
    return CATALOG.get(prop)


def categories_affichees() -> list:
    """Noms de catégories traduits pour l'affichage (CATEGORIES reste la clé interne de regroupement)."""
    return [t_ou("widgets/css_catalog.py:categorie:" + c, c) for c in CATEGORIES]
