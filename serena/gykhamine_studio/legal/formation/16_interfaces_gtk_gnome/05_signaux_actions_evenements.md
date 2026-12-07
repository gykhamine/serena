# 05 — Signaux, actions, raccourcis et événements

## Trois mécanismes
1. **Signaux** : un widget annonce « il s'est passé quelque chose » (`clicked`, `changed`).
2. **Actions** (`Gio.Action`) : des opérations **nommées** (`win.nouveau`, `app.quitter`), partagées entre menus, boutons et raccourcis.
3. **Contrôleurs d'événements** : clavier, souris, glisser-déposer (GTK 4).

## Signaux
```python
bouton.connect("clicked", self.on_clic)             # (bouton)
entree.connect("changed", self.on_change)           # (entree)
entree.connect("activate", self.on_valide)          # touche Entrée
interrupteur.connect("notify::active", self.on_bascule)   # (obj, pspec)
```
Rappels :
- le **premier paramètre** est l'émetteur ; `connect` renvoie un identifiant pour `disconnect` ;
- pour passer un argument en plus, utilise `functools.partial` ou un `lambda` :
```python
from functools import partial
for nom in ["A", "B"]:
    b = Gtk.Button(label=nom)
    b.connect("clicked", partial(self.choisir, nom))   # choisir(self, nom, bouton)
```
- attention au piège de la boucle avec `lambda` : `lambda b: f(nom)` capture la **variable**, pas sa valeur (voir `partial`).

## Actions : une logique, plusieurs façons de la déclencher
```python
from gi.repository import Gio, GLib

class Fenetre(Gtk.ApplicationWindow):
    def __init__(self, **kw):
        super().__init__(**kw)

        nouveau = Gio.SimpleAction.new("nouveau", None)       # sans paramètre
        nouveau.connect("activate", self.on_nouveau)
        self.add_action(nouveau)                               # nom complet : "win.nouveau"

    def on_nouveau(self, action, parametre):                   # (action, GLib.Variant ou None)
        print("nouveau document")
```
Raccourci clavier (au niveau de l'application) :
```python
app.set_accels_for_action("win.nouveau", ["<Ctrl>n"])
```
Un bouton peut déclencher la même action sans code supplémentaire :
```python
bouton = Gtk.Button(label="Nouveau", action_name="win.nouveau")
```

### Préfixes
- `app.` : actions de l'application (`app.quitter`, `app.a-propos`) ;
- `win.` : actions de la fenêtre active.

### Action avec paramètre
```python
action = Gio.SimpleAction.new("ouvrir-recent", GLib.VariantType.new("s"))
action.connect("activate", lambda a, p: print(p.get_string()))
```
Appel : `action_target=GLib.Variant.new_string("fichier.txt")` ou `"win.ouvrir-recent('fichier.txt')"` dans un modèle de menu.

### Action à état (bascule)
```python
sombre = Gio.SimpleAction.new_stateful("sombre", None, GLib.Variant.new_boolean(False))
sombre.connect("change-state", self.on_sombre)
self.add_action(sombre)

def on_sombre(self, action, valeur):
    action.set_state(valeur)                 # obligatoire : confirme le nouvel état
    print("sombre :", valeur.get_boolean())
```

## Menus : `Gio.Menu`
```python
menu = Gio.Menu()
menu.append("Nouveau", "win.nouveau")
menu.append("À propos", "app.a-propos")
menu.append("Quitter", "app.quitter")

bouton_menu = Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu)
```
Le menu est décrit de façon **déclarative** ; les actions font le travail. Pratique : le même modèle fonctionne dans un `Gtk.PopoverMenu` (clic droit).

## Contrôleurs d'événements (GTK 4)
```python
# Clic sur un widget quelconque
clic = Gtk.GestureClick()
clic.connect("pressed", lambda geste, n_press, x, y: print("clic", n_press, x, y))
widget.add_controller(clic)

# Clavier
touches = Gtk.EventControllerKey()
touches.connect("key-pressed", self.on_touche)    # (ctrl, keyval, keycode, state) → bool
self.add_controller(touches)

def on_touche(self, ctrl, keyval, keycode, etat):
    from gi.repository import Gdk
    if keyval == Gdk.KEY_Escape:
        self.close()
        return True            # événement consommé
    return False               # laisse continuer
```
Autres : `Gtk.GestureDrag`, `Gtk.GestureLongPress`, `Gtk.EventControllerMotion`, `Gtk.EventControllerScroll`, `Gtk.DropTarget` / `Gtk.DragSource`.

Retour des gestionnaires de touches : `True` = « j'ai traité, arrête la propagation » ; `False` = « continue ».

## Où mettre quoi ?
| Besoin | Choix |
|---|---|
| Réagir à un widget précis | signal (`connect`) |
| Commande accessible par menu, bouton **et** raccourci | action |
| Détail de souris/clavier | contrôleur |
| Réagir à un changement de valeur | `notify::prop` |

## À retenir
Signaux pour réagir, actions pour exposer des commandes (menus, raccourcis, boutons), contrôleurs pour les événements bas niveau. `app.` et `win.` désignent la portée.

## Exercices
1. Crée l'action `win.compter` qui incrémente un compteur ; relie-la à un bouton **et** au raccourci `Ctrl+K`.
2. Ajoute une action à état `win.majuscules` qui change l'affichage d'un `Gtk.Label`.
3. Ferme la fenêtre avec `Échap` à l'aide d'un `EventControllerKey`.
