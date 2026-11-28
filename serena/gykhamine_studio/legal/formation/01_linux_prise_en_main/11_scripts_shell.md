# 11 — Les scripts shell

## Définition
Un **script** est un fichier texte contenant des commandes, exécutées dans l'ordre. Il automatise ce qu'on tape à la main. Le langage est **Bash** (variables, conditions, boucles, fonctions).

```bash
#!/bin/bash                       # « shebang » : quel interpréteur utiliser
set -euo pipefail                 # mode strict (voir plus bas)
echo "Bonjour $USER"
```
```bash
chmod +x script.sh && ./script.sh       # ou : bash script.sh
```

## Mode strict
| Option | Effet |
|---|---|
| `set -e` | s'arrêter dès qu'une commande échoue |
| `set -u` | erreur si une variable n'est pas définie |
| `set -o pipefail` | un tube échoue si une de ses commandes échoue |

## Bash (référence)
```bash
#!/bin/bash
set -euo pipefail

# Variables (pas d'espace autour du =)
nom="Isac"
dossier="/tmp/travail"
resultat=$(date +%F)                    # substitution de commande
echo "Salut $nom, nous sommes le $resultat, ${#nom} lettres"

# Arguments : $1 $2 ... $@ (tous) $# (nombre) $0 (nom du script)
if [[ $# -lt 1 ]]; then
    echo "Usage : $0 fichier" >&2
    exit 2
fi
fichier="$1"

# Conditions
if [[ -f "$fichier" ]]; then echo "fichier"
elif [[ -d "$fichier" ]]; then echo "dossier"
else echo "introuvable"; fi

[[ "$nom" == "Isac" ]] && echo "ok"
[[ -r "$fichier" && -s "$fichier" ]] && echo "lisible et non vide"
# tests : -e existe, -f fichier, -d dossier, -r/-w/-x droits, -s non vide, -z chaîne vide
# nombres : -eq -ne -lt -le -gt -ge     chaînes : == != =~ (expression régulière)

# Boucles
for i in 1 2 3; do echo "tour $i"; done
for f in *.txt; do echo "traite $f"; done
for ((i = 0; i < 3; i++)); do echo $i; done
while read -r ligne; do echo "ligne : $ligne"; done < "$fichier"

# Fonctions
sauvegarder() {
    local source="$1" cible="$2"          # local : variables propres à la fonction
    cp -r -- "$source" "$cible"
}
sauvegarder "$dossier" "/tmp/copie"

# Tableaux
fruits=(pomme poire "kiwi vert")
echo "${fruits[1]}" "${#fruits[@]}"
for x in "${fruits[@]}"; do echo "$x"; done

# Valeurs par défaut
port="${PORT:-8080}"                     # 8080 si PORT n'est pas défini
dest="${1:?destination obligatoire}"    # erreur claire si absent
```

## Les trois guillemets
| Forme | Effet |
|---|---|
| `"$x"` | la variable est développée, les espaces sont préservés |
| `'$x'` | texte littéral, rien n'est développé |
| `$x` (sans guillemets) | **dangereux** : découpé aux espaces et développé par jokers |

**Toujours mettre les variables entre guillemets** : `"$fichier"`.

## Variables d'environnement
```bash
export API_URL="http://localhost:8000"     # visible par les programmes lancés ensuite
env | grep API
echo "$PATH"                               # dossiers où chercher les commandes
PATH="$HOME/bin:$PATH"                     # ajouter un dossier
MA_VAR=x ./programme                       # valable pour cette seule commande
```
Fichiers lus au démarrage du shell : `~/.bashrc` (terminaux interactifs), `~/.bash_profile` (connexion).

## Python
Quand un script devient long ou complexe, Python est plus lisible :
```python
#!/usr/bin/env python3
import os, sys, shutil
from pathlib import Path

def main(argv):
    if len(argv) < 2:
        print(f"Usage : {argv[0]} fichier", file=sys.stderr)
        return 2
    f = Path(argv[1])
    if f.is_file():   print("fichier")
    elif f.is_dir():  print("dossier")
    else:             print("introuvable"); return 1
    port = int(os.environ.get("PORT", "8080"))       # ${PORT:-8080}
    for p in Path(".").glob("*.txt"): print("traite", p)
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
```

## JavaScript (Node)
```js
#!/usr/bin/env node
const fs = require("fs");
const [, , fichier] = process.argv;                  // arguments
if (!fichier) { console.error("Usage : script fichier"); process.exit(2); }
const port = process.env.PORT ?? "8080";
console.log(fs.existsSync(fichier) ? "existe" : "introuvable", port);
```

## C++
```cpp
int main(int argc, char* argv[]) {
    if (argc < 2) { cerr << "Usage : " << argv[0] << " fichier" << endl; return 2; }
    const char* port = getenv("PORT");
    cout << argv[1] << " " << (port ? port : "8080") << endl;
}
```

## Quand choisir Bash, quand choisir Python ?
- **Bash** : enchaîner des commandes, petites automatisations de quelques lignes.
- **Python** : logique, structures de données, JSON, réseau, gestion d'erreurs, plus de ~50 lignes.

## Pièges à retenir
- `set -euo pipefail` en tête de chaque script sérieux.
- Variables **toujours entre guillemets** ; utiliser `--` avant un nom de fichier venant de l'extérieur (`rm -- "$f"`).
- `[ ]` et `[[ ]]` : préférer `[[ ]]` (Bash), plus sûr.
- Un espace oublié autour de `[[`, ou autour d'un `=` d'affectation, casse la syntaxe.
- Vérifier un script avec `bash -n script.sh` (syntaxe) et l'outil `shellcheck` s'il est disponible.
- Une variable modifiée dans un tube (`cmd | while read`) l'est dans un sous-shell : la valeur est perdue après la boucle.

## Exercices
1. Écris un script qui prend un dossier en argument et affiche le nombre de fichiers et sa taille totale.
2. Ajoute des valeurs par défaut et un message d'usage si l'argument manque.
3. Réécris le même script en Python et compare.
