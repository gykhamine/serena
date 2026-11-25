# Architecture du projet gscode

Index de tous les fichiers de code : une ligne par fichier, son rôle. Pas de documentation supplémentaire.

- Côté GTK : l'application Serena (tout ce qui est hors de `base_projects/`).
- Côté Django : le projet `base_projects/agentgy` (moteur `engine`, `gyplatform`, moteur `IA`).
- Fichiers recensés : code `.py`, `.js`, `.html`, `.css`, `.sh`, `.service`. Les `.md`, `.txt`, `.json` et images ne sont pas détaillés.

## Statistiques globales

### Vue d'ensemble

| Périmètre | Fichiers | Lignes |
|---|---:|---:|
| GTK | 248 | 113 241 |
| Django | 352 | 115 892 |
| Total | 600 | 229 133 |

### Par type de fichier

| Type | GTK | Django | Total | Lignes |
|---|---:|---:|---:|---:|
| .py | 243 | 288 | 531 | 200 687 |
| .html | 1 | 37 | 38 | 14 191 |
| .js | 1 | 26 | 27 | 12 409 |
| .css | 1 | 1 | 2 | 1 774 |
| .sh | 1 | 0 | 1 | 55 |
| .service | 1 | 0 | 1 | 17 |

### Par zone

| Zone | Fichiers | Lignes | Moyenne lignes/fichier |
|---|---:|---:|---:|
| Django : engine | 305 | 102 924 | 337 |
| GTK : widgets | 148 | 73 910 | 499 |
| GTK : modules racine | 44 | 24 717 | 561 |
| Django : IA | 38 | 11 746 | 309 |
| GTK : app | 9 | 4 371 | 485 |
| GTK : ai_engine | 11 | 4 129 | 375 |
| GTK : patchs | 22 | 3 035 | 137 |
| Django : gyplatform et racine du projet | 9 | 1 222 | 135 |
| GTK : scripts | 7 | 861 | 123 |
| GTK : tests | 5 | 711 | 142 |
| GTK : legal | 1 | 61 | 61 |

### Fichiers Python

- Fichiers Python : 531 (200 687 lignes).
- Fichiers de tests : 39.
- Migrations Django : 25.
- Fichiers de plus de 1000 lignes : 45.
- Taille médiane : 220 lignes.

### Les 15 fichiers les plus longs

| Fichier | Lignes |
|---|---:|
| `base_projects/agentgy/engine/static/engine/js/index_1.js` | 6 734 |
| `base_projects/agentgy/engine/graphiques_bi.py` | 2 500 |
| `widgets/block_editor_view.py` | 2 378 |
| `parser.py` | 2 303 |
| `base_projects/agentgy/engine/statistiques.py` | 2 191 |
| `widgets/project_dashboard.py` | 2 098 |
| `widgets/django_templates_dialog.py` | 2 073 |
| `config.py` | 2 009 |
| `base_projects/agentgy/engine/templates/engine/ontologie.html` | 1 907 |
| `base_projects/agentgy/engine/templates/engine/dashboard_bi.html` | 1 867 |
| `widgets/django_forms_dialog.py` | 1 838 |
| `widgets/universal_builder_dialog.py` | 1 826 |
| `styles.py` | 1 806 |
| `widgets/django_template_analyzer.py` | 1 804 |

### Les dossiers les plus fournis

| Dossier | Fichiers | Lignes |
|---|---:|---:|
| `base_projects/agentgy/engine` | 157 | 50 257 |
| `widgets` | 109 | 60 820 |
| `.` | 44 | 24 717 |
| `base_projects/agentgy/engine/templates/engine` | 29 | 11 359 |
| `base_projects/agentgy/engine/static/engine/js` | 26 | 12 321 |
| `base_projects/agentgy/engine/migrations` | 26 | 927 |
| `widgets/control_panel` | 23 | 9 561 |
| `patchs` | 22 | 3 035 |
| `base_projects/agentgy/engine/views` | 13 | 10 641 |
| `base_projects/agentgy/IA` | 11 | 1 916 |
| `ai_engine` | 11 | 4 129 |
| `base_projects/agentgy/engine/management/commands` | 10 | 711 |

## Côté GTK (Serena)

### `(racine)` (44 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Marqueur de paquet Python |
| `async_utils.py` | Utilitaires asynchrones communs : lancement de tâches en arrière-plan avec progression et garde d'obsolescence |
| `block_devices.py` | Détection des périphériques bloc (/sys/block) et de leurs montages |
| `callable_operation.py` | Abstraction commune des opérations appelables (Python, natif, JS, C) du constructeur universel |
| `config.py` | Configuration et journalisation globales de l'application (jetons, consoles, sortie PTY) |
| `css_ir.py` | IR CSS : édition no-code d'un bloc CSS isolé (analyse et rendu des déclarations) |
| `database.py` | Base SQLite : configuration, secrets chiffrés, caches IA, prompts et journaux |
| `dialog_manager.py` | Gestionnaire de réduction des dialogues (minimiser, restaurer, abandonner) |
| `event_bus.py` | Bus d'événements interne pour pousser des notifications aux plugins |
| `graph_compiler.py` | Écriture réelle des imports et includes en attente dans les fichiers Python et C |
| `gy_machine.py` | Détection du système live (live-boot) ou persistant |
| `gy_terms_screen.py` | Écran des conditions d'utilisation affiché au premier démarrage |
| `gyboard.py` | Format de distribution .gyboard : archive de projet autonome, chiffrement, empaquetage |
| `html_ir.py` | IR HTML : édition no-code d'une balise HTML isolée (attributs, branches Django) |
| `i18n.py` | Internationalisation à l'exécution : chargement des catalogues JSON et fonction t() |
| `import_ir.py` | IR structuré des lignes d'import Python, JS et #include C |
| `integration_paiement.py` | Intégration du paiement USSD dans les pages existantes (endpoints, URL, indicateurs) |
| `js_ir.py` | IR JS : arbre d'instructions JavaScript imbriqué (if, for, while, try) |
| `lid_switch.py` | Option « ignorer la fermeture du capot » via systemd-logind |
| `logic_ir.py` | IR logique : arbre d'instructions imbriqué partagé par tous les éditeurs no-code |
| `maintenance_cleanup.py` | Nettoyage des traces d'utilisation et réinitialisation des services (maintenance) |
| `native_ir.py` | Arbre d'instructions C/C++ imbriqué (nœuds, analyse et regénération du code) pour l'éditeur no-code natif |
| `nav_router.py` | Routeur interne renvoyant vers l'interface ayant ouvert un dialogue après une modification enregistrée |
| `net_dualstack.py` | Écoute IPv4 et IPv6 simultanée : utilitaires d'adresses et de liaison pour tous les serveurs de l'application |
| `parser.py` | Analyseur de code Python : repère classes, fonctions, blocs et indentation pour l'éditeur de blocs |
| `plugin_api_server.py` | Serveur API HTTP local exposant l'ensemble des fonctions de l'application aux plugins |
| `project_update_server.py` | Serveur HTTP indépendant du canal de mise à jour de projet, protégé par jeton et niveaux d'accès |
| `python_environment_analyzer.py` | Analyse l'environnement Python réel : interpréteur, stdlib, paquets pip et arborescence de modules |
| `remote_fetch.py` | Récupération de fichiers distants (HTTP, Tor, zip) pour le clonage de projet et l'installation de plugins |
| `shell_ir.py` | Arbre d'instructions Bash/sh imbriqué (nœuds, analyse et génération) pour l'éditeur no-code shell |
| `split_tabs_to_pages.py` | Découpe les gabarits HTML d'agentgy en pages séparées, une par contexte d'onglet |
| `styles.py` | Feuille de styles CSS globale de l'interface GTK de l'application |
| `terminal_tty.py` | Terminal TTY natif intégré à l'application (classe NativeTtyTerminal) |
| `ts_core.py` | Socle Tree-sitter partagé via ctypes pour Python, JS, C, C++, HTML, CSS et Bash |
| `ui_icons.py` | Catalogue partagé icône + infobulle pour les boutons d'action et table emoji vers icône |
| `updater.py` | Moteur de mise à jour .gyboard : comparaison, application et rapport de fichiers |
| `watcher.py` | Surveillance des modifications de fichiers (classe FileWatcher) |

