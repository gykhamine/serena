# 01 — Fichiers et dossiers : l'arborescence et les chemins

## Définitions
- **Fichier** : une suite d'**octets** portant un nom, stockée durablement (disque, clé USB, SSD). Pour le système, un fichier n'a pas de « type » intrinsèque : ce sont des octets. C'est l'interprétation qui en fait du texte, une image ou un programme.
- **Dossier** (ou **répertoire**) : un conteneur qui liste des fichiers et d'autres dossiers. Techniquement, c'est lui-même un fichier spécial contenant des correspondances « nom → fichier ».
- **Arborescence** : l'ensemble forme un **arbre**. Au sommet, la **racine**.

```
/                       ← racine (Linux/macOS)
├── home/
│   └── awa/            ← dossier personnel (« home », noté ~)
│       ├── projets/
│       │   ├── rapport.txt
│       │   └── script.py
│       └── .bashrc     ← fichier « caché » (nom commençant par un point)
├── etc/                ← configuration du système
└── tmp/                ← fichiers temporaires
```

Sous Windows, il y a une racine **par lecteur** : `C:\`, `D:\`… Sous Linux/macOS, un seul arbre, qui commence à `/`.

## Chemins
Un **chemin** (*path*) dit comment atteindre un fichier dans l'arbre.

| Type | Exemple | Sens |
|---|---|---|
| **Absolu** | `/home/awa/projets/rapport.txt` | part de la racine ; vrai quel que soit l'endroit où l'on se trouve |
| **Relatif** | `projets/rapport.txt` | part du **répertoire courant** |

Symboles utiles : `.` = le dossier courant · `..` = le dossier parent · `~` = le dossier personnel.

Le **répertoire courant** (*current working directory*, cwd) est une propriété du **processus** (voir README 06) : c'est à partir de lui que les chemins relatifs sont interprétés. Un chemin relatif peut donc fonctionner chez toi et échouer ailleurs.

Différences entre systèmes :

| | Linux / macOS | Windows |
|---|---|---|
| Séparateur | `/` | `\` (et `/` souvent accepté) |
| Casse | sensible (`A.txt` ≠ `a.txt`) | insensible (en général) |
| Racine | `/` | `C:\` |

## Python : `pathlib`
`pathlib.Path` représente un chemin comme un **objet** (voir le cours de POO) et gère les séparateurs pour toi.

```python
from pathlib import Path

p = Path("/home/awa/projets/rapport.final.txt")
print(p.name)       # rapport.final.txt   (dernier élément)
print(p.stem)       # rapport.final       (nom sans la dernière extension)
print(p.suffix)     # .txt                (dernière extension)
print(p.suffixes)   # ['.final', '.txt']
print(p.parent)     # /home/awa/projets
print(p.parts)      # ('/', 'home', 'awa', 'projets', 'rapport.final.txt')

# Construire un chemin avec l'opérateur /
base = Path.home() / "projets"
fichier = base / "notes" / "idee.md"

# Se situer
print(Path.cwd())               # répertoire courant
print(Path("a/../b").resolve()) # chemin absolu « nettoyé »

# Modifier le nom ou l'extension (renvoie un NOUVEAU chemin, ne touche pas au disque)
print(p.with_suffix(".md"))     # /home/awa/projets/rapport.final.md
print(p.with_name("autre.txt")) # /home/awa/projets/autre.txt

# Interroger le disque
print(p.exists(), p.is_file(), p.is_dir())
```
Ne construis jamais un chemin par concaténation (`"projets" + "/" + nom`) : utilise `/` de `Path`, qui s'adapte au système.

Le vieux module `os.path` fait la même chose avec des chaînes (`os.path.join`, `os.path.basename`) : on le rencontre souvent dans du code ancien.

## JavaScript (Node.js)
```js
const path = require("node:path");
const os = require("node:os");

const p = path.join(os.homedir(), "projets", "rapport.final.txt");
console.log(path.basename(p));        // rapport.final.txt
console.log(path.extname(p));         // .txt
console.log(path.dirname(p));         // …/projets
console.log(path.resolve("a/../b"));  // chemin absolu
console.log(process.cwd());           // répertoire courant
```

## C
Le C n'a pas de type « chemin » : on manipule des chaînes.
```c
#include <stdio.h>
#include <unistd.h>
#include <limits.h>

int main(void) {
    char cwd[PATH_MAX];
    if (getcwd(cwd, sizeof cwd) == NULL) { perror("getcwd"); return 1; }

    char complet[PATH_MAX];
    snprintf(complet, sizeof complet, "%s/%s", cwd, "rapport.txt");  // snprintf évite le débordement
    printf("%s\n", complet);
    return 0;
}
```

## À retenir
Un fichier = des octets nommés ; un dossier = une liste de noms ; l'ensemble = un arbre. Un chemin relatif dépend du répertoire courant du processus. En Python, utilise `pathlib.Path`, pas des concaténations de chaînes.

## Exercices
1. Avec `Path`, affiche le nom, le stem, l'extension et le dossier parent de `/var/log/app/erreurs.2026.log`.
2. Écris une fonction qui reçoit un chemin et renvoie le même chemin avec l'extension `.bak`.
3. Affiche le répertoire courant, puis lance ton script depuis un autre dossier et compare.
4. Que valent `Path("a/b/../c").resolve()` et `Path("~").expanduser()` ?
