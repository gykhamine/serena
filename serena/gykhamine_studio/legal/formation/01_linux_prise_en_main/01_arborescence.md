# 01 — L'arborescence de Linux

## Définition
Linux a **un seul arbre** de répertoires, dont la racine est `/`. Il n'y a pas de lettres de lecteurs (`C:`) : tout disque ou clé USB est **monté** à un endroit de l'arbre.

## Les répertoires essentiels

| Chemin | Contenu |
|---|---|
| `/home/nom` | dossier personnel de chaque utilisateur (`~`) |
| `/root` | dossier personnel de l'administrateur |
| `/etc` | **configuration** du système (fichiers texte) |
| `/var` | données qui changent : journaux (`/var/log`), files, caches |
| `/tmp` | fichiers temporaires (effacés au redémarrage) |
| `/usr` | programmes et bibliothèques installés |
| `/bin`, `/sbin`, `/usr/bin` | commandes (utilisateur / administration) |
| `/dev` | périphériques vus comme des fichiers (`/dev/null`, `/dev/urandom`) |
| `/proc` | informations **en direct** sur le noyau et les processus |
| `/sys` | état et réglages du matériel |
| `/mnt`, `/media` | points de montage de disques externes |
| `/opt` | logiciels indépendants |

## Chemins
- **Absolu** : part de la racine, `/home/isac/projet/main.py`.
- **Relatif** : part du dossier courant, `projet/main.py`.
- `.` = dossier courant, `..` = dossier parent, `~` = dossier personnel.
- Sensible à la **casse** : `Fichier.txt` et `fichier.txt` sont deux fichiers.
- Pas d'extension obligatoire : ce n'est qu'une convention.

## Bash (référence)
```bash
cd /etc               # aller dans /etc
cd ~                  # retourner chez soi (ou simplement : cd)
cd -                  # revenir au dossier précédent
ls -la /var/log       # contenu détaillé, fichiers cachés inclus
df -h                 # espace disque par système de fichiers monté
mount | head          # ce qui est monté et où
tree -L 1 /           # aperçu de la racine (si l'outil est présent)
```
Un nom commençant par `.` est **caché** (`.bashrc`, `.ssh`).

## Python
```python
import os, shutil
from pathlib import Path

print(Path.home(), Path.cwd())
print(Path("/etc/hostname").exists())
print(sorted(p.name for p in Path("/").iterdir())[:8])
total, utilise, libre = shutil.disk_usage("/")
print(f"libre : {libre // 2**30} Gio")
print(os.path.abspath("../x"), os.path.expanduser("~/x"))
```

## JavaScript (Node)
```js
const fs = require("fs"), os = require("os"), path = require("path");
console.log(os.homedir(), process.cwd());
console.log(fs.readdirSync("/").slice(0, 8));
console.log(path.resolve("../x"), path.join(os.homedir(), "x"));
```

## C++
```cpp
#include <filesystem>
namespace fs = std::filesystem;
cout << fs::current_path() << endl;
for (auto& e : fs::directory_iterator("/")) cout << e.path().filename() << endl;
fs::space_info s = fs::space("/");
cout << s.available / (1ull << 30) << " Gio libres" << endl;
```

## Les fichiers « spéciaux » à connaître
```bash
cat /proc/cpuinfo | head -5     # processeur
cat /proc/meminfo | head -3     # mémoire
echo "perdu" > /dev/null        # poubelle : tout ce qu'on y écrit disparaît
head -c 8 /dev/urandom | xxd    # octets aléatoires cryptographiques
```

## Pièges à retenir
- Ne jamais écrire dans `/etc` ou `/usr` sans savoir pourquoi : ce sont des fichiers système.
- Une configuration personnelle vit dans `~/.config` ou dans un fichier caché de `~`.
- Les chemins avec espaces doivent être entre guillemets : `cd "Mon dossier"`.
- Utiliser des chemins **absolus** dans les scripts planifiés : le dossier courant n'est pas celui qu'on croit.

## Exercices
1. Trouve où se trouvent les journaux du système et liste-les.
2. Affiche l'espace libre de `/` en Bash, puis en Python.
3. Compare `cd ~/..` et `cd /home` : sont-ils équivalents ?
