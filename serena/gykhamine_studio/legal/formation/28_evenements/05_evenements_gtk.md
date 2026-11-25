# 05 — Les événements GTK

## D'où vient un événement GTK
```
Mutter ─► message Wayland (wl_pointer, wl_keyboard…) ─► GDK : crée un Gdk.Event
GDK ─► GTK : quel widget est visé ? ─► propagation ─► CONTRÔLEURS ─► signal ─► votre fonction
```
Dans **GTK4**, on ne connecte plus de signaux d'événements sur le widget (`button-press-event` n'existe plus) : on lui **ajoute des contrôleurs** (*event controllers*), chacun spécialisé.

## Les contrôleurs
| Contrôleur | Événements | Signaux principaux |
|---|---|---|
| `Gtk.GestureClick` | clic, double clic | `pressed(n_press, x, y)`, `released` |
| `Gtk.GestureDrag` | glisser | `drag-begin`, `drag-update`, `drag-end` |
| `Gtk.GestureLongPress` | appui long | `pressed` |
| `Gtk.EventControllerMotion` | mouvement du pointeur | `enter`, `motion(x, y)`, `leave` |
| `Gtk.EventControllerKey` | clavier | `key-pressed(keyval, keycode, state)`, `key-released` |
| `Gtk.EventControllerScroll` | molette, défilement | `scroll(dx, dy)` |
| `Gtk.EventControllerFocus` | focus | `enter`, `leave` |
| `Gtk.DragSource` / `Gtk.DropTarget` | glisser-déposer | `prepare`, `drop` |
| `Gtk.ShortcutController` | raccourcis | actions déclenchées |

```python
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib

zone = Gtk.DrawingArea()

clic = Gtk.GestureClick()
clic.set_button(0)                                     # 0 = tous les boutons ; 1 gauche, 3 droit
clic.connect("pressed", lambda g, n, x, y: print(f"bouton {g.get_current_button()}, {n} clic(s), en ({x:.0f},{y:.0f})"))
zone.add_controller(clic)

mouvement = Gtk.EventControllerMotion()
mouvement.connect("motion", lambda c, x, y: print("pointeur", int(x), int(y)))
mouvement.connect("leave", lambda c: print("sorti"))
zone.add_controller(mouvement)

clavier = Gtk.EventControllerKey()
def touche(ctrl, keyval, keycode, etat):
    nom = Gdk.keyval_name(keyval)
    ctrl_enfonce = bool(etat & Gdk.ModifierType.CONTROL_MASK)
    print(nom, "avec Ctrl" if ctrl_enfonce else "")
    return nom == "Escape"                            # True : événement consommé
clavier.connect("key-pressed", touche)
zone.add_controller(clavier)
zone.set_focusable(True)                              # sans focus, le clavier va ailleurs
```
Les coordonnées (`x`, `y`) sont **locales au widget** (README « écran », P1).

## La propagation en trois phases
```
          ┌────── fenêtre ──────┐
CAPTURE ▼ │  ┌── boîte ──┐      │ ▲ BULLE
          │  │ [bouton]  │      │
          │  └───────────┘      │
          └─────────────────────┘
      1. capture : de la racine vers le widget ciblé
      2. cible   : le widget ciblé lui-même
      3. bulle   : du widget vers la racine
```
Chaque contrôleur choisit sa phase : `ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)` (avant les enfants), `TARGET`, `BUBBLE` (défaut), ou `NONE`.
Un gestionnaire qui renvoie `True` (clavier) ou un geste qui se **déclare réclamé** (`gesture.set_state(Gtk.EventSequenceState.CLAIMED)`) **arrête** la propagation.
Exemple : une fenêtre qui intercepte `Échap` **avant** que le champ de texte focalisé ne le voie → contrôleur en phase **CAPTURE** sur la fenêtre.

