# 17 — Bonnes pratiques, erreurs fréquentes et projet final

## Bonnes pratiques

### Applications (GTK 4 / libadwaita)
- **Une classe par écran ou par composant** : `Fenetre`, `LigneTache`, `PagePreferences` (composition, README 04).
- **Données dans des objets GObject** (`Gio.ListStore`), pas dans les widgets : la vue observe le modèle (README 06).
- **Ne bloque jamais** la boucle principale ; `_async/_finish` ou threads + `GLib.idle_add` (README 10).
- **Actions** (`win.xxx`, `app.xxx`) pour les commandes ; un raccourci, un menu et un bouton partagent la même action.
- **Classes de style et couleurs nommées** avant CSS maison ; jamais de couleur en dur (README 09).
- Suivre la **HIG** : `HeaderBar`, menu principal, icônes symboliques, adaptatif.
- Ne **stocke pas** de chemins en dur ; utilise `GLib.get_user_*_dir()` et `Gtk.FileDialog` (portails).
- Délier les signaux et liaisons des objets de longue durée.
- Valider les entrées ; gérer `GLib.Error`.

### Extensions
- **`enable()` crée, `disable()` détruit** ; vérifie par des cycles activation/désactivation.
- Préfixer classes CSS et identifiants ; ne pas modifier les éléments privés du Shell.
- Peu de code, aucun traitement lourd dans le Shell.
- Tester sur **chaque version** de `shell-version`.
- Lire le guide de portage à chaque nouvelle version de GNOME.

## Erreurs fréquentes

| Erreur | Symptôme | Correction |
|---|---|---|
| Suivre un tutoriel GTK 3 | `AttributeError: 'Box' has no attribute 'pack_start'` | `append` ; chercher « GTK 4 » |
| Pas de `gi.require_version` | avertissement, mauvaise version chargée | l'appeler **avant** l'import |
| `set_child` sur `Adw.ApplicationWindow` | rien ne s'affiche / erreur | `set_content` |
| Gestionnaire qui dure | fenêtre gelée | asynchrone / thread |
| Toucher un widget depuis un thread | plantage aléatoire | `GLib.idle_add` |
| `GLib.idle_add` sans retourner de valeur | fonction rappelée indéfiniment | `return GLib.SOURCE_REMOVE` |
| `lambda` dans une boucle | tous les boutons font la même chose | `functools.partial` |
| Oublier `bind`/`unbind` dans une `ListView` | données croisées entre lignes | délier dans `unbind` |
| `Template.Child` sans `id` identique | `AttributeError` / `None` | mêmes noms que le `.ui` |
| `__gtype_name__` absent ou différent du template | erreur au chargement | même nom que `class=` |
| Nom `.desktop` ≠ `application_id` | pas d'icône, notifications absentes | aligner les deux |
| Couleur `#fff` en dur | illisible en mode sombre | couleurs nommées |
| Extension sans version dans `shell-version` | « Out of date », non chargée | ajouter la version testée |
| `async disable()` | erreur depuis GNOME 51 | `disable()` synchrone |
| Minuterie non supprimée | tâche zombie après désactivation | `GLib.Source.remove` dans `disable()` |
| Importer `Gtk` dans `extension.js` | l'extension ne se charge pas | utiliser `St`/`Clutter` ; GTK seulement dans `prefs.js` |
| Importer `St`/`Main` dans `prefs.js` | échec des préférences | non disponible hors du Shell |
| Tutoriel d'avant GNOME 45 (`imports.gi`, `ExtensionUtils`) | extension qui ne charge plus | passer aux modules ES |

## Aide-mémoire PyGObject
```python
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk, Gio, GLib, GObject

class Fenetre(Adw.ApplicationWindow):
    def __init__(self, **kw): super().__init__(**kw); self.set_content(...)
class App(Adw.Application):
    def __init__(self): super().__init__(application_id="org.exemple.App")
    def do_activate(self): (self.props.active_window or Fenetre(application=self)).present()

obj.connect("signal", rappel)                 # signaux
obj.bind_property("a", cible, "b", GObject.BindingFlags.SYNC_CREATE)
action = Gio.SimpleAction.new("nom", None); self.add_action(action)
GLib.idle_add(f); GLib.timeout_add_seconds(1, f)
Gio.Settings.new("org.exemple.App").bind("cle", widget, "prop", Gio.SettingsBindFlags.DEFAULT)
```

## Aide-mémoire extension
```js
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
export default class MonExt extends Extension {
    enable()  { /* créer et connecter */ }
    disable() { /* détruire et déconnecter, synchrone */ }
}
```
`metadata.json` : `uuid`, `name`, `description`, `shell-version`. `gnome-extensions pack | install | enable | info | prefs`. Session de test : `dbus-run-session gnome-shell --devkit --wayland`. Inspecteur : `Alt+F2` → `lg`.