### `ai_engine` (11 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Paquet IA de l'éditeur : réexporte les composants IA et lance les appels bloquants en asynchrone |
| `assist_dialogs.py` | Dialogues IA : analyse de logs, générateur de commandes et processus métier |
| `block_engine.py` | Moteur IA par bloc de code de l'éditeur |
| `chat_view.py` | Vue de conversation IA (chat) de l'éditeur |
| `explain_dialogs.py` | Dialogues de modification et d'explication de code par l'IA |
| `file_generator.py` | Dialogue de génération de fichier par l'IA |
| `inference.py` | Appel du moteur d'inférence et mise en forme du texte de réponse |
| `project_generator.py` | Dialogue du Mode Projet IA : génération d'un projet complet |
| `setup_dialogs.py` | Dialogues d'installation de Llama, Whisper et CrispTTS |
| `stt.py` | Reconnaissance vocale (whisper.cpp, PyAudio) pour la saisie à la voix |
| `tts.py` | Réponse vocale automatique de l'IA (synthèse TTS) |

### `app` (9 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Paquet principal de l'application : durcissement des barres de défilement GTK |
| `__main__.py` | Point d'entrée `python -m gykhamine_studio.app` |
| `core.py` | Classe principale de l'application : cycle de vie et fenêtre principale |
| `gyboard.py` | Mixin d'export, d'ouverture et de sauvegarde des fichiers .gyboard |
| `network.py` | Mixin réseau : adresses IP, codes QR et WiFi |
| `projects.py` | Mixin de projets : ouverture, chargement, oubli, création et clonage |
| `servers.py` | Mixin serveurs : API des plugins et canal de mise à jour du projet |
| `shell.py` | Mixin de coque : barre d'état, raccourcis, focus, onglets, panneaux et dialogues simples |
| `workspace.py` | Mixin d'espace de travail : fichiers, dossier de travail, réglages, reconstruction de l'UI et thème |

### `legal` (1 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Chargement des textes légaux embarqués (CGU, guide de revente) multilingues |

### `patchs` (22 fichiers)

| Fichier | Rôle |
|---|---|
| `_migration_scripts_fix_buttons.py` | Patch : termine la conversion des boutons emoji/texte en icônes avec infobulle, par regex |
| `_migration_scripts_fix_emoji_only_buttons.py` | Patch : convertit les derniers boutons à emoji seul en boutons à icône via la table de glyphes |
| `_migration_scripts_pass2_boutons.py` | Patch : deuxième passe retirant texte et emoji des boutons d'action au profit d'icônes |
| `_migration_scripts_pass3_boutons.py` | Patch : troisième passe passant en icône seule tous les boutons qui ne portent pas de donnée |
| `_nouveaux_graphiques_patch.py` | Patch temporaire de contenu à injecter dans graphiques_bi.py |
| `agentgy_cloisonner_css.py` | Patch : cloisonne le CSS d'agentgy par page pour éviter les collisions de sélecteurs |
| `agentgy_commun.css` | Feuille CSS commune d'agentgy : base partagée, icônes et règles responsive non cloisonnées |
| `agentgy_icones.py` | Patch : remplace les emojis d'agentgy par les icônes symboliques Adwaita |
| `agentgy_icones_modele.js` | Modèle JavaScript généré qui remplace les emojis d'agentgy par des icônes symboliques |
| `champ_colonne.py` | Patch : ajoute le type de champ « colonne » (valeur choisie parmi celles d'une colonne d'une autre table) |
| `champ_horodatage_serveur.py` | Patch : ajoute le type de champ « horodatage » (date et heure serveur, jamais saisies par le client) |
| `i18n_extract.py` | Extrait les textes de l'interface par regex et génère le fichier de langue de référence fr.json |
| `i18n_extract_concat.py` | Extrait les textes en concaténation implicite de littéraux pour le fichier de langue |
| `i18n_extract_fstrings.py` | Extrait les f-strings de l'interface pour le fichier de langue de référence |
| `i18n_patch.py` | Patch : remplace chaque texte extrait du code source par un appel t("clé") |
| `i18n_patch_concat.py` | Patch : remplace les textes en concaténation implicite de littéraux par des appels t("clé") |
| `i18n_patch_fstrings.py` | Patch : remplace les f-strings traduisibles par des appels tf("clé", ...) |
| `retractation_toutes_interactions.py` | Patch : rétracte toutes les interactions du File Panel et du Control Panel |
| `retrait_codemirror.py` | Patch : retire CodeMirror et remet des <textarea> normaux dans les champs de code |
| `scinder_control_panel.py` | Patch : scinde widgets/control_panel.py en paquet de modules d'au plus 1000 lignes |
| `series_limites_finales.py` | Patch : lève les limites restantes des séries temporelles (jours fériés, validation glissante, saisons) |

### `scripts` (4 fichiers)

| Fichier | Rôle |
|---|---|
| `identifier_normes.py` | Script d'analyse statique identifiant les normes réellement utilisées dans le code |
| `prepare_tor_env.py` | Prépare l'environnement système Tor pour le service caché et le relais |
| `scinder_module.py` | Scinde un gros module .py en paquet de fichiers limités en nombre de lignes |
| `verifier_noms_indefinis.py` | Détecte par analyse statique les noms utilisés mais définis nulle part (NameError) |

### `tests` (5 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Marqueur de paquet Python des tests |
| `test_callable_operation_roundtrip.py` | Tests de callable_operation : signatures, génération d'appels et aller-retour |
| `test_html_ir_content_nesting.py` | Tests de html_ir : imbrication du contenu HTML/DTL et aller-retour fidèle |
| `test_python_environment_analyzer.py` | Tests de python_environment_analyzer : environnement, stdlib dynamique, paquets pip |
| `test_shell_ir.py` | Tests de shell_ir : aller-retour fidèle et validité bash -n |