## Raccourcis clavier : les actions
La méthode recommandée n'est pas de lire les touches, mais de déclarer des **actions** (`Gio.Action`) auxquelles on associe des accélérateurs.
```python
from gi.repository import Gio

def quitter(action, parametre):
    app.quit()

action = Gio.SimpleAction.new("quitter", None)
action.connect("activate", quitter)
app.add_action(action)                                    # « app.quitter »
app.set_accels_for_action("app.quitter", ["<Control>q"])   # raccourci
```
La même action sert au **menu**, au **bouton** (`action-name="app.quitter"`) et au **clavier** : un seul point de vérité.

## Cycle de vie d'un widget : ses événements
| Signal | Quand |
|---|---|
| `realize` | les ressources graphiques existent (surface Wayland créée) |
| `map` | le widget est affiché |
| `unmap` | masqué |
| `unrealize` | ressources libérées |
| `destroy` | l'objet est détruit |
| `notify::visible`, `notify::sensitive` | changement d'état |
| `close-request` (fenêtre) | l'utilisateur ferme ; renvoyer `True` bloque |
| `notify::is-active` (fenêtre) | la fenêtre prend ou perd le focus |

```python
fenetre.connect("map", lambda w: print("affichée"))
fenetre.connect("notify::is-active", lambda w, p: print("active :", w.is_active()))
```

## L'horloge de trame est aussi un émetteur d'événements
```python
horloge = fenetre.get_frame_clock()
horloge.connect("update", lambda c: None)        # phase Update de chaque trame
zone.add_tick_callback(lambda w, c: GLib.SOURCE_CONTINUE)   # le plus simple pour animer
```
(Phases et rythme : cours « écran », P2.)

## Délais : « debounce » et glisser
Un champ de texte émet `changed` à **chaque frappe** (`Gtk.SearchEntry` fournit déjà un signal retardé, `search-changed`) : lancer une recherche à chacune est coûteux. On **retarde** :
```python
class Recherche(Gtk.Entry):
    def __init__(self):
        super().__init__()
        self._minuteur = 0
        self.connect("changed", self._modifie)           # émis à CHAQUE frappe

    def _modifie(self, entree):
        if self._minuteur:
            GLib.source_remove(self._minuteur)           # annuler l'attente précédente
        self._minuteur = GLib.timeout_add(300, self._lancer)

    def _lancer(self):
        self._minuteur = 0
        print("recherche :", self.get_text())
        return GLib.SOURCE_REMOVE
```
Technique générale : **chaque événement relance un minuteur** ; l'action n'a lieu que quand l'utilisateur s'arrête.

## Un événement qui ne marche pas : où chercher
1. Le widget **a-t-il le focus** (clavier) ? `set_focusable(True)` / `grab_focus()`.
2. Est-il **sensible** (`get_sensitive()`) et **visible** ?
3. Un **parent intercepte-t-il** en phase CAPTURE ?
4. Le gestionnaire **renvoie-t-il `True`** trop tôt ?
5. Le **contrôleur est-il ajouté** au bon widget ? (l'enfant n'est peut-être pas celui qui est ciblé)
6. Ajouter un `print` dans chaque contrôleur et chaque phase pour voir **où** l'événement s'arrête ; l'inspecteur (`GTK_DEBUG=interactive`) montre la hiérarchie des widgets et leurs propriétés (`sensitive`, `visible`, `can-focus`).

## À retenir
GTK4 = **contrôleurs** ajoutés aux widgets ; événements **capturés puis remontés** ; gestionnaires qui **consomment** ou **laissent passer** ; **actions** pour les commandes. Les coordonnées sont locales, le clavier suit le focus.

## Exercices
1. Détecte un clic droit sur une zone et affiche un menu contextuel (`Gtk.PopoverMenu`).
2. Intercepte `Échap` dans la fenêtre en phase CAPTURE, même quand un champ de texte a le focus.
3. Implémente un champ de recherche avec retard de 300 ms.
