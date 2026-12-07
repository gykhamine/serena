# 08 — Polkit dans le code : `pkexec`, helper D-Bus, C et Python

## Trois façons d'utiliser Polkit quand on programme
| Approche | Quand | Effort | Qualité |
|---|---|---|---|
| **`pkexec commande`** | une opération ponctuelle, un script, un lanceur | très faible | correcte pour **une commande fixe** |
| **Helper privilégié + `CheckAuthorization`** | une application qui fait **plusieurs** opérations privilégiées | moyen | **la bonne architecture** |
| **Mécanisme D-Bus permanent** | un vrai service (démon) avec plusieurs clients | élevé | celle des composants du système |

## A. `pkexec` : exécuter **une** commande en root, avec Polkit
```bash
pkexec /usr/libexec/monapp-aide --installer htop        # en root, après authentification
pkexec --user www-data /usr/bin/id                      # sous un autre compte
```
Ce que fait `pkexec` (setuid root) : il demande à Polkit l'action **`org.freedesktop.policykit.exec`** (ou **votre** action, si une annotation `exec.path` désigne ce programme), attend l'authentification via l'agent de la session, puis exécute le programme **avec un environnement nettoyé**.

Particularités à connaître :
- l'**environnement est réinitialisé** : `PATH` fixe, pas de `DISPLAY` ni `XAUTHORITY` **sauf** si l'action porte l'annotation `org.freedesktop.policykit.exec.allow_gui` ; `PKEXEC_UID` indique **qui a demandé** ;
- le **répertoire courant** devient celui de l'utilisateur cible (sauf `--keep-cwd`) ;
- le programme doit être donné par **chemin absolu** ;
- **`pkexec` n'utilise pas sudoers** : un utilisateur absent de sudoers peut l'utiliser si Polkit l'autorise, et inversement ;
- sans **agent** d'authentification dans la session (SSH, tâche planifiée), `pkexec` utilise un agent **texte** s'il y a un terminal, sinon **échoue**.

### Une action dédiée à **un** programme
`/usr/share/polkit-1/actions/org.exemple.monapp.aide.policy` :
```xml
<action id="org.exemple.monapp.aide">
  <description>Exécuter l'aide privilégiée de MonApp</description>
  <message>Une authentification est requise pour exécuter l'aide privilégiée</message>
  <defaults>
    <allow_any>auth_admin</allow_any>
    <allow_inactive>auth_admin</allow_inactive>
    <allow_active>auth_admin_keep</allow_active>
  </defaults>
  <annotate key="org.freedesktop.policykit.exec.path">/usr/libexec/monapp-aide</annotate>
</action>
```
Avec cette annotation, `pkexec /usr/libexec/monapp-aide …` affiche **votre message** (et non le message générique), et la politique est **réglable par action**.

### Appeler `pkexec` depuis un programme (sans shell)
Python :
```python
import subprocess

def aide_privilegiee(*arguments, delai=600):
    r = subprocess.run(["/usr/bin/pkexec", "/usr/libexec/monapp-aide", *arguments],
                       capture_output=True, text=True, timeout=delai)
    # 126 : fenêtre fermée par l'utilisateur ; 127 : non autorisé ou erreur
    return r.returncode, r.stdout, r.stderr
```
- Codes de retour **propres à `pkexec`** : **126** = l'utilisateur a **fermé** la fenêtre d'authentification, **127** = **non autorisé**, authentification impossible ou erreur (voir `man pkexec`). Un autre code est celui du **programme lancé**.
- **Le délai doit être long** : l'utilisateur tape son mot de passe pendant ce temps.
- Dans une application GTK : ne **jamais** appeler `subprocess.run` dans le fil de l'interface (elle se **gèlerait** pendant la saisie). Utiliser `Gio.Subprocess` (asynchrone) ou un fil + `GLib.idle_add` (série « événements », README 03).

En C : `fork` + `execve("/usr/bin/pkexec", argv, envp)` avec un **tableau** d'arguments, comme pour `sudo` (README 06).

### Ce que `pkexec` ne résout pas
Le programme lancé en root **reçoit des arguments de l'utilisateur**. **Il doit tout valider** : c'est à lui de refuser un nom de paquet suspect, un chemin hors de la zone permise, une option inattendue. `pkexec` autorise **le lancement**, **pas le contenu** de la demande.

