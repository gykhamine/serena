# Cours GTK 4, d'après l'implémentation de gscode

Cours en 16 leçons, construit sur le code réel du projet. Chaque leçon : la notion, un exemple tiré du projet, le fichier où le voir. Pour savoir ce que fait chaque fichier, voir `architecture/README.md`.

## Ce que le projet utilise

Relevé fait sur les 248 fichiers GTK (comptage des occurrences dans le code).

| Bibliothèque | Version | Modules qui la déclarent | Rôle dans le projet |
|---|---|---:|---|
| Gtk | 4.0 | 133 | Tous les widgets |
| Adw (libadwaita) | 1 | 70 | Fenêtre principale, barres d'en-tête, toasts, dialogues |
| GtkSource | 5 | 28 | Éditeurs de code colorés |
| WebKit (WebKitGTK) | version testée à l'exécution (plusieurs essayées) | 17 modules | Navigateur intégré, aperçus, IA web |
| GLib / Gio / Gdk / Pango | 2.0 / 4.0 | partout | Boucle principale, fichiers, écran, texte |
| Poppler | 0.18 | 1 | Lecture de PDF (`widgets/pdf_viewer.py`) |

Widgets les plus utilisés : `Gtk.Label` (1223), `Gtk.Box` (1198), `Gtk.Button` (1001), `add_css_class` (905), `GLib.idle_add` (784), `Gtk.Entry` (425), `Gtk.ScrolledWindow` (208), `threading.Thread` (198), `Gtk.Window` (157), `Gtk.FileDialog` (90), `Gtk.DropDown` (75).

---

## Leçon 1. PyGObject : importer GTK depuis Python

GTK est une bibliothèque C. Python l'atteint par PyGObject (`gi`). On déclare la version AVANT d'importer, sinon GTK choisit seul (et peut charger GTK 3).

```python
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, Gio, Gdk, Pango, GtkSource
```

- Chaque module du projet répète ce bloc (ex. `widgets/tab_button.py`, `widgets/activity_bar.py`).
- Les noms C deviennent des noms Python : `gtk_box_append()` devient `box.append()`, `GtkBox` devient `Gtk.Box`.
- Les propriétés GObject se passent en arguments nommés : `Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)`.

## Leçon 2. L'application : Adw.Application et le signal activate

Une application GTK est un objet `Gio.Application` (ici `Adw.Application`) qui gère l'identité, l'instance unique et le cycle de vie. On lui connecte `activate`, puis on appelle `run()`.

```python
# app/core.py
class GykhamineStudioApp(ServersMixin, ShellMixin, NetworkMixin, ProjectsMixin,
                         GyboardMixin, WorkspaceMixin, Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.connect("activate", self._on_activate)

# app/__main__.py
app = GykhamineStudioApp()
sys.exit(app.run(sys.argv))
```

À retenir :
- `application_id` (style `org.exemple.App`) identifie l'application sur le bus de session D-Bus. Une seconde exécution ne crée pas un second processus : elle réémet `activate` sur la première instance.
- Le projet protège donc `_on_activate` par `self._startup_done` : sans ce verrou, chaque réactivation rejouerait le démarrage complet (voir le commentaire dans `app/core.py`).
- On ne lance jamais une seconde `app.run()` dans le premier : un seul `run()` par processus.
- La classe applicative est découpée en mixins (`app/servers.py`, `shell.py`, `network.py`, `projects.py`, `gyboard.py`, `workspace.py`), pour tenir sous 1000 lignes par fichier sans changer son comportement.

## Leçon 3. Les fenêtres

| Classe | Usage dans le projet |
|---|---|
| `Adw.ApplicationWindow` | Fenêtre principale (`self.win` dans `app/core.py`), contenu posé avec `set_content()` |
| `Gtk.Window` | Presque tous les dialogues (157 usages), sous-classés |
| `Adw.Dialog` | Dialogues libadwaita, 26 usages |
| `Gtk.AlertDialog` | Confirmations oui/non (`config.py`, `widgets/control_panel/plugins.py`) |

Fenêtre principale :

```python
self.win = Adw.ApplicationWindow(application=app)
self.win.set_default_size(1440, 860)
self.toast_overlay = Adw.ToastOverlay()
self.toast_overlay.set_child(main_box)
self.win.set_content(self.toast_overlay)
self.win.present()
```

Dialogue maison, patron répété partout (`widgets/language_dialog.py`) :

