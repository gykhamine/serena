# P4 — Du clic au noyau : le voyage complet, et projet final

Ce chapitre relie **tout** : l'application Python, GTK, Wayland, Mutter, le noyau et le matériel.

## Scénario : l'utilisateur clique sur un bouton qui change un texte

```
 1. Souris        : le matériel envoie un rapport USB ; interruption (cours « noyau », README 08)
 2. Noyau         : le pilote HID crée un événement dans /dev/input/eventN (evdev)
 3. libinput      : interprète (accélération, bouton gauche) — dans Mutter
 4. Mutter        : quelle surface est sous le pointeur ? ─► votre fenêtre, à (x, y) locaux
 5. Wayland       : message wl_pointer.button écrit sur le socket Unix de votre application
 6. Noyau         : réveille votre processus (epoll_wait revient)
 7. GLib / GDK    : lit le message, crée un événement GDK
 8. GTK           : trouve le widget cible, propage (capture → cible → bulle)
 9. Gtk.GestureClick → signal « clicked »
10. VOTRE FONCTION Python : label.set_text("Fait")
11. GTK           : marque le label « sale » (queue_resize / queue_draw)
12. Horloge       : à la prochaine trame : Layout (remesure) puis Paint (snapshot)
13. GSK / GPU     : l'arbre de rendu est transformé en pixels dans un tampon
14. Wayland       : attach + damage + commit vers Mutter
15. Mutter        : recompose toute la scène, page flip KMS
16. Noyau         : l'écran relit le nouveau tampon au prochain vblank
```
Seule **l'étape 10** est du Python. Les autres sont des services du système, que vous pilotez par des propriétés (texte, taille, couleur) et des signaux.

## Le vérifier soi-même
```
# Étape 5 : les messages Wayland
WAYLAND_DEBUG=1 python3 app.py 2>&1 | grep -E "button|commit|frame"

# Étapes 6 et 7 : l'attente dans la boucle, les messages sur le socket
strace -f -e trace=epoll_wait,poll,recvmsg,sendmsg python3 app.py

# Étapes 12 et 13 : l'arbre de rendu, les zones redessinées
GTK_DEBUG=interactive python3 app.py

# Le moteur de rendu utilisé (gl, vulkan, cairo)
GSK_RENDERER=cairo python3 app.py                 # forcer le rendu logiciel et comparer
```
Observer le **processus au repos** : `strace` ne montre qu'un `epoll_wait` bloqué. Un clic produit un `recvmsg`, puis `sendmsg` (la nouvelle image). Aucun dessin tant que rien ne change.

## Ce que vous manipulez, concrètement
| Vous écrivez | C'est en réalité… | Où |
|---|---|---|
| `Gtk.Button(label=…)` | un objet GObject dans un arbre | mémoire de votre processus |
| `box.append(w)` | un ajout dans l'arbre, demande de remesure | GTK |
| `w.set_size_request(…)` | une contrainte de **mesure** | GTK |
| `w.connect("clicked", f)` | un rappel dans la table de signaux | GObject |
| `GLib.idle_add(f)` | une source dans la boucle | GLib |
| `queue_draw()` | un drapeau « à redessiner à la prochaine trame » | GTK / horloge |
| `do_snapshot` | des nœuds GSK, pas des pixels | GSK |
| `window.present()` | un message Wayland à Mutter | GDK / Wayland |
| couleur CSS | une propriété appliquée à un nœud de rendu | GTK CSS |

## Conséquences pratiques pour votre code
1. **Un seul fil pour l'interface** ; les threads rendent leurs résultats par `GLib.idle_add`.
2. **Ne pas redessiner à la main** : modifier l'état, appeler `queue_draw()`, laisser la trame faire.
3. **Animations liées à `frame_time`**, pas à `sleep`.
4. **Peu de widgets pour beaucoup de données** (listes de milliers de lignes → `Gtk.ListView` qui ne crée que les lignes visibles).
5. **Le texte coûte** : éviter de changer le texte de milliers de labels à chaque trame.
6. **Coordonnées locales** : ne pas chercher à connaître la position de la fenêtre sur l'écran (Wayland l'interdit).
7. **Ne pas lire les entrées globales** : sous Wayland, seul le compositeur voit le clavier et la souris globaux.
8. **Unités logiques** : laisser GTK gérer l'échelle HiDPI.

## Équivalences Python ↔ JavaScript (partie J)
| Python (PyGObject) | JavaScript (GJS) |
|---|---|
| `from gi.repository import Gtk` | `import Gtk from 'gi://Gtk?version=4.0'` |
| `w.connect("clicked", f)` | `w.connect('clicked', f)` |
| `GLib.timeout_add(1000, f)` | `GLib.timeout_add(GLib.PRIORITY_DEFAULT, 1000, f)` |
| `class X(Gtk.Widget)` | `GObject.registerClass(class X extends Gtk.Widget {…})` |
| `Gtk.Box(orientation=Gtk.Orientation.VERTICAL)` | `new Gtk.Box({orientation: Gtk.Orientation.VERTICAL})` |
| widget GTK | acteur Clutter + widget St |
| `do_snapshot` | `vfunc_snapshot` |

