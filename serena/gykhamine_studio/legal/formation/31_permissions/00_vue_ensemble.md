# 00 — Les permissions Linux : vue d'ensemble

Langage principal : **C** (Linux, glibc). Langage d'appui : **Python** (pour l'interface et l'orchestration) et **shell** (pour observer et vérifier).

## L'idée
Quand un programme s'exécute, le noyau se pose une seule question à chaque opération sensible (ouvrir un fichier, écouter sur un port, envoyer un signal, monter un disque) : **« ce processus a-t-il le droit ? »** Tout ce cours explique **comment le noyau répond**, et **qui décide qu'un processus a, ou non, ces droits** : `sudo`, `sudoers`, **Polkit**, **PAM**, les **capabilities**.

Pour **implémenter** (lancer du code, compiler, installer, démarrer un service) sans tout exécuter en `root`, il faut comprendre ces couches **dans l'ordre**. Chacune s'appuie sur la précédente.

## Une distinction à graver : authentification, autorisation, exécution
| Étape | Question | Qui répond | Exemple |
|---|---|---|---|
| **Authentification** | « Es-tu bien celui que tu prétends ? » | **PAM** (mot de passe, empreinte, clé) | saisie du mot de passe |
| **Autorisation** | « As-tu le droit de faire **ceci** ? » | **sudoers**, **Polkit**, ou le noyau (mode, capabilities) | `alice ALL=(root) /usr/bin/systemctl` |
| **Exécution** | « Comment obtenir ces droits **le temps de l'action** ? » | **setuid**, `setresuid`, capabilities, `execve` | le processus passe en `euid = 0` |

Le noyau, lui, **ne connaît ni sudo ni Polkit**. Il ne voit que des **identités** (uid, gid) et des **capabilities** attachées au processus. `sudo` et Polkit sont des programmes qui **décident**, puis **obtiennent du noyau** une identité plus puissante pour le compte de quelqu'un.

## La carte des couches, du noyau à votre commande
| Couche | Mécanisme | Rôle | README |
|---|---|---|---|
| Noyau | **identités** : uid, gid, groupes, `struct cred` | « qui est ce processus ? » | 01 |
| Noyau | **permissions de fichiers** : mode, propriétaire, ACL, `mount` | « ce fichier est-il accessible ? » | 02 |
| Noyau | **setuid / setgid** et `execve` | un programme qui s'exécute avec **les droits de son propriétaire** | 03 |
| Noyau | **capabilities** | découper les pouvoirs de `root` en 40+ droits | 04 |
| Espace utilisateur | **PAM** | prouver son identité, ouvrir une session | 05 |
| Espace utilisateur | **sudo / sudoers** | « cet utilisateur peut lancer cette commande en tant que… » | 06 |
| Espace utilisateur | **Polkit** (service D-Bus) | « cette **action** est-elle permise à ce **sujet** ? » | 07, 08 |
| Noyau + espace utilisateur | **no_new_privs, namespaces, seccomp, cgroups, LSM** | **restreindre** un code qu'on exécute | 09 |
| Synthèse | pièges, outil de diagnostic, projet final | tout assembler | 10 |

## Deux modèles de pensée très différents
| | **sudo** | **Polkit** |
|---|---|---|
| Unité d'autorisation | une **commande** (chemin + arguments) | une **action** nommée (`org.exemple.installer`) |
| Qui exécute | `sudo` lance la commande **sous une autre identité** | **un service déjà privilégié** exécute l'action pour vous |
| Configuration | `/etc/sudoers`, `/etc/sudoers.d/` | fichiers `.policy` (XML) + règles JavaScript `.rules` |
| Interface | terminal (mot de passe en texte) | **agent d'authentification graphique** de la session |
| Pour qui | administrateurs, scripts | **applications graphiques**, bureau, services |
| Piège type | arguments, variables d'environnement, jokers | confiance accordée au mauvais **sujet** (processus) |

`pkexec` est le pont : une commande lancée **à la manière de sudo**, mais décidée **par Polkit**.

## Le principe qui guide tout le reste : le moindre privilège
> Un code ne doit détenir **que** les droits nécessaires à **ce qu'il fait maintenant**, **le temps qu'il en a besoin**.

Conséquences concrètes, développées plus loin :
1. Ne pas lancer toute une application (interface, éditeur, navigateur) en `root` : **élever seulement l'opération** qui l'exige (Polkit, helper dédié).
2. Un helper privilégié fait **une chose**, vérifie **tout** ce qu'on lui envoie, et **abaisse** ses droits dès que possible.
3. Du code **non fiable** (un script que l'utilisateur lance, un programme qu'on compile) s'exécute avec **moins** de droits que son lanceur (README 09).

## Attention aux homonymes
| Mot | Signification selon le contexte |
|---|---|
| **root** | l'utilisateur d'uid 0 **ou** « un processus qui a toutes les capabilities » (pas toujours la même chose) |
| **droit / permission** | bits `rwx` d'un fichier (02) **ou** capability (04) **ou** autorisation Polkit (07) |
| **session** | session **PAM** (05) **ou** session **logind** (graphique/ssh) **ou** session du **bus** D-Bus |
| **élévation** | passer à `euid = 0` (03) **ou** obtenir une capability (04) **ou** obtenir une autorisation Polkit (07) |
| **sudo / su / pkexec / doas / run0** | cinq façons d'exécuter sous une autre identité ; décisions prises par des moteurs **différents** |
| **groupe** | groupe Unix (`/etc/group`) **ou** groupe de processus **ou** groupe de contrôle cgroup |

## Plan
01 identités et credentials · 02 permissions de fichiers · 03 setuid, execve, abaisser/élever · 04 capabilities · 05 PAM et authentification · 06 sudo et sudoers · 07 Polkit : architecture, actions, règles · 08 Polkit dans le code (C, Python, pkexec) · 09 exécuter du code en sécurité · 10 synthèse, pièges, projet final

## Conseil de lecture
Dans l'ordre. 01 à 04 sont les **briques du noyau** ; 05 à 08 sont les **décideurs** de l'espace utilisateur ; 09 apprend à **restreindre** ; 10 assemble tout et fournit un outil qui **affiche les droits réels** d'un processus.

## Mise en place pour les exercices
```bash
sudo apt install build-essential libcap-dev libpam0g-dev libpolkit-gobject-1-dev policykit-1 acl strace    # Debian / Ubuntu
sudo dnf install gcc make libcap-devel pam-devel polkit-devel acl strace                                    # Fedora
```
Faire les essais **dans une machine virtuelle ou un conteneur jetable** : on y manipule des fichiers `sudoers` et des programmes `setuid`, qu'une erreur peut rendre inutilisables (ou dangereux).
