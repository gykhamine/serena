# @NAME@

Extension de base pour **Serena** (Gykhamine Studio), créée par l'assistant « Nouvelle extension Serena ». C'est un **journal de session prêt à exécuter** : elle compte ce que vous faites dans
l'éditeur (enregistrements, créations, suppressions, renommages, onglets ouverts), affiche un **bouton 📒 N** dans la barre d'outils de
l'éditeur, sait afficher un résumé, exporter le journal en **Markdown** et démarrer une nouvelle session. Elle sert de **modèle commenté** :
tout ce qu'une extension peut faire y est déjà branché ; il ne reste qu'à remplacer ou compléter.

> **Extension ou plugin ?** Un *plugin* est une **fenêtre** ouverte depuis le Panneau de contrôle (voir `plugin_template/`). Une *extension*
> s'intègre **à l'intérieur** de l'interface existante (comme une extension VS Code) : bouton dans une barre, commande, raccourci, réaction aux
> événements, comportement modifié. Elle est chargée au démarrage, sans bouton dans le Panneau de contrôle.
>
> **Écrire de l'interface ?** Ouvrir **`GTK.md`** : dictionnaire de tous les éléments GTK 4 / Libadwaita / GtkSource / WebKit + recettes.

## 1. Démarrage rapide

1. **Installer** : `python3 install.py --plugins-dir DOSSIER` où `DOSSIER` est le dossier des plugins de Serena (réglage `plugins_dir`, sinon
   `<dossier de travail>/plugins`). L'extension est copiée dans `DOSSIER/extensions/@ID@/`. Une mise à jour conserve votre `state.json`.
2. **Activer, sans redémarrer** : en-tête › **Gérer les extensions Serena** › « Actualiser la liste » puis **Activer** (§9). Sinon, les extensions sont aussi découvertes au démarrage. Le journal de Serena signale que l'extension « @NAME@ » est chargée, puis la ligne « prête — … » de l'extension.
3. **Utiliser** : travaillez normalement ; le bouton 📒 compte les événements et « s'allume » 3 secondes à chaque événement. Clic = résumé.
   Raccourci **Ctrl+Alt+J** = résumé. Les commandes « Journal de session : exporter en Markdown » et « … nouvelle session » sont des actions
   `app.ext-@ID@-export`, `app.ext-@ID@-reset`… (les `_` et `.` de l'identifiant deviennent des `-` ; menus, raccourcis).
4. **Modifier** : éditez les fichiers puis rechargez (§9). **Empaqueter** : `python3 pack.py` → `@ID@.zip`.

> N'utilisez **pas** Panneau de contrôle › Plugins › Installer pour une extension : d'après `plugin_install.py`, il range les dossiers comme
> des plugins-fenêtres (`plugin.json`), pas dans `extensions/`.

## 2. Structure

```
@ID@/
├── extension.json         manifeste : nom, id, version, api, enabled, réglages par défaut
├── extension.py           point d'entrée : activate(api) / deactivate() — un simple branchement
├── install.py / pack.py   installer (sans écraser vos données) / empaqueter en .zip
├── README.md / README.en.md   cette documentation (FR / EN)
├── GTK.md / GTK.en.md         dictionnaire GTK : élément -> code
├── i18n/fr.json, en.json  tous les textes visibles
├── core/                  logique pure Python (aucun import GTK ni Serena)
│   ├── model.py           Session, Journal, réglages (merge_settings), filtres, historique
│   ├── summary.py         texte court et Markdown complet
│   ├── persist.py         lecture / écriture dans api.storage (jamais d'exception)
│   └── i18n.py            t(clé, *args), langue de l'application
├── features/              liaisons avec Serena : chacune ne reçoit que `api`
│   ├── events.py          abonnements file.* / editor.tab_* / project.*
│   ├── commands.py        commandes + export Markdown (écriture atomique, en tâche de fond)
│   ├── ui.py              bouton de la barre d'outils (seul module qui importe GTK)
│   └── demo_wrap.py       démonstration de api.after (désactivée par défaut)
└── tests/                 sans interface ; test_host.py utilise le vrai chargeur de Serena
```

La frontière « pur Python / liaison Serena » est voulue : la logique se teste sans écran. Pour **remplacer le sujet** (analyse du code,
sauvegardes, statistiques, assistant…) gardez `extension.json`, `extension.py`, `install.py`, `pack.py`, `core/i18n.py`, `core/persist.py` et
la structure de `features/`, puis réécrivez `core/model.py`, `core/summary.py` et les modules de `features/`.

## 3. Le contrat d'une extension

Emplacement : `<dossier plugins>/extensions/<id>/extension.py` (+ `extension.json` facultatif), ou un simple `<id>.py`. Le nom du dossier est
l'identifiant. Les dossiers et fichiers commençant par `_` ou `.` sont ignorés.

```python
def activate(api): ...      # obligatoire — reçoit l'API (§4)
def deactivate(): ...       # facultatif — tout ce qui a été enregistré via `api` est de toute façon retiré
```

`extension.json` : `name` (affiché dans les journaux), `version`, `api` (refusé si supérieur à l'API de Serena, aujourd'hui 1), `enabled`
(`false` = ne pas charger). Les autres champs (`id`, `description`, `languages`, `settings`) sont libres : Serena les ignore, l'extension les lit.

Points à connaître :

- le dossier est chargé comme un **paquet** : `from .core import …` fonctionne (imports **relatifs**, pas absolus) ;
- `activate` s'exécute sur le thread GTK en tâche différée, le fichier est lu en arrière-plan : le démarrage de Serena n'attend jamais ;
- à la désactivation, l'hôte oublie le module principal **et ses sous-modules** : une modification de `core/` est vue au rechargement à chaud ;
- **ordre de priorité** : les extensions se chargent une à une dans l'ordre de `extensions/order.json` (rang 1 d'abord ; le dernier rang est le plus prioritaire : en cas de conflit, le plus récent l'emporte ; une extension nouvelle prend le
  dernier rang). Le rang n n'est lancé que lorsque tous les rangs inférieurs sont résolus : actifs, désactivés, ou **écartés** (§9). Votre `activate`
  peut donc compter sur les extensions de rang inférieur déjà actives ;
