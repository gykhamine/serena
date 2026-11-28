# 05 — Permissions et propriétaires

## Pourquoi des permissions ?
Un ordinateur est souvent partagé (plusieurs utilisateurs, services, programmes). Sans règles, n'importe quel programme pourrait lire tes mots de passe, effacer le système ou s'exécuter à ta place. Le système attache donc à **chaque fichier et dossier** des règles : *qui* a le droit de faire *quoi*.

## Le modèle Unix (Linux, macOS)
Chaque fichier a :
- un **propriétaire** (un utilisateur) ;
- un **groupe** ;
- trois séries de droits : pour le **propriétaire** (`u`), pour le **groupe** (`g`), pour les **autres** (`o`).

Trois droits : **r** (read, lire), **w** (write, écrire), **x** (execute, exécuter).

```
$ ls -l
-rwxr-xr--  1  awa  dev  1024  nov. 11 09:30  script.sh
drwxr-x---  2  awa  dev  4096  nov. 11 09:31  projets
```

Lecture de `-rwxr-xr--` :

```
 -    rwx    r-x    r--
 │     │      │      │
type  proprio groupe autres
```
- 1er caractère : `-` fichier, `d` dossier, `l` lien symbolique.
- `rwx` : le propriétaire peut lire, écrire, exécuter.
- `r-x` : le groupe peut lire et exécuter, pas écrire.
- `r--` : les autres peuvent seulement lire.

### Sur un dossier, les droits changent de sens

| Droit | Sur un fichier | Sur un dossier |
|---|---|---|
| `r` | lire le contenu | **lister** les noms qu'il contient |
| `w` | modifier le contenu | **créer, renommer, supprimer** des entrées dedans |
| `x` | exécuter le fichier | **traverser** le dossier (entrer, accéder à ce qu'il contient) |

Conséquence importante : supprimer un fichier dépend des droits sur le **dossier** qui le contient, pas seulement sur le fichier.

### Notation octale
Chaque droit vaut un nombre : **r = 4, w = 2, x = 1**. On additionne par série.

| Droits | Calcul | Octal |
|---|---|---|
| `rwx` | 4+2+1 | 7 |
| `r-x` | 4+0+1 | 5 |
| `r--` | 4+0+0 | 4 |
| `rw-` | 4+2+0 | 6 |

Donc `rwxr-xr--` = **754**. Valeurs courantes :

| Octal | Symbolique | Usage typique |
|---|---|---|
| `644` | `rw-r--r--` | fichier ordinaire |
| `600` | `rw-------` | fichier secret (clé, mot de passe) |
| `755` | `rwxr-xr-x` | programme, dossier ordinaire |
| `700` | `rwx------` | dossier privé |
| `777` | `rwxrwxrwx` | **à éviter** : tout le monde peut tout faire |

### Commandes
```
chmod 644 notes.txt        # fixer les droits en octal
chmod +x script.sh         # ajouter le droit d'exécution
chmod go-w notes.txt       # retirer l'écriture au groupe et aux autres
chown awa:dev notes.txt    # changer propriétaire et groupe (souvent réservé à root)
```

### L'umask : les droits par défaut
Quand un fichier est créé, le système part de `666` (fichier) ou `777` (dossier) et **retire** les bits de l'**umask**, souvent `022`. D'où les fichiers en `644` et les dossiers en `755`.

## Qui est concerné ? Le processus !
Les permissions s'appliquent au **processus** qui agit (README 06) : il porte l'identité de l'utilisateur qui l'a lancé. Quand ton script Python échoue avec `PermissionError`, c'est que **le processus** de ton script n'a pas ce droit.

L'utilisateur **root** (Linux/macOS) ou l'**administrateur** (Windows) contourne presque toutes les règles. D'où le **principe du moindre privilège** : n'exécute un programme qu'avec les droits dont il a besoin ; évite de tout lancer en root (`sudo`).

## Python
```python
import os
import stat
from pathlib import Path

p = Path("secret.txt")
p.write_text("mot de passe\n")

p.chmod(0o600)                                  # 0o = notation octale en Python
info = p.stat()
print(stat.filemode(info.st_mode))              # -rw-------
print(oct(info.st_mode & 0o777))                # 0o600
print(info.st_uid, info.st_gid)                 # propriétaire, groupe (nombres)

# Ajouter le droit d'exécution pour le propriétaire, sans toucher au reste
p.chmod(info.st_mode | stat.S_IXUSR)

# Quand on l'ouvre : les erreurs sont des exceptions
try:
    Path("/etc/shadow").read_text()
except PermissionError:
    print("Accès refusé : ce fichier est protégé")
except FileNotFoundError:
    print("Fichier introuvable")
```

### Tester avant, ou essayer et gérer l'erreur ?
`os.access(chemin, os.R_OK)` dit si on a le droit. Mais entre le test et l'action, la situation peut changer (autre processus, autre utilisateur) : c'est une **condition de concurrence** (*TOCTOU*, « time of check to time of use »). La pratique recommandée est d'**essayer** puis d'attraper `PermissionError` (« mieux vaut demander pardon que permission »).

## Windows
Windows n'utilise pas `rwx` mais des **ACL** (listes de contrôle d'accès) beaucoup plus fines, gérées par l'onglet *Sécurité* ou `icacls`. Côté Python, seul l'attribut **lecture seule** est vraiment pris en compte par `os.chmod` ; les bits d'exécution n'ont pas d'effet. Le concept reste le même : qui peut faire quoi sur quoi.

## JavaScript (Node.js)
```js
const fs = require("node:fs");

fs.writeFileSync("secret.txt", "mot de passe\n");
fs.chmodSync("secret.txt", 0o600);
const mode = fs.statSync("secret.txt").mode & 0o777;
console.log(mode.toString(8));                     // "600"

try {
  fs.readFileSync("/etc/shadow");
} catch (e) {
  console.log(e.code);                             // "EACCES" (permission refusée) ou "ENOENT" (absent)
}
```

## C
```c
#include <stdio.h>
#include <sys/stat.h>

int main(void) {
    FILE *f = fopen("secret.txt", "w");
    if (f) { fputs("mot de passe\n", f); fclose(f); }

    if (chmod("secret.txt", 0600) != 0) { perror("chmod"); return 1; }  // 0600 : le 0 initial = octal en C

    struct stat st;
    if (stat("secret.txt", &st) == 0)
        printf("droits : %o\n", st.st_mode & 0777);   // 600
    return 0;
}
```

## À retenir
Trois rôles (propriétaire, groupe, autres) × trois droits (r, w, x). Sur un dossier, `x` signifie « traverser ». Les droits s'appliquent au **processus** qui agit. En Python : `chmod`, `stat`, et surtout l'attrapage de `PermissionError`. Évite `777` ; donne `600` aux secrets.

## Exercices
1. Crée un fichier, mets-le en `640` puis en `444`, et essaie de l'écrire : quelle exception obtiens-tu ?
2. Écris une fonction `droits_octal(chemin)` qui renvoie une chaîne comme `"644"`.
3. Que vaut `rwxr-x---` en octal ? Et `750` en symbolique ?
4. Crée un dossier avec les droits `500` (sans `w`) et tente d'y créer un fichier. Pourquoi cela échoue-t-il ?