## B. L'anti-modèle : lancer **toute l'application** en root avec `pkexec`
Beaucoup de lanceurs font `pkexec env DISPLAY=$DISPLAY XAUTHORITY=$XAUTHORITY monappli`. À éviter :
| Problème | Détail |
|---|---|
| **Surface d'attaque énorme** | toute l'interface, le moteur de rendu web, les greffons, les bibliothèques tournent en root |
| **Environnement cassé** | `DBUS_SESSION_BUS_ADDRESS`, `XDG_RUNTIME_DIR`, `HOME`, `WAYLAND_DISPLAY` sont absents ou **ceux de root** ; réglages (`dconf`), thèmes, secrets, notifications ne fonctionnent plus |
| **Fichiers du mauvais propriétaire** | tout fichier créé dans le dossier personnel devient **root:root**, puis **l'utilisateur ne peut plus le modifier** |
| **Sous Wayland** | un client en root n'a pas accès à la session de l'utilisateur sans contournements fragiles |
| **Impossible de limiter** | pas de moindre privilège : tout ou rien |

**Alternative :** l'application tourne **sans privilège**, et chaque opération privilégiée est confiée à un **helper** (section C), qui vérifie **cette demande, ce sujet, ces arguments**.

## C. Le helper privilégié : le schéma complet
```
 GTK (utilisateur)  ──D-Bus système──►  monapp-aide (root, démarré à la demande par D-Bus)
                                           │ 1. identifie l'expéditeur (nom unique du bus)
                                           │ 2. valide les arguments
                                           │ 3. demande à polkitd : action X pour ce sujet ?
                                           │ 4. si oui : exécute l'opération, minimalement
                                           ▼
                                        réponse
```
### Fichiers à installer
1. **`/usr/share/polkit-1/actions/org.exemple.monapp.policy`** : les actions (README 07).
2. **`/usr/share/dbus-1/system.d/org.exemple.Aide.conf`** : qui peut **posséder** le nom et **envoyer** des messages :
```xml
<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-BUS Bus Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig>
  <policy user="root">
    <allow own="org.exemple.Aide"/>
  </policy>
  <policy context="default">
    <allow send_destination="org.exemple.Aide"/>
  </policy>
</busconfig>
```
Le bus **laisse passer** les appels ; **c'est Polkit qui décide** si l'action est permise. Seul **root** peut **posséder** le nom (sinon n'importe qui pourrait **se faire passer** pour le helper).

3. **`/usr/share/dbus-1/system-services/org.exemple.Aide.service`** : démarrage **à la demande** :
```
[D-BUS Service]
Name=org.exemple.Aide
Exec=/usr/libexec/monapp-aide
User=root
SystemdService=monapp-aide.service
```
4. **`/usr/lib/systemd/system/monapp-aide.service`** :
```ini
[Unit]
Description=Aide privilégiée de MonApp

[Service]
Type=dbus
BusName=org.exemple.Aide
ExecStart=/usr/libexec/monapp-aide
```
Durcissable ensuite (`ProtectHome=`, `CapabilityBoundingSet=`, `NoNewPrivileges=yes`… README 09).

### Le helper en C (GDBus + libpolkit)
```c
// monapp-aide.c   —   gcc monapp-aide.c -o monapp-aide $(pkg-config --cflags --libs gio-2.0 polkit-gobject-1)
#include <gio/gio.h>
#include <polkit/polkit.h>
#include <ctype.h>
#include <string.h>

#define ACTION "org.exemple.monapp.installer-paquet"

static const gchar *XML =
    "<node><interface name='org.exemple.Aide'>"
    "  <method name='Installer'>"
    "    <arg type='s' name='paquet' direction='in'/>"
    "    <arg type='b' name='ok' direction='out'/>"
    "  </method>"
    "</interface></node>";

static PolkitAuthority *autorite;

typedef struct { GDBusMethodInvocation *inv; gchar *paquet; } Demande;

/* ---- VALIDATION : le helper ne fait confiance à rien de ce qui arrive du client ---- */
static gboolean nom_valide(const gchar *s)
{
    size_t n = strlen(s);
    if (n == 0 || n > 100 || s[0] == '-') return FALSE;           /* jamais une option */
    for (size_t i = 0; i < n; i++)
        if (!(islower((unsigned char)s[i]) || isdigit((unsigned char)s[i]) || s[i] == '.' || s[i] == '+' || s[i] == '-'))
            return FALSE;
    return TRUE;
}

/* ---- L'OPÉRATION : arguments fixes, pas de shell, environnement fixe ---- */
static gboolean installer(const gchar *paquet)
{
    gchar *argv[] = { "/usr/bin/apt-get", "install", "-y", "--", (gchar *)paquet, NULL };
    gchar *envp[] = { "PATH=/usr/bin:/bin", "LANG=C", "DEBIAN_FRONTEND=noninteractive", NULL };
    gint statut = 0;
    GError *err = NULL;
    gboolean ok = g_spawn_sync(NULL, argv, envp, G_SPAWN_DEFAULT, NULL, NULL, NULL, NULL, &statut, &err);
    if (err) g_error_free(err);
    return ok && g_spawn_check_wait_status(statut, NULL);
}

/* ---- RÉSULTAT DE POLKIT ---- */
static void apres_verification(GObject *src, GAsyncResult *res, gpointer data)
{
    Demande *d = data;
    GError *err = NULL;
    PolkitAuthorizationResult *r = polkit_authority_check_authorization_finish(POLKIT_AUTHORITY(src), res, &err);

    if (!r) {
        g_dbus_method_invocation_return_gerror(d->inv, err);
        g_error_free(err);
    } else if (!polkit_authorization_result_get_is_authorized(r)) {
        g_dbus_method_invocation_return_dbus_error(d->inv, "org.exemple.Aide.Error.NotAuthorized",
                                                   "Action non autorisée");
    } else {
        g_dbus_method_invocation_return_value(d->inv, g_variant_new("(b)", installer(d->paquet)));
    }
    if (r) g_object_unref(r);
    g_free(d->paquet);
    g_free(d);
}

/* ---- UN APPEL D-BUS ARRIVE ---- */
static void sur_appel(GDBusConnection *c, const gchar *expediteur, const gchar *chemin,
                      const gchar *iface, const gchar *methode, GVariant *params,
                      GDBusMethodInvocation *inv, gpointer data)
{
    const gchar *paquet;
    g_variant_get(params, "(&s)", &paquet);

    if (!nom_valide(paquet)) {                                        /* 1. valider D'ABORD */
        g_dbus_method_invocation_return_dbus_error(inv, "org.freedesktop.DBus.Error.InvalidArgs", "Nom de paquet invalide");
        return;
    }
    Demande *d = g_new0(Demande, 1);
    d->inv = inv;
    d->paquet = g_strdup(paquet);

    PolkitSubject *sujet = polkit_system_bus_name_new(expediteur);    /* 2. sujet = l'expéditeur DU BUS */
    polkit_authority_check_authorization(autorite, sujet, ACTION, NULL,
        POLKIT_CHECK_AUTHORIZATION_FLAGS_ALLOW_USER_INTERACTION,     /* 3. permet la fenêtre de mot de passe */
        NULL, apres_verification, d);
    g_object_unref(sujet);
}

static const GDBusInterfaceVTable vtable = { sur_appel, NULL, NULL, {0} };

static void sur_bus_obtenu(GDBusConnection *c, const gchar *nom, gpointer data)
{
    GDBusNodeInfo *info = g_dbus_node_info_new_for_xml(XML, NULL);
    g_dbus_connection_register_object(c, "/org/exemple/Aide", info->interfaces[0], &vtable, NULL, NULL, NULL);
}

int main(void)
{
    autorite = polkit_authority_get_sync(NULL, NULL);
    GMainLoop *boucle = g_main_loop_new(NULL, FALSE);
    g_bus_own_name(G_BUS_TYPE_SYSTEM, "org.exemple.Aide", G_BUS_NAME_OWNER_FLAGS_NONE,
                   sur_bus_obtenu, NULL, NULL, NULL, NULL);
    g_main_loop_run(boucle);
    return 0;
}
```
Les **trois lignes qui comptent** : valider les arguments (1) ; `polkit_system_bus_name_new(expediteur)` (2) ; `ALLOW_USER_INTERACTION` (3). Le reste est de la plomberie D-Bus.
Limites assumées de l'exemple : `g_spawn_sync` **bloque** la boucle pendant l'installation (à remplacer par `g_spawn_async` + surveillance de fin, série « événements », README 02) ; pas de limite de durée ; pas de journal.

### Le client en Python (GTK, asynchrone)
```python
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)

def installer(paquet, quand_fini):
    def reponse(source, resultat):
        try:
            ok, = source.call_finish(resultat).unpack()
            quand_fini(ok, None)
        except GLib.Error as e:
            # « org.exemple.Aide.Error.NotAuthorized » : refus ou fenêtre fermée
            quand_fini(False, e.message)
    bus.call("org.exemple.Aide", "/org/exemple/Aide", "org.exemple.Aide", "Installer",
             GLib.Variant("(s)", (paquet,)), GLib.VariantType("(b)"),
             Gio.DBusCallFlags.NONE, 600_000,            # 10 min : l'utilisateur tape son mot de passe
             None, reponse)

installer("htop", lambda ok, erreur: print("ok" if ok else f"échec : {erreur}"))
GLib.MainLoop().run()
```
**Le délai de 25 secondes par défaut est trop court** pour une saisie de mot de passe : passer un délai explicite (en millisecondes).

## D. Interroger Polkit sans libpolkit : l'appel D-Bus brut
Utile pour un helper écrit en Python ou pour comprendre ce que fait la bibliothèque.
```python
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

def autorise(bus, expediteur, action, interactif=True, details=None):
    sujet = ("system-bus-name", {"name": GLib.Variant("s", expediteur)})
    params = GLib.Variant("((sa{sv})sa{ss}us)",
                          (sujet, action, details or {}, 1 if interactif else 0, ""))
    r = bus.call_sync("org.freedesktop.PolicyKit1", "/org/freedesktop/PolicyKit1/Authority",
                      "org.freedesktop.PolicyKit1.Authority", "CheckAuthorization",
                      params, GLib.VariantType("((bba{ss}))"), Gio.DBusCallFlags.NONE, 600_000, None)
    (est_autorise, est_defi, details_retour), = r.unpack()
    return est_autorise
```
La signature : `CheckAuthorization((sujet), action_id, details, flags, cancellation_id) → (autorisé, défi, détails)`. Les **flags** : `0` aucun, **`1` = `AllowUserInteraction`** (sans lui, Polkit ne **demande pas** de mot de passe : il répond « défi » (*challenge*) et refuse). Les **details** `a{ss}` permettent de transmettre `unit`, `verb`, `paquet`… que **les règles** liront avec `action.lookup()` et qui servent aussi à **personnaliser le message** (`$(paquet)` dans le `<message>` du `.policy`).

## Contrôle côté mécanisme : la checklist
1. **Identifier le sujet par le bus** (`system-bus-name` de l'expéditeur), **jamais un PID donné par le client**.
2. **Valider tous les paramètres avant** (types, longueurs, caractères, chemins) ; **liste blanche**, jamais liste noire.
3. **Appeler Polkit à chaque demande** (pas de « session autorisée » mémorisée par vous : c'est le rôle de `auth_admin_keep`).
4. Utiliser **`ALLOW_USER_INTERACTION`** quand un humain est derrière la demande.
5. **Ne rien exécuter par un shell** ; arguments en **tableau**, `--` avant les valeurs fournies, **environnement fixe**, chemins absolus.
6. **Faire le minimum** : une action = une opération étroite ; **abaisser les droits** pour tout ce qui n'a pas besoin de root (README 03, 04).
7. **Journaliser** (`journald` : action, sujet, résultat), **sans secrets**.
8. **Limiter** : durée, taille, nombre de demandes simultanées.
9. **Ne pas dépendre du résultat visuel** : refuser **par défaut** (une erreur de Polkit = refus).

## Déboguer
```bash
journalctl -u polkit -u monapp-aide -f          # décisions, erreurs de règle, sorties du helper
busctl --system monitor org.exemple.Aide        # messages D-Bus échangés
pkcheck --action-id org.exemple.monapp.installer-paquet --process $$ -u ; echo $?
gdbus call --system --dest org.exemple.Aide --object-path /org/exemple/Aide \
     --method org.exemple.Aide.Installer htop   # appel de test à la main
systemctl status monapp-aide ; dbus-send --system --print-reply --dest=org.freedesktop.DBus \
     /org/freedesktop/DBus org.freedesktop.DBus.ListActivatableNames | grep exemple
```
Causes fréquentes d'échec : **pas d'agent** dans la session ; **fichier `.service` ou `.conf` au mauvais endroit** (le démarrage à la demande ne se fait pas) ; **identifiant d'action** différent entre le `.policy` et le code ; **`polkitd` n'a pas rechargé** (il surveille ses dossiers : un redémarrage de `polkit` règle tout) ; la **règle** renvoie `YES` trop tôt ou une erreur de syntaxe désactive le fichier.

## À retenir
`pkexec` = une commande fixe, en root, avec Polkit. Pour plus : **application sans privilège + helper D-Bus** qui **valide, interroge Polkit sur le sujet du bus, exécute minimalement**. L'interface **ne tourne jamais en root**. Les clients utilisent **des appels asynchrones** avec un **long délai**.

## Exercices
1. Installe le `.policy`, crée un petit programme `/usr/libexec/monapp-aide` qui affiche `id`, et lance-le avec `pkexec`. Observe `PKEXEC_UID` et l'absence de `DISPLAY`.
2. Ajoute `allow_gui` et vérifie ce qui change dans l'environnement.
3. Écris, en Python, un helper minimal sur le bus **session** (pour tester sans root) avec la fonction `autorise()` simulée ; puis déplace-le sur le bus système avec les fichiers de la section C.
