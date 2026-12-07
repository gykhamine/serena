# P2 — La boucle principale et l'horloge de trame

## `app.run()` est une boucle
Quand on appelle `app.run(None)` (ou `Gtk.main()`), le programme entre dans la **boucle principale de GLib** (J3) et n'en sort qu'à la fermeture. Votre code n'est **jamais** appelé « dans l'ordre » : il est appelé **par la boucle**, en réaction à un événement.

```
                ┌──────────────────────────────────────────┐
                │  boucle GLib (epoll sur plusieurs fd)    │
                │   • socket Wayland (messages de Mutter)  │
                │   • minuteurs, tâches « idle »           │
                │   • D-Bus, fichiers, signaux Unix        │
                └──────────────────────────────────────────┘
        événement reçu ─► GDK le traduit ─► GTK le route vers un widget ─► signal ─► votre fonction
```
Au repos, la boucle est **endormie dans le noyau** (appel `epoll_wait`) : 0 % de CPU.

## Une seule fonction à la fois
Tout se passe dans **un seul thread** (le fil principal). Si une fonction dure 2 secondes, **rien d'autre ne s'exécute** pendant ce temps : pas de redessin, pas de clic. La fenêtre « ne répond plus ».
```python
import time
def mauvais_clic(bouton):
    time.sleep(3)                    # ❌ gèle l'interface 3 secondes
```

## Les outils pour ne pas bloquer
```python
from gi.repository import GLib

# 1. Minuteur périodique
def tic():
    print("tic")
    return GLib.SOURCE_CONTINUE       # True : continue ; False (SOURCE_REMOVE) : s'arrête
id_tic = GLib.timeout_add(1000, tic)  # toutes les 1000 ms

# 2. Tâche différée : « dès que la boucle est libre »
GLib.idle_add(lambda: print("plus tard") or GLib.SOURCE_REMOVE)

# 3. Arrêter un minuteur
GLib.source_remove(id_tic)
```
Pour un travail long : **un thread**, puis **retour dans le fil principal** pour toucher à l'interface (GTK n'est **pas** thread-safe).
```python
import threading, time
from gi.repository import GLib

def travail_long(etiquette):
    time.sleep(3)                                       # dans un autre thread : OK
    resultat = "terminé"
    GLib.idle_add(etiquette.set_text, resultat)         # mise à jour dans le fil principal

def au_clic(bouton, etiquette):
    threading.Thread(target=travail_long, args=(etiquette,), daemon=True).start()
```
Règle : **un widget ne se touche que depuis le fil principal.** `GLib.idle_add` est le « pont » (il met la fonction en file d'attente de la boucle).
Le GIL est relâché pendant `sleep` et les lectures (cours « noyau Linux », README 14), donc le thread n'empêche pas la boucle de tourner.

## L'horloge de trame (`Gdk.FrameClock`)
Chaque fenêtre a une **horloge de trame** synchronisée avec le **frame callback** de Mutter (J1) : elle donne le rythme de l'écran (ex. 60 Hz → une trame tous les 16,6 ms). À chaque trame, **dans cet ordre** :

| Phase | Ce qui se passe |
|---|---|
| 1. **Events** | traitement des événements en attente (clics, touches) |
| 2. **Update** | animations, `add_tick_callback` |
| 3. **Layout** | mesure et allocation des widgets modifiés |
| 4. **Paint** | `snapshot` des widgets modifiés, rendu GSK |
| 5. **Resume events** | reprise des événements |
| → | `commit` Wayland ; attente du prochain frame callback |

Rien n'est dessiné **hors** de ce cycle. Appeler 100 fois `label.set_text()` dans une même fonction ne produit **qu'un seul** redessin : GTK note que le widget est « sale » (`queue_draw`, `queue_resize`) et ne repeint qu'à la prochaine trame.

## Animer proprement : le callback de trame
```python
class Balle(Gtk.DrawingArea):
    def __init__(self):
        super().__init__()
        self.set_content_width(300); self.set_content_height(200)
        self.set_draw_func(self.dessiner)
        self.x = 0.0
        self.derniere = None
        self.add_tick_callback(self.tic)           # appelé à CHAQUE trame

    def tic(self, widget, horloge):
        t = horloge.get_frame_time() / 1_000_000   # temps de la trame, en secondes
        if self.derniere is not None:
            dt = t - self.derniere
            self.x = (self.x + 120 * dt) % 300      # 120 px/s, quel que soit le rythme de l'écran
        self.derniere = t
        self.queue_draw()                            # « redessine-moi à cette trame »
        return GLib.SOURCE_CONTINUE

    def dessiner(self, zone, cr, largeur, hauteur, donnees):
        cr.set_source_rgb(1, 0.4, 0.2)
        cr.arc(self.x, hauteur / 2, 15, 0, 6.2832)
        cr.fill()
```
Mouvement basé sur le **temps écoulé** (`dt`), pas sur le nombre d'appels : l'animation a la même vitesse à 60 Hz et à 144 Hz.
Comparer avec `GLib.timeout_add(16, …)` : le minuteur **ne connaît pas** l'écran, il peut dessiner entre deux rafraîchissements (saccades) ; le callback de trame **est** l'écran.

## Le chemin d'un événement d'entrée dans GTK
```
Mutter ─► wl_pointer.button ─► GDK (événement) ─► GTK : quel widget est sous le pointeur ?
GTK : 3 phases de propagation
   1. CAPTURE  : de la fenêtre vers le widget cible (les parents peuvent intercepter)
   2. CIBLE    : le widget ciblé
   3. BULLE    : du widget cible vers la fenêtre
```
```python
clic = Gtk.GestureClick()
clic.connect("pressed", lambda g, n_press, x, y: print(f"clic {n_press}× en ({x:.0f}, {y:.0f})"))
widget.add_controller(clic)        # x, y : coordonnées locales au widget

touche = Gtk.EventControllerKey()
def clavier(ctrl, keyval, keycode, etat):
    print(Gdk.keyval_name(keyval))
    return False                    # False : laisser propager ; True : événement consommé
touche.connect("key-pressed", clavier)
fenetre.add_controller(touche)
```
Dans GTK4, on n'écoute plus des « signaux d'événement » sur le widget lui-même, mais on lui **ajoute des contrôleurs** (gestes, clavier, défilement, glisser-déposer).

## Parallèle avec la partie JavaScript
| Notion | GNOME Shell (JS) | GTK (Python) |
|---|---|---|
| Boucle | GLib dans gnome-shell | GLib dans votre processus |
| Rythme d'affichage | frame clock de Mutter | `Gdk.FrameClock` (frame callback Wayland) |
| Minuteur | `GLib.timeout_add` | `GLib.timeout_add` |
| Événement → fonction | `actor.connect('button-press-event')` | `Gtk.GestureClick` / `connect('clicked')` |
| Rafraîchir | `queue_redraw()` | `queue_draw()` |

## À retenir
Une boucle, un fil, rythme imposé par l'écran. Ne jamais bloquer ; threads pour le long, `GLib.idle_add` pour revenir. Animer avec **le temps de la trame**, pas avec des `sleep`.

## Exercices
1. Montre qu'un `time.sleep(3)` dans un clic gèle la fenêtre, puis corrige avec un thread.
2. Anime un carré avec `add_tick_callback` et affiche le nombre de trames par seconde.
3. Mets un contrôleur de clic sur un parent et un autre sur son enfant ; observe l'ordre selon la phase.
