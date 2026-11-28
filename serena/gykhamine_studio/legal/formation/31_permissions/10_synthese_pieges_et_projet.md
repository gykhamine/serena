# 10 — Synthèse, pièges et projet final

## Le voyage d'une demande de privilège : trois exemples complets

### A. Un développeur redémarre son service : `sudo systemctl restart monapp`
```
terminal ─► sudo (setuid root : euid 0, ruid dev)                                 (03, 06)
        ─► lit /etc/sudoers.d/monapp : « %developpeurs ALL=(root) NOPASSWD: … »    (06)
        ─► règle trouvée, pas de mot de passe exigé ; environnement reconstruit
        ─► PAM : pam_acct_mgmt, ouverture de session                               (05)
        ─► initgroups, setresgid, setresuid(0) ; journalisation                    (01, 03)
        ─► execve /usr/bin/systemctl restart monapp : s'exécute en root
        ─► systemctl parle à systemd par D-Bus (systemd est le MÉCANISME)
```
### B. Un bouton « Installer » dans une application graphique
```
clic ─► l'application (utilisateur, sans privilège) appelle Installer("htop") par D-Bus  (08)
     ─► le bus lance monapp-aide (root) si besoin (activation à la demande)
     ─► monapp-aide : valide « htop » ; sujet = nom unique de l'expéditeur du bus        (08)
     ─► CheckAuthorization(action = org.exemple.monapp.installer-paquet, interaction = oui)
     ─► polkitd : règles .rules, puis défauts du .policy → « auth_admin_keep »           (07)
     ─► l'agent de la session affiche la fenêtre de mot de passe ; PAM vérifie           (05)
     ─► polkitd répond « autorisé » ─► monapp-aide exécute apt-get, arguments fixes
     ─► réponse D-Bus à l'application
```
### C. L'utilisateur lance un script généré, qu'il n'a pas relu
```
l'application ─► exécuteur borné (09) : compte dédié, no_new_privs, limites, groupe, délai mur
              ─► (option) bwrap / systemd-run : système en lecture seule, pas de réseau
              ─► le script s'exécute avec ce qu'on a choisi de lui laisser ; son code de sortie revient
```
Dans les trois cas : **demande → identification → décision → obtention d'une identité réduite ou limitée → action → trace**. À chaque étage, **un seul** composant décide ; les autres **exécutent**.

## Choisir le bon mécanisme
| Besoin | Mécanisme | README |
|---|---|---|
| un administrateur lance une commande en root, au terminal | **sudo** + `sudoers` précis | 06 |
| l'interface graphique demande **une opération privilégiée** | **helper D-Bus + Polkit** | 07, 08 |
| un lanceur de **commande fixe** en root, graphique | **`pkexec`** + action dédiée | 08 |
| un exécutable a besoin d'**un** pouvoir (port 80, paquets réseau bruts) | **capability** (fichier, ambient, systemd) | 04 |
| un service doit **démarrer** sous un compte ordinaire avec un pouvoir | **unité systemd** `User=` + `AmbientCapabilities=` | 04 |
| vérifier un **mot de passe** dans un programme | **PAM**, jamais `/etc/shadow` | 05 |
| exécuter du code **non fiable** | **exécuteur borné**, `bwrap`, `systemd-run`, seccomp, Landlock | 09 |
| accès **matériel** (série, USB) pour l'utilisateur connecté | groupe ou **règle udev `uaccess`** | 09 |
| « donner root à un programme » | **ne pas le faire** ; réexaminer le besoin réel | 03 |

