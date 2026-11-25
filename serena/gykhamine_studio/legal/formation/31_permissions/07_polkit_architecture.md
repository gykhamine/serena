# 07 — Polkit : autoriser des **actions**, pas des commandes

## Le problème que Polkit résout
`sudo` répond à « cet utilisateur peut-il lancer **cette commande** en tant que root ? ». Mais une application graphique ne veut pas lancer un shell : elle veut **« monter ce disque »**, **« changer l'heure »**, **« redémarrer ce service »**, et laisser **le système** décider, **avec une fenêtre de mot de passe** et selon que l'on est **devant l'écran** ou connecté à distance.

**Polkit** (anciennement PolicyKit) est ce système de décision. Principe :
> Un **programme privilégié** (le *mécanisme*) accepte des demandes d'actions ; **avant d'agir**, il demande à **Polkit** si le **demandeur** (le *sujet*) a le droit de faire **cette action**. Polkit répond oui, non, ou « oui, après authentification ».

## Les acteurs
```
 ┌───────────────┐   1. demande « installer »      ┌──────────────────────┐
 │ CLIENT        │ ───────────────────────────────►│ MÉCANISME            │
 │ (appli, sans  │       (appel D-Bus)             │ (service privilégié, │
 │  privilège)   │                                 │  tourne en root)     │
 └───────────────┘                                 └──────────┬───────────┘
        ▲                                                     │ 2. « ce sujet peut-il faire
        │ 5. résultat                                         │     l'action X ? »
        │                                                     ▼
        │                                           ┌──────────────────────┐
        │                                           │ polkitd              │
        │                                           │ (service D-Bus       │
        │                                           │  système, décide)    │
        │                                           └──────────┬───────────┘
        │                                                      │ 3. « authentification
        │                                                      │     nécessaire »
        │                                                      ▼
        │                                           ┌──────────────────────┐
        │   4. l'utilisateur tape son mot de passe  │ AGENT d'authentif.   │
        └───────────────────────────────────────────┤ (dans la session     │
                                                    │  graphique, GNOME…)  │
                                                    └──────────────────────┘
```
| Rôle | Ce que c'est | Exemples |
|---|---|---|
| **Client** | programme **sans privilège** qui demande | Paramètres GNOME, votre application |
| **Mécanisme** | service **déjà privilégié** qui exécute l'opération | `systemd` (`org.freedesktop.systemd1`), `udisks2`, `NetworkManager`, `PackageKit`, **votre** helper |
| **Autorité** | **`polkitd`**, sur le bus **système** : `org.freedesktop.PolicyKit1` | une par machine |
| **Agent d'authentification** | **un par session**, affiche la fenêtre de mot de passe | `polkit-gnome-authentication-agent-1`, agent intégré à GNOME Shell, `pkttyagent` (texte) |
| **Action** | une **opération nommée**, décrite dans un fichier `.policy` | `org.freedesktop.systemd1.manage-units` |
| **Sujet** | **qui** demande : un processus, une session, un nom du bus | `unix-process`, `unix-session`, `system-bus-name` |

**Le point capital** : le **mécanisme** reste **le seul à agir** ; Polkit **ne lance rien**, il **répond**. L'agent ne sert qu'à **demander un mot de passe**. Le client ne reçoit jamais de privilège : il **demande à quelqu'un qui en a**.

## Les identités vues par Polkit
| Sujet | Contenu | Remarque |
|---|---|---|
| `unix-process` | PID **+ date de démarrage** (+ uid) | la date évite de confondre un PID **réutilisé** |
| `unix-session` | identifiant de session logind | « toute cette session » |
| `system-bus-name` | nom unique D-Bus (`:1.42`) | **le plus sûr** pour un service D-Bus : le **bus** certifie qui parle, pas le client |

Un mécanisme qui reçoit une requête D-Bus doit identifier le sujet par **`system-bus-name` de l'expéditeur** : un `unix-process` fourni par le client pourrait être mensonger ou être **réutilisé** entre le contrôle et l'action (faille de type TOCTOU).

## Où est la configuration
| Chemin | Rôle |
|---|---|
| `/usr/share/polkit-1/actions/*.policy` | **actions** installées par les paquets (XML) |
| `/usr/share/polkit-1/rules.d/*.rules` | règles **de la distribution** (JavaScript) |
| `/etc/polkit-1/rules.d/*.rules` | règles **de l'administrateur** (JavaScript) ; **même nom** que dans `/usr/share` : celle d'`/etc` prend le dessus |
| `/etc/polkit-1/localauthority/` (`.pkla`) | **ancien** format ; abandonné en amont ; conservé par patch sur certaines distributions |

