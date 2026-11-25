# 09 — Synthèse, pièges et projet final

## Le voyage d'un événement : trois exemples complets

### A. Une touche pressée dans votre application GTK
```
touche ─► interruption ─► pilote clavier ─► /dev/input/eventN                (noyau, 01)
       ─► libinput (dans Mutter) ─► « quelle fenêtre a le focus ? »           (compositeur)
       ─► message Wayland wl_keyboard.key sur le socket de votre application
       ─► epoll_wait revient ─► boucle GLib : source Wayland prête            (03)
       ─► GDK : Gdk.Event ─► GTK : propagation capture → cible → bulle         (05)
       ─► Gtk.EventControllerKey : signal « key-pressed »                      (04)
       ─► VOTRE fonction Python
```
### B. L'utilisateur passe en thème sombre dans les réglages
```
Réglages écrit dans dconf ─► service dconf émet un signal D-Bus                (07)
       ─► votre processus reçoit le message sur le socket du bus ─► boucle GLib
       ─► Gio.Settings émet « changed::color-scheme »                          (08, 04)
       ─► VOTRE fonction ─► GTK recharge le thème ─► redessin à la prochaine trame
```
### C. Le système demande l'arrêt de votre service
```
systemd envoie SIGTERM ─► le noyau marque le signal en attente                 (02)
       ─► GLib (signalfd / tube auto-référencé) rend le descripteur lisible
       ─► boucle GLib appelle la fonction de GLib.unix_signal_add
       ─► VOTRE fonction : enregistrer, fermer les fichiers, app.quit()
```
Dans les trois cas : **source** → **descripteur** → **boucle** → **signal ou rappel** → **votre code**. À chaque étage, l'événement est **traduit** dans un format plus simple pour le suivant.

## Choisir le bon mécanisme
| Question | Mécanisme |
|---|---|
| L'événement vient du **noyau** et concerne **un descripteur** | `epoll`, `GLib.io_add_watch` |
| Le système m'envoie un ordre (arrêt, recharger) | **signal Unix** → `GLib.unix_signal_add` |
| Un **objet de mon programme** prévient d'autres objets | **signal GObject**, `notify::` |
| Une **action de l'utilisateur** sur un widget | **contrôleur GTK** |
| Un événement **du bureau** (fenêtre, aperçu) | signal Mutter/Shell (extension) |
| Un **autre programme** ou service prévient | **D-Bus** |
| Fichier, réglage, réseau, disque | **Gio** (moniteurs, Settings) |
| Quelque chose doit arriver **plus tard** | `timeout_add`, `idle_add` |
| Un **thread** doit toucher l'interface | `GLib.idle_add` |

## Les pièges classiques
| Piège | Symptôme | Remède |
|---|---|---|
| Bloquer dans un gestionnaire | fenêtre figée, bureau figé (Shell) | rendre vite la main ; asynchrone ; thread + `idle_add` |
| Oublier `return GLib.SOURCE_CONTINUE` | le minuteur ne tourne qu'une fois | toujours renvoyer explicitement |
| Gestionnaire qui renvoie `True` trop tôt | l'événement n'atteint jamais les autres | renvoyer `False` / `EVENT_PROPAGATE` par défaut |
| `connect` jamais défait | fuite mémoire, appels sur des objets détruits | `disconnect`, `source_remove`, `signal_unsubscribe` |
| Moniteur sans référence | événements qui cessent mystérieusement | garder l'objet (`self.moniteur = …`) |
| Toucher un widget depuis un thread | plantages aléatoires | `GLib.idle_add` |
| Réentrance (`notify` qui modifie la propriété) | boucle infinie | `handler_block`, test d'égalité |
| Signal Unix traité en C | blocages, corruption | convertir en événement de boucle |
| `call_sync` D-Bus dans l'interface | gel quand le service est lent | version asynchrone |
| Compter sur l'ordre exact d'émission | comportements fragiles | ne pas dépendre de l'ordre entre abonnés |
| Beaucoup de `changed` par seconde | CPU, redessins inutiles | *debounce*, regrouper |
| Extension Shell qui ne nettoie pas `disable()` | doublons, fuites, plantage du bureau | tout défaire à `disable()` |

