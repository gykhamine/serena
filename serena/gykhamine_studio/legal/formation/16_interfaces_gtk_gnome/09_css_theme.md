# 09 — CSS et thèmes

## Le style en GTK 4
GTK utilise un **sous-ensemble de CSS**. Chaque widget a un **nom de nœud CSS** (`button`, `label`, `entry`…) et des **classes** (`suggested-action`, `card`…). Tu peux styler par classe, par nom de nœud, ou par nom (`#identifiant`).

## Appliquer du CSS à toute l'application
```python
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gtk

CSS = """
.carte {
    padding: 12px;
    border-radius: 12px;
    background: alpha(@accent_bg_color, 0.12);
}
.carte-titre {
    font-weight: bold;
}
"""

fournisseur = Gtk.CssProvider()
fournisseur.load_from_string(CSS)        # GTK ≥ 4.12 ; avant : load_from_data(CSS.encode())
Gtk.StyleContext.add_provider_for_display(
    Gdk.Display.get_default(),
    fournisseur,
    Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
)
```
Place cet appel dans `do_startup` ou au début de `do_activate`. Puis utilise les classes :
```python
boite = Gtk.Box(css_classes=["carte"])
titre = Gtk.Label(label="Titre", css_classes=["carte-titre"])
# ou :
boite.add_css_class("carte")
```
Fichier CSS séparé : `fournisseur.load_from_path("style.css")` (ou depuis les ressources : `load_from_resource("/org/exemple/Notes/style.css")`).

## Classes de style prêtes à l'emploi (Adwaita)

| Classe | Effet |
|---|---|
| `suggested-action` | bouton principal (couleur d'accent) |
| `destructive-action` | action dangereuse (rouge) |
| `flat` | bouton sans fond |
| `circular`, `pill` | bouton rond / en pilule |
| `card` | conteneur en carte |
| `boxed-list` | `ListBox` en liste encadrée |
| `title-1` … `title-4`, `heading`, `caption` | typographie |
| `dim-label` | texte atténué |
| `success`, `warning`, `error`, `accent` | couleurs sémantiques |
| `monospace`, `numeric` | polices |

Essaie **d'abord** ces classes ; écris du CSS maison seulement pour ce qu'elles ne couvrent pas.

## Couleurs nommées (thème clair/sombre automatique)
libadwaita définit des **couleurs nommées** qui changent avec le thème. Utilise-les au lieu de valeurs en dur :
```css
.zone {
    background: @card_bg_color;
    color: @card_fg_color;
    border: 1px solid @borders;
}
.alerte { color: @warning_color; }
```
Noms fréquents : `@window_bg_color`, `@window_fg_color`, `@view_bg_color`, `@card_bg_color`, `@headerbar_bg_color`, `@accent_bg_color`, `@accent_color`, `@destructive_color`, `@success_color`, `@warning_color`, `@error_color`. Fonctions utiles : `alpha()`, `mix()`, `shade()`.

> Écrire `background: #ffffff;` casse le mode sombre. Utilise une couleur nommée.

## Thème clair / sombre
```python
from gi.repository import Adw
Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
```
Réagir à un changement de thème :
```python
gestionnaire = Adw.StyleManager.get_default()
gestionnaire.connect("notify::dark", lambda g, _: print("sombre :", g.get_dark()))
```
Couleur d'accent : choisie par l'utilisateur dans les réglages système ; ne la remplace pas.

## Animations et mouvement réduit
Les utilisateurs peuvent demander moins d'animations. Respecte ce réglage quand tu animes toi-même (GTK ≥ 4.22 expose un réglage de mouvement réduit ; le Shell suit la même idée depuis GNOME 51, voir README 15). Les transitions des widgets standard le gèrent déjà.

## Déboguer le style
Ouvre l'inspecteur : `GTK_DEBUG=interactive python3 app.py` (ou `Ctrl+Maj+D`). L'onglet **CSS** permet d'écrire du CSS et de le voir **en direct**, et l'onglet **Objets** montre les classes et les nœuds d'un widget.

## Les limites
- ce n'est **pas** du CSS web : pas de `display: flex`, de `position`, de grilles CSS ; la mise en page reste faite par les conteneurs (README 04) ;
- les propriétés disponibles sont documentées dans « GTK CSS Properties » (docs.gtk.org) ;
- évite de styler les composants internes des widgets : ils peuvent changer d'une version à l'autre.

## À retenir
Classes existantes d'abord, CSS ensuite. Couleurs nommées pour garder les thèmes clair/sombre. `add_provider_for_display` applique à toute l'application. L'inspecteur règle les détails.

## Exercices
1. Crée une « carte » avec fond `@card_bg_color`, coins arrondis et marge intérieure.
2. Bascule entre thème clair et sombre avec un `Gtk.Switch` relié à `Adw.StyleManager`.
3. Dans l'inspecteur, modifie le CSS en direct puis reporte-le dans ton fichier.