```python
class LanguageDialog(Gtk.Window):
    def __init__(self, parent, config):
        super().__init__()
        self.set_default_size(420, 260)
        if parent:
            self.set_transient_for(parent)   # reste devant sa fenêtre parente
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        set_margins(root, 16)
        self.set_child(root)
```

Points GTK 4 à connaître :
- Une fenêtre n'a qu'un enfant : `set_child()`. Pour plusieurs widgets, on pose une `Gtk.Box`.
- On affiche avec `present()`. Il n'y a plus de `show_all()` : les widgets sont visibles par défaut.
- Fermer (`close()`) détruit la fenêtre. Le projet a donc un « Réduire » qui fait seulement `set_visible(False)` et garde la fenêtre vivante, pour ne pas casser les tâches de fond (`dialog_manager.py`).
- Le signal `close-request` permet d'intercepter la fermeture, par exemple pour demander « perdre les modifications ? » (`config.py`, qui réémet `close-request` avant de détruire la fenêtre).
- `Adw.ToastOverlay` + `Adw.Toast(title=..., timeout=3)` affichent un message éphémère (`app/workspace.py`).

## Leçon 4. Mise en page : Box, Grid, marges, expansion

GTK 4 n'a plus de coordonnées absolues : tout est conteneur + règles de taille.

```python
box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
box.append(Gtk.Image.new_from_icon_name(icon_name))
box.append(Gtk.Label(label=label))
```

| Notion | Méthode | Effet |
|---|---|---|
| Orientation et espacement | `Gtk.Box(orientation=..., spacing=...)` | Empile les enfants |
| Ajout d'enfant | `append()`, `prepend()`, `remove()` | Remplace `pack_start`/`pack_end` de GTK 3 |
| Remplissage | `set_hexpand(True)`, `set_vexpand(True)` | L'enfant prend l'espace libre (636 appels dans le projet) |
| Marges | `set_margin_top/bottom/start/end` | Le projet les regroupe dans `config.set_margins(widget, val)` |
| Taille minimale | `set_size_request(48, -1)` | -1 = non imposé (barre d'activité : 48 px) |
| Débordement | `set_overflow(Gtk.Overflow.HIDDEN)` | Coupe ce qui dépasse (`ActivityBar`, `ResponsiveRoot`) |
| Grille | `Gtk.Grid` | Lignes et colonnes (37 usages) |
| Texte long | `set_ellipsize(Pango.EllipsizeMode.END)`, `set_max_width_chars()` | Évite d'élargir un onglet (`widgets/tab_button.py`) |
| Défilement | `Gtk.ScrolledWindow` | Obligatoire autour de tout contenu pouvant dépasser |

`start` / `end` remplacent `left` / `right` : ils s'inversent automatiquement en langue droite-à-gauche.

## Leçon 5. Les conteneurs de navigation

| Widget | Principe | Où |
|---|---|---|
| `Gtk.Stack` | Une seule page visible, choisie par nom | `app/core.py` (`self._main_stack`) |
| `Gtk.Notebook` | Onglets classiques | `widgets/control_panel/panel.py` (42 usages) |
| `Gtk.Paned` | Deux zones séparées par une poignée | `app/core.py` : `main_paned`, `content_paned`, `outer_paned` |
| `Gtk.Revealer` | Affiche/masque avec animation | 20 usages |
| `Gtk.Expander` | Section repliable | 11 usages |

Le `Gtk.Stack` est la colonne vertébrale de l'interface : éditeur, navigateur, réglages, panneau de contrôle et dialogues sont des pages nommées.

```python
self._main_stack.add_named(self.embedded_browser, "browser")
self._main_stack.add_named(self.ctrl_container, "controlpanel")

def _stack_show(self, name):                       # app/shell.py
    self._main_stack.set_visible_child_full(name, Gtk.StackTransitionType.CROSSFADE)

cur = self._main_stack.get_visible_child_name()    # lire l'état réel
```

Règle apprise sur le projet : décider d'une bascule d'après `get_visible_child_name()`, jamais d'après un drapeau recopié (il se périme).

Onglets d'un `Gtk.Notebook` : le titre est un widget. Le projet impose une icône + un texte :

```python
notebook.append_page(page, tab_label_box("folder-symbolic", "Fichiers"))   # ui_icons.py
```

Piège : `remove_page(-1)` retire le dernier onglet. Tester `page_num >= 0` avant.

`Gtk.Paned` : un enfant dont le minimum dépasse l'espace alloué déborde sur le voisin. Le projet l'enferme dans `RigidPane` (`widgets/responsive.py`), qui annonce un minimum de 0 et coupe le surplus.

## Leçon 6. Signaux, propriétés et contrôleurs

GTK est événementiel : on branche une fonction sur un signal avec `connect()`.

| Signal | Occurrences | Exemple d'usage |
|---|---:|---|
| `"clicked"` (Button) | 979 | Presque chaque bouton |
| `"changed"` (Entry, Buffer) | 165 | Saisie qui évolue |
| `"toggled"` (CheckButton) | 57 | Cases à cocher |
| `"notify::selected"` (DropDown) | 48 | Choix dans une liste déroulante |
| `"key-pressed"` (EventControllerKey) | 18 | Touches dans un champ |
| `"row-activated"` / `"row-selected"` | 7 / 4 | Lignes de `Gtk.ListBox` |
| `"close-request"` | 8 | Fermeture de fenêtre |

Le signal `notify::<propriété>` se déclenche quand une propriété change :

```python
dropdown.connect("notify::selected",
                 lambda w, _p, r=row: self._set(r, "access", _ACCESS[w.get_selected()]))
```

Le `r=row` fige la valeur de la boucle. Sans cela, toutes les lambdas verraient la dernière `row` (piège classique de Python, très présent dans ce code).

Contrôleurs d'événements (GTK 4 remplace les signaux d'événements bruts) :

