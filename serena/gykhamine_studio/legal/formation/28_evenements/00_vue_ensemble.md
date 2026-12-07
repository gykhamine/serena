# 00 — Les événements : vue d'ensemble

Langage principal : **Python** (PyGObject). Langage d'appui : **JavaScript** (GJS, utilisé par GNOME Shell) pour les événements du bureau.

## L'idée
Un **événement** est « quelque chose vient de se produire » : une touche pressée, un fichier créé, un paquet reçu, une fenêtre ouverte, une minute écoulée. Un programme graphique ne tourne pas « d'un bout à l'autre » : il **attend** des événements et **réagit**.

## Deux façons de savoir qu'il s'est passé quelque chose
| Méthode | Principe | Défaut |
|---|---|---|
| **Sondage** (*polling*) | demander sans cesse « y a-t-il du nouveau ? » | consomme du CPU, réaction retardée |
| **Événementiel** | s'endormir ; **être réveillé** par le système | demande une architecture (boucle, rappels) |

Tout ce cours porte sur la seconde : c'est ce qui permet à une interface de consommer **0 % de CPU au repos** et de réagir en quelques millisecondes.

## Le modèle commun à toutes les couches
```
 SOURCE  ─── produit ───►  ÉVÉNEMENT  ─── livré par ───►  BOUCLE  ─── appelle ───►  GESTIONNAIRE
 (matériel, noyau,                      (descripteur,       (attend,                  (votre fonction,
  autre programme, timer)                message, signal)    distribue)                « callback »)
```
Cinq mots à retenir : **source**, **événement**, **boucle**, **gestionnaire** (*handler*, *callback*), **abonnement** (*connect*).

## La carte des événements, du matériel à votre fonction
| Couche | Mécanisme | Exemple | README |
|---|---|---|---|
| Matériel → noyau | **interruption** | touche, paquet réseau, timer | 01 |
| Noyau → processus | **descripteur + epoll**, **inotify**, **signaux Unix** | fichier modifié, `SIGTERM` | 01, 02 |
| Dans le processus | **boucle principale GLib** | minuteur, tâche différée | 03 |
| Entre objets | **signaux GObject**, **propriétés** (`notify`) | `clicked`, `notify::label` | 04 |
| Entrées utilisateur | **événements GDK/GTK**, contrôleurs | clic, clavier, glisser | 05 |
| Bureau | **événements GNOME Shell / Mutter / Clutter** | nouvelle fenêtre, aperçu | 06 |
| Entre programmes | **D-Bus** (signaux et appels) | mise en veille, notification | 07 |
| Services du système | **Gio** : fichiers, réglages, réseau, disques | `GSettings changed::` | 08 |

## Un seul principe sous tous les noms
Qu'on parle de « signal », d'« événement », de « notification » ou de « message », c'est toujours : **s'abonner** (donner une fonction), puis **être appelé** quand la source déclenche. Les différences sont dans **qui** produit l'événement, **comment** il est transporté, et **dans quel fil** votre fonction est appelée.

## Attention aux homonymes
| Mot | Signification selon le contexte |
|---|---|
| **Signal Unix** (`SIGTERM`) | notification du **noyau** à un **processus** (README 02) |
| **Signal GObject** (`clicked`) | appel de fonctions entre **objets** d'un même programme (README 04) |
| **Signal D-Bus** | message de diffusion entre **programmes** (README 07) |
| **Événement GDK** | message de **Wayland** transformé par GTK (README 05) |
Quatre mécanismes **distincts**, qui se ressemblent par le vocabulaire seulement.

## Plan
01 événements du noyau · 02 signaux Unix · 03 boucle principale GLib · 04 signaux et propriétés GObject · 05 événements GTK · 06 événements GNOME Shell · 07 D-Bus · 08 événements Gio (fichiers, réglages, réseau) · 09 synthèse, pièges, projet final

## Conseil de lecture
Dans l'ordre. 01 à 04 donnent les **briques** ; 05 à 08 les **applications** ; 09 les assemble et propose un outil pour observer tous ces événements.
