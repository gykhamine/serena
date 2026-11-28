# 04 — Extensions, types et formats de fichiers

## Qu'est-ce qu'une extension ?
L'**extension** est la partie du nom qui suit le **dernier point** : `rapport.txt` → `.txt`, `archive.tar.gz` → `.gz` (et `.tar.gz` si l'on parle de l'ensemble).

C'est une **convention**, pas une garantie. Elle indique ce que le fichier *est censé* contenir. Renommer `photo.png` en `photo.txt` ne change **pas** un seul octet du contenu : c'est toujours une image, mais les programmes seront trompés sur sa nature.

À quoi sert-elle ?
- **Windows et les interfaces graphiques** : choisir le programme qui ouvre le fichier (double-clic), l'icône.
- **Les humains** : savoir d'un coup d'œil de quoi il s'agit.
- **Les outils** : filtrer (`*.py`), compiler (`.c` → `.o`), configurer.

Sous **Linux/macOS**, le système s'appuie moins sur l'extension : ce qui rend un fichier *exécutable*, c'est sa **permission `x`** (README 05) ; le contenu, lui, est identifié par ses premiers octets.

## Extensions courantes

| Famille | Extensions | Nature |
|---|---|---|
| Texte brut | `.txt`, `.md`, `.log` | texte |
| Données | `.csv`, `.json`, `.xml`, `.yaml`, `.ini` | texte structuré |
| Code source | `.py`, `.js`, `.c`, `.h`, `.java`, `.html`, `.css` | texte |
| Scripts | `.sh`, `.bat`, `.ps1` | texte exécutable par un interpréteur |
| Programmes | `.exe`, `.dll` (Windows) · `.so` (Linux) · `.app` (macOS) | binaire exécutable |
| Archives | `.zip`, `.tar`, `.gz`, `.7z` | binaire (conteneur compressé) |
| Documents | `.pdf`, `.docx`, `.xlsx` | binaire (`.docx` et `.xlsx` sont des `.zip` de fichiers XML !) |
| Images | `.png`, `.jpg`, `.gif`, `.svg` | binaire (`.svg` est du texte XML) |
| Audio / vidéo | `.mp3`, `.wav`, `.mp4` | binaire |

## Texte ou binaire ?
- **Fichier texte** : les octets représentent des caractères selon un **encodage** (UTF-8 aujourd'hui dans l'immense majorité des cas ; ASCII, Latin-1 pour l'ancien). On peut l'ouvrir dans un éditeur.
- **Fichier binaire** : les octets ont un sens propre à un format (pixels, instructions machine…). Ouvert comme du texte, il affiche du charabia.

Deux pièges du texte :
1. **Encodage** : un fichier écrit en Latin-1 et lu en UTF-8 donne des « Ã© » à la place des « é » (ou une `UnicodeDecodeError`). Précise l'encodage à l'ouverture.
2. **Fin de ligne** : `\n` (Linux/macOS) contre `\r\n` (Windows historique). Le mode texte de Python gère cela pour toi.

## Les « nombres magiques » : le vrai type d'un fichier
Beaucoup de formats commencent par une **signature** fixe, appelée *magic number*. C'est elle qui révèle la vraie nature du fichier.

| Format | Premiers octets | En texte |
|---|---|---|
| PNG | `89 50 4E 47 0D 0A 1A 0A` | `\x89PNG\r\n\x1a\n` |
| JPEG | `FF D8 FF` | — |
| PDF | `25 50 44 46 2D` | `%PDF-` |
| ZIP (et docx, xlsx, jar) | `50 4B 03 04` | `PK\x03\x04` |
| GIF | `47 49 46 38` | `GIF8` |
| Exécutable Linux (ELF) | `7F 45 4C 46` | `\x7fELF` |

```python
SIGNATURES = {
    b"\x89PNG\r\n\x1a\n": "PNG",
    b"%PDF-": "PDF",
    b"PK\x03\x04": "ZIP (ou docx, xlsx, jar…)",
    b"\xff\xd8\xff": "JPEG",
    b"GIF8": "GIF",
    b"\x7fELF": "exécutable Linux (ELF)",
}

def type_reel(chemin):
    with open(chemin, "rb") as f:
        debut = f.read(8)
    for signature, nom in SIGNATURES.items():
        if debut.startswith(signature):
            return nom
    return "inconnu (peut-être du texte)"

print(type_reel("photo.png"))
```
Sous Linux, la commande `file photo.png` fait ce travail pour tous les formats.

## Types MIME
Sur le web et dans les e-mails, on décrit un contenu par un **type MIME** : `text/plain`, `text/html`, `application/json`, `image/png`, `application/pdf`. Python sait deviner le type d'après l'extension :
```python
import mimetypes
print(mimetypes.guess_type("rapport.pdf"))    # ('application/pdf', None)
print(mimetypes.guess_type("photo.jpg"))      # ('image/jpeg', None)
```
Remarque : cette fonction se fie **seulement au nom**, pas au contenu.

## Le shebang : dire quel programme exécute un script
Sous Linux/macOS, la première ligne d'un script peut désigner son interpréteur :
```python
#!/usr/bin/env python3
print("Je suis exécutable directement")
```
Avec la permission `x` (`chmod +x script.py`), on lance `./script.py` sans écrire `python3`.

## JavaScript et C
```js
const path = require("node:path");
const fs = require("node:fs");

console.log(path.extname("archive.tar.gz"));        // .gz

const debut = Buffer.alloc(4);
const fd = fs.openSync("photo.png", "r");
fs.readSync(fd, debut, 0, 4, 0);
fs.closeSync(fd);
console.log(debut.toString("hex"));                 // 89504e47 pour un PNG
```
```c
#include <stdio.h>
#include <string.h>

// Renvoie 1 si le fichier commence par la signature PDF
int est_pdf(const char *chemin) {
    unsigned char buf[5];
    FILE *f = fopen(chemin, "rb");
    if (f == NULL) return 0;
    size_t n = fread(buf, 1, sizeof buf, f);
    fclose(f);
    return n == 5 && memcmp(buf, "%PDF-", 5) == 0;
}
```

## Le danger des extensions trompeuses
- Windows **masque** souvent les extensions connues : `facture.pdf.exe` s'affiche `facture.pdf`, alors que c'est un **programme**. Classique dans les attaques par e-mail.
- Ne **fais jamais confiance** à l'extension d'un fichier fourni par un utilisateur (envoi sur un site, pièce jointe). Vérifie la signature, limite la taille, et ne l'exécute jamais.

## À retenir
Une extension est une étiquette modifiable, pas une preuve. Le contenu réel se lit dans les premiers octets (signature). Distingue texte (avec encodage) et binaire. Sous Linux/macOS, ce n'est pas l'extension qui rend un fichier exécutable, c'est sa permission.

## Exercices
1. Crée un fichier `x.png` contenant du texte simple. Que répond `type_reel` ? Et `mimetypes.guess_type` ?
2. Renomme un vrai `.png` en `.txt` puis redonne-lui `.png` : le contenu a-t-il changé ? (compare les tailles).
3. Écris une fonction `classer(dossier)` qui compte les fichiers par extension (indice : `Path.suffix.lower()` et un dictionnaire).
4. Ouvre un `.docx` avec le module `zipfile` et liste son contenu.