Ne **jamais** modifier `/usr/share/polkit-1/` : un paquet écraserait vos changements. **Poser ses règles dans `/etc/polkit-1/rules.d/`.**

## Une action : le fichier `.policy`
```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE policyconfig PUBLIC
 "-//freedesktop//DTD PolicyKit Policy Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/PolicyKit/1/policyconfig.dtd">
<policyconfig>
  <vendor>Mon Projet</vendor>
  <vendor_url>https://exemple.org/</vendor_url>

  <action id="org.exemple.monapp.installer-paquet">
    <description>Installer un paquet</description>
    <message>Une authentification est requise pour installer un paquet</message>
    <defaults>
      <allow_any>auth_admin</allow_any>
      <allow_inactive>auth_admin</allow_inactive>
      <allow_active>auth_admin_keep</allow_active>
    </defaults>
  </action>
</policyconfig>
```
Fichier : `/usr/share/polkit-1/actions/org.exemple.monapp.policy` (installé par **votre paquet**).

### L'identifiant d'action
Convention : **nom de domaine inversé**, minuscules, tirets : `org.exemple.monapp.installer-paquet`. Il fait partie de l'**interface publique** de votre service : choisissez des actions **fines** (« installer-paquet », « supprimer-paquet ») plutôt qu'une unique « administrer ».

### Les trois contextes par défaut
| Balise | Situation du sujet | Valeur usuelle |
|---|---|---|
| `allow_any` | **tout** sujet (même distant, même sans session) | `auth_admin` ou `no` |
| `allow_inactive` | session **locale mais pas au premier plan** (autre utilisateur sur la console, écran verrouillé) | `auth_admin` |
| `allow_active` | **session locale active**, devant la machine | `auth_admin_keep` ou `yes` |

### Les résultats possibles
| Valeur | Signification |
|---|---|
| `no` | refusé |
| `yes` | accordé sans question |
| `auth_self` | l'utilisateur tape **son** mot de passe |
| `auth_admin` | un **administrateur** tape **son** mot de passe |
| `auth_self_keep` / `auth_admin_keep` | idem, et l'autorisation est **conservée quelques minutes** (**5** par défaut) pour ne pas redemander |

Qui est « administrateur » ? Par défaut, les membres du groupe **`wheel`** (Fedora, Arch) ou **`sudo`** (Debian, Ubuntu) ; modifiable par une règle `addAdminRule` (plus bas).

### Informations passées à l'action : les annotations
```xml
<annotate key="org.freedesktop.policykit.exec.path">/usr/libexec/monapp-aide</annotate>
<annotate key="org.freedesktop.policykit.exec.allow_gui">true</annotate>
```
Elles servent à `pkexec` (README 08) : l'action n'autorise **que ce programme**, et seulement lui.

