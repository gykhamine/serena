# 14 — Écrire du code et des scripts sûrs sous Linux

> Les failles viennent le plus souvent du **code que l'on écrit** : entrée non vérifiée, fichier temporaire prévisible, secret exposé, droits trop larges.

## 1. Les entrées sont hostiles
Tout ce qui vient de l'extérieur — argument, variable d'environnement, nom de fichier, contenu réseau — est à valider avec une **liste blanche**.
```bash
#!/bin/bash
set -euo pipefail
nom="${1:?nom requis}"
[[ "$nom" =~ ^[A-Za-z0-9_]{3,20}$ ]] || { echo "nom invalide" >&2; exit 2; }
```
```python
import re
def valider(nom: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_]{3,20}", nom):
        raise ValueError("nom invalide")
    return nom
```
```js
const ok = n => /^[A-Za-z0-9_]{3,20}$/.test(n);
```
```cpp
#include <regex>
bool ok(const string& n) { return regex_match(n, regex("[A-Za-z0-9_]{3,20}")); }
```

## 2. Pas d'injection de commande
```bash
# DANGEREUX                          # SÛR
eval "$saisie"                       # (ne jamais utiliser eval avec une entrée externe)
rm -rf $dossier/                     rm -rf -- "${dossier:?}/"
```
```python
import subprocess
subprocess.run(["grep", "-r", "--", motif, dossier], check=True)       # liste, sans shell
```
```cpp
// system(("grep " + saisie).c_str());   ← JAMAIS.   Utiliser fork + execv avec un tableau d'arguments.
```
Le tiret double `--` indique « tout ce qui suit est un nom, pas une option » : il bloque les noms qui commencent par `-`.

## 3. Fichiers temporaires
Un nom prévisible (`/tmp/fichier.tmp`) permet à un autre utilisateur de placer un **lien symbolique** à cet endroit et de détourner l'écriture.
```bash
tmp=$(mktemp)                          # fichier créé avec droits 600, nom aléatoire
tmpdir=$(mktemp -d)                    # dossier privé
trap 'rm -rf "$tmp" "$tmpdir"' EXIT    # nettoyage garanti
```
```python
import tempfile
with tempfile.NamedTemporaryFile("w", delete=True) as f:      # droits 600, nom imprévisible
    f.write("données")
    f.flush()
with tempfile.TemporaryDirectory() as d:
    print(d)                                                  # supprimé à la sortie
```
```js
const fs = require("fs"), os = require("os"), path = require("path");
const d = fs.mkdtempSync(path.join(os.tmpdir(), "app-"));     // dossier privé
```
```cpp
char modele[] = "/tmp/appXXXXXX";
int fd = mkstemp(modele);          // crée et ouvre de façon atomique, droits 600
```

## 4. Créer les fichiers avec les bons droits
```bash
umask 077                                     # tout ce qui est créé est privé
( umask 077; echo "$secret" > cle.txt )       # seulement pour cette commande
```
```python
import os
fd = os.open("cle.txt", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)   # O_EXCL : échoue si le fichier existe
```
Créer d'abord puis `chmod` laisse un instant où le fichier est lisible.

## 5. Chemins : empêcher de sortir du dossier autorisé
```python
from pathlib import Path
RACINE = Path("/srv/donnees").resolve()
def ouvrir(nom):
    chemin = (RACINE / nom).resolve()                 # suit les liens et résout « .. »
    if not chemin.is_relative_to(RACINE):
        raise PermissionError("hors du dossier autorisé")
    return chemin.open("rb")
```
```js
const path = require("path");
const racine = "/srv/donnees";
const chemin = path.resolve(racine, nom);
if (!chemin.startsWith(racine + path.sep)) throw new Error("hors du dossier autorisé");
```
```cpp
auto chemin = fs::weakly_canonical(fs::path("/srv/donnees") / nom);
// vérifier que le début du chemin correspond bien à /srv/donnees
```

