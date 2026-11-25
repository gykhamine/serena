# 04 — Entrées, sorties, redirections et tubes

## Les trois flux standard
Tout processus reçoit trois **flux** ouverts :

| N° | Nom | Rôle | Par défaut |
|---|---|---|---|
| 0 | `stdin` | entrée | clavier |
| 1 | `stdout` | sortie normale | écran |
| 2 | `stderr` | messages d'erreur | écran |

Séparer sortie normale et erreurs permet de rediriger les résultats sans mélanger les messages d'erreur.

## Redirections (Bash)
```bash
commande > sortie.txt        # écrase le fichier avec stdout
commande >> sortie.txt       # ajoute à la fin
commande 2> erreurs.txt      # redirige stderr
commande > tout.txt 2>&1     # stdout ET stderr dans le même fichier
commande &> tout.txt         # raccourci Bash du précédent
commande 2> /dev/null        # jeter les erreurs
commande < entree.txt        # lit stdin depuis un fichier
```
L'ordre compte : `> f 2>&1` fonctionne, `2>&1 > f` non.

## Les tubes (pipes)
`|` relie la sortie d'un programme à l'entrée du suivant : de petits outils simples, combinés.
```bash
ls -l | wc -l                         # compter les entrées
ps aux | grep python | grep -v grep   # processus python
cat acces.log | cut -d' ' -f1 | sort | uniq -c | sort -rn | head
echo "texte" | tee fichier.txt        # écrit à l'écran ET dans un fichier
```

## Code de retour
Chaque programme termine avec un **code** : `0` = succès, autre = échec.
```bash
ls /existe_pas
echo $?                       # 2 : le code de la dernière commande
mkdir dossier && echo "créé"  # && : exécute si la précédente réussit
cd /nulle_part || echo "échec" # || : exécute si elle échoue
cmd1; cmd2                    # ; : exécute dans tous les cas
set -o pipefail               # un tube échoue si UNE de ses commandes échoue
```

## Python
```python
import subprocess, sys

# stdout et stderr séparés, code de retour
r = subprocess.run(["ls", "/existe_pas"], capture_output=True, text=True)
print(r.returncode, "|", r.stdout, "|", r.stderr)

# un tube : ps aux | grep python
p1 = subprocess.Popen(["ps", "aux"], stdout=subprocess.PIPE)
p2 = subprocess.run(["grep", "python"], stdin=p1.stdout, capture_output=True, text=True)
p1.stdout.close()
print(p2.stdout)

print("résultat")                      # stdout
print("problème", file=sys.stderr)     # stderr
sys.exit(1)                            # code de retour 1
```

## JavaScript (Node)
```js
const { spawnSync } = require("child_process");
const r = spawnSync("ls", ["/existe_pas"], { encoding: "utf8" });
console.log(r.status, r.stdout, r.stderr);

console.log("résultat");                // stdout
console.error("problème");              // stderr
process.exit(1);                        // code de retour
```
Lire stdin : `process.stdin.on("data", d => ...)`.

## C++
```cpp
cout << "résultat" << endl;             // stdout
cerr << "problème" << endl;             // stderr (non tamponné)
string ligne;
while (getline(cin, ligne)) cout << ligne.size() << endl;   // lit stdin (tube ou clavier)
return 1;                               // code de retour de main
```
Appels système : `read(0, ...)`, `write(1, ...)`, `write(2, ...)`. Redirection : `dup2(fd, 1)`.

## Pièges à retenir
- `>` **écrase sans prévenir** : `commande > fichier_important` détruit le contenu. Sécurité : `set -o noclobber`.
- `cat fichier | commande` est souvent inutile : `commande < fichier`.
- Dans `ps | grep x`, `grep` se trouve lui-même dans la liste (d'où `grep -v grep`).
- Toujours tester le **code de retour** d'une commande dans un programme, pas seulement sa sortie.

## Exercices
1. Envoie les erreurs de `find / -name "*.conf"` dans un fichier et les résultats dans un autre.
2. Compte les lignes de sortie de `ls /usr/bin`.
3. Écris un script Python qui affiche un résultat sur stdout, une alerte sur stderr et quitte avec le code 3 ; vérifie avec `echo $?`.