## Les pièges classiques
| Piège | Symptôme / risque | Remède |
|---|---|---|
| Lancer **toute l'interface** en root | fichiers `root:root` dans le dossier personnel, environnement cassé, surface énorme | helper dédié (08) |
| `system()`, `popen()`, shell dans du code privilégié | injection de commandes | `execve` + **tableau d'arguments** (03) |
| `execvp` ou `PATH` hérité | un binaire piégé est exécuté en root | chemins **absolus**, environnement **construit** |
| `access()` puis `open()` | course TOCTOU : un lien symbolique remplace le fichier | ouvrir directement ; `O_NOFOLLOW`, `openat2` (02) |
| Un seul `setuid()` non vérifié | le programme **croit** avoir abandonné root | `setresuid` + vérifier + tenter de remonter (03) |
| Ordre inverse `setuid` puis `setgid` | les groupes restent privilégiés | **groupes → gid → uid** |
| Descripteurs hérités | un fichier ouvert en root se retrouve dans l'enfant | `O_CLOEXEC`, `closefrom` |
| `sudoers` : jokers, éditeurs, pagers | un shell root via `:!sh` | arguments **exacts**, `sudoedit`, `--no-pager` (06) |
| Écrire `/etc/sudoers` sans `visudo` | sudo **cassé pour tout le monde** | `visudo -cf` avant renommage (06) |
| Règle Polkit `return YES` sans condition | tout permis à tous | tester **`action.id`** et le sujet (07) |
| Sujet Polkit = PID donné par le client | usurpation, PID réutilisé | **nom unique du bus** (08) |
| Pas d'`ALLOW_USER_INTERACTION` | refus silencieux au lieu d'une fenêtre | drapeau `1` (08) |
| Appel D-Bus/`pkexec` dans le fil de l'interface | fenêtre **figée** pendant la saisie du mot de passe | asynchrone, délai long (08) |
| Délai D-Bus de 25 s | échec « Timeout » avant la fin de la saisie | délai explicite (08) |
| Capability perdue après `cp`/`rsync` | `setcap` disparaît, service sans droit | `getcap` après installation ; `AmbientCapabilities` (04) |
| `CAP_SYS_ADMIN` ou `docker` « pour simplifier » | **root** déguisé | pouvoir **précis** (04, 09) |
| Compiler dans `/tmp` monté `noexec` | `EACCES` sur un fichier pourtant `rwx` | `findmnt -T` (02) |
| `RLIMIT_AS` sur un runtime à grosse réserve virtuelle | plantage au démarrage de la JVM/Go | cgroup `MemoryMax` (09) |
| Secrets dans l'environnement transmis | tout code lancé les voit | environnement **construit** (09) |
| Tuer seulement le PID | petits-enfants **orphelins** | `setsid` + `killpg` (09) |

## Les bonnes pratiques
1. **Moindre privilège** : l'**opération**, pas le programme ; le **temps nécessaire**, pas la session.
2. **Séparer** : une interface sans privilège ; un **helper** minuscule qui fait **une chose**.
3. **Valider avant d'autoriser**, **autoriser avant d'agir**, **journaliser** après.
4. **Identifier par le noyau ou le bus**, jamais par ce que dit le client.
5. **Pas de shell**, **chemins absolus**, **environnement construit**, **descripteurs fermés**.
6. **Abaisser** définitivement les droits dès que possible ; **`no_new_privs`** pour tout ce qui exécute du code.
7. **Préférer** une capability à setuid, un service systemd durci à un démon maison, Polkit à un mot de passe en clair dans un champ.
8. **Tester** dans une machine jetable ; garder **une session root ouverte** pendant qu'on modifie `sudoers` ou Polkit.
9. **Refuser par défaut** : une erreur d'évaluation = un refus.
10. **Vérifier avec les outils** (ci-dessous) plutôt que de supposer.

