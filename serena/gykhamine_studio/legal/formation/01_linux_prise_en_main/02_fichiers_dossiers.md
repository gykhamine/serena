# 02 — Fichiers et dossiers : les commandes de base

## Les commandes essentielles (Bash)
```bash
pwd                         # dossier courant
ls -l                       # liste détaillée (droits, propriétaire, taille, date)
ls -lah                     # + fichiers cachés, tailles lisibles
mkdir projet                # créer un dossier
mkdir -p a/b/c              # créer toute une chaîne de dossiers
touch notes.txt             # créer un fichier vide (ou mettre à jour sa date)
cp notes.txt copie.txt      # copier
cp -r projet sauvegarde     # copier un dossier entier
mv copie.txt autre.txt      # renommer OU déplacer
rm autre.txt                # supprimer (SANS corbeille)
rmdir vide                  # supprimer un dossier vide
rm -r projet                # supprimer un dossier et son contenu
stat notes.txt              # détails : taille, droits, dates, inode
file image.png              # type réel du contenu
```
**`rm` est définitif.** Pas de corbeille en ligne de commande.

## Jokers (globbing)
Le shell développe les motifs **avant** de lancer la commande :
```bash
ls *.py              # tous les .py
ls data_?.csv        # un seul caractère à la place du ?
ls [abc]*.txt        # commence par a, b ou c
ls {main,test}.py    # main.py et test.py
```

## Liens
- **Lien symbolique** : un raccourci qui pointe vers un chemin.
- **Lien physique** : un second nom pour le même contenu (même inode).
```bash
ln -s /var/log/messages ~/journal     # symbolique
ln original.txt autre-nom.txt         # physique
readlink ~/journal                    # où pointe le lien ?
```

## Rechercher
```bash
find . -name "*.py"                    # par nom
find /var/log -type f -size +10M       # fichiers de plus de 10 Mo
find . -type f -mtime -1               # modifiés dans les dernières 24 h
find . -name "*.tmp" -delete           # chercher PUIS supprimer (à vérifier avant !)
locate nom                             # recherche rapide dans un index (si disponible)
which python3                          # où est ce programme ?
```

## Python
```python
import shutil, os
from pathlib import Path

d = Path("projet/src"); d.mkdir(parents=True, exist_ok=True)
f = d / "notes.txt"
f.write_text("bonjour\n", encoding="utf-8")
print(f.read_text(encoding="utf-8"), f.stat().st_size)

shutil.copy(f, d / "copie.txt")             # copier
f.rename(d / "autre.txt")                   # renommer / déplacer
for p in Path(".").rglob("*.txt"):          # équivalent de find
    print(p)
(d / "copie.txt").unlink()                  # supprimer un fichier
shutil.rmtree("projet")                     # supprimer un dossier et son contenu
os.symlink("/etc/hostname", "lien")         # lien symbolique
```

## JavaScript (Node)
```js
const fs = require("fs");
fs.mkdirSync("projet/src", { recursive: true });
fs.writeFileSync("projet/src/notes.txt", "bonjour\n");
console.log(fs.readFileSync("projet/src/notes.txt", "utf8"));
fs.copyFileSync("projet/src/notes.txt", "projet/src/copie.txt");
fs.renameSync("projet/src/copie.txt", "projet/src/autre.txt");
fs.rmSync("projet", { recursive: true, force: true });
```

## C++
```cpp
#include <filesystem>
#include <fstream>
namespace fs = std::filesystem;
fs::create_directories("projet/src");
ofstream("projet/src/notes.txt") << "bonjour\n";
fs::copy_file("projet/src/notes.txt", "projet/src/copie.txt");
fs::rename("projet/src/copie.txt", "projet/src/autre.txt");
for (auto& e : fs::recursive_directory_iterator("projet")) cout << e.path() << endl;
fs::remove_all("projet");
```

## Pièges à retenir
- `rm -rf` avec une variable vide peut viser un mauvais dossier : `rm -rf "$DIR/"` si `$DIR` est vide supprime depuis `/`. Toujours vérifier la variable (`${DIR:?}`).
- Toujours **tester** un `find ... -delete` en le lançant d'abord sans `-delete`.
- Copier un dossier sans `-r` échoue ; déplacer entre disques copie puis supprime.
- Les noms de fichiers peuvent contenir espaces et retours à la ligne : toujours mettre les variables entre guillemets.

## Exercices
1. Crée l'arbre `tp/a/b` et un fichier dans chaque dossier, puis liste-le avec `find`.
2. Fais un lien symbolique vers un fichier et supprime l'original : que devient le lien ?
3. Écris un script Python qui supprime les `.tmp` de plus de 7 jours dans un dossier.
