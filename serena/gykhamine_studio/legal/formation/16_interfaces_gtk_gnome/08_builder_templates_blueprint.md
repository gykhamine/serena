# 08 — Décrire l'interface : XML, templates et Blueprint

## Code ou description ?
Jusqu'ici, l'interface est construite **en code**. Pour les écrans compliqués, GTK permet de la **décrire** dans un fichier à part et de la lier à une classe : on sépare l'**apparence** (fichier `.ui`) du **comportement** (classe Python/JS).

Trois formats, du plus bas au plus haut niveau :
1. **XML GtkBuilder** (`.ui`) : le format natif ;
2. **Blueprint** (`.blp`) : une syntaxe lisible qui se **compile** en XML ;
3. éditeurs visuels : Cambalache, Workbench.

## XML GtkBuilder + template (Python)
`fenetre.ui` :
```xml
<?xml version="1.0" encoding="UTF-8"?>
<interface>
  <requires lib="gtk" version="4.0"/>
  <requires lib="libadwaita" version="1.0"/>
  <template class="Fenetre" parent="AdwApplicationWindow">
    <property name="title">Mon application</property>
    <property name="default-width">400</property>
    <property name="default-height">300</property>
    <property name="content">
      <object class="AdwToolbarView">
        <child type="top">
          <object class="AdwHeaderBar"/>
        </child>
        <property name="content">
          <object class="GtkBox">
            <property name="orientation">vertical</property>
            <property name="spacing">12</property>
            <property name="margin-top">24</property>
            <property name="margin-start">24</property>
            <property name="margin-end">24</property>
            <child>
              <object class="GtkLabel" id="etiquette">
                <property name="label">Bonjour</property>
              </object>
            </child>
            <child>
              <object class="GtkButton" id="bouton">
                <property name="label">Clique</property>
                <signal name="clicked" handler="on_clic"/>
              </object>
            </child>
          </object>
        </property>
      </object>
    </property>
  </template>
</interface>
```
`fenetre.py` :
```python
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk


@Gtk.Template(filename="fenetre.ui")
class Fenetre(Adw.ApplicationWindow):
    __gtype_name__ = "Fenetre"            # DOIT correspondre à class="Fenetre"

    etiquette = Gtk.Template.Child()      # DOIT correspondre à id="etiquette"
    bouton = Gtk.Template.Child()

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.compteur = 0

    @Gtk.Template.Callback()              # DOIT correspondre à handler="on_clic"
    def on_clic(self, bouton):
        self.compteur += 1
        self.etiquette.set_label(f"Clics : {self.compteur}")
```
Règles :
- `__gtype_name__` = `class` du `<template>` ; `parent` = la classe dont tu hérites ;
- chaque `Template.Child()` porte le nom d'un `id` du fichier ;
- chaque `Template.Callback()` porte le nom d'un `handler`.

### Ressources (`GResource`)
Dans une vraie application, le `.ui` n'est pas lu depuis un chemin : il est **empaqueté** dans un fichier de ressources compilé.
```xml
<!-- notes.gresource.xml -->
<gresources>
  <gresource prefix="/org/exemple/Notes">
    <file>fenetre.ui</file>
    <file>style.css</file>
  </gresource>
</gresources>
```
```python
@Gtk.Template(resource_path="/org/exemple/Notes/fenetre.ui")
```
Meson compile la ressource (README 12). Pour les essais : `filename=`.

## Blueprint : la même interface en 15 lignes
`fenetre.blp` :
```
using Gtk 4.0;
using Adw 1;

template $Fenetre: Adw.ApplicationWindow {
  title: "Mon application";
  default-width: 400;
  default-height: 300;

  content: Adw.ToolbarView {
    [top]
    Adw.HeaderBar {}

    content: Box {
      orientation: vertical;
      spacing: 12;
      margin-top: 24;
      margin-start: 24;
      margin-end: 24;

      Label etiquette { label: "Bonjour"; }

      Button bouton {
        label: "Clique";
        clicked => $on_clic();
      }
    };
  };
}
```
Compiler :
```bash
blueprint-compiler compile fenetre.blp > fenetre.ui
```
(Meson le fait automatiquement avec `blueprint-compiler` dans le projet.)

Lecture rapide de la syntaxe :
- `template $Fenetre: Adw.ApplicationWindow { … }` : le template et son parent ;
- `propriete: valeur;` : une propriété ; `[top]` : le type de l'enfant ;
- `Label etiquette { … }` : un objet avec l'`id` `etiquette` ;
- `clicked => $on_clic();` : connecter un signal à un gestionnaire ;
- `_("texte")` : chaîne traduisible.

Avantages : lisible, vérification des erreurs à la compilation, auto-complétion dans Builder/Workbench.

## Quand décrire, quand coder ?

| Situation | Choix |
|---|---|
| Fenêtre fixe avec beaucoup de widgets | template + Blueprint |
| Lignes de liste, widgets simples | en code |
| Contenu dynamique (boucles, données) | en code (ou les deux) |
| Prototype rapide | Workbench |

On mélange sans problème : structure dans le `.blp`, éléments dynamiques ajoutés en Python.

## À retenir
`.ui`/Blueprint décrit, la classe décide. `__gtype_name__`, `Template.Child` et `Template.Callback` doivent **porter les mêmes noms** que le fichier. `GResource` empaquette les fichiers.

## Exercices
1. Convertis le formulaire du README 04 en template XML.
2. Réécris-le en Blueprint et compile-le.
3. Ajoute un second `Template.Child` et un second `Callback`.
