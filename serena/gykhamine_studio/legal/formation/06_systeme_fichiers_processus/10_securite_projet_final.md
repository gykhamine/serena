# 10 — Sécurité, bonnes pratiques, erreurs fréquentes et projet final

## Gérer les erreurs système avec des exceptions
Presque toute opération sur le système peut échouer : le monde extérieur n'est pas sous le contrôle de ton programme. Python signale cela par des exceptions de la famille `OSError`.

| Exception | Cause | Équivalent JS (`e.code`) | Équivalent C (`errno`) |
|---|---|---|---|
| `FileNotFoundError` | le chemin n'existe pas | `ENOENT` | `ENOENT` |
| `PermissionError` | droits insuffisants | `EACCES` | `EACCES` |
| `FileExistsError` | existe déjà (`"x"`, `mkdir`) | `EEXIST` | `EEXIST` |
| `IsADirectoryError` | on attendait un fichier | `EISDIR` | `EISDIR` |
| `NotADirectoryError` | on attendait un dossier | `ENOTDIR` | `ENOTDIR` |
| `OSError` (errno 24) | trop de fichiers ouverts | `EMFILE` | `EMFILE` |
| `OSError` (errno 28) | disque plein | `ENOSPC` | `ENOSPC` |

```python
from pathlib import Path

def lire_config(chemin):
    try:
        return Path(chemin).read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"{chemin} n'existe pas : valeurs par défaut utilisées")
    except PermissionError:
        print(f"Pas le droit de lire {chemin}")
    except OSError as e:                      # toutes les autres erreurs système
        print(f"Erreur système : {e.strerror} (code {e.errno})")
    return ""
```
Attrape les exceptions **les plus précises d'abord**, et seulement celles que tu sais traiter. En cas de doute, laisse l'erreur remonter (voir le cours de POO sur les exceptions personnalisées).

## Sécurité : les bons réflexes

| Risque | Exemple | Parade |
|---|---|---|
| **Traversée de chemin** (*path traversal*) | un utilisateur donne `../../etc/passwd` comme nom de fichier | résoudre le chemin et vérifier qu'il reste dans le dossier autorisé |
| **Injection de commande** | `subprocess.run(f"ls {nom}", shell=True)` | passer une **liste**, jamais `shell=True` avec des données externes |
| **Extension trompeuse** | `facture.pdf.exe` | vérifier la signature (README 04), ne jamais exécuter un fichier reçu |
| **Droits trop larges** | `chmod 777`, clé privée en `644` | moindre privilège : `600` pour les secrets, `755`/`644` sinon |
| **Secrets en clair** | mot de passe écrit dans le code | variables d'environnement, fichier `.env` en `600`, hors du dépôt |
| **Fichier temporaire prévisible** | `/tmp/data.txt` | `tempfile` (noms aléatoires, droits restreints) |
| **Suppression malencontreuse** | `shutil.rmtree(chemin)` avec `chemin` vide ou `"/"` | vérifier le chemin, proposer un mode « simulation » |
| **Programme lancé en administrateur** | `sudo python script.py` « pour que ça marche » | comprendre quelle permission manque et ne donner que celle-là |

### Parade à la traversée de chemin
```python
from pathlib import Path

def chemin_sur(base: Path, nom_demande: str) -> Path:
    base = base.resolve()
    cible = (base / nom_demande).resolve()          # résout aussi les ".." et les liens
    if not cible.is_relative_to(base):              # Python 3.9+
        raise PermissionError(f"Sortie du dossier interdite : {nom_demande}")
    return cible

chemin_sur(Path("public"), "images/logo.png")       # accepté
chemin_sur(Path("public"), "../secret.txt")         # PermissionError
```
Même précaution quand on **décompresse** une archive reçue : un nom de membre `../../x` peut écrire hors du dossier prévu.

## Erreurs fréquentes

