# Dictionnaire complet des extensions GNOME Shell

> Référence de correspondance **Code → Explication → Cas d'utilisation**.
> Aucun programme n'est écrit ici : uniquement les noms exacts (API, fichiers, clés, commandes) à connaître.
> Cible : GNOME Shell **45 à 49** (JavaScript ESM). Les points qui ont changé entre versions sont signalés par **[vN+]**.
> Les noms précédés de `_` (ex. `_leftBox`) sont **privés** : ils fonctionnent mais peuvent casser à chaque version.
> Pour GNOME 50 et suivants, vérifier les guides de portage sur gjs.guide avant de publier.

## Table des matières

1. Anatomie d'une extension (fichiers et dossiers)
2. `metadata.json` (tous les champs)
3. Classes de base `Extension` et `ExtensionPreferences`
4. Imports (ESM) : chemins et modules
5. Cycle de vie, règles et pièges
6. Objet `Main` et services globaux du Shell
7. Barre supérieure (panel) et menus
8. Réglages rapides (Quick Settings)
9. Notifications (MessageTray)
10. Vue d'ensemble (Overview), Dash, recherche
11. Gestion des fenêtres et espaces de travail
12. Raccourcis clavier
13. Mise en page (Layout), moniteurs, chrome
14. Dialogues modaux
15. Clutter (acteurs, animations, événements)
16. St (widgets et thème)
17. Meta, Shell, `global`
18. GObject, signaux, classes
19. GLib, Gio : temps, fichiers, processus, réseau, D-Bus
20. GSettings (schémas XML et lecture/écriture)
21. Préférences (`prefs.js`, GTK4, libadwaita)
22. Feuille de style `stylesheet.css`
23. Traductions (i18n)
24. Outils en ligne de commande et débogage
25. Règles de revue extensions.gnome.org (EGO)
26. Migration entre versions
27. Recettes : « je veux… → j'utilise… »
28. Liste des modules `ui/`, `misc/`, `status/`

---

## 1. Anatomie d'une extension

| Élément | Explication | Cas d'utilisation |
|---|---|---|
| `<uuid>/` | Dossier racine, nommé exactement comme l'UUID (`nom@domaine`) | Identifier l'extension de façon unique ; installé dans `~/.local/share/gnome-shell/extensions/` |
| `metadata.json` | Fichier **obligatoire** : identité, versions de Shell supportées | Déclarer nom, description, compatibilité |
| `extension.js` | Fichier **obligatoire** : classe exportée par défaut, hérite de `Extension` | Logique principale exécutée dans le processus du Shell |
| `prefs.js` | Optionnel : fenêtre de préférences (processus séparé, GTK4/libadwaita) | Offrir des réglages à l'utilisateur |
| `stylesheet.css` | Optionnel : CSS chargé automatiquement à l'activation | Styliser les widgets St de l'extension |
| `schemas/` | Optionnel : schémas GSettings `*.gschema.xml` (+ `gschemas.compiled`) | Stocker les réglages persistants |
| `locale/` | Optionnel : traductions compilées `<lang>/LC_MESSAGES/<domaine>.mo` | Interface multilingue |
| `po/` | Sources de traduction (`.pot`, `.po`), non chargées à l'exécution | Travail des traducteurs |
| `ui/` | Optionnel : fichiers `.ui` (Gtk.Builder) pour `prefs.js` | Interfaces de préférences complexes |
| `icons/`, `data/` | Libre : icônes, images, JSON | Ressources embarquées |
| `lib/` ou modules `.js` supplémentaires | Libre : modules importés en chemin relatif | Découper le code en fichiers |
| `~/.local/share/gnome-shell/extensions/` | Dossier des extensions de l'utilisateur | Développement et installation locale |
| `/usr/share/gnome-shell/extensions/` | Dossier des extensions système | Extensions fournies par la distribution |
| `/usr/share/gnome-shell/js/` (ressource `resource:///org/gnome/shell/`) | Code JS interne du Shell (lecture pour s'inspirer) | Comprendre une API non documentée |

## 2. `metadata.json` (tous les champs)

| Champ | Explication | Cas d'utilisation |
|---|---|---|
| `uuid` | Identifiant unique, **identique au nom du dossier** | Obligatoire ; forme `mon-ext@exemple.org` |
| `name` | Nom affiché | Liste des extensions, site EGO |
| `description` | Description courte (plusieurs lignes possibles) | Présentation |
| `shell-version` | Liste de versions de GNOME Shell supportées (ex. `"45"`, `"46"`, `"47"`) | Depuis GNOME 40, version majeure seule suffit ; les versions non listées bloquent l'activation |
| `url` | Page du projet (dépôt) | Lien vers les sources ; recommandé pour EGO |
| `settings-schema` | Identifiant du schéma GSettings de l'extension | Permet `getSettings()` sans argument |
| `gettext-domain` | Domaine de traduction | Permet `initTranslations()` sans argument |
| `session-modes` | Liste des modes de session où l'extension reste active : `user`, `unlock-dialog`, `gdm` | `unlock-dialog` pour agir sur l'écran de verrouillage (à justifier à la revue) |
| `version` | Entier de version, **géré par EGO** | Ne pas le fixer à la main pour EGO |
| `version-name` | Version lisible (ex. `1.2.0`) | Affichage dans l'application Extensions |
| `donations` | Objet de liens de dons (`github`, `kofi`, `patreon`, `opencollective`, `liberapay`, `paypal`, `custom`) | Soutien financier |
| `original-author` | Auteur d'origine (ancien champ de l'écosystème) | Crédit sur une extension dérivée |

## 3. Classes de base `Extension` et `ExtensionPreferences`

