# J1 — Wayland et Mutter : qui dessine quoi

## Le problème à résoudre
Dix applications veulent afficher quelque chose en même temps, mais il n'y a **qu'un écran** et **un seul** processus a le droit de le piloter (README 01). Il faut donc un intermédiaire : le **compositeur**.

## Le compositeur
Un **compositeur** est un programme qui :
1. possède l'écran (DRM master) et les entrées (libinput) ;
2. reçoit de chaque application un **tampon** contenant l'image de sa fenêtre ;
3. **assemble** (*composite*) tous ces tampons en une seule image : positions, ordre de superposition, transparence, ombres, animations ;
4. envoie l'image finale à l'écran (page flip) ;
5. décide **quelle fenêtre reçoit** chaque événement clavier ou souris.

Sous GNOME, ce compositeur s'appelle **Mutter**. Il est aussi le **gestionnaire de fenêtres** (déplacer, redimensionner, espaces de travail).

## Wayland : le protocole
**Wayland** est le langage dans lequel applications et compositeur se parlent, par un **socket Unix** (`$XDG_RUNTIME_DIR/wayland-0`). Ce n'est pas une bibliothèque de dessin : seulement des **messages**.

| Objet Wayland | Rôle |
|---|---|
| `wl_display` | la connexion au compositeur |
| `wl_registry` | liste des services offerts |
| `wl_surface` | **une surface** : le rectangle de pixels d'une fenêtre |
| `wl_buffer` | un **tampon de pixels** (mémoire partagée ou dma-buf) |
| `xdg_toplevel` | « cette surface est une fenêtre de bureau » (titre, taille) |
| `wl_seat` | clavier, souris, tactile |

Déroulé pour afficher une fenêtre :
```
appli ──► crée wl_surface + xdg_toplevel          « je veux une fenêtre »
appli ──► dessine dans un tampon (GPU ou mémoire)
appli ──► wl_surface.attach(tampon) ; .damage(zone) ; .commit()
Mutter ──► assemble, affiche au prochain vblank
Mutter ──► « frame callback » : « tu peux dessiner l'image suivante »
```
Le **frame callback** est essentiel : l'application ne dessine **qu'au rythme de l'écran**, pas plus.

```
WAYLAND_DEBUG=1 gtk4-demo 2>&1 | head -40      # voir les messages échangés
```

## Entrées : le chemin d'un clic
```
souris ─► noyau (/dev/input/event*) ─► libinput ─► Mutter
Mutter : « le pointeur est sur la surface X, à (x, y) » ─► message wl_pointer.button ─► application X
```
L'application **ne sait pas** où est sa fenêtre sur l'écran : Mutter lui donne des coordonnées **relatives à sa surface**. Raison de sécurité : une application ne peut pas espionner le clavier des autres.

## XWayland
Les anciennes applications X11 tournent dans **XWayland**, un serveur X lancé par Mutter qui dessine dans une surface Wayland.

## GNOME Shell : Mutter + JavaScript
**GNOME Shell** est le processus `gnome-shell`. Il contient Mutter (C) **et** y charge du code **JavaScript** (moteur SpiderMonkey, via **GJS**) qui construit **le bureau** : barre supérieure, menu système, vue d'ensemble (*Activities*), notifications, écran de verrouillage. Le Shell est donc **à la fois** le compositeur **et** une application graphique qui dessine par-dessus les fenêtres des autres.

```
processus gnome-shell
├── Mutter (C)           : DRM/KMS, libinput, Wayland, gestion des fenêtres
├── Clutter / Cogl (C)   : graphe de scène, rendu OpenGL
├── St (C)               : widgets du bureau (boutons, étiquettes)
└── JavaScript (GJS)     : barre, menus, aperçu, extensions   ← ce qu'on écrit
```
Conséquence : **une extension qui plante peut bloquer tout le bureau**, car elle tourne dans le même processus que le compositeur.

## Interroger Mutter depuis JavaScript (extension ou Looking Glass)
```js
// Alt+F2, taper « lg », onglet Evaluator :
global.display.get_size()                                  // taille du bureau [largeur, hauteur]
Main.layoutManager.monitors.map(m => `${m.width}x${m.height}+${m.x}+${m.y}`)
global.get_window_actors().map(a => a.meta_window.get_title())   // toutes les fenêtres
global.get_window_actors()[0].meta_window.get_frame_rect()       // position et taille de la 1re
```
`global.get_window_actors()` renvoie, pour chaque fenêtre, un **acteur** (objet Clutter, voir J2) qui **contient la texture** de la surface Wayland de l'application. Le Shell dessine donc vos applications **comme des images** qu'il peut déformer (aperçu, animations).

## À retenir
Application → dessine dans un tampon → Wayland → Mutter assemble → noyau affiche. GNOME Shell est ce compositeur, avec son interface écrite en JavaScript.

## Exercices
1. Lance une application avec `WAYLAND_DEBUG=1` et repère `commit` et `frame`.
2. Avec `lg`, liste les titres de toutes les fenêtres et la taille de chaque écran.
3. Explique pourquoi une application Wayland ne peut pas connaître sa position absolue.