- une extension tourne **dans le processus**, avec les droits de l'application : n'installez que des extensions de confiance.

### Garanties de l'hôte (extensions.py)

- les callbacks d'événements sont remis au thread GTK en tâche différée : l'émetteur n'attend jamais l'extension ;
- chaque appel est protégé : une exception est journalisée, jamais propagée dans l'application ;
- une extension qui cumule **5 erreurs** est désactivée seule, tout est restauré ;
- un appel de plus de **150 ms** sur le thread GTK est signalé dans le journal (Python ne peut pas l'interrompre) ;
- un `wrap` qui échoue retombe sur le comportement d'origine, sans jamais appeler l'original deux fois.

## 4. L'API reçue par `activate(api)`

Tout ajout renvoie un « disposer » (l'appeler le retire) ; tout est retiré à la désactivation.

| appel | effet |
|---|---|
| `api.on("file.saved", cb)` | événement de l'application ; motifs `*` et `file.*` acceptés ; `cb(evt)` avec `evt = {id, type, data, ts}` |
| `api.add_command(id, titre, cb, accel)` | commande = action GIO `app.ext-<ext>-<id>` (caractères non alphanumériques → `-`) ; `accel` facultatif (`"<Ctrl><Alt>j"`) ; `api.run_command(id)` |
| `api.add_widget(zone, widget)` | ajoute un widget : zones `editor.toolbar`, `editor.tabs`, `control_panel`, `file_panel` (renvoie `False` si introuvable) |
| `api.add_button(zone, cb, label, icon, tooltip)` | raccourci de `add_widget` pour un bouton plat |
| `api.conflicts()` | conflits en cours qui concernent cette extension (même méthode changée, bouton de même nom, même raccourci) : `[{kind, target, exts}]`. Le plus récent l'emporte. Un conflit est signalé (journal, notification, page de gestion) mais jamais bloquant ; chaque extension reste atomique : en retirer une ne perturbe pas l'autre |
| `api.add_css(texte)` | CSS global de l'application, retiré à la désactivation |
| `api.wrap(obj, "méthode", f)` | CHANGE un comportement : `f(orig, *a, **k)` remplace l'appel ; `api.before` / `api.after` l'observent |
| `api.timeout(ms, cb)` | `cb()` périodique sur le thread GTK ; renvoyer `False` l'arrête |
| `api.run_async(travail, on_done, on_error)` | `travail()` en arrière-plan, `on_done(résultat)` sur le thread GTK |
| `api.toast(texte)` · `api.log(texte)` | notification · journal de Serena (préfixé par l'id) |
| `api.storage` | JSON persistant (`get(clé, défaut)`, `set(clé, valeur)`) dans `state.json` du dossier ; `api.path` = ce dossier |
| `api.window` `.editor` `.files` `.control_panel` `.app` `.config` | objets réels de l'interface (`config` : copie en lecture seule) |
| `api.on_window(motif, cb, on_close, kind)` | atteint les **fenêtres des plugins et des interfaces GTK de projet** : `cb(win, info)` pour celles déjà ouvertes et pour chacune dès son ouverture ; `info = {id, kind, name}` |
| `api.windows(motif, kind)` · `api.window_of(nom)` | fenêtres ouvertes (`[{id, kind, name, window}]`) · la fenêtre ouverte d'un plugin / projet, ou `None` |

### Atteindre un plugin ou une interface GTK de projet

Un plugin n'existe que tant que sa fenêtre est ouverte ; une interface GTK de projet tant que sa page l'est. L'hôte est prévenu à l'ouverture (qu'elle
soit manuelle, automatique ou venue de l'API REST) et appelle les extensions abonnées : à partir de là, `win` est un objet réel, comme `api.editor`.

```python
def activate(api):
    def vue(win, info):                                   # info["kind"] : "plugin" ou "projet_gtk" ; info["name"] : identifiant du plugin, nom du projet
        api.wrap(win, "valeur", lambda orig, *a, **k: orig(*a, **k) + 10)   # change son comportement ; retiré à la désactivation de l'extension
    api.on_window("mon_outil", vue, on_close=lambda info: api.log("fermé"))
```

Le motif est un `fnmatch` (`"*"` = toutes). Les événements `window.opened` / `window.closed` (`data` : `id`, `kind`, `name`) passent aussi par `api.on`.
Limite : une interface de projet lancée **à part** (second processus) n'est pas dans le processus de Serena : elle n'est pas atteignable.

### Événements

Serena émet sur son bus (voir `event_bus.py`) : `file.saved`, `file.created`, `file.deleted`, `file.renamed`, `project.opened`,
`project.closed`, `project.updated`, et le catalogue indique aussi `file.changed`, `editor.tab_opened`, `editor.tab_closed`. J'ai vu leur
émission dans le code pour les premiers (API locale, mise à jour de projet, ouverture/fermeture de projet) ; pour `file.changed` et
`editor.tab_*`, vérifiez qu'ils arrivent bien dans votre version (`api.on("*", …)` + `api.log` pour tout observer). Les données utiles sont
dans `evt["data"]` (`path`, `new_path`, `name`…).

## 5. Réglages

Trois couches, la dernière gagne : valeurs par défaut du code (`core/model.py`) → bloc `settings` de `extension.json` → clé `settings`
de `state.json` (vos réglages, jamais écrasés par une mise à jour). Une valeur de mauvais type est ignorée.

| réglage | défaut | rôle |
|---|---|---|
| `track` | saved, created, deleted, renamed, tab_opened | genres comptés (ajouter `changed`, `tab_closed`) |
| `ignore` | `*/.git/*`, `*/__pycache__/*`, `*.pyc`, `*.swp`, `*~` | motifs `fnmatch` sur le chemin complet |
| `max_entries` / `max_history` / `max_files` | 500 / 20 / 2000 | plafonds mémoire et disque (les compteurs ne sont jamais tronqués) |
| `autosave_s` | 60 | sauvegarde périodique (en plus de la sauvegarde à la désactivation) |
| `export_dir` | `exports` | sous-dossier du projet pour l'export (ne peut pas sortir du projet) |
| `accel_summary` | `<Ctrl><Alt>j` | raccourci du résumé ; `""` = aucun |
| `demo_wrap` | `false` | active la démonstration `api.after` (compte les notifications de Serena) |

Exemple, `state.json` : `{"settings": {"track": ["saved", "tab_closed"], "accel_summary": ""}}`.

## 6. Ajouter des fonctionnalités

- **Un événement de plus** : ajouter `"mon.type": "mon_genre"` à `EVENT_KINDS` (`core/model.py`), la clé `kind.mon_genre` dans `i18n/*.json`, et le genre dans le réglage `track`.
- **Une commande** : `api.add_command("id", t("cmd.id"), cb, "<Ctrl>…")` dans `features/commands.py` (`cb(*_)`).
- **Un bouton ailleurs** : `ui.py` en montre un ; changer la zone (`"file_panel"`…). `GTK.md` donne les autres widgets.
- **Changer un comportement existant** : `api.wrap(api.editor, "methode", lambda orig, *a, **k: orig(*a, **k))` (voir `demo_wrap.py`).
- **Travail long** (réseau, disque lourd) : `api.run_async(travail, on_done)`, jamais directement dans un callback (150 ms de tolérance).

## 7. Internationalisation

Aucun texte visible dans le code : `i18n/<langue>.json` associe des clés à des textes (`{0}`, `{1}` = arguments de `t(clé, *args)`). Repli :
langue de Serena (réglage `language`) → anglais → français → la clé. **Ajouter une langue** : copier `fr.json` en `<code>.json` et traduire
les valeurs ; mettre le code dans `languages` de `extension.json`. Les tests vérifient mêmes clés, mêmes emplacements `{n}`, et que toute clé
utilisée dans le code existe.

## 8. Tests

```
cd @ID@ && python3 -m unittest discover tests
SERENA_PKG_DIR=/chemin/vers/gscode_v167_manuel_systeme python3 -m unittest discover tests     # + test avec le vrai chargeur
```

Sans interface ni Serena : modèle, réglages, persistance, rendu, export, i18n, câblage complet avec une fausse `api` (événements, commandes,
minuterie, désactivation, rechargement), pack et install. Avec `SERENA_PKG_DIR` : l'extension est découverte, activée, alimentée en
événements, désactivée et rechargée par le vrai `ExtensionHost`. Le bouton GTK (`features/ui.py`) n'est testé que dans l'application.

## 9. Recharger, désactiver, désinstaller

Tout se fait **à chaud**, depuis l'en-tête › **Gérer les extensions Serena** (texte seul) ou par l'API REST (`GET /control/extensions`,
`POST /control/extensions/<action>` avec `{"id": …}` : `enable`, `disable`, `reload`, `uninstall`, `move`, `reload_all`, `refresh`).

- **Recharger après modification** : bouton **Recharger** (une ligne signale « fichiers modifiés depuis le chargement ») ; **Tout recharger** relit toute la chaîne dans l'ordre.
- **Activer / désactiver** : boutons de la ligne ; mémorisé dans `extensions/disabled.json`. `"enabled": false` dans `extension.json` ou `extensions_enabled: false` (toutes) restent valables au démarrage.
- **Priorité** : **Monter** / **Descendre** (le bas de la liste l'emporte en cas de conflit ; mémorisé dans `extensions/order.json`, appliqué au prochain démarrage ou par « Tout recharger »).
- **Écartée** : un chargement qui échoue 3 fois de suite (`MAX_ATTEMPTS`), ou 5 erreurs d'exécution (`MAX_ERRORS`), écarte l'extension : la cause est affichée,
  la suivante prend le relais. **Recharger** la remet en jeu.
- **Désinstaller** : bouton (confirmation ; supprime le dossier, `state.json` compris), ou `python3 install.py --plugins-dir DOSSIER --uninstall`.

## 10. Règles à respecter

- Ajouter une fonctionnalité = ajouter une extension ; ne pas modifier le code primaire de Serena.
- Tout texte visible passe par l'i18n ; pas de texte en dur.
- Jamais de travail long sur le thread GTK ; jamais de modification de l'interface depuis un autre thread.
- Les fichiers produits vont dans le projet (`export_dir`) ou dans `api.path`, jamais ailleurs sans demande de l'utilisateur.
- Les données de l'extension vivent dans `api.storage`, pas dans des variables globales.

## 11. Dépannage

| symptôme | cause probable |
|---|---|
| rien n'apparaît | extension non installée dans `<plugins_dir>/extensions/<id>/`, `plugins_dir` différent de celui utilisé par Serena, ou `extensions_enabled` à `false` |
| aucune ligne « chargée / prête » dans le journal | erreur d'import : lisez la ligne d'échec dans le journal, ou testez `python3 -m unittest discover tests` |
| pas de bouton 📒, mais commandes et compteurs OK | zone `editor.toolbar` introuvable ou GTK indisponible : la ligne « bouton non branché » du journal donne la raison |
| l'extension s'est désactivée seule | 5 erreurs cumulées (toast + journal) : corrigez la cause, puis rechargez |
| mes modifications ne sont pas prises en compte | extension non rechargée : **Recharger** dans « Gérer les extensions Serena » (§9) |
| l'extension reste « en attente de son rang » | une extension de rang inférieur charge encore, ou échoue : elle sera écartée après 3 tentatives ; voir sa ligne |
| texte affiché sous la forme `btn.label` | clé absente du catalogue de la langue : l'ajouter dans `i18n/*.json` |
| Ctrl+Alt+J ne fait rien | raccourci déjà pris : changer `accel_summary` |