```python
gesture = Gtk.GestureClick.new()
gesture.connect("pressed", lambda *_: on_activate(file_path))
self.add_controller(gesture)                     # widgets/tab_button.py

key_ctrl = Gtk.EventControllerKey()
key_ctrl.connect("key-pressed", self._on_cmd_entry_key_pressed)
self.cmd_entry.add_controller(key_ctrl)          # widgets/terminal_panel.py
```

Raccourcis clavier globaux, déclarés sur la fenêtre (`app/shell.py::_setup_keyboard_shortcuts`) :

```python
trigger = Gtk.ShortcutTrigger.parse_string("<Control>s")
action  = Gtk.CallbackAction.new(lambda *_: self.editor_view._save_file())
self.win.add_shortcut(Gtk.Shortcut.new(trigger, action))
```

Un callback de signal reçoit toujours l'émetteur en premier argument ; d'où les `lambda _b:` et `lambda *_:`.

## Leçon 7. Listes et sélection

| Widget | Usage | Exemple |
|---|---|---|
| `Gtk.ListBox` + `Gtk.ListBoxRow` | Liste simple de lignes-widgets (61 usages) | `widgets/control_panel/search.py` |
| `Gtk.DropDown` | Liste déroulante, `new_from_strings([...])` | `widgets/crypto_dialog.py` |
| `Gtk.CheckButton`, `Gtk.Switch` | Cases et interrupteurs | partout |
| `Gtk.FlowBox` | Cartes qui passent à la ligne | 16 usages |
| `Gtk.TreeView` | Arbre/tableau à l'ancienne (24 usages) | `widgets/deeper.py` |
| `Gtk.ListView` | Modèle moderne (1 usage) | à envisager pour les très longues listes |

```python
dropdown = Gtk.DropDown.new_from_strings(_ACCESS)
dropdown.set_selected(_ACCESS.index(row.access))
self.search_results_listbox.connect("row-activated", self._on_search_result_activated)
```

`Gtk.ComboBoxText` (20 usages) est l'ancien équivalent du `DropDown`, déprécié en GTK 4.

## Leçon 8. Fichiers, confirmations, messages

`Gtk.FileDialog` (90 usages) remplace `FileChooserDialog`. Il est asynchrone : on ne bloque jamais la boucle, on fournit un callback.

```python
dialog = Gtk.FileDialog(initial_name=name)
dialog.set_initial_folder(Gio.File.new_for_path(str(dest_dir)))

def _on_chosen(dlg, result):
    try:
        gfile = dlg.save_finish(result)     # lève une exception si annulé
    except Exception:
        gfile = None
# dialog.save(parent_window, None, _on_chosen)       # widgets/embedded_browser_downloads.py
```

Le patron est toujours « appel + `*_finish` dans le callback ». On parle en `Gio.File` (`get_path()`).

Confirmation (`config.py`) :

