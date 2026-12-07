# P1 — De GTK au pixel : de l'arbre de widgets à l'image

Dans la partie JavaScript, on a vu comment le **bureau** affiche. Ici, c'est **votre application**, écrite en Python.

## Votre programme n'est pas le compositeur
Votre application GTK :
- tourne dans **son propre processus** ;
- dessine **seulement sa fenêtre** ;
- parle à **Mutter** par le protocole **Wayland** (J1) ;
- ne sait pas où est sa fenêtre sur l'écran.

```python
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

def activer(app):
    fenetre = Gtk.ApplicationWindow(application=app, title="Bonjour")
    fenetre.set_default_size(320, 200)
    fenetre.set_child(Gtk.Button(label="Cliquer"))
    fenetre.present()                       # demande à Mutter d'afficher la fenêtre

app = Gtk.Application(application_id="org.exemple.demo")
app.connect("activate", activer)
app.run(None)
```

## Le cycle de vie d'un widget, étape par étape
| Étape | Ce qui se passe | Où dans GTK |
|---|---|---|
| 1. **Création** | l'objet GObject existe (propriétés, signaux) | `Gtk.Button(...)` |
| 2. **Arbre** | on le place dans un parent | `set_child`, `append` |
| 3. **Mesure** | « de quelle taille as-tu besoin ? » | `measure()` |
| 4. **Allocation** | « voici ta zone » | `size_allocate()` |
| 5. **Dessin** | le widget décrit ce qu'il montre | `snapshot()` |
| 6. **Rendu** | GSK transforme la description en pixels | GPU |
| 7. **Envoi** | le tampon est livré à Mutter | Wayland `commit` |

## Étape 3 : la mesure
GTK demande à chaque widget, **pour une orientation donnée**, une taille **minimale** et **naturelle**. Un `Gtk.Label` répond selon son texte et sa police (via **Pango**).
```python
b = Gtk.Button(label="Valider")
mini, naturel, _, _ = b.measure(Gtk.Orientation.HORIZONTAL, -1)
print("largeur mini/naturelle :", mini, naturel)       # en pixels logiques
```
Un conteneur (`Gtk.Box`) **additionne** les besoins de ses enfants. C'est pourquoi une fenêtre a une **taille minimale** et pourquoi `hexpand` / `halign` changent la répartition de l'espace en trop.

## Étape 4 : l'allocation
Le parent attribue à chaque enfant un **rectangle** en coordonnées **locales** au parent. Le widget n'a **pas** de coordonnées « écran » (comme les acteurs, J2).
```python
def apres_affichage(w):
    print("taille réelle :", w.get_width(), "×", w.get_height())
    ok, rect = w.compute_bounds(w.get_root())          # position dans la fenêtre
    print(rect.get_x(), rect.get_y())
```

## Étape 5 et 6 : GSK, la description du dessin
GTK4 ne dessine pas directement. Chaque widget remplit un **instantané** (`Gtk.Snapshot`) : une **liste de commandes** (rectangle coloré, texte, image, ombre, flou, découpe, transformation). Ces commandes forment un arbre de **nœuds de rendu** (**GSK**, *GTK Scene Kit*).
```
Fenêtre
 ├─ nœud « couleur » (fond)
 ├─ nœud « conteneur »
 │    ├─ nœud « couleur » (fond du bouton) + « bordure » + « ombre »
 │    └─ nœud « texte » (« Cliquer », glyphes Pango)
```
Un **moteur de rendu** (GL, Vulkan ou Cairo logiciel) lit cet arbre et produit les pixels. **L'arbre est la source de vérité** ; il peut être retraité, mis en cache, partiellement redessiné.

Voir cet arbre : `GTK_DEBUG=interactive python3 app.py` ouvre l'**inspecteur** (onglet « Rendu » : nœuds, temps de rendu, zones redessinées).

## Les surfaces : du widget à Wayland
La fenêtre de plus haut niveau possède une **`Gdk.Surface`**, l'équivalent côté GTK d'une `wl_surface`. Le moteur de rendu dessine dedans ; GDK fait `attach` + `commit` (J1) et attend le **frame callback** avant l'image suivante.
```python
surface = fenetre.get_surface()
print(type(surface).__name__)                          # ex. WaylandToplevel
print(surface.get_scale_factor(), "×")                 # facteur d'échelle (écrans HiDPI)
```

## Pixels logiques et pixels physiques
Sur un écran haute densité, GTK travaille en **pixels logiques** (une unité) et le facteur d'échelle les multiplie en pixels réels : à l'échelle ×2, un bouton de 100 unités occupe 200 pixels. Les dimensions que vous manipulez en Python sont **logiques** ; GTK s'occupe de la netteté.

## Le texte : le cas le plus coûteux
```
chaîne Unicode ─► Pango : choix de la police, coupe des lignes, ligatures, droite→gauche
              ─► HarfBuzz : glyphes positionnés (formes)
              ─► FreeType : glyphes rastérisés en images
              ─► atlas de textures dans le GPU ─► rectangles texturés
```
C'est pour cela que le **changement d'un texte** peut provoquer **une nouvelle mesure** (largeur différente) et un nouveau dessin.

## À retenir
Widget = objet logique (arbre) qui **mesure**, reçoit une **zone**, puis **décrit** son dessin par des nœuds GSK. Le moteur de rendu en fait des **pixels**, GDK les envoie à Mutter. Vous manipulez des **unités logiques**, jamais des pixels d'écran.

## Exercices
1. Affiche la taille mini/naturelle d'un `Gtk.Label` avec du texte court puis long.
2. Lance ton application avec `GTK_DEBUG=interactive` et trouve le nœud de rendu d'un bouton.
3. Affiche `get_scale_factor()` de ta fenêtre et explique-le.
