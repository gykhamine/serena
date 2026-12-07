# 02 — Lire et écrire des fichiers

## Le principe : ouvrir, utiliser, fermer
Pour utiliser un fichier, un programme le **demande au système** (*ouvrir*). Le système renvoie un **descripteur** (un petit numéro, voir README 07). Le programme lit ou écrit, puis **ferme** le fichier pour rendre la ressource.

## Python : `open` et `with`
```python
with open("notes.txt", "w", encoding="utf-8") as f:   # écrire (crée ou ÉCRASE)
    f.write("Première ligne\n")
    f.write("Deuxième ligne\n")

with open("notes.txt", "r", encoding="utf-8") as f:   # lire
    contenu = f.read()                                 # tout d'un coup
print(contenu)
```
`with` ferme le fichier **automatiquement**, même en cas d'erreur. Prends toujours cette habitude.

### Les modes

| Mode | Effet | Si le fichier n'existe pas |
|---|---|---|
| `"r"` | lecture (défaut) | `FileNotFoundError` |
| `"w"` | écriture, **efface** l'ancien contenu | créé |
| `"a"` | ajout à la fin | créé |
| `"x"` | création exclusive | erreur si le fichier **existe déjà** |
| `"+"` | lecture **et** écriture (`"r+"`) | — |
| `"b"` | mode **binaire** (octets) : `"rb"`, `"wb"` | — |
| `"t"` | mode **texte** (défaut) | — |

### Façons de lire
```python
with open("notes.txt", encoding="utf-8") as f:
    premiere = f.readline()          # une ligne
    reste = f.readlines()            # liste des lignes restantes

with open("notes.txt", encoding="utf-8") as f:
    for ligne in f:                  # ligne par ligne : économe en mémoire
        print(ligne.rstrip("\n"))
```
Raccourcis de `pathlib` pour les petits fichiers :
```python
from pathlib import Path
Path("notes.txt").write_text("Bonjour\n", encoding="utf-8")
print(Path("notes.txt").read_text(encoding="utf-8"))
Path("image.bin").write_bytes(b"\x00\x01\x02")
print(Path("image.bin").read_bytes())      # b'\x00\x01\x02'
```

### Texte contre binaire
- **Texte** : Python convertit les octets en caractères (`str`) selon un **encodage**. Précise toujours `encoding="utf-8"` : sans cela, Python utilise la valeur par défaut de la machine, et le même programme se comporte différemment d'un poste à l'autre.
- **Binaire** : on lit/écrit des `bytes` bruts, sans conversion. Obligatoire pour les images, PDF, archives, programmes.

```python
with open("photo.png", "rb") as src, open("copie.png", "wb") as dst:
    dst.write(src.read())            # copie octet par octet
```

### Le curseur
Un fichier ouvert a une **position courante**. `f.tell()` la donne, `f.seek(0)` revient au début. Lire déplace le curseur : relire deux fois sans `seek(0)` renvoie du vide la seconde fois.

### Les tampons
Les écritures sont d'abord gardées en mémoire (*tampon*) et envoyées au disque plus tard. `f.flush()` force l'envoi ; `close()` (donc `with`) le fait aussi. Si le programme plante sans fermer, des données peuvent être perdues.

## JavaScript (Node.js)
```js
const fs = require("node:fs");

fs.writeFileSync("notes.txt", "Première ligne\n", "utf8");   // écrase
fs.appendFileSync("notes.txt", "Deuxième ligne\n", "utf8");  // ajoute
const contenu = fs.readFileSync("notes.txt", "utf8");
console.log(contenu);

// Version asynchrone (ne bloque pas le programme) :
const fsp = require("node:fs/promises");
(async () => {
  const txt = await fsp.readFile("notes.txt", "utf8");
  console.log(txt.length);
})();
```
Sans l'encodage `"utf8"`, Node renvoie un `Buffer` (des octets).

## C
```c
#include <stdio.h>

int main(void) {
    FILE *f = fopen("notes.txt", "w");
    if (f == NULL) { perror("fopen"); return 1; }   // TOUJOURS vérifier
    fputs("Première ligne\n", f);
    fprintf(f, "Nombre : %d\n", 42);
    fclose(f);                                      // à la main !

    f = fopen("notes.txt", "r");
    if (f == NULL) { perror("fopen"); return 1; }
    char ligne[256];
    while (fgets(ligne, sizeof ligne, f) != NULL)
        printf("%s", ligne);
    fclose(f);
    return 0;
}
```
`fopen` renvoie `NULL` en cas d'échec ; `perror` affiche la raison (« No such file or directory », « Permission denied »…). Modes : `"r"`, `"w"`, `"a"`, avec `"b"` pour le binaire (`"rb"`, `"wb"`) et les fonctions `fread` / `fwrite`.

## À retenir
Ouvrir → utiliser → fermer. En Python : `with open(..., encoding="utf-8")`. `"w"` **écrase** sans prévenir. Texte et binaire sont deux modes différents. Ligne par ligne pour les gros fichiers.

## Exercices
1. Écris un programme qui demande des phrases à l'utilisateur et les ajoute à `journal.txt` (mode `"a"`).
2. Lis `journal.txt` et affiche chaque ligne numérotée.
3. Copie un fichier image en mode binaire, puis compare les tailles.
4. Essaie `open("existe.txt", "x")` deux fois de suite : que se passe-t-il à la seconde ?