## Les règles `.rules` : écrire une politique en JavaScript
Une règle est une **fonction** appelée pour **chaque** demande ; elle renvoie un résultat **ou rien** (« pas d'avis »).
```javascript
// /etc/polkit-1/rules.d/50-monapp.rules
polkit.addRule(function(action, subject) {
    if (action.id == "org.exemple.monapp.installer-paquet" &&
        subject.isInGroup("developpeurs") &&
        subject.local && subject.active) {
        return polkit.Result.YES;               // sans mot de passe, depuis le poste
    }
});
```
**Évaluation :** les fichiers sont lus **par ordre alphabétique** (d'où le préfixe numérique `10-`, `50-`, `90-`) ; **la première règle qui renvoie une valeur décide** ; si **aucune** ne répond, on applique les **défauts du `.policy`**.

### Ce que la règle peut lire
| Objet | Contenu utile |
|---|---|
| `action.id` | identifiant de l'action |
| `action.lookup("clé")` | **détails** transmis par le mécanisme (par exemple `unit`, `verb`, `device`) |
| `subject.user` | nom de l'utilisateur |
| `subject.groups` ; `subject.isInGroup("g")` | groupes |
| `subject.local` | demande venant d'une **session locale** (pas SSH) |
| `subject.active` | session **au premier plan** |
| `subject.pid`, `subject.seat`, `subject.session`, `subject.system_unit` | contexte |
| `polkit.Result.{NO, YES, AUTH_SELF, AUTH_SELF_KEEP, AUTH_ADMIN, AUTH_ADMIN_KEEP, NOT_HANDLED}` | résultats |
| `polkit.log(texte)` | écrit dans le **journal** (précieux pour déboguer) |
| `polkit.spawn(["cmd", "arg"])` | exécute un programme et renvoie sa sortie (**à éviter** : bloque polkitd) |

### Trois exemples utiles
**1. Un groupe peut gérer un service précis, sans mot de passe** (les actions de systemd transmettent l'unité et le verbe) :
```javascript
polkit.addRule(function(action, subject) {
    if (action.id == "org.freedesktop.systemd1.manage-units" &&
        action.lookup("unit") == "monapp.service" &&
        (action.lookup("verb") == "restart" || action.lookup("verb") == "start" || action.lookup("verb") == "stop") &&
        subject.isInGroup("developpeurs")) {
        return polkit.Result.YES;
    }
});
```
**2. Changer qui est « administrateur »** :
```javascript
polkit.addAdminRule(function(action, subject) {
    return ["unix-group:wheel", "unix-user:alice"];
});
```
**3. Tout refuser aux sessions distantes** sauf pour un compte :
```javascript
polkit.addRule(function(action, subject) {
    if (action.id.indexOf("org.exemple.monapp.") == 0 && !subject.local) {
        return polkit.Result.NO;
    }
});
```
Les fichiers `.rules` doivent être **lisibles par `polkitd`** (propriétaire/groupe `polkitd` ou `root`, mode `0644` ou `0640` selon la distribution). **Une erreur de syntaxe désactive le fichier** (message dans `journalctl -u polkit`) mais pas les autres : les règles ne sont **pas** de tout-ou-rien comme sudoers.

## Observer Polkit
```bash
pkaction                                           # toutes les actions connues
pkaction --action-id org.freedesktop.systemd1.manage-units --verbose   # défauts d'une action
pkcheck --action-id ID --process $$ -u             # cette action est-elle permise à ce processus ?
pkcheck --action-id ID --process $$ --allow-user-interaction   # …en autorisant la fenêtre de mot de passe
journalctl -u polkit -f                            # décisions et erreurs de règles
busctl --system tree org.freedesktop.PolicyKit1    # le service sur le bus
pkttyagent --process $$                            # agent texte, pour une session sans bureau
```
`pkcheck` renvoie : `0` autorisé ; `1` non autorisé ; `2` authentification **annulée** par l'utilisateur ; `3` interaction **nécessaire** mais non demandée (voir `man pkcheck`).

## Les limites et les risques de Polkit
| Risque | Explication | Remède |
|---|---|---|
| **Action trop large** | « administrer le système » en une seule action | actions **fines** |
| **Mécanisme qui ne vérifie pas** | il agit avant d'avoir appelé Polkit, ou **n'identifie pas le bon sujet** | vérification **à chaque demande**, sujet = **expéditeur D-Bus** |
| **Détails non validés** | le client fournit un chemin que le mécanisme utilise tel quel | **valider** chaque paramètre **dans le mécanisme** |
| **Règle `YES` trop large** | `return polkit.Result.YES;` sans condition = tout est permis à tous | toujours tester `action.id` **et** le sujet |
| **Authentification sans agent** | pas de fenêtre → demande refusée (session SSH, tâche cron) | agent texte, ou action `auth_*` seulement sur sessions locales |
| **Binaire `pkexec` setuid** | surface d'attaque (voir README 03) | maintenir à jour ; préférer un mécanisme dédié |

## Polkit et sudo : qui choisir ?
| Besoin | Outil |
|---|---|
| administrateur dans un **terminal**, scripts | **sudo** |
| application **graphique** qui demande une opération précise | **Polkit** |
| service qui s'exécute **en continu** et reçoit des demandes de plusieurs clients | **mécanisme D-Bus + Polkit** |
| donner **un seul pouvoir** à un exécutable | **capability** (README 04) |
| exécuter du code **non fiable** | **isolation** (README 09), pas d'élévation |

## À retenir
Polkit sépare **trois choses** : le **client** (sans privilège), le **mécanisme** (privilégié, agit), l'**autorité** (`polkitd`, décide). Une **action** a un nom, des **défauts** (`allow_any/inactive/active`) et des **règles JavaScript** qui les surchargent. La première règle qui répond l'emporte. Le **mécanisme** doit **toujours** interroger Polkit et identifier le **sujet par le bus**.

## Exercices
1. `pkaction | head -30`, puis `pkaction --action-id org.freedesktop.login1.reboot --verbose` : lis `implicit any/inactive/active`.
2. Écris la règle n°1 pour un groupe de ton choix et le service `monapp.service` ; vérifie avec `systemctl restart monapp` sans `sudo`, puis regarde `journalctl -u polkit`.
3. Crée le fichier `.policy` ci-dessus sous un autre identifiant et vérifie avec `pkaction --action-id` qu'il est reconnu.
