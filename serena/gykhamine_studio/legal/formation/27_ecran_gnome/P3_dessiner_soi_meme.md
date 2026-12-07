# P3 — Dessiner soi-même : Cairo, Snapshot et tampons de pixels

Les widgets standard suffisent souvent. Mais pour un graphique, un éditeur, un jeu, un visualiseur, il faut **dessiner soi-même**. Il existe trois niveaux, du plus simple au plus proche du pixel.

## Niveau 1 : `Gtk.DrawingArea` + Cairo
**Cairo** est une bibliothèque de dessin 2D vectoriel : on décrit des **chemins** (lignes, arcs, courbes), puis on les remplit ou les trace. Le résultat est écrit dans une **surface** (ici fournie par GTK).
```python
import gi, math
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

def dessiner(zone, cr, largeur, hauteur, donnees):
    cr.set_source_rgb(0.1, 0.1, 0.15)           # fond
    cr.paint()

    cr.set_source_rgb(0.2, 0.7, 1.0)            # un cercle
    cr.arc(largeur / 2, hauteur / 2, min(largeur, hauteur) / 3, 0, 2 * math.pi)
    cr.fill()

    cr.set_source_rgb(1, 1, 1)                  # du texte
    cr.select_font_face("Sans")
    cr.set_font_size(18)
    cr.move_to(10, 24)
    cr.show_text(f"{largeur}×{hauteur}")

zone = Gtk.DrawingArea()
zone.set_content_width(300); zone.set_content_height(200)
zone.set_draw_func(dessiner, None)              # appelée à chaque redessin
```
`dessiner` est appelée **pendant la phase Paint** (P2), jamais directement. Pour provoquer un redessin : `zone.queue_draw()`.
Sous le capot : GTK donne à Cairo une surface, **enregistre** ces commandes dans le `Gtk.Snapshot` (nœud de rendu « Cairo »), et le rendu final les fait composer par le GPU.

## Niveau 2 : un widget personnalisé avec `snapshot`
On parle ici **directement à GSK** (P1) : pas de Cairo, des nœuds de rendu accélérés par le GPU. On redéfinit **deux méthodes** : `do_measure` (étape 3) et `do_snapshot` (étape 5).
```python
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Graphene", "1.0")
from gi.repository import Gtk, Gdk, Graphene

def rgba(r, g, b, a=1.0):
    c = Gdk.RGBA(); c.red, c.green, c.blue, c.alpha = r, g, b, a
    return c

class Jauge(Gtk.Widget):
    __gtype_name__ = "Jauge"

    def __init__(self):
        super().__init__()
        self.valeur = 0.6                                   # de 0 à 1

    def do_measure(self, orientation, for_size):
        # (minimum, naturel, base minimale, base naturelle)  — en pixels logiques
        if orientation == Gtk.Orientation.HORIZONTAL:
            return (100, 300, -1, -1)
        return (20, 20, -1, -1)

    def do_snapshot(self, snapshot):
        l, h = self.get_width(), self.get_height()          # zone allouée par le parent
        r = Graphene.Rect()
        snapshot.append_color(rgba(0.25, 0.25, 0.25), r.init(0, 0, l, h))                 # fond
        snapshot.append_color(rgba(0.2, 0.8, 0.4), r.init(0, 0, l * self.valeur, h))      # barre

        # texte avec Pango, posé à une position donnée
        texte = self.create_pango_layout(f"{self.valeur:.0%}")
        snapshot.save()
        snapshot.translate(Graphene.Point().init(6, 2))
        snapshot.append_layout(texte, rgba(1, 1, 1))
        snapshot.restore()

    def definir(self, v):
        self.valeur = v
        self.queue_draw()                                   # contenu changé : redessiner
        # si la TAILLE voulue changeait : self.queue_resize()
```
Utilisation : `box.append(Jauge())`. Comme n'importe quel widget, il a des **marges**, du `hexpand`, du **CSS**.
Retenir la distinction : **`queue_draw`** (même taille, autre contenu) / **`queue_resize`** (autre taille souhaitée → remesure, puis redessin).

## Niveau 3 : un tampon de pixels à soi
Pour un rendu calculé pixel par pixel (image générée, simulation, visualisation scientifique), on fabrique soi-même le **tampon** (README 01) et on le donne à GTK sous forme de **texture**.
```python
from gi.repository import Gdk, GLib, Gtk

L, H = 256, 128
stride = L * 4                                           # 4 octets par pixel
tampon = bytearray(stride * H)
for y in range(H):
    for x in range(L):
        i = y * stride + x * 4
        tampon[i:i+4] = bytes((x, y * 2, 128, 255))      # R, G, B, A  : un dégradé

texture = Gdk.MemoryTexture.new(
    L, H,
    Gdk.MemoryFormat.R8G8B8A8,                           # l'ordre des octets en mémoire
    GLib.Bytes.new(bytes(tampon)),
    stride,
)
image = Gtk.Picture.new_for_paintable(texture)           # un widget qui affiche la texture
```
`Gdk.MemoryTexture` : **image immuable** en mémoire, envoyée au GPU à la demande. Pour animer, on **crée une nouvelle texture** à chaque trame (`picture.set_paintable(...)`). Pour un très gros volume de calculs, utiliser `numpy` : `numpy.zeros((H, L, 4), numpy.uint8).tobytes()`.

Pixels bruts dans un `snapshot` (avec choix du filtre) :
```python
# GTK 4.10+ : agrandir sans flou (gi.require_version("Gsk", "4.0") ; from gi.repository import Gsk, Graphene)
snapshot.append_scaled_texture(texture, Gsk.ScalingFilter.NEAREST, Graphene.Rect().init(0, 0, L * 4, H * 4))
```
Le **format** compte : `R8G8B8A8` n'est pas `B8G8R8A8` ; se tromper échange le rouge et le bleu. Il existe aussi des versions **prémultipliées** (`..._PREMULTIPLIED`) : la couleur est déjà multipliée par l'alpha.

## Choisir son niveau
| Besoin | Outil |
|---|---|
| Graphique vectoriel simple (courbes, formes) | `DrawingArea` + Cairo |
| Composant réutilisable, rapide, thème/CSS | widget + `do_snapshot` |
| Image calculée pixel par pixel | `Gdk.MemoryTexture` + `Gtk.Picture` |
| Texte riche | `Gtk.Label`, ou Pango (`create_pango_layout`) |
| Vidéo, 3D | `Gtk.GLArea` (OpenGL), `Gtk.MediaStream` |

## Retour au noyau
- La texture est de la **mémoire** de votre processus, copiée vers le **GPU** par le pilote (appels `ioctl` sur `/dev/dri/renderD128`).
- L'image finale de la fenêtre est un **tampon dma-buf** partagé avec Mutter (J1) : **sans copie**.
- Le **noyau** l'affiche (KMS page flip, README 01).

## À retenir
Trois niveaux : Cairo (vectoriel), snapshot (nœuds GSK), texture (pixels). Dans tous les cas, on dessine **dans** la phase Paint et on demande le redessin par `queue_draw`.

## Exercices
1. Dessine avec Cairo un damier 8×8 qui s'adapte à la taille de la zone.
2. Programme le widget `Jauge` et une `Gtk.Scale` qui la pilote.
3. Génère un dégradé en `MemoryTexture`, puis inverse R et B pour observer l'effet du format.
