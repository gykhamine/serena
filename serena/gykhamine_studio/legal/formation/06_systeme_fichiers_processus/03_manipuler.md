# 03 — Manipuler fichiers et dossiers

Lire et écrire le contenu, c'est une chose ; **organiser** les fichiers (créer, copier, déplacer, supprimer, parcourir) en est une autre.

## Python : `pathlib` + `shutil`

### Créer
```python
from pathlib import Path

dossier = Path("donnees/2026/rapports")
dossier.mkdir(parents=True, exist_ok=True)   # crée toute la chaîne ; pas d'erreur si déjà là

(dossier / "vide.txt").touch()               # crée un fichier vide (ou met à jour sa date)
```

### Copier, déplacer, renommer, supprimer
```python
import shutil
from pathlib import Path

shutil.copy2("a.txt", "b.txt")               # copie en gardant les dates
shutil.copytree("projet", "projet_sauvegarde")   # copie un dossier entier
shutil.move("b.txt", "archive/b.txt")        # déplace (même entre disques)

Path("a.txt").rename("alpha.txt")            # renomme / déplace sur le même disque
Path("alpha.txt").unlink()                   # supprime un FICHIER
Path("archive").rmdir()                      # supprime un dossier VIDE seulement
shutil.rmtree("projet_sauvegarde")           # supprime un dossier et TOUT son contenu
```
Attention : la suppression est **définitive** (pas de corbeille). Vérifie toujours le chemin avant un `rmtree`.

### Parcourir
```python
from pathlib import Path

racine = Path(".")

for element in racine.iterdir():             # contenu direct d'un dossier
    genre = "dossier" if element.is_dir() else "fichier"
    print(genre, element.name)

print(list(racine.glob("*.py")))             # filtrer par motif, dans CE dossier
print(list(racine.rglob("*.md")))            # récursif : dans tous les sous-dossiers
```
Ancien style, toujours courant : `os.walk` (parcours récursif).
```python
import os
for dossier, sous_dossiers, fichiers in os.walk("."):
    for nom in fichiers:
        print(os.path.join(dossier, nom))
```

### Métadonnées : `stat`
```python
from pathlib import Path
from datetime import datetime

info = Path("notes.txt").stat()
print(info.st_size, "octets")
print(datetime.fromtimestamp(info.st_mtime))   # dernière modification
```
Autres champs : `st_mode` (type + permissions, voir README 05), `st_uid` (propriétaire), `st_ctime`, `st_atime`.

### Fichiers et dossiers temporaires
```python
import tempfile

with tempfile.TemporaryDirectory() as tmp:       # supprimé automatiquement à la sortie
    print("Je travaille dans", tmp)

with tempfile.NamedTemporaryFile("w", suffix=".txt") as f:
    f.write("brouillon")
```
`tempfile` crée des noms uniques et sûrs : n'invente pas `/tmp/monfichier.txt`.

### Liens symboliques
Un **lien symbolique** est un fichier qui *pointe vers* un autre chemin (comme un raccourci). `Path("raccourci").symlink_to("cible")`. Supprimer le lien ne supprime pas la cible. Attention : `rmtree` et les parcours peuvent « suivre » des liens et sortir de là où tu pensais être.

## JavaScript (Node.js)
```js
const fs = require("node:fs");
const path = require("node:path");

fs.mkdirSync("donnees/2026", { recursive: true });
fs.copyFileSync("a.txt", "b.txt");
fs.renameSync("b.txt", "donnees/b.txt");
fs.unlinkSync("donnees/b.txt");                         // supprime un fichier
fs.rmSync("donnees", { recursive: true, force: true }); // supprime un dossier et son contenu

for (const e of fs.readdirSync(".", { withFileTypes: true })) {
  console.log(e.isDirectory() ? "dossier" : "fichier", e.name);
}
console.log(fs.statSync("a.txt").size, "octets");
```

## C
```c
#include <stdio.h>
#include <dirent.h>
#include <sys/stat.h>
#include <sys/types.h>

int main(void) {
    mkdir("donnees", 0755);                 // 0755 = permissions (README 05)
    rename("donnees", "donnees2");
    remove("fichier.txt");                  // supprime un fichier

    DIR *d = opendir(".");
    if (d == NULL) { perror("opendir"); return 1; }
    struct dirent *e;
    while ((e = readdir(d)) != NULL)        // inclut "." et ".."
        printf("%s\n", e->d_name);
    closedir(d);

    struct stat st;
    if (stat("notes.txt", &st) == 0)
        printf("%lld octets\n", (long long)st.st_size);
    return 0;
}
```

## À retenir
`pathlib` pour les chemins et les opérations simples, `shutil` pour copier/déplacer/supprimer des arbres, `tempfile` pour le provisoire. `rmtree` et `unlink` sont irréversibles. Tester `exists()` avant d'agir ne suffit pas : le disque peut changer entre le test et l'action, d'où l'intérêt des exceptions (README 10).

## Exercices
1. Crée `tp/a/b/c`, puis un fichier dans chaque dossier, puis liste tout avec `rglob("*")`.
2. Affiche les 5 plus gros fichiers d'un dossier (indice : `stat().st_size`, `sorted`).
3. Écris une fonction `sauvegarder(fichier)` qui copie `x.txt` en `x.txt.bak`.
4. Utilise `TemporaryDirectory` pour tester une fonction qui écrit des fichiers, sans rien laisser derrière toi.
