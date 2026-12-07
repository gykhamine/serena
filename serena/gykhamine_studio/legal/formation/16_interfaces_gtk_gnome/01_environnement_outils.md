# 01 — Environnement et outils

## Installer
Sur GNOME, **n'installe pas PyGObject avec `pip`** : utilise les paquets de la distribution (ils sont compilés avec les bonnes bibliothèques).

```bash
# Debian / Ubuntu
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gjs \
                 meson ninja-build blueprint-compiler flatpak-builder

# Fedora
sudo dnf install python3-gobject gtk4 libadwaita gjs \
                 meson ninja-build blueprint-compiler flatpak-builder

# Arch
sudo pacman -S python-gobject gtk4 libadwaita gjs meson blueprint-compiler flatpak-builder
```
Les noms exacts varient selon les versions de distribution ; en cas d'échec, cherche `gir1.2-gtk-4` (Debian) ou `gtk4` (Fedora/Arch).

Environnement virtuel : il doit voir les paquets système.
```bash
python3 -m venv --system-site-packages .venv
```

## Vérifier
```bash
python3 -c "import gi; print('PyGObject', gi.__version__)"
python3 - <<'PY'
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw
print("GTK", Gtk.get_major_version(), Gtk.get_minor_version(), Gtk.get_micro_version())
print("libadwaita", Adw.get_major_version(), Adw.get_minor_version())
PY
gjs --version
gnome-shell --version
```
Si `gi.require_version` échoue (« Namespace Gtk not available ») : le paquet `gir1.2-…` ou équivalent manque.

## Outils à connaître

| Outil | Usage |
|---|---|
| **GNOME Builder** | IDE : modèles de projet Python/JS, Flatpak intégré, débogueur |
| **Workbench** (Flathub) | Bac à sable : tester du GTK/libadwaita/Blueprint en direct, en Python ou JS |
| **GTK Inspector** | Inspecter et modifier une fenêtre en direct : `Ctrl+Maj+D` ou `GTK_DEBUG=interactive` |
| `gtk4-widget-factory`, `gtk4-demo` | Catalogue de widgets et exemples |
| **Cambalache** | Éditeur visuel de fichiers `.ui` |
| `blueprint-compiler` | Compile le langage Blueprint en XML |
| `flatpak-builder` | Construit et teste l'application en bac à sable |
| **Looking Glass** (`Alt+F2`, puis `lg`) | Inspecteur du Shell, pour les extensions |
| Extension Manager / *Extensions* | Activer et gérer des extensions |
| `pygobject-stubs` | Annotations de types pour l'autocomplétion (optionnel) |

## Variables d'environnement utiles
```bash
G_MESSAGES_DEBUG=all python3 app.py        # messages de débogage GLib/GTK
GTK_DEBUG=interactive python3 app.py       # ouvre l'inspecteur
GSETTINGS_SCHEMA_DIR=./schemas python3 app.py   # schémas GSettings locaux (README 11)
```

## Structure d'un petit projet
```
tableau/
├── app.py            # point d'entrée
├── fenetre.py        # classe Fenetre
└── style.css
```
Plus tard (README 12) : Meson, Flatpak, fichier `.desktop`.

## Lire la documentation
La doc GTK décrit l'API **C** : `gtk_button_set_label(button, "x")` devient en Python `bouton.set_label("x")` et en JS `bouton.set_label('x')`. Règles de traduction :
- `GtkButton` → `Gtk.Button` ; la fonction `gtk_button_xxx(b, …)` → méthode `b.xxx(…)` ;
- `gtk_button_new_with_label()` → `Gtk.Button.new_with_label()` ou `Gtk.Button(label=…)` ;
- les paramètres de sortie (`gboolean *ok`) deviennent des **valeurs de retour** (tuple en Python, tableau en JS) ;
- les propriétés `GObject` se passent au constructeur : `Gtk.Label(label="a", xalign=0)`.

Pour Python, `pygobject.gnome.org` et `gjs-docs.gnome.org` (choisir la bibliothèque et la version) sont les références à garder ouvertes.

## À retenir
Paquets de la distribution, pas `pip`. Toujours vérifier les versions de GTK, libadwaita et GNOME Shell. Utiliser Workbench pour essayer, Builder pour développer, l'Inspector et Looking Glass pour déboguer.

## Exercices
1. Exécute le script de vérification et note les versions de GTK et libadwaita.
2. Installe Workbench et ouvre l'exemple « Button » ; modifie le libellé.
3. Lance `gtk4-widget-factory` puis repère trois widgets que tu utiliseras.