### `widgets` (110 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Paquet widgets : réexporte automatiquement les classes de widgets de l'interface |
| `activity_bar.py` | Barre d'activité verticale façon VS Code, colonne d'icônes sur le bord gauche, et variante pour plugins |
| `bases_list_widget.py` | Éditeur structuré des classes de base d'héritage Python (lignes éditables, analyse et rendu) |
| `block_card.py` | Carte de bloc de code de l'éditeur de blocs (classe BlockCard) |
| `block_editor_view.py` | Vue de l'éditeur de blocs : affiche et édite un fichier sous forme de blocs (classe BlockEditorView) |
| `block_list_shell.py` | Socle partagé de logique de blocs (barre d'outils, cartes, recherche, navigation clavier) des éditeurs no-code |
| `c_ast.py` | Moteur syntaxique C/C++ via Tree-sitter : extraction de fonctions, paramètres et appels |
| `c_compiler_dialog.py` | Dialogue de compilation C/C++ (classe CCompilerDialog) |
| `c_danger_scanner.py` | Analyseur passif de motifs C/C++ dangereux à l'ouverture d'un fichier source |
| `cache_manager_dialog.py` | Dialogue de gestion du cache IA : consulter et vider les tables de cache de ai_engine |
| `conf_dialog.py` | Dialogue d'édition du .conf : réglages par défaut de config.py |
| `console_log_dialog.py` | Dialogue de console applicative affichant les journaux de l'application |
| `container_engine.py` | Moteur de conteneur : listes de boutons rendues par WebKit pour un défilement sans rebond |
| `crypto_dialog.py` | Dialogue d'utilitaires de cryptographie : hachage, chiffrement et déchiffrement |
| `css_builder_dialog.py` | Constructeur low-code CSS : édition de règles CSS par dialogue |
| `css_catalog.py` | Catalogue des propriétés CSS (catégories, définitions) pour l'éditeur no-code de templates |
| `css_editor_widget.py` | Éditeur visuel d'un bloc CSS isolé : sélecteur de propriétés et déclarations |
| `db_manager_dialog.py` | Dialogue de gestion de la base système : projets récents, mémoire, configuration et logs |
| `decorator_list_widget.py` | Éditeur structuré de décorateurs Python (lignes éditables, analyse et rendu) |
| `deeper.py` | Deeper : passerelle vers les interfaces web des IA, intégrée aux éditions par IA |
| `directory_picker_row.py` | Ligne de sélection de dossier réutilisable (classe DirectoryPickerRow) |
| `disasm_dialog.py` | Dialogue de désassemblage binaire via objdump, avec découpe en blocs et export NASM |
| `django_admin_analyzer.py` | Analyseur AST d'AppConfig (apps.py) et d'admin.py Django |
| `django_admin_builder_dialog.py` | Dialogue constructeur visuel d'AppConfig et d'admin Django |
| `django_forms_dialog.py` | Constructeur no-code de formulaires Django (analyse AST de forms.py et édition visuelle) |
| `django_middleware_celery_analyzer.py` | Analyseur AST des middlewares Django et de la configuration Celery |
| `django_middleware_celery_dialog.py` | Dialogue de construction visuelle de l'ordre des middlewares Django et de Celery |
| `django_migrations_dialog.py` | Analyseur et constructeur visuel des migrations Django |
| `django_models_dialog.py` | Constructeur no-code de modèles Django (champs, méthodes, génération du code) |
| `django_project_generator.py` | Copie du projet Django de base dans le dossier de travail (assistance de création de projet) |
| `django_project_utils.py` | Détection du projet Django : manage.py, settings.py, urls racine, apps locales, motifs d'URL |
| `django_settings_dialog.py` | Éditeur visuel de settings.py d'un projet Django |
| `django_signals_analyzer.py` | Analyseur AST des signaux Django (@receiver, connect) |
| `django_signals_dialog.py` | Dialogue de construction visuelle des signaux Django |
| `django_tag_catalog.py` | Catalogue des balises du langage de templates Django pour l'éditeur no-code de templates |
| `django_template_analyzer.py` | Analyseur structurel de templates Django (HTML, classes, règles CSS associées) |
| `django_templates_dialog.py` | Constructeur visuel no-code de templates Django (HTML, DTL, CSS, JS dynamique) |
| `django_templatetags_analyzer.py` | Analyseur AST des templatetags Django (filtres et balises personnalisés) |
| `django_templatetags_dialog.py` | Dialogue de construction visuelle des templatetags Django |
| `django_urls_dialog.py` | Éditeur visuel de urls.py (racine et applications) |
| `django_view_analyzer.py` | Analyseur AST des vues Django (fonctions, classes, imports, modèles et formulaires utilisés) |
| `django_views_builder_dialog.py` | Constructeur visuel de vues Django à partir des vues existantes |
| `django_webview_dialog.py` | Dialogue plein cadre embarquant un WebKitGTK pour visualiser les pages Django, avec session Tor |
| `docker_manager_dialog.py` | Gestionnaire Docker (dialogue du Control Panel) : conteneurs et images, création et modification par formulaire, journaux, Dockerfile ; actions via `_docker_exec` |
| `eggs_produce_dialog.py` | Dialogue de compilation de l'ISO via penguins-eggs (eggs produce) |
| `embedded_browser.py` | Navigateur intégré à la fenêtre principale (WebKitGTK, cookies persistants, session Tor) |
| `embedded_browser_downloads.py` | Gestionnaire de téléchargements du navigateur intégré |
| `embedded_browser_permissions.py` | Permissions et API matérielles (caméra, micro, partage d'écran) du navigateur intégré |
| `embedded_browser_test.py` | Outils de test du navigateur intégré (rechargement, essai d'URL) avant mise en production |
| `expression_builder.py` | Constructeur no-code d'expressions (opérandes, termes, opérateurs) |
| `external_module_inspector.py` | Introspection des modules Python externes au projet (membres, version, documentation) |
| `extra_stmts_editor.py` | Édition no-code des éléments atypiques (extra_stmts) des constructeurs Django |
| `field_form_widget.py` | Formulaire structuré d'édition d'un champ ou attribut de classe |
| `html_catalog.py` | Catalogue des balises HTML pour l'éditeur no-code de templates |
| `html_content_editor_widget.py` | Éditeur visuel en arbre du contenu HTML et DTL |
| `html_editor_widget.py` | Éditeur visuel d'une balise HTML isolée et de ses attributs |
| `i18n_translations_editor.py` | Éditeur graphique des traductions i18n (fr.json, en.json) |
| `ia_model_builder_dialog.py` | Constructeur visuel d'ajout d'un modèle IA au module IA |
| `import_list_widget.py` | Éditeur visuel du bloc d'imports d'un fichier |
| `js_builder_dialog.py` | Constructeur low-code JavaScript (analyse et édition de fichiers JS) |
| `js_catalog.py` | Catalogue JavaScript : méthodes ECMAScript natives et API du navigateur |
| `js_class_widget.py` | Éditeur visuel de classe JavaScript et de ses membres |
| `js_editor_widget.py` | Éditeur visuel de logique JavaScript imbriquée |
| `js_module_analyzer.py` | Analyseur de fichiers JavaScript (fonctions, classes, appels) |
| `language_dialog.py` | Dialogue de changement de langue de l'interface |
| `live_web_editor.py` | Éditeur en direct des templates, CSS et JS avec aperçu web |
| `logic_editor_widget.py` | Éditeur visuel de logique Python imbriquée (conditions, boucles, instructions) |
| `logic_module_analyzer.py` | Analyseur AST des modules de logique métier (fonctions, classes, paramètres) |
| `logic_module_dialog.py` | Constructeur visuel de logique métier à partir des modules analysés |
| `markdown_preview.py` | Aperçu Markdown rendu façon GitHub (conversion Markdown vers HTML) |
| `mic_context_button.py` | Bouton micro autonome transcrivant une dictée vers un callback |
| `native_build_dialog.py` | Dialogue de génération et compilation d'un projet C/C++ (make, cmake) |
| `native_cpp_builder_dialog.py` | Constructeur low-code C/C++ natif (analyse et édition de code natif) |
| `native_editor_widget.py` | Éditeur visuel de logique C/C++ imbriquée |
| `native_module_analyzer.py` | Analyseur de fichiers C/C++ natifs (fonctions, structs, classes) |
| `native_struct_class_widget.py` | Éditeur visuel de struct, class et template C++ |
| `param_list_widget.py` | Éditeur structuré de la liste des paramètres d'une fonction ou méthode |
| `partition_picker_row.py` | Ligne de préférence de choix d'un périphérique ou d'une partition par scan des disques |
| `pdf_viewer.py` | Visionneuse PDF native basée sur Poppler et Cairo |
| `plugin_connections_dialog.py` | Moniteur des connexions à l'API des plugins |
| `plugin_loader.py` | Chargeur de plugins du panneau de contrôle (fichiers .py du dossier plugins) |
| `project_dashboard.py` | Tableau de bord du projet : statistiques de code, graphiques et schéma de liaison apps/modèles/vues |
| `project_graph.py` | Graphe global du projet reliant les constructeurs Models, Vues, Forms et autres |
| `prompt_manager_dialog.py` | Gestionnaire de prompts IA sous forme de cartes (voir, éditer, copier, supprimer) |
| `py_class_widget.py` | Éditeur visuel de classe Python et de ses membres |
| `readme_builder_dialog.py` | Constructeur low-code de README.md (sections et aperçu Markdown) |
| `responsive.py` | Widget racine réactif à la taille de la fenêtre et panneaux rigides redimensionnables |
| `selinux_dialog.py` | Gestionnaire SELinux : mode, booléens et politiques depuis l'application |
| `settings_dialog.py` | Dialogue des réglages de l'application |
| `shell_command_analyzer.py` | Analyseur de commandes système (options via --help, pages man) |
| `shell_editor_widget.py` | Éditeur visuel de logique Bash imbriquée |
| `signature_form_widget.py` | Formulaire structuré d'une signature de fonction (Python, JS, C) |
| `spectrogram_widget.py` | Widget de spectrogramme temps réel pour l'écoute du microphone |
| `system_explorer_dialog.py` | Exploration système en lecture seule (onglets à chargement paresseux) |
| `tab_button.py` | Bouton d'onglet de l'interface |
| `terminal_panel.py` | Panneau terminal intégré |
| `terms_of_use_dialog.py` | Dialogue des conditions générales d'utilisation, en plusieurs langues |
| `text_file_editor_dialog.py` | Éditeur générique de fichier texte brut |
| `token_counter.py` | Compteur de tokens IA affiché dans la barre de navigation |
| `tor_dir_auth_dialog.py` | Gestionnaire de Directory Authority d'un réseau Tor privé |
| `tor_hidden_service_dialog.py` | Gestionnaire de services cachés Tor (.onion) pour exposer un service local |
| `tor_relay_dialog.py` | Gestionnaire de relais Tor (contribution au réseau) |
| `universal_builder_dialog.py` | Explorateur universel no-code du code réel (Python, C/C++, JS, commandes) |
| `update_dialog.py` | Dialogue de mise à jour par fichier .gyboard ou .zip |
| `use_dialog.py` | Bouton « Utiliser » : transforme une fonction détectée en appel prêt à copier |
| `var_panel.py` | Section « Variables » intégrée au formulaire d'ajout |
| `volume_mount_row.py` | Ligne de préférence de montage d'un volume sur le point de montage fixe |
| `wallpaper_dialog.py` | Diaporama automatique de fonds d'écran GNOME depuis un dossier d'images |
| `wifi_connect_dialog.py` | Dialogue de connexion WiFi via NetworkManager (nmcli) |
| `wireshark_dialog.py` | Dialogue de gestion de Wireshark en ligne de commande (tshark) |

### `widgets/control_panel` (23 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Paquet ControlPanel : réexporte ControlPanel et les helpers d'origine |
| `ai_services.py` | Mixin du panneau de contrôle : services IA Llama, Whisper et CrispASR (statut, arrêt, installation) |
| `dashboard.py` | Mixin du panneau de contrôle : tableau de bord à cartes par section |
| `db_archives.py` | Mixin du panneau de contrôle : base de données (stats, exports), capsule et compression |
| `django_commands.py` | Mixin du panneau de contrôle : commandes Django (manage.py, migrations, startapp, copie de projet) |
| `docker_commands.py` | Mixin du panneau de contrôle : commandes Docker (inspection, conteneurs, compose du projet ouvert, service systemd) ; chemins via `docker_support.py` |
| `helpers.py` | Helpers du panneau de contrôle : icônes de types, défilement et taille des dialogues |
| `launchers.py` | Mixin du panneau de contrôle : ouverture des constructeurs et dialogues |
| `nfs_replication.py` | Mixin du panneau de contrôle : NFS, synchronisation, réplication et intégrité |
| `nfs_server.py` | Mixin du panneau de contrôle : NFS, serveur, client et authentification |
| `nginx_shared.py` | Moteur unique de rendu et d'écriture de nginx.conf partagé entre dialogues et pont Tor |
| `nginx_ssh.py` | Mixin du panneau de contrôle : configuration Nginx et SSH |
| `panel.py` | Classe ControlPanel : construction de l'interface et cartes de services |
| `plugins.py` | Mixin du panneau de contrôle : installation, liste et suppression des plugins |
| `postgres.py` | Mixin du panneau de contrôle : PostgreSQL (init, sauvegarde, restauration, réplication) |
| `redis_service.py` | Mixin du panneau de contrôle : Redis (démarrage, réplication) |
| `search.py` | Mixin du panneau de contrôle : barre et index de recherche |
| `servers.py` | Mixin du panneau de contrôle : serveurs de développement, Gunicorn, Tor, ports, URLs et SSL |
| `system_dns_hosts.py` | Mixin du panneau de contrôle : gestion système DNS, hosts et dnsmasq |
| `system_network.py` | Mixin du panneau de contrôle : gestion système pare-feu, réseau et systemd |
| `system_packages.py` | Mixin du panneau de contrôle : gestion système DNF, pip et export PDF |
| `system_tor.py` | Mixin du panneau de contrôle : gestion système Tor |
| `venv_antimicrox.py` | Mixin du panneau de contrôle : environnements virtuels et manettes AntiMicroX |
| `webkit_dashboard.py` | Mixin du panneau de contrôle : tableau de bord HUD WebKit (page HTML dynamique) |

### `widgets/control_panel/assets` (1 fichiers)

| Fichier | Rôle |
|---|---|
| `dashboard_hud.html` | Page HTML HUD du tableau de bord du panneau de contrôle |

### `widgets/file_panel` (6 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Paquet du panneau de fichiers (FilePanel scindé en sous-modules) |
| `file_operations.py` | Mixin d'opérations sur fichiers : création, import, presse-papier, renommage, suppression |
| `open_with_dialog.py` | Dialogue « Ouvrir avec » du panneau de fichiers |
| `panel.py` | Classe FilePanel : construction du panneau explorateur, arbre, surveillance, projet |
| `selection_menu.py` | Mixin de sélection et menus contextuels du panneau de fichiers |
| `tree_scan.py` | Scan du projet et rendu des icônes et du texte de l'arbre de fichiers |

### `widgets/nocode` (9 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Registre universel des éditeurs no-code (exports du paquet) |
| `builder_layout.py` | Présentation commune des constructeurs no-code (largeurs, groupes, lignes de fichier) |
| `context.py` | Objet de contexte unique d'un bloc de code pour les éditeurs no-code |
| `leaf_form.py` | Formulaire d'instruction simple pour la logique JS et C/C++ |
| `node_row.py` | Ligne standard d'un nœud dans les éditeurs de logique no-code |
| `registry.py` | Registre des éditeurs no-code : éligibilité d'un bloc et découpage par langage |
| `structure_card.py` | Cartes structurelles de fonctions et classes en remplacement du code brut |
| `syntax_entry.py` | Champ de saisie no-code avec indicateur de syntaxe et bouton d'édition |
| `tree_ops.py` | Opérations partagées sur l'arbre de nœuds : reconstruction, déplacement, suppression, insertion |

## Côté Django (base_projects/agentgy)

### `agentgy (racine du projet)` (3 fichiers)

| Fichier | Rôle |
|---|---|
| `i18n_extract.py` | Extraction des textes traduisibles de l'interface Django vers le catalogue de langue de référence |
| `i18n_patch.py` | Patch automatique remplaçant les textes détectés par des appels de traduction t() |
| `manage.py` | Utilitaire en ligne de commande Django (manage.py) |

### `gyplatform` (6 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Initialisation du projet gyplatform : expose l'application Celery |
| `asgi.py` | Configuration ASGI du projet gyplatform |
| `celery.py` | Application Celery du projet (broker filesystem, démarrage du worker avant publication) |
| `settings.py` | Réglages Django du projet gyplatform (environnement, clé secrète, WAL SQLite) |
| `urls.py` | Configuration des URL racine du projet gyplatform |
| `wsgi.py` | Configuration WSGI du projet gyplatform |

### `IA` (11 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Paquet IA : entraînement et inférence de modèles deep learning, configuration du journal |
| `_utils.py` | Utilitaires partagés de validation et de reconstruction pour l'entraînement et l'inférence |
| `backend.py` | Moteur de calcul numpy pur du module IA (opérations mathématiques) |
| `callbacks.py` | Callbacks de style Keras pour le Trainer (arrêt anticipé, checkpoint, journal CSV) |
| `config.py` | Configuration centralisée du module IA (constantes, dossiers) |
| `exceptions.py` | Exceptions personnalisées du module IA |
| `ia_format.py` | Format binaire natif .gy : sérialisation et chargement des modèles |
| `model.py` | Classe Model : enveloppe d'inférence d'un modèle chargé ou sauvegardé |
| `plugins_modeles.py` | Plugins de modèles : scripts DL/ML ajoutés au Trainer via le canal modele_ia |
| `quantization.py` | Quantification réelle des paramètres de modèle (4 à 64 bits) |
| `setup.py` | Script d'installation du package IA (Flax/JAX, optax) |

### `IA/dataset` (4 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Paquet dataset : réexporte les chargeurs de jeux de données |
| `_header.py` | En-tête du module dataset : imports et documentation des formats supportés |
| `_part_001.py` | Chargeurs de datasets tabulaires, JSON, NumPy, texte avec dépickling restreint |
| `_part_002.py` | Chargement de datasets audio et de dossiers |

### `IA/infer` (9 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Sous-paquet d'inférence : réexporte chargement et prédiction des modèles |
| `cnn.py` | Inférence des CNN 2D et N-D |
| `gan.py` | Inférence des GAN : génération de données 1D et N-D |
| `ldm.py` | Inférence des modèles de diffusion latente (images et audio) |
| `mlp.py` | Inférence des modèles MLP |
| `rnn.py` | Inférence du RNN empilé |
| `slm.py` | Inférence des petits modèles de langage (SLM) en numpy pur |
| `transformer.py` | Inférence des Transformers 2D et 3D en numpy pur |
| `vision.py` | Inférence des classifieurs d'images et d'audio (numpy pur) |

### `IA/train` (10 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Sous-paquet d'entraînement : réexporte les fonctions d'entraînement de tous les modèles |
| `cnn.py` | Entraînement des CNN 2D et N-D (Flax/JAX) |
| `gan.py` | Entraînement des GAN 1D et N-D (Flax/JAX) |
| `ldm.py` | Entraînement des modèles de diffusion latente image et audio (Flax/JAX) |
| `mlp.py` | Entraînement des perceptrons multicouches MLP (Flax/JAX) |
| `rnn.py` | Entraînement du RNN empilé (Flax/JAX) |
| `sklearn_models.py` | Neuf modèles scikit-learn entraînés et sauvegardés au format .gy |
| `slm.py` | Entraînement des petits modèles de langage SLM (Flax/JAX) |
| `transformer.py` | Entraînement des Transformers (Flax/JAX) |
| `vision.py` | Entraînement des classifieurs d'images et d'audio (Flax/JAX) |

### `IA/trainer` (4 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Paquet trainer : réexporte la classe Trainer |
| `_header.py` | En-tête du module trainer : imports et documentation d'usage |
| `_part_001.py` | Registre des types de modèles et fonctions de prédiction du Trainer |
| `_part_002.py` | Classe Trainer : point d'entrée unifié d'entraînement de tous les modèles |

### `engine (racine)` (157 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Marqueur de paquet Python |
| `actions.py` | Couche Action : enregistrements d'actions déclarées, journalisées et réversibles sur les tables |
| `actions_fichiers.py` | Quatre actions fichier de l'agent (logo, cartes) échangées en base64 |
| `admin.py` | Enregistrement des modèles du moteur dans l'administration Django |
| `agent.py` | Agent central : pipeline collecter, analyser, visualiser, rapporter et décider |
| `agent_ontology.py` | Connexion de l'agent à l'ontologie : intention, résolution de cible par nom, chaînage filtre-rapport |
| `apps.py` | Configuration de l'application Django engine et propagation en cascade vers les tables cibles |
| `assistant_formule.py` | Assistant visuel pas à pas générant le code des champs calculés par formule |
| `besoins.py` | Besoins : le moteur propose lui-même des options à partir des 33 critères mesurés |
| `calc_champ.py` | Formules de champ calculées dans la vue Données, façon tableur |
| `calculs.py` | Résolution des cibles et exécution des formules des tables de calcul |
| `catalogue_sync.py` | Synchronisation des catalogues prédéfinis (formules, graphiques BI) en une passe |
| `cluster.py` | Cluster : configuration et état de plusieurs PC servant le même Django, sans dépendance Django |
| `cluster_gtk.py` | Pont entre le panneau GTK et la page Cluster : lecture des réglages de réplication déjà faits |
| `cluster_router.py` | Routeur de bases Django du cluster : écriture sur un serveur, lecture sur les répliques |
| `connexion_externe.py` | Connexion aux bases de données externes : test, listage et prévisualisation des tables |
| `consumers.py` | Consumers WebSocket Django Channels : progression de tâches, notifications, entreprise |
| `contraintes_ia.py` | Contraintes imposées par algorithme (deep learning et machine learning) sur paramètres et jeux de données |
| `couleur_colonne.py` | Couleur de colonne d'une table dynamique : normalisation et teintes pour écran et PDF |
| `criteres.py` | Mesure continue des 33 critères de recommandation sur colonnes, tables et KPI |
| `cycle.py` | Clôture de cycle : génération de l'archive ZIP d'entreprise et restauration |
| `decision.py` | Moteur de décision : pilote les recommandations à partir de la toile de données liées |
| `declaration_options.py` | Déclaration d'options : catalogue de leviers et catégories, libellés en langage naturel |
| `declencheurs.py` | Déclenchement conditionnel des tâches planifiées selon des conditions sur les données |
| `donnees_entrainement.py` | Construction automatique des données d'entraînement depuis la structure de la plateforme |
| `double_facteur.py` | Double authentification par SMS, désactivée par défaut, activée par le super-administrateur |
| `encodage_champs.py` | Encodage des champs réels d'une table en entrées numériques pour un modèle |
| `evenements.py` | Système d'événements commun aux transactions journalisées dans la chaîne d'entreprise |
| `exceptions_ia.py` | Exceptions de la greffe entre le moteur et le module IA |
| `executor.py` | Bac à sable d'exécution du code généré par l'IA : modules autorisés, validation, builtins sûrs |
| `fantome_analyse.py` | Analyse statistique et réseau de neurones décidant ce que construit le modèle fantôme |
| `fantome_construction.py` | Construction en coulisses du modèle fantôme : détection du métier et préparation de l'interface |
| `fantome_metier.py` | Réseau de neurones multi-étiquettes comprenant le métier du client |
| `fantome_onglets.py` | Propositions du modèle fantôme dans les onglets, conservées ou supprimées par l'utilisateur |
| `flux_media.py` | Flux média temps réel : champs micro, caméra et diffusions (WAV, MJPEG) |
| `flux_positions.py` | Décodage des flux de positions AIS, GPS NMEA, ADS-B, JSON et CSV (module pur) |
| `fonctions.py` | Couche Function de l'ontologie : déclaration et appel de fonctions catalogues |
| `forms.py` | Formulaires Django générés depuis la définition d'une table dynamique, plus formulaires de compte |
| `formules_calcul.py` | Bibliothèque de formules prédéfinies pour les tables de calcul, synchronisée en base |
| `formules_programme.py` | Programme de formules : étapes enchaînées avec conditions et boucles imbriquées |
| `formules_science.py` | Catalogue de 100 formules de data science pour le moteur de calcul |
| `fournisseurs_paiement.py` | Fournisseurs de paiement interchangeables (initiation, vérification, signature), noyau pur sans Django |
| `frais_taxes.py` | Calcul des frais et taxes des événements de paiement mobile, utilisé par le wallet |
| `fusion.py` | Fusion de l'état de l'entreprise en un dictionnaire JSON pour le moteur de recommandation |
| `fusion_cellule.py` | Contenu typé des cellules fusionnées ou retypées d'un document, avec évaluation et resynchronisation |
| `geo_adresses.py` | Géocodage d'adresses effectué côté serveur, sans contact direct du navigateur avec le service externe |
| `geo_annotations.py` | Annotations de carte : points, trajectoires et zones mémorisés par l'utilisateur, avec droits et mesures |
| `geo_archives.py` | Archivage des anciennes positions géospatiales pour ne garder que le récent dans la table |
| `geo_donnees.py` | Couche données géospatiale reliant une table de la plateforme au moteur géospatial pur |
| `geo_flux.py` | Import de flux de positions vers des tables, par lots, avec gestion de la place disponible |
| `geo_import.py` | Import de fichiers cartographiques (GeoJSON, KML, GPX, shapefile) en annotations de carte |
| `geo_outils.py` | Outils tactiques de carte : conversions de coordonnées (DMS, UTM, MGRS), géodésie, mesures et exports |
| `geo_suivi.py` | Suivi continu des flux de positions lancé depuis l'interface, avec journal et détection de processus vivant |
| `geo_surveillance.py` | Surveillance en arrière-plan transformant les alertes géospatiales en notifications |
| `geo_tuiles.py` | Tuiles de fond de carte OpenStreetMap servies par le serveur avec cache disque |
| `geo_veille.py` | Veille géospatiale continue : réglages, état par table et processus unique de surveillance |
| `geospatial.py` | Moteur géospatial pur : trajectoires, distances, collisions, prévision et géostatistique |
| `graphiques_bi.py` | Bibliothèque de graphiques BI prédéfinis et synchronisation avec la base |
| `graphiques_science.py` | Catalogue de 50 graphiques de data science ajoutés aux graphiques BI prédéfinis |
| `grille.py` | Grille de données type tableur : recherche, filtres, tri et export côté serveur |
| `hierarchie.py` | Hiérarchie d'affichage des tables : table seule, groupe, conteneur, sans doublon |
| `i18n.py` | Internationalisation côté Django : catalogues JSON par langue, traduction et détection de la langue |
| `image_auto.py` | Images automatiques (copie disque) de l'environnement de l'entreprise : réglage, création et liste |
| `import_fichier.py` | Import à froid de fichiers CSV/Excel en table dynamique avec champs et enregistrements |
| `inference.py` | Moteur d'inférence IA piloté par la configuration (prompts, rôles, contraintes) stockée en base |
| `journal_ia.py` | Journal d'entraînement visible : file d'attente, préparation, époques, avertissements et erreurs |
| `kpi.py` | Calcul et suivi des indicateurs KPI, avec notification d'entrée en alerte |
| `logistique.py` | Logistique : tournées de livraison optimisées, flotte et dépôt (module pur numpy) |
| `memoire_decision.py` | Mémoire de décision : stockage de la boucle recommander, décider, mesurer dans des tables ordinaires |
| `mesures.py` | Calcul des mesures agrégées attachées aux widgets BI |
| `metadata.py` | Métadonnées des tables (schéma, description, échantillon limité) fournies au modèle IA |
| `middleware.py` | Middlewares : schéma automatique, langue, erreurs d'API, vues autorisées et authentification par clé API |
| `modele_fantome.py` | Modèle fantôme : réseau de neurones qui pilote l'arbitrage stratégique et se fine-tune seul |
| `nosql_store.py` | Stockage NoSQL des tables, synchronisé avec des fichiers par entreprise |
| `notifications.py` | Création des notifications internes avec relais SMS optionnel |
| `ontologie_3d.py` | Rendu 3D du graphe d'ontologie entièrement côté serveur |
| `ontologie_fiche.py` | Fiche objet consolidée et liste d'objets de l'ontologie |
| `ontologie_requetes.py` | Moteur de requêtes (recherche, exploration, chemins) sur le graphe d'ontologie networkx |
| `ontologie_science.py` | Couche science des données de l'ontologie : types de nœuds, relations et constats d'analyse |
| `portail.py` | Portail de navigation par données liées entre ontologie, tables, dashboards BI, KPI, skills et modèles |
| `qr_secure.py` | Chiffrement des identifiants contenus dans les QR codes, avec clé propre à chaque entreprise |
| `ratelimit.py` | Limitation de débit sans dépendance externe pour les points d'entrée publics (login, inscription, code client) |
| `recommandations.py` | Moteur de recommandations : règles prédéfinies pures appliquées à l'état fusionné de la plateforme |
| `reglages_criteres.py` | Réglages configurables par entreprise des échelles de mesure des critères de décision |
| `reseau_jax.py` | Réseau neuronal du modèle fantôme implémenté avec JAX, Flax et Optax |
| `reseau_neuronal.py` | Réseau neuronal du modèle fantôme : perceptron profond en numpy avec rétropropagation et Adam |
| `routing.py` | Routes WebSocket de l'application engine |
| `securite.py` | Sécurité transversale : chemins média sûrs, URL sûres, service des médias et vue de santé |
| `series_donnees.py` | Séries temporelles, couche données : relie les tables de la plateforme au moteur d'analyse |
| `series_extras.py` | Séries temporelles, exploration étendue : corrélations, atypiques, cycles et autocorrélation (numpy) |
| `series_temporelles.py` | Moteur pur de séries temporelles : estimations, tendances, saisonnalité et validation |
| `skills.py` | Skills : scripts d'analyse générés par l'IA, stockés sur disque et ré-exécutables |
| `sms_mmcli.py` | Envoi de SMS en backend via mmcli (ModemManager) : modems, opérateurs et numéros |
| `statistiques.py` | Moteur statistique pur : descriptives, relations entre variables, inférence et échantillonnage |
| `statistiques_donnees.py` | Statistiques, couche données : relie les tables de la plateforme aux moteurs statistiques purs |
| `statistiques_lois.py` | Statistiques : lois de probabilité et calculs de probabilités (module pur) |
| `strategie.py` | Décision stratégique : arbitrage entre les options de l'utilisateur selon des critères mesurés |
| `tableau_bord_bi.py` | Calcul des widgets et résolution des données des tableaux de bord BI |
| `tasks.py` | Tâches Celery : LLM local, entraînement des modèles IA et génération de documents |
| `tests.py` | Fichier de tests Django vide (squelette) |
| `tests_architecture_reco.py` | Tests de recommandations : règles d'architecture (module pur) |
| `tests_besoins.py` | Tests de la génération d'options depuis un besoin, des critères et de l'arbitrage |
| `tests_cluster.py` | Tests du cluster (validation, secrets, signatures, bascule), sans Django |
| `tests_cluster_django.py` | Tests du cluster touchant Django : routeur de bases, blockchain système, accès à la page |
| `tests_contraintes_ia.py` | Tests des contraintes par algorithme de l'IA (modules purs) |
| `tests_couleur_colonne.py` | Tests de la couleur de colonne (normalisation et rendu) |
| `tests_criteres_passe.py` | Tests des critères reconstruits sans fuite du futur, de l'utilité a priori et des échelles calibrées |
| `tests_decision.py` | Tests du moteur de décision, des alertes et des recommandations |
| `tests_declaration_options.py` | Tests de la déclaration d'options |
| `tests_fantome_construction.py` | Tests de la construction en coulisses du modèle fantôme (observation, plan, apprentissage, interdits) |
| `tests_fantome_onglets.py` | Tests des propositions du modèle fantôme dans les onglets Données et Ontologie |
| `tests_flux_media.py` | Tests de la source navigateur et des archives de flux_media |
| `tests_flux_positions.py` | Tests du décodage des flux de positions (AIS, GPS, ADS-B) et de leur regroupement |
| `tests_fournisseurs_paiement.py` | Tests du noyau fournisseurs_paiement : gabarits, statuts, signature de webhook, secrets masqués |
| `tests_frais_taxes.py` | Tests de la taxe par événement et du prix des services |
| `tests_geo_annotations.py` | Tests des annotations de la carte : validation et mesures |
| `tests_geo_archives.py` | Tests du noyau d'archivage géospatial : écriture en ajout, lecture filtrée, archives abîmées |
| `tests_geo_flux_suivi.py` | Tests du flux de positions suivi : objets et fenêtre réglables, rotation au plafond de lignes |
| `tests_geo_import.py` | Tests de l'import de fichiers géo, de la recherche d'adresse, du géorepérage et de la symbologie |
| `tests_geo_lieu.py` | Tests de geo_lieu : conversion d'un lieu en coordonnées (premier_lieu) |
| `tests_geo_outils.py` | Tests des outils tactiques de la carte : géodésie, coordonnées, mesures, zones, exports |
| `tests_geo_surveillance.py` | Tests de geo_surveillance : formulation et dédoublonnage des alertes |
| `tests_geo_veille.py` | Tests des réglages et de l'état de la veille géospatiale |
| `tests_geospatial.py` | Tests du module géospatial : tuiles, décision, paires élaguées, diagnostic de colonne |
| `tests_hierarchie.py` | Tests de la hiérarchie table, groupe, conteneur (une seule place par élément) |
| `tests_logistique.py` | Tests du moteur logistique et de son moteur stratégique |
| `tests_modele_fantome.py` | Tests du modèle fantôme : réseau, données, entraînement, fichiers |
| `tests_portail.py` | Tests des aides du portail de navigation par données liées |
| `tests_reglages_criteres.py` | Tests des réglages de la mesure des critères : validation, effet, isolation entre entreprises, cache |
| `tests_reseau_jax.py` | Tests de l'équivalence du réseau JAX/Flax/Optax avec la référence numpy |
| `tests_series_temporelles.py` | Tests du moteur de séries temporelles |
| `tests_statistiques.py` | Tests des statistiques : lois, inférence, descriptives, couche de données |
| `tests_strategie.py` | Tests de la décision stratégique |
| `tests_transformation_colonne.py` | Tests de la transformation de colonne par regex |
| `transformation_colonne.py` | Transformation d'une colonne entière par regex (remplacer, extraire, mettre en forme, découper), module pur |
| `urls.py` | Routage des URL de l'application engine (pages, API JSON, modules fusionnés) |
| `urls_blockchain.py` | Routes des endpoints blockchain et paiement des données |
| `urls_cluster.py` | Routes de la page super-admin Cluster |
| `urls_paiement.py` | Routes du système de paiement USSD |
| `urls_wallet.py` | Routes du wallet FCFA |
| `usabilite.py` | Test d'utilisabilité statistique : collecte d'événements, score SUS, intervalles de confiance, API |
| `ussd_payment.py` | Paiement mobile USSD : séquences, surveillance passive des dépôts, tarification des services |
| `views_blockchain.py` | Endpoints de paiement des données et registre blockchain |
| `views_cluster.py` | Page super-admin Cluster : nœuds d'écriture, de lecture et de secours, configuration, ping |
| `views_couleur.py` | Couleur de colonne : palette et application aux calculs, rapports, skills et analyses |
| `views_fournisseurs.py` | Endpoints des fournisseurs de paiement interchangeables : config, dépôt, vérification, webhook |
| `views_geo.py` | Page carte de géolocalisation et API d'analyse, de simulation et de flux de positions |
| `views_media.py` | Page et API des flux média temps réel (micro, caméra, diffusion, capture, enregistrement) |
| `views_paiement.py` | Endpoints API du paiement USSD : opérateurs, séquences, vérification de numéro, services payants |
| `views_series.py` | Page et API d'analyse des séries temporelles dans le châssis du dashboard BI |
| `views_statistiques.py` | Page et API des statistiques (descriptives, tests, probabilités) dans le châssis du dashboard BI |
| `views_transformation.py` | Endpoints de transformation de colonne par regex : aperçu, application, dérivation, annulation |
| `views_wallet.py` | Endpoints API du wallet : solde, recharge, transfert, retrait, taux de change et frais |
| `visualization.py` | Génération de graphiques (base64) et cartes géographiques à partir des résultats |
| `wallet.py` | Wallet FCFA : caisse de l'entreprise, frais, conversion, transferts et retraits |
| `worker_auto.py` | Démarrage automatique du worker Celery local et diagnostic de la file d'attente |
| `ws_notify.py` | Point d'entrée unique des notifications WebSocket vers les consumers |

### `engine/ia_integration` (5 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Exporte les modules d'intégration IA depuis ses sous-modules |
| `_header.py` | En-tête de la greffe entre les tables dynamiques et le module externe IA |
| `_part_001.py` | Intégration IA : vectorisation de texte, entraînement de modules et compatibilité des colonnes d'entrée/sortie |
| `_part_002.py` | Intégration IA : résolution des jeux de données, validations de modèle et callbacks de progression/pause |
| `_part_003.py` | Intégration IA : validation de configuration, fine-tuning sur nouvelles lignes et lancement d'entraînement |

### `engine/management` (1 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Marqueur de paquet Python |

### `engine/management/commands` (10 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Marqueur de paquet Python |
| `ajouter_modele_ia.py` | Commande : ajoute un type de modèle DL/ML au Trainer depuis un script |
| `cluster.py` | Commande : gestion du cluster en ligne de commande (état, sonde, bascule) |
| `envoyer_sms_table.py` | Commande : envoie un SMS à toutes les lignes d'une table ayant une valeur de contact |
| `extraire_js_css.py` | Commande : extrait le JavaScript et le CSS des templates (enveloppe du script d'extraction) |
| `modele_fantome.py` | Commande : maintenance du modèle fantôme (état, entraînement) |
| `relancer_suivis.py` | Commande : relance les suivis de positions interrompus |
| `sauvegarder.py` | Commande : sauvegarde cohérente base de données + médias avec rotation |
| `suivre_flux_positions.py` | Commande : suit en continu une source de positions (AIS, GPS, ADS-B) et l'écrit dans une table |
| `veille_geospatiale.py` | Commande : veille géospatiale en arrière-plan sur toutes les tables de positions |

### `engine/migrations` (26 fichiers)

| Fichier | Rôle |
|---|---|
| `0001_graphique_demande.py` | Migration : recréation du modèle GraphiqueDemande |
| `0002_nosql_gin_index.py` | Migration : index GIN sur les valeurs JSON des enregistrements NoSQL |
| `0003_membre_permissions_fines.py` | Migration : permissions fines (tables autorisées, champs masqués) des membres d'entreprise |
| `0004_audit_enrichi.py` | Migration : champs structurés enrichissant le journal d'audit |
| `0005_membre_relations_masquees.py` | Migration : relations masquées par membre d'entreprise |
| `0006_modele_ia_visible_client.py` | Migration : visibilité client par modèle IA |
| `0007_fusion_formule_et_fin_denaturation.py` | Migration : cellule fusionnée typable (formule) et nouvelle définition de la dénaturation |
| `0008_fusion_ancrage_enregistrements.py` | Migration : ancrage des fusions de cellules sur les enregistrements |
| `0009_fusion_ancrage_repli_chronologique.py` | Migration : repli chronologique pour l'ancrage des fusions de cellules |
| `0010_modules_prophet_scipy.py` | Migration : ouverture des modules prophet et scipy aux scripts et graphiques BI |
| `0011_notifications_recommandations.py` | Migration : types de notification des recommandations et mémoire anti-doublon |
| `0012_reglages_criteres.py` | Migration : réglages de mesure des critères par entreprise |
| `0013_widget_bi_kpi.py` | Migration : KPI comme widgets du canevas BI |
| `0014_cle_api_jeton_profil.py` | Migration : jeton API personnel visible sur la page profil |
| `0015_modele_ia_pause_finetune.py` | Migration : pause/reprise et jalon de fine-tuning des modèles IA |
| `0016_kpi_objectif_atteint.py` | Migration : notification d'objectif KPI atteint et anti-doublon |
| `0017_journal_transformation_colonne.py` | Migration : journal des transformations de colonne avec annulation |
| `0018_notifications_geo.py` | Migration : types de notification géospatiale (rapprochement, collision prévue) |
| `0019_mise_en_page_police_pied.py` | Migration : police, pied de page et numérotation des documents |
| `0020_blocsysteme.py` | Migration : blockchain système du super-administrateur |
| `0021_couleur_colonne.py` | Migration : couleur des colonnes de tables dynamiques |
| `0022_couleur_widget_bi.py` | Migration : couleur des cartes de la page BI |
| `0023_couleurs_etendues.py` | Migration : couleurs étendues (calculs, rapports IA, nœuds d'ontologie) |
| `0024_couleurs_analyse.py` | Migration : couleurs des cartes d'analyse IA |
| `0025_couleurs_retirees.py` | Migration : mémoire des couleurs de colonnes supprimées |
| `__init__.py` | Marqueur de paquet Python |

### `engine/models` (7 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Réexporte les modèles Django répartis dans les sous-modules |
| `_header.py` | En-tête des modèles : principes du moteur unique à tables dynamiques |
| `_part_001.py` | Modèles : entreprise, membres, clés API, groupes, conteneurs, tables dynamiques, partages et fusions |
| `_part_002.py` | Modèles : champs, enregistrements, valeurs, liens, notifications, demandes d'agent, rapports et skills |
| `_part_003.py` | Modèles : configuration IA, signatures, journal d'audit et documents générés |
| `_part_004.py` | Modèles : modèles IA, inférences, formules de calcul, ontologie et générations |
| `_part_005.py` | Modèles : mesures et KPI BI, jetons, connexions externes, imports, blockchain, wallet et paiements |

### `engine/ontologie` (5 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Exporte les fonctions de construction du graphe d'ontologie |
| `_header.py` | En-tête du graphe d'ontologie des données de l'entreprise (cartographie construite à la volée) |
| `_part_001.py` | Ontologie : provenance des tables et enrichissement des relations entre modules |
| `_part_002.py` | Ontologie : construction du graphe depuis les tables, relations et modules |
| `_part_003.py` | Ontologie : graphe manuel, métriques, couleurs personnalisées et export JSON |

### `engine/paiements_carte` (7 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Paiements par carte/PayPal via django-payments, application optionnelle |
| `apps.py` | Configuration de l'application paiements_carte |
| `models.py` | Modèle Paiement de l'application paiements_carte |
| `services.py` | Service de création de paiement carte |
| `signals.py` | Signaux django-payments : crédit idempotent du wallet ou échec selon l'état du paiement |
| `urls.py` | Routes de l'application paiements_carte (page de paiement par référence) |
| `views.py` | Vue de paiement par carte : page de paiement du dépôt via django-payments |

### `engine/paiements_carte/templates/paiements_carte` (1 fichiers)

| Fichier | Rôle |
|---|---|
| `payer.html` | Template de la page de paiement par carte |

### `engine/reports` (6 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Façade du paquet de génération de rapports : réexporte les sous-modules |
| `_header.py` | En-têtes, imports et utilitaires communs de la génération de rapports PDF et CSV |
| `_part_001.py` | Rapports PDF : bandeau d'entreprise, signatures, cachet et génération du rapport principal |
| `_part_002.py` | Rapports PDF : blocs de pied, cachet, signatures et rendu des documents à blocs configurables |
| `_part_003.py` | Rapports PDF : listes de tables, fiches employés, cartes d'agents et KPI de table |
| `_part_004.py` | Rapports PDF : dashboard BI, fusions, listes de table, graphe d'ontologie et statistiques descriptives |

### `engine/scripts` (2 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Marqueur de paquet Python des scripts de maintenance |
| `extraire_js_css_templates.py` | Script de maintenance extrayant le JS et le CSS inline des templates vers des fichiers statiques |

### `engine/static/engine/css` (1 fichiers)

| Fichier | Rôle |
|---|---|
| `app.css` | Feuille de style principale de l'interface, cloisonnée par page |

### `engine/static/engine/js` (26 fichiers)

| Fichier | Rôle |
|---|---|
| `annotations_carte.js` | Annotations de la carte de géolocalisation : points, trajectoires et zones dessinés par l'utilisateur |
| `client_1.js` | Script de la page client : animation d'intro et interface du portail client |
| `cluster.js` | Page super-admin Cluster : édition de la configuration du cluster via l'API |
| `dashboard_bi_1.js` | Script du dashboard BI : active le mode lecture seule pour les partages |
| `fiche_objet.js` | Bouton Fiche réutilisable affichant la fiche consolidée d'un objet de l'ontologie |
| `geo_calques.js` | Carte de géolocalisation : calques, recherche d'adresse et import |
| `geo_outils.js` | Outils tactiques de la carte : coordonnées (DMS, UTM, MGRS), tracé mesuré et matrices |
| `geolocalisation.js` | Carte de géolocalisation en canvas 2D sans dépendance, affichée dans le dashboard |
| `grille_tableur.js` | Grille de données façon tableur : clavier, presse-papiers, annulation et agrégats de sélection |
| `icones.js` | Icônes symboliques Adwaita remplaçant les emojis dans l'interface (fichier généré) |
| `index_1.js` | Script principal de la page d'index : tables, grille, types de champs et interface générale |
| `index_2.js` | Page d'index : animation d'intro et initialisation de l'interface |
| `index_3.js` | Infobulles de guide affichées au survol des éléments portant data-guide |
| `index_4.js` | Page d'index : reprise des tâches actives à la reconnexion |
| `index_5.js` | Page d'index : compteur de tokens IA |
| `index_7.js` | Connexion à une base externe et groupes de tables : interface des endpoints API |
| `login_1.js` | Page de connexion : liste des entreprises et liens de connexion client |
| `login_2.js` | Page de connexion : compte à rebours de la double authentification |
| `logistique.js` | Logistique sur la carte : tournées optimisées calculées par le serveur et dessinées en trajectoires |
| `notifications_cloche.js` | Cloche de notifications : pastille de non-lues et liste déroulante des plus récentes |
| `selecteur_couleur.js` | Sélecteur de couleur partagé entre les pages de l'interface |
| `series_temporelles.js` | Page Séries temporelles dans le châssis du dashboard BI |
| `sidebar_toggle.js` | Bascule de la barre latérale des pages Ontologie et BI |
| `statistiques.js` | Page Statistiques du dashboard BI : choix des tables et affichage des calculs serveur |
| `telechargement.js` | Téléchargement unique des fichiers générés par le serveur (PDF, ZIP) via fetch et blob |
| `usabilite.js` | Test d'utilisabilité : mesure du temps par page et des actions de l'utilisateur |

### `engine/templates/engine` (29 fichiers)

| Fichier | Rôle |
|---|---|
| `_ussd_verif_etapes.html` | Fragment de template : étapes de vérification USSD |
| `acces_client.html` | Template de la page d'accès client |
| `blockchain.html` | Template de la page Blockchain de l'entreprise |
| `blockchain_config.html` | Template de la page de configuration de la blockchain |
| `client.html` | Template du portail client |
| `cluster.html` | Template de la page Cluster |
| `configuration_documents.html` | Template de la page de configuration des documents |
| `dashboard_bi.html` | Template du tableau de bord BI d'une table |
| `employes.html` | Template de la page Employés |
| `geolocalisation.html` | Template de la page de géolocalisation d'une table |
| `ia.html` | Template de la page IA |
| `index.html` | Template de la page principale (index) |
| `inscription.html` | Template de la page d'inscription |
| `login.html` | Template de la page de connexion |
| `login_verification.html` | Template de la page de vérification de connexion (double authentification) |
| `notifications.html` | Template de la page Notifications |
| `ontologie.html` | Template de la page Ontologie |
| `page_simple.html` | Template de base des pages simples |
| `paiement_client.html` | Template de la page de paiement client |
| `paiement_config.html` | Template de la page de configuration des paiements |
| `partages_agents.html` | Template de la page des partages entre agents |
| `profile.html` | Template de la page de profil |
| `recommandations.html` | Template de la page Recommandations |
| `series_temporelles.html` | Template de la page Séries temporelles |
| `sms.html` | Template de la page SMS |
| `statistiques.html` | Template de la page Statistiques |
| `taches.html` | Template de la page Tâches |
| `usabilite.html` | Template de la page Usabilité |
| `wallets_clients.html` | Template de la page des portefeuilles clients |

### `engine/templates/engine_pages/configuration_documents` (3 fichiers)

| Fichier | Rôle |
|---|---|
| `ia.html` | Template de configuration des documents : section IA |
| `systeme.html` | Template de configuration des documents : section Système |
| `table.html` | Template de configuration des documents : section Table |

### `engine/templates/engine_pages` (1 fichiers)

| Fichier | Rôle |
|---|---|
| `flux_media.html` | Template de la page de flux média |

### `engine/templates/engine_pages/index` (3 fichiers)

| Fichier | Rôle |
|---|---|
| `calculs.html` | Template de la page Calculs de l'index |
| `generateur-doc.html` | Template de la page Générateur de documents de l'index |
| `rapport-ia.html` | Template de la page Rapport IA de l'index |

### `engine/templatetags` (2 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Marqueur de paquet Python des balises de template |
| `i18n_extras.py` | Balises de template {% t %} et {% tf %} exposant l'internationalisation aux templates HTML |

### `engine/views` (13 fichiers)

| Fichier | Rôle |
|---|---|
| `__init__.py` | Paquet des vues : réexporte les modules _header et _part_001 à _part_011 |
| `_header.py` | Vues engine, en-tête : imports communs et utilitaire d'erreur JSON pour les PDF |
| `_part_001.py` | Vues engine, partie 1 : partages inter-agents, recherche d'entreprise, contrôles d'accès |
| `_part_002.py` | Vues engine, partie 2 : structure et modification de tables, lignes, recherche QR, export PDF |
| `_part_003.py` | Vues engine, partie 3 : export tableur, formules de calcul, tables et lignes de calcul |
| `_part_004.py` | Vues engine, partie 4 : couches d'ontologie, exploration, fiches et portail ontologique |
| `_part_005.py` | Vues engine, partie 5 : widgets et KPI du tableau de bord BI, édition et suppression de lignes, reçus PDF |
| `_part_006.py` | Vues engine, partie 6 : lancement de demandes, scripts, PDF, skills de table, photo de profil |
| `_part_007.py` | Vues engine, partie 7 : cartes ZIP, clôture de cycle, images auto, clés API, permissions, export employés |
| `_part_008.py` | Vues engine, partie 8 : configuration des documents, signatures, génération de documents |
| `_part_009.py` | Vues engine, partie 9 : modèles IA (entraînement, pause, fine-tuning, inférence) et statut des tokens |
| `_part_010.py` | Vues engine, partie 10 : partage de cellule, export du résumé général, formules de champ/ligne, fusions |
| `_part_011.py` | Vues engine, partie 11 : tâches planifiées (création, scripts, exécution) et notifications |