```python
dlg = Gtk.AlertDialog(message=..., detail="...")
dlg.set_buttons(["Annuler", "Fermer sans enregistrer"])
dlg.set_cancel_button(0)
dlg.set_default_button(0)
dlg.choose(parent, None, _done)       # asynchrone, comme Gtk.FileDialog
```

Message non bloquant : `Adw.Toast`. Menus contextuels : `Gtk.Popover` dans un `Gtk.MenuButton` (leçon 14).

## Leçon 9. Style : CSS, classes et responsive

GTK se style en CSS, via un `CssProvider` attaché à l'écran.

```python
provider = Gtk.CssProvider()
provider.load_from_data(CSS.encode())
Gtk.StyleContext.add_provider_for_display(
    Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)   # app/core.py
```

- Le CSS de l'application est la chaîne `CSS` de `styles.py` (reset global `*`, interface carrée sans ombre, fond sombre).
- On applique un style en posant une classe : `widget.add_css_class("tab-button")`, retirée par `remove_css_class`. Sert aussi d'état : `active-tab`.
- Classes fournies par libadwaita : `flat`, `suggested-action`, `destructive-action`, `card`, `pill`, `osd`.
- Priorités : `STYLE_PROVIDER_PRIORITY_APPLICATION` passe après le thème ; `!important` n'est utilisé qu'en dernier recours.
- GTK n'a pas de media-queries. `ResponsiveRoot` (`widgets/responsive.py`) les remplace :

```python
class ResponsiveRoot(Gtk.Box):
    def do_size_allocate(self, width, height, baseline):
        Gtk.Box.do_size_allocate(self, width, height, baseline)
        bucket = (classify_width(width), height > width)   # mobile / tablet / desktop
        if bucket != self._last_bucket:
            self._last_bucket = bucket
            self.on_resize(width, height, *bucket)          # l'appli ajoute des classes CSS
```

Seuils : 640 px (mobile), 960 px (tablette). Le callback ajoute ou retire des classes (`compact-mode`, `portrait-mode`) et réorganise les panneaux.

## Leçon 10. Icônes et libellés

GTK affiche des icônes par nom, issues du thème (`document-open-symbolic`). Le suffixe `-symbolic` donne une icône monochrome qui suit la couleur du texte.

```python
Gtk.Button(icon_name="window-close-symbolic")
Gtk.Image.new_from_icon_name("folder-symbolic")
btn.set_tooltip_text("Texte au survol")
```

Le projet centralise tout dans `ui_icons.py` :
- `ACTION_ICONS` : catalogue `clé -> (nom d'icône, infobulle)`.
- `icon_button(key, label=None, suggested=False, destructive=False)` : bouton icône seule, ou icône + texte.
- `icon_toggle_button(key)` : version bascule.
- `tab_label_box(icon_name, text)` : titre d'onglet.

Piège connu : passer un nom GTK brut à `icon_button()` lève une `KeyError`. Un nom brut va dans `Gtk.Button(icon_name=...)`.

## Leçon 11. La boucle principale et les threads

GTK tourne sur UN thread, la boucle principale (GLib main loop). Elle n'est pas thread-safe : toucher un widget depuis un autre thread plante ou corrompt l'affichage. Une opération longue sur ce thread fige la fenêtre.

Patron du projet (`async_utils.py`) : calculer sur un thread, revenir sur le thread GTK par `GLib.idle_add`.

```python
def run_async(work, on_done=None, on_error=None, log=None):
    def _runner():
        try:
            result = work()                      # jamais de widget ici
        except Exception as exc:
            def _fail(exc=exc):                  # exc est supprimé à la sortie du except : le lier ici
                on_error(exc)
                return False
            GLib.idle_add(_fail)
            return
        def _ok():
            on_done(result)                      # ici on peut toucher les widgets
            return False                         # False = ne pas rappeler
        GLib.idle_add(_ok)
    threading.Thread(target=_runner, daemon=True).start()
```

- `GLib.idle_add(fn)` : exécute `fn` sur le thread GTK dès que possible (784 usages). Si `fn` renvoie `True`, elle est rappelée en boucle ; `False` ou `None` l'arrête.
- `GLib.timeout_add(ms, fn)` / `timeout_add_seconds(s, fn)` : tâche périodique (ex. sauvegarde du `.gyboard` toutes les 60 s).
- `run_async_with_progress` ajoute un `report(...)` qui remet chaque message de progression sur le thread GTK.
- Ne jamais relancer un résultat périmé : l'appelant garde la référence du thread et ignore un retour obsolète.

