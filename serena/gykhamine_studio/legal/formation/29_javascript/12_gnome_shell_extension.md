# 12 — GNOME Shell : écrire une extension

## 1. Ce qu'est GNOME Shell
GNOME Shell est **le bureau** : barre du haut, vue « Activités », notifications, menus système, gestion des fenêtres (via **Mutter**). Il est écrit en **JavaScript** et tourne **dans un seul processus** (`gnome-shell`). Une **extension** est un petit programme JavaScript **chargé dans ce même processus** : elle peut tout modifier, mais **une erreur ou un blocage dans votre code affecte tout le bureau**.

Conséquences à graver :
1. **Jamais de code bloquant** (chapitre 06) : le bureau entier se figerait.
2. **Tout ce qu'on crée à `enable()` doit être détruit à `disable()`** (règle des extensions).
3. Le code peut être **relu et refusé** par les relecteurs de extensions.gnome.org (règles au chapitre 13).

> Version : ce cours décrit le modèle **GNOME 45 et suivants** (modules ES, `export default class`). Les versions ≤ 44 utilisent `imports.…` : syntaxe incompatible (voir chapitre 05). Les détails d'API évoluent à chaque version : **vérifier** dans la documentation **GJS Guide** (gjs.guide) et le code source de `gnome-shell` de votre version.

## 2. Anatomie d'une extension
Dossier installé dans `~/.local/share/gnome-shell/extensions/<uuid>/` où **`uuid`** a la forme `nom@domaine` (par exemple `bonjour@exemple.cg`).
```
bonjour@exemple.cg/
├── metadata.json        ← OBLIGATOIRE : identité et versions du Shell visées
├── extension.js         ← OBLIGATOIRE : le code (processus du Shell)
├── prefs.js             ← facultatif : fenêtre de préférences (processus à part, chapitre 13)
├── stylesheet.css       ← facultatif : style des éléments du Shell
├── schemas/             ← facultatif : réglages (GSettings, chapitre 13)
│   └── org.gnome.shell.extensions.bonjour.gschema.xml
└── lib/                 ← vos propres modules
```
### `metadata.json`
```json
{
  "uuid": "bonjour@exemple.cg",
  "name": "Bonjour",
  "description": "Un indicateur de démonstration dans la barre du haut.",
  "shell-version": ["47", "48"],
  "url": "https://exemple.cg/bonjour",
  "settings-schema": "org.gnome.shell.extensions.bonjour",
  "version-name": "1.0.0"
}
```
| Champ | Rôle |
|---|---|
| `uuid` | doit **égaler le nom du dossier** |
| `shell-version` | liste des versions **majeures** testées (« 47 », « 48 »…) ; hors liste, le Shell **refuse** de charger l'extension |
| `settings-schema` | identifiant du schéma GSettings (si utilisé) |
| `gettext-domain` | traductions (facultatif) |
| `session-modes` | contextes autorisés ; par défaut seulement la session utilisateur |

Créer un squelette : `gnome-extensions create --interactive`.

## 3. Le cycle de vie : `enable()` et `disable()`
```js
// extension.js
import { Extension } from 'resource:///org/gnome/shell/extensions/extension.js';

export default class BonjourExtension extends Extension {
    enable() {
        console.log(`[${this.uuid}] activée`);
        // créer ici : widgets, signaux, minuteurs, sous-processus…
    }

    disable() {
        console.log(`[${this.uuid}] désactivée`);
        // détruire ici TOUT ce qui a été créé dans enable()
    }
}
```
| Règle | Pourquoi |
|---|---|
| Un `export default class … extends Extension` | le Shell instancie cette classe |
| **Ne rien faire** dans le constructeur ni au niveau du module | le Shell peut charger sans activer ; la revue refuse |
| `enable()` peut s'exécuter **plusieurs fois** (désactiver/réactiver, verrouillage d'écran) | tout doit être **réversible** |
| `disable()` met les références à `null` | libère la mémoire, évite les rappels sur objets morts |

Propriétés fournies par `Extension` : `this.uuid`, `this.path` (dossier), `this.dir` (`Gio.File`), `this.metadata`, `this.getSettings()`, `this.openPreferences()`.

## 4. Imports typiques d'une extension
```js
import GObject from 'gi://GObject';
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import St from 'gi://St';                     // widgets du Shell
import Clutter from 'gi://Clutter';           // scène, animations
import Meta from 'gi://Meta';                 // fenêtres, affichage (Mutter)
import Shell from 'gi://Shell';               // services du Shell (applications, modes d'action)

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import { Extension } from 'resource:///org/gnome/shell/extensions/extension.js';
```
**Interdit dans `extension.js`** : `Gtk`, `Gdk`, `Adw` (ces bibliothèques entrent en conflit avec le Shell, qui utilise Clutter/St). Ces imports sont **réservés à `prefs.js`** (processus séparé). Et inversement, `prefs.js` ne peut pas importer `St`, `Clutter`, `Meta`, `Shell` ni `ui/main.js`.

