# 06 — Utilisateurs, groupes et privilèges

## Définition
Linux est **multi-utilisateur**. Chaque utilisateur a un identifiant numérique **UID**, appartient à un ou plusieurs **groupes** (GID). L'administrateur, **root**, a l'UID `0` et peut tout faire : c'est un compte à utiliser le moins possible.

Les programmes (processus) tournent avec l'identité de l'utilisateur qui les lance : c'est ce qui limite les dégâts en cas de faille.

## Les fichiers de comptes
| Fichier | Contenu | Lisible par |
|---|---|---|
| `/etc/passwd` | nom, UID, GID, dossier personnel, shell | tous |
| `/etc/shadow` | empreintes des mots de passe | **root seulement** |
| `/etc/group` | groupes et leurs membres | tous |
| `/etc/sudoers` | qui peut utiliser `sudo` | root (modifier avec `visudo`) |

```
isac:x:1000:1000:Isac:/home/isac:/bin/bash
nom : x (mdp dans shadow) : UID : GID : commentaire : dossier : shell
```
Les UID système (services) sont généralement **inférieurs à 1000**, les comptes humains au-dessus.

## Bash (référence)
```bash
whoami                      # utilisateur courant
id                          # UID, GID et groupes
groups                      # groupes de l'utilisateur
getent passwd isac          # infos d'un compte
who                         # utilisateurs connectés
last | head                 # dernières connexions

sudo commande               # exécuter UNE commande avec les droits administrateur
sudo -l                     # ce que j'ai le droit de faire avec sudo
su - autre                  # ouvrir une session comme un autre utilisateur
passwd                      # changer son mot de passe
```
Gestion des comptes (droits administrateur) :
```bash
sudo useradd -m -s /bin/bash alice     # créer un utilisateur avec son dossier personnel
sudo passwd alice                      # définir son mot de passe
sudo groupadd equipe                   # créer un groupe
sudo usermod -aG equipe alice          # AJOUTER alice au groupe (-a indispensable)
sudo userdel -r alice                  # supprimer le compte et son dossier
```
`usermod -G` **sans** `-a` remplace tous les groupes de l'utilisateur.

## sudo plutôt que root
- Travailler avec un compte ordinaire, élever les droits **commande par commande**.
- `sudo` journalise qui a fait quoi.
- Modifier les règles avec `sudo visudo` (vérifie la syntaxe avant d'enregistrer : une erreur peut verrouiller l'administration).

## Python
```python
import os, pwd, grp, getpass

print(os.getuid(), os.getgid(), getpass.getuser())
info = pwd.getpwnam(getpass.getuser())
print(info.pw_dir, info.pw_shell)
print([g.gr_name for g in grp.getgrall() if getpass.getuser() in g.gr_mem])
print(os.getgroups())

if os.geteuid() == 0:
    raise SystemExit("Ne pas exécuter ce programme en root")
```

## JavaScript (Node)
```js
const os = require("os");
const u = os.userInfo();
console.log(u.username, u.uid, u.gid, u.homedir, u.shell);
console.log(process.getuid(), process.geteuid());
if (process.getuid() === 0) { console.error("Ne pas exécuter en root"); process.exit(1); }
```

## C++
```cpp
#include <unistd.h>
#include <pwd.h>
cout << "UID " << getuid() << " GID " << getgid() << endl;
passwd* p = getpwuid(getuid());
if (p) cout << p->pw_name << " " << p->pw_dir << endl;
if (geteuid() == 0) { cerr << "refus : exécution en root" << endl; return 1; }
```
`getuid` = identité réelle, `geteuid` = identité **effective** (celle qui sert aux contrôles de droits ; diffère avec setuid).

## Bonne pratique : un compte par service
Un serveur web ou une application ne doit **jamais** tourner en root : on crée un compte système dédié, sans shell de connexion (`/sbin/nologin`) et propriétaire de ses seuls fichiers. Si l'application est compromise, l'attaquant n'a que les droits de ce compte.

## Pièges à retenir
- Ne pas se connecter en root par habitude ; ne pas lancer un éditeur ou un navigateur avec `sudo`.
- Un mot de passe de compte est stocké **haché** dans `/etc/shadow` (jamais en clair).
- Après `usermod -aG`, il faut **rouvrir la session** pour que les nouveaux groupes prennent effet.
- Vérifier `sudo -l` avant de supposer qu'un utilisateur est bien limité.

## Exercices
1. Affiche ton UID, tes groupes et ton shell, en Bash puis en Python.
2. Trouve combien de comptes ont `/sbin/nologin` ou `/bin/false` comme shell.
3. Écris un programme qui refuse de démarrer s'il est lancé en root.