### 3.1 Dans `extension.js`

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `export default class X extends Extension` | Classe principale, une seule par extension **[45+]** | Point d'entrée |
| `constructor(metadata)` | Appelé au chargement : **ne rien créer** d'UI ou de signal | Initialiser uniquement des valeurs simples |
| `enable()` | Appelé à l'activation : tout créer ici | Ajouter indicateurs, signaux, raccourcis |
| `disable()` | Appelé à la désactivation (y compris verrouillage d'écran si non `unlock-dialog`) : **tout détruire** | Symétrique exact d'`enable()` |
| `this.metadata` | Contenu de `metadata.json` | Lire `name`, `version-name`… |
| `this.uuid` | UUID de l'extension | Identifiants, noms de rôles du panel |
| `this.path` | Chemin du dossier de l'extension | Charger icônes, fichiers de données |
| `this.dir` | Même dossier sous forme de `Gio.File` | Idem avec l'API Gio |
| `this.getSettings(schema?)` | Retourne un `Gio.Settings` du schéma de l'extension | Lire/écrire les réglages |
| `this.openPreferences()` | Ouvre la fenêtre de préférences | Bouton « Réglages » dans un menu |
| `this.initTranslations(domaine?)` | Initialise gettext pour l'extension | Appeler avant d'utiliser `_()` |
| `this.gettext(txt)` / `this.ngettext(s, p, n)` / `this.pgettext(ctx, txt)` | Traduction simple, pluriel, avec contexte | Textes d'interface |
| `this.getLogger()` | Logger préfixé par l'extension | Journaux lisibles dans `journalctl` |
| `Extension.lookupByUUID(uuid)` | Retrouve une autre extension chargée | Interopérabilité entre extensions |
| `Extension.lookupByURL(url)` | Retrouve l'extension à partir de `import.meta.url` | Code partagé |
| `gettext`, `ngettext`, `pgettext` (exports du module) | Fonctions de traduction importables directement | `import {gettext as _}` |
| `InjectionManager` (export du module) | Gestionnaire de remplacement de méthodes avec restauration | Modifier un comportement natif proprement |
| `injection.overrideMethod(prototype, 'nom', fabrique)` | Remplace une méthode existante | Changer le comportement d'une classe du Shell |
| `injection.restoreMethod(prototype, 'nom')` | Restaure une méthode | Défaire en `disable()` |
| `injection.clear()` | Restaure tous les remplacements | Nettoyage global |

### 3.2 Dans `prefs.js`

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `export default class X extends ExtensionPreferences` | Classe de préférences **[45+]** | Point d'entrée de la fenêtre de réglages |
| `fillPreferencesWindow(window)` | Reçoit une `Adw.PreferencesWindow` à remplir (peut être `async`) | Approche moderne recommandée |
| `getPreferencesWidget()` | Retourne un widget GTK unique | Alternative simple si pas de `Adw.PreferencesWindow` |
| `this.getSettings()`, `this.metadata`, `this.path`, `this.dir`, `this.gettext` | Mêmes accès qu'en `extension.js` | Réglages, ressources, textes |
| `window._settings` | Convention : y stocker le `Gio.Settings` pour garder une référence vivante | Éviter le ramasse-miettes du `Gio.Settings` |

## 4. Imports (ESM)

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `import X from 'gi://Nom'` | Bibliothèque GObject Introspection | `gi://St`, `gi://Clutter`, `gi://Meta`, `gi://Shell`, `gi://GLib`, `gi://Gio`, `gi://GObject` |
| `import X from 'gi://Nom?version=4.0'` | Version précise d'une bibliothèque | `gi://Soup?version=3.0`, `gi://Gtk?version=4.0` |
| `import * as Main from 'resource:///org/gnome/shell/ui/main.js'` | Module interne du Shell | Accès à `Main` |
| `import {Nom} from 'resource:///org/gnome/shell/ui/xxx.js'` | Import nommé d'un module `ui/` | `PanelMenu`, `PopupMenu`, `MessageTray`… |
| `import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js'` | Base des extensions (shell) | `extension.js` |
| `import {ExtensionPreferences} from 'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js'` | Base des préférences (chemin avec `Shell` et `Extensions` en majuscule initiale, `js/extensions/`) | `prefs.js` |
| `import X from './module.js'` | Fichier de l'extension (chemin relatif obligatoire) | Découper le code |
| `import.meta.url` | URL du fichier courant | `Extension.lookupByURL` |
| **Interdit dans le Shell** : `gi://Gtk`, `gi://Gdk`, `gi://Adw` | Le Shell a son propre toolkit (Clutter/St) | Les mettre seulement dans `prefs.js` |
| **Interdit dans prefs** : `gi://Clutter`, `gi://St`, `gi://Meta`, `gi://Shell`, imports `ui/` | Le processus de préférences n'a pas le Shell | Garder une séparation stricte |
| `imports.*`, `ExtensionUtils`, `Me = getCurrentExtension()` | Ancien système **[≤44]** supprimé en 45 | À migrer vers ESM |

## 5. Cycle de vie, règles et pièges

| Règle / Piège | Explication | Cas d'utilisation |
|---|---|---|
| Rien en haut de module | Pas de création d'objets, de signaux ou de timers à l'import | Éviter les fuites avant `enable()` |
| Symétrie `enable`/`disable` | Tout ce qui est créé doit être détruit, déconnecté, retiré | Condition d'acceptation sur EGO |
| Mettre les références à `null` en `disable()` | Aide au ramasse-miettes | Objets, settings, ids de signaux |
| Déconnecter chaque signal | Stocker les ids ou utiliser `connectObject`/`disconnectObject` | Fuites et erreurs après désactivation |
| Supprimer chaque source GLib | `GLib.Source.remove(id)` sur timeouts et idles | Pas de callback sur un objet détruit |
| `actor.destroy()` | Détruire chaque acteur ajouté, après l'avoir retiré de son parent | Indicateurs, overlays |
| Acteur déjà détruit | Un callback tardif peut toucher un acteur détruit | Tester l'existence avant usage |
| Pas d'E/S bloquantes | Utiliser les variantes `_async` de Gio | Garder le Shell fluide |
| Pas de `Gtk` dans le Shell | Crash garanti | Voir §4 |
| Pas de sous-processus inutiles | Justifier tout `spawn` à la revue | Voir §25 |
| Écran de verrouillage | `disable()` est appelé au verrouillage sauf `session-modes` contenant `unlock-dialog` | Extensions qui doivent rester actives |
| Wayland vs X11 | Sur Wayland pas de redémarrage du Shell à chaud ; se déconnecter/reconnecter | Test des modifications |
| Erreur dans `enable()` | L'extension passe en état ERROR | Lire `journalctl` pour la cause |
| Version de Shell non listée | L'extension est refusée à l'activation | Ajouter la version dans `shell-version` après test |

---

## 6. Objet `Main` et services globaux du Shell

`import * as Main from 'resource:///org/gnome/shell/ui/main.js'`

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `Main.panel` | Barre supérieure | Ajouter/masquer des éléments |
| `Main.overview` | Vue d'ensemble (Activités) | Ouvrir/fermer, réagir aux états |
| `Main.layoutManager` | Gestionnaire de mise en page et de moniteurs | Ajouter du « chrome », lire les écrans |
| `Main.uiGroup` | Groupe d'acteurs de toute l'interface du Shell | Ajouter un overlay flottant |
| `Main.messageTray` | Zone de notifications | Enregistrer des sources de notifications |
| `Main.notify(titre, texte)` | Notification simple | Informer l'utilisateur |
| `Main.notifyError(titre, texte)` | Notification d'erreur | Signaler un échec |
| `Main.wm` | Gestionnaire de fenêtres du Shell (`WindowManager`) | Raccourcis, animations |
| `Main.sessionMode` | Mode de session courant | Savoir si l'écran est verrouillé |
| `Main.sessionMode.currentMode` | `user`, `unlock-dialog`, `gdm`… | Adapter le comportement |
| `Main.sessionMode.isLocked` | Écran verrouillé ? | Ne pas afficher d'info sensible |
| `Main.sessionMode.hasOverview` / `hasWindows` | Capacités du mode | Tester avant d'agir |
| `Main.osdWindowManager.show(moniteur, icône, texte, niveau, max)` | Affiche l'OSD (volume, luminosité) | Retour visuel d'une action |
| `Main.lookingGlass` | Console de débogage intégrée | Ouverte via `Alt+F2` puis `lg` |
| `Main.extensionManager` | Gestionnaire d'extensions | Lister, activer, observer les états |
| `Main.pushModal(acteur, options)` / `Main.popModal(grab)` | Capture clavier/souris exclusive | Dialogues, sélecteurs plein écran |
| `Main.activateWindow(fenêtre, temps, espace)` | Donne le focus à une fenêtre | Lanceur de fenêtres |
| `Main.loadTheme()` | Recharge le thème du Shell | Après changement de CSS |
| `Main.getThemeStylesheet()` / `Main.setThemeStylesheet(f)` | Feuille de thème de base | Remplacer le thème (rare) |
| `Main.screenShield` | Écran de verrouillage | Verrouiller, observer l'état |
| `Main.keyboard` | Clavier virtuel | Ajuster le clavier tactile |
| `Main.xdndHandler` | Glisser-déposer entre applications | Détecter un drag externe |
| `Main.windowAttentionHandler` | Gère « fenêtre demande attention » | Personnaliser le comportement |
| `Main.ctrlAltTabManager` | Navigation clavier entre zones du Shell | Rendre un widget accessible |
| `Main.kbdA11yDialog`, `Main.inputMethod` | Accessibilité clavier, méthodes de saisie | Cas avancés |
| `Main.welcomeDialog` | Dialogue de bienvenue | Rare |
| `Main.componentManager` | Gère composants (polkit, réseau, auto-run…) | Rare |

## 7. Barre supérieure (panel) et menus

### 7.1 Panel

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `Main.panel.statusArea` | Dictionnaire des éléments de la barre, par rôle | Retrouver un indicateur existant |
| `statusArea.activities` | Bouton Activités | Le masquer ou le déplacer |
| `statusArea.dateMenu` | Horloge + calendrier + notifications | Déplacer l'horloge, changer le format |
| `statusArea.quickSettings` | Menu système (réseau, son, énergie) | Ajouter des interrupteurs (voir §8) |
| `statusArea.keyboard`, `a11y`, `screenRecording`, `screenSharing`, `dwellClick` | Indicateurs divers | Masquer/ajuster |
| `statusArea.appMenu` | Menu de l'application active | Présent selon version ; vérifier son existence |
| `Main.panel.addToStatusArea(rôle, indicateur, position, boîte)` | Ajoute un indicateur ; boîte = `'left'`, `'center'`, `'right'` | Placer son bouton dans la barre |
| `Main.panel._leftBox` / `_centerBox` / `_rightBox` | Conteneurs internes (privés) | Insertions fines d'acteurs |
| `Main.panel.menuManager` | Gère l'ouverture exclusive des menus de la barre | Enregistrer un menu personnalisé |
| `Main.panel.actor` | Acteur racine de la barre | Changer style, opacité |
| `Main.layoutManager.panelBox` | Boîte contenant la barre | La masquer, la repositionner |
| `Main.panel.closeQuickSettings()` | Ferme le panneau de réglages rapides | Après une action |
| `Main.panel.hide()` / `show()` | Masque/affiche la barre | Mode immersif |
| Signaux `'notify::hover'`, `'button-press-event'` | Réagir à la souris sur la barre | Défilement pour changer le volume |
| `Main.panel.statusArea[rôle].destroy()` | Détruit un indicateur | `disable()` |

### 7.2 `PanelMenu`

`import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js'`

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `PanelMenu.Button` | Bouton de barre avec menu déroulant | Indicateur cliquable |
| `super._init(alignementMenu, nom, sansMenu)` | Constructeur : alignement 0.0–1.0, nom accessible, option sans menu | Créer l'indicateur |
| `button.menu` | Le `PopupMenu` associé | Ajouter des entrées |
| `button.add_child(acteur)` | Contenu visible dans la barre | Icône + texte |
| `PanelMenu.ButtonBox` | Boîte de barre sans menu | Élément purement visuel |
| `PanelMenu.SystemIndicator` | Indicateur système (utilisé avec Quick Settings) | Icône dans la zone système |

### 7.3 `PopupMenu`

`import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js'`

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `PopupMenu.PopupMenu` | Menu déroulant générique | Menu contextuel |
| `PopupMenu.PopupMenuItem(texte)` | Ligne cliquable | Action simple |
| `PopupMenu.PopupSeparatorMenuItem(texte?)` | Séparateur (avec titre optionnel) | Grouper |
| `PopupMenu.PopupSwitchMenuItem(texte, état)` | Ligne avec interrupteur | Activer/désactiver |
| `PopupMenu.PopupSubMenuMenuItem(texte)` | Ligne ouvrant un sous-menu | Hiérarchie |
| `PopupMenu.PopupImageMenuItem(texte, icône)` | Ligne avec icône | Entrées illustrées |
| `PopupMenu.PopupBaseMenuItem` | Base pour lignes personnalisées | Mettre des widgets arbitraires |
| `PopupMenu.PopupMenuSection` | Section regroupant des lignes | Contenu dynamique remplaçable |
| `PopupMenu.PopupDummyMenuItem(texte)` | Ligne inactive (« Aucun élément ») | État vide |
| `PopupMenu.PopupAlternatingMenuItem` | Ligne qui change avec Alt | Action alternative |
| `PopupMenu.PopupMenuManager` | Gère plusieurs menus (un seul ouvert) | Menus hors panel |
| `menu.addMenuItem(ligne)` | Ajoute une ligne | Construction |
| `menu.removeAll()` | Vide le menu | Rafraîchir |
| `menu.open()` / `close()` / `toggle()` | Contrôle d'ouverture | Ouvrir par raccourci |
| `menu.isOpen` | État ouvert | Éviter de mettre à jour un menu fermé |
| `menu.actor` | Acteur du menu | Style |
| Signal `'activate'` (ligne) | Clic/Entrée sur une ligne | Exécuter l'action |
| Signal `'toggled'` (interrupteur) | Changement d'état | Enregistrer un réglage |
| Signal `'open-state-changed'` (menu) | Ouverture/fermeture | Charger les données à l'ouverture |
| `item.setSensitive(bool)` | Grise la ligne | Désactiver une action |
| `item.setOrnament(PopupMenu.Ornament.CHECK/DOT/NONE)` | Coche ou point | Choix unique/multiple |
| `item.label.text` | Texte d'une ligne | Mise à jour |
| `Slider.Slider(valeur)` (`ui/slider.js`) | Curseur 0–1 dans une ligne | Volume, luminosité |

## 8. Réglages rapides (Quick Settings) **[43/44+]**

`import {QuickToggle, QuickMenuToggle, QuickSlider, SystemIndicator} from 'resource:///org/gnome/shell/ui/quickSettings.js'`

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `QuickToggle` | Tuile à bascule simple | Mode on/off |
| `QuickMenuToggle` | Tuile à bascule avec sous-menu | Choix d'un profil/option |
| `QuickSlider` | Curseur pleine largeur | Réglage continu |
| `SystemIndicator` | Indicateur de la barre lié aux tuiles | Icône d'état + conteneur des tuiles |
| `title`, `subtitle` | Textes de la tuile | État lisible |
| `iconName`, `gicon` | Icône (nom ou `Gio.Icon`) | Image de la tuile |
| `checked` | État activé | Synchroniser avec un réglage |
| `menuEnabled` | Active le sous-menu | `QuickMenuToggle` |
| `toggle.menu.setHeader(icône, titre, sous-titre)` | En-tête du sous-menu | Présentation |
| `toggle.menu.addMenuItem(ligne)` | Ajoute une ligne au sous-menu | Options |
| `toggle.connect('clicked', …)` | Clic sur la tuile | Basculer l'action |
| `slider.slider` | Le `Slider` interne | Lire/écrire la valeur |
| `this._addIndicator()` | Crée l'icône d'indicateur dans `SystemIndicator` | Afficher un état dans la barre |
| `indicator.quickSettingsItems.push(tuile)` | Déclare les tuiles de l'indicateur | Les faire apparaître |
| `Main.panel.statusArea.quickSettings.addExternalIndicator(indicateur, largeur?)` | Enregistre l'indicateur | Ajout des tuiles au panneau |
| `quickSettingsItems` à détruire en `disable()` | Détruire indicateur **et** tuiles | Éviter les doublons |
| Tuiles natives privées (`_system`, `_network`, `_bluetooth`, `_brightness`, `_nightLight`, `_darkMode`, `_powerProfiles`, `_rfkill`, `_volumeOutput`, `_volumeInput`) | Accès aux éléments existants | Masquer/réordonner (fragile) |

## 9. Notifications (MessageTray)

`import * as MessageTray from 'resource:///org/gnome/shell/ui/messageTray.js'`

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `MessageTray.Source` | Source de notifications (application ou service) | Regrouper vos notifications |
| `new MessageTray.Source({title, iconName})` | Constructeur par objet **[46+]** (positionnel avant) | Créer la source |
| `Main.messageTray.add(source)` | Enregistre la source | Obligatoire avant d'émettre |
| `MessageTray.Notification` | Notification | Message avec actions |
| `new MessageTray.Notification({source, title, body})` | Constructeur **[46+]** | Créer |
| `source.addNotification(notification)` | Affiche **[46+]** | Émettre |
| `notification.addAction(libellé, callback)` | Bouton d'action | Répondre, Ouvrir |
| `notification.urgency` | `MessageTray.Urgency.LOW/NORMAL/HIGH/CRITICAL` | Priorité, contourne « Ne pas déranger » si critique |
| `notification.isTransient` | Disparaît sans rester dans la liste | Info éphémère |
| `notification.resident` | Reste après clic sur une action | Notification persistante |
| `notification.gicon` | Icône | Illustration |
| `notification.connect('activated', …)` | Clic sur la notification | Ouvrir l'application |
| `notification.connect('destroy', …)` | Fermeture | Nettoyer |
| `source.destroy()` | Supprime la source | `disable()` |
| `MessageTray.SystemNotificationSource` | Source système réutilisable | Notifications simples |
| `Main.messageTray.queueNotification` | Mise en file | Cas avancés |
| Réglage `org.gnome.desktop.notifications` → `show-banners` | « Ne pas déranger » | Respecter l'état avant d'afficher |

## 10. Vue d'ensemble (Overview), Dash, recherche

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `Main.overview.show()` / `hide()` / `toggle()` | Contrôle de l'Overview | Raccourci personnalisé |
| `Main.overview.showApps()` | Ouvre la grille d'applications | Lanceur |
| `Main.overview.visible` | Overview ouverte ? | Conditionner un comportement |
| Signaux `'showing'`, `'shown'`, `'hiding'`, `'hidden'` | Étapes d'ouverture/fermeture | Masquer un overlay |
| Signaux `'item-drag-begin'`, `'item-drag-end'`, `'window-drag-begin'`, `'window-drag-end'` | Glisser d'éléments | Zones de dépôt |
| `Main.overview.dash` | Dock de l'Overview (favoris, applications) | Modifier ou masquer |
| `Main.overview.dash.showAppsButton` | Bouton « Afficher les applications » | Le masquer |
| `Main.overview.searchEntry` | Champ de recherche | Préremplir, focaliser |
| `Main.overview.searchController` | Contrôleur de recherche | Ajouter un fournisseur |
| `searchController.addProvider(fournisseur)` / `removeProvider(fournisseur)` | Enregistre un fournisseur de recherche | Résultats personnalisés |
| Fournisseur : `id` | Identifiant | Unicité |
| Fournisseur : `appInfo` | Application associée (icône/nom) | Entête de groupe |
| Fournisseur : `canLaunchSearch` | Autorise le bouton « Plus de résultats » | Lancer une recherche externe |
| `getInitialResultSet(termes, annulateur)` | Premiers résultats (asynchrone) | Chercher |
| `getSubsearchResultSet(précédents, termes, annulateur)` | Affine une recherche | Saisie incrémentale |
| `filterResults(résultats, max)` | Limite le nombre | Pagination |
| `getResultMetas(ids, annulateur)` | Métadonnées : `id`, `name`, `description`, `createIcon(taille)`, `clipboardText` | Affichage des lignes |
| `activateResult(id, termes)` | Action sur clic | Ouvrir un résultat |
| `launchSearch(termes)` | Action du bouton « Plus » | Ouvrir l'application complète |
| `Main.overview._overview` (`OverviewControls`) | Contrôles internes | Hack avancé |
| `workspacesDisplay` / `workspaceThumbnail` | Affichage et vignettes d'espaces | Ajuster l'agencement |
| `Main.overview._overview.controls` | Accès aux contrôles | Selon version, vérifier le chemin |
| `AppDisplay` (`ui/appDisplay.js`) | Grille d'applications | Changer disposition |
| `AppFavorites.getAppFavorites()` (`ui/appFavorites.js`) | Gestion des favoris | Ajouter/retirer un favori |
| Réglage `org.gnome.shell` → `favorite-apps` | Liste des favoris | Lire/modifier |
| `Main.layoutManager.hotCorners` | Coins actifs | Désactiver/rediriger |
| `HotCorner` (`ui/layout.js`) | Classe de coin actif | Personnaliser l'action |
| `org.gnome.desktop.interface` → `enable-hot-corners` | Réglage coin actif | Respecter la préférence |

## 11. Gestion des fenêtres et espaces de travail

### 11.1 Fenêtres (`Meta.Window`)

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `global.display.get_focus_window()` / `focus_window` | Fenêtre active | Réagir à la fenêtre courante |
| `global.get_window_actors()` | Acteurs de toutes les fenêtres | Effets visuels par fenêtre |
| `window.get_compositor_private()` | `Meta.WindowActor` de la fenêtre | Appliquer un effet/une opacité |
| `window.get_title()` / `title` | Titre | Règles par titre |
| `window.get_wm_class()` / `get_wm_class_instance()` | Classe WM | Identifier une application (X11/XWayland) |
| `window.get_gtk_application_id()` | Id d'application (`.desktop`) | Identifier sous Wayland |
| `window.get_pid()` | PID | Lier à un processus |
| `window.get_window_type()` | `Meta.WindowType.NORMAL/DIALOG/MENU/DOCK/…` | Filtrer les fenêtres utiles |
| `window.get_frame_rect()` / `get_buffer_rect()` | Géométrie (cadre / tampon) | Placement |
| `window.move_frame(user, x, y)` | Déplace | Tiling |
| `window.move_resize_frame(user, x, y, l, h)` | Déplace et redimensionne | Disposition automatique |
| `window.get_monitor()` | Index du moniteur | Placement multi-écran |
| `window.move_to_monitor(i)` | Envoie sur un moniteur | Raccourci d'écran |
| `window.get_workspace()` | Espace de travail | Règles par espace |
| `window.change_workspace_index(i, …)` / `change_workspace(ws)` | Déplace vers un espace | Envoyer une fenêtre |
| `window.stick()` / `unstick()` / `is_on_all_workspaces()` | Visible sur tous les espaces | Fenêtre épinglée |
| `window.activate(temps)` | Active et amène devant | Focus |
| `window.raise()` / `lower()` | Pile d'empilement | Au-dessus/au-dessous |
| `window.make_above()` / `unmake_above()` / `is_above()` | Toujours au-dessus | Épingler au premier plan |
| `window.maximize()` / `unmaximize()` | Maximise (signature variable selon versions) | Plein cadre |
| `window.minimize()` / `unminimize()` / `minimized` | Minimise | Gestion de masse |
| `window.make_fullscreen()` / `unmake_fullscreen()` / `is_fullscreen()` | Plein écran | Mode présentation |
| `window.delete(temps)` / `kill()` | Ferme poliment / tue | Fermer les fenêtres |
| `window.allows_move()` / `allows_resize()` | Capacités | Tester avant d'agir |
| `window.skip_taskbar` | Exclu de la liste | Filtrer |
| `window.is_skip_taskbar()` / `is_override_redirect()` | Cas particuliers | Éviter les popups |
| Signaux `'position-changed'`, `'size-changed'`, `'notify::title'`, `'notify::minimized'`, `'workspace-changed'`, `'focus'`, `'unmanaged'`, `'raised'` | Évolution d'une fenêtre | Suivi en temps réel |
| `Shell.WindowTracker.get_default().get_window_app(fenêtre)` | Application d'une fenêtre | Icône, nom d'application |
| `Shell.WindowTracker.get_default().focus_app` | Application active | Barre de titre contextuelle |
| `Meta.WindowActor` : `meta_window`, `opacity`, `add_effect()` | Acteur de composition | Flou, transparence |
| `Meta.MaximizeFlags` | Drapeaux de maximisation (selon version) | Ancien style |
| `Main.wm` signaux `'minimize'`, `'unminimize'`, `'map'`, `'destroy'`, `'size-change'`, `'size-changed'`, `'switch-workspace'`, `'kill-window-effects'` | Animations de fenêtres | Remplacer/ajouter une animation |
| `global.window_group` / `global.top_window_group` | Groupes d'acteurs de fenêtres | Intercaler des acteurs |

### 11.2 Espaces de travail

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `global.workspace_manager` | Gestionnaire d'espaces | Lister, créer |
| `get_active_workspace()` / `get_active_workspace_index()` | Espace courant | Indicateur d'espace |
| `get_workspace_by_index(i)` | Espace précis | Navigation |
| `get_n_workspaces()` | Nombre d'espaces | Affichage |
| `append_new_workspace(activer, temps)` | Crée un espace | Espaces à la demande |
| `remove_workspace(ws, temps)` | Supprime | Nettoyage |
| `reorder_workspace(ws, nouvelIndex)` | Réordonne | Glisser-déposer |
| `workspace.activate(temps)` | Bascule | Raccourcis |
| `workspace.list_windows()` | Fenêtres d'un espace | Compteur par espace |
| `workspace.index()` | Index | Étiquette |
| `workspace.get_neighbor(direction)` | Voisin (`Meta.MotionDirection`) | Défilement |
| Signaux `'active-workspace-changed'`, `'workspace-added'`, `'workspace-removed'`, `'workspaces-reordered'`, `'showing-desktop-changed'` | Changements d'espaces | Mise à jour d'un indicateur |
| Réglages `org.gnome.mutter` → `dynamic-workspaces`, `workspaces-only-on-primary` | Comportement des espaces | Lire/respecter |
| Réglage `org.gnome.desktop.wm.preferences` → `num-workspaces` | Nombre fixe d'espaces | Mode statique |
| `Main.wm._workspaceAnimation` | Animation de bascule (privé) | Changer la transition |

## 12. Raccourcis clavier

| Code | Explication | Cas d'utilisation |
|---|---|---|
| Clé de schéma de type `as` (ex. `['<Super>e']`) | Combinaison stockée en GSettings | Raccourci modifiable dans les préférences |
| `Main.wm.addKeybinding(nom, settings, drapeaux, modes, callback)` | Enregistre un raccourci | Action globale |
| `Main.wm.removeKeybinding(nom)` | Retire | `disable()` |
| `Meta.KeyBindingFlags.NONE/PER_WINDOW/BUILTIN/IGNORE_AUTOREPEAT` | Options | Raccourci par fenêtre, sans répétition |
| `Shell.ActionMode.NORMAL/OVERVIEW/LOCK_SCREEN/POPUP/ALL…` | Modes où le raccourci est actif | Autoriser dans l'Overview |
| Modificateurs `<Super>`, `<Control>`, `<Alt>`, `<Shift>` | Syntaxe GTK d'accélérateur | Définir la valeur par défaut |
| `Main.wm.allowKeybinding(nom, modes)` | Autorise un raccourci natif dans des modes | Cas avancés |
| `Main.wm.setCustomKeybindingHandler(nom, modes, handler)` | Remplace un raccourci natif | Redéfinir `switch-applications` |
| `global.stage.connect('key-press-event', …)` | Capte toutes les touches | Saisie globale (à éviter si possible) |
| `Clutter.KEY_Escape`, `Clutter.KEY_Return`, `event.get_key_symbol()` | Touches et symboles | Gérer les touches dans un widget |
| `event.get_state()` + `Clutter.ModifierType.CONTROL_MASK/SHIFT_MASK/MOD1_MASK/SUPER_MASK` | Modificateurs de l'événement | Combinaisons |
| `Meta.Display` signal `'accelerator-activated'` | Accélérateur arbitraire | Cas bas niveau |
| `Meta.Display.grab_accelerator(texte, drapeaux)` / `ungrab_accelerator(id)` | Capture directe | Alternative bas niveau |
| `org.gnome.shell.keybindings`, `org.gnome.desktop.wm.keybindings`, `org.gnome.settings-daemon.plugins.media-keys` | Raccourcis du système | Éviter les conflits |

---

## 13. Mise en page (Layout), moniteurs, chrome

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `Main.layoutManager.monitors` | Liste des moniteurs | Multi-écran |
| `primaryMonitor` / `currentMonitor` | Moniteur principal / courant | Placer un overlay |
| `findIndexForActor(acteur)` / `findMonitorForActor(acteur)` | Moniteur d'un acteur | Positionnement |
| `getWorkAreaForMonitor(i)` | Zone utile (sans barre ni docks) | Calcul de disposition |
| `addChrome(acteur, options)` | Ajoute un acteur géré (struts, entrée) | Dock, barre latérale |
| `addTopChrome(acteur, options)` | Idem, au-dessus de tout | Barre supérieure personnalisée |
| `removeChrome(acteur)` | Retire | `disable()` |
| `trackChrome(acteur, options)` / `untrackChrome(acteur)` | Suit un acteur existant | Réserver de l'espace |
| Option `affectsStruts` | Réserve la zone (les fenêtres l'évitent) | Dock qui réduit l'espace |
| Option `affectsInputRegion` | L'acteur capte la souris | Zone cliquable |
| Option `trackFullscreen` | Masqué en plein écran | Dock discret |
| `Main.layoutManager.uiGroup` | Groupe racine (stage UI) | Overlays |
| `Main.layoutManager.overviewGroup` | Groupe de l'Overview | Éléments dans l'Overview |
| `Main.layoutManager.screenShieldGroup` | Groupe de l'écran de verrouillage | Éléments de verrouillage |
| `Main.layoutManager.modalDialogGroup` | Groupe des dialogues modaux | Rare |
| Signaux `'monitors-changed'`, `'startup-complete'`, `'system-modal-opened'`, `'hot-corners-changed'` | Événements de mise en page | Recalculer après branchement d'écran |
| `Main.layoutManager.startInOverview` | Démarre dans l'Overview | Réglage de démarrage |
| `LayoutManager.monitors[i].x/y/width/height/geometry_scale` | Géométrie d'un moniteur | Calculs en pixels logiques |
| `St.ThemeContext.get_for_stage(global.stage).scale_factor` | Facteur d'échelle | Tailles indépendantes de l'écran |
| `Monitor` (`ui/layout.js`) | Description d'un moniteur | Lecture seule |
| `HotCorner` | Coin actif | Voir §10 |
| `Main.layoutManager.panelBox.height` | Hauteur de la barre | Décaler un overlay |

## 14. Dialogues modaux

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `ModalDialog.ModalDialog` (`ui/modalDialog.js`) | Dialogue modal du Shell | Confirmation, saisie |
| `dialog.setButtons([{label, action, default, key}])` | Définit les boutons | Annuler / Valider |
| `dialog.open(temps)` / `close(temps)` | Ouvre/ferme | Affichage |
| `dialog.contentLayout` | Conteneur du contenu | Ajouter widgets |
| `dialog.buttonLayout` | Conteneur des boutons | Ajustement |
| `dialog.destroy()` | Détruit | Nettoyage |
| `ModalDialog.State.OPENED/CLOSED/OPENING/CLOSING/FADED_OUT` | États | Suivi |
| `Dialog.MessageDialogContent` (`ui/dialog.js`) | Titre + description standard | Dialogue normalisé |
| `Dialog.ListSection`, `Dialog.ListSectionItem` | Listes dans un dialogue | Choix |
| `CheckBox.CheckBox` (`ui/checkBox.js`) | Case à cocher St | Option dans un dialogue |
| `Lightbox.Lightbox` (`ui/lightbox.js`) | Voile sombre | Mise en avant |
| `CloseDialog` (`ui/closeDialog.js`) | « Application ne répond pas » | Rare |
| `Main.pushModal` / `popModal` | Capture d'entrée | Dialogue maison sans `ModalDialog` |
| `GrabHelper` (`ui/grabHelper.js`) | Gestion des captures | Popups personnalisés |

---

## 15. Clutter (acteurs, animations, événements)

`import Clutter from 'gi://Clutter'`

### 15.1 Acteur de base

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `Clutter.Actor` | Élément graphique de base | Tout objet visible |
| `actor.x`, `y`, `width`, `height` | Position et taille | Placement absolu |
| `actor.set_position(x, y)` / `set_size(l, h)` | Raccourcis | Positionner |
| `actor.opacity` (0–255) | Transparence | Fondus |
| `actor.visible` / `show()` / `hide()` | Visibilité | Afficher/masquer |
| `actor.reactive` | Reçoit les événements | Cliquable |
| `actor.scale_x`, `scale_y`, `rotation_angle_z`, `translation_x`, `translation_y` | Transformations | Animations |
| `actor.pivot_point = new Graphene.Point({x, y})` | Centre de transformation | Zoom depuis le centre |
| `actor.clip_to_allocation` | Découpe au contour | Éviter les débordements |
| `actor.x_expand`, `y_expand` | Occupe l'espace disponible | Mise en page |
| `actor.x_align`, `y_align` (`Clutter.ActorAlign.START/CENTER/END/FILL`) | Alignement | Centrer |
| `actor.layout_manager` | Gestionnaire de disposition | Boîte, grille |
| `actor.add_child(c)` / `remove_child(c)` / `insert_child_at_index(c, i)` / `insert_child_above/below` | Hiérarchie | Construire l'arbre |
| `actor.get_parent()` / `get_children()` / `get_first_child()` / `get_last_child()` / `get_n_children()` | Navigation | Parcourir |
| `actor.destroy()` / `destroy_all_children()` | Détruit | Nettoyage |
| `actor.get_transformed_position()` / `get_transformed_extents()` | Position/étendue à l'écran | Ancrer une bulle |
| `actor.grab_key_focus()` | Prend le focus clavier | Champ de saisie |
| `actor.contains(autre)` | Parenté | Test d'inclusion |
| `actor.add_effect(effet)` / `remove_effect(effet)` / `add_effect_with_name` | Effets visuels | Flou, désaturation |
| `Clutter.BlurEffect`, `Clutter.DesaturateEffect`, `Clutter.BrightnessContrastEffect`, `Clutter.ColorizeEffect` | Effets de base | Atténuer, assombrir |
| `Shell.BlurEffect` | Flou du Shell (mode acteur/arrière-plan) ; rayon (`radius`, ex-`sigma`) et luminosité | Fond flouté |
| `Clutter.Constraint` : `BindConstraint`, `AlignConstraint`, `SnapConstraint` | Contraintes de géométrie | Suivre un autre acteur |
| `Clutter.Clone` | Copie vivante d'un acteur | Aperçu de fenêtre |
| `Clutter.Text` (`St.Label.clutter_text`) | Texte brut | Ellipsis, sélection |
| `Clutter.Image`, `St.ImageContent` | Contenu image | Images dynamiques |
| `Clutter.Canvas` | Dessin Cairo (déprécié) | Préférer `St.DrawingArea` |
| `Cogl.Color` (`Clutter.Color` avant **[47]**) | Couleur | Couleurs dans le code |

### 15.2 Dispositions

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `Clutter.BoxLayout` | Alignement horizontal/vertical | Barre, liste |
| `Clutter.BinLayout` | Empilement | Superposer icône et badge |
| `Clutter.GridLayout` | Grille | Tableau |
| `Clutter.FixedLayout` | Positions libres | Overlays |
| `Clutter.FlowLayout` | Flux à retour à la ligne | Étiquettes |
| `Clutter.Orientation.HORIZONTAL/VERTICAL` | Orientation | Boîtes |

### 15.3 Animations (ex-Tweener)

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `actor.ease({ propriétés, duration, mode, delay, onComplete, onStopped, repeatCount, autoReverse })` | Anime des propriétés vers une valeur | Apparition, glissement |
| `actor.ease_property('nom', valeur, options)` | Anime une propriété nommée | Propriétés personnalisées |
| `actor.remove_all_transitions()` | Arrête toutes les animations | Avant détruire/relancer |
| `actor.get_transition('nom')` | Récupère une transition | Contrôle fin |
| `Clutter.AnimationMode.LINEAR/EASE_IN_QUAD/EASE_OUT_QUAD/EASE_IN_OUT_QUAD/EASE_OUT_CUBIC/EASE_OUT_EXPO/EASE_OUT_BACK…` | Courbes | Rendu naturel |
| `duration` | Durée en ms | Respecter `St.Settings.enable_animations` |
| `St.Settings.get().slow_down_factor` | Facteur de ralentissement de développement | Durées multipliées |
| `Clutter.PropertyTransition`, `Clutter.KeyframeTransition` | Transitions explicites | Animations composées |
| `Tweener` (`ui/tweener.js`) | Ancien système, **supprimé** | Migrer vers `ease()` |

### 15.4 Événements et gestes

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `'button-press-event'`, `'button-release-event'` | Clic | Boutons personnalisés |
| `'motion-event'`, `'enter-event'`, `'leave-event'` | Souris | Survol |
| `'scroll-event'` | Molette | Changer volume/espace |
| `'key-press-event'`, `'key-release-event'`, `'key-focus-in'`, `'key-focus-out'` | Clavier/focus | Navigation |
| `'captured-event'` | Intercepte avant les enfants | Surveillance globale |
| `Clutter.EVENT_PROPAGATE` / `Clutter.EVENT_STOP` | Retour du gestionnaire : laisser passer / arrêter | Contrôler la propagation |
| `event.get_button()` | Bouton souris (1, 2, 3) | Clic droit/milieu |
| `event.get_coords()` | Coordonnées | Position du curseur |
| `event.get_scroll_direction()` / `Clutter.ScrollDirection.UP/DOWN/LEFT/RIGHT/SMOOTH` | Direction de défilement | Incrémenter/décrémenter |
| `event.type()` / `Clutter.EventType` | Type d'événement | Filtrage |
| `Clutter.ClickAction`, `Clutter.GestureAction`, `Clutter.PanAction` | Gestes **[≤46]** | Clics, glisser |
| `Clutter.ClickGesture`, `Clutter.PanGesture`, `Clutter.LongPressGesture` | Nouvelle API de gestes **[47+, à vérifier]** | Même usage |
| `Clutter.DragAction` | Glisser-déposer | Réordonner |
| `Clutter.Event` et `Clutter.get_current_event()` | Événement courant | Contexte dans un callback |

---

## 16. St (widgets et thème)

`import St from 'gi://St'`

### 16.1 Widgets

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `St.Widget` | Acteur stylable par CSS | Base de tout widget |
| `St.Bin({child})` | Conteneur à un enfant | Habiller un acteur |
| `St.BoxLayout({vertical})` | Boîte horizontale/verticale | Listes, barres |
| `St.Button({label, child, toggle_mode, checked, can_focus, reactive})` | Bouton | Actions |
| `button.connect('clicked', …)` | Clic | Action |
| `St.Icon({icon_name, gicon, icon_size, fallback_icon_name, style_class})` | Icône | Indicateurs |
| `St.Label({text, y_align})` | Texte | Étiquettes |
| `label.clutter_text` | Texte Clutter sous-jacent | Ellipsis (`Pango.EllipsizeMode.END`), sélection |
| `St.Entry({hint_text, text})` | Champ de saisie | Formulaire dans un menu |
| `St.PasswordEntry` | Champ de mot de passe | Saisie secrète |
| `St.ScrollView({hscrollbar_policy, vscrollbar_policy})` | Zone défilante | Longues listes |
| `St.PolicyType.AUTOMATIC/ALWAYS/NEVER/EXTERNAL` | Barres de défilement | Politique |
| `St.Adjustment` | Valeurs de défilement | Position programmée |
| `St.ScrollBar` | Barre de défilement | Rare |
| `St.DrawingArea` | Zone de dessin Cairo (signal `'repaint'`, `get_context()`) | Graphiques, jauges |
| `St.Viewport` | Vue défilable d'un contenu | Rare |
| `St.Side.TOP/BOTTOM/LEFT/RIGHT` | Côté | Flèches de bulle |
| `St.Align`, `St.Orientation` | Anciennes énumérations **[retirées]** | Utiliser `Clutter.ActorAlign` / `vertical` |
| `St.FocusManager` | Navigation focus | Rare |
| `St.Clipboard.get_default()` | Presse-papiers | `set_text(St.ClipboardType.CLIPBOARD, txt)` / `get_text(type, cb)` |
| `St.TextureCache.get_default()` | Cache d'images | Charger icônes/images |
| `St.IconTheme` | Thème d'icônes | Chercher une icône |
| `St.ThemeContext.get_for_stage(global.stage)` | Contexte de thème | Charger des feuilles de style, échelle |
| `context.get_theme()` | Thème courant | `load_stylesheet(fichier)` / `unload_stylesheet(fichier)` |
| `St.Settings.get()` | Réglages visuels du Shell | `enable_animations`, `font_name`, `gtk_theme`, `high_contrast`, `magnifier_active`, `slow_down_factor` |

### 16.2 Propriétés `St.Widget`

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `style_class` | Classes CSS séparées par espaces | Stylisation |
| `add_style_class_name(c)` / `remove_style_class_name(c)` / `has_style_class_name(c)` | Gère une classe | États visuels |
| `style` | CSS en ligne | Valeur dynamique |
| `pseudo_class` | Pseudo-classes courantes | `hover`, `active`, `checked`, `focus` |
| `add_style_pseudo_class('x')` / `remove_style_pseudo_class('x')` | Force une pseudo-classe | Simuler un état |
| `track_hover` + `hover` | Suivi du survol | Effet survol |
| `can_focus` | Peut recevoir le focus | Accessibilité |
| `accessible_name`, `accessible_role` | Informations pour lecteurs d'écran | Accessibilité |
| `get_theme_node()` | Valeurs CSS calculées | `get_color`, `get_length`, `get_padding`, `get_content_box` |
| `ensure_style()` | Force le calcul du style | Avant de lire une dimension |
| `fake_release()` | Annule un état pressé | Après un geste |

---

## 17. Meta, Shell, `global`

### 17.1 `global`

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `global.stage` | Scène Clutter racine | Largeur/hauteur d'écran, événements globaux |
| `global.display` | `Meta.Display` | Fenêtres, moniteurs, focus |
| `global.compositor` | Compositeur Meta **[46+]** | Accès aux « laters » |
| `global.workspace_manager` | Espaces de travail | Voir §11.2 |
| `global.window_manager` | Gestionnaire de fenêtres (signaux d'animation) | `minimize`, `map`… |
| `global.backend` | Backend Meta | Curseur, entrées |
| `global.settings` | `Gio.Settings` de `org.gnome.shell` | Favoris, extensions activées |
| `global.session_mode` | Nom du mode de session | Identique à `Main.sessionMode` |
| `global.get_current_time()` | Horodatage courant (ms) | Argument `temps` des API Meta |
| `global.get_pointer()` | `[x, y, modificateurs]` | Position de la souris |
| `global.get_window_actors()` | Acteurs de fenêtres | Effets |
| `global.window_group`, `top_window_group`, `stage.get_children()` | Groupes de la scène | Insertion d'acteurs |
| `global.set_stage_input_region(régions)` | Région d'entrée | Cas avancés |
| `global.userdata_dir` / `global.datadir` | Dossiers données utilisateur / Shell | Chemins |
| `global.focus_manager` | Gestionnaire de focus St | Navigation clavier |
| `global.context` | `Meta.Context` | Bas niveau |
| `global.compositor.get_laters().add(type, fn)` | Exécute avant redessin/à l'inactivité (`Meta.later_add` avant **[46]**) | Synchroniser avec le rendu |
| `Meta.LaterType.BEFORE_REDRAW/IDLE/RESIZE/CALC_SHOWING` | Moment d'exécution | Choix du « later » |

### 17.2 `Meta`

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `Meta.Display` : `get_n_monitors()`, `get_monitor_geometry(i)`, `get_primary_monitor()`, `get_current_monitor()`, `get_monitor_scale(i)` | Infos moniteurs | Placement multi-écran |
| `display.get_tab_list(type, workspace)` | Fenêtres dans l'ordre Alt+Tab | Sélecteur de fenêtres |
| `display.sort_windows_by_stacking(liste)` | Trie par empilement | Ordre visuel |
| `display.get_current_time()` | Temps courant | Argument de temps |
| Signaux `'window-created'`, `'notify::focus-window'`, `'restacked'`, `'grab-op-begin'`, `'grab-op-end'`, `'in-fullscreen-changed'`, `'workareas-changed'`, `'window-entered-monitor'`, `'window-left-monitor'`, `'overlay-key'`, `'showing-desktop-changed'` | Événements d'affichage | Réagir à une nouvelle fenêtre, au déplacement à la souris |
| `Meta.GrabOp` | Type de manipulation (déplacement, redimensionnement) | Détecter un drag de fenêtre |
| `Mtk.Rectangle` (`Meta.Rectangle` avant **[46]**) | Rectangle | Géométries (`import Mtk from 'gi://Mtk'`) |
| `Meta.Backend`, `Meta.MonitorManager`, `Meta.CursorTracker` | Écrans, curseur | Position/visibilité du curseur |
| `Meta.IdleMonitor.get_core()` | Inactivité de l'utilisateur | `add_idle_watch(ms, cb)` : économiseur, pause |
| `Meta.SoundPlayer` | Sons d'événement | `play_from_theme(nom, desc, annulateur)` |
| `Meta.BackgroundGroup`, `Meta.Background`, `Meta.BackgroundActor` | Fond d'écran | Fond personnalisé |
| `Meta.WindowType` / `Meta.MotionDirection` / `Meta.Side` / `Meta.Direction` | Énumérations | Filtrer, naviguer |
| `Meta.TabList.NORMAL/DOCKS/GROUP` | Types de listes Alt+Tab | Filtrage |

### 17.3 `Shell`

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `Shell.AppSystem.get_default()` | Système d'applications | Lister/chercher |
| `appSystem.get_running()` | Applications en cours | Barre des tâches |
| `appSystem.lookup_app('id.desktop')` | Application par identifiant | Lancer/inspecter |
| `appSystem.get_installed()` | Toutes les applications | Lanceur |
| `app.get_name()`, `get_id()`, `get_icon()`, `create_icon_texture(taille)`, `get_app_info()` | Métadonnées | Affichage |
| `app.activate()` / `open_new_window(workspace)` | Lance/focalise | Démarrer une application |
| `app.get_windows()` / `get_n_windows()` / `state` | Fenêtres et état (`Shell.AppState.RUNNING/STARTING/STOPPED`) | Compteurs |
| `Shell.WindowTracker.get_default()` | Lien fenêtre ↔ application | Voir §11 |
| `Shell.ActionMode` | Modes d'action | Raccourcis |
| `Shell.Screenshot` | Capture d'écran | Outils de capture |
| `Shell.Blur…Effect`, `Shell.GLSLEffect` | Effets GPU, shaders | Effets visuels avancés |
| `Shell.Global.get()` | Objet `global` | Identique |
| `Shell.PolkitAgent`, `Shell.NetworkAgent`, `Shell.KeyringPrompt` | Agents d'authentification | Rare |
| `Shell.Stack`, `Shell.GenericContainer` | Conteneurs spéciaux | Rare |
| `Shell.PerfLog` | Journal de performance | Mesures |
| `Shell.util_*` (`util_get_week_start`, `util_format_date`, `util_regex_escape`…) | Utilitaires | Dates, expressions |
| `Shell.get_file_contents_utf8_sync(chemin)` | Lecture synchrone d'un fichier | À éviter (bloquant) |
| `Shell.MountOperation`, `Shell.EmbeddedWindow` | Montage, fenêtres intégrées | Rare |

---

## 18. GObject, signaux, classes

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `GObject.registerClass({...}, class X extends Y {})` | Déclare une classe GObject | Obligatoire pour les sous-classes d'acteurs/boutons |
| `_init(...)` + `super._init(...)` | Constructeur d'une classe GObject (pas `constructor`) | Initialiser l'objet |
| `GTypeName` | Nom du type GObject (unique) | Éviter les collisions entre extensions |
| `Properties: {nom: GObject.ParamSpec.string/int/boolean/double/object(...)}` | Propriétés déclarées | Propriété liable/notifiable |
| `Signals: {nom: {param_types: [...], return_type?}}` | Signaux déclarés | Événements personnalisés |
| `Template`, `InternalChildren`, `Children`, `CssName` | Gtk.Builder / sélecteur CSS (préférences) | Widgets de `prefs.js` |
| `obj.connect('sig', cb)` → id | Connecte un signal | Écouter |
| `obj.disconnect(id)` | Déconnecte | `disable()` |
| `obj.connectObject('sig', cb, propriétaire)` / `disconnectObject(propriétaire)` | Connexion groupée par propriétaire (Shell) | Nettoyage en une ligne |
| `obj.connect_after(...)` | Après les gestionnaires par défaut | Cas avancés |
| `obj.emit('sig', ...)` | Émet un signal | Événements personnalisés |
| `obj.notify('prop')` | Notifie un changement de propriété | Liaisons |
| `'notify::prop'` | Signal de changement de propriété | Réagir à `checked`, `visible`… |
| `obj.bind_property(src, cible, prop, drapeaux)` | Lie deux propriétés | Synchro automatique |
| `GObject.BindingFlags.DEFAULT/BIDIRECTIONAL/SYNC_CREATE/INVERT_BOOLEAN` | Options | Sens et synchro |
| `GObject.SignalFlags`, `GObject.TYPE_*` | Constantes de type | Signaux typés |
| `EventEmitter` (`misc/signals.js`) | Émetteur de signaux pour objets JS purs | Événements internes **[45+]** |
| `Signals.addSignalMethods(proto)` | Ancien mécanisme | Remplacé par `EventEmitter` |
| `Params.parse(options, défauts)` (`misc/params.js`) | Fusionne options/valeurs par défaut | Constructeurs |

## 19. GLib, Gio : temps, fichiers, processus, réseau, D-Bus

### 19.1 Temps

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `GLib.timeout_add(priorité, ms, fn)` | Minuteur répétitif en ms | Rafraîchir un indicateur |
| `GLib.timeout_add_seconds(priorité, s, fn)` | Idem en secondes, plus économe | Horloge, météo |
| `GLib.idle_add(priorité, fn)` | Exécute à l'inactivité | Reporter un travail |
| `GLib.PRIORITY_DEFAULT`, `PRIORITY_DEFAULT_IDLE`, `PRIORITY_LOW` | Priorités | Ordonnancement |
| `GLib.SOURCE_CONTINUE` / `GLib.SOURCE_REMOVE` | Valeur de retour : répéter / arrêter | Minuteur unique ou périodique |
| `GLib.Source.remove(id)` | Supprime la source | **Obligatoire** en `disable()` |
| `GLib.DateTime.new_now_local()` | Date/heure | Horloge, formatage `format('%H:%M')` |
| `GLib.get_monotonic_time()` | Horloge monotone (µs) | Mesures |
| `Mainloop.timeout_add` | Ancienne API | Remplacer par GLib |
| `Promise` / `async` / `await` | Asynchrone JS | Wrappers `_async` de Gio |
| `GLib.MainLoop` | Boucle principale | Inutile dans le Shell |

### 19.2 Fichiers, chemins

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `Gio.File.new_for_path(chemin)` / `new_for_uri(uri)` | Objet fichier | Lecture/écriture |
| `file.load_contents_async(...)` / `load_contents_finish` | Lecture asynchrone | Charger un JSON |
| `file.replace_contents_async(...)` | Écriture asynchrone | Sauvegarder |
| `file.query_exists(null)` | Existence | Tester |
| `file.enumerate_children_async(...)` | Liste d'un dossier | Parcours |
| `file.monitor_file(flags, null)` / `monitor_directory` | Surveillance (`'changed'`) | Recharger sur changement |
| `file.get_child(nom)` / `get_parent()` / `get_path()` | Navigation | Chemins |
| `GLib.build_filenamev([...])` | Compose un chemin | Portabilité |
| `GLib.get_user_config_dir()`, `get_user_cache_dir()`, `get_user_data_dir()`, `get_home_dir()` | Dossiers XDG | Données de l'extension |
| `GLib.mkdir_with_parents(chemin, 0o755)` | Crée un dossier | Cache |
| `Gio.FileIcon({file})`, `Gio.ThemedIcon({name})`, `Gio.icon_new_for_string(s)` | Icônes | `gicon` |
| `Gio.AppInfo.get_all()` / `Gio.DesktopAppInfo.new('x.desktop')` | Applications installées | Lanceur |
| `Gio.AppInfo.launch_default_for_uri(uri, ctx)` | Ouvre un lien/fichier | Ouvrir une URL |
| `Gio.FileMonitorEvent` | Types de changements | Filtrer |

### 19.3 Processus

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `Gio.Subprocess.new([...], drapeaux)` | Lance un processus | Outil externe |
| `proc.communicate_utf8_async(...)` | Lit sortie/erreur | Résultat de commande |
| `proc.wait_check_async(...)` | Attend la fin | Succès/échec |
| `proc.force_exit()` | Tue le processus | `disable()` |
| `Gio.SubprocessFlags.STDOUT_PIPE/STDERR_PIPE` | Redirections | Capture |
| `Gio.Cancellable` | Annulation | Interrompre une opération en `disable()` |
| `Util.spawn([...])`, `spawnCommandLine`, `trySpawnCommandLine`, `spawnApp` (`misc/util.js`) | Aides du Shell | Lancer une commande |
| `GLib.spawn_command_line_async(cmd)` | Lance sans attendre | Rapide mais sans contrôle |
| `GLib.shell_quote`, `GLib.shell_parse_argv` | Échappement | Sécurité des arguments |

### 19.4 Réseau

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `import Soup from 'gi://Soup?version=3.0'` | HTTP (libsoup 3) | Appels d'API |
| `new Soup.Session()` | Session HTTP | Créer une fois, détruire/abort en `disable()` |
| `Soup.Message.new('GET', url)` | Requête | Météo, cours |
| `session.send_and_read_async(msg, priorité, annulateur)` | Envoi asynchrone | Récupération de données |
| `msg.get_status()` / `msg.get_response_headers()` | Statut/entêtes | Gestion d'erreurs |
| `session.abort()` | Annule tout | `disable()` |
| `Gio.NetworkMonitor.get_default()` | État réseau (`network-available`, `connectivity`) | Ne pas requêter hors ligne |
| `Json` / `JSON.parse` | Lecture JSON | Réponses d'API |
| `TextDecoder` | Décode `Uint8Array` en texte | Contenu binaire → texte |

### 19.5 D-Bus

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `Gio.DBus.session` / `Gio.DBus.system` | Bus de session / système | Choix du bus |
| `Gio.DBusProxy.makeProxyWrapper(xml)` | Fabrique de proxy JS à partir d'un XML d'interface | Appeler un service |
| `new Proxy(bus, nom, chemin, cb)` / `Proxy.newAsync(...)` | Instancie un proxy | Connexion |
| `proxy.MéthodeRemote(args, cb)` / `MéthodeAsync(args)` | Appel de méthode | Commander un service |
| `proxy.connectSignal('Signal', cb)` / `disconnectSignal(id)` | Signal D-Bus | Réagir à un événement |
| `proxy.connect('g-properties-changed', cb)` | Propriétés modifiées | Suivre un état |
| `Gio.DBusExportedObject.wrapJSObject(xml, objet)` + `export(bus, chemin)` / `unexport()` | Exporte un objet | Exposer une API de l'extension |
| `Gio.bus_own_name(...)` / `bus_unown_name(id)` | Réserve un nom de bus | Service unique |
| `Gio.bus_watch_name(...)` / `bus_unwatch_name(id)` | Surveille un service | Apparition/disparition |
| `loadInterfaceXML(nom)` (`misc/dbusUtils.js`) | Charge un XML d'interface du Shell | Proxy d'un service connu |
| `Gio.DBusCallFlags`, `GLib.Variant` / `unpack()` / `deepUnpack()` | Appels et valeurs | Paramètres/retours |
| Services : `org.freedesktop.login1` (verrouillage, veille), `org.freedesktop.UPower` (batterie), `org.freedesktop.NetworkManager`, `net.hadess.PowerProfiles`, `org.mpris.MediaPlayer2.*` (lecteurs), `org.freedesktop.Notifications`, `org.gnome.Mutter.DisplayConfig`, `org.gnome.SettingsDaemon.*`, `org.freedesktop.ColorManager`, `org.bluez`, `org.freedesktop.portal.Desktop` | Services courants | Médias, énergie, réseau |

---

## 20. GSettings (schémas XML et lecture/écriture)

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `schemas/org.gnome.shell.extensions.<nom>.gschema.xml` | Fichier de schéma | Nom conventionnel |
| `<schemalist>` | Racine | — |
| `<schema id="org.gnome.shell.extensions.nom" path="/org/gnome/shell/extensions/nom/">` | Identifiant et chemin (le préfixe est obligatoire pour EGO) | Déclarer le schéma |
| `<key name="x" type="b/i/u/x/t/d/s/as/ai/a{sv}/(ii)">` | Clé typée | Réglage |
| Types : `b` booléen, `i` entier, `u` entier non signé, `d` flottant, `s` chaîne, `as` liste de chaînes, `a{sv}` dictionnaire, `(ii)` couple | Types GVariant | Choisir le bon type |
| `<default>` | Valeur par défaut (chaîne entre guillemets, listes entre crochets) | Valeur initiale |
| `<summary>` / `<description>` | Texte d'aide | Documentation |
| `<range min= max=>` | Intervalle | Valider un nombre |
| `<choices><choice value=…/></choices>` | Valeurs autorisées (chaîne) | Liste fermée |
| `<enum id=…><value nick=… value=…/></enum>` + `enum="id"` | Énumération nommée | Choix à étiquettes |
| `<flags>` | Combinaison de bits nommés | Options multiples |
| `<child name= schema=>` | Sous-schéma | Hiérarchie |
| `glib-compile-schemas schemas/` | Compile en `gschemas.compiled` | Test local (EGO recompile) |
| `settings.get_boolean/get_int/get_double/get_string/get_strv/get_value('clé')` | Lecture | Lire un réglage |
| `settings.set_boolean/set_int/set_double/set_string/set_strv/set_value('clé', v)` | Écriture | Sauvegarder |
| `settings.get_enum` / `set_enum` / `get_flags` | Énumérations/drapeaux | Choix à étiquettes |
| `settings.connect('changed::clé', cb)` | Réagit au changement | Mise à jour en direct |
| `settings.bind('clé', objet, 'propriété', Gio.SettingsBindFlags.DEFAULT)` | Lie une clé à une propriété | Interrupteur ↔ réglage |
| `Gio.SettingsBindFlags.GET/SET/NO_SENSITIVITY/GET_NO_CHANGES/INVERT_BOOLEAN` | Options de liaison | Sens, inversion |
| `settings.reset('clé')` | Valeur par défaut | Bouton « Réinitialiser » |
| `settings.delay()` / `apply()` / `revert()` | Écritures différées | Appliquer par lot |
| `settings.sync()` | Vide les écritures en attente | Avant fermeture |
| `settings.list_keys()` | Liste des clés | Export/inspection |
| `settings.is_writable('clé')` | Modifiable (verrouillage système) | Griser l'option |
| `new Gio.Settings({schema_id: 'org.gnome.desktop.interface'})` | Réglages du système | Lire/modifier le bureau |
| Schémas système utiles : `org.gnome.desktop.interface` (`color-scheme`, `gtk-theme`, `icon-theme`, `clock-format`, `enable-animations`, `text-scaling-factor`, `enable-hot-corners`), `org.gnome.desktop.wm.preferences` (`button-layout`, `num-workspaces`, `focus-mode`), `org.gnome.mutter` (`dynamic-workspaces`, `edge-tiling`, `workspaces-only-on-primary`, `experimental-features`, `overlay-key`), `org.gnome.shell` (`favorite-apps`, `enabled-extensions`, `disabled-extensions`, `disable-user-extensions`), `org.gnome.desktop.background`, `org.gnome.desktop.screensaver`, `org.gnome.desktop.session` (`idle-delay`), `org.gnome.desktop.notifications` (`show-banners`), `org.gnome.settings-daemon.plugins.power`, `org.gnome.desktop.peripherals.touchpad/mouse/keyboard` | Réglages du bureau | Thème sombre automatique, boutons de fenêtre |
| `gsettings get/set/reset/monitor <schéma> <clé>` | Commande de test | Vérifier sans code |
| `dconf watch /` | Observe tous les changements | Trouver la clé d'un réglage |

---

## 21. Préférences (`prefs.js`, GTK4, libadwaita)

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `import Adw from 'gi://Adw'`, `import Gtk from 'gi://Gtk'`, `import Gio`, `import GObject` | Bibliothèques de préférences | Interface de réglages |
| `Adw.PreferencesPage({title, icon_name})` | Page | Onglet |
| `Adw.PreferencesGroup({title, description})` | Groupe | Section |
| `window.add(page)` / `page.add(groupe)` / `groupe.add(ligne)` | Assemblage | Construire |
| `Adw.ActionRow({title, subtitle})` | Ligne de base ; `add_suffix(w)`, `add_prefix(w)`, `activatable_widget` | Ligne avec widget |
| `Adw.SwitchRow` | Interrupteur | Booléen |
| `Adw.ComboRow` (+ `Gtk.StringList`) | Liste déroulante | Choix unique |
| `Adw.SpinRow` (+ `Gtk.Adjustment`) | Nombre | Entier/flottant borné |
| `Adw.EntryRow` / `Adw.PasswordEntryRow` | Texte / secret | Chaîne |
| `Adw.ExpanderRow` | Ligne dépliable | Options avancées |
| `Adw.ButtonRow` **[libadwaita 1.6+]** | Ligne bouton | Réinitialiser |
| `Adw.ToggleGroup` **[1.7+]** | Boutons à bascule exclusifs | Choix court |
| `Adw.AboutDialog` / `Adw.AboutWindow` | À propos | Version, licence, crédits |
| `Adw.ToastOverlay` + `Adw.Toast` | Message bref | Confirmation |
| `Adw.AlertDialog` **[1.5+]** | Dialogue de confirmation | Action destructrice |
| `Gtk.Switch`, `Gtk.Entry`, `Gtk.SpinButton`, `Gtk.Scale`, `Gtk.DropDown`, `Gtk.Button`, `Gtk.Label`, `Gtk.CheckButton`, `Gtk.ToggleButton` | Widgets GTK4 | Contrôles |
| `Gtk.ColorDialogButton`, `Gtk.FontDialogButton`, `Gtk.FileDialog` | Couleur, police, fichier | Choix d'un fichier/couleur |
| `Gtk.Builder` + fichiers `ui/*.ui` | Interface déclarative | Pages complexes |
| `Gtk.ShortcutController`, `Gtk.EventControllerKey` | Capture de touches | Éditeur de raccourci |
| `Gtk.accelerator_parse(texte)` / `accelerator_name(touche, masque)` / `accelerator_get_label` | Conversion d'accélérateurs | Saisie de raccourci |
| `settings.bind('clé', ligne, 'active', Gio.SettingsBindFlags.DEFAULT)` | Lie une clé au widget | Sans écrire de gestionnaires |
| `window.set_default_size(l, h)`, `window.set_search_enabled(true)` | Fenêtre | Présentation |
| `Gtk.CssProvider` + `Gtk.StyleContext.add_provider_for_display` | CSS GTK de la fenêtre de préférences | Style dédié aux préférences |
| Pas de `Main`, `St`, `Clutter` ici | Processus séparé | Communiquer via GSettings |
| Communication prefs → extension | Par clés GSettings (`changed::`) | Appliquer en direct |

## 22. Feuille de style `stylesheet.css`

| Code | Explication | Cas d'utilisation |
|---|---|---|
| `stylesheet.css` | Chargé à l'activation, déchargé à la désactivation | Style de l'extension |
| Sélecteurs `.classe`, `StLabel`, `.a .b`, `.a > .b`, `:hover`, `:active`, `:checked`, `:focus`, `:insensitive`, `:selected`, `:first-child`, `:last-child` | Sous-ensemble de CSS 2 | Cibler les widgets St |
| Préfixer vos classes (`.monext-…`) | Évite les conflits avec le Shell | Hygiène |
| `color`, `background-color`, `background-gradient-direction/start/end`, `border`, `border-radius`, `box-shadow`, `padding`, `margin`, `spacing`, `font-size`, `font-weight`, `width`, `height`, `min-width`, `max-width`, `text-align`, `icon-size`, `opacity` | Propriétés courantes | Mise en forme |
| `-st-icon-style: symbolic/regular`, `-st-shadow`, `-st-hpadding`, `-st-vpadding`, `-arrow-*` | Propriétés propres à St | Icônes, bulles |
| `transition-duration` | Transition de style | Survol doux |
| Classes natives : `panel-button`, `system-status-icon`, `popup-menu`, `popup-menu-item`, `popup-separator-menu-item`, `popup-sub-menu`, `quick-toggle`, `quick-slider`, `quick-settings`, `dash-item-container`, `overview-tile`, `message`, `notification-banner`, `modal-dialog`, `button`, `icon-button`, `candidate-*` | Éléments du thème | Les reprendre pour une intégration native |
| Variables CSS / accent **[47+]** | Couleur d'accentuation du système | S'aligner sur le thème (vérifier le nom des variables) |
| `St.ThemeContext...load_stylesheet(fichier)` / `unload_stylesheet(fichier)` | Chargement manuel | Plusieurs feuilles, thème dynamique |
| `widget.get_theme_node()` | Lire une valeur calculée | Tailles dépendantes du thème |
| Pas de `@import` de fichiers externes, pas de sélecteurs complexes (`~`, `+`, `:not()`) | Limites | Prévoir des classes dédiées |

## 23. Traductions (i18n)

| Code / Commande | Explication | Cas d'utilisation |
|---|---|---|
| `gettext-domain` (metadata) | Domaine | Souvent l'UUID |
| `import {Extension, gettext as _} from '.../extension.js'` | Fonction `_()` | Marquer les textes |
| `ngettext`, `pgettext` | Pluriel, contexte | Grammaire, homonymes |
| `xgettext --from-code=UTF-8 --output=po/<domaine>.pot *.js` | Extrait les textes | Modèle `.pot` |
| `msginit`, `msgmerge`, `msgfmt` | Crée, met à jour, compile les `.po` | Chaîne de traduction |
| `gnome-extensions pack --podir=po` | Compile et inclut les traductions | Archive prête |
| `locale/<lang>/LC_MESSAGES/<domaine>.mo` | Emplacement des `.mo` | Chargement par défaut |
| Langue en dur interdite | Tout texte visible passe par `_()` | Cas multilingue (ex. fr/en) |

## 24. Outils en ligne de commande et débogage

### 24.1 `gnome-extensions`

| Commande | Explication | Cas d'utilisation |
|---|---|---|
| `gnome-extensions create` | Crée un squelette (`--interactive`, `--uuid`, `--name`, `--description`, `--template`) | Démarrer |
| `gnome-extensions pack [dossier]` | Crée le zip (`--extra-source`, `--schema`, `--gettext-domain`, `--podir`, `--force`, `--out-dir`) | Publication sur EGO |
| `gnome-extensions install fichier.zip` (`--force`) | Installe | Test local |
| `gnome-extensions enable/disable <uuid>` | Active/désactive | Cycle de test |
| `gnome-extensions reset <uuid>` | Retour à l'état par défaut | Dépannage |
| `gnome-extensions uninstall <uuid>` | Désinstalle | Nettoyage |
| `gnome-extensions list` (`--enabled`, `--disabled`, `--user`, `--system`, `--active`, `--details`) | Liste | Inventaire |
| `gnome-extensions info <uuid>` | État et erreurs | Diagnostic |
| `gnome-extensions show <uuid>` | Détails | Idem |
| `gnome-extensions prefs <uuid>` | Ouvre les préférences | Test de `prefs.js` |
| `gnome-extensions-app` | Application graphique | Gestion utilisateur |

### 24.2 Débogage

| Outil | Explication | Cas d'utilisation |
|---|---|---|
| `journalctl -f -o cat /usr/bin/gnome-shell` | Journal en direct du Shell | Erreurs JS |
| `journalctl -f -o cat /usr/bin/gjs` | Journal du processus de préférences | Erreurs de `prefs.js` |
| `console.log`, `console.warn`, `console.error`, `console.debug`, `console.trace` | Journalisation moderne **[45+]** | Messages courants |
| `log()`, `logError(e, 'message')`, `print()` | Anciennes API | Compatibilité |
| `this.getLogger()` | Logger de l'extension | Préfixe automatique |
| Looking Glass (`Alt+F2`, `lg`) | Console interactive : onglets Evaluator, Windows, Extensions, Actors, Inspector | Inspecter acteurs et erreurs |
| `dbus-run-session -- gnome-shell --devkit` **[49+]** | Shell imbriqué de test | Tester sans quitter la session |
| `dbus-run-session -- gnome-shell --nested --wayland` **[≤48]** | Ancienne forme | Idem |
| Déconnexion/reconnexion | Nécessaire sous Wayland pour recharger le code | Test sur session réelle |
| `Alt+F2` puis `r` | Redémarre le Shell **(X11 uniquement, en voie de disparition)** | Ancien flux |
| `gnome-shell --version` | Version du Shell | Compléter `shell-version` |
| `GJS_DEBUG_TOPICS`, `G_MESSAGES_DEBUG=all` | Variables de journalisation | Diagnostic fin |
| `gsettings get org.gnome.shell enabled-extensions` | Extensions activées | Vérifier l'état |
| `ShellExtension` états (`ExtensionState.ACTIVE/ERROR/OUT_OF_DATE/DISABLED/INITIALIZED/DOWNLOADING`) | États exposés | Lecture via `gnome-extensions info` |

## 25. Règles de revue extensions.gnome.org (EGO)

| Règle | Explication | Cas d'utilisation |
|---|---|---|
| Pas de code minifié ni obscurci | Le code doit être lisible | Condition de revue |
| Pas de binaires/fichiers inutiles | Zip propre | Taille et sécurité |
| Pas de création d'objets avant `enable()` | Voir §5 | Respect du cycle de vie |
| Tout nettoyer en `disable()` | Signaux, sources, acteurs, objets D-Bus, sessions réseau | Refus fréquent si oublié |
| Pas de `Gtk`/`Adw` dans `extension.js`, pas de `St`/`Clutter`/`Meta`/`Shell` dans `prefs.js` | Séparation | Évite les crashs |
| Sous-processus justifiés, arguments sûrs, pas de scripts externes obscurs | Sécurité | `Gio.Subprocess` plutôt que shell |
| Pas de télémétrie ni réseau non déclarés | Vie privée | Décrire dans la description |
| Licence compatible GPL-2.0-or-later (usage du code du Shell) | Légal | Fichier `LICENSE` |
| `session-modes` limité à ce qui est nécessaire | `unlock-dialog` à justifier | Éviter le contournement du verrouillage |
| Journalisation raisonnable | Pas de bruit constant | Pas de `console.log` en boucle |
| Pas de code généré en vrac non compris | Le code doit être maintenable par l'auteur | Relecture humaine |
| Schéma préfixé `org.gnome.shell.extensions.` | Convention | Compilation par EGO |
| `shell-version` testé réellement | Pas de versions « au cas où » | Refus si non testé |

## 26. Migration entre versions

| Changement | Avant → Après | Cas d'utilisation |
|---|---|---|
| Modules **[45]** | `imports.*` + `init()` → ESM + classe `Extension` | Réécriture des imports |
| `ExtensionUtils.getCurrentExtension()` **[45]** | Supprimé → `this` dans la classe | `this.path`, `this.getSettings()` |
| Translations **[45]** | `ExtensionUtils.initTranslations` → `this.initTranslations` / `gettext` importé | i18n |
| `Meta.later_add` **[46]** | → `global.compositor.get_laters().add()` | Tâches avant redessin |
| `Meta.Rectangle` **[46]** | → `Mtk.Rectangle` | Géométries |
| `MessageTray.Source/Notification` **[46]** | Constructeurs positionnels → par objet | Notifications |
| `Clutter.Color` **[47]** | → `Cogl.Color` | Couleurs |
| Gestes Clutter **[47]** | `ClickAction`/`GestureAction` → `ClickGesture`/`PanGesture` (à vérifier) | Gestes |
| Aggregate menu **[43]** | Supprimé → Quick Settings **[43/44]** | Indicateurs système |
| Mode imbriqué **[49]** | `--nested` → `--devkit` | Test |
| GNOME 50+ | Vérifier gjs.guide/extensions/upgrading | X11, API retirées |
| Règle générale | Lire le guide de portage de chaque version, tester dans `--devkit`, mettre à jour `shell-version` | Avant chaque sortie |

---

## 27. Recettes : « je veux… → j'utilise… »

| Je veux… | J'utilise (concepts du dictionnaire) |
|---|---|
| Ajouter une icône cliquable dans la barre | `PanelMenu.Button` + `St.Icon` + `Main.panel.addToStatusArea` (§7) |
| Afficher du texte vivant dans la barre | `St.Label` + `GLib.timeout_add_seconds` + `Source.remove` (§7, §19.1) |
| Ajouter un interrupteur dans le menu système | `QuickToggle`/`QuickMenuToggle` + `SystemIndicator` + `addExternalIndicator` (§8) |
| Ajouter un curseur (volume, luminosité) | `QuickSlider` (§8) |
| Masquer un élément natif (Activités, horloge, dash) | `statusArea[...]`/`Main.overview.dash` + `hide()`, restaurer en `disable()` (§7, §10) |
| Déplacer l'horloge | `statusArea.dateMenu` + retrait/insertion dans une boîte (§7) |
| Changer le comportement d'une méthode du Shell | `InjectionManager.overrideMethod` (§3) |
| Réagir à une nouvelle fenêtre | `global.display` signal `'window-created'` (§17.2) |
| Placer/tuiler des fenêtres | `move_resize_frame`, `getWorkAreaForMonitor` (§11, §13) |
| Suivre les changements d'espace de travail | `workspace_manager` signaux (§11.2) |
| Raccourci clavier global | Clé `as` + `Main.wm.addKeybinding` (§12, §20) |
| Notification avec bouton | `Source` + `Notification` + `addAction` (§9) |
| Résultats dans la recherche de l'Overview | Fournisseur de recherche + `addProvider` (§10) |
| Dock/barre latérale | `addChrome` avec `affectsStruts` (§13) |
| Overlay plein écran/popup | `Main.uiGroup` + `St.Widget` + `pushModal` (§6, §14) |
| Fenêtre de confirmation | `ModalDialog.ModalDialog` (§14) |
| Animation d'apparition | `actor.ease({...})` (§15.3) |
| Flou/transparence | `Shell.BlurEffect`, `opacity` (§15.1) |
| Suivre un lecteur multimédia | D-Bus MPRIS + `makeProxyWrapper` (§19.5) |
| Suivre la batterie/l'énergie | D-Bus UPower / PowerProfiles (§19.5) |
| Appeler une API web | `Soup.Session` + `send_and_read_async` + `Gio.NetworkMonitor` (§19.4) |
| Lire/écrire un fichier | `Gio.File` asynchrone, `GLib.get_user_cache_dir` (§19.2) |
| Lancer une commande système | `Gio.Subprocess` + `Cancellable` (§19.3) |
| Basculer le thème sombre | `org.gnome.desktop.interface` `color-scheme` (§20) |
| Réglages persistants | Schéma XML + `getSettings()` + `bind` (§20) |
| Fenêtre de préférences | `prefs.js` + `Adw.PreferencesPage` + `bind` (§21) |
| Interface multilingue | `gettext`, `.po`, `pack --podir` (§23) |
| Détecter l'inactivité | `Meta.IdleMonitor.add_idle_watch` (§17.2) |
| Agir à l'écran de verrouillage | `session-modes: unlock-dialog` + `Main.sessionMode.isLocked` (§2, §6) |
| Gérer plusieurs écrans | `layoutManager.monitors` + `'monitors-changed'` (§13) |
| Copier du texte | `St.Clipboard` (§16.1) |
| Publier | `gnome-extensions pack` + règles EGO (§24, §25) |

---

## 28. Liste des modules `ui/`, `misc/`, `status/`

`resource:///org/gnome/shell/ui/<fichier>.js`

| Module | Rôle | Cas d'utilisation |
|---|---|---|
| `main` | Objet `Main`, démarrage | Point d'accès général |
| `panel`, `panelMenu` | Barre et boutons | Indicateurs |
| `popupMenu` | Menus | Entrées de menu |
| `quickSettings` | Réglages rapides | Tuiles |
| `messageTray`, `notificationDaemon` | Notifications | Sources, bannières |
| `calendar`, `dateMenu` | Calendrier, horloge | Agenda |
| `overview`, `overviewControls` | Vue d'ensemble | Organisation |
| `dash` | Dock de l'Overview | Favoris |
| `appDisplay`, `iconGrid`, `appFavorites` | Grille d'applications | Lanceur |
| `workspace`, `workspacesView`, `workspaceThumbnail`, `workspaceAnimation` | Espaces de travail | Vignettes, transitions |
| `windowManager`, `windowPreview`, `windowMenu` | Fenêtres | Animations, menus |
| `altTab`, `switcherPopup`, `ctrlAltTab` | Sélecteurs | Alt+Tab |
| `search`, `searchController`, `remoteSearch` | Recherche | Fournisseurs |
| `layout` | Mise en page, coins actifs | Chrome |
| `modalDialog`, `dialog`, `lightbox`, `closeDialog`, `endSessionDialog` | Dialogues | Confirmations |
| `slider`, `checkBox`, `barLevel`, `boxpointer`, `animation`, `grabHelper`, `swipeTracker`, `userWidget`, `shellEntry`, `environment` | Composants | Widgets de base |
| `background` | Fond d'écran | Fonds |
| `lookingGlass` | Débogage | Console |
| `osdWindow`, `osdMonitorLabeler` | Affichages à l'écran | Volume |
| `screenShield`, `unlockDialogManager`, `loginDialog` | Verrouillage, connexion | Écran de verrouillage |
| `screenshot`, `screencast` | Captures | Outils d'écran |
| `keyboard`, `status/keyboard` | Clavier | Disposition |
| `magnifier`, `status/accessibility` | Accessibilité | Loupe |
| `mpris` / `status/…` | Médias | Lecteurs |
| `sessionMode`, `shellDBus`, `extensionDownloader`, `scripting`, `welcomeDialog`, `xdndHandler`, `padOsd`, `inhibitShortcutsDialog`, `kbdA11yDialog`, `pointerA11yTimeout`, `focusCaretTracker`, `components/*` | Services internes | Rare |
| `status/system`, `network`, `bluetooth`, `brightness`, `nightLight`, `darkMode`, `powerProfiles`, `rfkill`, `volume`, `location`, `thunderbolt`, `remoteAccess`, `autoRotate`, `unsafeMode`, `backgroundApps` | Tuiles et indicateurs système | Accès/masquage de tuiles natives |

`resource:///org/gnome/shell/misc/<fichier>.js`

| Module | Rôle | Cas d'utilisation |
|---|---|---|
| `util` | `spawn`, `spawnCommandLine`, `trySpawnCommandLine`, `spawnApp`, `lerp`, `formatTime`, `formatTimeSpan`, `ensureActorVisibleInScrollView` | Aides courantes |
| `config` | `PACKAGE_VERSION`, `PACKAGE_NAME`, `LIBMUTTER_API_VERSION`… | Test de version à l'exécution |
| `params` | `parse` | Options par défaut |
| `signals` | `EventEmitter` | Événements internes |
| `fileUtils` | Fichiers (`collectFromDatadirs`, `recursivelyDeleteDir`…) | Données |
| `dbusUtils` | `loadInterfaceXML` | Proxies D-Bus |
| `animationUtils` | Aides d'animation (`adjustAnimationTime`) | Durées respectant les réglages |
| `history`, `jsParse`, `objectManager`, `loginManager`, `systemActions`, `keyboardManager`, `ibusManager`, `smartcardManager`, `weather`, `gnomeSession`, `permissionStore`, `introspect` | Services et utilitaires | Verrouiller, éteindre, météo, entrée |

---

*Fin du dictionnaire. Les éléments marqués **[vN+]**, ainsi que tout nom privé (préfixé `_`), sont à revérifier sur la version de GNOME Shell visée (gjs.guide, dossier `js/` du Shell, Looking Glass).*
