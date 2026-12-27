"""Module de gestion SQLite — Base de données, caches IA, prompts et logs

NOTE (async_utils) : ce module est un module de logique pure, sans le
moindre widget GTK — il ne peut donc pas décider lui-même quoi faire
pendant qu'une opération tourne en fond (désactiver un bouton, afficher
un spinner...), c'est aux appelants GTK de le faire. La quasi-totalité
des fonctions ici sont de petites requêtes SQLite locales sur des tables
minuscules (une ligne par clé, LIMIT 20/300...) : leur coût est de l'ordre
de la milliseconde et elles ne justifient pas un passage par run_async.
Trois familles de fonctions font exception, car elles peuvent bloquer
plusieurs SECONDES (pas des millisecondes) et sont appelées depuis des
gestionnaires GTK ailleurs dans le projet (grep confirmé) :
  - is_port_in_use/find_free_port : connexion socket avec timeout de 1s
    PAR PORT testé (voir widgets/control_panel.py, appelée en boucle sur
    toute une plage de ports).
  - kill_process_on_port : sous-processus lsof + kill.
  - get_log_tail : relit l'INTÉGRALITÉ du fichier de log en mémoire
    (widgets/db_manager_dialog.py:refresh(), sur clic "Rafraîchir").
Pour ces trois familles, une variante *_async(..., on_done=, on_error=)
est ajoutée à côté de la fonction synchrone (jamais supprimée : elle
reste utilisée telle quelle par _ensure_whisper_server dans ai_engine.py,
déjà appelée depuis un thread d'arrière-plan, donc pas concernée)."""
from .erreurs import signaler_erreur
from . import journal_fichier
import sqlite3
import json
import hashlib
import os
import subprocess
import socket
from pathlib import Path
from datetime import datetime, timedelta
from .gy_machine import lever_verrou
from .config import DEFAULT_CONFIG, BOOT_WORK_DIR, startup_paths_file, last_work_dir, global_log, notify_token_listeners, read_env_overrides, derive_work_dir_paths
from .async_utils import run_async
from .i18n import tf

# ═══════════════════════════════════════════════════════════════════════
#  CHIFFREMENT AU REPOS DES SECRETS STOCKÉS EN BASE (§sécurité, audit
#  2026-09-26) — mot de passe WiFi (wifi_networks.password) et mot de passe
#  utilisateur système (system_user_password.password) étaient stockés en
#  clair dans le fichier SQLite : quiconque pouvait lire ce seul fichier
#  (sauvegarde, copie, autre utilisateur de la machine, fuite du .db lors
#  d'un support technique...) récupérait directement des mots de passe
#  réels, système ou WiFi. Chiffrés ici avec Fernet (AES-128-CBC + HMAC,
#  via le paquet 'cryptography' déjà utilisé ailleurs dans le projet pour
#  d'autres chiffrements), clé dans un fichier séparé à permissions restreintes
#  (0600), à côté de la base. Limite assumée, comme documentée dans
#  pour les autres clés chiffrées : protège contre la lecture
#  du seul fichier .db, pas contre un accès complet à la machine (qui
#  donnerait aussi accès au fichier clé). Les valeurs legacy en clair
#  (avant ce correctif) restent lisibles telles quelles et sont re-
#  chiffrées automatiquement au prochain enregistrement.
_ENC_PREFIX = "enc:v1:"

def _get_secret_key(db_path: Path):
    """Clé Fernet locale, créée au besoin (0600), à côté de la base."""
    key_path = db_path.parent / ".gy_secret.key"
    try:
        if key_path.exists():
            return key_path.read_bytes()
        from cryptography.fernet import Fernet
        key_path.parent.mkdir(parents=True, exist_ok=True)
        key = Fernet.generate_key()
        key_path.write_bytes(key)
        try:
            os.chmod(key_path, 0o600)
        except Exception:
            signaler_erreur()
        return key
    except Exception as e:
        global_log(tf("database.py:log:68:19", e))
        return None

def _encrypt_secret(db_path: Path, plaintext: str) -> str:
    """Chiffre `plaintext` pour stockage en base. Dégrade silencieusement
    vers du clair si le paquet 'cryptography' ou la clé sont indisponibles
    (mieux vaut fonctionner en clair que planter l'enregistrement)."""
    if not plaintext:
        return plaintext
    try:
        from cryptography.fernet import Fernet
        key = _get_secret_key(db_path)
        if not key:
            return plaintext
        return _ENC_PREFIX + Fernet(key).encrypt(plaintext.encode("utf-8")).decode("ascii")
    except Exception as e:
        global_log(tf("database.py:log:84:19", e))
        return plaintext

def _decrypt_secret(db_path: Path, value: str) -> str:
    """Déchiffre une valeur produite par _encrypt_secret. Une valeur sans
    le préfixe est une valeur legacy déjà en clair (ou vide) : renvoyée
    telle quelle pour rester compatible avec les bases existantes."""
    if not value or not value.startswith(_ENC_PREFIX):
        return value
    try:
        from cryptography.fernet import Fernet
        key = _get_secret_key(db_path)
        if not key:
            return ""
        token = value[len(_ENC_PREFIX):]
        return Fernet(key).decrypt(token.encode("ascii")).decode("utf-8")
    except Exception as e:
        global_log(tf("database.py:log:101:19", e))
        return ""

def encrypt_browser_secret(config: dict, plaintext: str) -> str:
    """Carnet d'identifiants du navigateur : chiffre un mot de passe (même clé locale 0600 que le WiFi)."""
    return _encrypt_secret(_get_db_path(config.get("db_path")), plaintext)

def decrypt_browser_secret(config: dict, value: str) -> str:
    """Inverse de encrypt_browser_secret (valeur legacy en clair renvoyée telle quelle)."""
    return _decrypt_secret(_get_db_path(config.get("db_path")), value)

# ═══════════════════════════════════════════════════════════════════════
#  SQLITE ENGINE — CONFIG + SMART MEMORY + LOGS
# ═══════════════════════════════════════════════════════════════════════

