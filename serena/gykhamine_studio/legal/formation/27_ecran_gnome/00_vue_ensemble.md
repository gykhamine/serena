# 00 — Comment fonctionne l'écran : du pixel au widget

Ce cours complète le cours GTK : il explique **ce que vous manipulez** quand vous écrivez `Gtk.Button()`. Deux parties de 7 pages :
- **Partie JavaScript** : comment **GNOME Shell** (le bureau lui-même, écrit en JavaScript) utilise Linux pour afficher.
- **Partie Python** : comment **GTK4**, utilisé depuis Python, construit une fenêtre, de l'arbre de widgets jusqu'aux pixels.

## La pile complète
```
 Votre application (Python + GTK4)          Le bureau (GNOME Shell, JavaScript)
 ────────────────────────────────────────────────────────────────────────────
 Widget  (Gtk.Button, Gtk.Label…)            Acteur (St.Button, Clutter.Actor…)
   │  mesure, positionne                       │  même principe
 Nœuds de rendu (GSK)  ──── dessin ────►  tampon de pixels (GPU ou mémoire)
   │                                           │
 Surface Wayland  ──── protocole Wayland ──►  Mutter (compositeur)
                                               │  assemble toutes les fenêtres
 ─────────────────────────────────────────────┼──────────────────────────────
 Noyau Linux : DRM/KMS (affichage), GPU, evdev (entrées)
 Matériel    : carte graphique, écran, souris, clavier
```

## Les cinq idées à retenir
1. **Un écran est une grille de pixels** que le matériel relit en continu (60 fois par seconde ou plus) depuis un **tampon mémoire** (*framebuffer*).
2. **Le noyau** (DRM/KMS) est le seul à pouvoir pointer l'écran vers un tampon. Aucune application ne touche le matériel.
3. **Le compositeur** (Mutter, dans GNOME) est le processus qui détient l'écran, reçoit les images de toutes les applications et les **assemble**.
4. **Chaque application** dessine **sa propre fenêtre** dans un tampon et le donne au compositeur (protocole **Wayland**).
5. **Un widget** n'est pas un objet de l'écran : c'est un objet **logique** (taille, position, état) qui sait se **dessiner** dans ce tampon.

## Qui est qui dans GNOME
| Rôle | Composant | Langage principal |
|---|---|---|
| Affichage, entrées | noyau Linux (DRM/KMS, evdev) | C |
| Accès aux entrées | libinput | C |
| Compositeur + gestionnaire de fenêtres | **Mutter** | C |
| Le bureau (barre du haut, aperçu, notifications) | **GNOME Shell** | **JavaScript** (GJS) sur Mutter |
| Boîte à outils du bureau | **St** (au-dessus de Clutter) | C, utilisé en JavaScript |
| Boîte à outils des applications | **GTK4** | C, utilisé en Python/JS/… |
| Liaison des langages | GObject Introspection (PyGObject, GJS) | — |

## Pourquoi GNOME Shell est en JavaScript et vos applications en Python ?
Les deux utilisent **les mêmes bibliothèques en C** (GLib, GObject, Pango, Cairo). **GObject Introspection** décrit ces bibliothèques de façon que **n'importe quel langage** les appelle. GJS fait cela pour JavaScript, **PyGObject** pour Python. Ce que vous apprenez de l'un se transpose donc à l'autre.

```python
# Python (PyGObject)
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
b = Gtk.Button(label="OK")
```
```js
// JavaScript (GJS)
import Gtk from 'gi://Gtk?version=4.0';
const b = new Gtk.Button({label: 'OK'});
```
Même bibliothèque C derrière : un seul `Gtk.Button`.

## Plan
**Socle** : 01 Linux et l'écran (pixels, DRM/KMS, entrées)
**JavaScript** : J1 Wayland et Mutter · J2 Clutter et St (graphe de scène) · J3 événements et boucle principale · J4 écrire une extension
**Python** : P1 de GTK au pixel (widgets, mesure, rendu) · P2 la boucle principale et l'horloge de trame · P3 dessiner soi-même · P4 du clic au noyau, et projet final

## Conseil de lecture
Lire 00 et 01, puis l'une des deux parties selon l'objectif ; la partie Python est le but, la partie JavaScript montre le **même mécanisme vu depuis le bureau**.