## 5. Les objets du Shell à connaître
| Objet | Rôle |
|---|---|
| `Main.panel` | la barre du haut |
| `Main.overview` | la vue Activités |
| `Main.layoutManager` | moniteurs, zones, chrome |
| `Main.messageTray` | notifications |
| `Main.wm` | gestionnaire de fenêtres (raccourcis) |
| `Main.sessionMode` | session (utilisateur, écran de verrouillage) |
| `Main.notify(titre, texte)` | notification rapide |
| `global.stage` | scène Clutter (racine de tous les acteurs) |
| `global.display` | affichage Mutter : fenêtres, focus |
| `global.workspace_manager` | espaces de travail |
| `global.get_window_actors()` | acteurs des fenêtres |

## 6. Premier composant : un indicateur dans la barre
```js
import GObject from 'gi://GObject';
import St from 'gi://St';
import Clutter from 'gi://Clutter';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import { Extension } from 'resource:///org/gnome/shell/extensions/extension.js';

const Indicateur = GObject.registerClass(                 // OBLIGATOIRE (chapitre 04)
class Indicateur extends PanelMenu.Button {
    _init() {
        super._init(0.0, 'Bonjour');                      // alignement du menu, nom accessible

        this._compteur = 0;

        // Contenu du bouton dans la barre
        this._label = new St.Label({
            text: 'Bonjour',
            y_align: Clutter.ActorAlign.CENTER,           // centrer verticalement
        });
        this.add_child(this._label);

        // Contenu du menu déroulant
        this._item = new PopupMenu.PopupMenuItem('Cliquer ici');
        this._idActivate = this._item.connect('activate', () => {
            this._compteur++;
            this._label.set_text(`Clics : ${this._compteur}`);
        });
        this.menu.addMenuItem(this._item);

        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        const remise = new PopupMenu.PopupMenuItem('Remettre à zéro');
        remise.connect('activate', () => {
            this._compteur = 0;
            this._label.set_text('Bonjour');
        });
        this.menu.addMenuItem(remise);
    }

    destroy() {                                           // appelé à disable()
        this._item?.disconnect(this._idActivate);         // (les enfants seront détruits aussi)
        super.destroy();
    }
});

export default class BonjourExtension extends Extension {
    enable() {
        this._indicateur = new Indicateur();
        Main.panel.addToStatusArea(this.uuid, this._indicateur);       // rôle unique = uuid
    }

    disable() {
        this._indicateur?.destroy();
        this._indicateur = null;
    }
}
```
Points clés :
- La classe hérite de `PanelMenu.Button` : un **bouton de la barre avec menu** ; l'initialisation passe par **`_init`**, et on appelle `super._init(...)`.
- `GObject.registerClass(class …)` entoure **toute** classe qui hérite d'un objet du Shell.
- `addToStatusArea(role, indicateur)` : le **rôle** doit être unique (on utilise `this.uuid`).
- **`destroy()`** retire le bouton de la barre et détruit tous ses enfants ; on met ensuite la référence à `null`.
- Les signaux d'objets **détruits avec leur propriétaire** n'ont pas besoin d'être déconnectés un à un ; ceux **posés sur des objets qui survivent** (`global.display`, `Main.overview`, `Settings`…) **doivent** l'être (chapitre 13).

## 7. Les widgets `St`
`St` (Shell Toolkit) fournit des widgets **stylés en CSS**, bâtis sur Clutter.
| Widget | Rôle |
|---|---|
| `St.Widget` | base |
| `St.BoxLayout` | boîte horizontale ou verticale (`vertical: true`) |
| `St.Label` | texte |
| `St.Icon` | icône (`icon_name: 'face-smile-symbolic'`) ou `gicon` |
| `St.Button` | bouton (signal `clicked`) |
| `St.Entry` | champ de saisie |
| `St.ScrollView` | zone défilante |
| `St.Bin` | conteneur à un enfant |

```js
const boite = new St.BoxLayout({ vertical: true, style_class: 'ma-boite', x_expand: true });
boite.add_child(new St.Label({ text: 'Titre', style_class: 'ma-boite-titre' }));

const bouton = new St.Button({
    label: 'Valider',
    style_class: 'button',               // classe existante du thème
    can_focus: true,                     // atteignable au clavier
    reactive: true,
});
bouton.connect('clicked', () => Main.notify('Extension', 'Validé'));
boite.add_child(bouton);

const icone = new St.Icon({ icon_name: 'dialog-information-symbolic', style_class: 'system-status-icon' });
```
### Disposition
| Propriété | Sens |
|---|---|
| `x_expand`, `y_expand` | prendre la place disponible |
| `x_align`, `y_align` | `Clutter.ActorAlign.START / CENTER / END / FILL` |
| `vertical` (BoxLayout) | empiler en colonne |
| `visible`, `opacity` | affichage |
| `add_child`, `remove_child`, `destroy_all_children()` | gérer les enfants |

