# 03 — Première application GTK 4

## Le cycle de vie d'une application
`Gtk.Application` gère : identifiant unique, instance unique (via D-Bus), boucle principale, fermeture.

Signaux principaux (ordre) : `startup` (une fois) → `activate` (lancement normal) ou `open` (fichiers) → … → `shutdown`.

## Python
```python
#!/usr/bin/env python3
import sys
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk


class Fenetre(Gtk.ApplicationWindow):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title("Bonjour")
        self.set_default_size(360, 200)

        self.bouton = Gtk.Button(label="Clique-moi")
        self.bouton.connect("clicked", self.on_clic)
        self.set_child(self.bouton)            # une fenêtre n'a qu'UN enfant

    def on_clic(self, bouton):
        bouton.set_label("Merci !")


class Application(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.exemple.Bonjour")

    def do_activate(self):
        fenetre = self.props.active_window or Fenetre(application=self)
        fenetre.present()


if __name__ == "__main__":
    sys.exit(Application().run(sys.argv))
```
Points essentiels :
- **`application_id`** : nom DNS inversé (`org.exemple.Bonjour`). Il identifie l'appli (D-Bus, `.desktop`, Flatpak).
- `do_activate` peut être appelé **plusieurs fois** (deuxième lancement) : on réutilise la fenêtre existante.
- `present()` affiche et met au premier plan. Les widgets sont **visibles par défaut** en GTK 4 (plus de `show_all`).
- `run(sys.argv)` démarre la boucle et retourne le code de sortie.

## Même chose en JavaScript (GJS)
```js
// bonjour.js — lancer : gjs -m bonjour.js
import Gtk from 'gi://Gtk?version=4.0';
import {programInvocationName, programArgs} from 'system';

const app = new Gtk.Application({application_id: 'org.exemple.Bonjour'});

app.connect('activate', () => {
    const fenetre = new Gtk.ApplicationWindow({
        application: app, title: 'Bonjour',
        default_width: 360, default_height: 200,
    });
    const bouton = new Gtk.Button({label: 'Clique-moi'});
    bouton.connect('clicked', () => bouton.set_label('Merci !'));
    fenetre.set_child(bouton);
    fenetre.present();
});

app.run([programInvocationName, ...programArgs]);
```

## De GTK 3 à GTK 4 (les pièges des vieux tutoriels)

| GTK 3 (à éviter) | GTK 4 |
|---|---|
| `Gtk.main()` | `Gtk.Application.run()` |
| `fenetre.add(w)` | `fenetre.set_child(w)` |
| `box.pack_start(w, …)` | `box.append(w)` |
| `show_all()` | inutile ; `present()` pour la fenêtre |
| `Gtk.Container` | supprimé |
| `Gtk.FileChooserDialog` | `Gtk.FileDialog` |
| `Gtk.MessageDialog` | `Gtk.AlertDialog` ou `Adw.AlertDialog` |
| `Gtk.TreeView` + `ListStore` | `Gtk.ListView` / `Gtk.ColumnView` + `Gio.ListStore` |
| `Gtk.Menu` | `Gio.Menu` + `Gtk.PopoverMenu` |
| signaux `button-press-event` | contrôleurs : `Gtk.GestureClick` |
| `Gtk.StatusIcon` | supprimé |

Si un tutoriel utilise `Gtk.main()` ou `pack_start`, il parle de GTK 3 : ne le suis pas.

## Fermeture et `startup`
```python
class Application(Gtk.Application):
    def do_startup(self):
        Gtk.Application.do_startup(self)        # toujours appeler le parent
        quitter = Gio.SimpleAction.new("quitter", None)
        quitter.connect("activate", lambda *_: self.quit())
        self.add_action(quitter)
        self.set_accels_for_action("app.quitter", ["<Ctrl>q"])
```
(`from gi.repository import Gio` ; les actions sont détaillées au README 05.)

## Application sans classe ? À éviter
On peut écrire `app.connect("activate", fonction)` en JS ou Python, mais dès que l'état grossit, la **classe** (héritage de `Gtk.ApplicationWindow` / `Gtk.Application`) garde le code lisible : attributs d'instance, méthodes de gestionnaires, composition de widgets.

## À retenir
`Gtk.Application` + sous-classe de `Gtk.ApplicationWindow`. `application_id` en DNS inversé. `set_child`, `append`, `present`. Se méfier des exemples GTK 3.

## Exercices
1. Ajoute un `Gtk.Label` et un bouton dans un `Gtk.Box` vertical ; le bouton incrémente un compteur affiché.
2. Ajoute l'action `app.quitter` et le raccourci `Ctrl+Q`.
3. Réécris l'application en JavaScript (GJS) et compare avec Python.
