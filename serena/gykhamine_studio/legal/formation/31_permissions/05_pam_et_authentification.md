# 05 — PAM et l'authentification : prouver qui l'on est

## Le rôle
Le noyau ne sait pas vérifier un **mot de passe**. Un programme qui veut savoir « cette personne est-elle bien alice ? » ne lit **pas** `/etc/shadow` : il passe par **PAM** (*Pluggable Authentication Modules*), une bibliothèque qui exécute **la politique choisie par l'administrateur** : mot de passe local, LDAP, Kerberos, empreinte digitale, clé matérielle, second facteur.

Ce que PAM garantit : **un programme ne connaît pas la méthode**. Il demande « authentifie cet utilisateur », PAM applique la configuration du système.

## Les quatre « piles »
| Groupe | Question | Appel C |
|---|---|---|
| **auth** | **Qui êtes-vous ?** (mot de passe, second facteur) | `pam_authenticate()` |
| **account** | Le compte est-il **valide** maintenant ? (expiré, verrouillé, heure, `nologin`) | `pam_acct_mgmt()` |
| **password** | Changer le secret | `pam_chauthtok()` |
| **session** | **Préparer / défaire** l'environnement : journaux, limites, répertoire personnel, `logind` | `pam_open_session()`, `pam_close_session()` |

**Authentifier ne suffit pas** : un compte peut être expiré ou verrouillé ; **toujours appeler `pam_acct_mgmt` après `pam_authenticate`**.