# Rôles IA par défaut : source unique pour amorcer (seed) la table ai_prompts
DEFAULT_AI_PROMPTS = {
    "Élaborateur": "Tu es un expert algorithmique de processus métier. Tu sais décomposer un problème complexe en tâches techniques précises, ordonnées et réalisables. Réponds UNIQUEMENT avec un tableau JSON d'étapes : [{'etape': 1, 'tache': '...', 'fichier': '...', 'details': '...'}].",
    "Prof de programmation": "Tu es un professeur de programmation pédagogue et expert. Tu expliques les concepts clairement. Réponds UNIQUEMENT avec un objet JSON : {'explication': '...', 'exemple_code': '...', 'bonnes_pratiques': ['...']}.",
    "Expert en Django": "Tu es un architecte logiciel Django Senior. Tu privilégies les bonnes pratiques et la sécurité. Réponds UNIQUEMENT avec un objet JSON : {'analyse': '...', 'fichiers_a_modifier': ['...'], 'code_propose': '...'}.",
    "Traducteur": "Tu es un traducteur technique expert. Tu traduis les demandes avec une précision absolue. Réponds UNIQUEMENT avec un objet JSON : {'original': '...', 'traduction': '...'}.",
    "Expert Linux": "Tu es un administrateur système Linux et DevOps expert. Tu fournis des commandes shell optimisées. Réponds UNIQUEMENT avec un objet JSON : {'commande': '...', 'explication': '...', 'avertissements': '...'}.",
    "Expert en astuce en informatique": "Tu es un guru de l'informatique. Tu donnes des astuces et solutions ingénieuses. Réponds UNIQUEMENT avec un objet JSON : {'astuce': '...', 'contexte_utilisation': '...', 'gain_estime': '...'}.",
    "Bloc: function": "Tu es un expert Python Senior spécialisé en optimisation et clean code.",
    "Bloc: class": "Tu es un architecte logiciel Python expert en POO.",
    "Bloc: django_model": "Tu es un expert Django ORM. Tu maîtrises les relations et validations.",
    "Bloc: django_view": "Tu es un expert Django Views. Tu privilégies les Class-Based Views ou fonctions optimisées.",
    "Bloc: django_form": "Tu es un expert Django Forms.",
    "Bloc: django_settings": "Tu es un expert configuration Django sécurisée.",
    "Bloc: django_url": "Tu es un expert Django URL routing.",
    "Bloc: template": "Tu es un expert Django Templates (Jinja2).",
    "Bloc: javascript": "Tu es un développeur JavaScript moderne (ES6+).",
    "Bloc: c_block": "Tu es un expert C/C++ système.",
    "Bloc: shell": "Tu es un expert Bash/Linux.",
    "Bloc: css": "Tu es un expert CSS moderne.",
    "Bloc: business_process": "Tu es un expert algorithmique de processus métier Django. Tu sais décomposer un problème complexe en tâches techniques précises et ordonnées.",
    "Bloc: other": "Tu es un assistant de codage polyvalent.",
    "Système: génération de code": "Tu es un moteur de génération de code strict. Tu ne parles pas, tu codes.",
    "Système: rôle par défaut du chat": "Tu es un assistant IA polyvalent.",
    # ── Prompts « Système » : consignes internes du moteur IA, éditables ici ──
    # (placeholders remplacés à l'exécution : {fichier}, {langue})
    "Système: format — modification contextuelle": "RÈGLE ABSOLUE : Réponds UNIQUEMENT par le code du bloc cible modifié. Pas de markdown, pas de texte.",
    "Système: format — optimisation C/C++": "RÈGLE ABSOLUE : Réponds UNIQUEMENT avec le code C/C++ complet, entouré d'un bloc balisé ```cpp ... ``` (ou ```c ... ```). Aucun texte hors du bloc, aucun autre langage.",
    "Système: format — commande shell": "RÈGLE ABSOLUE : Réponds UNIQUEMENT par la commande shell exacte. Pas d'explication, pas de markdown.",
    "Système: format — analyse de logs": "Réponds en texte libre et complet : explique l'erreur probable, sa cause, et une solution concrète. Aucun format imposé, pas de JSON obligatoire.",
    "Système: format — processus métier": "Réponds en texte libre, en suivant les instructions de ton rôle. Aucun format n'est imposé par le système.",
    "Système: format — explication": "RÈGLE ABSOLUE : Tu expliques UNIQUEMENT ce que fait le code fourni, en français clair et accessible, comme à quelqu'un qui doit comprendre ce bloc avant de le modifier. Tu ne proposes AUCUNE modification, correction, optimisation ni recommandation. Tu n'inventes rien, tu ne supposes rien et tu ne vas chercher aucune information en dehors du code fourni : tu décris fidèlement sa logique et son comportement réel, étape par étape si utile. Réponds en texte libre, sans bloc de code, sans JSON.",
    "Système: format — par défaut": "RÈGLE ABSOLUE : Ne réponds QUE par le code modifié ou la réponse demandée. N'ajoute AUCUN texte explicatif superflu.",
    "Système: générateur de projet complet": "Tu es un générateur de projet complet. Pour CHAQUE fichier du projet, tu DOIS écrire une ligne d'en-tête de la forme :\n### chemin/relatif/au/projet/fichier.ext\nimmédiatement suivi d'un bloc de code :\n```lang\n<code complet du fichier>\n```\nNe mets AUCUN texte entre le nom de fichier et le bloc de code. Génère tous les fichiers nécessaires pour un projet fonctionnel.",
    "Système: modification de fichier entier": "Tu es un expert en modification de code. Tu reçois un fichier entier et une instruction. Tu retournes UNIQUEMENT le fichier entier modifié dans un seul bloc de code entre ``` et ```. Pas de texte avant ni après. Pas d'explication. Fichier complet uniquement.",
    "Système: génération de fichier": "Tu es un générateur de code expert. Tu génères le contenu COMPLET du fichier `{fichier}`. RÈGLE ABSOLUE : réponds UNIQUEMENT avec un seul bloc de code entre ``` et ```. Pas de texte avant, pas de texte après. Pas d'explication. Le bloc doit contenir la totalité du fichier, prêt à être sauvegardé.",
    "Système: traducteur (français)": "Tu es un traducteur technique. Tu réponds toujours en français, uniquement par la traduction, sans commentaire. Conserve tels quels les noms de commandes, d'options, de paquets, les chemins, les URL et le code ; garde les retours à la ligne.",
    "Système: traducteur (autres langues)": "You are a technical translator. You always answer in {langue}, with the translation only, without any comment. Keep command names, options, package names, paths, URLs and code unchanged; keep the line breaks.",
    "Système: recherche de modules Python": "Liste des modules Python pour la demande. Réponds UNIQUEMENT par une liste, un module par ligne, au format :\nPy:nom_du_module\nPy:nom_du_module",
    "Système: recherche de commandes Linux": "Liste des commandes Linux pour la demande. Réponds UNIQUEMENT par une liste, une commande par ligne, au format :\nCmd:nom_commande\nCmd:nom_commande",
}

def _get_db_path(cfg_override: str = None) -> Path:
    path_str = cfg_override if cfg_override else DEFAULT_CONFIG["db_path"]
    return Path(path_str)

def _ensure_column(con: sqlite3.Connection, table: str, column: str, definition: str):
    import re as _re
    if not _re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', table):
        raise ValueError(f"Nom de table invalide : {table!r}")
    if not _re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', column):
        raise ValueError(f"Nom de colonne invalide : {column!r}")
    """Ajoute une colonne à une table existante si elle n'y est pas déjà (migration douce)."""
    try:
        rows = con.execute(f"PRAGMA table_info({table})").fetchall()
        existing = {r[1] for r in rows}
        if column not in existing:
            con.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
    except Exception as e:
        global_log(tf("database.py:log:158:19", table, column, e))

