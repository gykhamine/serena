# 00 — Interfaces graphiques GNOME : GTK, PyGObject et extensions JavaScript

Suite du cours de POO. Langage principal : **Python** avec **PyGObject** (applications GTK 4). Langage d'appui : **JavaScript** avec **GJS**, d'une part pour écrire des applications, d'autre part pour écrire des **extensions GNOME Shell**.

> Ce cours suppose les README de POO : classes, héritage, méthodes spéciales, composition. Un widget est un objet ; une fenêtre est une classe qui hérite de `Gtk.ApplicationWindow` ; un signal est un patron *Observer*.

## L'idée
Le bureau GNOME est lui-même construit avec ces technologies. Deux mondes distincts, à ne pas confondre :

| | **Application** | **Extension GNOME Shell** |
|---|---|---|
| Rôle | Programme avec sa propre fenêtre | Modifie le bureau (barre du haut, aperçu, menus) |
| Processus | Le sien | **Celui de GNOME Shell** (une erreur peut le perturber) |
| Boîte à outils | **GTK 4** + **libadwaita** | **St** + **Clutter** (pas GTK) |
| Langage | Python, JavaScript, Rust, C… | **JavaScript (GJS)** uniquement |
| Exemple | Fichiers, Calculatrice | Indicateur dans la barre, Quick Settings |
| Préférences | dans l'app | `prefs.js` : **GTK 4 + libadwaita**, processus séparé |

## La pile technologique
```
 Applications (Python/PyGObject, JS/GJS)        Extensions (JS/GJS)
 ─────────────────────────────────────────      ─────────────────────
 libadwaita (Adw) : widgets adaptatifs          St (widgets du Shell)
 GTK 4 : widgets, événements, rendu             Clutter / Mutter
                                                GNOME Shell
 ───────────────────────────────────────────────────────────────────
 GObject Introspection  (le pont : module `gi` en Python, `gi://` en JS)
 GLib · GObject · Gio · Pango · Cairo · GdkPixbuf …   (écrits en C)
```
- **GLib / GObject / Gio** : boucle principale, système d'objets (classes, propriétés, signaux), fichiers, D-Bus, réglages.
- **GObject Introspection (GI)** : décrit les bibliothèques C pour que Python et JS les utilisent. C'est pourquoi la doc de référence est celle de l'API C, avec la traduction mentale vers ton langage.
- **PyGObject** : liaison Python (`from gi.repository import Gtk`).
- **GJS** : moteur JavaScript de GNOME (SpiderMonkey, le moteur de Firefox) avec les mêmes liaisons.

## Versions (novembre 2026)
GNOME suit un cycle de **six mois** : GNOME 51 est sorti en septembre 2026, GNOME 52 est prévu en mars 2027. Toutes les distributions n'ont pas la même version (une LTS peut rester sur la précédente) : **vérifie toujours** ce que tu as.

```bash
gnome-shell --version
gjs --version
```
Règle : une extension déclare les versions de Shell qu'elle supporte ; une application déclare la version de GTK/libadwaita qu'elle exige (`gi.require_version`).

## Comparatif Python / JavaScript (GJS)

| Notion | Python (PyGObject) | JavaScript (GJS) |
|---|---|---|
| Import | `from gi.repository import Gtk` | `import Gtk from 'gi://Gtk?version=4.0'` |
| Version GTK | `gi.require_version("Gtk", "4.0")` | `?version=4.0` dans l'import |
| Classe GObject | `class A(Gtk.Window)` | `GObject.registerClass(class A extends Gtk.Window {})` |
| Constructeur | `__init__` + `super().__init__()` | `constructor` ou `_init` + `super` |
| Propriété | `GObject.Property` | `Properties: {...}` + `get`/`set` |
| Signal | `obj.connect("clicked", f)` | `obj.connect('clicked', f)` |
| Instance courante | `self` | `this` |
| Attente asynchrone | rappels `_async/_finish`, threads | `async/await` après `Gio._promisify` |
| Usage principal | applications | applications **et extensions Shell** |

## Plan des README
01 environnement et outils · 02 GObject et PyGObject · 03 première application GTK 4 · 04 widgets et mise en page · 05 signaux, actions, événements · 06 listes et modèles · 07 libadwaita · 08 Builder, templates, Blueprint · 09 CSS et thèmes · 10 asynchrone et threads · 11 Gio : fichiers, dialogues, réglages · 12 empaquetage (Meson, Flatpak) · 13 GJS : GTK en JavaScript · 14 extensions Shell : anatomie · 15 extensions : St, panneau, Quick Settings · 16 extensions : préférences, débogage, publication, portage · 17 bonnes pratiques et projet final

## Conseil de lecture
01 à 07 : le noyau pour Python. 13 est le pont vers JavaScript. 14 à 16 sont les extensions. 17 réunit une application et une extension.

## Références officielles
- GTK : `docs.gtk.org` · libadwaita : `gnome.pages.gitlab.gnome.org/libadwaita/doc`
- PyGObject : `pygobject.gnome.org` · API de toutes les bibliothèques : `gjs-docs.gnome.org`
- Guide GJS et extensions : `gjs.guide` · Charte de conception : *GNOME Human Interface Guidelines* (`developer.gnome.org/hig`)
