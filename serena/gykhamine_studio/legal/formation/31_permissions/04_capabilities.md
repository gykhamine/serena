# 04 — Les capabilities : découper les pouvoirs de root

## Le problème
Historiquement, Unix n'a que deux catégories : **root** (peut tout) et **les autres**. Pour qu'un programme écoute sur le port 80, il lui fallait **tous** les pouvoirs de root, alors qu'un seul lui servait. Les **capabilities** (Linux ≥ 2.2, modèle actuel depuis 2.6.24) **découpent** ce pouvoir en une quarantaine de droits **indépendants**, que l'on accorde **un par un**.

> Sous Linux, ce qui rend root puissant, ce n'est pas l'uid 0 : ce sont les **capabilities** qu'un processus d'uid 0 reçoit **par défaut**. L'uid 0 n'est plus qu'un moyen de les obtenir.

## Les plus importantes
| Capability | Autorise | Danger |
|---|---|---|
| `CAP_NET_BIND_SERVICE` | écouter sur un port < 1024 | faible |
| `CAP_NET_RAW` | sockets bruts, `ping`, capture de paquets | moyen (usurpation) |
| `CAP_NET_ADMIN` | configurer interfaces, routes, pare-feu | élevé |
| `CAP_DAC_OVERRIDE` | **ignorer** les droits rwx des fichiers | **très élevé** |
| `CAP_DAC_READ_SEARCH` | ignorer les droits de **lecture** et de traversée | élevé (lire tout `/etc/shadow`) |
| `CAP_CHOWN` / `CAP_FOWNER` | changer le propriétaire / agir comme propriétaire | élevé |
| `CAP_SETUID` / `CAP_SETGID` | prendre **n'importe quelle** identité | **équivaut à root** |
| `CAP_KILL` | signaler n'importe quel processus | moyen |
| `CAP_SYS_PTRACE` | tracer/lire la mémoire de n'importe quel processus | **équivaut à root** |
| `CAP_SYS_CHROOT` | `chroot` | moyen |
| `CAP_SYS_NICE` | priorités, ordonnanceur temps réel | faible |
| `CAP_SYS_TIME` | modifier l'horloge | moyen |
| `CAP_SETPCAP` | modifier les capabilities de processus | élevé |
| `CAP_SETFCAP` | poser des **capabilities de fichier** | **élevé** |
| `CAP_SYS_MODULE` | charger un module noyau | **équivaut à root** |
| `CAP_SYS_ADMIN` | **le fourre-tout** : `mount`, espaces de noms, plus de cent opérations | **quasi root** |
| `CAP_BPF`, `CAP_PERFMON` | eBPF, mesures de performance (découpées hors de SYS_ADMIN) | moyen |
| `CAP_CHECKPOINT_RESTORE` | checkpoint/restore | moyen |

Liste complète : `man 7 capabilities`. Numéros : `CAP_CHOWN`=0 … `CAP_CHECKPOINT_RESTORE`=40.

Règle de prudence : **dès qu'on accorde `CAP_SYS_ADMIN`, `CAP_SETUID`, `CAP_SYS_PTRACE`, `CAP_DAC_OVERRIDE` ou `CAP_SYS_MODULE`, on a pratiquement donné root.** Avant d'en accorder une, se demander : « puis-je, avec elle, **récupérer** les autres ? »

## Les cinq ensembles d'un processus
| Ensemble | Rôle |
|---|---|
| **Permitted** (P) | **plafond** : ce que le processus **peut** utiliser ou activer |
| **Effective** (E) | ce qui est **réellement testé** par le noyau à chaque opération |
| **Inheritable** (I) | ce qui peut être **transmis** à un programme exécuté (sous conditions) |
| **Bounding** (B) | **plafond absolu** pour les `execve` : une capability absente de B ne reviendra jamais |
| **Ambient** (A) | hérité **sans condition** à l'`execve` d'un programme non privilégié (Linux ≥ 4.3) |