## Les bonnes pratiques
1. **Un seul chemin d'entrée** vers l'état : tous les événements modifient un **modèle** (propriétés observables) ; l'interface **observe** le modèle.
2. **Gestionnaires courts** : noter ce qui s'est passé, planifier le travail, rendre la main.
3. **Symétrie** : chaque abonnement a son désabonnement à la destruction.
4. **Idempotence** : un événement répété (deux `changed` d'affilée) ne doit pas casser l'état.
5. **Journaliser** les événements pendant le développement ; couper en production.
6. **Tester par provocation** : `kill -USR1`, `touch`, `gsettings set`, `notify-send`, `busctl`.

## Observer et déboguer
```
strace -f -e trace=epoll_wait,poll,read,recvmsg python3 app.py     # réveils de la boucle
G_MESSAGES_DEBUG=all python3 app.py                                # messages GLib/GTK
GTK_DEBUG=interactive python3 app.py                               # inspecteur GTK
gdbus monitor --session                                            # D-Bus de session
udevadm monitor                                                    # uevents noyau/udev
WAYLAND_DEBUG=1 python3 app.py 2>&1 | head                         # messages Wayland
journalctl -f -o cat /usr/bin/gnome-shell                          # extensions et Shell
```
Chaque outil **écoute une couche** ; en les combinant, on suit un événement **de bout en bout**.

## Projet final : le moniteur d'événements
Une application GTK4 qui **affiche en direct** les événements de toutes les couches du cours, dans une seule fenêtre, avec **abonnements propres**.

Cahier des charges :
1. **Minuteur** (5 s) · 2. **Signal Unix** `SIGUSR1` · 3. **Fichiers** d'un dossier · 4. **Réglage** GNOME (thème) · 5. **Réseau** · 6. **Mise en veille** (D-Bus système) · 7. **Clavier et clic** dans la fenêtre · 8. **Focus** de la fenêtre · 9. **Propriété GObject** (`notify::valeur`) · 10. **Désabonnement complet** à la fermeture.

```python
import gi, os, signal, time
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, Gio, GLib, GObject

DOSSIER = "/tmp/evenements"

class Compteur(GObject.Object):
    valeur = GObject.Property(type=int, default=0)        # propriété observable (04)

class Moniteur(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Moniteur d'événements")
        self.set_default_size(680, 420)
        self.tampon = Gtk.TextBuffer()
        vue = Gtk.TextView(buffer=self.tampon, editable=False, monospace=True)
        self.defil = Gtk.ScrolledWindow(child=vue)
        self.set_child(self.defil)

        self.abos = []          # (objet, id) : signaux GObject à déconnecter
        self.sources = []       # identifiants GLib à retirer
        self.dbus = []          # (connexion, id) à désabonner
        self.compteur = Compteur()
        self.brancher()
        self.connect("close-request", self.fermer)
        self.noter("démarrage", "pid %d" % os.getpid())

    # -- utilitaires ----------------------------------------------------
    def noter(self, source, texte):
        self.tampon.insert(self.tampon.get_end_iter(),
                           f"{time.strftime('%H:%M:%S')}  [{source:<9}] {texte}\n")
        GLib.idle_add(self.descendre)

    def descendre(self):
        a = self.defil.get_vadjustment()
        a.set_value(a.get_upper() - a.get_page_size())
        return GLib.SOURCE_REMOVE

    def abonner(self, obj, signal_nom, fonction):
        self.abos.append((obj, obj.connect(signal_nom, fonction)))

    # -- les sources ----------------------------------------------------
    def brancher(self):
        # 1. minuteur + 9. propriété observée
        def tic():
            self.compteur.valeur += 1                   # émet notify::valeur
            self.noter("minuteur", f"tic {self.compteur.valeur}")
            return GLib.SOURCE_CONTINUE
        self.sources.append(GLib.timeout_add_seconds(5, tic))
        self.abonner(self.compteur, "notify::valeur",
                     lambda o, p: self.noter("propriété", f"valeur = {o.valeur}"))

        # 2. signal Unix converti en événement de boucle (02)
        def usr1(*_):
            self.noter("signal", "SIGUSR1 reçu")
            return GLib.SOURCE_CONTINUE
        self.sources.append(GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, usr1))

        # 3. fichiers (inotify via Gio)
        os.makedirs(DOSSIER, exist_ok=True)
        self.moniteur = Gio.File.new_for_path(DOSSIER).monitor_directory(Gio.FileMonitorFlags.NONE, None)
        self.abonner(self.moniteur, "changed",
                     lambda m, f, autre, ev: self.noter("fichier", f"{ev.value_nick} {f.get_basename()}"))

        # 4. réglage GNOME
        source = Gio.SettingsSchemaSource.get_default()
        if source and source.lookup("org.gnome.desktop.interface", True):
            reglages = Gio.Settings.new("org.gnome.desktop.interface")
            self.abonner(reglages, "changed::color-scheme",
                         lambda r, cle: self.noter("réglage", f"color-scheme = {r.get_string(cle)}"))
            self.reglages = reglages

        # 5. réseau
        reseau = Gio.NetworkMonitor.get_default()
        self.abonner(reseau, "network-changed",
                     lambda m, dispo: self.noter("réseau", "disponible" if dispo else "coupé"))

        # 6. mise en veille (D-Bus système)
        try:
            bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            id_dbus = bus.signal_subscribe(
                "org.freedesktop.login1", "org.freedesktop.login1.Manager", "PrepareForSleep",
                "/org/freedesktop/login1", None, Gio.DBusSignalFlags.NONE,
                lambda c, e, ch, i, s, p, d: self.noter("veille", "imminente" if p.unpack()[0] else "réveil"),
                None)
            self.dbus.append((bus, id_dbus))
        except GLib.Error as erreur:
            self.noter("veille", f"indisponible : {erreur.message}")

        # 7. clavier et clic (contrôleurs GTK, 05)
        clavier = Gtk.EventControllerKey()
        clavier.connect("key-pressed",
                        lambda c, kv, kc, etat: self.noter("clavier", Gdk.keyval_name(kv) or str(kv)) or False)
        self.add_controller(clavier)
        clic = Gtk.GestureClick()
        clic.connect("pressed", lambda g, n, x, y: self.noter("clic", f"({x:.0f}, {y:.0f})"))
        self.add_controller(clic)

        # 8. focus de la fenêtre
        self.abonner(self, "notify::is-active",
                     lambda w, p: self.noter("focus", "active" if w.is_active() else "inactive"))

    # -- 10. tout défaire -----------------------------------------------
    def fermer(self, fenetre):
        for obj, id_ in self.abos:
            obj.disconnect(id_)
        for id_ in self.sources:
            GLib.source_remove(id_)
        for bus, id_ in self.dbus:
            bus.signal_unsubscribe(id_)
        self.abos, self.sources, self.dbus = [], [], []
        self.moniteur.cancel()
        return False                       # laisser la fenêtre se fermer

app = Gtk.Application(application_id="org.exemple.moniteur")
app.connect("activate", lambda a: Moniteur(a).present())
app.run(None)
```
Pour provoquer chaque événement (dans un autre terminal) :
```
kill -USR1 $(pgrep -f moniteur.py)                          # signal Unix
touch /tmp/evenements/a ; echo x >> /tmp/evenements/a ; rm /tmp/evenements/a      # fichiers
gsettings set org.gnome.desktop.interface color-scheme prefer-dark                # réglage
nmcli networking off ; nmcli networking on                                         # réseau
systemctl suspend                                                                  # veille (réveil ensuite)
```
Puis vérifier avec `strace -e trace=epoll_wait,poll` que le processus **dort** entre deux événements, et avec `gdbus monitor --system` que le signal de veille est bien émis par logind.

## Récapitulatif du cours
| Chapitre | Idée-clé |
|---|---|
| 00 | Événementiel : source → événement → boucle → gestionnaire ; quatre sens du mot « signal » |
| 01 | Interruption → descripteur lisible ; `epoll` ; inotify, eventfd, uevents |
| 02 | Signaux Unix : asynchrones et fragiles ; les convertir en événements de boucle |
| 03 | Boucle GLib : sources, priorités, retour `CONTINUE`/`REMOVE`, ne pas bloquer |
| 04 | Signaux GObject = appels immédiats ; `notify::` ; se désabonner |
| 05 | GTK4 : contrôleurs, phases capture/cible/bulle, actions, cycle de vie |
| 06 | GNOME Shell : Mutter, Clutter, `captured-event`, raccourcis globaux, `disable()` |
| 07 | D-Bus : signaux, méthodes et propriétés entre programmes |
| 08 | Gio : fichiers, réglages, réseau, volumes en signaux simples |
| 09 | Tout assembler ; pièges ; outils de diagnostic ; moniteur d'événements |

## À retenir
Tout événement fait le même voyage : **source → descripteur → boucle → rappel**. Comprendre **quelle couche** produit l'événement, **comment** il arrive, et **dans quel fil** votre fonction est appelée, permet de choisir le bon mécanisme, de déboguer avec l'outil adapté et d'écrire du code qui reste **fluide** et **propre**.

## Exercices
1. Réalise le moniteur et provoque chacun des neuf événements.
2. Ajoute une source : un signal D-Bus de ton choix (par exemple `NotificationClosed`) et un filtre pour ne montrer qu'une catégorie.
3. Décris par écrit, avec tes mots, le trajet complet de l'exemple B (thème sombre) en citant chaque couche.