## Leçon 12. Widgets spécialisés

GtkSource (éditeur de code, 173 occurrences). `GtkSource.View` est un `Gtk.TextView` enrichi : coloration, numéros de ligne, annulation.

```python
self.hash_result_buf  = GtkSource.Buffer()                          # widgets/crypto_dialog.py
self.hash_result_view = GtkSource.View(buffer=self.hash_result_buf)

lang_mgr = GtkSource.LanguageManager.get_default()                  # parser.py
language = lang_mgr.get_language("python")
scheme   = GtkSource.StyleSchemeManager.get_default().get_scheme("Adwaita-dark")
```

Le projet cherche une langue parmi des alias et un schéma sombre parmi des candidats, car toutes les installations n'ont pas les mêmes (`pick_gtksource_dark_scheme`, `config.py`).

WebKit (navigateur intégré). `WebKit.WebView` est un widget comme un autre ; une `WebKit.NetworkSession` porte cookies, cache et proxy.

```python
# widgets/embedded_browser.py : session Tor partagée (proxy 127.0.0.1:9050)
session = _get_tor_session()
```

Pièges relevés : le signal `finished` d'un téléchargement WebKit arrive APRÈS `failed` (une seule fin gardée par un drapeau), et le proxy Tor refuse les adresses locales (exclure `127.0.0.1`).

Dessin libre. `Gtk.DrawingArea` + `set_draw_func(fn)` ; la fonction reçoit un contexte Cairo (`widgets/spectrogram_widget.py`). Le visualiseur de PDF (`widgets/pdf_viewer.py`) suit une autre voie : Poppler rend chaque page sur Cairo, GTK4 l'affiche, et si Poppler est absent l'appelant retombe sur « Ouvrir avec... ».

Terminal. `terminal_tty.py` ne dépend pas de VTE : un `Gtk.TextView` en lecture seule (`set_monospace(True)`) affiche la sortie d'un pseudo-terminal ouvert par `pty.fork()`.

## Leçon 13. Créer ses propres widgets

On hérite d'un widget existant et on assemble dans `__init__`.

```python
class TabButton(Gtk.Box):                       # widgets/tab_button.py
    def __init__(self, file_path, on_close, on_activate):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.add_css_class("tab-button")
        ...
    def set_active(self, active):
        (self.add_css_class if active else self.remove_css_class)("active-tab")
```

| Technique | Exemple | Quand |
|---|---|---|
| Hériter de `Gtk.Box` | `TabButton`, `ActivityBar`, `ResponsiveRoot` | Assembler des widgets existants |
| Hériter de `Gtk.Window` | tous les `*_dialog.py` | Un dialogue autonome |
| Surcharger une méthode virtuelle `do_*` | `do_size_allocate` dans `ResponsiveRoot` | Réagir à la mise en page (12 usages) |
| Hériter de `Gtk.Widget` | `RigidPane` | Contrôler soi-même taille et dessin |
| `GObject.Signal` | 3 usages | Émettre ses propres signaux |

Quand on surcharge `do_size_allocate`, on appelle toujours la méthode du parent d'abord (`Gtk.Box.do_size_allocate(self, ...)`).

Les callbacks sont passés au constructeur (`on_close`, `on_activate`) : le widget ignore tout de l'application, ce qui le rend réutilisable.

## Leçon 14. Pièges rencontrés dans ce projet

Chacun de ces cas est devenu une règle dans `obligation_pour_les_ia_avant_de_commencer.txt`.

| Piège | Symptôme | Parade |
|---|---|---|
| Popover à contenu variable | Carré vide | Envelopper dans une `Gtk.ScrolledWindow` avec `set_propagate_natural_width/height(True)` et des min/max de contenu |
| Signal `insert-text` sur un `Gtk.EntryBuffer` | `TypeError` | Utiliser `inserted-text` / `deleted-text`, émis après coup (`widgets/expression_builder.py`) |
| Variable locale lue dans une autre méthode | `NameError` au lancement | Partager via `self._x` posé dans `__init__` |
| `lambda` dans une boucle | Tous les boutons agissent sur le dernier élément | Figer la valeur : `lambda _b, u=url: ...` |
| Fermer un dialogue pendant une tâche de fond | Callback sur un widget détruit | Réduire (`set_visible(False)`) au lieu de fermer |
| Touche widgets depuis un thread | Plantage ou affichage corrompu | `GLib.idle_add` (leçon 11) |
| Bascule de vue sur un drapeau | État périmé, mauvaise vue affichée | Lire `get_visible_child_name()` |
| Contenu qui déborde d'un `Gtk.Paned` | Recouvre la barre voisine | `RigidPane` (minimum 0, clip) |
| Menu contextuel natif de `Gtk.Entry` mal aligné | Raccourci collé au libellé après un reset CSS `*` | Ne pas mettre `padding: 0` global sans règle de rattrapage (`styles.py`) |