| Erreur | Symptôme | Correction |
|---|---|---|
| Chemin relatif dépendant du répertoire courant | `FileNotFoundError` quand on lance le script d'ailleurs | chemin absolu, ou `Path(__file__).parent / "fichier"` |
| `"\n"` ou `"\t"` dans un chemin Windows : `"C:\nouveau\test"` | chemin illisible | `r"C:\nouveau\test"` ou `pathlib` |
| Ouvrir en `"w"` un fichier à conserver | contenu **effacé** | `"a"` pour ajouter, `"x"` pour interdire l'écrasement |
| Oublier de fermer un fichier | données perdues, `Too many open files` | `with open(...)` |
| Pas d'encodage précisé | accents cassés selon la machine | `encoding="utf-8"` |
| Tout lire en mémoire | programme lent ou tué | parcourir ligne par ligne |
| Tester `exists()` puis agir | course entre le test et l'action | essayer, puis attraper l'exception |
| `rmtree` sur le mauvais chemin | perte de données définitive | simulation d'abord, vérification du chemin |
| `shell=True` avec une entrée utilisateur | injection de commande | `subprocess.run([...])` |
| Confondre programme et processus | « j'ai relancé le programme, mais l'ancien tourne encore » | `ps`, `kill`, vérifier les PID |
| Ignorer le code de sortie | erreur silencieuse en automatisation | `check=True`, `sys.exit(code)` |
| Modifier une variable partagée sans verrou | résultats aléatoires | `Lock`, ou un seul écrivain |
| Compter sur le ramasse-miettes pour fermer les fichiers | fuite de descripteurs | `with`, `finally` |
| Fichier non exécutable | `Permission denied` en lançant `./script.py` | `chmod +x` et un shebang |

## Bonnes pratiques
- **Chemins** : `pathlib`, jamais de concaténation de chaînes ; chemins absolus ou ancrés sur `__file__`.
- **Ressources** : toujours `with` ; libère ce que tu acquiers.
- **Texte** : `encoding="utf-8"` explicite.
- **Fichiers sensibles** : droits `600`, écriture dans un fichier temporaire puis `replace()` pour une écriture atomique.
- **Actions destructrices** : proposer un mode `--simuler`, ne jamais écraser sans le dire.
- **Programmes en ligne de commande** : `argparse`, résultats sur `stdout`, erreurs sur `stderr`, code de sortie significatif.
- **Sous-processus** : liste d'arguments, `timeout`, `check=True`.
- **Moindre privilège** : ne demande que les droits nécessaires.
- **Portabilité** : `pathlib`, `os.sep`, ne pas supposer Linux ; signaler les fonctions POSIX seulement (`os.getuid`, `fork`, `resource`).

## Aide-mémoire Python

```python
from pathlib import Path
import os, shutil, subprocess, sys, tempfile

p = Path("dossier") / "fichier.txt"
p.parent.mkdir(parents=True, exist_ok=True)
p.write_text("texte", encoding="utf-8");  p.read_text(encoding="utf-8")
p.exists(); p.is_file(); p.is_dir(); p.stat().st_size; p.suffix; p.stem; p.name
list(p.parent.iterdir()); list(Path(".").rglob("*.py"))
p.chmod(0o644); p.rename("autre.txt"); p.unlink()
shutil.copy2(a, b); shutil.move(a, b); shutil.rmtree(d)
subprocess.run(["cmd", "arg"], check=True, capture_output=True, text=True, timeout=10)
os.getpid(); os.environ.get("VAR", "défaut"); sys.argv; sys.exit(0)
with open(f, "r", encoding="utf-8") as fh: ...
with tempfile.TemporaryDirectory() as tmp: ...
```

## Projet final : `ranger.py`, un rangeur de dossier

Un petit outil en ligne de commande qui réunit tout le cours :
- **chemins** et **parcours** de dossier (`pathlib`) ;
- **extensions** pour classer les fichiers ;
- **déplacement** sans écraser (`shutil`, noms en collision) ;
- **permissions** et erreurs système (`PermissionError`, `OSError`) ;
- **arguments**, `stdout`/`stderr` et **code de sortie** d'un vrai processus.

Utilisation :
```
python3 ranger.py Telechargements --simuler     # affiche ce qui serait fait
python3 ranger.py Telechargements               # range pour de bon
echo $?                                         # 0 = ok, 1 = erreurs partielles, 2 = dossier absent, 3 = lecture impossible
```

