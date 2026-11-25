# 06 — `sudo` et `sudoers` : exécuter une commande sous une autre identité

## Ce que fait `sudo`, pas à pas
`sudo` est un programme **setuid root** (README 03). Quand on tape `sudo systemctl restart monservice` :
```
1. sudo démarre avec euid = 0 (bit setuid), ruid = vous
2. il lit /etc/sudoers et /etc/sudoers.d/*  : « cette commande est-elle permise à cet utilisateur ? »
3. si un mot de passe est requis : PAM authentifie (README 05) — le vôtre par défaut
4. il construit un ENVIRONNEMENT propre (env_reset) et choisit l'identité cible (root par défaut)
5. il ouvre une session PAM, change les identités (initgroups, setresgid, setresuid)
6. execve de la commande, avec les arguments exacts demandés
7. il journalise (syslog / journal) : qui, quand, quelle commande
```
Le noyau ne sait rien de `sudoers`. Tout le contrôle est **dans `sudo` lui-même** : si l'on peut le contourner (ou lui faire exécuter autre chose), **il n'y a plus de contrôle**.

## Premier réflexe : ne jamais modifier le fichier à la main
```bash
sudo visudo                         # édite /etc/sudoers avec VÉRIFICATION de syntaxe
sudo visudo -f /etc/sudoers.d/monapp   # un fichier par application
visudo -c                           # vérifier l'ensemble ; visudo -cf fichier : vérifier un fichier
```
Une **erreur de syntaxe** dans `/etc/sudoers` **désactive sudo pour tout le monde**. `visudo` verrouille le fichier, édite une copie, vérifie, puis remplace. Si `sudo` est cassé et que `root` n'a aucun autre moyen : démarrage de secours ou `pkexec` (si Polkit l'autorise).