Un processus peut **retirer** à volonté des capabilities de P et E (**c'est la bonne pratique après usage**), mais **ne peut jamais en ajouter** à P. Ajouter à I ou A exige déjà de les avoir dans P (et dans I, pour A).

## Voir les capabilities
```bash
grep Cap /proc/self/status
# CapInh: 0000000000000000
# CapPrm: 000001ffffffffff        ← root : toutes
# CapEff: 000001ffffffffff
# CapBnd: 000001ffffffffff
# CapAmb: 0000000000000000
capsh --decode=0000000000000400        # → 0x…400 = cap_net_bind_service
capsh --print                          # vue lisible du processus courant
getpcaps $$                            # capabilities d'un PID
```
Un masque est un nombre : le **bit n** correspond à la capability n°n. `0x400` = bit 10 = `NET_BIND_SERVICE`.

## Les capabilities de **fichier** : un « setuid sans root »
On peut attacher des capabilities à un **exécutable** (attribut étendu `security.capability`).
```bash
sudo setcap 'cap_net_bind_service=+ep' /usr/local/bin/monserveur
getcap /usr/local/bin/monserveur
# /usr/local/bin/monserveur cap_net_bind_service=ep
sudo setcap -r /usr/local/bin/monserveur         # retirer
```
Les lettres : `e` effective, `p` permitted, `i` inheritable. **Tout utilisateur** qui lance `monserveur` obtient `CAP_NET_BIND_SERVICE` **et rien d'autre**. Le binaire reste d'uid normal : une faille dedans donne **un seul** pouvoir au lieu de tout root.

Limites :
- ne fonctionne **pas** sur les scripts (comme le setuid) ;
- **perdue** si le fichier est réécrit/copié sans ses attributs étendus (`cp` simple, `rsync` sans `-X`, certains gestionnaires de paquets) ;
- ignorée sous un montage **`nosuid`**, ou avec **`no_new_privs`** ;
- poser une capability de fichier exige `CAP_SETFCAP`.

## La règle de calcul à l'`execve`
À l'exécution d'un fichier, le noyau calcule les ensembles du **nouveau** programme (P′, E′, I′) à partir de ceux de l'ancien (P, I, A, B) et de ceux du **fichier** (F) :
```
P' (permitted)   = ( P(inheritable) ∩ F(inheritable) )  ∪  ( F(permitted) ∩ B )  ∪  A'
E' (effective)   = F(effective ? tous P' : aucun)  ∪  A'
I' (inheritable) = I
A' (ambient)     = ∅ si le fichier est privilégié (setuid/setgid/capabilities), sinon A
```
Cas particulier **root** : si le processus a un uid réel ou effectif nul, **I(fichier) et P(fichier) sont traités comme « tout »** et le bit effective comme levé, d'où « root a tout ». Ce comportement disparaît si l'on pose le drapeau `SECBIT_NOROOT`.

Ce qu'il faut retenir : pour qu'un **non-root** conserve une capability à travers un `execve`, il faut soit une **capability de fichier**, soit mettre la capability dans **Inheritable ET Ambient** avant l'`execve`.

## En C : modifier **ses propres** capabilities
Sans bibliothèque (appel noyau direct) — l'exemple « ouvrir le port 80 sans rester root » :
```c
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <pwd.h>
#include <grp.h>
#include <arpa/inet.h>
#include <sys/prctl.h>
#include <sys/socket.h>
#include <sys/syscall.h>
#include <linux/capability.h>

static int definir_caps(unsigned long long masque)       /* effective = permitted = masque, inheritable = 0 */
{
    struct __user_cap_header_struct h = { .version = _LINUX_CAPABILITY_VERSION_3, .pid = 0 };
    struct __user_cap_data_struct d[2];
    memset(d, 0, sizeof d);
    d[0].effective = d[0].permitted = (__u32)masque;
    d[1].effective = d[1].permitted = (__u32)(masque >> 32);
    return syscall(SYS_capset, &h, d);
}

int main(void)
{
    /* 1. en root : garder les capabilities malgre le changement d'uid */
    if (prctl(PR_SET_KEEPCAPS, 1, 0, 0, 0) != 0) { perror("KEEPCAPS"); return 1; }

    struct passwd *pw = getpwnam("nobody");
    if (!pw) return 1;
    if (initgroups(pw->pw_name, pw->pw_gid) || setresgid(pw->pw_gid, pw->pw_gid, pw->pw_gid)
        || setresuid(pw->pw_uid, pw->pw_uid, pw->pw_uid)) { perror("identite"); return 1; }

    /* 2. ne conserver QUE NET_BIND_SERVICE (bit 10) */
    if (definir_caps(1ULL << CAP_NET_BIND_SERVICE) != 0) { perror("capset"); return 1; }

    int s = socket(AF_INET, SOCK_STREAM, 0);
    struct sockaddr_in a = { .sin_family = AF_INET, .sin_port = htons(80), .sin_addr.s_addr = htonl(INADDR_LOOPBACK) };
    int r = bind(s, (struct sockaddr *)&a, sizeof a);
    printf("uid=%u, bind(80) : %s\n", getuid(), r == 0 ? "OK (capability suffisante)" : strerror(errno));

    /* 3. plus rien a garder */
    definir_caps(0);
    close(s);
    int s2 = socket(AF_INET, SOCK_STREAM, 0);
    a.sin_port = htons(81);
    r = bind(s2, (struct sockaddr *)&a, sizeof a);
    printf("apres abandon, bind(81) : %s\n", r == 0 ? "OK" : strerror(errno));
    return 0;
}
```
Lancé en root : `uid=65534, bind(80) : OK`, puis `bind(81) : Permission denied` — **le processus a abandonné toute capability**, et le simple port 81 redevient interdit à `nobody`.

**Pourquoi `PR_SET_KEEPCAPS` ?** Quand les trois uid passent de 0 à non-0, le noyau **efface** P et E (c'est la règle de sécurité du passage de root à non-root). `KEEPCAPS` suspend cet effacement **pour ce changement d'uid** ; on pose ensuite soi-même les capabilities voulues. (E, lui, est quand même vidé : d'où le `capset` final qui le remet.)

Avec **libcap** (plus lisible, `-lcap`) :
```c
#include <sys/capability.h>

cap_t c = cap_get_proc();
cap_value_t garder[] = { CAP_NET_BIND_SERVICE };
cap_clear(c);
cap_set_flag(c, CAP_PERMITTED, 1, garder, CAP_SET);
cap_set_flag(c, CAP_EFFECTIVE, 1, garder, CAP_SET);
if (cap_set_proc(c) != 0) perror("cap_set_proc");
cap_free(c);
```
Compiler : `gcc prog.c -lcap`. (Cet extrait n'a pas été compilé ici ; il suit l'API documentée dans `man cap_set_proc`.)

## Transmettre une capability à un programme lancé : l'**ambient**
Pour qu'un enfant non-root **hérite** de `CAP_NET_BIND_SERVICE` **sans** capability de fichier :
```c
/* le processus possède déjà la capability dans P (et la met dans I d'abord) */
/* … cap_set_flag(c, CAP_INHERITABLE, 1, v, CAP_SET); cap_set_proc(c); … */
prctl(PR_CAP_AMBIENT, PR_CAP_AMBIENT_RAISE, CAP_NET_BIND_SERVICE, 0, 0);
execv("/usr/local/bin/monserveur", argv);          /* l'enfant garde la capability, uid inchangé */
```
Équivalent en ligne de commande, que l'on peut **tester sans compiler** :
```bash
sudo setpriv --reuid=1000 --regid=1000 --clear-groups \
     --inh-caps=+net_bind_service --ambient-caps=+net_bind_service \
     python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",80)); print("port 80 ouvert")'
```
Sans les options de capability : `PermissionError: [Errno 13]`. Avec : `port 80 ouvert`.

## Réduire ce que **les enfants** peuvent jamais obtenir : l'ensemble **bounding**
```c
for (int c = 0; c <= CAP_LAST_CAP; c++)
    if (c != CAP_NET_BIND_SERVICE)
        prctl(PR_CAPBSET_DROP, c, 0, 0, 0);       /* exige CAP_SETPCAP ; irréversible */
```
Après cela, **aucun descendant** (même via un binaire setuid-root) ne pourra reprendre ces capabilities. Idéal pour lancer du code non fiable (README 09). Ligne de commande : `setpriv --bounding-set=-all …` ou `capsh --drop=…`.

## Les capabilities dans systemd : le chemin le plus simple
Dans un fichier `.service` :
```ini
[Service]
User=monservice
AmbientCapabilities=CAP_NET_BIND_SERVICE
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
NoNewPrivileges=yes
```
`AmbientCapabilities` donne la capability **malgré** l'uid non-root ; `CapabilityBoundingSet` interdit tout le reste ; `NoNewPrivileges=yes` pose `no_new_privs`. C'est **la** solution de production : le programme n'a même pas à manipuler les capabilities.

## `CAP_SYS_ADMIN` et les espaces de noms utilisateur
Dans un **espace de noms utilisateur** (README 09), un processus ordinaire peut devenir « root » **à l'intérieur** : il y possède **toutes** les capabilities, mais **seulement sur les ressources de cet espace** (ses montages, son réseau virtuel). Hors de l'espace, ces capabilities **n'ont aucun effet**. C'est le fondement des conteneurs **sans root**. Certaines distributions restreignent la création de tels espaces pour les utilisateurs ordinaires (par exemple via AppArmor sur Ubuntu récent) : à vérifier si un exemple échoue.

## Diagnostiquer
```bash
cat /proc/PID/status | grep Cap         # que possède ce processus ?
capsh --decode=MASQUE                    # mettre des noms sur des bits
getcap -r / 2>/dev/null                  # tous les fichiers qui portent des capabilities
strace -e trace=capget,capset,prctl ./prog
dmesg | grep -i capab                    # rarement utile, mais parfois
```
Quand une opération renvoie **`EPERM`** (« Operation not permitted ») plutôt que **`EACCES`** (« Permission denied »), c'est souvent **une capability manquante** ; `EACCES` indique plutôt un contrôle **de fichier**.

## À retenir
Les capabilities **découpent** root. Un processus peut **perdre** des capabilities, jamais en gagner par lui-même. Accorder **une** capability précise (`setcap`, `AmbientCapabilities`) est presque toujours **préférable** à `setuid root`. À l'`execve`, la règle I/P/A/B/F décide ce qui survit. Les capabilities **« équivalentes à root »** (`SYS_ADMIN`, `SETUID`, `SYS_PTRACE`, `DAC_OVERRIDE`, `SYS_MODULE`) ne sont **jamais** un moindre privilège.

## Exercices
1. Lance `capsh --print` en utilisateur, puis sous `sudo`. Décode `CapEff` avec `capsh --decode`.
2. Compile et lance `port80.c` ci-dessus. Remplace `1ULL << CAP_NET_BIND_SERVICE` par `0` et observe l'échec.
3. Donne `cap_net_bind_service=+ep` à une copie d'un petit serveur et vérifie avec `getcap`. Puis recopie le fichier avec `cp` (sans `--preserve=xattr`) : que devient la capability ?