## Les outils de diagnostic
| Question | Commande |
|---|---|
| Qui suis-je, avec quels groupes ? | `id` ; `ps -o pid,ruid,euid,suid,comm -p PID` |
| Quelles capabilities, no_new_privs, seccomp ? | `grep -e Cap -e NoNewPrivs -e Seccomp /proc/PID/status` ; `capsh --decode=` |
| Pourquoi ce fichier est refusé ? | `namei -l CHEMIN` ; `getfacl` ; `findmnt -T` ; `lsattr` ; **`droits CHEMIN`** (projet ci-dessous) |
| Quels binaires setuid / capabilities ? | `find / -perm -4000 -type f 2>/dev/null` ; `getcap -r / 2>/dev/null` |
| Que puis-je faire avec sudo ? | `sudo -l` ; `sudo -l -U nom` ; `sudo -n true` |
| Syntaxe sudoers ? | `visudo -c` ; `visudo -cf fichier` |
| Qui décide dans Polkit ? | `pkaction --verbose` ; `pkcheck --action-id ID --process PID` ; `journalctl -u polkit` |
| Messages D-Bus ? | `busctl --system monitor NOM` ; `gdbus call …` |
| Quel appel renvoie l'erreur ? | `strace -f -e trace=openat,execve,setresuid,capset,prctl PROGRAMME` |
| Solidité d'une unité systemd ? | `systemd-analyze security UNITE` |
| Refus par un module de sécurité ? | `ausearch -m avc -ts recent` (SELinux) ; `journalctl -k -g apparmor` |
| Historique des élévations ? | `journalctl _COMM=sudo` ; `ausearch -ua UID` ; `sudoreplay -l` |