Règles pour les fichiers de `/etc/sudoers.d/` :
- propriétaire `root:root`, mode **`0440`** ; sinon sudo les **ignore ou refuse** ;
- un nom de fichier contenant un **point** (`.`) ou finissant par **`~`** est **ignoré** (c'est volontaire : `.bak`, `.dpkg-old`) ;
- ordre de lecture : **alphabétique** ; **la dernière règle qui correspond l'emporte** (voir plus bas) ;
- activé par `@includedir /etc/sudoers.d` à la fin de `/etc/sudoers` (écrit `#includedir` sur les anciennes versions : ce `#` n'est **pas** un commentaire dans ce cas).

## La syntaxe d'une règle
```
 qui     où   = (en tant que : groupe)   ÉTIQUETTES:   commandes
 alice   ALL  = (root)                   NOPASSWD:     /usr/bin/systemctl restart monservice
```
| Champ | Signification | Exemples |
|---|---|---|
| **qui** | utilisateur, **`%groupe`**, alias, `ALL` | `alice`, `%sudo`, `%developpeurs`, `#1000` (uid) |
| **où** | nom de la machine (utile avec un `sudoers` partagé) | `ALL`, `poste1` |
| **(en tant que)** | utilisateur cible **:** groupe cible | `(root)`, `(www-data)`, `(ALL)`, `(root:ALL)` |
| **étiquettes** | modifient le comportement | `NOPASSWD:`, `PASSWD:`, `NOEXEC:`, `SETENV:`, `LOG_OUTPUT:` |
| **commandes** | **chemin absolu** (+ arguments), alias, `ALL` | `/usr/bin/apt update`, `sudoedit /etc/hosts` |

Les règles par défaut des distributions :
```
root    ALL=(ALL:ALL) ALL
%sudo   ALL=(ALL:ALL) ALL          # Debian/Ubuntu : le groupe « sudo » peut tout
%wheel  ALL=(ALL)     ALL          # Fedora/RHEL/Arch : le groupe « wheel »
```
Donner **l'appartenance à ce groupe** (`usermod -aG sudo alice`) = donner **root à alice**.

## Les alias : lisibilité
```
User_Alias   EQUIPE   = alice, bob, %developpeurs
Runas_Alias  SERVICES = www-data, postgres
Host_Alias   SERVEURS = web1, web2
Cmnd_Alias   JOURNAUX = /usr/bin/journalctl -u monservice --no-pager, /usr/bin/tail -n 200 /var/log/monservice.log

EQUIPE  SERVEURS = (root)      NOPASSWD: JOURNAUX
EQUIPE  ALL      = (SERVICES)  /usr/bin/psql monbase
```
Un alias ne sert **qu'à nommer** ; il n'ajoute aucun droit.

## Les arguments : la précision est la sécurité
| Écriture | Sens |
|---|---|
| `/usr/bin/systemctl` | **n'importe quels** arguments (donc `systemctl edit`, `link`…) |
| `/usr/bin/systemctl restart monservice` | **exactement** ces arguments |
| `/usr/bin/systemctl restart *` | `restart` suivi de **n'importe quoi** (y compris des espaces et des options) |
| `/usr/bin/systemctl ""` | **aucun** argument autorisé |
| `sha256:<empreinte> /usr/local/bin/outil` | seulement si le fichier a **cette empreinte** |
| `sudoedit /etc/monapp.conf` | édition **sécurisée** (voir plus bas) |

Le joker `*` de sudoers **ne s'arrête pas aux espaces ni aux `/`** : c'est un `fnmatch` sur la ligne d'arguments **entière**.

## Les pièges les plus fréquents (et leurs remèdes)
| Piège | Pourquoi c'est grave | Remède |
|---|---|---|
| `/usr/bin/cat /var/log/*` | `cat /var/log/../../etc/shadow` correspond | lister les **fichiers exacts** ; ou un programme dédié qui valide |
| autoriser `vi`, `less`, `more`, `man`, `find`, `awk`, `tar`, `git`, `python`, `systemctl status` | une **échappée vers un shell** (`:!sh`, `!sh` du pager, `-exec`, `--checkpoint-action`) donne **root complet** | `sudoedit` ; étiquette **`NOEXEC:`** (barrière **partielle**, contournable par un binaire statique) ; `--no-pager` ; ne pas autoriser d'interpréteur |
| autoriser un script **modifiable** par l'utilisateur | il réécrit le script, puis `sudo` l'exécute | propriétaire **root**, répertoire non modifiable par l'utilisateur |
| commande dans un répertoire **modifiable** (`~/bin`, `/tmp`) | remplacement du binaire | chemins sous `/usr` ou `/opt`, propriété root |
| exclusions par `!` (`ALL, !/bin/su`) | contournable en copiant ou renommant le binaire | **liste blanche**, jamais liste noire |
| `NOPASSWD: ALL` | tout programme compromis de l'utilisateur obtient root **sans interaction** | limiter aux commandes précises |
| variables d'environnement conservées (`env_keep`, `SETENV:`) | `LD_PRELOAD`, `PYTHONPATH`, `PATH`… détournent la commande | garder `env_reset` ; ne rien conserver sans raison |
| paramètres décidés par le **client** dans l'argument (`--config /chemin`) | le client fournit **son** fichier de configuration | fixer **tous** les arguments dans la règle |

Le dépôt « GTFOBins » recense, pour des centaines de programmes ordinaires, **comment s'en servir pour obtenir un shell** : à consulter **avant** d'autoriser un programme par sudo.

### Le cas `sudoedit`
Autoriser `sudo vi /etc/monapp.conf` donne un **shell root** (`:!sh`). `sudoedit /etc/monapp.conf` (ou `sudo -e`) fait autrement : il **copie** le fichier chez l'utilisateur, lance l'éditeur **avec les droits de l'utilisateur**, puis **recopie** le résultat avec les droits root. L'éditeur n'a jamais de privilèges.

## Les paramètres `Defaults`
```
Defaults env_reset                                  # environnement nettoyé (par défaut)
Defaults secure_path="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
Defaults use_pty                                    # commande dans un pseudo-terminal (limite l'injection de frappe)
Defaults timestamp_timeout=5                        # minutes avant de redemander le mot de passe
Defaults passwd_tries=3
Defaults logfile="/var/log/sudo.log"
Defaults log_input, log_output                      # enregistrer les sessions (sudoreplay)
Defaults:%developpeurs  !authenticate               # par utilisateur  (Defaults:UTIL)
Defaults!/usr/bin/apt   env_keep += "DEBIAN_FRONTEND"   # par commande   (Defaults!CMD)
```
- **`env_reset`** : seules quelques variables survivent (`TERM`, `LANG`…) ; `PATH` est remplacé par `secure_path` s'il existe.
- Le **cache d'authentification** (*timestamp*) est lié par défaut au **terminal** : une autre fenêtre doit se réauthentifier.
- Les valeurs par défaut **varient selon la distribution** (délai du cache, `secure_path`, `requiretty`) : toujours relire `sudo -V` et `sudo -l`.

## Questionner `sudo` sans rien exécuter
```bash
sudo -l                                 # ce que MOI je peux faire
sudo -ll                                # format long, par règle
sudo -l -U alice                        # ce qu'ALICE peut faire (exige d'être root ou autorisé)
sudo -l /usr/bin/systemctl restart monservice    # exit 0 si cette commande exacte est permise
sudo -n true ; echo $?                  # 0 : permis sans mot de passe ; 1 : mot de passe requis ou refus
sudo -v                                 # prolonger/renouveler l'authentification en cache
sudo -k                                 # oublier le cache pour ce terminal ; -K : pour tous
sudoreplay -l                           # sessions enregistrées (log_output)
```

## Implémenter : appeler `sudo` depuis un programme
**Interdit** : `system("sudo " + saisie)` (un shell réinterprète tout).

En C :
```c
#define _GNU_SOURCE
#include <unistd.h>
#include <sys/wait.h>
#include <stdio.h>

/* Lance « sudo -n -- commande args… » sans shell. Renvoie le code de sortie. */
int sudo_executer(char *const commande[])
{
    char *argv[32] = { "sudo", "-n", "--", NULL };
    int n = 3;
    for (int i = 0; commande[i] && n < 31; i++) argv[n++] = commande[i];
    argv[n] = NULL;

    char *envp[] = { "PATH=/usr/bin:/bin", "LANG=C", NULL };      /* pas l'environnement de l'appelant */
    pid_t p = fork();
    if (p == 0) { execve("/usr/bin/sudo", argv, envp); _exit(127); }
    int st;
    waitpid(p, &st, 0);
    return WIFEXITED(st) ? WEXITSTATUS(st) : -1;
}
```
Usage : `char *c[] = {"/usr/bin/systemctl", "restart", "monservice", NULL}; sudo_executer(c);`

En Python :
```python
import subprocess

def sudo_executer(*commande, delai=30):
    r = subprocess.run(["sudo", "-n", "--", *commande],
                       capture_output=True, text=True, timeout=delai,
                       env={"PATH": "/usr/bin:/bin", "LANG": "C"})
    return r.returncode, r.stdout, r.stderr
```
- **`-n`** (non interactif) : si un mot de passe est nécessaire, `sudo` **échoue aussitôt** (code 1) au lieu d'attendre une saisie qui ne viendra jamais (interface graphique sans terminal).
- **`--`** : fin des options de `sudo`, pour qu'un argument commençant par `-` ne soit pas pris pour une option.
- **Tableau d'arguments**, jamais de chaîne.
- Savoir **avant** si c'est permis : `sudo -n -l -- commande args` (code 0 = permis sans interaction).
- Saisir un mot de passe depuis une interface : `sudo -A` avec `SUDO_ASKPASS=/chemin/programme` (un petit programme qui ouvre **votre** boîte de dialogue et écrit le mot de passe sur sa sortie). `sudo -S` lit sur l'entrée standard, mais **votre programme manipule alors le mot de passe** : à éviter si Polkit est possible.
- Le code de retour `1` de `sudo` mélange « mot de passe requis », « refusé » et « commande échouée avec 1 ». Pour distinguer : exécuter d'abord `sudo -n -l …`.

### Installer proprement une règle `sudoers.d` depuis un programme
Ne jamais écrire directement dans `/etc/sudoers.d/`. Séquence sûre (exécutée **en root**, par exemple par un installateur) :
```python
import os, subprocess, tempfile

def installer_regle(nom, texte):
    dossier = "/etc/sudoers.d"
    fd, tmp = tempfile.mkstemp(dir=dossier, prefix=".tmp-")      # même système de fichiers : rename atomique
    try:
        os.fchmod(fd, 0o440); os.fchown(fd, 0, 0)
        with os.fdopen(fd, "w") as f: f.write(texte)
        subprocess.run(["visudo", "-cf", tmp], check=True)       # syntaxe VALIDE sinon exception
        os.rename(tmp, os.path.join(dossier, nom))                # nom SANS point ni ~
    except Exception:
        os.unlink(tmp); raise
```
Un fichier invalide laissé en place **casserait sudo pour tout le système** : validation **puis** renommage, jamais l'inverse. Le nom temporaire commence par un point : sudo **l'ignore** tant que le fichier porte ce nom ; la règle n'est active qu'**après** le renommage.

## Exemple complet : un développeur peut redémarrer **un** service
`/etc/sudoers.d/monapp` (créé avec `visudo -f`) :
```
Cmnd_Alias MONAPP = /usr/bin/systemctl start monapp.service, \
                    /usr/bin/systemctl stop monapp.service, \
                    /usr/bin/systemctl restart monapp.service, \
                    /usr/bin/systemctl status --no-pager monapp.service, \
                    /usr/bin/journalctl -u monapp.service --no-pager -n 200

%developpeurs ALL=(root) NOPASSWD: MONAPP
```
Ce qui est **volontairement absent** : `systemctl` sans argument, `edit`, `link`, `enable`, jokers, pager interactif.

## Autres outils dans la même famille
| Outil | Particularités |
|---|---|
| `su` | demande le mot de passe de la **cible** ; ouvre un shell ; pas de règle fine |
| `doas` (OpenBSD, `opendoas`) | configuration minimale `/etc/doas.conf` ; moins de fonctions |
| `sudo-rs` | réécriture en Rust de sudo, adoptée par certaines distributions ; syntaxe de base identique, options avancées parfois absentes |
| `pkexec` | décidé par **Polkit** (README 07, 08) |
| `run0` (systemd ≥ 256) | exécute une commande sous une autre identité via une **unité systemd transitoire**, autorisation par Polkit ; **sans binaire setuid** |

## À retenir
`sudo` est un programme **setuid root** qui applique une **liste blanche** de commandes. La **précision des arguments** fait la sécurité ; la **dernière règle correspondante** l'emporte ; `visudo` valide. Dans un programme : `sudo -n -- commande`, **tableau d'arguments**, environnement **fixe**, aucun shell. Interdire tout ce qui peut **ouvrir un shell** (éditeurs, pagers, interpréteurs).

## Exercices
1. Crée `/etc/sudoers.d/essai` avec `visudo -f` : ton utilisateur peut lancer `/usr/bin/id` en `nobody`. Vérifie avec `sudo -l` et `sudo -u nobody /usr/bin/id`.
2. Écris une règle trop large (`/usr/bin/cat /var/log/*`) et montre comment elle laisse lire `/etc/shadow` ; puis corrige-la.
3. Implémente `sudo_executer` et teste trois cas : permis, refusé, mot de passe requis (observe les codes de retour).
