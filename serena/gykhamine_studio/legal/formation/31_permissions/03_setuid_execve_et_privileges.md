# 03 — `setuid`, `execve` : monter et descendre en privilèges

## Le problème que résout le bit setuid
Changer **son propre mot de passe** exige d'écrire dans `/etc/shadow`, que **seul root** peut modifier. Pourtant tout utilisateur lance `passwd`. Le mécanisme : le fichier `/usr/bin/passwd` porte le bit **setuid** et appartient à root.

```
$ ls -l /usr/bin/passwd
-rwsr-xr-x 1 root root 59976 … /usr/bin/passwd        ← « s » à la place du « x » du propriétaire
```
Au moment de l'`execve`, le noyau constate le bit et donne au nouveau programme : **euid = propriétaire du fichier** (root) ; **ruid** = celui qui a lancé (alice) ; **suid = euid**.

Le programme **agit donc en root pour le compte d'alice**, et sait qui est alice (`getuid()`).

## Le prix : tout programme setuid-root est une **frontière de sécurité**
Il reçoit des **arguments**, des **variables d'environnement**, un **répertoire courant**, des **descripteurs ouverts**, des **signaux** — **tous contrôlés par l'attaquant** (l'utilisateur qui le lance), avec les droits de root derrière. Chaque bogue du programme devient une **élévation de privilèges**.

Une faille célèbre de ce type (2021, `pkexec`, dite PwnKit) venait d'un cas banal : le programme supposait au moins un argument alors qu'on peut l'appeler avec **zéro**. Leçon : **un binaire setuid doit tout vérifier, et faire le moins de choses possible**.

## Ce que le noyau et la bibliothèque font déjà pour vous
- Le chargeur dynamique (`ld.so`) **ignore** `LD_PRELOAD`, `LD_LIBRARY_PATH` et d'autres variables dangereuses quand le programme est « sécurisé » (`AT_SECURE`, vrai pour setuid/setgid/capabilities de fichier).
- `glibc` `secure_getenv("NOM")` renvoie `NULL` dans ce mode : **à utiliser** à la place de `getenv` dans du code qui peut être privilégié.
- Le noyau **n'honore pas** le setuid : sur un script `#!`, sous un montage `nosuid`, ou si `no_new_privs` est posé (voir plus bas), ou dans certains espaces de noms.
- Un `ptrace` ou un core dump d'un processus qui a changé d'identité est restreint (`PR_SET_DUMPABLE` passe à 0).

Ce n'est **pas** suffisant : l'**environnement** que **vous** transmettez à vos propres enfants (`PATH`, `IFS`, `HOME`, `TMPDIR`, `LANG`…) reste de **votre** responsabilité (voir plus bas).

## Les deux postures : *temporaire* et *définitive*
### A. Descendre temporairement (on reprendra les droits plus tard)
```c
uid_t moi = getuid(), root = geteuid();     /* root si setuid-root */
seteuid(moi);                               /* faire le travail « en tant que l'utilisateur » */
/* … ouvrir le fichier de l'utilisateur : le noyau applique SES droits … */
seteuid(root);                              /* remonter : permis car suid = root */
```
Intérêt : **les accès aux fichiers de l'utilisateur sont jugés avec ses droits**, pas ceux de root. Danger : si le programme est détourné pendant la phase « root », ou si le suid reste root, **l'attaquant peut remonter**.

### B. Abandonner **définitivement**
On veut qu'**aucun** code qui s'exécute ensuite, même détourné, ne puisse remonter. L'ordre compte :
```c
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <grp.h>
#include <pwd.h>
#include <sys/prctl.h>

static void abaisser_definitivement(const char *nom)
{
    struct passwd *pw = getpwnam(nom);
    if (!pw) { fprintf(stderr, "utilisateur inconnu : %s\n", nom); exit(1); }

    /* 1. groupes d'abord : une fois uid != 0, setgroups() serait refuse */
    if (initgroups(pw->pw_name, pw->pw_gid) != 0) { perror("initgroups"); exit(1); }
    /* 2. gid avant uid, pour la meme raison */
    if (setresgid(pw->pw_gid, pw->pw_gid, pw->pw_gid) != 0) { perror("setresgid"); exit(1); }
    if (setresuid(pw->pw_uid, pw->pw_uid, pw->pw_uid) != 0) { perror("setresuid"); exit(1); }
    /* 3. verifier que le retour en arriere est impossible */
    if (setuid(0) == 0 || seteuid(0) == 0) { fputs("ERREUR : root recuperable\n", stderr); exit(1); }
    /* 4. aucun futur execve ne pourra regagner de privileges */
    prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0);
}

int main(void)
{
    uid_t r, e, s;
    getresuid(&r, &e, &s);
    printf("avant : %u %u %u\n", r, e, s);
    abaisser_definitivement("nobody");
    getresuid(&r, &e, &s);
    printf("apres : %u %u %u\n", r, e, s);
    return 0;
}
```
Lancé en root : `avant : 0 0 0` puis `apres : 65534 65534 65534`.

**Les cinq règles de cet extrait :**
1. **Groupes → gid → uid.** L'inverse échoue (ou, pire, laisse des groupes privilégiés).
2. **`setresuid` avec les trois valeurs identiques**, pas `setuid` : on supprime l'identité sauvegardée.
3. **Vérifier chaque retour** et **la tentative de remonter** (`setuid(0)` doit échouer).
4. Vider aussi les **capabilities** si le processus n'en avait pas besoin ensuite (README 04) : un `setresuid` complet les supprime pour un processus qui passe de root à non-root (sauf `SECBIT_KEEP_CAPS`).
5. `PR_SET_NO_NEW_PRIVS` pour empêcher qu'un `execve` ultérieur ne rende des droits.

## Le patron professionnel : séparer les privilèges
La bonne architecture d'un programme qui a besoin d'**une** opération privilégiée (ouvrir un port < 1024, lire un fichier protégé, monter un disque) :
```
 démarrage (root)                      travail courant (utilisateur)
 ┌──────────────────┐   fork         ┌───────────────────────────┐
 │ 1. ouvre le port │ ───────────►   │ 2. abaisse ses droits     │
 │    ou le fichier │  (descripteur  │ 3. fait tout le reste     │
 └──────────────────┘   hérité)      └───────────────────────────┘
```
On fait l'opération privilégiée **une fois**, **au début**, on **garde le descripteur**, puis on **abandonne** root. Un serveur web ouvre ainsi le port 80 en root, **puis** sert les pages sous un compte sans droits. C'est le patron de `sshd` (« séparation de privilèges »), de Nginx, d'Apache.

Variante plus moderne : ne **jamais** passer par root, donner **seulement** `CAP_NET_BIND_SERVICE` (README 04) ou laisser **systemd** ouvrir le socket (`socket activation`).

## Lancer un enfant sans lui transmettre n'importe quoi
Un programme privilégié qui lance une commande doit **construire** son environnement, jamais **hériter** de celui de l'appelant.
```c
#define _GNU_SOURCE
#include <unistd.h>
#include <sys/wait.h>
#include <stdlib.h>
#include <stdio.h>
#include <fcntl.h>

static int lancer_sain(const char *chemin, char *const argv[])
{
    char *envp[] = {
        "PATH=/usr/bin:/bin",          /* fixe, jamais celui de l'appelant */
        "LANG=C.UTF-8",
        "HOME=/nonexistent",
        NULL
    };
    pid_t p = fork();
    if (p < 0) return -1;
    if (p == 0) {
        /* fermer tout descripteur hérité >= 3 (ou avoir ouvert avec O_CLOEXEC partout) */
        closefrom(3);                  /* glibc >= 2.34 ; sinon close_range(3, ~0U, 0) */
        execve(chemin, argv, envp);    /* chemin ABSOLU, pas execvp */
        _exit(127);
    }
    int st;
    if (waitpid(p, &st, 0) < 0) return -1;
    return WIFEXITED(st) ? WEXITSTATUS(st) : 128 + WTERMSIG(st);
}

int main(void)
{
    char *args[] = { "/usr/bin/id", NULL };
    return lancer_sain("/usr/bin/id", args);
}
```
**Interdits dans du code privilégié :**
| À proscrire | Pourquoi | À la place |
|---|---|---|
| `system("cmd " + saisie)` | un shell **interprète** `;`, `$()`, `&&`, espaces | `fork` + `execve` avec **tableau d'arguments** |
| `execvp("nom")` | cherche dans **`PATH`** de l'appelant | chemin **absolu** |
| `popen()` | passe par `/bin/sh -c` | `pipe` + `fork` + `execve` |
| `getenv("HOME")`, `getenv("TMPDIR")` | contrôlés par l'attaquant | `secure_getenv` ou ne pas utiliser |
| hériter des descripteurs | un fichier ouvert en root se retrouve chez l'enfant | `O_CLOEXEC`, `closefrom` |
| faire confiance au **répertoire courant** | `.` peut être piégé | `chdir("/")` au début |

## Observer, sans danger, un programme setuid
```bash
find /usr -perm -4000 -type f 2>/dev/null          # liste des binaires setuid du système
find /usr -perm -2000 -type f 2>/dev/null          # setgid
ls -l $(which sudo passwd pkexec su mount)
getcap -r /usr/bin /usr/sbin 2>/dev/null           # les file capabilities (README 04)
```
Une installation moderne contient une **poignée** de binaires setuid : `sudo`, `su`, `passwd`, `mount`, `pkexec`, `chsh`… **Chaque ajout est une surface d'attaque** : si votre projet veut en créer un, chercher d'abord une alternative (capability, Polkit, service).

## `no_new_privs` : fermer la porte définitivement
```c
prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0);
```
Après cet appel, **irréversible** et **hérité par tous les enfants** : un `execve` ne peut plus gagner de privilèges par le **bit setuid/setgid**, ni par les **file capabilities**. Indispensable pour exécuter du code non fiable (README 09). Notamment, `sudo` et `pkexec` **échouent** dans un processus qui l'a posé : c'est voulu.

`NoNewPrivs: 1` dans `/proc/PID/status` montre l'état.

## Pourquoi on évite de créer ses propres programmes setuid
| Alternative | Idée |
|---|---|
| **Capability de fichier** (`setcap`) | un seul pouvoir précis, pas tout root (04) |
| **Polkit + service** | action nommée, journalisée, autorisation interactive (07, 08) |
| **sudoers** ciblé | une commande exacte, sans mot de passe si voulu (06) |
| **Service systemd** + socket | privilèges dans l'unité, le client n'en a aucun |
| **Espace de noms utilisateur** | « root » dans une boîte, rien en dehors (09) |

## À retenir
Le setuid donne **euid = propriétaire** au moment de l'`execve`. Le code qui l'exploite est **une frontière de sécurité** : minimal, vérifie tout, **abaisse** ses droits (`initgroups` → `setresgid` → `setresuid`, retour vérifié), construit un **environnement propre**, utilise des **chemins absolus** et **jamais de shell**.

## Exercices
1. Compile `abaisser.c`, lance-le en root, puis avec `strace -e trace=setresuid,setresgid,setgroups`. Quels appels voit-on ?
2. Ajoute un `open("/etc/shadow", O_RDONLY)` **avant** puis **après** `abaisser_definitivement()`. Que se passe-t-il, et pourquoi le premier descripteur reste-t-il valable ?
3. Dans `lancer_sain`, remplace `execve` par `system()` avec une chaîne contenant `; id`. Explique la différence de comportement.
