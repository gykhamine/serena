# 05 — Propriétaires et permissions

## Définition
Chaque fichier a un **propriétaire** (utilisateur), un **groupe** et des **permissions** pour trois catégories : **u** (user, propriétaire), **g** (group), **o** (others, tous les autres).

```
-rwxr-x--- 1 isac devs 4096 nov 11 09:00 script.sh
│└┬┘└┬┘└┬┘   │    │
│ │  │  │    │    └ groupe
│ │  │  │    └ propriétaire
│ │  │  └ autres : aucun droit
│ │  └ groupe : lecture + exécution
│ └ propriétaire : lecture + écriture + exécution
└ type : - fichier, d dossier, l lien
```

| Lettre | Fichier | Dossier |
|---|---|---|
| `r` lecture (4) | lire le contenu | lister les noms |
| `w` écriture (2) | modifier | créer / supprimer des éléments dedans |
| `x` exécution (1) | lancer comme programme | **traverser** (entrer dedans) |

Valeur numérique : on additionne. `rwx` = 7, `r-x` = 5, `rw-` = 6, `r--` = 4. Donc `750` = `rwxr-x---`.

## Bash (référence)
```bash
ls -l script.sh
chmod 750 script.sh          # notation numérique
chmod u+x script.sh          # ajouter l'exécution au propriétaire
chmod go-rwx secret.txt      # retirer tout droit au groupe et aux autres
chmod -R 640 donnees/        # récursif (à manier avec soin)
chown isac:devs fichier      # changer propriétaire et groupe (droits d'administrateur)
chgrp devs fichier           # changer le groupe seul
umask                        # masque : droits retirés à la création (ex. 0022)
```
**Droits par défaut à la création** : fichiers `666 - umask`, dossiers `777 - umask`. Avec `umask 077`, seul le propriétaire accède à ses nouveaux fichiers.

## Droits spéciaux
| Droit | Effet |
|---|---|
| **setuid** (`4xxx`) | le programme s'exécute avec les droits de son **propriétaire** |
| **setgid** (`2xxx`) | idem avec le groupe ; sur un dossier : les nouveaux fichiers héritent du groupe |
| **sticky bit** (`1xxx`) | dans un dossier partagé (`/tmp`), seul le propriétaire d'un fichier peut le supprimer |

```bash
find / -perm -4000 -type f 2>/dev/null     # programmes setuid : à connaître et à surveiller
```

## Python
```python
import os, stat
from pathlib import Path

f = Path("script.sh"); f.write_text("#!/bin/bash\necho ok\n")
os.chmod(f, 0o750)                               # attention : préfixe 0o pour l'octal
mode = f.stat().st_mode
print(oct(mode & 0o777), stat.filemode(mode))    # 0o750 -rwxr-x---
print(f.stat().st_uid, f.stat().st_gid)
print(os.access(f, os.X_OK))                     # puis-je l'exécuter ?

# Créer un fichier privé dès l'origine (sans fenêtre de vulnérabilité)
fd = os.open("secret.txt", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
os.write(fd, b"mot de passe\n"); os.close(fd)
```

## JavaScript (Node)
```js
const fs = require("fs");
fs.writeFileSync("secret.txt", "mot de passe\n", { mode: 0o600 });   // droits à la création
fs.chmodSync("script.sh", 0o750);
const st = fs.statSync("secret.txt");
console.log((st.mode & 0o777).toString(8), st.uid, st.gid);          // 600
```

## C++
```cpp
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
int fd = open("secret.txt", O_WRONLY | O_CREAT | O_EXCL, 0600);   // créé avec droits 600
write(fd, "x\n", 2); close(fd);
chmod("script.sh", 0750);
struct stat st;
if (stat("secret.txt", &st) == 0)
    cout << oct << (st.st_mode & 0777) << " uid=" << dec << st.st_uid << endl;
```

## Pièges à retenir
- **Jamais `chmod 777`** pour « faire marcher » : le bon réflexe est de trouver le bon propriétaire et le bon droit.
- Un fichier créé puis protégé par `chmod` a été **lisible un instant** : créer avec les bons droits (`0o600`).
- Pour supprimer un fichier, c'est le droit `w` du **dossier** qui compte, pas celui du fichier.
- Un script sans `x` ne se lance pas directement : `bash script.sh` ou `chmod +x`.
- Les clés SSH et fichiers de secrets : `600` (et dossier `700`).

## Exercices
1. Crée un fichier avec le droit `640` ; vérifie avec `ls -l` puis avec Python.
2. Calcule en octal les droits `rwxr-x---` et `rw-r--r--`.
3. Liste les programmes setuid de ta machine et note à quoi ils servent.
