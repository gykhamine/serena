# 00 — Comment les processus coopèrent : bus, D-Bus, dconf et GSettings

Ce cours est la suite du cours « écran ». Là-bas, on a vu **comment une application affiche**. Ici, on voit **comment les programmes se parlent** et **partagent leurs réglages** : c'est le « moteur interne » du travail collaboratif d'un bureau Linux. Deux parties de 4 chapitres :
- **Partie JavaScript** : comment **GNOME Shell** et ses extensions utilisent le bus et les réglages.
- **Partie Python** : comment **votre programme** appelle un service, en publie un, lit et écrit des réglages (c'est le but du cours).

## La pile complète
```
 Votre application (Python)                 Le bureau (GNOME Shell, JavaScript)
 ────────────────────────────────────────────────────────────────────────────
 Gio.DBusProxy, Gio.bus_own_name             Gio.DBusProxy, Gio.DBusExportedObject
 Gio.Settings (réglages typés)               Gio.Settings
   │ messages D-Bus                            │ même bibliothèque C (GIO)
   │                                           │
 Socket Unix  /run/user/1000/bus  ───────►  BUS DE SESSION (dbus-broker ou dbus-daemon)
   │                                           │  route les messages, tient l'annuaire des noms
   │ écriture d'un réglage                     │
   └──────────────► dconf-service ──────► ~/.config/dconf/user   (base binaire)
                                                ▲
 Lecture d'un réglage : mmap du fichier ────────┘   (aucun message, aucune attente)
 ────────────────────────────────────────────────────────────────────────────
 Noyau Linux : sockets Unix, SCM_RIGHTS, SO_PEERCRED, epoll, mmap, tubes, signaux
```

## Les cinq idées à retenir
1. **Un processus est isolé** : sa mémoire est privée. Pour coopérer, deux processus passent obligatoirement par **le noyau** (tubes, sockets, mémoire partagée, signaux).
2. Ces primitives sont trop **basses** pour un bureau (pas d'annuaire, pas de format de message, pas de droits). On construit donc **un protocole au-dessus** : **D-Bus**.
3. **D-Bus** : un **bus** (un processus « facteur ») relie tous les programmes. On écrit à un **nom** (`org.freedesktop.Notifications`), jamais à un numéro de processus. Quatre sortes de messages : **appel de méthode**, **réponse**, **erreur**, **signal**.
4. Il existe **deux bus** : le **bus de session** (un par utilisateur connecté, pour le bureau) et le **bus système** (un par machine, pour les services privilégiés : NetworkManager, systemd, UPower…).
5. **Les réglages** passent par **GSettings** (API typée, avec schéma), stockés par **dconf** (base binaire partagée). L'**écriture** passe par D-Bus, la **lecture** par un fichier mappé en mémoire, et chaque programme est **prévenu** d'un changement par un signal.

## Qui est qui dans GNOME
| Rôle | Composant | Langage principal |
|---|---|---|
| Communication de base | noyau Linux (sockets Unix, tubes, signaux) | C |
| Le bus | **dbus-broker** (Fedora) ou **dbus-daemon** | C |
| Bibliothèque cliente D-Bus | **GDBus**, dans **GIO** (sous GLib) | C, utilisée en Python/JS |
| Réglages typés | **GSettings**, dans GIO (schémas XML) | C, utilisée en Python/JS |
| Stockage des réglages | **dconf** (`libdconf` + `dconf-service`) | C |
| Services du système | systemd, logind, NetworkManager, UPower, BlueZ | C |
| Services du bureau | GNOME Shell, gnome-settings-daemon, portails | C, JavaScript |
| Outils d'observation | `busctl`, `gdbus`, `dbus-monitor`, **d-spy**, `gsettings`, `dconf`, **dconf-editor** | — |

## Pourquoi D-Bus et GSettings ensemble ?
Ils vivent dans la **même bibliothèque** (GIO), tournent dans la **même boucle principale** (GLib, vue au cours « écran », J3 et P2) et se **servent l'un de l'autre** : dconf écrit ses réglages en appelant un service D-Bus. Comprendre l'un, c'est comprendre la moitié de l'autre.

## Quel outil pour quel besoin ?
| Besoin | Outil |
|---|---|
| Demander à un autre programme d'**agir** | méthode D-Bus |
| Être **prévenu** d'un événement (batterie, réseau, veille) | signal D-Bus |
| Garder un **réglage durable**, partagé, observable | GSettings / dconf |
| Transmettre un **gros volume** ou un fichier | descripteur passé par socket (`h` en D-Bus), ou fichier partagé |
| Faire réagir deux **parties du même programme** | signaux GObject (cours GTK) |

## Plan
**Socle** : 01 Linux et la communication entre processus (tubes, sockets, descripteurs)
**JavaScript** : J1 le bureau comme ensemble de services · J2 GSettings en GJS · J3 signaux D-Bus et boucle · J4 extension qui coopère (service, réglages, préférences)
**Python** : P1 les bus et un premier client · P2 appels asynchrones, signaux, propriétés · P3 publier son propre service · P4 dconf et GSettings, voyage complet d'un réglage, projet final

## Dans le dossier `python/exemples/`
Tous les exemples Python du cours y sont, **testés** sur un bus de session **privé** (`./lancer.sh`) : ils ne touchent ni à votre bureau ni à vos vrais réglages.

## Ce qui a été exécuté pour écrire ce cours
- **Exécuté et vérifié** (bus de session privé, GLib 2.80, PyGObject 3.48) : tout le code Gio/D-Bus/GSettings de la partie Python, le service, les clients, l'activation par fichier `.service`, les erreurs, le trajet d'un `gsettings set` capturé sur le bus, les backends `keyfile` et `memory`, les exemples du chapitre 01 et `brut.py`.
- **Non exécuté** : la fenêtre GTK4 du projet final de P4 (GTK4 absent de l'environnement de test) et tout le JavaScript de la partie J (pas de GJS ni de GNOME Shell). Leur syntaxe a été contrôlée, mais pas leur comportement : à tester chez vous, et à corriger si votre version de GNOME diffère.

## Conseil de lecture
Lire 00 et 01, puis la partie Python ; la partie JavaScript montre **le même mécanisme vu depuis le bureau**. Garder un terminal ouvert avec `busctl --user monitor` : voir passer les messages vaut mieux que dix pages d'explication.