## Les fichiers de configuration
Un fichier par **service** dans `/etc/pam.d/` (`sudo`, `login`, `sshd`, `su`, `polkit-1`, `gdm-password`…). Chaque ligne :
```
type     contrôle       module            arguments
auth     required       pam_unix.so       nullok
account  required       pam_unix.so
session  optional       pam_systemd.so
```
| Contrôle | Signification |
|---|---|
| `required` | doit réussir ; on **continue** les autres modules, l'échec final est global |
| `requisite` | doit réussir ; **échec immédiat** si non |
| `sufficient` | si réussi (et aucun `required` précédent n'a échoué), **réussite immédiate** |
| `optional` | compte seulement s'il est le seul module du groupe |
| `include` / `substack` | inclure une autre pile (`@include common-auth` sur Debian) |

Modules fréquents : `pam_unix` (mots de passe locaux), `pam_deny`/`pam_permit`, `pam_faillock` (blocage après échecs), `pam_limits` (limites ulimit), `pam_systemd` (session logind), `pam_sss`, `pam_ldap`, `pam_u2f`, `pam_google_authenticator`, `pam_wheel` (réserver `su` à un groupe), `pam_securetty`, `pam_nologin`.

**Chaque service a sa propre configuration** : celle de `sudo` n'est pas celle de `login`. **Un programme qui s'appelle `monappli` utilise `/etc/pam.d/monappli`** ; s'il n'existe pas, PAM utilise `other` (en général : refuser tout).

## Le dialogue avec l'utilisateur : la fonction de conversation
PAM ne sait pas **comment** poser une question (terminal ? fenêtre ? réseau ?). Le programme fournit un **rappel** (*conversation*) que PAM appelle pour demander le mot de passe ou afficher un message. C'est le point où une interface graphique branche sa boîte de dialogue.

## Squelette d'authentification en C
```c
#include <security/pam_appl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* PAM appelle cette fonction pour poser ses questions. */
static int conv(int n, const struct pam_message **msg, struct pam_response **resp, void *donnees)
{
    const char *mot_de_passe = donnees;
    struct pam_response *r = calloc(n, sizeof *r);
    if (!r) return PAM_BUF_ERR;
    for (int i = 0; i < n; i++) {
        if (msg[i]->msg_style == PAM_PROMPT_ECHO_OFF)         /* « Password: » */
            r[i].resp = strdup(mot_de_passe);                 /* PAM libère avec free() */
        /* PAM_ERROR_MSG / PAM_TEXT_INFO : afficher, sans réponse */
    }
    *resp = r;
    return PAM_SUCCESS;
}

int verifier(const char *service, const char *utilisateur, const char *mot_de_passe)
{
    struct pam_conv c = { conv, (void *)mot_de_passe };
    pam_handle_t *h = NULL;
    int rc = pam_start(service, utilisateur, &c, &h);
    if (rc == PAM_SUCCESS) rc = pam_authenticate(h, 0);       /* mot de passe, 2e facteur… */
    if (rc == PAM_SUCCESS) rc = pam_acct_mgmt(h, 0);          /* compte valide ? expiré ? */
    pam_end(h, rc);                                           /* TOUJOURS, même en échec */
    return rc == PAM_SUCCESS;
}
```
Compiler : `gcc prog.c -lpam`. Service : un fichier `/etc/pam.d/monappli` doit exister (copie réduite de `/etc/pam.d/sudo`). (Cet extrait n'a pas été compilé ici : les en-têtes PAM n'étaient pas installés ; il suit l'API de `pam_start(3)`.)

**Règles de conduite :**
1. **Ne jamais stocker ni journaliser le mot de passe**, l'effacer de la mémoire après usage (`explicit_bzero`).
2. **Appeler `pam_acct_mgmt`** après la réussite de `pam_authenticate`.
3. **`pam_end` toujours**, avec le code d'erreur courant.
4. Ne pas distinguer « utilisateur inconnu » de « mauvais mot de passe » dans le message affiché (énumération des comptes).
5. Limiter les essais : PAM peut le faire (`pam_faillock`), pas votre code.
6. **Authentifier ne donne aucun droit** : après PAM, c'est à **vous** (ou à sudoers / Polkit) de décider ce que la personne peut faire.

## Un détail sur le droit de lecture de `/etc/shadow`
Un programme non privilégié qui appelle `pam_authenticate()` avec `pam_unix` n'a pas le droit de lire `/etc/shadow` : le module **lance un petit assistant setuid** (`unix_chkpwd`), qui ne vérifie **que le mot de passe de l'utilisateur courant** et dit oui ou non. Conséquence : **un programme normal peut vérifier le mot de passe de son lanceur, mais pas celui d'un autre** (sans être root). C'est voulu.

## Session PAM, session logind, loginuid
Quand quelqu'un ouvre une session (console, SSH, gestionnaire graphique), le service appelle `pam_open_session()` ; `pam_systemd` demande alors à **`systemd-logind`** de créer une **session**, un répertoire d'exécution (`/run/user/UID`), un bus de session D-Bus, et pose le **loginuid** (README 01). Ces informations servent **après** : Polkit les utilise pour distinguer une session **active locale** (sur le poste, devant l'écran) d'une session **inactive** ou **distante** (README 07).

## Exécuter en tant que quelqu'un d'autre : ce que PAM fait pour `su` et `sudo`
`su` demande **le mot de passe de la cible**. `sudo` demande **celui de l'appelant** (par défaut). Les deux : `pam_authenticate`, `pam_acct_mgmt`, puis (après `setuid`) `pam_open_session` et `pam_setcred` (identifiants supplémentaires : Kerberos, groupes). La différence « qui prouve son identité » est dans la **configuration de sudoers** (`rootpw`, `targetpw`) et le service `pam.d`, pas dans le noyau.

## Alternatives modernes
| Mécanisme | Idée |
|---|---|
| **Clés SSH / certificats** | authentification à distance sans mot de passe (côté sshd, qui passe quand même par PAM pour `account`/`session`) |
| **Tickets Kerberos / SSSD** | authentification unique d'entreprise |
| **FIDO2 / U2F** (`pam_u2f`) | clé matérielle comme second facteur ou remplacement |
| **systemd-homed** | comptes portables chiffrés, déverrouillés par PAM |

## Diagnostiquer
```bash
ls /etc/pam.d/                          # un fichier par service
cat /etc/pam.d/sudo                     # la pile utilisée par sudo
journalctl -t sudo -t polkitd -n 30     # refus et réussites
faillock --user alice                   # échecs enregistrés (pam_faillock)
sudo -k ; sudo -v                       # oublier l'authentification en cache, puis la refaire
```

## À retenir
**Authentifier** (PAM) **n'autorise pas** : c'est une étape distincte. Un programme **ne lit pas `/etc/shadow`**, il appelle PAM avec **sa propre configuration de service** ; il réalise **`pam_authenticate` puis `pam_acct_mgmt`**, nettoie, et ne distingue pas les causes d'échec.

## Exercices
1. Lis `/etc/pam.d/sudo` et `/etc/pam.d/common-auth` (ou `system-auth`) et explique chaque ligne avec les mots « required », « sufficient ».
2. Compare `/etc/pam.d/sudo` et `/etc/pam.d/polkit-1` : quelles différences, pourquoi ?
3. Écris `verifier("monappli", getenv("USER"), saisie)` ; teste le bon mot de passe, un mauvais, puis un compte verrouillé (`passwd -l`).