## Projet final : un inspecteur de pixels
Application GTK4 en Python qui rassemble les notions du cours :
1. Génère un **tampon de pixels** (dégradé animé) et l'affiche en **texture** (P3).
2. Met à jour l'image à chaque **trame** avec `add_tick_callback` (P2) et affiche les **images par seconde**.
3. Au **clic**, affiche les coordonnées **locales**, la couleur du pixel sous le curseur (lue **dans le tampon**) et sa taille logique.
4. Affiche la **taille de la fenêtre**, le **facteur d'échelle** et le nom de la **surface** (`get_surface()`).
5. Valide avec `WAYLAND_DEBUG=1` (comptage des `commit` par seconde) et `strace` (voir l'attente).

Squelette :
```python
import gi, time
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib

L, H = 256, 128

class Inspecteur(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Inspecteur de pixels")
        boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.image = Gtk.Picture()
        self.image.set_size_request(L * 3, H * 3)
        self.info = Gtk.Label(label="Cliquez sur l'image")
        boite.append(self.image); boite.append(self.info)
        self.set_child(boite)

        clic = Gtk.GestureClick()
        clic.connect("pressed", self.au_clic)
        self.image.add_controller(clic)

        self.t0 = time.monotonic(); self.n = 0; self.tampon = b""
        self.add_tick_callback(self.tic)

    def tic(self, widget, horloge):
        t = horloge.get_frame_time() / 1e6
        s = L * 4
        tab = bytearray(s * H)
        for y in range(H):
            for x in range(L):
                i = y * s + x * 4
                tab[i:i+4] = bytes((x, y * 2, int(127 + 127 * ((t * 60 + x) % 256) / 256), 255))
        self.tampon = bytes(tab)
        tex = Gdk.MemoryTexture.new(L, H, Gdk.MemoryFormat.R8G8B8A8,
                                    GLib.Bytes.new(self.tampon), s)
        self.image.set_paintable(tex)
        self.n += 1
        return GLib.SOURCE_CONTINUE

    def au_clic(self, geste, n, x, y):
        l, h = self.image.get_width(), self.image.get_height()
        px, py = int(x * L / l), int(y * H / h)          # coordonnées dans le TAMPON
        i = py * L * 4 + px * 4
        r, g, b, a = self.tampon[i:i+4]
        fps = self.n / (time.monotonic() - self.t0)
        self.info.set_text(f"widget ({x:.0f},{y:.0f}) → pixel ({px},{py}) = RGB({r},{g},{b}) · {fps:.0f} i/s")

app = Gtk.Application(application_id="org.exemple.inspecteur")
app.connect("activate", lambda a: Inspecteur(a).present())
app.run(None)
```
Boucle pur-Python lente par pixel : remplacer par `numpy` ou réduire la taille si les images par seconde chutent — c'est l'occasion d'**observer** pourquoi (temps passé dans le fil principal, P2).

## Récapitulatif du cours
| Chapitre | Idée-clé |
|---|---|
| 00 | Pile complète : matériel → noyau → compositeur → toolkit → widget |
| 01 | Pixels, double tampon, DRM/KMS, evdev ; un seul maître de l'écran |
| J1 | Mutter assemble les fenêtres ; Wayland = messages, GNOME Shell = Mutter + JavaScript |
| J2 | Graphe de scène : acteurs Clutter, widgets St, mesure/allocation/peinture |
| J3 | Boucle GLib, signaux, asynchrone, pas de blocage |
| J4 | Extension : acteurs St dans la barre, `enable`/`disable` symétriques |
| P1 | Widget → mesure → allocation → snapshot GSK → pixels → surface Wayland |
| P2 | Boucle, fil unique, horloge de trame, propagation des événements |
| P3 | Cairo, `do_snapshot`, `Gdk.MemoryTexture` : trois niveaux de dessin |
| P4 | Le voyage complet d'un clic et ce qu'on manipule vraiment |

## À retenir
Un widget n'est pas un morceau d'écran : c'est un **objet de l'arbre** qui décrit son dessin. Le **pixel** naît dans un tampon, voyage par Wayland jusqu'à Mutter, et c'est le **noyau** qui l'affiche. Savoir cela, c'est savoir **où** chercher quand une interface est lente, floue, mal placée ou figée.

## Exercices
1. Réalise le projet final et note le nombre d'images par seconde ; remplace la boucle par `numpy` et compare.
2. Avec `WAYLAND_DEBUG=1`, compte les `commit` par seconde pendant une animation, puis au repos.
3. Écris, de `Gtk.Button.clicked` jusqu'à l'écran, les 16 étapes de ce chapitre **avec tes propres mots**.