## 6. Secrets : jamais dans le code, jamais dans la ligne de commande
```bash
# MAUVAIS : visible par tous avec « ps » et dans l'historique
./app --mot-de-passe "abc123"

# MIEUX : variable d'environnement, ou fichier à droits 600
export CLE_API=$(cat ~/.secrets/cle_api)
./app
```
```python
import os
cle = os.environ["CLE_API"]                      # échoue clairement si absente
```
```js
const cle = process.env.CLE_API;
```
```cpp
const char* cle = getenv("CLE_API");
```
- Ne jamais committer de secret dans Git : fichier `.env` dans `.gitignore`.
- Protéger les fichiers de secrets : `chmod 600`.
- Ne jamais écrire un secret dans un journal.

## 7. Abandonner les privilèges
Un programme qui doit démarrer en root (ex. ouvrir un port inférieur à 1024) doit ensuite **basculer** sur un compte ordinaire.
```python
import os, pwd
def abandonner_privileges(nom="monapp"):
    if os.getuid() != 0:
        return
    p = pwd.getpwnam(nom)
    os.setgroups([])                 # retirer les groupes supplémentaires
    os.setgid(p.pw_gid)              # d'abord le groupe
    os.setuid(p.pw_uid)              # ensuite l'utilisateur (irréversible)
```
Alternative recommandée : laisser **systemd** faire (`User=`, `NoNewPrivileges=`, README 10).

## 8. Conditions de concurrence (TOCTOU)
Entre « vérifier » et « utiliser », la situation peut changer.
```python
# FRAGILE : entre exists() et open(), un autre processus peut intervenir
if not os.path.exists(f): open(f, "w")
# ROBUSTE : l'opération atomique fait la vérification
open(f, "x")                                     # lève FileExistsError s'il existe déjà
```
Même idée en C avec `O_CREAT | O_EXCL`. Pour remplacer un fichier sans moment intermédiaire : écrire dans un fichier temporaire du **même dossier**, puis `os.replace(tmp, final)` (atomique).

## 9. Erreurs et journaux
- Journaliser les événements importants (connexion, refus, erreur) avec l'heure et l'identité, **sans** secrets.
- Afficher à l'utilisateur un message **neutre** ; le détail va dans le journal.
- Un code de retour non nul à chaque échec, et ne jamais ignorer une erreur silencieusement.
```python
import logging
logging.basicConfig(filename="app.log", level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.warning("accès refusé pour %s", utilisateur)
```

## 10. Dépendances et exécution
- Ne pas exécuter de code téléchargé sans le lire : jamais `curl ... | sudo bash` à l'aveugle.
- Vérifier une somme de contrôle : `sha256sum -c fichier.sha256`.
- Définir explicitement le `PATH` dans un script privilégié : `PATH=/usr/bin:/bin`.
- Lancer les tâches non fiables avec des limites (`timeout`, `ulimit`, README 12) et un compte dédié.

## Liste de contrôle d'un script ou d'un programme
- [ ] Mode strict (`set -euo pipefail`) ou gestion explicite des erreurs
- [ ] Entrées validées par liste blanche
- [ ] Aucune commande construite par concaténation de texte externe
- [ ] Fichiers temporaires via `mktemp` / `tempfile`, droits `600`
- [ ] Chemins confinés à un dossier autorisé
- [ ] Secrets hors du code et hors de la ligne de commande
- [ ] Privilèges minimaux, jamais en root sans nécessité
- [ ] Timeouts, limites de taille, nettoyage à la sortie (`trap`)
- [ ] Journaux utiles sans données sensibles

## Pièges à retenir
- La commodité (`chmod 777`, `shell=True`, root partout) est presque toujours la source des failles.
- La sécurité est plus simple à intégrer **dès l'écriture** qu'à ajouter ensuite.
- Relire ses scripts avec un regard d'attaquant : « que se passe-t-il si cette valeur est vide, énorme, ou piégée ? »

## Exercices
1. Réécris un script qui construit `rm -rf $1/*` pour qu'il soit sûr face à un argument vide.
2. Écris une fonction Python qui sert des fichiers uniquement depuis un dossier donné et refuse `../`.
3. Fais passer l'un de tes scripts par la liste de contrôle et corrige trois points.