def _init_db(db_path: Path):
    try:
        db_path.parent.mkdir(parents=True, exist_ok=True)
    except (PermissionError, OSError) as e:
        # db_path découle de GS_ROOT_DIR (voir config._ensure_writable_root),
        # déjà vérifié inscriptible au chargement de config.py — mais on
        # journalise clairement plutôt que de laisser une traceback brute
        # remonter si les droits ont changé entre-temps.
        global_log(tf("database.py:log:168:19", db_path.parent, e))
        raise
    con = sqlite3.connect(str(db_path))
    cur = con.cursor()

    cur.execute("CREATE TABLE IF NOT EXISTS config (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    cur.execute("CREATE TABLE IF NOT EXISTS recent_projects (id INTEGER PRIMARY KEY AUTOINCREMENT, path TEXT UNIQUE NOT NULL, opened_at TEXT NOT NULL)")
    cur.execute("CREATE TABLE IF NOT EXISTS memory (id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL, file_path TEXT NOT NULL, block_name TEXT, action TEXT, ts TEXT NOT NULL, UNIQUE(project, file_path, block_name))")

    # Réseaux WiFi mémorisés — sur système live, NetworkManager perd ses
    # propres profils de connexion à chaque redémarrage. On persiste donc
    # nous-mêmes les identifiants ici (dans l'unique DB à la racine, qui,
    # elle, survit au redémarrage) pour permettre une reconnexion en un
    # clic — voire automatique — au lieu de tout ressaisir à chaque fois.
    cur.execute("""
        CREATE TABLE IF NOT EXISTS wifi_networks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ssid TEXT UNIQUE NOT NULL,
            password TEXT,
            security TEXT DEFAULT 'WPA',
            autoconnect INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            last_connected_at TEXT
        )
    """)
    # Réseau caché (SSID non diffusé, invisible au scan) : nmcli a besoin de
    # l'indication `hidden yes` à CHAQUE connexion, pas seulement la première
    # fois — sans ça la reconnexion (bouton "Se connecter" sur un réseau
    # mémorisé, ou l'auto-connexion au démarrage) échoue silencieusement
    # pour ces réseaux, même déjà enregistrés avec le bon mot de passe.
    _ensure_column(con, "wifi_networks", "hidden", "INTEGER DEFAULT 0")

    # Profil AntiMicroX par manette — auparavant une seule instance
    # appliquait le même profil à TOUTES les manettes détectées ; on
    # mémorise ici le profil choisi pour CHAQUE manette (identifiée par son
    # GUID SDL, stable pour un même appareil physique entre deux
    # branchements — contrairement à l'index, qui peut se décaler selon
    # l'ordre de branchement), pour pouvoir relancer automatiquement chaque
    # manette avec son propre profil (voir widgets/control_panel.py).
    cur.execute("""
        CREATE TABLE IF NOT EXISTS antimicrox_manette_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            controller_guid TEXT UNIQUE NOT NULL,
            controller_name TEXT,
            profile_path TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    # Mot de passe de l'utilisateur système réel (session graphique), pour
    # pouvoir le modifier depuis l'appli lancée en root et re-proposer/éditer
    # la même valeur au prochain lancement — même principe de persistance
    # que pour les réseaux WiFi ci-dessus.
    cur.execute("""
        CREATE TABLE IF NOT EXISTS system_user_password (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT,
            updated_at TEXT NOT NULL
        )
    """)
    
    # Cache Commandes Shell
    cur.execute("""
        CREATE TABLE IF NOT EXISTS ai_cmd_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            intent_hash TEXT UNIQUE NOT NULL,
            command TEXT NOT NULL,
            is_process INTEGER DEFAULT 0,
            validated INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)
    _ensure_column(con, "ai_cmd_cache", "validated", "INTEGER DEFAULT 0")

    # Cache Blocs de Code
    cur.execute("""
        CREATE TABLE IF NOT EXISTS ai_block_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            intent_hash TEXT UNIQUE NOT NULL,
            content TEXT NOT NULL,
            block_type TEXT DEFAULT 'code',
            validated INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)
    _ensure_column(con, "ai_block_cache", "validated", "INTEGER DEFAULT 0")

    # Cache Processus & JSON (Élaborateur)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS ai_process_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            intent_hash TEXT UNIQUE NOT NULL,
            json_content TEXT NOT NULL,
            role_type TEXT DEFAULT 'general',
            validated INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)
    _ensure_column(con, "ai_process_cache", "validated", "INTEGER DEFAULT 0")

    # Table Prompts IA
    cur.execute("""
        CREATE TABLE IF NOT EXISTS ai_prompts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            content TEXT NOT NULL,
            category TEXT DEFAULT 'custom',
            is_default INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    # Seed des prompts par défaut
    now = datetime.now().isoformat()
    for name, content in DEFAULT_AI_PROMPTS.items():
        cur.execute(
            "INSERT OR IGNORE INTO ai_prompts (name, content, category, is_default, created_at, updated_at) VALUES (?, ?, 'default', 1, ?, ?)",
            (name, content, now, now)
        )

    # Compteur de tokens IA (headerbar) — une seule ligne (id=1), persistée
    # ici pour survivre à la fermeture de l'app (même base unique que tout
    # le reste). period_start = début de la période de comptage EN COURS
    # (recalculé/aligné sur le calendrier selon token_reset_period — voir
    # _token_usage_row ci-dessous) ; lifetime_total n'est jamais remis à 0.
    cur.execute("""
        CREATE TABLE IF NOT EXISTS token_usage (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            period_start TEXT NOT NULL,
            prompt_tokens INTEGER NOT NULL DEFAULT 0,
            completion_tokens INTEGER NOT NULL DEFAULT 0,
            total_tokens INTEGER NOT NULL DEFAULT 0,
            lifetime_total INTEGER NOT NULL DEFAULT 0
        )
    """)
    # reset_period = réglage en vigueur au dernier passage ; period_anchor = borne calendaire servant à
    # détecter une nouvelle période (period_start reste la vraie date de début du cumul affiché).
    _ensure_column(con, "token_usage", "reset_period", "TEXT")
    _ensure_column(con, "token_usage", "period_anchor", "TEXT")

    con.commit()
    con.close()

# ═══════════════════════════════════════════════════════════════════════
#  FONCTIONS DE CONFIGURATION & MÉMOIRE PROJET
# ═══════════════════════════════════════════════════════════════════════

def _migrer_api_plugins_off(db_path, cfg: dict, cles_base: set):
    """Migration UNIQUE (08/10/2026) : le serveur API plugins est désactivé par défaut, mais l'ancien défaut True
    avait été enregistré en base (save_config écrit toute la config) et dans .conf, et l'emportait sur le nouveau
    défaut du code. Au premier chargement après cette version : on force False (base, .conf, config en mémoire),
    puis le marqueur empêche toute répétition — le toggle de la barre d'activité droite reste libre ensuite."""
    if "plugin_api_off_migre" in cles_base:
        return
    cfg["plugin_api_enabled"] = False
    cfg["plugin_api_off_migre"] = True
    con = sqlite3.connect(str(db_path))
    con.executemany("INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)",
                    [("plugin_api_enabled", "false"), ("plugin_api_off_migre", "true")])
    con.commit()
    con.close()
    if DEFAULT_CONFIG.get("plugin_api_enabled"):  # .conf ancien : sinon une base neuve repartirait sur True
        DEFAULT_CONFIG["plugin_api_enabled"] = False
        try:
            from .config import save_conf_file, WEB_AI_LINKS
            save_conf_file(DEFAULT_CONFIG, WEB_AI_LINKS)
        except Exception as e:
            global_log(tf("database.py:log:333:23", type(e).__name__))


def load_config(db_path_override: str = None, log_path_override: str = None) -> dict:
    """Charge la config depuis la base SQLite.

    Base de données UNIQUE : toujours celle de DEFAULT_CONFIG["db_path"]
    (<dossier de travail>/db/gykhamine_studio.db), quel que
    soit le projet ouvert. On ne recalcule plus jamais un chemin de DB par
    projet (ancien comportement en dossier .gykhamine/ à la racine du
    projet) : ça créait une nouvelle base à chaque ouverture de projet et
    perdait la config (dont le WiFi mémorisé) enregistrée dans l'autre.
    db_path_override reste accepté pour un usage explicite ponctuel, mais
    n'est plus utilisé par l'app elle-même.

    Le fichier de log est toujours unique, dans le dossier de travail (<dossier de travail>/logs/studio.log),
    quel que soit le projet ouvert. log_path_override est ignoré intentionnellement."""
    db_path = _get_db_path(db_path_override)
    _init_db(db_path)
    cfg = dict(DEFAULT_CONFIG)
    try:
        con = sqlite3.connect(str(db_path))
        rows = con.execute("SELECT key, value FROM config").fetchall()
        con.close()
        for key, val in rows:
            try: cfg[key] = json.loads(val)
            except Exception: cfg[key] = val
        _migrer_api_plugins_off(db_path, cfg, {k for k, _ in rows})
    except Exception as e:
        global_log(tf("database.py:log:362:19", type(e).__name__, e))
    cfg.update(read_env_overrides())  # .env présent : ses lignes actives l'emportent sur la base (env_file.py)
    if db_path_override:
        cfg["db_path"] = str(db_path)
    # Le log est toujours dans <dossier de travail>/logs/studio.log — jamais dans un dossier projet ni dans le dossier personnel en dur
    cfg["log_file_path"] = DEFAULT_CONFIG["log_file_path"]
    return cfg


def get_last_work_dir() -> str:
    """Retourne le dernier dossier de travail choisi au démarrage, pour
    pré-remplir la page de configuration. Chaîne vide si c'est la toute
    première ouverture (la page de configuration proposera alors GS_ROOT_DIR
    par défaut — voir app.py: _on_activate)."""
    return last_work_dir()


def save_last_work_dir(work_dir: str) -> bool:
    """Mémorise le dossier de travail choisi (cache last_startup_paths.json, lu au lancement suivant). Lève d'abord le verrou
    lecture seule du disque qui le porte (gy_machine.lever_verrou) : le choix, le cache et l'enregistrement se font en une fois.
    Retourne False si le dossier reste impossible à écrire (message journalisé) : l'appelant ne doit alors pas basculer dessus."""
    ok, msg = lever_verrou(work_dir)
    if msg:
        global_log(tf(*msg))
    chosen = Path(work_dir)
    for wd in dict.fromkeys((chosen, BOOT_WORK_DIR)):   # le dossier de départ garde le pointeur vers le choix courant
        try:
            if wd == chosen or wd.is_dir():
                p = startup_paths_file(wd)
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(json.dumps({"work_dir": work_dir}), encoding="utf-8")
        except Exception as e:
            global_log(tf("database.py:log:391:19", type(e).__name__, e))
    return ok

def save_config(cfg: dict):
    db_path = _get_db_path(cfg.get("db_path"))
    _init_db(db_path)
    con = sqlite3.connect(str(db_path))
    for key, val in cfg.items():
        if key == "last_projects": continue
        con.execute("INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)", (key, json.dumps(val)))
    con.commit()
    con.close()

def add_recent_project(project_path: str, config: dict):
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    con = sqlite3.connect(str(db_path))
    now = datetime.now().isoformat()
    con.execute("INSERT OR REPLACE INTO recent_projects (path, opened_at) VALUES (?, ?)", (project_path, now))
    con.execute("DELETE FROM recent_projects WHERE id NOT IN (SELECT id FROM recent_projects ORDER BY opened_at DESC LIMIT 20)")
    con.commit()
    con.close()

def get_recent_projects(config: dict) -> list:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        rows = con.execute("SELECT path FROM recent_projects ORDER BY opened_at DESC LIMIT 20").fetchall()
        con.close()
        return [r[0] for r in rows if Path(r[0]).exists()]
    except Exception: return []

def memory_record(config: dict, project: str, file_path: str, block_name: str = None, action: str = "edit"):
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        con.execute("INSERT OR REPLACE INTO memory (project, file_path, block_name, action, ts) VALUES (?, ?, ?, ?, ?)", (project, file_path, block_name or "", action, datetime.now().isoformat()))
        con.commit()
        con.close()
    except Exception as e: 
        global_log(tf("database.py:log:432:19", e))

# ═══════════════════════════════════════════════════════════════════════
#  COMPTEUR DE TOKENS IA — persistance (survit à la fermeture de l'app)
# ═══════════════════════════════════════════════════════════════════════
# Objectif : suivre la consommation de tokens (prompt + réponse) échangés
# avec le moteur d'inférence (llama.cpp local OU fournisseur externe
# compatible OpenAI — voir ai_engine._moteur_inference_appel), pour donner
# une visibilité sur la dépendance/le coût des fournisseurs externes.
# Un seul point d'écriture (record_token_usage), appelé juste après chaque
# réponse IA reçue. La valeur vit dans l'unique base SQLite de l'app : elle
# est retrouvée telle quelle au prochain lancement, même après fermeture.

TOKEN_RESET_PERIOD_LABELS = {
    "hour":  "Toutes les heures",
    "day":   "Chaque jour",
    "week":  "Chaque semaine",
    "month": "Chaque mois",
    "never": "Jamais (cumul seul)",
}

def _token_period_start(period: str, now: datetime) -> datetime:
    """Début (calendaire) de la période de comptage EN COURS pour `period`,
    à partir de `now`. Ex : period="day" → aujourd'hui 00:00. Sert à décider
    si le compteur doit être remis à 0 (nouvelle période entamée)."""
    if period == "hour":
        return now.replace(minute=0, second=0, microsecond=0)
    if period == "day":
        return now.replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "week":
        monday = now - timedelta(days=now.weekday())
        return monday.replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "month":
        return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return None  # "never" : pas de réinitialisation automatique

def _token_usage_row(con: sqlite3.Connection, period: str, now: datetime = None) -> tuple:
    """Lit la ligne unique token_usage, applique une éventuelle réinitialisation
    de période (et la persiste), puis retourne
    (period_start: datetime, prompt, completion, total, lifetime).
    Appelée aussi bien en lecture (get_token_usage) qu'en écriture
    (record_token_usage) : c'est ce qui permet au compteur de "se retrouver"
    correct au prochain lancement même si la période a changé pendant que
    l'app était fermée."""
    now = now or datetime.now()
    expected_start = _token_period_start(period, now)
    row = con.execute(
        "SELECT period_start, prompt_tokens, completion_tokens, total_tokens, lifetime_total, reset_period, period_anchor "
        "FROM token_usage WHERE id = 1"
    ).fetchone()
    if row is None:
        start = expected_start or now
        con.execute(
            "INSERT INTO token_usage (id, period_start, prompt_tokens, completion_tokens, total_tokens, lifetime_total, reset_period, period_anchor) "
            "VALUES (1, ?, 0, 0, 0, 0, ?, ?)",
            (start.isoformat(), period, start.isoformat()),
        )
        return start, 0, 0, 0, 0

    start_str, prompt_tok, completion_tok, total_tok, lifetime, saved_period, anchor_str = row
    try:
        start_dt = datetime.fromisoformat(start_str)
    except Exception:
        start_dt = expected_start or now

    try:
        anchor = datetime.fromisoformat(anchor_str) if anchor_str else start_dt
    except ValueError:
        anchor = start_dt

    if saved_period and saved_period != period:
        # Changer le réglage ne remet rien à 0 : la nouvelle fréquence s'applique à partir de sa prochaine borne.
        anchor = expected_start or now
    elif expected_start is not None and anchor < expected_start:
        # La période configurée est révolue (ex: on a changé de jour/mois
        # depuis le dernier appel, y compris pendant que l'app était fermée)
        # → on repart à 0 pour la nouvelle période, sans toucher au cumul à vie.
        start_dt, anchor, prompt_tok, completion_tok, total_tok = expected_start, expected_start, 0, 0, 0
        con.execute(
            "UPDATE token_usage SET period_start = ?, prompt_tokens = 0, completion_tokens = 0, total_tokens = 0 WHERE id = 1",
            (start_dt.isoformat(),),
        )
    con.execute("UPDATE token_usage SET reset_period = ?, period_anchor = ? WHERE id = 1", (period, anchor.isoformat()))
    return start_dt, prompt_tok, completion_tok, total_tok, lifetime

def _token_usage_dict(cfg: dict, start_dt: datetime, prompt_tok: int, completion_tok: int, total_tok: int, lifetime: int) -> dict:
    period = cfg.get("token_reset_period", "month")
    return {
        "reset_period": period,
        "reset_period_label": TOKEN_RESET_PERIOD_LABELS.get(period, period),
        "period_start": start_dt.isoformat(),
        "period_start_display": start_dt.strftime("%d/%m/%Y %H:%M"),
        "prompt_tokens": prompt_tok,
        "completion_tokens": completion_tok,
        "total_tokens": total_tok,
        "lifetime_total": lifetime,
    }

def get_token_usage(config: dict) -> dict:
    """Retourne l'état courant du compteur (avec réinitialisation de période
    appliquée si besoin — voir _token_usage_row). Ne coûte qu'une lecture
    SQLite ; peut être appelée librement (ex: à l'ouverture de l'app, ou en
    rafraîchissement périodique du widget)."""
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    period = config.get("token_reset_period", "month")
    try:
        con = sqlite3.connect(str(db_path))
        start_dt, p, c, t, lt = _token_usage_row(con, period)
        con.commit()
        con.close()
        return _token_usage_dict(config, start_dt, p, c, t, lt)
    except Exception as e:
        global_log(tf("database.py:log:compteur_lecture", type(e).__name__, e))
        return _token_usage_dict(config, datetime.now(), 0, 0, 0, 0)

def record_token_usage(config: dict, usage: dict):
    """Ajoute la consommation d'un appel IA (dict "usage" au format OpenAI :
    prompt_tokens/completion_tokens/total_tokens) au compteur persistant, en
    tenant compte d'une éventuelle réinitialisation de période. Notifie
    ensuite les écouteurs (widget headerbar) avec le nouvel état."""
    if not usage:
        return
    try:
        p_add = int(usage.get("prompt_tokens") or 0)
        c_add = int(usage.get("completion_tokens") or 0)
        t_add = int(usage.get("total_tokens") or (p_add + c_add))
    except Exception:
        return
    if p_add <= 0 and c_add <= 0 and t_add <= 0:
        return

    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    period = config.get("token_reset_period", "month")
    try:
        con = sqlite3.connect(str(db_path))
        start_dt, p, c, t, lt = _token_usage_row(con, period)
        p, c, t, lt = p + p_add, c + c_add, t + t_add, lt + t_add
        con.execute(
            "UPDATE token_usage SET prompt_tokens = ?, completion_tokens = ?, total_tokens = ?, lifetime_total = ? WHERE id = 1",
            (p, c, t, lt),
        )
        con.commit()
        con.close()
        data = _token_usage_dict(config, start_dt, p, c, t, lt)
        notify_token_listeners(data)
        return data
    except Exception as e:
        global_log(tf("database.py:log:compteur_ecriture", type(e).__name__, e))

def reset_token_usage(config: dict) -> dict:
    """Réinitialisation manuelle immédiate de la période en cours (bouton
    dédié dans le widget), sans toucher au cumul à vie."""
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    period = config.get("token_reset_period", "month")
    now = datetime.now()
    start = _token_period_start(period, now) or now
    try:
        con = sqlite3.connect(str(db_path))
        row = con.execute("SELECT lifetime_total FROM token_usage WHERE id = 1").fetchone()
        lifetime = row[0] if row else 0
        con.execute(
            "INSERT OR REPLACE INTO token_usage (id, period_start, prompt_tokens, completion_tokens, total_tokens, lifetime_total, reset_period, period_anchor) "
            "VALUES (1, ?, 0, 0, 0, ?, ?, ?)",
            (start.isoformat(), lifetime, period, start.isoformat()),
        )
        con.commit()
        con.close()
        data = _token_usage_dict(config, start, 0, 0, 0, lifetime)
        notify_token_listeners(data)
        return data
    except Exception as e:
        global_log(tf("database.py:log:594:19", type(e).__name__, e))
        return _token_usage_dict(config, start, 0, 0, 0, 0)


def carry_token_usage(old_db: str, new_db: str):
    """Fait suivre le compteur quand la base change (dossier de travail ou chemin de base modifié).
    La base de destination est gardée telle quelle si son cumul à vie est supérieur."""
    if not old_db or not new_db or Path(old_db) == Path(new_db) or not Path(old_db).is_file():
        return
    cols = "period_start, prompt_tokens, completion_tokens, total_tokens, lifetime_total, reset_period, period_anchor"
    try:
        _init_db(Path(old_db))
        _init_db(Path(new_db))
        src = sqlite3.connect(str(old_db))
        row = src.execute(f"SELECT {cols} FROM token_usage WHERE id = 1").fetchone()
        src.close()
        if row is None:
            return
        dst = sqlite3.connect(str(new_db))
        cur = dst.execute("SELECT lifetime_total FROM token_usage WHERE id = 1").fetchone()
        if cur is None or row[4] >= cur[0]:
            dst.execute(f"INSERT OR REPLACE INTO token_usage (id, {cols}) VALUES (1, ?, ?, ?, ?, ?, ?, ?)", row)
            dst.commit()
        dst.close()
    except Exception as e:
        global_log(tf("database.py:log:compteur_ecriture", type(e).__name__, e))


def _get_log_path(config: dict) -> Path:
    p = Path(config.get("log_file_path", DEFAULT_CONFIG["log_file_path"]))
    try:
        p.parent.mkdir(exist_ok=True)   # NON récursif : jamais de racine du dossier de travail fabriquée par un journal
    except OSError:
        pass
    return p

def log_to_file(config: dict, message: str):
    try:
        with journal_fichier.ouvrir(_get_log_path(config)) as f:
            f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {message}\n")
    except FileNotFoundError:
        return   # dossier de travail absent : pas de journal sur disque (et pas de rebond vers global_log)
    except Exception as e: 
        global_log(tf("database.py:log:608:19", e))

# ═══════════════════════════════════════════════════════════════════════
#  CACHES IA (COMMANDES, BLOCS, PROCESSUS) & VALIDATION
# ═══════════════════════════════════════════════════════════════════════

def _get_intent_hash(intent: str) -> str:
    return hashlib.md5(intent.strip().lower().encode('utf-8')).hexdigest()

def get_cached_command(intent: str) -> dict:
    db_path = _get_db_path()
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        row = con.execute("SELECT command, is_process FROM ai_cmd_cache WHERE intent_hash = ?", (_get_intent_hash(intent),)).fetchone()
        con.close()
        if row: return {"command": row[0], "is_process": bool(row[1])}
    except Exception as e:
        global_log(tf("database.py:log:626:19", type(e).__name__, e))
    return None

def save_command_to_cache(intent: str, command: str, is_process: bool = False):
    db_path = _get_db_path()
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        con.execute("INSERT OR REPLACE INTO ai_cmd_cache (intent_hash, command, is_process, created_at) VALUES (?, ?, ?, ?)", 
                    (_get_intent_hash(intent), command, int(is_process), datetime.now().isoformat()))
        con.commit(); con.close()
    except Exception as e: global_log(tf("database.py:log:637:38", e))

def get_cached_block(intent: str) -> dict:
    db_path = _get_db_path()
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        row = con.execute("SELECT content, block_type FROM ai_block_cache WHERE intent_hash = ?", (_get_intent_hash(intent),)).fetchone()
        con.close()
        if row: return {"content": row[0], "block_type": row[1]}
    except Exception as e:
        global_log(tf("database.py:log:648:19", type(e).__name__, e))
    return None

def save_block_to_cache(intent: str, content: str, block_type: str = 'code'):
    db_path = _get_db_path()
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        con.execute("INSERT OR REPLACE INTO ai_block_cache (intent_hash, content, block_type, created_at) VALUES (?, ?, ?, ?)", 
                    (_get_intent_hash(intent), content, block_type, datetime.now().isoformat()))
        con.commit(); con.close()
    except Exception as e: global_log(tf("database.py:log:659:38", e))

def get_cached_process(intent: str) -> dict:
    db_path = _get_db_path()
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        row = con.execute("SELECT json_content, role_type FROM ai_process_cache WHERE intent_hash = ?", (_get_intent_hash(intent),)).fetchone()
        con.close()
        if row: return {"json_content": row[0], "role_type": row[1]}
    except Exception as e:
        global_log(tf("database.py:log:670:19", type(e).__name__, e))
    return None

def save_process_to_cache(intent: str, json_content: str, role_type: str = 'general'):
    db_path = _get_db_path()
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        con.execute("INSERT OR REPLACE INTO ai_process_cache (intent_hash, json_content, role_type, created_at) VALUES (?, ?, ?, ?)", 
                    (_get_intent_hash(intent), json_content, role_type, datetime.now().isoformat()))
        con.commit(); con.close()
    except Exception as e: global_log(tf("database.py:log:681:38", e))

_VALIDATION_TABLES = {
    "cmd":     ("ai_cmd_cache",    "command"),
    "block":   ("ai_block_cache",  "content"),
    "process": ("ai_process_cache","json_content"),
}

def is_cache_validated(intent: str, cache_type: str) -> bool:
    if cache_type not in _VALIDATION_TABLES:
        return False
    table, _ = _VALIDATION_TABLES[cache_type]
    db_path = _get_db_path()
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        cols = {r[1] for r in con.execute(f"PRAGMA table_info({table})").fetchall()}
        if "validated" not in cols:
            con.close()
            return False
        row = con.execute(f"SELECT validated FROM {table} WHERE intent_hash = ?", (_get_intent_hash(intent),)).fetchone()
        con.close()
        return bool(row and row[0])
    except Exception as e:
        global_log(tf("database.py:log:705:19", cache_type, e))
        return False

def mark_cache_validated(intent: str, cache_type: str, validated: bool = True) -> bool:
    if cache_type not in _VALIDATION_TABLES:
        return False
    table, _ = _VALIDATION_TABLES[cache_type]
    db_path = _get_db_path()
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        cols = {r[1] for r in con.execute(f"PRAGMA table_info({table})").fetchall()}
        if "validated" not in cols:
            con.close()
            return False
        intent_hash = _get_intent_hash(intent)
        cur = con.execute(
            f"UPDATE {table} SET validated = ? WHERE intent_hash = ?",
            (1 if validated else 0, intent_hash)
        )
        con.commit()
        updated = cur.rowcount
        if updated == 0:
            # La réponse n'est pas encore en cache — on insère une ligne minimale
            # pour permettre quand même de marquer la validation
            try:
                con.execute(
                    f"INSERT OR IGNORE INTO {table} (intent_hash, validated) VALUES (?, ?)",
                    (intent_hash, 1 if validated else 0)
                )
                con.commit()
                updated = 1
            except Exception:
                signaler_erreur()  # la table peut avoir des colonnes NOT NULL — on ignore
        con.close()
        return updated > 0
    except Exception as e:
        global_log(tf("database.py:log:742:19", cache_type, e))
        return False

# ═══════════════════════════════════════════════════════════════════════
#  RÉSEAU & UTILITAIRES SYSTÈME
# ═══════════════════════════════════════════════════════════════════════

def is_port_in_use(port: int, host: str = "0.0.0.0") -> bool:
    # IPv4 ET IPv6 : un service lié seulement à ::1 / [::] doit aussi compter comme « port occupé ».
    from .net_dualstack import port_in_use
    return port_in_use(port, host)

def find_free_port(start_port: int, end_port: int, host: str = "0.0.0.0") -> int:
    for port in range(start_port, end_port + 1):
        if not is_port_in_use(port, host): return port
    return None

def kill_process_on_port(port: int) -> bool:
    try:
        result = subprocess.run(["lsof", f"-ti:{int(port)}"], capture_output=True, text=True)
        if result.stdout.strip():
            for pid in result.stdout.strip().split('\n'):
                if pid.strip().isdigit():
                    subprocess.run(["kill", "-9", pid.strip()])
            return True
    except Exception as e:
        global_log(tf("database.py:log:768:19", type(e).__name__, e))
    return False


# ── Variantes asynchrones (async_utils.run_async) ───────────────────────
# is_port_in_use/find_free_port peuvent bloquer jusqu'à ~1s PAR PORT testé
# (timeout socket), et find_free_port scanne parfois toute une plage —
# potentiellement de nombreuses secondes cumulées si appelée directement
# depuis un clic GTK (ex: widgets/control_panel.py). kill_process_on_port
# lance des sous-processus (lsof + kill). Les trois fonctions synchrones
# ci-dessus restent inchangées (compatibilité) ; ces variantes *_async sont
# à utiliser depuis tout nouveau code GTK pour ne jamais geler l'interface.
def is_port_in_use_async(port: int, host: str = "0.0.0.0", on_done=None, on_error=None) -> None:
    """Version non bloquante de is_port_in_use() : `on_done(bool)` est
    rappelé sur le thread GTK principal (voir async_utils.run_async)."""
    run_async(lambda: is_port_in_use(port, host), on_done=on_done, on_error=on_error)


def find_free_port_async(start_port: int, end_port: int, host: str = "0.0.0.0", on_done=None, on_error=None) -> None:
    """Version non bloquante de find_free_port() : `on_done(port|None)` est
    rappelé sur le thread GTK principal (voir async_utils.run_async)."""
    run_async(lambda: find_free_port(start_port, end_port, host), on_done=on_done, on_error=on_error)


def kill_process_on_port_async(port: int, on_done=None, on_error=None) -> None:
    """Version non bloquante de kill_process_on_port() : `on_done(bool)` est
    rappelé sur le thread GTK principal (voir async_utils.run_async)."""
    run_async(lambda: kill_process_on_port(port), on_done=on_done, on_error=on_error)

# ═══════════════════════════════════════════════════════════════════════
#  GESTION DES PROMPTS IA (CRUD)
# ═══════════════════════════════════════════════════════════════════════

# ── Prompts dans la langue de l'interface ────────────────────────────────
# La base stocke UN texte par prompt (celui livré en français, ou la version modifiée par l'utilisateur). Les textes livrés sont
# traduits dans les catalogues i18n (clé « database.py:prompt:<nom> »). Règle : un prompt resté tel que livré (dans N'IMPORTE quelle
# langue) suit la langue de l'interface ; un prompt modifié par l'utilisateur est servi tel quel, jamais écrasé par la traduction.
def _cle_prompt(name: str) -> str:
    return f"database.py:prompt:{name}"

def _localiser_prompt(name: str, content: str) -> str:
    try:
        if name not in DEFAULT_AI_PROMPTS:
            return content
        from .i18n import prompt_texts, t_prompt
        connus = prompt_texts(_cle_prompt(name)) | {DEFAULT_AI_PROMPTS[name]}
        if (content or "").strip() in {c.strip() for c in connus}:
            return t_prompt(_cle_prompt(name)) or content
    except Exception as e:
        global_log(f"⚠️ prompt « {name} » non localisé : {e}")
    return content

def nom_affiche(name: str) -> str:
    """Nom d'un prompt livré, traduit pour l'affichage (l'identifiant en base reste le nom français : le code s'en sert comme clé)."""
    try:
        from .i18n import t_ou
        return t_ou(f"database.py:promptname:{name}", name)
    except Exception:
        return name


def get_all_prompts() -> list:
    db_path = _get_db_path()
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        rows = con.execute("SELECT id, name, content, category, is_default, created_at, updated_at FROM ai_prompts ORDER BY is_default DESC, name COLLATE NOCASE ASC").fetchall()
        con.close()
        return [
            {"id": r[0], "name": r[1], "content": _localiser_prompt(r[1], r[2]), "category": r[3], "is_default": bool(r[4]), "created_at": r[5], "updated_at": r[6]}
            for r in rows
        ]
    except Exception as e:
        global_log(tf("database.py:log:813:19", e))
        return []

def get_prompt(name: str) -> dict:
    db_path = _get_db_path()
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        row = con.execute("SELECT name, content, category, is_default FROM ai_prompts WHERE name = ?", (name,)).fetchone()
        con.close()
        if row:
            return {"name": row[0], "content": _localiser_prompt(row[0], row[1]), "category": row[2], "is_default": bool(row[3])}
    except Exception as e:
        global_log(tf("database.py:log:826:19", name, e))
    return None

def prompt_systeme(name: str, **valeurs) -> str:
    """Contenu d'un prompt du Gestionnaire (base d'abord, repli sur DEFAULT_AI_PROMPTS si la base est
    inaccessible ou si le prompt a été vidé). Les placeholders {cle} sont remplacés par str.replace
    (et non str.format) : un prompt édité peut contenir des accolades JSON sans risque."""
    contenu = ""
    try:
        stored = get_prompt(name)
        if stored and (stored.get("content") or "").strip():
            contenu = stored["content"]
    except Exception:
        contenu = ""
    if not contenu:
        try:
            from .i18n import t_prompt
            contenu = t_prompt(_cle_prompt(name))
        except Exception:
            contenu = ""
        contenu = contenu or DEFAULT_AI_PROMPTS.get(name, "")
    for cle, val in valeurs.items():
        contenu = contenu.replace("{" + cle + "}", str(val))
    return contenu

def save_prompt(name: str, content: str, category: str = "custom") -> bool:
    db_path = _get_db_path()
    _init_db(db_path)
    now = datetime.now().isoformat()
    try:
        con = sqlite3.connect(str(db_path))
        existing = con.execute("SELECT is_default FROM ai_prompts WHERE name = ?", (name,)).fetchone()
        if existing:
            con.execute("UPDATE ai_prompts SET content = ?, updated_at = ? WHERE name = ?", (content, now, name))
        else:
            con.execute("INSERT INTO ai_prompts (name, content, category, is_default, created_at, updated_at) VALUES (?, ?, ?, 0, ?, ?)", (name, content, category, now, now))
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:843:19", name, e))
        return False

def delete_prompt(name: str) -> bool:
    db_path = _get_db_path()
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        row = con.execute("SELECT is_default FROM ai_prompts WHERE name = ?", (name,)).fetchone()
        if row and row[0]:
            con.close()
            return False
        con.execute("DELETE FROM ai_prompts WHERE name = ?", (name,))
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:859:19", name, e))
        return False

# ═══════════════════════════════════════════════════════════════════════
#  ADMINISTRATION DU CACHE IA (GESTION / PURGE)
# ═══════════════════════════════════════════════════════════════════════

AI_CACHE_TABLES = {
    "ai_cmd_cache": {"label": "🐚 Commandes shell", "content_col": "command"},
    "ai_block_cache": {"label": "🧩 Blocs de code", "content_col": "content"},
    "ai_process_cache": {"label": "📐 Processus (Élaborateur)", "content_col": "json_content"},
}

def get_cache_stats() -> dict:
    db_path = _get_db_path()
    _init_db(db_path)
    stats = {}
    try:
        con = sqlite3.connect(str(db_path))
        for table in AI_CACHE_TABLES:
            try: stats[table] = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            except Exception: stats[table] = 0
        con.close()
    except Exception as e:
        global_log(tf("database.py:log:883:19", e))
    return stats

def get_cache_entries(table: str, limit: int = 100) -> list:
    if table not in AI_CACHE_TABLES: return []
    db_path = _get_db_path()
    _init_db(db_path)
    content_col = AI_CACHE_TABLES[table]["content_col"]
    try:
        con = sqlite3.connect(str(db_path))
        rows = con.execute(f"SELECT intent_hash, {content_col}, created_at FROM {table} ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        con.close()
        return [{"intent_hash": r[0], "content": r[1], "created_at": r[2]} for r in rows]
    except Exception as e:
        global_log(tf("database.py:log:897:19", table, e))
        return []

def clear_cache_table(table: str) -> bool:
    if table not in AI_CACHE_TABLES: return False
    db_path = _get_db_path()
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        con.execute(f"DELETE FROM {table}")
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:910:19", table, e))
        return False

def delete_cache_entry(table: str, intent_hash: str) -> bool:
    if table not in AI_CACHE_TABLES: return False
    db_path = _get_db_path()
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        con.execute(f"DELETE FROM {table} WHERE intent_hash = ?", (intent_hash,))
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:923:19", table, e))
        return False

def update_cache_entry(table: str, intent_hash: str, new_content: str) -> bool:
    if table not in AI_CACHE_TABLES: return False
    db_path = _get_db_path()
    _init_db(db_path)
    content_col = AI_CACHE_TABLES[table]["content_col"]
    try:
        con = sqlite3.connect(str(db_path))
        con.execute(f"UPDATE {table} SET {content_col} = ? WHERE intent_hash = ?", (new_content, intent_hash))
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:937:19", table, e))
        return False

def clear_all_ai_cache() -> bool:
    return all(clear_cache_table(t) for t in AI_CACHE_TABLES)

# ═══════════════════════════════════════════════════════════════════════
#  GESTIONNAIRE DE BASE DE DONNÉES (PROJETS, MÉMOIRE, LOGS)
# ═══════════════════════════════════════════════════════════════════════

def get_recent_projects_full(config: dict) -> list:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        rows = con.execute("SELECT id, path, opened_at FROM recent_projects ORDER BY opened_at DESC").fetchall()
        con.close()
        return [{"id": r[0], "path": r[1], "opened_at": r[2], "exists": Path(r[1]).exists()} for r in rows]
    except Exception as e:
        global_log(tf("database.py:log:956:19", e))
        return []

def delete_recent_project(config: dict, project_id: int) -> bool:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        con.execute("DELETE FROM recent_projects WHERE id = ?", (project_id,))
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:968:19", e))
        return False

def clear_recent_projects(config: dict) -> bool:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        con.execute("DELETE FROM recent_projects")
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:980:19", e))
        return False

def get_memory_entries(config: dict, limit: int = 200) -> list:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        rows = con.execute("SELECT id, project, file_path, block_name, action, ts FROM memory ORDER BY ts DESC LIMIT ?", (limit,)).fetchall()
        con.close()
        return [{"id": r[0], "project": r[1], "file_path": r[2], "block_name": r[3], "action": r[4], "ts": r[5]} for r in rows]
    except Exception as e:
        global_log(tf("database.py:log:992:19", e))
        return []

def get_memory_count(config: dict) -> int:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        count = con.execute("SELECT COUNT(*) FROM memory").fetchone()[0]
        con.close()
        return count
    except Exception:
        return 0

def delete_memory_entry(config: dict, entry_id: int) -> bool:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        con.execute("DELETE FROM memory WHERE id = ?", (entry_id,))
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:1015:19", e))
        return False

def clear_memory(config: dict, project: str = None) -> bool:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        if project: con.execute("DELETE FROM memory WHERE project = ?", (project,))
        else: con.execute("DELETE FROM memory")
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:1028:19", e))
        return False

def get_config_entries(config: dict) -> list:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        rows = con.execute("SELECT key, value FROM config ORDER BY key COLLATE NOCASE ASC").fetchall()
        con.close()
        return [{"key": r[0], "value": r[1]} for r in rows]
    except Exception as e:
        global_log(tf("database.py:log:1040:19", e))
        return []

def delete_config_entry(config: dict, key: str) -> bool:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        con.execute("DELETE FROM config WHERE key = ?", (key,))
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:1052:19", key, e))
        return False

def get_log_tail(config: dict, max_lines: int = 300) -> str:
    try:
        p = _get_log_path(config)
        if not p.exists(): return ""
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        return "".join(lines[-max_lines:])
    except Exception as e:
        global_log(tf("database.py:log:1063:19", e))
        return ""

def get_log_size(config: dict) -> int:
    try:
        p = _get_log_path(config)
        return p.stat().st_size if p.exists() else 0
    except Exception:
        return 0

def clear_log_file(config: dict) -> bool:
    try:
        p = _get_log_path(config)
        p.parent.mkdir(parents=True, exist_ok=True)
        with journal_fichier.ouvrir(p, "w"): pass
        return True
    except Exception as e:
        global_log(tf("database.py:log:1080:19", e))
        return False


def get_log_snapshot_async(config: dict, max_lines: int = 300, on_done=None, on_error=None) -> None:
    """Variante asynchrone combinée de get_log_size()+get_log_tail() :
    get_log_tail relit l'INTÉGRALITÉ du fichier de log en mémoire
    (f.readlines()) avant de ne garder que les `max_lines` dernières
    lignes — sur une longue session, ce fichier peut grossir bien au-delà
    de ce qui tient dans un rafraîchissement instantané. `on_done((size,
    tail))` est rappelé sur le thread GTK principal avec exactement les
    valeurs que get_log_size()/get_log_tail() auraient renvoyées (voir
    widgets/db_manager_dialog.py:LogPanel.refresh(), qui appelle
    aujourd'hui les deux fonctions synchrones l'une après l'autre)."""
    def _work():
        return get_log_size(config), get_log_tail(config, max_lines=max_lines)
    run_async(_work, on_done=on_done, on_error=on_error)

# ═══════════════════════════════════════════════════════════════════════
#  GESTION WIFI — connexions persistées dans l'unique DB à la racine
# ═══════════════════════════════════════════════════════════════════════

def get_wifi_networks(config: dict) -> list:
    """Retourne les réseaux WiFi mémorisés, le plus récemment connecté d'abord."""
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        rows = con.execute(
            "SELECT id, ssid, password, security, autoconnect, last_connected_at, hidden "
            "FROM wifi_networks ORDER BY (last_connected_at IS NULL), last_connected_at DESC, ssid COLLATE NOCASE ASC"
        ).fetchall()
        con.close()
        return [
            {"id": r[0], "ssid": r[1], "password": _decrypt_secret(db_path, r[2]), "security": r[3],
             "autoconnect": bool(r[4]), "last_connected_at": r[5], "hidden": bool(r[6])}
            for r in rows
        ]
    except Exception as e:
        global_log(tf("database.py:log:1119:19", e))
        return []

def get_autoconnect_wifi_network(config: dict) -> dict:
    """Retourne le réseau marqué pour reconnexion automatique au démarrage, ou None."""
    for net in get_wifi_networks(config):
        if net["autoconnect"]:
            return net
    return None

def save_wifi_network(config: dict, ssid: str, password: str = "", security: str = "WPA", autoconnect: bool = False, hidden: bool = False) -> bool:
    """Enregistre (ou met à jour) les identifiants d'un réseau WiFi dans la DB unique.
    Si autoconnect=True, ce réseau devient le seul à être reconnecté automatiquement.
    `hidden` mémorise si le SSID est caché (non diffusé) : nmcli en a besoin
    à chaque reconnexion, pas seulement à la première connexion."""
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        now = datetime.now().isoformat()
        if autoconnect:
            con.execute("UPDATE wifi_networks SET autoconnect = 0")
        con.execute(
            "INSERT INTO wifi_networks (ssid, password, security, autoconnect, created_at, hidden) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(ssid) DO UPDATE SET password = excluded.password, security = excluded.security, autoconnect = excluded.autoconnect, hidden = excluded.hidden",
            (ssid, _encrypt_secret(db_path, password), security, int(autoconnect), now, int(hidden))
        )
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:1149:19", ssid, e))
        return False

def touch_wifi_network_connected(config: dict, ssid: str) -> bool:
    """Met à jour l'horodatage de dernière connexion réussie d'un réseau."""
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        con.execute("UPDATE wifi_networks SET last_connected_at = ? WHERE ssid = ?", (datetime.now().isoformat(), ssid))
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:1162:19", ssid, e))
        return False

def delete_wifi_network(config: dict, ssid: str) -> bool:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        con.execute("DELETE FROM wifi_networks WHERE ssid = ?", (ssid,))
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:1174:19", ssid, e))
        return False

# ═══════════════════════════════════════════════════════════════════════
#  PROFILS ANTIMICROX PAR MANETTE — un profil différent par manette,
#  mémorisé par GUID (voir widgets/control_panel.py, _show_antimicrox_dialog)
# ═══════════════════════════════════════════════════════════════════════

def get_manette_profiles(config: dict) -> dict:
    """Retourne {controller_guid: {\"profile_path\":..., \"controller_name\":...}}
    pour toutes les manettes ayant déjà un profil choisi."""
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        rows = con.execute(
            "SELECT controller_guid, controller_name, profile_path FROM antimicrox_manette_profiles"
        ).fetchall()
        con.close()
        return {r[0]: {"controller_name": r[1], "profile_path": r[2]} for r in rows}
    except Exception as e:
        global_log(tf("database.py:log:1195:19", e))
        return {}

def save_manette_profile(config: dict, controller_guid: str, controller_name: str, profile_path: str) -> bool:
    """Mémorise le profil AntiMicroX choisi pour une manette précise (par GUID)."""
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        now = datetime.now().isoformat()
        con.execute(
            "INSERT INTO antimicrox_manette_profiles (controller_guid, controller_name, profile_path, updated_at) "
            "VALUES (?, ?, ?, ?) ON CONFLICT(controller_guid) DO UPDATE SET "
            "controller_name = excluded.controller_name, profile_path = excluded.profile_path, updated_at = excluded.updated_at",
            (controller_guid, controller_name, profile_path, now)
        )
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:1214:19", controller_guid, e))
        return False

# ═══════════════════════════════════════════════════════════════════════
#  MOT DE PASSE UTILISATEUR SYSTÈME — persisté dans l'unique DB à la racine
#  (même principe que wifi_networks ci-dessus : permet de re-proposer et
#  re-modifier la valeur au prochain lancement de l'appli root).
# ═══════════════════════════════════════════════════════════════════════

def get_system_user_password(config: dict, username: str = None) -> dict:
    """Retourne {username, password, updated_at} pour l'utilisateur donné,
    ou pour le dernier utilisateur enregistré si username est None."""
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        if username:
            row = con.execute(
                "SELECT username, password, updated_at FROM system_user_password WHERE username = ?",
                (username,)
            ).fetchone()
        else:
            row = con.execute(
                "SELECT username, password, updated_at FROM system_user_password ORDER BY updated_at DESC LIMIT 1"
            ).fetchone()
        con.close()
        if row:
            return {"username": row[0], "password": _decrypt_secret(db_path, row[1]), "updated_at": row[2]}
        return None
    except Exception as e:
        global_log(tf("database.py:log:1244:19", e))
        return None

def save_system_user_password(config: dict, username: str, password: str) -> bool:
    """Enregistre (ou met à jour) le mot de passe connu pour cet utilisateur
    système, afin de pouvoir le re-modifier depuis l'appli au prochain lancement."""
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        now = datetime.now().isoformat()
        con.execute(
            "INSERT INTO system_user_password (username, password, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT(username) DO UPDATE SET password = excluded.password, updated_at = excluded.updated_at",
            (username, _encrypt_secret(db_path, password), now)
        )
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:1263:19", username, e))
        return False

# ═══════════════════════════════════════════════════════════════════════
#  NAVIGATEUR INTÉGRÉ — Favoris / serveurs mémorisés
# ═══════════════════════════════════════════════════════════════════════

def _init_browser_tables(con: sqlite3.Connection):
    """Crée les tables browser_bookmarks / browser_history / browser_downloads
    si absentes (migration douce)."""
    con.execute("""
        CREATE TABLE IF NOT EXISTS browser_bookmarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            url TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(url)
        )
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS browser_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            url TEXT NOT NULL,
            visited_at TEXT NOT NULL
        )
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS browser_downloads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            url TEXT,
            dest_path TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'en cours',
            created_at TEXT NOT NULL
        )
    """)
    con.commit()


def add_browser_history_entry(config: dict, title: str, url: str) -> bool:
    """Journalise une visite. Évite les doublons consécutifs immédiats
    (rechargement de la même page) en mettant juste à jour l'horodatage."""
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        _init_browser_tables(con)
        now = datetime.now().isoformat()
        last = con.execute(
            "SELECT id, url FROM browser_history ORDER BY visited_at DESC LIMIT 1"
        ).fetchone()
        if last and last[1] == url:
            con.execute("UPDATE browser_history SET title = ?, visited_at = ? WHERE id = ?",
                        (title or url, now, last[0]))
        else:
            con.execute(
                "INSERT INTO browser_history (title, url, visited_at) VALUES (?, ?, ?)",
                (title or url, url, now)
            )
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:1326:19", url, e))
        return False


def get_browser_history(config: dict, limit: int = 30) -> list[dict]:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        _init_browser_tables(con)
        rows = con.execute(
            "SELECT id, title, url, visited_at FROM browser_history ORDER BY visited_at DESC LIMIT ?",
            (limit,)
        ).fetchall()
        con.close()
        return [{"id": r[0], "title": r[1], "url": r[2], "visited_at": r[3]} for r in rows]
    except Exception as e:
        global_log(tf("database.py:log:1343:19", e))
        return []


def clear_browser_history(config: dict) -> bool:
    db_path = _get_db_path(config.get("db_path"))
    try:
        con = sqlite3.connect(str(db_path))
        con.execute("DELETE FROM browser_history")
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:1355:19", e))
        return False


def add_browser_download(config: dict, filename: str, url: str, dest_path: str, status: str = "en cours") -> int | None:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        _init_browser_tables(con)
        now = datetime.now().isoformat()
        cur = con.execute(
            "INSERT INTO browser_downloads (filename, url, dest_path, status, created_at) VALUES (?, ?, ?, ?, ?)",
            (filename, url, dest_path, status, now)
        )
        con.commit()
        new_id = cur.lastrowid
        con.close()
        return new_id
    except Exception as e:
        global_log(tf("database.py:log:1375:19", filename, e))
        return None


def update_browser_download_status(config: dict, download_id: int, status: str) -> bool:
    db_path = _get_db_path(config.get("db_path"))
    try:
        con = sqlite3.connect(str(db_path))
        con.execute("UPDATE browser_downloads SET status = ? WHERE id = ?", (status, download_id))
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:1387:19", download_id, e))
        return False


def delete_browser_downloads(config: dict, download_id: int | None, keep_ids=()) -> bool:
    """Retire une ligne de l'historique (download_id), ou tout l'historique sauf `keep_ids` (None).
    Ne supprime jamais le fichier téléchargé lui-même."""
    db_path = _get_db_path(config.get("db_path"))
    try:
        con = sqlite3.connect(str(db_path))
        if download_id is not None:
            con.execute("DELETE FROM browser_downloads WHERE id = ?", (download_id,))
        else:
            keep = [int(i) for i in keep_ids]
            con.execute("DELETE FROM browser_downloads WHERE id NOT IN (%s)" % ",".join("?" * len(keep)) if keep
                        else "DELETE FROM browser_downloads", keep)
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:1406:19", e))
        return False


def get_browser_downloads(config: dict, limit: int = 20) -> list[dict]:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        _init_browser_tables(con)
        rows = con.execute(
            "SELECT id, filename, url, dest_path, status, created_at FROM browser_downloads "
            "ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        con.close()
        return [{"id": r[0], "filename": r[1], "url": r[2], "dest_path": r[3],
                  "status": r[4], "created_at": r[5]} for r in rows]
    except Exception as e:
        global_log(tf("database.py:log:1424:19", e))
        return []

def get_browser_bookmarks(config: dict) -> list[dict]:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        _init_browser_tables(con)
        rows = con.execute(
            "SELECT id, title, url, created_at FROM browser_bookmarks ORDER BY created_at DESC"
        ).fetchall()
        con.close()
        return [{"id": r[0], "title": r[1], "url": r[2], "created_at": r[3]} for r in rows]
    except Exception as e:
        global_log(tf("database.py:log:1439:19", e))
        return []

def save_browser_bookmark(config: dict, title: str, url: str) -> bool:
    db_path = _get_db_path(config.get("db_path"))
    _init_db(db_path)
    try:
        con = sqlite3.connect(str(db_path))
        _init_browser_tables(con)
        now = datetime.now().isoformat()
        con.execute(
            "INSERT INTO browser_bookmarks (title, url, created_at) VALUES (?, ?, ?) "
            "ON CONFLICT(url) DO UPDATE SET title = excluded.title",
            (title, url, now)
        )
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:1457:19", url, e))
        return False

def delete_browser_bookmark(config: dict, bookmark_id: int) -> bool:
    db_path = _get_db_path(config.get("db_path"))
    try:
        con = sqlite3.connect(str(db_path))
        con.execute("DELETE FROM browser_bookmarks WHERE id = ?", (bookmark_id,))
        con.commit(); con.close()
        return True
    except Exception as e:
        global_log(tf("database.py:log:1468:19", bookmark_id, e))
        return False