## 8. Le style : `stylesheet.css`
Le fichier `stylesheet.css` à la racine de l'extension est **chargé automatiquement** à l'activation.
```css
.ma-boite { padding: 8px 12px; spacing: 6px; border-radius: 8px; background-color: rgba(0,0,0,0.6); }
.ma-boite-titre { font-weight: bold; color: #ffffff; }
.ma-boite-titre:hover { color: #9ecbff; }
```
Le CSS de St est un **sous-ensemble** du CSS du web : `padding`, `margin`, `spacing`, `border-radius`, `background-color`, `color`, `font-*`, `transition-duration`… ; **pas** de flexbox ni de grille. Pour un style ponctuel : `acteur.set_style('color: red;')` (à éviter en excès). **Préfixer ses classes** (`monext-…`) pour ne pas perturber le thème.

## 9. Animer
```js
acteur.ease({
    opacity: 0,                                           // valeur finale
    duration: 300,                                        // ms
    mode: Clutter.AnimationMode.EASE_OUT_QUAD,
    onComplete: () => acteur.destroy(),
});
acteur.remove_all_transitions();                          // à disable() si une animation est en cours
```
## 10. Notifications
```js
Main.notify('Titre', 'Corps du message');                 // simple

// Plus de contrôle : sources et notifications du MessageTray (API variable selon les versions)
```

## 11. Installer, activer, tester
```
# Copier le dossier dans :
~/.local/share/gnome-shell/extensions/bonjour@exemple.cg/

gnome-extensions list                           # visible ?
gnome-extensions enable bonjour@exemple.cg
gnome-extensions disable bonjour@exemple.cg
gnome-extensions info bonjour@exemple.cg        # état : ACTIVE, ERROR, OUT OF DATE…
gnome-extensions pack bonjour@exemple.cg        # produit un .zip pour extensions.gnome.org
gnome-extensions install --force bonjour@exemple.cg.shell-extension.zip
```
| Situation | Conséquence |
|---|---|
| Session **X11** | `Alt+F2`, `r`, Entrée : **recharge le Shell** |
| Session **Wayland** | **pas de rechargement à chaud** : se **déconnecter/reconnecter**, ou tester dans un **Shell imbriqué** (chapitre 13) |
| Nouvelle extension jamais vue | parfois nécessaire de se reconnecter une fois |
| `shell-version` ne contient pas votre version | état `OUT OF DATE`, l'extension ne se charge pas |

Voir les erreurs :
```
journalctl -f -o cat /usr/bin/gnome-shell
```
laissé ouvert dans un terminal pendant les essais.

## 12. Structure recommandée dès qu'on grandit
```
lib/
 ├── logique.js          ← logique pure (testable avec node/gjs, sans import 'resource:')
 ├── indicateur.js       ← composant d'interface
 └── outils.js
extension.js             ← mince : crée les composants à enable(), les détruit à disable()
```
Le fichier d'entrée reste **court** ; les composants sont des classes avec leur propre `destroy()`.

## 13. Check-list avant de passer au chapitre 13
- [ ] `metadata.json` : `uuid` = nom du dossier, `shell-version` correcte.
- [ ] Rien au niveau module hors `import`, `class`, `const`.
- [ ] Tout ce qui est créé à `enable()` est détruit à `disable()` (widgets, signaux, sources, processus).
- [ ] Aucun import de `Gtk`/`Adw`/`Gdk` dans `extension.js`.
- [ ] Aucune opération bloquante.
- [ ] `journalctl -f` sans erreur après activation/désactivation.

## À retenir
- Une extension est du JavaScript **dans le processus du Shell** : un blocage ou une erreur se voit partout.
- `metadata.json` + `extension.js` ; `export default class … extends Extension` ; **`enable()` / `disable()` symétriques**.
- Composants : classes **`GObject.registerClass`**, widgets **St**, style **CSS** dans `stylesheet.css`.
- Imports : `gi://…` pour les bibliothèques, `resource:///org/gnome/shell/…` pour le code du Shell.
- Wayland : pas de rechargement à chaud.

## Exercices
1. Construis l'extension « Bonjour » telle quelle, active-la et provoque l'affichage dans le journal.
2. Ajoute un élément de menu qui envoie une notification avec `Main.notify`.
3. Ajoute un style dans `stylesheet.css` pour colorer le texte du bouton au survol.
4. Active et désactive l'extension 10 fois de suite ; vérifie que rien ne s'accumule dans la barre.
