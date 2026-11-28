# 07 — libadwaita : l'interface moderne de GNOME

## Pourquoi libadwaita ?
GTK fournit les widgets de base ; **libadwaita** (`Adw`) ajoute ceux des applications GNOME modernes : barres d'en-tête, pages de préférences, boîtes de dialogue, thème clair/sombre, adaptation aux petits écrans. Les applications GNOME suivent les *Human Interface Guidelines* (HIG). Si tu vises GNOME, utilise libadwaita par défaut.

```python
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk
```
`Adw.Application` initialise libadwaita et charge sa feuille de style automatiquement.

## Squelette
```python
import sys
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk


class Fenetre(Adw.ApplicationWindow):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title("Exemple")
        self.set_default_size(400, 500)

        vue = Adw.ToolbarView()                      # barre du haut + contenu
        vue.add_top_bar(Adw.HeaderBar())
        vue.set_content(Adw.StatusPage(
            title="Bonjour",
            description="Une application libadwaita",
            icon_name="emblem-ok-symbolic",
        ))
        self.set_content(vue)                        # Adw.ApplicationWindow : set_content


class Application(Adw.Application):
    def __init__(self):
        super().__init__(application_id="org.exemple.Adw")

    def do_activate(self):
        (self.props.active_window or Fenetre(application=self)).present()


sys.exit(Application().run(sys.argv))
```
Avec `Adw.ApplicationWindow`, on utilise **`set_content`** (et non `set_child`).

## Les widgets à connaître

| Widget | Usage |
|---|---|
| `Adw.ToolbarView` + `Adw.HeaderBar` | structure : barre d'outils(s) + contenu |
| `Adw.NavigationView` / `Adw.NavigationPage` | navigation en pile (liste → détail) avec bouton retour |
| `Adw.NavigationSplitView` | liste + détail adaptatif |
| `Adw.ViewStack` + `Adw.ViewSwitcher` | onglets principaux |
| `Adw.PreferencesPage` / `Group` | page de réglages |
| `Adw.ActionRow`, `SwitchRow`, `EntryRow`, `ComboRow`, `SpinRow` | lignes de liste/réglage |
| `Adw.ToastOverlay` + `Adw.Toast` | notification brève |
| `Adw.AlertDialog` | confirmation / message |
| `Adw.Dialog`, `Adw.AboutDialog` | dialogue, « À propos » |
| `Adw.StatusPage` | page vide / erreur / accueil |
| `Adw.Banner` | bandeau d'information |
| `Adw.Clamp` | limite la largeur du contenu |
| `Adw.StyleManager` | thème clair/sombre |

Certains widgets sont **récents** : `Adw.ToolbarView`, les lignes `SwitchRow`/`ComboRow`/`SpinRow` et `Adw.Breakpoint` arrivent avec libadwaita 1.4 ; `Adw.AlertDialog`, `Adw.Dialog`, `Adw.AboutDialog` avec 1.5. Si tu cibles d'anciennes versions, vérifie la doc.

## Une liste de réglages
```python
page = Adw.PreferencesPage()
groupe = Adw.PreferencesGroup(title="Apparence", description="Choisis le rendu")
page.add(groupe)

mode = Adw.SwitchRow(title="Mode compact", subtitle="Réduit les marges")
groupe.add(mode)

theme = Adw.ComboRow(title="Thème", model=Gtk.StringList.new(["Système", "Clair", "Sombre"]))
groupe.add(theme)

nom = Adw.EntryRow(title="Nom d'utilisateur")
groupe.add(nom)

mode.connect("notify::active", lambda r, _: print(r.get_active()))
theme.connect("notify::selected", lambda r, _: print(r.get_selected()))
```

## Notification brève (Toast)
```python
self.toasts = Adw.ToastOverlay()
self.toasts.set_child(contenu)
vue.set_content(self.toasts)

self.toasts.add_toast(Adw.Toast.new("Enregistré"))
```

## Boîte de dialogue de confirmation
```python
def confirmer(self, *_):
    dialogue = Adw.AlertDialog(heading="Supprimer ?", body="Cette action est définitive.")
    dialogue.add_response("annuler", "Annuler")
    dialogue.add_response("supprimer", "Supprimer")
    dialogue.set_response_appearance("supprimer", Adw.ResponseAppearance.DESTRUCTIVE)
    dialogue.set_default_response("annuler")
    dialogue.set_close_response("annuler")
    dialogue.connect("response", self.on_reponse)
    dialogue.present(self)                           # le parent : la fenêtre

def on_reponse(self, dialogue, reponse):
    if reponse == "supprimer":
        print("supprimé")
```

## Navigation en pile
```python
nav = Adw.NavigationView()

accueil = Adw.NavigationPage(title="Liste", child=vue_liste)       # vue_liste : un ToolbarView
nav.add(accueil)

def ouvrir_detail():
    detail = Adw.NavigationPage(title="Détail", child=vue_detail)
    nav.push(detail)                                                # bouton retour automatique
```

## Thème clair / sombre
```python
gestionnaire = Adw.StyleManager.get_default()
gestionnaire.set_color_scheme(Adw.ColorScheme.PREFER_DARK)   # DEFAULT, FORCE_LIGHT, FORCE_DARK…
```
Par défaut, l'application **suit le système**. Ne force pas un thème sans raison ; et n'écris pas de couleurs en dur : utilise les couleurs nommées de libadwaita (README 09).

## Adaptatif
Les applications GNOME fonctionnent sur grand écran **et** sur téléphone. Utilise `Adw.Clamp`, `Adw.NavigationSplitView` et les `Adw.Breakpoint` (changement de mise en page selon la largeur) au lieu de tailles fixes.

## Respecter la HIG
- une `HeaderBar` avec le titre et les actions principales ;
- les actions secondaires dans un **menu** (`open-menu-symbolic`) ;
- icônes **symboliques** (`*-symbolic`) dans l'interface ;
- bouton principal : classe `suggested-action` ; action dangereuse : `destructive-action` ;
- pas de menu « Fichier / Édition » classique.

## À retenir
`Adw.Application` + `Adw.ApplicationWindow` + `ToolbarView`/`HeaderBar`. Lignes (`Adw.*Row`) pour les réglages, `Toast` pour les messages brefs, `AlertDialog` pour confirmer, `NavigationView` pour naviguer. Suivre le thème système et la HIG.

## Exercices
1. Construis une page de préférences avec un `SwitchRow`, un `ComboRow` et un `EntryRow`.
2. Affiche un `Toast` « Enregistré » quand l'utilisateur modifie un réglage.
3. Ajoute un `AlertDialog` de confirmation avant de fermer l'application.