Autres habitudes du projet : garder les fenêtres modales rares, ne jamais appeler `run()` sur un dialogue (GTK 4 n'a plus de dialogue bloquant), vérifier tout nom d'icône dans `ACTION_ICONS` avant de livrer.

## Leçon 15. Traduire l'interface (i18n)

Aucun texte n'est écrit en dur : les widgets appellent `t("clé")` et le texte vit dans un JSON par langue (`i18n_defaults/fr.json`, `en.json`).

```python
from ..i18n import t
btn.set_tooltip_text(t("widgets/tab_button.py:43:36"))
```

- La clé est `fichier:ligne:colonne` de l'endroit où le texte se trouvait à l'origine.
- Une clé absente retombe sur `fr.json`, puis sur la clé elle-même : jamais d'exception.
- Changer de langue reconstruit toute l'interface en place (`_rebuild_ui()` puis `_build_main_window()`), sans redémarrer le processus.
- Les outils d'extraction et de remplacement sont dans `patchs/` (`i18n_extract.py`, `i18n_patch.py`).

## Leçon 16. Structure type d'un écran GTK du projet

Squelette que suivent presque tous les fichiers de `widgets/` :

```python
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

from ..config import set_margins, enable_window_controls
from ..i18n import t

class MonDialog(Gtk.Window):
    def __init__(self, parent, config):
        super().__init__()
        self.set_default_size(420, 260)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("cle:0:0"))      # barre de titre Adw avec réduire/agrandir/fermer

        self.config = config
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        set_margins(root, 16)
        self.set_child(root)

        self.entry = Gtk.Entry()
        self.entry.connect("changed", self._on_changed)
        root.append(self.entry)

        btn = icon_button("save_to_file", suggested=True)
        btn.connect("clicked", self._on_save)
        root.append(btn)
```

Ordre à suivre : imports -> classe -> `__init__` (fenêtre, racine, widgets, signaux) -> méthodes `_on_*` -> travail long via `run_async`.

Correspondance avec le reste du projet :

| Besoin | Où regarder |
|---|---|
| Fenêtre principale, en-tête, barre de statut | `app/core.py`, `app/shell.py` |
| Dialogue simple | `widgets/language_dialog.py` |
| Barre latérale d'icônes | `widgets/activity_bar.py` |
| Éditeur de blocs avec GtkSource | `widgets/block_editor_view.py` |
| Navigateur WebKit | `widgets/embedded_browser.py` |
| Explorateur de fichiers | `widgets/file_panel/` |
| Constructeurs no-code (formulaires dynamiques) | `widgets/nocode/`, `widgets/*_builder_dialog.py` |
| Tâches de fond | `async_utils.py` |
| Styles | `styles.py` |
| Icônes | `ui_icons.py` |

## Aide-mémoire GTK 3 vers GTK 4

| GTK 3 | GTK 4 (utilisé ici) |
|---|---|
| `box.pack_start(w, ...)` | `box.append(w)` |
| `window.add(w)` | `window.set_child(w)` |
| `window.show_all()` | `window.present()` |
| `FileChooserDialog` + `run()` | `Gtk.FileDialog` + callback `*_finish` |
| `MessageDialog` | `Gtk.AlertDialog` / `Adw.Dialog` |
| Signaux `button-press-event` | `Gtk.GestureClick` + `add_controller` |
| `connect("key-press-event")` | `Gtk.EventControllerKey` |
| `Gtk.Menu` | `Gtk.Popover` / `Gio.Menu` |
| `StyleContext.add_provider_for_screen` | `add_provider_for_display` |
| `Gtk.ComboBoxText` | `Gtk.DropDown` |
| `set_border_width` | marges (`set_margin_*`) |
