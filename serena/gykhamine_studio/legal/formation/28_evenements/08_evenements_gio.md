# 08 — Les événements de haut niveau avec Gio

**Gio** est la bibliothèque de GNOME pour les **fichiers, réseaux, réglages, volumes**. Elle enveloppe les mécanismes du noyau (inotify, netlink…) et les **branche sur la boucle GLib** : on obtient des événements **sans écrire d'`epoll`** ni de thread.

## 1. Surveiller des fichiers : `Gio.FileMonitor`
S'appuie sur **inotify** (README 01).
```python
from gi.repository import Gio, GLib

def change(moniteur, fichier, autre, evenement):
    nom = fichier.get_basename()
    if evenement == Gio.FileMonitorEvent.CREATED:
        print("créé :", nom)
    elif evenement == Gio.FileMonitorEvent.CHANGES_DONE_HINT:    # le fichier n'est plus en cours d'écriture
        print("terminé :", nom)
    elif evenement == Gio.FileMonitorEvent.DELETED:
        print("supprimé :", nom)

dossier = Gio.File.new_for_path("/tmp/surveille")
moniteur = dossier.monitor_directory(Gio.FileMonitorFlags.NONE, None)   # garder cette variable !
moniteur.connect("changed", change)
GLib.MainLoop().run()
```
- **Conserver une référence** au moniteur : sinon il est détruit et les événements cessent.
- Un seul fichier : `fichier.monitor_file(...)`.
- L'événement `CHANGED` se déclenche **à chaque écriture** ; `CHANGES_DONE_HINT` signale la **fin** : c'est généralement celui qu'on veut.

## 2. Les réglages : `Gio.Settings` (GSettings)
Les préférences GNOME sont dans une base (**dconf**). Chaque clé émet un signal quand elle change — même modifiée par **un autre programme**.
```python
reglages = Gio.Settings.new("org.gnome.desktop.interface")

def sombre(reglages, cle):
    print("thème :", reglages.get_string("color-scheme"))     # 'default' ou 'prefer-dark'

reglages.connect("changed::color-scheme", sombre)            # une clé précise
reglages.connect("changed", lambda r, cle: print("clé modifiée :", cle))   # n'importe quelle clé
# Test : gsettings set org.gnome.desktop.interface color-scheme 'prefer-dark'
```
Chemin : application → dconf (via **D-Bus**, README 07) → tous les programmes abonnés. Une application bien écrite **suit** le thème et la police sans redémarrer.
Lier une clé à une propriété : `reglages.bind("cle", widget, "propriete", Gio.SettingsBindFlags.DEFAULT)`.

## 3. Le réseau : `Gio.NetworkMonitor`
```python
reseau = Gio.NetworkMonitor.get_default()
print("réseau disponible :", reseau.get_network_available())
reseau.connect("network-changed", lambda m, dispo: print("réseau :", "oui" if dispo else "non"))
```
Alimenté par NetworkManager (D-Bus) ; permet de **suspendre** les téléchargements hors ligne et de les **reprendre** au retour.

## 4. Les volumes et disques : `Gio.VolumeMonitor`
```python
vm = Gio.VolumeMonitor.get()
vm.connect("mount-added",   lambda m, montage: print("monté :", montage.get_name()))
vm.connect("mount-removed", lambda m, montage: print("retiré :", montage.get_name()))
```
Chaîne : clé USB branchée → **uevent** noyau → **udev** → **udisks** (D-Bus système) → Gio → votre fonction. Chaque étage transforme l'événement.

## 5. Sockets et flux asynchrones
Toute fonction `..._async` de Gio **rend la main** et rappelle `..._finish` **dans la boucle**.
```python
def lu(fichier, resultat):
    ok, octets, _ = fichier.load_contents_finish(resultat)
    print(len(octets), "octets")
Gio.File.new_for_path("/etc/os-release").load_contents_async(None, lu)
```
Annulation : un objet `Gio.Cancellable` passé à l'opération ; `annuler.cancel()` interrompt proprement.
```python
annuler = Gio.Cancellable()
fichier.load_contents_async(annuler, lu)
annuler.cancel()            # lu() sera appelé avec une erreur G_IO_ERROR_CANCELLED
```

## 6. Les minuteries et l'énergie
`GLib.timeout_add_seconds` regroupe les réveils de plusieurs applications sur la **même seconde** pour économiser l'énergie ; préférer-le à `timeout_add` quand la précision n'a pas d'importance.

## Tableau récapitulatif : quel signal pour quel événement
| Je veux savoir quand… | Utiliser | Mécanisme sous-jacent |
|---|---|---|
| un fichier change | `Gio.FileMonitor` | inotify |
| un réglage change | `Gio.Settings` `changed::` | dconf + D-Bus |
| le réseau change | `Gio.NetworkMonitor` | NetworkManager (D-Bus) |
| une clé USB est branchée | `Gio.VolumeMonitor` | udev + udisks (D-Bus) |
| l'ordinateur se met en veille | D-Bus `PrepareForSleep` | logind (D-Bus) |
| une fenêtre s'ouvre (bureau) | `global.display` `window-created` | Mutter (Wayland) |
| un fichier est lisible (socket, tube) | `GLib.io_add_watch` | epoll |
| une durée s'écoule | `GLib.timeout_add` | timer du noyau + boucle |
| une demande d'arrêt arrive | `GLib.unix_signal_add` | signal Unix → descripteur |

## À retenir
Gio traduit les mécanismes bas niveau (inotify, D-Bus, udev) en **signaux simples** livrés dans la boucle GLib. Toujours **garder la référence** de l'objet moniteur, et le **déconnecter** quand on n'en a plus besoin.

## Exercices
1. Surveille un dossier et affiche un message quand un fichier `.txt` est terminé d'écrire.
2. Fais suivre à ton application le thème clair/sombre GNOME en direct.
3. Mets en pause un téléchargement quand `network-changed` annonce « non ».