## Projet final : une liste de tâches (application) + son indicateur (extension)
Les deux parties partagent un fichier JSON : l'**application** (Python, libadwaita) le gère, l'**extension** (JavaScript) affiche dans la barre le nombre de tâches restantes et se met à jour dès que le fichier change.

Chemin partagé : `~/.local/share/tachesgnome/taches.json` (lancer l'application **hors Flatpak** pour que l'extension voie le même fichier).

### Partie 1 — L'application (`taches.py`)
```python
#!/usr/bin/env python3
import json
import sys
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, GObject, Gtk

FICHIER = Path(GLib.get_user_data_dir()) / "tachesgnome" / "taches.json"


class Tache(GObject.Object):
    """Modèle : une tâche (propriétés observables)."""
    __gtype_name__ = "Tache"
    titre = GObject.Property(type=str, default="")
    faite = GObject.Property(type=bool, default=False)

    def __init__(self, titre, faite=False):
        super().__init__(titre=titre, faite=faite)


class LigneTache(Gtk.Box):
    """Vue : une ligne ; elle suit l'objet Tache lié."""
    def __init__(self):
        super().__init__(spacing=12, margin_top=8, margin_bottom=8,
                         margin_start=12, margin_end=12)
        self.case = Gtk.CheckButton()
        self.label = Gtk.Label(xalign=0, hexpand=True)
        self.append(self.case)
        self.append(self.label)
        self._liaisons = []

    def lier(self, tache):
        f = GObject.BindingFlags.SYNC_CREATE
        self._liaisons = [
            tache.bind_property("titre", self.label, "label", f),
            tache.bind_property("faite", self.case, "active",
                                f | GObject.BindingFlags.BIDIRECTIONAL),
        ]

    def delier(self):
        for liaison in self._liaisons:
            liaison.unbind()
        self._liaisons = []


class Fenetre(Adw.ApplicationWindow):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title("Tâches")
        self.set_default_size(420, 560)

        # --- modèle ---
        self.taches = Gio.ListStore(item_type=Tache)
        self.charger()
        self.taches.connect("items-changed", lambda *_: self.sauver())

        # --- vue de liste ---
        usine = Gtk.SignalListItemFactory()
        usine.connect("setup", lambda u, ligne: ligne.set_child(LigneTache()))
        usine.connect("bind", lambda u, ligne: ligne.get_child().lier(ligne.get_item()))
        usine.connect("unbind", lambda u, ligne: ligne.get_child().delier())
        vue = Gtk.ListView(model=Gtk.NoSelection(model=self.taches), factory=usine)
        vue.add_css_class("card")

        # --- saisie ---
        self.saisie = Adw.EntryRow(title="Nouvelle tâche")
        self.saisie.connect("entry-activated", self.on_ajouter)
        zone_saisie = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE,
                                  css_classes=["boxed-list"])
        zone_saisie.append(self.saisie)

        # --- assemblage ---
        contenu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12,
                          margin_top=12, margin_bottom=12, margin_start=12, margin_end=12)
        contenu.append(zone_saisie)
        contenu.append(Gtk.ScrolledWindow(child=vue, vexpand=True))

        self.toasts = Adw.ToastOverlay(child=contenu)

        nettoyer = Gtk.Button(icon_name="edit-clear-all-symbolic",
                              tooltip_text="Supprimer les tâches terminées")
        nettoyer.connect("clicked", self.on_nettoyer)
        entete = Adw.HeaderBar()
        entete.pack_end(nettoyer)

        racine = Adw.ToolbarView(content=self.toasts)
        racine.add_top_bar(entete)
        self.set_content(racine)

    # --- comportement ---
    def ajouter(self, tache):
        tache.connect("notify::faite", lambda *_: self.sauver())
        self.taches.append(tache)

    def on_ajouter(self, rangee):
        titre = rangee.get_text().strip()
        if titre:
            self.ajouter(Tache(titre))
            rangee.set_text("")

    def on_nettoyer(self, bouton):
        supprimees = 0
        for i in reversed(range(self.taches.get_n_items())):   # à l'envers : indices stables
            if self.taches.get_item(i).faite:
                self.taches.remove(i)
                supprimees += 1
        self.toasts.add_toast(Adw.Toast.new(f"{supprimees} tâche(s) supprimée(s)"))

    # --- persistance ---
    def charger(self):
        try:
            donnees = json.loads(FICHIER.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            donnees = []
        for d in donnees:
            self.ajouter(Tache(d["titre"], d.get("faite", False)))

    def sauver(self):
        FICHIER.parent.mkdir(parents=True, exist_ok=True)
        donnees = [{"titre": t.titre, "faite": t.faite} for t in self.taches]
        FICHIER.write_text(json.dumps(donnees, ensure_ascii=False, indent=2),
                           encoding="utf-8")


class Application(Adw.Application):
    def __init__(self):
        super().__init__(application_id="org.exemple.TachesGnome")

    def do_activate(self):
        (self.props.active_window or Fenetre(application=self)).present()


if __name__ == "__main__":
    sys.exit(Application().run(sys.argv))
```
Ce que ce code met en œuvre : **modèle** `GObject` (02), `Gio.ListStore` + `ListView` + fabrique avec `bind/unbind` (06), `Adw.*` (07), `Adw.Toast` (07), classes de style (09), persistance simple (11). Les **signaux** font le lien : changer `faite` sauvegarde, ajouter/retirer une tâche sauvegarde.

