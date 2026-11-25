# 01 — Identités et processus : qui est ce programme ?

## Le point de départ : un processus porte une identité
Chaque processus Linux porte, dans le noyau, une structure de **credentials** (`struct cred`). C'est **elle**, et rien d'autre, que le noyau consulte pour décider d'un droit. Le **nom** de l'utilisateur n'existe que dans les fichiers `/etc/passwd` et `/etc/group` : le noyau ne manipule que des **nombres**.

| Élément | Type | Rôle |
|---|---|---|
| **uid réel** (ruid) | `uid_t` | **qui a lancé** le processus (à l'origine) |
| **uid effectif** (euid) | `uid_t` | **sous quelle identité il agit** : c'est lui qui est testé pour la plupart des droits |
| **uid sauvegardé** (suid) | `uid_t` | **mémoire** d'une identité à laquelle on pourra revenir |
| **uid de système de fichiers** (fsuid) | `uid_t` | identité utilisée **seulement** pour les accès aux fichiers (suit l'euid, sauf `setfsuid`) |
| **gid réel / effectif / sauvegardé / fs** | `gid_t` | mêmes quatre rôles pour le groupe |
| **groupes supplémentaires** | liste de `gid_t` | les autres groupes dont l'utilisateur est membre |
| **capabilities** | 5 ensembles | pouvoirs de type « root », un par un (README 04) |
| **no_new_privs, securebits** | drapeaux | interdictions définitives (README 09) |
| **contexte de sécurité** | texte | étiquette SELinux / AppArmor |

L'uid `0` est `root`. Les uid « système » (daemons) sont typiquement < 1000 ; les comptes humains commencent à 1000 (`UID_MIN` dans `/etc/login.defs`). `65534` (`nobody`) est le compte « sans droits » classique.

## Pourquoi trois uid ?
C'est ce qui permet à un programme de **monter et descendre** en droits :
```
 processus setuid-root lancé par alice (uid 1000)
   ruid = 1000     euid = 0        suid = 0         ← il agit en root, mais se souvient d'alice
          │
          │ seteuid(1000)   →  euid = 1000  (suid reste 0 : retour possible)
          ▼
   ruid = 1000     euid = 1000     suid = 0
          │
          │ seteuid(0)      →  euid = 0   (permis, car 0 est dans ruid/euid/suid)
```
Règle de base : un processus **non privilégié** peut mettre son euid à **l'une de ses trois valeurs** (ruid, euid, suid), jamais à une autre. Un processus qui a **`CAP_SETUID`** peut mettre n'importe quelle valeur.

## Lire les identités en C
```c
#define _GNU_SOURCE
#include <stdio.h>
#include <unistd.h>
#include <sys/types.h>
#include <sys/fsuid.h>
#include <grp.h>
#include <pwd.h>

int main(void)
{
    uid_t r, e, s;  gid_t gr, ge, gs;
    getresuid(&r, &e, &s);
    getresgid(&gr, &ge, &gs);
    printf("uid  reel=%u effectif=%u sauvegarde=%u fs=%u\n", r, e, s, (unsigned)setfsuid(-1));
    printf("gid  reel=%u effectif=%u sauvegarde=%u\n", gr, ge, gs);

    gid_t groupes[64];
    int n = getgroups(64, groupes);
    printf("groupes supplementaires (%d) :", n);
    for (int i = 0; i < n; i++) printf(" %u", groupes[i]);
    printf("\n");

    struct passwd *pw = getpwuid(e);
    printf("nom effectif : %s, shell : %s\n", pw ? pw->pw_name : "?", pw ? pw->pw_shell : "?");
    return 0;
}
```
Compiler : `gcc -Wall -Wextra -o identite identite.c`. Essayer ensuite : `./identite`, puis `sudo ./identite`, puis `sudo -u nobody ./identite`.

`setfsuid(-1)` ne change rien : elle **renvoie** l'fsuid courant (astuce documentée dans `setfsuid(2)`).

## Les appels qui **changent** l'identité
| Appel | Effet | À préférer ? |
|---|---|---|
| `setuid(u)` | processus **privilégié** : met ruid, euid et suid ; sinon : seulement euid | confus : à éviter |
| `seteuid(u)` | change **seulement** l'euid | bien pour une descente **temporaire** |
| `setreuid(r, e)` | ruid et euid ; peut modifier suid | historique, sémantique subtile |
| **`setresuid(r, e, s)`** | **les trois**, valeur `-1` = inchangé | **le plus clair** : toujours celui-ci |
| `setresgid(r, e, s)` | idem pour les gid | idem |
| `setgroups(n, liste)` | remplace les groupes supplémentaires (**exige `CAP_SETGID`**) | avant de quitter root |
| `initgroups(nom, gid)` | charge **tous** les groupes de l'utilisateur depuis la base | pour **devenir** quelqu'un |

Chaque appel **peut échouer** : **toujours vérifier la valeur de retour**. Un `setuid()` ignoré a causé des failles célèbres (le programme croyait avoir abandonné ses droits et ne l'avait pas fait). Mise en œuvre sûre : README 03.

## Ce que `fork` et `exec` font des identités
| Opération | Identités |
|---|---|
| `fork()` | l'enfant **copie** tout (uid, gid, groupes, capabilities) |
| `execve()` d'un programme **ordinaire** | identités **conservées** ; suid := euid ; capabilities recalculées (README 04) |
| `execve()` d'un programme **setuid** | **euid** et **suid** deviennent le propriétaire du fichier (README 03) |
| `clone` avec `CLONE_NEWUSER` | nouvel **espace de noms utilisateur** : l'uid affiché change, mais les droits restent bornés (README 09) |

Donc : **un programme lancé par un processus root hérite de root**, sauf s'il abaisse ses droits **avant** `execve`. C'est la raison d'être de tout le README 03.

## Les bases d'utilisateurs : `/etc/passwd`, `/etc/group`, NSS
```
alice:x:1000:1000:Alice,,,:/home/alice:/bin/bash
 │    │  │    │     │         │          └ shell de connexion
 │    │  │    │     │         └ répertoire personnel
 │    │  │    │     └ commentaire (GECOS)
 │    │  │    └ gid principal
 │    │  └ uid
 │    └ « x » : le hachage du mot de passe est dans /etc/shadow
 └ nom
```
- `/etc/shadow` (lisible par `root` et le groupe `shadow` seulement) contient les **hachages**. **Un programme ne doit jamais le lire lui-même** : il passe par **PAM** (README 05).
- `getpwnam`, `getpwuid`, `getgrnam`, `getgrouplist` passent par **NSS** (*Name Service Switch*, `/etc/nsswitch.conf`) : les utilisateurs peuvent venir de fichiers, de LDAP, de `systemd-userdbd`, de SSSD. **Ne pas parser `/etc/passwd` à la main.**
- `getpwnam` renvoie un pointeur sur un **tampon statique** (non réentrant). Dans un programme à fils d'exécution, utiliser `getpwnam_r`.

## Où est stockée « l'identité » d'un autre processus
```bash
cat /proc/self/status | egrep '^(Uid|Gid|Groups|Cap|NoNewPrivs|Seccomp)'
grep -E '^(Uid|Gid):' /proc/$(pidof sshd | cut -d' ' -f1)/status
```
`Uid:` affiche **quatre** nombres : `réel effectif sauvegardé fs`. `Gid:` pareil. `Groups:` liste les groupes supplémentaires. Les lignes `Cap…` sont détaillées au README 04.

Une **connexion** a en plus un **loginuid** (`/proc/self/loginuid`) : l'uid de la **personne qui s'est authentifiée à l'origine**. Il ne change **pas** avec `sudo` ; c'est ce qu'utilise l'**audit** pour savoir qui a vraiment fait quoi.

## Qui décide de quoi (premier aperçu)
Quand un processus tente une opération, le noyau teste, **dans cet ordre** :
1. **Contrôle d'accès discrétionnaire** (DAC) : uid/gid contre le mode du fichier, ACL (README 02) ;
2. **Capabilities** : certaines opérations en exigent une, ou peuvent **contourner** le DAC (README 04) ;
3. **Modules de sécurité** (LSM : SELinux, AppArmor, Landlock…), qui peuvent **refuser en plus** (jamais accorder plus) ;
4. **Filtres** (seccomp) et **limites** (rlimit, cgroup).
Le refus **d'une seule** couche suffit à échouer. Être `root` ne permet pas de franchir SELinux en mode *enforcing*.

## Observer
```bash
id                    # uid, gid, groupes de l'utilisateur courant
id alice              # idem pour un autre compte
ps -o pid,ruid,euid,suid,rgid,egid,comm -p $$      # identités d'un processus
getent passwd alice   # passe par NSS (contrairement à grep /etc/passwd)
stat -c '%u:%g %a %n' /usr/bin/passwd              # propriétaire et mode d'un fichier
```

## À retenir
Le noyau juge **un processus** sur ses **nombres** : uid effectif, gid, groupes, capabilities. `euid` sert aux droits, `ruid` dit « qui a lancé », `suid` permet de **revenir**. Pour changer : `setresuid` / `setresgid` / `initgroups`, **en vérifiant le retour**.

## Exercices
1. Compile `identite.c`, lance-le normalement, puis avec `sudo`, puis avec `sudo -u nobody`. Explique chaque changement.
2. Avec `ps -o pid,ruid,euid,suid,comm -C passwd` pendant qu'un `passwd` est en attente de saisie, observe que `ruid ≠ euid`. Pourquoi ?
3. Écris un programme qui affiche, via `getgrouplist`, tous les groupes d'un utilisateur dont le nom est donné en argument, et compare avec `id nom`.
