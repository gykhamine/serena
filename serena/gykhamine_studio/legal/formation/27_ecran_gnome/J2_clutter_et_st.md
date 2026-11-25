# J2 — Clutter et St : le graphe de scène du bureau

## Du tampon aux éléments d'interface
Mutter sait assembler des fenêtres. Mais le bureau a aussi des éléments propres : barre, boutons, menus. Pour les décrire sans dessiner pixel par pixel, on utilise un **graphe de scène** : un **arbre d'objets** dont chacun sait se dessiner.

## Clutter : l'arbre d'acteurs
**Clutter** est la bibliothèque (en C) du graphe de scène dans Mutter. L'unité est l'**acteur** (`Clutter.Actor`) :
- il a une **position**, une **taille**, une **opacité**, une **transformation** (rotation, échelle) ;
- il a des **enfants** (arbre) ;
- il se **dessine** puis dessine ses enfants ;
- il reçoit des **événements** (souris, clavier).

La racine est la **scène** (`global.stage`). Tout ce qu'on voit sur le bureau — barre, fenêtres, menus — en est descendant.
```
global.stage
├── window_group      ← les acteurs des fenêtres des applications
├── top_window_group
└── ui_group
    └── panel         ← la barre du haut
        ├── boîte gauche  (Activités)
        ├── boîte centre  (horloge)
        └── boîte droite  (menu système)
```
```js
// Dans Looking Glass
global.stage.get_children().map(a => a.constructor.name)
Main.panel.get_children()                 // les 3 boîtes de la barre
```

## Le cycle de dessin d'une image
À chaque trame (la **frame clock** de Mutter, calée sur le vblank) :
1. **Mise à jour** : animations, timelines ;
2. **Mise en page** (*layout*) : chaque acteur calcule sa taille et sa position ;
3. **Peinture** (*paint*) : parcours de l'arbre, génération des commandes graphiques ;
4. **Rendu** : le GPU (OpenGL via **Cogl**) dessine dans le tampon de sortie ;
5. **Page flip** au noyau (KMS).

Un acteur n'est **repeint que s'il a changé** : `queue_redraw()` demande une nouvelle peinture, `queue_relayout()` un nouveau calcul de taille.

## La mise en page : demander, puis attribuer
Un acteur parent **demande** à chaque enfant sa taille souhaitée, puis **attribue** une zone :
1. `get_preferred_width(hauteur)` / `get_preferred_height(largeur)` → (minimum, naturelle)
2. le parent **alloue** une boîte (x, y, largeur, hauteur) à chaque enfant
3. l'enfant s'organise dans cette boîte

C'est **exactement la même négociation** que dans GTK (voir Python P1). Des **gestionnaires de disposition** (`Clutter.BoxLayout`, `Clutter.GridLayout`) automatisent cela.

## St : la boîte à outils du bureau
**St** (*Shell Toolkit*) ajoute à Clutter ce qui fait un **widget** : style CSS, thème, accessibilité, comportement.

| Classe St | Équivalent GTK | Rôle |
|---|---|---|
| `St.Widget` | `Gtk.Widget` | base d'un élément stylable |
| `St.BoxLayout` | `Gtk.Box` | aligne ses enfants |
| `St.Label` | `Gtk.Label` | texte |
| `St.Icon` | `Gtk.Image` | icône |
| `St.Button` | `Gtk.Button` | bouton |
| `St.ScrollView` | `Gtk.ScrolledWindow` | défilement |

Le style se fait en **CSS** (fichier `gnome-shell.css` du thème, ou `style_class`/`style` en JavaScript).
```js
import St from 'gi://St';
import Clutter from 'gi://Clutter';

const boite = new St.BoxLayout({ vertical: true, style_class: 'ma-boite' });
const titre = new St.Label({ text: 'Bonjour', y_align: Clutter.ActorAlign.CENTER });
const bouton = new St.Button({ label: 'Cliquer', style_class: 'button', reactive: true });
boite.add_child(titre);
boite.add_child(bouton);
```
`reactive: true` : l'acteur **accepte les événements** ; sinon ils le traversent.

## Du pixel à l'acteur : ce que contient un `St.Label`
```
St.Label (widget : texte, style CSS)
 └── Clutter.Text (acteur)  ── utilise Pango pour mettre le texte en forme
        └── glyphes rasterisés en texture ─► envoyés au GPU ─► pixels dans le tampon final
```
Le texte est **mis en forme par Pango** (choix de police, retour à la ligne), **rastérisé** en petites images (glyphes), stocké dans des **textures GPU**, puis dessiné comme des rectangles texturés.

## Transformations et animations
```js
// Animation d'un acteur : opacité et position, gérée par la frame clock
boite.ease({
    opacity: 0,
    translation_y: -20,
    duration: 300,                          // ms
    mode: Clutter.AnimationMode.EASE_OUT_QUAD,
    onComplete: () => boite.destroy(),
});
```
Rien n'est recalculé à la main : à chaque trame, Clutter interpole les valeurs et redessine.

## Pourquoi c'est utile pour GTK
Même idée : **arbre**, **mesure puis allocation**, **dessin à chaque trame**, **événements propagés**, **CSS**. En comprenant Clutter/St (acteur = widget), on comprend GTK.

## À retenir
Acteur = nœud de l'arbre qui se mesure, se place, se dessine. St en fait un widget stylé. Le rendu est du GPU piloté trame par trame.

## Exercices
1. Avec `lg`, explore `global.stage` et trouve l'acteur de la barre du haut.
2. Crée un `St.BoxLayout` avec trois `St.Label` et affiche leurs tailles (`get_size()`).
3. Explique la différence entre `queue_redraw()` et `queue_relayout()`.