### Partie 2 — L'extension (`taches@exemple.org`)
`metadata.json` :
```json
{
  "uuid": "taches@exemple.org",
  "name": "Compteur de tâches",
  "description": "Affiche dans la barre le nombre de tâches restantes.",
  "shell-version": ["50", "51"]
}
```
`extension.js` :
```js
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import St from 'gi://St';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';

const FICHIER = GLib.build_filenamev(
    [GLib.get_user_data_dir(), 'tachesgnome', 'taches.json']);

const Compteur = GObject.registerClass(
class Compteur extends PanelMenu.Button {
    _init() {
        super._init(0.0, 'Compteur de tâches', true);      // true : pas de menu

        this._label = new St.Label({
            text: '…',
            y_align: Clutter.ActorAlign.CENTER,
            style_class: 'taches-label',
        });
        this.add_child(this._label);

        this._annulation = new Gio.Cancellable();
        this._fichier = Gio.File.new_for_path(FICHIER);
        this._moniteur = this._fichier.monitor_file(Gio.FileMonitorFlags.NONE, null);
        this._idMoniteur = this._moniteur.connect('changed', () => this._lire());
        this._lire();
    }

    _lire() {
        this._fichier.load_contents_async(this._annulation, (fichier, resultat) => {
            try {
                const [, octets] = fichier.load_contents_finish(resultat);
                const taches = JSON.parse(new TextDecoder().decode(octets));
                const restantes = taches.filter(t => !t.faite).length;
                this._label.text = `${restantes} tâche${restantes > 1 ? 's' : ''}`;
            } catch (e) {
                if (e instanceof GLib.Error &&
                    e.matches(Gio.IOErrorEnum, Gio.IOErrorEnum.CANCELLED))
                    return;                                  // on a été détruit entre-temps
                this._label.text = '–';
            }
        });
    }

    destroy() {
        this._annulation?.cancel();
        this._annulation = null;
        if (this._moniteur) {
            this._moniteur.disconnect(this._idMoniteur);
            this._moniteur.cancel();
            this._moniteur = null;
        }
        super.destroy();
    }
});

export default class TachesExtension extends Extension {
    enable() {
        this._compteur = new Compteur();
        Main.panel.addToStatusArea(this.uuid, this._compteur);
    }

    disable() {
        this._compteur?.destroy();
        this._compteur = null;
    }
}
```
`stylesheet.css` :
```css
.taches-label {
    padding: 0 6px;
    font-weight: bold;
}
```
Points de la check-list du README 16 respectés : tout est créé dans `enable()`, tout est détruit dans `disable()` (moniteur, signal, opération asynchrone annulée), pas de `async disable()`, pas de GTK dans le Shell, journal minimal.

### Lancer
```bash
# Application
python3 taches.py

# Extension
mkdir -p ~/.local/share/gnome-shell/extensions/taches@exemple.org
cp metadata.json extension.js stylesheet.css ~/.local/share/gnome-shell/extensions/taches@exemple.org/
dbus-run-session gnome-shell --devkit --wayland        # GNOME 49+ : session de test
gnome-extensions enable taches@exemple.org              # dans la session de test
```
(Dans la session de test, lance aussi l'application, avec le même utilisateur, pour que le fichier JSON soit partagé.)

### Pistes d'extension (exercices)
1. Remplacer le fichier JSON par **GSettings** (clé de type `as` ou `a{sb}`) pour partager les données sans fichier.
2. Ajouter un **menu** à l'indicateur avec les 5 premières tâches et une case à cocher dans `PopupMenu`.
3. Ajouter une `prefs.js` : choix du texte (« tâches » / « todo ») et de la position dans la barre.
4. Ajouter dans l'application une **action** `app.nouvelle-tache` + le raccourci `Ctrl+N`.
5. Remplacer la `Gtk.ListView` par une **`Gtk.ColumnView`** avec tri par état.
6. Emballer l'application en **Flatpak** avec `--filesystem=xdg-data/tachesgnome` et discuter les limites de partage avec l'extension.
7. Réécrire l'application en **GJS** (README 13).
8. Ajouter un **Toast** « Annuler » après la suppression des tâches terminées.
9. Rédiger le portage de l'extension vers la prochaine version de GNOME en suivant les guides de `gjs.guide`.

## À retenir
GTK 4 + libadwaita pour les applications, GJS + St pour les extensions. Les deux se parlent par des **fichiers**, des **GSettings** ou **D-Bus**. Modèle observable, vue qui suit, nettoyage rigoureux, tests sur chaque version : c'est de la POO appliquée à un bureau.