## Projet final : `droits`, un outil qui **affiche les droits réels** d'un processus
Il rassemble les chapitres 01, 02 et 04 en un seul programme C, **compilé et testé** ici : il montre l'identité, les capabilities décodées, `no_new_privs`, `seccomp`, puis **pour chaque chemin donné**, **chaque étage** (mode, propriétaire, traversable ou non) et le résultat final (lire, écrire, exécuter).
```c
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <grp.h>
#include <pwd.h>
#include <sys/stat.h>
#include <sys/types.h>

static const char *CAPS[] = {
    "CHOWN","DAC_OVERRIDE","DAC_READ_SEARCH","FOWNER","FSETID","KILL","SETGID","SETUID",
    "SETPCAP","LINUX_IMMUTABLE","NET_BIND_SERVICE","NET_BROADCAST","NET_ADMIN","NET_RAW",
    "IPC_LOCK","IPC_OWNER","SYS_MODULE","SYS_RAWIO","SYS_CHROOT","SYS_PTRACE","SYS_PACCT",
    "SYS_ADMIN","SYS_BOOT","SYS_NICE","SYS_RESOURCE","SYS_TIME","SYS_TTY_CONFIG","MKNOD",
    "LEASE","AUDIT_WRITE","AUDIT_CONTROL","SETFCAP","MAC_OVERRIDE","MAC_ADMIN","SYSLOG",
    "WAKE_ALARM","BLOCK_SUSPEND","AUDIT_READ","PERFMON","BPF","CHECKPOINT_RESTORE"
};
#define NCAPS ((int)(sizeof CAPS / sizeof CAPS[0]))

static void afficher_caps(const char *nom, unsigned long long m)
{
    printf("  %-5s %016llx", nom, m);
    if (m == 0) { puts("  (aucune)"); return; }
    int n = 0;
    for (int i = 0; i < 64; i++) if (m >> i & 1) n++;
    if (n >= NCAPS) { puts("  (toutes)"); return; }
    printf("  :");
    for (int i = 0; i < NCAPS; i++) if (m >> i & 1) printf(" %s", CAPS[i]);
    putchar('\n');
}

static void lire_caps(void)
{
    FILE *f = fopen("/proc/self/status", "r");
    if (!f) return;
    char l[256];
    puts("capabilities :");
    while (fgets(l, sizeof l, f)) {
        char *noms[] = {"CapInh:", "CapPrm:", "CapEff:", "CapBnd:", "CapAmb:"};
        for (int i = 0; i < 5; i++)
            if (!strncmp(l, noms[i], strlen(noms[i]))) {
                unsigned long long m = strtoull(l + strlen(noms[i]), NULL, 16);
                afficher_caps(noms[i] + 3, m);       /* "Inh", "Prm"... */
            }
        if (!strncmp(l, "NoNewPrivs:", 11)) printf("  no_new_privs : %s", l + 12);
        if (!strncmp(l, "Seccomp:", 8))     printf("  seccomp      : %s", l + 9);
    }
    fclose(f);
}

static int afficher_etage(const char *etage)
{
    struct stat st;
    if (lstat(etage, &st) != 0) { printf("  %-30s lstat : %s\n", etage, strerror(errno)); return 0; }
    struct passwd *pw = getpwuid(st.st_uid);
    struct group  *gr = getgrgid(st.st_gid);
    int dir = S_ISDIR(st.st_mode);
    int acces = faccessat(AT_FDCWD, etage, dir ? X_OK : R_OK, AT_EACCESS) == 0;
    printf("  %-30s %04o %-8s %-8s %s%s%s %s\n", etage, st.st_mode & 07777,
           pw ? pw->pw_name : "?", gr ? gr->gr_name : "?",
           S_ISLNK(st.st_mode) ? "[lien] " : "",
           st.st_mode & S_ISUID ? "[setuid] " : "", st.st_mode & S_ISGID ? "[setgid] " : "",
           acces ? (dir ? "traversable" : "lisible") : (dir ? "NON TRAVERSABLE" : "NON LISIBLE"));
    return 1;
}

/* Parcourt chaque etage du chemin (comme « namei -l ») : un refus vient souvent d'un repertoire sans x. */
static void verifier_chemin(const char *chemin)
{
    printf("\nchemin %s :\n", chemin);
    char etage[4096] = "";
    char copie[4096];
    snprintf(copie, sizeof copie, "%s", chemin);
    if (!afficher_etage("/")) return;
    char *reste = NULL;
    for (char *c = strtok_r(copie, "/", &reste); c; c = strtok_r(NULL, "/", &reste)) {
        size_t n = strlen(etage);
        snprintf(etage + n, sizeof etage - n, "/%s", c);
        if (!afficher_etage(etage)) return;
    }
    int modes[] = {R_OK, W_OK, X_OK};  const char *noms[] = {"lire", "ecrire", "executer"};
    for (int i = 0; i < 3; i++) {
        int ok = faccessat(AT_FDCWD, chemin, modes[i], AT_EACCESS);
        printf("  => %-9s : %s\n", noms[i], ok == 0 ? "oui" : strerror(errno));
    }
}

int main(int argc, char **argv)
{
    uid_t r, e, s;  gid_t gr, ge, gs;
    getresuid(&r, &e, &s);  getresgid(&gr, &ge, &gs);
    printf("uid : reel %u, effectif %u, sauvegarde %u\n", r, e, s);
    printf("gid : reel %u, effectif %u, sauvegarde %u\n", gr, ge, gs);
    gid_t g[128];  int n = getgroups(128, g);
    printf("groupes :");  for (int i = 0; i < n; i++) printf(" %u", g[i]);  putchar('\n');
    lire_caps();
    for (int i = 1; i < argc; i++) verifier_chemin(argv[i]);
    return 0;
}
```
Compilation et essais :
```bash
gcc -Wall -Wextra -o droits droits.c
./droits /etc/shadow /usr/bin/passwd                       # en utilisateur ordinaire
sudo ./droits /etc/shadow                                   # sous sudo : les capabilities apparaissent
setpriv --reuid=65534 --regid=65534 --clear-groups --no-new-privs --bounding-set=-all ./droits /etc/shadow
```
Exemple de sortie réelle, lancé sous le compte `nobody` sur un dossier `0700` du propriétaire root :
```
chemin /tmp/t/zone/interdit/f :
  /                              0755 root     root      traversable
  /tmp                           1777 root     root      traversable
  /tmp/t                         0755 root     root      traversable
  /tmp/t/zone                    0755 root     root      traversable
  /tmp/t/zone/interdit           0700 root     root      NON TRAVERSABLE
  /tmp/t/zone/interdit/f         lstat : Permission denied
```
La ligne `NON TRAVERSABLE` **désigne l'étage coupable** : c'est le diagnostic que fait `namei -l`, **dans votre propre code**, avec l'identité **réelle** du processus.

