# 11 — Gio : fichiers, dialogues, réglages et notifications

## Pourquoi `Gio.File` plutôt que `open()` ?
Un `Gio.File` représente un **emplacement** (local, réseau, dans un bac à sable). Dans une application **Flatpak**, le sélecteur de fichiers renvoie des fichiers accessibles via un **portail** : leur chemin peut être particulier ; passer par `Gio.File` fonctionne partout.

```python
from gi.repository import Gio, GLib

f = Gio.File.new_for_path("/tmp/exemple.txt")
print(f.get_path(), f.get_basename(), f.query_exists())

# petits fichiers, bloquant (OK pour un test, pas pour un gros fichier) :
ok, contenu, etag = f.load_contents(None)

f.replace_contents(b"bonjour", None, False, Gio.FileCreateFlags.NONE, None)
```
Pour les gros fichiers ou les emplacements lents : versions `_async` (README 10).

## Dossiers standards
```python
GLib.get_user_data_dir()      # ~/.local/share  (données de l'appli)
GLib.get_user_config_dir()    # ~/.config
GLib.get_user_cache_dir()     # ~/.cache
```
Range tes fichiers dans un sous-dossier à ton nom. En Flatpak, ces dossiers sont redirigés dans le bac à sable.

## Sélecteur de fichiers : `Gtk.FileDialog` (GTK ≥ 4.10)
```python
def ouvrir(self, *_):
    dialogue = Gtk.FileDialog(title="Ouvrir un fichier")

    filtre = Gtk.FileFilter(name="Texte")
    filtre.add_mime_type("text/plain")
    filtres = Gio.ListStore.new(Gtk.FileFilter)
    filtres.append(filtre)
    dialogue.set_filters(filtres)

    dialogue.open(self, None, self.on_ouvert)       # (parent, annulation, rappel)

def on_ouvert(self, dialogue, resultat):
    try:
        fichier = dialogue.open_finish(resultat)
    except GLib.Error:                              # annulé par l'utilisateur
        return
    fichier.load_contents_async(None, self.on_charge)
```
Autres méthodes : `save` / `save_finish`, `select_folder` / `select_folder_finish`, `open_multiple`. Remplace `Gtk.FileChooserDialog` (déprécié).

## Messages : `Adw.AlertDialog`
Voir README 07. Pour du GTK pur : `Gtk.AlertDialog(message="…", detail="…", buttons=[…])` puis `.choose(parent, None, rappel)`.

## Réglages persistants : `GSettings`
Les réglages d'une application sont décrits par un **schéma** XML, lus/écrits via `Gio.Settings`, stockés par **dconf**.

`org.exemple.Notes.gschema.xml` :
```xml
<?xml version="1.0" encoding="UTF-8"?>
<schemalist>
  <schema id="org.exemple.Notes" path="/org/exemple/Notes/">
    <key name="taille-police" type="i">
      <default>12</default>
      <range min="8" max="48"/>
      <summary>Taille de la police</summary>
    </key>
    <key name="mode-compact" type="b">
      <default>false</default>
      <summary>Mode compact</summary>
    </key>
    <key name="dernier-dossier" type="s">
      <default>''</default>
      <summary>Dernier dossier ouvert</summary>
    </key>
  </schema>
</schemalist>
```
Compiler pour les essais :
```bash
mkdir -p schemas && cp org.exemple.Notes.gschema.xml schemas/
glib-compile-schemas schemas/
GSETTINGS_SCHEMA_DIR=./schemas python3 app.py
```
Utiliser :
```python
reglages = Gio.Settings.new("org.exemple.Notes")
taille = reglages.get_int("taille-police")
reglages.set_boolean("mode-compact", True)

# Lier directement une propriété de widget à une clé : aucune ligne de synchronisation à écrire
reglages.bind("taille-police", self.spin, "value", Gio.SettingsBindFlags.DEFAULT)
reglages.bind("mode-compact", self.interrupteur, "active", Gio.SettingsBindFlags.DEFAULT)

# Réagir à un changement venu d'ailleurs :
reglages.connect("changed::taille-police", lambda s, cle: print(s.get_int(cle)))
```
Types de clés : `b` booléen, `i` entier, `d` réel, `s` chaîne, `as` tableau de chaînes, `(ii)` tuple… Avantage : l'utilisateur peut aussi modifier avec `dconf-editor`, et plusieurs processus (application **et** extension) partagent les valeurs.

## Notifications
```python
notif = Gio.Notification.new("Téléchargement terminé")
notif.set_body("Le fichier est prêt.")
self.get_application().send_notification("telechargement", notif)    # identifiant = remplace l'ancienne
```
L'application doit avoir un fichier `.desktop` dont le nom correspond à son `application_id` (README 12).

## Surveiller un fichier
```python
moniteur = fichier.monitor_file(Gio.FileMonitorFlags.NONE, None)
moniteur.connect("changed", lambda m, f, autre, evenement: print(evenement))
```
Garde une **référence** au moniteur (attribut) sinon il disparaît. Utilisé dans le projet du README 17.

## Aperçu : D-Bus et portails
- **D-Bus** : bus de communication entre processus (`Gio.DBusProxy`, `Gio.bus_own_name`). GNOME Shell, les applications et les services s'en servent.
- **Portails** (`xdg-desktop-portal`) : en Flatpak, l'accès aux fichiers, à la caméra, aux notifications passe par des portails ; `Gtk.FileDialog` les utilise pour toi.
- **GResource** : fichiers (UI, CSS, icônes) empaquetés dans l'application (README 08).

## À retenir
`Gio.File` + `_async` pour les fichiers ; `Gtk.FileDialog` pour choisir ; `GSettings` + `bind` pour les réglages ; `Gio.Notification` pour notifier ; `monitor_file` pour surveiller.

## Exercices
1. Ouvre un fichier texte avec `Gtk.FileDialog` et affiche-le dans un `TextView`.
2. Crée un schéma GSettings pour la taille de police et lie-le à un `SpinButton`.
3. Envoie une notification à l'enregistrement.
