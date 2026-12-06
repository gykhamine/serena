# @NAME@

Plugin de base pour **Gykhamine Studio**, créé par l'assistant « Nouveau plugin ». C'est un **simulateur de conduite prêt à
exécuter** : une voiture pilotable au clavier sur trois circuits, avec chronométrage, pilote automatique, télémétrie CSV et
système d'addons. Il sert de **modèle commenté** : tout ce qu'un plugin peut faire y est déjà branché, il ne reste qu'à
remplacer ou compléter.

> Principe : le code primaire de Gykhamine Studio n'est plus modifié pour ajouter une fonctionnalité. On écrit un plugin.

> **Écrire l'interface ?** Ouvrir **`GTK.md`** : tableau de correspondance de tous les éléments GTK 4 / Libadwaita / GtkSource / WebKit (créer, manipuler, styliser, lire les événements, contrôler) + recettes prêtes à copier.

## 1. Démarrage rapide

1. **Lancer** : bouton « Lancer » de l'assistant (depuis le dossier du projet, sans rien installer), ou après installation le
   bouton du plugin dans le Panneau de contrôle › Plugins. La fenêtre s'ouvre maximisée.
2. **Conduire** : ↑/W/Z accélère, ↓/S freine, ←/Q/A et →/D tournent, Espace freine, **T** active le pilote automatique
   (n'importe quelle touche de conduite reprend le contrôle), **P** pause, **R** départ, **C** caméra, **E** export CSV,
   **F1** cette documentation, **F11** plein écran, **Échap** ferme.
3. **Modifier** : éditez les fichiers dans l'éditeur ; le plugin est rechargé à chaque ouverture (pas de redémarrage).
4. **Empaqueter / installer** : assistant « Nouveau plugin » (boutons Empaqueter, Installer) ou `python3 pack.py`.

## 2. Structure

```
@ID@/
├── plugin.json            manifeste : nom, point d'entrée, version, langues
├── plugin.py              point d'entrée (contrat du chargeur) — un simple branchement
├── pack.py                empaquette le dossier en .zip installable
├── README.md / README.en.md   cette documentation (FR / EN)
├── GTK.md / GTK.en.md         dictionnaire GTK complet : élément -> code (widgets, événements, style, WebKit…)
├── content/               contenu piloté par les données
│   ├── vehicles.json      véhicules (masse, puissance, adhérence, couleur…)
│   └── tracks.json        circuits (points de contrôle, largeur, nombre de tours)
├── i18n/fr.json, en.json  tous les textes visibles
├── @PKG@/                 bibliothèque du plugin (nom unique)
│   ├── physics.py         modèle de véhicule (pur Python)
│   ├── track.py           circuit lissé, position sur la piste (pur Python)
│   ├── simulation.py      véhicule + circuit + chronométrage + événements (pur Python)
│   ├── autopilot.py       pilote automatique : modèle de contrôleur à copier (pur Python)
│   ├── telemetry.py       enregistrement 10 Hz, export CSV (pur Python)
│   ├── hooks.py           événements (abonnements) (pur Python)
│   ├── api.py             API d'extension offerte aux addons (pur Python)
│   ├── content.py         lecture de content/*.json (pur Python)
│   ├── i18n.py, settings.py, host.py   traduction, réglages, pont vers l'application
│   ├── view.py            dessin cairo (GTK)
│   ├── window.py          fenêtre, barre d'outils, clavier, boucle (GTK)
│   └── addons/            une fonctionnalité = un fichier .py (voir §6)
└── tests/test_core.py     tests sans interface
```

La frontière « pur Python / GTK » est voulue : la logique se teste sans écran, et on remplace le simulateur de conduite par
**n'importe quel autre sujet** (pilotage de drone, tableau de bord, jeu, outil de données…) en gardant `plugin.json`,
`plugin.py`, `host.py`, `i18n.py`, `settings.py`, `hooks.py`, `api.py` et en réécrivant physique, simulation, vue et fenêtre.

## 3. Le contrat d'un plugin

**Dossier = plugin.** Un plugin est un dossier contenant `plugin.json` dans le dossier des plugins (réglage
« plugins_dir », sinon `<dossier de travail>/plugins/`). Les anciens plugins d'un seul fichier `.py` restent valables.

`plugin.json`

| champ | rôle |
|---|---|
| `name` | libellé du bouton dans le Panneau de contrôle (si `PLUGIN_NAME` n'est pas défini) |
| `main` | point d'entrée (défaut : `plugin.py`, puis `main.py`) |
| `id`, `version`, `api_version`, `description`, `languages` | informatifs |

`plugin.py` doit rendre importable une classe qui hérite de `Gtk.Window` (la première trouvée, ou celle de `PLUGIN_DIALOG`) :

```python
class MaFenetre(Gtk.Window):
    def __init__(self, parent=None, log_callback=None, on_open_in_editor=None): ...

PLUGIN_NAME = "Mon outil"        # facultatif : libellé du bouton
PLUGIN_DIALOG = MaFenetre        # facultatif : classe à instancier
```

Le chargeur essaie ensuite `Classe(parent)` puis `Classe()` si la signature diffère. Points à connaître :

- le dossier du plugin est ajouté à `sys.path` : les imports sont **absolus** (`from @PKG@.physics import …`). Donnez à votre
  bibliothèque un nom **unique** (comme `@PKG@`) : deux plugins ne doivent pas partager un nom de module ;
- ses modules sont oubliés à chaque chargement : modifier un fichier suffit, sans redémarrer ;
- `plugin.py` est chargé « dans » le paquet de l'application : `from ..i18n import current_language` y fonctionne (c'est ainsi que
  le plugin suit la langue de l'application) ; ailleurs, utilisez les imports absolus ;
- une erreur d'import n'arrête pas l'application : le bouton apparaît désactivé avec le message d'erreur en infobulle.

## 4. Dialoguer avec l'application (en processus)

Le constructeur reçoit trois choses, toutes enveloppées par `@PKG@/host.py` (classe `Host`, jamais d'exception hors application) :

| reçu | rôle | via `Host` |
|---|---|---|
| `parent` | fenêtre principale (`Gtk.Window`) ; `parent.get_application()` = l'application | `host.app`, `host.connected` |
| `log_callback(msg)` | écrit dans le terminal intégré | `host.log(msg)` |
| `on_open_in_editor(chemin)` | ouvre un fichier dans l'éditeur de blocs | `host.open_in_editor(chemin)` |

Également utiles (attributs internes de l'application, stables de fait) : `app.config` (réglages, dict), `app.project_root`
(projet ouvert), `app._show_toast(msg)` (notification) → `host.config(clé)`, `host.project_root()`, `host.toast(msg)`.
`host.exports_dir()` donne où écrire vos fichiers (`<projet ouvert>/exports`, sinon `data/exports` du plugin).
`host.window_controls(fenêtre, titre)` applique la règle « pas d'en-tête système sur les dialogues ».

## 5. API HTTP locale (depuis n'importe quel programme)

Gykhamine Studio expose une API REST locale : `http://127.0.0.1:47421/api/v1`.

- **Activer** : réglage `plugin_api_enabled` (désactivée par défaut) ; mode d'exposition `plugin_api_mode` (local par défaut).
- **Jeton** : si `plugin_api_token` est renseigné, ajoutez l'en-tête `X-GY-Plugin-Token: <jeton>`.
- **Réponse** : `{"ok": true, "data": …}` ou `{"ok": false, "error": "…"}`.
- **Client prêt à l'emploi** : `host.api()` renvoie un `ApiClient` (stdlib seule).

```python
api = host.api()
if api.ping():
    api.post("/ui/toast", {"msg": "Bonjour depuis le plugin"})
    api.post("/editor/open", {"path": "/chemin/fichier.py"})
    projet = api.get("/project")["data"]
    api.post("/ai/prompt", {"prompt": "Explique ce fichier"})
```

La liste complète des routes (générée depuis le serveur à la création de ce plugin) est en **annexe A**. Un plugin ouvert
est aussi pilotable de l'extérieur : `GET /windows` liste les fenêtres, `POST /windows/call {id, method, args}` appelle une
méthode de votre fenêtre (par exemple `_reset`, `_pause`) et `POST /control/plugins/call` cible le plugin ouvert par son nom.

## 6. Ajouter des fonctionnalités au plugin de base

### 6.1 Par les données (aucun code)

- Un véhicule : ajoutez un objet à `content/vehicles.json` (`id`, `name` ou `name_key`, `mass`, `engine_force`,
  `brake_force`, `drag`, `rolling`, `wheelbase`, `max_steer`, `grip`, `length`, `width`, `color`).
- Un circuit : ajoutez un objet à `content/tracks.json` (`id`, `name`/`name_key`, `points` = boucle fermée de `[x, y]` en
  mètres, `width`, `laps`). La courbe est lissée automatiquement.

### 6.2 Par un addon (un fichier = une fonctionnalité)

Créez `@PKG@/addons/mon_addon.py` avec une fonction `register(api)` ; il est chargé au prochain lancement
(l'exemple `exemple_chrono.py` est à copier ; le supprimer le désactive). Un addon cassé est ignoré et signalé dans le journal.

| méthode de `api` | effet |
|---|---|
| `api.on(événement, fn)` | s'abonner à un événement (tableau ci-dessous) |
| `api.add_toolbar_button(id, clé_libellé, fn, icône)` | bouton dans la barre d'outils |
| `api.add_hud_item(id, fn)` | ligne dans le tableau de bord ; `fn()` renvoie le texte |
| `api.bind_key("h", fn, clé_libellé)` | touche clavier |
| `api.add_overlay(fn)` | dessin par-dessus la vue : `fn(cr, view)` (cairo, pixels écran) |
| `api.register_vehicle(dict)` / `api.register_track(dict)` | contenu ajouté à la volée |
| `api.t(clé, *args)` | traduction avec les catalogues du plugin |
| `api.sim`, `api.host`, `api.settings`, `api.hooks` | simulation courante, pont application, réglages, bus d'événements |

Événements (`hooks.EVENTS`) : `reset()` · `step(sim, dt)` · `checkpoint(sim, numéro)` · `lap(sim, numéro, temps, record)` ·
`offtrack(sim, dehors)` · `finish(sim, temps_total)` · `autopilot(actif)` · `vehicle_changed(spec)` · `track_changed(spec)`.
Une erreur dans un abonné est isolée (consultez `api.hooks.erreurs`).

### 6.3 Écrire son propre pilote

`autopilot.py` est un contrôleur complet en 25 lignes : une classe avec `controls() -> Controls(throttle, brake, steer)`
appelée à chaque pas. Copiez-la, changez la stratégie, branchez-la dans `window.py` (`self.pilote`).

### 6.4 Remplacer le sujet

Gardez la « plomberie » (manifeste, entrée, pont, i18n, réglages, événements, addons, tests) et réécrivez `physics.py`,
`simulation.py`, `view.py`, `window.py` pour votre propre domaine. Le contrat du §3 est la seule exigence de l'application.

## 7. Internationalisation (i18n)

Aucun texte visible ne vit dans le code : `i18n/<langue>.json` associe des clés à des textes (`{0}`, `{1}` = arguments de
`t(clé, *args)`). Repli : langue de l'application → anglais → français → la clé. **Ajouter une langue** : copier `fr.json`
en `<code>.json` et traduire les valeurs. Les noms des véhicules/circuits passent par `name_key`. Le test
`tests/test_core.py` vérifie que tous les catalogues ont les mêmes clés et que toute clé utilisée existe.

## 8. Tests

```
cd @ID@ && python3 -m unittest discover tests
```

Ils couvrent physique, circuits, boucle complète d'un tour par le pilote automatique, événements, addons, CSV et i18n, sans GTK.

## 9. Empaqueter, installer, lancer

- **Assistant « Nouveau plugin »** (menu des projets, avec le projet du plugin ouvert) : *Lancer* (depuis le dossier du projet),
  *Empaqueter* (zip dans `<dossier de travail>/plugins_zip/`), *Installer* (copie dans le dossier des plugins en
  remplaçant l'ancienne version), *Installer et lancer*.
- **À la main** : `python3 pack.py` produit `@ID@.zip` ; Panneau de contrôle › Plugins › Installer accepte un `.zip`, un dossier
  ou un `.py`. Un nom déjà pris devient `<nom>_2`, jamais d'écrasement silencieux dans ce mode.
- Désinstaller : bouton corbeille du plugin dans le Panneau de contrôle.

## 10. Règles à respecter

- Ne modifiez pas le code primaire de Gykhamine Studio : ajoutez une fonctionnalité, ajoutez un plugin.
- Tout texte visible passe par l'i18n ; pas de texte en dur dans le code.
- Pas d'en-tête système sur les dialogues (boutons dans le contenu, Échap ferme) ; fenêtre maximisée par défaut.
- Aucun travail long sur le fil GTK : utilisez un `threading.Thread` + `GLib.idle_add`, comme la boucle de ce plugin reste légère.
- Les fichiers produits vont dans `host.exports_dir()`, jamais dans le dossier du plugin (qui peut être en lecture seule).

## 11. Dépannage

| symptôme | cause probable |
|---|---|
| bouton désactivé (⚠) | erreur d'import : survolez-le, ou lancez `python3 -c "import @PKG@.window"` |
| `ModuleNotFoundError: @PKG@` | `plugin.json` absent : sans lui le dossier n'est pas un plugin et sa racine n'est pas importable |
| mes modifications n'apparaissent pas | fermez puis rouvrez la fenêtre du plugin (chaque ouverture recharge les fichiers) |
| l'API HTTP ne répond pas | `plugin_api_enabled` est désactivé, ou le jeton est faux (HTTP 401) |
| texte affiché sous forme `hud.lap` | clé absente du catalogue de la langue : ajoutez-la dans `i18n/*.json` |

## Annexe A — Référence de l'API HTTP

```
@API_REFERENCE@
```