```python
#!/usr/bin/env python3
"""ranger.py : range les fichiers d'un dossier dans des sous-dossiers par type."""
import argparse
import shutil
import sys
from pathlib import Path

CATEGORIES = {
    "images":    {".png", ".jpg", ".jpeg", ".gif", ".svg"},
    "documents": {".pdf", ".docx", ".txt", ".md"},
    "donnees":   {".csv", ".json", ".xml"},
    "code":      {".py", ".js", ".c", ".h"},
    "archives":  {".zip", ".tar", ".gz"},
}


def categorie(fichier: Path) -> str:
    extension = fichier.suffix.lower()
    for nom, extensions in CATEGORIES.items():
        if extension in extensions:
            return nom
    return "autres"


def destination_libre(dossier: Path, nom: str) -> Path:
    """Évite d'écraser un fichier existant : photo.png -> photo (1).png"""
    cible = dossier / nom
    radical, suffixe = Path(nom).stem, Path(nom).suffix
    n = 1
    while cible.exists():
        cible = dossier / f"{radical} ({n}){suffixe}"
        n += 1
    return cible


def ranger(racine: Path, simuler: bool) -> tuple[int, int]:
    """Renvoie (nombre de fichiers traités, nombre d'erreurs)."""
    traites = erreurs = 0
    for element in sorted(racine.iterdir()):
        # On ne touche ni aux dossiers, ni aux liens, ni aux fichiers cachés
        if element.is_symlink() or not element.is_file() or element.name.startswith("."):
            continue
        dossier_cible = racine / categorie(element)
        cible = destination_libre(dossier_cible, element.name)
        print(f"{element.name} -> {cible.relative_to(racine)}")
        if simuler:
            traites += 1
            continue
        try:
            dossier_cible.mkdir(exist_ok=True)
            shutil.move(str(element), str(cible))
            traites += 1
        except PermissionError:
            print(f"  permission refusée : {element.name}", file=sys.stderr)
            erreurs += 1
        except OSError as e:
            print(f"  erreur système : {e}", file=sys.stderr)
            erreurs += 1
    return traites, erreurs


def main() -> int:
    parser = argparse.ArgumentParser(description="Range un dossier par type de fichier")
    parser.add_argument("dossier", type=Path, help="dossier à ranger")
    parser.add_argument("-n", "--simuler", action="store_true",
                        help="affiche ce qui serait fait, sans rien déplacer")
    args = parser.parse_args()

    if not args.dossier.is_dir():
        print(f"Dossier introuvable : {args.dossier}", file=sys.stderr)
        return 2
    try:
        traites, erreurs = ranger(args.dossier, args.simuler)
    except PermissionError:
        print(f"Lecture impossible : {args.dossier}", file=sys.stderr)
        return 3

    verbe = "à déplacer" if args.simuler else "déplacé(s)"
    print(f"{traites} fichier(s) {verbe}, {erreurs} erreur(s)")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
```

### Ce que fait chaque partie
- `categorie` : décide du sous-dossier d'après `suffix.lower()` (`.PNG` et `.png` sont traités pareil).
- `destination_libre` : ne **jamais écraser** ; `photo.png` devient `photo (1).png` en cas de collision.
- `ranger` : ignore les dossiers, les liens symboliques et les fichiers cachés ; en mode `--simuler`, n'écrit rien sur le disque ; attrape `PermissionError` et `OSError` **par fichier** pour qu'une erreur n'arrête pas tout.
- `main` : lit les arguments, envoie les erreurs sur `stderr`, et renvoie un **code de sortie** que `sys.exit` transmet au système.

### Pistes d'extension (exercices)
1. Ajouter une catégorie `audio` (`.mp3`, `.wav`) et `video` (`.mp4`, `.mkv`).
2. Classer par **signature** (README 04) plutôt que par extension, pour déjouer les extensions trompeuses.
3. Écrire un **journal** `ranger.log` (date, fichier, destination) et l'ouvrir en mode ajout.
4. Ajouter une option `--annuler` qui lit le journal et remet chaque fichier à sa place.
5. Ajouter `--recursif` avec `rglob`, en évitant de re-ranger les sous-dossiers de catégories.
6. Utiliser `subprocess` pour appeler `file --brief` sur les fichiers d'extension inconnue.
7. Régler les permissions des fichiers déplacés dans `documents` à `644`, et signaler ceux qui sont exécutables sans raison.
8. Réécrire le cœur en **JavaScript** (`fs.readdirSync`, `fs.renameSync`) puis une version minimale en **C** (`opendir`, `readdir`, `rename`).
9. Écrire des tests `pytest` avec `tmp_path` (dossier temporaire fourni par pytest) pour les cas : collision, fichier caché, dossier absent.

## À retenir
Un programme est un **processus** qui demande au système des **ressources** et des **droits** ; le système peut refuser, et le programme doit s'y attendre. Les fichiers sont des octets nommés dans une arborescence ; l'extension est une étiquette, la permission est une règle, la signature est la vérité. Écris des programmes qui **ferment ce qu'ils ouvrent, vérifient ce qu'ils reçoivent, et signalent leurs échecs** par une exception, un message sur `stderr` et un code de sortie.
