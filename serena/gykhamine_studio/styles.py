"""
Module contenant uniquement les styles CSS pour Serena.
Ce fichier ne doit contenir que la variable CSS pour éviter les conflits d'imports.
"""
CSS = """
/* ── Base & Fond Noir Complet ──────────────────── */
/* Reset global : tout part de 0. Les classes plus spécifiques plus bas
   (ex: .ctrl-btn, .block-badge, frame, tooltip...) redéfinissent ensuite
   leur propre padding/margin explicitement — elles gagnent toujours sur
   ce reset (spécificité CSS supérieure à `*`). Sans ce reset, des marges
   et paddings par défaut hérités du thème Adwaita sous-jacent (non
   redéfinis ici) pouvaient faire déborder certains éléments de leur
   cadre (bordures, cartes, popups). */
* {
    background-color: #1a1c1f;
    color: #ffffff;
    margin: 0;
    padding: 0;
    /* Interfaces carrées, sans ombre : posé sur `*` (et non widget par
       widget) pour couvrir aussi tout ce que le thème Adwaita arrondit ou
       ombre sans qu'une règle de ce fichier le cible (boutons de bloc,
       Adw.Dialog, .pill/.card/.osd, toasts...). Une règle plus spécifique
       qui déclare explicitement un box-shadow (focus, barres de
       sélection) reste prioritaire. */
    border-radius: 0 !important;
    box-shadow: none;
    text-shadow: none;
    -gtk-icon-shadow: none;
}

/* ── BUGFIX : raccourci collé au libellé dans le menu contextuel natif
   d'un champ de texte (clic droit sur un Gtk.Entry/Gtk.Text : Cut/Copy/
   Paste/Delete/Select All/Change direction/Insert Emoji) ──────────────
   Ce menu est fourni par GTK4 lui-même, pas par le code de cette app.
   Pour "Change direction" et "Insert Emoji", le raccourci n'est pas un
   widget séparé mais une tabulation Pango interne au même Label : sa
   position dépend de la largeur naturelle de la ligne, que le reset `*`
   ci-dessus vient de ramener à 0 en supprimant le padding par défaut du
   thème. Résultat : la tabulation s'effondre et "Shift+Ctrl+T" se
   retrouve collé à "Change direction" au lieu d'être aligné à droite
   (visible surtout sur les libellés longs — "Insert Emoji", plus court,
   passait encore). On restaure donc explicitement assez de padding
   horizontal sur chaque ligne de popover pour que GTK recalcule une
   largeur suffisante. */
popover.menu modelbutton, popover menuitem, modelbutton, menuitem {
    padding: 6px 10px;
    min-width: 220px;
}

/* ── Transitions : jamais "all" ────────────────────────────────────────
   Toutes les transitions de survol de ce fichier ciblent explicitement
   background-color/border-color/color/box-shadow — jamais "transition:
   all ...". Animer "all" fait aussi transitionner des propriétés internes
   GTK (image de fond, opacité...) que le moteur CSS de GTK4 interpole mal
   pendant les changements d'état rapides (survol qui va-et-vient) : ça
   provoquait un flash où le widget entier devenait invisible un instant.
   Ne jamais réintroduire "transition: all" dans ce fichier. */

/* ── Ne jamais utiliser de couleur avec canal alpha (transparent, rgba
   avec alpha < 1) sur un fond ────────────────────────────────────────
   Cause du bug « le fond de la fenêtre disparaît sous la souris, on voit
   le bureau au travers » : cette appli tourne dans une fenêtre GTK4 avec
   canal alpha réel (CSD/coins arrondis d'Adwaita). Toute couleur de fond
   partiellement ou totalement transparente peint un pixel réellement en
   dessous de 100 % d'opacité — si ce widget doit être repeint suite à un
   changement d'état (survol qui va-et-vient), le moteur de rendu de
   GTK4 recompose parfois ce pixel directement contre la fenêtre — un
   vrai trou montrant le bureau — au lieu de le fondre avec la couleur
   déjà peinte par le parent. Toutes les couleurs de fond de ce fichier
   sont donc des couleurs opaques pleines (calculées à l'avance comme le
   mélange visuel équivalent sur fond #1a1c1f) ; pour assombrir/estomper
   un élément, utiliser la propriété `opacity` (déjà utilisée partout
   ailleurs dans ce fichier), jamais l'alpha d'une couleur de fond. */

window, dialog, popover, scrolledwindow, viewport, button, entry, textview,
listbox, treeview, headerbar, box, stack, notebook, paned, separator,
.background, .csd, preferencesdialog, preferencespage, preferencesgroup,
actionrow, entryrow, switchrow, comborow, toastoverlay,
filechooser, placessidebar, placesview,
.filechooser, .placessidebar, .nautilus-list-view,
frame, expander, revealer, flap, leaflet {
    background-color: #1a1c1f !important;
    color: #ffffff;
}

/* ── Sélection de texte ─────────────────────────────────────────────────
   Fond de sélection #000000 vs fond général de l'appli #1a1c1f : deux
   noirs quasi identiques, différence imperceptible à l'œil → la
   sélection semblait ne rien changer. On reprend l'accent bleu déjà
   utilisé pour la sélection de ligne ... (29/10/2026) : tout le thème étant bleu, un fond de
   sélection bleu restait indiscernable ; la sélection est désormais fond BLANC (#ffffff) et texte bleu
   (#5b9dd9) comme demandé, identique partout, définie une fois pour toutes dans styles_unifie.py (SEL_BG/SEL_FG, priorité
   USER) ; ces règles-ci ne sont que le repli de priorité inférieure. */
*:selected,
selection,
text:selected,
textview text:selected,
textview text selection,
entry text:selected,
entry text selection,
label selection,
GtkSourceView text:selected,
sourceview text:selected {
    background-color: #ffffff;
    color: #000000;
}

/* ── États désactivés (disabled/insensitive) ──────────────────────────
   Jusqu'ici absents : un bouton désactivé avait exactement le même
   rendu qu'un bouton actif, rendant impossible de savoir en un coup
   d'œil ce qui est cliquable. On les assombrit nettement et on retire
   le curseur "main". */
button:disabled, togglebutton:disabled, checkbutton:disabled, radiobutton:disabled,
entry:disabled, switch:disabled, comborow:disabled, combobox:disabled,
.ctrl-btn:disabled, .ctrl-btn-small:disabled, .toolbar-btn:disabled,
.ctrl-btn-start:disabled, .ctrl-btn-stop:disabled, .ctrl-btn-warn:disabled,
.ctrl-btn-tor-start:disabled, .ctrl-btn-tor-stop:disabled,
.tab-button:disabled, .save-btn:disabled, .save-file-btn:disabled, .cancel-btn:disabled {
    opacity: 0.4;
    background-color: #1a1c1f !important;
    border-color: #2c2f33 !important;
    color: #5c6066 !important;
    cursor: default;
}
button:disabled:hover, .ctrl-btn:disabled:hover, .ctrl-btn-small:disabled:hover,
.toolbar-btn:disabled:hover, .ctrl-btn-start:disabled:hover, .ctrl-btn-stop:disabled:hover,
.ctrl-btn-warn:disabled:hover, .ctrl-btn-tor-start:disabled:hover, .ctrl-btn-tor-stop:disabled:hover {
    background-color: #1a1c1f !important;
    border-color: #2c2f33 !important;
    color: #5c6066 !important;
}

/* ── Focus clavier visible ─────────────────────────────────────────────
   Contour net pour la navigation au clavier, cohérent avec l'accent
   bleu déjà utilisé au survol (#5b9dd9). */
button:focus-visible, .ctrl-btn:focus-visible, .ctrl-btn-small:focus-visible,
entry:focus-visible, comborow:focus-visible, switch:focus-visible,
togglebutton:focus-visible, checkbutton:focus-visible, radiobutton:focus-visible {
    outline: 2px solid #5b9dd9;
    outline-offset: 1px;
}

/* ── Viewport (zone "vide" au bout d'un ScrolledWindow) ────────────────
   Cause du "résidu blanc/gris" : quand le contenu d'un ScrolledWindow est
   plus court que l'espace disponible (ex: boîte de dialogue redimensionnée
   plus grande que son contenu réel), GTK insère automatiquement un
   GtkViewport pour porter le contenu. Le thème Adwaita sous-jacent stylise
   ce viewport avec des sélecteurs plus spécifiques que notre simple
   `viewport { background-color: #1a1c1f }` ci-dessus (spécificité CSS
   plus faible côté app), donc l'espace vide en dessous/à droite du contenu
   réel retombait sur le gris/blanc clair du thème système par défaut au
   lieu du noir de l'app. `!important` + sélecteur combiné forcent la
   priorité sur toute règle interne de la feuille de style Adwaita. */
scrolledwindow > viewport,
scrolledwindow viewport,
viewport > widget,
viewport > box {
    background-color: #1a1c1f !important;
}

/* ── Effet de rebond du scroll (overshoot/undershoot) ─────────────────
   GTK4 dessine ces nœuds temporaires par-dessus le contenu quand on
   atteint un bord d'une zone défilante (léger dégradé de "rebond"),
   avec une classe CSS par bord touché (.top/.bottom/.left/.right).
   Les forcer en fond noir opaque (comme avant) créait un flash noir
   visible qui recouvre puis découvre le contenu à chaque bord atteint —
   d'où l'effet d'éléments qui "apparaissent et disparaissent" au scroll.
   BUGFIX : la règle ne ciblait que le nœud générique `overshoot,
   undershoot` sans `!important` — suffisant pour le rebond vertical
   (haut/bas), mais une règle interne plus spécifique d'Adwaita peut
   l'emporter sur le rebond horizontal (gauche/droite), qui restait donc
   visible. On cible désormais explicitement les 4 bords ET on force la
   priorité avec `!important`, pour les deux orientations à la fois. On
   les rend transparents pour supprimer complètement ce flash tout en
   gardant le défilement kinétique actif. */
overshoot,
overshoot.top, overshoot.bottom, overshoot.left, overshoot.right {
    background: none !important;
    background-color: transparent !important;
    background-image: none !important;
    border: none !important;
    box-shadow: none !important;
    opacity: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    min-width: 0 !important;
    min-height: 0 !important;
}

/* undershoot : indicateur "il reste du contenu au-delà", présent en
   permanence tant qu'on n'est pas au bord — donc, au milieu d'une zone
   défilante, en haut ET en bas à la fois. `opacity` est sans effet sur ces
   nœuds internes : le fond opaque ci-dessus y dessinait deux bandes vides
   fixes (les "deux espaces vides"). Seul le rebond (overshoot, aux bords)
   garde son fond ; l'undershoot ne dessine plus rien (aucun pixel peint,
   donc rien à composer : pas de risque de trou). */
undershoot,
undershoot.top, undershoot.bottom, undershoot.left, undershoot.right {
    background: none !important;
    background-color: transparent !important;
    background-image: none !important;
    background-size: 0 0 !important;
    border: none !important;
    box-shadow: none !important;
    margin: 0 !important;
    padding: 0 !important;
    min-width: 0 !important;
    min-height: 0 !important;
}

/* Force le fond noir des zones de texte de l'éditeur (uniquement
   textview/sourceview) — le sélecteur générique "text" a été retiré
   d'ici : il visait AUSSI le nœud interne de tous les Gtk.Entry
   (recherche, mots de passe, wifi…) et écrasait en permanence, avec
   !important, la couleur de fond que leurs propres règles :hover/
   :focus/:selected essaient d'appliquer juste après dans la feuille —
   la bordure changeait de couleur au survol mais jamais le fond, qui
   restait figé en noir. */
textview, textview text, .view, .view text,
sourceview, sourceview text, .sourceview, .sourceview text,
GtkSourceView, GtkSourceView text {
    background-color: #1a1c1f !important;
    color: #ffffff !important;
}

/* ── Coins Arrondis : DÉSACTIVÉS PARTOUT ─────────────────────────────
   Décision (18/09/2026) : plus aucun coin arrondi nulle part dans
   l'appli — boutons, menus, popovers, fenêtres, badges, avatars, bulles
   de chat... — tout est carré. Les ~38 déclarations `border-radius`
   du fichier valent désormais toutes 0 (au lieu de 4/6/8/12/14px,
   50% ou 999px avant). Bénéfice direct, au-delà de l'esthétique : un
   widget GTK4 avec des coins arrondis a besoin d'une vraie zone de
   pixels transparents dans ses coins, donc d'une surface à canal
   alpha réel côté compositeur (voir les BUGFIX ci-dessous sur les
   popovers/dialogues, déjà documentés avant ce changement) ; à radius
   nul, plus aucun widget de ce fichier n'a besoin de ce canal alpha,
   ce qui supprime la classe de bugs "fond parasite au premier
   affichage" à la racine plutôt qu'au cas par cas. */
/* "popover" retiré d'ici : voir le BUGFIX juste en dessous — les coins
   arrondis sur les popovers étaient (avant ce changement) la cause du
   fond parasite sur les menus contextuels natifs ; désormais sans
   objet puisque plus aucun radius n'est appliqué nulle part, mais les
   règles de mise à plat explicite ci-dessous restent en place par
   sécurité (ceinture et bretelles). */
/* Dialogues (Gtk.Window = window.csd, Gtk.Dialog/Adw.Dialog = dialog) : même
   cause que le fond parasite des popovers ci-dessous. Coins arrondis + ombre
   CSD exigent une surface à canal alpha (pixels transparents dans les coins et
   la marge d'ombre), non peinte au premier affichage : zone vide/fond autour
   du dialogue jusqu'au premier redraw. FIX : rectangle franc, sans ombre ni
   marge, fond opaque — plus aucune zone transparente à dessiner. */
dialog, .rounded-dialog, window.dialog, window.csd {
    border-radius: 0 !important;

    box-shadow: none !important;
    background-image: none !important;
    margin: 0;
    background-color: #1a1c1f !important;
}
popover {
    background-color: #1a1c1f !important;
    margin: 0 !important;
}
/* logo et nom de Serena (fenêtre du serveur de fichiers) : halo bleu doux, permanent */
image.serena-logo {
    filter: drop-shadow(0 0 5px rgba(47,128,237,0.8)) drop-shadow(0 0 14px rgba(47,128,237,0.5));
}
label.serena-nom {
    text-shadow: 0 0 6px rgba(47,128,237,0.85), 0 0 16px rgba(47,128,237,0.55);
}
popover contents,
popover > contents {
    margin: 0 !important;
}

/* ── BUGFIX RÉEL : fond parasite sur les menus de sélection natifs
   (clic droit → Cut/Copy/Paste/Delete dans la barre de recherche de
   bloc, le TextView du terminal, les Gtk.Entry de la page de config,
   etc.) ───────────────────────────────────────────────────────────────
   Correctif précédent invalidé : "popover" porte déjà la classe interne
   ".background" en GTK4, donc `popover { background-color: ... }`
   matchait déjà le bon nœud — ce n'était pas le problème.
   VRAIE CAUSE : c'est `border-radius: 12px` ci-dessus, appliqué à TOUS
   les popovers y compris ces menus natifs de type `popover.menu`. Un
   popover avec des coins arrondis a besoin de pixels réellement
   transparents dans les 4 coins (en dehors de la courbe) : GTK4 doit
   donc allouer à ce popup sa propre surface avec canal alpha réel
   (chaque popover est une fenêtre CSD séparée, pas juste dessinée dans
   le parent). Au premier affichage, avant que le compositeur ait eu le
   temps de peindre cette surface, ces coins/zone transparente peuvent
   laisser passer un frame non initialisé (contenu résiduel de la
   fenêtre/l'écran situé en dessous) — exactement le "fond parasite"
   observé. Les modelbutton/menuitem eux-mêmes étaient déjà bien
   opaques ; c'est l'enveloppe transparente autour d'eux qui posait
   problème.
   FIX : on retire `popover` de la règle "coins arrondis" au-dessus (les
   popovers redeviennent des rectangles francs, sans besoin de canal
   alpha) et on aplatit explicitement tout popover de type menu (menu
   contextuel natif, complétion, sélection) : pas de radius, pas
   d'ombre, fond opaque garanti sur le nœud ET son contenu. */
popover.menu,
popover.menu contents,
popover:not(.rounded-popover) {
    border-radius: 0 !important;

    box-shadow: none !important;
    background-color: #1a1c1f !important;
    background-image: none !important;
}

/* ── BUGFIX RÉEL #2 : "fond parasite" restant, en réalité le nœud
   "arrow" (le petit triangle/pointe qui relie le popover au widget
   sur lequel il s'ouvre) ────────────────────────────────────────────
   Le bloc juste au-dessus aplatit "popover", "popover.menu" et
   "popover.menu contents" — mais jamais "arrow", qui est un nœud CSS
   SÉPARÉ (enfant direct de "popover", frère de "contents", pas un
   descendant de "contents"). Sur les menus natifs GTK4 (clic droit
   Cut/Copy/Paste, menus de complétion) le thème Adwaita sous-jacent
   donne à ce nœud sa propre couleur de fond + son propre box-shadow
   (pour dessiner la pointe), jamais neutralisés ici : ce triangle
   continuait donc à s'afficher avec l'habillage clair/par défaut
   d'Adwaita, visible comme un petit bloc de couleur qui dépasse
   juste à côté/derrière chaque menu — exactement le "fond derrière
   chaque menu" signalé. Il n'a jamais été question d'un bug de
   rendu aléatoire : le nœud "arrow" était simplement absent de ce
   fichier, donc jamais restylé. FIX : même traitement que le reste
   du popover (fond opaque uniforme, pas d'ombre) plutôt que masquage
   total (opacity/min-size à 0), pour continuer à indiquer visuellement
   quel widget a ouvert le menu — juste sans le fond/l'ombre parasite. */
popover arrow,
popover.menu arrow,
popover > arrow {
    background-color: #1a1c1f !important;
    background-image: none !important;
    box-shadow: none !important;
    border: none !important;
}

/* ── Formulaires compacts recentrés en plein écran ───────────────────────
   Posée automatiquement par _install_failsafe_close_bar() (config.py) sur
   le contenu des petits formulaires (nom d'utilisateur/mot de passe,
   création de fichier, etc.) : sans elle, une fois la fenêtre passée en
   plein écran, ce contenu se retrouvait plaqué en haut à gauche d'une
   immense zone vide plutôt que présenté comme une carte centrée. Ne
   s'applique jamais aux fenêtres-outils (journaux, éditeurs...) qui, elles,
   doivent continuer à occuper tout l'écran. */
box.centered-form-dialog {
    background-color: #202225 !important;
    border: 1px solid #33373d;
    border-radius: 0;

    padding: 32px 40px;
    min-width: 360px;
}

/* ── Barre de fermeture de secours ────────────────────────────────────────
   Posée par le même mécanisme, en plus de la barre de titre : un bouton
   « ✕ Fermer » toujours présent dans le contenu réel de la fenêtre (donc
   jamais tributaire du rendu de la barre de titre CSD une fois la fenêtre
   passée en plein écran). */
box.failsafe-close-bar {
    padding: 8px 12px;
}
box.failsafe-close-bar button {
    border-radius: 0;

    padding: 4px 10px;
}
box.failsafe-close-bar button:hover {
    background-color: #2a2d31 !important;
}

/* FileChooser — fond noir pour toutes les zones */
filechooser, filechooser > box, filechooser > box > box,
filechooser headerbar, filechooser placessidebar,
filechooser placessidebar row, filechooser placessidebar row label,
filechooser .path-bar, filechooser .path-bar button,
filechooser treeview, filechooser treeview cell,
filechooser listview, filechooser listview row,
filechooser .sidebar, .places-sidebar,
.nautilus-window, placesview, placesview row,
.open-dialog, .save-dialog {
    background-color: #1a1c1f !important;
    color: #ffffff !important;
}

/* Paned — fond noir pour les poignées */
paned > separator, paned > .pane-separator {
    background-color: #26292d;
    min-width: 4px;
    min-height: 4px;
}

/* ── Panel titles ─────────────────── */
.panel-title, .control-section-title { 
    font-size: 11px; 
    font-weight: bold; 
    color: #ffffff; 
    text-transform: uppercase; 
    min-width: 0; 
}

/* ── File list ─────────────────── */
/* background-color: transparent (au lieu d'hériter du noir opaque posé par
   le reset global `*`) : sans ça, le label peint son propre fond noir
   par-dessus la ligne parente et masque le fond de survol (.file-list
   row:hover) juste derrière le texte du nom de fichier/projet. */
.file-item { 
    font-size: 11px; 
    font-family: monospace; 
    min-width: 0; 
    color: #ffffff; 
    background-color: #1a1c1f;
}
.file-category { 
    font-size: 10px; 
    color: #ffffff; 
    min-width: 0; 
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.file-category:hover { 
    color: #ffffff; 
    background-color: #202327;
}
.block-name { 
    font-size: 11px; 
    font-family: monospace; 
    min-width: 0; 
    color: #ffffff; 
}

/* ── Block cards ─────────────────── */
.block-card { 
    background-color: #1a1c1f; 
    border-radius: 0; 

    border: 1px solid #33373c; 
    margin-bottom: 4px; 
    min-width: 0; 
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
/* Le survol de la carte entière est volontairement RÉDUIT au seul
   en-tête (.block-card-header) plutôt qu'à toute la carte : avec le
   hover sur .block-card, survoler l'éditeur de code à l'intérieur d'un
   bloc (donc juste en train de lire/éditer, pas de naviguer) faisait
   aussi clignoter la bordure/le fond de tout le bloc — trop large et
   distrayant pour un simple survol de souris pendant l'édition. */
.block-card-header:hover {
    background-color: #202327;
    border-radius: 0;

}

/* ── Type badges ─────────────────── */
.block-badge { 
    font-size: 9px; 
    font-weight: bold; 
    border-radius: 0; 

    padding: 1px 4px; 
    min-width: 0; 
    background-color: #232629;
    color: #ffffff;
    border: 1px solid #33373c;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.block-badge:hover {
    border-color: #5b9dd9;
    background-color: #202327;
    color: #ffffff;
}
.badge-import, .badge-style, .badge-style_rule { border-color: #3498db; }
.badge-class { border-color: #3498db; }
.badge-function, .badge-script_block { border-color: #9b59b6; }
.badge-template, .badge-template_part, .badge-django_block { border-color: #e67e22; }
.badge-script, .badge-c_block { border-color: #f1c40f; }
.badge-separator, .badge-other { border-color: #3a3e43; }

/* ── Block action buttons ─────────────────── */
.block-action-btn { 
    font-size: 10px; 
    background: #1a1c1f; 
    border: 1px solid #33373c; 
    border-radius: 0; 

    padding: 2px 5px; 
    min-width: 0; 
    color: #ffffff;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.block-action-btn:hover { 
    background-color: #202327; 
    border-color: #5b9dd9;
    color: #ffffff;
}

/* ── Code editor ─────────────────── */
.code-editor { 
    font-family: monospace; 
    font-size: 9px; 
    background-color: #1a1c1f; 
    color: #ffffff; 
    min-width: 0; 
    border: 1px solid #33373c;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.code-editor:focus {
    border-color: #5b9dd9;
    background-color: #151719;
}

/* ── Save buttons ─────────────────── */
.save-btn, .save-file-btn { 
    background-color: #1a1c1f; 
    color: #ffffff; 
    border: 1px solid #2ecc71; 
    border-radius: 0; 

    min-width: 0;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.save-btn:hover, .save-file-btn:hover {
    background-color: #202327;
    border-color: #5b9dd9;
    color: #ffffff;
}
.cancel-btn { 
    background-color: #1a1c1f; 
    color: #ffffff; 
    border: 1px solid #e74c3c; 
    border-radius: 0; 

    min-width: 0;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.cancel-btn:hover {
    background-color: #202327;
    border-color: #5b9dd9;
    color: #ffffff;
}

/* ── Control panel buttons ─────────────────── */
.ctrl-btn, .ctrl-btn-small, .toolbar-btn { 
    background-color: #1a1c1f; 
    border: 1px solid #3a3e43; 
    border-radius: 0; 

    font-size: 10px; 
    padding: 3px 6px; 
    color: #ffffff;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.ctrl-btn:hover, .ctrl-btn-small:hover, .toolbar-btn:hover {
    background-color: #1f2327;
    border-color: #5b9dd9;
    color: #ffffff;
}
.ctrl-btn:active, .ctrl-btn-small:active, .toolbar-btn:active {
    background-color: #282c30;
}
/* Boutons sémantiques (Start/Stop/Warn) : jusqu'ici seule une bordure de
   1px les distinguait au repos (texte et fond restant identiques à tous
   les autres boutons) — trop discret, on les confondait facilement. Un
   léger lavis de couleur en fond (toujours très sombre, dans l'esprit du
   thème noir) rend leur rôle reconnaissable immédiatement, sans jamais
   sortir de la palette noir/bleu déjà en place. */
.ctrl-btn-start { 
    background-color: #04160c; 
    color: #ffffff; 
    border-color: #2ecc71; 
    border-radius: 0; 

    font-size: 10px; 
    padding: 3px 6px; 
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.ctrl-btn-start:hover {
    background-color: #072a17;
    border-color: #5b9dd9;
    color: #ffffff;
}
.ctrl-btn-stop { 
    background-color: #1a0808; 
    color: #ffffff; 
    border-color: #e74c3c; 
    border-radius: 0; 

    font-size: 10px; 
    padding: 3px 6px; 
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.ctrl-btn-stop:hover {
    background-color: #2a0d0d;
    border-color: #5b9dd9;
    color: #ffffff;
}
.ctrl-btn-warn { 
    background-color: #1a1206; 
    color: #ffffff; 
    border-color: #f39c12; 
    border-radius: 0; 

    font-size: 10px; 
    padding: 3px 6px; 
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.ctrl-btn-warn:hover {
    background-color: #2a1d0a;
    border-color: #5b9dd9;
    color: #ffffff;
}

/* ── Status indicators ─────────────────── */
.status-dot-off { color: rgb(138, 143, 152); }
.status-dot-on  { color: rgb(34, 180, 90); }

/* ── Voyant mainteneur/production : bordure du bouton logo (headerbar) ──
   Rouge = mainteneur (système persistant, aucune restriction) ; vert = live
   (utilisateur final). Le logo est d'abord un bouton (Accueil). */
button.gy-logo-maintainer, button.gy-logo-production {
    border-width: 2px;
    border-style: solid;
    padding: 2px;
}
button.gy-logo-maintainer { border-color: #e01b24; }
button.gy-logo-production { border-color: #2ecc71; }

/* ── Sélection d'un périphérique (PartitionPickerRow) ───────────────
   Même vert "succès" que status-dot-on : analogue au bleu d'accent sur
   le cercle chromatique, donc reconnaissable sans jamais entrer en
   conflit visuel avec la palette noir/bleu du thème. */
.device-row-picked {
    background-color: #04160c;
    border: 1px solid #2ecc71;
    transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}

/* ── Démon Tor (réseau, machine entière) ───────────────────────────
   Volontairement distinct des boutons/lampes ▶⬤ des services de PROJET
   (Dev Server, Gunicorn) : violet Tor (#9b59b6) au lieu de vert/rouge,
   pour qu'on ne confonde jamais "démarrer Gunicorn" avec "démarrer le
   démon Tor" au premier coup d'œil. */
.status-dot-tor-off { color: #3a3e43; }
.status-dot-tor-on  { color: #9b59b6; }

/* ── Badge TOR (barre de navigation du navigateur intégré) ─────────
   Badge compact affiché à gauche de la barre d'adresse quand le
   navigateur est en mode Tor. Violet #9b59b6 cohérent avec la couleur
   Tor du reste de l'UI. Fond légèrement teinté pour que le badge soit
   lisible sans trop attirer l'œil quand on navigue normalement. */
.tor-badge {
    background-color: #1e1040;
    color: #b48fff;
    border: 1px solid #9b59b6;
    border-radius: 4px;
    font-size: 9px;
    font-weight: bold;
    padding: 1px 5px;
    margin: 0 2px;
    letter-spacing: 0.05em;
}
.ctrl-btn-tor-start {
    background-color: #1a1c1f;
    color: #9b59b6;
    border: 1px solid #9b59b6;
    border-radius: 0;

    font-size: 10px;
    padding: 3px 8px;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.ctrl-btn-tor-start:hover {
    background-color: #1a0f1f;
    border-color: #c07ee0;
    color: #c07ee0;
}
.ctrl-btn-tor-stop {
    background-color: #1a1c1f;
    color: #ffffff;
    border: 1px solid #767c84;
    border-radius: 0;

    font-size: 10px;
    padding: 3px 8px;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.ctrl-btn-tor-stop:hover {
    background-color: #202327;
    border-color: #5b9dd9;
    color: #ffffff;
}

/* ── Terminal Panel ─────────────────── */
.terminal-panel { 
    background-color: #1a1c1f; 
    border-top: 1px solid #44484d; 
}
.terminal-title { 
    font-size: 11px; 
    font-weight: bold; 
    color: #ffffff; 
    text-transform: uppercase; 
}
.log-view { 
    font-family: 'Fira Code', 'Consolas', 'Monaco', 'Courier New', monospace; 
    font-size: 12px; 
    background-color: #1a1c1f !important; 
    color: #ffffff !important; 
    padding: 8px; 
    min-width: 0; 
}
.terminal-prompt { 
    color: #ffffff; 
    font-family: 'Fira Code', 'Consolas', 'Monaco', 'Courier New', monospace; 
    font-weight: bold; 
    font-size: 12px; 
    margin-right: 4px; 
}
.terminal-input { 
    background-color: #1a1c1f; 
    color: #ffffff; 
    border: 1px solid #44484d; 
    border-radius: 0; 

    font-family: 'Fira Code', 'Consolas', 'Monaco', 'Courier New', monospace; 
    font-size: 12px; 
    padding: 4px 8px;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.terminal-input:focus { 
    border-color: #5b9dd9; 
    outline: none;
    background-color: #202327;
}
.terminal-input:hover {
    border-color: #5b9dd9;
}
/* Champ de saisie multi-ligne du terminal (CommandInput) : le cadre est celui de .terminal-input, le texte et le mot de passe sont transparents dedans */
.terminal-input-multi:focus-within {
    border-color: #5b9dd9;
    background-color: #202327;
}
.terminal-input-multi scrolledwindow,
.terminal-input-multi textview,
.terminal-input-multi textview text,
.terminal-input-multi entry,
.terminal-input-multi entry text {
    background: transparent;
    background-color: transparent;
    color: #ffffff;
    caret-color: #ffffff;
    border: none;
    box-shadow: none;
    outline: none;
    padding: 0;
    min-height: 0;
    font-family: 'Fira Code', 'Consolas', 'Monaco', 'Courier New', monospace;
    font-size: 12px;
}
.terminal-input-placeholder {
    color: #ffffff;
    opacity: 0.5;
    font-family: 'Fira Code', 'Consolas', 'Monaco', 'Courier New', monospace;
    font-size: 12px;
}

/* ── Chat (Élaborateur / Analyseur de logs) ─────────────────── */
.chat-scroll {
    background-color: #1a1c1f;
    border: 1px solid #33373c;
    border-radius: 0;

}
.chat-bubble-user {
    background-color: #232729;
    color: #ffffff;
    border: 1px solid #3d4d5c;
    border-radius: 0;

    padding: 8px 12px;
}
.chat-bubble-ai {
    background-color: #202327;
    color: #ffffff;
    border: 1px solid #33373c;
    border-radius: 0;

    padding: 8px 12px;
    font-family: 'Fira Code', 'Consolas', 'Monaco', 'Courier New', monospace;
    font-size: 12px;
}
.chat-bubble-sender {
    font-size: 9px;
    font-weight: bold;
    text-transform: uppercase;
    color: #ffffff;
    opacity: 0.7;
}
.chat-bubble-copy-btn {
    min-width: 20px;
    min-height: 20px;
    padding: 2px;
    opacity: 0.5;
    background: #1a1c1f;
    border: none;
}
.chat-bubble-copy-btn:hover {
    opacity: 1;
    background-color: #263745;
}
/* Bouton ✅ Valider : même taille que le bouton copier, mais reste
 * discret quand la réponse n'est pas encore validée. Une fois validé
 * (classe `validated` ajoutée par _ChatView._render_validate_icon), il
 * passe en vert pour donner un retour visuel clair. Cohérent avec
 * la palette sombre du chat. */
.chat-bubble-validate-btn {
    min-width: 20px;
    min-height: 20px;
    padding: 2px;
    opacity: 0.5;
    background: #1a1c1f;
    border: none;
}
.chat-bubble-validate-btn:hover {
    opacity: 1;
    background-color: #263745;
}
.chat-bubble-validate-btn.validated {
    opacity: 1;
    color: #4ade80;
    background-color: #202b2a;
}
.chat-bubble-validate-btn.validated:hover {
    background-color: #254733;
}
.chat-input-bar {
    background-color: #1a1c1f;
    border: 1px solid #33373c;
    border-radius: 0;

    padding: 4px;
}
.chat-role-combo {
    min-width: 0;
}

/* ── Scrollbars (partout dans l'app) ─────────────────────────────────
   VISIBLES partout (2026-11-07) : mode non-overlay (gtk-overlay-scrolling=False, voir app/core.py), donc la
   gouttière est toujours occupée par une barre fine et nette — plus d'espace mort, plus de barre invisible qui
   intercepte un clic. Carrées, sans ombre ni alpha. Une barre masquée volontairement se règle sur le
   GtkScrolledWindow lui-même (set_policy NEVER), jamais ici. Ancien masquage global (opacity:0 + set_visible(False)
   dans app/__init__.py) supprimé : voir etape/2026-11-07_scrollbars_visibles.txt. */
scrollbar { background-color: transparent; }
scrollbar.vertical { min-width: 8px; }
scrollbar.horizontal { min-height: 8px; }
scrollbar trough { background-color: #1b1e22; border: none; border-radius: 0; box-shadow: none; min-width: 8px; min-height: 8px; }
scrollbar slider { background-color: #5c6670; border: none; border-radius: 0; box-shadow: none; min-width: 8px; min-height: 8px; }
scrollbar.vertical slider { min-height: 40px; }
scrollbar.horizontal slider { min-width: 40px; }
scrollbar slider:hover { background-color: #7a8590; }
scrollbar slider:active { background-color: #5b9dd9; }

/* ── Curseurs (Gtk.Scale : progression média, volume, zoom…) ─────────────
   Le `* { background-color }` du haut peignait rail, partie remplie et poignée
   de la couleur du fond : curseur invisible (thème clair : blanc sur blanc).
   Règles explicites ici ; vers_clair() en dérive le thème clair (rail gris
   moyen, remplissage bleu soutenu, poignée foncée) sans feuille dupliquée. */
scale trough, scale trough:hover { background-color: #5c6670; min-height: 6px; min-width: 6px; border: none; }
scale trough highlight { background-color: #5b9dd9; border: none; }
scale trough slider { background-color: #a8d4ff; border: 1px solid #5b9dd9; min-width: 14px; min-height: 14px; }
scale trough slider:hover, scale trough slider:active { background-color: #ffffff; }
/* Barres de progression (chargement des pages, mises à jour, déploiement…) : sans règle dédiée, le reset `*` peignait le rail
   et le remplissage de la couleur du fond, donc la barre était invisible. */
progressbar trough { background-color: #2a2e33; border: none; min-height: 3px; }
progressbar progress { background-color: #5b9dd9; border: none; min-height: 3px; }
progressbar.osd trough { background-color: transparent; }
scrollbar button, scrollbar stepper { min-width: 0; min-height: 0; padding: 0; margin: 0; border: none; background: none; box-shadow: none; }
scrolledwindow > junction,
scrolledwindow > junction * {
    min-height: 0 !important;
    min-width: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    border: none !important;
    background: transparent !important;
}

/* ── Barres d'outils compactes (explorateur, panneau de contrôle) ── */
.nav-icon-btn {
    padding: 2px 4px;
    min-width: 24px;
    min-height: 24px;
    font-size: 11px;
}

/* Deeper : une zone visuellement séparée par type de contexte (code, fichiers, logs...) */
.deeper-ctx-zone {
    border: 1px solid #2b2f34;
    border-radius: 0;
    background-color: #16181b;
}
.deeper-ctx-zone-head {
    padding: 4px 8px;
    border-radius: 0;
    background-color: #22262a;
    box-shadow: inset 3px 0 0 0 #5b9dd9;
}

/* Deeper : pastilles d'indicateurs (mode ramener actif, captures / fichiers en attente) */
.deeper-chip {
    padding: 1px 8px;
    border-radius: 10px;
    font-size: 11px;
    font-weight: bold;
    background-color: #1a1c1f;
    color: #ffffff;
}
.deeper-chip-on {
    background-color: #1f5f9e;
    color: #ffffff;
}

/* ── Editor toolbar ─────────────────── */
.toolbar-label { 
    font-size: 11px; 
    color: #ffffff; 
    min-width: 0; 
}
.block-count-badge { 
    font-size: 10px; 
    font-weight: bold; 
    background-color: #1a1c1f; 
    color: #ffffff; 
    border-radius: 0; 

    padding: 1px 6px; 
    min-width: 0;
    border: 1px solid #33373c;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.block-count-badge:hover {
    border-color: #5b9dd9;
    background-color: #202327;
    color: #ffffff;
}
.block-lines-badge {
    font-size: 10px;
    color: #8b9096;
    padding: 0 4px;
    min-width: 0;
}
.block-types-label {
    font-size: 10px;
    color: #8b9096;
    min-width: 0;
}
.editor-file-label { 
    font-size: 12px; 
    font-weight: bold; 
    min-width: 0; 
    color: #ffffff; 
}

/* ── Bottom accent bar of cards ─────────────────── */
.block-accent-bar { min-height: 2px; min-width: 0; }
.accent-function, .accent-script_block { background-color: #9b59b6; }
.accent-class { background-color: #3498db; }
.accent-import, .accent-style { background-color: #2980b9; }
.accent-django_block { background-color: #e67e22; }
.accent-script, .accent-c_block { background-color: #f1c40f; }
.accent-separator { background-color: #3a3e43; }
.accent-other, .accent-template_part { background-color: #2b2e32; }

/* ── Tabs System ─────────────────── */
.tab-bar { 
    background-color: #1a1c1f; 
    border-bottom: 1px solid #3a3e43; 
    min-height: 35px; 
}
.tab-button { 
    background-color: #1a1c1f; 
    border-radius: 0; 

    padding: 4px 8px; 
    border: 1px solid #3a3e43; 
    border-bottom: none;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.tab-button:hover { 
    background-color: #202327; 
    border-color: #5b9dd9;
}
.tab-button.active-tab { 
    background-color: #1a1c1f; 
    border-top: 2px solid #5b9dd9; 
}
.tab-button label { 
    color: #ffffff; 
    font-size: 12px; 
}
.tab-button button { 
    min-width: 20px; 
    min-height: 20px; 
    padding: 0; 
}

/* Bouton IA */
.btn-ai { 
    background-color: #1a1c1f; 
    color: #ffffff; 
    border-color: #bb86fc;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.btn-ai:hover { 
    background-color: #202327;
    border-color: #5b9dd9;
    color: #ffffff;
}

/* WhatsApp Style Button */
.whatsapp-btn { 
    background-color: #1a1c1f; 
    color: #ffffff; 
    border-radius: 0; 

    min-width: 40px; 
    min-height: 40px; 
    padding: 0; 
    border: 1px solid #25D366;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.whatsapp-btn:hover { 
    background-color: #202327;
    border-color: #5b9dd9;
    color: #ffffff;
}
.whatsapp-btn image { 
    color: #ffffff; 
}

/* ── Indicateur d'enregistrement (façon magnétophone) ─────────────────
   Point rouge (clignote via opacity, géré en Python par _tick_rec_blink
   car GTK4 ne supporte pas de garantie fiable des @keyframes CSS selon
   les thèmes) + compteur de temps écoulé mono, à côté du bouton micro. */
.rec-indicator {
    padding: 2px 4px;
}
.rec-dot {
    color: #e74c3c;
    font-size: 13px;
    transition: opacity 0.15s ease;
}
.rec-time {
    font-family: 'Fira Code', 'Consolas', 'Monaco', 'Courier New', monospace;
    font-size: 11px;
    color: #e74c3c;
    font-weight: bold;
}

/* ── Spectrogramme micro (analyseur de spectre temps réel) ────────────
   Le rendu des barres est fait en Cairo (voir SpectrogramWidget), cette
   règle ne s'occupe que du cadre autour du DrawingArea. */
.spectrogram {
    border: 1px solid #33373c;
    border-radius: 0;

    margin: 0 8px;
}

/* ── Nouveaux Tags pour le Constructeur de Commandes ───────────────── */
.option-tag, .arg-tag { 
    background-color: #1a1c1f; 
    color: #ffffff; 
    border: 1px solid #2ecc71; 
    border-radius: 0; 

    padding: 2px 6px; 
    font-size: 11px; 
    font-family: monospace;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.option-tag:hover, .arg-tag:hover {
    background-color: #202327;
    border-color: #5b9dd9;
    color: #ffffff;
}
.options-container, .args-container { 
    background-color: #1a1c1f; 
    border: 1px solid #3a3e43; 
    border-radius: 0; 

    padding: 4px; 
    min-height: 30px; 
}

/* Indentation des blocs enfants */
.child-block { 
    border-left: 2px solid #3a3e43; 
    margin-left: 10px; 
}

/* ── Entrées et Listes ─────────────────── */
entry, entryrow,
entry text, entryrow text {
    background-color: #1a1c1f !important;
    color: #ffffff;
    border: 1px solid #33373c;
    padding: 4px 6px;
    opacity: 1 !important;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
entry:focus, entryrow:focus,
entry:focus text, entryrow:focus text {
    border-color: #5b9dd9;
    background-color: #202327 !important;
    opacity: 1 !important;
}
entry:hover, entryrow:hover,
entry:hover text, entryrow:hover text {
    background-color: #1e2023 !important;
    opacity: 1 !important;
}

/* .card d'Adwaita : son cadre est un box-shadow, supprimé par le reset `*` ci-dessus -> sans cette bordure, toute carte (champ de saisie de la fenêtre d'autonomie, livre des docstrings, guides...) se fondait dans le fond, champ invisible. Cadre posé UNE fois pour toutes les cartes. */
.card {
    border: 1px solid #33373c;
}
.card:focus-within {
    border-color: #5b9dd9;
}

listbox, listbox row {
    background-color: #1a1c1f;
    color: #ffffff;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
listbox row:hover {
    background-color: #202327;
    border-color: #5b9dd9;
}

/* Barre de titre : le reset global met tout à 0, on lui redonne un peu
   d'air pour que les boutons (réduire/agrandir/fermer, actions) ne
   touchent pas le bord de la fenêtre. */
headerbar {
    padding: 4px 8px;
}

/* ── Sidebar sombre ─────────────────────────────────────────────── */
/* Classe utilisée par plusieurs panneaux latéraux mais jamais définie :
   sans cette règle le panneau retombe sur le fond clair du thème GTK
   par défaut ("le blanc dérange"). */
.sidebar-bg {
    background-color: #151719;
    border-right: 1px solid #33373c;
}
.sidebar-bg entry,
.sidebar-bg entry text {
    background-color: #1a1c1f !important;
    opacity: 1 !important;
}

/* ── Switches et Comboboxes ─────────────────── */
switch {
    background-color: #232629;
    border: 1px solid #33373c;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
switch:hover {
    border-color: #5b9dd9;
}
switch:checked {
    background-color: #1a4a2a;
}
switch:disabled {
    opacity: 0.4;
}

comborow, combobox {
    background-color: #1a1c1f;
    color: #ffffff;
    border: 1px solid #33373c;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
comborow:hover, combobox:hover {
    border-color: #5b9dd9;
    background-color: #1f2327;
}

/* ── Buttons généraux ─────────────────── */
button {
    background-color: #1a1c1f;
    color: #ffffff;
    border: 1px solid #33373c;
    padding: 4px 8px; /* le reset global met tout à 0 : on redonne un peu d'air aux boutons génériques (sans classe) pour que texte/icône ne touchent pas le bord */
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
button:hover {
    background-color: #1f2327;
    border-color: #5b9dd9;
    color: #ffffff;
}
button:active {
    background-color: #282c30;
}
/* Bouton « ⚡ Agent Gy » (app.py) : rouge (le `button {}` ci-dessus écrasait le rouge d'Adwaita) */
button.agentgy-btn { background-color: #922b21; color: #ffffff; border-color: #a93226; }
button.agentgy-btn:hover { background-color: #a93226; color: #ffffff; border-color: #c0392b; }

/* ── MenuButton : aucune zone vide dessinée ─────────────────────────────
   Un Gtk.MenuButton = nœud "menubutton" + bouton interne ("button.toggle") :
   la règle générique "button" ci-dessus (fond opaque forcé, bordure,
   padding) et le relief du thème (background-image, box-shadow) dessinaient
   un cadre/fond autour du bouton, visible au premier rendu et retiré par
   le repaint du survol. Fond hérité du parent (opaque, jamais d'alpha :
   voir la règle des couleurs opaques en tête de fichier), plus de relief,
   plus de bordure, plus de transition : tous les états sont identiques,
   donc aucune zone ne dépend d'un redraw. Texte/icône inchangés. */
menubutton,
menubutton > button,
menubutton > button:hover,
menubutton > button:active,
menubutton > button:checked {
    background-color: inherit !important;
    background-image: none;
    box-shadow: none;
    border: none;
    transition: none;
}

/* ── DropDown : même bug que MenuButton ci-dessus, jamais corrigé ────────
   Gtk.DropDown = nœud CSS "dropdown" (enfants "button" + "popover"),
   PAS "combobox"/"comborow" (ça c'est Gtk.ComboBox, l'ancien widget) :
   la règle "comborow, combobox" plus haut ne s'applique donc jamais à
   Gtk.DropDown, qui retombait sur la règle générique "button" (fond,
   bordure, padding, box-shadow du thème) pour son bouton interne — même
   symptôme que MenuButton : cadre/fond visible au premier rendu, retiré
   par le repaint du survol. ~19 Gtk.DropDown() dans le projet (surtout
   les éditeurs no-code CSS/HTML/expressions). Même correctif : le nœud
   "dropdown" porte la couleur (identique à combobox), le bouton interne
   est neutralisé (fond hérité, pas de bordure/ombre propre). */
dropdown {
    background-color: #1a1c1f;
    color: #ffffff;
    border: 1px solid #33373c;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
dropdown:hover {
    border-color: #5b9dd9;
    background-color: #1f2327;
}
dropdown > button,
dropdown > button:hover,
dropdown > button:active,
dropdown > button:checked {
    background-color: inherit !important;
    background-image: none;
    box-shadow: none;
    border: none;
    padding: 4px 8px;
    transition: none;
}

/* ── Status Bar ─────────────────── */
.status-bar {
    background-color: #202327;
    border-top: 1px solid #33373c;
    min-height: 24px;
    padding: 2px 12px;
}
.status-bar label {
    font-size: 11px;
    font-family: 'Fira Code', 'Consolas', monospace;
    color: #ffffff;
}
.status-bar separator {
    background-color: #33373c;
    min-width: 1px;
}

/* ── Search bar ─────────────────── */
entry.search-entry {
    background-color: #202327 !important;
    border: 1px solid #33373c;
    border-radius: 0;

    color: #ffffff;
    padding: 4px 8px;
    font-size: 11px;
    opacity: 1 !important;
}
entry.search-entry:focus {
    border-color: #5b9dd9;
}
entry.search-entry::placeholder {
    color: #ffffff;
}

/* ── QR Code dialog ─────────────── */
frame {
    background-color: #1a1c1f;
    border: 1px solid #3a3e43;
    border-radius: 0;

    padding: 8px;
}
frame > label {
    color: #ffffff;
    font-size: 11px;
    font-weight: bold;
}

/* ── Lignes et colonnes des listes (TOUTES les Gtk.ListBox) ─────────────
   Filet sous chaque ligne, fond alterne, survol, selection (les enfants
   sont recolores : le reset `*` leur donne un fond opaque) ; .tbl-cell =
   une colonne, separee de la suivante par un filet vertical (helper
   config.table_row ou classe posee directement sur le libelle). Grille
   des Gtk.TreeView : couleur des filets ci-dessous. */
list > row { border-bottom: 1px solid #2c3035; }
list > row:nth-child(even),
list > row:nth-child(even) box,
list > row:nth-child(even) label { background-color: #202327; }
list > row:hover,
list > row:hover box,
list > row:hover label { background-color: #262a2f; }
list > row:selected,
list > row:selected box,
list > row:selected label { background-color: #ffffff; color: #000000; }
.tbl-cell { border-right: 1px solid #3a3e43; padding: 3px 10px; }
.tbl-cell:last-child { border-right: none; }
/* Boutons menu (Gtk.MenuButton) : meme liste que ci-dessus (filet sous chaque ligne, fond
   alterne, padding de .tbl-cell) pour le popover pose par config.install_menu_list_style().
   Pas de survol : desactive volontairement dans les popovers (voir plus bas). !important :
   le reset `button, box {...}` de tete impose deja son fond. */
.menu-list > button { padding: 3px 10px; border: none; border-bottom: 1px solid #2c3035; }
.menu-list > button:nth-child(even),
.menu-list > button:nth-child(even) box,
.menu-list > button:nth-child(even) label { background-color: #202327 !important; }
treeview.view { border-color: #3a3e43; }

/* ── Dim label utility ───────────── */
/* Anciennement gris (#8a9099) : illisible sur fond noir. Toute l'app doit
   rester en bleu uniforme (#5b9dd9), sans exception — seul le Terminal
   Log a sa propre logique de couleurs (voir .log-* dans terminal_panel.py). */
.dim-label {
    color: #ffffff;
}

/* ── Tooltip style ──────────────── */
tooltip {
    background-color: #26292d;
    color: #ffffff;
    border: 1px solid #3a3e43;
    border-radius: 0;

    padding: 4px 8px;
    font-size: 11px;
}

/* Infobulle de l'application (config.install_global_tooltips) : même aspect que `tooltip` ci-dessus */
popover.gs-tip, popover.gs-tip > contents { background-color: #26292d; border: 1px solid #3a3e43; }
popover.gs-tip label { background-color: #26292d; color: #ffffff; padding: 4px 8px; font-size: 11px; }

/* ── Code editor (mono utilitaire) ──────────── */
.mono {
    font-family: 'Fira Code', 'Consolas', 'Monaco', 'Courier New', monospace;
    font-size: 11px;
}

/* ── Coloration syntaxique custom (fallback, non utilisée par le Terminal Log) ──────────── */
/* Ces classes ne sont posées par aucun code Python actuellement (recherche
   effectuée) : elles restent en réserve pour un futur éditeur de snippets.
   Le Terminal Log (widgets/terminal_panel.py) N'UTILISE PLUS de langage
   GtkSource ni de style scheme (c'était la source des couleurs aléatoires
   signalées) : il colore ses lignes lui-même via des Gtk.TextTag à couleur
   fixe (log-error/log-success/log-warning/log-command/log-default) selon
   une logique de classification déterministe (_classify_log_level). */
.log-view .syntax-keyword  { color: #c586c0; font-weight: bold; }   /* if, for, def, var, let, const, function */
.log-view .syntax-string   { color: #ce9178; }                       /* "..." '...' `...` */
.log-view .syntax-number   { color: #b5cea8; }                       /* 123 0x1f */
.log-view .syntax-comment  { color: #6a9955; font-style: italic; }   /* // # */
.log-view .syntax-function { color: #dcdcaa; }                       /* nom de fonction */
.log-view .syntax-type     { color: #4ec9b0; }                       /* class, type, struct */
.log-view .syntax-operator { color: #d4d4d4; }                       /* = + - * / < > */
.log-view .syntax-builtin  { color: #9cdcfe; }                       /* true, false, null, self */

/* ── QR code dialog specifics ──────────── */
frame > box > picture {
    background-color: #1a1c1f;
    border-radius: 0;

}

entry.ssl-entry {
    border-color: #2ecc71;
}
entry.wifi-entry {
    border-color: #3498db;
}

.block-search-match {
    border: 1px solid #d7dadd;
}
.block-selected {
    border: 2px solid #5b9dd9;
    background-color: #1c1f22;
    box-shadow: 0 0 0 2px #3a6ea5;
}
.block-multi-selected {
    border: 2px dashed #f0a830;
    box-shadow: 0 0 0 2px #b5791f;
}

/* ── Mise en page adaptative (équivalent des media-queries CSS web) ──────────
   GTK4 n'a pas de @media : ces classes sont posées dynamiquement par
   app.py (_on_window_resize) selon la taille/orientation réelle de la fenêtre :
   device-mobile / device-tablet / device-desktop, orientation-portrait / orientation-landscape.
   ────────────────────────────────────────────────────────────────────────── */

/* Mobile : on resserre les marges et réduit un peu le texte pour gagner de la place */
window.device-mobile .control-section-title,
window.device-mobile .panel-title {
    font-size: 10px;
}
window.device-mobile .block-card {
    padding: 4px;
}
window.device-mobile button {
    min-height: 34px; /* cibles tactiles plus grandes sur petit écran */
}

/* Tablette : compromis, légèrement plus compact que le desktop */
window.device-tablet .control-section-title,
window.device-tablet .panel-title {
    font-size: 10.5px;
}

/* Portrait : les panneaux empilés (éditeur au-dessus, console en dessous)
   profitent d'un peu plus de respiration verticale */
window.orientation-portrait .block-card {
    margin-bottom: 6px;
}

/* Desktop large / paysage : densité d'information maximale (comportement historique) */
window.device-desktop .control-section-title,
window.device-desktop .panel-title {
    font-size: 11px;
}

/* ══════════════════════════════════════════════════════════════════════
   ── Survol (hover) sur widgets non encore couverts plus haut ─────────
   Complète uniquement togglebutton, checkbutton, radiobutton,
   modelbutton, menuitem — les autres (button, .ctrl-btn, .tab-button,
   .block-card-header, .block-badge, .option-tag, .arg-tag,
   .file-category, entry, switch, comborow, listbox row…) ont déjà
   leur propre règle :hover définie dans leur section respective.
   ────────────────────────────────────────────────────────────────── */
togglebutton:hover, checkbutton:hover, radiobutton:hover,
modelbutton:hover, menuitem:hover {
    background-color: #202327;
    border-color: #5b9dd9;
    color: #ffffff;
    transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}

/* ── Cases à cocher et boutons radio visibles à l'état vide ───────────
   Le reset `*` ci-dessus donne à l'indicateur le même fond que la page,
   sans bordure : décoché, il était invisible et seule la coche apparaissait
   une fois cochée (options de commande de l'explorateur des dépendances,
   réglages…). Bordure bleue + coche sur fond plein quand c'est coché ;
   radio : rond (le reset impose border-radius: 0 !important). */
checkbutton check, radiobutton radio {
    min-width: 16px;
    min-height: 16px;
    border: 2px solid #5b9dd9;
    background-color: #1a1c1f;
    color: #1a1c1f;
}
checkbutton check:checked, radiobutton radio:checked {
    background-color: #5b9dd9;
    border-color: #5b9dd9;
    color: #1a1c1f;
}
checkbutton:hover check, radiobutton:hover radio {
    border-color: #a8d4ff;
}
checkbutton check:disabled, radiobutton radio:disabled {
    border-color: #33373d;
}
radiobutton radio {
    border-radius: 50% !important;
}

/* Conteneurs passifs : fond légèrement éclairci, sans recolorer texte
   ni bordure. `row:hover` retiré ici (trop large, cause de l'overshoot
   généralisé) — couvert précisément par listbox.boxed-list / .file-list
   / treeview.view plus bas. */
actionrow:hover, expanderrow:hover, switchrow:hover,
notebook header tab:hover {
    background-color: #202327;
    transition: background-color 0.15s ease;
}

/* Lignes de l'explorateur de fichiers (Gtk.TreeView) : surbrillance au
   survol de la ligne pointée par la souris, comme pour toutes les
   autres listes de l'app. Liseré cyan à gauche en plus du fond éclairci
   pour que le survol saute davantage aux yeux (l'ancien fond seul était
   trop subtil pour bien distinguer la ligne active). */
treeview.view row:hover,
treeview.view row:hover cell,
.file-tree-view row:hover {
    background-color: #22262a !important;
    box-shadow: inset 3px 0 0 0 #5b9dd9;
    transition: background-color 0.15s ease;
}

/* Projets récents (Gtk.ListBox, classe .file-list) : même traitement que
   l'explorateur de fichiers pour une cohérence visuelle entre les deux
   onglets (Fichiers / Récents) de l'explorateur. */
.file-list row:hover {
    background-color: #22262a;
    box-shadow: inset 3px 0 0 0 #5b9dd9;
    transition: background-color 0.15s ease;
}

/* ── Hover universel sur toutes les ListBox des dialogs ────────────────
   Couvre : boxed-list (Plymouth, GRUB, SDDM, SELinux, Sudoers, Polkit,
   iptables, dracut, ia_manager, mount_manager, sys_explorer, dconf,
   desktop_apps, partition_picker, selinux, grub, sddm),
   navigation-sidebar (disasm_dialog, file_panel "Ouvrir avec…"),
   et toute ListBox sans classe explicite (firewalld, control_panel, etc.).
   Le liseré cyan à gauche + fond légèrement éclairé donne un retour
   visuel cohérent avec le reste de l'app (file-list, file-tree-view). */
listbox.boxed-list row:hover,
listbox.navigation-sidebar row:hover,
listbox row:selectable:hover {
    background-color: #22262a;
    box-shadow: inset 3px 0 0 0 #5b9dd9;
    transition: background-color 0.15s ease;
}

/* Rows non-sélectionnables dans les boxed-list (headers de section,
   séparateurs) : pas de hover — uniquement un fond neutre. */
listbox.boxed-list row:not(:selectable):hover {
    background-color: #1a1c1f;
    box-shadow: none;
}

/* Onglets actifs/survolés du Notebook interne (ex: dialogues à onglets
   comme Plymouth) : le survol d'un onglet non actif doit se
   distinguer clairement. */

/* Bordure sur chaque onglet pour délimiter clairement chaque bouton. */
notebook > header > tabs > tab {
    border: 1px solid #3a3e43;
    border-radius: 0;

    border-bottom: none;
    margin: 0 1px;
    padding: 4px 10px;
    background-color: #161819;
    transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}

notebook > header > tabs > tab:checked {
    background-color: #1a1c1f;
    border-color: #5b9dd9;
    border-top-width: 2px;
    color: #ffffff;
}

/* Onglets en colonne verticale (header à gauche) : bordure à droite au lieu
   du bas, onglet actif marqué sur son bord gauche, empilés sans marge latérale. */
notebook > header.left > tabs > tab {
    margin: 1px 0;
    border: 1px solid #3a3e43;
    border-right: none;
    padding: 8px 12px;
    min-width: 110px;
}
notebook > header.left > tabs > tab:checked {
    border-color: #5b9dd9;
    border-top-width: 1px;
    border-left-width: 3px;
}
notebook > header.left {
    border-bottom: none;
    border-right: 1px solid #3a3e43;
}

notebook > header > tabs > tab:hover {
    background-color: #202327;
    border-color: #5b9dd9;
    color: #ffffff;
}

notebook > header {
    background-color: #161819;
    border-bottom: 1px solid #3a3e43;
    padding: 4px 4px 0 4px;
}

/* ── Hover sur les popover/menu contextuel : DÉSACTIVÉ ──────────────────
   Supprimé volontairement : chaque survol dans un popover (menu clic-droit
   de l'explorateur, etc.) déclenchait un repaint qui faisait apparaître le
   glitch d'affichage du moteur de rendu GTK4 (GSK/OpenGL) — cf. le bug où
   le contenu disparaît sous le curseur (portable HP). Aucun effet de hover
   n'est appliqué dans les popovers, quels qu'ils soient. */
popover button:hover,
popover button.flat:hover,
popover modelbutton:hover,
popover menuitem:hover,
popover togglebutton:hover,
popover checkbutton:hover,
popover radiobutton:hover {
    background-color: inherit !important;
    border-color: inherit !important;
    color: inherit !important;
    transition: none !important;
}

/* Curseur en forme de main sur tout élément réellement cliquable, pour
   confirmer visuellement qu'il répond au survol/clic. */
button, togglebutton, checkbutton, radiobutton, modelbutton, menuitem,
actionrow.activatable, expanderrow, switchrow, comborow,
listbox row, row, notebook > header > tabs > tab,
.ctrl-btn, .ctrl-btn-small, .nav-icon-btn, .tab-button,
.block-card, .block-badge, .option-tag, .arg-tag, .file-category,
treeview.view row {
    cursor: pointer;
}

/* ══════════════════════════════════════════════════════════════════════
   ── Exception éditeur de code : aucun effet de hover ──────────────────
   La zone d'édition (GtkSourceView/textview) ne doit jamais réagir au
   survol de la souris — ni changement de fond/bordure, ni curseur en
   forme de main. Placé en toute fin de feuille + !important pour
   garantir la priorité sur les règles génériques de survol ci-dessus
   (button, row, entry…) qui pourraient viser des éléments internes de
   l'éditeur. Tout le reste de l'app (boutons, listes, onglets, entries,
   etc.) garde son comportement de hover inchangé. ──────────────────── */
textview, textview text, sourceview, sourceview text,
.view, .view text, GtkSourceView, GtkSourceView text {
    cursor: text !important;
}

/* ── Cartes du Control Panel : une bordure par section ─────── */
.ctrl-card {
    border: 1px solid #3a3e43;
    padding: 8px;
    margin-bottom: 6px;
}
.ctrl-card > .control-section-title {
    border-bottom: 1px solid #3a3e43;
    padding-bottom: 4px;
    margin-bottom: 2px;
}

/* ── Tableau de bord du Control Panel : matrice de tuiles ─────── */
.ctrl-tile {
    background-color: #202327 !important;
    border: 1px solid #3a3e43;
    padding: 16px 12px;
}
.ctrl-tile:hover {
    background-color: #2a2d31 !important;
    border-color: #5b9dd9;
}
.ctrl-tile-title {
    font-weight: bold;
}
/* Couleur par type de carte : commande / serveur / outil / utilitaire système (tuiles et légende) */
.ctrl-legend { padding: 2px 10px; font-size: 0.85em; }
.ctrl-type-commande { background-color: rgba(230,145,56,0.18) !important; border-top: 3px solid #e69138; }
.ctrl-tile.ctrl-type-commande:hover { background-color: rgba(230,145,56,0.32) !important; border-color: #e69138; }
.ctrl-type-serveur { background-color: rgba(91,157,217,0.18) !important; border-top: 3px solid #5b9dd9; }
.ctrl-tile.ctrl-type-serveur:hover { background-color: rgba(91,157,217,0.32) !important; border-color: #5b9dd9; }
.ctrl-type-outil { background-color: rgba(87,179,106,0.18) !important; border-top: 3px solid #57b36a; }
.ctrl-tile.ctrl-type-outil:hover { background-color: rgba(87,179,106,0.32) !important; border-color: #57b36a; }
.ctrl-type-utilitaire { background-color: rgba(166,123,209,0.18) !important; border-top: 3px solid #a67bd1; }
.hub-type-serena { background-color: rgba(224,176,48,0.18) !important; border-top: 3px solid #e0b030; }
.hub-type-plugin { background-color: rgba(166,123,209,0.18) !important; border-top: 3px solid #a67bd1; }
.hub-type-extension { background-color: rgba(230,145,56,0.18) !important; border-top: 3px solid #e69138; }
.hub-type-mobile { background-color: rgba(224,103,159,0.18) !important; border-top: 3px solid #e0679f; }
.hub-type-gtk { background-color: rgba(91,157,217,0.18) !important; border-top: 3px solid #5b9dd9; }
.hub-type-django { background-color: rgba(87,179,106,0.18) !important; border-top: 3px solid #57b36a; }
.hub-type-api { background-color: rgba(217,98,91,0.18) !important; border-top: 3px solid #d9625b; }
.hub-type-blackops { background-color: rgba(46,204,154,0.18) !important; border-top: 3px solid #2ecc9a; }
.hub-type-projet { background-color: rgba(138,146,154,0.18) !important; border-top: 3px solid #8a929a; }
.ctrl-tile.ctrl-type-utilitaire:hover { background-color: rgba(166,123,209,0.32) !important; border-color: #a67bd1; }

/* ── Recherche de bouton (Control Panel) ─────────────────── */
.ctrl-search-entry {
    background-color: #1a1c1f;
    border: 1px solid #3a3e43;
    border-radius: 0;

    color: #ffffff;
    font-size: 11px;
    padding: 4px 8px;
}
.ctrl-search-entry:focus-within {
    border-color: #5b9dd9;
}
.ctrl-search-results {
    background-color: #202327;
    border: 1px solid #3a3e43;
    border-radius: 0;

}
.ctrl-search-results row {
    padding: 4px 8px;
}
.ctrl-search-results row:hover {
    background-color: #25282b;
}
.ctrl-search-result-section {
    color: #9aa0a6;
    font-size: 9px;
}
.search-highlight {
    background-color: #232729 !important;
    border-color: #5b9dd9 !important;
    box-shadow: 0 0 0 2px #5b9dd9;
}

/* ── Priorité finale : états visibles partout, même sous la souris ─────
   Même cause que ci-dessus mais généralisée à toute l'app : une règle
   ":hover" placée plus loin dans le fichier peut gagner un conflit de
   spécificité égale par simple ordre d'apparition, et donc masquer un
   état de sélection. On redéfinit ici, en dernier, la sélection de
   texte ET la sélection de ligne (listbox/treeview), pour qu'elles
   restent visibles qu'il y ait survol ou non. Même couleur qu'au tout
   début du fichier (fond blanc #ffffff + texte bleu #5b9dd9, voir styles_unifie.py). */
textview text:selected, textview text selection,
.view text:selected, .view text selection,
GtkSourceView text:selected, sourceview text:selected,
textview:hover text:selected, .view:hover text:selected, sourceview:hover text:selected,
entry text:selected, entry text selection,
entry:hover text:selected, entryrow:hover text:selected,
label selection, label:hover selection {
    background-color: #ffffff;
    color: #000000;
}
listbox row:selected, listbox row:hover:selected,
treeview.view row:selected, treeview.view row:hover:selected,
row:selected, row:hover:selected {
    background-color: #ffffff;
    border-color: #ffffff;
    color: #000000;
    box-shadow: none;
}

/* Barre d'activité façon VS Code (widgets/activity_bar.py) : colonne
   d'icônes fixe, fond légèrement plus sombre que le reste de l'appli pour
   se distinguer visuellement comme une barre d'outils permanente plutôt
   qu'un panneau de contenu. */
.activity-bar {
    background-color: #1a1a1a;
    padding-top: 4px;
    padding-bottom: 4px;
}
.activity-bar-btn {
    font-size: 18px;
    border-radius: 0;

    min-width: 48px;
    min-height: 44px;
    color: #cfcfcf;
}
.activity-bar-btn:hover {
    background-color: #2f6fed33;
    color: #ffffff;
}
.activity-bar-btn:active {
    background-color: #2f6fed55;
}
/* Réutilise les classes device-mobile/device-tablet déjà posées sur la
   fenêtre par app.py::_on_window_resize (ResponsiveRoot) — même mécanisme
   que le repli automatique de l'explorateur sur mobile, pas un second
   système de breakpoints. Icônes resserrées pour laisser plus de place
   à l'éditeur sur petit écran ; le ScrolledWindow (activity_bar.py)
   couvre le cas où même resserrées elles ne tiennent pas en hauteur. */
.device-mobile .activity-bar-btn, .device-tablet .activity-bar-btn {
    min-width: 40px;
    min-height: 36px;
    font-size: 15px;
}

/* ── Champs no-code (NoCodeSyntaxEntry) ───────────────────
   §correctif « je veux voir des formulaires et des champs, pas du
   texte » : par défaut CHAQUE champ no-code (condition, itérable,
   instruction, signature, valeur de variable...) s'affiche comme un
   indicateur en forme de champ/pastille — jamais une ligne de code
   colorée visible d'emblée. Le code réel (GtkSource.View) ne se révèle
   qu'après clic sur le crayon ✎, exactement comme un champ de
   formulaire qu'on développe pour le modifier. */
.nocode-field-indicator {
    font-family: monospace;
    font-size: 12px;
    background-color: #1a1c1f;
    border: 1px solid #33373c;
    border-radius: 0;

    padding: 3px 8px;
    min-height: 0;
    color: #ffffff;
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}
.nocode-field-indicator:hover {
    border-color: #5b9dd9;
    background-color: #202327;
    color: #ffffff;
}
/* Assistant de déploiement : bloc de commande à fond et texte explicites (lisible en thème sombre comme blanc,
   la conversion vers_clair inverse fond et texte ensemble). */
/* le texte est un enfant du cadre : couleur posée aussi sur le label (un thème global peut la lui retirer) */
.deploy-cmd label {
    color: #e6e6e6;
}
.deploy-cmd {
    font-family: monospace;
    background-color: #1a1c1f;
    color: #e6e6e6;
    border: 1px solid #33373c;
    padding: 4px 8px;
}
.nocode-field-empty {
    color: #6b7075;
    font-style: italic;
}
.nocode-field-edit-btn {
    min-width: 0;
    padding: 2px 4px;
    color: #8b9096;
}
.nocode-field-edit-btn:hover {
    color: #ffffff;
}
.nocode-syntax-entry-view {
    background-color: #1a1c1f;
    border: 1px solid #5b9dd9;
    border-radius: 0;

    padding: 2px 4px;
}

/* ── Pastilles d'expression (expression_builder.NoCodeExpressionField) ──
   §correctif « même en aperçu, je ne veux pas voir le code » : contraste
   volontaire avec .nocode-field-indicator (monospace, façon ligne de
   code) — ici police normale, forme de pilule, une pastille par mot/
   opérande/opérateur, jamais une ligne qui se lit comme du code. */
.nocode-chip-row {
    background-color: #1a1c1f;
}
.nocode-chip {
    font-family: sans-serif;
    font-size: 12px;
    border-radius: 0;

    padding: 2px 10px;
    min-height: 0;
}
.nocode-chip-value {
    background-color: #2a2d31;
    border: 1px solid #3a3e43;
    color: #ffffff;
}
.nocode-chip-variable {
    background-color: #1e3a5f;
    border: 1px solid #2f6fed;
    color: #a9c9f5;
}
.nocode-chip-operator {
    background-color: #3a2f1e;
    border: 1px solid #d9a05b;
    color: #f0c98a;
    font-weight: bold;
}
.nocode-chip-connector {
    background-color: #33231e;
    border: 1px solid #d97a5b;
    color: #f0a98a;
    font-weight: bold;
}
.nocode-chip-modifier {
    background-color: #33231e;
    border: 1px solid #d95b5b;
    color: #f0a8a8;
    font-weight: bold;
}
.nocode-chip-empty {
    font-style: italic;
    color: #6b7075;
    background-color: #1a1c1f;
    border: 1px dashed #33373c;
}

/* Bandeau des 3 vues (explorateur / panneau de contrôle / terminal) : bordures colorées symboliques,
   comme les badges de blocs (.badge-*) ; flèches masquer/afficher (.gy-collapse-btn). */
/* !important : la règle générique `box { background-color: #1a1c1f !important }` (haut du fichier) l'emporte sur toute
   règle de classe sans !important — le fond du bandeau n'était donc jamais appliqué. */
.gy-band { margin: 2px 3px; padding: 2px; border-radius: 8px; background-color: #222427 !important; }
.gy-band-cell { border: 2px solid #3a3e43; border-radius: 6px; margin: 2px 0; }
.gy-band-files { border-color: #3498db; }
.gy-band-ctrl { border-color: #e67e22; }
.gy-band-term { border-color: #2ecc71; }
.gy-band-nb { border-color: #e84393; }
.gy-collapse-btn { min-height: 18px; min-width: 24px; padding: 0; border-radius: 0; color: #9aa0a6; }
.gy-collapse-btn:hover { color: #ffffff; background-color: #2f6fed33; }
/* Grille des constructeurs no-code : la cellule porte la taille (calculée sur la fenêtre, activity_bar.py), le bouton la remplit — pas de min-width/min-height fixes */
.gy-nocode-cell .activity-bar-btn { min-width: 0; min-height: 0; padding: 0; }
.gy-fluid-s .activity-bar-btn { font-size: 13px; }
.gy-fluid-l .activity-bar-btn { font-size: 24px; }

/* ── Sélecteur de couleur SYSTÈME (Gtk.ColorDialog : palette de pastilles) ────────────────────
   GTK peint la couleur de chaque pastille dans le widget `colorswatch`, puis dessine PAR-DESSUS son
   nœud enfant `overlay` (coche de la pastille choisie). Le reset global `* { background-color … }` du
   début de ce fichier donnait à cet `overlay` un fond plein, opaque, qui recouvrait toute la pastille :
   palette vide (seul le contour restait visible). L'overlay redevient transparent ; on ne touche à rien
   d'autre (les couleurs, elles, viennent du widget, jamais du CSS). */
colorswatch overlay,
colorswatch:hover overlay,
colorswatch:selected overlay,
colorswatch:active overlay {
    background-color: transparent;
    background-image: none;
}

/* ── Zone de saisie du texte (éditeur de présentations, panneau de droite) ─────────────────────
   Le TextView n'avait ni cadre ni fond distinct : le texte semblait flotter dans le panneau et
   on ne voyait pas où cliquer. Le ScrolledWindow qui le porte reçoit une bordure nette + un fond
   plus clair que le panneau ; la bordure passe en bleu quand la zone a le focus (:focus-within). */
.pres-text-input {
    border: 2px solid #5b6168;
    background-color: #1a1c1f;
    margin: 4px 0;
}
.pres-text-input:focus-within {
    border-color: #3498db;
}
.pres-text-input textview, .pres-text-input textview text {
    background-color: #1a1c1f !important;
}
"""
