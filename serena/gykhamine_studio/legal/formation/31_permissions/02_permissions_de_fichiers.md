# 02 — Les permissions de fichiers : le contrôle discrétionnaire (DAC)

## Ce que le noyau vérifie
Chaque fichier (ou répertoire, ou socket, ou périphérique) possède, dans son **inode** : un **uid propriétaire**, un **gid propriétaire** et un **mode** de 12 bits.

```
   bits spéciaux     propriétaire    groupe     autres
   s  s  t            r  w  x         r  w  x    r  w  x
   │  │  └ sticky    4  2  1         4  2  1    4  2  1
   │  └ setgid
   └ setuid                  exemple : 4755 = setuid + rwxr-xr-x
```
Le mode est écrit en **octal** : `0640` = propriétaire lit/écrit, groupe lit, autres rien.

## L'algorithme de vérification (sans ACL)
Pour un accès demandé (lire, écrire, exécuter) par un processus d'**fsuid** et **fsgid** (README 01) :
1. si le processus a la capability qui **contourne** le contrôle (`CAP_DAC_OVERRIDE`, voir plus bas), accès **accordé** (avec une exception pour l'exécution) ;
2. sinon, si **fsuid = propriétaire** : on applique **seulement** les bits « propriétaire » ;
3. sinon, si **fsgid** ou un groupe supplémentaire = **groupe du fichier** : on applique **seulement** les bits « groupe » ;
4. sinon : bits « autres ».

**Un seul bloc est consulté, jamais un cumul.** Un fichier `0074` (propriétaire sans droit, autres avec tous les droits) est **inaccessible à son propriétaire** : l'étape 2 s'arrête sur « propriétaire », et il n'y a rien. Piège classique.

## Le sens de `r`, `w`, `x` change entre fichier et répertoire
| Bit | Sur un **fichier** | Sur un **répertoire** |
|---|---|---|
| `r` | lire le contenu | **lister** les noms (`readdir`) |
| `w` | modifier le contenu | **créer, supprimer, renommer** des entrées (**exige aussi `x`**) |
| `x` | exécuter (programme ou script) | **traverser** : accéder à ce qui est **dedans** par son nom, `cd` |

Conséquences à connaître :
- **Supprimer un fichier** dépend du droit `w` **sur le répertoire**, **pas** sur le fichier.
- Un répertoire `--x` : on ne peut pas lister, mais on peut ouvrir `repertoire/fichier_connu`. Utile pour cacher la liste.
- Pour atteindre `/a/b/c.txt`, il faut `x` sur `/`, `/a` et `/a/b` : **un chemin est vérifié à chaque étage**.

## Bits spéciaux
| Bit | Sur un exécutable | Sur un répertoire |
|---|---|---|
| **setuid** (`4000`, `u+s`) | s'exécute avec l'euid **du propriétaire** (README 03) | ignoré |
| **setgid** (`2000`, `g+s`) | s'exécute avec l'egid du groupe du fichier | les **nouveaux fichiers héritent du groupe** du répertoire (dossiers de projet partagés) |
| **sticky** (`1000`, `+t`) | sans effet moderne | **seul le propriétaire du fichier (ou du répertoire, ou root)** peut supprimer/renommer : c'est `/tmp` (`1777`) |

Le setuid est **ignoré sur les scripts** (`#!`) par Linux : exécuter un script avec les droits de son propriétaire passe par un programme compilé ou un outil du type `sudo`.

## umask : les droits **retirés** à la création
```c
mode_t ancien = umask(077);                       /* créations suivantes : rien pour groupe/autres */
int fd = open("secret.txt", O_WRONLY | O_CREAT | O_EXCL, 0600);
```
`open(…, mode)` demande un mode ; le noyau **retire** les bits de l'`umask` (`mode & ~umask`). Valeur courante : `022` (les autres ne peuvent pas écrire). **Un programme qui crée un fichier secret doit demander `0600` lui-même** : ne pas compter sur l'`umask` de celui qui l'a lancé.

## Changer les droits
```c
fchmod(fd, 0640);                         /* sur un descripteur : pas de course avec un chemin */
fchown(fd, uid, gid);                     /* exige CAP_CHOWN pour donner un fichier à un autre */
```
`chmod` est permis au **propriétaire** (et à `CAP_FOWNER`). `chown` du propriétaire est réservé à `CAP_CHOWN` ; changer le **groupe** vers un groupe dont on est membre est permis au propriétaire.

Un détail utile : **écrire** dans un fichier setuid/setgid par un utilisateur non privilégié **retire** ces bits (protection contre la modification d'un binaire privilégié).

## Tester un droit : `access()`, `faccessat()` et leurs pièges
```c
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    if (argc != 2) { fprintf(stderr, "usage: %s chemin\n", argv[0]); return 2; }
    struct { const char *nom; int mode; } t[] = {{"lecture", R_OK}, {"ecriture", W_OK}, {"execution", X_OK}};
    for (int i = 0; i < 3; i++) {
        int ok_reel = faccessat(AT_FDCWD, argv[1], t[i].mode, 0);
        int ok_eff  = faccessat(AT_FDCWD, argv[1], t[i].mode, AT_EACCESS);
        printf("%-9s uid reel : %-3s  uid effectif : %s\n", t[i].nom,
               ok_reel == 0 ? "oui" : "non", ok_eff == 0 ? "oui" : strerror(errno));
    }
    return 0;
}
```
- `access()` teste avec les **uid réels** ; `faccessat(…, AT_EACCESS)` avec les **effectifs**. Le premier est fait pour les programmes setuid qui veulent savoir **« l'utilisateur qui m'a lancé aurait-il le droit ? »**.
- **Mais `access()` suivi de `open()` est une faille de type TOCTOU** (*time of check, time of use*) : entre le test et l'ouverture, quelqu'un peut remplacer le fichier par un lien symbolique. **Remède : ne pas tester, essayer** — `open()` directement, et traiter l'erreur `EACCES`.

## Écrire à l'abri des courses : les bons drapeaux de `open`
| Drapeau | Effet | Quand |
|---|---|---|
| `O_CREAT` + `O_EXCL` | échoue si le fichier **existe déjà** (aussi si c'est un lien symbolique) | créer un fichier temporaire/secret |
| `O_NOFOLLOW` | échoue si le **dernier** composant est un lien symbolique | ne pas être détourné |
| `O_DIRECTORY` | échoue si ce n'est pas un répertoire | vérifier le type en même temps |
| `O_CLOEXEC` | descripteur fermé à l'`execve` | **toujours** : évite de **fuir un descripteur** vers un programme lancé |
| `openat2()` + `RESOLVE_BENEATH` | interdit de **sortir** d'un répertoire de base (`..`, liens) | confiner un chemin fourni par un utilisateur (Linux ≥ 5.6) |

Modèle d'un fichier temporaire sûr : `mkstemp()` (crée avec `O_EXCL` et `0600`).

## Les liens symboliques et les protections du noyau
Dans les répertoires collants comme `/tmp`, Linux applique (selon `sysctl`) :
```
fs.protected_symlinks  = 1   # ne pas suivre un lien dont le propriétaire diffère de celui du répertoire /tmp (sauf si c'est soi)
fs.protected_hardlinks = 1   # interdire un lien dur vers un fichier dont on n'est pas propriétaire (et qu'on ne peut pas lire et écrire)
fs.protected_regular   = 2   # limiter O_CREAT sur les fichiers d'un autre dans les répertoires collants
```
Utile à savoir, **mais ne remplace pas** les bons drapeaux dans votre code.

## Les ACL POSIX : plus fin que propriétaire/groupe/autres
Une **ACL** ajoute des droits pour **des utilisateurs ou groupes précis**.
```bash
setfacl -m u:bob:rw projet.txt            # bob peut lire et écrire
setfacl -m g:equipe:rx scripts/           # le groupe equipe peut lire/traverser
setfacl -d -m g:equipe:rwx projet/        # ACL PAR DÉFAUT : héritée par les nouveaux fichiers
getfacl projet.txt
setfacl -x u:bob projet.txt               # retirer l'entrée de bob
setfacl -b projet.txt                     # tout retirer
```
Sortie : `user::rw-`, `user:bob:rw-`, `group::r--`, `mask::rw-`, `other::---`. Le **mask** est un **plafond** appliqué à toutes les entrées « groupe » et « utilisateur nommé » : `chmod g=…` **modifie le mask**. Une `+` à la fin de `ls -l` (`-rw-rw-r--+`) signale la présence d'une ACL.

En C : `libacl` (`acl_get_file`, `acl_set_file`…). Dans un programme, il est souvent plus simple d'appeler `setfacl`… **sans passer par un shell** (README 09 : `execvp`, pas `system`).

## Attributs étendus et attributs de fichier
| Mécanisme | Outil | Usage |
|---|---|---|
| **xattr `security.*`** | `getfattr`, `setfattr` | étiquettes SELinux, **file capabilities** (`security.capability`, README 04) |
| **xattr `user.*`** | idem | métadonnées d'application (soumises aux droits normaux) |
| **attributs `chattr`** | `chattr +i`, `lsattr` | `i` **immuable** (même root ne modifie plus sans `CAP_LINUX_IMMUTABLE`), `a` **ajout seulement** |

## Les options de montage : le droit se joue aussi **avant** le fichier
```bash
findmnt -no OPTIONS /tmp          # rw,nosuid,nodev,noexec,relatime …
```
| Option | Effet |
|---|---|
| `nosuid` | les bits setuid/setgid et les file capabilities sont **ignorés** |
| `noexec` | rien n'est exécutable depuis ce montage (**les scripts passés à un interpréteur, si**) |
| `nodev` | les fichiers de périphérique y sont **sans effet** |
| `ro` | lecture seule, **même pour root** |

Piège de l'exécution de code : si votre programme compile dans `/tmp` monté `noexec`, l'`execve` du résultat échouera avec `EACCES` alors que le mode est bon. Voir `findmnt` **avant** de chercher ailleurs.

## `CAP_DAC_OVERRIDE` : pourquoi root « passe partout »
Un processus avec **`CAP_DAC_OVERRIDE`** contourne les bits de lecture/écriture/exécution (pour **exécuter** un fichier, il faut tout de même qu'**au moins un bit `x`** soit positionné). **`CAP_DAC_READ_SEARCH`** ne contourne que lecture et traversée. C'est de là, et d'ailleurs que de l'identité 0, que vient l'omnipotence de `root` sur les fichiers : **un processus non-root peut recevoir exactement ce pouvoir** (README 04) — et **un root sans cette capability** sera refusé.

## Diagnostiquer un « Permission denied »
```bash
namei -l /chemin/complet/fichier        # montre le mode et le propriétaire de CHAQUE étage
getfacl /chemin/fichier                 # ACL
findmnt -T /chemin/fichier              # options de montage du système de fichiers
lsattr /chemin/fichier                  # drapeaux immuables
id ; cat /proc/self/status | grep Cap   # identité et capabilities du processus
ausearch -m avc -ts recent              # refus SELinux (si activé)
strace -f -e trace=openat,execve ./prog # quel appel renvoie EACCES ?
```
`namei -l` est l'outil le plus efficace : il révèle presque toujours **un répertoire intermédiaire sans `x`**.

## À retenir
Un seul bloc (propriétaire **ou** groupe **ou** autres) est appliqué. `w` sur un **répertoire** commande suppression et création. **Ne pas tester puis ouvrir** : ouvrir, puis gérer l'erreur. Créer un fichier secret : `O_CREAT|O_EXCL`, `0600`, `O_CLOEXEC`. Un refus peut venir d'un **étage du chemin**, d'une **ACL**, d'un **montage** ou d'un **LSM**.

## Exercices
1. Crée `d/` (`0711`) et `d/f` (`0644`). Avec un autre compte, vérifie qu'on peut lire `d/f` mais pas lister `d/`.
2. Montre avec `chmod 0074 f` que **le propriétaire** n'a plus accès à son fichier, alors qu'un autre compte, si.
3. Écris un programme C qui crée un fichier avec `O_CREAT|O_EXCL|O_NOFOLLOW`, droits `0600`, et affiche l'erreur si le chemin est un lien symbolique.
