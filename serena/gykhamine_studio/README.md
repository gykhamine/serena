# Serena - IDE Visuel & Moteur IA pour Developpement Multi-Stack

**Historique des modifications** : voir [CHANGELOG.md](CHANGELOG.md). Ce fichier décrit l'état actuel du projet.

Une application GTK4 complete pour le developpement, la maintenance et la generation de code assistee par IA. Supporte Python, Django, C/C++, JavaScript/TypeScript, HTML/CSS, JSON, Logique Metier, et integration de LLMs locaux.

---

## Table des Matieres

1. [Architecture Globale](#architecture-globale)
2. [Structure des Fichiers](#structure-des-fichiers)
3. [Modules Principaux](#modules-principaux)
4. [Systeme de Representations Intermediaires (IR)](#systeme-de-representations-intermediaires-ir)
5. [Moteur IA & Integrations](#moteur-ia--integrations)
6. [Widgets & Interface Graphique](#widgets--interface-graphique)
7. [Systeme de Plugins](#systeme-de-plugins)
8. [Configuration & Environnement](#configuration--environnement)
9. [Base de Donnees](#base-de-donnees)
10. [Taches Courantes de Developpement](#taches-courantes-de-developpement)
11. [Debogage & Maintenance](#debogage--maintenance)
12. [Documentation du projet](#documentation-du-projet)

---

## Architecture Globale

Serena = Application GTK4 pour developement et maintenance assiste par IA

```
Entree Utilisateur (app.py)
    |
    +-> Moteur IA (ai_engine.py)
    |   |
    |   +-> LLM local (Ollama/LocalAI)
    |   +-> Whisper (reconnaissance vocale)
    |   +-> TTS (synthese vocale)
    |
    +-> Parseur Universel (parser.py)
    |   |
    |   +-> Python, HTML, CSS, JS, C++, Rust, Logic
    |
    +-> Representations Intermediaires (IR)
    |   |
    |   +-> html_ir.py, css_ir.py, js_ir.py
    |   +-> logic_ir.py, native_ir.py, import_ir.py
    |
    +-> Configuration (config.py)
    |   |
    |   +-> Env, Workarounds GTK, Options globales
    |
    +-> Persistance (database.py)
    |   |
    |   +-> SQLite: projets, config, historique, cache
    |
    +-> Interface Graphique (widgets/ + styles.py)
    |   |
    |   +-> 100+ widgets specialises
    |   +-> Editeurs (logic, html, css, js, native)
    |   +-> Constructeurs visuels (Django, JS, CSS)
    |   +-> Dialogues IA
    |
    |
    +-> Tests (tests/)
        |
        +-> Tests unitaires IR, operations, analyzers
```

---

## Structure des Fichiers

### Fichiers Principaux (Racine)

```
app/                        - Application GTK4 principale (package : core.py + 6 mixins, voir « Scission des gros fichiers »)
ai_engine/                  - Moteur IA & integrations LLM (package : 10 fichiers par fonctionnalite)
parser.py (94 KB)           - Parseur universel
config.py (59 KB)           - Configuration & environnement
database.py (55 KB)         - Persistance SQLite
styles.py (56 KB)           - Generation CSS & themes (sombre ; le thème blanc en est dérivé par styles_unifie.py et suit le thème du système)
logic_ir.py (74 KB)         - IR pour logique metier
html_ir.py (22 KB)          - IR pour HTML/DOM
css_ir.py (5.5 KB)          - IR pour CSS
js_ir.py (29 KB)            - IR pour JavaScript
native_ir.py (45 KB)        - IR pour C/C++/Rust
callable_operation.py       - Abstraction operation callable
graph_compiler.py           - Compilateur graphe
async_utils.py              - Utilitaires async
event_bus.py                - Bus evenements
dialog_manager.py           - Gestionnaire dialogues
watcher.py                  - Watcher fichiers/projets
updater.py                  - Systeme mise a jour
terminal_tty.py             - Controle terminal
terminal_emu.py             - Émulation de terminal xterm/VT100 (grille d'écran, séquences, clavier, souris, collage, curseur clignotant, caractères larges sur 2 colonnes) partagée par terminal_tty.py et le terminal principal (widgets/terminal_panel.py : programmes plein écran, contenus dans l'espace de l'onglet)
notebook_core.py             - Notebook natif sans GTK : lecture/écriture .ipynb (nbformat 4, compatible Jupyter), noyau ipykernel (jupyter_client), aplatissement Markdown/sorties en blocs, exports PDF (ReportLab) et DOCX (python-docx) qui partagent les mêmes blocs que l'écran ; widgets/notebook_view.py = interface GTK (cellules code/Markdown/brut, In/Out, modes commande/édition et raccourcis Jupyter, images, graphiques matplotlib, tableaux) ; page de garde éditable (widgets/notebook_cover.py, rangée dans les métadonnées du .ipynb), modèle de rapport d'étude data, sommaire et listes des figures/tableaux dans les exports ; aspect du rapport (widgets/notebook_style.py : polices installées sur le système, taille, couleurs, aspects prédéfinis, rangé dans gs_style) et Markdown avec HTML en ligne comme Jupyter (couleurs, polices, tailles, alignements, liens, images), repris à l'identique à l'écran, en PDF et en DOCX, qui n'incluent pas le code des cellules (réglage « inclure le code ») ; bouton « Notebook natif » de la barre système et ouverture des .ipynb depuis l'explorateur (le bouton « Notebook » historique lance toujours Jupyter)
presentation_core.py         - Présentations et motion design sans GTK : modèle JSON (.gspres, positions en % de la diapositive, donc le même plan en ordinateur 16:9 et en mobile portrait 9:16), rendu Pillow (texte riche avec puces et numéros, image, forme, tableau, graphique histogramme/courbes/secteurs ; animations fondu, glissement, zoom ; transitions fondu/poussée), exports PowerPoint (python-pptx, animations d'entrée et transitions natives, avance automatique), images PNG et MP4 (MoviePy, sinon FFmpeg directement ; musique de fond ; voix par diapositive, musique baissée sous la voix) ; widgets/presentation_studio.py = interface GTK (liste de diapositives, aperçu et lecture, édition comme dans PowerPoint : sélection simple ou multiple, déplacement et redimensionnement à la souris (Maj = droit ou proportions, Alt = sans magnétisme), guides, alignement, répartition, rotation à la souris (tous les éléments, tableaux et graphiques compris ; Maj = pas de 15° ; dans PowerPoint un tableau ou graphique tourné devient une image qui garde ses données pour le studio), groupes imbriqués (double-clic = un seul membre), mise en forme par case, ligne ou colonne des tableaux, notes de l'orateur, annuler/rétablir, couper/copier/coller/dupliquer y compris entre diapositives, Suppr, flèches (Maj = 5 %), Ctrl+Z/Y/C/X/V/D/G/A/S, Pg préc./suiv., frise de temps des animations, exports) ; widgets/presentation_canvas.py = aperçu à la souris et frise ; widgets/presentation_voice.py = enregistrement de la voix au micro (PyAudio) ; la voix d'une diapositive (importée : tout format lisible par PyDub/FFmpeg, converti en WAV dans work_dir/presentation_voix ; ou enregistrée) s'entend en lecture complète et dans le MP4, jamais dans le fichier PowerPoint ; presentation_edit.py = logique d'édition sans GTK ; bouton « Présentations » de la barre d'activité ; ouverture et enregistrement directs des .gspres et des .pptx depuis l'explorateur (un .pptx est importé : texte riche, images, formes pleines, tableaux, graphiques, groupes, fond, animations d'entrée, transition et avance automatique ; objets incorporés, médias, traits et graphiques d'autres types non pris en charge et signalés ; l'original est gardé une fois en `.original.pptx`) ; paquets pip : `pillow`, `numpy`, `python-pptx`, `moviepy` (ou la commande `ffmpeg`) ; une bibliothèque absente est nommée dans le message. Tests : `tests/test_presentation_core.py`, `tests/test_presentation_edit.py`
terminal_readline.py        - Raccourcis d'un terminal Linux pour le champ de saisie du terminal principal (édition readline Ctrl+A/E/K/U/W/Y…, complétion Tab, recherche Ctrl+R, dernier argument Alt+.), logique pure testée hors GTK ; branchée par widgets/terminal_panel.py (avec Ctrl+C = ^C, onglets Ctrl+Maj+T/W, défilement Maj+PgHaut/PgBas, Ctrl+Maj+C/V)
url_links.py                  - URL cliquables d'un terminal (ouverture dans le navigateur intégré)
deploy_guide_data.py          - Assistant de déploiement : étapes, liens et commandes à copier pour PythonAnywhere, Render, Hostinger (VPS), Railway, Fly.io, DigitalOcean et Heroku (sans GTK, testé dans tests/test_deploy_guide.py)
process_registry.py           - Registre des processus lancés (terminal, scripts, panneau de contrôle, fenêtres tty) : liste et arrêt en un clic
i18n.py                     - Internationalisation
remote_fetch.py             - Telechargement distant
python_environment_analyzer.py  - Analyse environnement
block_devices.py            - Gestion peripheriques (noms de partitions, points de montage, montage/demontage)
import_ir.py                - IR pour imports
gy_*.py                     - Modules specialises
project_update_server.py    - Serveur mises a jour
```

### Repertoires

```
widgets/                    - Interface graphique (100+ fichiers)
├── block_editor_view.py    - Editeur principal blocs
├── block_list_shell.py     - Gestionnaire liste blocs
├── control_panel/          - Panneau controle (package : panel.py + 23 mixins par fonctionnalite)
├── project_dashboard.py    - Tableau de bord (109 KB, 6 onglets)
├── ontology_graph_widget.py - Graphe d'ontologie interactif (networkx + pyvis, WebView)
├── file_panel/             - Explorateur fichiers (package : panel.py + 2 mixins + scan + « Ouvrir avec »)
├── terminal_panel.py       - Terminal integre (champ de saisie de texte long : plusieurs lignes collables ; onglets ; programmes plein écran émulés)
├── process_manager_button.py - Gestionnaire de processus du terminal (liste en cours/terminés, arrêt en un clic)
├── activity_bar.py         - Sidebar
│
├── Django Support (15 fichiers)
│   ├── django_models_dialog.py
│   ├── django_forms_dialog.py
│   ├── django_views_builder_dialog.py
│   ├── django_templates_dialog.py
│   ├── django_admin_builder_dialog.py
│   ├── django_migrations_dialog.py
│   └── django_*_analyzer.py
│
├── Editeurs de Code
│   ├── logic_editor_widget.py       (62 KB)
│   ├── html_editor_widget.py
│   ├── css_editor_widget.py
│   ├── js_editor_widget.py
│   └── native_editor_widget.py
│
├── Constructeurs Visuels
│   ├── universal_builder_dialog.py  (89 KB)
│   ├── django_forms_dialog.py
│   ├── js_builder_dialog.py
│   ├── css_builder_dialog.py        (18 KB)
│   └── readme_builder_dialog.py
│
└── Autres (50+ fichiers)
    ├── Securite & Reseau
    ├── Configuration & Outils
    ├── Catalogues
    ├── Gestionnaires specialises

legal/                      - Ressources legales
├── __init__.py
└── terms_of_use.json

scripts/                    - Scripts utilitaires
└── prepare_tor_env.py

tests/                      - Tests unitaires
├── test_callable_operation_roundtrip.py
├── test_html_ir_content_nesting.py
└── test_python_environment_analyzer.py

base_projects/              - Projets de base
└── agentgy/
```

---

## Modules Principaux

### 1. app/ - Application GTK4 Principale (package, ex-app.py)

**Classe**: `GykhamineStudioApp(Adw.Application)`

**Responsabilites**:
- Initialisation GTK4/Libadwaita
- Gestion fenetre principale & dialogues
- Event loop principal
- Integration systeme (drag-drop, clipboard)

**Setup Critique**:
```
ensure_root_session_env()              - Env session graphique
install_global_fullscreen_patch()      - Fullscreen natif GTK4
force_software_renderer_workaround()   - Workaround GPU (cairo, Wayland natif)
disable_recent_files_tracking()        - Securite
```

**Dialogues Integres**:
- AIModificationDialog - Modification code par IA
- AIExplainDialog - Explication code
- LlamaSetupDialog - Configuration Llama
- WhisperSetupDialog - Configuration Whisper
- CrispTTSSetupDialog - Configuration TTS
- FileAIGeneratorDialog - Generation fichiers
- ProjectGeneratorDialog, etc. (GitManagerDialog « mini GitHub » supprimé le 2026-09-20)

**Tache Courante**: Ajouter action menu

```python
# 1. Setup action dans _setup_actions()
action = Gio.SimpleAction.new("action-name", None)
action.connect("activate", self._on_action_name)
self.add_action(action)

# 2. Ajouter entree menu
menu.append("Nom Visible", "app.action-name")

# 3. Implementer callback
def _on_action_name(self, *args):
    # ...
```

---

### 2. ai_engine/ - Moteur IA (package, ex-ai_engine.py)

**Classe Principale**: `BlockAIEngine`

**Capacites**:
- Integration LLM locaux (Ollama, LocalAI, autres)
- Reconnaissance vocale (Whisper)
- Synthese vocale (Crisp TTS, Google, local)
- Modification code assistee par IA
- Explication code
- Generation code de fichiers
- Generation commandes shell
- Analyse logs avec IA

**Configuration LLM**:
```python
cfg = {
    "ai_enabled": True,
    "ai_backend": "ollama",           # Backend IA
    "ai_model_name": "mistral",       # Modele telecharge
    "ai_server_host": "127.0.0.1",    # Hote
    "ai_server_port": 11434,          # Port
    "ai_timeout": 12000,              # Timeout ms
    "ai_temperature": 0.3             # Determinisme
}
```

**Methodes Principales**:
- `modify_block_with_ai(ir_block, prompt, cfg)` - Modification
- `explain_block_with_ai(ir_block, language, cfg)` - Explication
- `generate_file_with_ai(file_type, description, cfg)` - Generation
- `generate_cmd_with_ai(description, os_type, cfg)` - Shell command
- `analyze_logs_with_ai(logs, context, cfg)` - Analyse logs

**Tache Courante**: Ajouter nouvelle capacite IA

```python
# 1. Ajouter methode BlockAIEngine
def nouvelle_capacite_with_ai(self, ir_block, cfg):
    prompt = self._build_prompt(ir_block, "template")
    payload = {"model": cfg["ai_model_name"], "messages": [...]}
    response = _moteur_inference_appel(cfg, payload)
    return self._parse_response(response)

# 2. Creer Dialogue UI (template AIExplainDialog)
class NouveauCapaciteDialog(Gtk.Window):
    def __init__(self, ir_block, engine):
        # Setup UI
        # Bouton "Generer" -> engine.nouvelle_capacite_with_ai()

# 3. Integrer dans app.py
action.connect("activate", lambda *a: NouveauCapaciteDialog(...).present())
```

---

### 3. parser.py - Parseur Universel (94 KB)

**Role**: Convertir code source <-> IR (Representations Intermediaires)

**Formats Supportes**:
- Python (fonctions, classes, decorateurs)
- HTML/DOM (elements, attributs, contenu)
- CSS (selecteurs, declarations, nested)
- JavaScript/TypeScript (fonctions, classes, types)
- C/C++/Rust (fonctions, structs, types)
- JSON (une paire d'objet ou un element de tableau = un bloc, via Tree-sitter ; diagnostic de la ligne : virgule oubliee, syntaxe invalide)
- Logique metier (workflows, conditions, actions)

**Flux Parsing**:
```
Source Code
    |
    v
parse_python() / parse_html() / etc.
    |
    v
AST/Tree Interne
    |
    v
Conversion -> IR Object (dict)
    |
    v
Retour a widget pour edition
```

**Classes Clés** (Dict-based IR):
```python
# Exemple IR Python
ir_function = {
    "type": "function",
    "name": "ma_fonction",
    "args": [{"name": "x", "type": "int"}],
    "body": [/* statements */],
    "decorators": [],
    "docstring": "..."
}

# Exemple IR HTML
ir_html = {
    "type": "element",
    "tag": "div",
    "attrs": {"class": "container", "id": "main"},
    "children": [/* nested elements */],
    "content": "Text content"
}
```

**Tache Courante**: Ajouter support nouveau langage

```python
# 1. Creer parse_nouveaulang(source) -> dict
def parse_nouveaulang(source_code: str) -> dict:
    ast = tokenize_et_analyser(source_code)
    ir = convert_ast_to_ir(ast)
    return ir

# 2. Creer render_nouveaulang(ir) -> str (inverse)
def render_nouveaulang(ir: dict) -> str:
    return generate_code(ir)

# 3. Enregistrer dans widget appropriate
# widgets/nouveaulang_editor_widget.py ou creer nouveau IR type
```

---

### 4. config.py - Configuration Centralisee (59 KB)

**Role**: Configuration globale, env, workarounds GTK

**Cles de Configuration Principales**:
```python
cfg = {
    # Projet
    "project_name": str,
    "project_root": Path,
    "work_dir": str,
    
    # IA & LLM
    "ai_enabled": bool,
    "ai_backend": str,           # "ollama" | "localai"
    "ai_model_name": str,        # ex: "mistral"
    "ai_server_host": str,
    "ai_server_port": int,
    
    # Audio
    "whisper_server_url": str,   # Reconnaissance vocale
    "tts_engine": str,           # "crisp" | "google" | local
    "tts_voice": str,
    "tts_language": str,
    
    # Affichage
    "theme": str,                # "light" | "dark"
    "renderer": str,             # "software" | "hardware"
    "fullscreen": bool,
    
    # Securite
    "use_tor": bool,
    "tor_port": int,
    
    # Developpement
    "debug_mode": bool,
    "log_level": str
}
```

**Fonctions Principales**:
- `ensure_root_session_env()` - Setup env GTK pour root
- `force_software_renderer_workaround()` - Workaround GPU Linux (Wayland natif)
- `install_global_fullscreen_patch()` - Patch fullscreen GTK
- `disable_recent_files_tracking()` - Securite
- `apply_work_dir(work_dir)` - Setter repertoire travail (cree l'arborescence `WORK_SUBDIRS`, redirige `tempfile`/`TMPDIR` vers `<work_dir>/temp`)
- `derive_work_dir_paths(work_dir)` - Deriver chemins (db, logs, plugins, docker, redis, nfs, nginx, coturn, sauvegardes PostgreSQL, modeles)
- `work_subdir(nom, *parties)` - Chemin `<work_dir>/<nom>/...` (cree) : point de passage UNIQUE de toute sortie du logiciel
- `start_in_work_dir(dialog, nom, *parties)` - Dossier de depart d'un `Gtk.FileDialog` dans son sous-dossier du dossier de travail
- `install_work_dir_dialogs()` - Selecteurs de fichiers ouverts par defaut dans le dossier de travail (enregistrer -> `exports/`)
- `get_projects_root(work_dir)` - Racine projets

**Sorties du logiciel = dossier de travail** : tout ce que le logiciel produit est range sous `<work_dir>/`, un dossier par nature :
`db/` `logs/` `models/` `plugins/` `projects/` `docker/` `automation/` `local/` `browser/` (etat) ; `exports/` (rapports PDF/texte, schemas, URLs,
chiffrement, desassemblage) `captures/` (QR, Wireshark) `archives/` `gyboard/` `downloads/` (navigateur, dnf, pip) `backups/postgres/` ;
`redis/` `nfs/` `nginx/` `coturn/` `servers/` `notebook/` (services) ; `temp/` (tous les fichiers temporaires). `conf/` (`.conf`, `.nav`, listes `*.txt`, `last_startup_paths.json`) et `env/` (`.env` ecrit par la page de configuration) sont aussi ecrits dans le dossier de travail ;
le `.env` livre dans `<logiciel>/env/` reste lu au demarrage (il peut fixer `GSC_WORK_DIR`, dossier de depart ou est cherche le dernier choix). Il peut aussi lister des disques a monter AVANT toute lecture de chemin (`GSC_VOLUME_MOUNTS=["UUID=...", {"id": "LABEL=...", "point": "/srv/..."}]`, identifiant seul = monte sur `/run/media/gy/GY` ; `GSC_PG_DEVICE` sur `GSC_PG_MOUNT_POINT`) : `config.mount_env_volumes` les monte au demarrage (un disque DEJA monte n'est jamais remonte : son chemin reel, trouve par `findmnt`, est relie au point attendu par un lien symbolique, le point de montage restant fixe ; jusqu'a 15 s d'attente si le disque n'est pas encore apparu, `sudo -n`, jamais interactif, aucun dossier fantome laisse en cas d'echec) puis a chaque passage de l'automatisation de demarrage. Exceptions voulues :
`text_scale` (reglage d'accessibilite valable des l'ecran de demarrage), extraction `.gyboard` dechiffree en RAM (`/dev/shm`, volontairement sans trace disque),
fichiers de session d'un autre utilisateur (`shell_state`, `/tmp`) et installations systeme (`/etc`, `/var/lib/tor`, extensions GNOME).
- `mount_volume_at(device_path, mount_point)` - Montage

Plugins (`widgets/plugin_install.py`, `widgets/plugin_loader.py`) : chaque plugin vit dans son propre dossier de `plugins/`, ce qui permet des plugins complexes en plusieurs modules. Un fichier `plugin.json` à la racine du dossier signale que c'est un plugin (`{"name": "Mon outil", "main": "plugin.py"}` ; `main` facultatif si le point d'entrée s'appelle `plugin.py` ou `main.py`). Trois façons d'installer, activation immédiate : un fichier `.py` seul (son dossier est créé automatiquement), un dossier (copié tel quel), une archive `.zip` (décompressée). Un nom déjà pris devient `<nom>_2` : jamais d'écrasement. Les modules d'un plugin s'importent en absolu (`import mon_module`) ; leur dossier est ajouté à `sys.path`, donc des noms de modules distincts d'un plugin à l'autre. Désinstaller supprime le dossier entier. Les anciens plugins (fichiers `.py` à la racine de `plugins/`) fonctionnent toujours.

**Tache Courante**: Ajouter nouvelle option config

```python
# 1. Ajouter cle dans config
DEFAULT_CONFIG["ma_nouvelle_option"] = False

# 2. Charger depuis BD
cfg["ma_nouvelle_option"] = db.query_config("ma_nouvelle_option")

# 3. Creer UI preference
switch = Gtk.Switch()
switch.set_active(cfg["ma_nouvelle_option"])
switch.connect("notify::active", lambda *a: 
    db.save_config("ma_nouvelle_option", switch.get_active()))

# 4. Utiliser dans code
if cfg.get("ma_nouvelle_option"):
    # ...
```

---

### 5. database.py - Persistance SQLite (55 KB)

**Role**: ORM leger pour persistance projets, config, historique

**Tables Principales**:
```
projects
├── id INTEGER PRIMARY KEY
├── name TEXT UNIQUE
├── root_path TEXT
├── created_at TIMESTAMP
├── last_modified TIMESTAMP
└── metadata JSON

config
├── key TEXT PRIMARY KEY
├── value TEXT
└── type TEXT (string|int|bool|json)

edit_history
├── id INTEGER PRIMARY KEY
├── project_id INT
├── file_path TEXT
├── timestamp TIMESTAMP
├── old_content TEXT
├── new_content TEXT
└── ai_generated BOOLEAN

analysis_cache
├── key TEXT PRIMARY KEY
├── value JSON
└── expires_at TIMESTAMP
```

**API d'Acces**:
```python
db = database.get_db()  # Singleton

# Lecture
project = db.query("SELECT * FROM projects WHERE name=?", (name,))
value = db.query_config("ai_model_name")

# Ecriture
db.execute("INSERT INTO config VALUES (?, ?, ?)", (key, value, type))
db.commit()

# Contexte manager
with db:  # Auto commit/rollback
    db.execute(...)
```

**Tache Courante**: Ajouter nouvelle table

```python
# 1. Creer schema dans _init_db()
def _init_db(db_path: Path):
    con = sqlite3.connect(db_path)
    con.execute("""
        CREATE TABLE IF NOT EXISTS ma_table (
            id INTEGER PRIMARY KEY,
            nom TEXT NOT NULL,
            data JSON
        )
    """)
    con.commit()

# 2. Ajouter getter/setter dans database.py
def get_ma_table(nom):
    return db.query("SELECT * FROM ma_table WHERE nom=?", (nom,))

def insert_ma_table(nom, data):
    db.execute("INSERT INTO ma_table VALUES (NULL, ?, ?)",
               (nom, json.dumps(data)))
    db.commit()
```

---

## Systeme de Representations Intermediaires (IR)

**Concept Cle**: Toute source est convertie en IR pour edition/transformation, puis reconvertie en source.

### Structure Generale IR

```python
ir_block = {
    "type": str,                        # Type du bloc
    "name": str,                        # Identifiant
    "body": list | str,                 # Contenu/enfants
    "metadata": dict,                   # Attributes, options
    "position": {"line": int, "col": int},  # Localisation
    "decorators": list,                 # Si applicable
    "comments": list                    # Documentation
}
```

### 1. html_ir.py (22 KB) - IR pour HTML/DOM

Represente structure DOM: tags, attributs, enfants.

```python
ir_html = {
    "type": "element",
    "tag": "div",
    "attrs": {"class": "container", "id": "main"},
    "children": [
        {"type": "element", "tag": "h1", "content": "Titre"},
        {"type": "text", "content": "Contenu"}
    ]
}
```

Fonctions: `parse_html_string()`, `render_element_to_string()`, `add_class_to_element()`

### 2. css_ir.py (5.5 KB) - IR pour CSS

Represente regles CSS: selecteurs, declarations, imbrication.

```python
ir_css = {
    "type": "rule",
    "selector": ".container",
    "declarations": [
        {"property": "color", "value": "red", "important": False}
    ],
    "nested": []
}
```

Fonctions: `parse_declaration()`, `render_declaration()`

### 3. js_ir.py (29 KB) - IR pour JavaScript/TypeScript

Represente fonctions, classes, statements avec types.

```python
ir_js = {
    "type": "function_decl",
    "name": "maFonction",
    "params": [
        {"name": "x", "type": "number"},
        {"name": "y", "type": "number"}
    ],
    "return_type": "number",
    "body": [
        {"type": "return", "value": {"type": "binary_op", "op": "+", "left": "x", "right": "y"}}
    ]
}
```

Fonctions: `parse_function()`, `render_function()`

### 4. logic_ir.py (74 KB) - IR pour Logique Metier

Represente workflows, processus, conditions, actions.

```python
ir_logic = {
    "type": "workflow",
    "name": "CreationCommande",
    "steps": [
        {
            "id": "step1",
            "type": "condition",
            "condition": "stock > quantite_demandee",
            "then_steps": ["step2"],
            "else_steps": ["step3"]
        },
        {"id": "step2", "type": "action", "action": "reduire_stock"},
        {"id": "step3", "type": "action", "action": "envoyer_alerte"}
    ]
}
```

Utilise via `logic_editor_widget.py`

### 5. native_ir.py (45 KB) - IR pour C/C++/Rust

Represente fonctions, structs, types natifs.

```python
ir_native = {
    "type": "function",
    "name": "add_numbers",
    "return_type": "int",
    "params": [
        {"name": "a", "type": "int"},
        {"name": "b", "type": "int"}
    ],
    "body": ["return a + b;"],
    "language": "c"  # "c" | "cpp" | "rust"
}
```

Fonctions: `parse_c_function()`, `render_c_function()`

### 6. import_ir.py (6.2 KB) - IR pour Imports

```python
ir_import = {
    "type": "import",
    "style": "import",  # "import" | "from...import"
    "module": "django.db",
    "items": [
        {"name": "models", "alias": None},
        {"name": "F", "alias": None}
    ]
}
```

---

## Moteur IA & Integrations

### Flux IA Complet

```
Utilisateur Trigger (ex: "Expliquer bloc")
    |
    v
Creer UIDialog (AIExplainDialog)
    |
    v
BlockAIEngine._build_prompt(ir_block)
    |
    v
_moteur_inference_appel(cfg, payload, timeout=12s)
    |
    v
Connexion au serveur LLM (Ollama/LocalAI/autre)
    |
    v
Reponse LLM + affichage progressif
    |
    v
Optionnel: Synthese vocale (speak_ai_response)
    |
    v
Optionnel: Sauvegarde en BD + historique
```

### Serveurs LLM Supportes

**Ollama** (Recommande):
```bash
ollama serve
ollama pull mistral  # ou neural-chat, nous-hermes, etc.
# Serveur ecoute sur localhost:11434
```

**LocalAI** (Alternative):
```bash
docker run -p 8080:8080 localai/localai
# Serveur ecoute sur localhost:8080
```

### Configuration IA

```python
cfg = {
    "ai_enabled": True,
    "ai_backend": "ollama",           # Backend IA
    "ai_model_name": "mistral",       # Modele telecharge
    "ai_server_host": "127.0.0.1",    # Hote serveur
    "ai_server_port": 11434,          # Port Ollama=11434, LocalAI=8080
    "ai_timeout": 12000,              # Timeout en ms
    "ai_temperature": 0.3             # 0=deterministe, 1=creativ
}
```

### Reconnaissance Vocale (Whisper)

```python
cfg["whisper_server_url"] = "http://localhost:9000"

# Workflow: Enregistrement audio -> Whisper API -> Texte -> LLM/UI
```

### Synthese Vocale (Crisp TTS)

```python
cfg["tts_engine"] = "crisp"
cfg["tts_voice"] = "fr-FR-Standard-A"  # Voix francaise
cfg["tts_language"] = "fr"

# Utilise pour speak_ai_response(text, cfg)
# Genere WAV -> Lecture audio
```

---

## Widgets & Interface Graphique

### Zones Principales Interface

```
+------- Barre Titre (titre app, boutons window controls) -------+
|                                                                 |
+-----+-------------------+-----+----------+-----+----------+---+
|     |                   |     | Settings | AI  | Terminal |   |
|Activity| Bloc Editor    |Ctrl | & Debug  |Panel| Output   |Bar|
|  Bar  |  View           |Panel| (right)  |     |          |   |
|       |                 |     |          |     |          |   |
| Files |  Block List     |     |          |     |          |   |
|Modules|  Shell          |     |          |     |          |   |
|Classes|                 |     |          |     |          |   |
|       |  Blocks (cards) |     |          |     |          |   |
|       |  - Python       |     |          |     |          |   |
|       |  - HTML/CSS/JS  |     |          |     |          |   |
|       |  - C++/Rust     |     |          |     |          |   |
|       |  - Logic        |     |          |     |          |   |
|       |                 |     |          |     |          |   |
|       |  Code Editors   |     |          |     |          |   |
|       |  - logic        |     |          |     |          |   |
|       |  - html         |     |          |     |          |   |
|       |  - js           |     |          |     |          |   |
+-----+-------------------+-----+----------+-----+----------+---+
|       |                 |                                      |
|Files  | Dashboard       |          Terminal Panel              |
|Panel  | / Console       |                                      |
|       |                 |                                      |
+-------+-------------------+-------------------------------------+
```

### Automatisations de démarrage (éditeur no-code)

**Outils → « Automatisations de démarrage »** : L'éditeur ne propose que des ACTIONS DE DÉMARRAGE (`automation.catalogue()`), toutes exécutées en arrière-plan : aucun bouton du Control Panel, aucune fenêtre de confirmation, aucun clic simulé. Pendant chaque étape, `automation.sans_fenetre()` est vrai : le panneau (`run_privileged`, `_sudo_run`, `_retour_terminal`) n'ouvre aucune fenêtre d'authentification Polkit et ne change pas de vue — un `sudo` qui veut un mot de passe échoue net (étape retentée puis journalisée ; prévoir `sudo -n` sans mot de passe pour PostgreSQL, Tor, NFS). Elles attendent le résultat réel (fonctions du module `automation`, sans fenêtre ni question, groupées : réseau et attentes ; projet Django et base — `verifier_projet`, `creer_migrations`, `appliquer_migrations`, `collecter_statiques`, `creer_table_cache`, `purger_sessions` ; services — `demarrer_postgresql`, `demarrer_redis`, `demarrer_dev_server`, `demarrer_gunicorn`, `demarrer_uvicorn`, `demarrer_coturn`, `demarrer_serveur_nfs`, `demarrer_tor`) ; `widgets/automation_editor.py` (ouvert dans le canal stack comme les autres dialogues) permet de les chercher, de les assembler dans l'ordre et de saisir leurs paramètres (littéraux Python, sinon texte). `scan()` (tout le paquet) reste disponible mais n'est plus affiché. « Enregistrer » écrit `conf/automation_startup.json` et génère `conf/automation_startup.py` ; si la case est cochée, ce script se lance à chaque démarrage de l'application (3 s après l'ouverture de la fenêtre, thread dédié, méthodes exécutées sur le thread GTK). Une étape ne casse jamais la chaîne : en cas d'erreur elle est relancée (essais et pause réglables), puis abandonnée et journalisée, et la suite continue ; une étape encore en cours après son délai max (serveur au premier plan) n'est pas attendue ; « $N » dans un champ reprend le résultat de l'étape N ; un intervalle optionnel relance toute la chaîne seule (serveur sans personne devant l'écran). Deux étapes prêtes à l'emploi pour le Dev Server (module `automation`) : `arreter_dev_server` (arrête le seul Dev Server, comme son bouton, et attend l'arrêt réel) et `redemarrer_dev_server` (arrêt puis démarrage ; par défaut seulement si le serveur ne répond plus en HTTP, donc sans couper un serveur sain à chaque intervalle). Trois étapes réseau, même module : `attendre_reseau` (adresse IP puis sortie vers Internet, renvoie l'adresse), `connecter_wifi` (sans paramètre : SSID, mot de passe et réseau caché viennent du `.env` — `GSC_AUTO_WIFI_SSID`, `GSC_AUTO_WIFI_PASSWORD`, `GSC_AUTO_WIFI_HIDDEN` —, relus à chaque passage et jamais écrits dans le script généré, avec un Wi-Fi de secours `GSC_AUTO_WIFI_SECOURS_*` essayé si le principal échoue (connecté sur le secours, le principal est retenté s'il est de nouveau visible — ou directement si le scan est vide, en erreur ou le réseau caché —, au plus toutes les 15 min, délai doublé après chaque refus jusqu'à 1 h, et le secours est rétabli s'il refuse) ; nmcli comme la fenêtre Wi-Fi ; déjà connecté = rien à faire ; échec = nouvel essai), `demarrer_tor` (démon Tor, attend un port SOCKS ouvert puis une sortie confirmée par le réseau Tor, renvoie l'adresse de sortie) ; leur résultat se réutilise plus loin (« $N »). Journal : `conf/automation_startup.log`. **Mode absence** : `GSC_AUTO_ABSENCE=true` dans le `.env` génère au démarrage, SANS chaîne déjà enregistrée, la chaîne Wi-Fi → réseau → Tor (`GSC_AUTO_TOR`) → Dev Server (`GSC_AUTO_DEV_SERVER`) et la relance seule toutes les `GSC_AUTO_INTERVALLE` minutes (5 par défaut ; relu à chaque passage tant que l'intervalle n'est pas changé à la main dans l'éditeur) ; le bouton « lune » de l'éditeur charge la même chaîne à la main (rien n'est écrit avant « Enregistrer »). Une chaîne enregistrée n'est jamais écrasée. `scripts/installer_demarrage_auto.sh` installe le service systemd utilisateur (démarrage à l'ouverture de session, relance 10 s après un plantage, et relance si l'interface est gelée : `automation.py` écrit un battement toutes les 30 s dans `$XDG_RUNTIME_DIR/gscode.battement`, `scripts/garde_gscode.sh` le contrôle toutes les 2 min via `gscode-garde.timer`, y compris un gel au lancement (aucun battement 10 min après le démarrage, sauf tout premier lancement) ; la chaîne d'automatisation écrit son propre signe de vie (`$XDG_RUNTIME_DIR/gscode.chaine`, à chaque étape) : une chaîne morte ou muette au-delà de l'écart toléré est relancée par le logiciel lui-même (`_surveiller_chaine` : nouveau thread, l'ancien reçoit l'ordre de s'arrêter tout de suite et ne lance de toute façon plus aucune étape), et la garde ne redémarre le service qu'en dernier recours (silence > 3 écarts + 10 min depuis ce démarrage) ; `GSC_AUTO_ETAPE_MAX` (6 h par défaut, 0 = sans limite) plafonne une étape sans délai propre (délai max 0) : la chaîne ne reste jamais bloquée à vie ; `GSC_AUTO_WIFI_OUBLIER_MDP=true` fait vider le mot de passe du `.env` une fois NetworkManager porteur du profil (jamais pour un réseau caché) ; `scripts/installer_demarrage_auto.sh --session-auto` active l'ouverture de session automatique de GDM (`scripts/activer_session_auto.py`, sudo, copie `.gscode.bak`, jamais pour root, `--session-auto-retirer`) ; l'installeur signale si l'ouverture de session automatique ou la veille sur secteur ne sont pas réglées ; `--maintenant`, `--sans-veille`, `--retirer`). En mode absence, `demarrer_tor` échoue tout de suite si `sudo -n` est refusé (personne pour valider pkexec) ; le délai max d'une étape est relevé automatiquement à `attente` + 30 s ; un argument que la signature d'une étape ne connaît plus (étape enregistrée par une ancienne version) est ignoré et journalisé. Le PC allumé → session ouverte automatiquement → l'application démarre → le serveur se configure seul.

### Fichiers Cles par Fonction

**Gestion Blocs**:
- `block_editor_view.py` - Affichage/edition blocs principal (toolbar : 💾 sauvegarder, 💾↗ enregistrer sous fichier indépendant)
- `media_viewer.py` - Visionneuse native d'image, vidéo et son (ni WebKit ni GStreamer), affichée par `block_editor_view.py` à la place de l'éditeur : images par OpenCV (GIF/WebP animés ; SVG, AVIF, ICO par les décodeurs de GTK ; zoom, Ctrl+molette), vidéos par MoviePy sur FFmpeg (images tirées sur l'horloge audio, lecture/pause, barre de position, volume), sons par PyDub sur FFmpeg avec forme d'onde cliquable et sortie sounddevice (PortAudio). Espace = lecture/pause, ←/→ = ±5 s. Paquets pip : `opencv-python`, `moviepy`, `pydub`, `sounddevice` ; une bibliothèque absente est nommée dans le message du viewer (sans sounddevice la vidéo se lit sans son). Logique pure testée dans `tests/test_media_viewer.py`

**Bouton Agent Gy (headerbar, rouge)** : installe/met à jour `base_projects/agentgy/` directement dans `work_dir/projects/agentgy` sans sélecteur. Si le dossier existe : dialog Annuler / Mettre à jour / Écraser complètement. Ouvre le projet automatiquement après copie.
- `block_list_shell.py` - Arborescence/liste blocs
- `block_card.py` - Carte individuelle bloc (display)
- `autoclose.py` - Fermeture automatique des paires dans les éditeurs de code (bloc, fenêtre d'édition, mode mono) : `( [ { " ' `` ` ``, balises HTML/XML/JSX, enjambement du signe fermant (seulement si une paire est ouverte ; chaînes, commentaires, littéraux regex, interpolations `${…}` / `\(…)` et texte JSX lus comme tels ; JSX aussi dans les `.js`, générique TSX `<T,>(x) =>` reconnu), suppression des deux signes, Entrée entre deux signes ; logique pure testée dans `tests/test_autoclose.py`
- `autocomplete.py` - Autocomplétion des éditeurs de texte brut (bloc, fenêtre de focus, mode mono), branchée avant `autoclose.py` : popup de suggestions alimenté en arrière-plan par les moteurs de l'explorateur des dépendances (Python : package → module → classe/méthode → paramètres nommés ; C/C++ : `#include` puis fonctions des en-têtes ; JavaScript : GJS d'abord (`import GObject from 'gi://GObject'`, `gi://`, `imports.gi`, `resource:///org/gnome/shell/`, membres des bibliothèques GNOME lus par introspection) puis catalogue de l'éditeur no-code ; HTML et CSS : catalogues de l'éditeur no-code ; pas de commandes). Haut/Bas pour choisir, Tab ou Entrée pour valider, Échap pour fermer, Ctrl+Espace pour forcer ; Entrée sans popup descend d'une tabulation après une déclaration (Python `:`, autres langages `{` `(` `[`) ; structures de code (fonction, variable, boucle, exception, `match`/`case`, `import`, `#include`, `@media`…, idiomes sans exceptions en C, `try`/`catch`/`class`/`namespace` en C++) proposées en début de ligne dans chaque langage, plaquées à l'indentation courante, `import`/`from`/`#include` enchaînant sur le choix du module ou de l'en-tête; noms déjà écrits (fonctions avec leurs paramètres, classes, variables, macros, types, mots du fichier, membres après `self.` / `this.` / `ptr->`), noms du module ou de l'en-tête importé (`from x import *`, `#include`), modules `.py` du projet dans `import`/`from`, fichiers et dossiers du projet dans les chaînes de chemin (`open("`, `src="`, `url(`, `#include "`) ; aucune suggestion dans un commentaire ni dans un texte entre guillemets ; à Entrée, les erreurs de définition de la ligne validée (en Python : syntaxe, indentation, nom non déclaré, argument par défaut mutable, `is` sur un littéral, boucle sans fin, récursion sans arrêt, division par 0, `str + int`, noms résolus par portée et `import *` lu dans le module, même si une autre ligne du fichier est fautive ; en JavaScript / C / C++ : `=` dans une condition, `;` parasite, constante réaffectée, division par 0, boucle sans fin, chaîne non fermée, et en C / C++ `;` oublié ou fermante sans ouvrante ; ailleurs : nom ou module introuvable, arguments manquants ou en trop, balise HTML ou propriété CSS inconnue) sont signalées sous le curseur avec la conséquence propre au langage (exception Python, erreur de compilation C/C++, `undefined` JavaScript, ignoré par le navigateur en HTML/CSS), textes i18n `diag_*`; logique pure testée dans `tests/test_autocomplete.py`
- `rpm_support.py` - Paquet RPM ouvert comme projet (logique pure, testée sans GTK ni rpm) : lecture de l'en-tête et du contenu cpio en Python (gzip, xz, bzip2, zstd ; aucun chemin hors du projet), extraction en arborescence rpmbuild dans `<dossier de travail>/projects/<nom-version-release.arch>` (marqueur `.gscode_rpm.json`), spec d'origine (paquet source) ou reconstruit depuis l'en-tête (paquet binaire, qui reconstruit le paquet), dépendances et dépendants installés, projets enfants, « Nouvelle release », commandes rpmbuild / dnf. Interface : `widgets/rpm_dialog.py` (onglets Spec, Dépendances, Recompilation) ; ouverture par le panneau d'en-tête (« Ouvrir un paquet RPM », « Maintenance du paquet RPM ouvert »), le sélecteur s'ouvre sur `downloads/dnf`.
- `projet_gtk.py` - Interface GTK d'un projet (logique pure, testée sans GTK) : réglage permanent par projet dans `<projet>/.gscode_gtk.json` (point d'entrée relatif au projet, lancement automatique, plein écran). Deux lancements au choix : INTÉGRÉ (bouton d'en-tête « écran » : le point d'entrée, qui définit une fenêtre GTK, est importé et construit dans la fenêtre principale, en plein écran si le réglage le demande) ou À PART (bouton d'en-tête « nouvelle fenêtre » ou « Enregistrer et lancer à part » du dialogue : le point d'entrée est exécuté comme un programme normal dans son propre processus, avec le Python `.venv/` ou `venv/` du projet s'il existe ; visible dans le gestionnaire de processus ; un plantage du projet n'arrête pas gscode et son erreur est affichée ; `commande_separee`). Le lancement automatique reste intégré, détection par `ast` des fichiers qui définissent une fenêtre GTK, import du point d'entrée (contrat des plugins), `oublier` à la fermeture (gscode lui-même, ou une copie de gscode reconnue à ses fichiers, n'est jamais intégré : lancement à part seulement ; `contient_gscode`). La fenêtre du projet est construite dans le stack principal (même boucle GTK) et s'affiche en plein écran comme le navigateur ; réglage : `widgets/projet_gtk_dialog.py` (entrée « Interface GTK du projet » du panneau d'en-tête) ; bouton d'en-tête pour passer de l'interface principale à celle du projet.
- `splash_logo.py` - Animation de démarrage de Serena : le logo (`icon/serena_logo.png`, repli `/usr/share/Gykhamine/icon/gykhamine_logo.png`, voir `config.LOGO_PATH`) s'affiche en grand, zoome vers l'avant puis disparaît (~1,7 s). Calque `Gtk.Overlay` NON bloquant (aucun clic ni touche capté) posé par-dessus la fenêtre dans `app/core.py` : l'interface se construit dessous, les automatisations se lancent comme d'habitude. Une seule fois par lancement ; logo absent ou erreur : sautée. Chronologie (`etat`) en logique pure, testée sans GTK.
- `gjs_support.py` - Exploration GNOME (GObject Introspection) : bibliothèques `.typelib` installées (dont St, Shell, Meta, Clutter de GNOME Shell), noms des objets et méthodes, avec leurs paramètres (nom, type, défaut) et leur type de retour, lus dans un sous-processus ; alimente l'explorateur des dépendances (branche « gnome »), l'autocomplétion GJS et la création d'extensions. `widgets/gnome_extension_creator.py` : squelette d'extension GNOME Shell (bouton « Créer une extension GNOME Shell » à côté de « Créer un nouveau projet Django »). Control Panel : carte « GNOME Shell » (`widgets/control_panel/gnome_shell_commands.py`) Control Panel : carte « Git » (`widgets/control_panel/git_commands.py`, table, enchaînements et environnement dans `git_support.py`) : 57 boutons en cinq groupes (état, modifications, branches et étiquettes, dépôt distant, outils) sur le dépôt du projet ouvert, saisie demandée par dialogue (préremplie par la dernière saisie du projet), confirmation avant les commandes destructrices, `clone` dans le dossier des projets, envoi vers GitHub ou un autre hébergeur par adresse (`push_to`, `pull_from`), sorties de conflit (`merge_abort`, `rebase_abort`, `rebase_continue`). Rien ne bloque : identifiant, jeton et phrase secrète sont demandés par une fenêtre (`scripts/git_askpass.py`) puis gardés dans `<dossier de travail>/conf/git-credentials` (voir « vue Modifications »), dossier sans dépôt initialisé d'office pour les commandes qui l'acceptent, identité absente remplacée par une identité temporaire signalée.
- `cluster_reseau.py` - DNS + DHCP du cluster (logique pure, testée sans GTK ni dnsmasq) : validation des réglages et des nœuds (nom, adresse, MAC, rôle), génération de `gykhamine-cluster-dns.conf`, `hosts` et `dhcp-hosts`, lecture des baux, baux inconnus à proposer, sondes de santé TCP par rôle, nœuds tombés retirés des noms de rôle, réglages Django d'après les noms de rôle (bouton « Utiliser le cluster » de l'éditeur de settings) ; démarrage réseau (TFTP + fichiers BIOS/UEFI dans le dnsmasq dédié) ; `cluster_ssh.py` : clé ed25519 dédiée, installation de la clé par mot de passe (une fois, jamais enregistré), commandes ssh sans question ; `cluster_roles.py` : installation et configuration par rôle (PostgreSQL écrivain et réplica, Redis, nginx, NFS ; Fedora, dnf, systemd, pare-feu limité au sous-réseau du cluster ; secrets par l'entrée standard), sonde de réplication, promotion d'un réplica ; interface dans `widgets/control_panel/cluster_dns_dhcp.py` (Control Panel, section « DNS + DHCP du cluster »). Un dnsmasq dédié, ouvert en root puis passé au compte de l'utilisateur (arrêt et rechargement sans pkexec) ; noms `nom.domaine` par nœud et nom de rôle commun (`web`, `db-ecriture`, `db-lecture`, `redis`, `nfs`) qui sert d'adresse stable aux réglages Django — changer le rôle d'un réplica le promeut sans coupure (SIGHUP) ; adresse fixe par MAC ; confirmation avant le premier DHCP d'une interface / plage ; fichiers dans `<dossier de travail>/cluster_dns/` ; `tests/test_cluster_reseau.py`, `tests/test_cluster_ssh.py`, `tests/test_cluster_roles.py`

**Editeurs**:
- `logic_editor_widget.py` - Logique metier (62 KB)
- `html_editor_widget.py` - HTML DOM
- `html_content_editor_widget.py` - HTML content spécialisé
- `css_editor_widget.py` - CSS
- `js_editor_widget.py` - JavaScript/TypeScript
- `native_editor_widget.py` - C/C++/Rust

**Constructeurs Visuels**:
- `django_models_dialog.py` - Generateur modeles Django
- `django_forms_dialog.py` - Generateur formulaires
- `django_views_builder_dialog.py` - Generateur vues
- `django_templates_dialog.py` - Generateur templates
- `universal_builder_dialog.py` - Constructeur universel / explorateur de dependances (89 KB) — 3 onglets : Liste, Parametres, Options d'exploration
- `js_builder_dialog.py` - Generateur JavaScript
- `css_builder_dialog.py` - Generateur CSS (18 KB)
- `readme_builder_dialog.py` - Generateur README

**IA & Dialogue**: Gere par ai_engine.py
- AIModificationDialog, AIExplainDialog, FileAIGeneratorDialog

**Django Support** (15 fichiers specialises)
- Modeles, Formulaires, Vues, Templates, Admin, Migrations (fenetre en
  3 onglets : Apps & Migrations, Models & Graphe, Details & Alertes)
- Signaux, Middleware, Middleware+Celery, Tags, Settings, URLs

**Securite & Reseau**:
- `tor_relay_dialog.py` - Configuration relais Tor
- `tor_hidden_service_dialog.py` - Service cache Tor
- `tor_dir_auth_dialog.py` - Authentificateur repertoire Tor
- `wifi_connect_dialog.py` - Connexion WiFi (la radio WiFi coupee est activee d'office avant scan et connexion)
- `deploy_guide.py` - Assistant de deploiement du navigateur integre : l'assistant s'ouvre a cote de la page (Gtk.Paned, empile en portrait, bouton de bascule cote a cote / dessous, replie en plein ecran de la page) et son espace est divise en deux onglets pleine taille « Informations » (plateforme et champs) et « Etapes » (cartes), la barre de progression restant visible au-dessus, plateforme au choix parmi celles du panneau de liens, champs (compte, depot Git, projet, application, version de Python, domaine) lus dans le projet ouvert et qui remplissent les commandes, une carte par etape avec case a cocher, lien vers la page de la plateforme et bouton Copier par commande ; ouvert par le bouton d'aide du menu d'outils ou par le bouton de la categorie serveurs du panneau de liens ; textes i18n `widgets/deploy_guide.py:<id>_t/_d` (fr, en)
- `partition_picker_row.py` - Selecteur de partition et monteur de disques (bouton de la barre systeme : un clic monte ou demonte)
- `module_finder_dialog.py` - Chercheur de module Python / commande Linux (bouton de la barre systeme : l'IA propose, le systeme verifie ce qui existe)

**Configuration & Outils**:
- `settings_dialog.py` - Preferences application
- `project_dashboard.py` - Tableau de bord projet (107 KB)
- `control_panel/` - Panneau de controle principal (package)
- `file_panel/` - Explorateur fichiers (package ; bouton « Livre de docstrings » : `livre_dialog.py` + `livre_docstrings.py` à la racine — docstrings du projet en pages, un fichier par page, clic = fichier ouvert à la ligne dans l'éditeur de blocs)
- `terminal_panel.py` - Terminal integre (champ de saisie multi-ligne, plein écran émulé)
- `cache_manager_dialog.py` - Gestionnaire cache
- `db_manager_dialog.py` - Gestionnaire BD
- `crypto_dialog.py` - Outils crypto

**Analyseurs Specialises**:
- `django_admin_analyzer.py`
- `django_middleware_celery_analyzer.py`
- `django_signals_analyzer.py`
- `logic_module_analyzer.py`
- `native_module_analyzer.py`
- `ts_core.py` (racine du paquet : socle Tree-sitter partage, un seul chargeur pour Python, JavaScript, C, C++, HTML, CSS, Bash) ; il alimente aussi le diagnostic de la ligne validee en JavaScript / C / C++ (`autocomplete.py::_diag_ts`, repli regex)
- `c_ast.py` (AST C Tree-sitter, utilise par `native_module_analyzer`)
- `js_module_analyzer.py` (AST JavaScript Tree-sitter, repli regex)
- `external_module_inspector.py`

---

## Configuration & Environnement

### Points d'Entree Config

**1. Variables Environnement**:
```bash
GY_WORKDIR=/home/user/gyscripts      # Repertoire travail
GY_DEBUG=1                            # Mode debug
GY_AI_BACKEND=ollama                  # Backend IA
GY_THEME=dark                         # Theme
```

**2. Fichier Config** (JSON):
```
~/.config/gykhamine-studio/config.json
{
  "project_name": "MonProjet",
  "ai_enabled": true,
  "ai_backend": "ollama",
  "ai_model_name": "mistral"
}
```

**3. Base de Donnees** (SQLite):
```
~/.local/share/gykhamine-studio/config.db
```

### Workarounds GTK Integres

- `install_global_fullscreen_patch()` - Patch GTK pour forcer fullscreen natif (evite bordures)
- `force_software_renderer_workaround()` - Utilise renderer logiciel cairo (Wayland natif)
- `_harden_scrolled_window_scrollbars(sw)` - Cache scrollbars via set_visible(False)

---

## Base de Donnees

### Schema Principal

```
projects
├── id INTEGER PRIMARY KEY
├── name TEXT UNIQUE NOT NULL
├── root_path TEXT NOT NULL
├── created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
├── last_modified TIMESTAMP
└── metadata JSON

config
├── key TEXT PRIMARY KEY
├── value TEXT NOT NULL
└── type TEXT DEFAULT 'string' (string|int|bool|json)

edit_history
├── id INTEGER PRIMARY KEY
├── project_id INT
├── file_path TEXT
├── timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
├── old_content TEXT
├── new_content TEXT
├── ai_generated BOOLEAN DEFAULT 0
└── FOREIGN KEY(project_id) REFERENCES projects(id)

analysis_cache
├── key TEXT PRIMARY KEY
├── value JSON NOT NULL
└── expires_at TIMESTAMP
```

### Operations Courantes

```python
# Récupérer config
value = db.query_config("ai_model_name")

# Sauvegarder config
db.save_config("ai_model_name", "neural-chat")

# Historique édition
db.log_edit(project_id, file_path, old_code, new_code, ai_generated=True)

# Récupérer historique
edits = db.get_edit_history(project_id, limit=10)

# Cache analyse
cached = db.query_cache("analyse_django_models")
if cached:
    models = cached["value"]
```

---

## Taches Courantes de Developpement

### Ajouter Support Nouveau Format Code

**Exemple**: Ajouter support GraphQL

1. **Creer IR** (`graphql_ir.py`):
   - `parse_graphql_schema(gql_string) -> dict`
   - `render_graphql_schema(ir) -> str`

2. **Creer Editeur Widget** (`widgets/graphql_editor_widget.py`):
   - Classe `GraphQLEditorWidget(Gtk.Box)`
   - Methodes: `get_ir()`, `set_ir(ir)`

3. **Integrer dans Block Editor** (`widgets/block_editor_view.py`):
   - Ajouter condition `elif ir_type == "graphql"`

4. **Creer Constructeur Visuel** (optionnel):
   - `GraphQLBuilderDialog` pour generer graphql visuellement

### Ajouter Nouvelle Fonction IA

**Exemple**: Generer tests unitaires

1. **Ajouter methode** (`ai_engine.py`):
```python
def generate_unit_tests_with_ai(self, code_ir, language, cfg):
    prompt = f"Genere des tests pytest pour ce code {language}..."
    response = _moteur_inference_appel(cfg, payload)
    return response.strip()
```

2. **Creer Dialogue UI**:
```python
class GenerateTestsDialog(Gtk.Window):
    def __init__(self, code_ir, language):
        # UI: sliders, checkboxes, bouton "Generate"
```

3. **Ajouter action menu** (`app.py`):
```python
action = Gio.SimpleAction.new("generate-tests", None)
action.connect("activate", self._on_generate_tests)
self.add_action(action)
```

### Ajouter Nouvelle Option Configuration

1. **Ajouter cle** (`config.py`)
2. **Charger/Sauvegarder** (`database.py`)
3. **UI Preference** (`widgets/settings_dialog.py`)
4. **Utiliser dans code**

### Debuguer Integration LLM

- Ajouter logs dans `ai_engine.py._moteur_inference_appel()`
- Verifier cfg: backend, model_name, url, port
- Verifier payload JSON
- Tester curl direct vers serveur LLM

### Ajouter Support Django Component

**Exemple**: Support Celery Tasks

1. **Creer Analyzer** (`widgets/django_celery_tasks_analyzer.py`)
2. **Creer Builder Dialog** (`widgets/django_celery_tasks_dialog.py`)
3. **Integrer dans Control Panel** (`widgets/control_panel/`, methode dans le mixin de la fonctionnalite, bouton dans `panel.py::_build`)

### Diviser Pages avec Onglets en Pages Séparées

**Utilité**: Convertir des pages Django avec onglets (JS côté client) en pages HTML indépendantes, chacune avec son JavaScript inline.

**Script**: `split_tabs_to_pages.py` (root du projet)

```bash
cd /gscode
python3 split_tabs_to_pages.py
```

**Comportement**:
- Scanne les templates Django pour identifier les onglets (`class="onglet"` + `data-*`)
- Extrait le JavaScript du template parent
- Génère une page `.html` pour chaque onglet
- Pages créées dans `templates/engine_pages/{template_name}/`

**Cas gérés**:
- `configuration_documents.html`: 3 onglets (table, ia, systeme) → 3 pages
- `index.html`: 3 fonctionnalités (rapport-ia, generateur-doc, calculs) → 3 pages isolées
- Filtre automatiquement les variables Django (`{{ }}`, `{% %}`)
- Support des cas spéciaux avec contextes codés en dur

**Phase suivante**:
- Intégrer les vues Django pour router vers `engine_pages/`
- Paramétrer les pages via query string ou données POST

---

## Debogage & Maintenance

### Tracing & Logging

```python
import logging
logging.basicConfig(level=logging.DEBUG)

logger = logging.getLogger(__name__)
logger.info(f"Action: {action}, Result: {result}")
logger.warning(f"Deprecated: use {new_way}")
logger.error(f"Failed: {reason}", exc_info=True)
```

### Tests Unitaires (dans tests/)

- `test_callable_operation_roundtrip.py` - IR roundtrip
- `test_html_ir_content_nesting.py` - HTML nesting
- `test_python_environment_analyzer.py` - Env analysis

### Debugging Interactif

```bash
python -m pdb -m gyscripts.app
import pdb; pdb.set_trace()
(Pdb) p cfg
(Pdb) p ir_block
(Pdb) c
```

### Profiling Performance

```python
import cProfile, pstats
profiler = cProfile.Profile()
profiler.enable()
expensive_operation()
profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative').print_stats(10)
```

### Erreurs Courantes & Solutions

| Erreur | Cause | Solution |
|--------|-------|----------|
| ImportError: No module 'gi' | GTK non installe | sudo apt install python3-gi gir1.2-gtk-4.0 |
| LLM timeout | Serveur Ollama down | ollama serve ou verifier host:port |
| UI freeze | Operation bloquante dans main thread | Utiliser run_async() |
| Scrollbar space | GTK alloue gouttiere | Deja patche dans config.py |
| Wayland issues | Glitches renderer | force_software_renderer_workaround() (cairo) |

---

## Guide Demarrage Rapide

### Installation

```bash
git clone <repo> gyscripts
cd gyscripts
pip install -r requirements.txt
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-libadwaita-1
python -m gyscripts.app
```

### Dépendances — Règle Absolue

Toutes les dépendances du projet sont disponibles dans le dossier `/dep_disponible`.

> **Tu ne doit jamais sortir de ce cadre, toute les dependance sont dans /dep_disponible, llama et ses frere sont l'exection de l'instalation manuel**

### Configuration IA

```bash
curl https://ollama.ai/install.sh | sh
ollama serve &
ollama pull mistral

# Dans Serena:
# Preferences -> IA -> Backend: ollama
#              -> Modele: mistral
#              -> Host: 127.0.0.1
#              -> Port: 11434
```

### Premier Projet

1. File -> New Project
2. Selectionner template (Django, Python, etc.)
3. Explorer structure (Activity Bar)
4. Creer/Editer blocs
5. Generer code ou Utiliser IA
6. Compiler/Tester
7. Sauvegarder

---

## References

### Fichiers Critiques

| Fichier | Lignes | Role | Priorite |
|---------|--------|------|----------|
| app/ | 3450 (8 fichiers, 776 max) | Application GTK4 | CRITIQUE |
| ai_engine/ | 4030 (10 fichiers, 745 max) | Moteur IA | CRITIQUE |
| parser.py | 3600+ | Parseur universel | CRITIQUE |
| control_panel/ | 7450 (19 fichiers, 894 max) | Panneau controle | MAJEUR |
| block_editor_view.py | 2500+ | Editeur blocs | MAJEUR |
| config.py | 2000+ | Configuration | MAJEUR |
| database.py | 2000+ | Persistance | MAJEUR |

### Documentation Externe

- GTK4: https://docs.gtk.org/gtk4/
- Libadwaita: https://gnome.pages.gitlab.gnome.org/libadwaita/
- Ollama API: https://github.com/ollama/ollama/blob/main/docs/api.md
- Whisper API: https://platform.openai.com/docs/api-reference/audio
- Django ORM: https://docs.djangoproject.com/en/stable/topics/db/models/

---

## Gestion du Projet avec ce README

**Pour Developpeurs IA**:
- Lire "Modules Principaux" pour comprendre flux
- Consulter "Taches Courantes" pour implementer features
- Referencer "Structure des Fichiers" pour localiser code

**Pour Mainteneurs Humains**:
- Utiliser "Debogage & Maintenance" pour troubleshooting
- Consulter "Erreurs Courantes" pour problemes recurrents
- Suivre "Guide Demarrage" pour onboarding

**Maintenance README** (ce fichier = état actuel, jamais un journal) :
- Une modification change-t-elle ce que le README décrit (structure, module, mode d'emploi) ? Remplacer le passage concerné, sans y ajouter de date ni d'historique.
- Toute intervention datée va à la FIN de [CHANGELOG.md](CHANGELOG.md).
- Mettre a jour "Fichiers Critiques" apres modifications ; ajouter une section si nouveau systeme majeur ; valider liens/references avant commit.

---

---

## Documentation du projet

| Document | Contenu |
|---|---|
| `README.md` | État actuel : architecture, modules, structure, mode d'emploi (ce fichier) |
| `CHANGELOG.md` | Historique daté des modifications |
| `contexte.txt` | But, système live, les deux acteurs (maintenancier, utilisateur) ; le mode free est abandonné |
| `obligation_pour_les_ia_avant_de_commencer.txt` | Règles de travail et pratiques interdites |
| `etape/`, `experience/` | Une page par problème, par intervention |
| `documentation_officielle/` | Guides de GSCode (introduction, serveur, métier, guide utilisateur) |
| `base_projects/agentgy/docs/` | agentgy : `DOCUMENTATION.md` (technique), `users.md` (utilisateurs), `maintenance.md` (mainteneur), `cluster.md` |
| `base_projects/agentgy/DEPLOIEMENT.md` | Mise en production et mise à jour (migrations à appliquer) |
| `architecture/` | Index fichier par fichier et cours GTK / Linux |
| `ONTOLOGIE_GRAPHE_GUIDE.md`, `MISSION_PHASES_ONTOLOGY.md` | Guides de l'ontologie |
| `docs/` | Documents de travail i18n (clés manquantes, récupération des textes) |

Mainteneur : Serena Dev Team


### Git : vue « Modifications » façon GitHub Desktop (`widgets/git_changes.py`, logique pure dans `git_support.py`)

Bouton « Interface visuelle » en tête de la carte Git du Control Panel (les 57 boutons restent). Barre du haut : dépôt courant (dépôts du dossier des projets), branche courante (liste, recherche, création), bouton Fetch / Pull / Push / Publish selon l'état, connexion par jeton. Onglet Modifications : fichiers cochables (nouveaux fichiers cochés d'office), diff coloré avec numéros de ligne ancien/nouveau, annulation d'un fichier (confirmée), mots modifiés surlignés dans le diff, bascule Unifié / Côte à côte (deux colonnes alignées, défilement commun), une case par ligne modifiée et par bloc (le commit ne contient que les lignes cochées : patch `git apply --cached`, case du fichier à moitié cochée ; abandonné si le fichier change entre-temps), remisage (mettre de côté tout, restaurer, supprimer), résumé + description + case « Modifier le dernier commit » + « Valider sur <branche> » (seuls les fichiers cochés sont validés), récupération (fetch) discrète toutes les 5 minutes sans fenêtre d'identifiants. Onglet Historique : commits, fichiers du commit, diff. Chaque commande est un vrai appel à git, écrit dans le terminal du panneau ; échecs réseau/authentification avec l'aide déjà traduite. Connexion : jeton saisi UNE fois, gardé dans `<dossier de travail>/conf/git-credentials` (600) et déclaré dans `~/.gitconfig` : Control Panel, terminal, clonage et Deeper ne le redemandent plus. Tests : `python -m unittest tests.test_git_support`.

Système live (`live_restore.py`) : rien n'est persistant hors du dossier de travail, donc au démarrage l'application remet seule en place ce que git et Docker lisent ailleurs : fichier de jetons git déclaré dans `~/.gitconfig`, `DOCKER_CONFIG` = `<dossier de travail>/docker/config` (`config.json` de `docker login`), `daemon.json` du système rétabli depuis `<dossier de travail>/docker/config/daemon.json` (data-root forcé, démon redémarré seulement si le fichier change ; root uniquement). Les exemplaires de référence vivent dans le dossier de travail ; les recopies dans `~/` et `/etc` sont jetables.

Bluetooth du système live (`bluetooth_garde.py`) : actif par défaut au démarrage du live, il est coupé par une tâche de fond lancée au démarrage de l'application (`rfkill block bluetooth`, repli `bluetoothctl power off`, quelques vérifications si l'adaptateur apparaît tard) ; sans effet sur une installation persistante.

autonomy_agent.py            - Autonomie complète sans GTK : une IA reliée par API (format OpenAI chat/completions avec appels d'outils : OpenAI, Anthropic, DeepSeek, Qwen, GLM, llama.cpp…) reçoit l'accès complet à l'ordinateur par trois outils (`bash`, `read_file`, `write_file`) et enchaîne seule jusqu'à la réponse finale ; aucun plafond de tours, aucun délai imposé, sorties entières, seul « Arrêter » interrompt ; interdiction d'installer (système live, interrupteur `ia_autonomie_interdire_installation`, actif par défaut) : consigne dans le prompt ET refus technique des commandes d'installation ou de mise à jour (apt, dnf, pip, npm, cargo, make install, curl | sh… y compris derrière sudo, `bash -c`, `python -m pip`) et des scripts qui en contiennent, garde-fou et non bac à sable ; supprimer reste permis ; réglée par l'IA externe des paramètres, autorisée par l'interrupteur `ia_autonomie_complete` (Paramètres › IA externe) ; widgets/autonomy_window.py = fenêtre minimale (bouton 🦾 de la barre d'activité) : on écrit, on lit les réponses et les actions. Test : `tests/test_autonomy_agent.py`
