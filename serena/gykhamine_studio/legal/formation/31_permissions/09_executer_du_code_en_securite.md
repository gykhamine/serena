# 09 — Exécuter du code en sécurité : réduire les droits au lieu de les élever

## Le renversement de perspective
Les chapitres 03 à 08 expliquent comment **obtenir** des privilèges. Pour **exécuter du code** (un script, un programme compilé, un serveur de test, le résultat d'une génération automatique), la bonne question est **l'inverse** :
> De quoi ce code a-t-il **besoin** ? Tout le reste doit lui être **retiré**.

Du code **qu'un utilisateur écrit et lance sur son propre compte** n'exige **aucune** élévation : il peut tout ce que l'utilisateur peut. Les privilèges ne servent que pour **quelques opérations bien identifiées**. Et du code **venu d'ailleurs** (téléchargé, généré, fourni par un tiers) doit s'exécuter avec **moins** de droits que celui qui le lance.

## Ce dont on a vraiment besoin, opération par opération
| Je veux… | Il n'est **pas** nécessaire d'être root. Faire plutôt… |
|---|---|
| lancer un script ou un programme de l'utilisateur | **rien** : lancer sous son compte |
| écouter sur un port < 1024 | `CAP_NET_BIND_SERVICE` (04), **ou** `sysctl net.ipv4.ip_unprivileged_port_start=80` (tous les utilisateurs), **ou** activation par socket systemd |
| démarrer/arrêter **un** service | règle **Polkit** sur `org.freedesktop.systemd1.manage-units` (07) ou règle **sudoers** précise (06) |
| installer un paquet | **helper** + action Polkit (08) |
| lire les journaux | appartenir à `systemd-journal` (ou `adm`), **sans** root |
| accéder à un port série, une carte | groupe `dialout`, ou règle **udev** `TAG+="uaccess"` : accès pour l'utilisateur **connecté** |
| monter une clé USB | `udisks2` + Polkit (déjà en place sur les bureaux) |
| capturer du réseau | `CAP_NET_RAW` + `CAP_NET_ADMIN` sur **l'outil**, pas sur la personne |
| modifier un fichier système | `sudoedit` (06) ou un helper qui **valide** le contenu |

### Appartenances de groupe **équivalentes à root**
| Groupe | Pourquoi c'est root en pratique |
|---|---|
| `sudo`, `wheel`, `admin` | par construction |
| `docker` | on peut monter `/` dans un conteneur et le modifier |
| `disk` | accès brut aux disques : lecture/écriture de **tout** |
| `lxd`, `libvirt` (selon configuration) | création de machines/conteneurs avec accès à l'hôte |
| `shadow` | lecture des hachages de mots de passe |
| `adm` | lecture de nombreux journaux (peuvent contenir des secrets) |

Ajouter quelqu'un à l'un de ces groupes **n'est pas un petit droit** : c'est **le droit d'administration, sans journal ni contrôle**.

## Les barrières, de la plus simple à la plus complète
| Barrière | Ce qu'elle empêche | Où la configurer |
|---|---|---|
| **Compte dédié** (uid sans droits) | toucher aux fichiers de l'utilisateur ou du système | `setresuid` (03) ; `useradd --system` |
| **`no_new_privs`** | regagner des droits par setuid / file capabilities / sudo | `prctl` ; `NoNewPrivileges=yes` |
| **Ensemble bounding** vidé | toute capability, **même via un binaire setuid** | `prctl(PR_CAPBSET_DROP)` ; `CapabilityBoundingSet=` |
| **`rlimit`** | épuiser CPU, mémoire, fichiers, processus | `setrlimit` ; `LimitCPU=`… |
| **cgroups** | idem, **et** pour tout l'arbre de processus | `systemd-run -p MemoryMax=…` |
| **Espaces de noms** | voir ou toucher les processus, le réseau, les montages de l'hôte | `unshare`, `clone`, `bwrap` |
| **`chroot` / `pivot_root` / montages** | voir le reste du système de fichiers | espaces de noms de montage |
| **seccomp** | utiliser certains **appels système** | `libseccomp` ; `SystemCallFilter=` |
| **LSM** (AppArmor, SELinux, Landlock) | accéder à des chemins/ressources non listés | profils ; `landlock_*` |

Chaque couche **ajoute** une restriction ; aucune n'en retire. **Les combiner** est la règle : un code compromis doit franchir **toutes** les barrières.

## Un exécuteur borné en C
Voici le noyau d'un « bac à sable minimal » : il lance un programme sous un compte sans droits, avec limites, nouveau groupe de processus, délai maximal et `no_new_privs`.
```c
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <signal.h>
#include <grp.h>
#include <pwd.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/wait.h>

static void limite(int ressource, rlim_t v)
{
    struct rlimit r = { v, v };
    if (setrlimit(ressource, &r) != 0) { perror("setrlimit"); _exit(125); }
}

/* Lance « chemin argv » sous le compte « nom », avec limites. Renvoie le code de sortie, ou 128+signal. */
int executer_borne(const char *nom, const char *dossier, const char *chemin, char *const argv[], unsigned secondes)
{
    struct passwd *pw = getpwnam(nom);
    if (!pw) return -1;

    pid_t p = fork();
    if (p < 0) return -1;
    if (p == 0) {
        setsid();                                        /* nouveau groupe : on pourra tout tuer d'un coup */
        prctl(PR_SET_PDEATHSIG, SIGKILL);                /* si le parent meurt, l'enfant meurt */

        limite(RLIMIT_CPU,    secondes);                 /* temps CPU */
        limite(RLIMIT_AS,     512UL << 20);              /* 512 Mio de memoire virtuelle */
        limite(RLIMIT_FSIZE,  64UL << 20);               /* fichier cree <= 64 Mio */
        limite(RLIMIT_NPROC,  64);                       /* anti « fork bomb » (compte par uid reel) */
        limite(RLIMIT_NOFILE, 256);
        limite(RLIMIT_CORE,   0);                        /* pas de core dump */

        if (chdir(dossier) != 0) { perror("chdir"); _exit(125); }
        closefrom(3);

        /* abaisser definitivement (README 03) : groupes -> gid -> uid, retour verifie */
        if (initgroups(pw->pw_name, pw->pw_gid) || setresgid(pw->pw_gid, pw->pw_gid, pw->pw_gid)
            || setresuid(pw->pw_uid, pw->pw_uid, pw->pw_uid)) { perror("identite"); _exit(125); }
        if (setuid(0) == 0) _exit(125);
        prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0);

        char *envp[] = { "PATH=/usr/bin:/bin", "LANG=C.UTF-8", "HOME=/nonexistent", NULL };
        execve(chemin, argv, envp);
        _exit(127);
    }

    /* parent : delai maximal « mur » (le CPU ne compte pas l'attente) */
    for (unsigned t = 0; t < (secondes + 2) * 10; t++) {      /* delai « mur » un peu plus long que la limite CPU */
        int st;
        pid_t r = waitpid(p, &st, WNOHANG);
        if (r == p) return WIFEXITED(st) ? WEXITSTATUS(st) : 128 + WTERMSIG(st);
        usleep(100000);
    }
    killpg(p, SIGKILL);                                  /* tue tout le groupe */
    int st; waitpid(p, &st, 0);
    return 124;                                          /* convention « timeout » */
}

int main(void)
{
    char *a1[] = { "/usr/bin/id", NULL };
    printf("id        -> %d\n", executer_borne("nobody", "/tmp", "/usr/bin/id", a1, 5));
    char *a2[] = { "/usr/bin/sleep", "30", NULL };
    printf("sleep 30  -> %d (attendu 124)\n", executer_borne("nobody", "/tmp", "/usr/bin/sleep", a2, 2));
    char *a3[] = { "/usr/bin/sh", "-c", "while :; do :; done", NULL };
    printf("boucle    -> %d (attendu 137 = 128+SIGKILL, envoye par le noyau a la limite CPU)\n", executer_borne("nobody", "/tmp", "/usr/bin/sh", a3, 2));
    char *a4[] = { "/usr/bin/grep", "NoNewPrivs", "/proc/self/status", NULL };
    printf("statut    -> %d (la ligne ci-dessus doit dire 1)\n", executer_borne("nobody", "/tmp", "/usr/bin/grep", a4, 5));
    return 0;
}
```
Résultat réel (lancé en root) :
```
uid=65534(nobody) gid=65534(nogroup) groups=65534(nogroup)
NoNewPrivs:	1
id        -> 0
sleep 30  -> 124 (attendu 124)
boucle    -> 137 (attendu 137 = 128+SIGKILL, envoye par le noyau a la limite CPU)
statut    -> 0 (la ligne ci-dessus doit dire 1)
```
Ce qu'il faut remarquer :
- **`setsid()` + `killpg()`** : le programme lancé peut avoir lancé des **petits-enfants** ; tuer **seulement** le PID laisse des orphelins qui continuent. On tue **tout le groupe**.
- **`PR_SET_PDEATHSIG`** : si l'exécuteur meurt, l'enfant n'est pas laissé en liberté.
- **Deux horloges** : `RLIMIT_CPU` compte le temps **de calcul** ; un programme bloqué en attente ne le consomme pas. Il faut **aussi** un **délai mur** (ici la boucle de `waitpid`).
- **Quitter dans l'enfant avec `_exit`**, jamais `exit` (qui exécuterait les fonctions de sortie **du parent** : tampons, fichiers).
- **`RLIMIT_AS` casse certains environnements** (JVM, Go, navigateurs réservent beaucoup d'espace virtuel) : prendre un cgroup (`MemoryMax`) pour ceux-là.
- **`RLIMIT_NPROC`** est compté **par uid réel**, tous processus confondus : un compte partagé par plusieurs lancements se bloque mutuellement ; un uid **différent par exécution** (`DynamicUser=`) est plus robuste.
- Ce programme **doit être lancé en root** (pour changer d'identité) : **il ne faut donc pas l'exposer** à un utilisateur ordinaire sans validation de ce qu'il peut lui demander (README 08).

## Les espaces de noms : donner à un code **sa propre vue** du système
| Espace | Isole | Option `unshare` |
|---|---|---|
| **user** | les uid : « root » **dans** la boîte ≠ root de l'hôte | `--user --map-root-user` |
| **pid** | la liste des processus : le premier est le PID 1 | `--pid --fork --mount-proc` |
| **net** | le réseau : seulement une boucle locale | `--net` |
| **mount** | les montages | `--mount` |
| **ipc**, **uts** | mémoire partagée System V ; nom de la machine | `--ipc`, `--uts` |
| **cgroup**, **time** | racine des cgroups ; horloges | `--cgroup`, `--time` |

Essais sans danger (réels, vérifiés) :
```bash
unshare --user --map-root-user --pid --fork --mount-proc sh -c 'echo "pid dans la boite : $$"; ls /proc | grep -c "^[0-9]"'
# pid dans la boite : 1        ← 3 entrées seulement dans /proc : le reste du système est invisible
unshare --user --map-root-user --net cat /proc/net/dev
# seule l'interface « lo » apparaît : aucun accès au réseau de l'hôte
```
Un **espace utilisateur** donne l'**apparence** de root et les capabilities **à l'intérieur** (README 04), sans aucun droit au-dehors. Cela **permet** à un programme ordinaire de se créer sa boîte **sans privilège**. Mais il **élargit** la surface d'attaque du noyau : plusieurs distributions le **restreignent** pour les utilisateurs ordinaires (par exemple Ubuntu récent, via AppArmor) ; si `unshare --user` échoue avec « Operation not permitted », c'est probablement cela, et non un défaut du code.

En C : `unshare(CLONE_NEWUSER | CLONE_NEWNS | CLONE_NEWPID | CLONE_NEWNET)` ou `clone3`, puis **écrire** `/proc/self/uid_map`, `/proc/self/gid_map` (et `deny` dans `setgroups` **avant** `gid_map`).

### L'outil prêt à l'emploi : `bwrap` (bubblewrap)
Utilisé par Flatpak. Une boîte en une ligne :
```bash
bwrap --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
      --proc /proc --dev /dev --tmpfs /tmp \
      --bind "$PWD/projet" /projet --chdir /projet \
      --unshare-all --die-with-parent --new-session \
      /usr/bin/python3 script.py
```
Le code voit le **système en lecture seule**, **un seul dossier inscriptible**, **pas de réseau** (`--unshare-all` ; ajouter `--share-net` pour l'autoriser), et **meurt** avec son parent. `--new-session` empêche l'**injection de frappes** dans le terminal.

## seccomp : choisir les appels système permis
Le **noyau** est la seule porte d'un programme vers le monde (fichiers, réseau, processus). **seccomp** filtre ces **appels système** par un petit programme : autoriser, refuser avec une erreur, ou **tuer**.
```c
#include <seccomp.h>                        /* gcc prog.c -lseccomp */

scmp_filter_ctx f = seccomp_init(SCMP_ACT_ERRNO(EPERM));          /* défaut : refuser */
int permis[] = { SCMP_SYS(read), SCMP_SYS(write), SCMP_SYS(exit), SCMP_SYS(exit_group),
                 SCMP_SYS(brk), SCMP_SYS(mmap), SCMP_SYS(munmap), SCMP_SYS(fstat),
                 SCMP_SYS(rt_sigreturn), SCMP_SYS(close) };
for (size_t i = 0; i < sizeof permis / sizeof *permis; i++)
    seccomp_rule_add(f, SCMP_ACT_ALLOW, permis[i], 0);
seccomp_load(f);                                                   /* définitif, hérité par les enfants */
seccomp_release(f);
```
(Cet extrait n'a pas été compilé ici : `libseccomp` n'était pas installée ; il suit `man seccomp_init`.)

Points à connaître :
- charger un filtre **sans** `CAP_SYS_ADMIN` **exige `no_new_privs`** (c'est donc sa place naturelle) ;
- **la liste blanche** d'un vrai programme est **longue** (le chargeur dynamique, la libc, le langage appellent des dizaines d'appels). On part d'un profil existant (**`SystemCallFilter=@system-service`** dans systemd, profils de Docker/Podman, de Chromium) et on **retire** ;
- `SCMP_ACT_ERRNO(EPERM)` laisse le programme **réagir** ; `SCMP_ACT_KILL_PROCESS` est plus strict mais rend le **diagnostic** difficile ; `SCMP_ACT_LOG` **journalise** sans bloquer (mise au point) ;
- seccomp filtre **l'appel**, pas **ses arguments pointeurs** (on ne peut pas dire « `open` seulement sous `/projet` ») : pour des **chemins**, utiliser **Landlock** ou un espace de montage.

## Landlock : confinement de fichiers **sans privilège**
Disponible depuis Linux 5.13 (activé selon la distribution) : un processus ordinaire s'**auto-restreint** à certains répertoires, en lecture ou en écriture, **définitivement** pour lui et ses descendants.
```
landlock_create_ruleset → landlock_add_rule (un dossier + droits) → landlock_restrict_self
```
Pas de configuration d'administrateur, pas de racine : c'est l'outil idéal pour **un éditeur ou un exécuteur** qui veut dire « ce code ne lit et n'écrit que **dans le projet** ». Prérequis : `no_new_privs`. Vérifier le support : `cat /sys/kernel/security/lsm` (la liste doit contenir `landlock`).

## cgroups : plafonner **l'arbre entier** de processus
```bash
systemd-run --user --scope -p MemoryMax=512M -p TasksMax=64 -p CPUQuota=50% ./programme
```
`MemoryMax` : dépassement = le noyau **tue** (OOM) dans ce cgroup seulement ; `TasksMax` : limite de processus/fils **de l'arbre** (contrairement à `RLIMIT_NPROC`) ; `CPUQuota` : part de processeur.

## `systemd-run` : l'exécuteur isolé **déjà fait**
Pour **lancer une commande** avec bonne partie des barrières précédentes, sans écrire de C :
```bash
sudo systemd-run --wait --collect --pipe \
    -p DynamicUser=yes -p NoNewPrivileges=yes \
    -p ProtectSystem=strict -p ProtectHome=yes -p PrivateTmp=yes -p PrivateDevices=yes \
    -p PrivateNetwork=yes -p MemoryMax=512M -p TasksMax=64 -p RuntimeMaxSec=30 \
    /usr/local/bin/programme argument
```
| Propriété | Effet |
|---|---|
| `DynamicUser=yes` | un **uid temporaire** créé pour cette exécution seulement |
| `NoNewPrivileges=yes` | `no_new_privs` |
| `ProtectSystem=strict` | **tout** le système de fichiers en lecture seule (sauf `/dev`, `/proc`, `/sys`) |
| `ProtectHome=yes` | `/home`, `/root` invisibles |
| `PrivateTmp=yes` | `/tmp` **propre** à cette exécution |
| `PrivateNetwork=yes` | aucun réseau |
| `RuntimeMaxSec=30` | **tué** au bout de 30 secondes |
| `--wait --collect --pipe` | attendre la fin, nettoyer l'unité, relayer entrée/sortie |

Tout cela est **gratuit** pour les services de **votre application** : un `.service` bien **durci** passe de « tout est permis » à presque rien. La note de sécurité d'une unité : `systemd-analyze security monapp-aide.service` (liste chaque protection manquante avec une **exposition** chiffrée).

Les utilisateurs ordinaires peuvent aussi utiliser `systemd-run --user` : les propriétés qui exigent un privilège (`DynamicUser`, `PrivateNetwork` sans espace utilisateur…) peuvent alors être **refusées** ; essayer et lire le message.

## Un conteneur est une composition de tout cela
`docker`, `podman`, `bwrap`, `systemd-nspawn` : **espaces de noms + cgroups + seccomp + capabilities réduites + LSM**. **`podman` sans daemon, en mode « rootless »**, évite le principal défaut de `docker` (un démon root accessible à un groupe). Si l'application doit exécuter du code externe, **`bwrap` ou `podman --rm --network=none --read-only --cap-drop=ALL --security-opt no-new-privileges`** est un point de départ **raisonnable** : mieux vaut s'appuyer sur un outil éprouvé que **réécrire** tout cela.

## Ce que **ne** fait **pas** un bac à sable
- Un **compte sans droits** n'empêche **pas** de lire ce qui est **lisible par tous** (`/etc/passwd`, `/usr`, `/proc` partiel) ni d'ouvrir **le réseau**.
- Un code qui s'exécute **peut épuiser le disque** (quota, `RLIMIT_FSIZE` par fichier seulement) ; `PrivateTmp`/`tmpfs` + taille limite.
- **Aucune** de ces couches ne protège contre une **faille du noyau**. La défense en profondeur **réduit** la probabilité et l'impact, elle ne la supprime pas.
- L'**exécution d'un code utilisateur n'est pas confidentielle** : il voit **les variables d'environnement** qu'on lui passe : **ne jamais** y mettre de secret (jetons, clés) hérités du parent ; **construire** l'environnement (03).

## Checklist de l'exécution de code
1. Compte **non privilégié** (ou `DynamicUser`).
2. **`no_new_privs`** posé **avant** l'`execve`.
3. **Ensemble bounding vide** si on a gardé des capabilities.
4. **Limites** : CPU, mémoire, fichiers, processus, **délai mur**.
5. **Nouveau groupe/session** ; tuer **le groupe** à l'échéance.
6. **Environnement construit**, pas hérité ; **chemin absolu** ; **aucun shell**.
7. **Descripteurs** : `O_CLOEXEC`, `closefrom`.
8. **Répertoire de travail** dédié et jetable ; `/tmp` privé.
9. **Réseau** coupé par défaut ; ouvert **volontairement**.
10. **Journaliser** qui a lancé quoi, avec quelles limites, et le **code de sortie**.

## À retenir
Exécuter du code = **retirer** des droits, pas en ajouter. Un compte dédié, **`no_new_privs`**, des **limites**, un **délai mur**, un **groupe de processus** tuable, un **environnement construit** : c'est le **minimum**. Au-delà : espaces de noms (`bwrap`), **seccomp**, **Landlock**, **cgroups** — ou simplement **`systemd-run`** avec les bonnes propriétés.

## Exercices
1. Lance `./bac` en root. Remplace `nobody` par ton compte : que se passe-t-il, pourquoi ? (Indice : README 01, `setresuid`.)
2. Remplace la boucle infinie par un programme qui alloue de la mémoire sans fin : quelle limite agit, et quel signal ou code observes-tu ?
3. Exécute `systemd-analyze security` sur un service existant, puis réécris son `.service` pour améliorer le score.
4. Avec `unshare --user --map-root-user`, lance `id` puis essaie d'écrire dans `/etc/hosts` : pourquoi « root » ne peut-il pas ?