### Extensions proposées (par difficulté)
1. **Option `--pid N`** : lire `/proc/N/status` d'**un autre** processus au lieu de `/proc/self/status`.
2. **Lecture des ACL** (`libacl`) et des `xattr` : afficher `security.capability` d'un fichier.
3. **Interroger sudo** : exécuter `sudo -n -l -- COMMANDE` (sans shell) et afficher « permis sans mot de passe / mot de passe requis / refusé » d'après le code de retour.
4. **Interroger Polkit** : appeler `CheckAuthorization` (section D du README 08) **sans interaction** pour afficher « oui / non / authentification nécessaire » pour une action donnée.
5. **Mode « pourquoi »** : fusionner tout cela en une phrase (« refusé : `/tmp/x` n'est pas traversable pour l'uid 65534 »).

## Un projet d'architecture, en cinq étapes
Construire pas à pas un **helper privilégié** pour une application qui doit installer des paquets et redémarrer un service, **sans qu'elle tourne en root** :
1. **Lister** les opérations privilégiées réelles (installer, redémarrer, lire un journal) et **le moindre pouvoir** de chacune (`droits` + `strace` pour découvrir ce qu'elles font).
2. Écrire le **`.policy`** : une action par opération, défauts `auth_admin_keep` (08).
3. Écrire le **helper** (C ou Python) : validation, `CheckAuthorization`, exécution minimale (08).
4. Écrire les **fichiers de déploiement** : politique du bus, `.service` D-Bus, unité systemd **durcie** (09).
5. **Tester avec trois comptes** (administrateur, utilisateur ordinaire, compte distant SSH) et `journalctl -u polkit` ; vérifier que **chaque refus est un vrai refus**.

## Récapitulatif du cours
| Chapitre | Idée-clé |
|---|---|
| 00 | authentification ≠ autorisation ≠ exécution ; le noyau ne connaît que identités et capabilities |
| 01 | uid réel/effectif/sauvegardé ; `setresuid`, `initgroups` ; `/proc/PID/status` |
| 02 | un seul bloc rwx appliqué ; `w` d'un répertoire commande la suppression ; ouvrir plutôt que tester ; ACL ; montages |
| 03 | setuid = euid du propriétaire ; frontière de sécurité ; abaisser **groupes → gid → uid** ; pas de shell ; `no_new_privs` |
| 04 | root découpé en capabilities ; P/E/I/B/A ; `setcap`, ambient, `AmbientCapabilities=` |
| 05 | PAM : `pam_authenticate` puis `pam_acct_mgmt` ; piles `auth/account/password/session` ; ne jamais lire `shadow` |
| 06 | `sudo` = setuid + liste blanche ; dernière règle gagnante ; `visudo` ; `sudo -n --` en code |
| 07 | Polkit : client, mécanisme, autorité, agent ; actions, `.policy`, `.rules` en JavaScript |
| 08 | `pkexec` ; helper D-Bus qui interroge Polkit sur le **sujet du bus** ; clients asynchrones |
| 09 | exécuter = **retirer** : compte dédié, rlimits, cgroups, espaces de noms, seccomp, Landlock, `systemd-run` |
| 10 | tout assembler ; pièges ; outil `droits` ; projet de helper |

## À retenir
Un privilège est **toujours** **obtenu pour une opération précise** et **perdu ensuite** ; la **décision** (sudoers, Polkit) est **séparée** de l'**exécution** (le noyau, le helper) ; **ce qui exécute du code non fiable en a le moins possible**. Comprendre **quelle couche** décide, **quel identifiant** elle regarde, et **où** on peut observer sa décision permet de **concevoir** une élévation sûre, de **déboguer** un refus en minutes, et d'**implémenter** sans jamais donner root « pour que ça marche ».

## Exercices
1. Compile `droits`, lance-le avec plusieurs identités (`sudo`, `sudo -u nobody`, `setpriv`) et compare les capabilities.
2. Ajoute l'option `--pid N` (extension 1) et inspecte `sshd`, ton shell et `polkitd`.
3. Décris par écrit, en citant chaque couche, le trajet complet de l'exemple B (bouton « Installer ») **quand l'utilisateur ferme la fenêtre de mot de passe**.
4. Choisis une application que tu connais et dresse la liste de ses opérations privilégiées ; pour **chacune**, indique le mécanisme le plus étroit.
